#!/usr/bin/env python3
"""Download FC logs over USB MAVLink. usage: ulog_get.py OUTDIR ID[:SIZE] ..."""
import sys, time, os
from pymavlink import mavutil
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
m = mavutil.mavlink_connection('/dev/ttyACM0', baud=115200, source_system=254)
m.wait_heartbeat(timeout=10)
m.mav.log_request_list_send(m.target_system, m.target_component, 0, 0xffff)
sizes = {}
t = time.time() + 15
while time.time() < t:
    e = m.recv_match(type='LOG_ENTRY', blocking=True, timeout=2)
    if e is None: break
    sizes[e.id] = e.size
    if len(sizes) >= e.num_logs: break
for lid in map(int, sys.argv[2:]):
    size = sizes[lid]; buf = bytearray(size); got = set(); nchunk = (size + 89) // 90
    t0 = time.time(); last = 0
    m.mav.log_request_data_send(m.target_system, m.target_component, lid, 0, 0xffffffff)
    while len(got) < nchunk:
        d = m.recv_match(type='LOG_DATA', blocking=True, timeout=1)
        if d is None or d.id != lid:
            miss = sorted(set(range(nchunk)) - got)
            if not miss: break
            a = miss[0]; b = a
            while b + 1 < nchunk and (b + 1) not in got and b - a < 2000: b += 1
            m.mav.log_request_data_send(m.target_system, m.target_component, lid, a * 90, (b - a + 1) * 90)
            continue
        k = d.ofs // 90
        if k in got or d.count == 0: continue
        buf[d.ofs:d.ofs + d.count] = bytes(d.data[:d.count]); got.add(k)
        if time.time() - last > 15:
            last = time.time(); el = last - t0
            print(f'log {lid}: {len(got)*90/1e6:.1f}/{size/1e6:.1f} MB, {len(got)*90/1e3/max(el,1):.0f} kB/s', flush=True)
    m.mav.log_request_end_send(m.target_system, m.target_component)
    open(f'{out}/log_{lid}.ulg', 'wb').write(buf)
    print(f'log {lid}: DONE {size} bytes in {time.time()-t0:.0f}s', flush=True)
