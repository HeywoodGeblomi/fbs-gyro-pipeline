#!/usr/bin/env python3
"""Exact validation of fast BrokenLocks and the 231 certificate.

Part 1: the 1,400 n<=8 cases of docs/analysis/locktax/lock_tax.py (same RNG: seed 2026,
n=2..8, 200 per n, odd t = ties) x its 6 orders, built exactly as lock_tax.run() does.
Part 2: 200 random cases, n up to 2000, d=2..5, heavy ties and injected duplicates.
Part 3: 400 random small cases (n<=10, d=1..5) against the exact subset DP.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "docs/analysis/locktax"))
import lock_tax                                                     # noqa: E402
from fbs_gyro import gyro_lanes                                     # noqa: E402
from fbs_gyro.fbs import fair_bubble_sort                           # noqa: E402
from fbs_gyro.layer_gate import (dist_to_extensions, gate_layer,    # noqa: E402
                                 has_sandwich, lock_split)
from fbs_gyro.machine import run_machine                            # noqa: E402
from fbs_gyro.oracle import layer_ranks                             # noqa: E402
from fbs_gyro.peel import peel_layers                               # noqa: E402
from fbs_gyro import lock_cert as locks                              # noqa: E402

ORDERS = ["score", "fbs", "front_first", "gyro_sort", "gyro_sort_legacy", "prym_gate"]


def suite_orders(X, score, psi="0.9"):
    n = len(X)
    L = layer_ranks(X).tolist()
    lay_g, _ = gyro_lanes.execute_gyro_rank("gyrorank", X)
    lay_gl, _ = gyro_lanes.execute_gyro_rank("gyrorank_legacy", X)
    rs = sorted(range(n), key=lambda i: (-score[i], i))
    data = np.column_stack([X, score])
    return {
        "score": rs,
        "fbs": list(fair_bubble_sort(score.tolist(), X[:, 0].tolist(), psi).order),
        "front_first": list(run_machine(data, psi).order),
        "gyro_sort": gate_layer(rs, lay_g.tolist()),
        "gyro_sort_legacy": gate_layer(rs, lay_gl.tolist()),
        "prym_gate": gate_layer(rs, L),
    }


def part1():
    st = {m: dict(pairs=0, broken_mm=0, cert_vs_dp_mm=0, cert_vs_sandwich_mm=0,
                  n231_mm=0, certified=0, tax_pos=0) for m in ORDERS}
    for n, t, X, score in lock_tax.cases(200, 8, 2026):
        less = None
        for m, sigma in suite_orders(X, score).items():
            s = st[m]
            s["pairs"] += 1
            bl_fast = locks.broken_locks(X, sigma)
            bl_brute = locks.broken_brute(X, sigma)
            bl_repo, _ = lock_split(sigma, X, layer_ranks(X).tolist())
            s["broken_mm"] += not (bl_fast == bl_brute == bl_repo)
            c = locks.certify(X, sigma)
            dL = dist_to_extensions(sigma, X)
            s["cert_vs_dp_mm"] += c["certified"] != (dL == bl_brute)
            s["cert_vs_sandwich_mm"] += c["certified"] != (not has_sandwich(sigma, X))
            s["n231_mm"] += (c["n231"] != locks.n231_brute(X, sigma)) or (c["broken"] != bl_brute)
            s["certified"] += c["certified"]
            s["tax_pos"] += dL > bl_brute
    return st


def rand_points(rng, n, d):
    kind = rng.integers(0, 4)
    if kind == 0:
        X = rng.random((n, d))
    else:
        q = int(rng.choice([2, 3, 4, 6, 10]))
        X = np.floor(rng.random((n, d)) * q) / q
    if rng.random() < 0.7 and n > 2:               # inject exact duplicates
        k = int(rng.integers(1, max(2, n // 4)))
        src = rng.integers(0, n, size=k)
        dst = rng.integers(0, n, size=k)
        X[dst] = X[src]
    return X, int(kind)


def rand_orders(rng, X):
    n = len(X)
    L = peel_layers(X)
    sc = rng.random(n)
    rs = list(np.argsort(-sc, kind="stable"))
    gate = gate_layer(rs, L.tolist())
    near = list(gate)
    for _ in range(int(rng.integers(1, 6))):       # a few random adjacent swaps
        i = int(rng.integers(0, n - 1)); near[i], near[i + 1] = near[i + 1], near[i]
    return {"random": list(rng.permutation(n)), "gate": gate, "near_gate": near,
            "reverse_gate": gate[::-1]}


def part2(ncases=200, seed=77):
    rng = np.random.default_rng(seed)
    st = dict(cases=0, pairs=0, broken_mm=0, scores_mm=0, n231_mm=0, cert_mm=0,
              certified=0, max_n=0, by_d={})
    for c in range(ncases):
        d = 2 + c % 4
        n = int(rng.integers(2, 2001)) if c % 5 else int(rng.integers(1500, 2001))
        X, kind = rand_points(rng, n, d)
        st["cases"] += 1; st["max_n"] = max(st["max_n"], n)
        st["by_d"][d] = st["by_d"].get(d, 0) + 1
        for name, sigma in rand_orders(rng, X).items():
            st["pairs"] += 1
            b = locks.broken_brute(X, sigma)
            st["broken_mm"] += locks.broken_locks(X, sigma) != b
            sc, b2 = locks.tournament_scores(X, sigma)
            st["scores_mm"] += (not np.array_equal(sc, locks.scores_brute(X, sigma))) or b2 != b
            cc = locks.certify(X, sigma)
            nb = locks.n231_brute(X, sigma)
            st["n231_mm"] += cc["n231"] != nb
            st["cert_mm"] += cc["certified"] != (nb == 0)
            st["certified"] += cc["certified"]
    return st


def part3(ncases=400, seed=5):
    rng = np.random.default_rng(seed)
    st = dict(pairs=0, mm=0, certified=0)
    for c in range(ncases):
        n = int(rng.integers(2, 11)); d = 1 + c % 5
        X, _ = rand_points(rng, n, d)
        for sigma in [list(rng.permutation(n)), list(rng.permutation(n))]:
            # exact d(sigma, L(P)) by subset DP for general d
            D = locks.dom_matrix(X)
            less = D.tolist()
            tax = lock_tax.tax_generic(sigma, less)
            cc = locks.certify(X, sigma)
            st["pairs"] += 1
            st["mm"] += cc["certified"] != (tax == 0)
            st["mm"] += cc["broken"] != locks.broken_brute(X, sigma)
            st["certified"] += cc["certified"]
    return st


if __name__ == "__main__":
    t0 = time.time()
    res = {"part1_n_le_8_suite": part1()}
    res["part2_random_n_le_2000"] = part2()
    res["part3_small_general_d_vs_dp"] = part3()
    res["seconds"] = round(time.time() - t0, 1)
    print(json.dumps(res, indent=1))
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "validate.json").write_text(json.dumps(res, indent=1))
