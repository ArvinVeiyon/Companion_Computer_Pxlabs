#!/usr/bin/env python3
"""For every speed DIP of a turning wheel (|rpm| falls below 40 % of its 0.5 s running median, median >= 60):
what did that wheel's CURRENT do, and did its same-side partner dip too?
  current UP during the dip ......... wheel held back mechanically (ground grab / bind)
  current ~0 during the dip ......... ESC lost drive (commutation / hall / dropout)
  partner dips at the same moment ... whole side / body event, not one wheel
usage: ulog_dip_cause.py LOG...   (READ-ONLY)"""
import sys, numpy as np
from pyulog import ULog
N = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}; O = ('FR', 'FL', 'RR', 'RL')
PART = {'FR': 'RR', 'RR': 'FR', 'FL': 'RL', 'RL': 'FL'}
print(f'{"log":10s} wheel  dips | I before -> I in dip (median) | dips with I<2 A | partner also dipped')
for fn in sys.argv[1:]:
    u = ULog(fn, ['esc_status']); e = u.data_list[0].data; t0 = u.start_timestamp
    W = {}
    for j in range(4):
        a = int(np.median(e[f'esc[{j}].esc_address'])); ts = e[f'esc[{j}].timestamp']
        k = np.r_[True, np.diff(ts) > 0]
        if a in N: W[N[a]] = ((ts[k] - t0) / 1e6, np.abs(e[f'esc[{j}].esc_rpm'][k]), np.abs(e[f'esc[{j}].esc_current'][k]))
    if len(W) < 4: print(f'{fn:10s} esc {sorted(W)}'); continue
    dipT = {}
    for w in O:
        t, r, i = W[w]; n = 25                                     # ~0.5 s at 49 Hz
        med = np.array([np.median(r[max(0, k - n):k]) if k > 5 else 0 for k in range(len(r))])
        low = (r < 0.4 * med) & (med >= 60)
        starts = np.where(np.diff(low.astype(int)) == 1)[0] + 1
        dipT[w] = [(t[k], i[max(0, k - 5):k].mean(), i[k:k + 5].mean()) for k in starts if k > 5]
    for w in O:
        ds = dipT[w]
        if not ds: continue
        pt = np.array([x[0] for x in dipT[PART[w]]])
        both = sum(1 for x in ds if len(pt) and np.min(np.abs(pt - x[0])) < 0.15)
        print(f'{fn.split("/")[-1]:10s} {w:4s} {len(ds):5d} | {np.median([x[1] for x in ds]):5.1f} -> {np.median([x[2] for x in ds]):5.1f} A'
              f'               | {sum(1 for x in ds if x[2] < 2):4d}            | {both:4d} ({PART[w]})')
