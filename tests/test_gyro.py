import numpy as np
import pytest

from fbs_gyro import gyro_lanes
from fbs_gyro.oracle import layer_ranks

LANES = ["gyrorank", "prymgyrosort"]


def _rand(seed, n, ties=False):
    rng = np.random.default_rng(seed)
    X = rng.random((n, 2))
    if ties:
        X = np.round(X * 6) / 6
    return np.ascontiguousarray(X)


@pytest.mark.parametrize("lane", LANES)
def test_entry_points_agree_for_m2(lane):
    X = _rand(0, 500, ties=True)
    r1, d1 = gyro_lanes.exact_rank_2d_fenwick(lane, X)
    r2, d2 = gyro_lanes.execute_gyro_rank(lane, X)
    assert (r1 == r2).all() and (d1 == d2).all()


@pytest.mark.parametrize("seed", range(5))
def test_prym_matches_layer_oracle_with_and_without_ties(seed):
    for ties in (False, True):
        X = _rand(seed, 300, ties)
        r, _ = gyro_lanes.execute_gyro_rank("prymgyrosort", X)
        assert (r == layer_ranks(X)).all()


@pytest.mark.parametrize("seed", range(5))
def test_both_lanes_agree_and_match_oracle_when_x_distinct(seed):
    X = _rand(seed, 300)
    assert len(np.unique(X[:, 0])) == len(X)
    rg, _ = gyro_lanes.execute_gyro_rank("gyrorank", X)
    rp, _ = gyro_lanes.execute_gyro_rank("prymgyrosort", X)
    assert (rg == rp).all() and (rg == layer_ranks(X)).all()


def test_known_equal_x_disagreement_is_reported_not_patched():
    """GyroRank main @d6bbe77 batches by equal x only, so a same-x point with a
    strictly better y does not dominate. PrymGyroSort @31e5f49 batches by (x, y).
    This test pins the documented behaviour of the vendored headers as-is."""
    X = np.array([[0.0, 0.0], [0.0, 1.0]])
    rg, _ = gyro_lanes.execute_gyro_rank("gyrorank", X)
    rp, _ = gyro_lanes.execute_gyro_rank("prymgyrosort", X)
    assert rg.tolist() == [1, 1]            # GyroRank: (0,0) fails to dominate (0,1)
    assert rp.tolist() == [1, 2]            # PrymGyroSort
    assert layer_ranks(X).tolist() == [1, 2]


@pytest.mark.parametrize("lane", LANES)
def test_dom_out_sum_equals_concordant_pairs_without_ties(lane):
    X = _rand(7, 400)
    _, dom = gyro_lanes.execute_gyro_rank(lane, X)
    x, y = X[:, 0], X[:, 1]
    conc = int((np.sign(x[:, None] - x[None, :]) * np.sign(y[:, None] - y[None, :]) > 0).sum() // 2)
    assert int(dom.sum()) == conc


@pytest.mark.parametrize("lane", LANES)
def test_input_not_modified(lane):
    X = _rand(3, 200, ties=True)
    X.flags.writeable = False
    before = X.tobytes()
    gyro_lanes.execute_gyro_rank(lane, X)
    assert X.tobytes() == before
