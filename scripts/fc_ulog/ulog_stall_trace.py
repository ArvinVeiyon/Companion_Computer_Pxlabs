#!/usr/bin/env python3
"""Full-resolution trace of a pivot window: PX4 motor command vs each wheel's measured rpm/current,
battery V/A, body yaw rate. Answers "did the wheel STOP or STUTTER, and what was it given?"
usage: ulog_stall_trace.py LOG T_START T_END [STEP]   (READ-ONLY)"""
import sys, numpy as np
from pyulog import ULog
fn, t1, t2 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); step = float(sys.argv[4]) if len(sys.argv) > 4 else 0.25
u = ULog(fn, ['esc_status', 'battery_status', 'actuator_motors', 'vehicle_angular_velocity'])
d = {x.name: x.data for x in u.data_list}; t0 = u.start_timestamp
e = d['esc_status']; N = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}; W = {}
for j in range(4):
    a = int(np.median(e[f'esc[{j}].esc_address'])); ts = e[f'esc[{j}].timestamp']
    keep = np.r_[True, np.diff(ts) > 0]                       # fresh samples only
    W[N[a]] = dict(t=(ts[keep] - t0) / 1e6, rpm=e[f'esc[{j}].esc_rpm'][keep], i=e[f'esc[{j}].esc_current'][keep])
am = d['actuator_motors']; ta = (am['timestamp'] - t0) / 1e6
b = d['battery_status']; tb = (b['timestamp'] - t0) / 1e6
av = d['vehicle_angular_velocity']; tv = (av['timestamp'] - t0) / 1e6
at = lambda arr, t: min(np.searchsorted(arr, t), len(arr) - 1)
print(f'fresh ESC samples/s: ' + ' '.join(f'{w} {len(W[w]["t"])/(W[w]["t"][-1]-W[w]["t"][0]):.0f}' for w in W))
print('   t   | cmd0  cmd1 | FR rpm    A | RL rpm    A | FL rpm    A | RR rpm    A | bat V  bat A | yaw dps')
for t in np.arange(t1, t2 + 1e-9, step):
    k = at(ta, t); s = f'{t:6.2f} | {am["control[0]"][k]:+.2f} {am["control[1]"][k]:+.2f} |'
    for w in ('FR', 'RL', 'FL', 'RR'):
        x = W[w]; k = at(x['t'], t); s += f' {x["rpm"][k]:5.0f} {x["i"][k]:5.1f} |'
    kb, kv = at(tb, t), at(tv, t)
    s += f' {b["voltage_v"][kb]:5.2f} {b["current_a"][kb]:5.1f} | {np.degrees(av["xyz[2]"][kv]):+6.1f}'
    print(s)
# stop vs stutter, per wheel, over the window
print('\nper wheel over the window: % samples at |rpm|<5 (fully stopped) | rpm restarts (0 -> >=30 -> 0) | max |rpm| | median A')
for w in ('FR', 'RL', 'FL', 'RR'):
    x = W[w]; m = (x['t'] >= t1) & (x['t'] <= t2); r = np.abs(x['rpm'][m]); i = np.abs(x['i'][m])
    moving = r >= 30; restarts = int(np.sum(np.diff(moving.astype(int)) == 1))
    print(f'  {w}: {100*np.mean(r<5):5.1f} % stopped | {restarts:3d} restarts | max {r.max():5.0f} | {np.median(i):5.1f} A')
