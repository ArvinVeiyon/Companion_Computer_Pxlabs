#!/usr/bin/env python3
"""Log the RC stick and arming state off DDS, on the wall clock, to pair with hold_test_log.py.

READ-ONLY: subscribes to /fmu/out/manual_control_setpoint and /fmu/out/vehicle_status_v1,
publishes nothing. The ESC logs carry the same wall-clock column (`wall`), so the two line up
without guessing an offset.

  throttle = ch2 (forward/back) · roll = ch4 (turn) -- see MEMORY "TURN/360 STICK = ch4 -> .roll".

Usage (ROS env sourced): python3 stick_log.py --seconds 180
"""
import argparse
import csv
import datetime
import pathlib
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from px4_msgs.msg import ManualControlSetpoint, VehicleStatus

QOS = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                 history=HistoryPolicy.KEEP_LAST, depth=10)


class StickLog(Node):
    def __init__(self):
        super().__init__('stick_log')
        self.rows = []
        self.armed = None
        self.nav_state = None
        self.create_subscription(ManualControlSetpoint, '/fmu/out/manual_control_setpoint', self.on_stick, QOS)
        self.create_subscription(VehicleStatus, '/fmu/out/vehicle_status_v1', self.on_status, QOS)

    def on_status(self, m):
        self.armed = int(m.arming_state == VehicleStatus.ARMING_STATE_ARMED)
        self.nav_state = int(m.nav_state)

    def on_stick(self, m):
        self.rows.append({'wall': round(time.time(), 3), 'throttle': round(m.throttle, 3), 'roll': round(m.roll, 3),
                          'valid': int(m.valid), 'armed': self.armed, 'nav_state': self.nav_state})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seconds', type=float, default=180.0)
    a = ap.parse_args()
    rclpy.init()
    node = StickLog()
    end = time.monotonic() + a.seconds
    while time.monotonic() < end:
        rclpy.spin_once(node, timeout_sec=0.1)
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    out = pathlib.Path(__file__).resolve().parent.parent / 'evidence' / f'stick_{stamp}.csv'
    with out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['wall', 'throttle', 'roll', 'valid', 'armed', 'nav_state'])
        w.writeheader()
        w.writerows(node.rows)
    n = len(node.rows)
    print(f'{n} stick samples ({n / a.seconds:.0f} Hz) -> {out}')
    if n:
        print(f"throttle range {min(r['throttle'] for r in node.rows):+.2f}..{max(r['throttle'] for r in node.rows):+.2f} | "
              f"roll range {min(r['roll'] for r in node.rows):+.2f}..{max(r['roll'] for r in node.rows):+.2f} | "
              f"armed seen {sorted({r['armed'] for r in node.rows}, key=str)}")
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
