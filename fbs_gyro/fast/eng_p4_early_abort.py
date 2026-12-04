"""Phase 4: early abort with a K* projection, and Algorithm 2 (weighted heap).

Rules (also in fbs_gyro/fast/README_phase4.md):
  R1  K* is computed EXACTLY before any swap: Delta0 by an O(n log n) merge-sort count,
      Delta* by exact Fraction arithmetic. The 1% pair-sample estimate is only a
      diagnostic (`sample_k_star`); it is never used to decide, because the exact
      count is cheaper than the sample on every dataset here.
  R2  If K* <= budget_swaps: run Algorithm 1 (FIFO head policy, compiled) to the end.
      Output is identical to the frozen reference.
  R3  If K* > budget_swaps: run Algorithm 1 for exactly budget_swaps swaps and stop.
      The output is the frozen trajectory truncated after budget_swaps swaps; the CPP
      threshold is NOT met and the result says so (meets_threshold = False). Run time
      is O(n log n + budget_swaps): this is the hard bound, paid for with exactness.
  R4  Algorithm 2 (weighted heap, Appendix C) is NOT used as the over-budget fallback:
      its bound O((n + K*) log n) is larger than Algorithm 1's O(n log n + K*), it still
      performs all K* swaps, and it optimises the score-gap weighted distance, not the
      unweighted one. It is provided as engine p4_weighted_heap so the claim is measured.
"""
from __future__ import annotations

import ctypes
from math import comb

import numpy as np

from . import cfbs
from .engines import Engine, EngineResult

DEFAULT_BUDGET = 1_000_000


def _lib():
    L = cfbs.lib("fbs_weighted")
    L.fbs_weighted.argtypes = [cfbs.I64, cfbs.P, cfbs.P, cfbs.P, ctypes.c_int, cfbs.I64, cfbs.I64, cfbs.I64]
    L.fbs_weighted.restype = cfbs.I64
    L.fbs_fifo_budget.argtypes = [cfbs.I64, cfbs.P, cfbs.P, ctypes.c_int, cfbs.I64, cfbs.I64, cfbs.I64]
    L.fbs_fifo_budget.restype = cfbs.I64
    return L


def sample_k_star(score, attr, psi, frac=0.01, seed=0):
    """Estimate Delta0 and K* from a uniform sample of frac * C(n,2) pairs (diagnostic only)."""
    p = cfbs.prepare(score, attr, psi)
    n = p.n
    if n < 2:
        return dict(delta0_hat=0, k_star_hat=0, pairs=0)
    rng = np.random.default_rng(seed)
    m = max(1, int(frac * comb(n, 2)))
    i = rng.integers(0, n, m); j = rng.integers(0, n, m)
    keep = i != j
    i, j = np.minimum(i[keep], j[keep]), np.maximum(i[keep], j[keep])
    d = np.sign(p.A[j] - p.A[i])
    est = (d.sum() / len(d)) * comb(n, 2)          # estimate of N_up - N_down
    delta0_hat = int(round(abs(est)))
    k_hat = max(0, -(-(delta0_hat - p.d_star) // 2))
    return dict(delta0_hat=delta0_hat, k_star_hat=k_hat, pairs=int(len(d)),
                delta0=p.delta0, k_star=p.k_star)


def early_abort(score, attr, psi, budget_swaps=DEFAULT_BUDGET) -> EngineResult:
    p = cfbs.prepare(score, attr, psi)
    limit = -1 if p.k_star <= budget_swaps else budget_swaps          # R2 / R3
    sw = _lib().fbs_fifo_budget(p.n, p.A.ctypes.data, p.R.ctypes.data, p.mu,
                                p.n_up - p.n_down, p.d_star, limit)
    if sw < 0:
        raise RuntimeError("no eligible swap although Delta > Delta*")
    return cfbs.result(p, sw)


def weighted_heap(score, attr, psi) -> EngineResult:
    p = cfbs.prepare(score, attr, psi)
    S = np.ascontiguousarray(np.asarray(score, dtype=np.float64)[p.R])
    sw = _lib().fbs_weighted(p.n, p.A.ctypes.data, S.ctypes.data, p.R.ctypes.data, p.mu,
                             p.n_up - p.n_down, p.d_star, -1)
    if sw < 0:
        raise RuntimeError("no eligible swap although Delta > Delta*")
    return cfbs.result(p, sw)


ENGINES = [
    Engine("p4_abort_unbounded", lambda s, a, psi: early_abort(s, a, psi, budget_swaps=10**18), True,
           "rule R2 always (budget never hit): compiled Algorithm 1"),
    Engine("p4_abort_1M", lambda s, a, psi: early_abort(s, a, psi, budget_swaps=DEFAULT_BUDGET), True,
           "budget 1,000,000 swaps: truncated frozen trajectory when K* > budget (inexact)"),
    Engine("p4_weighted_heap", weighted_heap, False, "Algorithm 2 (weighted heap), compiled"),
]
