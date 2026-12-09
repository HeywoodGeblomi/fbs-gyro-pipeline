# Phase 2: Fenwick-indexed eligible set — results (draft, not merged)

`table.md` in this folder: median of 5 runs, ψ = 0.9, on 8 vCPUs (`host.json`). Speedups are against the frozen reference measured in the same session (`results.csv` also has the speedup against the committed Phase 1 reference).

## Engines

| engine | what | pick policy | output = frozen reference? |
|---|---|---|---|
| `p2_c_fifo` | compiled port of the frozen loop (`csrc/fbs_core.cpp`) | FIFO head (same as fbs.py) | **yes**, hash-identical on all 6 cases and 200 random tests |
| `p2_c_fenwick` | compiled; Fenwick tree over the eligible flags, O(log n) descent | leftmost eligible | no; same K\*, same swaps, meets Δ\* |
| `p2_c_fenwick_prym` | compiled; `gyro::FenwickSum` from the vendored PrymGyroSort header, used unchanged, with binary search over `prefix_sum` (O(log² n)) | leftmost eligible | no; same output as `p2_c_fenwick` |
| `p2_py_fenwick` | pure Python Fenwick | leftmost eligible | no; same output as `p2_c_fenwick` |

## Result (COMPAS / law school, nonfront and all)

- **The Fenwick index is slower than the linked list in both languages, as predicted:**
  - compiled: `p2_c_fenwick` takes 0.11–0.23 s vs 0.023–0.043 s for `p2_c_fifo`, **about 4–5.5× slower**;
  - Python: `p2_py_fenwick` takes 6.6–13.8 s vs 2.1–4.0 s for the reference, **about 2.7–3.5× slower** (speedup 0.29–0.36).
  
  The frozen loop never scans: it reads the list head in O(1) (Phase 1 diagnosis). The Fenwick tree replaces that with an O(log n) descent plus O(log n) updates. It wins nothing here and changes the output.
- **The PrymGyroSort `FenwickSum` variant is about 2× slower than the in-house Fenwick,** because the class exposes no prefix descent (O(log² n) pick).
- **The dramatic gain in this phase comes from compiling the unchanged algorithm.** `p2_c_fifo` is **83–99× faster** than the frozen Python on COMPAS and law school, with the identical output hash.
- **German credit has K\* = 0,** so its rows only time setup (~0.1 ms vs ~1.3 ms). The "speedup" there is setup overhead, not swap work.

## Attribution and license

The Fenwick layout (1-based tree array, `x & -x` add and prefix loops) follows `FenwickSum` in PrymGyroSort `cpp/include/gyro_rank.hpp:78-97` (https://github.com/HeywoodGeblomi/PrymGyroSort @ 31e5f49). `csrc/fbs_fenwick.cpp` is written independently and adds the descent. `csrc/fbs_fenwick_prym.cpp` includes the vendored header itself, so that compiled library carries the header's upstream AGPLv3/commercial terms, exactly like `shim/shim_prymgyrosort.cpp` (see `VENDORED.md`).

Update: this code is now MIT, per `NOTICE`.
