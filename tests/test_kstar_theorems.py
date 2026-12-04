"""Theorems A and B, including ties, the minimal counterexamples, and Phase 5.

Theorem A: K* is the minimum Kendall distance from rs to {Delta <= Delta*},
and the frozen loop attains it. Theorem B: the front-first machine's distance
from rs is |V_front| + K*, and that is the minimum over front-first rankings
whose non-front block is fair. Phase 5 attains the same distances and is not
the frozen order.
"""
import itertools

import numpy as np

from fbs_gyro.fbs import concordance_counts, fair_bubble_sort, kemeny_inversions
from fbs_gyro.fast.eng_p4_early_abort import early_abort, weighted_heap
from fbs_gyro.fast.eng_p5_permutation import permutation
from fbs_gyro.machine import run_machine


def _rs(score):
    return sorted(range(len(score)), key=lambda i: (-score[i], i))


def _delta(order, attr):
    up, down = concordance_counts([attr[i] for i in order])
    return abs(up - down)


def _kendall_ids(start, order):
    pos = {item: i for i, item in enumerate(start)}
    seq = [pos[i] for i in order]
    return sum(seq[a] > seq[b] for a in range(len(seq)) for b in range(a + 1, len(seq)))


def _min_kendall(score, attr, delta_star):
    rs = _rs(score)
    best = None
    for perm in itertools.permutations(range(len(score))):
        if _delta(perm, attr) <= delta_star:
            dist = kemeny_inversions(rs, perm)
            if best is None or dist < best:
                best = dist
    return best


def _assert_theorem_a(score, attr, psi):
    res = fair_bubble_sort(score, attr, psi)
    rs = _rs(score)
    kendall = kemeny_inversions(rs, res.order)
    assert res.k_star == res.swaps == kendall == _min_kendall(score, attr, res.delta_star)
    p5 = permutation(score, attr, psi)
    assert p5.k_star == res.k_star
    assert p5.swaps == kemeny_inversions(rs, p5.order) == res.k_star
    assert _delta(p5.order, attr) == res.delta0 - 2 * res.k_star <= res.delta_star
    # The weighted heap still does K* adjacent mu swaps, so the unweighted distance matches.
    w = weighted_heap(score, attr, psi)
    assert w.swaps == w.k_star == res.k_star == kemeny_inversions(rs, w.order)
    assert w.delta_final <= w.delta_star


def _pair_counts(ranks, score):
    rs = _rs(score)
    layers = [int(ranks[i]) for i in range(len(score))]
    nonfront = [i for i in rs if layers[i] != 1]
    v_front = sum(layers[rs[a]] > 1 and layers[rs[b]] == 1
                  for a in range(len(rs)) for b in range(a + 1, len(rs)))
    v_layers = sum(layers[rs[a]] > layers[rs[b]]
                   for a in range(len(rs)) for b in range(a + 1, len(rs)))
    v_nf = sum(layers[nonfront[a]] > layers[nonfront[b]]
               for a in range(len(nonfront)) for b in range(a + 1, len(nonfront)))
    return v_front, v_layers, v_nf, nonfront


def test_signed_change_is_zero_on_a_tie_and_pm_two_otherwise():
    seq = [1.0, 1.0, 0.0, 2.0]
    up, down = concordance_counts(seq)
    base = up - down
    for k, expect in ((0, 0), (1, 2), (2, -2)):
        swapped = seq[:]
        p, q = swapped[k], swapped[k + 1]
        swapped[k], swapped[k + 1] = q, p
        up2, down2 = concordance_counts(swapped)
        sign = (q > p) - (q < p)
        assert (up2 - down2) - base == -2 * sign == expect


def test_budget_truncation_does_not_attain_theorem_a():
    """Stopping at a swap budget below K* leaves Delta above Delta*."""
    score, attr = [4, 3, 2, 1], [0, 1, 2, 3]
    stopped = early_abort(score, attr, "0.9", budget_swaps=0)
    assert stopped.k_star == 3 and stopped.swaps == 0
    assert stopped.delta_final == 6 > stopped.delta_star
    assert kemeny_inversions(_rs(score), stopped.order) == 0


def test_minimal_counterexamples_at_psi_0_9():
    """rs = 0..n-1. K* matches none of the three layer counts in either direction."""
    specs = [
        # n, x=y, layers, K*, V_front, V_layers, V_layers on non-front, Delta0, Delta*
        (4, [0, 1, 2, 3], [1, 2, 3, 4], 1, 0, 0, 0, 3, 1),
        (3, [0, 2, 1], [1, 3, 2], 0, 0, 1, 1, 1, 1),
        (2, [1, 0], [2, 1], 0, 1, 1, 0, 0, 0),
    ]
    for n, xy, layers, k_star, v_front, v_layers, v_nf, delta0, delta_star in specs:
        score = [n - i for i in range(n)]
        data = np.column_stack([xy, xy, score]).astype(float)
        res = run_machine(data, "0.9")
        got = _pair_counts(res.ranks, score)
        assert list(res.ranks) == layers
        assert (res.k_star, res.swaps, res.delta0, res.delta_star) == (k_star, k_star, delta0, delta_star)
        assert got[:3] == (v_front, v_layers, v_nf)
        rs = _rs(score)
        assert kemeny_inversions(rs, res.order) == v_front + k_star
        # Phase 5 on the non-front block attains the same block distance.
        nonfront = got[3]
        if nonfront:
            block = permutation([score[i] for i in nonfront], [xy[i] for i in nonfront], "0.9")
            rebuilt = [nonfront[j] for j in block.order]
            assert block.swaps == k_star == _kendall_ids(nonfront, rebuilt)

    # All-rows K* is not the machine's K*. Chain of 3: machine 0, all rows 1.
    score = [3, 2, 1]
    machine = run_machine(np.column_stack([[0, 1, 2], [0, 1, 2], score]).astype(float), "0.9")
    assert machine.k_star == 0
    assert fair_bubble_sort(score, [0, 1, 2], "0.9").k_star == 1


def test_theorem_a_on_a_grid_with_ties_and_phase5():
    psis = ("0.9", "1")
    for n in range(0, 4):
        for score in itertools.product((0, 1, 2), repeat=n):
            for attr in itertools.product((0, 1, 2), repeat=n):
                for psi in psis:
                    _assert_theorem_a(list(score), list(attr), psi)
    # The Phase 5 order can differ from the frozen order while staying at distance K*.
    score = [0, 0, 0, 0]
    attr = [0, 0, 1, 2]
    ref = fair_bubble_sort(score, attr, "0.9")
    p5 = permutation(score, attr, "0.9")
    rs = _rs(score)
    assert ref.order != p5.order
    assert ref.k_star == p5.swaps == 2
    assert kemeny_inversions(rs, ref.order) == kemeny_inversions(rs, p5.order) == 2


def test_theorem_b_on_a_grid_with_ties_and_phase5():
    for n in range(1, 4):
        for values in itertools.product(itertools.product((0, 1, 2), repeat=n), repeat=3):
            x, y, score = (list(v) for v in values)
            data = np.column_stack([x, y, score]).astype(float)
            res = run_machine(data, "0.9")
            v_front, _, _, nonfront = _pair_counts(res.ranks, score)
            rs = _rs(score)
            assert kemeny_inversions(rs, res.order) == v_front + res.k_star == v_front + res.swaps
            if len(nonfront) >= 2:
                # Subset index order is rs on the block, so this minimum is K* on that block.
                best = _min_kendall(
                    [score[i] for i in nonfront],
                    [x[i] for i in nonfront],
                    res.delta_star,
                )
                assert best == res.k_star
            if not nonfront:
                continue
            block = permutation([score[i] for i in nonfront], [x[i] for i in nonfront], "0.9")
            rebuilt = [nonfront[j] for j in block.order]
            assert _kendall_ids(nonfront, rebuilt) == res.k_star
            front = [i for i in rs if int(res.ranks[i]) == 1]
            assert kemeny_inversions(rs, front + rebuilt) == v_front + res.k_star
            assert _delta(rebuilt, x) <= res.delta_star
