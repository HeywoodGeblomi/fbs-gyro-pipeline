"""Identity hash and sealed front, in the style of PrymGyroSort python/receipt.py.

identity_sha256: sha256 of the rank vector as C-contiguous int32 bytes
(same recipe as PrymGyroSort `ranks_sha256`). front_sha256: sha256 of the sorted
rank-1 row ids as little-endian int64 bytes (this repo's own recipe; PrymGyroSort's
sealed bundle hashes front.csv files instead, which we do not reproduce).
"""
from __future__ import annotations

import hashlib

import numpy as np


def ranks_sha256(ranks) -> str:
    arr = np.ascontiguousarray(ranks, dtype=np.int32)
    return hashlib.sha256(arr.tobytes()).hexdigest()


def sealed_front(ranks) -> dict:
    ids = np.flatnonzero(np.asarray(ranks) == 1).astype("<i8")
    return {"front_ids": ids, "front_size": int(ids.size),
            "front_sha256": hashlib.sha256(np.sort(ids).tobytes()).hexdigest()}


def array_sha256(a: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
