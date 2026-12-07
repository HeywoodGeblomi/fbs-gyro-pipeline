import numpy as np
import pytest

from fbs_gyro import gyro_lanes
from fbs_gyro.oracle import layer_ranks

LANES = ["gyrorank", "gyrorank_legacy", "prymgyrosort"]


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


def test_legacy_equal_x_disagreement_is_kept_as_control():
    """The vendored GyroRank main @d6bbe77 header (lane gyrorank_legacy, unpatched)
    batches by equal x only, so a same-x point with a strictly better y does not
    dominate. This pins the documented behaviour of the vendored header as-is."""
    X = np.array([[0.0, 0.0], [0.0, 1.0]])
    rl, _ = gyro_lanes.execute_gyro_rank("gyrorank_legacy", X)
    rp, _ = gyro_lanes.execute_gyro_rank("prymgyrosort", X)
    assert rl.tolist() == [1, 1]            # legacy GyroRank: (0,0) fails to dominate (0,1)
    assert rp.tolist() == [1, 2]            # PrymGyroSort
    assert layer_ranks(X).tolist() == [1, 2]


# --- Tie regression tests for the patched GyroRank lane (equal-xy-batch.patch) ---

def test_gyrorank_equal_x_tie_fixed():
    X = np.array([[0.0, 0.0], [0.0, 1.0]])
    rg, dg = gyro_lanes.execute_gyro_rank("gyrorank", X)
    assert rg.tolist() == [1, 2]
    assert dg.tolist() == [0, 1]


def test_gyrorank_tie_edge_cases():
    # identical points stay incomparable; equal-y smaller-x still dominates;
    # a same-x column is a chain.
    X = np.ascontiguousarray([[0.0, 0.0], [0.0, 0.0], [1.0, 0.0], [0.0, 2.0], [0.0, 1.0],
                              [2.0, 2.0], [2.0, 2.0]])
    rg, _ = gyro_lanes.execute_gyro_rank("gyrorank", X)
    assert rg.tolist() == layer_ranks(X).tolist() == [1, 1, 2, 3, 2, 4, 4]


@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize("grid", [2, 3, 6, 50])
def test_gyrorank_matches_oracle_and_prym_on_heavy_ties(seed, grid):
    rng = np.random.default_rng(1000 + seed)
    X = np.ascontiguousarray(np.floor(rng.random((400, 2)) * grid) / grid)
    rg, dg = gyro_lanes.execute_gyro_rank("gyrorank", X)
    rp, dp = gyro_lanes.execute_gyro_rank("prymgyrosort", X)
    assert (rg == layer_ranks(X)).all()
    assert (rg == rp).all() and (dg == dp).all()


def test_legacy_lane_does_disagree_on_ties():
    rng = np.random.default_rng(5)
    X = np.ascontiguousarray(np.floor(rng.random((400, 2)) * 6) / 6)
    rl, _ = gyro_lanes.execute_gyro_rank("gyrorank_legacy", X)
    assert (rl != layer_ranks(X)).any()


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
