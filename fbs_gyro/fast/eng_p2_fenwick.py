"""Phase 2 engines: Fenwick-indexed eligible set, plus the compiled FIFO control.

  p2_c_fifo          compiled port of the frozen loop (same FIFO policy, same output)
  p2_c_fenwick       compiled, Fenwick index, leftmost eligible pick (O(log n) pick + update)
  p2_c_fenwick_prym  compiled, gyro::FenwickSum from the vendored PrymGyroSort header, O(log^2 n) pick
  p2_py_fenwick      pure Python Fenwick, leftmost eligible pick (compare with the Python reference)
Leftmost-eligible engines reach the same K* (each swap is worth 2) but may output a
different order than the FIFO head policy.
"""
from __future__ import annotations

from ..fbs import _sign, concordance_counts, delta_star_raw
from . import cfbs
from .engines import Engine, EngineResult


def _c_kernel(sym, libname):
    def run(score, attr, psi):
        p = cfbs.prepare(score, attr, psi)
        L = cfbs.lib(libname)
        f = getattr(L, sym)
        f.argtypes = [cfbs.I64, cfbs.P, cfbs.P, cfbs.ctypes.c_int, cfbs.I64, cfbs.I64]
        f.restype = cfbs.I64
        sw = f(p.n, p.A.ctypes.data, p.R.ctypes.data, p.mu, p.n_up - p.n_down, p.d_star)
        if sw < 0:
            raise RuntimeError("no eligible swap although Delta > Delta*")
        return cfbs.result(p, sw)
    return run


def py_fenwick(score, attr, psi) -> EngineResult:
    n = len(score)
    R = sorted(range(n), key=lambda i: (-score[i], i))
    A = [attr[i] for i in R]
    sigma = [_sign(A[k + 1] - A[k]) for k in range(n - 1)]
    n_up, n_down = concordance_counts(A)
    delta0 = abs(n_up - n_down)
    d_star = max(delta_star_raw(n, psi), delta0 % 2)
    k_star = max(0, -(-(delta0 - d_star) // 2))
    mu = _sign(n_up - n_down)
    m = max(n - 1, 0)
    t = [0] * (m + 1)
    top = 1
    while top * 2 <= m:
        top *= 2

    def add(i, d):
        x = i + 1
        while x <= m:
            t[x] += d
            x += x & -x

    if mu != 0:
        for k in range(m):
            if sigma[k] == mu:
                add(k, 1)
    swaps = 0
    while abs(n_up - n_down) > d_star:
        pos, step = 0, top
        while step:
            if pos + step <= m and t[pos + step] < 1:
                pos += step
            step >>= 1
        ks = pos
        if ks >= m:
            raise RuntimeError("no eligible swap although Delta > Delta*")
        R[ks], R[ks + 1] = R[ks + 1], R[ks]
        A[ks], A[ks + 1] = A[ks + 1], A[ks]
        for l in (ks - 1, ks, ks + 1):
            if l < 0 or l >= m:
                continue
            s_old = sigma[l]
            sigma[l] = -s_old if l == ks else _sign(A[l + 1] - A[l])
            if s_old == mu and sigma[l] != mu:
                add(l, -1)
            elif s_old != mu and sigma[l] == mu:
                add(l, 1)
        n_up -= mu
        n_down += mu
        swaps += 1
    return EngineResult(R, swaps, k_star, delta0, d_star, abs(n_up - n_down))


ENGINES = [
    Engine("p2_c_fifo", cfbs.c_fifo, True, "compiled port of the frozen FIFO loop"),
    Engine("p2_c_fenwick", _c_kernel("fbs_fenwick", "fbs_fenwick"), False,
           "compiled, Fenwick index, leftmost eligible"),
    Engine("p2_c_fenwick_prym", _c_kernel("fbs_fenwick_prym", "fbs_fenwick_prym"), False,
           "compiled, vendored gyro::FenwickSum, binary-search pick"),
    Engine("p2_py_fenwick", py_fenwick, False, "pure Python, Fenwick index, leftmost eligible"),
]
