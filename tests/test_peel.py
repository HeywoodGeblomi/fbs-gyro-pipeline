"""d-dimensional Pareto peel (fbs_gyro/peel.py) against the O(n^2 d) reference."""
import numpy as np
import pytest

from fbs_gyro import gyro_lanes
from fbs_gyro.oracle import layer_ranks
from fbs_gyro.peel import peel_layers, peel_reference


@pytest.mark.parametrize("d", [1, 2, 3, 4, 5, 6])
@pytest.mark.parametrize("grid", [None, 2, 3, 7, 40])
def test_matches_reference_with_and_without_ties(d, grid):
    rng = np.random.default_rng(100 * d + (grid or 0))
    for _ in range(4):
        n = int(rng.integers(0, 300))
        X = rng.random((n, d))
        if grid:
            X = np.floor(X * grid) / grid
        if n > 3:
            X[: n // 4] = X[n - n // 4:]           # exact duplicates
        L = peel_layers(X)
        assert (L == peel_reference(X)).all()


def test_d2_matches_oracle_and_prym_on_ties():
    rng = np.random.default_rng(9)
    for grid in (2, 5, 50, None):
        X = rng.random((500, 2))
        if grid:
            X = np.floor(X * grid) / grid
        X = np.ascontiguousarray(X)
        L = peel_layers(X)
        assert (L == layer_ranks(X)).all()
        assert (L == gyro_lanes.exact_rank_2d_fenwick("prymgyrosort", X)[0]).all()


def test_tie_conventions_3d():
    X = np.array([[0, 0, 0], [0, 0, 0],            # identical: incomparable, same layer
                  [0, 0, 1],                       # equal in two coords, worse in one: dominated
                  [1, 0, 0], [0, 1, 0],            # incomparable with each other
                  [1, 1, 1]], dtype=float)
    assert peel_layers(X).tolist() == peel_reference(X).tolist() == [1, 1, 2, 2, 2, 3]


def test_dominance_implies_strictly_smaller_layer_4d():
    rng = np.random.default_rng(4)
    X = np.floor(rng.random((250, 4)) * 4) / 4
    L = peel_layers(X)
    le = (X[:, None, :] <= X[None, :, :]).all(axis=2)
    lt = (X[:, None, :] < X[None, :, :]).any(axis=2)
    q, p = np.nonzero(le & lt)
    assert (L[q] < L[p]).all()
    # and each non-front row has a dominator exactly one layer up
    for i in np.flatnonzero(L > 1):
        assert (L[q[p == i]] == L[i] - 1).any()


def test_edge_cases():
    assert peel_layers(np.zeros((0, 3))).tolist() == []
    assert peel_layers(np.zeros((5, 3))).tolist() == [1] * 5
    chain = np.arange(6, dtype=float)[:, None].repeat(3, axis=1)[::-1]
    assert peel_layers(chain).tolist() == [6, 5, 4, 3, 2, 1]
    assert peel_layers(np.array([[3.0], [1.0], [3.0], [2.0]])).tolist() == [3, 1, 3, 2]
    with pytest.raises(ValueError):
        peel_layers(np.array([[np.nan, 0.0]]))
