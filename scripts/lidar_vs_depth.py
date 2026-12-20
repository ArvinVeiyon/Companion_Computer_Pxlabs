#!/usr/bin/env python3
"""Verify the lidar TF against the camera (READ-ONLY): lidar points -> base_link via the live TF, compared per
5-degree bearing with the camera depth image sliced at 0.30-0.45 m (same slicing as depth_at_height.py).
usage: python3 lidar_vs_depth.py"""
import time, math, numpy as np, rclpy, tf2_ros
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan, Image, CameraInfo

CAM_X, CAM_Y, CAM_Z = 0.331, 0.0475, 0.332
rclpy.init(); n = rclpy.create_node('lidar_vs_depth'); L, D, K = [], [], []
buf = tf2_ros.Buffer(); tf2_ros.TransformListener(buf, n)
n.create_subscription(LaserScan, '/scan_lidar', L.append, qos_profile_sensor_data)
n.create_subscription(Image, '/camera/depth/image_raw', D.append, qos_profile_sensor_data)
n.create_subscription(CameraInfo, '/camera/depth/camera_info', K.append, qos_profile_sensor_data)
t0 = time.time()
while time.time() - t0 < 6: rclpy.spin_once(n, timeout_sec=0.05)
tr = buf.lookup_transform('base_link', L[-1].header.frame_id, rclpy.time.Time()).transform
q = tr.rotation; yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y ** 2 + q.z ** 2))
tx, ty = tr.translation.x, tr.translation.y
print(f'TF base_link->lidar: x {tx:.3f} y {ty:.3f} z {tr.translation.z:.3f} yaw {math.degrees(yaw):+.1f} deg')
# lidar -> base_link -> bearing/range from the CAMERA position (so both are measured from the same point)
lb = [[] for _ in range(72)]
for m in L[-20:]:
    r = np.array(m.ranges); a = m.angle_min + np.arange(len(r)) * m.angle_increment; ok = np.isfinite(r) & (r > 0.05)
    x = tx + r[ok] * np.cos(a[ok] + yaw) - CAM_X; y = ty + r[ok] * np.sin(a[ok] + yaw) - CAM_Y
    for b, rr in zip(np.degrees(np.arctan2(y, x)), np.hypot(x, y)):
        if -45 <= b < 45: lb[int((b + 180) // 5) % 72].append(rr)
k = K[-1].k; fx, fy, cx, cy = k[0], k[4], k[2], k[5]
img = np.median(np.stack([np.frombuffer(bytes(x.data), np.uint16).reshape(x.height, x.width) for x in D[-10:]]), 0) / 1000.0
v, u = np.mgrid[0:img.shape[0], 0:img.shape[1]]; Z = img; X = (u - cx) * Z / fx; Y = (v - cy) * Z / fy
h = CAM_Z - Y; rng = np.hypot(X, Z); bear = np.degrees(np.arctan2(-X, Z)); ok = (Z > 0.1) & (h >= 0.30) & (h <= 0.45)
print(' bearing deg | lidar m | camera depth m | diff')
diffs = []
for lo in range(-45, 45, 5):
    lv = lb[int((lo + 180) // 5) % 72]; s = ok & (bear >= lo) & (bear < lo + 5)
    lm = np.median(lv) if lv else float('nan'); cm = np.median(rng[s]) if s.sum() > 20 else float('nan')
    if np.isfinite(lm) and np.isfinite(cm): diffs.append(abs(lm - cm))
    print(f' {lo:+4d}..{lo+5:+4d}  | {lm:6.2f}  | {cm:6.2f}         | {lm-cm:+5.2f}')
print(f'median |lidar - camera| = {np.median(diffs):.2f} m over {len(diffs)} sectors')
