#!/usr/bin/env python3
"""Independent brute-force check of the repo's Theorem A and Theorem B (README @ f023c46),
over all permutations (Kendall distance = min adjacent swaps, paper Lemma 1).
Grid: x, y in {0,1,2}^n, n = 1..6; scores: distinct (rs = 0..n-1) AND a tied-score grid for n<=4;
psi in {0, 0.5, 0.9, 1}."""
import itertools, math, sys
from fractions import Fraction
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # repo root
from fbs_gyro.fbs import fair_bubble_sort
from fbs_gyro.oracle import layer_ranks
def S(a):
    return sum((a[i] < a[j]) - (a[i] > a[j]) for i in range(len(a)) for j in range(i+1, len(a)))
def kendall(rs, r):
    pos = {v: i for i, v in enumerate(rs)}; q = [pos[v] for v in r]
    return sum(q[i] > q[j] for i in range(len(q)) for j in range(i+1, len(q)))
okA = okB = tot = 0; bad = []
for n in range(1, 7):
    score_sets = [[float(n-i) for i in range(n)]]
    if n <= 4: score_sets += [list(map(float, s)) for s in itertools.product(range(2), repeat=n)]
    perms = list(itertools.permutations(range(n)))
    for score in score_sets:
        rs = sorted(range(n), key=lambda i: (-score[i], i))
        for x in itertools.product(range(3), repeat=n):
            for y in (itertools.product(range(3), repeat=n) if n <= 4 else [x]):
                L = layer_ranks(np.array([x, y], dtype=float).T.copy()).tolist() if n else []
                for psi in ('0', '0.5', '0.9', '1'):
                    tot += 1
                    # Theorem A on all rows
                    res = fair_bubble_sort(score, list(x), psi)
                    ds = res.delta_star
                    mA = min(kendall(rs, r) for r in perms if abs(S([x[i] for i in r])) <= ds)
                    okA += mA == res.k_star == kendall(rs, res.order)
                    # Theorem B: front-first, non-front block fair (block Delta*)
                    nf = [i for i in rs if L[i] != 1]; fr = [i for i in rs if L[i] == 1]
                    rb = fair_bubble_sort([score[i] for i in nf], [x[i] for i in nf], psi)
                    vf = sum(L[rs[a]] > 1 and L[rs[b]] == 1 for a in range(n) for b in range(a+1, n))
                    k = len(fr)
                    mB = min(kendall(rs, r) for r in perms
                             if all(L[i] == 1 for i in r[:k]) and abs(S([x[i] for i in r[k:]])) <= rb.delta_star)
                    out = fr + [nf[j] for j in rb.order]
                    good = mB == vf + rb.k_star == kendall(rs, out)
                    okB += good
                    if not good and len(bad) < 5: bad.append((n, score, x, y, psi, mB, vf, rb.k_star))
    print(f"n={n}: cumulative cases={tot} thmA_ok={okA} thmB_ok={okB}", flush=True)
print("failures:", bad or "none")
