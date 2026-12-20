#!/usr/bin/env python3
"""What is in front of the rover, by three sensors at once (READ-ONLY):
  - /scan_lidar  front sector, scan by scan (does the near return PERSIST or come and go?)
  - /scan        camera depth->scan, same sector
  - colour frame saved as JPEG, with a vertical line per 10 deg of bearing for matching
usage: python3 front_three_sensors.py OUT.jpg [seconds]"""
import sys, time, math, numpy as np, rclpy, cv2
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan, CompressedImage

out = sys.argv[1]; secs = float(sys.argv[2]) if len(sys.argv) > 2 else 8
rclpy.init(); n = rclpy.create_node('front_three_sensors'); L, C, IMG = [], [], []
n.create_subscription(LaserScan, '/scan_lidar', L.append, qos_profile_sensor_data)
n.create_subscription(LaserScan, '/scan', C.append, qos_profile_sensor_data)
n.create_subscription(CompressedImage, '/camera/color/image_raw/compressed', IMG.append, qos_profile_sensor_data)
t0 = time.time()
while time.time() - t0 < secs: rclpy.spin_once(n, timeout_sec=0.05)

def sector(m, lo, hi):
    r = np.array(m.ranges); a = np.degrees(m.angle_min + np.arange(len(r)) * m.angle_increment)
    a = (a + 180) % 360 - 180; k = (a >= lo) & (a < hi) & np.isfinite(r) & (r > 0.05)
    return np.median(r[k]) if k.any() else float('nan')

print(f'{len(L)} lidar scans, {len(C)} camera scans, {len(IMG)} colour frames')
print('bearing (deg, +left) | lidar median (min..max over scans) | lidar % scans < 2 m | camera median')
for lo in range(-40, 40, 10):
    lv = np.array([sector(m, lo, lo + 10) for m in L]); cv = np.array([sector(m, lo, lo + 10) for m in C])
    lf = lv[np.isfinite(lv)]; cf = cv[np.isfinite(cv)]
    ltxt = f'{np.median(lf):5.2f} ({lf.min():4.2f}..{lf.max():4.2f})' if len(lf) else '   no return     '
    print(f'  {lo:+4d}..{lo+10:+4d}         | {ltxt}          | {100*np.mean(lf < 2) if len(lf) else 0:4.0f} %            | '
          + (f'{np.median(cf):5.2f}' if len(cf) else 'no return'))

if IMG:
    img = cv2.imdecode(np.frombuffer(bytes(IMG[-1].data), np.uint8), cv2.IMREAD_COLOR)
    h, w = img.shape[:2]; hfov = 90.0                     # Gemini 336L colour HFOV ~90 deg (approximate overlay)
    for b in range(-40, 41, 10):
        x = int(w / 2 - math.tan(math.radians(b)) / math.tan(math.radians(hfov / 2)) * w / 2)
        cv2.line(img, (x, 0), (x, h), (0, 255, 255) if b else (0, 0, 255), 1)
        cv2.putText(img, f'{b:+d}', (x + 2, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    cv2.imwrite(out, img); print(f'colour frame {w}x{h} -> {out} (lines = bearing, red = straight ahead; overlay approximate)')
