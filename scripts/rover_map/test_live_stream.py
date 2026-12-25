"""`loc` and `position` in one live line never contradict each other (Codex review 2, point 1)."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_stream as L                                                                        # noqa: E402

LOC = {'phase': 'valid', 'reason': None, 'waiting_for': [], 'trying': None, 'map': 'A', 'sha256': 's', 'fits': [],
       'auto': True, 'guess': None, 'start_from': 'last_place'}
POS = {'state': 'valid', 'map': 'A', 'reference_id': 's', 'x': 1.0, 'y': 2.0, 'yaw': 0.0, 'drive_valid': True, 'reason': None}


def test_same_image_the_newer_position_decides():
    assert L.tie({**LOC, 'phase': 'lost'}, POS)['phase'] == 'valid'
    r = L.tie(LOC, {**POS, 'state': 'invalid', 'reason': 'position_jump'})
    assert (r['phase'], r['reason'], r['map']) == ('lost', 'position_jump', 'A')
    assert L.tie(LOC, {**POS, 'state': 'estimated'})['phase'] == 'estimated' and L.tie(LOC, POS) == LOC


def test_other_image_or_no_position_is_never_valid_and_shows_nothing():
    for pos in (None, {**POS, 'map': 'B'}, {**POS, 'reference_id': 't'}, {**POS, 'reference_id': None}):
        r = L.tie(LOC, pos)
        assert (r['phase'], r['trying'], r['map'], r['sha256']) == ('searching', 'A', None, None)
        shown = L.hide_unsettled(pos, r)
        assert not shown or (shown['x'] is None and not shown['drive_valid'])
    assert L.tie({**LOC, 'sha256': None}, {**POS, 'reference_id': None})['phase'] == 'searching'


def test_phases_without_a_position_are_left_alone():
    for p in ('searching', 'no_map_match', 'waiting_sensors', 'not_running'):
        assert L.tie({**LOC, 'phase': p}, POS)['phase'] == p


def test_words_from_before_a_reboot_are_not_used(tmp_path):
    L.AUTO = str(tmp_path / 'auto.json')
    for boot, auto in ((L.boot(), True), ('before', False), (None, False)):
        json.dump({**LOC, 't': time.time(), 'boot': boot}, open(L.AUTO, 'w'))
        r = L.loc_line(POS)
        assert r['auto'] is auto and r['phase'] == 'valid' and set(r) == set(L.LOC_KEYS)


def test_position_hidden_for_want_of_wheels_is_not_called_valid(tmp_path):
    L.AUTO = str(tmp_path / 'auto.json')
    json.dump({**LOC, 't': time.time(), 'boot': L.boot()}, open(L.AUTO, 'w'))
    raw = {**POS, 'odom': [0.0, 0.0, 0.0], 'stamp': 10.0}
    loc, pos = L.agreed(raw, None)
    assert (loc['phase'], loc['reason'], pos['state'], pos['x']) == ('lost', 'not_synchronised', 'invalid', None)
    loc, pos = L.agreed(raw, (0.5, 0.0, 0.0))
    assert (loc['phase'], pos['state'], pos['x']) == ('valid', 'valid', 1.5)
    loc, pos = L.agreed(None, (0.5, 0.0, 0.0))
    assert loc['phase'] == 'searching' and pos is None
