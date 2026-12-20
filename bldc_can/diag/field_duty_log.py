#!/usr/bin/env python3
"""Field ESC logger: DUTY + currents + v_in from every VESC on USB, all session, READ-ONLY.  (2026-12-20)

Why: the FC ULog has esc_status (rpm, motor current, temp) but NO DUTY, so a stalled wheel at
18-25 A cannot be classed as voltage-limited (duty ~0.95) or current-limited (i_mot at
l_current_max). The 12-20 outdoor pivots (FC logs 676-698) were left undecided for exactly this.
DroneCAN does not carry duty; each VESC's own USB COMM_GET_VALUES does.

  i_mot pinned near l_current_max (25 A) ..... current limit
  duty near l_max_duty (0.95) ................ voltage ceiling
  v_in sagging ............................... pack / wiring

Sends ONLY COMM_FW_VERSION and COMM_GET_VALUES -- never a setpoint, never a config read or write.
PX4 keeps driving over DroneCAN as normal (the 11-09 --listen logs were taken the same way).

Each port is identified by the controller_id INSIDE the GET_VALUES reply (byte 58), never by
/dev/ttyACMn order. Ports that appear later (pack switched on after start) are picked up; a port
that drops is retried. Rows are flushed every second, so a power cut loses at most ~1 s.

  python3 field_duty_log.py OUTDIR [--hz 25] [--hours 3]
Normally started through field_duty.sh (start | status | stop).
Output: OUTDIR/<WHEEL>.csv  -- wall (unix s, aligns with ULog GPS UTC), t, erpm, duty, i_mot, iq,
        id, i_in, v_in, t_fet, fault
"""
import argparse
import csv
import glob
import pathlib
import signal
import struct
import sys
import threading
import time

import serial

COMM_FW_VERSION = 0
COMM_GET_VALUES = 4
WHEEL = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}
FIELDS = ['wall', 't', 'erpm', 'duty', 'i_mot', 'iq', 'id', 'i_in', 'v_in', 't_fet', 'fault']
stop = threading.Event()
status = {}          # port -> text, for the periodic status line


def crc16(d):
    c = 0
    for b in d:
        c ^= b << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def frame(p):
    c = crc16(p)
    return bytes([0x02, len(p)]) + p + bytes([c >> 8, c & 0xFF, 0x03])


def read_frame(ser, timeout):
    end = time.monotonic() + timeout
    buf = bytearray()
    while time.monotonic() < end:
        buf += ser.read(256)
        while buf:
            if buf[0] != 0x02:
                del buf[0]; continue
            if len(buf) < 2:
                break
            n = buf[1]
            if len(buf) < n + 5:
                break
            pay = bytes(buf[2:2 + n]); tail = buf[2 + n:5 + n]; del buf[:n + 5]
            if tail[2] == 0x03 and (tail[0] << 8 | tail[1]) == crc16(pay):
                return pay
    return None


def parse(v):
    return {
        't_fet': struct.unpack('>h', v[1:3])[0] / 10,
        'i_mot': struct.unpack('>i', v[5:9])[0] / 100,
        'i_in': struct.unpack('>i', v[9:13])[0] / 100,
        'id': struct.unpack('>i', v[13:17])[0] / 100,
        'iq': struct.unpack('>i', v[17:21])[0] / 100,
        'duty': struct.unpack('>h', v[21:23])[0] / 1000,
        'erpm': struct.unpack('>i', v[23:27])[0],
        'v_in': struct.unpack('>h', v[27:29])[0] / 10,
        'fault': v[53],
    }


def run_port(port, out, period, t0):
    getv = frame(bytes([COMM_GET_VALUES]))
    while not stop.is_set():
        try:
            with serial.Serial(port, 115200, timeout=0.005) as ser:
                ser.reset_input_buffer()
                ser.write(frame(bytes([COMM_FW_VERSION])))
                if not read_frame(ser, 1.0):
                    status[port] = 'no FW reply (not a VESC?)'; return
                ser.write(getv)
                v = read_frame(ser, 0.5)
                if not v or v[0] != COMM_GET_VALUES or len(v) < 59:
                    status[port] = 'no GET_VALUES reply'; stop.wait(2); continue
                cid = v[58]
                if cid not in WHEEL:
                    status[port] = f'controller_id {cid} is not a wheel -- ignored'; return
                wheel = WHEEL[cid]
                path = out / f'{wheel}.csv'
                new = not path.exists()
                with path.open('a', newline='') as f:
                    w = csv.DictWriter(f, fieldnames=FIELDS)
                    if new:
                        w.writeheader()
                    n = 0; last_flush = time.monotonic(); nxt = time.monotonic()
                    while not stop.is_set():
                        ser.write(getv)
                        v = read_frame(ser, 0.05)
                        if v and v[0] == COMM_GET_VALUES and len(v) >= 54:
                            now = time.monotonic()
                            w.writerow({'wall': round(time.time(), 3), 't': round(now - t0, 3), **parse(v)})
                            n += 1
                        if time.monotonic() - last_flush >= 1.0:
                            f.flush(); last_flush = time.monotonic()
                            status[port] = f'{wheel} {n} rows'
                        nxt += period
                        time.sleep(max(0.0, nxt - time.monotonic()))
                        if nxt < time.monotonic() - 1:
                            nxt = time.monotonic()
        except (serial.SerialException, OSError) as ex:
            status[port] = f'lost ({ex.__class__.__name__}), retrying'
            stop.wait(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('outdir')
    ap.add_argument('--hz', type=float, default=25)
    ap.add_argument('--hours', type=float, default=3)
    a = ap.parse_args()
    out = pathlib.Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(s, lambda *_: stop.set())
    t0 = time.monotonic(); threads = {}
    print(f'field_duty_log: READ-ONLY, {a.hz:.0f} Hz/ESC, max {a.hours} h -> {out}', flush=True)
    last_print = 0
    while not stop.is_set() and time.monotonic() - t0 < a.hours * 3600:
        for port in sorted(glob.glob('/dev/ttyACM*')):
            th = threads.get(port)
            if th is None or not th.is_alive():
                if th is not None and status.get(port, '').startswith(('no FW', 'controller_id')):
                    continue                     # not a wheel ESC -- don't keep poking it
                threads[port] = threading.Thread(target=run_port, args=(port, out, 1 / a.hz, t0), daemon=True)
                threads[port].start()
        if time.monotonic() - last_print > 30:
            last_print = time.monotonic()
            print(time.strftime('%H:%M:%S'), ' | '.join(f'{p}: {s}' for p, s in sorted(status.items())) or 'no ESC on USB yet', flush=True)
        stop.wait(3)
    stop.set()
    for th in threads.values():
        th.join(2)
    print('stopped:', ' | '.join(f'{p}: {s}' for p, s in sorted(status.items())), flush=True)


if __name__ == '__main__':
    sys.exit(main())
