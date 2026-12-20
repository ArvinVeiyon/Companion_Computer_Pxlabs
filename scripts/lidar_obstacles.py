#!/usr/bin/env python3
"""Snapshot of what the D500 sees: nearest range per 30-degree sector + distinct objects (clusters),
plus an ESTIMATE of the lidar's yaw on the rover by matching against the camera's /scan (base_link frame).
Run on ROZ-NAV2 while the D500 driver publishes /scan_lidar.  READ-ONLY.
usage: python3 lidar_obstacles.py [seconds]"""
import sys, time, math, numpy as np, rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 6
rclpy.init(); n = rclpy.create_node('lidar_obstacles'); L, C = [], []
n.create_subscription(LaserScan, '/scan_lidar', L.append, qos_profile_sensor_data)
n.create_subscription(LaserScan, '/scan', C.append, qos_profile_sensor_data)
t0 = time.time()
while time.time() - t0 < secs: rclpy.spin_once(n, timeout_sec=0.05)
if not L: sys.exit('no /scan_lidar')

# median range per 1-degree bin over all scans, lidar's own angles (0..359)
bins = [[] for _ in range(360)]
for m in L:
    r = np.array(m.ranges); a = m.angle_min + np.arange(len(r)) * m.angle_increment
    ok = np.isfinite(r) & (r > 0.05) & (r < m.range_max)
    for ang, rr in zip(np.degrees(a[ok]) % 360, r[ok]): bins[int(ang) % 360].append(rr)
prof = np.array([np.median(b) if b else np.nan for b in bins])
print(f'{len(L)} lidar scans, {len(C)} camera /scan msgs in {secs:.0f} s')

print('\nnearest return per 30-deg sector (LIDAR\'s own angle, counter-clockwise):')
for s in range(0, 360, 30):
    seg = prof[s:s + 30]; ok = np.isfinite(seg)
    print(f'  {s:3d}-{s+30:3d} deg: ' + (f'{np.nanmin(seg):5.2f} m at {s + int(np.nanargmin(seg)):3d} deg  ({100*ok.mean():3.0f}% returns)' if ok.any() else 'no returns'))

# clusters: consecutive bins whose range differs < 0.15 m; keep nearer-than-surroundings ones
print('\nobjects (clusters nearer than their neighbours by >0.3 m, within 3 m):')
idx = [i for i in range(360) if np.isfinite(prof[i])]
groups, cur = [], [idx[0]] if idx else []
for i in idx[1:]:
    if i - cur[-1] <= 2 and abs(prof[i] - prof[cur[-1]]) < 0.15: cur.append(i)
    else: groups.append(cur); cur = [i]
if cur: groups.append(cur)
found = 0
for g in groups:
    d = np.median(prof[g])
    if d > 3: continue
    lo, hi = (g[0] - 4) % 360, (g[-1] + 4) % 360
    nb = [prof[lo], prof[hi]]; nb = [x for x in nb if np.isfinite(x)]
    if nb and min(nb) - d < 0.3: continue
    width = d * math.radians(g[-1] - g[0] + 1)
    print(f'  at {np.mean(g):5.0f} deg, {d:4.2f} m, ~{width:4.2f} m wide'); found += 1
if not found: print('  none (only walls / open space)')

# yaw estimate vs camera /scan (camera sees ~ +/-43 deg about base_link forward)
if C:
    cb = [[] for _ in range(360)]
    for m in C:
        r = np.array(m.ranges); a = m.angle_min + np.arange(len(r)) * m.angle_increment
        ok = np.isfinite(r) & (r > 0.05) & (r < m.range_max)
        for ang, rr in zip(np.degrees(a[ok]) % 360, r[ok]): cb[int(ang) % 360].append(rr)
    cam = np.array([np.median(b) if b else np.nan for b in cb])
    best = []
    for off in range(360):                       # lidar_angle = base_angle + off
        sh = np.roll(prof, -off); m = np.isfinite(sh) & np.isfinite(cam)
        if m.sum() >= 20: best.append((np.median(np.abs(sh[m] - cam[m])), off, m.sum()))
    best.sort()
    if best:
        print(f'\nyaw ESTIMATE (match vs camera /scan, {best[0][2]} common degrees): rover FRONT = lidar {best[0][1]} deg '
              f'(median mismatch {best[0][0]:.2f} m; next best {best[1][1]} deg @ {best[1][0]:.2f} m, {best[2][1]} deg @ {best[2][0]:.2f} m)')
        cf = cam[np.r_[350:360, 0:10]]; print(f'camera says straight ahead: {np.nanmedian(cf):.2f} m')
else:
    print('\nno camera /scan -> cannot estimate which lidar angle is the rover front')
