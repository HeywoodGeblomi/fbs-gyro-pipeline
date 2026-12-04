#!/usr/bin/env python3
"""Named cases + machine-K* (non-front block) contrast. Repo fbs.py/oracle.py at f023c46."""
import itertools, math, sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # repo root
from fbs_gyro.fbs import fair_bubble_sort
from fbs_gyro.oracle import layer_ranks
def ev(x, y, psi='0.9'):
    n = len(x); score = [float(n-i) for i in range(n)]
    L = layer_ranks(np.array([x, y], dtype=float).T.copy()).tolist()
    vl = sum(L[a] > L[b] for a in range(n) for b in range(a+1, n))
    vf = sum(L[a] > 1 and L[b] == 1 for a in range(n) for b in range(a+1, n))
    kp = fair_bubble_sort(score, list(x), psi).k_star
    nf = [i for i in range(n) if L[i] != 1]          # machine.py l.108-111 (rs = 0..n-1)
    km = fair_bubble_sort([score[i] for i in nf], [x[i] for i in nf], psi).k_star if nf else 0
    return dict(layers=L, kstar_paper_allrows=kp, kstar_machine_nonfront=km, V_layers=vl, V_front=vf)
print("psi=0.9, score = n..1 (rs = rows 0..n-1), attribute = x")
for x in [(1, 0), (0, 2, 1), (0, 1, 2), (0, 1, 2, 3), (0, 0, 1)]:
    y = x if x != (0, 0, 1) else (0, 0, 0)
    print(f"x={x} y={y}:", ev(x, y))
# smallest n where machine K* > a layer count, all x, y in {0..n-1}^n, psi=0.9; and restricted to x=y
for restrict in (False, True):
    found = None
    for n in range(1, 5):
        for x in itertools.product(range(n), repeat=n):
            for y in ([x] if restrict else itertools.product(range(n), repeat=n)):
                r = ev(x, y)
                if r['kstar_machine_nonfront'] > max(r['V_layers'], r['V_front']) and r['V_layers'] == 0 and r['V_front'] == 0:
                    found = (n, x, y, r); break
            if found: break
        if found: break
    print(f"machine K* > both counts = 0, {'x=y only' if restrict else 'all x,y'}: smallest = {found}")
found = None
for n in range(1, 5):
    for x in itertools.product(range(n), repeat=n):
        r = ev(x, x)
        if r['kstar_paper_allrows'] > 0 and r['V_layers'] == 0 and r['V_front'] == 0:
            found = (n, x, r); break
    if found: break
print(f"paper K* > both counts = 0, x=y only, psi=0.9: smallest = {found}")
