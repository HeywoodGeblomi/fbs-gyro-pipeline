"""Instrumented COPY of the frozen FBS swap loop (fbs_gyro/fbs.py, Algorithm 1).

The loop body below is a line-for-line copy of fbs.fair_bubble_sort with
measurement added; it is not imported from or patched into fbs.py. Same input
-> same R, same swap count (tests/test_fast_instrumented.py checks the output
hash against the frozen reference).

Per swap it measures:
  t_ns        perf_counter_ns() right after the swap's list updates
  ks          the picked pair (k*, k*+1), 0-based positions
  why         always "head of L (FIFO)": Alg.1 L8 takes the head, inserts go to the tail
  fifo_age    swaps since k* was (last) inserted into L
  len_L       length of the eligible list L before the pick
  scan_steps  list nodes read to find k*: always 1 (the head; the list is never scanned)
  ins, rem    list inserts / removes done by this swap's L10-22 update
  delta_before, delta_after   |N_up - N_down| around the swap
Full per-swap rows are kept only every `sample_every`-th swap; everything else
goes into aggregated histograms and per-block (default 10k swaps) wall/CPU time.
"""
from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List

from ..fbs import FBSResult, _sign, concordance_counts, delta_star_raw

PICK_REASON = "head of L (FIFO)"


@dataclass
class SwapProfile:
    sample_every: int
    block: int
    samples: List[dict] = field(default_factory=list)
    block_wall_ns: List[int] = field(default_factory=list)   # wall ns per block of `block` swaps
    block_cpu_ns: List[int] = field(default_factory=list)    # process CPU ns per block
    hist_dt_log2: Counter = field(default_factory=Counter)   # per-swap wall ns, bucket = bit_length
    hist_len_L_log2: Counter = field(default_factory=Counter)
    hist_jump_log2: Counter = field(default_factory=Counter)  # |k*_t - k*_{t-1}|
    hist_fifo_age_log2: Counter = field(default_factory=Counter)
    hist_list_ops: Counter = field(default_factory=Counter)   # (ins, rem) per swap
    scan_steps_total: int = 0
    max_len_L: int = 0
    setup_ns: int = 0
    loop_wall_ns: int = 0
    loop_cpu_ns: int = 0
    tied_neighbour_recomputes: int = 0   # L15 recomputes that gave sigma = 0 (attribute tie)

    def summary(self) -> Dict:
        return dict(sample_every=self.sample_every, block=self.block,
                    n_samples=len(self.samples), n_blocks=len(self.block_wall_ns),
                    scan_steps_total=self.scan_steps_total, max_len_L=self.max_len_L,
                    setup_ns=self.setup_ns, loop_wall_ns=self.loop_wall_ns, loop_cpu_ns=self.loop_cpu_ns,
                    tied_neighbour_recomputes=self.tied_neighbour_recomputes,
                    hist_dt_log2=dict(sorted(self.hist_dt_log2.items())),
                    hist_len_L_log2=dict(sorted(self.hist_len_L_log2.items())),
                    hist_jump_log2=dict(sorted(self.hist_jump_log2.items())),
                    hist_fifo_age_log2=dict(sorted(self.hist_fifo_age_log2.items())),
                    hist_list_ops={f"{a}/{b}": c for (a, b), c in sorted(self.hist_list_ops.items())})


def fair_bubble_sort_instrumented(score, attr, psi, sample_every: int = 1000, block: int = 10000):
    perf_ns, cpu_ns = time.perf_counter_ns, time.process_time_ns
    t_setup = perf_ns()
    n = len(score)
    if len(attr) != n:
        raise ValueError("score and attr must have equal length")
    R = sorted(range(n), key=lambda i: (-score[i], i))
    A = [attr[i] for i in R]
    sigma = [_sign(A[k + 1] - A[k]) for k in range(n - 1)]
    n_up, n_down = concordance_counts(A)
    delta0 = abs(n_up - n_down)
    d_raw = delta_star_raw(n, psi)
    d_star = max(d_raw, delta0 % 2)
    k_star = max(0, -(-(delta0 - d_star) // 2))
    mu = _sign(n_up - n_down)
    m = max(n - 1, 0)
    nxt = [-1] * m
    prv = [-1] * m
    in_L = [False] * m
    ins_at = [0] * m          # swap index at which k was last inserted (for fifo_age)
    head = tail = -1
    len_L = 0
    swaps = 0

    def insert(k):
        nonlocal head, tail, len_L
        in_L[k] = True
        prv[k] = tail
        nxt[k] = -1
        if tail == -1:
            head = k
        else:
            nxt[tail] = k
        tail = k
        len_L += 1
        ins_at[k] = swaps

    def remove(k):
        nonlocal head, tail, len_L
        in_L[k] = False
        p, q = prv[k], nxt[k]
        if p == -1:
            head = q
        else:
            nxt[p] = q
        if q == -1:
            tail = p
        else:
            prv[q] = p
        prv[k] = nxt[k] = -1
        len_L -= 1

    if mu != 0:
        for k in range(m):
            if sigma[k] == mu:
                insert(k)

    P = SwapProfile(sample_every=sample_every, block=block)
    P.setup_ns = perf_ns() - t_setup
    hdt, hlen, hjump, hage, hops = (P.hist_dt_log2, P.hist_len_L_log2, P.hist_jump_log2,
                                    P.hist_fifo_age_log2, P.hist_list_ops)
    loop_w0, loop_c0 = perf_ns(), cpu_ns()
    blk_w, blk_c = loop_w0, loop_c0
    t_prev = loop_w0
    prev_ks = -1
    ties = 0
    while abs(n_up - n_down) > d_star:
        delta_before = abs(n_up - n_down)
        ks = head                                   # Alg.1 L8: head of L, one node read
        if ks == -1:
            raise RuntimeError("no eligible swap although Delta > Delta*")
        P.scan_steps_total += 1
        lenL_before = len_L
        age = swaps - ins_at[ks]
        R[ks], R[ks + 1] = R[ks + 1], R[ks]
        A[ks], A[ks + 1] = A[ks + 1], A[ks]
        n_ins = n_rem = 0
        for l in (ks - 1, ks, ks + 1):
            if l < 0 or l >= m:
                continue
            s_old = sigma[l]
            if l == ks:
                sigma[l] = -sigma[l]
            else:
                sigma[l] = _sign(A[l + 1] - A[l])
                if sigma[l] == 0:
                    ties += 1
            if s_old == mu and sigma[l] != mu:
                remove(l); n_rem += 1
            elif s_old != mu and sigma[l] == mu:
                insert(l); n_ins += 1
        n_up -= mu
        n_down += mu
        swaps += 1
        # ---- measurement only below this line ----
        t = perf_ns()
        dt = t - t_prev
        t_prev = t
        hdt[dt.bit_length()] += 1
        hlen[lenL_before.bit_length()] += 1
        hjump[abs(ks - prev_ks).bit_length() if prev_ks >= 0 else 0] += 1
        hage[age.bit_length()] += 1
        hops[(n_ins, n_rem)] += 1
        if lenL_before > P.max_len_L:
            P.max_len_L = lenL_before
        prev_ks = ks
        if swaps % sample_every == 0 or swaps == 1:
            P.samples.append(dict(swap=swaps, t_ns=t - loop_w0, dt_ns=dt, ks=ks, pair=(ks, ks + 1),
                                  why=PICK_REASON, fifo_age=age, len_L=lenL_before, scan_steps=1,
                                  ins=n_ins, rem=n_rem, delta_before=delta_before,
                                  delta_after=abs(n_up - n_down)))
        if swaps % block == 0:
            c = cpu_ns()
            P.block_wall_ns.append(t - blk_w)
            P.block_cpu_ns.append(c - blk_c)
            blk_w, blk_c = t, c
    P.loop_wall_ns = perf_ns() - loop_w0
    P.loop_cpu_ns = cpu_ns() - loop_c0
    P.tied_neighbour_recomputes = ties
    res = FBSResult(order=R, swaps=swaps, k_star=k_star, delta0=delta0,
                    delta_star_raw=d_raw, delta_star=d_star,
                    delta_final=abs(n_up - n_down), n_up=n_up, n_down=n_down)
    return res, P
