#!/usr/bin/env python3
import sys, numpy as np
from pyulog import ULog
for fn in sys.argv[1:]:
    u = ULog(fn); t0 = u.start_timestamp
    dur = (u.last_timestamp - t0) / 1e6
    print(f'\n######## {fn}  duration {dur:.0f}s  sw={u.msg_info_dict.get("ver_sw","?")[:10]}')
    d = {}
    for x in u.data_list: d.setdefault(x.name, x)
    print('topics:', ' '.join(sorted(n for n in d if any(k in n for k in ('gps','esc','battery','manual','status','local_position','rover','actuator','estimator_status_flags')))))
    def T(x): return (x.data['timestamp'] - t0) / 1e6
    vs = d.get('vehicle_status')
    if vs:
        last = None
        for i in range(len(vs.data['timestamp'])):
            k = (vs.data['arming_state'][i], vs.data['nav_state'][i])
            if k != last: print(f'  t={T(vs)[i]:7.1f}s arming={k[0]} nav_state={k[1]}'); last = k
    g = d.get('sensor_gps') or d.get('vehicle_gps_position')
    if g:
        ft, sv, eph = g.data['fix_type'], g.data['satellites_used'], g.data['eph']
        print(f'  GPS: fix_type max {ft.max()} (>=3 for {100*np.mean(ft>=3):.0f}% of time); sats min/med/max {sv.min()}/{int(np.median(sv))}/{sv.max()}; eph min/med {eph.min():.1f}/{np.median(eph):.1f} m')
    ef = d.get('estimator_status_flags')
    if ef and 'cs_gps' in ef.data: print(f'  EKF using GPS (cs_gps) {100*np.mean(ef.data["cs_gps"]):.0f}% of time')
    lp = d.get('vehicle_local_position')
    if lp: print(f'  local_position xy_valid {100*np.mean(lp.data["xy_valid"]):.0f}%  eph med {np.median(lp.data["eph"]):.1f} m; xy travel span {np.ptp(lp.data["x"]):.1f} x {np.ptp(lp.data["y"]):.1f} m')
    b = d.get('battery_status')
    if b: print(f'  battery V {b.data["voltage_v"].min():.2f}..{b.data["voltage_v"].max():.2f}  I max {b.data["current_a"].max():.1f} A')
    e = d.get('esc_status')
    if e:
        n = e.data['esc_count'][0]
        for j in range(int(n)):
            a = e.data[f'esc[{j}].esc_address']; r = e.data[f'esc[{j}].esc_rpm']; c = e.data[f'esc[{j}].esc_current']
            print(f'  esc addr {int(np.median(a))}: |rpm| max {np.abs(r).max():.0f}  current max {c.max():.1f} A min {c.min():.1f} A')
    else: print('  NO esc_status in log')
    for m in u.logged_messages:
        if m.log_level <= 4: print(f'  MSG t={(m.timestamp-t0)/1e6:7.1f}s L{m.log_level}: {m.message[:110]}')
