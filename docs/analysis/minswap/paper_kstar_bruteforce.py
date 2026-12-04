#!/usr/bin/env python3
"""Smallest inputs where the paper's K* (FBS Alg.1 / Theorem 1, on ALL rows, attribute = x)
differs from the repo's layer-pair counts |V_layers| and |V_front|.
K* is taken from the repo's own fbs.py (fbs_gyro/fbs.py, run at HEAD f023c46) and
re-derived by an independent formula; layers from the repo's oracle.py and an independent peel.
Search: rows 0..n-1, scores n..1 (so rs = 0,1,..,n-1; every rs is a relabelling of this),
x, y each in {0..n-1}^n (all order types, ties included), and every threshold:
psi = 1 - r/C(n,2) for r = 0..C(n,2) (all reachable Delta*_raw), plus psi = 0.9 reported separately."""
import itertools, math, sys
from fractions import Fraction
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # repo root
from fbs_gyro.fbs import fair_bubble_sort
from fbs_gyro.oracle import layer_ranks

def kstar_indep(xs, psi):
    n = len(xs); up = dn = 0
    for i in range(n):
        for j in range(i+1, n):
            up += xs[i] < xs[j]; dn += xs[i] > xs[j]
    d0 = abs(up-dn); ds = max(math.floor((1-Fraction(psi))*math.comb(n, 2)), d0 % 2)
    return max(0, -(-(d0-ds)//2))

def peel(x, y):
    n = len(x); dom = lambda q, p: x[q] <= x[p] and y[q] <= y[p] and (x[q] < x[p] or y[q] < y[p])
    lay = [0]*n; rem = set(range(n)); k = 0
    while rem:
        k += 1; f = [i for i in rem if not any(dom(j, i) for j in rem if j != i)]
        for i in f: lay[i] = k
        rem -= set(f)
    return lay

def counts(L):
    n = len(L)
    vl = sum(L[a] > L[b] for a in range(n) for b in range(a+1, n))
    vf = sum(L[a] > 1 and L[b] == 1 for a in range(n) for b in range(a+1, n))
    return vl, vf

def search(nmax):
    first = {}  # (count, direction, psi_mode) -> first witness
    for n in range(1, nmax+1):
        C = math.comb(n, 2)
        psis = sorted({Fraction(1) - Fraction(r, C) for r in range(C+1)} if C else {Fraction(1)}) + ['0.9']
        score = [float(n-i) for i in range(n)]
        checked = 0
        for x in itertools.product(range(n), repeat=n):
            for y in itertools.product(range(n), repeat=n):
                L = layer_ranks(np.array([x, y], dtype=float).T.copy()).tolist()
                assert L == peel(x, y)
                vl, vf = counts(L)
                for psi in psis:
                    ks = fair_bubble_sort(score, list(x), psi).k_star
                    assert ks == kstar_indep(x, psi)
                    checked += 1
                    mode = 'psi=0.9' if psi == '0.9' else 'any psi'
                    for cname, c in (('V_layers', vl), ('V_front', vf)):
                        for d, cond in (('K*>count', ks > c), ('K*<count', ks < c)):
                            key = (cname, d, mode)
                            if cond and key not in first:
                                first[key] = dict(n=n, x=x, y=y, layers=L, psi=str(psi), kstar=ks, V_layers=vl, V_front=vf)
        print(f"n={n}: checked {checked} (x, y, psi) cases; K* from repo fbs.py == independent formula on all; repo oracle layers == peel on all")
    return first

if __name__ == '__main__':
    first = search(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
    for k in sorted(first):
        print(k, first[k])
