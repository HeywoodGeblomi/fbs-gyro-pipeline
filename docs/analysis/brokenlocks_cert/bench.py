#!/usr/bin/env python3
"""Timing: exact BrokenLocks (one (d+1)-dim CDQ count) and the 231 certificate (three
CDQ counts), end to end from float points + permutation (includes rank compression).
Inputs: X = default_rng(1000+d).random((n, d)) (continuous), sigma = random permutation.
Best of 3. Load average (1 min) recorded at start/end of each n; waits up to --wait-min
for load < 2 x CPUs before each n."""
from __future__ import annotations

import argparse, json, os, platform, subprocess, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fbs_gyro import lock_cert as locks  # noqa: E402


def cpu_model():
    for line in open("/proc/cpuinfo"):
        if line.startswith("model name"):
            return line.split(":", 1)[1].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ns", type=int, nargs="+", default=[10**4, 10**5, 10**6])
    ap.add_argument("--ds", type=int, nargs="+", default=[2, 3, 4, 5])
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--wait-min", type=float, default=30)
    a = ap.parse_args()
    ncpu = os.cpu_count()
    meta = {"cpu": cpu_model(), "logical_cpus": ncpu, "threads_used": 1,
            "kernel": platform.release(), "python": platform.python_version(),
            "numpy": np.__version__,
            "compiler": subprocess.run(["clang++", "--version"], capture_output=True,
                                       text=True).stdout.splitlines()[0],
            "flags": "-O3 -march=native -std=c++17"}
    res = {"meta": meta, "sizes": []}
    out = HERE / "results" / "bench.json"
    for n in a.ns:
        t0 = time.time()
        while os.getloadavg()[0] >= 2 * ncpu and time.time() - t0 < a.wait_min * 60:
            time.sleep(20)
        entry = {"n": n, "waited_s": round(time.time() - t0), "load_start": os.getloadavg()[0],
                 "rows": []}
        for d in a.ds:
            rng = np.random.default_rng(1000 + d)
            X = rng.random((n, d)); sigma = rng.permutation(n)
            tb, tc = [], []
            for _ in range(a.reps):
                t = time.perf_counter(); b = locks.broken_locks(X, sigma); tb.append(time.perf_counter() - t)
                t = time.perf_counter(); c = locks.certify(X, sigma); tc.append(time.perf_counter() - t)
                assert c["broken"] == b
            entry["rows"].append({"d": d, "broken": b, "certified": c["certified"],
                                  "broken_best_s": round(min(tb), 3), "broken_all_s": [round(x, 3) for x in tb],
                                  "cert_best_s": round(min(tc), 3), "cert_all_s": [round(x, 3) for x in tc]})
            print(n, entry["rows"][-1], flush=True)
        entry["load_end"] = os.getloadavg()[0]
        res["sizes"].append(entry)
        print(json.dumps({k: v for k, v in entry.items() if k != "rows"}), flush=True)
        out.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
