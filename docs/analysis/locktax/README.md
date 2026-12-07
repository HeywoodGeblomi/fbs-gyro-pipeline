# Lock-repair tax and the O(n log n) layer gate

Prepared 2026-12-07 (America/New_York) on top of `main` @ `94ec6c9`.

## Conventions (checked against the repo)

- Lower is better on both columns. Row q dominates row p iff `weakly_dominates(q, p)`
  (`fbs_gyro/oracle.py`): q ≤ p in both coordinates and q < p in at least one. Identical
  points are incomparable and share a layer.
- Layer 1 is undominated, and `layer(v) = 1 + max layer of v's dominators`. So u ≺ v (u dominates
  v) forces `layer(u) < layer(v)`. Layers come from `oracle.layer_ranks`, which matches
  PrymGyroSort `execute_gyro_rank` on every case. The repo script asserts the same.
- A ranking σ lists row ids with position 1 first. **L(P)** is the set of linear extensions, with
  dominators first. **Layer(P)** is the set of rankings with a non-decreasing layer sequence. It is
  a weak order, and Layer(P) ⊆ L(P). d is the adjacent-swap (Kendall) distance.
- **BrokenLocks(σ)** counts comparable pairs where σ puts the dominated row first.
  **BuryingInv(σ)** counts incomparable pairs u, v with layer(u) < layer(v) where σ puts v first.
  **Δtax(σ)** = d(σ, L(P)) − BrokenLocks(σ).

## Statements checked

1. Identity: d(σ, Layer(P)) = BrokenLocks + BuryingInv. Every comparable pair is cross-layer, and
   d(σ, Layer(P)) counts cross-layer inversions (the repo's T_layers theorem).
2. Sandwich: BrokenLocks ≤ d(σ, L(P)) ≤ BrokenLocks + BuryingInv. The upper bound holds because
   Layer(P) ⊆ L(P).
3. **Criterion (new): Δtax(σ) > 0 iff σ contains a 231 sandwich.** That means positions i < j < k
   with σ_k ≺ σ_i and σ_j incomparable to both. So the only minimal obstruction is the canonical
   one, P = {1≺2} plus an isolated 3, with σ = 231. There are no larger minimal obstructions.

   *Proof.* Let B be the set of broken locks, a set of pairs in σ's order. Δtax = 0 iff some
   π ∈ L(P) differs from σ exactly on B, i.e. iff B is the inversion set of a permutation. A set
   of pairs is an inversion set iff it is closed (i<j<k, (i,j),(j,k) ∈ B ⇒ (i,k) ∈ B) and co-closed
   ((i,k) ∈ B ⇒ (i,j) ∈ B or (j,k) ∈ B). Closure always holds by transitivity of ≺. Co-closure
   fails only when (i,k) ∈ B, (i,j) ∉ B and (j,k) ∉ B. In that case σ_j ≻ σ_i would put σ_k ≺ σ_j
   into B, and σ_j ≺ σ_k would put σ_j ≺ σ_i into B. So σ_j is incomparable to both. Conversely, a
   sandwich forces π to invert (i,k) and therefore one of (i,j), (j,k), which is an incomparable
   pair. ∎
   Δtax is monotone under restriction to a subset of rows, so "minimal obstruction" is well
   defined.

## Orders examined (Step 3)

**Borda and rank-sum do not exist in this repo.** They are not in the code, the docs or the git
history. They were not run, and no definition was invented for them. **GyroRank** emits only layers
(`ranks_out`) and no order. The pipeline never turns it into a ranking, and `machine.py` R9 calls it
an intentional broken control (equal-x bug). The orders used:

| name | how it is produced |
|---|---|
| `score` | rs: descending score, ties by row id (FBS Alg. 1 line 1; the reference in `check_layer_swap_theorem.py`) |
| `fbs` | `fair_bubble_sort(score, attr=x, psi=0.9).order` (the pipeline FBS lane) |
| `front_first` | `run_machine(data, psi=0.9).order` |
| `gyro_sort` | *derived*: rs stable-sorted by GyroRank-lane layers (tie-fixed `patched/gyrorank` since 2026-12-07), i.e. gate_Layer under GyroRank's layers |
| `gyro_sort_legacy` | the same with the unpatched vendored header (lane `gyrorank_legacy`); this was `gyro_sort` before the fix |
| `prym_gate` | control: rs stable-sorted by Prym layers = gate_Layer(rs); should be all zeros |

The cases are the 1,400 cases of `scripts/check_layer_swap_theorem.py`: seed 2026, n = 2..8,
200 per n, odd t with ties. ψ = 0.9 is the `front_first.py` default.

`python3 docs/analysis/locktax/lock_tax.py` runs in about 15 s and writes `lock_tax_out.md`. It
computes d(σ, L(P)) two ways, by a DP over down-sets and by enumerating all n! orders. It computes
d(σ, Layer(P)) by Fenwick and by enumeration. It also checks the criterion on every labelled poset
with n ≤ 5 and every σ.

### Results

Violations among the 8,400 (case, order) pairs (7,000 before `gyro_sort_legacy` was added): DP≠brute 0, Fenwick≠brute 0, identity 0,
sandwich 0, criterion 0. In the abstract check (all 4,231 labelled posets on 5 rows × 120 σ, plus
n = 2..4), the criterion failed 0 times.

Pooled over n = 2..8, 1,400 cases per order:

| order | mean BrokenLocks | mean BuryingInv | mean d(σ,L(P)) | mean d(σ,Layer(P)) | mean Δtax | Δtax>0 | max Δtax | any lock broken | d(Layer)>d(L) |
|---|---|---|---|---|---|---|---|---|---|
| score | 3.50 | 0.88 | 3.89 | 4.38 | 0.39 | 24.3% | 6 | 76.9% | 26.4% |
| fbs | 3.51 | 0.94 | 3.98 | 4.45 | 0.47 | 30.2% | 7 | 79.5% | 26.5% |
| front_first | 1.27 | 0.35 | 1.43 | 1.62 | 0.16 | 13.1% | 4 | 47.8% | 12.7% |
| gyro_sort (tie-fixed) | 0 | 0 | 0 | 0 | 0 | 0% | 0 | 0% | 0% |
| gyro_sort_legacy | 0.54 | 0.14 | 0.57 | 0.68 | 0.03 | 2.3% | 3 | 24.6% | 6.6% |
| prym_gate | 0 | 0 | 0 | 0 | 0 | 0% | 0 | 0% | 0% |

The per-n tables and Δtax histograms are in `lock_tax_out.md`. Δtax>0 at n = 8: score 53%, fbs 61%,
front_first 36%, gyro_sort_legacy 3.5%, gyro_sort (tie-fixed) 0%.

**Splitting lock failure from burying.** BrokenLocks is lock failure. BuryingInv divides into the
forced part Δtax (collateral swaps that lock repair cannot avoid) and the avoidable part
d(σ,Layer(P)) − d(σ,L(P)) (pure burying that only the layer target demands). Pooled totals:

| order | BrokenLocks | BuryingInv | forced (Σ Δtax) | avoidable (Σ d(Layer)−d(L)) |
|---|---|---|---|---|
| score | 4,904 | 1,228 | 542 | 686 |
| fbs | 4,913 | 1,318 | 657 | 661 |
| front_first | 1,778 | 496 | 227 | 269 |
| gyro_sort_legacy | 758 | 195 | 37 | 158 |

**Minimal obstructions.** All 979 pairs with Δtax > 0 (the 32 from GyroRank now sit in the legacy column) have a 3-row witness, and every witness is
the pattern Hasse {1≺2}, σ restricted = 231. The first occurrence is n = 3, t = 0, `score`, with
rows r1 = (0.97, 0.664), r2 = (0.222, 0.683), r0 = (0.419, 0.46): r0 dominates r1 and r2 is
incomparable to both.

**Observations.** `front_first` breaks locks in 47.8% of cases. This is by design: R3 orders the
non-front rows by score and ignores layers > 1. `gyro_sort_legacy` breaks locks only in tie cases where
the unpatched GyroRank layers differ from Prym's (legacy layers differ in 463 of the 700 tie cases; locks
break in 345). It breaks none in the 700 cases without ties. That is the documented equal-x bug. After the
tie fix, GyroRank's layers equal Prym's in all 1,400 cases and `gyro_sort` is identical to `prym_gate`.

## Step 4: fast gate and distance (`fbs_gyro/layer_gate.py`)

- `gate_layer(sigma, layer)`: a stable sort by layer. It runs in O(n log n) (Timsort) and returns
  the unique nearest element of Layer(P).
- `layer_distance(sigma, layer)`: d(σ, Layer(P)) as the inversion count of the layer sequence,
  using a Fenwick tree over compressed layer values. It runs in O(n log L) ⊆ O(n log n), with O(L)
  extra memory and no n × n matrix. For a lock-preserving σ (BrokenLocks = 0) it equals BuryingInv.
- Small-n references (O(n²) or O(2ⁿ n)): `lock_split`, `dist_to_extensions` (DP),
  `has_sandwich`.

**Cost of the layers themselves.** PrymGyroSort `exact_rank_2d_fenwick` sorts by (x, y) and runs a
Fenwick prefix-max over y-ranks, so it is O(n log n) but **2-D only**: with m > 2 columns it reads
only columns 0 and 1. `oracle.layer_ranks` is O(n²). The repo has no general-dimension layer
computation. In general d, peeling costs more, and the gate and distance stay O(n log n) given
layers.

Timings come from `bench_gate.py`, best of 3, on an 8-core Xeon with Python 3.13, σ = rs. The
"ties" rows use coordinates floored to multiples of 1/50:

| n | ties | #layers | layers (Prym C++) | layers (oracle O(n²)) | gate | d via Fenwick |
|---|---|---|---|---|---|---|
| 10,000 | no | 190 | 0.002 s | 0.68 s | 0.001 s | 0.007 s |
| 10,000 | yes | 99 | 0.002 s | 0.59 s | 0.001 s | 0.005 s |
| 100,000 | no | 625 | 0.028 s | — | 0.016 s | 0.089 s |
| 100,000 | yes | 99 | 0.025 s | — | 0.012 s | 0.059 s |
| 1,000,000 | no | 1,987 | 0.48 s | — | 0.32 s | 1.41 s |

Each distance matches the repo's merge-sort count, and each gate is in Layer(P) at exactly that
distance from σ.

**Not done here.** BrokenLocks at large n would need a count of position × 2-D dominance pairs
(CDQ divide and conquer, O(n log² n)). Without it, only d(σ, Layer(P)) is computed exactly at
scale, plus the split when σ is known to be lock-preserving.

Tests: `tests/test_layer_gate.py` covers the canonical 231 case, brute force over all n! orders
for n ≤ 6 (distance, unique nearest gate, identity, sandwich, criterion), lock-preserving σ, and
n = 5,000 against merge sort.
