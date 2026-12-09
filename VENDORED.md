# Vendored files

Both headers are copied **byte-for-byte**. Nothing in them is edited, patched or
reformatted. The git blob SHAs below match the upstream trees.

| Local path | Upstream | Upstream commit (default branch `main`) | Git blob SHA | sha256 |
|---|---|---|---|---|
| `vendor/gyrorank/gyro_rank.hpp` | [HeywoodGeblomi/GyroRank](https://github.com/HeywoodGeblomi/GyroRank) `include/gyro_rank.hpp` | `d6bbe77a52a9d2b2692459c225f1cfbe73d9db10` | `660c3539ab96cae6edcc8d9d21f539856ddd0606` | `20fdea999b95a87a32e7ddff0926ebc255afbe15f1ac13607937d93237220db5` |
| `vendor/prymgyrosort/gyro_rank.hpp` | [HeywoodGeblomi/PrymGyroSort](https://github.com/HeywoodGeblomi/PrymGyroSort) `cpp/include/gyro_rank.hpp` | `31e5f4972202c5af66e46d2096b12fd23dfc9705` | `e9d463239a07835e179fccaca9a936b20830eed8` | `d48dff86819404bf8de472e24d265cd156677ae55ab2e987c8b0d6bc0d53b996` |

Check with `git hash-object vendor/*/gyro_rank.hpp` or `sha256sum vendor/*/gyro_rank.hpp`.

## Local patch (GyroRank lane, 2026-12-07)

`vendor/gyrorank/gyro_rank.hpp` is still byte-for-byte upstream (check the hashes above).
The equal-x tie fix lives in a separate copy, `patched/gyrorank/gyro_rank.hpp`, which is
the vendored header with `patched/gyrorank/equal-xy-batch.patch` applied. The patch makes
`exact_rank_2d_fenwick` batch identical (x, y) instead of equal x, exactly as PrymGyroSort
@ `31e5f49` does. Lanes:

| lane | library | header |
|---|---|---|
| `gyrorank` | `libgyrorank.so` (`shim/shim_gyrorank.cpp`) | `patched/gyrorank/gyro_rank.hpp` (tie-fixed) |
| `gyrorank_legacy` | `libgyrorank_legacy.so` (`shim/shim_gyrorank_legacy.cpp`) | `vendor/gyrorank/gyro_rank.hpp` (unpatched; equal-x bug) |
| `prymgyrosort` | `libprymgyrosort.so` | `vendor/prymgyrosort/gyro_rank.hpp` |

The unpatched header used to be the repo's **intentional broken control**. It is kept as
`gyrorank_legacy` so that control remains available (`run_pipeline(..., gyrorank_lane="gyrorank_legacy")`).
Check: `diff -u vendor/gyrorank/gyro_rank.hpp patched/gyrorank/gyro_rank.hpp` reproduces the patch.

## Notes
- **Extension:** the files are `.hpp`, not `.h`.
- **No `gyro_rank.cpp`:** neither repo has one at these commits, and both headers are header-only. No `.cpp` was vendored. PrymGyroSort's `cpp/rank_driver.cpp` is a CLI driver that the header does not need.
- **Namespace collision:** both headers declare `namespace gyro` with identical symbol names. Each one is compiled into its own shared library (`shim/shim_gyrorank.cpp` → `libgyrorank.so`, `shim/shim_prymgyrosort.cpp` → `libprymgyrosort.so`), with hidden visibility and a version script. Only the two `extern "C"` shim symbols are exported, so the `gyro::` symbols never meet.
- **PrymGyroSort lineage:** PrymGyroSort's header says it was vendored from GyroRank @ `18b89bd`. GyroRank `main` has since moved to `d6bbe77` and deleted the controller. The two vendored copies differ (see README, "Header differences").
- **Upstream license:** GyroRank and PrymGyroSort were relicensed from AGPLv3 / commercial dual license to MIT on 2026-12-07 (same copyright holder). `vendor/*/LICENSE.upstream` are now copies of the current MIT `LICENSE`. The vendored headers stay byte-for-byte at the pinned commits above (hashes unchanged), so the GyroRank header still has its old line-2 "Dual licensed" banner; that banner is superseded by the MIT grant (see `NOTICE`). The whole repository is MIT. Older notes in this repo that describe the vendored headers as AGPLv3 / commercial (for example `fbs_gyro/fast/csrc/fbs_fenwick_prym.cpp`, `bench/fbs_speed/phase2/NOTES.md`, `docs/MAPPING.md`) record the state at the time they were written; `bench/fbs_speed/phase2/NOTES.md` and `docs/MAPPING.md` now carry a one-line MIT pointer per `NOTICE`, and the license comment in `fbs_gyro/fast/csrc/fbs_fenwick_prym.cpp` now says MIT (see `NOTICE`).
