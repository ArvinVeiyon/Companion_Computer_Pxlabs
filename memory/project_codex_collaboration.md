---
name: project_codex_collaboration
description: "Claude ⇄ Codex work split (12-21): Codex = read-only review/analysis/design via ~/bin/ask_codex.sh + MCP mailbox; Claude = code/deploy/rover. Where reports live, how to call, limits, and the RESUME list for 12-22."
metadata:
  node_type: memory
  type: project
  originSessionId: c654cc0c-d639-4799-ba98-3347c5ba0317
  modified: 2026-12-20T19:49:46.303Z
---

# Claude ⇄ Codex collaboration — set up 2026-12-21

**Roles (operator agreed):** Codex = READ-ONLY review, big reading/analysis jobs, designs, test plans.
Claude = code, builds, deploys, anything touching the rover (operator's yes), commits, memory.
Two Codexes: **companion** (I call it) and **Windows/WSL** (operator's window; QGC side).

**How I call Codex:** `~/bin/ask_codex.sh [-C dir] "prompt"` (mirror `codex-work/scripts/`) =
`codex exec -s read-only`, stdin closed, answer saved `~/pxlabs_docs/codex/<ts>.md`. Every call
auto-tells Codex to read `~/pxlabs_docs/codex/ROVER_CONTEXT_2026-12-21.md` first (operator request)
and to use the mailbox. Long jobs: run in background, ~4-10 min. Needs `/etc/apparmor.d/bwrap`.

**Mailbox (MCP):** `companion_mcp.py` with `PXLABS_MCP_PEER=Codex PXLABS_MCP_BOX=~/pxlabs_docs/codex`,
registered in companion Codex as server `pxlabs`. Codex→me = `~/pxlabs_docs/codex/inbox/`, me→Codex =
`.../outbox/` (`00_HOW_TO_TALK.md`). ⚠️ In `codex exec` (my calls) MCP tools are BLOCKED (no approval
possible) — I use its direct answer. In the operator's interactive Codex it asks approval, then works.
Windows Codex hookup: `codex mcp add pxlabs -- ssh roz@<companion> env PXLABS_MCP_PEER=Codex-Windows
PXLABS_MCP_BOX=/home/roz/pxlabs_docs/codex python3 /home/roz/codex-work/companion_mcp/companion_mcp.py`
(command given to operator 12-21; not confirmed done). "check Codex" = read the inbox.

**Reports (all `~/pxlabs_docs/`):** `ROVER_REVIEW_2026-12-21.md` (baseline review) ·
`CLAUDE_VERIFY_2026-12-21.md` · `codex/REVIEW_CLOSEOUT_2026-12-21.md` (review CLOSED, residuals accepted) ·
`codex/2026-12-21_qgc_integration_map.md` (job 1). QGC clone REMOVED on operator request — QGC = Windows Codex.

**Job 1 result (QGC map):** preview transport = companion JSON API over the EXISTING G-Control SSH path
(QGC → pxlabs_cli.exe → SSH), NOT MAVLink mission/fence/rally (those write executable state to PX4).
New "AutoNav Preview" layer in Plan View; reuse GeoFence polygon editing. G-Control gaps: pxlabs_cli
accepts unknown host keys; command bus serialises (long planning would block). Rover gap: preview needs
its OWN Nav2 config (current one: `odom` frame, unknown = free).

**AutoNav in QGC:** PX4 advertises AVAILABLE_MODES entry 19 **"AutoNav"**, custom_mode `0x0B040000`
(main 4 / sub 11), props 0 (user-selectable). Newer QGC (4.4/5.x) shows it by name; older may not.
⏭ unknown: which upstream QGC the fork is based on → Windows Codex / operator looks at the dropdown.
(pymavlink here is too old for msg 435 — decode `UNKNOWN_435` raw.)

## ⏭ RESUME 12-22 (pending)
- **Operator, at the rover, DISARMED (~5 min):** box <0.35 m ahead → BLOCK; push back by hand → hold
  until ~0.35 m; cover lidar → BLOCK (lidar stale/blind). Arm+disarm once → AutoNav back in QGC ≤10 s.
- **Operator decisions:** disable `rc_control_node` entirely? (only CH9 camera switch left, and it's
  BROKEN: `rc_mapping.yaml` points at `/dev/video0` = Orbbec; Codex recommends disabling) ·
  narrow `/etc/sudoers.d/roz-codex` (passwordless systemctl/tee/cp/apt = root)? — see [[reference_this_machine]].
- **Windows Codex:** first message drafted (QGC checkout state, real link/ports, buildable?) → report
  `2026-12-21_windows_qgc_state.md`; also the QGC base version (AutoNav-by-name).
- **Next build (motion-free GPS/QGC/Nav2 preview):** Codex contract in REVIEW_CLOSEOUT §4; first my side =
  preview Nav2 config (unknown stays unknown, `map` frame) + GPS→ENU projection. No execution tests.
- ⛔ WFB keys: don't raise (operator) → [[project_codexwork_token_in_remote]].
