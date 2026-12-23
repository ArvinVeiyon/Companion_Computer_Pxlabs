#!/usr/bin/env python3
"""rover-map live — the streamer half. Runs on ROZ-NAV2 (fed over SSH stdin by rover_map.py).

One NDJSON line per tick (5 Hz) on stdout until the reader goes away:
  {"t":unix_s,"pose":{"x","y","yaw","frame"}|null,"scan":{"angle_min","angle_inc","range_max",
   "n","r_mm_b64"}|null,"rec":bool}
scan = /scan_lidar (D500, 360°), pose = /odom. Either is null when older than STALE_S.
r_mm_b64 = uint16 LE millimetres, beams downsampled by MIN over each group (an obstacle is never
thinned away); 0 = no return. Display only — subscribes, never publishes.
"""
import base64
import json
import math
import os
import struct
import sys
import time

import rclpy
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

HZ = 5.0
MAX_BEAMS = 360
STALE_S = 1.0
PIDF = os.path.expanduser('~/rover_data/field/.recorder.pid')


def recording():
    try:
        os.kill(int(open(PIDF).read().strip()), 0)
        return True
    except (OSError, ValueError):
        return False


def pack_scan(m):
    step = max(1, math.ceil(len(m.ranges) / MAX_BEAMS))
    mm = []
    for i in range(0, len(m.ranges), step):
        good = [r for r in m.ranges[i:i + step] if math.isfinite(r) and m.range_min <= r <= m.range_max]
        mm.append(min(65535, int(min(good) * 1000)) if good else 0)
    return {'angle_min': round(m.angle_min, 5), 'angle_inc': round(m.angle_increment * step, 6),
            'range_max': m.range_max, 'n': len(mm),
            'r_mm_b64': base64.b64encode(struct.pack(f'<{len(mm)}H', *mm)).decode()}


def main():
    rclpy.init()
    node = rclpy.create_node('rover_map_live')
    last = {'scan': (0.0, None), 'odom': (0.0, None)}
    node.create_subscription(LaserScan, '/scan_lidar',
                             lambda m: last.__setitem__('scan', (time.time(), m)), qos_profile_sensor_data)
    node.create_subscription(Odometry, '/odom',
                             lambda m: last.__setitem__('odom', (time.time(), m)), qos_profile_sensor_data)
    rec, rec_t, nxt = recording(), time.time(), time.time()
    while rclpy.ok():
        rclpy.spin_once(node, timeout_sec=max(0.0, nxt - time.time()))
        now = time.time()
        if now < nxt:
            continue
        nxt += 1.0 / HZ
        if nxt < now:                       # fell behind (CPU): skip ticks, don't burst
            nxt = now + 1.0 / HZ
        if now - rec_t >= 1.0:
            rec, rec_t = recording(), now
        line = {'t': round(now, 3), 'pose': None, 'scan': None, 'rec': rec}
        ts, o = last['odom']
        if o is not None and now - ts <= STALE_S:
            q = o.pose.pose.orientation
            line['pose'] = {'x': round(o.pose.pose.position.x, 3), 'y': round(o.pose.pose.position.y, 3),
                            'yaw': round(math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)), 4),
                            'frame': o.header.frame_id or 'odom'}
        ts, s = last['scan']
        if s is not None and now - ts <= STALE_S:
            line['scan'] = pack_scan(s)
        try:
            sys.stdout.write(json.dumps(line, separators=(',', ':')) + '\n')
            sys.stdout.flush()
        except BrokenPipeError:             # reader (SSH) gone — that is the normal way to stop
            break
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    try:                                    # silence the interpreter's own flush error on exit
        sys.stdout.close()
    except BrokenPipeError:
        pass
