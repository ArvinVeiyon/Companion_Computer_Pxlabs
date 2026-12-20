#!/usr/bin/env python3
"""Find which /scan_lidar angle is the rover's front: record a baseline, then report every angle where
something NEW appears (>= 0.25 m nearer than baseline). The operator places an object in front of the
rover; the angle that changes = rover front.  READ-ONLY.
usage: python3 lidar_find_front.py [watch_seconds]"""
import sys, time, numpy as np, rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

watch = float(sys.argv[1]) if len(sys.argv) > 1 else 90
rclpy.init(); n = rclpy.create_node('lidar_find_front'); buf = []
n.create_subscription(LaserScan, '/scan_lidar', buf.append, qos_profile_sensor_data)

def profile(msgs):
    bins = [[] for _ in range(360)]
    for m in msgs:
        r = np.array(m.ranges); a = np.degrees(m.angle_min + np.arange(len(r)) * m.angle_increment) % 360
        ok = np.isfinite(r) & (r > 0.05) & (r < m.range_max)
        for ang, rr in zip(a[ok], r[ok]): bins[int(ang) % 360].append(rr)
    return np.array([np.median(b) if b else np.nan for b in bins])

def spin(sec):
    t = time.time()
    while time.time() - t < sec: rclpy.spin_once(n, timeout_sec=0.05)

spin(4); base = profile(buf); buf.clear()
print(f'baseline taken ({np.isfinite(base).sum()} degrees) -- PLACE THE OBJECT IN FRONT OF THE ROVER NOW', flush=True)
t0 = time.time(); last = None
while time.time() - t0 < watch:
    spin(1.0); now = profile(buf[-8:]); buf.clear()
    new = np.where(np.isfinite(now) & (np.nan_to_num(base, nan=99) - now >= 0.25))[0]
    if len(new):
        # group into contiguous runs (wrap-aware), report the biggest
        runs, cur = [], [new[0]]
        for i in new[1:]:
            if i - cur[-1] <= 2: cur.append(i)
            else: runs.append(cur); cur = [i]
        runs.append(cur)
        if len(runs) > 1 and runs[0][0] <= 1 and runs[-1][-1] >= 358: runs[0] = runs.pop() + runs[0]
        g = max(runs, key=len); centre = np.degrees(np.angle(np.mean(np.exp(1j * np.radians(g))))) % 360
        txt = f'NEW object at lidar {centre:5.1f} deg, {np.median(now[g]):.2f} m (baseline there {np.nanmedian(base[g]):.2f} m), {len(g)} deg wide'
        if txt != last: print(f'{time.time()-t0:5.1f}s  {txt}', flush=True); last = txt
print('done')
