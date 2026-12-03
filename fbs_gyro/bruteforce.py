"""Brute-force BFS over permutations (small n only), used by tests and scripts."""
from __future__ import annotations

from collections import deque
from typing import Callable, Optional, Sequence, Tuple


def bfs_min_adjacent_swaps(start: Sequence[int], is_target: Callable[[Tuple[int, ...]], bool],
                           max_n: int = 8) -> Tuple[int, Optional[Tuple[int, ...]]]:
    """Minimum number of adjacent swaps from `start` to any permutation with is_target.

    Returns (distance, witness) or (-1, None) if unreachable.
    """
    start = tuple(start)
    if len(start) > max_n:
        raise ValueError("brute force limited to small n")
    if is_target(start):
        return 0, start
    seen = {start}
    q = deque([(start, 0)])
    n = len(start)
    while q:
        s, d = q.popleft()
        for k in range(n - 1):
            t = list(s)
            t[k], t[k + 1] = t[k + 1], t[k]
            t = tuple(t)
            if t in seen:
                continue
            if is_target(t):
                return d + 1, t
            seen.add(t)
            q.append((t, d + 1))
    return -1, None


def signed_imbalance(order: Sequence[int], attr: Sequence[float]) -> int:
    """N_up - N_down for a ranking given as item-per-position, O(n^2)."""
    A = [attr[i] for i in order]
    d = 0
    for i in range(len(A)):
        for j in range(i + 1, len(A)):
            d += (A[i] < A[j]) - (A[i] > A[j])
    return d
