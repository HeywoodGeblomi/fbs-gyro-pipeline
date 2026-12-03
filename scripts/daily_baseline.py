#!/usr/bin/env python3
"""Daily one-shot re-measurement of the frozen policy-v1 pipeline.

Read-only against the freeze: does not import or change fbs_gyro/fbs.py's
swap loop, and does not edit policy/. The min-swap meter is computed here as a
side calculation; it is not wired into the pipeline (Phase 4 candidate).

Usage:
  make && python3 scripts/daily_baseline.py
  python3 scripts/daily_baseline.py --out-dir results/daily

Exit 1 if K* or a layer/output hash disagrees with baseline/ (Phase 3 frozen
baseline). Timing outliers are flagged only. The min-swap meter is compared to
the previous day's results/daily/*.json (not to K*); a change is a flag, not a
failure. K* is shown next to it as information only. A first run with no prior
day is reported as 'no prior'.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Iterable, Sequence
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from experiments.datasets import make_dataset  # noqa: E402
from fbs_gyro.hashing import array_sha256  # noqa: E402
from fbs_gyro.pipeline import run_pipeline  # noqa: E402

ET = ZoneInfo("America/New_York")
LANES = ("fbs", "gyrorank", "prymgyrosort")
LANE_COL = {"fbs": "fbs_wall_s", "gyrorank": "gyrorank_wall_s", "prymgyrosort": "prym_wall_s"}
OUTLIER_MULT = 3


# ---------------------------------------------------------------------------
# Min-swap meter (read-only, script-local). Not a substitute for K*.
# ---------------------------------------------------------------------------

def label_inversions(order: Sequence[int], labels: Sequence[int]) -> int:
    """Number of pairs a before b in `order` with labels[order[a]] > labels[order[b]].

    Fenwick over dense labels, O(n log L). This is the layer-order distance
    from `order` (typically rs) to a non-decreasing layer sequence.
    """
    labs = [int(labels[i]) for i in order]
    if not labs:
        return 0
    uniq = sorted(set(labs))
    rank = {v: i + 1 for i, v in enumerate(uniq)}  # 1-based
    m = len(uniq)
    bit = [0] * (m + 1)

    def add(i: int) -> None:
        while i <= m:
            bit[i] += 1
            i += i & -i

    def prefix(i: int) -> int:
        s = 0
        while i > 0:
            s += bit[i]
            i -= i & -i
        return s

    inv = 0
    seen = 0
    for lab in labs:
        r = rank[lab]
        inv += seen - prefix(r)  # earlier labels strictly greater than lab
        add(r)
        seen += 1
    return inv


def reference_order(score: Sequence[float]) -> list[int]:
    """rs: descending score, ties broken by ascending row id (same as FBS)."""
    return sorted(range(len(score)), key=lambda i: (-score[i], i))


# ---------------------------------------------------------------------------
# Baseline
# ---------------------------------------------------------------------------

def load_baseline(runs_csv: Path) -> dict:
    """One frozen record per dataset: deterministic fields + per-lane medians."""
    rows = list(csv.DictReader(runs_csv.open()))
    by = defaultdict(list)
    for r in rows:
        by[r["dataset"]].append(r)
    out = {}
    for name, rs in by.items():
        first = rs[0]
        det = {}
        for key in ("fbs_k_star", "fbs_swaps", "fbs_identity_sha256",
                    "gyrorank_identity_sha256", "prym_identity_sha256"):
            vals = {r[key] for r in rs}
            if len(vals) != 1:
                raise ValueError(f"baseline {name}.{key} is not deterministic: {vals}")
            det[key] = first[key]
        medians = {
            lane: statistics.median(float(r[LANE_COL[lane]]) for r in rs)
            for lane in LANES
        }
        out[name] = {
            "n": int(first["n"]),
            "deterministic": det,
            "median_wall_s": medians,
            "runs": len(rs),
        }
    return out


def load_spec(path: Path) -> dict:
    return json.loads(path.read_text())



def prior_daily_json(out_dir: Path | None, before_date: str) -> Path | None:
    """Latest results/daily/YYYY-MM-DD.json with a date strictly before before_date."""
    if out_dir is None or not Path(out_dir).is_dir():
        return None
    best = None
    for p in Path(out_dir).glob("*.json"):
        try:
            datetime.strptime(p.stem, "%Y-%m-%d")
        except ValueError:
            continue
        if p.stem < before_date and (best is None or p.stem > best.stem):
            best = p
    return best


def prior_minswaps(path: Path | None) -> dict[str, int] | None:
    """Map dataset name -> min-swap count from a prior daily JSON, or None."""
    if path is None or not path.is_file():
        return None
    data = json.loads(path.read_text())
    rows = data.get("datasets") or []
    if not rows:
        return None
    return {r["dataset"]: int(r["minswap"]) for r in rows if "minswap" in r and "dataset" in r}


def minswap_vs_prior(today: int, prior: int | None) -> dict:
    """Compare today's min-swap count to the previous day's. Not compared to K*."""
    if prior is None:
        return {"prior": None, "status": "no prior", "changed": False}
    if today == prior:
        return {"prior": prior, "status": "match", "changed": False}
    return {"prior": prior, "status": f"**CHANGED** (was {prior})", "changed": True}


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------

def is_timing_outlier(seconds: float, baseline_median: float) -> bool:
    """True iff this run is slower than OUTLIER_MULT × the frozen median."""
    return seconds > OUTLIER_MULT * baseline_median


def means_excluding_outliers(values_and_flags: Iterable[tuple[float, bool]]) -> float | None:
    kept = [v for v, outlier in values_and_flags if not outlier]
    return (sum(kept) / len(kept)) if kept else None


def compare_run(name: str, n: int, res, baseline_entry: dict, psi) -> dict:
    f, g, p = res.fbs, res.gyrorank, res.prymgyrosort
    score = res.merged["score"]
    rs = reference_order(score)
    minswap = label_inversions(rs, p["ranks"])
    k_star = int(f["k_star"])
    det = baseline_entry["deterministic"]
    mismatches = []
    if str(k_star) != str(det["fbs_k_star"]):
        mismatches.append(f"K* {k_star} != baseline {det['fbs_k_star']}")
    if str(f["swaps"]) != str(det["fbs_swaps"]):
        mismatches.append(f"swaps {f['swaps']} != baseline {det['fbs_swaps']}")
    if f["identity_sha256"] != det["fbs_identity_sha256"]:
        mismatches.append("fbs output hash mismatch")
    layer_match = {}
    for lane, key in (("gyrorank", "gyrorank_identity_sha256"),
                      ("prymgyrosort", "prym_identity_sha256")):
        got = (g if lane == "gyrorank" else p)["identity_sha256"]
        ok = got == det[key]
        layer_match[lane] = ok
        if not ok:
            mismatches.append(f"{lane} layer hash mismatch")

    walls = {"fbs": float(f["wall_s"]), "gyrorank": float(g["wall_s"]),
             "prymgyrosort": float(p["wall_s"])}
    outliers = {lane: is_timing_outlier(walls[lane], baseline_entry["median_wall_s"][lane])
                for lane in LANES}
    return {
        "dataset": name,
        "n": n,
        "k_star": k_star,
        "k_star_baseline": int(det["fbs_k_star"]),
        "k_star_match": str(k_star) == str(det["fbs_k_star"]),
        "swaps": int(f["swaps"]),
        "fbs_identity_sha256": f["identity_sha256"],
        "gyrorank_identity_sha256": g["identity_sha256"],
        "prym_identity_sha256": p["identity_sha256"],
        "layer_hash_match": layer_match,
        "wall_s": walls,
        "baseline_median_s": dict(baseline_entry["median_wall_s"]),
        "timing_outlier": outliers,
        "minswap": minswap,
        "mismatches": mismatches,
        "delta0": int(f["delta0"]),
        "delta_star": int(f["delta_star"]),
        "input_unchanged": res.input_sha256_before == res.input_sha256_after,
    }


def attach_minswap_prior(rows: list[dict], priors: dict[str, int] | None) -> None:
    """Fill vs-prior fields on each row. Mutates rows in place."""
    for r in rows:
        prior = None if priors is None else priors.get(r["dataset"])
        info = minswap_vs_prior(int(r["minswap"]), prior)
        r["minswap_prior"] = info["prior"]
        r["minswap_vs_prior"] = info["status"]
        r["minswap_changed"] = info["changed"]


def fmt_time(seconds: float, lane: str) -> str:
    if lane == "fbs":
        return f"{seconds:.3f}s"
    return f"{1000 * seconds:.2f}ms"


def render_card(date_et: str, rows: list[dict], means: dict) -> str:
    table = [
        "| dataset | n | K* | vs baseline | layers G/P | FBS | GyroRank | Prym | outliers | min-swap | vs prior |",
        "|---|---:|---:|---|---|---:|---:|---:|---|---:|---|",
    ]
    alerts = []
    for r in rows:
        km = "match" if r["k_star_match"] else "**MISMATCH**"
        lg = "match" if r["layer_hash_match"]["gyrorank"] else "**MISMATCH**"
        lp = "match" if r["layer_hash_match"]["prymgyrosort"] else "**MISMATCH**"
        outs = [lane for lane, flag in r["timing_outlier"].items() if flag]
        out_s = ", ".join(outs) if outs else "none"
        vs_prior = r.get("minswap_vs_prior", "no prior")
        if r["mismatches"]:
            alerts.append(f"- **{r['dataset']} mismatch:** " + "; ".join(r["mismatches"]))
        if r.get("minswap_changed"):
            alerts.append(
                f"- **{r['dataset']} min-swap changed:** {r['minswap']} "
                f"(was {r['minswap_prior']}; K* {r['k_star']} is info only)"
            )
        if outs:
            alerts.append(
                f"- **{r['dataset']} timing outlier:** " +
                ", ".join(
                    f"{lane} {fmt_time(r['wall_s'][lane], lane)} "
                    f"(median {fmt_time(r['baseline_median_s'][lane], lane)}, "
                    f"threshold {fmt_time(OUTLIER_MULT * r['baseline_median_s'][lane], lane)})"
                    for lane in outs
                )
            )
        table.append(
            f"| {r['dataset']} | {r['n']} | {r['k_star']} | {km} | {lg}/{lp} | "
            f"{fmt_time(r['wall_s']['fbs'], 'fbs')} | "
            f"{fmt_time(r['wall_s']['gyrorank'], 'gyrorank')} | "
            f"{fmt_time(r['wall_s']['prymgyrosort'], 'prymgyrosort')} | {out_s} | "
            f"{r['minswap']} | {vs_prior} |"
        )
    mean_parts = []
    for lane in LANES:
        m = means[lane]
        mean_parts.append(f"{lane} {fmt_time(m, lane)}" if m is not None
                          else f"{lane} n/a (all outliers)")
    lines = [f"# Daily baseline — {date_et} (America/New_York)", ""]
    if alerts:
        lines += ["## Flags (mismatches, min-swap changes, and outliers first)", ""] + alerts + [""]
    elif any(r.get("minswap_vs_prior") == "no prior" for r in rows):
        lines += ["No K*/hash mismatches and no timing outliers. Min-swap: no prior day.", ""]
    else:
        lines += ["No K*/hash mismatches, no min-swap changes vs the previous day, and no timing outliers.", ""]
    lines += [
        "Frozen policy-v1, one run per Phase 3 dataset. "
        "K* / hashes are compared to `baseline/`. "
        "Min-swap is a read-only layer-order count (Prym labels vs rs), shown with K* as info only; "
        "it is flagged only when today's count differs from the previous day's "
        "`results/daily/*.json` ('no prior' on the first run). "
        f"A lane is a timing outlier if it exceeds {OUTLIER_MULT}× the frozen baseline median.",
        "",
        *table,
        "",
        "Means of today's non-outlier lane times (outliers excluded):",
        "- " + "; ".join(mean_parts),
        "",
    ]
    return "\n".join(lines)


def run_daily(root: Path, out_dir: Path | None, now: datetime | None = None) -> tuple[str, dict, int]:
    now = now or datetime.now(ET)
    date_et = now.strftime("%Y-%m-%d")
    spec = load_spec(root / "baseline" / "datasets.json")
    baseline = load_baseline(root / "baseline" / "runs.csv")
    prior_path = prior_daily_json(out_dir, date_et)
    priors = prior_minswaps(prior_path)
    rows = []
    for ds in spec["datasets"]:
        name, n, seed = ds["name"], ds["n"], ds["seed"]
        data = make_dataset(spec["family"], n, seed)
        h = array_sha256(data)
        if h != ds["data_sha256"]:
            raise SystemExit(f"data hash mismatch for {name}: {h} != {ds['data_sha256']}")
        if name not in baseline:
            raise SystemExit(f"{name} missing from baseline/runs.csv")
        res = run_pipeline(data, spec["psi"])
        row = compare_run(name, n, res, baseline[name], spec["psi"])
        rows.append(row)
        print(f"{name}: K*={row['k_star']} match={row['k_star_match']} "
              f"minswap={row['minswap']} wall_fbs={row['wall_s']['fbs']:.3f}s", flush=True)

    attach_minswap_prior(rows, priors)
    means = {
        lane: means_excluding_outliers((r["wall_s"][lane], r["timing_outlier"][lane]) for r in rows)
        for lane in LANES
    }
    card = render_card(date_et, rows, means)
    payload = {
        "date_et": date_et,
        "policy": "policy-v1-frozen",
        "baseline": "baseline/ (Phase 3 frozen runs)",
        "psi": spec["psi"],
        "family": spec["family"],
        "outlier_rule": f">{OUTLIER_MULT}× frozen median",
        "minswap_note": "label inversions on Prym layers from rs; compared to the previous daily JSON, not to K*; a change is a flag, not a failure; K* is info only",
        "minswap_prior_file": None if prior_path is None else str(prior_path.name),
        "datasets": rows,
        "means_s_excluding_outliers": means,
        "exit_nonzero": any(r["mismatches"] for r in rows),
    }
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"{date_et}.md").write_text(card)
        (out_dir / f"{date_et}.json").write_text(json.dumps(payload, indent=1) + "\n")
    rc = 1 if payload["exit_nonzero"] else 0
    return card, payload, rc


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", default=str(ROOT / "results" / "daily"),
                    help="write YYYY-MM-DD.md and .json here; empty string to skip")
    a = ap.parse_args()
    out = Path(a.out_dir) if a.out_dir else None
    card, _, rc = run_daily(ROOT, out)
    print()
    print(card, end="")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
