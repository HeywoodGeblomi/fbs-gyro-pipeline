"""Fair Bubble Sort (FBS), unweighted Kemeny distance.

Independent reimplementation of Algorithm 1 of
  A. Ferrara, F. Vitale, A. Miyauchi, F. Bonchi,
  "Fair Bubble Sort: Provably Optimal Fair Ranking with Continuous Sensitive
  Attributes", arXiv:2611.22352v1 (17 Nov 2026).
Not the authors' code. Comments "Alg.1 Lk" refer to line k of their Algorithm 1.

Conventions (see README "Reading of the paper"):
  * Positions are 0-based here (the paper is 1-based).
  * rs = items in descending score; equal scores are broken by ascending item id.
  * sigma[k] = sign(A[k+1] - A[k]); a pair (i<j) is "concordant" (N_up) iff A[i] < A[j].
  * Ties in the attribute use the paper's Section 4 tie rule: sigma = 0, never swapped,
    tied pairs count in neither N_up nor N_down.
  * "k* <- any element of L": we take the head of L; insertions go to the tail.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from math import comb, floor
from typing import Callable, List, Optional, Sequence


def _sign(x) -> int:
    return (x > 0) - (x < 0)


def count_discordant_mergesort(a: Sequence) -> int:
    """Number of pairs i<j with a[i] > a[j] (strict), by merge sort. O(n log n).

    This is the merge-sort-based count of Alg.1 L3 (equal values are not counted).
    """
    arr = list(a)
    n = len(arr)
    buf = arr[:]
    inv = 0
    width = 1
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n)
            hi = min(lo + 2 * width, n)
            i, j, k = lo, mid, lo
            while i < mid and j < hi:
                if arr[j] < arr[i]:          # strict: ties are not inversions
                    buf[k] = arr[j]
                    inv += mid - i
                    j += 1
                else:
                    buf[k] = arr[i]
                    i += 1
                k += 1
            while i < mid:
                buf[k] = arr[i]; i += 1; k += 1
            while j < hi:
                buf[k] = arr[j]; j += 1; k += 1
        arr, buf = buf, arr
        width *= 2
    return inv


def count_tied_pairs(a: Sequence) -> int:
    from collections import Counter
    return sum(c * (c - 1) // 2 for c in Counter(a).values())


def concordance_counts(a: Sequence):
    """(N_up, N_down) for the position-ordered attribute array a (Alg.1 L3)."""
    n = len(a)
    n_down = count_discordant_mergesort(a)
    n_up = comb(n, 2) - n_down - count_tied_pairs(a)
    return n_up, n_down


def delta_star_raw(n: int, psi) -> int:
    """floor((1 - psi) * n(n-1)/2), computed exactly with Fraction (Section 4)."""
    psi = Fraction(str(psi)) if not isinstance(psi, Fraction) else psi
    if not (0 <= psi <= 1):
        raise ValueError("psi must lie in [0, 1]")
    return floor((1 - psi) * comb(n, 2))


@dataclass
class FBSResult:
    order: List[int]          # R: item id at each position (0-based positions)
    swaps: int                # number of adjacent swaps performed
    k_star: int               # ceil((Delta0 - Delta*)/2), Delta* parity-adjusted
    delta0: int
    delta_star_raw: int       # floor((1-psi) C(n,2))
    delta_star: int           # max(raw, Delta0 mod 2)  (Alg.1 L4)
    delta_final: int
    n_up: int
    n_down: int
    deltas: Optional[List[int]] = field(default=None, repr=False)  # Delta after each swap (if traced)


def fair_bubble_sort(score: Sequence[float], attr: Sequence[float], psi,
                     trace: bool = False,
                     on_swap: Optional[Callable[[List[int], int], None]] = None) -> FBSResult:
    n = len(score)
    if len(attr) != n:
        raise ValueError("score and attr must have equal length")

    # Alg.1 L1: (R, A) <- arrays initialised according to rs (descending score).
    R = sorted(range(n), key=lambda i: (-score[i], i))
    A = [attr[i] for i in R]

    # Alg.1 L2: sigma[k] <- sign(A[k+1] - A[k]) for k = 1..n-1 (0..n-2 here).
    sigma = [_sign(A[k + 1] - A[k]) for k in range(n - 1)]

    # Alg.1 L3: N_up, N_down by a merge-sort-based count, O(n log n).
    n_up, n_down = concordance_counts(A)
    delta0 = abs(n_up - n_down)

    # Alg.1 L4: parity-safe threshold Delta* <- max(floor((1-psi) n(n-1)/2), |N_up - N_down| mod 2).
    d_raw = delta_star_raw(n, psi)
    d_star = max(d_raw, delta0 % 2)
    k_star = max(0, -(-(delta0 - d_star) // 2))   # ceil((Delta0 - Delta*)/2), >= 0

    # Alg.1 L5: majority sign mu <- sign(N_up - N_down).
    mu = _sign(n_up - n_down)

    # Alg.1 L6: L <- doubly-linked list of {k : sigma[k] = mu}, built in O(n).
    # Array-backed: nxt/prv pointers, -1 = none; in_L marks membership.
    m = max(n - 1, 0)
    nxt = [-1] * m
    prv = [-1] * m
    in_L = [False] * m
    head = tail = -1

    def insert(k):                       # O(1), append at tail
        nonlocal head, tail
        in_L[k] = True
        prv[k] = tail
        nxt[k] = -1
        if tail == -1:
            head = k
        else:
            nxt[tail] = k
        tail = k

    def remove(k):                       # O(1)
        nonlocal head, tail
        in_L[k] = False
        p, q = prv[k], nxt[k]
        if p == -1:
            head = q
        else:
            nxt[p] = q
        if q == -1:
            tail = p
        else:
            prv[q] = p
        prv[k] = nxt[k] = -1

    if mu != 0:
        for k in range(m):
            if sigma[k] == mu:
                insert(k)

    deltas = [] if trace else None
    swaps = 0
    # Alg.1 L7: while |N_up - N_down| > Delta* do
    while abs(n_up - n_down) > d_star:
        # Alg.1 L8: k* <- any element of L (we take the head), O(1).
        ks = head
        if ks == -1:  # cannot happen by Lemma 3 (holds with ties too; see README)
            raise RuntimeError("no eligible swap although Delta > Delta*")
        # Alg.1 L9: swap R[k*] <-> R[k*+1], A[k*] <-> A[k*+1].
        R[ks], R[ks + 1] = R[ks + 1], R[ks]
        A[ks], A[ks + 1] = A[ks + 1], A[ks]
        # Alg.1 L10-22: local update of the (at most) three affected signs.
        for l in (ks - 1, ks, ks + 1):
            if l < 0 or l >= m:
                continue
            s_old = sigma[l]                                  # L11
            if l == ks:
                sigma[l] = -sigma[l]                          # L12-13: middle sign flips
            else:
                sigma[l] = _sign(A[l + 1] - A[l])             # L15: recompute neighbour
            if s_old == mu and sigma[l] != mu:                # L17-18
                remove(l)
            elif s_old != mu and sigma[l] == mu:              # L19-20
                insert(l)
        # Alg.1 L23: N_up <- N_up - mu; N_down <- N_down + mu.
        n_up -= mu
        n_down += mu
        swaps += 1
        if trace:
            deltas.append(abs(n_up - n_down))
        if on_swap is not None:
            on_swap(R, ks)
    # Alg.1 L25: return R.
    return FBSResult(order=R, swaps=swaps, k_star=k_star, delta0=delta0,
                     delta_star_raw=d_raw, delta_star=d_star,
                     delta_final=abs(n_up - n_down), n_up=n_up, n_down=n_down,
                     deltas=deltas)


def positions_from_order(order: Sequence[int]) -> List[int]:
    """1-based position of each item id (the ranking r as a function U -> [n])."""
    pos = [0] * len(order)
    for p, item in enumerate(order):
        pos[item] = p + 1
    return pos


def kemeny_inversions(order_a: Sequence[int], order_b: Sequence[int]) -> int:
    """|Inv(a, b)|: number of item pairs ordered differently by the two orders."""
    pos_a = positions_from_order(order_a)
    return count_discordant_mergesort([pos_a[i] for i in order_b])
