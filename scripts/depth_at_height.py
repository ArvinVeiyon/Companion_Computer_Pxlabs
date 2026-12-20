#!/usr/bin/env python3
"""Camera DEPTH IMAGE, sliced at a chosen height band (READ-ONLY): per 5-degree bearing, the nearest and the
median horizontal range of depth pixels whose 3-D point lies between ZLO and ZHI metres above the floor.
Level-camera approximation (Gemini tilt ~1.7 deg measured 12-20). Camera lens height CAM_Z = 0.332.
usage: python3 depth_at_height.py [zlo] [zhi]"""
import sys, time, math, numpy as np, rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image, CameraInfo

zlo = float(sys.argv[1]) if len(sys.argv) > 1 else 0.30; zhi = float(sys.argv[2]) if len(sys.argv) > 2 else 0.45
CAM_Z = 0.332
rclpy.init(); n = rclpy.create_node('depth_at_height'); D, K = [], []
n.create_subscription(Image, '/camera/depth/image_raw', D.append, qos_profile_sensor_data)
n.create_subscription(CameraInfo, '/camera/depth/camera_info', K.append, qos_profile_sensor_data)
t0 = time.time()
while time.time() - t0 < 5 and (len(D) < 10 or not K): rclpy.spin_once(n, timeout_sec=0.05)
if not D or not K: sys.exit(f'depth frames {len(D)}, camera_info {len(K)}')
k = K[-1].k; fx, fy, cx, cy = k[0], k[4], k[2], k[5]
m = D[-1]; dt = np.uint16 if m.encoding in ('16UC1', 'mono16') else np.float32
img = np.median(np.stack([np.frombuffer(bytes(x.data), dt).reshape(x.height, x.width) for x in D[-10:]]), 0).astype(np.float32)
if dt == np.uint16: img /= 1000.0
v, u = np.mgrid[0:img.shape[0], 0:img.shape[1]]
Z = img; X = (u - cx) * Z / fx; Y = (v - cy) * Z / fy          # optical: x right, y down, z forward
h = CAM_Z - Y; rng = np.hypot(X, Z); bear = np.degrees(np.arctan2(-X, Z))
ok = (Z > 0.1) & (h >= zlo) & (h <= zhi)
print(f'depth {img.shape[1]}x{img.shape[0]} ({m.encoding}), height band {zlo:.2f}-{zhi:.2f} m, {ok.sum()} pixels')
print(' bearing deg | nearest m | median m | pixels')
for lo in range(-45, 45, 5):
    s = ok & (bear >= lo) & (bear < lo + 5)
    print(f' {lo:+4d}..{lo+5:+4d}  | ' + (f'{np.percentile(rng[s], 2):6.2f}    | {np.median(rng[s]):6.2f}   | {s.sum()}' if s.sum() > 20 else '  none'))
