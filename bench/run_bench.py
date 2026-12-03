#!/usr/bin/env python3
"""Benchmark the front-first machine on three public datasets.

Datasets and column wiring are the ones used in the teammate alignment run
(fbs-gyro-alignment/align.py, variant C = repo-native shape):
  compas        ProPublica compas-scores-two-years.csv   x=age        y=priors_count      score=decile_score
  german_credit UCI Statlog german.data                  x=age (A13)  y=duration (A2)     score=credit_amount (A5)
  law_school    damtharvey/law-school-dataset mirror     x=ugpa       y=-zfygpa           score=lsat
x is the protected attribute (R4); lower x, y is better for the dominance rank.
Raw files are NOT committed; pass --data-dir and the script checks their sha256.

  make && python3 bench/run_bench.py --data-dir /path/to/data --psi 0.9 --repeats 3
"""
from __future__ import annotations

import argparse, csv, hashlib, json, platform, statistics, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fbs_gyro.machine import run_machine  # noqa: E402

SOURCES = {
    "compas": ("compas-scores-two-years.csv",
               "https://raw.githubusercontent.com/propublica/compas-analysis/master/compas-scores-two-years.csv",
               "c451db85908b2f7fef1d83203bedf6b71ecda0d5af468d82ae62178f91d0cc7d"),
    "german_credit": ("german.data",
                      "https://archive.ics.uci.edu/ml/machine-learning-databases/statlog/german/german.data",
                      "b21f3d81db8071257d5ff1deaeba1fd4303b62712e6fcc9715c7a86202cb5871"),
    "law_school": ("law_dataset.csv",
                   "https://raw.githubusercontent.com/damtharvey/law-school-dataset/main/law_dataset.csv",
                   "76244ae957d224a9cc49464196f53ad621585705418ad3c3cda27a7699471a16"),
}


def load(data_dir: Path):
    out = {}
    for name, (fn, _url, sha) in SOURCES.items():
        p = data_dir / fn
        got = hashlib.sha256(p.read_bytes()).hexdigest()
        if got != sha:
            raise SystemExit(f"{p}: sha256 {got} != expected {sha}")
        if name == "compas":
            c = pd.read_csv(p); x, y, s = c.age, c.priors_count, c.decile_score
        elif name == "german_credit":
            g = pd.read_csv(p, sep=" ", header=None); x, y, s = g[12], g[1], g[4]
        else:
            l = pd.read_csv(p); x, y, s = l.ugpa, -l.zfygpa, l.lsat
        d = np.ascontiguousarray(np.column_stack([x, y, s]), dtype=np.float64)
        d.flags.writeable = False
        out[name] = d
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--psi", default="0.9")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--out-dir", default=str(ROOT / "bench"))
    a = ap.parse_args()
    out_dir = Path(a.out_dir)
    rows, samples = [], {}
    for name, d in load(Path(a.data_dir)).items():
        runs = [run_machine(d, a.psi) for _ in range(a.repeats)]
        r = runs[0]
        for k in ("output_sha256", "front_sha256", "identity_sha256", "k_star"):
            vals = {getattr(x, k) for x in runs}
            assert len(vals) == 1, (name, k, vals)
        med = {st: statistics.median(x.wall_s[st] for x in runs) for st in ("rank", "seal", "fbs")}
        rows.append(dict(
            dataset=name, n=len(d), psi=a.psi, repeats=a.repeats,
            rank_s=round(med["rank"], 4), seal_s=round(med["seal"], 4), fbs_s=round(med["fbs"], 3),
            front_size=len(r.front_ids), nonfront=len(r.nonfront_ids_out), layers=int(r.ranks.max()),
            k_star_nonfront=r.k_star, swaps=r.swaps, delta0=r.delta0, delta_star=r.delta_star,
            delta_final=r.delta_final,
            phi_nonfront=round(r.phi_nonfront, 6) if r.phi_nonfront is not None else "",
            phi_front_info=round(r.phi_front, 6) if r.phi_front is not None else "",
            phi_full_info=round(r.phi_full, 6) if r.phi_full is not None else "",
            front_sha256=r.front_sha256, identity_sha256=r.identity_sha256,
            output_sha256=r.output_sha256))
        F = len(r.front_ids)
        samples[name] = [dict(position=p + 1, row_id=i, layer=int(r.ranks[i]),
                              segment="front" if p < F else "fbs",
                              x=float(d[i, 0]), y=float(d[i, 1]), score=float(d[i, 2]))
                         for p, i in enumerate(r.order[:F + 5])]
        print(json.dumps(rows[-1]), flush=True)
    with open(out_dir / "results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    (out_dir / "samples.json").write_text(json.dumps(samples, indent=1) + "\n")
    (out_dir / "host.json").write_text(json.dumps(dict(
        python=platform.python_version(), numpy=np.__version__, machine=platform.machine(),
        processor=platform.processor(), system=platform.system()), indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
