# Protocol

This is the hard protocol Heywood Geblomi set for this repo. All dates are America/New_York (ET).

## Phase 1: build (swap loop as-is)
- `fbs_gyro/fbs.py` implements arXiv:2611.22352 Algorithm 1 as written.
- Any acceleration primitive may only be a read-only layer. Nothing may mutate the swap loop.
- **Phase 1 commit:** `0a895f42e7957e1b5247382bc327da35c2c9f5e3` (head of main after the nine Phase 1 commits `262a6a7`..`0a895f4`).

## Phase 2: frozen swap-selection policy
- **The policy.** Exactly one policy is committed: `policy/FROZEN_POLICY.md` (k\* = head of a FIFO linked list L; see that file for the exact rules).
- **Hash pins.** `policy/FROZEN_POLICY.sha256` pins `fbs_gyro/fbs.py` (the policy source) and `policy/FROZEN_POLICY.md`.
- **Freeze commit:** `b29263c3569df53f9ef83904fe6d2c57294b22ec`.
- **Tag:** `policy-v1-frozen` points at that commit. The `tag-policy` workflow (GitHub Actions, `GITHUB_TOKEN`) created it on the freeze push, because the connector used to push this repo has no tag-creation call. The tag is lightweight.
- **7-day no-edit rule:**
  - Frozen on **2026-12-03 ET**. Unlocks **2026-12-10 00:00 ET**.
  - Until then, neither pinned file may change.
  - `scripts/check_policy_freeze.py` runs in CI (`.github/workflows/ci.yml`) and fails on any hash change before the unlock date.

## Phase 3: baseline
- Three fixed-seed datasets from the same generator (`baseline/datasets.json`): small n = 1000, medium n = 5000, large n = 10000.
- The frozen pipeline runs 20 times per dataset.
- Results are in `baseline/BASELINE.md` and `baseline/*.csv`.

## Phase 4: merge gate
- Any change must run on the **same frozen seeds** (`baseline/datasets.json`) and **beat the baseline distribution** before merging.
- `scripts/compare_to_baseline.py` checks this. For each dataset and lane:
  - **Exact equality:** K\*, swap count and every layer/position hash must equal the baseline. Any difference is a FAIL, because these outputs are deterministic.
  - **Wall-clock:** one-sided Mann–Whitney U, candidate faster than baseline, at α = 0.05.
- **Verdict:**
  - **PASS** requires all of these: every exactness check is equal; at least one (dataset, lane) wall-clock is faster at one-sided p < 0.05; and no (dataset, lane) is slower at one-sided p < 0.05.
  - **FAIL** otherwise.
  - `scripts/compare_to_baseline.py` is added in the Phase 3/4 commit.
- Run it with: `python3 scripts/compare_to_baseline.py --candidate <dir>`.

## Phase 4 candidates (not integrated; vetting decision t1067u)
These came from a read-only scan of Heywood's repos and his vetting decision, both after `policy-v1-frozen` was pushed (at `b29263c`). By rule, **none is integrated during the freeze**; they are listed here. Each is a read-only layer, and none may touch the swap loop in `fbs_gyro/fbs.py`. Any of them must pass the Phase 4 merge gate on the frozen seeds before merging.

1. **Min-swap meter** (read-only cross-check and mechanism witness).
   - **Mechanism:** FenwickSum + `compress_column`-style dense labels. It counts `label_inversions` (pairs out of order by layer). Optional helpers: `front_lift_swaps` and `stable_layer_order`.
   - **Checks:** verify it against `bruteforce.bfs_min_adjacent_swaps` for n ≤ 8, then log its count next to FBS K\* on every run, with a column `minswap_vs_kstar_disagree`.
   - **It is not a substitute for FBS's fairness threshold.** It measures distance to the *layer order*, while FBS measures distance to the *CPP threshold* Δ ≤ Δ\*. These are different targets and the two counts can diverge.
2. **Layer checker** (`fbs_gyro/certify.py`, read-only, **mandatory at the output merge** once integrated).
   - **Source:** a copy, with attribution, of PrymGyroSort `python/receipt.py` @ `31e5f49`: `_Bit2D` (l.65–95) and `sweep_weak_dominance` (l.191–268). It reports rank-lock, layer-separation and tightness counts.
   - **Prym lane:** any violation fails the run.
   - **GyroRank lane:** violations are logged and do not fail the run, because it is the intentional broken control (item 4).
   - **Scan evidence** (tie-heavy integer grid): P had 0 violations at n = 1k and 10k. G had 260 and 38,631 rank-lock violations.
3. **Second Δ0 count** (audit-only witness on the merge-sort initialization pass).
   - **What it computes:** call Prym `exact_rank_2d_fenwick` on a separate (position, attribute) buffer. Then Σ`dom_out` − Σ_v C(m_v, 2) must equal the merge-sort N↗.
   - **Placement:** it must live in a wrapper outside `fbs_gyro/fbs.py`, or wait for the unlock. It is an audit only and never feeds the swap loop.
   - **Scan evidence:** 300/300 exact on random and tie-heavy inputs.
4. **GyroRank lane = intentional broken control.**
   - **Do not patch** the vendored GyroRank header's equal-x bug.
   - The lane is a known-bad reference, kept so the Phase 4 gate can show that it catches regressions. Documented in README, "GyroRank lane: intentional broken control".
   - When the layer checker is integrated, its GyroRank counts are logged and never fail the run.
