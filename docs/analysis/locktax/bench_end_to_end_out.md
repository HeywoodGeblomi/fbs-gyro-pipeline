# End-to-end timing (peel + gate + distance, no precomputed layers)

Run 2026-12-07, 12:11–12:23 PM ET, best of 3. The box is shared with other workloads, and the 1-minute load average went from 15 at the start to 81–136 during the run (8 logical CPUs), so the large-n and large-d rows are inflated. An earlier run at load ~130–190 gave d=4, n=10^6 in 29.1 s (vs 19.5 s here).

Hardware: Intel(R) Xeon(R) Processor, 8 logical CPUs (single-threaded run), Python 3.13.5, Linux 6.18.66+

| d | n | peel | gate+distance | #layers | peel (s) | gate (s) | distance (s) | end-to-end (s) | checks |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 10,000 | sweep | C++ | 192 | 0.006 | 0.000 | 0.000 | 0.007 | ok |
| 2 | 10,000 | sweep | Python | 192 | 0.002 | 0.001 | 0.009 | 0.017 | ok |
| 2 | 10,000 | prym | C++ | 192 | 0.002 | 0.000 | 0.000 | 0.002 | ok |
| 2 | 10,000 | prym | Python | 192 | 0.002 | 0.001 | 0.010 | 0.016 | ok |
| 2 | 100,000 | sweep | C++ | 616 | 0.062 | 0.001 | 0.002 | 0.068 | ok |
| 2 | 100,000 | sweep | Python | 616 | 0.064 | 0.025 | 0.098 | 0.191 | ok |
| 2 | 100,000 | prym | C++ | 616 | 0.026 | 0.001 | 0.002 | 0.029 | ok |
| 2 | 100,000 | prym | Python | 616 | 0.027 | 0.018 | 0.091 | 0.136 | ok |
| 2 | 1,000,000 | sweep | C++ | 1987 | 0.662 | 0.016 | 0.031 | 0.711 | ok |
| 2 | 1,000,000 | prym | C++ | 1987 | 0.449 | 0.014 | 0.033 | 0.496 | ok |
| 3 | 10,000 | cdq | C++ | 44 | 0.013 | 0.000 | 0.000 | 0.013 | ok |
| 3 | 10,000 | cdq | Python | 44 | 0.013 | 0.001 | 0.004 | 0.019 | ok |
| 3 | 100,000 | cdq | C++ | 105 | 0.199 | 0.001 | 0.002 | 0.201 | ok |
| 3 | 100,000 | cdq | Python | 105 | 0.189 | 0.014 | 0.056 | 0.258 | ok |
| 3 | 1,000,000 | cdq | C++ | 228 | 3.751 | 0.017 | 0.026 | 3.843 | ok |
| 4 | 10,000 | cdq | C++ | 23 | 0.049 | 0.000 | 0.000 | 0.049 | ok |
| 4 | 10,000 | cdq | Python | 23 | 0.050 | 0.001 | 0.004 | 0.056 | ok |
| 4 | 100,000 | cdq | C++ | 41 | 0.992 | 0.001 | 0.002 | 0.995 | ok |
| 4 | 100,000 | cdq | Python | 41 | 0.964 | 0.014 | 0.050 | 1.029 | ok |
| 4 | 1,000,000 | cdq | C++ | 75 | 19.486 | 0.021 | 0.025 | 19.532 | ok |
| 5 | 10,000 | cdq | C++ | 13 | 0.129 | 0.000 | 0.000 | 0.130 | ok |
| 5 | 10,000 | cdq | Python | 13 | 0.125 | 0.001 | 0.004 | 0.129 | ok |
| 5 | 100,000 | cdq | C++ | 21 | 2.443 | 0.001 | 0.001 | 2.445 | ok |
| 5 | 100,000 | cdq | Python | 21 | 2.750 | 0.103 | 0.435 | 3.287 | ok |
| 5 | 1,000,000 | cdq | C++ | 36 | 49.957 | 0.023 | 0.025 | 50.192 | ok |
Load after:  12:23:25 up 1 day,  2:58,  0 users,  load average: 106.39, 103.27, 106.46
