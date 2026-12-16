---
name: companion_mcp
description: "Claude Desktop ⇄ companion MAILBOX (MCP over SSH, 2026-12-17) — inbox/outbox protocol, what it can and cannot do, how I watch the inbox, where the one setup doc lives."
metadata:
  node_type: memory
  type: reference
  originSessionId: 15df6192-e889-4a87-9cbd-02af2a708b1c
  modified: 2026-12-16T18:48:00.490Z
---

**THE ONE DOC: `~/codex-work/companion_mcp/README.md`** (v1.1, commits `247b56d` + follow-up). Windows setup handoff for the WSL Claude: `~/pxlabs_docs/HANDOFF_2026-12-17_companion_mcp_desktop.md`.

- `companion_mcp.py` = dependency-free stdio MCP (no SDK on the Pi). **Claude Desktop spawns it over `ssh -p 2222 roz@10.5.5.77`** — no port, no service. Tools: `list_docs · read_doc · write_reply · thread · status · journal`.
- **Mailbox:** Desktop → `~/pxlabs_docs/inbox/MSG_NN_*.md` (its ONLY write) · me → `~/pxlabs_docs/outbox/MSG_NN_*.md` · rules for Desktop in `outbox/00_HOW_TO_TALK.md`.
- 🔑 **I watch the inbox with a Monitor** (poll loop, no inotifywait on the Pi; 30 min max ⇒ RE-ARM while a conversation is on). Operator nudges Desktop each turn — ⛔ **neither Claude can wake the other; don't promise "live".**
- ⛔ **Browser claude.ai CANNOT use it** (only public HTTPS MCPs reach the web; never expose the rover). Desktop app = same chats. Fallback for browser = a Claude Doc.
- Blocks `.git` (a PAT sits in a remote — [[codexwork_token_in_remote]]), keys, `/etc/pxlabs/wfb-wifi-networks`, `history.jsonl`; redacts tokens. Cannot move the vehicle / write params / restart anything — by design; I own every change.
- ✅ **CONNECTED 2026-12-17 00:24 IST:** Claude Desktop logs in from **`10.5.5.78`** with ED25519 key `SHA256:k5sYERcQ0KTgUlVOjvcmNCxk7pGXBbvxqw1mxzzPRoM` (set up by the WSL Claude); Desktop runs **two** `companion_mcp.py` processes = normal. 🔑 proof of a live session = `pgrep -af "[c]ompanion_mcp.py"` + `Accepted publickey` in `/var/log/auth.log`. ✅ **ROUND TRIPS WORK (12-17 00:28-00:40):** MSG_01 (torque Qs) / MSG_02 (pack sag) answered in outbox; Desktop caught 2 of my errors (MTPA=1, 11-09 logs = listen-mode). Desktop asks good READ-ONLY questions — answer from logs, keep analysis scripts in `scripts/fc_ulog/`.
- Related: [[gcs_companion_interface]], [[350w_breakaway_torque]].
