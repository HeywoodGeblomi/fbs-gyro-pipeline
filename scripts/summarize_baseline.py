#!/usr/bin/env python3
"""Phase 3: per-dataset, per-lane distribution statistics -> baseline/stats.csv + BASELINE.md."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
WALL = {"fbs": "fbs_wall_s", "gyrorank": "gyrorank_wall_s", "prymgyrosort": "prym_wall_s",
        "pipeline (total)": "pipeline_wall_s"}
EXACT = ["fbs_k_star", "fbs_swaps", "fbs_delta0", "fbs_delta_star", "fbs_kemeny_inversions",
         "fbs_identity_sha256", "gyrorank_identity_sha256", "prym_identity_sha256",
         "gyrorank_dom_sha256", "prym_dom_sha256", "gyrorank_front_sha256", "prym_front_sha256",
         "gyrorank_layers", "prym_layers", "gyrorank_front_size", "prym_front_size", "rank_disagreements"]


def describe(x: np.ndarray) -> dict:
    q25, med, q75 = np.percentile(x, [25, 50, 75])
    return {"count": len(x), "mean": x.mean(), "std": x.std(ddof=1), "var": x.var(ddof=1),
            "min": x.min(), "max": x.max(), "median": med, "q25": q25, "q75": q75, "iqr": q75 - q25,
            "skew": stats.skew(x, bias=False), "excess_kurtosis": stats.kurtosis(x, bias=False)}


def hist(x: np.ndarray, bins: int = 8) -> str:
    c, e = np.histogram(x, bins=bins)
    return " ".join(f"[{e[i]:.4g},{e[i + 1]:.4g}):{c[i]}" for i in range(bins))


def shape_note(d: dict) -> str:
    s = d["skew"]
    side = "right-skewed" if s > 0.5 else "left-skewed" if s < -0.5 else "roughly symmetric"
    tail = ", heavy-tailed" if d["excess_kurtosis"] > 3 else ""
    return f"{side}{tail}"


def main(bdir: Path = ROOT / "baseline") -> int:
    rows = list(csv.DictReader(open(bdir / "runs.csv")))
    spec = json.loads((ROOT / "baseline" / "datasets.json").read_text())
    host = json.loads((bdir / "host.json").read_text())
    names = [d["name"] for d in spec["datasets"]]
    out_rows, md_stats, md_hist, md_exact = [], [], [], []
    all_exact_ok = True
    for name in names:
        rs = [r for r in rows if r["dataset"] == name]
        for lane, col in WALL.items():
            x = np.array([float(r[col]) for r in rs])
            d = describe(x)
            out_rows.append({"dataset": name, "n": rs[0]["n"], "lane": lane, "metric": "wall_s",
                             **{k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in d.items()},
                             "shape": shape_note(d)})
            unit, f = ("s", 1.0) if lane in ("fbs", "pipeline (total)") else ("ms", 1e3)
            md_stats.append(f"| {name} | {lane} | {unit} | {f * d['mean']:.4g} | {f * d['std']:.3g} | "
                            f"{f * f * d['var']:.3g} | {f * d['min']:.4g} | {f * d['median']:.4g} | "
                            f"{f * d['max']:.4g} | {f * d['iqr']:.3g} | {d['skew']:.2f} | {shape_note(d)} |")
            md_hist.append(f"- **{name} / {lane}** (s): {hist(x)}")
        for col in EXACT:
            vals = {r[col] for r in rs}
            ok = len(vals) == 1
            all_exact_ok &= ok
            v = next(iter(vals)) if ok else f"{len(vals)} distinct values"
            if col.endswith("sha256") and ok:
                v = f"`{v[:16]}…`"
            md_exact.append(f"| {name} | {col} | {v} | {'0 (exact)' if ok else '**NONZERO — FLAG**'} |")
            if not col.endswith("sha256"):
                xs = np.array([float(r[col]) for r in rs])
                out_rows.append({"dataset": name, "n": rs[0]["n"], "lane": col.split("_")[0],
                                 "metric": col, "count": len(xs), "mean": f"{xs.mean():.10g}",
                                 "std": f"{xs.std(ddof=1):.3g}", "var": f"{xs.var(ddof=1):.3g}",
                                 "min": xs.min(), "max": xs.max(), "median": np.median(xs),
                                 "q25": "", "q75": "", "iqr": "", "skew": "", "excess_kurtosis": "",
                                 "shape": "deterministic" if ok else "VARIES"})
    with open(bdir / "stats.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out_rows[0].keys()), lineterminator="\n")
        w.writeheader(); w.writerows(out_rows)
    outl = []
    for name in names:
        rs = [r for r in rows if r["dataset"] == name]
        for lane, col in WALL.items():
            x = np.array([float(r[col]) for r in rs])
            q25, q75 = np.percentile(x, [25, 75])
            for r in rs:
                if float(r[col]) > q75 + 3 * (q75 - q25):
                    outl.append(f"- **{name} / {lane}, run {r['run']}:** {float(r[col]):.4g} s "
                                f"(median {np.median(x):.4g} s, Q3 + 3·IQR = {q75 + 3 * (q75 - q25):.4g} s)")
    inp_ok = all(r["input_unchanged"] == "True" for r in rows)
    ks = {r["dataset"]: r for r in rows}
    L = ["# Baseline (Phase 3)", "",
         f"- **Frozen policy:** `policy-v1-frozen` (commit `b29263c3569df53f9ef83904fe6d2c57294b22ec`).",
         f"- **Datasets:** `baseline/datasets.json`. Family `{spec['family']}`, ψ = {spec['psi']}. Seeds and data sha256 are pinned there. Data is regenerated from the seeds and the hash is checked before every run. The arrays themselves are not committed.",
         f"- **Runs:** {host['runs_per_dataset']} per dataset. Host: {host['platform']}, Python {host['python']}, numpy {host['numpy']}, {host['cpus']} CPUs.",
         "- **Per-run log:** `baseline/runs.csv`, one row per run.",
         "- **Stats:** `baseline/stats.csv`.",
         "- **Full outputs:** `baseline/arrays/<dataset>.csv` (row_id, FBS position, layer ranks and dom counts for both lanes). One file per distinct output; all runs share one, see below.", "",
         "## Determinism (expected variance exactly 0)", "",
         "K\\*, the swap count, Δ0/Δ\\*, the FBS output permutation, and both lanes' layer assignments, dom counts and fronts are deterministic functions of the frozen data and the frozen policy. Their variance across runs must be exactly 0.", "",
         f"**Verified: {'yes, every one of these is identical across all runs' if all_exact_ok else 'NO, see the flagged rows'}.** Input bytes unchanged after every run: {inp_ok}.", "",
         "| dataset | quantity | value (all runs) | variance |", "|---|---|---|---|", *md_exact, "",
         "## Wall-clock distributions (the only non-deterministic quantity)", "",
         "The FBS lane is timed inside its worker process, and the C++ lanes inside their threads. The lanes run concurrently. `pipeline (total)` includes process start-up and the merge. std and var use ddof = 1. Skew is the bias-corrected sample skewness.", "",
         "| dataset | lane | unit | mean | std | var | min | median | max | IQR | skew | shape |",
         "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|", *md_stats, "",
         "### Histograms (8 equal-width bins, seconds: `[lo,hi):count`)", "", *md_hist, "",
         "## Flagged wall-clock outliers (kept, not removed)", "",
         *(outl or ["- none"]), "",
         "Outliers are kept in every statistic. Their causes are not established. Outputs were bit-identical on every run, so they are timing noise on the host. They inflate the mean and std, so the median, IQR and the rank-based Mann–Whitney U in `compare_to_baseline.py` are the robust summaries.", "",
         "**Notes:**",
         "- With 20 samples, skew and kurtosis are rough.",
         "- The C++ lanes run in milliseconds, so OS scheduling noise is a large fraction of their time.",
         "- These are numbers from one host. Compare candidates on the same host with `scripts/compare_to_baseline.py`.", ""]
    (bdir / "BASELINE.md").write_text("\n".join(L))
    print("exact quantities deterministic:", all_exact_ok)
    return 0 if all_exact_ok else 1


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "baseline"))
