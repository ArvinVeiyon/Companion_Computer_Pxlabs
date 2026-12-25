#!/usr/bin/env python3
"""Client side of rover_nav_manager's file spool. Runs on ROZ-NAV2 (rover-map pipes it over SSH stdin).
    nav_spool.py status                 print status.json; does NOT renew the keep-alive (since 12-25: only nav-watch does)
    nav_spool.py cmd '<json>' [timeout] write cmd/<id>.json atomically, wait for reply/<id>.json
Prints ONE JSON line. Exit 0 = got an answer (see "ok"), 4 = manager not running / no answer."""
import json, os, sys, time, uuid
spool = os.path.expanduser(os.environ.get('NAV_SPOOL', '~/.nav_manager'))
def done(code, obj):
    print(json.dumps(obj, separators=(',', ':'))); sys.exit(code)
if not os.path.isdir(os.path.join(spool, 'cmd')):
    done(4, {'ok': False, 'error': 'nav manager not running (no spool)'})
if sys.argv[1] == 'status':
    try:
        st = json.load(open(os.path.join(spool, 'status.json')))
    except (OSError, ValueError):
        done(4, {'ok': False, 'error': 'nav manager not running (no status)'})
    age = time.time() - st.get('stamp_utc', 0)
    if age > 3:
        done(4, {'ok': False, 'error': f'nav manager not running (status {age:.0f} s old)'})
    done(0, {'ok': True, **st})
rid = uuid.uuid4().hex[:12]
name = f'{time.time_ns()}_{rid}'     # sort order = arrival order (a cancel is never overtaken)
timeout = float(sys.argv[3]) if len(sys.argv) > 3 else 10
tmp = os.path.join(spool, 'cmd', f'.{name}.tmp')
open(tmp, 'w').write(sys.argv[2]); os.replace(tmp, os.path.join(spool, 'cmd', f'{name}.json'))
rep = os.path.join(spool, 'reply', f'{rid}.json')
end = time.time() + timeout
while time.time() < end:
    if os.path.exists(rep):
        r = json.load(open(rep)); os.unlink(rep); done(0, r)
    time.sleep(0.05)
try:
    os.unlink(os.path.join(spool, 'cmd', f'{name}.json'))
except OSError:
    pass
done(4, {'ok': False, 'error': f'no answer from nav manager in {timeout:g} s'})
