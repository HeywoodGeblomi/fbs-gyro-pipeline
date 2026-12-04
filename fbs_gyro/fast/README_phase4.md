# Phase 4: early abort with a K* projection

Engine code: `fbs_gyro/fast/eng_p4_early_abort.py` and `fbs_gyro/fast/csrc/fbs_weighted.cpp`.
Benchmark: `bench/fbs_speed/phase4/` (`table.md`, `sample_estimate.csv`).

## Rules (exactness trade-offs)

1. **K\* is exact before any swap.** Δ0 comes from an O(n log n) merge-sort count, and Δ\* from exact `Fraction` arithmetic (the frozen `delta_star_raw`). So K\* = ⌈(Δ0 − Δ\*)/2⌉ is known exactly at setup time.
2. **The 1% pair sample is a diagnostic, never a decision input.** `sample_k_star` draws 1% of the C(n, 2) pairs and extrapolates N↗ − N↘ and K\*. On these datasets the sample is slower than the exact count and only approximate (`sample_estimate.csv`), so the budget rule uses the exact K\*.
3. **Under budget, the run is exact.** If K\* ≤ budget, Algorithm 1 (FIFO head policy, compiled) runs to the end. The output is byte-identical to the frozen `fbs_gyro/fbs.py`.
4. **Over budget, the run stops and is inexact by rule.** If K\* > budget, Algorithm 1 runs for exactly `budget` swaps and stops.
   - The output is the frozen trajectory truncated after `budget` swaps.
   - The CPP threshold is **not** met, and the result says so: `delta_final > delta_star`, so `meets_threshold = False` in the harness.
   - Run time is O(n log n + budget). That is the hard bound, and exactness is what pays for it.
5. **Algorithm 2 is not the over-budget fallback.**
   - The paper does define a weighted variant: Algorithm 2, Appendix C of arXiv:2611.22352, a min-heap keyed by the score gap c[k] = |S[k] − S[k+1]|. Its bound is O((n + K\*) log n) (Proposition 4).
   - That bound is **larger** than Algorithm 1's O(n log n + K\*).
   - It still performs all K\* swaps.
   - It optimises the score-gap weighted Kemeny distance, not the unweighted one.
   
   So it cannot give a hard runtime bound for this problem. It is implemented faithfully as engine `p4_weighted_heap` so the claim is measured, not assumed. It reaches the same K\* and the same threshold, but a different output order.
6. **The default budget is 1,000,000 swaps** (`DEFAULT_BUDGET`). It is a parameter, not a tuned value.
