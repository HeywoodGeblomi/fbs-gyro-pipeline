# GyroRank / PrymGyroSort headers vs Fair Bubble Sort: function mapping

Prepared 2026-12-03 (America/New_York). Read-only: nothing was written to any repo.

## Sources (pinned)

| Item | Repo @ default-branch commit | Path | Blob SHA |
|---|---|---|---|
| GyroRank header | GyroRank @ `d6bbe77a52a9d2b2692459c225f1cfbe73d9db10` (main, 2026-09-11 9:13 PM EDT) | `include/gyro_rank.hpp` (203 lines) | `660c3539ab96cae6edcc8d9d21f539856ddd0606` |
| | | `docs/REFERENCE.md` | `1c4e57f52c13782ca4f0c68a33cb8dbd1ca58ddd` |
| | | `docs/GYR-AXX-001-Track1.md` | `948a906ec590190e0e7c0af10a22aa4d96949243` |
| PrymGyroSort header | PrymGyroSort @ `31e5f4972202c5af66e46d2096b12fd23dfc9705` (main, 2026-11-28 12:33 PM EST) | `cpp/include/gyro_rank.hpp` (444 lines) | `e9d463239a07835e179fccaca9a936b20830eed8` |
| | | `docs/RANK_VERIFICATION.md` | `71a673cfa15623bd2f916e3309070a187871af4d` |
| | | `docs/RESEARCH_NOTE_v0.1.5.1.md` | `1b0b22dcc8569987937017d65086c7c045a6ecdd` |

**Path mismatch.** Both requested `gyro_rank.h` paths return 404. The real headers are `include/gyro_rank.hpp` and `cpp/include/gyro_rank.hpp`, with `.hpp`, not `.h`. I confirmed this from both repo trees. The blob SHAs match the upstream tree entries.

**Other mismatches:**
- `GyroRank/docs/REFERENCE.md` is titled "GYR-AXX-002 Track 2 — Fenwick reference table", not Track 1.
- The PrymGyroSort header says it is "Vendored ... from GyroRank @ 18b89bd". GyroRank main has moved on since then (d6bbe77, "Collapse GyroRank to Fenwick 2-D + identity. Kill controller.").

Paper: **arXiv:2611.22352v1 [cs.LG], 17 Nov 2026**. Ferrara, Vitale, Miyauchi and Bonchi (Intesa Sanpaolo), "Fair Bubble Sort: Provably Optimal Fair Ranking with Continuous Sensitive Attributes" (NeurIPS 2026 poster). The full text was read from the arXiv PDF.

## FBS reference points (exact statements)

| Tag | FBS element | Where | Statement |
|---|---|---|---|
| F1 | Adjacent-swap engine | §4, Alg. 1 lines 7–24 | Repeatedly swaps any eligible adjacent pair `k*` (line 9). |
| F2 | Adjacent sign array σ and sign flip | Alg. 1 line 2, lines 10–16 | `σ[k] ← sign(A[k+1] − A[k])`. After a swap, the middle sign flips (`σ[k*] ← −σ[k*]`), and the neighbours `k*±1` are recomputed. |
| F3 | CPP fairness target | §3 | `τ(r,a) = (N↗ − N↘)/C(n,2)` and `φ(r) = 1 − \|τ\|`. Constraint `φ ≥ ψ` ⇔ `Δ(r) = \|N↗ − N↘\| ≤ Δ* = ⌊n(n−1)/2·(1−ψ)⌋`. |
| F4 | ±2 per swap and parity | **Observation 1**, plus the parity remark in the proof of Prop. 1 | "Δ(r′) − Δ(r) ∈ {−2, +2}". Each swap preserves the parity of N↗ − N↘, so Alg. 1 line 4 sets `Δ* ← max(Δ*, Δ0 mod 2)`. |
| F5 | Valid swap always exists | **Lemma 3** | "If N↗(r) ≠ N↘(r), then r contains at least one adjacent pair of the majority sign ... whose flip strictly reduces Δ(r) by 2." |
| F6 | K* ceiling / floor | **Proposition 1** | "FBS ... terminates after exactly K* := ⌈(Δ0 − Δ*)/2⌉ swaps. Moreover, any algorithm in A_swap that outputs a feasible ranking uses at least K* swaps." |
| F7 | Optimality | **Theorem 1**, with Lemma 1 (shortest swap path = \|Inv(rs, r)\|) and Lemma 2 (monotone paths suffice) | "r_FBS is an optimal solution of Problem 1 for the unweighted Kemeny distance ... d(r_FBS, rs) = K*/C(n,2)." Weighted case: only the **Prop. 2** bound `w_max/w_min`, plus a conjectured factor of 2. |
| F8 | Merge-sort initialization | Alg. 1 line 3; §4 text; App. B item 6 | N↗ and N↘ are "computed in O(n log n) via a merge-sort–based count". It counts once; it does not sort the ranking. |
| F9 | Linked-list eligible-swap maintenance | Alg. 1 line 6, lines 17–20 | `L ← doubly-linked list of {k : σ[k] = µ}`, with O(1) insert/remove per swap. Weighted Alg. 2 uses a min-heap on `c[k] = \|S[k]−S[k+1]\|`. Runtime is **Prop. 4**: O(n log n + K*) unweighted and O((n + K*) log n) weighted, with K* = Θ(n²) in the worst case. |
| F10 | Five-block artifact | **Proposition 6** (App. E). Proof via Def. 1, Lemmas 5–8 (Merge Lemma 7) | For a = s, ψ = 1, n = 2^t, the **weighted** FBS output is blocks B1–B5, with cost `m(8m²+21m−14)/24`. This feeds Prop. 3 (ratio → (1+√2)/2 ≈ 1.207 vs LP). |

**Wording caveat.** The paper does not say "every swap is forced." In the unweighted case it says the opposite: "any majority-sign adjacent pair is equally good" (§4). What it proves is that each swap makes exactly −2 progress on Δ (Obs. 1 and Prop. 1), so the count K* is forced and the result is optimal (Thm 1). "Forced" appears only in the weighted a = s analysis ("hierarchical merge structure forced by FBS's min-cost rule", App. E).

## Line-by-line mapping

Classes:
- **A2D**: 2-D analogue of FBS swap, sign-flip or parity logic
- **NOV**: novel, with no FBS counterpart
- **NAME**: superficial name overlap only
- **UNREL**: unrelated

"G" means `GyroRank/include/gyro_rank.hpp`; "P" means `PrymGyroSort/cpp/include/gyro_rank.hpp`.

**Headline.** No routine in either header swaps, flips a sign, tracks parity, has a fairness constraint, or measures distance to a reference ranking. Both headers only *label* points with static dominance layers. So no entry is a true A2D. The best case is "A2D (counting only)": it computes a quantity FBS also computes, but never acts on it.

| # | Symbol | G lines | P lines | Closest FBS element | Class | Reason |
|---|---|---|---|---|---|---|
| 1 | `GYRO_SORT` macro (pdqsort, else std::sort) | 23–31 | 31–39 | F8 (merge-sort init) / Alg. 1 line 1 (build rs) | NOV | A comparison sort used for preprocessing. pdqsort's insertion-sort leaf does adjacent moves internally, but nothing exposes or counts them, so any swap reading is metaphor. |
| 2 | `LCG_A`, `LCG_C`, `LCG_DIV` | 35–37 | 43–45 | none | UNREL | PRNG constants. The headers never use them for ranking. |
| 3 | `lcg_next` | 39–42 | 47–50 | none | UNREL | Test-data PRNG. |
| 4 | `lcg_uniform` | 44–46 | 52–54 | none | UNREL | Test-data PRNG. |
| 5 | `class FenwickMax` (ctor, `clear`, `update`, `prefix_max`) | 48–68 | 56–76 | none (closest: F9 as "a data structure maintained per step") | NOV | A prefix-max BIT that propagates layer depth. FBS has nothing like it, and FBS's eligibility structure is a linked list or heap, not a BIT. |
| 6 | `class FenwickSum` (ctor, `add`, `prefix_sum`) | 70–89 | 78–97 | F8 (N↗ count) | **A2D (counting only)** | A BIT prefix count is a standard O(n log n) inversion/concordance counter, the same job as FBS line 3, done with a different technique (BIT instead of merge sort). It has no swap role. |
| 7 | `compress_column` | 91–110 | 99–120 | none (input prep) | NOV | Dense-ranks column 1 for BIT indexing. FBS assumes injective attributes and has no compression step. |
| 8 | `sortedness_1d` | absent | 122–128 | F2 (σ array) | **A2D (counting only)**, dead code | Fraction of adjacent pairs with `col[i] ≤ col[i+1]`, i.e. the share of σ[k] = +1 (ties counted as ordered). Computed once, never updated, and **never called** in P. `observe` re-implements it inline. |
| 9 | `exact_rank_2d_fenwick`, `dom_out` output | 112–159 (150, 155) | 130–185 (176, 181) | F8 / F3 (N↗) | **A2D (counting only)** | **Verified locally:** on 200 random tie-free points, Σ `dom_out` = 9378 = the number of concordant (x, y) pairs = N↗ for Kendall τ between objectives 0 and 1, in both headers. So FenwickSum + `dom_out` is the FBS line-3 count. Nothing ever forms Δ or τ from it, or acts on it. |
| 10 | `exact_rank_2d_fenwick`, `ranks_out` (layer via `prefix_max + 1`) | 112–159 | 130–185 | none | NOV | Longest-dominating-chain depth = nondominated layer. FBS has no partial order and no layers. |
| 11 | Weak-dominance predicate (documented: Track1.md l.24; RANK_VERIFICATION P4; oracle `weakly_dominates`) | implied by 147 (inclusive query) | implied by 173 | F3 (pair orientation ↗/↘) | A2D (definitional only) | For tie-free points, "q dominates p or p dominates q" ⇔ the pair is concordant in (x, y), and "incomparable" ⇔ discordant. So the Pareto front is exactly a set of pairwise-discordant items. This is a mathematical identity; neither header uses it. |
| 12 | Equal-x batch loop | 138–158 (batches by **x only**) | 156–184 (batches by **(x, y)**) | none (closest: FBS tie rule σ = 0, §4 "Handling ties") | NOV | Tie handling for dominance. The FBS tie rule (tied pairs are never swapped) is a different concept. **G still has the equal-x bug** that RANK_VERIFICATION.md says was fixed: G gives (0,0),(0,1) → ranks 1, 1, and the A1209/A3715 case → 1, 1. P gives 1, 2 for both. Verified by compiling both headers. |
| 13 | Documented invariant "query-before-update within a batch" (P comment 156–160; Track1.md "Equal-x + stable ties") | 144–156 | 156–182 | F2 (only the 3 local signs updated after a swap) | NAME | Both are local-update ordering rules, but G/P's rule is about BIT visibility, not about a swap's effect radius. |
| 14 | `rank_1d` | 161–185 | 187–211 | Alg. 1 line 1 (rs = sort by score) | NAME / weak | Builds a dense 1-D rank by sorting, which is like FBS's starting ranking rs. But FBS sorts descending and then moves away from rs; `rank_1d` stops there. No swaps. |
| 15 | `struct GyroOptions` | absent | 213–218 | ψ (fairness threshold) | UNREL | `exact`, `allow_approx_1d` and `memory_*` select a kernel. There is no threshold or trade-off parameter. |
| 16 | `struct GyroFeatures` | absent | 220–230 | none | UNREL | Sampled input statistics. |
| 17 | `enum class Strategy` (Rank1D, Fenwick2D, NestedOrProjection, Approx1D) | absent | 232–238 | none | UNREL | Kernel menu. `NestedOrProjection` (M ≥ 3) silently uses only the first two objectives (line 420), so it is a projection, not exact M ≥ 3. |
| 18 | `GYRO_C1`, `GYRO_C2`, `GYRO_LAMBDA_MEM`, `GYRO_INF` | absent | 240–243 | none | UNREL | Utility-cost constants for the gate. |
| 19 | `GyroController::observe` (sampled `sortedness_0/1`, `uniq_*_hat`) | absent (controller deleted in d6bbe77) | 247–294 | F2 (σ fraction on a sample) | NAME | Adjacent-order fraction on a strided sample in **input** order, used only as a feature. Not a ranking state. |
| 20 | `GyroController::striate` | absent | 296–335 | none | UNREL | Sets cost estimates U[k]. |
| 21 | `GyroController::gate` (both overloads) | absent | 337–383 | none (closest: FBS "pick any eligible k*", line 8) | NAME | Picks a kernel by min U and is keyed by m, so it can't change ranks. G's own header (line 10) says "A selector that cannot change ranks is not a part". |
| 22 | `features()`, `utilities()`, private `feats_`, `U_` | absent | 385–390 | none | UNREL | Accessors. |
| 23 | `execute_gyro_rank_ex` | absent | 393–428 | Alg. 1 overall | UNREL | Dispatch only. `Approx1D` and `Rank1D` run the same code. |
| 24 | `execute_gyro_rank` | 187–200 | 430–441 | Alg. 1 overall | NOV | Public entry. Returns layers and optional dominator counts. One pass, nothing iterative or swap-based. `memory_pressure` is a no-op in G (commented out) and in effect a no-op in P. |
| 25 | Header-doc invariant "Exact O(N log N)" (G l.8) / "Exact M=2 path is FenwickMax only" (P l.10) | 8 | 10 | F9 / Prop. 4 (complexity) | assertion | A stated complexity with no proof in the repo. The RANK_VERIFICATION cite (KLP 1975) covers **maxima**, i.e. the first front, not all layers. FBS proves its complexity (Prop. 4, App. F). |
| 26 | Sealed front (NON_CLAIMS.md, README) | **not in header** | **not in header** | none | NOV (product layer) | Python wrapper: `front.csv` + `report.json` + `MANIFEST.sha256`, checked by `verify_bundle` and `verify_golden.py`. |
| 27 | Identity hash `identity_sha256` | **not in header** | **not in header** (`python/receipt.py` `ranks_sha256`, l.26–28) | none | NOV (product layer) | SHA-256 of the rank-vector bytes. A reproducibility check, not a mathematical invariant. |
| 28 | Five-block artifact (F10) | none | none | F10 | **MISS** | No counterpart. Track1.md's "successive front extraction" (Kung-style peeling, deleted kernel) peels layers. FBS's Merge Lemma merges reversed blocks. Different objects. |
| 29 | Linked-list eligible set (F9) | none | none | F9 | **MISS** | No eligible-move set exists, because there are no moves. |
| 30 | ±2 / parity invariant (F4), K* (F6), Lemma 3 (F5) | none | none | F4–F6 | **MISS** | Nothing in either header is a 2-D analogue of these. |

## Header diff (G `include/gyro_rank.hpp` @ d6bbe77 vs P `cpp/include/gyro_rank.hpp` @ 31e5f49)

Reproduce the full unified diff with `diff -u vendor/gyrorank/gyro_rank.hpp vendor/prymgyrosort/gyro_rank.hpp`.
- **Identical in both:** LCG constants and functions, `FenwickMax`, `FenwickSum`, `compress_column` (logic), `rank_1d`, and the `GYRO_SORT` pdqsort fallback.
- **Only in G:** the copyright and dual-license banner (lines 1–2). The doc says "There is no controller."
- **License now:** this code is now MIT, per `NOTICE`.
- **Only in P:**
  - `<cstring>`, `<limits>`, `<cmath>`, `<cassert>`, `<type_traits>`, `<cstdio>`, and OpenMP includes
  - `sortedness_1d` (unused)
  - `GyroOptions`, `GyroFeatures`, `Strategy`, the `GYRO_*` constants, `GyroController` (`observe`/`striate`/`gate`), and `execute_gyro_rank_ex`
  - In P, `execute_gyro_rank` wraps `_ex`. In G it calls `rank_1d` or `exact_rank_2d_fenwick` directly.
- **Semantic difference in `exact_rank_2d_fenwick`:**
  - G batches by equal **x** (lines 139–142).
  - P batches by identical **(x, y)** (lines 162–168).
  - G is therefore wrong for same-x / different-y pairs (both get rank 1). Confirmed by compiling both headers. That means GyroRank main carries the bug that PrymGyroSort's RANK_VERIFICATION.md lists as fixed ("Bugs found and fixed" #2).
- **Lineage:** P is a vendored older v0.2 (@18b89bd) with the controller. G main later deleted the controller (d6bbe77). Neither header contains χ, Prym, a sealed front, or an identity hash.

## Minimum-swap optimality

**FBS has:** Observation 1 + Lemma 1 + Lemma 3 + Proposition 1 ⇒ Theorem 1. For this repo's tie rule the same statement is Theorem A in the README: an adjacent swap of values p then q changes S = N↗ − N↘ by −2·sign(q − p), hence by 0 or ±2, and K\* = max(0, ⌈(Δ0 − Δ\*)/2⌉) is the minimum Kendall distance from rs to {Δ ≤ Δ\*}. The frozen loop attains it. Theorem B there is the front-first machine: that distance from the full rs is |V_front| + K\*. The proofs are in the README and are not repeated here.

**PrymGyroSort/GyroRank have:** nothing equivalent in the headers. The headers have no reference ranking, no move, and no distance. They compute a static layer label. Upstream, a minimum-swap path to the front is not defined (the PrymGyroSort README says "Not a sort"). This repo defines that path for layered targets; the lemma below is the one the old sketch asked for, now proved for the check script's setup.

Every relevant claim, classified:

| Claim (verbatim) | Source | Class |
|---|---|---|
| "`exact_rank_2d_fenwick` implements **2-D weak-dominance layer ranks** (NSGA-II-style successive nondominated fronts)" | RANK_VERIFICATION.md l.5–6 | Claim under **empirical test** |
| "**11/11** cases: native ≡ layer-rank oracle; all properties PASS." | RANK_VERIFICATION.md l.32; RESEARCH_NOTE l.20 | **Empirical test** (`python/verify_rank_rigor.py`, 11 fixed cases). Two discrepancies: the doc lists P5 "deterministic", but `check_properties` only checks P1–P4. The doc says "random n=20..200", but the script uses n = 50, 200, plus dup_x 60 and front+cloud 100. |
| P1–P4 (ranks ≥ 1; rank-1 ⇔ nondominated; dominance ⇒ strictly smaller rank) | RANK_VERIFICATION.md l.24–27 | **Empirical test** of layer correctness. None of them concerns moves or swaps. |
| "2-objective maxima / nondominated sorting: **O(N log N)** (Kung, Luccio, Preparata 1975). Fenwick/BIT sweeps are a standard engineering realization of that class." | RANK_VERIFICATION.md l.17–18 | **Assertion** (literature citation). Nothing proves it for this code, and KLP 1975 is about maxima, not full layers. |
| "Not a proof of equivalence to every multi-objective library's ranking variant." "mechanical ranking verification only." | RANK_VERIFICATION.md l.51, 53 | An honest non-claim. |
| "Independent O(N²) layer-rank oracle: 11/11 PASS" | RESEARCH_NOTE l.20 | **Empirical test** (repeats the above). The rest of the note is finance-sidecar measurements, with no optimality content. |
| "BNL vs Fenwick identity (N=512, 2048): **PASS** (bit-identical ranks)" | GyroRank REFERENCE.md l.39 | **Empirical test** (an identity check between two layer algorithms). |
| "Exact O(N log N) 2-objective ranking via FenwickMax + FenwickSum." | G header l.8 | **Assertion** |
| "Isolation + proof ... a SHA-256 of the rank vector so a re-run of Fenwick yields the same bits" | PrymGyroSort NON_CLAIMS.md l.5 | **Assertion / reproducibility check.** "Proof" here means a bit-identical rerun, not a mathematical proof. |

**Verdict.** The headers still have no swap theorem. Layer correctness against the 11-case oracle stays an empirical test, and neither header computes a distance. The layered min-swap lemma below is a separate statement, proved for the check script's setup. The write-up in the README ("Min-swap line and the two targets") is that argument. Theorem A, proved in the README next to the parity notes, is the unweighted minimum to Δ ≤ Δ\*. It is not this layer argument. Theorem B, in that same README section, is the machine distance |V_front| + K\*.

**Lemma (proved; this replaces the open sketch).** The move model is `scripts/check_layer_swap_theorem.py`. The reference ranking r_s is every row by descending score, ties by ascending row id. Moves are adjacent transpositions of that full order. Layers are the PrymGyroSort labels, cross-checked against the O(n²) oracle. T_front is the rankings in which every layer-1 row precedes every other row. T_layers is the rankings whose layer sequence is non-decreasing: the linear extensions of the layer weak order.

The minimum of |Inv(r_s, r)| over r in T_layers equals the number of pairs i before j in r_s with layer(i) > layer(j). Call that set V_layers. The minimum over T_front equals the number of pairs i before j in r_s with layer(i) > 1 and layer(j) = 1. Call that set V_front. The old sketch stated only the V_layers count and then said a stable partition meets it; the partition is the T_front case, and its count is |V_front|.

**Proof.** An adjacent swap reverses one pair. Between two fixed orders, the minimum number of adjacent swaps equals the number of pairs they order differently: each swap repairs only one disagreement, and whenever the orders differ some adjacent pair is a disagreement, so swapping those pairs reaches the target order in exactly that many moves. This is Kendall τ distance (the same identity FBS calls Lemma 1). It is used here only as a count of pairwise disagreements. Every ranking in T_layers disagrees with r_s on all of V_layers, so the distance is at least |V_layers|. Likewise for T_front and V_front. A stable sort of r_s by ascending layer lies in T_layers and, because it keeps r_s inside a layer, disagrees on exactly V_layers. The stable partition "layer 1, then the rest, each block in r_s order" lies in T_front and disagrees on exactly V_front. Each therefore meets its lower bound, and each is the unique closest ranking in its target.

The tiers are the reason the disagreements of that one ranking are exactly the forced reversals. For a general poset the adjacent-swap distance to the linear extensions can exceed the number of violated relations. With only a before b, and c unrelated, the start (b, c, a) violates one relation and has distance 2 (`tests/test_layer_swap_scope.py`). Studený and Kratochvíl, arXiv:2511.11785v5, Theorem 9, characterize linear-extension sets as the geodetically convex sets of the permutohedral graph. Convexity constrains paths between extensions. It does not give this pair-count formula.

**Scope the sketch did not state.**

- K\* is defined in `fbs.py` lines 75–80, 113, and 116–118, and the loop that attains it is lines 163–192. rs is lines 104–105. The machine applies that loop to the non-front rows at `machine.py` lines 109–121 and concatenates at line 128. Phase 2–5 did not change either file. Theorem A is that K\* equals the minimum Kendall distance from that rs to {Δ ≤ Δ\*}, ties included (a tied adjacent swap changes S by 0). Theorem B is that the machine's distance from the full rs to its output equals |V_front| + K\*, and that this is the minimum over front-first rankings whose non-front block is fair. The Phase 5 permutation attains the same distances and is not the machine's output; its `swaps` field stores the Kendall distance. The layer lemma is the ±1 pair count for T_front and T_layers. It is not Theorem A. K\* is not equal to, and is not bounded by, |V_front|, |V_layers|, or |V_layers| on the non-front rows. The three smallest witnesses (ψ = 0.9, rs = 0..n−1, x = y) are the README table: n = 4, (0, 1, 2, 3), K\* = 1 and every layer count 0; n = 3, (0, 2, 1), K\* = 0 and |V_layers| on the non-front rows = 1; n = 2, (1, 0), K\* = 0 and |V_front| = 1.
- The front-first machine builds the stable T_front partition of r_s, then runs the frozen loop on the non-front rows. The pre-FBS order is the closest member of T_front, at distance |V_front|. The output stays in T_front. It is a closest member of the Theorem B set T_M, and it is not a closest member of T_front when K\* > 0. Layers above 1 do not order that block, so the output is not in general in T_layers. The three-lane runner never targets T_front, T_layers, or T_M.
- No header function computes the count. A FenwickSum pass over `ranks_out` is still absent, and this change does not add one. The BFS in `scripts/check_layer_swap_theorem.py` (1,400/1,400, seed 2026, n = 2..8, `results/layer_swap_check.txt`) checks the lemma. There is no Lean proof.

The move model the old step 1 asked for is this setup, and the lemma is proved for it. The headers still make no minimum-swap claim.

## Provenance
This is the read-only analysis written before this repo was built. It refers to the upstream files at the pinned commits. Line numbers match the byte-for-byte copies in `vendor/`. The local check that Σ `dom_out` equals the concordant-pair count, and the equal-x tie check, are repeated as tests in `tests/test_gyro.py`. The minimum-swap section above was updated on 2026-12-04: the layered lemma is proved for the check script's setup, and Theorems A and B (the unweighted K\* minimum, and the machine distance |V_front| + K\*) are recorded there against the README proofs. The header mapping above the minimum-swap section is unchanged.
