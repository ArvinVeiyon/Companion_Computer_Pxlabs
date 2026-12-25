"""record-start / record-stop with a purpose: what starts by itself, and what is refused before anyone drives. No rover needed."""
import json

import pytest
import rover_map as R


@pytest.fixture
def rec(monkeypatch, capsys):
    class X:
        alive, stage, calls, files = False, 'needs_test_drive', [], {}
        job = {'ok': True, 'running': True, 'stage': 'testing'}
        nav = 'db=1\njob=1\nwheels=1\n'

        def run(self, *a):
            with pytest.raises(SystemExit):
                R.main(list(a))
            return json.loads(capsys.readouterr().out.splitlines()[-1])
    x = X(); x.calls, x.files = [], {}

    def nav2(cmd, stdin=None, **kw):
        if stdin:
            x.files['purpose'] = stdin
        if 'purpose.json 2>' in cmd:
            return 0, x.files.get('purpose', '')
        if ' start ' in cmd or cmd.endswith(' stop'):
            x.alive = ' start ' in cmd
        return 0, x.nav
    st = lambda: dict(alive=x.alive, dir='/f/20261225_t1' if x.alive or x.files else None, pidfile=x.alive, size_gb=1, minutes=1, free_gb=20)  # noqa: E731
    monkeypatch.setattr(R, 'nav2', nav2); monkeypatch.setattr(R, 'recorder_state', st)
    monkeypatch.setattr(R, 'build_state', lambda: {'alive': False}); monkeypatch.setattr(R, 'topics', lambda s: ({}, []))
    monkeypatch.setattr(R, 'loc_job', lambda a: (x.calls.append(tuple(a)), (0, {'ok': True}))[1])
    monkeypatch.setattr(R, 'map_job', lambda *a, **k: (x.calls.append(a), (0, {'stage': x.stage} if a[0] == 'status' else x.job))[1])
    return x


def test_a_test_drive_is_judged_by_itself(rec):
    r = rec.run('record-start', 't1', '--purpose', 'test', '--map', 'm'); assert r['ok'] and (r['purpose'], r['map']) == ('test', 'm')
    r = rec.run('record-stop'); assert r['map_test']['stage'] == 'testing' and 'map_create' not in r
    assert ('test', '20261225_t1', 'm') in rec.calls and ('release',) not in rec.calls


def test_not_judged_gives_the_position_back(rec):
    rec.run('record-start', 't1', '--purpose', 'test', '--map', 'm'); rec.job = {'ok': False, 'reason': 'recording_too_short'}
    r = rec.run('record-stop'); assert r['ok'] and r['map_test']['reason'] == 'recording_too_short' and rec.calls[-1] == ('release',)


def test_a_mapping_drive_and_a_plain_one_as_before(rec):
    rec.nav = 'wheels=1\n'; rec.run('record-start', 'new', '--purpose', 'map'); r = rec.run('record-stop')
    assert 'map_create' in r and 'map_test' not in r and ('start', '20261225_t1', 'new') in rec.calls
    rec.files.clear(); rec.calls.clear(); rec.run('record-start', 'x'); r = rec.run('record-stop')
    assert not {'map_create', 'map_test'} & set(r) and rec.calls[-1] == ('release',)


def test_refused_before_the_drive(rec):
    for stage in (None, 'building', 'failed'):
        rec.stage = stage; r = rec.run('record-start', 't1', '--purpose', 'test', '--map', 'm')
        assert (r['reason'], r['stage']) == ('not_ready', stage)
    rec.stage, rec.nav = 'ready', 'db=1\n'; assert rec.run('record-start', 't1', '--purpose', 'test', '--map', 'm')['reason'] == 'no_wheel_data'
    rec.nav = 'wheels=1\n'; assert rec.run('record-start', 't1', '--purpose', 'test', '--map', 'm')['reason'] == 'unknown_map'
    assert not rec.alive
