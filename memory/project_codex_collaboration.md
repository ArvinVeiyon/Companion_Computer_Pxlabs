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

## ⏭ RESUME 12-23 (operator: "continue tomorrow", 12-22 ~03:30)
**FIRST: read `~/pxlabs_docs/codex/inbox/` — 4 Codex reviews landed 12-21 22:32 → 12-22 00:06 and I said
"waiting for Codex" for hours without looking.** 🔑 **Before saying "waiting on Codex", `ls -lt` the inbox.**
Preview status + every number → `~/pxlabs_docs/codex/PREVIEW_NAV2_HANDOFF_2026-12-21.md` §6-9 (latest = §9).

**⏭ NEXT (operator agreed): fix the Codex review findings, ALL OFFLINE, each with its regression test:**
- `inbox/2026-12-22_projection_review.md` (alignment.py / projection_node.py): 🔴 NaN `heading_var` passes
  (NaN > x is False) · reject negative/non-finite uncertainties + invalid limits/odom/future stamps ·
  🔴 `stable_samples` counts timer TICKS re-reading one sample → count distinct new samples · add a wrapped
  YAW residual gate (stationary 90° error passes today) · attitude freshness (frozen stream hides quat reset) ·
  detect a 2nd map→odom AFTER alignment · fatal error must invalidate the epoch first · status JSON must not
  emit NaN (`allow_nan=False`) · re-entry/session/old-callback tests.
- `inbox/2026-12-22_preview_planner_v2_review.md` (core.py): 🔴 `sweep` covers cell extent at samples but
  NOT motion between samples → add a proven motion bound; pass `footprint` through all helpers ·
  🔴 `validate_path` fooled by yaws 0°→80°→0° on a straight line → tangent/orientation consistency,
  dedupe identical poses, check start vs the REAL rover pose, sideways margin · RADIUS_EPS 0.002 lets 0.299
  through → tighten · arrival-tangent formula exact only for equal steps → circle fit; tests (±10° wrap,
  unequal chords, straight→arc, single chord) · mask GENERATION bound to request+epoch; tests A→B→empty,
  latched replay after restart. Accepted: 10° yaw tol (START_TO_PIN only), 0.10 m, smoother off, 100/−1.
- Then layer C rest: SSH forced-command wrapper (+ dedicated key = operator), single-active lock →
  SUPERSEDED, revocation stream, live ROZ-NAV2 benchmark of a real request.
- Still unanswered by Codex: `outbox/2026-12-22_preview_service_AB.md` (5 service choices).

**Done 12-21/22 (offline, all pushed to `ros2_ws` main):** planner v2 `c7265a9` (11/11) · projection node
`5762c2f`+`f8e6c20` (12/12) · service A+B `7df797f` (76 tests) · ROS ports + `preview_request` + e2e 8/8 `ac5f9e4`.
🔑 **MEASURED 12-21: PX4 DDS timestamps are ALREADY companion/ROS time** (rx−ts 8.9 ms); `timesync
estimated_offset` = PX4 boot − companion, informational — adding it = 57 years off. Indoors PX4 publishes
NO `vehicle_global_position` at all.
🔑 **12-22 lesson: the e2e "exclusion clip" was a STALE-MASK check, not Smac step size** — when a fix changes
nothing and the failure sits at the identical spot, the input never changed.
**QGC (Windows Codex):** AutoNav label patch done (Flight Modes page "AutoNav (External 1)"); G-Control now on
QGC **5.1.5** `3a67d31` — ✅ **operator confirmed 12-22: Fly-view mode menu shows "AutoNav"** (Setup → Flight Modes page not yet checked). Heading: Codex = keep HEADING_UNTRUSTED; GPS course
fit = REPLAY EXPERIMENT first (strict criteria in `inbox/2026-12-22_qgc_heading_review.md`). Operator decides.
**Operator still owes (no rush):** heading-source decision · disarmed 5-min reflex check (box ahead → BLOCK;
push back → hold; cover lidar → BLOCK) · `rc_control_node` off? · narrow `/etc/sudoers.d/roz-codex`? →
[[reference_this_machine]] · outdoor open-field 2-min D500 bag (optional) · keep WFB-key notes in public backup?
- 🔑 **Operator pattern 12-21: "give it to Codex, review, then I approve"** — Codex drafts/audits, I verify, operator decides.
- ⛔ WFB keys: don't raise (operator) → [[project_codexwork_token_in_remote]].
- ⏸ Own flashable OS image: parked (todos.md 12-21 section).
