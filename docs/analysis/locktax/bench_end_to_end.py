#!/usr/bin/env python3
"""End-to-end timing, no precomputed layers: peel(X) + gate_layer + layer_distance.

X ~ U[0,1]^{n x d} (no ties), sigma = rows by descending score (random scores), ties by
row id. Best of --reps for each stage and for the whole chain. d = 2 is timed with the
new peel and with PrymGyroSort's exact_rank_2d_fenwick; d = 3 uses the O(n log^2 n) CDQ
peel; d >= 4 uses the general CDQ peel, O(n log^{d-1} n). Each run checks that the
distance equals the repo's merge-sort count and that the gate is layer-sorted.
"""
from __future__ import annotations

import argparse
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fbs_gyro import gyro_lanes                                  # noqa: E402
from fbs_gyro.fbs import count_discordant_mergesort              # noqa: E402
from fbs_gyro.layer_gate import gate_layer, layer_distance       # noqa: E402
from fbs_gyro.peel import peel_layers                            # noqa: E402


def chain(X, sigma, peel):
    t0 = time.perf_counter()
    L = peel(X)
    t1 = time.perf_counter()
    Ll = L.tolist()
    g = gate_layer(sigma, Ll)
    t2 = time.perf_counter()
    d = layer_distance(sigma, Ll)
    t3 = time.perf_counter()
    return (t1 - t0, t2 - t1, t3 - t2, t3 - t0), L, g, d


def hw():
    model = "?"
    try:
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return f"{model}, {os.cpu_count()} logical CPUs (single-threaded run), Python {platform.python_version()}, {platform.system()} {platform.release()}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", default="10000,100000,1000000")
    ap.add_argument("--dims", default="2,3,4")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--seed", type=int, default=2026)
    a = ap.parse_args()
    print(f"Hardware: {hw()}\n")
    print("| d | n | peel | #layers | peel (s) | gate_layer (s) | layer_distance (s) | end-to-end (s) | checks |")
    print("|---|---|---|---|---|---|---|---|---|")
    prym = lambda X: gyro_lanes.exact_rank_2d_fenwick("prymgyrosort", np.ascontiguousarray(X))[0]
    for d in map(int, a.dims.split(",")):
        for n in map(int, a.sizes.split(",")):
            rng = np.random.default_rng(a.seed + 7 * d + n)
            X = np.ascontiguousarray(rng.random((n, d)))
            score = rng.random(n)
            sigma = np.lexsort((np.arange(n), -score)).tolist()
            peels = [("cdq" if d >= 3 else "sweep", peel_layers)] + ([("prym", prym)] if d == 2 else [])
            for name, peel in peels:
                best = None
                for _ in range(a.reps):
                    t, L, g, dist = chain(X, sigma, peel)
                    best = t if best is None else tuple(min(x, y) for x, y in zip(best, t))
                Ll = L.tolist()
                gl = [Ll[i] for i in g]
                ok = (dist == count_discordant_mergesort([Ll[i] for i in sigma])
                      and all(gl[k] <= gl[k + 1] for k in range(n - 1)))
                print(f"| {d} | {n:,} | {name} | {int(L.max())} | {best[0]:.3f} | {best[1]:.3f} | "
                      f"{best[2]:.3f} | {best[3]:.3f} | {'ok' if ok else 'FAIL'} |", flush=True)


if __name__ == "__main__":
    main()
