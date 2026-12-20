#!/usr/bin/env python3
"""Session-level pivot comparison: achieved yaw rate, per-wheel stall time, time at the current cap.
usage: ulog_pivot_compare.py LOG...   (READ-ONLY)
Pivot sample = |steer|>0.3 and |throttle|<0.05. Stall = >=18 A and <30 rpm. Cap = >=24 A."""
import sys, numpy as np
from pyulog import ULog
NAME = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}; O = ('FR', 'FL', 'RR', 'RL')
print(f'{"log":12s} {"piv_s":>6s} {"|steer|":>7s} {"yaw dps":>8s} {"dps/steer":>9s} | stall % FR/FL/RR/RL     | at>=24A % FR/FL/RR/RL   | V med  I_bat med')
for fn in sys.argv[1:]:
    try:
        u = ULog(fn, ['esc_status', 'rover_throttle_setpoint', 'rover_steering_setpoint',
                      'vehicle_angular_velocity', 'battery_status'])
    except Exception as ex:
        print(fn, 'parse error', ex); continue
    d = {x.name: x.data for x in u.data_list}; t0 = u.start_timestamp
    if not all(k in d for k in ('esc_status', 'rover_steering_setpoint', 'vehicle_angular_velocity')):
        print(f'{fn:12s} missing topics'); continue
    e = d['esc_status']; te = (e['timestamp'] - t0) / 1e6
    f = lambda m, k: np.interp(te, (d[m]['timestamp'] - t0) / 1e6, d[m][k])
    st = d['rover_steering_setpoint']; sk = [k for k in st if k != 'timestamp'][0]
    stv = f('rover_steering_setpoint', sk)
    thv = f('rover_throttle_setpoint', 'throttle_body_x') if 'rover_throttle_setpoint' in d else np.zeros_like(te)
    yaw = np.degrees(np.abs(f('vehicle_angular_velocity', 'xyz[2]')))
    W = {}
    for j in range(4):
        a = int(np.median(e[f'esc[{j}].esc_address']))
        if a in NAME: W[NAME[a]] = (np.abs(e[f'esc[{j}].esc_rpm']), np.abs(e[f'esc[{j}].esc_current']))
    if len(W) < 4: print(f'{fn:12s} esc addresses {sorted(W)}'); continue
    p = (np.abs(stv) > 0.3) & (np.abs(thv) < 0.05)
    if p.sum() < 20: print(f'{fn:12s} no pivots'); continue
    dt = np.median(np.diff(te)); ps = p.sum() * dt
    stall = [100 * np.mean((W[k][1][p] >= 18) & (W[k][0][p] < 30)) for k in O]
    cap = [100 * np.mean(W[k][1][p] >= 24) for k in O]
    vb = ib = float('nan')
    if 'battery_status' in d:
        vb = np.median(f('battery_status', 'voltage_v')[p]); ib = np.median(f('battery_status', 'current_a')[p])
    sa = np.median(np.abs(stv[p])); ya = np.median(yaw[p])
    print(f'{fn.split("/")[-1]:12s} {ps:6.1f} {sa:7.2f} {ya:8.1f} {ya/sa:9.1f} | ' + ' '.join(f'{x:5.0f}' for x in stall) +
          '  | ' + ' '.join(f'{x:5.0f}' for x in cap) + f'  | {vb:5.2f} {ib:6.1f}')
