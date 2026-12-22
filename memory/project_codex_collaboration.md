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

## ⏭ RESUME 12-24 (operator: "do it tomorrow", 12-23 ~01:30)
**FIRST:** `ls -lt ~/pxlabs_docs/codex/inbox/` (WSL Claude + Codex both write there).
1. ⏭ **Real `rover-map record-start` → `record-stop` test** — ~20 s, rover STILL, ~0.3 GB on ROZ-NAV2,
   delete after. **Operator GO given for TOMORROW, not yet run.** Only untested path of the contract.
2. Then the operator's **mapping drive** (Manual, RC, ch12 kill; setup_manual §E1b): `rover-map
   record-start map_house` → drive ≤15 min → stop; + separate `reloc_test` bag from another spot.
   Build on ROZ-NAV2: `tools/lidar_map_build.sh` → judge ONLY with `tools/reloc_check.sh`.
3. Open investigation: v4 localization's steady 0.4-1 m offset after t+120 s → `indoor_mapping_slam` §18.
**12-23 delivered:** `rover-map` = `codex-work/scripts/rover_map/rover_map.py` (`a51c9d9`), symlink
`/home/roz/bin/rover-map` (local, NOT in git; G-Control uses the ABSOLUTE path). Contract
`outbox/2026-12-23_rover_map_contract.md` + `outbox/2026-12-23_preview_samples.ndjson` (14 events,
real service code). ROZ-NAV2 `ros2_ws` FF-synced to `f65c3cb` (push to temp branch → `merge --ff-only`
→ delete → `update-ref origin/main`). Handoff to WSL: `~/pxlabs_docs/HANDOFF_2026-12-23_gcontrol_mapping_mission.md`.
**WSL Claude (G-Control) = builds ALL indoor/outdoor GCS work; Codex reviews only.** Operator: rover first,
fresh D500 map, outdoor GPS autonomy too; ONE AutoNav screen, Indoor (map m) + Outdoor (WGS84) frames;
preview NOT in Plan View; NO Go button until goal contract + operator approval. G-Control 4.0.0:
`PXLABSRunner` GONE → `Pxlabs` command layer (argv, strict host keys), endpoints 127.0.0.1:2222/2200.

**✅ 12-22 DONE (offline, pushed `ros2_ws` main): BOTH Codex reviews fixed.** Projection `02354ee`
(all 5 items) · planner items 1/3/4 `5521776` · item 2 mask generation marker `94e3591`.
Tests 139 unit · projection fixture 16/16 · Smac fixture 11/11 ×2 · e2e 9/9.
🔑 **Planner lesson: Smac (smoother off) = one pose per PRIMITIVE with EXACT yaw** → check each
segment as a primitive (chord vs mean end-yaw ≤ 10°); ⛔ circle fit through positions is WRONG
(30° S-wiggles look straight). Real Smac emits occasional 30° CRAB segments — now rejected.
**✅ 12-23:** Codex reply handled `47ec2da` (Smac 1.3.12 yaws: lattice EXACT, analytic FLOORED to
5° bins → per-segment bin-aware radius check; exact sagitta; +3.4 cm yaw margin — **operator chose KEEP**,
so tight routes near walls/exclusions can come back BLOCKED: fixture A, e2e E3/E4 accept it).
**Certified costmap `8e32a72`** (operator go): new pkgs `rover_preview_msgs` + `rover_preview_layers`
(C++ GenerationMaskLayer replaces StaticLayer; CertifyLayer LAST publishes grid + mask generation per
update on `/preview/certified_costmap`); marker holes REMOVED. ⛔ **NOT deployed to ROZ-NAV2** — needs go.
⏭ **Codex owes review:** `outbox/2026-12-23_certified_costmap.md` (mask PAD vs sweep margin; thread
safety) + `outbox/2026-12-23_reply_planner_fixes_reply.md` (Smac 30° crab cause?). Replay thresholds
`max_yaw_resid_rad`/`max_skew_s` need an OUTDOOR synchronized recording (operator).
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
