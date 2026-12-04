# Phase 3: odd-even transposition FBS — results (draft, not merged)

`table.md`: median of 5 runs, ψ = 0.9. Box: 8 vCPUs (`host.json`); the engine uses 1 process.

## How it works

Round r looks only at pairs (k, k+1) with k ≡ r (mod 2). Those pairs are disjoint, so all eligible ones (σ[k] = μ, strict) are swapped at once with one numpy fancy-index assignment. Each swap still moves N↗ − N↘ by exactly 2μ (Observation 1, pairwise locality), so batching changes nothing in the count.

When a full batch would overshoot, only the leftmost `remaining` eligible pairs of that round are swapped (partial batch).

| case | rounds | swaps per round (mean) |
|---|---|---|
| compas nonfront | 692 | 3,445 |
| compas all | 693 | 3,451 |
| law_school nonfront | 448 | 9,123 |
| law_school all | 446 | 9,134 |
| german_credit | 0 | (K\* = 0) |

## Answers

- **Same K\*?** Yes. The swap count equals K\* on every case and on 250 random tests with ties, and the final Δ meets Δ\* (`tests/test_fast_phase3.py`). Each item pair is swapped at most once: the Kemeny distance to rs equals K\*.
- **Same output as FIFO?** No. The pick order differs, so the output hash differs from the frozen reference on COMPAS and law school. It is equal only when K\* = 0.
- **Speed:** **58–78×** faster than the frozen Python (0.037–0.052 s vs 2.2–4.0 s). That is slower than the compiled FIFO port of Phase 2 (0.023–0.043 s), which keeps the exact output.
- **Cores:** the box has 8 vCPUs, but this engine is single-process. Each round reads the attribute array the previous round just wrote, so the two parities cannot run concurrently. A per-round multi-process split would need about 450–700 synchronisations of whole arrays, each costing more than the ~50–120 µs numpy pass it replaces. The "2× on the swap-heavy middle" from running both parities at once is therefore not available. The win comes from vectorising each round instead.
