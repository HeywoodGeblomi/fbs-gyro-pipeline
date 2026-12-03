# Protocol

This is the hard protocol Heywood Geblomi set for this repo. All dates are America/New_York (ET).

## Phase 1: build (swap loop as-is)
- `fbs_gyro/fbs.py` implements arXiv:2611.22352 Algorithm 1 as written.
- Any acceleration primitive may only be a read-only layer. Nothing may mutate the swap loop.
- **Phase 1 commit:** `0a895f42e7957e1b5247382bc327da35c2c9f5e3` (head of main after the nine Phase 1 commits `262a6a7`..`0a895f4`).

## Phase 2: frozen swap-selection policy
- **The policy.** Exactly one policy is committed: `policy/FROZEN_POLICY.md` (k\* = head of a FIFO linked list L; see that file for the exact rules).
- **Hash pins.** `policy/FROZEN_POLICY.sha256` pins `fbs_gyro/fbs.py` (the policy source) and `policy/FROZEN_POLICY.md`.
- **Freeze commit and tag:** recorded below, in the commit that follows the freeze.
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
