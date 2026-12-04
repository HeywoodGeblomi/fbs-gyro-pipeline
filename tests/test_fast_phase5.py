"""Phase 5: the direct target permutation has Kendall distance exactly K* and meets Delta*."""
import random

from fbs_gyro.fbs import concordance_counts, fair_bubble_sort, kemeny_inversions
from fbs_gyro.fast.eng_p5_permutation import permutation


def test_permutation_distance_equals_k_star_and_meets_threshold():
    rnd = random.Random(5)
    for c in range(300):
        n = rnd.randint(0, 80)
        score = [rnd.randint(0, 6) if c % 2 else rnd.random() for _ in range(n)]
        attr = [rnd.randint(0, 4) if c % 3 == 0 else rnd.random() for _ in range(n)]
        psi = ["0", "0.5", "0.9", "0.99", "1"][c % 5]
        ref = fair_bubble_sort(score, attr, psi)
        r = permutation(score, attr, psi, verify="loop")
        assert sorted(r.order) == list(range(n))
        rs = sorted(range(n), key=lambda i: (-score[i], i))
        assert kemeny_inversions(rs, r.order) == ref.k_star == r.swaps
        up, dn = concordance_counts([attr[i] for i in r.order])
        assert abs(up - dn) == r.delta_final == ref.delta0 - 2 * ref.k_star
        assert r.delta_final <= ref.delta_star
