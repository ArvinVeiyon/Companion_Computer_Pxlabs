# companion_mcp — Claude Desktop ⇄ companion mailbox *(added 2026-12-17)*

A dependency-free MCP server (`companion_mcp.py`, stdio, JSON-RPC 2.0) that **Claude Desktop starts over SSH**.
No listening port, no service: it runs only while Desktop is connected.

| Tool | Does | Limits |
|---|---|---|
| `list_docs` | list `~/pxlabs_docs` (or another allowed folder), newest first | roots: `~/pxlabs_docs`, `~/codex-work`, `~/ros2_ws/docs` |
| `read_doc` | read a text file (handoff, doc, CSV) | `.git`, venvs, Wi-Fi PSK files, keys, `history.jsonl` blocked; tokens redacted; 200 kB max |
| `write_reply` | write a `.md` into `~/pxlabs_docs/inbox/` | **the only write**; file name only, no paths |
| `status` | uptime, 5 V rail, throttling, key services, WFB / Wi-Fi mode | read-only |
| `journal` | last N (≤ 300) journal lines of an allowlisted unit | allowlist in `UNITS` |

⛔ It cannot move the vehicle, write PX4/ESC params, restart services or run arbitrary commands — by design.
The companion Claude Code session owns every change; Desktop Claude answers into the inbox.

## Claude Desktop setup (Windows)

1. Key-based SSH must work **without a password prompt** from the Windows user that runs Claude Desktop:
   `ssh -p 2222 roz@10.5.5.77 echo ok` (via the relay tunnel; on the home LAN in internet mode: `ssh roz@192.168.1.151`).
2. `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "pxlabs-companion": {
      "command": "ssh",
      "args": ["-p", "2222", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15",
               "roz@10.5.5.77", "python3 /home/roz/codex-work/companion_mcp/companion_mcp.py"]
    }
  }
}
```

3. Restart Claude Desktop → the tools appear under *pxlabs-companion*. Try: "list the companion docs".

⚠️ **claude.ai in a browser cannot use this** — a web chat can only reach public HTTPS MCP servers, and the rover is
not (and must not be) exposed to the internet. Open the same chat in the Desktop app instead.

## Self-test (on the companion)

Pipe `initialize`, `tools/list` and `tools/call` lines into `python3 companion_mcp.py`; 2026-12-17: all 5 tools OK,
`.git`, `~/git_key`, `/etc/pxlabs/wfb-wifi-networks`, a non-allowlisted unit and `../../` names all refused.
