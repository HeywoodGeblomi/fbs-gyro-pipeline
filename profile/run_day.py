#!/usr/bin/env python3
"""Phase 1 profiling day: rerun tomorrow for the day-2 log.

  make && python3 profile/run_day.py --data-dir /path/to/megatron/data --day day2

Writes profile/logs/<day>/:
  <case>.samples.csv    every 1000th swap of the instrumented copy (t_ns, pair, why, len_L, scan steps, Delta before/after)
  <case>.blocks.csv     wall and CPU ns per 10k-swap block (time vs swap index)
  <case>.summary.json   histograms, totals, output hash vs the frozen reference
  <case>.cprofile.txt   cProfile of the FROZEN fbs.fair_bubble_sort (top functions)
  <case>.png / .svg     per-swap wall/CPU time vs swap index (SVG is the copy committed to git:
                        the GitHub connector used for pushes only carries text files)
  outlier_reruns.csv    synthetic `large` (baseline run 19 dataset) via run_pipeline, N times,
                        with FBS-worker CPU time, context switches, faults, RSS, load and steal
  outlier_gc.csv        in-process frozen FBS on `large` with gc callbacks (GC pause time)
  outlier.png           wall vs CPU per rerun
  outlier_canary.csv    a separate canary process timing a fixed Python work unit every ~0.5 s
                        during the reruns (does the whole VM slow down, or only the FBS worker?)
  canary.png            canary ns per unit over time, with the rerun windows
  host.json
Cases: the three teammate datasets (variant C) in modes nonfront and all, plus the
synthetic `large` dataset of baseline/datasets.json. psi = 0.9.
"""
from __future__ import annotations

import argparse, cProfile, csv, gc, io, json, os, platform, pstats, resource, sys, time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "bench"))
from fbs_gyro.fbs import fair_bubble_sort  # noqa: E402
from fbs_gyro.fast.engines import order_sha256  # noqa: E402
from fbs_gyro.fast.instrumented import fair_bubble_sort_instrumented  # noqa: E402
from fbs_gyro.hashing import array_sha256  # noqa: E402
from fbs_gyro.pipeline import run_pipeline  # noqa: E402
from experiments.datasets import make_dataset  # noqa: E402

PSI = "0.9"


def cases(data_dir):
    from fbs_speed import inputs
    for ds, mode, s, a, ids in inputs(Path(data_dir)):
        yield f"{ds}.{mode}", s, a
    spec = json.loads((ROOT / "baseline" / "datasets.json").read_text())
    lg = [d for d in spec["datasets"] if d["name"] == "large"][0]
    d = make_dataset(spec["family"], lg["n"], lg["seed"])
    assert array_sha256(d) == lg["data_sha256"]
    yield "synthetic_large.all", d[:, 2].tolist(), d[:, 0].tolist()


def proc_stat():
    vals = open("/proc/stat").readline().split()[1:]
    ticks = os.sysconf("SC_CLK_TCK")
    steal = int(vals[7]) / ticks if len(vals) > 7 else 0.0
    running = [l for l in open("/proc/stat") if l.startswith("procs_running")]
    return steal, int(running[0].split()[1]) if running else -1


def plot_case(path_png, name, blocks, samples, block):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
    x = [(i + 1) * block for i in range(len(blocks))]
    ax[0].plot(x, [b["wall_ns"] / block for b in blocks], lw=0.7, label="wall ns/swap (block mean)")
    ax[0].plot(x, [b["cpu_ns"] / block for b in blocks], lw=0.7, label="CPU ns/swap (block mean)")
    ax[0].set_ylabel("ns per swap"); ax[0].legend(fontsize=8); ax[0].set_title(f"{name}: per-swap time vs swap index")
    ax[1].plot([s["swap"] for s in samples], [s["len_L"] for s in samples], lw=0.7, label="len(L) (sampled)")
    ax[1].set_ylabel("eligible list length"); ax[1].set_xlabel("swap index"); ax[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(path_png, dpi=90); fig.savefig(Path(path_png).with_suffix(".svg")); plt.close(fig)


def run_cases(data_dir, out, sample_every, block, do_cprofile):
    for name, score, attr in cases(data_dir):
        t0 = time.perf_counter(); ref = fair_bubble_sort(score, attr, PSI); ref_wall = time.perf_counter() - t0
        load0 = os.getloadavg()[0]; steal0, _ = proc_stat()
        res, P = fair_bubble_sort_instrumented(score, attr, PSI, sample_every=sample_every, block=block)
        steal1, _ = proc_stat()
        h_ref, h_ins = order_sha256(ref.order), order_sha256(res.order)
        if h_ref != h_ins or ref.swaps != res.swaps:
            raise SystemExit(f"{name}: instrumented copy diverged from the frozen reference")
        with open(out / f"{name}.samples.csv", "w", newline="") as fh:
            f = ["swap", "t_ns", "dt_ns", "ks", "pair", "why", "fifo_age", "len_L", "scan_steps", "ins", "rem",
                 "delta_before", "delta_after"]
            w = csv.DictWriter(fh, fieldnames=f, lineterminator="\n"); w.writeheader()
            for s in P.samples:
                w.writerow(dict(s, pair=f"{s['pair'][0]}-{s['pair'][1]}"))
        blocks = [dict(block=i, end_swap=(i + 1) * block, wall_ns=wn, cpu_ns=cn)
                  for i, (wn, cn) in enumerate(zip(P.block_wall_ns, P.block_cpu_ns))]
        with open(out / f"{name}.blocks.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["block", "end_swap", "wall_ns", "cpu_ns"], lineterminator="\n")
            w.writeheader(); w.writerows(blocks)
        cps = None
        if do_cprofile:
            pr = cProfile.Profile(); pr.enable(); fair_bubble_sort(score, attr, PSI); pr.disable()
            buf = io.StringIO(); st = pstats.Stats(pr, stream=buf).sort_stats("tottime"); st.print_stats(12)
            (out / f"{name}.cprofile.txt").write_text(buf.getvalue())
            cps = {f"{fn[2]}": dict(ncalls=v[1], tottime_s=round(v[2], 3)) for fn, v in st.stats.items()
                   if fn[2] in ("fair_bubble_sort", "_sign", "insert", "remove", "count_discordant_mergesort",
                                "concordance_counts", "<lambda>", "<listcomp>", "<genexpr>")}
        bw = np.array(P.block_wall_ns, dtype=float) / block; bc = np.array(P.block_cpu_ns, dtype=float) / block
        third = max(1, len(bw) // 3)
        summ = dict(case=name, n=len(score), swaps=res.swaps, k_star=res.k_star, delta0=res.delta0,
                    delta_star=res.delta_star, distinct_attr=len(set(attr)), distinct_score=len(set(score)),
                    reference_wall_s=round(ref_wall, 4), reference_ns_per_swap=round(ref_wall / res.swaps * 1e9, 1) if res.swaps else None,
                    instrumented_loop_wall_s=round(P.loop_wall_ns / 1e9, 4), instrumented_loop_cpu_s=round(P.loop_cpu_ns / 1e9, 4),
                    output_sha256_reference=h_ref, output_sha256_instrumented=h_ins, hash_match=True,
                    loadavg1_at_start=load0, steal_s_during=round(steal1 - steal0, 2),
                    block_cpu_ns_per_swap_first_third=round(float(bc[:third].mean()), 1) if len(bc) else None,
                    block_cpu_ns_per_swap_last_third=round(float(bc[-third:].mean()), 1) if len(bc) else None,
                    block_wall_ns_per_swap_median=round(float(np.median(bw)), 1) if len(bw) else None,
                    block_wall_ns_per_swap_max=round(float(bw.max()), 1) if len(bw) else None,
                    cprofile=cps, profile=P.summary())
        (out / f"{name}.summary.json").write_text(json.dumps(summ, indent=1) + "\n")
        if blocks:
            plot_case(out / f"{name}.png", name, blocks, P.samples, block)
        print(json.dumps({k: summ[k] for k in ("case", "n", "swaps", "reference_wall_s", "reference_ns_per_swap",
                                               "instrumented_loop_cpu_s", "loadavg1_at_start")}), flush=True)


def _canary(path, stop):
    """Fixed work unit (pure-Python loop) timed repeatedly until `stop` is set."""
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["t_unix", "wall_ms", "cpu_ms"])
        while not stop.is_set():
            w0, c0 = time.perf_counter(), time.process_time()
            x = 0
            for i in range(200_000):
                x += i & 7
            w.writerow([round(time.time(), 3), round((time.perf_counter() - w0) * 1e3, 3),
                        round((time.process_time() - c0) * 1e3, 3)])
            fh.flush()
            time.sleep(0.5)


def outlier(out, reruns, gc_runs):
    import multiprocessing as mp
    stop = mp.Event()
    canary = mp.Process(target=_canary, args=(str(out / "outlier_canary.csv"), stop), daemon=True)
    canary.start()
    spec = json.loads((ROOT / "baseline" / "datasets.json").read_text())
    lg = [d for d in spec["datasets"] if d["name"] == "large"][0]
    data = make_dataset(spec["family"], lg["n"], lg["seed"])
    rows = []
    for r in range(reruns):
        ru0 = resource.getrusage(resource.RUSAGE_CHILDREN); st0, pr0 = proc_stat(); ld = os.getloadavg()[0]
        t_start = time.time()
        t0 = time.perf_counter(); res = run_pipeline(data, spec["psi"]); wall = time.perf_counter() - t0
        ru1 = resource.getrusage(resource.RUSAGE_CHILDREN); st1, pr1 = proc_stat()
        cpu = (ru1.ru_utime - ru0.ru_utime) + (ru1.ru_stime - ru0.ru_stime)
        rows.append(dict(run=r + 1, started=time.strftime("%H:%M:%S", time.localtime(t_start)),
                         t_start_unix=round(t_start, 3), pipeline_wall_s=round(wall, 3),
                         fbs_wall_s=round(res.fbs["wall_s"], 3), fbs_worker_cpu_s=round(cpu, 3),
                         wall_over_cpu=round(res.fbs["wall_s"] / cpu, 3) if cpu else "",
                         invol_ctx_switches=ru1.ru_nivcsw - ru0.ru_nivcsw, vol_ctx_switches=ru1.ru_nvcsw - ru0.ru_nvcsw,
                         minflt=ru1.ru_minflt - ru0.ru_minflt, majflt=ru1.ru_majflt - ru0.ru_majflt,
                         children_maxrss_kb=ru1.ru_maxrss, loadavg1_at_start=ld, procs_running_at_start=pr0,
                         steal_s=round(st1 - st0, 2), k_star=res.fbs["k_star"], fbs_identity_sha256=res.fbs["identity_sha256"]))
        print(json.dumps(rows[-1]), flush=True)
    stop.set(); canary.join(timeout=10)
    with open(out / "outlier_reruns.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    # in-process runs with GC pause accounting
    gcrows = []
    for r in range(gc_runs):
        pauses = []; start = {}
        def cb(phase, info):
            if phase == "start": start["t"] = time.perf_counter_ns()
            else: pauses.append((info["generation"], time.perf_counter_ns() - start.get("t", time.perf_counter_ns())))
        gc.callbacks.append(cb)
        w0, c0 = time.perf_counter(), time.process_time()
        fair_bubble_sort(data[:, 2].tolist(), data[:, 0].tolist(), spec["psi"])
        wall, cpu = time.perf_counter() - w0, time.process_time() - c0
        gc.callbacks.remove(cb)
        gcrows.append(dict(run=r + 1, wall_s=round(wall, 3), cpu_s=round(cpu, 3), gc_collections=len(pauses),
                           gc_gen2=sum(1 for g, _ in pauses if g == 2), gc_pause_total_ms=round(sum(p for _, p in pauses) / 1e6, 2),
                           gc_pause_max_ms=round(max((p for _, p in pauses), default=0) / 1e6, 2),
                           maxrss_kb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
        print(json.dumps(gcrows[-1]), flush=True)
    with open(out / "outlier_gc.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(gcrows[0]), lineterminator="\n"); w.writeheader(); w.writerows(gcrows)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 3.5))
    xs = [r["run"] for r in rows]
    ax.bar([x - 0.2 for x in xs], [r["fbs_wall_s"] for r in rows], 0.4, label="FBS lane wall s")
    ax.bar([x + 0.2 for x in xs], [r["fbs_worker_cpu_s"] for r in rows], 0.4, label="FBS worker CPU s")
    ax.axhline(89.537, color="r", lw=0.8, ls="--", label="baseline run 19 (89.5 s)")
    ax.set_xlabel("rerun"); ax.set_ylabel("seconds"); ax.set_title("synthetic large (n=10k), run_pipeline reruns")
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(out / "outlier.png", dpi=90); fig.savefig(out / "outlier.svg"); plt.close(fig)
    can = list(csv.DictReader(open(out / "outlier_canary.csv")))
    if can:
        t0c = float(can[0]["t_unix"])
        fig, ax = plt.subplots(figsize=(9, 3.5))
        ax.plot([float(c["t_unix"]) - t0c for c in can], [float(c["wall_ms"]) for c in can], lw=0.7, label="canary wall ms/unit")
        ax.plot([float(c["t_unix"]) - t0c for c in can], [float(c["cpu_ms"]) for c in can], lw=0.7, label="canary CPU ms/unit")
        for r in rows:
            a0 = r["t_start_unix"] - t0c
            ax.axvspan(a0, a0 + r["fbs_wall_s"], color="r" if r["fbs_wall_s"] > 3 * 10 else "g", alpha=0.08)
        ax.set_xlabel("seconds since start"); ax.set_ylabel("ms per canary unit"); ax.legend(fontsize=8)
        ax.set_title("canary process during reruns (shaded = rerun windows, red = >30 s)")
        fig.tight_layout(); fig.savefig(out / "canary.png", dpi=90); fig.savefig(out / "canary.svg"); plt.close(fig)


def replot(out: Path, block: int) -> None:
    """Redraw <case>.png/.svg from the committed CSVs (no rerun)."""
    for b in sorted(out.glob("*.blocks.csv")):
        name = b.name[:-len(".blocks.csv")]
        blocks = [dict(wall_ns=int(r["wall_ns"]), cpu_ns=int(r["cpu_ns"])) for r in csv.DictReader(open(b))]
        samples = [dict(swap=int(r["swap"]), len_L=int(r["len_L"]))
                   for r in csv.DictReader(open(out / f"{name}.samples.csv"))]
        if blocks:
            plot_case(out / f"{name}.png", name, blocks, samples, block)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--day", default=None, help="label, e.g. day1 or day2")
    ap.add_argument("--sample-every", type=int, default=1000)
    ap.add_argument("--block", type=int, default=10000)
    ap.add_argument("--reruns", type=int, default=20)
    ap.add_argument("--gc-runs", type=int, default=3)
    ap.add_argument("--no-cprofile", action="store_true")
    ap.add_argument("--only", choices=["all", "cases", "outlier"], default="all")
    ap.add_argument("--replot", default=None, help="only redraw plots for an existing log directory")
    ap.add_argument("--suffix", default="", help="appended to the log directory name")
    a = ap.parse_args()
    if a.replot:
        replot(Path(a.replot), a.block)
        return 0
    if not a.data_dir or not a.day:
        ap.error("--data-dir and --day are required unless --replot is given")
    out = ROOT / "profile" / "logs" / f"{a.day}-{time.strftime('%Y-%m-%d')}{a.suffix}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "host.json").write_text(json.dumps(dict(
        python=platform.python_version(), numpy=np.__version__, cpus=os.cpu_count(), platform=platform.platform(),
        started=time.strftime("%Y-%m-%d %H:%M:%S %Z"), loadavg=os.getloadavg()), indent=1) + "\n")
    if a.only in ("all", "cases"):
        run_cases(a.data_dir, out, a.sample_every, a.block, not a.no_cprofile)
    if a.only in ("all", "outlier"):
        outlier(out, a.reruns, a.gc_runs)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
