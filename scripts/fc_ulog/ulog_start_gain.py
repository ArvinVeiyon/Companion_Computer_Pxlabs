#!/usr/bin/env python3
"""Starts from rest: commanded ERPM vs motor current in the first 0.1/0.3/0.5 s (Desktop Claude MSG_03 Q4). READ-ONLY."""
import sys, numpy as np
from pyulog import ULog
u = ULog(sys.argv[1], ['esc_status', 'actuator_motors']); t0 = u.start_timestamp
d = {x.name: x for x in u.data_list}; e = d['esc_status'].data; te = (e['timestamp'] - t0) / 1e6
am = d['actuator_motors'].data; ta = (am['timestamp'] - t0) / 1e6
NAME = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}; SIDE = {10: 0, 12: 0, 11: 1, 13: 1}
print(' wheel   t      cmd_ERPM@+0.1  I@+0.1  I@+0.3  I@+0.5  rpm@+0.3 | P-only prediction 0.01 A/ERPM')
rows = []
for j in range(4):
    a = int(np.median(e[f'esc[{j}].esc_address'])); c = am[f'control[{SIDE[a]}]']
    r = np.abs(e[f'esc[{j}].esc_rpm']); i = e[f'esc[{j}].esc_current']
    on = np.abs(c) > 0.01
    for k in np.where(on[1:] & ~on[:-1])[0] + 1:
        ts = ta[k]
        pre = (te > ts - 0.5) & (te < ts)
        if not pre.any() or r[pre].max() > 20: continue          # must start from rest
        at = lambda dt: np.interp(ts + dt, te, i)
        cmd = abs(np.interp(ts + 0.1, ta, c)) * 8880
        rows.append((NAME[a], ts, cmd, at(0.1), at(0.3), at(0.5), np.interp(ts + 0.3, te, r)))
for n, ts, cmd, i1, i3, i5, r3 in sorted(rows, key=lambda x: x[1])[:40]:
    print(f' {n}  {ts:7.1f}  {cmd:8.0f}      {i1:5.1f}   {i3:5.1f}   {i5:5.1f}   {r3:5.0f}    | {min(0.01*cmd, 25):5.1f} A')
x = np.array([r[2] for r in rows]); y = np.array([r[3] for r in rows])
m = x < 2000
if m.sum() > 3: print(f'\nstarts with cmd < 2000 ERPM: n={m.sum()}, median I@+0.1 / cmd = {np.median(y[m]/x[m])*1000:.1f} mA per ERPM (P-only model 10.0)')
