"""The verdict must fail when the ESC does the wrong thing. Made-up recordings, no hardware."""
import struct
import pytest
import timeout_watch as W


def run(on=0.31, sign=1, v=80.0, back=6.0, hole=None, again=False, drive=0.0, reverse=False, fault=0, wheels=(10, 11, 12, 13), brake=-2.0, arm=1, off_again=False, delay=0.0):
    R = []
    for k in range(0, 600):
        t = k * 0.02; gone = t > 2.0; b = back is not None and t > 2.0 + back
        if k % 2 == 0: R.append(dict(t=t + (delay if 1.9 < t < 2.2 else 0), k='can', now=int(t * 1e6) + 1798000000000000, last={str(i): (2000000 if gone and not b else int(t * 1e6)) + 5000000 for i in W.WHEEL}))
        if k % 25 == 0: R.append(dict(t=t, k='px4', arm=arm if t > 3 else 2, nav=0))
        for i in wheels:
            if hole and i == 11 and hole[0] < t < hole[1]: continue
            dt = t - 2.0; rpm, iq, late = v, 1.2, 0
            if gone and on is not None and dt > on:
                late = 1; rpm = max(0.0, v - 60 * (dt - on)); iq = (brake if rpm else 0.0)
                if off_again and 1.0 < dt < 1.2: late = 0
            if gone and drive and dt > 0.4: rpm, iq = v, drive
            if gone and reverse and 0.4 < dt < 2.0: rpm, iq = -v, -1.5
            if b: rpm, iq, late = (v, 1.0, 0) if again else (0.0, 0.0, 0)
            R.append(dict(t=t, k='esc', id=i, rpm=rpm * sign, iq=iq * sign, amp=-abs(iq), duty=0, volt=25, fault=fault if gone else 0, late=late, kill=0))
    return sorted(R, key=lambda r: r['t'])


@pytest.mark.parametrize('kw, ok', [
    ({}, True), (dict(sign=-1), True), (dict(v=0.0), True), (dict(on=0.6), False), (dict(on=None), False), (dict(off_again=True), False),
    (dict(drive=1.0), False), (dict(drive=1.0, sign=-1), False),            # `amp` is negative all the time here: it must not count as braking (Codex)
    (dict(reverse=True), False),                                           # driven the other way, stands at the end (Codex)
    (dict(hole=(2.5, 7.9)), False), (dict(hole=(2.1, 2.3)), False),        # data gone until the cable is back (Codex)
    (dict(hole=(8.3, 12.0)), False), (dict(brake=0.0), False), (dict(brake=-6.0), False), (dict(again=True), False), (dict(back=None), False),
    (dict(arm=2), False), (dict(fault=3), False), (dict(wheels=(10, 11, 12)), False)])
def test_verdict(kw, ok):
    text, good = W.judge(run(**kw)); assert good == ok, text


def test_a_late_ros_message_does_not_shift_the_pull():
    a, b = W.pulls(run())[0][0], W.pulls(run(delay=0.06))[0][0]; assert abs(a - b) < 1e-6 and abs(a - 2.0) < 0.03
    assert not W.judge(run(on=0.45, delay=0.06))[1]


def test_no_pull_is_no_pass():
    assert not W.judge([r for r in run() if r['t'] < 1.9])[1]


def test_frame_and_values():
    p = bytearray(74); p[0] = 4; struct.pack_into('>i', p, 23, -1400); struct.pack_into('>i', p, 17, -200); struct.pack_into('>h', p, 27, 254); p[58] = 12; p[73] = 1
    f = bytes([2, 74]) + bytes(p) + struct.pack('>H', W.crc16(bytes(p))) + b'\x03'; b = bytearray(b'\x07\x02' + f + f[:20])
    g = W.frames(b); assert len(g) == 1 and len(b) >= 18
    v = W.parse(g[0]); assert (v['id'], v['rpm'], v['iq'], v['volt'], v['late'], v['kill']) == (12, -200.0, -2.0, 25.4, 1, 0)
    assert W.parse(bytes(p[:73])) is None
    bad = bytearray(f); bad[10] ^= 1; assert not W.frames(bad)
    assert W.ASK[2] == 4 and len(W.ASK) == 6
