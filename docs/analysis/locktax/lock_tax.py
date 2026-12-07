#!/usr/bin/env python3
"""Lock-repair tax on the 1,400 n<=8 cases of scripts/check_layer_swap_theorem.py.

Cases: regenerated with the same RNG calls (seed 2026, n=2..8, 200 per n, odd t
with ties). Poset P: weak dominance on (x, y), lower is better (fbs_gyro/oracle.py).
Layers: fbs_gyro.oracle.layer_ranks (asserted equal to PrymGyroSort, as the repo
script does).

Output orders sigma examined (only orders the repo actually produces):
  score        rs = rows by descending score, ties by row id (FBS Alg.1 line 1)
  fbs          fair_bubble_sort(score, attr=x, psi) order (pipeline FBS lane)
  front_first  run_machine(data, psi).order (sealed Prym front + FBS on the rest)
  gyro_sort    rs stable-sorted by the GyroRank-lane layers (tie-fixed header,
               patched/gyrorank). The GyroRank lane only emits layers; this is the
               gate of rs under GyroRank's layers. Derived, not a repo output.
  gyro_sort_legacy  same with the unpatched vendored header (lane gyrorank_legacy,
               equal-x bug); this was "gyro_sort" before the tie fix.
  prym_gate    rs stable-sorted by Prym layers = gate_Layer(rs); control (Delta=0).
Borda and rank-sum orders do not exist anywhere in the repo, so they are not run.

Per (case, sigma): exact d(sigma, L(P)) by DP over down-sets and, independently,
by enumerating all n! permutations; BrokenLocks, BuryingInv; d(sigma, Layer(P))
by Fenwick and by enumeration. Checks the identity, the sandwich, and the
3-point criterion  d(sigma,L(P)) > BrokenLocks  <=>  has_sandwich(sigma).
Also checks the criterion on every labelled poset with n <= 5 and every sigma.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from fbs_gyro import gyro_lanes                                          # noqa: E402
from fbs_gyro.fbs import fair_bubble_sort                                 # noqa: E402
from fbs_gyro.layer_gate import (dist_to_extensions, gate_layer,          # noqa: E402
                                 has_sandwich, layer_distance, lock_split)
from fbs_gyro.machine import run_machine                                  # noqa: E402
from fbs_gyro.oracle import layer_ranks, weakly_dominates                 # noqa: E402

METHODS = ["score", "fbs", "front_first", "gyro_sort", "gyro_sort_legacy", "prym_gate"]
_PERMS = {}


def perms(n):
    if n not in _PERMS:
        P = np.array(list(itertools.permutations(range(n))), dtype=np.int8)
        pos = np.argsort(P, axis=1)              # pos[r, item] = position
        _PERMS[n] = (P, pos)
    return _PERMS[n]


def cases(trials, max_n, seed):
    rng = np.random.default_rng(seed)
    for n in range(2, max_n + 1):
        for t in range(trials):
            ties = t % 2 == 1
            X = rng.random((n, 2))
            if ties:
                X = np.floor(X * 3) / 3
            X = np.ascontiguousarray(X)
            score = rng.random(n)
            yield n, t, X, score


def brute(sigma, less, layer):
    """(d to L(P), d to Layer(P)) by enumerating all n! permutations."""
    n = len(sigma)
    P, pos = perms(n)
    ps = np.empty(n, dtype=np.int64)
    ps[list(sigma)] = np.arange(n)
    d = np.zeros(len(P), dtype=np.int64)
    ext = np.ones(len(P), dtype=bool)
    lay = np.ones(len(P), dtype=bool)
    for a in range(n):
        for b in range(a + 1, n):
            ab = pos[:, a] < pos[:, b]
            d += ab != (ps[a] < ps[b])
            if less[a][b]:
                ext &= ab
            if less[b][a]:
                ext &= ~ab
            if layer[a] < layer[b]:
                lay &= ab
            elif layer[b] < layer[a]:
                lay &= ~ab
    return int(d[ext].min()), int(d[lay].min())


def hasse(less, S):
    S = list(S)
    return sorted((u, v) for u in S for v in S if less[u][v]
                  and not any(less[u][w] and less[w][v] for w in S))


def canon(less, sub_sigma):
    """Isomorphism-invariant label of (poset on subset, sigma restricted): elements are
    named 1..k by a linear extension chosen to minimise the key; returns (Hasse, sigma)."""
    S = list(sub_sigma)
    best = None
    for perm in itertools.permutations(S):
        name = {v: i + 1 for i, v in enumerate(perm)}
        if any(less[u][v] and name[u] > name[v] for u in S for v in S):
            continue
        rel = tuple(sorted((name[u], name[v]) for u, v in hasse(less, S)))
        key = (rel, "".join(str(name[v]) for v in sub_sigma))
        if best is None or key < best:
            best = key
    return best


def minimal_witness(sigma, less):
    """Smallest induced sub-instance with tax > 0 (tax is monotone under restriction)."""
    n = len(sigma)
    for k in range(3, n + 1):
        for S in itertools.combinations(range(n), k):
            sub = [v for v in sigma if v in S]
            idx = {v: i for i, v in enumerate(S)}
            sl = [[less[a][b] for b in S] for a in S]
            ssig = [idx[v] for v in sub]
            if tax_generic(ssig, sl) > 0:
                return canon(less, sub), sub
    return None, None


def tax_generic(sigma, less):
    n = len(sigma)
    pos = {v: k for k, v in enumerate(sigma)}
    broken = sum(less[b][a] for a in range(n) for b in range(n) if pos[a] < pos[b])
    pred = [sum(1 << u for u in range(n) if less[u][v]) for v in range(n)]
    before = [sum(1 << u for u in range(n) if pos[u] < pos[v]) for v in range(n)]
    full = (1 << n) - 1
    INF = 1 << 60
    best = [INF] * (1 << n)
    best[0] = 0
    for S in range(1 << n):
        if best[S] == INF:
            continue
        for v in range(n):
            if not (S >> v) & 1 and pred[v] & ~S == 0:
                T = S | (1 << v)
                w = best[S] + bin(before[v] & ~T).count("1")
                if w < best[T]:
                    best[T] = w
    return best[full] - broken


def sandwich_generic(sigma, less):
    n = len(sigma)
    inc = lambda a, b: not less[a][b] and not less[b][a]
    return any(less[sigma[k]][sigma[i]] and inc(sigma[j], sigma[i]) and inc(sigma[j], sigma[k])
               for i in range(n) for j in range(i + 1, n) for k in range(j + 1, n))


def all_posets(n):
    pairs = [(a, b) for a in range(n) for b in range(n) if a != b]
    seen = set()
    # strict partial orders = transitively closed, antisymmetric relations
    for mask in range(1 << len(pairs)):
        R = {pairs[i] for i in range(len(pairs)) if mask >> i & 1}
        if any((b, a) in R for a, b in R):
            continue
        if any((a, c) not in R for a, b in R for b2, c in R if b == b2):
            continue
        yield [[(a, b) in R for b in range(n)] for a in range(n)]


def abstract_check(max_n):
    out = {}
    for n in range(2, max_n + 1):
        npos = nsig = npos_tax = bad = 0
        for less in all_posets(n):
            npos += 1
            for sigma in itertools.permutations(range(n)):
                nsig += 1
                t = tax_generic(list(sigma), less)
                npos_tax += t > 0
                bad += (t > 0) != sandwich_generic(sigma, less)
        out[n] = {"posets": npos, "pairs": nsig, "tax_pos": npos_tax, "criterion_failures": bad}
    return out


def run(trials, max_n, seed, psi):
    rows = []
    for n, t, X, score in cases(trials, max_n, seed):
        lay_p, _ = gyro_lanes.execute_gyro_rank("prymgyrosort", X)
        L = layer_ranks(X)
        assert (lay_p == L).all()
        L = L.tolist()
        lay_g, _ = gyro_lanes.execute_gyro_rank("gyrorank", X)
        lay_gl, _ = gyro_lanes.execute_gyro_rank("gyrorank_legacy", X)
        pts = [tuple(r) for r in X.tolist()]
        less = [[weakly_dominates(pts[a], pts[b]) for b in range(n)] for a in range(n)]
        rs = sorted(range(n), key=lambda i: (-score[i], i))
        data = np.column_stack([X, score])
        orders = {
            "score": rs,
            "fbs": list(fair_bubble_sort(score.tolist(), X[:, 0].tolist(), psi).order),
            "front_first": list(run_machine(data, psi).order),
            "gyro_sort": gate_layer(rs, lay_g.tolist()),
            "gyro_sort_legacy": gate_layer(rs, lay_gl.tolist()),
            "prym_gate": gate_layer(rs, L),
        }
        for m, sigma in orders.items():
            assert sorted(sigma) == list(range(n))
            dL = dist_to_extensions(sigma, X)
            dLb, dLayb = brute(sigma, less, L)
            dLay = layer_distance(sigma, L)
            bl, bur = lock_split(sigma, X, L)
            sw = has_sandwich(sigma, X)
            r = {"n": n, "t": t, "ties": t % 2 == 1, "method": m, "sigma": sigma, "layers": L,
                 "dL": dL, "dL_brute": dLb, "dLayer": dLay, "dLayer_brute": dLayb,
                 "broken": bl, "burying": bur, "tax": dL - bl, "sandwich": sw,
                 "gyro_layers_differ": bool((lay_g != lay_p).any()),
                 "gyro_legacy_layers_differ": bool((lay_gl != lay_p).any())}
            r["checks"] = {
                "dp_eq_brute": dL == dLb,
                "fenwick_eq_brute": dLay == dLayb,
                "identity": dLay == bl + bur,
                "sandwich_lo": bl <= dL,
                "sandwich_hi": dL <= bl + bur,
                "criterion": (dL > bl) == sw,
            }
            if dL > bl:
                w, sub = minimal_witness(sigma, less)
                r["witness"] = {"canon": w, "rows": sub, "points": [pts[v] for v in sub]}
            rows.append(r)
    return rows


def pct(a, b):
    return f"{100.0 * a / b:.1f}%" if b else "-"


def report(rows, abstract):
    lines = []
    P = lines.append
    tot = len(rows)
    fails = Counter()
    for r in rows:
        for k, v in r["checks"].items():
            fails[k] += not v
    P(f"# Lock-repair tax: results\n")
    P(f"(case, order) pairs: {tot} = {tot // len(METHODS)} cases x {len(METHODS)} orders\n")
    P("## Checks (violations / pairs)\n")
    for k in ["dp_eq_brute", "fenwick_eq_brute", "identity", "sandwich_lo", "sandwich_hi", "criterion"]:
        P(f"- {k}: {fails[k]} / {tot}")
    P("\nAbstract check, every labelled poset and every sigma:\n")
    P("| n | posets | (P, sigma) pairs | tax > 0 | criterion failures |\n|---|---|---|---|---|")
    for n, a in abstract.items():
        P(f"| {n} | {a['posets']} | {a['pairs']} | {a['tax_pos']} | {a['criterion_failures']} |")

    P("\n## Per order and n\n")
    P("Mean values; `tax>0` = share with d(sigma,L(P)) > BrokenLocks; "
      "`bury-only` = share with d(sigma,Layer(P)) > d(sigma,L(P)) (Layer distance includes "
      "burying that lock repair does not need); `max tax` = largest Delta_tax.\n")
    for m in METHODS:
        P(f"### {m}\n")
        P("| n | cases | BrokenLocks | BuryingInv | d(σ,L(P)) | d(σ,Layer(P)) | Δtax | tax>0 | max tax | locks broken | bury-only |")
        P("|---|---|---|---|---|---|---|---|---|---|---|")
        by_n = defaultdict(list)
        for r in rows:
            if r["method"] == m:
                by_n[r["n"]].append(r)
        allr = []
        for n in sorted(by_n):
            R = by_n[n]
            allr += R
            P(row_line(str(n), R))
        P(row_line("all", allr))
        hist = Counter(r["tax"] for r in allr)
        P(f"\nΔtax histogram (all n): " + ", ".join(f"{k}: {hist[k]}" for k in sorted(hist)) + "\n")

    P("## Minimal obstructions (smallest induced sub-instance with Δtax > 0)\n")
    W = Counter()
    sizes = Counter()
    first = {}
    for r in rows:
        if r["tax"] > 0:
            c = tuple(map(tuple, r["witness"]["canon"][0])), r["witness"]["canon"][1]
            W[c] += 1
            sizes[len(r["witness"]["rows"])] += 1
            if c not in first or r["n"] < first[c]["n"]:
                first[c] = r
    P(f"Witness sizes: {dict(sizes)}\n")
    P("| Hasse edges (u≺v, dominator first) | σ restricted | count | smallest case (n, t, order) | rows (x, y) |")
    P("|---|---|---|---|---|")
    for c, k in W.most_common():
        r = first[c]
        pts = "; ".join(f"r{v}=({x:.3g},{y:.3g})" for v, (x, y) in zip(r["witness"]["rows"], r["witness"]["points"]))
        P(f"| {', '.join(f'{u}≺{v}' for u, v in c[0])} | {c[1]} | {k} | n={r['n']}, t={r['t']}, {r['method']} | {pts} |")
    return "\n".join(lines) + "\n"


def row_line(label, R):
    k = len(R)
    mean = lambda f: f"{sum(f(r) for r in R) / k:.2f}"
    return (f"| {label} | {k} | {mean(lambda r: r['broken'])} | {mean(lambda r: r['burying'])} | "
            f"{mean(lambda r: r['dL'])} | {mean(lambda r: r['dLayer'])} | {mean(lambda r: r['tax'])} | "
            f"{pct(sum(r['tax'] > 0 for r in R), k)} | {max(r['tax'] for r in R)} | "
            f"{pct(sum(r['broken'] > 0 for r in R), k)} | {pct(sum(r['dLayer'] > r['dL'] for r in R), k)} |")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=200)
    ap.add_argument("--max-n", type=int, default=8)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--psi", default="0.9")
    ap.add_argument("--abstract-max-n", type=int, default=5)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--json", help="also write per-(case, order) rows to this path (~3 MB)")
    a = ap.parse_args()
    rows = run(a.trials, a.max_n, a.seed, a.psi)
    abstract = abstract_check(a.abstract_max_n)
    out = Path(a.out)
    if a.json:
        Path(a.json).write_text(json.dumps(rows, default=str))
    md = report(rows, abstract)
    (out / "lock_tax_out.md").write_text(md)
    print(md)
    bad = sum(not v for r in rows for v in r["checks"].values())
    bad += sum(x["criterion_failures"] for x in abstract.values())
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
