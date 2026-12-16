#!/usr/bin/env python3
"""Answers to Claude Desktop MSG_01 (Q2-Q4) from one ULog. READ-ONLY."""
import sys, numpy as np
from pyulog import ULog
u = ULog(sys.argv[1], ['esc_status', 'actuator_motors', 'vehicle_angular_velocity', 'sensor_gps', 'rover_throttle_setpoint', 'rover_steering_setpoint'])
t0 = u.start_timestamp; d = {x.name: x for x in u.data_list}
e = d['esc_status'].data; te = (e['timestamp'] - t0) / 1e6
am = d['actuator_motors'].data; ta = (am['timestamp'] - t0) / 1e6
av = d['vehicle_angular_velocity'].data; tv = (av['timestamp'] - t0) / 1e6
g = d['sensor_gps'].data; tg = (g['timestamp'] - t0) / 1e6
NAME = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}; SIDE = {10: 0, 12: 0, 11: 1, 13: 1}   # Motor1 = right, Motor2 = left
W = {}
for j in range(4):
    a = int(np.median(e[f'esc[{j}].esc_address']))
    W[NAME[a]] = dict(rpm=e[f'esc[{j}].esc_rpm'], i=e[f'esc[{j}].esc_current'], v=e[f'esc[{j}].esc_voltage'], p=e[f'esc[{j}].esc_power'],
                      cmd=np.interp(te, ta, am[f'control[{SIDE[a]}]']))
yaw = np.interp(te, tv, av['xyz[2]']); gs = np.interp(te, tg, g['vel_m_s'])
print('== units check')
for k, w in W.items():
    print(f'  {k}: esc_power range {np.nanmin(w["p"]):.0f}..{np.nanmax(w["p"]):.0f}  |  esc_voltage {np.nanmin(w["v"]):.1f}..{np.nanmax(w["v"]):.1f}  |  cmd range {np.nanmin(w["cmd"]):+.2f}..{np.nanmax(w["cmd"]):+.2f}')
# command vs rpm: steady rows, |cmd| > 0.02, low current
m = np.zeros(len(te), bool)
for w in W.values(): m |= False
w = W['FR']; s = (np.abs(w['cmd']) > 0.02) & (np.abs(w['i']) < 4) & (np.abs(w['rpm']) > 100)
ratio = np.median(np.abs(w['rpm'][s]) / np.abs(w['cmd'][s]))
print(f'  FR: esc_rpm per unit command = {ratio:.0f}  (8880 => esc_rpm is ERPM;  ~1270 => esc_rpm = ERPM/7)')
# Q2 straight segments (both sides commanded the same, low yaw, moving)
print('\n== Q2 straight segments (|cmdR-cmdL|<0.02, |cmd|>0.05, |yaw|<0.1 rad/s, GPS>0.3 m/s, >=2 s)')
cr, cl = W['FR']['cmd'], W['FL']['cmd']
ok = (np.abs(cr - cl) < 0.02) & (np.abs(cr) > 0.05) & (np.abs(yaw) < 0.1) & (gs > 0.3)
segs, s0 = [], None
for k in range(len(te)):
    if ok[k] and s0 is None: s0 = k
    if (not ok[k] or k == len(te) - 1) and s0 is not None:
        if te[k] - te[s0] >= 2: segs.append((s0, k))
        s0 = None
for a, b in segs:
    print(f'  t={te[a]:6.1f}s {te[b]-te[a]:4.1f}s cmd {np.mean(cr[a:b]):+.3f} GPS {np.mean(gs[a:b]):.2f} m/s')
    for k, w in W.items():
        sl = slice(a, b)
        print(f'     {k}: rpm {np.mean(np.abs(w["rpm"][sl])):5.0f}  I {np.mean(w["i"][sl]):5.2f} A  power% {np.mean(w["p"][sl]):5.1f}  V {np.mean(w["v"][sl]):5.2f}')
k = np.argmax(np.abs(W['FR']['cmd']))
print(f'  max |cmd| {np.abs(W["FR"]["cmd"][k]):.2f} at t={te[k]:.1f}s; max |rpm| per wheel: ' + ', '.join(f'{n} {np.max(np.abs(w["rpm"])):.0f}' for n, w in W.items()))
# Q3 stall episodes
print('\n== Q3 stalls (I>=20 A, |rpm|<30, >=0.3 s): cmd, yaw rate, GPS, partner')
PART = {'FR': 'RR', 'RR': 'FR', 'FL': 'RL', 'RL': 'FL'}
for n, w in W.items():
    st = (w['i'] >= 20) & (np.abs(w['rpm']) < 30); s0 = None
    for k in range(len(te)):
        if st[k] and s0 is None: s0 = k
        if not st[k] and s0 is not None:
            if te[k] - te[s0] >= 0.3:
                sl = slice(s0, k); p = W[PART[n]]
                print(f'  {n} t={te[s0]:6.1f}s {te[k]-te[s0]:4.2f}s cmd {np.mean(w["cmd"][sl]):+.3f} ({np.mean(w["cmd"][sl])*8880:+5.0f} ERPM-equiv)  '
                      f'yaw {np.mean(yaw[sl]):+.2f} rad/s  GPS {np.mean(gs[sl]):.2f}  power% {np.mean(w["p"][sl]):4.0f}  '
                      f'partner {PART[n]} rpm {np.mean(np.abs(p["rpm"][sl])):4.0f} I {np.mean(p["i"][sl]):4.1f}')
            s0 = None
# Q4 starts with command but little current
print('\n== Q4 commanded (|cmd|>0.01) but I<3 A and |rpm|<30 for >=0.3 s')
for n, w in W.items():
    q = (np.abs(w['cmd']) > 0.01) & (np.abs(w['i']) < 3) & (np.abs(w['rpm']) < 30); s0 = None; c = 0
    for k in range(len(te)):
        if q[k] and s0 is None: s0 = k
        if not q[k] and s0 is not None:
            if te[k] - te[s0] >= 0.3:
                c += 1
                if c <= 6:
                    sl = slice(s0, k)
                    print(f'  {n} t={te[s0]:6.1f}s {te[k]-te[s0]:4.2f}s cmd {np.mean(w["cmd"][sl]):+.3f} (~{abs(np.mean(w["cmd"][sl]))*8880:4.0f} ERPM)  I {np.mean(w["i"][sl]):.2f} A')
            s0 = None
    print(f'  {n}: {c} such episodes')
