import numpy as np
import pytest

from fbs_gyro.hashing import ranks_sha256
from fbs_gyro.oracle import layer_ranks
from fbs_gyro.pipeline import run_pipeline
from experiments.datasets import make_dataset


def test_pipeline_end_to_end():
    data = make_dataset("ties_heavy", 400, seed=11)
    res = run_pipeline(data, "0.9")
    assert res.input_sha256_before == res.input_sha256_after
    f = res.fbs
    assert f["swaps"] == f["k_star"] == f["kemeny_inversions"]
    assert f["delta_final"] <= f["delta_star"]
    assert sorted(f["positions"].tolist()) == list(range(1, 401))
    for lane in (res.gyrorank, res.prymgyrosort):
        assert lane["identity_sha256"] == ranks_sha256(lane["ranks"])
        assert lane["front_size"] == int((lane["ranks"] == 1).sum())
    assert (res.prymgyrosort["ranks"] == layer_ranks(data[:, :2])).all()
    dis = res.disagreements
    assert (res.merged["gyrorank_rank"][dis] != res.merged["prym_rank"][dis]).all()


def test_pipeline_ties_heavy_lanes_agree_after_tie_fix_and_legacy_still_disagrees():
    data = make_dataset("ties_heavy", 400, seed=11)
    data.flags.writeable = False
    assert len(run_pipeline(data, "0.9").disagreements) == 0
    legacy = run_pipeline(data, "0.9", gyrorank_lane="gyrorank_legacy")
    assert len(legacy.disagreements) > 0
    assert legacy.gyrorank["lane"] == "gyrorank_legacy"


def test_pipeline_rejects_writeable_input():
    data = np.zeros((5, 3))
    with pytest.raises(ValueError):
        run_pipeline(data, 0.5)


def test_layer_swap_check_script_small():
    import importlib.util
    from pathlib import Path
    p = Path(__file__).resolve().parents[1] / "scripts" / "check_layer_swap_theorem.py"
    spec = importlib.util.spec_from_file_location("chk", p)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    s = mod.run(trials=6, max_n=7, seed=1)
    assert s["layers_ok"] == s["front_ok"] == s["stable_ok"] == s["instances"]
