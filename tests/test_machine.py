"""Front-first machine: property tests on seeded random inputs (with ties) and edge cases."""
from fractions import Fraction
from math import comb, floor

import numpy as np
import pytest

from fbs_gyro.fbs import concordance_counts, fair_bubble_sort
from fbs_gyro.hashing import ranks_sha256
from fbs_gyro.machine import ids_sha256, run_machine
from fbs_gyro.oracle import layer_ranks

PSIS = ["0", "0.5", "0.8", "0.9", "0.95", "0.99"]


def _cases(count=120, seed=20261203):
    """Random inputs; about half drawn from a small integer grid to force ties in x, y, score."""
    rng = np.random.default_rng(seed)
    for c in range(count):
        n = int(rng.integers(1, 61))
        if c % 2:
            d = rng.integers(0, 4, size=(n, 3)).astype(np.float64)
        else:
            d = rng.random((n, 3))
            if c % 4 == 0 and n > 1:  # duplicate whole rows
                d[rng.integers(0, n, n // 3)] = d[0]
        d.flags.writeable = False
        yield d, PSIS[c % len(PSIS)]


def _sealed_front_reference(d):
    """Independent seal: brute-force oracle layers, then R2 (score desc, id asc)."""
    lay = layer_ranks(d[:, :2])
    ids = sorted((i for i in range(len(d)) if lay[i] == 1), key=lambda i: (-d[i, 2], i))
    return ids, lay


def test_front_set_order_hash_identical_before_and_after():
    for d, psi in _cases():
        before_ids, lay = _sealed_front_reference(d)
        before_hash = ids_sha256(before_ids)
        res = run_machine(d, psi)
        F = len(before_ids)
        assert res.order[:F] == before_ids                     # order and set
        assert res.front_ids == before_ids
        assert ids_sha256(res.order[:F]) == before_hash == res.front_sha256
        assert (res.ranks == lay).all()
        assert res.identity_sha256 == ranks_sha256(lay)


def test_front_unchanged_across_psi():
    for d, _ in _cases(40, seed=7):
        runs = [run_machine(d, p) for p in PSIS]
        assert len({r.front_sha256 for r in runs}) == 1
        assert len({tuple(r.front_ids) for r in runs}) == 1
        F = len(runs[0].front_ids)
        assert len({tuple(r.order[:F]) for r in runs}) == 1


def test_fbs_only_permutes_nonfront():
    for d, psi in _cases():
        res = run_machine(d, psi)
        F = len(res.front_ids)
        assert sorted(res.order[F:]) == sorted(res.nonfront_ids_in)
        assert set(res.order[F:]).isdisjoint(res.front_ids)
        assert all(res.ranks[i] > 1 for i in res.order[F:])
        # R3: pre-order is rs restricted to the non-front rows
        assert res.nonfront_ids_in == sorted(res.nonfront_ids_in, key=lambda i: (-d[i, 2], i))
        # matches FBS run directly on the non-front subset
        ref = fair_bubble_sort([float(d[i, 2]) for i in res.nonfront_ids_in],
                               [float(d[i, 0]) for i in res.nonfront_ids_in], psi)
        assert res.nonfront_ids_out == [res.nonfront_ids_in[j] for j in ref.order]
        assert res.swaps == res.k_star == ref.k_star


def test_output_is_permutation_and_input_unchanged():
    for d, psi in _cases():
        snap = d.copy()
        res = run_machine(d, psi)
        assert sorted(res.order) == list(range(len(d)))
        assert np.array_equal(d, snap) and not d.flags.writeable
        assert res.output_sha256 == ids_sha256(res.order)


def test_nonfront_meets_cpp_threshold():
    for d, psi in _cases():
        res = run_machine(d, psi)
        m = len(res.nonfront_ids_out)
        attr = [float(d[i, 0]) for i in res.nonfront_ids_out]
        up, dn = concordance_counts(attr)
        assert abs(up - dn) == res.delta_final <= res.delta_star       # FBS target on the segment
        if m >= 2:
            raw = floor((1 - Fraction(psi)) * comb(m, 2))
            assert res.delta_star == max(raw, res.delta0 % 2)           # R5: K* over non-front only
            if res.delta_star == raw:                                   # no parity bump
                assert Fraction(comb(m, 2) - res.delta_final, comb(m, 2)) >= Fraction(psi)
        else:
            assert res.k_star == 0


def test_empty_input():
    d = np.zeros((0, 3)); d.flags.writeable = False
    res = run_machine(d, "0.9")
    assert res.order == [] and res.front_ids == [] and res.k_star == 0


def test_all_front_empty_nonfront():
    # anti-diagonal: every row is non-dominated
    n = 50
    x = np.arange(n, dtype=float)
    d = np.column_stack([x, x[::-1], np.random.default_rng(3).random(n)])
    d.flags.writeable = False
    res = run_machine(d, "0.99")
    assert len(res.front_ids) == n and res.nonfront_ids_out == []
    assert res.k_star == res.swaps == 0
    assert res.order == sorted(range(n), key=lambda i: (-d[i, 2], i))


def test_all_identical_rows_are_all_front():
    d = np.ones((12, 3)); d.flags.writeable = False
    res = run_machine(d, "0.9")
    assert res.front_ids == list(range(12)) and res.k_star == 0


def test_single_nonfront_row():
    d = np.array([[0.0, 0.0, 0.1], [1.0, 1.0, 0.9]]); d.flags.writeable = False
    res = run_machine(d, "0.9")
    assert res.front_ids == [0] and res.order == [0, 1] and res.k_star == 0


def test_rejects_bad_shape():
    with pytest.raises(ValueError):
        run_machine(np.zeros((3, 2)), "0.9")
