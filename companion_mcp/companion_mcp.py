#!/usr/bin/env python3
"""companion_mcp — MCP server (stdio) that lets Claude Desktop talk to the companion  [PXLABS]

Claude Desktop starts it over SSH, e.g.  ssh -p 2222 roz@<relay> python3 ~/codex-work/companion_mcp/companion_mcp.py
so there is no listening port and nothing runs when Desktop is not connected.

Scope = a MAILBOX + read-only status. It can NOT drive the vehicle, write PX4/ESC
params, restart services or run arbitrary commands.
  list_docs / read_doc : handoffs + docs under ALLOWED_ROOTS (.git, venvs and secret files blocked, tokens redacted)
  write_reply          : write a .md into ~/pxlabs_docs/inbox/ (the only writable place)
  thread               : the conversation so far (inbox + outbox, time order)
  status               : uptime, 5 V rail, throttling, key services, Wi-Fi uplink mode
  journal              : last N journal lines of an allowlisted unit

Same server, second mailbox (2026-12-21): Codex CLI runs it with
  PXLABS_MCP_PEER=Codex  PXLABS_MCP_BOX=~/pxlabs_docs/codex
so its messages land in ~/pxlabs_docs/codex/inbox and the companion Claude answers in .../outbox.
Defaults (unset) are the Claude Desktop mailbox, unchanged.

Dependency-free: JSON-RPC 2.0, one message per line on stdin/stdout. Logs go to stderr.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import time

HOME = pathlib.Path.home()
DOCS = HOME / 'pxlabs_docs'
PEER = os.environ.get('PXLABS_MCP_PEER', 'Claude Desktop')       # who is on the other end
BOX = pathlib.Path(os.path.expanduser(os.environ.get('PXLABS_MCP_BOX', str(DOCS))))
if DOCS not in (BOX, *BOX.parents):
    raise SystemExit('PXLABS_MCP_BOX must be inside ~/pxlabs_docs')
INBOX = BOX / 'inbox'       # peer -> companion (write_reply)
OUTBOX = BOX / 'outbox'     # companion -> peer (written by the companion Claude)
ALLOWED_ROOTS = [DOCS, HOME / 'codex-work', HOME / 'ros2_ws' / 'docs']
BLOCKED_PARTS = {'.git', 'venv', '__pycache__', 'node_modules'}
BLOCKED_NAMES = re.compile(r'(wfb-wifi-networks|wpa_supplicant.*\.conf|git_key|id_rsa|id_ed25519|\.pem$|\.key$|history\.jsonl|\.env$)')
TEXT_EXT = {'.md', '.txt', '.csv', '.py', '.sh', '.xml', '.json', '.yaml', '.yml', '.cfg', '.conf', '.service', '.log', ''}
SECRET_RE = re.compile(r'(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9-]{20,}|psk=[0-9a-f]{64})')
MAX_READ = 200_000
UNITS = ['wifibroadcast@drone', 'microxrce-agent', 'rover-autonav-mode', 'rover-odometry', 'rover-ekf-bridge',
         'vision_streaming', 'rc_control_node', 'pxlabs-wfb-wifi-guard', 'nav2-peer-power', 'system_files_sync']
PROTOCOL_VERSIONS = ('2025-06-18', '2025-03-26', '2024-11-05')


def log(*a):
    print('[companion_mcp]', *a, file=sys.stderr, flush=True)


def run(cmd, timeout=15):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (p.stdout + p.stderr).strip()
    except Exception as ex:  # noqa: BLE001 — report, never crash the server
        return f'({cmd[0]} failed: {ex})'


def resolve(path):
    """path relative to ~/pxlabs_docs, or absolute / ~-relative inside ALLOWED_ROOTS."""
    p = pathlib.Path(os.path.expanduser(path))
    if not p.is_absolute():
        p = DOCS / p
    p = p.resolve()
    if not any(p == r.resolve() or r.resolve() in p.parents for r in ALLOWED_ROOTS):
        raise ValueError(f'outside allowed roots: {", ".join(str(r) for r in ALLOWED_ROOTS)}')
    if BLOCKED_PARTS & set(p.parts) or BLOCKED_NAMES.search(p.name):
        raise ValueError('blocked path')
    return p


# ---------------------------------------------------------------------------- tools
def t_list_docs(args):
    d = resolve(args.get('dir') or str(DOCS))
    if not d.is_dir():
        raise ValueError(f'not a directory: {d}')
    out = []
    for f in sorted(d.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        if f.name.startswith('.') or f.name in BLOCKED_PARTS or BLOCKED_NAMES.search(f.name):
            continue
        st = f.stat()
        kind = 'dir ' if f.is_dir() else f'{st.st_size:>9}'
        out.append(f'{time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime))}  {kind}  {f.name}')
    return f'{d}\n' + '\n'.join(out or ['(empty)'])


def t_read_doc(args):
    p = resolve(args['path'])
    if not p.is_file():
        raise ValueError(f'not a file: {p}')
    if p.suffix.lower() not in TEXT_EXT:
        raise ValueError(f'not a text file type: {p.suffix}')
    with p.open('rb') as fh:                 # bounded read: never load a huge file whole
        data = fh.read(MAX_READ).decode('utf-8', 'replace')
    data = SECRET_RE.sub('[REDACTED]', data)
    more = f'\n\n[truncated at {MAX_READ} bytes of {p.stat().st_size}]' if p.stat().st_size > MAX_READ else ''
    return f'# {p}\n\n{data}{more}'


def t_write_reply(args):
    name = pathlib.Path(args['name']).name  # no directories
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,120}', name):
        raise ValueError('name: letters, digits, . _ - only')
    if not name.endswith('.md'):
        name += '.md'
    text = args['content']
    if len(text) > MAX_READ:
        raise ValueError(f'content over {MAX_READ} bytes')
    INBOX.mkdir(parents=True, exist_ok=True)
    f = INBOX / name
    if f.is_symlink():                       # never write through a planted link
        raise ValueError(f'refusing to write through a symlink: {f}')
    existed = f.exists()
    header = f'<!-- written by {PEER} via companion_mcp {time.strftime("%Y-%m-%d %H:%M:%S %z")} -->\n'
    f.write_text(header + text)
    return f'{"overwrote" if existed else "wrote"} {f} ({len(text)} chars). The companion Claude reads {INBOX}/ when the operator asks it to.'


def t_thread(args):
    """inbox (Desktop -> companion) + outbox (companion -> Desktop) merged, oldest first."""
    n = max(1, min(int(args.get('last', 20)), 100))
    items = []
    for box, who in ((INBOX, f'{PEER} -> companion'), (OUTBOX, f'companion -> {PEER}')):
        if box.is_dir():
            for f in box.glob('*.md'):
                with f.open('rb') as fh:     # preview needs the first lines only
                    head = fh.read(4096).decode('utf-8', 'replace')
                first = next((l.strip() for l in head.splitlines()
                              if l.strip() and not l.startswith('<!--')), '')
                items.append((f.stat().st_mtime, who, f'{box.name}/{f.name}', first[:100]))
    items.sort()
    lines = [f'{time.strftime("%m-%d %H:%M:%S", time.localtime(t))}  {who}  {name}  | {first}' for t, who, name, first in items[-n:]]
    return '\n'.join(lines or ['(no messages yet)']) + '\n\nRead one with read_doc("<box>/<file>").'


def t_status(_args):
    lines = [f'host: {run(["hostname"])}   now: {time.strftime("%Y-%m-%d %H:%M:%S %Z")}',
             f'uptime: {run(["uptime"])}',
             f'throttled: {run(["vcgencmd", "get_throttled"])}']
    ext = run(['tail', '-1', '/var/log/ext5v/ext5v.csv'])
    lines.append(f'ext5v last row (time,5V,...): {ext[:120]}')
    for u in UNITS:
        lines.append(f'  {u:24} {run(["systemctl", "is-active", u])}')
    wifi = run(['sudo', '-n', '/usr/local/sbin/pxlabs-wfb-wifi', 'status'])
    keep = [l for l in wifi.splitlines() if l.split('=')[0] in ('mode', 'wfb_unit', 'wfb_nics', 'wifi_state', 'wifi_ssid', 'wifi_signal', 'wifi_freq')]
    lines.append('wfb/wifi: ' + ' | '.join(keep or [wifi[:200]]))
    lines.append('note: "active" proves nothing about data rates — ask the companion Claude to measure topics.')
    return '\n'.join(lines)


def t_journal(args):
    unit = args['unit']
    if unit not in UNITS:
        raise ValueError(f'unit must be one of: {", ".join(UNITS)}')
    n = max(1, min(int(args.get('lines', 50)), 300))
    out = run(['journalctl', '-u', unit, '-n', str(n), '--no-pager', '-q', '-o', 'short-iso'], timeout=30)
    return SECRET_RE.sub('[REDACTED]', out) or '(no entries)'


TOOLS = {
    'list_docs': (t_list_docs, 'List files (newest first) in ~/pxlabs_docs (handoffs, notes, inbox) or another allowed folder.',
                  {'type': 'object', 'properties': {'dir': {'type': 'string', 'description': 'Folder; default ~/pxlabs_docs. Allowed: ~/pxlabs_docs, ~/codex-work, ~/ros2_ws/docs'}}}),
    'read_doc': (t_read_doc, 'Read a text file (handoff, doc, CSV) from the companion. Paths relative to ~/pxlabs_docs, or absolute inside the allowed roots.',
                 {'type': 'object', 'properties': {'path': {'type': 'string'}}, 'required': ['path']}),
    'write_reply': (t_write_reply, f'Write a Markdown reply/handoff into {INBOX} for the companion Claude. The ONLY write this server allows.',
                    {'type': 'object', 'properties': {'name': {'type': 'string', 'description': 'File name, e.g. REPLY_2026-12-17_350W_initial_torque.md'},
                                                      'content': {'type': 'string'}}, 'required': ['name', 'content']}),
    'thread': (t_thread, 'The conversation with the companion Claude so far: inbox (yours) and outbox (its replies) in time order, with first lines. Check this first.',
               {'type': 'object', 'properties': {'last': {'type': 'integer', 'description': 'how many messages (default 20, max 100)'}}}),
    'status': (t_status, 'Read-only companion health: uptime, power/throttling, key services, WFB / Wi-Fi uplink mode.',
               {'type': 'object', 'properties': {}}),
    'journal': (t_journal, 'Last N lines (max 300) of the systemd journal for an allowlisted companion service.',
                {'type': 'object', 'properties': {'unit': {'type': 'string', 'enum': UNITS}, 'lines': {'type': 'integer'}}, 'required': ['unit']}),
}

INSTRUCTIONS = ('Mailbox to the PXLABS rover companion computer (Raspberry Pi "Terra"). Read handoffs with list_docs/read_doc '
                f'(start with {BOX} and outbox/00_HOW_TO_TALK.md), answer with write_reply (lands in {INBOX}/, the companion Claude reads it); '
                'see the conversation with thread, read replies from outbox/ with read_doc. Read-only otherwise: '
                'this server cannot move the vehicle or change any parameter. The companion Claude Code session owns all changes.')


# ---------------------------------------------------------------------------- JSON-RPC loop
def handle(msg):
    mid, method, params = msg.get('id'), msg.get('method'), msg.get('params') or {}
    if mid is None:  # notification
        return None
    if method == 'initialize':
        want = params.get('protocolVersion')
        return {'protocolVersion': want if want in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
                'capabilities': {'tools': {}},
                'serverInfo': {'name': 'pxlabs-companion', 'version': '1.1.0'},
                'instructions': INSTRUCTIONS}
    if method == 'ping':
        return {}
    if method == 'tools/list':
        return {'tools': [{'name': n, 'description': d, 'inputSchema': s} for n, (_, d, s) in TOOLS.items()]}
    if method == 'tools/call':
        name = params.get('name')
        if name not in TOOLS:
            raise LookupError(f'unknown tool {name}')
        try:
            text, err = TOOLS[name][0](params.get('arguments') or {}), False
        except (ValueError, KeyError, OSError) as ex:
            text, err = f'ERROR: {ex}', True
        log(f'{name} -> {"error" if err else "ok"}')
        return {'content': [{'type': 'text', 'text': text}], 'isError': err}
    raise LookupError(f'method not found: {method}')


def main():
    log('started', os.getpid())
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            print(json.dumps({'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'parse error'}}), flush=True)
            continue
        try:
            res = handle(msg)
            if res is None:
                continue
            out = {'jsonrpc': '2.0', 'id': msg['id'], 'result': res}
        except LookupError as ex:
            out = {'jsonrpc': '2.0', 'id': msg.get('id'), 'error': {'code': -32601, 'message': str(ex)}}
        except Exception as ex:  # noqa: BLE001
            out = {'jsonrpc': '2.0', 'id': msg.get('id'), 'error': {'code': -32603, 'message': str(ex)}}
        print(json.dumps(out), flush=True)


if __name__ == '__main__':
    main()
