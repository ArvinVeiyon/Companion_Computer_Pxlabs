#!/usr/bin/env python3
"""Breakaway / hold test on ONE wheel over its own USB port, logged at ~50 Hz.

Commands a constant low RPM (the same speed loop the rover drives on) while the
operator holds the tyre, then releases it. Logs what the ESC actually does:
motor current, Iq, battery current, duty, pack voltage, rpm, fault code. The
log answers WHICH limit holds the wheel at the start:

  i_mot pinned near l_current_max ............ current limit
  duty near l_max_duty (0.95) ................ voltage ceiling
  v_in sagging toward l_battery_cut_start .... battery cutoff
  i_in pinned near 350 W / v_in .............. l_watt_max
  i_mot low and climbing slowly .............. speed-loop integrator

Stops the same way spin_one_wheel.py does: it stops sending, and the VESC's
300 ms timeout applies timeout_brake_current. PX4 is not in the loop.

Usage: python3 hold_test_log.py /dev/ttyACM0 --expect-id 13 [--erpm 300] [--seconds 6]
       python3 hold_test_log.py /dev/ttyACM0 --expect-id 13 --listen --seconds 120
         --listen: READ-ONLY, sends no setpoint -- logs while the operator drives by RC.
"""
import argparse
import csv
import datetime
import pathlib
import struct
import sys
import time

import serial

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from spin_one_wheel import frame, read_frame, identify, COMM_GET_VALUES, COMM_SET_RPM  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import tune_esc as t  # noqa: E402

ERPM_CAP = 1500
SECONDS_CAP = 6.0
LISTEN_CAP = 300.0


def parse_values(v):
    return {
        't_fet': struct.unpack('>h', v[1:3])[0] / 10,
        'i_mot': struct.unpack('>i', v[5:9])[0] / 100,
        'i_in': struct.unpack('>i', v[9:13])[0] / 100,
        'id': struct.unpack('>i', v[13:17])[0] / 100,
        'iq': struct.unpack('>i', v[17:21])[0] / 100,
        'duty': struct.unpack('>h', v[21:23])[0] / 1000,
        'erpm': struct.unpack('>i', v[23:27])[0],
        'v_in': struct.unpack('>h', v[27:29])[0] / 10,
        'fault': v[53] if len(v) > 53 else -1,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('port')
    ap.add_argument('--expect-id', required=True)
    ap.add_argument('--erpm', type=int, default=300)
    ap.add_argument('--seconds', type=float, default=6.0)
    ap.add_argument('--listen', action='store_true', help='read-only: send no setpoint')
    a = ap.parse_args()
    cap = LISTEN_CAP if a.listen else SECONDS_CAP
    if abs(a.erpm) > ERPM_CAP or not 0 < a.seconds <= cap:
        sys.exit(f'REFUSED: |erpm| <= {ERPM_CAP} and 0 < seconds <= {cap}')

    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    cid = t.get(t.read_conf(a.port, 'App', t.LIVE / f'_holdtest_app_{stamp}_{pathlib.Path(a.port).name}.xml'), 'controller_id')
    if cid != a.expect_id:
        sys.exit(f'REFUSING: {a.port} reports controller_id {cid}, expected {a.expect_id}')
    wheel = t.WHEEL.get(int(cid), f'UNKNOWN_{cid}')
    out = pathlib.Path(__file__).resolve().parent.parent / 'evidence' / f'hold_test_{wheel}_{stamp}.csv'

    rows = []
    with serial.Serial(a.port, 115200, timeout=0.01) as ser:
        ident = identify(ser)
        if not ident:
            sys.exit(f'{a.port}: NO FW REPLY -- not spinning')
        if a.listen:
            print(f'{a.port} = {wheel} ({ident}) -- LISTEN ONLY for {a.seconds:.0f} s, no setpoint sent', flush=True)
        else:
            print(f'{a.port} = {wheel} ({ident}) -- COMMANDING {a.erpm} ERPM for {a.seconds:.1f} s', flush=True)
        pkt = frame(bytes([COMM_SET_RPM]) + struct.pack('>i', a.erpm))
        getv = frame(bytes([COMM_GET_VALUES]))
        t0 = time.monotonic()
        while (now := time.monotonic() - t0) < a.seconds:
            if not a.listen:
                ser.write(pkt)
            ser.write(getv)
            v = read_frame(ser, 0.03)
            if v and v[0] == COMM_GET_VALUES and len(v) >= 29:
                rows.append({'t': round(now, 3), 'wall': round(time.time(), 3), 'set_erpm': None if a.listen else a.erpm, **parse_values(v)})
            time.sleep(0.005)
    if not a.listen:
        print('STOPPED SENDING -- the ESC timeout brakes it', flush=True)

    out.parent.mkdir(exist_ok=True)
    with out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ['t'])
        w.writeheader()
        w.writerows(rows)
    if not rows:
        print('NO SAMPLES')
        return 1
    hz = len(rows) / rows[-1]['t'] if rows[-1]['t'] else 0
    pk = max(rows, key=lambda r: abs(r['i_mot']))
    print(f'{len(rows)} samples ({hz:.0f} Hz) -> {out}')
    print(f"peak i_mot {pk['i_mot']:+.1f} A at t={pk['t']:.2f} s | peak iq {max(abs(r['iq']) for r in rows):.1f} A | "
          f"peak i_in {max(abs(r['i_in']) for r in rows):.1f} A | max duty {max(abs(r['duty']) for r in rows):.3f} | "
          f"min v_in {min(r['v_in'] for r in rows):.1f} V | faults {sorted({r['fault'] for r in rows})}")
    for r in (rows if a.listen else rows[::max(1, len(rows) // 30)]):
        if a.listen and abs(r['i_mot']) < 1.0 and abs(r['erpm']) < 50:
            continue
        print(f"  t {r['t']:5.2f}  erpm {r['erpm']:+6d}  i_mot {r['i_mot']:+6.1f}  iq {r['iq']:+6.1f}  "
              f"i_in {r['i_in']:+5.1f}  duty {r['duty']:+.3f}  v_in {r['v_in']:.1f}  fault {r['fault']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
