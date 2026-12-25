#!/usr/bin/env python3
"""rover-map live — the streamer half. Runs on ROZ-NAV2 (fed over SSH stdin by rover_map.py).

One NDJSON line per tick (5 Hz) on stdout until the reader goes away:
  {"t":unix_s,"pose":{"x","y","yaw","frame"}|null,"scan":{"angle_min","angle_inc","range_max",
   "n","r_mm_b64","mount"?}|null,"rec":bool,"position":{...}|null,
   "loc":{...}}
scan = /scan_lidar (D500, 360°), pose = /odom. Either is null when older than STALE_S.
mount = {"x","y","yaw"} base_link -> scan frame (m, rad; +x fwd, +y left, yaw CCW) from /tf_static, read
once per stream; absent until the TF is seen. Beam angles stay in the scan frame — rotate by mount.yaw.
r_mm_b64 = uint16 LE millimetres, beams downsampled by MIN over each group (an obstacle is never
thinned away); 0 = no return. Display only — subscribes, never publishes.
position = where the rover is on the selected saved map, as judged by rover_nav_manager (position.py: states finding /
valid / estimated / invalid; contract outbox/2026-12-25_reply_position_contract_v1.md). null = no manager running.
Read from its status file; asking does NOT touch the keep-alive, so watching never keeps a drive going.
Its x/y/yaw (and `pose`) are moved by wheel odometry to the moment of the scan in the same line, so the points stay on the
walls in a turn: draw the scan at position.x/y/yaw + mount.
"""
import base64
import collections
import json
import math
import os
import struct
import sys
import time

import rclpy
import tf2_ros
from nav_msgs.msg import Odometry
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage

HZ = 5.0
MAX_BEAMS = 360
STALE_S = 1.0
STATUS = os.path.join(os.path.expanduser(os.environ.get('NAV_SPOOL', '~/.nav_manager')), 'status.json')
AUTO = os.path.expanduser('~/.cache/rover_loc/auto.json')      # loc_auto.py: why there is (no) position
LOC_KEYS = ('phase', 'reason', 'waiting_for', 'trying', 'map', 'sha256', 'fits', 'auto', 'guess', 'start_from')
PIDF = os.path.expanduser('~/rover_data/field/.recorder.pid')


def recording():
    try:
        os.kill(int(open(PIDF).read().strip()), 0)
        return True
    except (OSError, ValueError):
        return False


def position():
    """The manager's position line, or None if it is not running (its file is rewritten twice a second)."""
    try:
        if not -0.5 <= time.time() - os.stat(STATUS).st_mtime <= STALE_S + 0.5:
            return None
        return json.load(open(STATUS)).get('position')
    except (OSError, ValueError, AttributeError):
        return None


def boot():
    return open('/proc/sys/kernel/random/boot_id').read().strip()


def tie(loc, pos):
    """loc_auto writes its words up to a second later than the manager its position. On the same map image the newer
    position decides the phase; without a position, or on another image, there is none: never 'valid' beside it."""
    if loc['phase'] not in ('valid', 'estimated', 'lost'):
        return loc
    p = pos or {}
    if loc['sha256'] and p.get('map') == loc['map'] and p.get('reference_id') == loc['sha256']:
        phase = {'valid': 'valid', 'estimated': 'estimated'}.get(p.get('state'), 'lost')
        return {**loc, 'phase': phase, 'reason': p.get('reason')}
    return {**loc, 'phase': 'searching', 'reason': 'checking_map', 'trying': loc['map'], 'map': None, 'sha256': None}


def loc_line(pos=None):
    """What loc_auto.py says (phase, reason, map ...). If it is not running: the same words from the position line."""
    try:
        a = json.load(open(AUTO))
        if a.get('boot') == boot() and -0.5 <= time.time() - a['t'] < 45.0:
            return tie({k: a.get(k) for k in LOC_KEYS}, pos)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    s = (pos or {}).get('state')
    phase = {None: 'not_running', 'finding': 'searching', 'invalid': 'lost'}.get(s, s)
    on = phase in ('valid', 'estimated', 'lost')
    return {'phase': phase, 'reason': (pos or {}).get('reason'), 'waiting_for': [],
            'trying': pos.get('map') if phase == 'searching' else None, 'map': pos.get('map') if on else None,
            'sha256': pos.get('reference_id') if on else None, 'fits': [], 'auto': False, 'guess': None, 'start_from': None}


def hide_unsettled(pos, loc):
    """While maps are still being compared, a match on one of them is no position yet: show none."""
    if not pos or pos.get('x') is None or loc['phase'] in ('valid', 'estimated', 'lost'):
        return pos
    return {**pos, 'state': 'finding', 'x': None, 'y': None, 'yaw': None, 'lat': None, 'lon': None,
            'drive_valid': False, 'reason': 'checking_map'}


def se2(m):
    q, p = m.pose.pose.orientation, m.pose.pose.position
    return p.x, p.y, math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def odom_near(hist, stamp):
    """/odom message nearest to a header stamp [s], or None if none is within 0.1 s."""
    best = min(hist, key=lambda h: abs(h[0] - stamp), default=None)
    return best[1] if best and abs(best[0] - stamp) <= 0.1 else None


def wheel_reset(before, now):
    """Two /odom samples (stamp, x, y, yaw) that no driving explains: restart, fault or gap. Same limits as
    rover_nav_manager/localisation.py (LocLimits.odom_*)."""
    dt = now[0] - before[0]
    turn = abs(math.atan2(math.sin(now[3] - before[3]), math.cos(now[3] - before[3])))
    return not (0.0 <= dt <= 1.0 and math.hypot(now[1] - before[1], now[2] - before[2]) <= 3.0 * dt + 0.15
                and turn <= 6.0 * dt + math.radians(7.5))


def carry(pos, odom, reset_t=-math.inf):
    """position line moved from its own wheel pose pos['odom'] to `odom` (x, y, yaw). reset_t = when the wheel
    odometry last restarted: a line from before it cannot be moved to a pose after it."""
    if not pos or pos.get('x') is None:
        return pos
    old = (pos.get('stamp') or 0.0) <= reset_t + 0.2    # the manager's tick, and its odometry, lag a little
    if not pos.get('odom') or odom is None or old:  # a pose from another moment than the scan is not shown
        return {**pos, 'state': 'invalid', 'x': None, 'y': None, 'yaw': None, 'lat': None, 'lon': None,
                'drive_valid': False, 'reason': 'not_synchronised'}
    ox, oy, oa = pos['odom']
    dx, dy = odom[0] - ox, odom[1] - oy
    t = pos['yaw'] - oa                       # map <- odom rotation
    yaw = pos['yaw'] + odom[2] - oa
    return {**pos, 'x': round(pos['x'] + math.cos(t) * dx - math.sin(t) * dy, 3),
            'y': round(pos['y'] + math.sin(t) * dx + math.cos(t) * dy, 3),
            'yaw': round(math.atan2(math.sin(yaw), math.cos(yaw)), 4)}


def agreed(pos, odom, reset_t=-math.inf):
    """(loc, position) of one line. Tied again at the end: carry() may hide the position after loc was judged, as in the
    first seconds of a stream, before any wheel pose has arrived (`not_synchronised`)."""
    loc = loc_line(pos)
    pos = hide_unsettled(carry(pos, odom, reset_t), loc)
    return tie(loc, pos), pos


def pack_scan(m):
    step = max(1, math.ceil(len(m.ranges) / MAX_BEAMS))
    mm = []
    for i in range(0, len(m.ranges), step):
        good = [r for r in m.ranges[i:i + step] if math.isfinite(r) and m.range_min <= r <= m.range_max]
        mm.append(min(65535, int(min(good) * 1000)) if good else 0)
    return {'angle_min': round(m.angle_min, 5), 'angle_inc': round(m.angle_increment * step, 6),
            'range_max': m.range_max, 'n': len(mm),
            'r_mm_b64': base64.b64encode(struct.pack(f'<{len(mm)}H', *mm)).decode()}


def lookup_mount(buf, frame):
    """base_link -> frame as {x,y,yaw}, or None if the static TF hasn't arrived yet."""
    try:
        tf = buf.lookup_transform('base_link', frame, Time())
    except tf2_ros.TransformException:
        return None
    t, q = tf.transform.translation, tf.transform.rotation
    return {'x': round(t.x, 3), 'y': round(t.y, 3),
            'yaw': round(math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)), 4)}


def main():
    rclpy.init()
    node = rclpy.create_node('rover_map_live')
    last = {'scan': (0.0, None), 'odom': (0.0, None)}
    node.create_subscription(LaserScan, '/scan_lidar',
                             lambda m: last.__setitem__('scan', (time.time(), m)), qos_profile_sensor_data)
    hist = collections.deque(maxlen=60)     # (stamp, /odom), about 1 s

    wheels = {'last': None, 'reset_t': -math.inf}

    def on_odom(m):
        last['odom'] = (time.time(), m)
        now = (m.header.stamp.sec + m.header.stamp.nanosec * 1e-9, *se2(m))
        if wheels['last'] and wheel_reset(wheels['last'], now):
            wheels['reset_t'] = now[0]
            hist.clear()
        wheels['last'] = now
        hist.append((now[0], m))
    node.create_subscription(Odometry, '/odom', on_odom, qos_profile_sensor_data)
    # /tf_static only (latched): a TransformListener would also take the full-rate /tf
    buf = tf2_ros.Buffer()
    node.create_subscription(TFMessage, '/tf_static',
                             lambda m: [buf.set_transform_static(t, 'rover_map_live') for t in m.transforms],
                             QoSProfile(depth=100, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    mount = None                            # (frame, {x,y,yaw}) once found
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
        line = {'t': round(now, 3), 'pose': None, 'scan': None, 'rec': rec, 'position': position()}
        ts, o = last['odom']
        sts, s = last['scan']
        at = None                           # the wheel pose at the scan's moment (without a scan: now)
        if o is not None and now - ts <= STALE_S:
            at = o
            if s is not None and now - sts <= STALE_S:
                at = odom_near(hist, s.header.stamp.sec + s.header.stamp.nanosec * 1e-9)
        if at is not None:
            x, y, yaw = se2(at)
            line['pose'] = {'x': round(x, 3), 'y': round(y, 3), 'yaw': round(yaw, 4), 'frame': at.header.frame_id or 'odom'}
        line['loc'], line['position'] = agreed(line['position'], at and se2(at), wheels['reset_t'])
        if s is not None and now - sts <= STALE_S:
            line['scan'] = pack_scan(s)
            if mount is None or mount[0] != s.header.frame_id:
                m = lookup_mount(buf, s.header.frame_id)
                mount = (s.header.frame_id, m) if m else None
            if mount:
                line['scan']['mount'] = mount[1]
        if line['position']:
            line['position'] = {k: v for k, v in line['position'].items() if k != 'odom'}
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
