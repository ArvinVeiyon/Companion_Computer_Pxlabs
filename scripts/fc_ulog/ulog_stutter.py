#!/usr/bin/env python3
"""Find wheel STUTTER: speed repeatedly collapsing/recovering while PX4's command to that side is steady.
usage: ulog_stutter.py LOG... [--trace]   (READ-ONLY)
Windows of 1.0 s (step 0.5 s), per wheel, where that side's command is steady (std < 0.03) and |cmd| > 0.05:
  dips  = times |rpm| falls below 40 % of the window median and comes back (median >= 60 rpm)
  stutter window = dips >= 2
Context: PIVOT = sides commanded opposite; STRAIGHT = same sign. Side map: control[0] = RIGHT (FR, RR),
control[1] = LEFT (FL, RL).  --trace prints the worst STRAIGHT stutter window at full rate."""
import sys, numpy as np
from pyulog import ULog
N = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}; O = ('FR', 'FL', 'RR', 'RL'); SIDE = {'FR': 0, 'RR': 0, 'FL': 1, 'RL': 1}
args = [a for a in sys.argv[1:] if not a.startswith('--')]; trace = '--trace' in sys.argv
print(f'{"log":10s} | stutter s in PIVOT  FR/FL/RR/RL | stutter s STRAIGHT FR/FL/RR/RL | worst window')
for fn in args:
    u = ULog(fn, ['esc_status', 'actuator_motors'])
    d = {x.name: x.data for x in u.data_list}; t0 = u.start_timestamp
    if 'esc_status' not in d or 'actuator_motors' not in d:
        print(f'{fn:10s} missing'); continue
    e = d['esc_status']; am = d['actuator_motors']; ta = (am['timestamp'] - t0) / 1e6
    W = {}
    for j in range(4):
        a = int(np.median(e[f'esc[{j}].esc_address'])); ts = e[f'esc[{j}].timestamp']
        k = np.r_[True, np.diff(ts) > 0]
        if a in N: W[N[a]] = ((ts[k] - t0) / 1e6, e[f'esc[{j}].esc_rpm'][k], e[f'esc[{j}].esc_current'][k])
    if len(W) < 4: print(f'{fn.split("/")[-1]:10s} esc {sorted(W)}'); continue
    c0 = am['control[0]']; c1 = am['control[1]']
    res = {('P', w): 0.0 for w in O}; res.update({('S', w): 0.0 for w in O}); worst = (0, None)
    T = W['FR'][0]
    for s in np.arange(T[0], T[-1] - 1, 0.5):
        m = (ta >= s) & (ta < s + 1)
        if m.sum() < 5: continue
        a0, a1 = c0[m], c1[m]
        ctx = 'P' if np.median(a0) * np.median(a1) < 0 else 'S'
        for w in O:
            cs = (a0, a1)[SIDE[w]]
            if np.std(cs) > 0.03 or abs(np.median(cs)) < 0.05: continue
            t, r, i = W[w]; mm = (t >= s) & (t < s + 1); rr = np.abs(r[mm])
            if len(rr) < 20: continue
            med = np.median(rr)
            if med < 60: continue
            low = rr < 0.4 * med
            dips = int(np.sum(np.diff(low.astype(int)) == 1))
            if dips >= 2:
                res[(ctx, w)] += 0.5
                if ctx == 'S' and dips > worst[0]:
                    worst = (dips, (s, w, med, np.ptp(i[mm]), np.median(cs)))
    wtxt = (f'STRAIGHT {worst[1][1]} @{worst[1][0]:.1f}s: {worst[0]} dips/s, med {worst[1][2]:.0f} rpm, '
            f'I swing {worst[1][3]:.1f} A, cmd {worst[1][4]:+.2f}') if worst[1] else '-'
    print(f'{fn.split("/")[-1]:10s} | ' + ' '.join(f'{res[("P", w)]:5.1f}' for w in O) + '       | ' +
          ' '.join(f'{res[("S", w)]:5.1f}' for w in O) + f'      | {wtxt}')
    if trace and worst[1]:
        s, w = worst[1][0], worst[1][1]; t, r, i = W[w]; mm = (t >= s - 0.2) & (t < s + 1.2)
        side = (c0, c1)[SIDE[w]]
        print(f'   full-rate trace {w}: t, cmd, rpm, A   (same-side partner shown for comparison)')
        pw = [x for x in O if SIDE[x] == SIDE[w] and x != w][0]; tp, rp, ip = W[pw]
        for k in np.where(mm)[0]:
            kp = min(np.searchsorted(tp, t[k]), len(tp) - 1); kc = min(np.searchsorted(ta, t[k]), len(ta) - 1)
            print(f'   {t[k]:7.2f} {side[kc]:+.2f} | {w} {r[k]:6.0f} {i[k]:5.1f} | {pw} {rp[kp]:6.0f} {ip[kp]:5.1f}')
