---
name: project_codex_collaboration
description: "Claude ⇄ Codex work split (12-21): Codex = read-only review/analysis/design via ~/bin/ask_codex.sh + MCP mailbox; Claude = code/deploy/rover. Where reports live, how to call, limits, and the RESUME list (12-23: G-Control RC7 done, pending list; 12-24: outdoor Qs posted, map_pose replied "not yet")."
metadata:
  node_type: memory
  type: project
  originSessionId: c654cc0c-d639-4799-ba98-3347c5ba0317
  modified: 2026-12-23T05:17:15.969Z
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

## ⏭ RESUME (after 12-23 ~11:00 — operator: "we do later", NOTHING of mine blocks WSL)
**12-24 ~11:15-11:45 (DONE, offline):** ✅ WSL `nav_start_guard_request` (Codex R14-1: a Stop can overtake an older Start) → `stop_seq` in nav-status (+1 every stop/cancel incl. no-ops + every safety stop; RANDOM start per manager start) + `nav-start` stdin `{plan_id, stop_seq}` → refused `stale_start` / `plan_changed`; `plan_id` always a string, UNIQUE per load (`<place|mission>-<8hex>`) (`ros2_ws` `ee41761`, codex-work `4d6f8cd`; 43 unit + CLI race test) · ✅ `rover-map nav-watch` = keep-alive as ONE ssh session (replaces WSL's 2 Hz nav-status loop; asked WSL to switch) · 🔑 rover-map's `nav2()` ssh INHERITS stdin ⇒ read any stdin BEFORE calling it · reply `outbox/2026-12-24_reply_nav_start_guard.md` (also: tonight needs deploy go + localisation on the loaded map + eph ≤3 or Start is refused) · ✅ CLI + integ reruns PASSED with unique plan_ids. · 📕 repo doc = `setup_manual` §C6c (`87b8b66`). WSL built G-Control AutoNav panel (test copy, `inbox/2026-12-24_wsl_gcontrol_autonav_built.md`).
**12-24 ~10:10-11:15 (DONE, all offline, nothing deployed):** ✅ WSL `keep_plan_after_stop` → plan KEPT after every stop, nav-start = continue (replan to current step / restart wait), dropped only by new load / nav-cancel / restart; status `stopped`, `plan_loaded`, `resumable`, `job.resume` (`ros2_ws` `5c3d0cc`, reply `outbox/2026-12-24_reply_keep_plan_after_stop.md`) · ✅ WSL `nav_stop_request` → `rover-map nav-stop` (= G-Control Stop, keeps job, reason `operator_stop`; `1e3a4ab` + codex-work `a2afd5d`, reply `outbox/2026-12-24_reply_nav_stop.md`); 34 unit + integ + CLI tests · contract `outbox/2026-12-23_rover_map_contract.md` updated in place · HOLD button REMOVED from G-Control (operator) · "throttle-drop test" RENAMED **AutoNav stop test** (a-e; my (c) = `kill -STOP` the manager, needs permit deployed; suggested (f) freeze Nav2 ≤0.5 s). Operator asked "Python OK or C?" → keep Python (supervisor; time-critical parts are C++). Then desk items 1-3 for the evening → `todos.md` top.
**12-24 ~00:10-00:35:** ✅ `scan.mount` in `rover-map live` (`outbox/2026-12-24_reply_live_scan_mount.md`) · ✅ 3/9 null rates = `field_record.sh status` ignored the image topics → `ros2_ws` `c6f63d5` (fake-pid tested; WSL to confirm on a real bench) · ✅ posted `outbox/2026-12-24_outdoor_autonav_questions.md` (5 Qs + operator GPS-degrade rule + PX4 Land-fallback finding) ⏳ awaiting WSL answers · ✅ **REPLIED `outbox/2026-12-24_reply_map_pose.md` (not yet; RTAB-Map reloc once `reloc_check` passes; ⬜ build later)** to `inbox/2026-12-24_wsl_map_pose_request.md` · ✅ places A built `049598d` + B/C answered (`outbox/2026-12-24_reply_places_mission_3d.md`) · ✅ unified design: missions store `17b7630` + limits + build plan (`outbox/2026-12-24_reply_unified_design.md`); ✅ desk step 1 BUILT offline (`5145e1e`/`34573eb`) + start-sequence rule; reply `outbox/2026-12-24_reply_start_sequence_and_nav_commands.md`; ⏳ deploy = operator go after loc + wheels-up tests (optional `map_pose` in `rover-map live`; asks WHICH localisation feeds it = OPERATOR PRIORITY CALL; honest state: reloc not passed, v4 has the unexplained 0.4-1 m offset → `indoor_mapping_slam` §18).
**FIRST:** `ls -lt ~/pxlabs_docs/codex/inbox/` (WSL Claude + Codex both write there). Act on WSL requests.
**12-23 RC7 DONE (all in reply `outbox/2026-12-23_reply_gcontrol_rc7_requests.md`):** R1 `record-status
--fast` (0.44 s) · R6 answers · Stop bug (pid file deleted while bag still writing → `ros2_ws` `7519761`) ·
R2 `rover-map live` (5 Hz NDJSON, `/scan_lidar` min-downsampled 251 beams + `/odom`, 4.3 KB/s; streamer
`live_stream.py` fed over SSH stdin — nothing deployed on ROZ-NAV2) · R3 `build-start/-status/-stop`
(job around `lidar_map_build.sh`; 🔑 a bg job of a non-interactive shell starts with SIGINT IGNORED →
`env --default-signal=INT`) · `list` = registry `maps/.gcontrol_maps` (seed house_map_v4; `--all` = 23 dbs) ·
R4 `map-get` (throwaway rtabmap on a COPY → `/rtabmap/get_map` → nav2_map_server PNG+YAML in companion
`~/map_export/<name>/`; v4 = 83×116 @0.05, 11 s cold; 🔑 NO db has `Admin.opt_map`, `rtabmap-export` BROKEN
on ROZ-NAV2) · R5 `reloc_check.sh --save` → `<map>.reloc.json`, `build-start` writes `<map>.source.json`;
own bag ⇒ passed false · false-"dead" rate check FIXED (`8a16fd5`: 3 s fixed discovery missed topics at
load 5.8 → per-topic 4 s, publisher QoS, UNKNOWN → null). Commits `codex-work` up to `a3b266e`, `ros2_ws` `25993d9`.
Operator's own 40 s test bag 09:41 = real record start→stop PASSED (deleted on request).
**PENDING (none blocks WSL) → `todos.md` top:** ⬜ operator: `RELOC_MIN_ACCEPT_RATIO` (rover_map.py, None
⇒ passed null) · ⬜ operator GO: 20 s standstill record to confirm the rate fix under load · ⬜ at rover:
SSH-drop test (R6.4) · first REAL `build-start` on an images bag · mapping drive + separate `reloc_test` bag ·
⬜ desk: v4 0.4-1 m offset (`indoor_mapping_slam` §18) · reloc check as a G-Control job (only if asked).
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
