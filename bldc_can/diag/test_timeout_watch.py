"""The verdict must fail when the ESC does the wrong thing. Made-up recordings, no hardware."""
import struct
import pytest
import timeout_watch as W


def run(brake=0.31, sign=1, v=80.0, back=6.0, hole=None, again=False, driven=False, fault=0, wheels=(10, 11, 12, 13)):
    R = []
    for k in range(0, 500):
        t = k * 0.02; gone = t > 2.0; on = back is not None and t > 2.0 + back
        if k % 2 == 0: R.append(dict(t=t, k='can', now=k, last={'10': 100 if gone and not on else k}))
        for i in wheels:
            if hole and i == 11 and hole[0] < t < hole[1]: continue
            dt = t - 2.0; rpm, iq = v, 1.2
            if gone and brake is not None and dt > brake: rpm = max(0.0, v - 60 * (dt - brake)); iq = -2.0 if rpm else 0.0
            elif gone and brake is None and not driven: rpm, iq = max(0.0, v - 20 * dt), 0.0
            if on: rpm, iq = (v, 1.0) if again else (0.0, 0.0)
            R.append(dict(t=t, k='esc', id=i, rpm=rpm * sign, iq=iq * sign, amp=iq * sign, duty=0, volt=25, fault=fault if gone else 0))
    return R


@pytest.mark.parametrize('kw, ok', [({}, True), (dict(sign=-1), True), (dict(brake=0.7), False), (dict(brake=None), False), (dict(brake=None, driven=True), False),
                                    (dict(again=True), False), (dict(back=None), False), (dict(hole=(2.1, 2.6)), False), (dict(v=5.0), False), (dict(fault=3), False),
                                    (dict(wheels=(10, 11, 12)), False)])
def test_verdict(kw, ok):
    text, good = W.judge(run(**kw)); assert good == ok, text


def test_no_pull_is_no_pass():
    assert not W.judge([r for r in run() if r['t'] < 1.9])[1]


def test_frame_and_values():
    p = bytearray(74); p[0] = 4; struct.pack_into('>i', p, 23, -1400); struct.pack_into('>i', p, 17, -200); struct.pack_into('>h', p, 27, 254); p[58] = 12
    f = bytes([2, 74]) + bytes(p) + struct.pack('>H', W.crc16(bytes(p))) + b'\x03'; b = bytearray(b'\x07\x02' + f + f[:20])
    g = W.frames(b); assert len(g) == 1 and len(b) >= 18
    v = W.parse(g[0]); assert (v['id'], v['rpm'], v['iq'], v['volt']) == (12, -200.0, -2.0, 25.4)
    bad = bytearray(f); bad[10] ^= 1; assert not W.frames(bad)
    assert W.ASK[2] == 4 and len(W.ASK) == 6
