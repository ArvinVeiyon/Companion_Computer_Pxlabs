#!/usr/bin/env python3
"""Battery sag / source resistance from one ULog (Claude Desktop MSG_02). READ-ONLY."""
import sys, numpy as np
from pyulog import ULog
u = ULog(sys.argv[1], ['battery_status', 'esc_status'])
t0 = u.start_timestamp; d = {x.name: x for x in u.data_list}
b = d['battery_status'].data; tb = (b['timestamp'] - t0) / 1e6
print('battery_status fields:', [k for k in b if k in ('voltage_v', 'voltage_filtered_v', 'current_a', 'current_filtered_a', 'connected', 'warning', 'remaining', 'discharged_mah', 'source', 'cell_count', 'id')])
print(f'battery_status rate {len(tb)/(tb[-1]-tb[0]):.1f} Hz, connected {np.unique(b["connected"])}, id {np.unique(b["id"])}, warning {np.unique(b["warning"])}')
V, I = b['voltage_v'], b['current_a']
e = d['esc_status'].data; te = (e['timestamp'] - t0) / 1e6
NAME = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}
esc = {NAME[int(np.median(e[f'esc[{j}].esc_address']))]: j for j in range(4)}
Ie = sum(np.abs(np.interp(tb, te, e[f'esc[{j}].esc_current'])) for j in esc.values())
ok = np.isfinite(V) & np.isfinite(I) & (V > 5)
print(f'\nQ1 PM current: min {I[ok].min():.1f} max {I[ok].max():.1f} A; median at rest (sum|I_motor|<1 A): {np.median(I[ok & (Ie < 1)]):.2f} A')
for lo, hi in ((0, 2), (2, 10), (10, 30), (30, 60), (60, 120)):
    m = ok & (Ie >= lo) & (Ie < hi)
    if m.sum() > 20: print(f'   sum|I_motor| {lo:3}-{hi:3} A: PM current median {np.median(I[m]):5.1f} A  (n={m.sum()})')
def fit(v, i, t, m):
    A = np.c_[np.ones(m.sum()), -i[m], t[m]]; c, *_ = np.linalg.lstsq(A, v[m], rcond=None)
    res = v[m] - A @ c; return c, np.std(res)
c, sd = fit(V, I, tb, ok)
print(f'\nQ2a power-module side: V = {c[0]:.2f} - {c[1]*1000:.1f} mOhm*I + {c[2]*60*1000:.1f} mV/min*t   (resid sd {sd*1000:.0f} mV)')
for n, j in esc.items():
    Ve = np.interp(tb, te, e[f'esc[{j}].esc_voltage'])
    m = ok & np.isfinite(Ve) & (Ve > 5)
    c2, sd2 = fit(Ve, I, tb, m)
    print(f'Q2b {n} esc_voltage vs PM current: V0 {c2[0]:.2f} V, R {c2[1]*1000:5.1f} mOhm (=> {1000*(c2[1]-c[1]):+5.1f} mOhm beyond the PM)  resid sd {sd2*1000:.0f} mV')
k = np.nanargmax(np.where(ok, I, np.nan)); k2 = np.nanargmin(np.where(ok, V, np.nan))
above = ok & (I > 40); dt = np.median(np.diff(tb))
print(f'\nQ3 peak PM current {I[k]:.1f} A at t={tb[k]:.1f}s (V {V[k]:.2f}); min V {V[k2]:.2f} at t={tb[k2]:.1f}s (I {I[k2]:.1f} A); >40 A for {above.sum()*dt:.1f} s total')
segs = []; s = None
for i in range(len(tb)):
    if above[i] and s is None: s = i
    if not above[i] and s is not None: segs.append(tb[i] - tb[s]); s = None
if segs: print(f'   >40 A episodes: {len(segs)}, longest {max(segs):.1f} s')
print(f'   start V (first 5 s at <2 A): {np.median(V[ok & (tb < tb[0]+30) & (I < 2)]):.2f}; end V (last 30 s at <2 A): {np.median(V[ok & (tb > tb[-1]-30) & (I < 2)]) if (ok & (tb > tb[-1]-30) & (I < 2)).any() else float("nan"):.2f}')
print(f'\nQ4 min V {V[ok].min():.2f} (any < 18 V: {(V[ok] < 18).any()}); rows with V<=5: {(~ok).sum()}')
fl = e['esc_online_flags']; print(f'   esc_online_flags values: {np.unique(fl)}')
for n, j in esc.items():
    ve = e[f'esc[{j}].esc_voltage']; print(f'   {n}: esc_voltage min {np.nanmin(ve):.2f}, errorcount max {np.nanmax(e[f"esc[{j}].esc_errorcount"]):.0f}, failures {np.unique(e[f"esc[{j}].failures"])}')
top = np.sort(I[ok])[-50:]; print(f'   top-50 PM currents span {top.min():.1f}..{top.max():.1f} A (flat-top would show many equal values: {len(np.unique(np.round(top,1)))} distinct)')
