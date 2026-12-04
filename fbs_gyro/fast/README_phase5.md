# Phase 5: direct target permutation (no adjacent-swap loop)

**This breaks the "still bubble sort" identity.** The output is not produced by adjacent swaps, and it is not the FIFO output of the frozen `fbs_gyro/fbs.py`. The adjacent-swap loop survives only as an optional check.

Engine code: `fbs_gyro/fast/eng_p5_permutation.py`, `fbs_gyro/fast/csrc/fbs_perm.cpp`.
Benchmark: `bench/fbs_speed/phase5/`.

## What it computes

Let μ be the majority sign. A "μ pair" is an item i before item j with sign(A[j] − A[i]) = μ.

1. For each item j in rs order, c_j is the number of earlier items forming a μ pair with j (Fenwick tree over compressed attribute values, O(n log n)).
2. J is the first j with c_0 + … + c_j ≥ K\*, and r = K\* − (c_0 + … + c_{J−1}).
3. The output is:
   - the first J items of rs, stably sorted by attribute in the −μ direction (descending when μ = +1);
   - then item J, placed r positions before the end of that block;
   - then the rest of rs unchanged.

This is exactly where stable insertion sort of rs stands after K\* adjacent swaps. Each of those swaps exchanges a μ pair, so:
- the Kendall distance to rs is exactly K\*;
- Δ_final = Δ0 − 2K\* ≤ Δ\*.

By Theorem 1, any ranking at distance K\* that meets Δ\* is optimal for the unweighted problem. So this output is optimal, but it is a different optimum from the FIFO one.

## Verification

- **`certificate` (default, O(n log n)):** the Kendall distance to rs (Fenwick inversion count) must equal K\*, and Δ recomputed on the output must equal Δ0 − 2K\*. Together these prove that every inverted pair is a μ pair.
- **`loop`:** also runs the compiled adjacent-swap FIFO loop (`fbs_core`) and checks that its swap count equals K\*.

The construction always produces exactly K\* distance. Both checks pass on every benchmark case and on 300 random cases with ties (`tests/test_fast_phase5.py`).

## Trade-off stated plainly

All the reordering is concentrated in the top J positions of rs, which become sorted by the protected attribute. Score order inside that block is discarded. The rest of rs keeps pure score order. FBS's FIFO trajectory spreads its swaps differently. This is a different fairness/score trade-off with the same K\*, and it is not a faster implementation of the same algorithm.
