#!/usr/bin/env python3
"""Front band in detail (READ-ONLY): per 5-degree sector, lidar range + INTENSITY, the point in rover
coordinates (x fwd, y left, from the lidar), and camera /scan for the same sector. Also intensity of the
side walls for comparison (a wall facing the lidar returns strong; floor at a shallow angle returns weak).
usage: python3 lidar_front_detail.py [seconds]"""
import sys, time, math, numpy as np, rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 6
rclpy.init(); n = rclpy.create_node('lidar_front_detail'); L, C = [], []
n.create_subscription(LaserScan, '/scan_lidar', L.append, qos_profile_sensor_data)
n.create_subscription(LaserScan, '/scan', C.append, qos_profile_sensor_data)
t0 = time.time()
while time.time() - t0 < secs: rclpy.spin_once(n, timeout_sec=0.05)
if not L: sys.exit('no /scan_lidar')

R, I, A = [], [], []
for m in L:
    r = np.array(m.ranges); a = (np.degrees(m.angle_min + np.arange(len(r)) * m.angle_increment) + 180) % 360 - 180
    it = np.array(m.intensities) if len(m.intensities) == len(r) else np.full(len(r), np.nan)
    ok = np.isfinite(r) & (r > 0.05); R += list(r[ok]); I += list(it[ok]); A += list(a[ok])
R, I, A = map(np.array, (R, I, A))
def cam(lo, hi):
    v = []
    for m in C[-20:]:
        r = np.array(m.ranges); a = (np.degrees(m.angle_min + np.arange(len(r)) * m.angle_increment) + 180) % 360 - 180
        k = (a >= lo) & (a < hi) & np.isfinite(r) & (r > 0.05); v += list(r[k])
    return np.median(v) if v else float('nan')

print(f'{len(L)} lidar scans; intensity field {"present" if np.isfinite(I).any() else "EMPTY"}')
print(' sector deg | lidar m | intensity | point x fwd, y left (m) | camera m')
for lo in range(-60, 60, 5):
    k = (A >= lo) & (A < lo + 5)
    if not k.any(): print(f' {lo:+4d}..{lo+5:+4d} | none'); continue
    r = np.median(R[k]); a = math.radians(lo + 2.5)
    print(f' {lo:+4d}..{lo+5:+4d} | {r:6.2f}  | {np.nanmedian(I[k]):7.0f}   | {r*math.cos(a):+5.2f}, {r*math.sin(a):+5.2f}          | {cam(lo, lo+5):5.2f}')
print('\nintensity elsewhere (for comparison):')
for name, lo, hi in (('left  80..100', 80, 100), ('right -100..-80', -100, -80), ('back 170..190', 170, 190)):
    k = ((A >= lo) & (A < hi)) if lo < 170 else ((A >= 170) | (A < -170))
    if k.any(): print(f'  {name:16s} range {np.median(R[k]):5.2f} m  intensity {np.nanmedian(I[k]):5.0f}')
