#!/usr/bin/env python3
"""Finite check of the layered min-swap theorem, n <= 8.

The statement is proved in the README ("Min-swap line and the two targets")
and recorded against the old sketch in docs/MAPPING.md. This script checks
the proved counts. It does not prove them.

Setting: reference ranking rs = rows by descending score (ties by row id);
layers l(i) from the vendored PrymGyroSort `execute_gyro_rank` (cross-checked
against the independent O(n^2) oracle). Moves are adjacent swaps.

  T_layers: min #swaps from rs to any ranking whose layer sequence is
    non-decreasing = #{pairs i before j in rs : l(i) > l(j)}; a stable sort of rs
    by layer attains it.
  T_front:  min #swaps from rs to any ranking with every rank-1 row ahead
    of every other row = #{pairs i before j in rs : l(i) > 1 and l(j) = 1}; a stable
    partition attains it.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fbs_gyro import gyro_lanes                                   # noqa: E402
from fbs_gyro.bruteforce import bfs_min_adjacent_swaps            # noqa: E402
from fbs_gyro.fbs import kemeny_inversions                        # noqa: E402
from fbs_gyro.oracle import layer_ranks                           # noqa: E402


def run(trials: int, max_n: int, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    stats = {"instances": 0, "layers_ok": 0, "front_ok": 0, "stable_ok": 0, "max_dist": 0,
             "failures": []}
    for n in range(2, max_n + 1):
        for t in range(trials):
            ties = t % 2 == 1
            X = rng.random((n, 2))
            if ties:
                X = np.floor(X * 3) / 3
            X = np.ascontiguousarray(X)
            score = rng.random(n)
            lay, _ = gyro_lanes.execute_gyro_rank("prymgyrosort", X)
            assert (lay == layer_ranks(X)).all()
            L = lay.tolist()
            rs = sorted(range(n), key=lambda i: (-score[i], i))
            pred_layers = sum(L[rs[a]] > L[rs[b]] for a in range(n) for b in range(a + 1, n))
            pred_front = sum(L[rs[a]] > 1 and L[rs[b]] == 1 for a in range(n) for b in range(a + 1, n))
            d_layers, _ = bfs_min_adjacent_swaps(
                rs, lambda p: all(L[p[k]] <= L[p[k + 1]] for k in range(n - 1)))
            d_front, _ = bfs_min_adjacent_swaps(
                rs, lambda p: all(not (L[p[k]] > 1 and L[p[k + 1]] == 1) for k in range(n - 1)))
            stable = sorted(rs, key=lambda i: L[i])        # Python sort is stable
            stats["instances"] += 1
            stats["layers_ok"] += d_layers == pred_layers
            stats["front_ok"] += d_front == pred_front
            stats["stable_ok"] += kemeny_inversions(rs, stable) == pred_layers
            stats["max_dist"] = max(stats["max_dist"], d_layers)
            if d_layers != pred_layers or d_front != pred_front:
                stats["failures"].append((n, t, d_layers, pred_layers, d_front, pred_front))
    return stats


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=200)
    ap.add_argument("--max-n", type=int, default=8)
    ap.add_argument("--seed", type=int, default=2026)
    a = ap.parse_args()
    s = run(a.trials, a.max_n, a.seed)
    print(f"instances={s['instances']} (n=2..{a.max_n}, {a.trials} per n, half with ties)")
    print(f"layers: BFS min == predicted on {s['layers_ok']}/{s['instances']}")
    print(f"front:  BFS min == predicted on {s['front_ok']}/{s['instances']}")
    print(f"stable sort by layer attains predicted count on {s['stable_ok']}/{s['instances']}")
    print(f"largest BFS distance seen: {s['max_dist']}")
    print("failures:", s["failures"] or "none")
    ok = s["layers_ok"] == s["front_ok"] == s["stable_ok"] == s["instances"]
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
