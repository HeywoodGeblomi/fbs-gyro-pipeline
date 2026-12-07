"""ctypes bindings to the two vendored headers (one shared library each).

ctypes releases the GIL for the duration of each foreign call, so the two C++
lanes can run concurrently on threads.
"""
from __future__ import annotations

import ctypes
from pathlib import Path

import numpy as np

_LIBDIR = Path(__file__).resolve().parent / "_lib"
# "gyrorank" = vendored GyroRank header + patched/gyrorank/equal-xy-batch.patch (tie fix).
# "gyrorank_legacy" = the vendored GyroRank header unpatched (equal-x bug; broken control).
LIBS = {"gyrorank": "libgyrorank.so", "gyrorank_legacy": "libgyrorank_legacy.so",
        "prymgyrosort": "libprymgyrosort.so"}
_cache: dict = {}

_ARGS = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p]


def _lib(name: str):
    if name not in _cache:
        path = _LIBDIR / LIBS[name]
        if not path.exists():
            raise FileNotFoundError(f"{path} missing; run `make` first")
        lib = ctypes.CDLL(str(path))
        for fn in ("shim_exact_rank_2d_fenwick", "shim_execute_gyro_rank"):
            getattr(lib, fn).argtypes = _ARGS
            getattr(lib, fn).restype = None
        _cache[name] = lib
    return _cache[name]


def _call(name: str, fn: str, matrix: np.ndarray):
    """matrix: (n, m) C-contiguous float64. It is only read; outputs are fresh arrays."""
    if matrix.dtype != np.float64 or not matrix.flags.c_contiguous or matrix.ndim != 2:
        raise ValueError("matrix must be a 2-D C-contiguous float64 array")
    n, m = matrix.shape
    ranks = np.zeros(n, dtype=np.int32)
    dom = np.zeros(n, dtype=np.int32)
    getattr(_lib(name), fn)(matrix.ctypes.data, n, m, ranks.ctypes.data, dom.ctypes.data)
    return ranks, dom


def exact_rank_2d_fenwick(name: str, matrix: np.ndarray):
    """gyro::exact_rank_2d_fenwick from vendor/<name>/gyro_rank.hpp -> (ranks_out, dom_out)."""
    return _call(name, "shim_exact_rank_2d_fenwick", matrix)


def execute_gyro_rank(name: str, matrix: np.ndarray):
    """gyro::execute_gyro_rank from vendor/<name>/gyro_rank.hpp -> (ranks_out, dom_out)."""
    return _call(name, "shim_execute_gyro_rank", matrix)
