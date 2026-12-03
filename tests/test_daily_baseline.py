"""Unit tests for scripts/daily_baseline.py helpers. Does not run the full pipeline."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("daily_baseline", ROOT / "scripts" / "daily_baseline.py")
db = importlib.util.module_from_spec(spec)
# Avoid running the pipeline import side effects more than necessary; the module
# imports fbs_gyro.pipeline, which is fine if libs are built.
spec.loader.exec_module(db)

from fbs_gyro.bruteforce import bfs_min_adjacent_swaps  # noqa: E402


def test_label_inversions_matches_bruteforce_n_le_8():
    import numpy as np
    rng = np.random.default_rng(2026)
    for n in range(2, 9):
        for _ in range(20):
            labels = rng.integers(1, max(2, n // 2 + 1), size=n).tolist()
            order = list(range(n))
            rng.shuffle(order)
            pred = db.label_inversions(order, labels)
            dist, _ = bfs_min_adjacent_swaps(
                order,
                lambda p: all(labels[p[k]] <= labels[p[k + 1]] for k in range(n - 1)),
            )
            assert pred == dist


def test_label_inversions_zero_when_already_sorted():
    assert db.label_inversions([0, 1, 2], [1, 1, 2]) == 0
    assert db.label_inversions([2, 0, 1], [3, 1, 2]) == 2  # 3 before 1, 3 before 2


def test_outlier_threshold_is_three_times_median():
    assert db.is_timing_outlier(3.01, 1.0) is True
    assert db.is_timing_outlier(3.0, 1.0) is False  # strictly greater than 3×
    assert db.is_timing_outlier(0.09, 0.096) is False


def test_means_exclude_outliers():
    vals = [(1.0, False), (9.0, True), (3.0, False)]
    assert db.means_excluding_outliers(vals) == pytest.approx(2.0)
    assert db.means_excluding_outliers([(1.0, True)]) is None


def test_load_baseline_medians_from_committed_file():
    b = db.load_baseline(ROOT / "baseline" / "runs.csv")
    assert set(b) == {"small", "medium", "large"}
    assert b["small"]["deterministic"]["fbs_k_star"] == "98480"
    assert b["small"]["median_wall_s"]["fbs"] == pytest.approx(0.096564)


def _row(**kw):
    r = {
        "dataset": "small", "n": 1000, "k_star": 98480, "k_star_baseline": 98480,
        "k_star_match": True,
        "layer_hash_match": {"gyrorank": True, "prymgyrosort": True},
        "wall_s": {"fbs": 0.09, "gyrorank": 0.001, "prymgyrosort": 0.001},
        "baseline_median_s": {"fbs": 0.1, "gyrorank": 0.001, "prymgyrosort": 0.001},
        "timing_outlier": {"fbs": False, "gyrorank": False, "prymgyrosort": False},
        "minswap": 319890, "mismatches": [],
    }
    r.update(kw)
    return r


def test_card_flags_mismatch_and_outlier_first():
    rows = [_row(
        k_star=1, k_star_match=False,
        layer_hash_match={"gyrorank": True, "prymgyrosort": False},
        wall_s={"fbs": 30.0, "gyrorank": 0.001, "prymgyrosort": 0.001},
        timing_outlier={"fbs": True, "gyrorank": False, "prymgyrosort": False},
        minswap=10, minswap_vs_prior="no prior", minswap_changed=False, minswap_prior=None,
        mismatches=["K* 1 != baseline 98480", "prymgyrosort layer hash mismatch"],
    )]
    means = {"fbs": None, "gyrorank": 0.001, "prymgyrosort": 0.001}
    card = db.render_card("2026-12-03", rows, means)
    assert card.index("## Flags") < card.index("| small |")  # flags first
    assert "**MISMATCH**" in card
    assert "K* 1 != baseline 98480" in card
    assert "timing outlier" in card
    assert "targets differ" not in card
    assert "no prior" in card
    assert "| 10 | no prior |" in card
    assert "fbs n/a (all outliers)" in card


def test_minswap_vs_prior_statuses():
    assert db.minswap_vs_prior(10, None) == {"prior": None, "status": "no prior", "changed": False}
    assert db.minswap_vs_prior(10, 10) == {"prior": 10, "status": "match", "changed": False}
    assert db.minswap_vs_prior(11, 10)["changed"] is True
    assert "was 10" in db.minswap_vs_prior(11, 10)["status"]
    # Disagreement with K* is not a criterion.
    assert db.minswap_vs_prior(319890, 319890)["changed"] is False


def test_prior_daily_json_picks_latest_earlier_date(tmp_path):
    (tmp_path / "2026-12-01.json").write_text('{"datasets":[]}\n')
    (tmp_path / "2026-12-02.json").write_text('{"datasets":[]}\n')
    (tmp_path / "not-a-date.json").write_text('{}\n')
    (tmp_path / "2026-12-03.json").write_text('{"datasets":[]}\n')
    got = db.prior_daily_json(tmp_path, "2026-12-03")
    assert got is not None and got.name == "2026-12-02.json"
    assert db.prior_daily_json(tmp_path, "2026-12-01") is None
    assert db.prior_daily_json(None, "2026-12-03") is None


def test_prior_minswaps_and_card_change_flag(tmp_path):
    (tmp_path / "2026-12-02.json").write_text(
        '{"datasets":[{"dataset":"small","minswap":100},{"dataset":"medium","minswap":200}]}\n'
    )
    priors = db.prior_minswaps(db.prior_daily_json(tmp_path, "2026-12-03"))
    rows = [
        _row(dataset="small", minswap=100),
        _row(dataset="medium", n=5000, minswap=201, k_star=2556047),
        _row(dataset="large", n=10000, minswap=300, k_star=9997793),
    ]
    db.attach_minswap_prior(rows, priors)
    assert rows[0]["minswap_vs_prior"] == "match" and rows[0]["minswap_changed"] is False
    assert rows[1]["minswap_changed"] is True and "was 200" in rows[1]["minswap_vs_prior"]
    assert rows[2]["minswap_vs_prior"] == "no prior"
    means = {"fbs": 1.0, "gyrorank": 0.001, "prymgyrosort": 0.001}
    card = db.render_card("2026-12-03", rows, means)
    assert "| 100 | match |" in card
    assert "| 201 | **CHANGED** (was 200) |" in card
    assert "| 300 | no prior |" in card
    assert "medium min-swap changed" in card
    assert "K* 2556047 is info only" in card
    # Unchanged min-swap, even if far from K*, is not flagged.
    assert "small min-swap changed" not in card
    assert "targets differ" not in card
    # Exit status is about K*/hash only; this helper does not set mismatches.
    assert rows[1]["mismatches"] == []
