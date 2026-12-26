#!/usr/bin/env python3
"""ESC time-out test: what do the wheels do when the CAN commands end? Reads only; it cannot turn a wheel.

    python3 timeout_watch.py record OUT.jsonl [--seconds 60]     all ESCs on USB (COMM_GET_VALUES only) + the flight controller's topics
    python3 timeout_watch.py judge OUT.jsonl

On stands, wheels turned by the operator with the RC, who then pulls the CAN plug. COMM_GET_VALUES does not restart the ESC's
time-out (comm/commands.c: no timeout_reset there). PASS per wheel, with data all the time: the ESC reports its time-out within LIMIT_S of the pull and keeps it, brakes steadily (iq against rpm;
both already carry the wheel's direction), is never driven, never turns the other way, stands within STOP_S. Cable back: only with PX4 disarmed,
then 3 s without motion. A pull with standing wheels is judged too: it proves the time-out, not the braking."""
import json, struct, sys, time

WHEEL = {10: 'FR', 11: 'FL', 12: 'RR', 13: 'RL'}
LIMIT_S, TURNS, STILL, BRAKE_A = 0.4, 25, 8, 0.5      # s, mechanical rpm (0.0039 m/s each), rpm, A
STOP_S, HOLE_S, HOLD_A = 5.0, 0.1, 3.0               # s, s, A (the time-out brakes with 2 A)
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
    if len(p) < 74 or p[0] != GET_VALUES or p[58] not in WHEEL: return None
    f = lambda k, o: struct.unpack_from(k, p, o)[0]
    return dict(id=p[58], rpm=f('>i', 23) / 7.0, amp=f('>i', 5) / 100.0, iq=f('>i', 17) / 100.0, duty=f('>h', 21) / 1000.0, volt=f('>h', 27) / 10.0, fault=p[53],
                late=p[73] & 1, kill=p[73] >> 1 & 1)          # the ESC's own word: its command time-out is on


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
    """[(pull, back or None)]: the pull = the newest ESC message the flight controller has, in ITS clock (time since its start; the
    message's own stamp is another clock), moved to ours with the fastest delivery seen. So a late ROS message cannot shift it."""
    C = [r for r in rows if r['k'] == 'can' and r['last']]
    if not C: return []
    off, out, last = min(r['t'] - max(r['last'].values()) * 1e-6 for r in C), [], None
    for r in C:
        n = max(r['last'].values())
        if n != last:
            if last is not None and n - last > 0.5e6: out.append((last * 1e-6 + off, n * 1e-6 + off))
            last = n
    if C[-1]['t'] - off - last * 1e-6 > 0.5: out.append((last * 1e-6 + off, None))
    return out


def full(s, a, b):
    """samples of one wheel from a to b, or None if any hole is longer than HOLE_S"""
    s = [r for r in s if a <= r['t'] <= b]
    t = [a] + [r['t'] for r in s] + [b]
    return s if len(s) > 4 and max(y - x for x, y in zip(t, t[1:])) <= HOLE_S else None


def judge(rows):
    """-> (text lines, all passed). Two verdicts per pull: the time-out, and putting the cable back."""
    P, text, good = pulls(rows), [], True
    if not P: return ['no interruption of the CAN found'], False
    end = max(r['t'] for r in rows)
    for k, (t0, back) in enumerate(P, 1):
        px = [r for r in rows if r['k'] == 'px4' and r['t'] <= (back or end)]
        if back and (not px or back - px[-1]['t'] > 2.0 or px[-1]['arm'] != 1): text.append(f'pull {k}: FAIL PX4 not proven disarmed when the cable came back'); good = False
        if not back: text.append(f'pull {k}: FAIL the cable was not put back in this recording'); good = False
        for i, w in WHEEL.items():
            s = [r for r in rows if r['k'] == 'esc' and r['id'] == i]; why = []
            before, after = full(s, t0 - 0.3, t0), full(s, t0, back or end)
            if before is None or after is None or (back or end) - t0 < 3.0:
                text.append(f'pull {k} {w}: FAIL no complete data for 0.3 s before and at least 3 s after'); good = False; continue
            v0 = sorted(r['rpm'] for r in before)[len(before) // 2]; sg = 1 if v0 > 0 else -1; turns = abs(v0) >= TURNS
            if any(r['late'] for r in before): why.append('time-out already on before the pull')
            on = next((r['t'] - t0 for r in after if r['late']), None)
            if on is None: why.append('ESC reports no time-out')
            else:
                if on > LIMIT_S: why.append('time-out late')
                if not all(r['late'] for r in after if t0 + on < r['t'] < (back or end + 1) - 0.3): why.append('time-out went off again')      # commands are back a moment before the FC sees the ESC
                rest = [r for r in after if r['t'] > t0 + on + 0.03]                 # 0.03 s: the change itself
                move = [r for r in rest if abs(r['rpm']) > STILL]
                if any(r['iq'] * r['rpm'] > BRAKE_A * abs(r['rpm']) for r in move): why.append('is driven')
                if any(r['rpm'] * sg < -STILL for r in rest): why.append('turns the other way')
                if any(abs(r['iq']) > HOLD_A for r in rest): why.append('more current than the time-out brake')
                if turns:
                    run = best = 0
                    for r in move: run = run + 1 if r['iq'] * r['rpm'] < -BRAKE_A * abs(r['rpm']) else 0; best = max(best, run)
                    if best < 3: why.append('no steady braking')
            still = next((r['t'] - t0 for j, r in enumerate(after) if all(abs(x['rpm']) < STILL for x in after[j:])), None)
            if still is None or still > STOP_S: why.append('does not stand in time')
            if any(r['kill'] for r in after): why.append('kill input on')
            if any(r['fault'] for r in after): why.append(f"ESC fault {max(r['fault'] for r in after)}")
            if back:
                again = full(s, back, back + 3.0) if back + 3.0 <= end else None
                if again is None: why.append('no complete data for 3 s after the cable is back')
                elif any(abs(r['rpm']) > STILL for r in again): why.append('TURNS AGAIN when the cable is back')
            good &= not why
            f = lambda x: 'never' if x is None else f'{x:.2f} s'
            text.append(f'pull {k} {w}: {"FAIL " + ", ".join(why) if why else "PASS" if turns else "PASS standing (says nothing about braking)"} | {v0:.0f} rpm, time-out after {f(on)}, still after {f(still)}')
    return text, good


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('record', 'judge'): sys.exit(__doc__)
    if sys.argv[1] == 'record': record(sys.argv[2], float(sys.argv[sys.argv.index('--seconds') + 1]) if '--seconds' in sys.argv else 60.0)
    else:
        text, good = judge([json.loads(l) for l in open(sys.argv[2])]); print('\n'.join(text), 'ALL PASSED' if good else 'NOT PASSED', sep='\n'); sys.exit(not good)
