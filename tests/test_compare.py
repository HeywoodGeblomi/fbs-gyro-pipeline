import csv
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("scipy")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from compare_to_baseline import EXACT, LANES  # noqa: E402


def _write(d: Path, fbs_times, k="100", h="abc"):
    d.mkdir(parents=True, exist_ok=True)
    fields = ["dataset", "run"] + EXACT + list(LANES.values())
    with open(d / "runs.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader()
        for i, t in enumerate(fbs_times):
            row = {"dataset": "small", "run": i + 1, **{c: h for c in EXACT}}
            row["fbs_k_star"] = k
            row.update({"fbs_wall_s": t, "gyrorank_wall_s": 0.001, "prym_wall_s": 0.001})
            w.writerow(row)


def _run(base, cand):
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "compare_to_baseline.py"),
                           "--baseline", str(base), "--candidate", str(cand)],
                          capture_output=True, text=True)


def test_faster_and_exact_passes(tmp_path):
    _write(tmp_path / "b", [1.0 + 0.01 * i for i in range(20)])
    _write(tmp_path / "c", [0.5 + 0.01 * i for i in range(20)])
    r = _run(tmp_path / "b", tmp_path / "c")
    assert r.returncode == 0 and "VERDICT: PASS" in r.stdout


def test_same_speed_fails(tmp_path):
    _write(tmp_path / "b", [1.0 + 0.01 * i for i in range(20)])
    _write(tmp_path / "c", [1.0 + 0.01 * i for i in range(20)])
    assert _run(tmp_path / "b", tmp_path / "c").returncode == 1


def test_changed_k_star_fails_even_if_faster(tmp_path):
    _write(tmp_path / "b", [1.0 + 0.01 * i for i in range(20)])
    _write(tmp_path / "c", [0.5 + 0.01 * i for i in range(20)], k="99")
    r = _run(tmp_path / "b", tmp_path / "c")
    assert r.returncode == 1 and "FAIL exact" in r.stdout
