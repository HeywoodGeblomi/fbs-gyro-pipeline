# Release bundle v1.0: gated vs. non-gated swap-distance split, lock-repair tax, d-dimensional peel

Prepared 2026-12-07 (America/New_York). This directory (`release/`) is the bundle. It refers to the pinned
code commits below; it contains no code of its own, only evidence captured by re-running everything at those commits.

## 1. Pinned code

| repo | URL | branch | pinned commit (code) | git tree | tag |
|---|---|---|---|---|---|
| swap-distance-lean | https://github.com/HeywoodGeblomi/swap-distance-lean | main | `abe7b821a357610726b212776375c6b5789172f6` (merge of PR #4, 2026-12-07 11:58 ET) | `b2453598588f85a116096a8595d84eea520a94fb` | `v1.0-gated-split` (annotated) -> the pinned commit itself |
| fbs-gyro-pipeline | https://github.com/HeywoodGeblomi/fbs-gyro-pipeline | main | `2b181816f0090b6e5648c4909d14ad8ca5d733ad` (merge of PR #9, 2026-12-07 12:33 ET) | `527689ab23139aae588da7c767ec47713a1edeef` | `v1.0-locktax` (annotated) -> the merge commit of the PR that added this `release/` directory |

The fbs-gyro-pipeline tag points past the pinned code commit. Between `2b18181` and the tag there are exactly two kinds of change:
(a) two docs/licensing commits that landed on main after the pinned commit while this bundle was being prepared
(`f08e9e0` "license: vendored GyroRank/PrymGyroSort are now MIT ..." and `291038c` "docs: VENDORED.md upstream-license note"; they touch only
`LICENSE`, `NOTICE`, `VENDORED.md`, `vendor/*/LICENSE.upstream`, with no code, test or vendored-header change), and (b) this `release/` directory plus
`.github/workflows/release-tag.yml`. All code, tests and results in this bundle were produced at `2b18181`; CI on the bundle PR re-ran the suite at the merged state.
Check: `git diff --stat 2b18181 v1.0-locktax`. A tag cannot be recorded inside the commit it names, so resolve tag SHAs with
`git rev-parse v1.0-locktax^{commit}` and `git rev-parse v1.0-gated-split^{commit}`. Existing tag `policy-v1-frozen` was not touched.

## 2. Lean (swap-distance-lean @ abe7b82)

- Toolchain: `leanprover/lean4:v4.35.0` (Lean 4.35.0, commit eb6cafb7290e8bd5f2937522d8d804f58f02bafc), Lake 5.0.0.
- Mathlib: `v4.35.0`, rev `56a005855ea17e0b0958f73ec801ae140b0a1679` (pinned in `lean/lake-manifest.json`; plausible `dfa4f381…`, LeanSearchClient `d6b4c7be…` also pinned there).
- `lake build`: success, 1009 jobs, 12 style-linter warnings, no errors (`lean/lake_build.log`).
- `grep -rnwE "sorry|admit|native_decide" SwapDistance SwapDistance.lean`: no matches (`lean/grep_check.txt`). The build log contains no "sorry" warning.
- `#print axioms` on every theorem/lemma in `SwapDistance/Gated.lean` and `SwapDistance/Pareto.lean` (74 declarations, `lean/axioms_all.txt`):
  every headline theorem depends only on `[propext, Classical.choice, Quot.sound]`. No `sorryAx`, no `Lean.ofReduceBool`/`native_decide`. (Nine small helper lemmas use a subset of these three; see the file.)
- Headline theorems checked (`lean/axioms_headline.txt`): A_tier_gated, A_T_front, A_T_layers, B_linExt_convex, B_LP_not_gated,
  C_lock_preserving_retraction, layer_distance_decomp, LP_distance_sandwich, layer_distance_of_lock_preserving,
  tax_pos_iff_sandwich231, LP_distance_gt_broken_iff_sandwich231, pareto_A_layers, pareto_A_front, pareto_B_convex, pareto_C,
  pareto_layer_distance_decomp, pareto_LP_distance_sandwich, pareto_tax_pos_iff_sandwich231. All: `[propext, Classical.choice, Quot.sound]`.
- sha256 of the Lean sources and build files: `lean/sha256_lean.txt`.

## 3. fbs-gyro-pipeline @ 2b18181

- Full test suite: `python3 -m pytest -q tests` -> **171 passed** (9.1 s); `scripts/check_policy_freeze.py` -> PASS (`fbs/pytest_full.txt`).
- Lock-tax suite (`python3 docs/analysis/locktax/lock_tax.py`, 8,400 case x order pairs = 1,400 cases x 6 orders, n = 2..8): all six checks 0 violations
  (dp_eq_brute, fenwick_eq_brute, identity, sandwich_lo, sandwich_hi, criterion). The output equals the committed
  `docs/analysis/locktax/lock_tax_out.md` apart from a trailing blank line. Pooled over n = 2..8 (full tables: `fbs/lock_tax_rerun.md`):

| order | broken locks (mean) | tax (mean) | share with tax > 0 |
|---|---|---|---|
| score | 3.50 | 0.39 | 24.3% |
| FBS | 3.51 | 0.47 | 30.2% |
| front-first | 1.27 | 0.16 | 13.1% |
| GyroRank, legacy header (control lane) | 0.54 | 0.03 | 2.3% |
| GyroRank, tie-fixed (patched lane) | 0.00 | 0.00 | 0.0% |
| PrymGyroSort gate | 0.00 | 0.00 | 0.0% |

## 4. End-to-end timing, no precomputed layers (peel + gate_layer + layer_distance)

`python3 docs/analysis/locktax/bench_end_to_end.py --dims 2,3,4,5 --sizes 10000,100000,1000000 --reps 3` (best of 3, single-threaded, X ~ U[0,1]^(n x d), seed 2026).
Every row passed its checks (distance equals the pure-Python Fenwick, gate is layer-sorted, d = 2 peel equals PrymGyroSort).
Run 2026-12-07, 12:38:37 to 12:42:33 PM ET. The box is shared. The 1-minute load average was 14.36 at the start (below the 2 x CPU = 16 cut-off)
and 5.78 at the end, with a maximum sampled value of 14.36 and a mean of 8.4 (`fbs/bench_load.log`); the 5-minute average fell from 51.9 to 26.9 and was still
elevated, so another workload may have overlapped some runs. Hardware: Intel Xeon (unnamed model), 8 logical CPUs, 16 GB RAM, Linux 6.18.66+, Python 3.13.5, numpy 2.5.5.
C++ kernels built with **clang++ 19.1.7** (`make CXX=c++`), because g++ is not installed on this box; CI builds with Ubuntu's g++.

C++ gate/distance path (full table including the pure-Python path for n <= 1e5: `fbs/bench_end_to_end.md`):

| d | n | peel | #layers | peel (s) | gate (s) | distance (s) | end-to-end (s) |
|---|---|---|---|---|---|---|---|
| 2 | 10,000 | sweep | 192 | 0.002 | 0.000 | 0.000 | 0.002 |
| 2 | 10,000 | prym | 192 | 0.002 | 0.000 | 0.000 | 0.002 |
| 2 | 100,000 | sweep | 616 | 0.030 | 0.001 | 0.002 | 0.032 |
| 2 | 100,000 | prym | 616 | 0.024 | 0.001 | 0.002 | 0.026 |
| 2 | 1,000,000 | sweep | 1987 | 0.522 | 0.015 | 0.031 | 0.570 |
| 2 | 1,000,000 | prym | 1987 | 0.430 | 0.014 | 0.033 | 0.479 |
| 3 | 10,000 | cdq | 44 | 0.013 | 0.000 | 0.000 | 0.013 |
| 3 | 100,000 | cdq | 105 | 0.192 | 0.001 | 0.002 | 0.194 |
| 3 | 1,000,000 | cdq | 228 | 2.965 | 0.018 | 0.028 | 3.012 |
| 4 | 10,000 | cdq | 23 | 0.058 | 0.000 | 0.000 | 0.058 |
| 4 | 100,000 | cdq | 41 | 0.905 | 0.001 | 0.002 | 0.908 |
| 4 | 1,000,000 | cdq | 75 | 15.208 | 0.022 | 0.025 | 15.259 |
| 5 | 10,000 | cdq | 13 | 0.123 | 0.000 | 0.000 | 0.124 |
| 5 | 100,000 | cdq | 21 | 2.470 | 0.001 | 0.001 | 2.472 |
| 5 | 1,000,000 | cdq | 36 | 46.714 | 0.019 | 0.024 | 46.758 |

At n = 10^6 the end-to-end time is dominated by the peel (d = 2: 0.5 s, d = 3: 3.0 s, d = 4: 15.2 s, d = 5: 46.7 s); gate_layer + layer_distance together take about 0.04 to 0.05 s.

## 5. Contents of this bundle

| path | what |
|---|---|
| `MANIFEST.md`, `REPRODUCE.md` | this file; exact commands |
| `env.txt` | hardware and toolchain versions of the capture machine |
| `lean/` | AxiomCheck.lean (generator), axioms_all.txt, axioms_headline.txt, grep_check.txt, lake_build.log, lean-toolchain, lake-manifest.json, lakefile.toml, sha256_lean.txt |
| `fbs/` | pytest_full.txt, lock_tax_rerun.md, bench_end_to_end.md, bench_load.log, sha256_key_files.txt |
| `SHA256SUMS` | sha256 of every file in this directory except itself |
