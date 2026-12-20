#!/usr/bin/env python3
"""Per log: wall-clock start, ESC temperature start->max per wheel, GPS median position (to tell ground apart).
usage: ulog_temp_place.py LOG...   (READ-ONLY)"""
import sys, datetime, numpy as np
from pyulog import ULog
NAME = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}; O = ('FR', 'FL', 'RR', 'RL')
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
for fn in sys.argv[1:]:
    u = ULog(fn, ['esc_status', 'vehicle_gps_position', 'sensor_gps'])
    d = {x.name: x.data for x in u.data_list}
    g = d.get('vehicle_gps_position') or d.get('sensor_gps'); pos = start = '-'
    if g is not None:
        ok = g['fix_type'] >= 3
        if ok.any():
            lat = g['latitude_deg'][ok] if 'latitude_deg' in g else g['lat'][ok] / 1e7
            lon = g['longitude_deg'][ok] if 'longitude_deg' in g else g['lon'][ok] / 1e7
            pos = f'{np.median(lat):.6f},{np.median(lon):.6f}'
            tu = g['time_utc_usec'][ok]; tu = tu[tu > 0]
            if len(tu): start = datetime.datetime.fromtimestamp(tu[0] / 1e6, IST).strftime('%H:%M:%S')
    e = d.get('esc_status'); temps = ''
    if e is not None:
        T = {}
        for j in range(4):
            a = int(np.median(e[f'esc[{j}].esc_address']))
            if a in NAME: T[NAME[a]] = e[f'esc[{j}].esc_temperature']
        temps = ' '.join(f'{k} {T[k][0]:.0f}->{T[k].max():.0f}' for k in O if k in T)
    print(f'{fn.split("/")[-1]:12s} {start:8s} {pos:22s} {temps}')
