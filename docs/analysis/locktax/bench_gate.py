#!/usr/bin/env python3
"""Timing of gate_Layer and d(sigma, Layer(P)) at large n, given layers.

Layers come from PrymGyroSort `exact_rank_2d_fenwick` (C++, O(n log n), 2-D only);
the O(n^2) numpy oracle is timed at the smaller sizes for comparison. sigma is the
score order rs (descending score, ties by row id). Each Fenwick distance is
cross-checked against the repo's merge-sort count on the layer sequence, and the
gate is checked to be in Layer(P) at distance d from sigma.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fbs_gyro import gyro_lanes                                  # noqa: E402
from fbs_gyro.fbs import count_discordant_mergesort, kemeny_inversions  # noqa: E402
from fbs_gyro.layer_gate import gate_layer, layer_distance       # noqa: E402
from fbs_gyro.oracle import layer_ranks                          # noqa: E402


def best_of(f, reps):
    best, out = float("inf"), None
    for _ in range(reps):
        t0 = time.perf_counter()
        out = f()
        best = min(best, time.perf_counter() - t0)
    return best, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", default="10000,100000")
    ap.add_argument("--oracle-max", type=int, default=10000)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    print("| n | ties | #layers | layers: Prym C++ (s) | layers: oracle O(n^2) (s) | "
          "gate (s) | d Fenwick (s) | d(σ,Layer(P)) | merge-sort check | gate check |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for n in map(int, a.sizes.split(",")):
        for ties in (False, True):
            X = rng.random((n, 2))
            if ties:
                X = np.floor(X * 50) / 50
            X = np.ascontiguousarray(X)
            score = rng.random(n)
            t_lay, (lay, _) = best_of(lambda: gyro_lanes.exact_rank_2d_fenwick("prymgyrosort", X), a.reps)
            if n <= a.oracle_max:
                t_or, lo = best_of(lambda: layer_ranks(X), 1)
                assert (lo == lay).all()
                t_or = f"{t_or:.3f}"
            else:
                t_or = "skipped"
            L = lay.tolist()
            rs = sorted(range(n), key=lambda i: (-score[i], i))
            t_g, g = best_of(lambda: gate_layer(rs, L), a.reps)
            t_d, d = best_of(lambda: layer_distance(rs, L), a.reps)
            ms = count_discordant_mergesort([L[i] for i in rs])
            gl = [L[i] for i in g]
            gate_ok = all(gl[k] <= gl[k + 1] for k in range(n - 1)) and kemeny_inversions(rs, g) == d
            print(f"| {n:,} | {'yes' if ties else 'no'} | {int(lay.max())} | {t_lay:.4f} | {t_or} | "
                  f"{t_g:.4f} | {t_d:.4f} | {d:,} | {'ok' if ms == d else 'MISMATCH'} | "
                  f"{'ok' if gate_ok else 'FAIL'} |")


if __name__ == "__main__":
    main()
