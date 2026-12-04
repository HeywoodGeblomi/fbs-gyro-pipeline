# Phase 4: early abort — results (draft, not merged)

Rules: `fbs_gyro/fast/README_phase4.md`. `table.md`: median of 5, ψ = 0.9, 8 vCPUs.

## Engines

| engine | rule | output |
|---|---|---|
| `p4_abort_unbounded` | R2 always (budget never hit): compiled Algorithm 1 | hash-identical to the frozen reference on all 6 cases |
| `p4_abort_1M` | budget 1,000,000 swaps | if K\* > 1M (COMPAS, law school): frozen trajectory truncated at 1,000,000 swaps; **threshold not met** (K\* match = False by design) |
| `p4_weighted_heap` | Algorithm 2 (Appendix C), compiled, lazy-deletion heap | same K\*, meets Δ\*, different order; matches a direct O(n)-scan transcription of Algorithm 2 on 100 random tests |

## Results

- **Exact path:** `p4_abort_unbounded` is **87–97×** faster than the frozen Python, with the identical hash. This is the same compiled FIFO kernel as Phase 2's `p2_c_fifo`.
- **Truncated path:** `p4_abort_1M` takes 0.011–0.012 s (198–338×), but stops at 1,000,000 of 2.38 M (COMPAS) or 4.07–4.09 M (law school) swaps, so it does not reach ψ = 0.9.
- **Algorithm 2:** `p4_weighted_heap` takes 0.08–0.19 s, **3.3–4.5× slower than compiled Algorithm 1**. That is consistent with its O((n + K\*) log n) bound, and it is why rule R4 does not use it as a fallback.

## The 1% pair sample (`sample_estimate.csv`, 5 seeds)

| case | pairs sampled | K\* exact | K\* estimate (median) | worst relative error | sample time | exact setup time |
|---|---|---|---|---|---|---|
| compas nonfront | 259,496 | 2,383,666 | 2,381,527 | 0.9% | 5.8 ms | 1.0 ms |
| compas all | 260,135 | 2,391,763 | 2,402,705 | 1.8% | 6.2 ms | 0.9 ms |
| law_school nonfront | 1,745,838 | 4,087,015 | 4,090,317 | 2.0% | 76 ms | 1.5 ms |
| law_school all | 1,746,760 | 4,073,897 | 4,081,573 | 4.8% | 67 ms | 2.2 ms |
| german_credit (both) | ~5,000 | 0 | 0 | — | 0.2 ms | 0.1 ms |

The exact O(n log n) count (compiled merge sort, plus sort and threshold) is **6–51× cheaper** than the 1% sample and has no error. So the budget decision uses the exact K\* (rule R1), and the sample is reported only because it was asked for.
