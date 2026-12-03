# FROZEN_POLICY: swap-selection policy v1

**Status:** frozen. Tag `policy-v1-frozen`. Freeze date 2026-12-03 (America/New_York). No edits before 2026-12-10 00:00 ET (see PROTOCOL.md).

## Policy (exact)

FBS Algorithm 1 line 8 says "k\* ← any element of L". Policy v1 fixes that choice as follows.

1. **Initial build (Alg. 1 line 6).** L is a doubly-linked list. Every position k with σ[k] = µ is appended to L in ascending k (0-based), so the initial head is the leftmost eligible position.
2. **Selection (Alg. 1 line 8).** k\* = the **head** of L.
3. **Maintenance (Alg. 1 lines 17–20).**
   - A position that stops being eligible (σ changes away from µ) is unlinked from wherever it sits.
   - A position that becomes eligible (σ changes to µ) is **appended at the tail**.
   - The three affected positions are visited in the order k\*−1, k\*, k\*+1.

So the policy is **FIFO by time of becoming eligible**, with ties in the initial build broken by ascending position.

**It is not "leftmost eligible" in general.** After the first swap, a newly eligible position to the left of the current head goes to the back of the queue.

Ties and edge rules are those of Phase 1:
- rs breaks score ties by ascending row id;
- attribute-tied pairs (σ = 0) are never in L;
- Δ\* ← max(⌊(1−ψ)·C(n,2)⌋, Δ0 mod 2), with ψ converted exactly via `Fraction(str(ψ))`.

## Policy source

The policy is implemented inside the Phase 1 swap loop. Phase 1 forbids refactoring that loop, so the policy source is the whole file:

| File | sha256 |
|---|---|
| `fbs_gyro/fbs.py` | `e19837b34c2578ea5ac687bc05e3e436e3be96cf38d248be796f0e9f07fb534f` |

Relevant code in that file:
- `insert` appends at the tail;
- `remove` unlinks;
- the initial `for k in range(m)` build;
- `ks = head` selects.

`policy/FROZEN_POLICY.sha256` pins both this file and `fbs_gyro/fbs.py`. CI (`scripts/check_policy_freeze.py`) fails if either hash changes before the unlock date.

## Consequences

By Theorem 1 of arXiv:2611.22352, any policy gives the same K\* and the same unweighted Kemeny distance. The policy only fixes *which* optimal permutation is output, so the run is fully deterministic.
