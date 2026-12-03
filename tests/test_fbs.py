import random
from math import comb

import pytest

from fbs_gyro.bruteforce import bfs_min_adjacent_swaps, signed_imbalance
from fbs_gyro.fbs import (concordance_counts, count_discordant_mergesort, delta_star_raw,
                          fair_bubble_sort, kemeny_inversions)


def _instance(rng, n, ties=False):
    s = [rng.random() for _ in range(n)]
    if ties:
        a = [rng.randint(0, max(1, n // 3)) for _ in range(n)]
    else:
        a = [rng.random() + rng.choice([0, 1]) * s[i] for i in range(n)]
    return s, a


def _rs(s):
    return sorted(range(len(s)), key=lambda i: (-s[i], i))


@pytest.mark.parametrize("ties", [False, True])
def test_mergesort_count_matches_bruteforce(ties):
    rng = random.Random(0)
    for _ in range(200):
        n = rng.randint(0, 40)
        a = [rng.randint(0, 5) if ties else rng.random() for _ in range(n)]
        up = sum(a[i] < a[j] for i in range(n) for j in range(i + 1, n))
        down = sum(a[i] > a[j] for i in range(n) for j in range(i + 1, n))
        assert count_discordant_mergesort(a) == down
        assert concordance_counts(a) == (up, down)


def test_signed_imbalance_moves_by_exactly_two_for_any_adjacent_swap():
    """Observation 1, signed form: any adjacent swap of distinct attribute values
    changes N_up - N_down by exactly +-2."""
    rng = random.Random(1)
    for _ in range(300):
        n = rng.randint(2, 30)
        a = [rng.random() for _ in range(n)]
        order = list(range(n)); rng.shuffle(order)
        k = rng.randrange(n - 1)
        before = signed_imbalance(order, a)
        order[k], order[k + 1] = order[k + 1], order[k]
        assert abs(signed_imbalance(order, a) - before) == 2


@pytest.mark.parametrize("ties", [False, True])
def test_every_fbs_swap_reduces_delta_by_exactly_two(ties):
    """Each FBS swap lowers Delta by exactly 2, checked against an O(n^2) recount."""
    rng = random.Random(2)
    for _ in range(150):
        n = rng.randint(2, 40)
        s, a = _instance(rng, n, ties)
        psi = rng.choice([0.0, 0.3, 0.7, 0.9, 1.0])
        prev = [abs(signed_imbalance(_rs(s), a))]

        def check(R, k):
            cur = abs(signed_imbalance(R, a))
            assert cur == prev[0] - 2
            prev[0] = cur

        res = fair_bubble_sort(s, a, psi, trace=True, on_swap=check)
        assert all(x - y == 2 for x, y in zip([res.delta0] + res.deltas, res.deltas))
        assert res.delta_final == abs(signed_imbalance(res.order, a)) <= res.delta_star


@pytest.mark.parametrize("ties", [False, True])
def test_swap_count_equals_k_star(ties):
    rng = random.Random(3)
    for _ in range(300):
        n = rng.randint(1, 120)
        s, a = _instance(rng, n, ties)
        psi = rng.random()
        res = fair_bubble_sort(s, a, psi)
        d_star = max(delta_star_raw(n, psi), res.delta0 % 2)
        k_star = max(0, -(-(res.delta0 - d_star) // 2))
        assert res.swaps == res.k_star == k_star
        assert kemeny_inversions(_rs(s), res.order) == res.swaps   # Theorem 1: d = K*


def test_parity_line():
    # psi = 1 gives raw Delta* = 0; an odd Delta0 forces Delta* = 1 (Alg.1 L4).
    s = [3.0, 2.0, 1.0]
    a = [1.0, 2.0, 3.0]            # positions ascending: all 3 pairs concordant, Delta0 = 3
    res = fair_bubble_sort(s, a, 1)
    assert (res.delta0, res.delta_star_raw, res.delta_star) == (3, 0, 1)
    assert res.swaps == 1 and res.delta_final == 1


@pytest.mark.parametrize("n", range(2, 8))
@pytest.mark.parametrize("ties", [False, True])
def test_matches_bruteforce_min_swaps(n, ties):
    """n <= 7: BFS over all permutations gives the same minimum swap count as FBS,
    and FBS's output is at exactly that Kemeny distance (Theorem 1)."""
    rng = random.Random(100 + n + 10 * ties)
    total = 0
    for _ in range(12):
        s = [rng.random() for _ in range(n)]
        sign = rng.choice([-1, 1])            # strongly (anti-)correlated -> large Delta0
        a = [sign * x + rng.gauss(0, 0.15) for x in s]
        if ties:
            a = [round(v * 3) for v in a]
        psi = rng.choice([0.5, 0.7, 0.8, 0.9, 1.0])
        res = fair_bubble_sort(s, a, psi)
        total += res.swaps
        target = lambda perm: abs(signed_imbalance(perm, a)) <= res.delta_star
        dist, _ = bfs_min_adjacent_swaps(_rs(s), target)
        assert dist == res.swaps == kemeny_inversions(_rs(s), res.order)
        # With the raw (non parity-adjusted) threshold the problem is either
        # identical or infeasible.
        if res.delta_star_raw >= res.delta0 % 2:
            assert res.delta_star == res.delta_star_raw
        else:
            raw = lambda perm: abs(signed_imbalance(perm, a)) <= res.delta_star_raw
            assert bfs_min_adjacent_swaps(_rs(s), raw)[0] == -1
    if n >= 4:
        assert total >= 2 * n   # instances are non-trivial (n <= 3 can need 0 swaps)


def test_psi_zero_is_identity():
    rng = random.Random(5)
    s, a = _instance(rng, 50)
    res = fair_bubble_sort(s, a, 0)
    assert res.swaps == 0 and res.order == _rs(s)


def test_delta_star_exact_fraction():
    assert delta_star_raw(10, "0.9") == 4           # (1-0.9)*45 = 4.5 -> 4
    assert delta_star_raw(10, 0.8) == 9             # float 0.8 parsed exactly as 4/5
    assert delta_star_raw(10, 1) == 0 and delta_star_raw(10, 0) == comb(10, 2)
