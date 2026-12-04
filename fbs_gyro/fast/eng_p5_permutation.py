"""Phase 5: compute an FBS-optimal target permutation directly (no adjacent-swap loop).

Construction (mu = majority sign; a "mu pair" is i before j with sign(A[j] - A[i]) = mu):
  c_j  = number of earlier items i < j forming a mu pair with j      (Fenwick, O(n log n))
  J    = first j with c_0 + ... + c_j >= K*;  r = K* - (c_0 + ... + c_{J-1})   (1 <= r <= c_J)
  out  = stable sort of rs[0:J] by attribute in the -mu direction (descending when mu = +1),
         then item J placed r positions left of the end of that block, then rs[J+1:] unchanged.
This is exactly where stable insertion sort of rs would be after K* adjacent swaps, every one
of them on a mu pair, so Kendall distance to rs = K* and Delta_final = Delta0 - 2 K* <= Delta*.
By Theorem 1 any such output is optimal for the unweighted problem, but it is NOT the FIFO output.

Verification (`verify`):
  "certificate"  O(n log n): Kendall distance to rs by Fenwick inversion count == K*, and
                 Delta recomputed on the output == Delta0 - 2 K* (so all K* inverted pairs are mu pairs)
  "loop"         also runs the compiled adjacent-swap loop (fbs_core FIFO) to check its swap count == K*
"""
from __future__ import annotations

import ctypes

import numpy as np

from . import cfbs
from .engines import Engine, EngineResult


def _lib():
    L = cfbs.lib("fbs_perm")
    L.fbs_target_perm.argtypes = [cfbs.I64, cfbs.P, cfbs.P, ctypes.c_int, cfbs.I64, cfbs.P]
    L.fbs_target_perm.restype = cfbs.I64
    L.fbs_kendall_vs_identity.argtypes = [cfbs.I64, cfbs.P]
    L.fbs_kendall_vs_identity.restype = cfbs.I64
    return L


def permutation(score, attr, psi, verify="certificate") -> EngineResult:
    p = cfbs.prepare(score, attr, psi)
    L = _lib()
    pos = np.empty(p.n, dtype=np.int64)            # pos[t] = rs index placed at output position t
    if p.n and L.fbs_target_perm(p.n, p.A.ctypes.data, None, p.mu, p.k_star, pos.ctypes.data) < 0:
        raise RuntimeError("target construction failed")
    order = p.R[pos]
    A_out = np.ascontiguousarray(p.A[pos])
    kendall = int(L.fbs_kendall_vs_identity(p.n, pos.ctypes.data)) if p.n else 0
    n_up, n_down = cfbs.counts(A_out)
    delta_final = abs(n_up - n_down)
    if verify in ("certificate", "loop"):
        if kendall != p.k_star or delta_final != p.delta0 - 2 * p.k_star or delta_final > p.d_star:
            raise AssertionError(f"certificate failed: kendall={kendall} K*={p.k_star} delta={delta_final}")
    if verify == "loop":
        q = cfbs.prepare(score, attr, psi)
        sw = cfbs._core().fbs_fifo(q.n, q.A.ctypes.data, q.R.ctypes.data, q.mu, q.n_up - q.n_down, q.d_star)
        if sw != p.k_star:
            raise AssertionError(f"adjacent-swap loop did {sw} swaps, K* = {p.k_star}")
    return EngineResult(order.tolist(), kendall, p.k_star, p.delta0, p.d_star, delta_final)


ENGINES = [
    Engine("p5_permutation", permutation, False, "direct target permutation, O(n log n) certificate"),
    Engine("p5_permutation_loopcheck", lambda s, a, psi: permutation(s, a, psi, verify="loop"), False,
           "direct target permutation + compiled adjacent-swap loop as K* check"),
]
