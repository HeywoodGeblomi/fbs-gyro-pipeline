"""gate_Layer, d(sigma, Layer(P)), and the lock-repair split (fbs_gyro/layer_gate.py).

Brute force over all n! orders for n <= 6 checks: the Fenwick distance, that the
stable sort by layer is the unique nearest layer order, the identity
d(sigma, Layer(P)) = BrokenLocks + BuryingInv, the sandwich
BrokenLocks <= d(sigma, L(P)) <= BrokenLocks + BuryingInv, and the criterion
d(sigma, L(P)) > BrokenLocks iff sigma has a 231 sandwich.
"""
import itertools

import numpy as np
import pytest

from fbs_gyro.fbs import count_discordant_mergesort, kemeny_inversions
from fbs_gyro.layer_gate import (dist_to_extensions, gate_layer, has_sandwich,
                                 layer_distance, lock_split)
from fbs_gyro.oracle import layer_ranks, weakly_dominates


def _brute(sigma, X, L):
    n = len(sigma)
    pts = [tuple(r) for r in X.tolist()]
    ext, lay = [], []
    for p in itertools.permutations(range(n)):
        pos = {v: k for k, v in enumerate(p)}
        if all(pos[u] < pos[v] for u in range(n) for v in range(n)
               if weakly_dominates(pts[u], pts[v])):
            ext.append(kemeny_inversions(sigma, p))
            if all(L[p[k]] <= L[p[k + 1]] for k in range(n - 1)):
                lay.append((kemeny_inversions(sigma, p), p))
    dl = min(d for d, _ in lay)
    return min(ext), dl, [p for d, p in lay if d == dl]


def _cases(count, max_n, seed):
    rng = np.random.default_rng(seed)
    for c in range(count):
        n = int(rng.integers(1, max_n + 1))
        X = rng.random((n, 2))
        if c % 2:
            X = np.floor(X * 3) / 3
        yield X, list(rng.permutation(n))


def test_canonical_231():
    # rows 0 = "1", 1 = "2", 2 = "3": 1 dominates 2, 3 incomparable to both.
    X = np.array([[0.0, 0.0], [1.0, 1.0], [2.0, -1.0]])
    L = layer_ranks(X).tolist()
    assert L == [1, 2, 1]
    sigma = [1, 2, 0]                                   # "231"
    assert lock_split(sigma, X, L) == (1, 1)
    assert dist_to_extensions(sigma, X) == 2           # Delta_tax = 1
    assert layer_distance(sigma, L) == 2
    assert has_sandwich(sigma, X)
    assert gate_layer(sigma, L) == [2, 0, 1]           # "312"


@pytest.mark.parametrize("seed", [0, 1])
def test_small_cases_against_brute_force(seed):
    for X, sigma in _cases(150, 6, seed):
        L = layer_ranks(X).tolist()
        dL, dLay, nearest = _brute(sigma, X, L)
        bl, bur = lock_split(sigma, X, L)
        assert layer_distance(sigma, L) == dLay == bl + bur
        assert nearest == [tuple(gate_layer(sigma, L))]   # unique nearest = gate
        assert dist_to_extensions(sigma, X) == dL
        assert bl <= dL <= bl + bur
        assert (dL > bl) == has_sandwich(sigma, X)


def test_lock_preserving_sigma_distance_is_burying_only():
    rng = np.random.default_rng(3)
    for _ in range(100):
        n = int(rng.integers(2, 8))
        X = np.floor(rng.random((n, 2)) * 4) / 4
        L = layer_ranks(X).tolist()
        # a random linear extension: sort by a random topological key
        key = {i: (sum(weakly_dominates(X[j], X[i]) for j in range(n)), rng.random()) for i in range(n)}
        sigma = sorted(range(n), key=lambda i: key[i])
        # (#dominators is strictly larger below a dominator, so this is an extension)
        bl, bur = lock_split(sigma, X, L)
        assert bl == 0
        assert layer_distance(sigma, L) == bur
        assert lock_split(gate_layer(sigma, L), X, L) == (0, 0)


def test_large_n_matches_merge_sort_and_gate_is_in_layer_order():
    rng = np.random.default_rng(11)
    n = 5000
    X = np.floor(rng.random((n, 2)) * 40) / 40
    L = layer_ranks(X).tolist()
    sigma = list(rng.permutation(n))
    d = layer_distance(sigma, L)
    assert d == count_discordant_mergesort([L[i] for i in sigma])
    g = gate_layer(sigma, L)
    assert all(L[g[k]] <= L[g[k + 1]] for k in range(n - 1))
    assert kemeny_inversions(sigma, g) == d
    assert g == [int(i) for i in np.asarray(sigma)[np.argsort([L[i] for i in sigma], kind="stable")]]


def test_trivial_sizes():
    assert layer_distance([], []) == 0
    assert gate_layer([], []) == []
    assert layer_distance([0], [1]) == 0


def test_fast_paths_match_python():
    from fbs_gyro.layer_gate import gate_layer_fast, layer_distance_fast
    rng = np.random.default_rng(21)
    for n in (0, 1, 2, 7, 300, 4000):
        X = np.floor(rng.random((n, 2)) * 9) / 9 if n else np.zeros((0, 2))
        L = layer_ranks(X).tolist() if n else []
        sigma = [int(v) for v in rng.permutation(n)]
        assert gate_layer_fast(sigma, L).tolist() == gate_layer(sigma, L)
        assert layer_distance_fast(sigma, L) == layer_distance(sigma, L)
