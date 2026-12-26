#!/usr/bin/env python3
"""rover-map — the companion command G-Control calls for indoor mapping. ONE JSON line on stdout.

    /home/roz/bin/rover-map record-start <label>   start a MAPPING bag on ROZ-NAV2
                 [--purpose map | --purpose test --map <map>]   map: its map is built by itself after record-stop
                                                   test: a drive to check <map>; refused without wheel data
    /home/roz/bin/rover-map record-status [--fast] recording? size, minutes, per-topic rates
                                                   (--fast: no rates, topics/dead = null)
    /home/roz/bin/rover-map record-stop            stop it (idempotent)
    /home/roz/bin/rover-map list [--all]           G-Control's maps on ROZ-NAV2 (--all: every .db)
    /home/roz/bin/rover-map map-get <map>          2D grid -> ~/map_export/<map>/<map>.png + .yaml
    /home/roz/bin/rover-map live                   NDJSON stream, 5 Hz: /odom pose + /scan_lidar, until killed
    /home/roz/bin/rover-map loc-start <map>        find + show the rover on that saved map, WITHOUT AutoNav (`live` -> position)
    /home/roz/bin/rover-map loc-stop | loc-status   off until the next boot (idempotent) | running, map, state, reason, phase
                                                   (it starts by itself: ros2_ws/tools/loc_auto.py on ROZ-NAV2)
    /home/roz/bin/rover-map loc-here <map> <x> <y> <yaw>   the operator says where the rover stands (within ~30 cm, 20 deg)
    /home/roz/bin/rover-map map-create <bag> <map>  recording -> cleaned map, by itself (also: retry a failed one)
    /home/roz/bin/rover-map map-test <bag> <map>   judge a test drive (by itself after record-stop --purpose test)
    /home/roz/bin/rover-map map-create-status [<map>] | map-create-stop     (ros2_ws/tools/map_job.py on ROZ-NAV2)
    /home/roz/bin/rover-map zones-get <map> | zones-put <map>   no-go zones: JSON on stdin (ros2_ws/tools/map_zones.py)
    /home/roz/bin/rover-map pass-rule [<percent>]  show / set how much an optional test drive must recognise (50-100)
    /home/roz/bin/rover-map map-accept <map>       the operator's yes, {"sha256"} on stdin; only for a map that is `ready`
    /home/roz/bin/rover-map build-start <bag> <map>  offline map build of a recorded bag, in the background
    /home/roz/bin/rover-map build-status           stage, progress, eta, log tail
    /home/roz/bin/rover-map build-stop             end playback early -> partial map is saved
    /home/roz/bin/rover-map places-get <map>       named places on that map (empty list if none)
    /home/roz/bin/rover-map places-put <map>       replace them: places JSON on stdin, written atomically
    /home/roz/bin/rover-map missions-get <map>     saved missions on that map (empty list if none)
    /home/roz/bin/rover-map missions-put <map>     replace them: missions JSON on stdin, written atomically
    /home/roz/bin/rover-map plan-preview <map>     path to a goal WITHOUT driving; {"goal":{x,y,yaw}} or {"place":id} on stdin
    /home/roz/bin/rover-map goto-load <map>        store + validate ONE goal (same stdin); NEVER drives, works disarmed
    /home/roz/bin/rover-map mission-load <map>     {"mission":id} or {"steps":[{place|x,y,yaw?,wait_s}]}; NEVER drives
    /home/roz/bin/rover-map nav-floor              {"plan_id", "on_floor": true} on stdin: the operator says Terra stands on the floor, for
                                                   this loaded goal, disarmed. Needed before AutoNav can be armed indoors (nav-status `bridge`)
    /home/roz/bin/rover-map nav-start              drive the loaded plan: needs PX4 armed AND in AutoNav AND position OK
                                                   stdin {"plan_id","stop_seq","epoch","sha256"} = START GUARD, all four needed
                                                   (refused stale_start / plan_changed if a stop or a new plan came since)
                                                   (while a goto runs: a new goto-load + nav-start re-targets, no stop)
    /home/roz/bin/rover-map nav-status             state, reason, goal, progress. Only a look: it does not keep the rover driving
    /home/roz/bin/rover-map nav-watch              the keep-alive: one '<hb>:<ack>' line on stdin -> one nav-status JSON line
                                                   (backlog drained); no line for 2 s / EOF -> ends (then link_lost at 5 s)
    /home/roz/bin/rover-map nav-stop               stop now, KEEP the job: nav-start continues it (idempotent)
    /home/roz/bin/rover-map nav-cancel             end the job now and drop it (idempotent)

Contract: ~/pxlabs_docs/codex/outbox/2026-12-23_rover_map_contract.md (written for WSL Claude).
Runs on the COMPANION (G-Control's SSH target). Camera + D500 live on ROZ-NAV2 (10.10.10.11), so
the recorder (ros2_ws/tools/field_record.sh --images) runs THERE, over the internal link.
⛔ Never commands the rover and never writes a parameter. Recording needs the operator's
explicit confirmation -- G-Control asks before calling record-start.
Exit: 0 done (see "ok") · 1 refused / failed · 2 usage · 3 ROZ-NAV2 unreachable.
Navigation (plan-preview / goto-load / mission-load / nav-*): rover_nav_manager on ROZ-NAV2 (ros2_ws), reached through its
file spool by nav_spool.py over SSH. START-SEQUENCE RULE (Vinoth 12-24): arming or entering AutoNav never
drives -- only nav-start does, and only with PX4 already armed in AutoNav. nav-status is the link
keep-alive (no poll for 5 s => the rover holds).
"""
import hashlib
import shlex
import json
import os
import re
import select
import signal
import subprocess
import sys
import time

NAV2 = 'roz@10.10.10.11'
FIELD = '~/rover_data/field'
RECORD = '~/ros2_ws/tools/field_record.sh'
# MUST topics of `field_record.sh --images`, with rates measured live on ROZ-NAV2 2026-12-23.
EXPECTED_HZ = {
    '/scan': 31.0, '/scan_lidar': 10.8, '/odom': 50.8, '/camera/accel/sample': 203.4,
    '/camera/color/image_raw/compressed': 30.8, '/camera/depth/image_raw': 30.8,
    '/fmu/out/esc_status': 50.0,                 # 0 while the ESCs are unpowered
    '/fmu/out/vehicle_status_v1': 1.8,
    '/fmu/out/manual_control_setpoint': None,    # only while the RC transmitter is ON
}
LABEL = re.compile(r'^[A-Za-z0-9_-]{1,40}$')
BAG_NAME = re.compile(r'^[A-Za-z0-9_-]{1,80}$')   # a folder name under FIELD, never a path
TOPIC_LINE = re.compile(r'^\s*(OK|DEAD|UNKNOWN)\s+(\S+)\s+([\d.]+|-) +Hz')
# Offline map build (ros2_ws/tools/lidar_map_build.sh) on ROZ-NAV2. Job files live in MAPS:
# .build.pid (the script) · .build.meta (JSON) · .build.log (its stdout, each line "<unix_s> text")
# · .build.stopped (build-stop was called). The rtabmap output itself goes to <map>.log.
MAPS = '~/rover_data/maps'
BUILD = '~/ros2_ws/tools/lidar_map_build.sh'
BUILD_RATE = 0.3                 # bag playback rate (setup_manual E2) => build ≈ 3.3 × drive time
BUILD_OVERHEAD_S = 40            # 15 s rtabmap start + 10 s drain + save
# Maps G-Control lists by default: one name per line; build-start appends, seeded with house_map_v4.
REGISTRY_FILE = '/home/roz/rover_data/maps/.gcontrol_maps'
# reloc_check PASS rule, the OPERATOR'S (Vinoth 2026-12-24): on visicp, EVERY relocalization bag has
# accepted/total >= 0.80 (0.95 until 12-25) AFTER the first fix, with >= 100 frames there, and the live rules
# never lost the position on the way (position_jumps, stored by map_job.py). No fix = fail; the map's own bag
# never counts. Since 12-25 it only WARNS: the operator's yes (operator_accepted_utc) is enough. Results: tools/map_eval.sh -> tools/map_result.py -> <map>.reloc.json.
RELOC_MIN_PERCENT = 80           # default; set from G-Control with pass-rule (kept on ROZ-NAV2 by map_job.py rule)
RELOC_MIN_FRAMES = 100
EXPORT = os.path.expanduser('~/map_export')      # map-get output, on the COMPANION (G-Control scp's it)
# Named places (WSL 12-24 request A): MAPS/<map>.places.json on ROZ-NAV2, next to the .db. Map frame of
# the map-get YAML, metres / rad. sha256 = the map image G-Control placed them on, stored as given.
PLACES_MAX = 500
PLACES_MAX_BYTES = 256 * 1024
# Missions (WSL 12-24): MAPS/<map>.missions.json, same store rules. A step names a place id of THAT map;
# missions-put refuses ids not in <map>.places.json, so mission-load never meets a dangling place.
MISSIONS_MAX = 200
MISSION_STEPS_MAX = 100
WAIT_MAX_S = 600


def out(code, **kw):
    print(json.dumps(kw, separators=(',', ':')))
    sys.exit(code)


def behind(cmd):
    """The same command, but the position and Nav2 go first. Linux gives every login session as much computing time as the
    WHOLE user service that holds RTAB-Map and Nav2; `nice` does not count across that border. A burst of status questions made
    one mapping step last up to 4 s and the position was lost (2026-12-26). In background.slice (weight 30 to 100): 1.2 s at most.
    Only for questions and views. Never for stop, cancel, start or a recording: those need their full share."""
    return ('export XDG_RUNTIME_DIR=/run/user/$(id -u); if [ -S $XDG_RUNTIME_DIR/systemd/private ]; then '
            f'exec systemd-run --user --scope --quiet --collect --slice=background.slice bash -c {shlex.quote(cmd)}; '
            f'else exec bash -c {shlex.quote(cmd)}; fi')


def nav2(cmd, timeout=40, stdin=None, back=False):
    """Run a command on ROZ-NAV2. -> (rc, stdout+stderr). Unreachable => exit 3. back: see behind()."""
    if back:
        cmd = behind(cmd)
    try:
        p = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5', NAV2, cmd],
                           input=stdin, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        out(3, ok=False, error=f'ROZ-NAV2 command timed out after {timeout} s')
    if p.returncode == 255:
        out(3, ok=False, error='ROZ-NAV2 unreachable: ' + (p.stderr.strip().splitlines() or ['ssh failed'])[-1])
    return p.returncode, p.stdout + p.stderr


def topics(text):
    # UNKNOWN (found late, no fair measurement) -> null and NOT in dead (WSL 12-23: false red rows)
    t = {m.group(2): None if m.group(1) == 'UNKNOWN' else float(m.group(3))
         for m in map(TOPIC_LINE.match, text.splitlines()) if m}
    dead = sorted(k for k, v in t.items() if v is not None and v <= 0.5)
    return t, dead


def recorder_state():
    """What ROZ-NAV2 says about the recorder, independent of field_record's own wording."""
    _, s = nav2(f'd=$(cat {FIELD}/.recorder.dir 2>/dev/null); p=$(cat {FIELD}/.recorder.pid 2>/dev/null); '
                f'alive=0; [ -n "$p" ] && kill -0 "$p" 2>/dev/null && alive=1; '
                f'echo "dir=$d"; echo "pidfile=$([ -n "$p" ] && echo 1 || echo 0)"; echo "alive=$alive"; '
                f'[ -n "$d" ] && echo "bytes=$(du -sb "$d" 2>/dev/null | cut -f1)"; '
                f'[ -n "$d" ] && echo "started=$(sed -n "s/^started \\([^ ]*\\).*/\\1/p" "$d/meta.txt" 2>/dev/null)"; '
                f'echo "free=$(df -B1 --output=avail $HOME | tail -1 | tr -d " ")"', back=True)
    kv = dict(l.split('=', 1) for l in s.splitlines() if '=' in l)
    started = kv.get('started') or None
    minutes = None
    if started:
        p = subprocess.run(['date', '-d', started, '+%s'], capture_output=True, text=True)
        if p.returncode == 0:
            minutes = round((time.time() - int(p.stdout)) / 60.0, 1)
    return {'dir': kv.get('dir') or None, 'pidfile': kv.get('pidfile') == '1', 'alive': kv.get('alive') == '1',
            'size_gb': round(int(kv['bytes']) / 1e9, 2) if kv.get('bytes', '').isdigit() else None,
            'minutes': minutes, 'free_gb': round(int(kv['free']) / 1e9, 1) if kv.get('free', '').isdigit() else None}


def reloc_report(r, source, db_size=None, percent=RELOC_MIN_PERCENT):
    """Maps-list reloc_check from <map>.reloc.json and <map>.source.json (the bag that built it). Judged
    HERE so the rule can change without re-running. passed: True / False / None = not judged (old result
    format, or the map file changed since)."""
    if not r:
        return None
    built = (source or {}).get('bag')
    out = {'passed': None, 'test_bag': r.get('test_bag'), 'accepted': r.get('accepted'), 'total': r.get('total'),
           'median_err_m': r.get('median_err_m'), 'checked_utc': r.get('checked_utc'), 'rejected': r.get('rejected'),
           'mode': r.get('mode'), 'own_bag': (r.get('test_bag') == built) if built else None,
           'criterion': f'each test bag: accepted/total >= {percent} % after the first fix, '
                        f'>= {RELOC_MIN_FRAMES} frames, position never lost',
           'operator_accepted_utc': r.get('operator_accepted_utc'), 'runs': []}
    if not isinstance(r.get('runs'), list):
        if out['own_bag']:
            out['passed'] = False                # the map's own bag is not an honest test (§17-18)
        return out
    runs = [x for x in r['runs'] if x.get('test_bag') != built]
    out['runs'] = runs
    out['own_bag'] = bool(r['runs']) and not runs
    out['accepted'] = sum(x.get('accepted') or 0 for x in runs)
    out['total'] = sum(x.get('total') or 0 for x in runs)
    out['test_bag'] = ', '.join(str(x.get('test_bag')) for x in runs) or None
    if db_size is not None and r.get('db_size') != db_size:
        out['stale'] = True                      # rebuilt since: says nothing about this file
    else:
        out['passed'] = None if not runs and not out['own_bag'] else r.get('mode') == 'visicp' and bool(runs) and all(
            (x.get('total') or 0) >= RELOC_MIN_FRAMES and
            100 * (x.get('accepted') or 0) >= percent * x['total'] and
            not x.get('position_jumps') for x in runs)
    return out


def build_state():
    """The build job as ROZ-NAV2 sees it: pid alive? bag play still running? meta + log lines."""
    _, s = nav2(f'M={MAPS}; p=$(cat $M/.build.pid 2>/dev/null); alive=0; play=0; '
                f'[ -n "$p" ] && kill -0 "$p" 2>/dev/null && alive=1; '
                f'[ $alive = 1 ] && pgrep -P "$p" -f "bag play" >/dev/null && play=1; '
                f'echo "pidfile=$([ -n "$p" ] && echo 1 || echo 0)"; echo "alive=$alive"; echo "play=$play"; '
                f'echo "stopped=$([ -e $M/.build.stopped ] && echo 1 || echo 0)"; '
                f'echo "meta=$(cat $M/.build.meta 2>/dev/null)"; echo ---LOG; tail -n 40 $M/.build.log 2>/dev/null')
    head, _, log = s.partition('---LOG\n')
    kv = dict(l.split('=', 1) for l in head.splitlines() if '=' in l)
    try:
        meta = json.loads(kv.get('meta') or 'null')
    except ValueError:
        meta = None
    lines = []
    for l in log.splitlines():
        t, _, text = l.partition(' ')
        if t.isdigit():
            lines.append((int(t), text))
    return {'pidfile': kv.get('pidfile') == '1', 'alive': kv.get('alive') == '1', 'play': kv.get('play') == '1',
            'stopped': kv.get('stopped') == '1', 'meta': meta, 'lines': lines}


def build_report(b):
    """build-status JSON from build_state(). stage: starting | playing | saving | done | stopped |
    refused | died | null (no build ever)."""
    meta = b['meta'] or {}
    texts = [t for _, t in b['lines']]
    t_play = next((t for t, x in b['lines'] if x.startswith('playing ')), None)
    result = next((x for x in reversed(texts) if ': nodes ' in x), None)
    refused = next((x for x in texts if x.startswith('REFUSED')), None)
    expected = (meta.get('bag_duration_s') or 0) / BUILD_RATE
    progress = eta = None
    died = False
    if b['alive']:
        if t_play is None:
            stage, progress, eta = 'starting', 0.0, round(expected + BUILD_OVERHEAD_S)
        elif b['play']:
            stage = 'playing'
            done = time.time() - t_play
            progress = round(min(0.99, done / expected), 3) if expected else None
            eta = round(max(0.0, expected - done) + BUILD_OVERHEAD_S - 15) if expected else None
        else:
            stage, progress = 'saving', 0.99    # rtabmap drains and writes the db: seconds to ~2.5 min
    elif not b['pidfile'] and not meta:
        stage = None
    elif result:
        stage, progress, eta = 'done', 1.0, 0
    elif refused:
        stage = 'refused'
    elif b['stopped']:
        stage = 'stopped'                       # stopped before playback began: no map
    else:
        stage, died = 'died', True
    m = re.search(r': nodes (\d+)', result or '')
    return dict(ok=not died and stage != 'refused', building=b['alive'], died=died, stage=stage,
                progress=progress, eta_s=eta, map_name=meta.get('map_name'), bag=meta.get('bag'),
                started_utc=meta.get('started_utc'), stopped=b['stopped'],
                nodes=int(m.group(1)) if m else None,   # 0 on a 'done' build = EMPTY map, don't offer it
                result=result or refused, log_tail=texts[-8:])


def map_job(*args, timeout=60, stdin=None, tool='map_job'):
    """ros2_ws/tools/map_job.py (or map_zones.py) on ROZ-NAV2 -> (exit code, its JSON line)."""
    rc, s = nav2('source /opt/ros/jazzy/setup.bash; source ~/ros2_ws/install/setup.bash; '
                 f'python3 ~/ros2_ws/tools/{tool}.py ' + ' '.join(map(shlex.quote, args)), timeout=timeout, stdin=stdin,
                 back=args[0] in ('status', 'stages'))
    for line in reversed(s.splitlines()):
        if line.startswith('{'):
            return rc, json.loads(line)
    out(1, ok=False, error=f'{tool} gave no answer', detail=s.strip().splitlines()[-4:])


def purpose_of(bag_dir):
    """What record-start was told about this recording: {'purpose', 'map'}, both None if nothing."""
    none = {'purpose': None, 'map': None}
    if not bag_dir:
        return none
    _, s = nav2(f'cat {shlex.quote(bag_dir)}/purpose.json 2>/dev/null')
    try:
        return {k: json.loads(s)[k] for k in none}
    except (ValueError, KeyError, TypeError):
        return none


def finite(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e6


def check_places(doc, name):
    """-> error string, or None if doc is a valid places document for map `name`."""
    if not isinstance(doc, dict) or doc.get('map') != name:
        return f'"map" must be {name!r}'
    if not (doc.get('sha256') is None or isinstance(doc.get('sha256'), str)):
        return '"sha256" must be a string or null'
    places = doc.get('places')
    if not isinstance(places, list) or len(places) > PLACES_MAX:
        return f'"places" must be a list of at most {PLACES_MAX}'
    ids = set()
    for i, pl in enumerate(places):
        if not isinstance(pl, dict):
            return f'places[{i}] is not an object'
        if not isinstance(pl.get('id'), str) or not pl['id'] or pl['id'] in ids:
            return f'places[{i}].id must be a non-empty, unique string'
        ids.add(pl['id'])
        if not isinstance(pl.get('name'), str) or not pl['name'].strip():
            return f'places[{i}].name must be a non-empty string'
        if not (finite(pl.get('x')) and finite(pl.get('y'))):
            return f'places[{i}].x/y must be finite numbers (m)'
        if not (pl.get('yaw') is None or (finite(pl['yaw']) and abs(pl['yaw']) <= 7)):
            return f'places[{i}].yaw must be a number (rad) or null'
    return None


def check_missions(doc, name, place_ids):
    """-> error string, or None if doc is a valid missions document for map `name`."""
    if not isinstance(doc, dict) or doc.get('map') != name:
        return f'"map" must be {name!r}'
    missions = doc.get('missions')
    if not isinstance(missions, list) or len(missions) > MISSIONS_MAX:
        return f'"missions" must be a list of at most {MISSIONS_MAX}'
    ids = set()
    for i, m in enumerate(missions):
        if not isinstance(m, dict):
            return f'missions[{i}] is not an object'
        if not isinstance(m.get('id'), str) or not m['id'] or m['id'] in ids:
            return f'missions[{i}].id must be a non-empty, unique string'
        ids.add(m['id'])
        if not isinstance(m.get('name'), str) or not m['name'].strip():
            return f'missions[{i}].name must be a non-empty string'
        steps = m.get('steps')
        if not isinstance(steps, list) or not 1 <= len(steps) <= MISSION_STEPS_MAX:
            return f'missions[{i}].steps must be a list of 1-{MISSION_STEPS_MAX}'
        for j, st in enumerate(steps):
            if not isinstance(st, dict) or not isinstance(st.get('place'), str):
                return f'missions[{i}].steps[{j}].place must be a place id (string)'
            if st['place'] not in place_ids:
                return f'missions[{i}].steps[{j}].place {st["place"]!r} is not a place on {name} (places-get)'
            if not (finite(st.get('wait_s')) and 0 <= st['wait_s'] <= WAIT_MAX_S):
                return f'missions[{i}].steps[{j}].wait_s must be 0-{WAIT_MAX_S} s'
    return None


def store_get(name, kind, empty):
    """<map>.<kind>.json from ROZ-NAV2 -> dict, or `empty` if none yet. Unknown map => exit 1."""
    rc, s = nav2(f'[ -e {MAPS}/{name}.db ] || {{ echo nomap; exit 0; }}; cat {MAPS}/{name}.{kind}.json 2>/dev/null || echo none')
    if s.strip() == 'nomap':
        out(1, ok=False, error=f'no map {name!r}')
    if s.strip() == 'none':
        return empty
    try:
        return json.loads(s)
    except ValueError:
        out(1, ok=False, error=f'{name}.{kind}.json on ROZ-NAV2 is not valid JSON')


def store_put(name, kind, doc):
    # temp file in the same folder + mv = atomic: a reader sees the old file or the new one, never half
    rc, s = nav2(f'[ -e {MAPS}/{name}.db ] || {{ echo nomap; exit 0; }}; '
                 f't=$(mktemp {MAPS}/.{name}.{kind}.XXXXXX) && cat > "$t" && chmod 644 "$t" && '
                 f'mv -f "$t" {MAPS}/{name}.{kind}.json && echo written', stdin=json.dumps(doc, indent=1))
    if s.strip() == 'nomap':
        out(1, ok=False, error=f'no map {name!r}')
    if rc != 0 or s.strip() != 'written':
        out(1, ok=False, error='write on ROZ-NAV2 failed', detail=s.strip().splitlines()[-3:])


def nav(args, timeout=20):
    """Run nav_spool.py on ROZ-NAV2 (fed over stdin, nothing deployed) -> its JSON. Manager down => exit 1."""
    path = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'nav_spool.py')
    if os.environ.get('ROVER_MAP_NAV_LOCAL') == '1':      # desk test hook: offline manager on THIS host
        p = subprocess.run(['python3', path] + args, capture_output=True, text=True, timeout=timeout)
        rc, s = p.returncode, p.stdout + p.stderr
    else:
        rc, s = nav2('python3 - ' + ' '.join(shlex.quote(a) for a in args), timeout=timeout,
                     stdin=open(path).read())
    try:
        r = json.loads(s.strip().splitlines()[-1])
    except (ValueError, IndexError):
        out(1, ok=False, error='no answer from nav_spool', detail=s.strip().splitlines()[-3:])
    if rc == 4:
        out(1, **r)
    return r


# nav-watch (WSL 12-24): ONE session replaces a nav-status process per heartbeat. Runs on ROZ-NAV2 via
# `python3 -c`, so our stdin (G-Control's heartbeat lines) flows straight to it. Each heartbeat (a backlog is
# drained, so a dead G-Control cannot keep the rover alive) = renew the keep-alive + one status line, same JSON as
# nav-status. No line for 2 s, or EOF => exit, and the manager's 5 s link_lost hold follows. Raw fd reads, no
# buffered readline: select() cannot see lines already sitting in a Python buffer.
# Beat '<hb>:<ack>' (WSL 12-25): ack = the newest answer G-Control has received on this connection. The keep-alive is renewed
# only if that answer left here less than 3 s ago: a beat held up on the link proves nothing about now. '<hb>' alone, '<hb>:'
# and a number used twice are answered and renew nothing (Codex 12-25, F1). The lease
# counts from when the proved answer left here, so link dead -> hold is 5 s at most.
WATCH_PY = r'''
import json, os, re, select, sys, time
spool = os.path.expanduser(os.environ.get('NAV_SPOOL', '~/.nav_manager'))
fd, tail, sent, last = sys.stdin.fileno(), b'', {}, -1
def emit(o):
    sys.stdout.write(json.dumps(o, separators=(',', ':')) + '\n'); sys.stdout.flush()
while True:
    if not select.select([fd], [], [], 2.0)[0]:
        break
    data = os.read(fd, 65536)
    if not data:
        break
    eof = False
    while select.select([fd], [], [], 0)[0]:
        more = os.read(fd, 65536)
        if not more:
            eof = True                  # answer the heartbeats already here, then stop
            break
        data += more
    data = tail + data
    tail = data[data.rfind(b'\n') + 1:][-64:]      # an unfinished line waits for its rest
    if b'\n' not in data:
        if eof:
            break
        continue
    # the newest complete beat line, given back so that a late status cannot pass as a fresh one (WSL 12-25)
    beat = data[:data.rfind(b'\n')].split(b'\n')[-1]
    beat = beat.decode('ascii', 'replace').strip()
    num, _, ack = beat.partition(':')
    hb = ''.join(c for c in num if c in '0123456789')[:12]
    up = hb != '' and int(hb) > last                # numbers only count up: one used again proves nothing
    fresh = up and re.fullmatch('[0-9]{1,12}:[0-9]{1,12}', beat) is not None and time.monotonic() - sent.get(ack, -1e9) < 3.0
    last = max(last, int(hb or -1))
    try:
        if fresh:
            k = os.path.join(spool, 'keepalive')     # when the proved answer left, not now
            open(k + '.tmp', 'w').write('%.3f' % sent[ack]); os.replace(k + '.tmp', k)
        st = json.load(open(os.path.join(spool, 'status.json')))
        age = time.time() - st.get('stamp_utc', 0)
        good = age <= 3
        emit({'ok': True, **st, 'age_s': round(max(0.0, age), 2), 'hb': hb} if good else
             {'ok': False, 'error': 'nav manager not running (status %.0f s old)' % age, 'hb': hb})
    except (OSError, ValueError):
        good = False
        emit({'ok': False, 'error': 'nav manager not running (no spool/status)', 'hb': hb})
    if up and good:
        sent[hb] = time.monotonic()
        while len(sent) > 50:
            del sent[next(iter(sent))]
    if eof:
        break
'''


def start_guard():
    """nav-start's stdin: {"plan_id": str, "stop_seq": int, "epoch": int, "sha256": str}, ALL FOUR needed (Codex 12-25, F2:
    a Start whose stdin came late or got lost used to run unguarded). A client that never closes stdin must not hang us: read until EOF, at most
    1 s, at most 4 KB."""
    need = ['plan_id', 'stop_seq', 'epoch', 'sha256']
    if sys.stdin is None or sys.stdin.isatty():
        out(2, ok=False, error='refused', reason='guard_missing', needs=need)
    fd, buf, end = sys.stdin.fileno(), b'', time.monotonic() + 1.0
    while len(buf) <= 4096:
        left = end - time.monotonic()
        if left <= 0 or not select.select([fd], [], [], left)[0]:
            break
        chunk = os.read(fd, 4097 - len(buf))
        if not chunk:
            break
        buf += chunk
    if len(buf) > 4096:
        out(2, ok=False, error='nav-start stdin > 4 KB')
    if not buf.strip():
        out(2, ok=False, error='refused', reason='guard_missing', needs=need)
    try:
        g = json.loads(buf)
    except ValueError as e:
        out(2, ok=False, error=f'nav-start stdin is not JSON: {e}')
    if not isinstance(g, dict) or set(g) - {'plan_id', 'stop_seq', 'epoch', 'sha256'}:
        out(2, ok=False, error='nav-start stdin: a JSON object with only plan_id, stop_seq, epoch, sha256')
    if any(g.get(k) is None for k in need):
        out(2, ok=False, error='refused', reason='guard_missing', needs=[k for k in need if g.get(k) is None])
    pid, seq = g['plan_id'], g['stop_seq']
    if not (isinstance(pid, str) and 1 <= len(pid) <= 64):
        out(2, ok=False, error='plan_id must be a string of 1-64 chars')
    if not isinstance(seq, int) or isinstance(seq, bool):
        out(2, ok=False, error='stop_seq must be an integer')
    if not isinstance(g['epoch'], int) or isinstance(g['epoch'], bool):
        out(2, ok=False, error='epoch must be an integer')
    if not (isinstance(g['sha256'], str) and re.fullmatch('[0-9a-f]{64}', g['sha256'])):
        out(2, ok=False, error='sha256 must be 64 hex digits')
    return g


def nav_goal(name, req, places):
    """{"goal":{x,y,yaw}} or {"place":id} -> {'x','y','yaw','place'} in map metres, or exit 2."""
    if isinstance(req.get('place'), str):
        p = places.get(req['place'])
        if not p:
            out(2, ok=False, error=f'place {req["place"]!r} is not on {name} (places-get)')
        return {'x': p['x'], 'y': p['y'], 'yaw': p.get('yaw'), 'place': p['id']}
    g = req.get('goal')
    if not isinstance(g, dict) or not (finite(g.get('x')) and finite(g.get('y'))) or \
            not (g.get('yaw') is None or finite(g['yaw'])):
        out(2, ok=False, error='need {"goal":{"x","y","yaw"|null}} (map metres, rad) or {"place":"<id>"}')
    return {'x': g['x'], 'y': g['y'], 'yaw': g.get('yaw'), 'place': None}


def nav_preflight(name, need_places):
    """Companion-side start checks (Vinoth 12-24): the manager runs on THIS map, places were marked on
    THIS map image, no recording / map build. -> places by id."""
    st = nav(['status'])
    if st.get('map') != name:
        out(1, ok=False, error='refused', reason='wrong_map',
            detail=f'navigation is running on {st.get("map")!r}, not {name!r}')
    places = {}
    if need_places:
        doc = store_get(name, 'places', {'places': [], 'sha256': None})
        try:
            map_sha = json.load(open(os.path.join(EXPORT, name, 'meta.json')))['result']['sha256']
        except (OSError, ValueError, KeyError):
            out(1, ok=False, error='refused', reason='map_not_exported', detail=f'run map-get {name} first')
        if doc.get('sha256') != map_sha:
            out(1, ok=False, error='refused', reason='places_map_mismatch',
                detail='places were marked on a different image of this map -- re-check them in G-Control')
        places = {p['id']: p for p in doc.get('places', [])}
    return places


def loc_job(args):
    """Run ros2_ws/tools/loc_job.py on ROZ-NAV2 (loc_auto.py there uses the same file) -> (rc, its JSON)."""
    rc, s = nav2('source /opt/ros/jazzy/setup.bash; source ~/ros2_ws/install/setup.bash; '
                 'python3 ~/ros2_ws/tools/loc_job.py ' + ' '.join(args), timeout=75, back=args[0] == 'status')
    try:
        return rc, json.loads(s.strip().splitlines()[-1])
    except (ValueError, IndexError):
        out(1, ok=False, error='no answer from loc_job', detail=s.strip().splitlines()[-3:])


def main(argv):
    if not argv:
        out(2, ok=False, error='usage: rover-map record-start <label> | record-status | record-stop | list [--all] | map-get <map> | live | loc-start <map> | loc-stop | loc-status | build-start <bag> <map> | build-status | build-stop | places-get|missions-get <map> | places-put|missions-put <map> < json')
    cmd = argv[0]
    if cmd == 'record-start':
        opt = argv[2:]
        what = {'purpose': opt[1] if len(opt) > 1 and opt[0] == '--purpose' else None,
                'map': opt[3] if len(opt) > 3 and opt[2] == '--map' else None}
        if len(argv) < 2 or not LABEL.match(argv[1]) or (len(opt), what['purpose']) not in ((0, None), (2, 'map'), (4, 'test')) \
                or (len(opt) == 4 and not (what['map'] and LABEL.match(what['map']))):
            out(2, ok=False, error='record-start <label> [--purpose map | --purpose test --map <map>], names 1-40 of [A-Za-z0-9_-]')
        if what['purpose'] == 'map':
            what['map'] = argv[1]
        st = recorder_state()
        if st['alive']:
            out(1, ok=False, error='already recording', dir=st['dir'])
        if build_state()['alive']:
            out(1, ok=False, error='a map build or a test-drive check is running', reason='build_running')
        if what['purpose']:                             # refused before anyone drives for nothing
            _, s = nav2(f"[ -e {MAPS}/{what['map']}.db ] && echo db=1; [ -e {MAPS}/{what['map']}.job.json ] && echo job=1; "
                        'source /opt/ros/jazzy/setup.bash; timeout 8 ros2 topic echo --once --no-daemon /odom nav_msgs/msg/Odometry '
                        '>/dev/null 2>&1 && echo wheels=1')
            if what['purpose'] == 'map' and ('db=1' in s or 'job=1' in s):
                out(1, ok=False, error='refused', reason='map_exists', map=what['map'])
            if what['purpose'] == 'test' and 'db=1' not in s:
                out(1, ok=False, error='refused', reason='unknown_map', map=what['map'])
            if what['purpose'] == 'test':               # only a finished map of map-create can be judged
                r = map_job('status', what['map'])[1]
                if r.get('stage') not in ('needs_zones', 'needs_test_drive', 'ready', 'accepted'):
                    out(1, ok=False, error='refused', reason='not_ready', map=what['map'], stage=r.get('stage'))
            if 'wheels=1' not in s:                     # the ESCs sleep after power-on until the rover is pushed
                out(1, ok=False, error='refused', reason='no_wheel_data')
        room = loc_job(['hold', 'recording'])[1]        # the live position pauses, and comes back after the recording
        if not room.get('ok'):
            loc_job(['release'])
            out(1, ok=False, error='the position display does not stop', detail=room.get('reason'))
        rc, s = nav2(f'{RECORD} start {argv[1]} --images', timeout=60)
        t, dead = topics(s)
        st = recorder_state()
        if rc != 0 or not st['alive']:
            loc_job(['release'])
            out(1, ok=False, error='recorder did not start', detail=s.strip().splitlines()[-5:])
        if what['purpose']:
            nav2(f"cat > {shlex.quote(st['dir'])}/purpose.json", stdin=json.dumps(what))
        out(0, ok=True, recording=True, dir=st['dir'], free_gb=st['free_gb'], topics=t, dead=dead,
            expected_hz=EXPECTED_HZ, **what)
    if cmd == 'record-status':
        if argv[1:] not in ([], ['--fast']):
            out(2, ok=False, error='record-status takes only --fast')
        fast = argv[1:] == ['--fast']                   # one SSH hop, no rate measurement (~0.4 s)
        st = recorder_state()
        t, dead = (None, None) if fast else ({}, [])    # None = not measured
        if st['alive'] and not fast:
            _, s = nav2(f'{RECORD} status', timeout=40)
            t, dead = topics(s)
        died = st['pidfile'] and not st['alive']        # pid file left behind = it did not stop cleanly
        # dir = the ACTIVE recording; otherwise last_dir (the recorder keeps its last folder)
        where = {'dir': st['dir']} if st['alive'] else {'dir': None, 'last_dir': st['dir']}
        out(0, ok=not died, recording=st['alive'], died=died, **where,
            size_gb=st['size_gb'] if st['alive'] or died else None,
            minutes=st['minutes'] if st['alive'] else None, free_gb=st['free_gb'],
            topics=t, dead=dead, expected_hz=EXPECTED_HZ, **purpose_of(st['dir']))
    if cmd == 'record-stop':
        st = recorder_state()
        if not st['alive']:
            out(0, ok=True, recording=False, was_recording=False, died=st['pidfile'], last_dir=st['dir'])
        rc, s = nav2(f'{RECORD} stop', timeout=60)
        m = re.search(r'Duration:\s*([\d.]+)\s*s', s)
        st2 = recorder_state()
        if st2['alive']:
            out(1, ok=False, error='recorder still running after stop', detail=s.strip().splitlines()[-5:])
        what, job = purpose_of(st['dir']), None
        if what['purpose'] == 'map':                    # by itself; its answer never hides that the recording is saved
            job = map_job('start', os.path.basename(st['dir']), what['map'])[1]
        if what['purpose'] == 'test':
            job = map_job('test', os.path.basename(st['dir']), what['map'])[1]
        if not (job or {}).get('running'):
            loc_job(['release'])
        out(0, ok=True, recording=False, was_recording=True, dir=st['dir'], size_gb=st2['size_gb'],
            duration_s=float(m.group(1)) if m else None, **what, **({'map_create' if what['purpose'] == 'map' else 'map_test': job} if job else {}))
    if cmd in ('map-create', 'map-test', 'map-create-status', 'map-create-stop'):
        n = {'map-create': (3,), 'map-test': (3,), 'map-create-status': (1, 2), 'map-create-stop': (1,)}[cmd]
        if len(argv) not in n or not all(BAG_NAME.match(a) for a in argv[1:]):
            out(2, ok=False, error='map-create <bag> <map> | map-test <bag> <map> | map-create-status [<map>] | map-create-stop')
        rc, r = map_job({'map-create': 'start', 'map-test': 'test', 'map-create-status': 'status', 'map-create-stop': 'stop'}[cmd], *argv[1:])
        out(rc, **r)
    if cmd == 'pass-rule':
        if len(argv) > 2:
            out(2, ok=False, error='pass-rule [<percent>]')
        rc, r = map_job('rule', *argv[1:])
        out(rc, **r)
    if cmd in ('zones-get', 'zones-put', 'map-accept'):
        if len(argv) != 2 or not LABEL.match(argv[1]):
            out(2, ok=False, error=f'{cmd} needs one map name: 1-40 of [A-Za-z0-9_-]')
        text = None if cmd == 'zones-get' else sys.stdin.read(PLACES_MAX_BYTES + 1)
        if text and len(text) > PLACES_MAX_BYTES:
            out(2, ok=False, error='refused', reason='bad_request', detail=f'more than {PLACES_MAX_BYTES} bytes')
        rc, r = map_job('accept', argv[1], stdin=text) if cmd == 'map-accept' else \
            map_job(cmd[6:], argv[1], stdin=text, tool='map_zones')
        out(rc, **r)
    if cmd == 'build-start':
        if len(argv) != 3 or not BAG_NAME.match(argv[1]) or not LABEL.match(argv[2]):
            out(2, ok=False, error='build-start needs <bag_dir_name> (folder under ~/rover_data/field) '
                                   '<map_name> (1-40 of [A-Za-z0-9_-])')
        bag, name = argv[1], argv[2]
        if recorder_state()['alive']:
            out(1, ok=False, error='recording in progress -- stop it first')
        if build_state()['alive']:
            out(1, ok=False, error='a build is already running')
        _, s = nav2(f'd={FIELD}/{bag}; [ -f $d/metadata.yaml ] && echo bag=1; '
                    f'[ -e {MAPS}/{name}.db ] && echo exists=1; pgrep -x rtabmap >/dev/null && echo rtabmap=1; '
                    f'grep -q "name: /scan_lidar$" $d/metadata.yaml 2>/dev/null && echo lidar=1; '
                    f'grep -q "name: /camera/depth/image_raw$" $d/metadata.yaml 2>/dev/null && echo images=1; '
                    f'echo "ns=$(grep -m1 -A1 "duration:" $d/metadata.yaml 2>/dev/null | grep -o "[0-9]*$")"')
        kv = dict(l.split('=', 1) for l in s.splitlines() if '=' in l)
        if kv.get('bag') != '1':
            out(1, ok=False, error=f'no bag {bag!r} in ~/rover_data/field')
        if kv.get('exists') == '1':
            out(1, ok=False, error=f'map {name!r} already exists')
        if kv.get('lidar') != '1':
            out(1, ok=False, error='bag has no /scan_lidar')
        # rtabmap_mapping needs colour + depth; a lidar-only bag builds an EMPTY map after minutes.
        # ROVER_MAP_ALLOW_NO_IMAGES=1 is for testing the job plumbing only.
        if kv.get('images') != '1' and os.environ.get('ROVER_MAP_ALLOW_NO_IMAGES') != '1':
            out(1, ok=False, error='bag has no camera images (record with record-start)')
        if kv.get('rtabmap') == '1':                    # the live position pauses, and comes back after the build
            room = loc_job(['hold', 'building'])[1]
            if not room.get('ok') or nav2('pgrep -x rtabmap >/dev/null')[0] == 0:
                loc_job(['release'])
                out(1, ok=False, error='an rtabmap is already running on ROZ-NAV2')
        else:
            loc_job(['hold', 'building'])               # nothing to stop, but it must not start now either
        dur = int(kv['ns']) / 1e9 if kv.get('ns', '').isdigit() else None
        meta = json.dumps({'map_name': name, 'bag': bag, 'bag_duration_s': dur, 'rate': BUILD_RATE,
                           'started_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
        # setsid + all fds away from SSH: the build outlives this call. The script's stdout is
        # timestamped into .build.log so build-status can tell when playback began.
        # A background job of a non-interactive shell starts with SIGINT IGNORED, which bash can't
        # undo -> build-stop's INT would be a no-op before playback. env restores the default.
        source = json.dumps({'bag': bag, 'built_utc': json.loads(meta)['started_utc']})
        rc, s = nav2(f"M={MAPS}; grep -qx {name} {REGISTRY_FILE} 2>/dev/null || echo {name} >> {REGISTRY_FILE}; "
                     f"printf '%s' '{source}' > $M/{name}.source.json; "   # reloc_check: own bag = not honest
                     "rm -f $M/.build.pid $M/.build.stopped; : > $M/.build.log; "
                     f"printf '%s' '{meta}' > $M/.build.meta; "
                     "env --default-signal=INT setsid bash -c 'echo $$ > \"$0/.build.pid\"; exec \"$1\" \"$2\" \"$3\" \"$4\" "
                     "> >(while IFS= read -r l; do printf \"%s %s\\n\" \"$(date +%s)\" \"$l\"; done >> \"$0/.build.log\") 2>&1' "
                     f"\"$M\" {BUILD} {FIELD}/{bag} \"$M/{name}.db\" {BUILD_RATE} </dev/null >/dev/null 2>&1 & "
                     "sleep 2; cat $M/.build.pid 2>/dev/null")
        b = build_state()
        if not b['alive']:
            loc_job(['release'])
            out(1, ok=False, error='build did not start', **build_report(b))
        out(0, ok=True, building=True, map_name=name, bag=bag, bag_duration_s=dur,
            eta_s=round(dur / BUILD_RATE + BUILD_OVERHEAD_S) if dur else None)
    if cmd == 'build-status':
        if len(argv) != 1:
            out(2, ok=False, error='build-status takes no arguments')
        out(0, **build_report(build_state()))
    if cmd == 'build-stop':
        if len(argv) != 1:
            out(2, ok=False, error='build-stop takes no arguments')
        b = build_state()
        if not b['alive']:
            out(0, ok=True, building=False, was_building=False, stage=build_report(b)['stage'])
        # During playback: end ONLY the bag play -> the script drains rtabmap and saves a PARTIAL map.
        # Before playback: INT the script's group -> its trap stops rtabmap; no map.
        nav2(f'M={MAPS}; touch $M/.build.stopped; p=$(cat $M/.build.pid); '
             f'pkill -INT -P "$p" -f "bag play" || kill -INT -- "-$p"')
        out(0, ok=True, building=True, stopping=True, was_building=True, partial_map=b['play'])
    if cmd in ('loc-start', 'loc-stop', 'loc-status', 'loc-here'):
        here = os.path.dirname(os.path.realpath(__file__))
        args = []
        if cmd == 'loc-start':
            if len(argv) != 2 or not LABEL.match(argv[1]):
                out(2, ok=False, error='loc-start needs one map name: 1-40 of [A-Za-z0-9_-]')
            name, d = argv[1], os.path.join(EXPORT, argv[1])
            try:                                # the image G-Control shows, and the map file it was made from
                sha = hashlib.sha256(open(os.path.join(d, f'{name}.png'), 'rb').read()).hexdigest()
                meta = json.load(open(os.path.join(d, 'meta.json')))
                args = [name, sha, str(int(meta['db_size'])), str(int(meta['db_mtime']))]
            except (OSError, ValueError, KeyError):
                out(1, ok=False, error='refused', reason='map_not_exported', detail=f'run map-get {name} first')
        elif cmd == 'loc-here':
            try:
                args = [argv[1], *(repr(float(v)) for v in argv[2:5])]
            except (IndexError, ValueError):
                args = []
            if len(argv) != 5 or len(args) != 4 or not LABEL.match(argv[1]):
                out(2, ok=False, reason='bad_position', error='loc-here needs <map> <x> <y> <yaw> in map metres and radians')
        elif len(argv) != 1:
            out(2, ok=False, error=f'{cmd} takes no arguments')
        rc, r = loc_job([cmd[4:]] + args)
        if r.get('reason') == 'map_image_mismatch':     # only now, with nothing running: bring the image over
            nav2(f'mkdir -p map_export/{name}')
            c = subprocess.run(['scp', '-q', '-o', 'BatchMode=yes', f'{d}/{name}.yaml', f'{d}/{name}.png', f'{d}/meta.json',
                                f'{NAV2}:map_export/{name}/'], capture_output=True, text=True, timeout=60)
            if c.returncode != 0:
                out(1, ok=False, error='copying the map image to ROZ-NAV2 failed', detail=c.stderr.strip()[-200:])
            rc, r = loc_job([cmd[4:]] + args)
        out(rc, **r)
    if cmd == 'live':
        if len(argv) != 1:
            out(2, ok=False, error='live takes no arguments')
        # Streamer runs on ROZ-NAV2 (where the topics are), fed over stdin -> nothing to deploy there.
        # G-Control stops it with SIGTERM or by closing SSH; the remote side exits on its next write.
        script = open(os.path.join(os.path.dirname(os.path.realpath(__file__)), 'live_stream.py'))
        p = subprocess.Popen(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5',
                              '-o', 'ServerAliveInterval=5', NAV2,
                              behind('source /opt/ros/jazzy/setup.bash; source ~/ros2_ws/install/setup.bash; '
                                     'exec python3 -u -')], stdin=script)
        stopped = []                        # a killed ssh also returns 255 — don't report it as link loss
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(sig, lambda *_: (stopped.append(1), p.terminate()))
        rc = p.wait()
        if rc == 255 and not stopped:
            out(3, ok=False, error='ROZ-NAV2 unreachable or link lost')
        sys.exit(0)
    if cmd == 'list':
        if argv[1:] not in ([], ['--all']):
            out(2, ok=False, error='list takes only --all')
        show_all = argv[1:] == ['--all']
        # Default = the REGISTRY only (maps build-start made, plus the seeded house_map_v4); the folder
        # also holds ~25 experiment databases. A map still being built is left out.
        b = build_state()
        building = (b['meta'] or {}).get('map_name') if b['alive'] else None
        _, s = nav2(f"cd {MAPS} && python3 - <<'PY'\n"
                    "import glob, json, os, sqlite3\n"
                    f"reg = set(open('{REGISTRY_FILE}').read().split()) if os.path.exists('{REGISTRY_FILE}') else set()\n"
                    "for f in sorted(glob.glob('*.db')):\n"
                    "    n = f[:-3]; st = os.stat(f)\n"
                    "    try:\n"
                    "        nodes = sqlite3.connect(f'file:{f}?mode=ro', uri=True).execute('select count(*) from Node').fetchone()[0]\n"
                    "    except Exception:\n"
                    "        nodes = None\n"
                    "    side = {}\n"
                    "    for k in ('reloc', 'source'):\n"
                    "        try:\n"
                    "            side[k] = json.load(open(f'{n}.{k}.json'))\n"
                    "        except Exception:\n"
                    "            side[k] = None\n"
                    "    print(json.dumps([n, st.st_size, int(st.st_mtime), n in reg, nodes, side]))\n"
                    "PY")
        stages, maps = map_job('stages')[1], []
        for line in s.splitlines():
            try:
                name, size, mtime, registered, nodes, side = json.loads(line)
            except ValueError:
                continue
            if name == building or not (show_all or registered):
                continue
            maps.append({'name': name, 'size_mb': round(size / 1e6, 1), 'nodes': nodes,
                         'registered': registered,
                         'modified_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(mtime)),
                         'stage': stages.get(name),
                         'reloc_check': reloc_report(side['reloc'], side['source'], size, stages.get('.min_percent') or RELOC_MIN_PERCENT)})
        out(0, ok=True, maps=maps)
    if cmd == 'map-get':
        if len(argv) != 2 or not LABEL.match(argv[1]):
            out(2, ok=False, error='map-get needs one map name: 1-40 of [A-Za-z0-9_-]')
        name = argv[1]
        _, s = nav2(f'stat -c "%s|%Y" {MAPS}/{name}.db 2>/dev/null')
        if s.strip().count('|') != 1:
            out(1, ok=False, error=f'no map {name!r}')
        db_size, db_mtime = (int(x) for x in s.strip().split('|'))
        dest = os.path.join(EXPORT, name)
        png, yml, metaf = (os.path.join(dest, f) for f in (f'{name}.png', f'{name}.yaml', 'meta.json'))
        try:                                    # unchanged db + files on disk -> answer from the cache
            meta = json.load(open(metaf))
            if (meta['db_size'], meta['db_mtime']) == (db_size, db_mtime) and \
                    os.path.exists(png) and os.path.exists(yml):
                out(0, **meta['result'], cached=True)
        except (OSError, ValueError, KeyError):
            pass
        _, s = nav2(f'cat map_export/{name}/meta.json 2>/dev/null')
        try:                                    # made by map-create: that image stays, zones and places are drawn on it
            meta = json.loads(s)
            made = meta.get('job') and (meta['db_size'], meta['db_mtime']) == (db_size, db_mtime)
        except (ValueError, KeyError):
            made = False
        if made:
            os.makedirs(dest, exist_ok=True)
            c = subprocess.run(['scp', '-q', '-o', 'BatchMode=yes', *(f'{NAV2}:map_export/{name}/{f}' for f in (f'{name}.png', f'{name}.yaml')),
                                dest], capture_output=True, text=True, timeout=60)
            if c.returncode != 0 or hashlib.sha256(open(png, 'rb').read()).hexdigest() != meta['result']['sha256']:
                out(1, ok=False, error='copy from ROZ-NAV2 failed', detail=c.stderr.strip().splitlines()[-3:])
            meta['result'].update(png=png, yaml=yml)
            with open(metaf, 'w') as f:
                json.dump(meta, f)
            out(0, **meta['result'], cached=False)
        if build_state()['alive']:
            out(1, ok=False, error='a map build is running -- try again after it finishes')
        tmp = f'/tmp/mapget_out_{name}'
        script = open(os.path.join(os.path.dirname(os.path.realpath(__file__)), 'map_export.py'))
        try:
            p = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5', NAV2,
                                behind('source /opt/ros/jazzy/setup.bash; source ~/ros2_ws/install/setup.bash; '
                                       f'rm -rf {tmp}; python3 - $HOME/rover_data/maps/{name}.db {tmp}')],
                               stdin=script, capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            out(1, ok=False, error='export timed out after 180 s')
        if p.returncode == 255:
            out(3, ok=False, error='ROZ-NAV2 unreachable')
        try:
            r = json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            out(1, ok=False, error='exporter gave no result', detail=p.stderr.strip().splitlines()[-5:])
        if not r.get('ok'):
            out(1, **r)
        os.makedirs(dest, exist_ok=True)
        c = subprocess.run(['scp', '-q', '-o', 'BatchMode=yes', f'{NAV2}:{r["png"]}', f'{NAV2}:{r["yaml"]}', dest],
                           capture_output=True, text=True, timeout=60)
        nav2(f'rm -rf {tmp}')
        if c.returncode != 0:
            out(1, ok=False, error='copy from ROZ-NAV2 failed', detail=c.stderr.strip().splitlines()[-3:])
        if hashlib.sha256(open(png, 'rb').read()).hexdigest() != r['sha256']:
            out(1, ok=False, error='PNG checksum mismatch after copy')
        result = dict(ok=True, png=png, yaml=yml, sha256=r['sha256'], width=r['width'], height=r['height'],
                      resolution=r['resolution'], origin=r['origin'], frame=r['frame'], cells=r['cells'])
        with open(metaf, 'w') as f:
            json.dump({'db_size': db_size, 'db_mtime': db_mtime, 'result': result}, f)
        out(0, **result, cached=False)
    if cmd in ('places-get', 'places-put', 'missions-get', 'missions-put'):
        if len(argv) != 2 or not LABEL.match(argv[1]):
            out(2, ok=False, error=f'{cmd} needs one map name: 1-40 of [A-Za-z0-9_-]')
        name, kind = argv[1], cmd.split('-')[0]
        empty = ({'map': name, 'sha256': None, 'places': [], 'updated_utc': None} if kind == 'places'
                 else {'map': name, 'missions': [], 'updated_utc': None})
        if cmd.endswith('-get'):
            out(0, ok=True, **store_get(name, kind, empty))
        raw = sys.stdin.read(PLACES_MAX_BYTES + 1)
        if len(raw) > PLACES_MAX_BYTES:
            out(2, ok=False, error=f'{kind} JSON larger than {PLACES_MAX_BYTES} bytes')
        try:
            doc = json.loads(raw)
        except ValueError as e:
            out(2, ok=False, error=f'stdin is not JSON: {e}')
        now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        if kind == 'places':
            err = check_places(doc, name)
            if err:
                out(2, ok=False, error=err)
            doc = {'map': name, 'sha256': doc.get('sha256'), 'places': doc['places'], 'updated_utc': now}
        else:
            place_ids = {p.get('id') for p in store_get(name, 'places', empty | {'places': []}).get('places', [])}
            err = check_missions(doc, name, place_ids)
            if err:
                out(2, ok=False, error=err)
            doc = {'map': name, 'missions': [{'id': m['id'], 'name': m['name'],
                                              'steps': [{'place': st['place'], 'wait_s': st['wait_s']} for st in m['steps']]}
                                             for m in doc['missions']], 'updated_utc': now}
        store_put(name, kind, doc)
        out(0, ok=True, map=name, count=len(doc[kind]), updated_utc=now)
    if cmd == 'nav-watch':
        if len(argv) != 1:
            out(2, ok=False, error='nav-watch takes no arguments')
        sys.stdout.flush()
        if os.environ.get('ROVER_MAP_NAV_LOCAL') == '1':
            os.execvp('python3', ['python3', '-c', WATCH_PY])
        os.execvp('ssh', ['ssh', '-T', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5', '-o', 'ServerAliveInterval=2',
                          '-o', 'ServerAliveCountMax=2', NAV2, 'python3 -c ' + shlex.quote(WATCH_PY)])
    if cmd == 'nav-floor':                          # moves nothing: only then may the wheel speed go to PX4 (rover_ekf_bridge)
        if len(argv) != 1:
            out(2, ok=False, error='nav-floor takes no arguments')
        try:
            q = json.loads(sys.stdin.read(4096))
        except ValueError as e:
            out(2, ok=False, error=f'stdin is not JSON: {e}')
        if not isinstance(q, dict) or set(q) != {'plan_id', 'on_floor'} or not isinstance(q['plan_id'], str) or q['on_floor'] is not True:
            out(2, ok=False, error='nav-floor needs {"plan_id": str, "on_floor": true} on stdin')
        r = nav(['cmd', json.dumps({'cmd': 'floor', **q})])
        out(0 if r.get('ok') else 1, **r)
    if cmd in ('nav-status', 'nav-stop', 'nav-cancel', 'nav-start'):
        if len(argv) != 1:
            out(2, ok=False, error=f'{cmd} takes no arguments')
        if cmd == 'nav-start':
            guard = start_guard()                   # FIRST: the ssh calls below would swallow our stdin
            if recorder_state()['alive']:
                out(1, ok=False, error='refused', reason='recording_running')
            if build_state()['alive']:
                out(1, ok=False, error='refused', reason='build_running')
        body = {'nav-status': None, 'nav-stop': {'cmd': 'stop'}, 'nav-cancel': {'cmd': 'cancel'},
                'nav-start': {'cmd': 'start'}}[cmd]
        if cmd == 'nav-start':
            body = {**body, **guard}
        r = nav(['status'] if body is None else ['cmd', json.dumps(body)])
        out(0 if r.get('ok') else 1, **r)
    if cmd in ('plan-preview', 'goto-load', 'mission-load'):
        if len(argv) != 2 or not LABEL.match(argv[1]):
            out(2, ok=False, error=f'{cmd} needs one map name: 1-40 of [A-Za-z0-9_-]')
        name = argv[1]
        try:
            req = json.loads(sys.stdin.read(PLACES_MAX_BYTES))
        except ValueError as e:
            out(2, ok=False, error=f'stdin is not JSON: {e}')
        if not isinstance(req, dict):
            out(2, ok=False, error='stdin must be a JSON object')
        uses_places = 'place' in req or 'mission' in req or any(
            isinstance(st, dict) and 'place' in st for st in req.get('steps') or [])
        places = nav_preflight(name, uses_places)
        if cmd == 'plan-preview':
            body = {'cmd': 'plan', 'goal': nav_goal(name, req, places)}
            if isinstance(req.get('start'), dict):
                body['start'] = req['start']
            r = nav(['cmd', json.dumps(body), '25'], timeout=40)
            out(0 if r.get('ok') else 1, **r)
        if recorder_state()['alive']:
            out(1, ok=False, error='refused', reason='recording_running')
        if build_state()['alive']:
            out(1, ok=False, error='refused', reason='build_running')
        if cmd == 'goto-load':
            g = nav_goal(name, req, places)
            # plan_id UNIQUE per load (START GUARD: re-loading the same place/mission must not look unchanged)
            body = {'cmd': 'load', 'kind': 'goto', 'goal': g, 'plan_id': f'{g["place"] or "goal"}-{os.urandom(4).hex()}'}
        else:
            mname = None
            if isinstance(req.get('mission'), str):
                ms = {m['id']: m for m in store_get(name, 'missions', {'missions': []}).get('missions', [])}
                m = ms.get(req['mission'])
                if not m:
                    out(2, ok=False, error=f'mission {req["mission"]!r} is not on {name} (missions-get)')
                raw_steps, mname = m['steps'], m['name']
            elif isinstance(req.get('steps'), list) and req['steps']:
                raw_steps = req['steps']
            else:
                out(2, ok=False, error='need {"mission":"<id>"} or {"steps":[...]}')
            steps = []
            for st in raw_steps:
                if not isinstance(st, dict):
                    out(2, ok=False, error='each step must be an object')
                g = nav_goal(name, {'place': st['place']} if 'place' in st else {'goal': st}, places)
                steps.append({**g, 'wait_s': st.get('wait_s', 0)})
            body = {'cmd': 'load', 'kind': 'mission', 'name': mname, 'steps': steps,
                    'plan_id': f'{req["mission"] if isinstance(req.get("mission"), str) else "steps"}-{os.urandom(4).hex()}'}
        r = nav(['cmd', json.dumps(body)])
        out(0 if r.get('ok') else 1, **r)
    out(2, ok=False, error=f'unknown command {cmd!r}')


if __name__ == '__main__':
    main(sys.argv[1:])
