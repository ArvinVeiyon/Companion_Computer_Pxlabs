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

**Reports (all `~/pxlabs_docs/`; index `codex/README.md`):** `archive/ROVER_REVIEW_2026-12-21.md` (baseline review) ·
`archive/CLAUDE_VERIFY_2026-12-21.md` (both archived 12-21) · `codex/REVIEW_CLOSEOUT_2026-12-21.md` (review CLOSED, residuals accepted) ·
`codex/2026-12-21_qgc_integration_map.md` (job 1). QGC clone REMOVED on operator request — QGC = Windows Codex.

**Job 1 result (QGC map):** preview transport = companion JSON API over the EXISTING G-Control SSH path
(QGC → pxlabs_cli.exe → SSH), NOT MAVLink mission/fence/rally (those write executable state to PX4).
New "AutoNav Preview" layer in Plan View; reuse GeoFence polygon editing. G-Control gaps: pxlabs_cli
accepts unknown host keys; command bus serialises (long planning would block). Rover gap: preview needs
its OWN Nav2 config (current one: `odom` frame, unknown = free).

**AutoNav in QGC:** PX4 advertises AVAILABLE_MODES entry 19 **"AutoNav"**, custom_mode `0x0B040000`
(main 4 / sub 11), props 0 (user-selectable) — re-verified 12-21 over tcp:5760. ✅ **AutoNav = "External Mode 1"
PERMANENTLY** (`COM_MODE0_HASH` = −1639016601 = FNV-1a("AutoNav"); params are `COM_MODE0..7_HASH`, 0-based).
The fork HAS `StandardModes.cc` (Fly-view menu = live names); the Flight Modes SETUP page = static PX4 enum.
⏭ unknown: which upstream QGC the fork is based on → Windows Codex / operator looks at the dropdown.
(pymavlink here is too old for msg 435 — decode `UNKNOWN_435` raw.)

## ⏭ RESUME 12-22 (pending)
- **Operator, at the rover, DISARMED (~5 min):** box <0.35 m ahead → BLOCK; push back by hand → hold
  until ~0.35 m; cover lidar → BLOCK (lidar stale/blind). Arm+disarm once → AutoNav back in QGC ≤10 s.
- **Operator decisions:** disable `rc_control_node` entirely? (only CH9 camera switch left, and it's
  BROKEN: `rc_mapping.yaml` points at `/dev/video0` = Orbbec; Codex recommends disabling) ·
  narrow `/etc/sudoers.d/roz-codex` (passwordless systemctl/tee/cp/apt = root)? — see [[reference_this_machine]].
- **Windows Codex: ✅ CONNECTED 12-21** (its first mailbox message landed 22:03:
  `inbox/2026-12-22_preview_service_design.md` — asks me to own preview steps 2+3) — ✅ ANSWERED 12-21 `outbox/2026-12-22_reply_preview_service_design.md`: wire contract AGREED, 6 changes, 🔴 heading-source blocker; await its review.
  Still open from it: QGC checkout state / ports / QGC base version (`2026-12-21_windows_qgc_state.md` never came).
  ⏭ **Sent 12-21: `outbox/2026-12-21_qgc_autonav_mode_label.md`** — relabel "External Mode 1" → "AutoNav" on
  QGC's Flight Modes page (that page shows PX4's static `COM_FLTMODE` enum; FC sends the name fine). Await its reply.
- **Preview build: step 1 ✅ 12-21** (`ros2_ws` `7492fad`, fixture 5/6, Codex review `20261221_213559.md`) →
  `~/pxlabs_docs/codex/PREVIEW_NAV2_HANDOFF_2026-12-21.md`. ⏭ step 2 GPS→ENU node, step 3 preview service.
- **Doc housekeeping:** Codex audit asked 12-21 (read-only list) → I review → operator approves removals.
- 🔑 **Operator pattern 12-21: "give it to Codex, review, then I approve"** — Codex drafts/audits, I verify, operator decides.
- ⛔ WFB keys: don't raise (operator) → [[project_codexwork_token_in_remote]].
