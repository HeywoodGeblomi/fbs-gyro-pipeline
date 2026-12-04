"""Phase 3: odd-even transposition FBS (batched, numpy-vectorised).

Round r uses parity p = r mod 2 and looks only at pairs (k, k+1) with k = p (mod 2).
Those pairs are disjoint, so every eligible one (sigma[k] = mu, strict) can be swapped
at once: disjoint adjacent transpositions commute and each still changes N_up - N_down
by exactly 2*mu (Observation 1 / pairwise locality). Each round swaps
min(#eligible, remaining) pairs: when a full batch would overshoot K*, only the leftmost
`remaining` eligible pairs of that round are swapped. So the swap count is exactly K*
and the final Delta meets Delta*, as in the frozen loop.

The pick order is not the FIFO head order, so the output permutation generally differs
from the frozen reference (tests compare K*, Delta and the CPP threshold, not the hash).
A round is one vectorised numpy pass in one process. Running the two parities in separate
processes is not done: round r+1 reads the attribute array that round r just changed, so
the parities cannot run concurrently, and per-round process sync would cost far more
than a ~50-120 us numpy pass (measured: 54 us on COMPAS, 115 us on law school).
"""
from __future__ import annotations

import numpy as np

from ..fbs import concordance_counts, delta_star_raw
from .engines import Engine, EngineResult


def _setup(score, attr, psi):
    s = np.asarray(score, dtype=np.float64)
    a = np.asarray(attr, dtype=np.float64)
    n = len(s)
    R = np.lexsort((np.arange(n), -s)).astype(np.int64)
    A = a[R].copy()
    try:
        from .cfbs import counts            # compiled counter if this branch has it
        n_up, n_down = counts(A)
    except Exception:                        # noqa: BLE001 - fall back to the frozen helper
        n_up, n_down = concordance_counts(A.tolist())
    delta0 = abs(n_up - n_down)
    d_star = max(delta_star_raw(n, psi), delta0 % 2)
    k_star = max(0, -(-(delta0 - d_star) // 2))
    mu = (n_up > n_down) - (n_up < n_down)
    return n, R, A, n_up, n_down, delta0, d_star, k_star, mu


def oddeven(score, attr, psi, return_rounds=False):
    n, R, A, n_up, n_down, delta0, d_star, k_star, mu = _setup(score, attr, psi)
    remaining = k_star
    rounds = empty_in_a_row = 0
    p = 0
    idx = [np.arange(0, max(n - 1, 0), 2), np.arange(1, max(n - 1, 0), 2)]
    while remaining > 0:
        k = idx[p]
        d = A[k + 1] - A[k]
        el = k[(d > 0) if mu > 0 else (d < 0)]
        if el.size:
            empty_in_a_row = 0
            if el.size > remaining:
                el = el[:remaining]          # partial batch: leftmost eligible pairs only
            A[el], A[el + 1] = A[el + 1], A[el].copy()
            R[el], R[el + 1] = R[el + 1], R[el].copy()
            remaining -= el.size
        else:
            empty_in_a_row += 1
            if empty_in_a_row >= 2:
                raise RuntimeError("no eligible swap although Delta > Delta*")
        rounds += 1
        p ^= 1
    swaps = k_star - remaining
    res = EngineResult(R.tolist(), swaps, k_star, delta0, d_star, abs((n_up - n_down) - 2 * mu * swaps))
    return (res, rounds) if return_rounds else res


ENGINES = [Engine("p3_oddeven", oddeven, False, "numpy odd-even transposition rounds, partial last batch")]
