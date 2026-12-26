#!/usr/bin/env python3
"""ESC time-out test: what do the wheels do when the CAN commands end? Reads only; it cannot turn a wheel.

    python3 timeout_watch.py record OUT.jsonl [--seconds 60]     all ESCs on USB (COMM_GET_VALUES only) + the flight controller's topics
    python3 timeout_watch.py judge OUT.jsonl

On stands, wheels turned by the operator with the RC, who then pulls the CAN plug. COMM_GET_VALUES does not restart the ESC's
time-out (comm/commands.c: no timeout_reset there). The moment of the pull = the last esc_status the flight controller got.
PASS per wheel: it turned; within LIMIT_S of the pull the ESC brakes (current against the motion) and never drives again; it stands at the end."""
import json, struct, sys, time

WHEEL = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}
LIMIT_S, TURNS, STILL, BRAKE_A = 0.4, 25, 8, 0.5      # s, mechanical rpm (0.0039 m/s each), rpm, A
GET_VALUES = 4                                       # the only request this program can send


def crc16(d):
    c = 0
    for b in d:
        c ^= b << 8
        for _ in range(8): c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


ASK = bytes([2, 1, GET_VALUES]) + struct.pack('>H', crc16(bytes([GET_VALUES]))) + b'\x03'


def parse(p):
    """One COMM_GET_VALUES answer (firmware 6.06)."""
    if len(p) < 59 or p[0] != GET_VALUES: return None
    f = lambda k, o: struct.unpack_from(k, p, o)[0]
    return dict(id=p[58], rpm=f('>i', 23) / 7.0, amp=f('>i', 5) / 100.0, iq=f('>i', 17) / 100.0, duty=f('>h', 21) / 1000.0, volt=f('>h', 27) / 10.0, fault=p[53])


def frames(buf):
    """-> payloads with a right checksum; what is used is taken out of buf."""
    out = []
    while buf:
        if buf[0] != 2: del buf[0]; continue
        if len(buf) < 2 or len(buf) < buf[1] + 5: break
        n = buf[1]; p = bytes(buf[2:2 + n])
        if buf[n + 4] == 3 and struct.unpack_from('>H', buf, 2 + n)[0] == crc16(p): out.append(p); del buf[:n + 5]
        else: del buf[0]
    return out


def record(path, seconds):
    import threading, rclpy, serial
    from serial.tools import list_ports
    from px4_msgs.msg import EscStatus, VehicleStatus
    from rclpy.qos import qos_profile_sensor_data as q
    ports = [p.device for p in list_ports.comports() if (p.vid, p.pid) == (0x0483, 0x5740)]
    out, lock, seen, end = open(path, 'x'), threading.Lock(), {}, time.monotonic() + seconds
    def put(**k):
        with lock: out.write(json.dumps(dict(t=round(time.monotonic(), 4), **k)) + '\n'); out.flush()
    put(k='start', wall=time.time(), ports=ports)
    def esc(dev):
        try:
            with serial.Serial(dev, 115200, timeout=0.02) as s:
                buf = bytearray(); s.reset_input_buffer()
                while time.monotonic() < end:
                    a = time.monotonic(); s.write(ASK); got = []
                    while not got and time.monotonic() - a < 0.1: buf += s.read(max(1, s.in_waiting)); got = frames(buf)
                    for p in got:
                        v = parse(p)
                        if v: put(k='esc', **v); seen[v['id']] = seen.get(v['id'], 0) + 1
                    time.sleep(max(0.0, 0.02 - (time.monotonic() - a)))
        except Exception as e: put(k='error', port=dev, what=repr(e))
    rclpy.init(); n = rclpy.create_node('timeout_watch')
    n.create_subscription(EscStatus, '/fmu/out/esc_status', lambda m: put(k='can', now=m.timestamp, last={e.esc_address: e.timestamp for e in m.esc if e.timestamp}), q)
    n.create_subscription(VehicleStatus, '/fmu/out/vehicle_status_v1', lambda m: put(k='px4', arm=m.arming_state, nav=m.nav_state), q)
    T = [threading.Thread(target=esc, args=(p,)) for p in ports]; [t.start() for t in T]
    while time.monotonic() < end: rclpy.spin_once(n, timeout_sec=0.1)
    [t.join() for t in T]; out.close()
    print('answers per wheel:', {WHEEL.get(i, i): c for i, c in sorted(seen.items())}); print('NOT on USB:', [w for i, w in WHEEL.items() if i not in seen] or 'none')


def pulls(rows):
    """When every ESC fell silent on CAN: [(time of the last esc_status that brought something new, time it was back or None)]"""
    out, new, last = [], None, {}
    for r in rows:
        if r['k'] != 'can': continue
        if r['last'] != last:
            if new is not None and r['t'] - new > 0.5: out.append((new, r['t']))
            new, last = r['t'], r['last']
    end = max((r['t'] for r in rows), default=0)
    if new is not None and end - new > 0.5: out.append((new, None))
    return out


def judge(rows):
    """-> (text lines, all passed)"""
    P, text, good = pulls(rows), [], True
    if not P: return ['no interruption of the CAN found'], False
    for k, (t0, back) in enumerate(P, 1):
        for i, w in WHEEL.items():
            s = [r for r in rows if r['k'] == 'esc' and r['id'] == i]
            before = [r for r in s if t0 - 0.3 < r['t'] <= t0]; after = [r for r in s if t0 < r['t'] <= (back or 1e18)]; why = []
            if not before or len(after) < 10 or max(b['t'] - a['t'] for a, b in zip(after, after[1:])) > 0.2 or after[0]['t'] - t0 > 0.2:
                text.append(f'pull {k} {w}: FAIL no complete data'); good = False; continue
            v0 = sorted(r['rpm'] for r in before)[len(before) // 2]; sg = 1 if v0 > 0 else -1
            if abs(v0) < TURNS: why.append(f'did not turn ({v0:.0f} rpm)')
            br = next((r['t'] - t0 for r in after if r['iq'] * sg < -BRAKE_A or r['amp'] * sg < -BRAKE_A), None)
            still = next((r['t'] - t0 for j, r in enumerate(after) if all(abs(x['rpm']) < STILL for x in after[j:])), None)
            if br is None or br > LIMIT_S: why.append('no brake' if br is None else f'brakes late')
            late = [r for r in after if r['t'] - t0 > LIMIT_S]
            if any(r['iq'] * sg > BRAKE_A and r['rpm'] * sg > STILL for r in late): why.append('is still driven')
            if still is None: why.append('does not stand at the end')
            if any(r['fault'] for r in after): why.append(f"ESC fault {max(r['fault'] for r in after)}")
            if back:
                again = [r for r in s if back < r['t'] < back + 3.0]
                if not again: why.append('no data after the cable is back')
                elif any(abs(r['rpm']) > STILL for r in again): why.append('TURNS AGAIN when the cable is back')
            good &= not why
            text.append(f'pull {k} {w}: {"FAIL " + ", ".join(why) if why else "PASS"} | {v0:.0f} rpm, brakes after {br if br is None else round(br, 2)} s, still after {still if still is None else round(still, 2)} s')
        if back is None: text.append(f'pull {k}: the cable was not put back in this recording'); good = False
    return text, good


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('record', 'judge'): sys.exit(__doc__)
    if sys.argv[1] == 'record': record(sys.argv[2], float(sys.argv[sys.argv.index('--seconds') + 1]) if '--seconds' in sys.argv else 60.0)
    else:
        text, good = judge([json.loads(l) for l in open(sys.argv[2])]); print('\n'.join(text), 'ALL PASSED' if good else 'NOT PASSED', sep='\n'); sys.exit(not good)
