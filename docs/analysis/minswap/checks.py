#!/usr/bin/env python3
"""Independent checks of the layer-swap candidate statement (repo README 'Open question').
Written from scratch; no repo code imported. Seeds fixed. See FINDINGS.md."""
import itertools, math, random, sys
from collections import deque, Counter
from fractions import Fraction

# ---------- layers: two independent constructions ----------
def dominates(q, p):  # lower-is-better weak dominance (repo oracle.py docstring definition)
    return q[0] <= p[0] and q[1] <= p[1] and (q[0] < p[0] or q[1] < p[1])

def layers_peel(P):
    """Peel non-dominated sets: layer 1 = rows nobody (remaining) dominates, remove, repeat."""
    n = len(P); lay = [0]*n; rem = set(range(n)); k = 0
    while rem:
        k += 1
        front = [i for i in rem if not any(dominates(P[j], P[i]) for j in rem if j != i)]
        for i in front: lay[i] = k
        rem -= set(front)
    return lay

def layers_chain(P):
    """1 + longest dominating chain above i (the repo's oracle definition, re-derived)."""
    n = len(P); order = sorted(range(n), key=lambda i: (P[i][0], P[i][1])); lay = [0]*n
    for i in order:
        lay[i] = 1 + max([lay[j] for j in range(n) if dominates(P[j], P[i])], default=0)
    return lay

# ---------- counts ----------
def pred_strict(seq):  # seq = labels in rs order
    return sum(seq[a] > seq[b] for a in range(len(seq)) for b in range(a+1, len(seq)))
def pred_front(seq):
    m = min(seq) if seq else 0
    return sum(seq[a] > m and seq[b] == m for a in range(len(seq)) for b in range(a+1, len(seq)))

class Fenwick:
    def __init__(s, n): s.t = [0]*(n+1)
    def add(s, i, v=1):
        while i < len(s.t): s.t[i] += v; i += i & -i
    def sum(s, i):
        r = 0
        while i > 0: r += s.t[i]; i -= i & -i
        return r

def label_inversions_fenwick(seq):
    """Pairs (a<b) with seq[a] > seq[b], O(n log n). Dense-compress labels first."""
    vals = {v: k+1 for k, v in enumerate(sorted(set(seq)))}
    F = Fenwick(len(vals)); seen = 0; inv = 0
    for v in seq:
        c = vals[v]; inv += seen - F.sum(c); F.add(c); seen += 1
    return inv

def merge_count(seq):
    a = list(seq)
    def rec(lo, hi):
        if hi - lo <= 1: return 0
        mid = (lo+hi)//2; c = rec(lo, mid) + rec(mid, hi)
        L, R = a[lo:mid], a[mid:hi]; i = j = 0; k = lo
        while i < len(L) and j < len(R):
            if R[j] < L[i]: a[k] = R[j]; c += len(L)-i; j += 1
            else: a[k] = L[i]; i += 1
            k += 1
        while i < len(L): a[k] = L[i]; i += 1; k += 1
        while j < len(R): a[k] = R[j]; j += 1; k += 1
        return c
    return rec(0, len(a))

def greedy_bubble_swaps(seq):
    """Repeatedly swap an adjacent strict descent; return #swaps and final seq."""
    s = list(seq); cnt = 0; changed = True
    while changed:
        changed = False
        for k in range(len(s)-1):
            if s[k] > s[k+1]: s[k], s[k+1] = s[k+1], s[k]; cnt += 1; changed = True
    return cnt, s

def kemeny(order_a, order_b):
    pos = {x: i for i, x in enumerate(order_a)}
    return merge_count([pos[x] for x in order_b])

# ---------- BFS ----------
def bfs_items(start, lab, target):
    """Item-level BFS over arrangements of distinct items (no projection shortcut)."""
    start = tuple(start)
    if target([lab[x] for x in start]): return 0
    seen = {start}; q = deque([(start, 0)]); n = len(start)
    while q:
        s, d = q.popleft()
        for k in range(n-1):
            t = list(s); t[k], t[k+1] = t[k+1], t[k]; t = tuple(t)
            if t in seen: continue
            if target([lab[x] for x in t]): return d+1
            seen.add(t); q.append((t, d+1))
    return -1

def bfs_words(word, target):
    """Word-level BFS (label sequences). Valid by the projection lemma in FINDINGS.md §3.4."""
    word = tuple(word)
    if target(word): return 0
    seen = {word}; q = deque([(word, 0)]); n = len(word)
    while q:
        s, d = q.popleft()
        for k in range(n-1):
            if s[k] == s[k+1]: continue  # no-op swap at word level
            t = list(s); t[k], t[k+1] = t[k+1], t[k]; t = tuple(t)
            if t in seen: continue
            if target(t): return d+1
            seen.add(t); q.append((t, d+1))
    return -1

nondec = lambda w: all(w[k] <= w[k+1] for k in range(len(w)-1))
def front_ok(w):
    m = min(w) if w else 0
    return all(not (w[k] > m and w[k+1] == m) for k in range(len(w)-1))

def instance(rng, n, ties):
    P = [(rng.random(), rng.random()) for _ in range(n)]
    if ties: P = [(math.floor(x*3)/3, math.floor(y*3)/3) for x, y in P]
    score = [rng.random() for _ in range(n)]
    if ties: score = [math.floor(s*3)/3 for s in score]   # score ties too (repo kept scores continuous)
    lay = layers_peel(P); assert lay == layers_chain(P)
    rs = sorted(range(n), key=lambda i: (-score[i], i))
    return P, score, lay, rs

def section(t): print("\n== " + t + " ==")

def main():
    rng = random.Random(20261203)
    # 1. Item-level BFS with real dominance layers (repo protocol, extended).
    section("1. item-level BFS, real dominance layers")
    for n, trials in [(2,300),(3,300),(4,300),(5,300),(6,300),(7,300),(8,200),(9,40)]:
        okA = okB = okS = 0
        for t in range(trials):
            P, score, lay, rs = instance(rng, n, t % 2 == 1)
            seq = [lay[i] for i in rs]
            dA = bfs_items(rs, lay, nondec); dB = bfs_items(rs, lay, front_ok)
            stable = sorted(rs, key=lambda i: lay[i])
            okA += dA == pred_strict(seq); okB += dB == pred_front(seq)
            okS += kemeny(rs, stable) == pred_strict(seq)
        print(f"n={n} trials={trials} targetA_ok={okA} targetB_ok={okB} stable_attains={okS}")
    # 2. Word-level BFS (projection lemma) for larger n.
    section("2. word-level BFS, real dominance layers, n=10..12")
    for n, trials in [(10,60),(11,30),(12,12)]:
        okA = okB = 0; maxd = 0
        for t in range(trials):
            P, score, lay, rs = instance(rng, n, t % 2 == 1)
            seq = [lay[i] for i in rs]
            dA = bfs_words(seq, nondec); dB = bfs_words(seq, front_ok)
            okA += dA == pred_strict(seq); okB += dB == pred_front(seq); maxd = max(maxd, dA)
        print(f"n={n} trials={trials} targetA_ok={okA} targetB_ok={okB} max_dist={maxd}")
    # 3. Exhaustive word-level over all label words (weak orders) up to n=7.
    section("3. exhaustive word-level: every label word over {1..n} up to relabel, n<=7 (C exhaustive covers n<=10 at item level)")
    for n in range(1, 10):
        tot = okA = okB = 0
        for w in itertools.product(range(n), repeat=n):
            vals = sorted(set(w))
            if vals != list(range(len(vals))): continue   # canonical (dense) words only
            tot += 1
            okA += bfs_words(w, nondec) == pred_strict(w)
            okB += bfs_words(w, front_ok) == pred_front(w)
        print(f"n={n} words={tot} targetA_ok={okA} targetB_ok={okB}")
        if n >= 7: break   # n=8,9 dense words: 545835/7087261 -- too slow in Python; C covers n<=10
    # 4. Meter cross-check: Fenwick vs O(n^2) vs merge sort vs greedy bubble vs stable-sort Kemeny.
    section("4. counting cross-check")
    bad = 0; cases = 0
    for n in list(range(0, 60)) + [100, 300, 1000]:
        for t in range(40 if n < 60 else 5):
            k = rng.choice([1, 2, 3, 5, n or 1, 10**6])
            seq = [rng.randrange(k) for _ in range(n)]
            a = label_inversions_fenwick(seq); b = pred_strict(seq) if n <= 300 else a; c = merge_count(seq)
            g, final = greedy_bubble_swaps(seq) if n <= 300 else (a, sorted(seq))
            items = list(range(n)); stable = sorted(items, key=lambda i: seq[i])
            e = kemeny(items, stable)
            cases += 1
            if not (a == b == c == g == e) or final != sorted(seq): bad += 1
    print(f"cases={cases} disagreements={bad}")
    big = [rng.randrange(50) for _ in range(100000)]
    print(f"n=100000, 50 labels: fenwick={label_inversions_fenwick(big)} mergesort={merge_count(big)}")
    # 5. Alternative readings -> concrete counterexamples.
    section("5. alternative readings (expected to FAIL; these are counterexamples to misreadings)")
    # 5a weak count (ties counted)
    w = (1, 1); print(f"5a weak count on labels {w}: weak_pairs=1, BFS min to non-decreasing={bfs_words(w, nondec)}")
    # 5b one fixed target (layer, then row id) instead of the set of all non-decreasing orders
    rs = [1, 0]; lab = {0: 1, 1: 1}
    fixed = sorted(rs, key=lambda i: (lab[i], i))
    print(f"5b rs={rs} both layer 1: count=0, swaps to fixed target {fixed} = {kemeny(rs, fixed)}")
    # 5c using the full layer count for the front target
    w = (3, 2, 1); print(f"5c labels {w}: full-layer count={pred_strict(w)}, front count={pred_front(w)}, BFS front min={bfs_words(w, front_ok)}")
    # 5d conflating with FBS K* = ceil((Delta0-Delta*)/2)
    def fbs_kstar(score, attr, psi):
        n = len(score); R = sorted(range(n), key=lambda i: (-score[i], i)); A = [attr[i] for i in R]
        up = sum(A[i] < A[j] for i in range(n) for j in range(i+1, n)); dn = sum(A[i] > A[j] for i in range(n) for j in range(i+1, n))
        d0 = abs(up-dn); ds = max(math.floor((1-Fraction(str(psi)))*math.comb(n, 2)), d0 % 2)
        return max(0, -(-(d0-ds)//2))
    P = [(0.0, 1.0), (1.0, 0.0), (2.0, 2.0)]; score = [0.1, 0.2, 0.9]   # rs = [2,1,0]; layers [1,1,2]
    lay = layers_peel(P); rs = sorted(range(3), key=lambda i: (-score[i], i)); seq = [lay[i] for i in rs]
    for psi in (0, 0.5, 1):
        print(f"5d P={P} score={score} layers={lay} rs={rs}: layer count={pred_strict(seq)}, FBS K*(attr=x, psi={psi})={fbs_kstar(score, [p[0] for p in P], psi)}")
    agree = tot = 0
    for t in range(2000):
        n = rng.randrange(2, 30); P, score, lay, rs = instance(rng, n, t % 2 == 1)
        tot += 1; agree += pred_strict([lay[i] for i in rs]) == fbs_kstar(score, [p[0] for p in P], 0.9)
    print(f"5d random n=2..29, psi=0.9: layer count == FBS K* on {agree}/{tot}")

if __name__ == "__main__":
    main()
