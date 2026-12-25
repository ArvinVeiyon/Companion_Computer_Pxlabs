"""nav-watch: the beat's number comes back, and only a beat that proves the link works NOW renews the keep-alive."""
import json
import os
import subprocess
import sys
import time

import pytest

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rover_map.py')


class W:
    def __init__(self, d):
        self.k = str(d / 'keepalive')
        open(self.k, 'w').close()
        json.dump({'stamp_utc': time.time() + 60, 'state': 'idle'}, open(d / 'status.json', 'w'))
        self.p = subprocess.Popen([sys.executable, R, 'nav-watch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                  bufsize=1, env={**os.environ, 'NAV_SPOOL': str(d), 'ROVER_MAP_NAV_LOCAL': '1'})

    def beat(self, line):
        """-> (hb of the answer, keep-alive renewed?)"""
        os.utime(self.k, (1, 1))
        self.p.stdin.write(line + '\n')
        r = json.loads(self.p.stdout.readline())
        assert r['ok'] and r['age_s'] >= 0
        return r['hb'], os.stat(self.k).st_mtime > 1


@pytest.fixture
def w(tmp_path):
    x = W(tmp_path)
    yield x
    x.p.kill()


def test_old_beats_work_as_before(w):
    assert w.beat('41') == ('41', True) and w.beat('42') == ('42', True)


def test_ack_of_a_recent_answer_renews(w):
    assert w.beat('41:') == ('41', False)                       # nothing received yet
    assert w.beat('42:41') == ('42', True) and w.beat('43:42') == ('43', True)
    assert w.beat('44:42') == ('44', True)                      # one answer missed, still recent


def test_unknown_and_malformed_acks_are_answered_only(w):
    w.beat('41:')
    for line, hb in (('42:99', '42'), ('43:43', '43'), ('44:x', '44'), ('45:41:1', '45'), ('46: 41', '46'), ('47:-41', '47'), (':41', '')):
        assert w.beat(line) == (hb, False), line


def test_a_beat_held_up_on_the_link_does_not_renew(w):
    w.beat('1:')
    for i in (2, 3):
        time.sleep(1.2)
        assert w.beat(f'{i}:1') == (str(i), True)
    time.sleep(1.2)
    assert w.beat('4:1') == ('4', False)                        # answer 1 left 3.6 s ago
    assert w.beat('5:4') == ('5', True)


def test_answers_of_another_connection_do_not_count(tmp_path):
    a = W(tmp_path)
    a.beat('1:')
    a.p.kill()
    b = W(tmp_path)
    assert b.beat('2:1') == ('2', False)
    b.p.kill()


def test_many_beats(w):
    w.beat('0:')
    assert all(w.beat(f'{i}:{i - 1}') == (str(i), True) for i in range(1, 200))
