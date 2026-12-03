#!/usr/bin/env python3
"""Phase 3: run the frozen pipeline R times on the frozen datasets and log every run.

Usage: make && python3 scripts/run_baseline.py [--runs 20] [--out baseline]
A candidate change is measured with the same script into another directory, then
compared with scripts/compare_to_baseline.py.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.datasets import make_dataset        # noqa: E402
from fbs_gyro.hashing import array_sha256            # noqa: E402
from fbs_gyro.pipeline import run_pipeline           # noqa: E402

FIELDS = ["dataset", "n", "run", "fbs_k_star", "fbs_swaps", "fbs_delta0", "fbs_delta_star",
          "fbs_kemeny_inversions", "fbs_wall_s", "gyrorank_wall_s", "prym_wall_s", "pipeline_wall_s",
          "fbs_identity_sha256", "gyrorank_identity_sha256", "prym_identity_sha256",
          "gyrorank_dom_sha256", "prym_dom_sha256",
          "gyrorank_front_sha256", "prym_front_sha256", "gyrorank_layers", "prym_layers",
          "gyrorank_front_size", "prym_front_size", "rank_disagreements", "input_unchanged"]


def load_spec() -> dict:
    return json.loads((ROOT / "baseline" / "datasets.json").read_text())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--out", default=str(ROOT / "baseline"))
    ap.add_argument("--save-arrays", action="store_true")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    spec = load_spec()
    rows, distinct = [], {}
    for ds in spec["datasets"]:
        data = make_dataset(spec["family"], ds["n"], ds["seed"])
        h = array_sha256(data)
        if h != ds["data_sha256"]:
            print(f"data hash mismatch for {ds['name']}: {h} != {ds['data_sha256']}", file=sys.stderr)
            return 2
        for r in range(a.runs):
            t0 = time.perf_counter()
            res = run_pipeline(data, spec["psi"])
            tot = time.perf_counter() - t0
            f, g, p = res.fbs, res.gyrorank, res.prymgyrosort
            row = {"dataset": ds["name"], "n": ds["n"], "run": r + 1,
                   "fbs_k_star": f["k_star"], "fbs_swaps": f["swaps"], "fbs_delta0": f["delta0"],
                   "fbs_delta_star": f["delta_star"], "fbs_kemeny_inversions": f["kemeny_inversions"],
                   "fbs_wall_s": f"{f['wall_s']:.6f}", "gyrorank_wall_s": f"{g['wall_s']:.6f}",
                   "prym_wall_s": f"{p['wall_s']:.6f}", "pipeline_wall_s": f"{tot:.6f}",
                   "fbs_identity_sha256": f["identity_sha256"],
                   "gyrorank_identity_sha256": g["identity_sha256"],
                   "prym_identity_sha256": p["identity_sha256"],
                   "gyrorank_dom_sha256": array_sha256(g["dom"]), "prym_dom_sha256": array_sha256(p["dom"]),
                   "gyrorank_front_sha256": g["front_sha256"], "prym_front_sha256": p["front_sha256"],
                   "gyrorank_layers": g["layers"], "prym_layers": p["layers"],
                   "gyrorank_front_size": g["front_size"], "prym_front_size": p["front_size"],
                   "rank_disagreements": len(res.disagreements),
                   "input_unchanged": res.input_sha256_before == res.input_sha256_after}
            rows.append(row)
            key = (ds["name"], row["fbs_identity_sha256"], row["gyrorank_identity_sha256"],
                   row["prym_identity_sha256"], row["gyrorank_dom_sha256"], row["prym_dom_sha256"])
            if key not in distinct:
                distinct[key] = res.merged
            print(f"{ds['name']:6s} run {r + 1:2d}: fbs {f['wall_s']:.3f}s  G {1e3 * g['wall_s']:.2f}ms  "
                  f"P {1e3 * p['wall_s']:.2f}ms  K*={f['k_star']}", flush=True)
    with open(out / "runs.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n"); w.writeheader(); w.writerows(rows)
    if a.save_arrays:
        adir = out / "arrays"; adir.mkdir(exist_ok=True)
        counts = {}
        for key, merged in distinct.items():
            name = key[0]; counts[name] = counts.get(name, 0) + 1
            suffix = "" if counts[name] == 1 else f"_variant{counts[name]}"
            with open(adir / f"{name}{suffix}.csv", "w", newline="") as fh:
                w = csv.writer(fh, lineterminator="\n")
                cols = ["row_id", "fbs_position", "gyrorank_rank", "gyrorank_dom", "prym_rank", "prym_dom"]
                w.writerow(cols)
                for rec in merged:
                    w.writerow([int(rec[c]) for c in cols])
    (out / "host.json").write_text(json.dumps({
        "platform": platform.platform(), "python": platform.python_version(),
        "numpy": np.__version__, "cpus": os.cpu_count(), "runs_per_dataset": a.runs}, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
