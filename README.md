# fbs-gyro-pipeline

This repository asks which rows lie on the undominated front of two lower-is-better objectives, then how the remaining rows should be ordered so that their segment meets a Fair Bubble Sort fairness threshold on a protected attribute (an independent reimplementation of arXiv:2611.22352, pipelined with GyroRank / PrymGyroSort lanes).

### Quickstart

```bash
make
python3 -m pytest -q tests
python3 experiments/run.py
python3 scripts/check_layer_swap_theorem.py
python3 scripts/front_first.py --input data.csv --psi 0.9 --out order.csv
```

### Reproducible check

| Check | Command | Expected | Recorded (date, host, commit) |
| --- | --- | --- | --- |
|  |  |  |  |
|  |  |  |  |
|  |  |  |  |

Requirements stated in this README: g++ (C++17), Python ≥ 3.9, numpy, pytest. Nothing touches the network at build time or run time. `results/` comes from `experiments/run.py`; `scripts/check_layer_swap_theorem.py` is a finite check of a proved min-swap count (`n <= 8`). Fill this table from a fresh run.

### Non-claims

The scope language already in this README, kept as is:

> **Phase 5 is not bubble sort.** The engine `fbs_gyro/fast/eng_p5_permutation.py` builds an optimal order directly and applies it as one rearrangement. That order is not produced by adjacent swaps and is not the frozen FBS order. Its Kendall distance to rs equals K\* and it meets Δ\* (Theorem A). See `fbs_gyro/fast/README_phase5.md`. The frozen `fbs_gyro/fbs.py` and the front-first machine do not call it.

> **The dominance front is primary.** The machine (`fbs_gyro/machine.py`, CLI `scripts/front_first.py`) ranks rows with PrymGyroSort `exact_rank_2d_fenwick`, seals the rank-1 front and places it first. FBS (the frozen `fbs_gyro/fbs.py`, imported read-only) then orders only the non-front rows for fairness. FBS never moves, reorders or sees a front row.

The GyroRank lane is documented in this README as an intentional broken control.

---

This repo answers one question: which rows are on the undominated (Pareto) front of two lower-is-better objectives, and how should every other row be ordered so that their segment meets Fair Bubble Sort's fairness threshold ψ on a protected attribute?

> **Phase 5 is not bubble sort.** The engine `fbs_gyro/fast/eng_p5_permutation.py` builds an optimal order directly and applies it as one rearrangement. That order is not produced by adjacent swaps and is not the frozen FBS order. Its Kendall distance to rs equals K\* and it meets Δ\* (Theorem A). See `fbs_gyro/fast/README_phase5.md`. The frozen `fbs_gyro/fbs.py` and the front-first machine do not call it.

## Priority rule

**The dominance front is primary.** The machine (`fbs_gyro/machine.py`, CLI `scripts/front_first.py`) ranks rows with PrymGyroSort `exact_rank_2d_fenwick`, seals the rank-1 front and places it first. FBS (the frozen `fbs_gyro/fbs.py`, imported read-only) then orders only the non-front rows for fairness. FBS never moves, reorders or sees a front row.

## Divergence rules

Where the dominance target and the FBS target disagree, these rules decide. Each is enforced by code and tests (`tests/test_machine.py`).

1. **Front.** The front is every row with layer 1 from PrymGyroSort `exact_rank_2d_fenwick` on `(x, y)`, lower is better on both. Its identity hash is `identity_sha256` (sha256 of the int32 layers); its sealed hash is `front_sha256` (sha256 of the front row ids in output order, `<i8`).
2. **Front order.** Front rows are ordered by descending score, ties by ascending row id. This order is fixed before FBS runs and is identical afterwards.
3. **Pre-FBS order of non-front rows.** FBS starts from rs restricted to the non-front rows: descending score, ties by ascending row id (Algorithm 1, line 1). Layers 2 and higher do not influence the non-front order.
4. **Protected attribute.** Column 0 (`x`), as everywhere else in this repo. `x` is also the first dominance objective.
5. **K\*, Δ0 and Δ\*.** Computed over the non-front segment only, with m = |non-front| and Δ\* = max(⌊(1 − ψ)·C(m, 2)⌋, Δ0 mod 2). The front contributes nothing.
6. **Empty or full front.** An empty input gives an empty output. A non-empty input always has a non-empty front. If every row is on the front, FBS runs on an empty segment, K\* = 0, and the output is the sealed front. If fewer than 2 rows are off the front, K\* = 0.
7. **Ties.** Rows with identical `(x, y)` share a layer (PrymGyroSort batching). Score ties break by ascending row id. Attribute ties follow FBS §4: σ = 0, never swapped.
8. **Fairness inside the front is not enforced.** The CPP guarantee φ ≥ ψ (up to the Δ0 parity floor) holds for the non-front segment only. φ of the front and of the full output are reported as information, with no guarantee.
9. **GyroRank lane excluded.** The GyroRank lane is this repo's intentional broken control (it batches on equal `x` only) and never feeds the machine. The three-lane pipeline below still runs it as the control.

Benchmark on three public datasets: `bench/RESULTS.md`.

This repo runs three lanes concurrently over one read-only input:
- a **Fair Bubble Sort (FBS)** lane, which permutes a score ranking toward a Continuous Pairwise Parity target;
- two **dominance-layer** lanes, which label each row with its 2-D weak-dominance layer using the C++ headers from [GyroRank](https://github.com/HeywoodGeblomi/GyroRank) and [PrymGyroSort](https://github.com/HeywoodGeblomi/PrymGyroSort). Those headers are vendored byte-for-byte; see `VENDORED.md`.

**FBS credit.** FBS is from A. Ferrara, F. Vitale, A. Miyauchi and F. Bonchi, *Fair Bubble Sort: Provably Optimal Fair Ranking with Continuous Sensitive Attributes*, arXiv:2611.22352v1 (17 Nov 2026). `fbs_gyro/fbs.py` is an **independent reimplementation** of their Algorithm 1 (the unweighted Kemeny case). It is not the authors' code. All theorem, lemma and line numbers below refer to that paper.

## Quick start

```bash
make                                   # builds fbs_gyro/_lib/libgyrorank.so and libprymgyrosort.so
python3 -m pytest -q tests             # all tests
python3 experiments/run.py             # writes results/ (about 1 min on 8 CPUs)
python3 scripts/check_layer_swap_theorem.py   # finite check of the proved min-swap count, n <= 8
python3 scripts/front_first.py --input data.csv --psi 0.9 --out order.csv   # front-first machine
```

Requirements: g++ (C++17), Python ≥ 3.9, numpy, pytest. Nothing touches the network at build time or run time.

## Pipeline

```mermaid
flowchart LR
    D["Shared input<br/>float64 (n,3): x, y, score<br/>flags.writeable = False"] --> F
    D --> G
    D --> P
    subgraph lanes [Lanes run concurrently, no shared mutable state]
      F["FBS lane (process)<br/>fbs.fair_bubble_sort<br/>score = col 2, attribute a = col 0"]
      G["GyroRank lane (thread, ctypes drops GIL)<br/>libgyrorank.so → gyro::execute_gyro_rank<br/>vendor/gyrorank @ d6bbe77"]
      P["PrymGyroSort lane (thread, ctypes drops GIL)<br/>libprymgyrosort.so → gyro::execute_gyro_rank<br/>vendor/prymgyrosort @ 31e5f49"]
    end
    F --> M["Merge by row_id<br/>fbs_position, gyrorank_rank/dom, prym_rank/dom"]
    G --> M
    P --> M
    M --> O["Per lane: identity_sha256 (int32 ranks), sealed front (rank-1 ids + sha256), wall-clock<br/>GyroRank vs Prym disagreements (reported, not patched)"]
```

- **Input.** One `(n, 3)` float64 array, `writeable=False`. Its sha256 is checked before and after every run (`fbs_gyro/pipeline.py`).
- **FBS lane.** Runs in a separate process, because pure-Python FBS holds the GIL. It returns every row's final position, Δ0, Δ\*, K\* and the swap count, and re-checks the Kemeny distance |Inv(rs, r_FBS)|.
- **C++ lanes.** Each lane makes its own contiguous copy of columns `(x, y)` and calls the header's public entry `execute_gyro_rank` through a 5-line `extern "C"` shim (`shim/shim_*.cpp`). The shim also exposes `exact_rank_2d_fenwick`. A test checks that the two entry points are identical for m = 2.
- **Hashes.** `identity_sha256` is the sha256 of the ranks as C-contiguous int32, the same recipe as PrymGyroSort's `python/receipt.py` `ranks_sha256`. The *sealed front* here is the sorted rank-1 row ids plus their sha256. This is the repo's own recipe, not PrymGyroSort's `front.csv` + `MANIFEST.sha256` bundle.
- **FBS has no front.** FBS outputs a total order, not layers, so its "front" fields are not applicable. Its identity hash is over its position vector.

## GyroRank lane: intentional broken control

**The GyroRank lane is deliberately left broken.** It is a *known-bad reference lane*, and it is not going to be fixed. The vendored GyroRank `main` header (@ `d6bbe77`) batches Fenwick updates by equal x only (G lines 138–158), so a same-x point with a strictly better y is not counted as dominating. The header is kept byte-for-byte and **will not be patched**. Its job is to give the Phase 4 merge gate (`PROTOCOL.md`) a lane with a known, reproducible defect, so we can check that the gate catches output regressions.

Evidence:
- **This repo:** on `ties_heavy` data, GyroRank disagrees with both PrymGyroSort and an independent O(n²) oracle. For example, 9,491 of 10,000 rows differ at n = 10k (`results/SUMMARY.md`, `results/disagreements.csv`). On tie-free x, the two lanes are identical.
- **Separate read-only scan:** `sweep_weak_dominance` from PrymGyroSort `receipt.py` counted 38,631 rank-lock violations on GyroRank labels at 10k rows of a tie-heavy integer grid, and 0 on PrymGyroSort's labels.

That layer checker is a Phase 4 candidate and is not yet integrated (see `PROTOCOL.md`). Once integrated, it will log GyroRank violations without failing the run. PrymGyroSort violations will fail it.

## Parity invariant (Observation 1 and Alg. 1 line 4)

- **One pair per swap.** An adjacent swap of the attribute values p then q changes S = N↗ − N↘ by −2·sign(q − p), and no other pair. The change is 0 when p = q, and ±2 when they differ.
- **Parity is preserved.** Δ = |S| therefore keeps the parity of Δ0. If the raw threshold `⌊(1−ψ)·n(n−1)/2⌋` were 0 while Δ0 is odd, the target would be unreachable. That is why Alg. 1 line 4 sets `Δ* ← max(⌊(1−ψ)n(n−1)/2⌋, Δ0 mod 2)`.
- **FBS swaps never cross zero.** FBS only swaps a strict majority-sign pair (`σ[k] = µ`), never a tie. While Δ > Δ\*, that swap changes S by −2µ, so Δ falls by 2 and does not pass through 0. The loop stops after exactly `K* = max(0, ⌈(Δ0 − Δ*)/2⌉)` swaps.

**Theorem A.** On one segment, rs is descending score with ties broken by ascending row id (`fbs.py` lines 104–105). Let m be the length of the segment, Δ0 = Δ(rs), and Δ\* = max(⌊(1−ψ)·C(m, 2)⌋, Δ0 mod 2) (`fbs.py` lines 75–80 and 116–117). Then

K\* = max(0, ⌈(Δ0 − Δ\*)/2⌉)

(`fbs.py` line 118) is the minimum Kendall distance from rs to any order of the segment with Δ ≤ Δ\*. The frozen loop attains it: the number of adjacent swaps it performs (`fbs.py` lines 163–192) and the Kendall distance from rs to its output are both K\*.

**Proof.** Each adjacent swap changes Δ by at most 2, so an order at Kendall distance d has Δ ≥ Δ0 − 2d. If that order is feasible, d ≥ K\*. When Δ0 ≤ Δ\*, K\* = 0 and rs itself is feasible. For the matching upper bound, the loop runs only while Δ > Δ\*. Then Δ ≥ 2: Δ = 1 cannot occur in the loop, because Δ\* is at least Δ mod 2. The sign µ of S is nonzero, and some adjacent pair has sign µ. If none did, the sequence would be weakly monotone against µ and the strict count in the µ direction would be 0. Swapping that pair changes S by −2µ, so Δ falls by exactly 2. The loop therefore stops after exactly K\* swaps on a feasible order. That order is at most K\* adjacent swaps from rs, so its Kendall distance is at most K\*, and the lower bound makes it equal.

Tied scores do not change the argument: they only fix rs, by ascending row id. Tied attribute values change S by 0 and are never the swapped pair. The same identity is what `tests/test_kstar_theorems.py` checks on every score and attribute in {0, 1, 2} for n ≤ 3, including those ties.

**Phase 5 attains the same distance and does not perform the swaps.** `fbs_target_perm` (`fbs_gyro/fast/csrc/fbs_perm.cpp`) inverts exactly K\* strict µ pairs and no others: a stable sort, in the −µ direction, of the shortest prefix of rs whose µ pairs cover the budget, with the boundary item inserted so the remaining budget is µ pairs against that item, and the suffix left in rs order. Equal attribute values stay in rs order, so a tie is not inverted. The Kendall distance to rs is K\*, and Δ on the output is Δ0 − 2K\* ≤ Δ\*. The engine's `swaps` field stores that distance (`eng_p5_permutation.py`); it is not a count of adjacent swaps executed. The output need not be the frozen FIFO order. One witness, ψ = 0.9, all four scores tied at 0 and attributes (0, 0, 1, 2): both orders are at distance K\* = 2, and they differ. The front-first machine does not call this engine.

**Tests** (`tests/test_fbs.py`, `tests/test_kstar_theorems.py`):
- The signed change is −2·sign(q − p), including 0 on a tie.
- Each FBS swap lowers Δ by exactly 2, against an O(n²) recount after every swap.
- The swap count equals K\* and equals |Inv(rs, r_FBS)| (300 random instances, with and without ties).
- For n ≤ 7, BFS over all permutations gives the same minimum swap count as FBS.
- Theorem A on the {0, 1, 2} grid for n ≤ 3, with tied scores and tied attributes, and the Phase 5 distance on that grid.

## How FBS and the headers map (honest version)

**GyroRank and PrymGyroSort do no swaps.** They never mutate an ordering, never flip a sign, and have no parity, threshold, or distance to a reference ranking. They compute a static label (a dominance layer) for each row. Line numbers below refer to the vendored files (G = `vendor/gyrorank/gyro_rank.hpp`, P = `vendor/prymgyrosort/gyro_rank.hpp`).

| Header symbol | G lines | P lines | Closest FBS element | Relation |
|---|---|---|---|---|
| `FenwickSum` + the `dom_out` output of `exact_rank_2d_fenwick` | 70–89, 148/155 | 78–97, 174/181 | Alg. 1 line 3 (count N↗, N↘) | **Same quantity, different technique.** For tie-free data, Σ `dom_out` = number of concordant (x, y) pairs = N↗ for Kendall τ between the two objectives. A test checks this. The headers never form τ or Δ from it. |
| `sortedness_1d` | — | 122–128 | Alg. 1 line 2 (σ array) | Counting only. Fraction of adjacent pairs in order, computed once and **never called**. |
| Weak dominance (inclusive `prefix_max` query) | 147 | 173 | pair orientation ↗/↘ | Definitional. Without ties, two points are comparable iff the pair is concordant in (x, y). So the front is a set of pairwise-discordant rows. Not used by any code. |
| `FenwickMax`, `ranks_out` = `prefix_max + 1` | 48–68, 147–149 | 56–76, 173–175 | none | Novel: layer depth. FBS has no partial order. |
| `compress_column` | 91–110 | 99–120 | none | Novel: y-rank compression for the BIT. |
| `GYRO_SORT` (pdqsort if present, else `std::sort`) | 23–31 | 31–39 | Alg. 1 line 1 (build rs) | A preprocessing sort, not an adjacent-swap engine. |
| `rank_1d` | 161–185 | 187–211 | Alg. 1 line 1 | Builds a 1-D dense rank. Does not move items afterwards. |
| `GyroController::observe/striate/gate`, `Strategy`, `GyroOptions` | — (deleted upstream) | 213–391 | none | Kernel selection only. Cannot change ranks. |
| `execute_gyro_rank` | 187–200 | 430–441 | Algorithm 1 as a whole | A single pass. Not iterative. |
| linked list L, K\*, ±2/parity, Lemma 3, five-block artifact (Prop. 6) | — | — | — | **No counterpart** in either header. |

The full line-by-line mapping, with one-line reasons and quoted paper statements, is in [`docs/MAPPING.md`](docs/MAPPING.md). The rows above are the parts this code relies on.

### Header differences that matter here

GyroRank `main` @ `d6bbe77` batches Fenwick updates by **equal x** (G lines 138–158). PrymGyroSort @ `31e5f49` batches by **identical (x, y)** (P lines 156–184). As a result, in GyroRank a same-x point with a strictly better y does **not** dominate. For example, (0,0) and (0,1) both get rank 1. PrymGyroSort's `docs/RANK_VERIFICATION.md` lists this as a fixed bug, but the fix is not on GyroRank `main`.

The vendored headers are still unpatched (byte-for-byte; see `VENDORED.md`). Since 2026-12-07 the
`gyrorank` lane builds from a patched copy (`patched/gyrorank`, the equal-x tie fix: batch identical
(x, y), as Prym does). The unpatched header was the repo's intentional broken control; it is kept as lane
`gyrorank_legacy`:
- **On tie-free x:** all three lanes match an independent O(n²) layer oracle (`fbs_gyro/oracle.py`).
- **On `ties_heavy` data:** `gyrorank` now matches the oracle and Prym (tests in `tests/test_gyro.py`);
  `gyrorank_legacy` disagrees with both. `results/SUMMARY.md` and `results/disagreements.csv` predate the
  fix and were produced by the unpatched header (now `gyrorank_legacy`).

## Results (from `experiments/run.py`, ψ = 0.9)

Single run per cell. The lanes run concurrently. See `results/SUMMARY.md` for Δ0/Δ\*, layer counts and hashes.

| family | n | FBS wall (s) | GyroRank (ms) | Prym (ms) | K\* = swaps | front G/P | G≠P rows |
|---|---:|---:|---:|---:|---:|---|---:|
| independent | 1000 | 0.10 | 1.55 | 2.82 | 97653 | 7/7 | 0 |
| independent | 2000 | 0.38 | 0.99 | 0.88 | 401490 | 6/6 | 0 |
| independent | 5000 | 2.42 | 3.46 | 2.20 | 2481387 | 9/9 | 0 |
| independent | 10000 | 10.08 | 3.82 | 2.74 | 10156364 | 7/7 | 0 |
| correlated | 1000 | 0.09 | 1.39 | 1.76 | 98484 | 3/3 | 0 |
| correlated | 2000 | 0.37 | 0.92 | 0.75 | 392416 | 4/4 | 0 |
| correlated | 5000 | 2.37 | 2.06 | 1.47 | 2465595 | 6/6 | 0 |
| correlated | 10000 | 10.77 | 3.70 | 3.12 | 10029797 | 5/5 | 0 |
| anti_correlated | 1000 | 0.12 | 1.58 | 1.32 | 98629 | 45/45 | 0 |
| anti_correlated | 2000 | 0.49 | 1.87 | 1.13 | 401331 | 57/57 | 0 |
| anti_correlated | 5000 | 2.76 | 2.76 | 1.71 | 2489652 | 74/74 | 0 |
| anti_correlated | 10000 | 10.64 | 5.06 | 3.72 | 10124315 | 63/63 | 0 |
| ties_heavy | 1000 | 0.10 | 1.21 | 1.56 | 99619 | 38/2 | 945 |
| ties_heavy | 2000 | 0.41 | 2.32 | 0.53 | 399352 | 110/3 | 1892 |
| ties_heavy | 5000 | 2.36 | 2.63 | 2.04 | 2493945 | 236/14 | 4749 |
| ties_heavy | 10000 | 9.79 | 4.09 | 3.89 | 9852578 | 458/24 | 9491 |

**Notes:**
- **K\* barely varies across families.** FBS only sees (score, x), and every family uses `score = 0.5·x + 0.5·u`. The families differ in y, which only the dominance lanes see.
- **FBS scaling.** Run time is O(n log n + K\*) (Proposition 4), and K\* is Θ(n²) in the worst case. Here K\* ≈ 0.2·C(n,2), and CPython does about 1 µs per swap. So FBS goes from about 0.1 s at n = 1k to about 10 s at n = 10k, roughly ×4 per doubling of n. At n = 100k this setup would need about 10⁹ swaps (tens of minutes). The C++ lanes stay in the millisecond range.

## Reading of the paper (ambiguities and deviations, stated rather than guessed)

1. **Observation 1 wording.** It states `Δ(r′) − Δ(r) ∈ {−2, +2}`. The proof of Proposition 1 notes that Δ can stay the same when `N↗ − N↘` crosses zero (Δ = 1). We read Observation 1 as a statement about the *signed* difference, and test it that way. FBS swaps never hit the Δ = 1 case, because `Δ* ≥ Δ0 mod 2`.
2. **"k\* ← any element of L" (line 8).** We take the **head** of L. L is built in ascending position order, and newly eligible positions are appended at the tail. By Theorem 1, any choice gives the same K\* and the same Kemeny distance. The output permutation can differ between choices.
3. **Ties.**
   - **Attribute ties** follow the paper's §4 tie rule: σ = 0, tied pairs are never swapped and count in neither N↗ nor N↘. An adjacent swap of a tied pair changes S by 0 (Theorem A). Lemma 3 still holds with ties: if no adjacent strict ascent exists, the sequence is non-increasing and N↗ = 0.
   - **Score ties** in rs are broken by ascending row id.
4. **ψ is converted exactly** with `Fraction(str(ψ))`, so floating-point error cannot change Δ\*.
5. **Only Algorithm 1 (unweighted) is implemented.** The weighted heap variant (Algorithm 2, Proposition 2) is not.
6. **The paper has one protected attribute; we have two.** The FBS lane uses `x` as the attribute and the score column as `s`. The dominance lanes use `(x, y)`, lower is better.
7. **K\* when Δ0 ≤ Δ\*.** We report `K* = max(0, ⌈(Δ0 − Δ*)/2⌉)`. The paper defines K\* only for Δ0 > Δ\*.

## Min-swap line and the two targets

**Min-swap (proved for these layered targets).** Start at rs: all rows, descending score, ties by ascending row id. Moves are adjacent swaps of that full order. Layers are the PrymGyroSort labels from `scripts/check_layer_swap_theorem.py` (the O(n²) oracle checks the same labels). The two target sets are:

- **T_front.** Every layer-1 row comes before every other row.
- **T_layers.** The layer sequence is non-decreasing. These are the linear extensions of the weak order "smaller layer first."

Let V_front be the pairs that rs places with a layer > 1 before a layer-1 row, and let V_layers be the pairs that rs places with layer(i) > layer(j). The minimum number of adjacent swaps from rs into T_front equals |V_front|. The minimum into T_layers equals |V_layers|. A stable sort attains each count: layer 1 first, rs order kept inside each tier, for T_front; ascending layer, rs order kept inside a layer, for T_layers. BFS matches both counts on 1,400/1,400 instances (seed 2026, n = 2 to 8, 200 per n; `results/layer_swap_check.txt`). That run checks the proof below. It is not the proof. [`docs/MAPPING.md`](docs/MAPPING.md) records the same argument, edited in place from the earlier sketch.

**Proof.** One adjacent swap reverses exactly one pair. The minimum number of adjacent swaps from rs to one particular ranking r equals the number of pairs the two orders rank differently (Kendall τ, the inversion distance). At least that many, because each swap repairs only one disagreement. At most that many: while the orders differ, some adjacent pair is a disagreement — if every adjacent pair agreed with r, the whole ranking would — and swapping it removes exactly that disagreement. Repeating reaches r after that many swaps.

Every ranking in T_layers puts the smaller layer first, so it disagrees with rs on every pair in V_layers, and the distance is at least |V_layers|. The same holds for T_front and V_front, reading the tiers as "layer 1" and "layer greater than 1."

For the matching upper bound, sort rs stably by ascending layer. The result lies in T_layers. A pair changes order only when the earlier row has a strictly higher layer, so the disagreements are exactly V_layers, and the distance equals |V_layers|. For T_front, the stable two-tier sort (layer 1, then everything else) lies in T_front and disagrees on exactly V_front. Either stable order is the unique closest ranking in its target: any other member disagrees on V and on at least one within-tier pair, which the stable order keeps as in rs.

**Why the count needs tiers.** The lower bound is only "at least |V|." Equality needs some target ranking whose disagreements with rs are V and nothing else. Ranked tiers give that ranking: the stable sort. A general poset need not. Counterexample: the only relation is a before b, c is unrelated, and the start is (b, c, a). One relation is violated. One adjacent swap reaches (c, b, a) or (b, a, c), and both still have b before a. The nearest linear extensions are (c, a, b) and (a, b, c), at distance 2. `tests/test_layer_swap_scope.py` records this. Geodesic convexity does not fill the gap. Studený and Kratochvíl, arXiv:2511.11785v5, Theorem 9, show that the linear extensions of posets are exactly the geodetically convex sets in the permutohedral graph. That constrains shortest paths between extensions. It does not make the distance from an outside ranking equal the number of violated relations.

**Theorem B.** Let T_M be the rankings that put every layer-1 row first and whose non-front block has Δ ≤ Δ\*, with Δ\* and K\* computed on that block exactly as the machine computes them (`machine.py` lines 109–121 and 128; divergence rule 5). The minimum Kendall distance from rs to a ranking in T_M is |V_front| + K\*, and the machine output attains it.

**Proof.** Split the pairs of any ranking r in T_M. Every front-first ranking disagrees with rs on exactly the pairs in V_front. Front-versus-front pairs contribute a Kendall cost, which is 0 for the rs order of the front and positive for any other order, so every closest ranking keeps the front as in rs (rules 2 and 3). Pairs inside the non-front block contribute the Kendall distance from rs on those rows to r's block, which is at least K\* by Theorem A. The machine keeps that front order and runs the frozen loop on the non-front rows, so the distance is |V_front| + K\*. Ordering the same block with the Phase 5 permutation is a different ranking in T_M at the same distance, because that permutation is also at distance K\* from the block's rs. The machine does not do that; its block is the frozen loop's output.

Tied scores and tied attribute values are inside this statement. Score ties break by ascending row id on the whole rs and, because the non-front rows are taken from rs in that order, on the block as well. Attribute ties are the 0 case of Theorem A's lemma. The same grid as Theorem A, read through `run_machine`, is the check in `tests/test_kstar_theorems.py`.

**K\* is not a layer-pair count.** |V_front|, |V_layers|, and |V_layers| restricted to non-front pairs are the counts from the min-swap section. None of equality, ≤, or ≥ relates K\* to any of them on every input. Smallest witnesses at ψ = 0.9 with score = n, n−1, …, 1, so rs is rows 0..n−1, and with x = y:

| n | x = y | layers | K\* | \|V_front\| | \|V_layers\| | \|V_layers\| on non-front |
|---:|---|---|---:|---:|---:|---:|
| 4 | (0, 1, 2, 3) | 1, 2, 3, 4 | 1 | 0 | 0 | 0 |
| 3 | (0, 2, 1) | 1, 3, 2 | 0 | 0 | 1 | 1 |
| 2 | (1, 0) | 2, 1 | 0 | 1 | 1 | 0 |

On the chain, the non-front attribute is (1, 2, 3), so Δ0 = 3, Δ\* = 1, and K\* = 1, while every layer count is 0. On n = 3 the non-front pair is out of layer order and K\* = 0. On n = 2 the single non-front row forces K\* = 0 while both full-order counts are 1. The three-lane runner's K\* is a further different number: it is Theorem A on all rows, not on the non-front block. On the n = 3 chain x = y = (0, 1, 2) the machine has K\* = 0 and the all-rows run has K\* = 1.

**Scope.**

- **These two theorems are the unweighted count on the frozen loop.** K\*, Δ0, and Δ\* are computed in `fbs.py` as cited above. Phase 2–5 did not edit `fbs.py` or `machine.py`. The Phase 5 engine attains Theorem A's distance and is not the machine's output. The weighted heap in `fbs_gyro/fast/eng_p4_early_abort.py` also finishes at unweighted distance K\*, because it still performs K\* adjacent µ swaps; the objective it optimises is the score-gap weighted distance, which these theorems do not address. That file's budget path can stop after fewer than K\* swaps, before Δ ≤ Δ\*, and that truncated order is not a Theorem A attainment.
- **The layer min-swap is a different target.** Its setup is the check script: rs, T_front, and T_layers. The distance into T_front is |V_front|, with no fairness constraint. Theorem B adds the constraint on the non-front block, and the extra term is K\*. When K\* > 0 the machine output is a closest member of T_M and is not a closest member of T_front.
- **T_layers is still not the machine's target.** Layers 2 and higher do not set the non-front order (rule 3), so the output fails to lie in T_layers whenever those layers are out of order, and |V_layers| is not a count of swaps the machine runs.
- **The three-lane runner is outside Theorem B.** `fbs_gyro/pipeline.py` starts FBS from rs on every row. Its dominance lanes attach labels. Neither lane measures distance into T_M.

## Protocol, frozen policy and baseline

The repo follows a phased protocol (`PROTOCOL.md`):
- **Phase 1:** this build, with the swap loop as written.
- **Phase 2:** the swap-selection policy is frozen in `policy/FROZEN_POLICY.md` under tag `policy-v1-frozen`. There is a 7-day no-edit rule, enforced in CI by `scripts/check_policy_freeze.py`.
- **Phase 3:** a 20-run baseline on three fixed-seed datasets (`baseline/BASELINE.md`).
- **Phase 4:** a merge gate (`scripts/compare_to_baseline.py`). It requires exact equality of all deterministic outputs, plus a Mann–Whitney U win on wall-clock.

A baseline compared against itself gives exact PASS but overall FAIL, because no lane is faster. That is the intended behaviour.

## Layout

```
vendor/            byte-for-byte headers (+ upstream LICENSE copies), see VENDORED.md
shim/              extern "C" shims, one shared library per header
fbs_gyro/          fbs.py (Algorithm 1), gyro_lanes.py (ctypes), pipeline.py, oracle.py, hashing.py, bruteforce.py
experiments/       datasets.py (fixed-seed generators), run.py
results/           runs.csv, SUMMARY.md, disagreements.csv, merged_n1000_*.csv
scripts/           check_layer_swap_theorem.py, check_policy_freeze.py, run_baseline.py,
                   summarize_baseline.py, compare_to_baseline.py
policy/            FROZEN_POLICY.md + sha256 pins
baseline/          frozen seeds, 20-run logs, stats, BASELINE.md, output arrays
tests/             pytest suite
```

## License

This repository is MIT licensed. See `LICENSE`.

- The pipeline code and documents are MIT.
- The two headers under `vendor/` come from the author's own GyroRank and PrymGyroSort repositories, which are now MIT. They are copied byte-for-byte, so the GyroRank copy still has its old line-2 "Dual licensed" banner; that banner is superseded by the MIT grant. Their license copies are `vendor/gyrorank/LICENSE.upstream` and `vendor/prymgyrosort/LICENSE.upstream`.
- See `NOTICE` and `VENDORED.md`.
