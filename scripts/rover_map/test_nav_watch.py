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
        open(self.k, 'w').write('0')
        self.p.stdin.write(line + '\n')
        r = json.loads(self.p.stdout.readline())
        assert r['ok'] and r['age_s'] >= 0
        self.t = float(open(self.k).read())
        return r['hb'], self.t > 0


@pytest.fixture
def w(tmp_path):
    x = W(tmp_path)
    yield x
    x.p.kill()


def test_beats_without_a_colon_are_answered_only(w):
    assert w.beat('41') == ('41', False) and w.beat('42') == ('42', False)


def test_a_number_used_again_does_not_refresh_its_answer(w):
    w.beat('1:')
    for _ in range(3):
        time.sleep(1.1)
        w.beat('1:')
    assert w.beat('2:1') == ('2', False)                        # answer 1 left 3.3 s ago, whatever was sent since


def test_a_look_at_the_status_does_not_renew(tmp_path):
    w = W(tmp_path)
    w.p.kill()
    os.makedirs(tmp_path / 'cmd')
    open(w.k, 'w').write('0')
    r = subprocess.run([sys.executable, R, 'nav-status'], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                       env={**os.environ, 'NAV_SPOOL': str(tmp_path), 'ROVER_MAP_NAV_LOCAL': '1'})
    assert json.loads(r.stdout)['state'] == 'idle' and open(w.k).read() == '0'


G = {'plan_id': 'p', 'stop_seq': 5, 'epoch': 7, 'sha256': 'a' * 64}


def guard(text, close=True):
    """start_guard() in a program of its own -> (exit code, JSON); 0 = let through."""
    p = subprocess.Popen([sys.executable, '-c', 'import json, sys; sys.argv = ["x"]; import rover_map as m; print(json.dumps(m.start_guard()))'],
                         cwd=os.path.dirname(R), stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    if text:
        p.stdin.write(text)
        p.stdin.flush()
    if close:
        p.stdin.close()
    r = json.loads(p.stdout.readline())
    return p.wait(5), r


def test_start_needs_all_four():
    assert guard(json.dumps(G)) == (0, G) and guard(json.dumps(G), close=False) == (0, G)
    for k in G:
        for bad in ({x: v for x, v in G.items() if x != k}, {**G, k: None}):
            c, r = guard(json.dumps(bad))
            assert (c, r['reason'], r['needs']) == (2, 'guard_missing', [k])
    for text, close in (('', True), ('{}', True), ('', False)):          # lost, empty, late
        c, r = guard(text, close)
        assert (c, r['ok'], r['reason']) == (2, False, 'guard_missing')
    assert guard(json.dumps({**G, 'epoch': True}))[0] == 2 and guard('x')[0] == 2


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


def test_the_lease_counts_from_the_answer_that_was_proved(w):
    w.beat('1:')
    t = time.monotonic()
    time.sleep(1.5)
    assert w.beat('2:1')[1] and abs(w.t - t) < 0.3


def test_numbers_only_count_up_also_after_many(w):
    w.beat('5:')
    for i in range(6, 70):
        w.beat(f'{i}:{i - 1}')
    assert w.beat('5:69') == ('5', False) and w.beat('69:69') == ('69', False) and w.beat('70:69') == ('70', True)


def test_an_answer_without_a_status_proves_nothing(w):
    s = os.path.join(os.path.dirname(w.k), 'status.json')
    os.rename(s, s + '.away')
    w.p.stdin.write('1:\n')
    assert json.loads(w.p.stdout.readline())['ok'] is False
    os.rename(s + '.away', s)
    assert w.beat('2:1') == ('2', False) and w.beat('3:2') == ('3', True)
