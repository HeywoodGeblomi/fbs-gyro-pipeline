# Exact BrokenLocks count and the 231 certificate

Code: `fbs_gyro/lock_cert.py` (Python wrapper plus small-n brute-force references) and
`fbs_gyro/fast/csrc/fbs_domcount.cpp` (C++ kernel, built by `make` into
`fbs_gyro/_lib/libfbs_domcount.so`). Tests: `tests/test_lock_cert.py`. Scripts and raw results
for the numbers below: this folder. The results were produced on 2026-12-07 (America/New_York)
from the same code, before it was moved into the repo layout; the kernel's only change is the
exported name `count_le` -> `fbs_count_le` (re-validation on the repo copy: see the end).

This is separate from the lock-repair tax study in `docs/analysis/locktax/`. It depends on one
statement proved there and formalized in HeywoodGeblomi/swap-distance-lean as
`tax_pos_iff_sandwich231`: d(σ, L(P)) > BrokenLocks(σ) iff σ has a 231 sandwich.

## Conventions

Same as `fbs_gyro/oracle.py` and `layer_gate.py`: lower is better; u dominates v iff u ≤ v in
every coordinate and u ≠ v as a point (identical points are incomparable); a lock u→v is broken
by σ iff v is placed before u. `lock_cert` works for any number of columns d, not just two.
BrokenLocks(σ) = #{(u, v): u dominates v, v placed before u}.

## (a) Exact BrokenLocks

With positions as one extra coordinate, BrokenLocks is one weak-dominance count in d+1
dimensions, #{(v, u): pos v < pos u and R_v ≥ R_u in all d coordinates}, minus Σ g(g−1)/2 over
groups of g identical points. `fbs_count_le` collapses identical vectors (with weights), sorts
them lexicographically (so a weakly smaller distinct vector always comes earlier), runs CDQ
divide and conquer over that order, and solves the cross step as a red/blue weak-dominance count
in the remaining dimensions: split on one coordinate (sources first on ties), recurse, with a
Fenwick tree at two remaining dimensions and a sorted sweep at one. Exact integer arithmetic.
Complexity O(n log^d n) for d columns (m = d+1 dimensions give O(n log^(m−1) n)); for d = 2
that is O(n log² n), because a 3-dimensional dominance count does not reduce to one sweep plus
one Fenwick tree. Memory O(n). The kernel keeps its working state in file-level variables, so
it is not thread-safe.

## (b) The 231 certificate

Tournament T on all rows: a comparable pair is oriented dominator first, an incomparable pair as
σ orders it. A 3-cycle of T is exactly a 231 pattern (positions i < j < k, σ_k dominates σ_i,
σ_j incomparable to both): a 3-cycle cannot use 0 dominance edges (σ is transitive) or ≥ 2
(dominance is transitive and acyclic), and one dominance edge plus two σ edges is the pattern.
T is transitive iff it has no 3-cycle iff its out-degrees are exactly {0, …, n−1}, and T has
C(n,3) − Σ_u C(s_u, 2) 3-cycles. So:

* **certified** (sorted out-degrees equal 0..n−1, no 231 pattern) ⇒ d(σ, L(P)) = BrokenLocks
  exactly, via `tax_pos_iff_sandwich231`;
* **not certified** means only that a 231 pattern is present. It is never a bound: the sandwich
  bound BrokenLocks ≤ d(σ, L(P)) ≤ BrokenLocks + BuryingInv holds either way.

"Certified" does not mean BrokenLocks = 0: a certified order can still break locks, and then the
exact repair distance equals the broken-lock count. The out-degrees s_u = #(incomparable rows
after u) + #(rows u dominates) take three `fbs_count_le` calls (one d-dimensional, two
(d+1)-dimensional), so the detector is exact (no sampling) and O(n log^d n), and it also gives
the exact number of 231 triples.

```python
from fbs_gyro.lock_cert import broken_locks, certify
broken_locks(X, sigma)          # int
certify(X, sigma)               # {"certified": bool, "broken": int, "n231": int}
```

## Validation (`results/validate.json`, `validate.py`; run 2026-12-07, 285 s): 0 mismatches

| check | cases | pairs | what is compared | mismatches |
|---|---|---|---|---|
| n ≤ 8 suite (the 1,400 cases of `locktax/lock_tax.py`, same RNG) × 6 orders | 1,400 | 8,400 | fast BrokenLocks = brute force = `lock_split`; certified ⇔ d(σ, L(P)) from the subset DP = BrokenLocks; certified ⇔ no `has_sandwich`; n231 = matrix count | 0 |
| random, n up to 2,000, d = 2..5 (50 each), grid ties, injected duplicates × 4 orders | 200 | 800 | BrokenLocks, all n tournament scores, n231, certified vs brute force | 0 |
| random small, n ≤ 10, d = 1..5 × 2 random orders | 400 | 800 | certified and BrokenLocks vs the exact subset DP | 0 |

Per-order counts on the n ≤ 8 suite (certified / tax > 0 out of 1,400): score 1060 / 340, fbs
977 / 423, front_first 1216 / 184, gyro_sort 1400 / 0, gyro_sort_legacy 1368 / 32,
prym_gate 1400 / 0. Certified + tax > 0 is always 1,400, as it must be. The orders are those the
repo produces; `gyro_sort*` are the layer gate of the score order under the GyroRank lane layers.

## Timing (`results/bench.json`)

Machine: shared 8-CPU Intel Xeon, **single thread**, clang++ 19.1.7 `-O3 -march=native
-std=c++17`, Python 3.13.5, numpy 2.5.5, Linux 6.18. 2026-12-07. **The box was shared and loaded:
1-minute load average 3.7 at the start of the 10^4 run, 12.2 at the end of the 10^5 run, 3.8 at
the end of 10^6** (3.7–12.2 over the run), so treat the times as noisy upper-ish figures. Inputs:
X = `default_rng(1000+d).random((n, d))`, σ a random permutation. Best of 3, end to end from float
points and a permutation (includes rank compression). Seconds:

| n | d | BrokenLocks | 231 certificate |
|---|---|---|---|
| 10^4 | 2 | 0.014 | 0.028 |
| 10^4 | 3 | 0.038 | 0.077 |
| 10^4 | 4 | 0.067 | 0.172 |
| 10^4 | 5 | 0.092 | 0.236 |
| 10^5 | 2 | 0.206 | 0.465 |
| 10^5 | 3 | 0.734 | 1.564 |
| 10^5 | 4 | 1.504 | 3.432 |
| 10^5 | 5 | 2.563 | 6.73 |
| 10^6 | 2 | 2.955 | 6.135 |
| 10^6 | 3 | 11.417 | 23.135 |
| 10^6 | 4 | 29.552 | 67.41 |
| 10^6 | 5 | 58.083 | 141.838 |

The certificate costs about 2–2.5× a BrokenLocks count (three counts instead of one). All of
these random-permutation inputs are "not certified", as expected.

## Certificate on the repo's orders at n = 10^6 (`results/cert_large_n1000000_d{2,3}.json`)

`cert_large.py`: seeds 0–2, with and without ties (X → ⌊3X⌋/3), scores from the same generator
as `lock_tax.cases`. For d = 3 the GyroRank lanes do not exist (2-D only), and `front_first_3d`
and `prym_gate_3d` are derived orders (the machine's rules with the 3-D peel front, and the gate
of the score order by the 3-D peel), not repo outputs. Each certificate run took 3.8–11.1 s at
d = 2 under load 11–27 (the box was busier during these runs), and 6–37 s at d = 3 under load
2–6; per-run timings and loads are in the JSON.

| d | order | no ties: certified | ties: certified | ties: BrokenLocks (about, all seeds) |
|---|---|---|---|---|
| 2 | score | 0/3 | 0/3 | 1.67e11 |
| 2 | fbs | 0/3 | 0/3 | 1.67e11 |
| 2 | front_first | 0/3 | 0/3 | 1.17e11 |
| 2 | gyro_sort | 3/3 | 3/3 | 0 |
| 2 | gyro_sort_legacy | 3/3 | 3/3 | 5.56e10 (layers differ from the tie-fixed lane on ~6.7e5 rows) |
| 2 | prym_gate | 3/3 | 3/3 | 0 |
| 3 | score | 0/3 | 0/3 | 1.30e11 |
| 3 | fbs | 0/3 | 0/3 | 1.30e11 |
| 3 | front_first_3d | 0/3 | 0/3 | 1.12e11 |
| 3 | prym_gate_3d | 3/3 | 3/3 | 0 |

Here "certified" for `gyro_sort_legacy` with ties means d(σ, L(P)) = BrokenLocks (about 5.6e10),
not that no locks are broken.

## Reproducing

```
make                                   # builds fbs_gyro/_lib/libfbs_domcount.so with the rest
python -m pytest -q tests/test_lock_cert.py            # about 2 s, runs in CI
python docs/analysis/brokenlocks_cert/validate.py      # full validation, minutes
python docs/analysis/brokenlocks_cert/bench.py         # timing; waits for load < 2 x CPUs
python docs/analysis/brokenlocks_cert/cert_large.py --help
```

`results/` holds the 2026-12-07 outputs; re-running the scripts overwrites them.

## Re-validation on the repo copy

After the move into the repo (main @ `6f9e1df`), `validate.py` was run again with the same seeds:
all counts are identical to `results/validate.json` (0 mismatches in every check; 259 s, same shared
box, load 1.3–4.7). The committed `results/validate.json` is the original 2026-12-07 file.
