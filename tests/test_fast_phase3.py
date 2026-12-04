"""Phase 3: odd-even transposition FBS reaches exactly K* swaps and the threshold."""
import random

from fbs_gyro.fbs import concordance_counts, fair_bubble_sort, kemeny_inversions
from fbs_gyro.fast.eng_p3_oddeven import oddeven


def test_oddeven_k_star_threshold_and_distance():
    rnd = random.Random(3)
    for c in range(250):
        n = rnd.randint(0, 80)
        score = [rnd.randint(0, 6) if c % 2 else rnd.random() for _ in range(n)]
        attr = [rnd.randint(0, 4) if c % 3 == 0 else rnd.random() for _ in range(n)]
        psi = ["0", "0.5", "0.9", "0.99", "1"][c % 5]
        ref = fair_bubble_sort(score, attr, psi)
        r, rounds = oddeven(score, attr, psi, return_rounds=True)
        assert sorted(r.order) == list(range(n))
        assert (r.k_star, r.swaps, r.delta0, r.delta_star) == (ref.k_star, ref.swaps, ref.delta0, ref.delta_star)
        up, dn = concordance_counts([attr[i] for i in r.order])
        assert abs(up - dn) == r.delta_final <= r.delta_star
        rs = sorted(range(n), key=lambda i: (-score[i], i))
        assert kemeny_inversions(rs, r.order) == r.k_star      # each pair swapped at most once
