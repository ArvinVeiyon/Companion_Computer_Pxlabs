#!/usr/bin/env python3
"""List FC logs over USB MAVLink (read-only). usage: ulog_list.py [port]"""
import sys, time, datetime
from pymavlink import mavutil
port = sys.argv[1] if len(sys.argv) > 1 else '/dev/ttyACM0'
m = mavutil.mavlink_connection(port, baud=115200, source_system=254)
if not m.wait_heartbeat(timeout=10):
    sys.exit('no heartbeat')
print(f'heartbeat sys={m.target_system} comp={m.target_component}')
m.mav.log_request_list_send(m.target_system, m.target_component, 0, 0xffff)
entries, n, t_end = {}, None, time.time() + 15
while time.time() < t_end:
    msg = m.recv_match(type='LOG_ENTRY', blocking=True, timeout=2)
    if msg is None:
        if n is not None and len(entries) >= n: break
        continue
    n = msg.num_logs; entries[msg.id] = msg
    if len(entries) >= n: break
print(f'{len(entries)}/{n} logs')
for i in sorted(entries):
    e = entries[i]
    ts = datetime.datetime.fromtimestamp(e.time_utc, datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime('%F %T IST') if e.time_utc else 'no-time'
    print(f'{i:4d}  {ts}  {e.size/1e6:8.2f} MB')
