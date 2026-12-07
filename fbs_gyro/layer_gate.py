"""Layer gate and exact adjacent-swap distance to Layer(P), plus small-n references.

Conventions (as in fbs_gyro/oracle.py): lower is better on both columns; row q
dominates row p iff q weakly dominates p; layer 1 = undominated; if u dominates v
then layer(u) < layer(v). A ranking sigma is a list of row ids, position 0 first.

  Layer(P)  = rankings whose layer sequence is non-decreasing (a weak order).
  L(P)      = linear extensions of the dominance poset (dominators first).
  Layer(P) is a subset of L(P).

Fast part (given layers): O(n log n), no n x n matrix.
  gate_layer(sigma, layer)      stable sort of sigma by layer = the unique nearest
                                element of Layer(P) (the gate).
  layer_distance(sigma, layer)  d(sigma, Layer(P)) = #pairs placed in decreasing
                                layer order, by a Fenwick tree over layer values.

Reference part (small n only, O(n^2) or O(2^n n)):
  lock_split(sigma, X, layer)   (BrokenLocks, BuryingInv)
  dist_to_extensions(sigma, X)  exact d(sigma, L(P)) by a DP over down-sets.
  has_sandwich(sigma, X)        exists i<j<k with sigma_k dominating sigma_i and
                                sigma_j incomparable to both; this is exactly
                                when d(sigma, L(P)) > BrokenLocks (see docs).
"""
from __future__ import annotations

from typing import List, Sequence, Tuple

import numpy as np

from .oracle import weakly_dominates


def gate_layer(sigma: Sequence[int], layer: Sequence[int]) -> List[int]:
    """Stable sort of sigma by layer (Timsort, O(n log n)); ties keep sigma's order."""
    return sorted(sigma, key=layer.__getitem__)


def layer_distance(sigma: Sequence[int], layer: Sequence[int]) -> int:
    """#pairs (a before b in sigma) with layer(a) > layer(b). O(n log L), L = #layers."""
    seq = [int(layer[i]) for i in sigma]
    if not seq:
        return 0
    vals = sorted(set(seq))
    rank = {v: k + 1 for k, v in enumerate(vals)}   # 1-based compressed layer
    m = len(vals)
    tree = [0] * (m + 1)
    inv = 0
    for seen, v in enumerate(seq):
        r = rank[v]
        # count of earlier entries with compressed layer <= r
        s, k = 0, r
        while k > 0:
            s += tree[k]
            k -= k & -k
        inv += seen - s
        k = r
        while k <= m:
            tree[k] += 1
            k += k & -k
    return inv


def _points(X) -> List[Tuple[float, float]]:
    return [(float(a), float(b)) for a, b in np.asarray(X)[:, :2].tolist()]


def lock_split(sigma: Sequence[int], X, layer: Sequence[int]) -> Tuple[int, int]:
    """(BrokenLocks, BuryingInv) of sigma. O(n^2); reference only.

    BrokenLocks = comparable pairs inverted by sigma (dominated row placed first).
    BuryingInv  = incomparable pairs u, v with layer(u) < layer(v) and v placed first.
    """
    pts = _points(X)
    broken = burying = 0
    n = len(sigma)
    for a in range(n):
        p = sigma[a]
        for b in range(a + 1, n):
            q = sigma[b]                      # p is placed before q
            if weakly_dominates(pts[q], pts[p]):
                broken += 1
            elif not weakly_dominates(pts[p], pts[q]) and layer[q] < layer[p]:
                burying += 1
    return broken, burying


def dist_to_extensions(sigma: Sequence[int], X) -> int:
    """Exact min adjacent swaps from sigma to a linear extension of the dominance poset.

    DP over down-sets: build the target left to right; placing v when S is placed
    costs #{u not in S, u != v, u before v in sigma}. O(2^n n); n <= ~20.
    """
    pts = _points(X)
    n = len(sigma)
    pos = [0] * n
    for k, v in enumerate(sigma):
        pos[v] = k
    pred = [0] * n                      # bitmask of rows that dominate v
    before = [0] * n                    # bitmask of rows placed before v in sigma
    for v in range(n):
        for u in range(n):
            if u != v and weakly_dominates(pts[u], pts[v]):
                pred[v] |= 1 << u
            if pos[u] < pos[v]:
                before[v] |= 1 << u
    INF = 1 << 60
    full = (1 << n) - 1
    best = [INF] * (1 << n)
    best[0] = 0
    for S in range(1 << n):
        c = best[S]
        if c == INF:
            continue
        rest = full & ~S
        for v in range(n):
            bit = 1 << v
            if rest & bit and pred[v] & ~S == 0:
                T = S | bit
                w = c + bin(before[v] & ~T).count("1")
                if w < best[T]:
                    best[T] = w
    return best[full]


def has_sandwich(sigma: Sequence[int], X) -> bool:
    """Exists positions i<j<k: sigma_k dominates sigma_i, sigma_j incomparable to both."""
    pts = _points(X)
    n = len(sigma)

    def comp(a, b):
        return weakly_dominates(pts[a], pts[b]) or weakly_dominates(pts[b], pts[a])

    for i in range(n):
        for k in range(i + 2, n):
            if weakly_dominates(pts[sigma[k]], pts[sigma[i]]):
                for j in range(i + 1, k):
                    if not comp(sigma[j], sigma[i]) and not comp(sigma[j], sigma[k]):
                        return True
    return False


# --- C++ fast path (fbs_gyro/fast/csrc/fbs_layer_gate.cpp); same results ---------------

_CLIB = None


def _clib():
    global _CLIB
    if _CLIB is None:
        import ctypes
        from pathlib import Path
        path = Path(__file__).resolve().parent / "_lib" / "libfbs_layer_gate.so"
        if not path.exists():
            raise FileNotFoundError(f"{path} missing; run `make` first")
        lib = ctypes.CDLL(str(path))
        lib.fbs_gate_layer.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint64, ctypes.c_void_p]
        lib.fbs_gate_layer.restype = None
        lib.fbs_layer_distance.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint64]
        lib.fbs_layer_distance.restype = ctypes.c_uint64
        _CLIB = lib
    return _CLIB


def _arrays(sigma, layer):
    s = np.ascontiguousarray(sigma, dtype=np.int64)
    lay = np.ascontiguousarray(layer, dtype=np.int32)
    if s.ndim != 1 or lay.ndim != 1 or len(s) != len(lay):
        raise ValueError("sigma and layer must be 1-D of equal length")
    if len(lay) and lay.min() < 1:
        raise ValueError("layers must be >= 1")
    return s, lay


def gate_layer_fast(sigma, layer) -> np.ndarray:
    """gate_layer in C++: stable counting sort by layer, O(n + L). Returns int64 array."""
    s, lay = _arrays(sigma, layer)
    out = np.empty(len(s), dtype=np.int64)
    if len(s):
        _clib().fbs_gate_layer(s.ctypes.data, lay.ctypes.data, len(s), out.ctypes.data)
    return out


def layer_distance_fast(sigma, layer) -> int:
    """layer_distance in C++: Fenwick tree over layer values, O(n log L)."""
    s, lay = _arrays(sigma, layer)
    return int(_clib().fbs_layer_distance(s.ctypes.data, lay.ctypes.data, len(s))) if len(s) else 0
