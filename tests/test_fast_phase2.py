"""Phase 2: compiled FIFO port (same output) and Fenwick-indexed engines (same K*)."""
import random

from fbs_gyro.fbs import concordance_counts, fair_bubble_sort
from fbs_gyro.fast.engines import all_engines, order_sha256


def _cases(count=200, seed=7):
    rnd = random.Random(seed)
    for c in range(count):
        n = rnd.randint(0, 80)
        score = [rnd.randint(0, 6) if c % 2 else rnd.random() for _ in range(n)]
        attr = [rnd.randint(0, 4) if c % 3 == 0 else rnd.random() for _ in range(n)]
        yield score, attr, ["0", "0.5", "0.9", "0.99", "1"][c % 5]


def _check_fbs_contract(r, ref, attr):
    n = len(attr)
    assert sorted(r.order) == list(range(n))
    assert (r.k_star, r.delta0, r.delta_star) == (ref.k_star, ref.delta0, ref.delta_star)
    assert r.swaps == ref.swaps == ref.k_star
    up, dn = concordance_counts([attr[i] for i in r.order])
    assert abs(up - dn) == r.delta_final <= r.delta_star


def test_c_fifo_matches_frozen_reference_exactly():
    for score, attr, psi in _cases():
        ref = fair_bubble_sort(score, attr, psi)
        r = all_engines()["p2_c_fifo"].fn(score, attr, psi)
        assert order_sha256(r.order) == order_sha256(ref.order)
        _check_fbs_contract(r, ref, attr)


def test_fenwick_engines_same_k_star_and_same_leftmost_policy():
    for score, attr, psi in _cases():
        ref = fair_bubble_sort(score, attr, psi)
        outs = []
        for name in ("p2_c_fenwick", "p2_c_fenwick_prym", "p2_py_fenwick"):
            r = all_engines()[name].fn(score, attr, psi)
            _check_fbs_contract(r, ref, attr)
            outs.append(r.order)
        assert outs[0] == outs[1] == outs[2]      # all three pick the leftmost eligible pair


def test_fenwick_differs_from_fifo_somewhere():
    diffs = 0
    for score, attr, psi in _cases():
        ref = fair_bubble_sort(score, attr, psi)
        diffs += all_engines()["p2_c_fenwick"].fn(score, attr, psi).order != ref.order
    assert diffs > 0          # documents that the pick policy changes the output
