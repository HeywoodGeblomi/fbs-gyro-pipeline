"""ctypes bindings for fbs_core (compiled port of the frozen FBS loop) plus a shared setup.

`prepare` reproduces Alg.1 L1-L5 of fbs_gyro/fbs.py with numpy + the compiled
counter: R = items by (-score, id), A = attr[R], N_up/N_down, Delta* (exact
Fraction via the frozen delta_star_raw), K*, mu. tests check it against the frozen code.
"""
from __future__ import annotations

import ctypes
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..fbs import delta_star_raw
from .engines import EngineResult

_LIBDIR = Path(__file__).resolve().parents[1] / "_lib"
_libs: dict = {}
P = ctypes.c_void_p
I64 = ctypes.c_int64


def lib(name: str):
    if name not in _libs:
        path = _LIBDIR / f"lib{name}.so"
        if not path.exists():
            raise FileNotFoundError(f"{path} missing; run `make` first")
        _libs[name] = ctypes.CDLL(str(path))
    return _libs[name]


def _core():
    L = lib("fbs_core")
    L.fbs_counts.argtypes = [I64, P, P, P]; L.fbs_counts.restype = None
    L.fbs_fifo.argtypes = [I64, P, P, ctypes.c_int, I64, I64]; L.fbs_fifo.restype = I64
    return L


@dataclass
class Prepared:
    n: int
    R: np.ndarray      # int64 item ids in rs order (modified in place by kernels)
    A: np.ndarray      # float64 attribute in rs order
    n_up: int
    n_down: int
    delta0: int
    d_star: int
    k_star: int
    mu: int


def counts(A: np.ndarray):
    L = _core()
    nd, nt = ctypes.c_int64(0), ctypes.c_int64(0)
    A = np.ascontiguousarray(A, dtype=np.float64)
    L.fbs_counts(len(A), A.ctypes.data, ctypes.addressof(nd), ctypes.addressof(nt))
    n = len(A)
    n_down = nd.value
    return n * (n - 1) // 2 - n_down - nt.value, n_down


def prepare(score, attr, psi) -> Prepared:
    s = np.asarray(score, dtype=np.float64)
    a = np.asarray(attr, dtype=np.float64)
    n = len(s)
    if len(a) != n:
        raise ValueError("score and attr must have equal length")
    R = np.lexsort((np.arange(n), -s)).astype(np.int64)   # (-score, id), same as the frozen sort
    A = np.ascontiguousarray(a[R])
    n_up, n_down = counts(A)
    delta0 = abs(n_up - n_down)
    d_star = max(delta_star_raw(n, psi), delta0 % 2)
    k_star = max(0, -(-(delta0 - d_star) // 2))
    mu = (n_up > n_down) - (n_up < n_down)
    return Prepared(n, R, A, n_up, n_down, delta0, d_star, k_star, mu)


def result(p: Prepared, swaps: int) -> EngineResult:
    diff = (p.n_up - p.n_down) - 2 * p.mu * swaps
    return EngineResult(p.R.tolist(), swaps, p.k_star, p.delta0, p.d_star, abs(diff))


def c_fifo(score, attr, psi) -> EngineResult:
    p = prepare(score, attr, psi)
    sw = _core().fbs_fifo(p.n, p.A.ctypes.data, p.R.ctypes.data, p.mu, p.n_up - p.n_down, p.d_star)
    if sw < 0:
        raise RuntimeError("no eligible swap although Delta > Delta*")
    return result(p, sw)
