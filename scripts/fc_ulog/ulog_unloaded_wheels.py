#!/usr/bin/env python3
"""Find UNLOADED wheels during pivots (lifted / no ground contact signature) and the chassis tilt.
usage: ulog_unloaded_wheels.py LOG...   (READ-ONLY)
Unloaded sample = in a pivot (|steer|>0.3, |throttle|<0.05), wheel |rpm|>=300 but |I|<3 A, body |yaw|<15 dps.
Also prints roll/pitch at rest vs during pivots (FC roll/pitch are usable; FC heading is not)."""
import sys, numpy as np
from pyulog import ULog
N = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}; O = ('FR', 'FL', 'RR', 'RL')
print(f'{"log":10s} {"piv s":>5s} | unloaded % of pivot FR/FL/RR/RL | roll deg rest -> pivot med (min..max) | pitch deg rest -> pivot med (min..max)')
for fn in sys.argv[1:]:
    u = ULog(fn, ['esc_status', 'rover_throttle_setpoint', 'rover_steering_setpoint', 'vehicle_angular_velocity', 'vehicle_attitude'])
    d = {x.name: x.data for x in u.data_list}; t0 = u.start_timestamp
    if not all(k in d for k in ('esc_status', 'rover_steering_setpoint', 'vehicle_attitude', 'vehicle_angular_velocity')):
        print(f'{fn:10s} missing topics'); continue
    e = d['esc_status']; te = (e['timestamp'] - t0) / 1e6
    f = lambda m, k: np.interp(te, (d[m]['timestamp'] - t0) / 1e6, d[m][k])
    st = d['rover_steering_setpoint']; sk = [k for k in st if k != 'timestamp'][0]
    stv = f('rover_steering_setpoint', sk)
    thv = f('rover_throttle_setpoint', 'throttle_body_x') if 'rover_throttle_setpoint' in d else np.zeros_like(te)
    yaw = np.degrees(np.abs(f('vehicle_angular_velocity', 'xyz[2]')))
    q = [f('vehicle_attitude', f'q[{i}]') for i in range(4)]
    roll = np.degrees(np.arctan2(2 * (q[0] * q[1] + q[2] * q[3]), 1 - 2 * (q[1] ** 2 + q[2] ** 2)))
    pitch = np.degrees(np.arcsin(np.clip(2 * (q[0] * q[2] - q[3] * q[1]), -1, 1)))
    W = {}
    for j in range(4):
        a = int(np.median(e[f'esc[{j}].esc_address']))
        if a in N: W[N[a]] = (np.abs(e[f'esc[{j}].esc_rpm']), np.abs(e[f'esc[{j}].esc_current']))
    if len(W) < 4: print(f'{fn:10s} esc {sorted(W)}'); continue
    p = (np.abs(stv) > 0.3) & (np.abs(thv) < 0.05)
    allstill = np.all([W[k][0] < 5 for k in O], axis=0) & (np.abs(stv) < 0.05) & (np.abs(thv) < 0.05)
    if p.sum() < 20: print(f'{fn.split("/")[-1]:10s} no pivots'); continue
    dt = np.median(np.diff(te))
    unl = [100 * np.mean((W[k][0][p] >= 300) & (W[k][1][p] < 3) & (yaw[p] < 15)) for k in O]
    rr = np.median(roll[allstill]) if allstill.any() else float('nan'); pr = np.median(pitch[allstill]) if allstill.any() else float('nan')
    print(f'{fn.split("/")[-1]:10s} {p.sum()*dt:5.1f} | ' + ' '.join(f'{x:5.0f}' for x in unl) +
          f'          | {rr:+5.1f} -> {np.median(roll[p]):+5.1f} ({roll[p].min():+5.1f}..{roll[p].max():+5.1f})'
          f'      | {pr:+5.1f} -> {np.median(pitch[p]):+5.1f} ({pitch[p].min():+5.1f}..{pitch[p].max():+5.1f})')
