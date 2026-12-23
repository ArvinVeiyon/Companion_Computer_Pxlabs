#!/usr/bin/env python3
"""rover-map — the companion command G-Control calls for indoor mapping. ONE JSON line on stdout.

    /home/roz/bin/rover-map record-start <label>   start a MAPPING bag on ROZ-NAV2
    /home/roz/bin/rover-map record-status [--fast] recording? size, minutes, per-topic rates
                                                   (--fast: no rates, topics/dead = null)
    /home/roz/bin/rover-map record-stop            stop it (idempotent)
    /home/roz/bin/rover-map list                   maps on ROZ-NAV2
    /home/roz/bin/rover-map live                   NDJSON stream, 5 Hz: /odom pose + /scan_lidar, until killed

Contract: ~/pxlabs_docs/codex/outbox/2026-12-23_rover_map_contract.md (written for WSL Claude).
Runs on the COMPANION (G-Control's SSH target). Camera + D500 live on ROZ-NAV2 (10.10.10.11), so
the recorder (ros2_ws/tools/field_record.sh --images) runs THERE, over the internal link.
⛔ Never commands the rover and never writes a parameter. Recording needs the operator's
explicit confirmation -- G-Control asks before calling record-start.
Exit: 0 done (see "ok") · 1 refused / failed · 2 usage · 3 ROZ-NAV2 unreachable.
"""
import json
import os
import re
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
TOPIC_LINE = re.compile(r'^\s*(OK|DEAD)\s+(\S+)\s+([\d.]+) Hz')


def out(code, **kw):
    print(json.dumps(kw, separators=(',', ':')))
    sys.exit(code)


def nav2(cmd, timeout=40):
    """Run a command on ROZ-NAV2. -> (rc, stdout+stderr). Unreachable => exit 3."""
    try:
        p = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5', NAV2, cmd],
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        out(3, ok=False, error=f'ROZ-NAV2 command timed out after {timeout} s')
    if p.returncode == 255:
        out(3, ok=False, error='ROZ-NAV2 unreachable: ' + (p.stderr.strip().splitlines() or ['ssh failed'])[-1])
    return p.returncode, p.stdout + p.stderr


def topics(text):
    t = {m.group(2): float(m.group(3)) for m in map(TOPIC_LINE.match, text.splitlines()) if m}
    dead = sorted(k for k, v in t.items() if v <= 0.5)
    return t, dead


def recorder_state():
    """What ROZ-NAV2 says about the recorder, independent of field_record's own wording."""
    _, s = nav2(f'd=$(cat {FIELD}/.recorder.dir 2>/dev/null); p=$(cat {FIELD}/.recorder.pid 2>/dev/null); '
                f'alive=0; [ -n "$p" ] && kill -0 "$p" 2>/dev/null && alive=1; '
                f'echo "dir=$d"; echo "pidfile=$([ -n "$p" ] && echo 1 || echo 0)"; echo "alive=$alive"; '
                f'[ -n "$d" ] && echo "bytes=$(du -sb "$d" 2>/dev/null | cut -f1)"; '
                f'[ -n "$d" ] && echo "started=$(sed -n "s/^started \\([^ ]*\\).*/\\1/p" "$d/meta.txt" 2>/dev/null)"; '
                f'echo "free=$(df -B1 --output=avail $HOME | tail -1 | tr -d " ")"')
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


def main(argv):
    if not argv:
        out(2, ok=False, error='usage: rover-map record-start <label> | record-status | record-stop | list | live')
    cmd = argv[0]
    if cmd == 'record-start':
        if len(argv) != 2 or not LABEL.match(argv[1]):
            out(2, ok=False, error='record-start needs one label: 1-40 of [A-Za-z0-9_-]')
        st = recorder_state()
        if st['alive']:
            out(1, ok=False, error='already recording', dir=st['dir'])
        rc, s = nav2(f'{RECORD} start {argv[1]} --images', timeout=60)
        t, dead = topics(s)
        st = recorder_state()
        if rc != 0 or not st['alive']:
            out(1, ok=False, error='recorder did not start', detail=s.strip().splitlines()[-5:])
        out(0, ok=True, recording=True, dir=st['dir'], free_gb=st['free_gb'], topics=t, dead=dead,
            expected_hz=EXPECTED_HZ)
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
            topics=t, dead=dead, expected_hz=EXPECTED_HZ)
    if cmd == 'record-stop':
        st = recorder_state()
        if not st['alive']:
            out(0, ok=True, recording=False, was_recording=False, died=st['pidfile'], last_dir=st['dir'])
        rc, s = nav2(f'{RECORD} stop', timeout=60)
        m = re.search(r'Duration:\s*([\d.]+)\s*s', s)
        st2 = recorder_state()
        if st2['alive']:
            out(1, ok=False, error='recorder still running after stop', detail=s.strip().splitlines()[-5:])
        out(0, ok=True, recording=False, was_recording=True, dir=st['dir'], size_gb=st2['size_gb'],
            duration_s=float(m.group(1)) if m else None)
    if cmd == 'live':
        if len(argv) != 1:
            out(2, ok=False, error='live takes no arguments')
        # Streamer runs on ROZ-NAV2 (where the topics are), fed over stdin -> nothing to deploy there.
        # G-Control stops it with SIGTERM or by closing SSH; the remote side exits on its next write.
        script = open(os.path.join(os.path.dirname(os.path.realpath(__file__)), 'live_stream.py'))
        p = subprocess.Popen(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5',
                              '-o', 'ServerAliveInterval=5', NAV2,
                              'source /opt/ros/jazzy/setup.bash; source ~/ros2_ws/install/setup.bash; '
                              'exec python3 -u -'], stdin=script)
        stopped = []                        # a killed ssh also returns 255 — don't report it as link loss
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(sig, lambda *_: (stopped.append(1), p.terminate()))
        rc = p.wait()
        if rc == 255 and not stopped:
            out(3, ok=False, error='ROZ-NAV2 unreachable or link lost')
        sys.exit(0)
    if cmd == 'list':
        _, s = nav2('for f in ~/rover_data/maps/*.db; do [ -e "$f" ] && '
                    'echo "$(basename "$f" .db)|$(stat -c "%s|%Y" "$f")"; done')
        maps = []
        for line in s.splitlines():
            if line.count('|') == 2:
                name, size, mtime = line.split('|')
                maps.append({'name': name, 'size_mb': round(int(size) / 1e6, 1),
                             'modified_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(int(mtime))),
                             'reloc_check': None})   # filled once reloc_check results are stored
        out(0, ok=True, maps=maps)
    out(2, ok=False, error=f'unknown command {cmd!r}')


if __name__ == '__main__':
    main(sys.argv[1:])
