# Paper K* vs the repo's swap counts

Written 2026-12-04 (ET). The repo was read at the commit below; line numbers refer to that commit. The scripts here import `fbs_gyro/fbs.py` and `fbs_gyro/oracle.py` from the repo root. Paths are relative to `docs/analysis/minswap/`.
**Repo HEAD: `f023c46af554d5008e1b952a682dbeabca0c20d5`**, "Merge pull request #4 … State Theorems A and B for K*", merged 2026-12-04 3:44 PM ET. PR #5 (research note draft) merged before it, at `52af1cb`.
Paper: arXiv:2611.22352v1, PDF from arxiv.org (35 pages). Page numbers below are PDF pages.

## 1. The paper's K*

**In plain words.** K* is the number of adjacent swaps FBS needs to turn the score ranking rs into a ranking that meets the fairness threshold. Each swap repairs exactly one excess pair, so it lowers the imbalance Δ by 2. K* is therefore just "how far Δ starts above the allowed level, divided by 2, rounded up." It depends only on the starting imbalance and the threshold. It does not depend on which swaps are chosen, and it has nothing to do with layers or dominance.

**Formula.** `K* = ⌈(Δ0 − Δ*)/2⌉` (Proposition 1 and Theorem 1, §5, p. 6). The pieces:
- rs = items in descending score (§3).
- `N↗` / `N↘` = number of pairs whose ranking order agrees / disagrees with the order of the attribute a (§3, CPP definition).
- `Δ(r) = |N↗ − N↘|`, and `Δ0 = Δ(rs)` (§4, p. 4).
- **Fairness target:** CPP φ(r) = 1 − |τ(r, a)| ≥ ψ, which is equivalent to `Δ(r) ≤ Δ* = ⌊n(n−1)/2 · (1−ψ)⌋` (§4, p. 4). Algorithm 1 line 4 (p. 5) makes the threshold parity-safe: `Δ* ← max(⌊(1−ψ)n(n−1)/2⌋, |N↗ − N↘| mod 2)`.
- The paper defines K* only when Δ0 > Δ*. Otherwise rs is already feasible (proof of Theorem 1, Appendix D.2, p. 19).
- It assumes s and a are injective, with ties "w.l.o.g." (§3, Remark).

**Theorem 1 (p. 6):** r_FBS is optimal for Problem 1 under unweighted Kemeny distance, and `d(r_FBS, rs) = K*/C(n,2)`.

## 2. Does the repo compute the same quantity?

| count | what it is | where (HEAD f023c46) |
|---|---|---|
| **Paper K*** (all rows) | `max(0, ⌈(Δ0−Δ*)/2⌉)`, Δ* parity-adjusted: **the same as the paper**, plus `max(0, ·)` for the Δ0 ≤ Δ* case, and the §4 tie rule (tied attribute pairs count in neither N) | `fbs_gyro/fbs.py` l.75–80 (`delta_star_raw`), l.104–105 (rs), l.111–113 (N↗, N↘, Δ0), l.116–118 (Δ*, `k_star`); loop that attains it l.163–192. Used on all rows by the three-lane runner (`fbs_gyro/pipeline.py`) |
| **Machine K*** (non-front block) | the same formula, applied **only to the non-layer-1 rows** (m = \|non-front\|) | `fbs_gyro/machine.py` l.108–111 (front / non-front split), l.118–120 (FBS on the block), l.128 (front + block), l.133 (`k_star=res.k_star`). README divergence rule 5 |
| **Layer-pair count \|V_layers\|** | `#{a<b in rs : l(rs[a]) > l(rs[b])}` | `scripts/check_layer_swap_theorem.py` l.50 (rs at l.49) |
| **Front-pair count \|V_front\|** | `#{a<b in rs : l(rs[a]) > 1 and l(rs[b]) = 1}` | `scripts/check_layer_swap_theorem.py` l.51 |

**Verdict.** The repo's `k_star` is the paper's K*. The layer-pair and front-pair counts are **different quantities**: they measure distance to a layer order, not to a fairness threshold. The repo now says so itself (README l.193, "K\* is not a layer-pair count"). One naming hazard remains: README and MAPPING use the bare symbol "K\*" for both the all-rows number (paper) and the machine's non-front number, and the two differ (see §3).

## 3. Smallest divergences (verified by running code)

**Setup for every case:** rows 0..n−1, score = n, n−1, …, 1 (so rs = 0, 1, …, n−1), protected attribute = x, layers from (x, y), lower is better. K* comes from the repo's own `fbs.py` at f023c46, cross-checked against an independent formula. Layers come from the repo's `oracle.py`, cross-checked against an independent peeling algorithm. Both agreed on every case.

**Search** (`paper_kstar_bruteforce.py`, output in `paper_kstar_bruteforce_out.txt`): every n ≤ 4, every x and y in {0..n−1}^n (all order types, ties included), and every threshold (ψ = 1 − r/C(n,2) for every r, so every reachable Δ*), plus ψ = 0.9. That is 527,983 cases in total (524,288 at n = 4). Any rs is a relabelling of 0..n−1, so fixing the scores loses nothing.

**Direction K* < count. Smallest n = 2.** n = 1 is impossible, because every count is 0.
- x = y = (1, 0), ψ = 0.9 (or any ψ): layers (2, 1). **Paper K* = 0** (Δ0 = 1, Δ* = max(0, 1) = 1). **|V_layers| = |V_front| = 1.** This confirms the memory note. The search's first hit was an equivalent case, x = (0, 0), y = (1, 0).

**Direction K* > count. Smallest n = 3, not 4.**
- **n = 2 can never work, for any input or ψ:** Δ0 ≤ 1, and Δ* ≥ Δ0 mod 2, so K* = 0. The brute force agrees.
- **n = 3 witness:** x = y = (0, 1, 2), ψ = 0.9. Layers (1, 2, 3), so **|V_layers| = |V_front| = 0**. **Paper K* = 1** (Δ0 = 3, Δ*raw = ⌊0.1·3⌋ = 0, Δ* = 1, K* = ⌈2/2⌉ = 1). The search's first hit was x = (0, 0, 1), y = (0, 0, 0), ψ = 0.9 (or 2/3): layers (1, 1, 2), K* = 1, both counts 0.
- **The memory note's n = 4 case is the machine's K*, not the paper's.** For x = y = (0, 1, 2, 3) at ψ = 0.9, the **paper K* on all rows is 3**. The **machine K* on the non-front block** (attribute (1, 2, 3)) is 1. Both layer counts are 0. The README table (l.195–199) lists the machine number and calls it "K\*". README l.201 itself notes that the all-rows K* on the n = 3 chain is 1.
- For the machine K*, n = 4 really is the smallest: I searched all x, y in {0..n−1}^n, n ≤ 4, at ψ = 0.9. The first hit is x = (0, 0, 0, 1), y = (0, 1, 1, 0) (all x, y), or x = y = (0, 1, 1, 2) (x = y only). Output is in `paper_kstar_named_cases_out.txt`.

## 4. What links K* to adjacent swaps, and who proves it

**Proved in the paper** (for injective a and s):
- **Proposition 1** (p. 6; proof in App. D.1, p. 18): FBS stops after exactly K* adjacent swaps, and **every adjacent-swap algorithm that outputs a feasible ranking uses at least K* swaps.** So K* = the minimum number of adjacent swaps from rs to a ranking with Δ ≤ Δ* (parity-adjusted).
- **Lemma 1** (p. 6, from Knuth): the shortest swap path to a ranking r has length |Inv(rs, r)|.
- **Theorem 1** (p. 6; proof in App. D.2, p. 19): K* = min |Inv(rs, r)| over fair r, and FBS attains it.
- **Not proved in the paper:** ties. The "w.l.o.g." remark is not a literal reduction, because breaking an attribute tie creates a pair that counts. Also nothing about layers, fronts, or a front-first machine; the paper has none of these.

**Proved only in the repo** (README @ f023c46; written proofs, not machine-checked):
- **Theorem A** (README l.85–91): the same K* is the minimum Kendall distance to {Δ ≤ Δ*} **including ties** (a tied swap changes S by 0), and the frozen loop attains it. This extends the paper to ties.
- **Theorem B** (README l.187–191): for the front-first machine, the minimum Kendall distance from the full rs to {layer-1 rows first, non-front block with Δ ≤ Δ*_block} is **|V_front| + K*_nonfront**, and the machine attains it. Equivalently, K*_nonfront is the exact minimum number of swaps to make the non-front block fair once the front is first.
- **Layer lemma** (README l.170–185): min swaps into T_front = |V_front| and into T_layers = |V_layers|. There is no fairness constraint in this lemma.
- **No equality or inequality** links K* to the layer counts. That is witnessed in the README table and confirmed in §3.

**My independent checks of the repo's claims** (`repo_theorems_ab_check.py`, output in `repo_theorems_ab_check_out.txt`): a brute-force minimum over all permutations, for n ≤ 6, x and y in {0,1,2}^n (x = y for n = 5, 6), distinct scores plus a tied-score grid for n ≤ 4, and ψ ∈ {0, 0.5, 0.9, 1}. That is 478,008 cases: **Theorem A held on 478,008/478,008 and Theorem B on 478,008/478,008**, with no failures. Earlier I proved the layer lemma and checked it in Lean (`FINDINGS.md`, `lean/LayerSwap.lean`).

**Flags (unproved or limited):**
- The repo's Theorems A and B are proofs in prose only. The repo tests them on the {0,1,2} grid for n ≤ 3. My brute force reaches n ≤ 6. That is evidence, not a proof. I read their arguments and found no gap.
- "K\*" is ambiguous across files: the all-rows number (paper, pipeline) and the non-front number (machine, Theorem B, README table) differ.
- The paper's results assume no ties. Ties are covered only by the repo's Theorem A.
- The weighted case (Proposition 2) does not give an exact swap minimum, in the paper or in the repo.
