"""Front-first machine: one ranking with an explicit priority rule.

Question answered: who is on the undominated (Pareto) front, and how should
everyone else be ordered so their segment meets FBS's fairness target?

Priority rule: the PrymGyroSort dominance front is primary. It is sealed and
placed first. FBS (the frozen fbs_gyro/fbs.py, imported read-only) runs only on
the non-front rows, after the front.

Divergence rules (all enforced by this module, see README):
  R1 front      = rows with layer 1 from PrymGyroSort `exact_rank_2d_fenwick`
                  on (x, y), lower is better on both.
  R2 front order: descending score, ties by ascending row id. Never changed.
  R3 non-front pre-order: FBS's own Alg.1 line 1 rs restricted to the non-front
                  rows: descending score, ties by ascending row id. Layers > 1 do
                  not influence the non-front order.
  R4 protected attribute: column 0 (x), as in the rest of the repo.
  R5 K*, Delta0, Delta*: computed over the non-front segment only, with
                  m = |non-front| and Delta* = max(floor((1-psi) C(m,2)), Delta0 mod 2).
  R6 empty input -> empty output. A non-empty input always has a non-empty
                  front. All rows on the front -> FBS runs on an empty segment,
                  K* = 0, output = sealed front. |non-front| < 2 -> K* = 0.
  R7 ties: identical (x, y) share a layer (PrymGyroSort batching); score ties
                  by row id; attribute ties per FBS section 4 (sigma = 0, never
                  swapped).
  R8 fairness inside the front is not enforced; CPP is guaranteed only on the
                  non-front segment. phi of the front and of the full output are
                  reported as information.
  R9 the GyroRank lanes are excluded and never feed this machine. The vendored
                  GyroRank header was the repo's intentional broken control
                  (equal-x bug); it is kept as lane "gyrorank_legacy". Lane
                  "gyrorank" is now tie-fixed (patched/gyrorank) but still unused here.
"""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from math import comb
from typing import Dict, List

import numpy as np

from . import gyro_lanes
from .fbs import concordance_counts, fair_bubble_sort
from .hashing import ranks_sha256

X_COL, Y_COL, SCORE_COL = 0, 1, 2
PROTECTED_COL = X_COL  # R4


def ids_sha256(ids) -> str:
    """sha256 of row ids, in the given order, as little-endian int64."""
    return hashlib.sha256(np.asarray(ids, dtype="<i8").tobytes()).hexdigest()


def phi_of(attr_in_order) -> float | None:
    """CPP phi = 1 - |N_up - N_down| / C(m,2) for a segment; None if m < 2."""
    m = len(attr_in_order)
    if m < 2:
        return None
    up, dn = concordance_counts(list(attr_in_order))
    return 1 - abs(up - dn) / comb(m, 2)


@dataclass
class MachineResult:
    order: List[int]                 # output row ids, position 1 first
    front_ids: List[int]             # sealed front, in output order (R2)
    front_sha256: str                # ids_sha256(front_ids)
    ranks: np.ndarray                # Prym layers per row (int32)
    identity_sha256: str             # ranks_sha256(ranks), PrymGyroSort recipe
    nonfront_ids_in: List[int]       # non-front rows in R3 pre-order (before FBS)
    nonfront_ids_out: List[int]      # non-front rows after FBS
    k_star: int
    swaps: int
    delta0: int
    delta_star: int
    delta_final: int
    phi_nonfront: float | None
    phi_front: float | None          # info only (R8)
    phi_full: float | None           # info only (R8)
    output_sha256: str               # ids_sha256(order)
    wall_s: Dict[str, float] = field(default_factory=dict)


def run_machine(data: np.ndarray, psi) -> MachineResult:
    """data: (n, 3) float64, columns (x, y, score). Read only; never modified."""
    data = np.asarray(data)
    if data.ndim != 2 or data.shape[1] < 3:
        raise ValueError("data must have shape (n, 3): x, y, score")
    n = data.shape[0]
    t = {}
    if n == 0:  # R6
        empty = np.zeros(0, dtype=np.int32)
        return MachineResult([], [], ids_sha256([]), empty, ranks_sha256(empty), [], [],
                             0, 0, 0, 0, 0, None, None, None, ids_sha256([]),
                             {"rank": 0.0, "seal": 0.0, "fbs": 0.0})

    # Stage 1: rank (R1). Lane-local copy; the caller's array is only read.
    t0 = time.perf_counter()
    mat = np.ascontiguousarray(data[:, [X_COL, Y_COL]], dtype=np.float64)
    ranks, _dom = gyro_lanes.exact_rank_2d_fenwick("prymgyrosort", mat)
    t["rank"] = time.perf_counter() - t0

    # Stage 2: seal (R2, R3).
    t0 = time.perf_counter()
    score = data[:, SCORE_COL].tolist()
    attr = data[:, PROTECTED_COL].tolist()
    is_front = ranks == 1
    by_score = sorted(range(n), key=lambda i: (-score[i], i))
    front_ids = [i for i in by_score if is_front[i]]
    nonfront_in = [i for i in by_score if not is_front[i]]
    front_hash = ids_sha256(front_ids)
    front_frozen = tuple(front_ids)
    t["seal"] = time.perf_counter() - t0

    # Stage 3: FBS on the non-front segment only (R3, R5, R7).
    t0 = time.perf_counter()
    sub_score = [score[i] for i in nonfront_in]
    sub_attr = [attr[i] for i in nonfront_in]
    res = fair_bubble_sort(sub_score, sub_attr, psi)
    nonfront_out = [nonfront_in[j] for j in res.order]
    t["fbs"] = time.perf_counter() - t0

    # The sealed front must be bit-identical after the fairness pass.
    if tuple(front_ids) != front_frozen or ids_sha256(front_ids) != front_hash:
        raise AssertionError("sealed front changed during the fairness pass")

    order = front_ids + nonfront_out
    return MachineResult(
        order=order, front_ids=front_ids, front_sha256=front_hash,
        ranks=ranks, identity_sha256=ranks_sha256(ranks),
        nonfront_ids_in=nonfront_in, nonfront_ids_out=nonfront_out,
        k_star=res.k_star, swaps=res.swaps, delta0=res.delta0,
        delta_star=res.delta_star, delta_final=res.delta_final,
        phi_nonfront=phi_of([attr[i] for i in nonfront_out]),
        phi_front=phi_of([attr[i] for i in front_ids]),
        phi_full=phi_of([attr[i] for i in order]),
        output_sha256=ids_sha256(order), wall_s=t,
    )
