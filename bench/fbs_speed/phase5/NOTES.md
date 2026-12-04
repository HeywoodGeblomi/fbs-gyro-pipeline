# Phase 5: direct target permutation — results (draft, not merged)

**Breaks the "still bubble sort" identity** (see the README flag and `fbs_gyro/fast/README_phase5.md`). `table.md`: median of 5, ψ = 0.9, 8 vCPUs.

| engine | what | K\* | output = frozen? |
|---|---|---|---|
| `p5_permutation` | O(n log n) construction + O(n log n) certificate (Kendall distance to rs = K\*, Δ_final = Δ0 − 2K\*) | exactly K\* on every case | no |
| `p5_permutation_loopcheck` | the same, plus the compiled adjacent-swap loop run only to confirm its swap count = K\* | exactly K\* | no |

## Results

- **`p5_permutation`:** **1,024–1,637×** faster than the frozen Python on COMPAS and law school (1.4–3.8 ms vs 2.1–3.9 s). Distance is exactly K\*, and the threshold is met.
- **`p5_permutation_loopcheck`:** 82–90×. The verification loop costs about as much as the compiled FIFO port itself.
- **Exactly K\* distance:** yes, on all 6 benchmark cases and 300 random tests with ties. The construction cannot produce anything else; the certificate would raise if it did.
- **Output vs the frozen FIFO output:** different. Every reordering happens in the top J positions of rs, which become sorted by the protected attribute, while the frozen FIFO run spreads its K\* swaps differently. Both are optimal under Theorem 1. They are different rankings.
