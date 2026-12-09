"""Exact BrokenLocks and the 231 certificate (fbs_gyro/lock_cert.py).

Checked against independent references:
  * n <= 8 suite (same generator as docs/analysis/locktax/lock_tax.py: seed 2026, n = 2..8,
    odd trials with ties, real repo orders), reduced to CI size: BrokenLocks vs the O(n^2 d)
    brute force and layer_gate.lock_split; "certified" vs the exact d(sigma, L(P)) from the
    subset DP (certified <=> d == BrokenLocks) and vs has_sandwich; n231 vs a matrix count.
  * random cases up to n = 300, d = 2..5, grid ties and injected duplicates: BrokenLocks, every
    tournament score, n231 and the certified flag vs brute force.
  * random small cases, d = 1..5, vs the subset DP.
The full-size validation (1,400 suite cases x 6 orders, n up to 2,000) is in
docs/analysis/brokenlocks_cert/.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs" / "analysis" / "locktax"))
import lock_tax  # noqa: E402

from fbs_gyro import gyro_lanes, lock_cert  # noqa: E402
from fbs_gyro.fbs import fair_bubble_sort  # noqa: E402
from fbs_gyro.layer_gate import (dist_to_extensions, gate_layer, has_sandwich,  # noqa: E402
                                 lock_split)
from fbs_gyro.machine import run_machine  # noqa: E402
from fbs_gyro.oracle import layer_ranks  # noqa: E402
from fbs_gyro.peel import peel_layers  # noqa: E402


def _suite_orders(X, score, psi="0.9"):
    n = len(X)
    L = layer_ranks(X).tolist()
    lay_gl, _ = gyro_lanes.execute_gyro_rank("gyrorank_legacy", X)
    rs = sorted(range(n), key=lambda i: (-score[i], i))
    data = np.column_stack([X, score])
    return {
        "score": rs,
        "fbs": list(fair_bubble_sort(score.tolist(), X[:, 0].tolist(), psi).order),
        "front_first": list(run_machine(data, psi).order),
        "gyro_sort_legacy": gate_layer(rs, lay_gl.tolist()),   # has 231 sandwiches (tie bug)
        "prym_gate": gate_layer(rs, L),                        # in Layer(P): certified
        "reverse_score": rs[::-1],
    }


def test_canonical_231():
    X = np.array([[0.0, 0.0], [1.0, 1.0], [2.0, -1.0]])   # 1 dominates 2, 3 incomparable
    c = lock_cert.certify(X, [1, 2, 0])                     # "231"
    assert c == {"certified": False, "broken": 1, "n231": 1}
    assert lock_cert.certify(X, [0, 1, 2]) == {"certified": True, "broken": 0, "n231": 0}
    assert lock_cert.certify(X, [0, 2, 1])["certified"]     # 132: no sandwich
    # certified here means d(sigma, L(P)) == BrokenLocks; 231 has d = 2 > 1
    assert dist_to_extensions([1, 2, 0], X) == 2


def test_tiny_and_identical_points():
    X = np.array([[1.0, 1.0]])
    assert lock_cert.broken_locks(X, [0]) == 0
    assert lock_cert.certify(X, [0]) == {"certified": True, "broken": 0, "n231": 0}
    X = np.array([[1.0, 1.0]] * 4)                          # identical points are incomparable
    assert lock_cert.broken_locks(X, [3, 1, 0, 2]) == 0
    assert lock_cert.certify(X, [3, 1, 0, 2])["certified"]


def test_suite_n_le_8_against_exact_references():
    seen_cert = seen_not = 0
    for n, t, X, score in lock_tax.cases(12, 8, 2026):
        L = layer_ranks(X).tolist()
        for name, sigma in _suite_orders(X, score).items():
            b = lock_cert.broken_brute(X, sigma)
            assert lock_cert.broken_locks(X, sigma) == b == lock_split(sigma, X, L)[0], (n, t, name)
            c = lock_cert.certify(X, sigma)
            assert c["broken"] == b
            assert c["certified"] == (dist_to_extensions(sigma, X) == b), (n, t, name)
            assert c["certified"] == (not has_sandwich(sigma, X)), (n, t, name)
            assert c["n231"] == lock_cert.n231_brute(X, sigma), (n, t, name)
            assert c["certified"] == (c["n231"] == 0)
            seen_cert += c["certified"]
            seen_not += not c["certified"]
    assert seen_cert and seen_not          # both outcomes are exercised


def _rand_points(rng, n, d):
    if rng.integers(0, 4) == 0:
        X = rng.random((n, d))
    else:
        q = int(rng.choice([2, 3, 4, 6, 10]))
        X = np.floor(rng.random((n, d)) * q) / q
    if rng.random() < 0.7 and n > 2:
        k = int(rng.integers(1, max(2, n // 4)))
        X[rng.integers(0, n, size=k)] = X[rng.integers(0, n, size=k)]
    return X


def test_random_cases_against_brute_force():
    rng = np.random.default_rng(77)
    certified = 0
    for c in range(24):
        d = 2 + c % 4
        n = int(rng.integers(2, 301))
        X = _rand_points(rng, n, d)
        gate = gate_layer(list(rng.permutation(n)), peel_layers(X).tolist())
        near = list(gate)
        for _ in range(int(rng.integers(1, 6))):
            i = int(rng.integers(0, n - 1))
            near[i], near[i + 1] = near[i + 1], near[i]
        for sigma in (list(rng.permutation(n)), gate, near, gate[::-1]):
            b = lock_cert.broken_brute(X, sigma)
            assert lock_cert.broken_locks(X, sigma) == b
            sc, b2 = lock_cert.tournament_scores(X, sigma)
            assert b2 == b
            assert np.array_equal(sc, lock_cert.scores_brute(X, sigma))
            cc = lock_cert.certify(X, sigma)
            nb = lock_cert.n231_brute(X, sigma)
            assert cc["n231"] == nb and cc["certified"] == (nb == 0)
            certified += cc["certified"]
        assert lock_cert.certify(X, gate)["certified"]        # layer gate is in Layer(P) <= L(P)
    assert certified >= 24


def test_small_general_d_against_subset_dp():
    rng = np.random.default_rng(5)
    for c in range(80):
        n = int(rng.integers(2, 9))
        d = 1 + c % 5
        X = _rand_points(rng, n, d)
        less = lock_cert.dom_matrix(X).tolist()
        for _ in range(2):
            sigma = list(rng.permutation(n))
            tax = lock_tax.tax_generic(sigma, less)
            cc = lock_cert.certify(X, sigma)
            assert cc["certified"] == (tax == 0)
            assert cc["broken"] == lock_cert.broken_brute(X, sigma)
