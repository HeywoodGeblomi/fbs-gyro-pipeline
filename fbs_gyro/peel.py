"""Pareto peel layers for d >= 1 columns (lower is better; 1 = undominated).

layer(p) = 1 + max layer over rows q that weakly dominate p (q <= p everywhere, q != p).
Identical rows are incomparable and share a layer. For d = 2 this is exactly
fbs_gyro.oracle.layer_ranks and PrymGyroSort's exact_rank_2d_fenwick.

  peel_layers(X)     C++ (fbs_gyro/fast/csrc/fbs_peel.cpp), O(n log n) for d = 2,
                     O(n log^2 n) for d = 3 (CDQ + Fenwick), O(n log^{d-1} n) for d >= 4.
  peel_reference(X)  O(n^2 d) numpy reference (lexicographic order, vectorised scan).
"""
from __future__ import annotations

import ctypes
from pathlib import Path

import numpy as np

_LIB = Path(__file__).resolve().parent / "_lib" / "libfbs_peel.so"
_lib = None


def _get():
    global _lib
    if _lib is None:
        if not _LIB.exists():
            raise FileNotFoundError(f"{_LIB} missing; run `make` first")
        _lib = ctypes.CDLL(str(_LIB))
        _lib.fbs_peel_layers.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32,
                                         ctypes.c_void_p]
        _lib.fbs_peel_layers.restype = None
    return _lib


def peel_layers(X) -> np.ndarray:
    X = np.ascontiguousarray(X, dtype=np.float64)
    if X.ndim != 2:
        raise ValueError("X must be 2-D (n rows, d columns)")
    if np.isnan(X).any():
        raise ValueError("NaN coordinates are not supported")
    n, d = X.shape
    out = np.zeros(n, dtype=np.int32)
    if n:
        _get().fbs_peel_layers(X.ctypes.data, n, d, out.ctypes.data)
    return out


def peel_reference(X) -> np.ndarray:
    X = np.asarray(X, dtype=np.float64)
    n, d = X.shape
    layer = np.zeros(n, dtype=np.int32)
    if n == 0:
        return layer
    order = np.lexsort(X.T[::-1])       # lexicographic: every dominator comes first
    for i in order:
        le = (X <= X[i]).all(axis=1)
        lt = (X < X[i]).any(axis=1)
        dom = le & lt
        layer[i] = 1 + (layer[dom].max() if dom.any() else 0)
    return layer
