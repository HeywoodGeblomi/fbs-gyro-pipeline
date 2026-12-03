#!/usr/bin/env python3
"""CLI for the front-first machine.

Input CSV with header and columns x, y, score (lower x, y = better; higher score
first; x is the protected attribute). Writes the output order as CSV
(position, row_id, layer, segment) and prints a JSON summary.

  make && python3 scripts/front_first.py --input data.csv --psi 0.9 --out order.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fbs_gyro.machine import run_machine  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--psi", default="0.9")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.input)))
    data = np.array([[float(r["x"]), float(r["y"]), float(r["score"])] for r in rows],
                    dtype=np.float64).reshape(-1, 3)
    data.flags.writeable = False
    res = run_machine(data, a.psi)
    if a.out:
        front = set(res.front_ids)
        with open(a.out, "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["position", "row_id", "layer", "segment"])
            for p, i in enumerate(res.order, 1):
                w.writerow([p, i, int(res.ranks[i]), "front" if i in front else "fbs"])
    print(json.dumps({
        "n": len(res.order), "front_size": len(res.front_ids),
        "front_sha256": res.front_sha256, "identity_sha256": res.identity_sha256,
        "k_star_nonfront": res.k_star, "swaps": res.swaps,
        "delta0": res.delta0, "delta_star": res.delta_star, "delta_final": res.delta_final,
        "phi_nonfront": res.phi_nonfront, "phi_front_info": res.phi_front,
        "phi_full_info": res.phi_full, "output_sha256": res.output_sha256,
        "wall_s": res.wall_s,
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
