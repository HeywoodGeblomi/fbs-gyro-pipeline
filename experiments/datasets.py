"""Synthetic datasets: columns (x, y, score). Lower x, y = better for the dominance lanes.

score = 0.5 * x + noise for every family, so FBS (attribute = x) always starts
from a moderately unfair ranking.
"""
from __future__ import annotations

import numpy as np

FAMILIES = ("independent", "correlated", "anti_correlated", "ties_heavy")


def make_dataset(family: str, n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    x = rng.random(n)
    if family == "independent":
        y = rng.random(n)
    elif family == "correlated":
        y = 0.8 * x + 0.2 * rng.random(n)
    elif family == "anti_correlated":
        y = 1.0 - x + 0.05 * rng.normal(size=n)
    elif family == "ties_heavy":
        x = np.floor(x * 20) / 20           # 20 distinct x values
        y = np.floor(rng.random(n) * 20) / 20
    else:
        raise ValueError(family)
    score = 0.5 * x + 0.5 * rng.random(n)
    data = np.ascontiguousarray(np.column_stack([x, y, score]), dtype=np.float64)
    data.flags.writeable = False
    return data
