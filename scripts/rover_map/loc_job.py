#!/usr/bin/env python3
"""rover-map loc-start / loc-stop / loc-status, the ROZ-NAV2 half (fed over SSH stdin by rover_map.py).

    python3 - start <map> <sha256 of its PNG> <db size> <db mtime> | stop | status        ONE JSON line on stdout

Position on a saved map WITHOUT AutoNav: RTAB-Map in localisation mode on a COPY of the map + rover_nav_manager,
which judges the matches (its `position` line goes out through `rover-map live`). It cannot drive: the
manager runs with display_only (no goal, no motion permit, every Start refused). Starts nothing at boot, runs until loc-stop.
RTAB-Map's own /map is moved aside: /map belongs to Nav2's map_server.
Job files: LOC_DIR/job.json (pids + kernel start times, so a reused pid is never taken for ours) and logs.
"""
import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import time

HOME = os.path.expanduser('~')
DIR = os.environ.get('LOC_DIR', HOME + '/.cache/rover_loc')
SPOOL = os.environ.get('NAV_SPOOL', HOME + '/.nav_manager')
MAPS, EXPORT = HOME + '/rover_data/maps', HOME + '/map_export'
WS = os.environ.get('LOC_WS', HOME + '/ros2_ws')
CFG = WS + '/src/rover_nav2/config'
SIM = os.environ.get('LOC_SIM_TIME', 'false')          # true only for replays
JOB = DIR + '/job.json'


def say(code, **kw):
    print(json.dumps(kw, separators=(',', ':')))
    sys.exit(code)


def stat(pid):
    """(state, kernel start time) of a process, or None. Our own dead children are reaped first."""
    try:
        os.waitpid(pid, os.WNOHANG)
    except (ChildProcessError, OSError):
        pass
    try:
        f = open(f'/proc/{pid}/stat').read().rsplit(')', 1)[1].split()
        return f[0], f[19]
    except (OSError, IndexError):
        return None


def there(pid, b):
    """Still OUR process, in any state: a zombie leader may have threads that still hold the map copy."""
    s = stat(pid)
    return s is not None and b is not None and s[1] == b


def up(pid, b):
    return there(pid, b) and (stat(pid) or 'Z')[0] != 'Z'


def job():
    try:
        j = json.load(open(JOB))
        j['alive'] = {n: n in j['procs'] and up(*j['procs'][n]) for n in ('rtabmap', 'manager')}
        return j
    except (OSError, ValueError, KeyError):
        return None


def pid_alive(path):
    try:
        os.kill(int(open(path).read()), 0)
        return True
    except (OSError, ValueError):
        return False


def stop(j):
    """INT each group we started (rtabmap closes its copy), then KILL what is left. The original map is not involved."""
    for sig, wait in ((signal.SIGINT, 15), (signal.SIGKILL, 3)):
        for p, b in j['procs'].values():
            try:
                if there(p, b):
                    os.killpg(p, sig)
            except ProcessLookupError:
                pass
        end = time.time() + wait
        while time.time() < end and any(there(p, b) for p, b in j['procs'].values()):
            time.sleep(0.2)
    left = [n for n, (p, b) in j['procs'].items() if there(p, b)]
    if not left:
        for f in (JOB, f'{DIR}/{j["map"]}.db'):
            if os.path.exists(f):
                os.remove(f)
    return left


def report(j):
    if j is None:
        return dict(ok=True, running=False, map=None, state=None, reason=None)
    up = all(j['alive'].values())
    pos = None
    try:
        if time.time() - os.stat(SPOOL + '/status.json').st_mtime < 2:
            pos = json.load(open(SPOOL + '/status.json')).get('position')
    except (OSError, ValueError):
        pass
    return dict(ok=up, running=up, map=j['map'], started_utc=j['started_utc'], state=pos and pos['state'],
                reason=pos['reason'] if pos else 'starting' if up else 'died: ' + ', '.join(
                    n for n, a in j['alive'].items() if not a))


def start(name, sha, db_size, db_mtime):
    j = job()
    if j and all(j['alive'].values()):
        if j['map'] == name and j['sha256'] == sha:
            say(0, **{**report(j), 'already': True})
        say(1, ok=False, error='refused', reason='already_running', map=j['map'])
    if j and stop(j):                                  # half dead: clear it first
        say(1, ok=False, error='refused', reason='old_job_does_not_stop')
    if pid_alive(HOME + '/rover_data/field/.recorder.pid'):
        say(1, ok=False, error='refused', reason='recording_running')
    if pid_alive(MAPS + '/.build.pid'):
        say(1, ok=False, error='refused', reason='build_running')
    if subprocess.run(['pgrep', '-x', 'rtabmap'], capture_output=True).returncode == 0:
        say(1, ok=False, error='refused', reason='rtabmap_running')
    if subprocess.run(['pgrep', '-f', 'rover_nav_manager/[n]av_manager'], capture_output=True).returncode == 0:
        say(1, ok=False, error='refused', reason='nav_manager_running')
    db, png = f'{MAPS}/{name}.db', f'{EXPORT}/{name}/{name}.png'
    try:
        st = os.stat(db)
        if (st.st_size, int(st.st_mtime)) != (int(db_size), int(db_mtime)):      # exported from another version
            say(1, ok=False, error='refused', reason='map_export_outdated')
        if not os.path.exists(png) or hashlib.sha256(open(png, 'rb').read()).hexdigest() != sha:
            say(1, ok=False, error='refused', reason='map_image_mismatch')
        par = sqlite3.connect(f'file:{db}?mode=ro', uri=True).execute(
            'select parameters from Info order by rowid desc limit 1').fetchone()[0]
    except (OSError, sqlite3.Error, TypeError) as e:
        say(1, ok=False, error=f'map not readable: {e}')
    # The map says how its images were cropped; matching must crop the same way (rtabmap_legacy_crop.yaml).
    roi, vis = ([float(v) for v in m[1].split()] if m else None for m in (
        re.search(k + r'/RoiRatios:([\d. ]+)', str(par)) for k in ('Kp', 'Vis')))
    if roi != vis or roi not in ([0, 0, 0, 0], [0, 0, 0, 0.35]):
        say(1, ok=False, error='refused', reason='map_crop_unknown', detail=f'{roi} {vis}')
    os.makedirs(DIR, exist_ok=True)
    if shutil.disk_usage(DIR).free < 2 * os.path.getsize(db) + 2e9:
        say(1, ok=False, error='refused', reason='disk_full')
    shutil.copy(db, f'{DIR}/{name}.db')
    files = ['rtabmap_localization', 'rtabmap_lidar', 'rtabmap_visicp'] + (['rtabmap_legacy_crop'] if roi[3] else [])
    params = [a for f in files for a in ('--params-file', f'{CFG}/{f}.yaml')]
    cmds = {
        'rtabmap': ['/opt/ros/jazzy/lib/rtabmap_slam/rtabmap', '--ros-args', '-r', '__node:=rtabmap', *params,
                    '-p', 'use_sim_time:=' + SIM, '-p', 'publish_tf:=true', '-p', f'database_path:={DIR}/{name}.db',
                    '-r', 'rgb/image:=/camera/color/image_raw', '-r', 'depth/image:=/camera/depth/image_raw',
                    '-r', 'rgb/camera_info:=/camera/color/camera_info', '-r', 'scan:=/scan_lidar',
                    '-r', 'map:=/rtabmap/map'],
        'manager': [WS + '/install/rover_nav_manager/lib/rover_nav_manager/nav_manager', '--ros-args',
                    '-p', 'use_sim_time:=' + SIM, '-p', f'map_name:={name}', '-p', f'map_image:={png}',
                    '-p', f'spool:={SPOOL}', '-p', 'display_only:=true']}
    j = {'map': name, 'sha256': sha, 'started_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'procs': {}}
    for n, c in cmds.items():
        p = subprocess.Popen(['nice', '-n', '5', *c], stdin=subprocess.DEVNULL, stdout=open(f'{DIR}/{n}.log', 'w'),
                             stderr=subprocess.STDOUT, start_new_session=True, cwd=DIR)
        j['procs'][n] = (p.pid, (stat(p.pid) or (None, None))[1])
        with open(JOB + '.tmp', 'w') as f:             # after EACH start: nothing we started can get lost
            json.dump(j, f)
        os.replace(JOB + '.tmp', JOB)
    time.sleep(3)
    j = job()
    if not all(j['alive'].values()):
        dead = [n for n, a in j['alive'].items() if not a]
        tail = open(f'{DIR}/{dead[0]}.log').read().splitlines()[-4:]
        stop(j)
        say(1, ok=False, error='did not start', reason=', '.join(dead), detail=tail)
    say(0, **report(j))


if __name__ == '__main__':
    if sys.argv[1] == 'status':
        say(0, **report(job()))
    os.makedirs(DIR, exist_ok=True)
    lock = open(DIR + '/lock', 'w')                    # one start / stop at a time; freed when this process ends
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        say(1, ok=False, error='refused', reason='busy')
    if sys.argv[1] == 'start':
        start(*sys.argv[2:6])
    j = job()
    left = stop(j) if j else []
    say(1 if left else 0, ok=not left, running=bool(left), was_running=bool(j))
