# Two fairness objectives that look compatible on paper select almost disjoint sets in practice

*Draft 1 of a research note on HeywoodGeblomi/fbs-gyro-pipeline: the dominance-front target and the Fair Bubble Sort CPP threshold are different objectives. The repo supports that; it does not contain the 90.5% divergence figure.*

> **Read this first**
>
> The headline figure (about 90.5% mean 1 − Jaccard, k = front size, 45 runs) is not in the repository at commit 3e82186, and I could not reproduce it. A single deterministic probe under the most natural reading gives 100% on all three datasets. The divergence tables in section 2 are therefore marked as missing, not filled in. The Foundation section also differs from the framing of the request: the repo proves the out-of-tier pair count, and does not contain a proof of K*.

- [Status of each claim](#status-of-each-claim)
- [1. Foundation: adjacent-swap results](#1-foundation-adjacent-swap-results)
- [2. Primary evidence](#2-primary-evidence)
- [3. Fairness target versus fairness outcome](#3-fairness-target-versus-fairness-outcome)
- [4. Open questions](#4-open-questions)
- [Sources](#sources)

## Status of each claim

| Claim | Status | Where |
| --- | --- | --- |
| Min adjacent swaps from rs into T_front (T_layers) equals the out-of-tier pair count \|V_front\| (\|V_layers\|) | Proved in repo | README, docs/MAPPING.md, PR #3 (2c48980) |
| The same counts match BFS on 1,400 of 1,400 small instances | Checked, n ≤ 8 | results/layer_swap_check.txt |
| K* = ⌈(Δ0 − Δ*)/2⌉ is the minimum swap count for the CPP target | Cited from the FBS paper; not re-proved in repo | README, 'Reading of the paper' |
| A separate proof that K* is the exact minimum on the non-front block, and that the machine's distance from rs is \|V_front\| + K* | Not in repo | Recorded outside the repo only |
| The two objectives are different targets and their counts can diverge | Stated in repo | PROTOCOL.md, README |
| On COMPAS, German credit and law school the two selected sets differ on about 90.5% of items (1 − Jaccard, k = front size, 45 runs) | Not found in repo; not reproduced | No file, commit or branch contains it |

## 1. Foundation: adjacent-swap results

Setup. rs is the full ranking by descending score, ties by ascending row id. The dominance layers come from PrymGyroSort, with layer 1 the undominated front. T_front is the set of rankings with every layer-1 row before every other row. T_layers is the set of rankings with non-decreasing layer. V_front counts pairs that rs places with a layer above 1 before a layer-1 row; V_layers counts pairs with layer(i) above layer(j) and i before j.

Settled result. The minimum number of adjacent swaps from rs into T_front is |V_front|, and into T_layers is |V_layers|. The lower bound is that one swap repairs one pair. The upper bound is that a stable sort by layer lands in the target and disagrees with rs on exactly those pairs. PR #3 (merge 2c48980, 2026-12-04) added this proof to the README, and the finite check agrees on 1,400 of 1,400 instances with n from 2 to 8.

Scope limits the repo states itself. The count needs the tiered structure: for a general poset the adjacent-swap distance can exceed the number of violated relations (tests/test_layer_swap_scope.py). The front-first machine starts from the closest member of T_front, then FBS swaps inside the non-front block, so its output stays in T_front but is not in general the closest member, and it is not in general in T_layers.

Status of K*. In this repo K* = ⌈(Δ0 − Δ*)/2⌉ on the non-front rows, with Δ* = max(⌊(1 − ψ)·C(m, 2)⌋, Δ0 mod 2). Its optimality for the CPP target is the FBS paper's result (Ferrara, Vitale, Miyauchi, Bonchi, arXiv:2611.22352, Theorem 1 and Proposition 1), which the repo cites and implements as an independent reimplementation. The README says outright that nothing in its layered proof proves K*, and that K* and the min-swap count are different targets. I searched the README, docs/MAPPING.md, PROTOCOL.md and every remote branch and found no in-repo proof that K* is the exact minimum on the non-front block, nor that the machine's distance from rs is |V_front| + K*. Heywood's records say such a proof exists from 2026-12-04; until it is committed, this note treats K* as the paper's result and the sum formula as unverified.

What this buys. The two targets have separate swap costs: |V_front| to seal the front, and K* to bring the remaining rows to the CPP threshold. That they are counted by different quantities is the formal side of the empirical disagreement below. It does not by itself say the selected sets differ.

## 2. Primary evidence

What the repo does contain: the front-first machine run on the three datasets at ψ = 0.9 (bench/RESULTS.md, raw files checked by sha256, medians of three runs, K* deterministic). Front size k is the set size that the requested 1 − Jaccard comparison would use.

| Dataset | n | Front k | Non-front | Layers | K* (non-front) | Δ0 | Δ* |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| COMPAS | 7,214 | 9 | 7,205 | 64 | 2,383,666 | 7,362,572 | 2,595,241 |
| German credit | 1,000 | 3 | 997 | 55 | 0 | 7,277 | 49,650 |
| Law school | 18,692 | 5 | 18,687 | 416 | 4,087,015 | 25,633,293 | 17,459,264 |

| Dataset | φ non-front | φ front (info) | φ full (info) | ψ |
| :--- | ---: | ---: | ---: | ---: |
| COMPAS | 0.9 | 0.8333 | 0.8978 | 0.9 |
| German credit | 0.9853 | 0.0 | 0.9910 | 0.9 |
| Law school | 0.9 | 0.4 | 0.9003 | 0.9 |

Reading. The sealed front is tiny (3 to 9 rows) against 1,000 to 18,692 rows, and its own φ is far below ψ on German credit and law school. The repo does not enforce fairness inside the front (divergence rule 8). COMPAS and law school need millions of FBS swaps on the non-front block, while German credit needs none.

## Divergence tables (1 − Jaccard)

| Dataset | k | Mean 1 − Jaccard | Runs | Source |
| :--- | ---: | ---: | ---: | :--- |
| COMPAS | 9 | Not in repo | Not in repo | None found |
| German credit | 3 | Not in repo | Not in repo | None found |
| Law school | 5 | Not in repo | Not in repo | None found |
| Average over datasets | | Claimed 0.905, unverified | Claimed 45 | None found |

I searched all 78 commits on all remote branches for Jaccard, 90.5, overlap and divergence tables and found none. Pending a pointer to the run that produced these numbers, this table stays empty rather than being filled from memory.

## Drafter's probe (not the 90.5% protocol)

To see whether the claim is plausible, I ran one deterministic comparison with the repo's frozen fbs.py on the pinned raw files (sha256 equal to the repo's). Assumed protocol, which the repo does not define: selected set A is the layer-1 front of size k; selected set B is the top k positions of the FBS output run on all rows at ψ = 0.9. My front code reproduced the repo's front sizes (9, 3, 5) but I did not compare row ids with the sealed front hashes.

| Dataset | k | \|A ∩ B\| | 1 − Jaccard vs FBS top-k | 1 − Jaccard vs rs top-k | K* on all rows |
| :--- | ---: | ---: | ---: | ---: | ---: |
| COMPAS | 9 | 0 | 1.0 | 1.0 | 2,391,763 |
| German credit | 3 | 0 | 1.0 | 1.0 | 0 |
| Law school | 5 | 0 | 1.0 | 1.0 | 4,073,897 |

This is one deterministic run, not 45, and it gives complete disjointness rather than 90.5%. So the 90.5% must come from a different definition of the selected set or from randomization that the repo does not record. Because k is 3 to 9 out of thousands of rows, a random k-subset would also be nearly disjoint from the front, so any reported figure needs a null baseline to mean anything.

## 3. Fairness target versus fairness outcome

A fairness target is the set (or ordering) an objective says should be selected. A fairness outcome is what a ranking actually delivers when measured: which rows end up selected, and the φ it achieves. The dominance target asks who is undominated on (x, y). The CPP target asks that, over all pairs, the concordance of the protected attribute with rank be balanced to within ψ. One names a set of rows; the other constrains a statistic of the whole order.

The repo's measurements show the two come apart. The sealed front is chosen without reference to φ, and its φ is 0.8333, 0.0 and 0.4 on the three datasets. The full output reaches φ 0.8978 on COMPAS, just below ψ = 0.9, because the sealed front is not reordered; on German credit and law school it stays at or above ψ. The priority rule (front first) resolves the conflict by policy, and the divergence rules record that choice.

Why the gap is the finding. If the two objectives agreed, a single ranking would satisfy both and nothing would need arbitrating. The measured gap says that on real data satisfying one tells you little about the other, so any claim of a fair ranking has to name which target it means. That is a result about the objectives, not a defect of either implementation; the GyroRank equal-x bug is a separate, deliberate control and plays no part in it. The caveat from section 2 applies: the size of the gap is not yet established until the 1 − Jaccard protocol is pinned down.

## 4. Open questions

1. Blended target. Can a target that is a weighted blend (convex combination) of the PrymGyroSort sealed front and the FBS CPP parity threshold keep the adjacent-swap bound tight, that is, stay near the swap distance and K*? If yes, fairness stops being either-or. This is open: the repo gives separate costs (|V_front| and K*) but no result on a mixed target, and the claimed |V_front| + K* distance for the front-first machine is itself not yet in the repo.
2. Base rates. Does the roughly 90% disagreement shrink when conditioning on base-rate balance across groups, or is it structural regardless? This is open: no analysis in the repo conditions on group base rates.
3. Protocol. What exactly is the CPP-selected set (top k of the FBS output, a threshold set, something else), and what produces the 45 runs (seeds, ψ values, subsamples)? Without this the 90.5% cannot be reproduced.
4. Null baseline. With k between 3 and 9, how much disagreement would a random k-subset show, and how far above that is the observed value?
5. Sensitivity. How does disagreement move with ψ and with k, for example k set by the front size versus a fixed k?
6. Front fairness. Would reordering inside the front, or admitting layer 2, move the outcome (φ of the front is 0.0 on German credit), and at what swap cost?
7. Tightness of the foundation. Is K* exactly the minimum swap count on the non-front block, and does the machine's distance from rs equal |V_front| + K*? A committed proof, or a counterexample, would settle the starting point for question 1.

## Sources

| | |
| --- | --- |
| Repo head read | 3e82186 (main, 2026-12-04) |
| Mode | Read-only clone; nothing pushed or edited |
| Draft status | Draft 1, divergence figures pending |

- [README: priority rule, divergence rules, min-swap proof](https://github.com/HeywoodGeblomi/fbs-gyro-pipeline/blob/main/README.md)
- [PR #3 merge 2c48980: layered min-swap proof](https://github.com/HeywoodGeblomi/fbs-gyro-pipeline/commit/2c48980)
- [bench/RESULTS.md: front-first machine on three datasets](https://github.com/HeywoodGeblomi/fbs-gyro-pipeline/blob/main/bench/RESULTS.md)
- [docs/MAPPING.md: scope of the min-swap lemma](https://github.com/HeywoodGeblomi/fbs-gyro-pipeline/blob/main/docs/MAPPING.md)
- [PROTOCOL.md: min-swap meter versus FBS threshold](https://github.com/HeywoodGeblomi/fbs-gyro-pipeline/blob/main/PROTOCOL.md)
- [results/layer_swap_check.txt: 1,400 of 1,400 BFS check](https://github.com/HeywoodGeblomi/fbs-gyro-pipeline/blob/main/results/layer_swap_check.txt)
- [Fair Bubble Sort (Ferrara, Vitale, Miyauchi, Bonchi)](https://arxiv.org/abs/2611.22352)
