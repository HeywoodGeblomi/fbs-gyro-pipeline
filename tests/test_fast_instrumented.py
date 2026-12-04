"""Phase 1: the instrumented copy of the swap loop must match the frozen fbs.py exactly."""
import random

from fbs_gyro.fbs import fair_bubble_sort
from fbs_gyro.fast.engines import all_engines, order_sha256
from fbs_gyro.fast.instrumented import PICK_REASON, fair_bubble_sort_instrumented


def _cases(count=150, seed=20261203):
    rnd = random.Random(seed)
    for c in range(count):
        n = rnd.randint(0, 90)
        score = [rnd.randint(0, 6) if c % 2 else rnd.random() for _ in range(n)]
        attr = [rnd.randint(0, 4) if c % 3 == 0 else rnd.random() for _ in range(n)]
        yield score, attr, ["0", "0.5", "0.9", "0.99", "1"][c % 5]


def test_instrumented_matches_frozen_reference_hash():
    for score, attr, psi in _cases():
        ref = fair_bubble_sort(score, attr, psi)
        res, prof = fair_bubble_sort_instrumented(score, attr, psi, sample_every=3, block=20)
        assert order_sha256(res.order) == order_sha256(ref.order)
        assert (res.swaps, res.k_star, res.delta0, res.delta_star, res.delta_final) == \
               (ref.swaps, ref.k_star, ref.delta0, ref.delta_star, ref.delta_final)
        assert prof.scan_steps_total == res.swaps            # head pick: one node read per swap
        assert sum(prof.hist_dt_log2.values()) == res.swaps
        assert len(prof.block_wall_ns) == res.swaps // 20


def test_samples_log_fields():
    rnd = random.Random(5)
    score = [rnd.random() for _ in range(300)]
    attr = [s + 0.1 * rnd.random() for s in score]
    res, prof = fair_bubble_sort_instrumented(score, attr, "0.9", sample_every=100)
    assert res.swaps > 100
    for s in prof.samples:
        assert s["why"] == PICK_REASON and s["scan_steps"] == 1
        assert s["delta_before"] - s["delta_after"] == 2        # Observation 1
        assert s["pair"] == (s["ks"], s["ks"] + 1) and s["len_L"] >= 1


def test_registry_has_reference():
    eng = all_engines()
    assert eng["reference"].same_policy and "p1_instrumented" in eng
