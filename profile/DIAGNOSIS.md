# Phase 1 diagnosis: where FBS spends its time

Day 1 logs: `profile/logs/day1-2026-12-03/` (all cases + 20 outlier reruns) and
`profile/logs/day1-2026-12-03-canary/` (20 more reruns with a canary process).
Day 2: rerun `python3 profile/run_day.py --data-dir <dir> --day day2` tomorrow; it writes
`profile/logs/day2-<date>/` with the same files. Speed table: `bench/fbs_speed/phase1/table.md`.
The frozen `fbs_gyro/fbs.py` is unchanged; profiling uses an instrumented COPY of its loop
(`fbs_gyro/fast/instrumented.py`) whose output hash equals the frozen reference on every case
(checked in the run and in `tests/test_fast_instrumented.py`).

## Bottleneck

**The bottleneck is the CPython interpreter cost of each swap, about 1 µs, multiplied by K\*, and K\* grows with n² (here K\* ≈ 0.02–0.2 · C(n,2)).** The algorithm itself does not degrade: the pick is always the head of the FIFO list (1 node read per swap, never a scan), the list length stays flat (max 4,151 on COMPAS, 10,553 on law school), and CPU time per swap is flat from the first third of the run to the last (time-vs-index plots below). cProfile puts 72% of the loop time in the loop body's own bytecode (index swaps and the 3-neighbour update), 11% in `_sign`, and 13% in `insert`/`remove`. Setup (sort, merge-sort count, Fraction threshold) is about 0.01 s, under 1% of the run. So the only large wins are to run the same O(1)-per-swap loop outside the interpreter (Phase 2's compiled FIFO port) or to stop doing K\* individual swaps (Phase 5).

## Evidence

### Per-swap cost is the same on every dataset (frozen reference, median of 5, load ≈ 1.7)

| case | n | K\* = swaps | wall s | ns / swap | distinct attribute values |
|---|---|---|---|---|---|
| compas nonfront | 7,205 | 2,383,666 | 2.230 | 936 | 65 |
| compas all | 7,214 | 2,391,763 | 2.150 | 899 | 65 |
| law_school nonfront | 18,687 | 4,087,015 | 3.937 | 963 | 25 |
| law_school all | 18,692 | 4,073,897 | 3.933 | 965 | 26 |
| synthetic large (day-1 run) | 10,000 | 9,997,793 | 10.43 | 1,043 | 10,000 |
| german_credit (both) | ~1,000 | 0 | 0.001 | — | — |

### cProfile of the frozen `fair_bubble_sort` (COMPAS nonfront; profiler overhead inflates totals)

| function | calls | own time s | share |
|---|---|---|---|
| `fair_bubble_sort` (loop body) | 1 | 4.266 | 72% |
| `_sign` | 4,774,526 | 0.633 | 11% |
| `remove` | 2,383,666 | 0.426 | 7% |
| `insert` | 2,387,491 | 0.321 | 5% |
| `abs` (loop test) | 2,383,669 | 0.238 | 4% |
| `count_discordant_mergesort` | 1 | 0.011 | 0.2% |

Same shape on every case (`*.cprofile.txt`).

### Swap-level log (instrumented copy)

- **Why each pair was picked:** always "head of L (FIFO)"; `scan_steps` = 1 for all 22.9 M instrumented swaps.
- **List updates per swap:** exactly one remove (the swapped pair leaves L) plus 0, 1 or 2 inserts; distribution 20% / 60% / 20% on every case.
- **Locality:** 98.7–99.3% of consecutive picks are 1–3 positions apart. The FIFO head walks the array in a sweep, so memory access is local.
- **Ties:** about 9% (COMPAS) and 10% (law school) of neighbour recomputes hit an attribute tie (σ = 0). They cost the same as non-ties: ns/swap is equal to the tie-free synthetic case.
- **Instrumentation overhead:** the copy runs at 0.44–0.46× the reference speed (bench table). All rates above come from the uninstrumented reference.

Plots (wall and CPU ns/swap per 10k-swap block, and len(L), against swap index):
`profile/logs/day1-2026-12-03/{compas,law_school}.{nonfront,all}.svg`, `synthetic_large.all.svg`, and `outlier.svg` (bar chart of the 20 reruns). The same plots were also rendered as PNG; the PNGs are not in git because the GitHub connector used for these pushes carries only text files (`python3 profile/run_day.py --replot <dir>` redraws both from the committed CSVs).

### The 19.1 s COMPAS vs 5.8 s law-school result in `bench/RESULTS.md`

It does not reproduce. Today COMPAS nonfront takes 2.23 s and law school 3.94 s, in proportion to their swap counts. In that earlier benchmark (around 18:36 ET) every stage was slow, not only FBS. The C++ rank stage took 0.038 s vs 0.002 s today (19×), and the seal stage 0.037 s vs 0.003 s (12×). Dataset structure cannot slow a C++ rank call, so that run was hit by an external slowdown. A teammate's outlier investigation (`/workspace/fbs_outlier`, not part of this repo) ran 8, 24 and 64 busy-loop processes on this box from 18:27 to 18:37 ET, which overlaps that benchmark. **Neither ties nor list behaviour explains it.**

### The 89.5 s outlier (synthetic `large`, baseline run 19)

- **Reproduced once in 40 reruns today:** day-1 rerun 17 (19:11:20–19:12:56 ET) took **96.5 s**. The other 39 reruns took 9.1–11.0 s.
- **Not memory or GC:**
  - GC: 4–5 collections per run, total pause 0.6–4.9 ms, no gen-2 collections.
  - Memory: major faults 0; minor faults 2,420–2,466 in every run, including the slow one; worker max RSS ~100 MB, flat.
  - Output: identity hash identical in all 40 runs.
- **Not visible scheduler contention:**
  - Load average was 1.2–2.0, and `procs_running` was 1 at the start of the slow run.
  - Involuntary context switches were 46, the same as normal runs.
  - Steal was 0.00 s.
- **CPU time inflated with wall time:** the FBS worker was charged 96.5 s of CPU, wall/CPU = 1.00. The guest kernel saw the process running the whole time, but it ran about 9.4× slower per swap.
- **What that pattern points to:** the vCPU itself was slowed underneath the guest, at the KVM host level, with no steal reported. This box is a KVM guest (`systemd-detect-virt`: kvm). Its kernel log shows host-side events:
  - systemd watchdog timeouts several times today (journald / logind 3-min watchdog);
  - virtio_balloon "Out of puff" storms;
  - "crng reseeded due to virtual machine fork".
  
  None of these logged during rerun 17, so this is an inference from the signature, not a proof.
- **Busy-loop load produces a different signature:** under load the wall time grows while CPU time stays ~10 s. The teammate's runs measured exactly that (busy64: 102 s wall, ~10.7 s CPU).
- **Canary:** the canary process added for the second batch (`outlier_canary.csv`, `canary.svg`) saw no slowdown, but no outlier happened in that batch, so it cannot yet tell a whole-VM slowdown from a single-vCPU one. Day 2 keeps the canary running.

**Conclusion for the outlier:** it is an environment event, not an FBS property. It hit about 1 in 20 to 1 in 40 runs today. It inflates CPU time too, so per-run CPU time alone cannot filter it out. Benchmarks should report medians and keep the per-run wall/CPU and load columns that `bench/fbs_speed.py` writes.

## Consequences for Phases 2–5

1. **Compiled FIFO port (Phase 2 control):** same algorithm and same output, without the ~1 µs interpreter cost per swap. This is the safe "dramatically faster" path.
2. **Fenwick index (Phase 2):** expected to win nothing over the linked list. The list is already O(1) per swap and never scanned, so Fenwick adds O(log n) per swap.
3. **Odd-even batching (Phase 3):** removes the per-swap interpreter cost by vectorising whole rounds, but changes which pairs are swapped.
4. **Early abort (Phase 4):** cannot get a hard runtime bound from Algorithm 2. Its bound O((n + K\*) log n) is worse than Algorithm 1's O(n log n + K\*).
5. **Direct permutation (Phase 5):** skips the K\* swaps entirely (O(n log n)) and gives up the bubble-sort trajectory.
