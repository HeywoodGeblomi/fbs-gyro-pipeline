"""Independent reference implementations (pure Python / numpy), used only for checking."""
from __future__ import annotations

import numpy as np


def weakly_dominates(q, p) -> bool:
    """Lower-is-better weak dominance, as documented in GyroRank docs/GYR-AXX-001-Track1.md."""
    return q[0] <= p[0] and q[1] <= p[1] and (q[0] < p[0] or q[1] < p[1])


def layer_ranks(X: np.ndarray) -> np.ndarray:
    """Nondominated layer of each row (1 = undominated). O(n^2) vectorised.

    layer(i) = 1 + max layer over rows that weakly dominate i. Every dominator of i
    is lexicographically smaller in (x, y), so processing rows in that order works.
    """
    x = np.asarray(X[:, 0], dtype=np.float64)
    y = np.asarray(X[:, 1], dtype=np.float64)
    n = len(x)
    order = np.lexsort((y, x))
    layer = np.zeros(n, dtype=np.int32)
    for i in order:
        dom = (x <= x[i]) & (y <= y[i]) & ((x < x[i]) | (y < y[i]))
        layer[i] = 1 + (layer[dom].max() if dom.any() else 0)
    return layer
