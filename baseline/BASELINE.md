# Baseline (Phase 3)

- **Frozen policy:** `policy-v1-frozen` (commit `b29263c3569df53f9ef83904fe6d2c57294b22ec`).
- **Datasets:** `baseline/datasets.json`. Family `independent`, ψ = 0.9. Seeds and data sha256 are pinned there. Data is regenerated from the seeds and the hash is checked before every run. The arrays themselves are not committed.
- **Runs:** 20 per dataset. Host: Linux-6.12.113+-x86_64-with-glibc2.41, Python 3.13.5, numpy 2.5.5, 8 CPUs.
- **Per-run log:** `baseline/runs.csv`, one row per run.
- **Stats:** `baseline/stats.csv`.
- **Full outputs:** `baseline/arrays/<dataset>.csv` (row_id, FBS position, layer ranks and dom counts for both lanes). One file per distinct output; all runs share one, see below.

## Determinism (expected variance exactly 0)

K\*, the swap count, Δ0/Δ\*, the FBS output permutation, and both lanes' layer assignments, dom counts and fronts are deterministic functions of the frozen data and the frozen policy. Their variance across runs must be exactly 0.

**Verified: yes, every one of these is identical across all runs.** Input bytes unchanged after every run: True.

| dataset | quantity | value (all runs) | variance |
|---|---|---|---|
| small | fbs_k_star | 98480 | 0 (exact) |
| small | fbs_swaps | 98480 | 0 (exact) |
| small | fbs_delta0 | 246910 | 0 (exact) |
| small | fbs_delta_star | 49950 | 0 (exact) |
| small | fbs_kemeny_inversions | 98480 | 0 (exact) |
| small | fbs_identity_sha256 | `534d15d0889e46f8…` | 0 (exact) |
| small | gyrorank_identity_sha256 | `f241d32bc6dcd31d…` | 0 (exact) |
| small | prym_identity_sha256 | `f241d32bc6dcd31d…` | 0 (exact) |
| small | gyrorank_dom_sha256 | `51801c2d651a7074…` | 0 (exact) |
| small | prym_dom_sha256 | `51801c2d651a7074…` | 0 (exact) |
| small | gyrorank_front_sha256 | `c09f722788e1ed27…` | 0 (exact) |
| small | prym_front_sha256 | `c09f722788e1ed27…` | 0 (exact) |
| small | gyrorank_layers | 56 | 0 (exact) |
| small | prym_layers | 56 | 0 (exact) |
| small | gyrorank_front_size | 6 | 0 (exact) |
| small | prym_front_size | 6 | 0 (exact) |
| small | rank_disagreements | 0 | 0 (exact) |
| medium | fbs_k_star | 2556047 | 0 (exact) |
| medium | fbs_swaps | 2556047 | 0 (exact) |
| medium | fbs_delta0 | 6361844 | 0 (exact) |
| medium | fbs_delta_star | 1249750 | 0 (exact) |
| medium | fbs_kemeny_inversions | 2556047 | 0 (exact) |
| medium | fbs_identity_sha256 | `0f802c2c7267c5f2…` | 0 (exact) |
| medium | gyrorank_identity_sha256 | `ee1325304a4af0e5…` | 0 (exact) |
| medium | prym_identity_sha256 | `ee1325304a4af0e5…` | 0 (exact) |
| medium | gyrorank_dom_sha256 | `8bd092f0b9f29c48…` | 0 (exact) |
| medium | prym_dom_sha256 | `8bd092f0b9f29c48…` | 0 (exact) |
| medium | gyrorank_front_sha256 | `54b6ed6bbee4d379…` | 0 (exact) |
| medium | prym_front_sha256 | `54b6ed6bbee4d379…` | 0 (exact) |
| medium | gyrorank_layers | 130 | 0 (exact) |
| medium | prym_layers | 130 | 0 (exact) |
| medium | gyrorank_front_size | 10 | 0 (exact) |
| medium | prym_front_size | 10 | 0 (exact) |
| medium | rank_disagreements | 0 | 0 (exact) |
| large | fbs_k_star | 9997793 | 0 (exact) |
| large | fbs_swaps | 9997793 | 0 (exact) |
| large | fbs_delta0 | 24995086 | 0 (exact) |
| large | fbs_delta_star | 4999500 | 0 (exact) |
| large | fbs_kemeny_inversions | 9997793 | 0 (exact) |
| large | fbs_identity_sha256 | `8d613f7558cadd67…` | 0 (exact) |
| large | gyrorank_identity_sha256 | `0562ec360503c93f…` | 0 (exact) |
| large | prym_identity_sha256 | `0562ec360503c93f…` | 0 (exact) |
| large | gyrorank_dom_sha256 | `535039dceca80725…` | 0 (exact) |
| large | prym_dom_sha256 | `535039dceca80725…` | 0 (exact) |
| large | gyrorank_front_sha256 | `9cd3aac1ed634197…` | 0 (exact) |
| large | prym_front_sha256 | `9cd3aac1ed634197…` | 0 (exact) |
| large | gyrorank_layers | 190 | 0 (exact) |
| large | prym_layers | 190 | 0 (exact) |
| large | gyrorank_front_size | 8 | 0 (exact) |
| large | prym_front_size | 8 | 0 (exact) |
| large | rank_disagreements | 0 | 0 (exact) |

## Wall-clock distributions (the only non-deterministic quantity)

The FBS lane is timed inside its worker process, and the C++ lanes inside their threads. The lanes run concurrently. `pipeline (total)` includes process start-up and the merge. std and var use ddof = 1. Skew is the bias-corrected sample skewness.

| dataset | lane | unit | mean | std | var | min | median | max | IQR | skew | shape |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| small | fbs | s | 0.09796 | 0.00461 | 2.12e-05 | 0.09222 | 0.09656 | 0.1094 | 0.00508 | 1.53 | right-skewed |
| small | gyrorank | ms | 1.29 | 0.516 | 0.267 | 0.47 | 1.298 | 2.499 | 0.601 | 0.57 | right-skewed |
| small | prymgyrosort | ms | 0.9007 | 0.517 | 0.267 | 0.329 | 0.7725 | 2.373 | 0.451 | 1.51 | right-skewed |
| small | pipeline (total) | s | 0.1073 | 0.0051 | 2.61e-05 | 0.1013 | 0.1062 | 0.1199 | 0.00537 | 1.33 | right-skewed |
| medium | fbs | s | 2.488 | 0.126 | 0.0158 | 2.261 | 2.526 | 2.759 | 0.206 | 0.03 | roughly symmetric |
| medium | gyrorank | ms | 2.459 | 0.427 | 0.182 | 1.576 | 2.551 | 3.037 | 0.453 | -0.68 | left-skewed |
| medium | prymgyrosort | ms | 1.847 | 0.46 | 0.212 | 1.457 | 1.647 | 2.866 | 0.512 | 1.19 | right-skewed |
| medium | pipeline (total) | s | 2.511 | 0.127 | 0.0161 | 2.283 | 2.549 | 2.782 | 0.207 | 0.03 | roughly symmetric |
| large | fbs | s | 13.92 | 17.8 | 317 | 9.517 | 9.855 | 89.54 | 0.552 | 4.47 | right-skewed, heavy-tailed |
| large | gyrorank | ms | 4.183 | 0.612 | 0.375 | 3.016 | 4.176 | 5.107 | 0.836 | -0.26 | roughly symmetric |
| large | prymgyrosort | ms | 3.44 | 0.558 | 0.311 | 2.718 | 3.302 | 4.808 | 0.276 | 1.35 | right-skewed |
| large | pipeline (total) | s | 13.95 | 17.8 | 317 | 9.546 | 9.885 | 89.57 | 0.556 | 4.47 | right-skewed, heavy-tailed |

### Histograms (8 equal-width bins, seconds: `[lo,hi):count`)

- **small / fbs** (s): [0.09222,0.09437):1 [0.09437,0.09652):9 [0.09652,0.09867):4 [0.09867,0.1008):2 [0.1008,0.103):2 [0.103,0.1051):0 [0.1051,0.1073):0 [0.1073,0.1094):2
- **small / gyrorank** (s): [0.00047,0.0007236):3 [0.0007236,0.0009773):4 [0.0009773,0.001231):2 [0.001231,0.001484):4 [0.001484,0.001738):3 [0.001738,0.001992):2 [0.001992,0.002245):1 [0.002245,0.002499):1
- **small / prymgyrosort** (s): [0.000329,0.0005845):6 [0.0005845,0.00084):5 [0.00084,0.001096):5 [0.001096,0.001351):0 [0.001351,0.001607):2 [0.001607,0.001862):1 [0.001862,0.002118):0 [0.002118,0.002373):1
- **small / pipeline (total)** (s): [0.1013,0.1037):4 [0.1037,0.106):5 [0.106,0.1083):5 [0.1083,0.1106):3 [0.1106,0.1129):0 [0.1129,0.1152):1 [0.1152,0.1175):0 [0.1175,0.1199):2
- **medium / fbs** (s): [2.261,2.323):2 [2.323,2.385):4 [2.385,2.447):1 [2.447,2.51):2 [2.51,2.572):5 [2.572,2.634):5 [2.634,2.696):0 [2.696,2.759):1
- **medium / gyrorank** (s): [0.001576,0.001759):2 [0.001759,0.001941):2 [0.001941,0.002124):0 [0.002124,0.002306):1 [0.002306,0.002489):3 [0.002489,0.002672):5 [0.002672,0.002854):4 [0.002854,0.003037):3
- **medium / prymgyrosort** (s): [0.001457,0.001633):9 [0.001633,0.001809):5 [0.001809,0.001985):1 [0.001985,0.002162):0 [0.002162,0.002338):1 [0.002338,0.002514):0 [0.002514,0.00269):3 [0.00269,0.002866):1
- **medium / pipeline (total)** (s): [2.283,2.346):2 [2.346,2.408):4 [2.408,2.47):1 [2.47,2.532):2 [2.532,2.595):5 [2.595,2.657):5 [2.657,2.719):0 [2.719,2.782):1
- **large / fbs** (s): [9.517,19.52):19 [19.52,29.52):0 [29.52,39.52):0 [39.52,49.53):0 [49.53,59.53):0 [59.53,69.53):0 [69.53,79.53):0 [79.53,89.54):1
- **large / gyrorank** (s): [0.003016,0.003277):1 [0.003277,0.003539):3 [0.003539,0.0038):1 [0.0038,0.004062):3 [0.004062,0.004323):3 [0.004323,0.004584):3 [0.004584,0.004846):3 [0.004846,0.005107):3
- **large / prymgyrosort** (s): [0.002718,0.002979):2 [0.002979,0.00324):6 [0.00324,0.003502):8 [0.003502,0.003763):0 [0.003763,0.004024):0 [0.004024,0.004285):2 [0.004285,0.004547):0 [0.004547,0.004808):2
- **large / pipeline (total)** (s): [9.546,19.55):19 [19.55,29.55):0 [29.55,39.55):0 [39.55,49.56):0 [49.56,59.56):0 [59.56,69.56):0 [69.56,79.57):0 [79.57,89.57):1

## Flagged wall-clock outliers (kept, not removed)

- **small / prymgyrosort, run 1:** 0.002373 s (median 0.0007725 s, Q3 + 3·IQR = 0.002342 s)
- **large / fbs, run 19:** 89.54 s (median 9.855 s, Q3 + 3·IQR = 11.96 s)
- **large / prymgyrosort, run 1:** 0.004626 s (median 0.003302 s, Q3 + 3·IQR = 0.004265 s)
- **large / prymgyrosort, run 7:** 0.004808 s (median 0.003302 s, Q3 + 3·IQR = 0.004265 s)
- **large / pipeline (total), run 19:** 89.57 s (median 9.885 s, Q3 + 3·IQR = 12.01 s)

Outliers are kept in every statistic. Their causes are not established. Outputs were bit-identical on every run, so they are timing noise on the host. They inflate the mean and std, so the median, IQR and the rank-based Mann–Whitney U in `compare_to_baseline.py` are the robust summaries.

**Notes:**
- With 20 samples, skew and kurtosis are rough.
- The C++ lanes run in milliseconds, so OS scheduling noise is a large fraction of their time.
- These are numbers from one host. Compare candidates on the same host with `scripts/compare_to_baseline.py`.
