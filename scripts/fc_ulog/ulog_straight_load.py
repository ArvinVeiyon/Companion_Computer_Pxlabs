#!/usr/bin/env python3
"""Per-wheel current in steady STRAIGHT driving: both sides commanded the same sign and steady,
all four wheels turning 150-1200 rpm. A wheel needing more current than its same-side partner on the
same command = more drag or more load on THAT wheel.
usage: ulog_straight_load.py LOG...   (READ-ONLY)"""
import sys, numpy as np
from pyulog import ULog
N = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}; O = ('FR', 'FL', 'RR', 'RL')
print(f'{"log":10s} {"secs":>5s} | median A  FR    FL    RR    RL  | median rpm FR    FL    RR    RL')
for fn in sys.argv[1:]:
    u = ULog(fn, ['esc_status', 'actuator_motors']); d = {x.name: x.data for x in u.data_list}; t0 = u.start_timestamp
    if 'actuator_motors' not in d: print(f'{fn:10s} no actuator_motors'); continue
    e = d['esc_status']; te = (e['timestamp'] - t0) / 1e6; am = d['actuator_motors']; ta = (am['timestamp'] - t0) / 1e6
    c0 = np.interp(te, ta, am['control[0]']); c1 = np.interp(te, ta, am['control[1]'])
    W = {}
    for j in range(4):
        a = int(np.median(e[f'esc[{j}].esc_address']))
        if a in N: W[N[a]] = (np.abs(e[f'esc[{j}].esc_rpm']), np.abs(e[f'esc[{j}].esc_current']))
    if len(W) < 4: print(f'{fn.split("/")[-1]:10s} esc {sorted(W)}'); continue
    k = 80                                                             # ~0.5 s at 165 Hz
    sd = lambda x: np.array([np.std(x[max(0, i - k):i + 1]) for i in range(len(x))])
    m = (c0 * c1 > 0) & (np.abs(c0 - c1) < 0.05) & (np.abs(c0) > 0.08) & (sd(c0) < 0.02)
    m &= np.all([(W[w][0] > 150) & (W[w][0] < 1200) for w in O], axis=0)
    secs = m.sum() / 165
    if secs < 1: print(f'{fn.split("/")[-1]:10s} {secs:5.1f} | too little straight driving'); continue
    print(f'{fn.split("/")[-1]:10s} {secs:5.1f} |         ' + ' '.join(f'{np.median(W[w][1][m]):5.1f}' for w in O) +
          ' |            ' + ' '.join(f'{np.median(W[w][0][m]):5.0f}' for w in O))
