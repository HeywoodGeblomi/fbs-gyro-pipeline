# Pareto peel in d dimensions (`fbs_gyro/peel.py`)

`peel_layers(X)` returns the peel layer of every row of an n × d float64 array. The convention is
the repo's: lower is better in every column, and layer 1 is undominated. q dominates p iff q ≤ p in
every column and q ≠ p. `layer(p) = 1 + max layer of p's dominators`. Identical rows are
incomparable and share a layer. A row tied with another in some columns and strictly worse in one
column is dominated. For d = 2 the result equals `oracle.layer_ranks` and PrymGyroSort's
`exact_rank_2d_fenwick`. (The repo's C++ lanes read only columns 0 and 1.)

## Method (`fbs_gyro/fast/csrc/fbs_peel.cpp`)

1. Deduplicate the rows and sort the unique rows lexicographically. Every dominator of p comes before
   p, so the position in this order replaces dimension 0. Compress each column to dense ranks.
2. Cases by d:
   - **d = 1:** the layer is the position among the distinct values.
   - **d = 2:** one lexicographic sweep with a Fenwick prefix-max over y. **O(n log n).**
   - **d ≥ 3:** CDQ divide and conquer over the lexicographic index. Solve the left half, then
     let it feed the right half, then solve the right half. The feed step is an offline static
     dominance-max over columns 1..d−1. With 2 columns left, it is a sort plus a Fenwick
     prefix-max over the last column, O(m log m). With k > 2 columns left, it splits on the
     first remaining column and recurses with k−1 columns across the split.
3. Complexity:
   - **d = 3: O(n log² n)** time, O(n) memory.
   - **General d ≥ 3: O(n log^{d−1} n)** time, O(n) memory per nesting level, so O(n d) overall.
   - The constant grows quickly with d. For d ≥ 6 at very large n, a Kung-style or bitset method
     may be faster in practice.

"Layer = longest dominance chain ending at the row" is the same as repeated removal of the
non-dominated set (non-dominated sorting): a row's peel round equals its longest-chain depth.

## Validation

- `peel_reference(X)` is an O(n² d) numpy reference: a lexicographic scan with a vectorised
  dominance test.
- `tests/test_peel.py` runs in CI. It checks:
  - d = 1..6 against the reference, with grids of 2, 3, 7 and 40 values per column plus exact
    duplicates
  - d = 2 against the oracle and Prym
  - explicit 3-D tie conventions
  - that in 4-D, dominance implies a strictly smaller layer, and every row has a dominator exactly
    one layer up
  - edge cases
- `validate_peel.py` checks 600 random inputs, n up to 1,500, d = 1..6, with and without ties. The
  table is in `validate_peel_out.md`.

## End-to-end timing

`bench_end_to_end.py` times peel + `gate_layer` + `layer_distance`, with no precomputed layers. The
full table is in `bench_end_to_end_out.md`. Times are best of 3 with the C++ gate and distance, on a
shared, heavily loaded 8-CPU Xeon (load average 15 to 136):

| d | peel | n = 10⁴ | n = 10⁵ | n = 10⁶ |
|---|---|---|---|---|
| 2 | sweep, O(n log n) | 0.007 s | 0.068 s | 0.71 s |
| 2 | PrymGyroSort | 0.002 s | 0.029 s | 0.50 s |
| 3 | CDQ, O(n log² n) | 0.013 s | 0.20 s | 3.8 s |
| 4 | CDQ, O(n log³ n) | 0.049 s | 1.0 s | 19.5 s |
| 5 | CDQ, O(n log⁴ n) | 0.13 s | 2.4 s | 50.2 s |

The peel dominates. At n = 10⁶ the C++ gate and distance together take under 0.05 s. The
pure-Python `gate_layer` + `layer_distance` took 0.32 s + 1.41 s at n = 10⁶, d = 2, measured
unloaded in `bench_gate_out.md`.
