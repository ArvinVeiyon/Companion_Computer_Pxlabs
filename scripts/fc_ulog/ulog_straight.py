import sys, numpy as np
from pyulog import ULog
u = ULog(sys.argv[1], ['esc_status', 'rover_throttle_setpoint', 'rover_steering_setpoint', 'sensor_gps', 'battery_status']); t0 = u.start_timestamp
d = {x.name: x for x in u.data_list}
st = d['rover_steering_setpoint'].data
sk = [k for k in st if k != 'timestamp'][0]; print('steering field:', sk)
g = d['sensor_gps'].data; tg = (g['timestamp'] - t0) / 1e6
e = d['esc_status'].data; te = (e['timestamp'] - t0) / 1e6
rt = d['rover_throttle_setpoint'].data; tr = (rt['timestamp'] - t0) / 1e6
ts_ = (st['timestamp'] - t0) / 1e6
b = d['battery_status'].data; tb = (b['timestamp'] - t0) / 1e6
thr = np.interp(tg, tr, rt['throttle_body_x']); steer = np.interp(tg, ts_, np.abs(st[sk]))
ok = (np.abs(thr) > 0.15) & (steer < 0.05) & (g['vel_m_s'] > 0.3)
segs = []; s = None
for i in range(len(tg)):
    if ok[i] and s is None: s = i
    if (not ok[i] or i == len(tg) - 1) and s is not None:
        if tg[i] - tg[s] >= 3: segs.append((s, i))
        s = None
name = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}
addr = {j: int(np.median(e[f'esc[{j}].esc_address'])) for j in range(4)}
print(f'{len(segs)} straight segments >=3 s')
print(' t_start  dur  thr   GPS m/s  hdg_change |  rpm FR/FL/RR/RL        |  amps FR/FL/RR/RL       | m/s per 1000 rpm  | batt V')
for s, i in segs:
    a, z = tg[s], tg[i]; w = (te >= a) & (te <= z)
    rpm = {name[addr[j]]: np.mean(np.abs(e[f'esc[{j}].esc_rpm'][w])) for j in range(4)}
    amp = {name[addr[j]]: np.mean(e[f'esc[{j}].esc_current'][w]) for j in range(4)}
    v = np.mean(g['vel_m_s'][s:i]); cog = np.unwrap(g['cog_rad'][s:i]); dh = np.degrees(np.ptp(cog))
    vb = np.mean(b['voltage_v'][(tb >= a) & (tb <= z)])
    o = ('FR', 'FL', 'RR', 'RL')
    print(f'{a:7.1f} {z-a:4.1f} {np.mean(thr[s:i]):+.2f}  {v:5.2f}   {dh:5.1f} deg  | ' + ' '.join(f'{rpm[k]:5.0f}' for k in o) +
          '  | ' + ' '.join(f'{amp[k]:5.1f}' for k in o) + f'  | {1000*v/np.mean(list(rpm.values())):.2f}  | {vb:.2f}')
