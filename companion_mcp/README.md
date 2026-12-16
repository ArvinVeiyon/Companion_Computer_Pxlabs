# companion_mcp — Claude Desktop ⇄ companion mailbox *(added 2026-12-17, v1.1)*

> **THE one doc for this setup.** Windows-side setup handoff: `~/pxlabs_docs/HANDOFF_2026-12-17_companion_mcp_desktop.md`.

A dependency-free MCP server (`companion_mcp.py`, stdio, JSON-RPC 2.0) that **Claude Desktop starts over SSH**.
No listening port, no service: it runs only while Desktop is connected.

| Tool | Does | Limits |
|---|---|---|
| `list_docs` | list `~/pxlabs_docs` (or another allowed folder), newest first | roots: `~/pxlabs_docs`, `~/codex-work`, `~/ros2_ws/docs` |
| `read_doc` | read a text file (handoff, doc, CSV) | `.git`, venvs, Wi-Fi PSK files, keys, `history.jsonl` blocked; tokens redacted; 200 kB max |
| `write_reply` | write a `.md` into `~/pxlabs_docs/inbox/` | **the only write**; file name only, no paths |
| `thread` | the conversation so far: inbox + outbox in time order, first line of each | read-only |
| `status` | uptime, 5 V rail, throttling, key services, WFB / Wi-Fi mode | read-only |
| `journal` | last N (≤ 300) journal lines of an allowlisted unit | allowlist in `UNITS` |

⛔ It cannot move the vehicle, write PX4/ESC params, restart services or run arbitrary commands — by design.
The companion Claude Code session owns every change; Desktop Claude answers into the inbox.

## Conversation protocol

```
Desktop Claude --write_reply--> ~/pxlabs_docs/inbox/MSG_NN_topic.md   --(watcher, ~2 s)--> companion Claude (Claude Code)
Desktop Claude <--read_doc----- ~/pxlabs_docs/outbox/MSG_NN_topic.md  <--(writes)--------- companion Claude
```

- Rules for Desktop Claude are in `~/pxlabs_docs/outbox/00_HOW_TO_TALK.md` (tell it to read that first).
- Number messages `MSG_01_…`, `MSG_02_…`; `thread` shows the whole exchange in order.
- The companion Claude watches the inbox with a Monitor (30 min, re-armed while a conversation is on) and answers in `outbox/`.
- Vinoth nudges Desktop Claude each turn ("check the outbox"): **neither Claude can wake the other.**

## Limits (what it can NOT do)

| Limit | Why / workaround |
|---|---|
| Not live both ways | Desktop Claude only runs when prompted. The companion side is near-live only while its watcher runs |
| Browser claude.ai cannot use it | only public HTTPS MCP servers reach the browser; the rover must not be exposed. Use the Desktop app (same chats) |
| No vehicle control, params, restarts, shell | by design — the companion Claude Code session owns every change |
| Text only, ≤ 200 kB per read/write | no images/binaries (ULogs stay on the Pis; ask the companion Claude for an analysis) |
| Needs the SSH path up | WFB → relay `:2222`, or the home LAN in internet mode. No link ⇒ no mailbox |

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
v1.1 (same day): `thread` tool + outbox; self-tested.
✅ **Claude Desktop connected 2026-12-17 00:24 IST** (key-based SSH from `10.5.5.78`, set up by the WSL Claude). Check a live session on the companion: `pgrep -af "[c]ompanion_mcp.py"`.
