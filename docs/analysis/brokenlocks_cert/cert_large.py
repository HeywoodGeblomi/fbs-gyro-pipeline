#!/usr/bin/env python3
"""231-certificate share per order at large n.

Generator (same RNG calls as lock_tax.cases, at large n): rng = default_rng(seed);
X = rng.random((n, d)); ties variant: X = floor(3 X) / 3; score = rng.random(n).
d = 2 orders: score, fbs, front_first, gyro_sort, gyro_sort_legacy, prym_gate (built as in
lock_tax.run, with gate_layer_fast and peel_layers for speed; identical results).
d = 3 orders: score, fbs (attr = column 0), front_first_3d (derived: run_machine's rules
R1-R3 with the 3-D peel front), prym_gate_3d (gate of score order by the 3-D peel).
GyroRank lanes are 2-D only, so they are not run at d = 3.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
from fbs_gyro import gyro_lanes                                     # noqa: E402
from fbs_gyro.fbs import fair_bubble_sort                           # noqa: E402
from fbs_gyro.layer_gate import gate_layer_fast                     # noqa: E402
from fbs_gyro.machine import run_machine                            # noqa: E402
from fbs_gyro.peel import peel_layers                               # noqa: E402
from fbs_gyro import lock_cert as locks                              # noqa: E402


def gen(n, d, seed, ties):
    rng = np.random.default_rng(seed)
    X = rng.random((n, d))
    if ties:
        X = np.floor(X * 3) / 3
    return np.ascontiguousarray(X), rng.random(n)


def orders(X, score, psi="0.9"):
    n, d = X.shape
    rs = np.lexsort((np.arange(n), -score))          # desc score, ties by id
    L = peel_layers(X)
    out = {"score": rs}
    fb = fair_bubble_sort(score.tolist(), X[:, 0].tolist(), psi)
    out["fbs"] = np.asarray(fb.order)
    info = {"fbs_k_star": fb.k_star}
    if d == 2:
        mr = run_machine(np.column_stack([X, score]), psi)
        out["front_first"] = np.asarray(mr.order)
        info["front_first_k_star"] = mr.k_star
        lay_g, _ = gyro_lanes.execute_gyro_rank("gyrorank", X)
        lay_gl, _ = gyro_lanes.execute_gyro_rank("gyrorank_legacy", X)
        out["gyro_sort"] = gate_layer_fast(rs, lay_g)
        out["gyro_sort_legacy"] = gate_layer_fast(rs, lay_gl)
        out["prym_gate"] = gate_layer_fast(rs, L)
        info["gyro_layers_differ"] = int((lay_g != L).sum())
        info["gyro_legacy_layers_differ"] = int((lay_gl != L).sum())
    else:
        front = L[rs] == 1
        fids, rest = rs[front], rs[~front]
        res = fair_bubble_sort(score[rest].tolist(), X[rest, 0].tolist(), psi)
        out["front_first_3d"] = np.concatenate([fids, rest[np.asarray(res.order, dtype=np.int64)]])
        info["front_first_3d_k_star"] = res.k_star
        out["prym_gate_3d"] = gate_layer_fast(rs, L)
    for k, v in out.items():
        v = np.asarray(v, dtype=np.int64)
        assert np.array_equal(np.sort(v), np.arange(n)), k
        out[k] = v
    return out, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10**6)
    ap.add_argument("--d", type=int, default=2)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--out", default=str(HERE / "results"))
    a = ap.parse_args()
    rows = []
    outp = Path(a.out) / f"cert_large_n{a.n}_d{a.d}.json"
    for seed in a.seeds:
        for ties in (False, True):
            t0 = time.time()
            X, score = gen(a.n, a.d, seed, ties)
            R = locks.dense_ranks(X)
            ords, info = orders(X, score)
            tg = time.time() - t0
            for name, sigma in ords.items():
                t1 = time.time()
                c = locks.certify(X, sigma, R)
                bl = locks.broken_locks(X, sigma, R)
                assert bl == c["broken"], (name, bl, c["broken"])
                rows.append({"n": a.n, "d": a.d, "seed": seed, "ties": ties, "order": name,
                             "certified": c["certified"], "broken": c["broken"],
                             "n231": c["n231"], "sec": round(time.time() - t1, 2)})
                print(json.dumps(rows[-1]), flush=True)
            rows.append({"n": a.n, "d": a.d, "seed": seed, "ties": ties, "info": info,
                         "gen_orders_sec": round(tg, 1), "load": os.getloadavg()})
            print(json.dumps(rows[-1]), flush=True)
            outp.write_text(json.dumps(rows, indent=0))


if __name__ == "__main__":
    main()
