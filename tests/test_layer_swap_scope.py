"""Why the min-swap pair count needs ranked tiers.

For a weak order the adjacent-swap distance from a start ranking to its
linear extensions equals the number of pairs out of tier order. For a general
poset the distance can be larger. The case here is the one in the README:
a before b, c unrelated, start (b, c, a). Violated relations: 1. Distance: 2.
"""
from fbs_gyro.bruteforce import bfs_min_adjacent_swaps

A, B, C = "a", "b", "c"


def _is_extension(perm):
    """Linear extensions of the poset whose only relation is a before b."""
    return perm.index(A) < perm.index(B)


def test_unrelated_item_makes_distance_exceed_violated_relations():
    start = (B, C, A)
    violated = int(start.index(B) < start.index(A))
    assert violated == 1

    dist, witness = bfs_min_adjacent_swaps(start, _is_extension)
    assert dist == 2
    assert witness in {(C, A, B), (A, B, C)}

    # Each one-swap neighbour still has b before a, so neither is a target.
    left = (C, B, A)
    right = (B, A, C)
    assert not _is_extension(left) and not _is_extension(right)
    assert bfs_min_adjacent_swaps(left, _is_extension)[0] == 1
    assert bfs_min_adjacent_swaps(right, _is_extension)[0] == 1


def test_same_start_matches_the_pair_count_once_c_is_tiered():
    """The same triple, with c tied to b's tier, has distance equal to |V|."""
    layers = {A: 1, B: 2, C: 2}
    start = (B, C, A)
    predicted = sum(
        layers[start[i]] > layers[start[j]]
        for i in range(3)
        for j in range(i + 1, 3)
    )

    def nondecreasing(perm):
        return all(layers[perm[k]] <= layers[perm[k + 1]] for k in range(2))

    dist, witness = bfs_min_adjacent_swaps(start, nondecreasing)
    stable = tuple(sorted(start, key=lambda item: layers[item]))
    assert predicted == dist == 2
    assert witness == stable == (A, B, C)
