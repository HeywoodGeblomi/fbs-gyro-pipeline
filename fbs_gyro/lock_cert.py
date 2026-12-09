"""Exact BrokenLocks and the 231 certificate for any dimension d (fast path + references).

Conventions (as in fbs_gyro/oracle.py and fbs_gyro/layer_gate.py): lower is better; u
dominates v iff u <= v in every coordinate and u != v as a point (identical points are
incomparable). A lock u -> v (u dominates v) is broken by sigma iff v is placed before u.
sigma is a list/array of row ids, position 0 first.

Fast part (C++ kernel fbs_gyro/fast/csrc/fbs_domcount.cpp, CDQ divide and conquer + Fenwick,
exact integers, O(n log^d n), no n x n matrix):
  broken_locks(X, sigma)        exact BrokenLocks
  tournament_scores(X, sigma)   out-degrees of the tournament T and BrokenLocks
  certify(X, sigma)             {certified, broken, n231}

The certificate. T orients each comparable pair dominator-first and each incomparable pair
as sigma orders it. A 3-cycle of T is exactly a 231 pattern (positions i < j < k with
sigma_k dominating sigma_i and sigma_j incomparable to both). T is transitive iff its sorted
out-degrees are 0..n-1, and it has C(n,3) - sum_u C(s_u, 2) 3-cycles. By
tax_pos_iff_sandwich231 (HeywoodGeblomi/swap-distance-lean), no 231 pattern means
d(sigma, L(P)) = BrokenLocks exactly. A present pattern means "not certified"; it gives no
bound on d(sigma, L(P)) (the sandwich bound BrokenLocks <= d <= BrokenLocks + BuryingInv holds
regardless).

Reference part (small n, tests only): dom_matrix, broken_brute, scores_brute, n231_brute.
"""
from __future__ import annotations

import ctypes
from pathlib import Path

import numpy as np

_LIB = None


def _clib():
    global _LIB
    if _LIB is None:
        path = Path(__file__).resolve().parent / "_lib" / "libfbs_domcount.so"
        if not path.exists():
            raise FileNotFoundError(f"{path} missing; run `make` first")
        lib = ctypes.CDLL(str(path))
        lib.fbs_count_le.argtypes = [ctypes.c_int32, ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p]
        lib.fbs_count_le.restype = None
        _LIB = lib
    return _LIB


def count_le(Y: np.ndarray) -> np.ndarray:
    """out[u] = #{v != u : Y[v] <= Y[u] in every column}. Y: dense ranks in [0, n)."""
    Y = np.ascontiguousarray(Y, dtype=np.int32)
    n, m = Y.shape
    out = np.zeros(n, dtype=np.int64)
    _clib().fbs_count_le(n, m, Y.ctypes.data, out.ctypes.data)
    return out


def dense_ranks(X) -> np.ndarray:
    X = np.asarray(X, dtype=np.float64)
    R = np.empty(X.shape, dtype=np.int32)
    for t in range(X.shape[1]):
        _, inv = np.unique(X[:, t], return_inverse=True)
        R[:, t] = inv.reshape(-1)
    return R


def _positions(sigma, n):
    pos = np.empty(n, dtype=np.int32)
    pos[np.asarray(sigma, dtype=np.int64)] = np.arange(n, dtype=np.int32)
    return pos


def _identical(R, pos):
    """(group size g_u, #identical rows placed after u) for each row u."""
    n = len(R)
    _, gid = np.unique(R, axis=0, return_inverse=True)
    gid = gid.reshape(-1)
    g = np.bincount(gid)[gid]
    order = np.lexsort((pos, gid))                # by group, then position
    rank_in_group = np.empty(n, dtype=np.int64)
    gs = gid[order]
    starts = np.r_[0, np.flatnonzero(gs[1:] != gs[:-1]) + 1]
    first = np.repeat(starts, np.diff(np.r_[starts, n]))
    rank_in_group[order] = np.arange(n) - first
    after = g - 1 - rank_in_group
    return g.astype(np.int64), after.astype(np.int64)


def broken_locks(X, sigma, R=None) -> int:
    """Exact BrokenLocks: one (d+1)-dim weak dominance count, minus identical pairs."""
    R = dense_ranks(X) if R is None else R
    n = len(R)
    pos = _positions(sigma, n)
    Y = np.column_stack([(n - 1) - R, pos])       # v before u and R_v >= R_u
    tot = int(count_le(Y).sum())
    g, _ = _identical(R, pos)
    # each identical group of size k contributes k(k-1)/2 counted pairs
    tot -= int(((g - 1)).sum() // 2)
    return tot


def tournament_scores(X, sigma, R=None):
    """Out-degrees of the tournament T: on comparable pairs dominance (dominator first),
    on incomparable pairs sigma. Returns (scores, broken_locks)."""
    R = dense_ranks(X) if R is None else R
    n = len(R)
    pos = _positions(sigma, n).astype(np.int64)
    g, after_id = _identical(R, pos)
    c1 = count_le((n - 1) - R)                                   # R_v >= R_u, v != u
    c2 = count_le(np.column_stack([(n - 1) - R, (n - 1) - pos]))  # after u, R_v >= R_u
    c3 = count_le(np.column_stack([R, (n - 1) - pos]))            # after u, R_v <= R_u
    D_out = c1 - (g - 1)                 # rows u dominates
    A_dom = c2 - after_id                # dominated by u, after u
    A_domd = c3 - after_id               # dominating u, after u
    inc_after = (n - 1 - pos) - A_dom - A_domd
    scores = inc_after + D_out
    broken = int((D_out - A_dom).sum())  # dominated by u but placed before u
    return scores, broken


def certify(X, sigma, R=None):
    """231 certificate. T is transitive iff its scores are exactly {0..n-1}; a 3-cycle of T
    is exactly a 231 pattern (i<j<k, sigma_k dominates sigma_i, sigma_j incomparable to both).
    Returns dict(certified, broken, n231) where n231 = C(n,3) - sum C(s,2) is the exact
    number of 231 triples."""
    scores, broken = tournament_scores(X, sigma, R)
    n = len(scores)
    s = np.sort(scores)
    certified = bool(np.array_equal(s, np.arange(n)))
    n231 = n * (n - 1) * (n - 2) // 6 - int((scores * (scores - 1) // 2).sum())
    return {"certified": certified, "broken": broken, "n231": n231}


# ---------------- brute-force references (O(n^2 d) / matrix) ----------------

def dom_matrix(X):
    X = np.asarray(X, dtype=np.float64)
    le = np.all(X[:, None, :] <= X[None, :, :], axis=2)
    lt = np.any(X[:, None, :] < X[None, :, :], axis=2)
    return le & lt                     # D[u, v]: u dominates v


def broken_brute(X, sigma):
    n = len(X)
    pos = _positions(sigma, n)
    tot = 0
    X = np.asarray(X, dtype=np.float64)
    for u in range(n):
        d = np.all(X[u] <= X, axis=1) & np.any(X[u] < X, axis=1)   # u dominates v
        tot += int(np.count_nonzero(d & (pos < pos[u])))
    return tot


def scores_brute(X, sigma):
    n = len(X)
    pos = _positions(sigma, n)
    D = dom_matrix(X)
    inc = ~D & ~D.T
    np.fill_diagonal(inc, False)
    T = D | (inc & (pos[:, None] < pos[None, :]))
    return T.sum(axis=1).astype(np.int64)


def n231_brute(X, sigma):
    """# triples i<j<k (positions) with sigma_k dominating sigma_i and sigma_j incomparable
    to both, by a matrix product (independent of the tournament argument)."""
    s = np.asarray(sigma)
    D = dom_matrix(np.asarray(X)[s])          # position space
    n = len(s)
    inc = ~D & ~D.T
    np.fill_diagonal(inc, False)
    U = np.triu(inc, 1).astype(np.float64)
    UU = U @ U                                  # #j with i<j<k, inc(i,j), inc(j,k)
    mask = np.triu(D.T, 1)                     # i<k, sigma_k dominates sigma_i
    return int(round(UU[mask].sum()))
