"""Phase 4: early-abort rules R2/R3 and Algorithm 2 (weighted heap)."""
import random

from fbs_gyro.fbs import _sign, concordance_counts, fair_bubble_sort
from fbs_gyro.fast.eng_p4_early_abort import early_abort, sample_k_star, weighted_heap
from fbs_gyro.fast.engines import order_sha256


def _cases(count=150, seed=11):
    rnd = random.Random(seed)
    for c in range(count):
        n = rnd.randint(0, 60)
        score = [rnd.randint(0, 6) if c % 2 else rnd.random() for _ in range(n)]
        attr = [rnd.randint(0, 4) if c % 3 == 0 else rnd.random() for _ in range(n)]
        yield score, attr, ["0", "0.5", "0.9", "0.99", "1"][c % 5]


def test_under_budget_is_exact_reference():
    for score, attr, psi in _cases():
        ref = fair_bubble_sort(score, attr, psi)
        r = early_abort(score, attr, psi, budget_swaps=10**9)
        assert order_sha256(r.order) == order_sha256(ref.order) and r.swaps == ref.k_star


def test_over_budget_is_truncated_frozen_trajectory():
    checked = 0
    for score, attr, psi in _cases():
        ref = fair_bubble_sort(score, attr, psi)
        if ref.k_star < 3:
            continue
        B = ref.k_star // 2
        snap = {}
        fair_bubble_sort(score, attr, psi, on_swap=lambda R, ks: snap.setdefault(len(snap) + 1, list(R)))
        r = early_abort(score, attr, psi, budget_swaps=B)
        assert r.swaps == B and r.order == snap[B]
        assert r.delta_final > r.delta_star            # rule R3: threshold not met, and reported
        checked += 1
    assert checked > 10


def _alg2_python(score, attr, psi):
    """Direct transcription of Algorithm 2 with an O(n) min-scan instead of a heap."""
    from fbs_gyro.fbs import delta_star_raw
    n = len(score)
    R = sorted(range(n), key=lambda i: (-score[i], i))
    S = [score[i] for i in R]; A = [attr[i] for i in R]
    up, dn = concordance_counts(A)
    d0 = abs(up - dn); ds = max(delta_star_raw(n, psi), d0 % 2); mu = _sign(up - dn)
    swaps = 0
    while abs(up - dn) > ds:
        el = [(abs(S[k] - S[k + 1]), k) for k in range(n - 1) if _sign(A[k + 1] - A[k]) == mu]
        _, k = min(el)
        R[k], R[k + 1] = R[k + 1], R[k]; S[k], S[k + 1] = S[k + 1], S[k]; A[k], A[k + 1] = A[k + 1], A[k]
        up -= mu; dn += mu; swaps += 1
    return R, swaps


def test_weighted_heap_matches_algorithm2_transcription():
    for score, attr, psi in _cases(100, seed=12):
        ref = fair_bubble_sort(score, attr, psi)
        r = weighted_heap(score, attr, psi)
        R2, sw2 = _alg2_python(score, attr, psi)
        assert r.order == R2 and r.swaps == sw2 == ref.k_star
        up, dn = concordance_counts([attr[i] for i in r.order])
        assert abs(up - dn) == r.delta_final <= r.delta_star


def test_sample_estimator_reports_exact_values_too():
    rnd = random.Random(1)
    score = [rnd.random() for _ in range(400)]
    attr = [s + 0.3 * rnd.random() for s in score]
    est = sample_k_star(score, attr, "0.9", frac=0.05)
    ref = fair_bubble_sort(score, attr, "0.9")
    assert est["k_star"] == ref.k_star and est["delta0"] == ref.delta0 and est["pairs"] > 0
