import sys, numpy as np
from pyulog import ULog
u = ULog(sys.argv[1], ['esc_status']); t0 = u.start_timestamp
e = [x for x in u.data_list if x.name == 'esc_status'][0].data; te = (e['timestamp'] - t0) / 1e6
W = {}
for j in range(4):
    a = int(np.median(e[f'esc[{j}].esc_address']))
    W[a] = dict(r=np.abs(e[f'esc[{j}].esc_rpm']), c=e[f'esc[{j}].esc_current'], err=e[f'esc[{j}].esc_errorcount'] if f'esc[{j}].esc_errorcount' in e else None)
name = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}
print('online_flags values:', np.unique(e['esc_online_flags'])[:8])
for a, p in ((10, 12), (12, 10), (11, 13), (13, 11)):
    me, pa = W[a], W[p]
    idle = (me['r'] < 20) & (pa['r'] > 150)
    ep = []; s = None
    for i in range(len(te)):
        if idle[i] and s is None: s = i
        if not idle[i] and s is not None:
            if te[i] - te[s] >= 0.3: ep.append((te[s], te[i] - te[s], np.median(me['c'][s:i]), np.median(pa['r'][s:i]), np.median(pa['c'][s:i])))
            s = None
    tot = sum(x[1] for x in ep)
    print(f'{name[a]} (addr {a}) idle while partner {name[p]} turns: {len(ep)} episodes, total {tot:.1f}s')
    for ts, du, mc, pr, pc in ep[:8]:
        print(f'    t={ts:6.1f}s {du:4.1f}s  own current {mc:5.1f} A | partner rpm {pr:4.0f} current {pc:5.1f} A')
