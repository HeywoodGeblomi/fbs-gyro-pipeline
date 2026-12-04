#!/usr/bin/env python3
"""Shared FBS speed harness (all speed phases use this file unchanged in spirit).

Datasets: the three public datasets of the teammate (Megatron) alignment run,
variant-C columns (see bench/run_bench.py; sha256 checked on load):
  compas, german_credit, law_school.
Modes:
  nonfront  the front-first machine's non-front segment (FBS input exactly as
            fbs_gyro/machine.py builds it)
  all       plain FBS on all rows (score = col 2, attribute = col 0)
psi = 0.9. Each engine runs `--repeats` times (default 5); the table reports
the median wall-clock, CPU time of this process, K*, swaps, output hash, and
the speedup vs the reference engine measured in the same session (and vs the
committed Phase 1 reference medians when bench/fbs_speed/phase1_reference.csv
exists).

  make && python3 bench/fbs_speed.py --data-dir DIR --engines reference p1_instrumented \
      --out bench/fbs_speed/phase1
"""
from __future__ import annotations

import argparse, csv, json, os, platform, statistics, sys, time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "bench"))
from run_bench import load  # noqa: E402
from fbs_gyro.machine import run_machine  # noqa: E402
from fbs_gyro.fast.engines import all_engines, order_sha256  # noqa: E402

PSI = "0.9"
P1_REF = ROOT / "bench" / "fbs_speed" / "phase1_reference.csv"


def inputs(data_dir: Path):
    """Yield (dataset, mode, score list, attr list, row ids) for every case."""
    for name, d in load(data_dir).items():
        nf = run_machine(d, PSI).nonfront_ids_in
        yield name, "nonfront", [float(d[i, 2]) for i in nf], [float(d[i, 0]) for i in nf], list(nf)
        ids = list(range(len(d)))
        yield name, "all", d[:, 2].tolist(), d[:, 0].tolist(), ids


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--engines", nargs="+", default=["reference"])
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    engines = ["reference"] + [e for e in a.engines if e != "reference"]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    p1 = {}
    if P1_REF.exists():
        for r in csv.DictReader(open(P1_REF)):
            p1[(r["dataset"], r["mode"])] = float(r["wall_s_median"])
    rows = []
    for ds, mode, score, attr, ids in inputs(Path(a.data_dir)):
        ref = None
        for name in engines:
            eng = all_engines()[name]
            walls, cpus, loads, hashes = [], [], [], set()
            for _ in range(a.repeats):
                loads.append(os.getloadavg()[0])
                w0, c0 = time.perf_counter(), time.process_time()
                r = eng.fn(score, attr, PSI)
                walls.append(time.perf_counter() - w0); cpus.append(time.process_time() - c0)
                hashes.add(order_sha256([ids[j] for j in r.order]))
            assert len(hashes) == 1, (ds, mode, name, "non-deterministic output")
            h = hashes.pop()
            row = dict(dataset=ds, mode=mode, n=len(score), engine=name, repeats=a.repeats,
                       wall_s_median=round(statistics.median(walls), 4),
                       wall_s_min=round(min(walls), 4), wall_s_max=round(max(walls), 4),
                       cpu_s_median=round(statistics.median(cpus), 4),
                       loadavg1_median=round(statistics.median(loads), 2),
                       k_star=r.k_star, swaps=r.swaps, delta0=r.delta0, delta_star=r.delta_star,
                       delta_final=r.delta_final, meets_threshold=r.delta_final <= r.delta_star,
                       output_sha256=h, same_policy_claimed=eng.same_policy)
            if name == "reference":
                ref = row
            row["k_star_match"] = row["k_star"] == ref["k_star"] and row["swaps"] == ref["swaps"]
            row["hash_match"] = h == ref["output_sha256"]
            row["speedup_vs_session_ref"] = round(ref["wall_s_median"] / row["wall_s_median"], 2) \
                if row["wall_s_median"] > 0 else ""
            pr = p1.get((ds, mode))
            row["speedup_vs_phase1_ref"] = round(pr / row["wall_s_median"], 2) if pr and row["wall_s_median"] > 0 else ""
            rows.append(row)
            print(json.dumps({k: row[k] for k in ("dataset", "mode", "engine", "wall_s_median", "cpu_s_median",
                                                  "k_star", "swaps", "k_star_match", "hash_match",
                                                  "speedup_vs_session_ref", "loadavg1_median")}), flush=True)
    with open(out / "results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    (out / "host.json").write_text(json.dumps(dict(
        python=platform.python_version(), numpy=np.__version__, cpus=os.cpu_count(),
        machine=platform.machine(), finished=time.strftime("%Y-%m-%d %H:%M:%S %Z")), indent=1) + "\n")
    md = ["| dataset | mode | n | engine | wall s (median of %d) | CPU s | speedup vs ref | K* | swaps | K* match | output-hash match | load avg |" % a.repeats,
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['dataset']} | {r['mode']} | {r['n']} | {r['engine']} | {r['wall_s_median']} | {r['cpu_s_median']} | "
                  f"{r['speedup_vs_session_ref']} | {r['k_star']} | {r['swaps']} | {r['k_star_match']} | {r['hash_match']} | {r['loadavg1_median']} |")
    (out / "table.md").write_text("\n".join(md) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
