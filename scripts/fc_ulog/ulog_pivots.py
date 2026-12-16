import sys, numpy as np
from pyulog import ULog
"""Per turn-in-place episode: direction, duration, per-wheel peak/median current, which wheels stalled."""
for fn in sys.argv[1:]:
    try:
        u = ULog(fn, ['esc_status', 'rover_throttle_setpoint', 'rover_steering_setpoint'])
    except Exception as ex:
        print(fn, 'parse error', ex); continue
    d = {x.name: x for x in u.data_list}; t0 = u.start_timestamp
    if 'esc_status' not in d or 'rover_steering_setpoint' not in d:
        print(f'## {fn}: missing', [k for k in ('esc_status', 'rover_steering_setpoint') if k not in d]); continue
    e = d['esc_status'].data; te = (e['timestamp'] - t0) / 1e6
    st = d['rover_steering_setpoint'].data; sk = [k for k in st if k != 'timestamp'][0]
    stv = np.interp(te, (st['timestamp'] - t0) / 1e6, st[sk])
    rt = d.get('rover_throttle_setpoint')
    thv = np.interp(te, (rt.data['timestamp'] - t0) / 1e6, rt.data['throttle_body_x']) if rt else np.zeros_like(te)
    name = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}
    W = {}
    for j in range(4):
        a = int(np.median(e[f'esc[{j}].esc_address']))
        if a in name: W[name[a]] = (np.abs(e[f'esc[{j}].esc_rpm']), np.abs(e[f'esc[{j}].esc_current']))
    if len(W) < 4: print(f'## {fn}: esc addresses {sorted(W)}'); continue
    piv = (np.abs(stv) > 0.2) & (np.abs(thv) < 0.05)
    eps = []; s = None
    for i in range(len(te)):
        if piv[i] and s is None: s = i
        if (not piv[i] or i == len(te) - 1) and s is not None:
            if te[i] - te[s] >= 0.8: eps.append((s, i))
            s = None
    o = ('FR', 'FL', 'RR', 'RL')
    print(f'## {fn}: {len(eps)} turn-in-place episodes (|steer|>0.2, throttle~0, >=0.8 s); steering field {sk}')
    if not eps: continue
    print('   t     dur  dir    steer | median A FR/FL/RR/RL     | peak A FR/FL/RR/RL       | stalled (>=18 A & <30 rpm >0.3 s)')
    for s, i in eps:
        sl = slice(s, i); dr = 'LEFT ' if np.median(stv[sl]) > 0 else 'RIGHT'
        med = [np.median(W[k][1][sl]) for k in o]; pk = [W[k][1][sl].max() for k in o]
        dt = np.median(np.diff(te[sl])) if i - s > 2 else 0.01
        stl = [k for k in o if np.sum((W[k][1][sl] >= 18) & (W[k][0][sl] < 30)) * dt >= 0.3]
        print(f'{te[s]:6.1f} {te[i]-te[s]:4.1f}  {dr} {np.median(stv[sl]):+.2f} | ' + ' '.join(f'{x:5.1f}' for x in med) +
              '  | ' + ' '.join(f'{x:5.1f}' for x in pk) + f'  | {",".join(stl) or "-"}')
