"""Three-lane pipeline over one shared, read-only input.

Input: float64 array of shape (n, 3) with columns (x, y, score), writeable=False.
  * FBS lane (separate process; pure Python is GIL-bound): score = column 2,
    protected attribute a = column 0 (x). Output: final position of every row.
  * GyroRank lane and PrymGyroSort lane (threads; ctypes drops the GIL): each makes
    its own contiguous copy of columns (0, 1) and calls `execute_gyro_rank` from its
    own header. Output: ranks_out (dominance layer) and dom_out. The GyroRank lane
    uses the tie-fixed header by default (patched/gyrorank); pass
    gyrorank_lane="gyrorank_legacy" to run the unpatched vendored header (equal-x bug)
    as the old broken control.
Lanes share no mutable state. Results are merged only at the end, keyed by row id.
"""
from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np

from . import gyro_lanes
from .fbs import fair_bubble_sort, kemeny_inversions, positions_from_order
from .hashing import array_sha256, ranks_sha256, sealed_front

ATTR_COL, Y_COL, SCORE_COL = 0, 1, 2


def fbs_lane(data: np.ndarray, psi) -> dict:
    t0 = time.perf_counter()
    score = data[:, SCORE_COL].tolist()
    attr = data[:, ATTR_COL].tolist()
    res = fair_bubble_sort(score, attr, psi)
    wall = time.perf_counter() - t0
    pos = np.asarray(positions_from_order(res.order), dtype=np.int32)
    rs = sorted(range(len(score)), key=lambda i: (-score[i], i))
    return {
        "lane": "fbs", "wall_s": wall, "positions": pos,
        "swaps": res.swaps, "k_star": res.k_star, "delta0": res.delta0,
        "delta_star_raw": res.delta_star_raw, "delta_star": res.delta_star,
        "delta_final": res.delta_final,
        "kemeny_inversions": kemeny_inversions(rs, res.order),
        "identity_sha256": ranks_sha256(pos),
    }


def gyro_lane(name: str, data: np.ndarray) -> dict:
    t0 = time.perf_counter()
    mat = np.ascontiguousarray(data[:, [ATTR_COL, Y_COL]], dtype=np.float64)  # lane-local copy
    ranks, dom = gyro_lanes.execute_gyro_rank(name, mat)
    wall = time.perf_counter() - t0
    front = sealed_front(ranks)
    return {"lane": name, "wall_s": wall, "ranks": ranks, "dom": dom,
            "layers": int(ranks.max()) if ranks.size else 0,
            "front_size": front["front_size"], "front_sha256": front["front_sha256"],
            "identity_sha256": ranks_sha256(ranks)}


@dataclass
class PipelineResult:
    fbs: dict
    gyrorank: dict
    prymgyrosort: dict
    merged: np.ndarray            # structured array keyed by row_id
    disagreements: np.ndarray     # row ids where GyroRank and Prym ranks differ
    input_sha256_before: str
    input_sha256_after: str


def run_pipeline(data: np.ndarray, psi, gyrorank_lane: str = "gyrorank") -> PipelineResult:
    if data.flags.writeable:
        raise ValueError("pipeline input must be read-only (flags.writeable = False)")
    before = array_sha256(data)
    with ProcessPoolExecutor(max_workers=1) as pp, ThreadPoolExecutor(max_workers=2) as tp:
        f_fbs = pp.submit(fbs_lane, data, psi)
        f_gr = tp.submit(gyro_lane, gyrorank_lane, data)
        f_pr = tp.submit(gyro_lane, "prymgyrosort", data)
        gr, pr, fb = f_gr.result(), f_pr.result(), f_fbs.result()
    after = array_sha256(data)

    n = data.shape[0]
    merged = np.zeros(n, dtype=[("row_id", "i8"), ("x", "f8"), ("y", "f8"), ("score", "f8"),
                                ("fbs_position", "i4"), ("gyrorank_rank", "i4"),
                                ("gyrorank_dom", "i4"), ("prym_rank", "i4"), ("prym_dom", "i4")])
    merged["row_id"] = np.arange(n)
    merged["x"], merged["y"], merged["score"] = data[:, 0], data[:, 1], data[:, 2]
    merged["fbs_position"] = fb["positions"]
    merged["gyrorank_rank"], merged["gyrorank_dom"] = gr["ranks"], gr["dom"]
    merged["prym_rank"], merged["prym_dom"] = pr["ranks"], pr["dom"]
    dis = np.flatnonzero(gr["ranks"] != pr["ranks"])
    return PipelineResult(fb, gr, pr, merged, dis, before, after)
