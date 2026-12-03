#!/usr/bin/env python3
"""Phase 4 merge gate: compare a candidate run directory with baseline/.

  python3 scripts/run_baseline.py --out /tmp/cand          # on the candidate change
  python3 scripts/compare_to_baseline.py --candidate /tmp/cand

Exactness: for every dataset, each deterministic field (K*, swaps, Delta0/Delta*,
all identity/dom/front hashes, layer counts, front sizes, disagreements) must take a
single value in the candidate equal to the baseline's single value.
Wall-clock: per (dataset, lane), Mann-Whitney U, one-sided both ways, alpha = 0.05.
PASS iff all exact checks match, at least one (dataset, lane) is faster
(p_less < alpha) and none is slower (p_greater < alpha). Exit 0 on PASS, 1 on FAIL.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from scipy.stats import mannwhitneyu

ROOT = Path(__file__).resolve().parents[1]
LANES = {"fbs": "fbs_wall_s", "gyrorank": "gyrorank_wall_s", "prymgyrosort": "prym_wall_s"}
EXACT = ["fbs_k_star", "fbs_swaps", "fbs_delta0", "fbs_delta_star", "fbs_kemeny_inversions",
         "fbs_identity_sha256", "gyrorank_identity_sha256", "prym_identity_sha256",
         "gyrorank_dom_sha256", "prym_dom_sha256", "gyrorank_front_sha256", "prym_front_sha256",
         "gyrorank_layers", "prym_layers", "gyrorank_front_size", "prym_front_size", "rank_disagreements"]


def load(d: Path):
    return list(csv.DictReader(open(d / "runs.csv")))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--baseline", default=str(ROOT / "baseline"))
    ap.add_argument("--alpha", type=float, default=0.05)
    a = ap.parse_args()
    base, cand = load(Path(a.baseline)), load(Path(a.candidate))
    ok_exact, faster, slower = True, [], []
    for ds in dict.fromkeys(r["dataset"] for r in base):
        b = [r for r in base if r["dataset"] == ds]
        c = [r for r in cand if r["dataset"] == ds]
        if not c:
            print(f"FAIL exact  {ds}: missing from candidate"); ok_exact = False; continue
        for col in EXACT:
            bv, cv = {r[col] for r in b}, {r[col] for r in c}
            same = len(bv) == 1 and bv == cv
            ok_exact &= same
            if not same:
                print(f"FAIL exact  {ds} {col}: baseline {sorted(bv)} candidate {sorted(cv)}")
        print(f"{'ok  ' if all({r[k] for r in b} == {r[k] for r in c} for k in EXACT) else 'FAIL'} "
              f"exact  {ds}: {len(EXACT)} deterministic fields")
        for lane, col in LANES.items():
            bx = [float(r[col]) for r in b]; cx = [float(r[col]) for r in c]
            p_less = mannwhitneyu(cx, bx, alternative="less").pvalue
            p_greater = mannwhitneyu(cx, bx, alternative="greater").pvalue
            tag = "faster" if p_less < a.alpha else "slower" if p_greater < a.alpha else "no sig. change"
            (faster if tag == "faster" else slower if tag == "slower" else []).append((ds, lane))
            bm = sorted(bx)[len(bx) // 2]; cm = sorted(cx)[len(cx) // 2]
            print(f"     wall   {ds:6s} {lane:12s} median {bm:.6g}s -> {cm:.6g}s  "
                  f"U p_less={p_less:.3g} p_greater={p_greater:.3g}  {tag}")
    verdict = ok_exact and bool(faster) and not slower
    print(f"\nexact: {'PASS' if ok_exact else 'FAIL'} | faster: {len(faster)} | slower: {len(slower)}")
    print("VERDICT:", "PASS" if verdict else "FAIL")
    return 0 if verdict else 1


if __name__ == "__main__":
    raise SystemExit(main())
