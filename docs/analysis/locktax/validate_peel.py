#!/usr/bin/env python3
"""Validate peel_layers (C++) against peel_reference (O(n^2 d)) on random inputs incl. ties."""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fbs_gyro.oracle import layer_ranks             # noqa: E402
from fbs_gyro.peel import peel_layers, peel_reference  # noqa: E402

rng = np.random.default_rng(20261207)
runs, bad = Counter(), Counter()
for trial in range(600):
    d = 1 + trial % 6
    n = int(rng.integers(1, 1500))
    grid = [None, 2, 3, 5, 20, 1000][(trial // 6) % 6]
    X = rng.random((n, d))
    if grid:
        X = np.floor(X * grid) / grid
    if trial % 5 == 0 and n > 3:
        X[: n // 3] = X[rng.integers(0, n, n // 3)]   # many exact duplicates
    key = (d, "ties" if grid else "no ties")
    runs[key] += 1
    L = peel_layers(X)
    ok = (L == peel_reference(X)).all() and (d != 2 or (L == layer_ranks(X)).all())
    bad[key] += not ok
print("| d | ties | inputs | mismatches |\n|---|---|---|---|")
for k in sorted(runs):
    print(f"| {k[0]} | {k[1]} | {runs[k]} | {bad[k]} |")
print(f"\ntotal inputs {sum(runs.values())}, mismatches {sum(bad.values())}")
