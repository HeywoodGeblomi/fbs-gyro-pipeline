#!/usr/bin/env python3
"""Phase 4 diagnostic: 1% pair-sample estimate of Delta0 / K* vs the exact O(n log n) count.

  make && python3 bench/phase4_sample.py --data-dir DIR --out bench/fbs_speed/phase4
"""
from __future__ import annotations

import argparse, csv, statistics, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "bench"))
from fbs_speed import PSI, inputs  # noqa: E402
from fbs_gyro.fast import cfbs  # noqa: E402
from fbs_gyro.fast.eng_p4_early_abort import sample_k_star  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--frac", type=float, default=0.01)
    ap.add_argument("--seeds", type=int, default=5)
    a = ap.parse_args()
    rows = []
    for ds, mode, score, attr, _ in inputs(Path(a.data_dir)):
        t0 = time.perf_counter(); p = cfbs.prepare(score, attr, PSI); t_exact = time.perf_counter() - t0
        ests, ts = [], []
        for seed in range(a.seeds):
            t0 = time.perf_counter(); e = sample_k_star(score, attr, PSI, frac=a.frac, seed=seed); ts.append(time.perf_counter() - t0)
            ests.append(e)
        kh = [e["k_star_hat"] for e in ests]; dh = [e["delta0_hat"] for e in ests]
        rows.append(dict(dataset=ds, mode=mode, n=p.n, frac=a.frac, pairs=ests[0]["pairs"], seeds=a.seeds,
                         delta0=p.delta0, delta0_hat_median=statistics.median(dh),
                         delta0_hat_min=min(dh), delta0_hat_max=max(dh),
                         k_star=p.k_star, k_star_hat_median=statistics.median(kh), k_star_hat_min=min(kh), k_star_hat_max=max(kh),
                         k_star_rel_err_max=round(max(abs(k - p.k_star) for k in kh) / p.k_star, 4) if p.k_star else "",
                         sample_s_median=round(statistics.median(ts), 4), exact_setup_s=round(t_exact, 4)))
        print(rows[-1], flush=True)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with open(out / "sample_estimate.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
