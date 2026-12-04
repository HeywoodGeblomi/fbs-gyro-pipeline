# Min-swap layer claim in `HeywoodGeblomi/fbs-gyro-pipeline`: findings

Written 2026-12-03 (ET). Produced locally and added to the repo under `docs/analysis/minswap/` (all paths below are relative to that folder). Scripts were run outside the repo checkout.
Repo read through the GitHub connector at `main` = tree `2d7a8822eb78de4d6e05ec4ab8f3c91edd511fb6`. Paper: arXiv:2611.22352v1, read from arxiv.org.

## 0. Verdict

**PROVED** for the statement the repo actually poses (README, "Open question: is the sealed front a minimum-swap path?"), under both of its target readings. The proof is short, it does not use any property of dominance layers (it holds for any labels), and it is machine-checked in Lean 4 core (`lean/LayerSwap.lean`; `#print axioms` shows only `propext, Classical.choice, Quot.sound`, with no `sorryAx`).

**Two framing corrections come first, because they change what "the claim" is:**

1. **The FBS paper does not make this claim.** Its Theorem 1 is about the CPP fairness target. Its K\* is `⌈(Δ0 − Δ*)/2⌉` on one attribute. Layers, dominance, and fronts never appear in the paper (in the full text, "layer" and "Fenwick" never occur, and "dominates" occurs 4 times, only as "FBS dominates the baselines" in the experiments). The layer-pair statement is the **repo's own** candidate, labelled "UNPROVED here" in the README and modelled on the paper's Lemma 1.
2. **There is no Fenwick min-swap meter in the repo yet.** PROTOCOL.md lists it as Phase 4 candidate 1, "not integrated", and docs/MAPPING.md l.127 says "This needs a new function. It doesn't exist today." The 1,400/1,400 result (`results/layer_swap_check.txt`) came from `scripts/check_layer_swap_theorem.py`, which predicts with an **O(n²) double loop**, not a Fenwick tree. The only Fenwick code in the repo is in the vendored headers (`FenwickMax` / `FenwickSum`), which compute the **layers**, not the swap count. I wrote my own Fenwick count (`checks.py`, `label_inversions_fenwick`) and checked it against four other counts (§4).

If "K\* = out-of-order layer pairs" is read as **FBS's K\* equals the layer count**, it is **false**. There is a 3-point counterexample in §5d, and on random instances the two agree only 92 times in 2,000 (4.6%). The README itself says the two targets "can diverge".

## 1. Definitions (with sources)

- **Layer `l(i)`**: the 2-D weak-dominance layer, lower-is-better. `l(i) = 1 + max l(j)` over rows j that weakly dominate i, where q weakly dominates p iff `q.x ≤ p.x`, `q.y ≤ p.y`, and at least one is strict. Layer 1 = undominated. Sources: `fbs_gyro/oracle.py` (`weakly_dominates`, `layer_ranks`); the script takes layers from the vendored PrymGyroSort `execute_gyro_rank` and asserts equality with the oracle (`check_layer_swap_theorem.py`, `run()`). Ties in (x, y) are allowed. Equal points do not dominate each other, so they share a layer.
- **Reference ranking `rs`**: rows by descending score, ties broken by ascending row id (`check_layer_swap_theorem.py` `rs = sorted(range(n), key=lambda i: (-score[i], i))`; same rule in `fbs.py`).
- **Move**: one adjacent swap of positions k, k+1 (`bruteforce.py` `bfs_min_adjacent_swaps`).
- **Target (a), "layers"**: the **set** of all arrangements whose layer sequence is non-decreasing. Code predicate: `all(L[p[k]] <= L[p[k+1]])`. Equal-layer items may be in any order, so this is a set of targets, not one fixed arrangement.
- **Target (b), "front"**: the **set** of all arrangements with every layer-1 row ahead of every other row. Code predicate: no adjacent pair with `L[p[k]] > 1 and L[p[k+1]] == 1`. This is equivalent, because a layer-1 row behind a non-front row forces an adjacent (non-front, front) pair somewhere between them.
- **Predicted count (a)**: `#{a < b positions in rs : l(rs[a]) > l(rs[b])}`. Strict, so **equal-layer pairs are not counted**.
- **Predicted count (b)**: `#{a < b : l(rs[a]) > 1 and l(rs[b]) = 1}`.
- Paper terms, for contrast (§3–5 and Appendix D of arXiv:2611.22352): `Inv(rs, r)`, the Kemeny distance, `Δ = |N↗ − N↘|`, `K* = ⌈(Δ0 − Δ*)/2⌉` (Proposition 1, Theorem 1). Lemma 1 (from Knuth): the shortest adjacent-swap path from rs to r has length `|Inv(rs, r)|`.

**Paper vs code mismatches found:** (i) the claim is not in the paper (above); (ii) the meter is not in the code (above); (iii) the repo uses the symbol K\* for FBS's fairness count, and the layer count is a different quantity (MAPPING.md calls it `K*_layers`). Reusing "K\*" for both invites the false reading in §5d. The script's definitions of targets and counts match the README's wording exactly. I found no mismatch there.

## 2. Theorem

Let items carry labels `f : U → ℕ` (any labels; layers are one case). For an arrangement `p` let
`inv_f(p) = #{positions i < j : f(p_i) > f(p_j)}`. Let `T_f` = the arrangements whose labels are non-decreasing. Then

**min { number of adjacent swaps from p to some r ∈ T_f } = inv_f(p).** The minimum is attained by a stable sort of p by f. Every minimum path swaps only adjacent strict descents, so it never swaps two equal-label items.

- Target (a) is the case `f = l`, `p = rs`.
- Target (b) is the case `f = [l > 1]` (0 for front rows, 1 otherwise). Then `T_f` is exactly target (b), and `inv_f(rs)` is exactly count (b).

## 3. Proof

Write `g(p) = inv_f(p)`.

**3.1 Locality.** An adjacent swap at positions k, k+1 changes the relative order of exactly one pair of items, the two that move. Every other item is either before both or after both, before and after the swap. (This is the paper's Observation 1, "pairwise locality", Appendix D.1.)

**3.2 One swap moves g by at most 1.** By 3.1, only the pair {u, v} at positions k, k+1 can change its contribution to g. If `f(u) = f(v)`, it contributes 0 before and after, so g is unchanged. If `f(u) ≠ f(v)`, it contributes 1 in exactly one of the two orders, so g changes by exactly ±1. In every case, `|Δg| ≤ 1`.

**3.3 g = 0 exactly on the target set.** If labels are non-decreasing, then for i < j, `f(p_i) ≤ f(p_j)`, so no pair counts and g = 0. Conversely, if the labels are not non-decreasing, some adjacent pair has `f(p_k) > f(p_{k+1})`, which counts, so g ≥ 1.

**3.4 Lower bound.** Take any path of m swaps from p to r ∈ T_f. By 3.3, g(r) = 0. By 3.2, each swap lowers g by at most 1. So `0 = g(r) ≥ g(p) − m`, which gives `m ≥ g(p)`.

**3.5 Upper bound.** While g > 0, the arrangement is not in T_f (3.3), so some adjacent strict descent `f(p_k) > f(p_{k+1})` exists. Swapping it lowers g by exactly 1 (3.2, with unequal labels and the pair moving into order). Repeating this reaches g = 0, that is T_f, in exactly g(p) swaps.

**3.6 Equality, and the stable sort.** From 3.4 and 3.5, the minimum is g(p). A stable sort by f puts exactly the pairs with `f(u) > f(v)`, u before v, into the opposite order and keeps every other pair as it was. So the Kendall distance from p to the stable sort is g(p), and by the paper's Lemma 1 that is also its shortest swap distance. It reaches T_f in g(p) swaps, which is the minimum.

**3.7 Equal-layer swaps are never needed.** On a minimum path of g(p) swaps, 3.2 and 3.4 force every swap to lower g by exactly 1. A swap of equal labels lowers g by 0, so no minimum path contains one.

**Projection remark (used only to justify the word-level BFS in `checks.py` §2–3).** Mapping an item path to its label sequence turns each swap into a label-word swap, or a no-op if the labels are equal. Conversely, any label-word swap lifts to a swap of the two items at those positions. So the minimum over item arrangements equals the minimum over label words, and the target only depends on the label word.

**Where a gap could have been, and why it isn't:** (1) *Several targets.* The minimum is over the whole set T_f, and the lower bound 3.4 holds for every r in it at once, so a cleverer choice of tie order cannot help. (2) *Ties.* Equal labels are not counted (3.2), and swapping them never helps (3.7). (3) *Layer structure.* It is not used at all. The theorem is about any labelling, so a bug in the layer code (such as GyroRank's equal-x bug) changes the labels and the count, but not the truth of the identity for whatever labels the code produces.

**What the theorem depends on (stated limits):** it is relative to the one fixed `rs`. If score ties were allowed to resolve any way, the minimum would be a minimum over several starting orders, which is a different number. It uses the strict count; the weak count (≥) is wrong (§5a). It is the distance to the **set** of orders; the distance to one fixed order (for example, layer, then row id) can be larger (§5b).

## 4. Lean 4 formalization (bonus)

`lean/LayerSwap.lean`, Lean 4.35.0, core only (no Mathlib). Items have any type `α`, the label is `f : α → Nat`, and an arrangement is a `List α`. `Step` is one adjacent swap, `Reach k` is k steps, and `Nondec f` is the target set.
Main theorem `LayerSwap.min_swaps_eq_inv`:
`(∃ r, Nondec f r ∧ Reach (inv f l) l r) ∧ (∀ k r, Reach k l r → Nondec f r → inv f l ≤ k)`.
Build: `lean lean/LayerSwap.lean` compiles with no errors and no warnings. `#print axioms` gives `[propext, Classical.choice, Quot.sound]`, the standard three, with no `sorryAx` and no custom axiom. Re-checked on this turn (2026-12-03, about 18:55–18:58 ET): `lean lean/LayerSwap.lean` on Lean 4.35.0 (`eb6cafb7290e`) again printed `[propext, Classical.choice, Quot.sound]`; `python3 checks.py` exited 0 and matched `checks_out.txt` byte for byte. Limits: target (b) is covered by choosing the key `fun x => if lab x = 1 then 0 else 1`. That step, and the equivalence between the code's adjacent predicates and these definitions, is argued in prose (§1–2), not in Lean. Lean checks the abstract theorem, not the repo's Python.

## 5. Tests (all local, fixed seeds)

| check | what | coverage | result |
|---|---|---|---|
| `exhaustive.c` (C, OpenMP) | full item-level BFS over S_n (no projection shortcut), multi-source from the target set; **every** label multiset (all 2^(n−1) compositions) × **every** start order (all n!), targets (a) and (b) | n = 2..10: 1,857,945,600 (start, labelling) pairs at n = 10 alone; 1,956,351,580 in total over n = 2..10 | **0 mismatches**, max distance 45 at n = 10 (= C(10,2), as expected) |
| same, n = 11 | | 1024 × 39,916,800 | **not completed.** Still running after ~52 min with an empty output file; killed at 18:58 ET. Not used as evidence. Its output is not included. |
| negative control | same checker with the weak count (≥) | n = 6 | mismatches reported (720/23,040 ok), so the checker can fail |
| `checks.py` §1 | item-level BFS (my own), **real dominance layers** from two independent layer constructions (peeling vs longest chain, asserted equal), half the instances with (x, y) **and** score ties | n = 2..9: 2,040 instances | 2,040/2,040 both targets; stable sort attains count 2,040/2,040 |
| `checks.py` §2 | word-level BFS, real layers | n = 10, 11, 12: 60 + 30 + 12 | 102/102 both targets |
| `checks.py` §3 | word-level exhaustive over every dense label word | n = 1..7: 52,609 words | all agree, both targets |
| `checks.py` §4 | my Fenwick count vs O(n²) vs merge-sort vs greedy bubble-swap count vs Kemeny distance to the stable sort | 2,415 random sequences, n = 0..1000; plus n = 100,000 Fenwick vs merge sort | 0 disagreements; equal at n = 100,000 |
| `checks.py` §5 | alternative readings | see below | each fails, as expected |

**§5 counterexamples to misreadings (not to the theorem):**
- 5a, weak count: labels (1, 1). The weak count is 1, but 0 swaps are needed.
- 5b, one fixed target instead of the set: rs = [row 1, row 0], both layer 1. The count is 0, but reaching the fixed order "layer, then row id" = [0, 1] takes 1 swap.
- 5c, using the full-layer count for the front target: labels (3, 2, 1). The full count is 3, while the front count and the BFS minimum are both 2.
- 5d, **conflating with FBS's K\***: points (0,1), (1,0), (2,2) with scores 0.1, 0.2, 0.9, so rs = [2, 1, 0] and layers [1, 1, 2]. The layer count is 2. FBS K\* (attribute = x) is 0 at ψ = 0, and 1 at ψ = 0.5 and at ψ = 1. Random n = 2..29 at ψ = 0.9: they are equal on 92/2000.

Not run: the repo's own code (it was not cloned, by rule). I re-implemented its predicate, predictor, and BFS from the source text instead. The repo's PrymGyroSort/GyroRank C++ layer code was not executed; I used my own two layer constructions.

## 6. Side note on the paper's Theorem 1 (not the task, but read)

The chain Observation 1 → Lemma 1 → Lemma 3 → Proposition 1 → Theorem 1 (Appendix D) reads as sound for its own claim (CPP target, injective attribute). Two small points, both already handled in the repo README: Observation 1's `Δ(r′) − Δ(r) ∈ {−2, +2}` fails when N↗ − N↘ crosses 0 (Δ = 1), which Proposition 1's proof handles with the reverse triangle inequality. And the "ties WLOG" remark (§3) is not literally a reduction, because breaking an attribute tie with a total order turns a pair that counted in neither N↗ nor N↘ into one that counts. The repo's tie rule (never swap tied pairs, count them in neither) keeps the lower bound, since a swap still moves N↗ − N↘ by at most 2.

## 7. Files

- `FINDINGS.md`: this file
- `exhaustive.c` (build: `gcc -O2 -fopenmp -o exhaustive exhaustive.c`; run `./exhaustive N`), `exhaustive_out.txt`, `negative_control.txt`
- `checks.py`, `checks_out.txt` (final run; a re-run was byte-identical)
- `PAPER_KSTAR.md` and its scripts: `paper_kstar_bruteforce.py`, `paper_kstar_named_cases.py`, `repo_theorems_ab_check.py`, with `*_out.txt` outputs (run from this folder; they import `fbs_gyro` from the repo root)
- `lean/LayerSwap.lean`
