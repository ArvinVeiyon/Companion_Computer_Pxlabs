# TODO List
> ⛔ **The old "do these AFTER a full OS backup" framing is GONE** — it had not applied for months and
> was gating nothing. **Read the REQUIREMENTS REALIGNMENT below; that is the plan.** Everything under
> the older headings is detail, not the agenda.
> 🧹 **Pruned 2026-09-10: 793 → ~540 lines.** Removed were completed items, deleted items, two
> session logs and the withdrawn "camera was rotated" claim. **Every ⛔ "do not reopen / do not
> re-propose" warning was kept** — those are what stop work being redone.

---

# ⏭⏭ 2026-12-24 — OUTDOOR AUTONAV: PX4 POSITION-LOSS FALLBACK + WSL ITEMS → `px4_rover_control_scope` · `project_codex_collaboration` RESUME
> Operator requirement 12-24: **GPS degrades mid-mission ⇒ WAIT, or keep navigating on odom/VIO — NEVER drive on a bad position.** PX4 cannot provide it (falls to Land; rover has no Land case ⇒ may keep driving — code-read, untested; `autonav_reference.md` §10, `ros2_ws` `13ff6a7`).
- ⬜ **OPERATOR GO — wheels-UP test of the eph>5 m → Land fallback** (arming; bridge rules apply, setup_manual §D6). Does the rover stop or hold the last throttle? 🔑 until done: no armed outdoor AutoNav without a hand on ch12.
- ⬜ **BUILD (after the test) — companion "WAIT":** watch `vehicle_local_position.eph`, stop + report BEFORE 5 m. Code only, no param.
- ⬜ **OPERATOR DECISION (only for "keep going without GPS") —** (a) `EKF2_EV_CTRL` 4→9 (⛔ SHARED WITH THE DRONE) or (b) `local_position_is_optional` in `autonav_mode` (companion owns the stop, PX4 net gone).
- ⏳ **WSL answers to the 5 outdoor questions** (`outbox/2026-12-24_outdoor_autonav_questions.md`: mission shape · origin · abort path · link loss · pre-Go eph display). Shapes the goal/Go interface (not built).
- ✅ **REPLIED 12-24 (`outbox/2026-12-24_reply_map_pose.md`): "not yet; source = RTAB-Map reloc once `reloc_check` passes"** · ⬜ BUILD it after that — WSL `map_pose` request (`inbox/2026-12-24_wsl_map_pose_request.md`): which localisation feeds a rover pose on a saved map (RTAB-Map reloc / AMCL / other). Blocked on reloc pass rule + the v4 0.4-1 m offset.
- ⏳ WSL to confirm the null-rates fix (`c6f63d5`) on a real recording bench.
- ⏸ **LATER (operator 12-24, 'we work it out later') — 2nd Pi into MAVLink:** G-Control/QGC command + control of ROZ-NAV2 over MAVLink instead of the SSH bus. ⏳ waiting on WSL's list of ALL QGC commands. Plan (phases P0-P3, message choices, signing, never the autopilot's mission protocol, WFB budget) → `project_pi2_mavlink_integration`.
- ⛔ **NAV2 RULE (operator 12-24): MAST DOWN for every indoor autonomous run.** Costmaps see nothing above ~0.40-0.46 m from the floor (voxel `max_obstacle_height` 0.45 in base_link, both scans thin slices) ⇒ mast up (687 mm) hits table edges unseen. Mast up indoors needs voxel → 0.80 m (`z_voxels` 16) + restart, operator go first. Footprint 0.730×0.450 encloses measured 0.719×0.405 — keep. → `outbox/2026-12-24_reply_footprint_check.md`
- ✅ **12-24 23:10 LOCALISATION WORKS on the new map** (supersedes the EVENING RESULT line below): both reloc bags landed. Operator spotted the 35 % image crop was STALE after the 12-19 front-edge mount (no plate in view) ⇒ rebuilt `Indoor_House_nocrop.db` (ROZ-NAV2). visicp after first fix 319/319 + 144/144 = meets the operator's rule (≥0.95 AFTER the first fix, every reloc bag). Live parked check OK (28 s to first match, 89 % lidar-on-wall). ⬜ OPERATOR GO: mark passed · put crop 0 + visicp (`Reg/Strategy 2`, `LoopClosureIdentityGuess false`) into `rtabmap_{mapping,localization}.yaml` · deploy. 🔑 `map_eval.sh` `vis` on a lidar-built map is INVALID (inherits `Reg/Strategy 1` from the db) — ⬜ fix the tool. → `outbox/2026-12-24_reply_map_eval_Indoor_House.md`
- 🟡 **12-25 00:20 DEPLOYED, map-nav stack not started (operator: all but the wheels-up test):** ROZ-NAV2 updated + built (no internet there: `git push ssh://roz@10.10.10.11/home/roz/ros2_ws main:refs/remotes/origin/main`, then `merge --ff-only`), new autonav_mode BUILT in the ws. ✅ 00:18 AutoNav SWITCHED to `map_nav.yaml`, registered with PX4, params read back OK (`sudo ~/ros2_ws/tools/deploy/autonav_map_nav.sh off` = undo; old program `~/deploy_backup_20261225/`). ⚠️ With it on, the old `rover-nav2` runs do NOT move. ✅ 00:26 Manual drive live-matched: 394/394, 18.5 m, 3 rooms, operator confirmed the start position; ⚠️ ONE position_jump at the upper doorway (map ~0.76,-0.6), size not logged, ~1.5 s to re-localise ⇒ AutoNav would have STOPPED there. ✅ 00:40 repeat (door open, 17.7 m): 432/433; doorway steps ≤0.18 m / 4° = OK (only ONE round trip). The one jump = 0.05 m / 15.4° (limit 15°) in the START ROOM while SPINNING fast; same pattern in the mapping-bag replay (15.1° in a 48° turn) ⇒ fast turning, not the door. AutoNav cannot spin on the spot ⇒ limit stays 15°. Drive 1's jump: size not logged, cause open. ✅ **OPERATOR ACCEPTED `Indoor_House_nocrop` AS PASSED (12-25)**; `rover_map.py` pass rule LIVE (0.95 after first fix, ≥100 frames, every bag; `tools/map_result.py` stores results; UNCOMMITTED in ros2_ws + codex-work with the `live_match.py` step log). Draft no-go areas A-D: `outbox/20261225_nogo_draft.png`, waits for operator: where is the glass door, what are C + D. Operator 12-25: balcony door + the door of ANOTHER room are now CLOSED (open in the map); 🔴 **B = MASTER BEDROOM (door closed), NOT the balcony** (operator correction); ✅ **BALCONY = C, left end of the large room, GLASS, closed** (operator). Exact polygons PROPOSED `outbox/20261225_nogo_proposal.{png,json}` (C from x=-1.9, 0.6 m provisional) ⇒ waits for operator yes, then build offline (planner + controller, Start refused without zones). Plan: keep the map, no-go over both. ✅ **NO-GO ZONES APPROVED + BUILT OFFLINE 12-25, PUSHED `c551109`, NOT deployed** (setup_manual §C6c; `~/map_export/Indoor_House_nocrop/nogo.json`, ⛔ house layout stays OUT of git). ⚠️ **The map image BLOCKS the upper doorway** (false specks ~x 0.75 y -0.6): candidate with 40 cells cleared where the body drove ≥2 runs = `~/map_export_candidate/`, needs operator yes (new sha). Opening ~0.60 m on the map vs 0.45 m rover: Nav2 gives up there in sim ⇒ FIRST AutoNav drive inside the LARGE ROOM. ✅ doorway width from the recorded lidar, 4 passes: 0.70-0.75 m (map draws 0.60; lidar height only), ⛔ no tape (operator). The specks were in the FIRST mapping pass only, gone in the 3 later ones ⇒ ⬜ automatic clean-up in the map build. ⏭⏭⏭ **START HERE NEXT SESSION (operator, end of 12-25): "I will not ask you for every map creation, all are done from QGC for any location ... now you do a lot, it is not possible." ⇒ FIRST JOB = `map-create` job (build → clean → export by itself after Stop) + `zones-get/put` + automatic position test + accept; done = the operator maps a NEW place alone. Full table + order: `ros2_ws/docs/autonav_goal.md` Revision 2026-12-25. WSL builds the screens (its conditions: `inbox/2026-12-25_wsl_reply_automatic_map_creation.md`). Owed to WSL: lowest visible object, old-map archive list.** 🎯🎯 **OPERATOR 12-25: "main purpose is OUTDOOR navigation with path finding, drives itself without human intervention, along with GPS"** ⇒ judge every indoor task by what it gives outdoors; Codex plan review = `codex/20261225_011925.md`: CHANGE ⇒ one position contract (GPS|map, never blended) → zones/boundary in both coordinate types → outdoor planning without motion → wheels-up + stopping distance → first GPS waypoint; full map-create AFTER. ✅ **OPERATOR 12-25: they SELECT indoor or outdoor per mission; no automatic switching, no crossing missions.** ✅ **ORDER, operator via WSL 12-25: "satisfy both but solve current indoor"** ⇒ one design for both, INDOOR FINISHED FIRST: position line (map) → 4 approved zones → wheels-up → slow floor drive in the large room (incl. closed door + cardboard box on the path) → outdoor. WSL told: `outbox/2026-12-25_plan_change_outdoor_first_and_position_contract.md`. ⚠️ `~/map_export_candidate` (40 cells) is SUPERSEDED: body shrunk 8 cm, 1 pass = 14 cells, 0 hit again; ⛔ zone A extension DROPPED (operator: rover never goes there, gap too narrow; verified 0 reachable cells) and no more questions about furniture/doors; use only the 13 upper-doorway cells. 🟡 **Position arbiter `rover_nav_manager/position.py` WRITTEN offline 12-25, Codex GO, WIRED for the saved map + `rover-map live` (merged, live). Replay: right map 7 s, wall fit 94 %; house_map_v4 / Bench_Test1 0/156.** ✅ **LIVE POSITION DEPLOYED + RUNNING 12-25 02:21 (operator go): `rover-map loc-start/loc-status/loc-stop`, display_only = can never drive, ~1 core on ROZ-NAV2, not at boot, blocks record-start; `ros2_ws` `744dde6` both Pis, `codex-work` master `5f58e88`.** ✅ First live Manual drive 12-25 ~02:25: operator "all good"; epoch +6 = ~3 interruptions, cause unknown (not recorded) ⇒ ⏭ NEXT DRIVE: record `rover-map live` FIRST. ✅ **OLD `rover-nav2` STOPPED + DISABLED on ROZ-NAV2 12-25 02:31 (operator; undo `sudo systemctl enable --now rover-nav2`)**: longest `/scan` gap 1.18→0.08 s, matches 52/52, no more `estimated` while parked. Re-measure once the map Nav2 runs beside it. Operator: no extra recorded drive now. ⏭ WSL installs the app → zones get/put → map-create → old-map list for the operator → smallest visible object (WSL asked). 🔴 **OUTDOOR BLOCKER = HEADING: FC yaw untrusted, `heading_source` 'none' ⇒ GPS never valid; ⏭ build 'cog' (GPS course while driving straight), offline.** Dev copy: worktree `~/.cache/rover_map_dev`, branch `map-create`. 🎯 **OPERATOR 12-25: map creation must run ENTIRELY from G-Control, without Claude** (record → build → clean → export → draw glass zones → position test on the first Manual drive); proposal to WSL = `outbox/2026-12-25_proposal_automatic_map_creation.md`, NOT built. ⬜ is x 0.8-1.3 y 0.7-1.9 (before the wardrobes) floor?
- ✅ **12-24 late: Codex HOLD findings fixed, pushed `866ca8a`** (Codex last check: commit GO, deploy + wheels-up GO after operator yes, `codex/20261224_235249.md`) (`ros2_ws`, setup_manual §C6c): Start = 3 agreeing matches · setup read back (map names, permit ≤0.30, position wait) · permit per goal, stamp-based, 2 s quiet between goals · no-crop + `rtabmap_visicp.yaml` in the repo, exact files replayed 294/294 + 147/147. Old maps need `rtabmap_legacy_crop.yaml`. ⏭ operator: commit → deploy (`autonav_mode/config/map_nav.yaml`, service must load it) → wheels-up stop test → live matching while driving Manual → stopping distance. ⬜ same-name map swap NOT detected · `rover_map.py` pass rule · keepout zones (glass balcony). ⛔ never `colcon build` autonav_mode in the ws (live service runs that file): scratch `~/.cache/autonav_scratch`. `Indoor_House_nocrop` added to G-Control's list (`.gcontrol_maps`).
- ✅ **12-24 Start guard `5540961` (NOT deployed):** Start needs an ACCEPTED match from `/info`; last match > 5 s ⇒ stop. RTAB-Map publishes a pose BEFORE any match (~3.5 m off) ⇒ ⛔ never read `/localization_pose` as "localised". ⬜ `rover_map.py` pass rule after first fix.
- 🟡 **12-24 EVENING RESULT:** map `Indoor_House.db` (ROZ-NAV2, 127 MB, bag `20261224_193503_Indoor_House` 194 s) BUILT ✅ · relocalization bag **NEVER LANDED** (no 2nd recorder session) ⇒ map **NOT JUDGED**. Told WSL + next-session plan + asks R-L1..L4 → `outbox/2026-12-24_mapping_run_reloc_missing.md`. 🔑 **Operator: relocalization is mandatory every mapping session; confirm each bag landed before moving the rover.** ⏭ next: reloc bag(s) vs `Indoor_House` if the room is unchanged → `map_eval.sh`.
- ⏭⏭ **12-24 EVENING (operator at rover) — TOOLS READY (built 12-24 morning):**
  - 🗺️ **Map drive** (setup_manual §E1b): mapping bag ≤15 min + SEPARATE reloc bag from another spot → `rover-map build-start` → on ROZ-NAV2: `tools/map_eval.sh <map.db> <reloc bag> --self <map bag>` (variants vis · icp · visicp; fixes/ratio, 1st fix, longest gap, odom-checked JUMPS, accuracy vs OPTIMISED poses via `rtabmap-export`, cross-variant AGREEMENT) → pass rule with operator. ⚠️ ROZ-NAV2 `ros2_ws` is at `c6f63d5` — ⛔ don't `git pull` there blind (configs the live `rover-nav2` reads); ✅ COPIED 12-24 ~11:40 (sha256 = ros2_ws `66d01ac`; checked: syntax, imports, `rtabmap-export` present). ⚠️ ROZ-NAV2 checkout now DIRTY: `M tools/rtabmap_info_count.py` (backup `.bak_c6f63d5`) + untracked `map_eval.{sh,py}` — before any pull there: `git checkout -- tools/rtabmap_info_count.py && rm tools/map_eval.sh tools/map_eval.py tools/*.bak_c6f63d5` (all identical to the repo). AMCL variant NOT built. ✅ PIPELINE VERIFIED on v4 (vis, 12-24): reloc 603/632 fixes (0.95), 1st fix 0 s, gap-max 22 s, jumps med 1 cm (2 > 0.30 m); --self accuracy vs optimised poses med 2 cm / p90 8 cm / max 39 cm, yaw med 0.9°, 0 yaw outliers = matches §18 (independent re-derivation). ⚠️ frame count is CPU-dependent (632 vs 468 on the same bag under load) ⇒ compare RATIOS, run with the rover idle.
  - 🛑 **AutoNav stop test** (wheels UP, operator's go): run `python3 tools/autonav_stop_test.py` on the companion (READ-ONLY logger; detects left_autonav/disarmed/permit_lost/cmd_vel_lost/cmd_vel_zero, measures PX4 `rover_throttle_setpoint`→0 and all-4-wheels-stopped, flags HELD = FAIL; CSVs `~/rover_data/stop_test/<ts>/`). Fake-PX4 tested (stop 451 ms / HELD / not-measurable all correct). 🔑 `esc_status` FLOWING 25.8 Hz on 12-24 (10-24 silent fault not seen today). (c)+(e) need the nav manager + permit deployed; a/b/d work today.
  - 🛡️ **nav-start guard + `nav-watch` BUILT 12-24 (offline):** Stop-overtakes-Start race closed (`stale_start` / `plan_changed`). ✅ CLI + integ reruns passed. DEPLOY TONIGHT (operator go) = manager + map Nav2 + permit; Start is refused unless RTAB-Map is localised on the LOADED map and `eph` ≤ 3.0 ⇒ order: map drive → build → deploy on that map → stop test.
  - ✅ **Companion WAIT BUILT (offline):** `autonav_mode` `position_wait.*` (`position_wait.hpp`, default OFF): zero above eph 3.5 m / stale / !xy_valid / NaN, release ≤3.0 m for 3 s (= manager `eph_max` 3.0). 5 gtests; built only in a SCRATCH install (live install untouched — the service runs the ws build and auto-restarts). ⬜ deploy = operator go + wheels-UP check of the zeroing path (can't run offline: no PX4 registration). ⚠️ enabling can block indoor runs at eph 3.5-5.
- (12-24 morning plan, superseded by the line above) **NEXT (operator, 12-24 morning): NEW MAP.** G-Control `record-start` (images + /scan_lidar), drive the room slowly ≤15 min, RC Manual, ch12 ready; THEN a SEPARATE 1-2 min recording from another start spot (= honest reloc test). Me: `build-start` → compare camera-only vs camera+lidar ICP vs `Reg/Strategy 2` (+ AMCL fallback) against OPTIMISED poses (never `Node.pose`) → pass rule with operator → places must be RE-MARKED on the new map (tell WSL).
- ⬜ **GEOFENCE — recommendation given 12-24, operator: "later":** `GF_ACTION` 0 → **2 (Hold)** (1 warns only · 3 RTL = straight line no avoidance · 4 Terminate = DRONE FALLS (GF_* shared) · 5 Land = the unhandled rover bug). ORDER: wheels-up HOLD test FIRST → set 2 (explicit yes) → outdoor check with `GF_MAX_HOR_DIST` temp 3 m, walk across, then restore 30. Caveats: circle around HOME (GPS, outdoors only) · Hold needs eph<5 else → Land · triggers in Manual too · drone shares it. Live now: GF_ACTION 0, GF_MAX_HOR_DIST 30, GF_SOURCE 0, GF_PREDICT 0, COM_HOME_EN 1.
- ⏸ **VESC `l_current_max` 25→30 A all four — operator: later.** Dry-run done 12-24 (FR/FL/RR read 25; backups `configs_live/*_20261224_0110_l_current_max_pre.xml`); ⚠️ RL (13) NOT on USB — reconnect first; then explicit yes; `diag/set_mcconf_field.py <port> --expect-id <id> l_current_max 30`.
- ✅ **12-24 DESK STEP 1 BUILT (offline-tested, NOT deployed)** — ros2_ws `5145e1e`: `rover_nav_manager` (load/start/cancel/plan, START-SEQUENCE RULE: arm/AutoNav never drive, only `nav-start`; keep-alive 5 s; cancel on leaving AutoNav; fails closed on localisation/eph; 22 unit + 10 integ + 15 CLI tests) · `nav2_map_nav.launch.py` + `nav2_map_overlay.yaml` (map frame, unknown not free) · `autonav_mode` **motion permit** `motion_permit.required` (default OFF, compile-only, needs live PX4). codex-work `34573eb`: `rover-map plan-preview/goto-load/mission-load/nav-start/nav-status/nav-cancel`. Codex review `~/pxlabs_docs/codex/20261224_021511.md` (blockers fixed in manager). Offline tests: `src/rover_nav_manager/test/offline/{integ_test,cli_test}.sh`. Reply `outbox/2026-12-24_reply_start_sequence_and_nav_commands.md`.
  - ⬜ **DEPLOY needs operator go** (manager + map Nav2 + permit ON on ROZ-NAV2) AFTER: localisation on the working map (mapping drive + pass rule) · **AutoNav stop test** (G-Control name, PXL-GC-UM-001 rev C §2.5; was "throttle-drop"): wheels-UP, a) RC→Manual b) RC→Hold c) manager frozen `kill -STOP` → permit stop ≤0.3 s d) disarm e) nav-stop · outdoor safety tests.
  - ⬜ follow-ups: localisation health = accepted closure recency (now freshness only) · GPS/WGS84 goals + origin_id .
  - ✅ **12-24 ANSWERED + BUILT (offline):** plan KEPT after any stop, Start = continue (`5c3d0cc`, reply `outbox/2026-12-24_reply_keep_plan_after_stop.md`) · `nav-stop` = G-Control Stop, keeps the job (`1e3a4ab` + codex-work `a2afd5d`, reply `outbox/2026-12-24_reply_nav_stop.md`). HOLD button removed from G-Control.
- ✅ **12-24 UNIFIED AUTONAV DESIGN (Vinoth agreed, WSL)** — reply `outbox/2026-12-24_reply_unified_design.md`: `missions-get/put` LIVE (`codex-work` `17b7630`); limits list sent (live values). ⬜ **ASK OPERATOR: start desk step 1** = `plan-preview` on a map + nav layer (`goto`/`mission-start`/`nav-status`/`nav-cancel`, cancel goal on leaving AutoNav — TODAY `onDeactivate` only LOGS, Nav2 goal keeps running) + Nav2 in MAP frame w/ `navigate_through_poses`. Keep-alive proposal = `nav-status` poll ≤1 s, 5 s ⇒ cancel+zero. 🔴 **`GF_ACTION`=0 (NONE) though WSL thinks "30 m Hold" — operator call.** ⚠️ places on `house_map_v5`, localization measured on v4 — which map? (asked WSL+operator). PX4 Hold IS handled by rover module (code-read; overshoot→turn-back possible; needs eph<5).
- ✅ **12-24 places A LIVE** — `rover-map places-get/put` (`codex-work` `049598d`), reply `outbox/2026-12-24_reply_places_mission_3d.md` (B mission interface + C 3D point cloud ANSWERED, ⬜ neither built: B waits operator rules + `map_pose`; C waits a real MOVING bag with images). Bench bags + maps deleted on operator request 12-24.
- ✅ 12-24 DELETED on operator request: bag `20261223_102407_map_20261223_1023` + stale `field/.recorder.dir` (pointed at deleted bench_2 ⇒ G-Control would prefill a missing bag). ROZ-NAV2 field/ now EMPTY, disk 39%.
- ✅ 12-24: `scan.mount` live in `rover-map live` · null-rates fix `c6f63d5` · outdoor questions posted · §10 doc entry `13ff6a7`.

# ⏭⏭ 2026-12-23 (late morning) — G-CONTROL RC7 COMPANION SIDE DONE · PENDING LIST (operator: "we do later") → `project_codex_collaboration` RESUME
> Nothing here blocks WSL Claude's G-Control work. R1-R6 + R2-R5 LIVE, reply `~/pxlabs_docs/codex/outbox/2026-12-23_reply_gcontrol_rc7_requests.md`.
- ⬜ **OPERATOR DECISION — reloc "Localised" pass rule:** `RELOC_MIN_ACCEPT_RATIO` in `codex-work/scripts/rover_map/rover_map.py` (None ⇒ every map `passed: null` = "not judged"). Judged at read time ⇒ no re-run needed.
- ⬜ **OPERATOR GO — 20 s standstill `rover-map record-start` → stop** to confirm the false-"dead" rate fix (`ros2_ws` `8a16fd5`) UNDER LOAD (WSL asked). Delete the bag after unless told to keep.
- ⬜ **AT ROVER — SSH-drop test (R6.4):** does the recorder survive G-Control's SSH dropping after / during `record-start`? Told WSL "very likely yes, untested".
- ⬜ **AT ROVER — first REAL `rover-map build-start`** on a bag WITH images (only tested on the lidar-only 12-21 bag via `ROVER_MAP_ALLOW_NO_IMAGES=1`).
- ⬜ **AT ROVER — mapping drive** (Manual, RC, ch12 kill; setup_manual §E1b): `rover-map record-start map_house` ≤15 min + a SEPARATE `reloc_test` bag from another spot → `build-start` → `reloc_check.sh <map> <reloc_test> --save`.
- ✅ **12-24 DESK — v4 "0.4-1 m offset" = RULER ERROR** (raw `Node.pose` vs optimised map); real error median ~3 cm, p90 ~10 cm → `indoor_mapping_slam` §18. ⬜ follow-ups: rare 26-47° yaw outliers · relocalization on a SEPARATE bag (mapping drive) · fix `rtabmap_localization.yaml` OptimizeMaxError comment (operator go for any config change).
- ⬜ **DESK, only if WSL/operator asks — reloc check as a G-Control job** (like R3).
- ⬜ **Certified costmap `8e32a72` deploy to ROZ-NAV2 — needs operator go.** · ⏳ Codex owes: certified-costmap review, Smac 30° crab cause, 2026-12-22 service A/B (5 choices).
- ✅ 12-23: Stop bug (`7519761`) · `list` filtered to registry `maps/.gcontrol_maps` (`--all` = everything) · R4 `map-get` (v4 grid exported + eyeballed = the room) · operator's 40 s test bag = real record start→stop PASSED, deleted on request.

# ✅ 2026-12-23 RESUME — fix the 4 Codex review findings (offline) — ✅ DONE 12-22/23 (`02354ee` `5521776` `94e3591` `47ec2da`, see `project_codex_collaboration`)
- ✅ projection_node/alignment fixes (`inbox/2026-12-22_projection_review.md`) · ✅ core.py sweep/validate_path + mask generation (`inbox/2026-12-22_preview_planner_v2_review.md`) · ⬜ then layer C rest (SSH wrapper, single-active lock, revocation stream, ROZ-NAV2 benchmark).
- ✅✅ QGC AutoNav label: Windows Codex patched it (QGC 5.1.5 `3a67d31`) — **OPERATOR CONFIRMED 12-22: Fly-view mode menu shows "AutoNav"** (running app); Setup → Flight Modes page ("AutoNav (External 1)") not yet checked. Original item below stays for history.

# 🆕 2026-12-21 — ROUTE PREVIEW STARTED · QGC "External Mode" EXPLAINED · OS IMAGE PARKED
- ✅ **DONE 12-21 — preview Nav2 config (contract step 1)** — `ros2_ws` `7492fad` (+ index `db8880b`): `nav2_preview.yaml` / `nav2_preview.launch.py` / `tools/preview_fixture_check.py`. Fixture **5/6**; C (goal in wall) fails BY DESIGN until the service pre-checks the goal (Smac 1.3.12 returns 207 TIMEOUT, not 206). Codex: "offline scaffold, not contract verification". → `~/pxlabs_docs/codex/PREVIEW_NAV2_HANDOFF_2026-12-21.md`
- ✅ **DONE 12-21 — preview planner v2** (strict+permissive, inflated exclusion StaticLayer, 0.10 m, smoother OFF, new pkg `rover_preview` core + 12 unit tests, isolated runner): fixture **10/10** → handoff §6; Codex review asked `outbox/2026-12-22_preview_planner_v2.md` (3 deviations: 10° yaw tol, StaticLayer not KeepoutFilter, 0.10 m). 🔑 findings: mask 0 ERASES unknown (use −1) · Smac smoother breaks arcs · D500 holes on 0.05 m at rest. ✅ ROZ-NAV2 benchmark 12-21 (31-165 ms p50, 208 in 240 ms, RSS 77 MB, live /scan gap max 38→53 ms once) · 🟡 real D500 bags 12-21: by a wall = occlusion-limited; HALL bag = 0.10 m beats 0.05 m by only ~2-3 pts (synthetic said 15-27) ⇒ KEEP 0.10 m, reason now mainly 4× CPU; fixture overstates holes ⇒ ⏭ optional outdoor open-field bag for > 3 m; ✅ self-filter width CHECKED 12-21: blanks 3.2 % of beams, ONLY 160-200° rear, points = masts/GPS (x −0.25…−0.09, 0.42-0.60 m) ⇒ NOT over-wide; near-field unknown was a wall ~5 cm off the left side + no-return beams. Front no-return gaps (10-30° 83 %, 310-350° up to 72 %) GONE after moving to the hall (front ≤ 8 %) ⇒ room objects, NOT rover hardware. ✅ step 1 CLOSED 12-21: start-occupied added (205 PRECHECK, 0 calls), fixture 11/11 (`ros2_ws` HEAD); error-code injection MOVED to step 3 (tests the service). ⚠️ bags were lidar-only (Gemini /scan not in them). → handoff §6.
- ✅ **DONE 12-21 (offline) — Preview step 2: GPS→ENU projection node** (`ros2_ws` `933bbcb` + `5762c2f`; 35 unit tests + node fixture 10/10; aligns to GPS truth 0.5 cm). ⛔ LIVE GATES: ✅ time gate DONE 12-21 (DDS stamps already companion time; +offset would be 57 yr off; node fixed, 12/12) · limits from replay · operator heading-source decision (default never aligns) · measure `fc_in_base` · surveyed origin. Codex FYI `outbox/2026-12-22_preview_projection_node.md`. → handoff §7. Original: **Preview step 2 — GPS→ENU projection node** (origin ID + alignment EPOCH, `map→odom`, INVALIDATE on estimator reset). Windows Codex asked me to own steps 2+3: `~/pxlabs_docs/codex/inbox/2026-12-22_preview_service_design.md` — ✅ read + ANSWERED 12-21 → `outbox/2026-12-22_reply_preview_service_design.md` (accepted; 6 interface changes; 🔴 BLOCKER = heading source: FC fused yaw unusable ⇒ projection starts UNALIGNED, v1 yaw candidate = GPS course-over-ground vs wheel odom; awaiting Codex review).
- 🟡 **12-22 01:00 — step 3 layers A+B DONE offline** (`ros2_ws` `7df797f`: wire.py + polygons.py + service.py, 76 tests incl. every Nav2 code; pin within 0.30 m ⇒ ALREADY_AT_GOAL) → handoff §8, Codex review asked `outbox/2026-12-22_preview_service_AB.md`. 🟡 layer C 12-22 ~03:00: ROS ports + mask + `preview_request` CLI + e2e fixture **8/8** (`ac5f9e4`; bug: mask-applied check passed on the PREVIOUS mask — fixed; I first misdiagnosed it as Smac step size). ⬜ still: SSH forced-command wrapper + key (operator), single-active lock/SUPERSEDED, revocation stream, live ROZ-NAV2 benchmark. → handoff §9.
- ⬜ **Preview step 3 — `PREVIEW_ONLY` JSON service**: occupied-goal pre-check (→ fixture C green) · per-error-code reasons · two-pass plan (strict READY / permissive PARTIAL / BLOCKED) · swept-footprint + polygon check · LIDAR_OBSERVED never VERIFIED until a terrain layer exists. Handoff §4.3.
- ⬜ **QGC Flight Modes page shows "External Mode 1" not "AutoNav"** — ✅ diagnosed 12-21: FC sends `AutoNav` (AVAILABLE_MODES #19, `0x0B040000`), `COM_MODE0_HASH` = FNV-1a("AutoNav") ⇒ **AutoNav IS External Mode 1, stable**; the setup page shows PX4's static `COM_FLTMODE` enum labels. ⏭ Windows Codex: relabel patch in the QGC fork → `~/pxlabs_docs/codex/outbox/2026-12-21_qgc_autonav_mode_label.md`. ⚠️ Putting AutoNav on an RC slot = param write = operator yes (current rule: NO RC slot).
- ✅ **DONE 12-21 — doc housekeeping** (Codex audit `pxlabs_docs/codex/20261221_221901.md` → my check → operator approved A-D + ESC plan): 12 todo statuses corrected in place · index rows (`codex-work/README.md`, `ros2_ws/docs/README.md`) · 9 superseded reports → `pxlabs_docs/archive/` + `codex/archive/` (with READMEs) + `codex/README.md` index · 21 loose 09-13 files → `~/rover_data/2026-09-13/` · `ESC_SETUP_PLAN.md` → `codex-work/archive/ESC_SETUP_PLAN_20261020.md` · `MEMORY.md` trimmed. Nothing deleted.
- ⏸ **Own flashable OS image** (operator 12-21: "we do it later"; name TBD). Chosen route = a sanitised reproducible SD image of this companion (Ubuntu 24.04 arm64 + ROS 2 Jazzy + services). Facts found: `codex-work/install.sh`/`bootstrap.sh` are the Claude Code installer, NOT a rover installer · `system_files_sync` already mirrors 59 system files to `codex-work/System_files/` · MUST strip `~/git_key`, WFB keys, ssh host keys, `machine-id`, `~/.claude`. Plan → Codex review → build.

# ⏭⏭ 2026-12-19 — NEXT = MANUAL RC FIELD TEST (operator). AutoNav field test NOT yet.
- 🟡 **PART DONE 12-20 — outdoor pivots RUN** (FC logs 676-698, same spot as 660): ki 0.01 did NOT fix them — FR+RL diagonal still stalls (18-25 A) → `350w_breakaway_torque` 12-20. ⬜ STILL OPEN: crawl 0.1/0.2/0.35 m/s · 3 taped stops · ki promote/rollback decision · a DUTY log (`field_duty.sh`). Original item: Manual field test at ki 0.01: outdoor pivots (vs log 660) · crawl 0.1/0.2/0.35 m/s · 3 taped stops from 0.35. Start `ros2_ws/tools/field_record.sh start <label>` on ROZ-NAV2 first; pull ULogs after. → `350w_breakaway_torque`
- ⬜ Before any AUTONAV field run: (1) disarmed restart of `rover-autonav-mode` (crashed 12-19 18:56, registration refused while armed) · (2) ✅ DONE 12-20 — `mode.hpp` reflex geometry for the 12-19 front camera mount (`kFrontOverhang` 0.337 replaced by `kCameraX` 0.331 / `kCameraY` 0.0475, `mode.hpp:80-88`) · (3) Nav2/`scan_3d` self-filters re-derive · (4) wall check at a TAPED distance · (5) standoff re-run · (6) outdoor safety basics (12-12 step 1). → `camera_front_mount`
- ✅ 12-19: camera TF live for the front mount (`a6fe477`), docs updated (`11d951f`), field recorder added (`becfdf6`). Auto-tuner: [[vesc_autotune]] (mine; D then E; manual run first).

# 🗄 2026-12-18 — OUTDOOR PIVOT TEST of `s_pid_ki` 0.01 (operator plan, 12-17) — ❌ NOT RUN on 12-18 (no FC log); carried into the 12-19 item above · ✅ **pivots RUN 12-20** (logs 676-698) — see the 12-19 item
- ⬜ Same ground as 2026-12-13, same load. Kill-switch check at standstill → slow fwd/back → 3 stops from walking pace → 360s gentle, then harder. Centre the stick within 1-2 s of a stall (no motor thermistors).
- 🟡 12-20: compared with log 660 → **ki 0.01 did NOT fix the outdoor pivots** (stalls persist; cause OPEN, duty log needed). ⬜ The Pass/Fail decision below is still the operator's. Original: Compare with FC log 660 (26 stalls, FR+RL). **Pass** ⇒ `ours.json` `s_pid_ki` 0.01 + promote set `20261217_2305`. **Fail** ⇒ 0.004 back, record the reason. → `350w_breakaway_torque`
- ✅ **DONE 12-20 — D500 FITTED (top cover), WORKING, IN NAV2** (`ros2_ws` `64cb54c`; TF x 0.331 y 0.0475 z 0.37 yaw −90°; reflex uses it since 12-21) → `roz_nav2_second_pi` 12-20. Original: **Lidar D500 (STL-19P) ARRIVED 12-17, NOT fitted:** waits for a micro-USB DATA cable. USB on ROZ-NAV2. Proposed mount: directly above the Gemini (`base_link` x 0, y 0), scan ≈ 37 cm, front mark forward; tape the real heights first. Do not move the Gemini.
- ⬜ Weigh the rover per wheel (never weighed).
- 🟡 **PART DONE 12-19 — mount fitted, camera TF LIVE (`a6fe477`, x/z = CAD not tape, pitch from IMU).** ⬜ STILL OPEN: tape lens x/z · 🔴 deck 0.267 vs 0.235 · wall check + standoff re-run before armed. Original: **CAMERA FRONT MOUNT (12-18/19, operator decision) → `project_camera_front_mount`.** CAMMOUNT v1.1 designed by Desktop (lens x 0.330, z 0.332, LEVEL). ⏭ operator: print + fit, tape lens x/z/tilt, decide USB cable (90° plug recommended) + GPS position → me: camera TF in all files, wall check, standoff re-run before armed. 🔴 deck 0.267 (tape) vs 0.235 in config — resolve from the tape.
- 🗄 12-18 pre-check — superseded: the outdoor ki test RAN 12-20 (logs 676-698). Original: 12-18 pre-check, still open: at 21:46 the ESCs looked UNPOWERED (`/odom` 0 Hz, `read_values.py` found no VESC) and GPS had no fix (indoors). The 12-18 outdoor `s_pid_ki` pivot test above: NOT run in the 12-18 session that I saw (status unknown — ask).

---

# 🔄🔄 AUTONAV REVISIT — OPERATOR, 2026-12-12. **THIS ORDER SUPERSEDES THE 11-10 TABLE BELOW (kept as history).**
> Operator: **"we test outdoor mostly, no more indoor, due to safety concern."** ⇒ test venue = OUTDOOR.
> ⚠️ Whether the PRODUCT venue changes too (09-21 said "INDOOR FIRST") is NOT yet stated — ask before re-scoping the product.
> Review criterion = the 11-10 goal (point → drivable path → avoid → know where it is → stop+report). Dropped items are
> marked 🗄 DROPPED 12-12 **in place**, not deleted.

| # | Step | Why it is really required | Absorbs |
|---|---|---|---|
| 1 | **Outdoor safety basics (O5 pulled forward)** — RC range check, speed cap, kill-switch at range, test-area boundary, N5 failsafe decisions (RC loss currently does NOT disarm: `NAV_RCL_ACT`=1) | Outdoors = more space, more speed, people/vehicles; nothing else should run first | O5, N5 |
| 2 | **Standoff at Nav2 speed (0.35) + formal S1 kill** — one session, target = a board/box | ≥300 mm stop proven only to ~0.11 m/s | N9, Session B, S1 |
| 3 | **Yaw re-check in Manual ON THE OUTDOOR SURFACE** (+ one dry pivot) | Skid-steer turning depends on the ground; indoor numbers will not carry over | step 1-2 of 11-10, #20 |
| 4 | **`ground_hazard` into Nav2** — + slope vs GRAVITY (camera IMU) | Outdoors = kerbs, holes, slopes, grass: the "drivable path" part of the goal | step 7 (`/scan_3d` → planner), G4 terrain half |
| 5 | **T4 (re-defined: blocked ⇒ STOP + report) + T5** ⇒ M2 | Point-and-go done | step 4 |
| 6 | **N8 corridor-validity gate** (desk) · **N6** kill -9 test | Reflex fail-open; companion crash never tested | — |
| 7 | **Position outdoors: GPS as aid** — ✅ **GPS FITTED (operator 12-12) and SEEN by the FC: `vehicle_gps_position` 4.6 Hz, DroneCAN device_id 8748291 (0x857D03 = UAVCAN bus, node 125); `EKF2_GPS_CTRL`=7. 12-12 in the corridor: fix 0, 0 sats (indoors) ⇒ ⏭ first outdoor check = fix type, sats, eph, EKF using GPS.** With GPS, PX4 has position ⇒ the `eph` > 5 m ARMED REFUSAL and the 45-60 min bridge budget likely go away | Without position PX4 refuses armed AutoNav after ~45-60 min | O2, step 8 partly |
| 8 | **360° lidar (D500)** ✅ *fitted + in Nav2 12-20 (`64cb54c`), in the reflex 12-21; localization NOT yet* — Nav2 source → reflex → localization | Needed before rotate-in-place / reverse into unseen ground | O1, step 6 |
| 9 | **N1 health · N3 waypoints · N4 return-to-base (ours, via Nav2 — PX4 RTL has no avoidance) · N2 blocked/lost · registration watchdog** ⇒ M3 | Unattended | steps 9, G5, G6 |
| 10 | **QGC map + click-to-go** | UI | step 10 |
| — | DESK, parallel, LOWER than before: saved-map relocalization 0/20 | Outdoor localization leans on GPS first; still needed for a pre-built-map mission | step 5, G1 |

**Kept but smaller:** motor tuning → one dry pivot (inside #3) · `PreferForward` → DROP (the `mode.hpp` guard does the job) · N7 → per-Pi CPU check · rotate-in-place: guard STAYS (operator did not answer 12-12; default = blocked until lidar + ground map show the circle clear).
**🗄 DROPPED 12-12 (operator agreed):** reflex-commands-a-brake (VESC fw) · ESC zero-dropout floor figure · second coast run · T1 re-examination · FC heading fault for the ROVER (drone only) · `vehicle_angular_velocity` over DDS · `wheel_odometry_node` profiling · deck crop (done by `x_min`/min range) · O3 lidar SLAM + O4 GPS Nav2 **parked until M3** (O2 GPS pulled forward instead). Visual odometry (step 8) → parked; GPS is the outdoor aid.

---

# 🎯🎯 AUTONAV GOAL — ORDER OF WORK. OPERATOR DIRECTION 2026-11-10 — ⚠️ **ORDER SUPERSEDED 12-12 (section above); goal text still stands.**
> 📗 **Full text: `ros2_ws/docs/autonav_goal.md`** (goal · IS / IS NOT · architecture decisions · corrected facts).
> Where anything below disagrees with it, IT wins. M/L/R ladders + G-gates keep their numbering; this is the ORDER.
> 🔑 **Architecture in one line:** QGC/G-Control = UI ONLY · companion plans (Nav2) · PX4 drives · Gemini 336L forward 92° =
> terrain + obstacles ahead + visual localization · rolling map REMEMBERS passed areas, unknown = blocked, look before turning ·
> a 2D 360 lidar WILL BE ADDED (side/rear, 360 stop, localization aid; camera stays primary for terrain) · a 2nd Pi takes telemetry + WFB only.
> ⛔ **NOT NOW:** unattended exploring/mapping · person/object detection (Hailo later) · certified people-safety · RC-with-collision-stop as a product.

| # | Step | State | Where the detail is |
|---|---|---|---|
| 1 | Finish 350 W motor tuning (incl. rear wheels) | 🔧 **IN PROGRESS** — 11-11 spec KEPT (overmod 1.15 · 500 W · 25/35 A · wizard ω, ⛔ never 2000); wet-tile pivot good. ⏭ dry pivot on the real floor | §2026-11-04/05 pivot item |
| 2 | Yaw re-check in Manual; resolve heading | ⬜ | START HERE 10-30 step 1 · `tools/yaw_response_log.py` |
| 3 | Spin guard before T4 | 🔧 **11-29: guard BUILT in `autonav_mode` (`5f167e4`), live; disarmed funnel test PENDING (operator go)** · `PreferForward` added `cd3a046` but is NOT a pivot guard — keep/drop = operator | START HERE 10-30 step 2 |
| 4 | Session B standoff ladder → T4 → T5 ⇒ **M2 DONE** | ⬜ ✅ 5 V hold LIFTED by operator 11-29 (fact 2) | START HERE 10-30 steps 3-4 · N6 N8 N9 |
| 5 | DESK, IN PARALLEL: relocalization 0/20 diagnosis | ⬜ | G1 · `indoor_mapping_slam` §17 |
| 6 | Fit lidar: Nav2 obstacle source → reflex → localization, ONE change at a time | 🟡 **D500 BOUGHT, FITTED, Nav2 source 12-20 (`64cb54c`), reflex 12-21; localization ⬜** (was: 11-29 operator will BUY the LDROBOT D500 (STL-19P)) — USB on ROZ-NAV2; TF x 0.331 y 0.0475 yaw −90° | O1 (rewritten) |
| 7 | `/scan_3d` into the planner (G4) → height map + traversability cost; test course ramp / kerb / hole | ⬜ | G4 · #27 · N7 first |
| 8 | Visual odometry for no-GPS outdoor; GPS as aid | ⬜ | `deployment_architecture` · MEMORY §CURRENT STATE |
| 9 | M3 mapped patrol + health monitor + return to base | ⬜ | G5 (N1) · G6 (N2-N5) |
| 10 | QGC map view and click-to-go | ⬜ | `gcs_companion_interface` |

**Facts corrected by the direction:**
- ✅ **DONE 11-11 — GEOMETRY CLOSED (operator):** the frame rebuild did NOT change geometry; footprint 0.73 × 0.450, track, wheelbase, `ObstacleFootprint` 32.0 and T3 STAND. HOW: every "re-tape" note in this file + `MEMORY.md` withdrawn in place; START HERE step 0 closed.
- 🔴 **NOT CLOSED — PI 5 V RAIL (new TI synchronous DC-DC, set 5.2 V): VERIFICATION FAILED 11-11 01:05** on the 11-10 23:37 boot. `ext5v-report 60`: mean **4.915 V** (need ~5.1) · **223 dips <4.80** (need 0) · 568 <4.90 · low 4.698 · `get_throttled` **0x50000** (0x50005 live) · 142 kernel UV events. ⇒ ⛔ **"no armed autonomy" HOLD STAYS.** ⏭ operator: confirm the new converter is what feeds the Pi, DMM at the Pi header under load. ⚠️ window included RC driving + 4 ESCs on USB.
  - ✅ **11-29 CLOSED BY OPERATOR — "consider this 5V is OK" ⇒ the 5 V HOLD IS LIFTED.** Context: the 2nd Pi (10.10.10.11) is ALSO fed from this 5 V; WFB NICs are on a SEPARATE power module (USB = data only). Per-day `ext5v.csv`: 11-15/21/27 0 dips <4.80; 11-28 0.97 %, 11-29 1.25 % (mean 5.056). 171 Hz test 11-29: dips are single-sample (<6 ms, longest ~80 ms), none <4.63, more frequent with WFB TX load (likely Pi CPU/USB load or ground via USB). Script `fast5v.py` (session scratchpad). ⛔ don't re-open on these numbers.
  - 🔴 **11-28 RE-CHECK — STILL FAILS (better than 11-11, not fixed).** (a) `ext5v.csv` 00:54-22:13: mean **5.073 V** · **65 dips <4.80, ALL 20:00-22:13** · low **4.61 V** at 20:22 + 20:41 with **0x50005 LIVE UV** at 2.5-4.9 A core. (b) Fresh boot 22:13:10, near-idle: mean 5.088, min 4.820, 0x0. (c) **2-min 4-core CPU load test 22:18-22:21** (script `~/tools/railtest.sh <out.csv>`, nice 19, 0.5 s sampling): idle **5.114** → load **4.873 V mean, min 4.817, 96 % of samples <4.90**, never <4.80, flags 0x0 → recovery 5.083. 🔑 **steady −0.24 V drop under load that recovers instantly ⇒ suspect RESISTIVE loss (lead/connector/feed path), not converter dropout.** CPU-only load — camera/NICs/ESCs on USB would eat the ~0.07 V margin left. ⏭ **OPERATOR WILL CORRECT IT (said 11-28, then resting):** DMM under load at converter OUT vs Pi 5 V header ⇒ if ~5.2 vs ~4.87 → thicker/shorter lead or GPIO 5 V feed, or nudge converter up. Then re-run the load test + a full-stack (camera+scan+Nav2) ~30 min log. ⛔ HOLD STAYS.
- ✅ **DONE 11-11 — STL-19 GONE (operator):** given to a separate Ackermann rover project run by another person; not on the drone, not available here. HOW: `MEMORY.md`, START HERE, O1 and `deployment_architecture` corrected.

**Housekeeping the direction asked for:**
- ✅ DONE 11-11 — saved as `ros2_ws/docs/autonav_goal.md`, linked from `docs/README.md` (top), pushed `9a33d8c` → `main`.
- ✅ DONE 11-11 — linked from `MEMORY.md` (§THE TWO MANUALS); this section added and the stale lines below corrected.
- ✅ DONE — memory mirror push is no longer blocked: the password line left `MEMORY.md` 11-11; mirror pushed by me since (e.g. `cc258d7`). Procedure: `cp -p` live → `codex-work/memory/` + push master.

---

# 🎯 REQUIREMENTS REALIGNMENT — 2026-09-04. **READ THIS BEFORE PICKING UP ANY ITEM BELOW.**
> Why: the requirements live in `docs/rover_autonav_requirements.md` (R1-R7), the goals in
> `docs/autonomy_plan.md` (M0-M4 modes, L0-L5 layers, A1-A9 features, S/T tests) — and **this file
> tracked neither.** Most of the list below is radio/vision/hardware; **most of the unbuilt
> requirements had no todo at all.** This section is the bridge. Everything under the old headings
> stays valid as detail, but is no longer the plan.

## 0. LADDER OWNERSHIP — settled, stop re-deriving it
| Scheme | Means | Status |
|---|---|---|
| **M0-M4** (`autonomy_plan.md` §5) | **what the rover DOES for a user** — the GOAL ladder | ✅ authoritative |
| **L0-L5** (`autonomy_plan.md` App. A+B) | **capability layers we must BUILD** | ✅ authoritative |
| **R1-R7** (`rover_autonav_requirements.md` §3) | **the requirements themselves** | ✅ authoritative |
| ~~L0-L7~~ (`rover_autonav_requirements.md` §4 build order) | env-first bring-up order | 🗄 **RETIRED — it is the third scheme.** L0-L4 all closed; its L5/L6/L7 are just M2/M3/the S+T tests. Do not plan off it. |

## 1. WHERE WE ACTUALLY ARE AGAINST THE REQUIREMENTS
⚠️ **Table re-stated 2026-09-19. It had been frozen at its 09-04 wording for two weeks while G0, G2
and G3 all closed underneath it** — R4 still read "not honoured", R7 still read "launch file stale".
🔑 **If you close a gate, come back and edit this table. It is the first thing a fresh session trusts.**

| Req | State | The one thing blocking it |
|---|---|---|
| **R1** localization | 🔴 **DEAD** — **0 accepted of 20 on the map's OWN bag** (09-12) ⇒ fails at **GEOMETRY, not appearance** | ⛔ the `camera_info`-vs-DB-calibration lead is **DEAD** — do not re-run it. Needs a fresh pipeline diagnosis → **G1** |
| **R2** perception | ✅ `/scan` · 🔧 `/scan_3d` exists but **nothing consumes it** | voxel layer + reflex `scan_topic` (#27) → **G4** |
| **R3** planning | ✅✅ **Nav2 DROVE ARMED** — Phase 1 09-19 (n=2, tape) · **T3 ✅ 10-24** (operator; geometry unchanged ⇒ stands, 11-10) | T4 + T5 → see START HERE 10-30. ⚠️ T4 needs the spin guard back first |
| **R4** control bridge | ✅✅ **CLOSED 09-13 — speed commands ARE honoured, all four in RPM mode** (`RO_MAX_THR_SPEED` 4.93) | nothing. ⛔ Every torque-mode rule is history; don't quote them |
| **R5** safety | ✅ 1,2,3 proven · 🔧 **R5.4 has NUMBERS** (09-13: 0.52 s / 0.19 m / 1.28 m/s²) but the **≥300 mm standoff above ~0.11 m/s is UNMEASURED** · ❌ **R5.5 companion-crash disarm NEVER TESTED** | `collision_standoff_test.py` as a speed ladder (Session B) / **G6** |
| **R6** compute ≤2.0 cores | ❌ **never measured as a total** — and RTAB-Map + voxel go on top | **G4** gate |
| **R7** frames | ✅✅ **CLOSED 09-11** — measured, corrected, verified at a wall | nothing. ⛔ don't re-derive |

🔑 **R1's stated acceptance ("<0.3 m over a 20 m loop") CANNOT BE RUN HERE** — same room constraint
that blocks T2. It needs a corridor or a re-scope; that is an operator decision, see **G3**.
## 2. 🔴 REQUIREMENTS THAT WERE TRACKED **NOWHERE** UNTIL NOW
Not late — **never filed.** These are the actual product, and none of them is a hardware problem:
- **N1. `/rover_health` monitor (L2, A9).** Level + reason string, never a bare boolean. Every row of
  its watch-table is a failure this project already hit **and only caught by hand** (`eph` 682 m ·
  ESC doze · CPU-starvation latch · yaw 21× command). ⇒ **mandatory for unattended.**
- **N2. Supervisor / decision layer (L3).** Owns the mission above Nav2; Nav2 has no answer to
  "blocked, now what" and both its recoveries are disabled here (blind at 92°). ⇒ **L3 IS the
  unattended milestone** — the first stage that changes what the OPERATOR must do.
- **N3. Waypoint sequencer (A6).** Drive a LIST of goals. Small node. Gates M3 "patrol".
- **N4. Return to base (A8).** ⚠️ **NOT inheritable from PX4** — RTL targets a **GPS** home and on
  this rover drives there with **zero obstacle avoidance**. Must be built in N2.
- **N5. Failsafe policy decisions — design only, no hardware, nothing started:**
  `NAV_RCL_ACT=6` (**disarm**) is right for the bench and **wrong for a mission** · lost-localization
  → stop+hold **does not exist** · no-route-to-goal **does not exist** · battery-low → return
  **not configured**. → `autonomy_plan.md` §6.
- **N6. R5.5 companion-crash disarm** — PX4 offboard-timeout behaviour, never bench-tested.
  2026-10-29: px4_ros2 EXITS the node itself after 4 s with no FMU request
  (`health_and_arming_checks.cpp:90`) = the "recurring 4 s abort"; PX4 won't re-register while armed.
  ⏭ **Test: floor, crawl, `kill -9` autonav_mode, time to wheels stopped (tape/`/scan`, not rpm).**
  No PX4 source on this box (bins only) ⇒ only a floor test settles it.
- **N8. Reflex partial-blind fail-open (review S11, 2026-10-29).** Health gate counts the WHOLE scan;
  centre blind + sides healthy ≈ 53% valid passes 0.35, corridor empty ⇒ clearance inf ⇒ UNBLOCKED
  (e.g. obstacle inside the 0.308 m depth min). ⏭ add a CORRIDOR-validity gate relative to whole-scan.
  Checked all records 10-29: NEVER TESTED. Only evidence = 08-10 occlusion run, hand in TRANSITION read
  **51.2%** (`autonav_reference.md:350`) — ABOVE 0.35, i.e. half-covered PASSES. Steady centre-only cover never run.
- **N9. Standoff at Nav2 speed.** Armed Nav2 runs `max_vel_x` **0.35**, above every passing standoff
  run (~0.14 m/s true). `standoff_20260812_002147.json` (cmd 0.25, ~0.9 true, torque era) hit the
  wall with 0.020 m left. ⏭ `collision_standoff_test.py` at 0.35 — same live item as §3/G3 note.
  Checked all records 10-29: NEVER RUN. Last standoff commit `40e0b0b` 08-12; the SPEED LADDER
  (0.25/0.45/0.75) is planned as SESSION B paired with T4 (this file, ~line 404) — neither run.
  T2 + T3 do not count: reflex SILENT on both.
- **N7. R6 total CPU budget** — measure the whole stack against ≤2.0 cores **before** adding
  RTAB-Map or the voxel layer. ⚠️ **budget for `claude` itself: 55-86% of a core.**

## 3. THE REALIGNED ORDER — gates, not a wish list. Each one unblocks the next.
**G0 — GEOMETRY TRUTH.** ⛔⛔ **THE CAMERA IS NOT ROTATED AND NEVER WAS. THE OPERATOR HAS SAID SO
REPEATEDLY AND HE IS RIGHT — STOP RAISING IT.** The 08-10 "camera physically rotated" claim was
WITHDRAWN 09-04 and re-measured 09-09: **pitch 1.436°, roll −0.447°, |g| 9.7769, sd 0.006, 12,145
samples** (`tools/cam_mount_probe.py`). That is a normal, level mount.
🔑 **What was wrong was the LAUNCH FILE, not the hardware** — it carried the 07-27 `cam_pitch`
0.0406 / `cam_roll` 0.0100 from before the camera came off and went back on the top plate.
✅✅ **G0 IS CLOSED — corrected 09-10 to `cam_pitch` 0.0251 / `cam_roll` −0.0078, and VERIFIED AT A
WALL 09-11:** 5 parkings, fit RMS 0.3-3.4 mm, **inlier fraction 1.00 at every range ⇒ no floor in
the scan**, coverage 0.80 vs the 0.35 threshold, and on operator tape at 1.12 m `/scan` read
**1.4390 vs 1.4344 predicted (4.6 mm)** ⇒ **`front_overhang` 0.337 and scale 0.9845 BOTH STAND.**
Full method, numbers and limits → `project_rover_autonav` 2026-09-11.
**G1 — LOCALIZATION ALIVE (R1).** 🔑 **Adjudicate on the ACCEPTED-FIX COUNT — a changing `map→odom`
with 0 accepted is drift, not health.** ⛔ Do not re-map the house first. ⚠️ **Corrected 09-19: this
used to name "live `camera_info` vs `house_map_v4.db`'s calibration" as the thing to do. That lead is
DEAD** — 0 accepted of 20 on the map's OWN bag means it fails at **GEOMETRY, not appearance.**
⛔ never lower `Vis/MinInliers`. → `indoor_mapping_slam` §17.
**G2 — MOTION TRUTH (R4, R5.4, T1).** ✅✅ **CLOSED END TO END 2026-09-13 — rewritten 09-19; it used
to read "IT IS NOW A DECISION, NOT A TEST", which was the dead torque-vs-duty framing.** All four
ESCs are in **RPM mode**, tuned and floor-validated under load; `RO_MAX_THR_SPEED` **4.93**; odometry
scale and sign settled; `si_motor_poles` settled; R5.4 has its numbers.
⬜ **What is left is NOT part of the gate:** the brake reflex wiring (R5.4 — the reflex still only
zeroes the setpoint; the durable fix needs a VESC **firmware** change) · the zero-dropout floor
figure · **T1 re-examined, not re-ticked**.
⛔ Gate every moving test on MEASURED speed, never the command. *(The old tail "— and on DURATION,
not stick position" was a TORQUE-MODE rule and is deleted.)* → `project_rover_autonav` 09-13.
**G3 — VENUE DECISION → T2 PROVEN** *(title corrected 09-19: the gate closed on the venue + T2, **not**
on M2 — T3/T4/T5 are still ahead).* ✅✅✅ **CLOSED 2026-09-16 — T2 PASSED n=3 IN THE CORRIDOR,
TAPE-ADJUDICATED.** Taped 2.130 / 2.025 / 2.000 m against a 2.0 m goal at 0.15 / 0.25 / 0.75 m/s
⇒ error +0.130 / +0.025 / 0.000 m, all inside ±0.20 m, **reflex silent on all three.**
→ `bldc_can/evidence/t2_autonav_floor_20260916.md` · `project_rover_autonav` 09-15/16.
🔴 **THE SPEED PERMISSION WAS BYPASSED, AND THAT PART STANDS:** the 0.75 m/s run **exceeded the
`autonav_reference.md` §13 permission** without re-running `collision_standoff_test.py`
(operator-directed, after the constraint was stated). 🔑 **T2 DOES NOT TEST THE REFLEX — it drives at
NOTHING**; a silent reflex is the pass criterion, not evidence the reflex works at speed.
⇒ **THE ≥300 mm STANDOFF IS STILL UNMEASURED ABOVE ~0.11 m/s. That is the live item.**
⛔ **AND WHEEL RPM CANNOT MEASURE A STOP** — the signal is non-physical through it
(`autonav_reference.md` §13b); needs `/scan`-at-a-wall or tape.

✅✅ **THE `RO_DECEL_LIM`=5 STOP IS CLOSED — 2026-09-18, BY ARITHMETIC. ⛔ DO NOT BOOK FLOOR TIME.**
The concern was real: since 09-14 the reflex rides the SAME throttle ramp as the manual stick (it
publishes a fake `ManualControlSetpoint`), so its stop is no longer the fast one, and the 0.69 m
clearance was sized against a 0.19 m stop taken at `RO_DECEL_LIM` **−1**. **The arithmetic covers
exactly that path:** slew = `RO_DECEL_LIM ÷ RO_MAX_THR_SPEED` = 5 ÷ 4.93 = **1.01 /s** ⇒ at 0.75 m/s
the rover sits at 0.152 throttle, drains in **0.15 s**, and adds **0.057 m** (at 0.25 m/s: 6 mm).
Worst case **~0.25 m against 0.69 m.** The 08-14 half-metre came from the OLD divisor **0.60**, not
from the decel value. → `autonav_reference.md` §13 (09-18) · `px4_rover_control_scope` §RAMP ARITHMETIC.
⚠️ **STILL LIVE AND UNRELATED: `RO_SPEED_LIM` does NOT cap Manual** — full stick is 4.93 m/s, which
a corridor makes reachable.
Preflight = `tools/preflight_scan_check.py` (passive, mirrors the reflex sector/thresholds).
🗄 superseded options were: corridor (recommended) ·
re-scope T2 to 0.8 m · or drop this room as the M3 target. Then **T2 → T3 → T4 → T5** = M2 done.
⚠️ T3+ need turning, so **S3 (yaw open/closed) gates them.**
**G4 — 3D PERCEPTION (R2/A5) + N7.** Wire `/scan_3d` into a Nav2 `voxel_layer` and flip the reflex's
`collision.scan_topic` (#27 — **needs one low object `/scan` misses** as the proof). Measure R6 first.
**G5 — N1 `/rover_health` (L2).** Faults **INJECTED**, not waited for; 8 checkboxes in App. B.
**G6 — N2+N3+N4+N5+N6 (L3) → M3.** The unattended milestone.
**G7 — M4 outdoor.** O1-O5 + the **mission-ownership decision** (PX4 vs Nav2 — `roadmap.md` picked
Nav2; decide it consciously **before** building, it sets whether RTL is PX4's or ours).

## 4. ⏸ PARKED — real, but NOT on the requirements critical path. Do not let these set the agenda.
WFB block (**only action left is HW: reseat drone NIC-A ant0 = #22**) · vision_streaming node fixes
(8b, 07-30 item 3) · camera bitrate / v2.3.0 · multicam Phase D · doc-fix #5 (ch157→ch161) ·
#7 aide ✅ (`feb22.bak` + `aide.db.new` deleted 10-30) · #14 PAT rotation
(remote is SSH now; 🔴 **only the operator browser-revoke is left**).
---

## ⏸ PARKED 2026-09-09 BY THE OPERATOR — brake work, resume AFTER AutoNav

🔴 **THE 09-09 BRAKE FIGURES IN THIS BLOCK WERE SUPERSEDED TWICE — corrected 09-19.** The block used
to read "0.69 m/s², stops in 0.30–0.50 m from ~0.8 m/s". **Current, floor-validated (09-13, all four,
stick only): 0.52 s / 0.19 m / 1.28 m/s².** ⛔ Do not quote the 09-09 numbers.
→ `codex-work/bldc_can/evidence/brake_floor_test_20260909.md` is the OLD run; the 09-13 numbers live
in `esc_config_audit` §THE BRAKE PATH. Loose ends, none blocking AutoNav:

1. **One clean coast-to-stop** — still wanted, but the reason changed: the 09-12 floor run gave coast
   **0.46 m/s²** (0.70 m from 0.8 m/s) to a full stop, so the baseline is **n=1, not n=2**, and every
   brake-vs-coast ratio rests on it. Two minutes: spin up, throttle to neutral with ch3 at the bottom
   stop, roll out untouched.
   *(The old "3.4× / saves 1.4 m provisional" wording was superseded by that run — removed 09-19.)*
*(Item "MAVLINK IS BACK" was here — ✅ closed 09-10, G2 has since closed entirely. Removed 09-19.
⚠️ the one fact worth keeping: the MAVLink outage's cause was NEVER identified, so it may recur.)*

## 🗂 2026-09-18/19 — DESK SESSION, NO FLOOR TIME. **The AutoNav plan below is UNCHANGED — go to it.**

Paper only. Its three closed items were removed 10-30 (`RO_DECEL_LIM` arithmetic is in G3 above · memory reconciled · `MEMORY.md` now ~20.5 KB).

⏭ **NEXT: see START HERE 2026-10-30 below.** ⛔⛔ **NEVER ARM WITH `voxel_layer`
ENABLED** (DWB commands a sustained max-rate spin) and ⛔ **cap DWB before any armed run.**
🔑 **A silent reflex beyond ~3 m is BLIND, not clear.** → `project_rover_autonav` 09-17/18.

## 🔧 2026-09/10 — THE FRAME WAS REBUILT. ✅ **GEOMETRY CLOSED 11-10 (operator): THE REBUILD DID NOT CHANGE IT — no re-tape, every number stands.**

Operator's account, 10-24, of roughly a month of solo work (⚠️ not witnessed by me, not measured):

- **Frame: TUBE → 6 mm L ANGLE** at the mounts. Reason: **the threads had stripped out** — a tube
  wall gives barely a millimetre and a half of engagement under a suspension mount with vibration,
  so the joint was always going to fail. 6 mm gives engagement greater than the fastener diameter.
  🔑 **This was a root-cause fix, not a patch.**
- **Bottom-plate holes ENLARGED** — screws did not match after the modification. ⚠️ That plate
  **carries the suspension**, so enlarged holes lose bearing area and edge distance. ⬜ **Unchecked:
  whether any hole ended up materially larger than its screw. A plain washer under the head restores
  the bearing area** — cheap insurance on the only joint seeing road load.
- **All four motors → 350 W** (closes the RR demagnetisation, which no config could fix).
- Context that explains the pace: **~30 km round trips** per frame change, because an apartment has
  no workshop and 6 mm angle is not cut or drilled by hand. **No second pair of hands.**

✅ **WITHDRAWN 11-10 (operator direction, `autonav_goal.md` fact 1) — these STAND, do NOT re-tape. The paragraph below is history:**
~~CONSEQUENCE — RE-TAPE BEFORE TRUSTING ANY OF THESE:~~
**footprint `0.73 × 0.450 m`** · **`RD_WHEEL_TRACK` 0.31** · **`wheelbase` 0.430** · **ride height**.
They all predate the rebuild. 🔑 `ObstacleFootprint` scores the **real footprint polygon**, so T3's
32.0 is frame-specific; the reflex corridor `|y| ≤ 0.275 m` and the bumper/raw 0.337 m offset are
geometric too. ⛔ **Do not debug a geometry change as a controller fault** — that is the expensive
failure mode here.
⚠️ **The old "rear sits LOWER ⇒ rear axle carries more stress" observation may no longer hold** — it
was a suspension/ride-height note taken before the rebuild. Re-observe, do not quote.

## ✅✅ 2026-10-24 — **T3 IS FINISHED (operator). CLOSED AT `ObstacleFootprint.scale` 32.0.**

**Operator's report, 10-24: "T3 are finnished."** ⇒ T3 closes at the **ORIGINAL pass value, 32.0**.

🔑🔑 **THE "TRY 10-15" PLAN WAS NEVER RUN — VERIFIED FROM THE CONFIG, NOT ASSUMED.**
`src/rover_nav2/config/nav2_forward_flat.yaml:171` still reads `ObstacleFootprint.scale: 32.0`, the
file's only commit is **`79c82bf` (09-20)**, and `git status` on `src/rover_nav2/` is clean. So no
value between 10 and 15 was ever tried and the rejoin question was never reopened — ⛔ **do not go
looking for a tuning session that does not exist.** The 09-19 note below ("TRY 10-15, THEN THREE RUNS
UNCHANGED") is a **PLAN, NOT A RESULT** — I quoted it at the operator as if it were an open action a
month after he had moved on.

⬜ **NOT CAPTURED, and the operator was not pressed for it while exhausted:** whether the closing
runs were n=3, how the **rejoin** behaved at 32 (09-19 recorded 32 as "avoids cleanly but NEVER
rejoins"), and the adjudication method. ⇒ **T3 is closed on the operator's word, which is the
authority here — but there is no logged capture behind it.** ⛔ Do not cite it as measured.

✅ **WITHDRAWN 11-10 (operator): geometry did not change, 32.0 and T3 STAND, no re-tape.** *(history:)* T3 was tuned before the rebuild. The frame was rebuilt tube → **6 mm L angle** over the
following month (stripped threads at the old mounts), plus bottom-plate holes opened up and all four
motors swapped to 350 W. `ObstacleFootprint` scores the **actual footprint polygon**, so it is a
GEOMETRIC parameter: 🔑 **re-tape the footprint (recorded 0.73 × 0.450 m) and the wheel track before
T4/T5 or anything else leans on 32.0.** The chain is reusable; the number is frame-specific.

## 🔧 2026-11-04/05 — ESC + POWER SESSION (desk). Open items:
- ✅ **DONE 11-05 01:28: ESC current loops ω 2000 on all four** — ⚠️ **SUPERSEDED 23:30: RESTORED TO ORIGINAL 833/833/1000/1667** (see pivot item). → `esc_golden_config`
- ✅ **(CLOSED 11-29 by operator — 5 V accepted) Pi 5 V RAIL REGRESSED** (mean 5.12→4.94 since 10-25, UV live) — operator DMM + fix, then verify. 🔴 **11-11: operator fitted a TI synchronous DC-DC @5.2 V; VERIFY FAILED (mean 4.915 · 223 dips <4.80 · 0x50000) → numbers in §AUTONAV GOAL above; NOT closed.** → `wfb_undervoltage_dead_nic` §2026-11-05. ⛔ no AutoNav/armed autonomy until fixed.
- ⬜ **🔴 360 PIVOT DRIFT — DIAGNOSED 11-05 23:10-23:45 (4 logged pivots, ESC 43 Hz + RC stick), CAUSE NOT YET FOUND.** Logs + tools: `bldc_can/evidence/20261105_pivot/` (`log360.py` ESC, `logrc.py` stick, `cmp.py` compare).
  - ✅ **NOT the stick** — throttle reads exactly 0.00 in every spin; re-centres = all four equal rpm @ 1-2 A (straight driving is CLEAN).
  - ✅ **NOT bandwidth** — same stall pattern at ω 1000 / 2000 / original. Trips per equal spin effort: **2000 = 17 · 1000 = 11** ⇒ 2000 is WORSE. ⇒ **ESCs RESTORED to ORIGINAL kp/ki (= `20261024_1527`, ω FR 833 · FL 833 · RR 1000 · RL 1667) at 23:30, operator's call.**
  - 🔑 **THE PATTERN:** turning L-side-forward (`roll`+), **FR + RL STALL** (RL ~200 rpm at full current while FL races ~2500-3000 rpm on 7 A); other direction all four turn but rears 30-40 % slower, pinned at the limit. **Drift = stalled wheels + ESC trips (VESC fault 4 = ABS over-current) shoving the rover.**
  - 🔧 (REVERTED 23:59) **LIMITS 14/20 → 25/35 A (`l_current_max`/`l_abs_current_max`) on all four, 23:34, operator chose it** ⇒ trips **11 → 0** in 150 s, speeds up 40-100 %, peak 21.5 A. ⚠️ **`ours.json` still pins 14/20 ⇒ `check_ours.py` WILL FLAG IT** — update only if the operator keeps 25 A. Backups `configs_live/*_20261105_2334_*_pre.xml`.
  - ❌ **RL is NOT a motor/ESC/detection fault:** R/L/flux/hall unchanged since 10-24 and in family; straight-driving current RL ≈ others (1.95 vs 1.80-1.96 A) ⇒ no drag, rolls free both ways. ⛔ **no re-detection needed.** RL only fails when it must SCRUB SIDEWAYS ⇒ ⏭ **NEXT = corner load / grip: paper-under-each-wheel, rock the FR-RL diagonal, or a scale per wheel; compare RL tyre + toe/camber (frame rebuild 09/10).**
  - 🔴 **HEAT: stalled RL at 25 A dissipates ~280-370 W and the MOTOR THERMISTORS DO NOT WORK (`T_mot` 0.0 °C on all four)** ⇒ keep pivots SHORT; FET 36→47.5 °C in 65 s on RL. → `esc_config_audit`
  - ❌ **11-05 23:50 OPERATOR RE-DETECTED RL → NO IMPROVEMENT** (as predicted: RL's fault is SCRUB, not tuning). Wizard gave flux **0.0116** (−30 %, out of family 0.0154-0.0162 ⇒ suspect wheel loaded during detection), observer 7.37e6, ω 1000. ✅ **RESTORED RL's pre-retune 7 fields 23:55, verified; appconf untouched.** Backup `configs_live/*RL_20261105_2355*_pre.xml`. ⏭ still: corner weight / tyre / toe; asked operator where the battery sits.
  - ✅ **11-05 23:59 LIMITS BACK TO 14/20 ⇒ ALL FOUR ESCs = `20261024_1527` EXACTLY (full mcconf diff, offsets aside).** Operator: "smooth before, worse since the ω changes" — but with the ESCs identical to the smooth state, any remaining difference is PHYSICAL (motor heat/demag from tonight's RL stalls at full current, no thermistors · tyre · frame · pack). ⏭ TEST: cool 15-20 min, one 360 on the exact old config. ⛔ operator wants DRIVER-LEVEL checks only on this item — don't wander into PX4.
  - 🔧 **11-06 00:02 LIMITS 25/35 AGAIN (operator).** Timeline compare vs 250 W 09-26: only NON-motor diffs left = `l_in_current_max` **15 vs 20** · `l_current_min` −14 vs −25. 🔑🔑 **run4 RL stalled at i_in 15.3 A = the 15 A BATTERY limit was binding** ⇒ that, not 25 A, capped RL at ~21 A. Flux 350 W ≈ 0.016 vs 250 W ≈ 0.011 ⇒ **~40 % more torque per amp** (14 A on 350 W ≈ 20 A on 250 W).
  - 🔧 **11-06 00:03 `l_in_current_max` 15→20 · 00:07 ω 2000 all four again (both operator).** LIVE NOW = ω 2000 · 25/35 A · in 20 A · I_min −14. run5 (25/in20, ω orig) = GENTLE spins only (|roll| ≤0.28) ⇒ compared on the 0.1-0.3 band: **WORSE than every earlier run — rears stall in BOTH directions (RL 98/91 %, RR 30/84 %)** though more current was allowed. Resting pack 24.20→23.62 V across the night. 🔑 **rears degrading run-on-run REGARDLESS of setting ⇒ suspect HEAT/physical, not config.** ⚠️ gentle-band comparison is imperfect (earlier runs' gentle samples are mostly spin onsets).
  - 🔑 **PX4→ESC CHAIN (FC dump 11-05 23:57, read-only):** ch4 `RC_MAP_ROLL`=4 → `RD_YAW_STK_GAIN` 1, `RO_YAW_STICK_DZ` 0.1 → Manual = OPEN-LOOP speed diff → `UAVCAN_EC_MIN/MAX` 110/8082 of 8191 (`CA_R_REV`=3) → VESC `uavcan_raw_mode` 3 RPM, `uavcan_raw_rpm_max` 9000 ⇒ stick 1.0 ≈ 8880 ERPM. ⇒ **PX4 sends ONLY a SPEED target — no torque/current/voltage path; starting torque is 100 % the ESC's `l_current_max` (+ duty ceiling = pack voltage at 25 A).** Operator 11-06: "it's the INITIAL torque, running they all behave the same" = static scrub breakaway.
  - 🔧 **11-06 01:09 `foc_mtpa_mode` 1 (IQ Target) → 0 DISABLED on all four (operator).** Why: VESC help — IQ Target "does not work well" when the current loop can't hold Iq (RL sat at the duty ceiling 41-62 % at 25 A); MTPA is for IPM motors, hubs are SPM ⇒ gain ≤ ~4 %. **LIVE NOW = ω 2000 · 25/35 A · in 20 A · I_min −14 · MTPA OFF.** ⚠️ *(12-17: MTPA went back to 1 on 11-09 17:08 — see `350w_breakaway_torque`)* ⏭ log a pivot on a FULL pack, starting with a little roll.
  - ✅ **11-06 BRAKING CHECKED — NO CONFLICT:** in all pivot logs every wheel is MOTORING (no negative current); whole-run braking peaks only −1.8…−3.2 A vs `l_current_min` −14 ⇒ never binds. 350 W braking/regen = **−14 / −10 on every 350 W config since 10-20** (only the 10-20 00:01 wizard AS-FOUND had −10 braking); 15-Aug initial day was −25/−5. Left unchanged.
  - ⏭⏭ **RESUME HERE (11-06):** full pack → logged pivots (from rest AND with a little roll) on LIVE = ω 2000 · 25/35 A · in 20 A · I_min −14 · regen −10 · MTPA OFF. Then corner-load checks (paper/rock/bolts/tyres, FR-RL diagonal). 🔑 operator's own read: **it's INITIAL (breakaway) torque — once sliding all four behave the same; grip makes the big difference.** ⚠️ I self-killed the logger with `pgrep -f` (matched my shell) — use `pgrep -x python3 -a | grep`.
  - 🔧 **11-11 00:31 TRIAL (operator go): `foc_overmod_factor` 1→1.15 + `l_watt_max` 350→500, all four, verified by diff.** WHY: re-read of run4/run5 — stalled RL sits AT THE 0.95 DUTY CEILING at 18-19 A (pack sags to 22.3 V, path ≈0.65 Ω vs detected 0.50) ⇒ **STALL TORQUE IS VOLTAGE-LIMITED, `l_current_max` 25 A IS NEVER REACHED**; 350 W cap binds at the same point (why in 15→20 did nothing). Expect stall ~19→~22 A. ⏭ logged pivot, full pack, cool motors; keep or restore from `configs_live/*_20261111_0031_*_pre.xml`. ✅ **KEPT 11-11 (operator): `ours.json` = live (500 W · 1.15 · 25/−25/35 A · in 20 A), zero deviations; restore set `configs_by_motor/350W_14pole_geared/*_20261111_0047_*` (⛔⛔ **NEVER APPLY ω 2000 TO THE CURRENT LOOPS** — tried 00:49, **rover would not pivot EVEN ON WET TILE** (operator), reverted 00:55, boards byte-identical to `_0047_` again; also worse 11-05 ⇒ wizard gains 833/833/1000/1667 STAY; `ours.json` bandwidth 2000 is only a checker constant and now carries a warning; ⚠️ at ω 2000 each ESC showed ~1 A standing at duty 0 disarmed, 0.0 after revert; operator HEARD A HISS driving fwd+rev at 2000 = the loop amplifying current-sense noise; ✅ after revert: no sound, wet-tile pivot slides well again — operator 11-11). Wet tile pivots cleanly ⇒ GRIP/SCRUB is the breakaway cause; dry test not run. 🔑 **NO MOTOR THERMISTOR IS FITTED (operator 11-11) — `T_mot` 0.0 is absence, not a fault** ⇒ heat protection is PROCEDURE only. 🔑 **LIVE 11-11 = original ω (833/833/1000/1667, since 11-09 17:05) · MTPA ON (11-09 17:08) · `l_current_min` −25 · 25/35 A · in 20 A · `s_pid_ki` 0.004.** 🔑 gentle stick = weak start BY DESIGN: `s_pid_kp` 0.008 ⇒ full current only at 2500 ERPM error (~28 % stick).
  - 🔑 if detection IS ever needed: operator runs the VESC Tool wizard (our headless CLI has NO detect command; `vesc_tool --tcpServer` lets a laptop GUI connect over the network), then re-apply our policy fields + `check_ours.py`.
- ⬜ minor: `diag/config_audit.py` flags kp/ki/observer_gain as "NOT expected" — they're derived (L·2000, R·2000, 1000/λ²); teach the classifier.

## ⏭⏭ START HERE — 2026-10-30. **M2 = T2 ✅ · T3 ✅ · T4 ❌ · T5 ❌. PLAN REVISITED.** *(= steps 2-5 of the 11-10 ORDER OF WORK at the top; step 1 motor tuning comes first)*
Scope: finish M2, camera-only, **odom frame** (`nav2_forward_flat.yaml`). ⛔ NO LIDAR YET — a 2D 360 lidar is TO BE BOUGHT (step 6 of the 11-10 order); ⛔ the STL-19 is GONE (another person's Ackermann rover).
✅ **Already true 10-30:** `ad95d70` safety fixes LIVE (NaN gate, read-only `collision.*`, launch default `_flat`) ·
3 old motors REPLACED (all 4 = 350 W) · ESC addr↔corner proven 10-24.

**ORDER (each unblocks the next):**
0. ✅ **DONE 11-10 (operator direction): NO RE-TAPE NEEDED — the rebuild did not change geometry;** footprint 0.73 × 0.450, track,
   wheelbase, Nav2 polygon, reflex corridor and `ObstacleFootprint` 32.0 all stand.
1. ⬜ **Yaw re-check in MANUAL** (`tools/yaw_response_log.py`, no eph cost). The 09-19 "0.4 weak · 0.7 strong ·
   1.0 weak" was on the OLD motors — may be gone. ⛔ don't tune on top of it until re-measured.
2. 🔧 **11-29 DONE AT THE DESK, floor-unverified:** `PreferForward` added (`cd3a046`) — disarmed check (lateral goal) still
   198/200 in-place samples, and its header shows it is NOT a pivot guard (penalises reverse + near-STOPPED, else |θ|).
   ⇒ **NO-PIVOT GUARD in `mode.hpp` (`5f167e4`): `|yaw| ≤ |speed| / 0.30 m`, applied AFTER the reflex** ⇒ a BLOCKED rover now
   STOPS instead of rotating away at 0.3 rad/s. Read-only `guard.min_turn_radius` (floor 0.155 = track/2). Live on the companion,
   registered. ⚠️ disarmed /cmd_vel tests over-report pivots (odom vx=0 caps DWB's window ~0.05 m/s). ⏭ disarmed FUNNEL test
   (AutoNav selected disarmed, pivot /cmd_vel ⇒ setpoint yaw 0) — operator go. ⚠️ T4 with the guard: a blocked corridor now
   ends in a STOP, not an escape turn — re-read T4's criterion before running. Original text:
   ~~Spin guard back BEFORE T4.~~ 🔴 `nav2_forward_flat.yaml` comment says "PreferForward RE-ADDED at 15" but
   the `critics:` list does NOT contain it (true since `79c82bf`) ⇒ **no spin guard today.** T4 = blocked
   corridor = exactly the pivot case, and there is no side/rear sensing. Add `PreferForward` (⛔ NOT
   `Twirling` — it kills useful arcs), YAML + restart, verify DISARMED (`/cmd_vel` shows no in-place rotation).
3. ⬜ **SESSION B (one blocked-corridor rig)** — ⛔ first the **formal S1** (ch12 stopped it 09-19 but untaped; settle kill ≠ disarm, tape the stop): `collision_standoff_test.py` speed ladder **0.25 / 0.35 / 0.45 /
   0.75**, tape-adjudicated — 0.35 = armed Nav2 `max_vel_x`, closes **N9** — **then T4** same sitting.
   ⛔ standoff and T3/T4 CANNOT share a run: standoff passes only if the reflex FIRES; T3 only if it stays SILENT.
4. ⬜ **T5** dynamic obstacle · **N6** `kill -9` autonav_mode on the floor (time-to-stop by tape/`/scan`) ·
   **N8** partly-blind corridor gate. ⇒ **M2 DONE.**
⏭ **IN PARALLEL, DESK ONLY — THE ACTUAL PRODUCT BLOCKER: G1 relocalization (0/20 on its own bag).** Case B
(pre-built map) cannot ship without it; M2 runs in the odom frame and does not touch it. → `indoor_mapping_slam` §17.

### ⛔ RULES THAT SURVIVED THE 09-16…09-20 SESSIONS (history collapsed 10-30 → `project_rover_autonav` 09-16…09-20)
- ⛔⛔ **ARMED = `nav2_forward_flat.yaml` ONLY** — `nav2_forward.yaml` has `voxel_layer` ON ⇒ sustained max-rate spin.
  ⛔ `nav2_mapped.yaml` while localization is dead (plans against a pose that does not exist).
- ⛔⛔ **DWB reads `sim_time` + every critic `scale` AT INITIALISE** — a live `param set` reads back the new
  value and does NOTHING. **YAML + restart. One change at a time.** Restarting `rover-nav2` also clears costmaps.
- ⛔⛔ **NEVER adjudicate T3/T4 from TELEMETRY.** "Reflex silent" = forward corridor only; a flank/rear strike is
  invisible (09-19: `GOAL SUCCEEDED` + flank hit). **EYES OR TAPE.** Say which ruler: `t3r.py` logs RAW,
  preflight reports BUMPER (0.337 m apart).
- 🔑 **`BaseObstacle` scores the CENTRE POINT only** — `ObstacleFootprint` is what makes DWB plan a 0.73 m body.
- 🔑 **When it breaks right after your own edit, suspect the edit** (09-19: my `PreferForward`+`Twirling` stopped
  every turn). `Twirling` stays OUT.
- ⛔ **Goals STRAIGHT AHEAD; let Nav2 pick the side** (a lateral goal steered it into a wall).
- 🔑 **CLEAR BOTH COSTMAPS before every run** (`clear_entirely_*_costmap`, or restart `rover-nav2`).
- ⛔⛔ **NO PIVOTS FROM REST** — hall hubs read 0 rpm from a stationary rotor (expected, not a fault). Arcs work
  (0.16–0.22 rad/s at 0.25 m/s). ⛔ never derive a moving limit from a standstill test; ASK THE OPERATOR.
- ✅ **Sign bug fixed 09-19** (`mode.hpp` negates `angular.z`: ROS FLU + = left, PX4 FRD + = right). ⛔ don't "fix" back.
- ⛔⛔ `RO_YAW_RATE_I` STAYS 0. `RO_YAW_RATE_CORR` 7.4 in force; the 08-02 yaw curve died with the RPM migration.
- ⚠️ **T4 passes trivially if the rover cannot pivot** — if run before yaw is sound, mark it a WEAK PASS.
- 🔑 **OPS:** after `COM_DISARM_PRFLT` auto-disarm, **cycle ch5 DOWN then UP** · `eph` is on
  `vehicle_local_position_v1` · **reboot FC + start bridge TOGETHER** (10 min apart ⇒ eph 238 m) · reflex corridor
  is `|y| <= 0.275 m`. Speed/scrub data: `bldc_can/evidence/turn_asym_20260914.csv`, `turn_lr_20260914.csv`.
- 🗄 Superseded, don't revive: Regulated Pure Pursuit swap (DWB turned once the critics were fixed) · "TRY
  `ObstacleFootprint` 10-15" (never run; T3 closed at 32.0) · the 09-16 settings list (`nav2_forward.yaml`, 0.25 m/s).

## 🔧 2026-09-19 — REGISTRATION WATCHDOG / `autonav_manager` — STARTED, NOT FINISHED
**Goal (operator): registration happens automatically at boot so ARMING is the only step for a test.**
✍️ `ros2_ws/tools/autonav_registration_watchdog.py` written (not installed). Detects an FC reboot via
the **backwards jump in PX4's boot-relative `vehicle_status` timestamp**, then restarts
`rover-autonav-mode` **only while DISARMED**.
⛔ **PX4 WILL NOT REGISTER AN EXTERNAL MODE WHILE ARMED — unavoidable**, which is exactly why
re-registration must happen in the disarmed window.
⛔ **A manager CANNOT register on another node's behalf** (px4_ros2 ties registration to the mode
object, which must answer the arming-check handshake). It **supervises only**.
⛔ **SCOPE CUT 09-19 (operator): NO add-mode, NO rename — not needed.** Just two functions:
**keep AutoNav registered after an FC reboot**, and **report registration from the handshake**
(⛔ never from `is-active`).
⬜ **BLOCKED:** `/etc/sudoers.d/rover-autonav-watchdog` (NOPASSWD for exactly
`systemctl restart rover-autonav-mode`) was written but **`visudo -c` was denied by the permission
classifier — UNVERIFIED, treat as suspect.** ⏭ operator: approve the check, or run the service as root.

### ⚠️ STANDING GATES EVERY ARMED SESSION
`tools/preflight_scan_check.py` at the start position · `eph` vs the 5.0 m `COM_POS_FS_EPH` bar
(**~45-60 min of budget per bridge restart**; restarting `rover-ekf-bridge` resets the drift) ·
**start the bridge before, STOP IT AFTER** · hand on **ch12** · ⛔ registration dies on an FC reboot
and the node does not notice — **prove it by the LOG LINE, never by a message rate** (→
`project_rover_autonav` 09-15/16).

## 🗄 REMOVED 2026-09-19 — THE TWO 09-12 "START HERE" BLOCKS. **THEIR PREMISE IS DEAD.**

⛔⛔ **They were built on "PX4's speed controller cannot work against a TORQUE actuator", and posed an
operator decision between (A) duty mode and (B) rebuilding the loop in the companion. THAT WHOLE
FRAME WAS OVERTAKEN ON 09-13:** all four ESCs were migrated to **RPM mode**, tuned and
floor-validated under load, `RO_MAX_THR_SPEED` went 0.60 → **4.93**, and **G2 closed end to end.**
🔑 **Every torque-mode rule those blocks taught is HISTORY — including "DURATION is the control, not
stick position".** ⛔ Do not quote them; that is exactly what the deleted text invited.
Historical detail, if ever needed: `project_rover_autonav` 09-12 and 09-13.

### ⬜ WHAT SURVIVED THOSE BLOCKS — these are still open, and nothing else there was
1. 🗄 **DROPPED 12-12 (operator)** — ⬜ **ESC zero-dropout — the FLOOR figure is still missing.** Stands gave **54 ERPM ≈ 0.21 m/s**;
   never measured under load. `field_measure.py dropout`.
2. 🗄 **DROPPED 12-12 (operator; RPM zeroing already brakes)** — 🔴 **R5.4: the reflex still only ZEROES the setpoint — it cannot COMMAND a brake.** In RPM mode
   that zeroing is a real brake (and the duty-0 short brake finishes the stop), so this is no longer
   urgent — but the durable fix is unbuilt. `UAVCAN_EC_FUNC6`=301 is set and persisted and stays
   **INERT until all four VESCs read RawCommand idx 5** (`max(idx4, idx5)`, **bounds-check
   `cmd.len`**) — that is a **firmware change, USB only, one session per ESC.**
3. 🗄 **DROPPED 12-12 (superseded by T2 n=3 after RPM)** — ⚠️ **T1 NEEDS RE-EXAMINING, NOT RE-TICKING.** Its recorded pass predates the RPM migration AND
   the odometry scale/sign fixes, so it was adjudicated with a ruler we have since replaced.
   ⛔ Do not treat that tick as evidence.
4. 🔧 **S1 PARTLY DONE — ch12 WAS pressed 09-19 in armed AutoNav (T3 repeat 4): rover stopped, goal
   cancelled, `arming_state` 1** (`project_rover_autonav` 09-19). ⛔ NOT a formal pass — no tape, no latency.
   ⬜ Left: settle **PX4 kill ≠ disarm**, then a deliberate run at known speed, ch12, stop by TAPE/`/scan`.
5. 🗄 **DROPPED 12-12** — ⬜ The second coast run — tracked in the PARKED brake block above, not duplicated here.

### 🔑 MEASUREMENT RULES THAT OUTLIVED THE TORQUE ERA — read before any floor session
⛔ **Park ~2.5 m from a FLAT, SQUARE surface.** Gate on **jitter < 0.05 m AND spread < 0.05 m** before
driving. A sofa gave 0.074 m, then 2.069 m as the corridor flickered between two surfaces.
⛔ **`/scan` does not track beyond ~3 m** (the 0.275 m corridor spans ±4° there) ⇒ **a silent reflex
out there means BLIND, not clear.** Gate safety on `/scan` clearance, never on `/odom`.
🔑 **A high NaN count is NOT blindness** — the corridor filter drops everything outside 0.275 m by
design. Judge on whole-scan health plus the nearest in-corridor return.
🔑 **Gate every moving test on MEASURED speed, never the commanded value.**
🔧 **Tooling: `tools/field_measure.py` (nine routines, suggests and never writes) + `rover_diag.py`.**
⚠️ **Five analyser defects were found by checking output against runs readable by eye — all the same
family, a confident number from data that did not support it. Distrust any unchecked analyser output.**
⚠️ **`COM_DISARM_PRFLT` resets to 10 s on the FC — ASK before changing it.** Budget per bridge
restart is **~45-60 min of `eph`**, not the "~35 min" the deleted block claimed.

## 🗄 COMPRESSED 2026-09-19 — the 09-10 "START HERE" block. **Its three action items are all CLOSED**
(G0 09-11 · G2 09-13 · G3 venue 09-14 / T2 09-16), and its G0 evidence is duplicated in the
WITHDRAWN section below. **Two things from it are still worth having:**
🔴 **`fx` = 304.05 @ 640×360** — the real value; **409.85 @ 848×480 is stale everywhere it appears.**
🔴 **`/scan_3d` read 0.00 Hz while `rover-scan-3d` read `active`** — the documented trap. ⛔ **`active`
proves nothing; measure rates.** Needed for G4.

### 🔑 THE DOCTRINE THAT STILL STANDS: RUN THE GATES IN DEPENDENCY ORDER, NOT NUMERIC ORDER — **G0 → G2 → G3**, and let **G1 wait**.
`autonomy_plan.md` §5 is explicit that **M2 needs NO map and NO localization**, and warns in its own
words that *"anything that defers M2 behind mapping work is deferring the only autonomy currently
within reach."* G1 (localization) is the deadest item on the board — **0 accepted fixes out of 20** —
and it gates **only M3**. Nothing in M2 touches it. ⇒ **Do not put localization in front of M2.**

*(The three gate items that stood here — G0 geometry, G2 motion truth, G3 venue — are **all closed**
and were removed 09-19. G0 detail → the WITHDRAWN section below · G2 → `project_rover_autonav` 09-13
· G3 → `bldc_can/evidence/t2_autonav_floor_20260916.md`. ⛔ **One claim in the deleted G2 item was
already twice superseded** — "the brake measures 0.69 m/s², 0.30–0.50 m from ~0.8 m/s". Current:
**1.28 m/s², 0.19 m.**)*

⛔ **Before any armed autonomous campaign: re-confirm S1 (kill switch)** — inviolable rule 4, and it
is due anyway after the ESC firmware change. **Start `rover-ekf-bridge` first, FLOOR ONLY, stop after.**

## ⏸ [WFB-NG — PARKED, NOT HIGH PRIORITY] — added 2026-07-30
> ⚠️ **Heading corrected 09-19: this block used to say "HIGH PRIORITY — WORK THIS BLOCK FIRST",
> which contradicted §4 above, where the whole block is PARKED.** The radio work is DONE bar one
> hardware action (**#22, reseat drone NIC-A ant0**). ⛔ Do not let this block set the agenda.
> Measured, not theorised. Raw numbers: [[reference_wfb_ng]]. **Read W0 before touching anything.**

### ⚡⚡ 2026-07-31 RESOLUTION — most of this block is now CLOSED. Read this first.
A **20 min simultaneous both-ends run under full video load** settled it. Numbers: [[reference_wfb_ng]].

**THE ONLY WFB ACTION LEFT: 🔴 reseat/replace the drone's NIC-A ant0 u.FL + pigtail + antenna.**
It is ~20 dB deaf (−48.5 vs −28.3 dBm, steady over 224 samples / 20 min). The GS reads both its
antennas identical, so the defect is on the **drone's RX side** — exactly the direction that loses
packets. Re-measure via 8102 immediately after.

⛔ **CLOSED 07-31, COMPRESSED 09-19 — these are the NEGATIVE results; do not re-propose any of them:**
**W1** GS EAGAIN socket overflow (relay lost 4 video blocks of 341 057 in 20 min — dead) · **W2.1**
trim MAVLink rates (downlink already ~100%; airtime only) · **W2.2** raise GS `rx_ring_size` (nothing
overflows — leave at 2 MB) · **W2.3** the 176→26 kbit/s drop (does not reproduce; 99.86-99.99%) ·
**todo #4** GS TX power (already maxed, 30 dBm, regdom BO permits 30 — nothing to turn up).
✅ **W2.4 / #6** hardcoded peer `10.5.6.50` is **CORRECT** — QGC laptop on the relay's Wi-Fi Direct
hotspot (`p2p-wlan0-0`, SSID `vind_rely`, ch149, relay 10.5.6.101/24). 🔑 **Ping fails = Windows
firewall, NOT a break.**
🔴 **W3** antenna imbalance = **ROOT CAUSE**, and only **NIC-A ant0** is bad (NIC-B is 3 dB, not 9).

**Still open beyond the antenna:** (a) uplink GS→drone loses **13.57%** of MAVLink payload /
**5.46%** tunnel, continuous not bursty — expected to improve when the antenna is fixed, re-measure
before doing anything else; (b) relay TX to the laptop at **31 dBm on ch149** shares a chassis with
the WFB RX on ch161 — possible co-located desense, untested; (c) `journalctl -u wifibroadcast@gs`
still unread — **`vind-admin` is in `sudo` but sudo needs a password**, so journald hides the unit.

⚠️ **Method note that cost a week:** compare payload **`tx.incoming` → `rx.out`** across the two
APIs. Do NOT use `rx.all` (the drone double-counts across 4 antennas — makes 13.6% look like 2.4%),
and do NOT infer radio health from MAVLink message rates at two `tcp:5760` endpoints (that path
includes mavlink-router and PX4 stream config — it is what produced the bogus "15% downlink").

### W0. ⛔ FIRST PRINCIPLE — the drone radio is HEALTHY. Stop blaming WFB by default.
First real link measurement (07-30, WFB JSON API on `127.0.0.1:8102`):
- **0 dropped / 0 truncated / 0 fec_timeouts over 117,570 video packets** (whole session, cumulative)
- TX latency 6-35 us avg, 361 us worst | RF temps 32-39 C | `throttled=0x0`
- **~34% airtime** of a 13 Mbit/s MCS1 PHY (~367 pkt/s, ~3.9 Mbit/s injected) — headroom exists
- `mavlink tx`: offers 179 kbit/s, injects 549 kbit/s (k=1/n=3), **drops NOTHING**

**When video breaks, WFB is sitting on an EMPTY input queue.** The 07-30 session proved the FPV
outage was a dead camera while the radio was flawless. **Suspect the source before the link.**
How to check in 5 s: TCP-connect `127.0.0.1:8102`, read newline-delimited JSON, look at
`video tx . packets.incoming[0]`. If it is 0/s, the radio is fine and the camera is dead.
(Counters are `[per_second, cumulative]`. Do NOT use the `wfb-cli` TUI for this.)

### W3. 🔴🔴 RX antenna imbalance — **ROOT CAUSE, and it is ONE chain on ONE card** (rev. 07-31)
20 min / 224 samples, steady throughout ⇒ **not a fade**:

| chain | avg rssi | verdict |
|---|---|---|
| NIC-A **ant0** | **−48.5 dBm** (min −55) | 🔴 **20.2 dB down — FIX THIS** |
| NIC-A ant1 | −28.3 dBm | healthy |
| NIC-B ant256 | −35.0 dBm | 3.0 dB gap, acceptable |
| NIC-B ant257 | −32.0 dBm | healthy |

**⚠️ Corrects the 07-30 table above: NIC-B is 3 dB out, NOT 9 dB. Only NIC-A ant0 is broken.**
The GS reads **both** its own antennas identical ⇒ the defect is **entirely on the drone's RX
side** — which is exactly the direction losing packets (13.57% uplink MAVLink loss vs 0.14%
downlink). 20 dB ≈ 10× range. **Action: reseat u.FL on NIC-A ant0, check pigtail + antenna, then
re-measure on 8102.** This is the whole remaining WFB job.

### W5. MTU margin is thin (hardening, no live fault)
`radio_mtu = 1445`; ffmpeg RTP averages 1354 B and `truncated=0` over 117k packets. But ffmpeg's RTP
default `pkt_size` is **1472 (> 1445)** with no guaranteed margin. Pin `-pkt_size 1400` when the
vision-node flags are applied (session item 3).

### W6. Radio headroom is now MEASURED — unblocks the 07-28 bitrate item
That item recorded headroom as "NEVER MEASURED". It is now: **~34% airtime used of a 13 Mbit/s MCS1
PHY.** There IS room to raise video bitrate — go straight ahead; the old "trim MAVLink first"
precondition is deleted (it was never a fix). ⚠️ But note the real constraint is **CPU, not radio**:
software x264 already needs ~80-95% of a core, see `~/ros2_ws/docs/vision_streaming.md`.

---

## [WFB-NG FIXES] — ⏸ PARKED (the "after OS backup" gate no longer applies)

### 1. Fix GS clock / NTP for real (Relay station vind-rly) — ✅ DONE, verified 2026-11-15
HOW: companion runs `chrony` as server (`conf.d/wfb-server.conf`: `allow 10.5.5.0/24` + `local stratum 10`); relay's `systemd-timesyncd` points at it (`timesyncd.conf.d/companion.conf`, `NTP=10.5.5.87`). Relay synced live, offset −3.6 ms. Companion RTC battery works since 11-15, so it serves correct time without internet. ⚠️ Relay's own RTC still does not hold (boots `Aug 23`) — fine while the companion link is up. → `project_relay_ntp_setup.md`

### 5. Fix channel reference in PXLABS_qgroundcontrol docs (local edit + push)
ARCHITECTURE.md and DEVELOPMENT.md both say `ch157` — correct value is **ch161**.
Clone repo, search `ch157` / `channel 157`, replace with `ch161` in both files, then push.
Repo: https://github.com/ArvinVeiyon/PXLABS_qgroundcontrol (branch: master)

### 8. Camera preset/RC migration — QGC half ✅ DONE, companion half = multicam Phase D
QGC presets: DONE 2026-07-19 (phase C — hardcoded video0-3 picker + front/bottom buttons
replaced by dynamic camera-list/alias UI; guard implemented in v2.0, discovery fixed v2.1).
REMAINING (Phase D, companion, go-ahead given — see project_vision_multicam_upgrade.md):
migrate to aliases/usbcam ids via v2.1 resolver:
- ros2_ws/src/rc_control/camera_sw_params.yaml:10-11 (front=/dev/video0, bottom=/dev/video2)
- ros2_ws/src/rc_control/config/rc_mapping.yaml:55-56 (same)
  → CH9 plan per design doc: low=FPV primary, mid=FPV+NAV-COLOR PiP, high=spare
- ros2_ws/src/optical_flow/optical_flow/optical_flow_node1.py:36 (/dev/video2)
- ros2_ws/src/optical_flow/optical_flow/optical_flow_node.py:36 (/dev/video3)
  → make device a ROS param (id/alias); WHICH camera optflow should use = open user
    decision (its original camera was physically removed).
  ⚠️ The "= Orbbec IR" annotations on those paths are NOT reliable — the Orbbec only owns
  /dev/videoN while `rover-camera.service` is STOPPED. With the wrapper running these paths
  hit whatever else is there (or nothing). The reason to migrate is that /dev/videoN is
  unstable, full stop — not that it specifically lands on the Orbbec.
✅ Cleanup DONE 2026-07-27: /etc/udev/rules.d/99-usb-cameras.rules **RETIRED IN PLACE**, not
deleted — the file now contains only a comment block explaining why (and a pointer to the
still-stale rc_control paths above). Repo copy restored in codex-work `b80034b` after
`d64850d` committed it empty.

### 8b. Vision open items — added 2026-07-28 (audit found these tracked NOWHERE)
From `~/ros2_ws/docs/vision_streaming.md`; all three were agreed/designed but never filed:
- **(a) backoff reset on the stall path** — `ros2_ws/src/vision_streaming/vision_streaming/
  vision_streaming_node.py:325-326` still resets `backoff_s` to 2 s after a run >60 s that
  **ended in a stall**. Longer waits are what actually recover the camera (16 s → 256 s of
  good video; 2 s → 14 s, dead), so the node earns a working delay and throws it away.
  Agreed fix = do NOT reset on the stall path. **STILL UNAPPLIED, re-verified live 07-30.**
  Item 2 of that list (settle delay with the device closed after a kill) is also unapplied.
  - **❌ CLOSED 2026-07-30 — item 3 (escalate to a USB port reset of 6-2 after N consecutive
    zero-frame starts) is NOT VIABLE. Do not build it.** Measured against a live-wedged LG:
    uvcvideo unbind/rebind → 0 frames; full USB de-authorize/re-authorize → 0 frames;
    retry at 640x480 → 0 frames; GStreamer → 0 buffers. **No software reset recovers this
    camera** — only physical VBUS removal. Replace the idea with: cap consecutive cold-start
    failures, then log a clear "camera requires physical replug" ERROR instead of looping
    silently for 20 minutes. → `~/ros2_ws/docs/vision_streaming.md`
- **(b) USB autosuspend** — `/sys/bus/usb/devices/6-2/power/control` is still `auto`
  (2000 ms). Pin to `on` via udev. "Fix regardless" per the 07-27 evening finding.
  **Priority DOWN 07-30**: hygiene only, already tested and NOT a cause, and the camera on 6-2
  has since been swapped. Do it if a udev rule is being written anyway; don't make a job of it.
- **(c) vision_config_manager v2.3.0 — bitrate control** (feature, not a fix; user's idea,
  agreed, designed, NOT started). Companion half: optional `--bitrate` on `set-cam-params`
  (MUST stay optional — the shipped QGC build calls it without); `update_cam_params_config()`
  gains `bitrate=None`; `list --json` gains `active.settings.{primary,secondary}` so QGC can
  prefill. QGC half is theirs. Constraint: video FEC is k=8/n=12 (50% overhead). ⚠️ **"Radio headroom
  has never been measured" — CORRECTED 09-19: W6 measured it at ~34% airtime of a 13 Mbit/s MCS1
  PHY, so there IS room and the old "measure first" precondition is met.** The binding constraint is
  **CPU** (software x264 ≈ 80-95% of a core). Cheaper first lever, still unmeasured:
  `-preset ultrafast` → `veryfast` (better quality at the SAME bitrate, zero extra radio load).
  Test one lever at a time.
  ⚠️ Do NOT hand-edit the conf as a workaround — [[feedback_camera_qgc_only]].

---

## [ROVER AUTONAV] — added 2026-07-20 (see project_rover_autonav.md)

### 17. ✅ DONE 2026-10-30 — `camera_sw_node_obsolute.py` deleted (`ros2_ws` `063c614`) + its build copy; `shutdown_reboot_node_obsolute.py` deleted too.
Local edits from the April STL-19 work: `~/codex-work/archive/ldlidar_stl_local_edits_20260417.patch`.

### 20. Revisit RO_YAW_RATE_P / RO_YAW_RATE_I after a real floor run (added 2026-07-21)
⚠️ **The "← NEXT ACTION" marker on this item was stale and has been removed** — it dated from
2026-07-21 and the plan has moved to the G-gates. S3 (yaw open/closed loop) is already solved.
This is a tuning refinement, not the next thing to do.
**FIELD CHECKLIST tracked at `~/ros2_ws/docs/archive/yaw_tuning_session.md` (archived — superseded by `rover_yaw_response.md`)** — preconditions,
bring-up, baseline-then-tune, opportunistic gyro-yaw + /scan checks, safety, teardown, results-log table.
CONFIRMED NEEDED by the L2 run: armed yaw drove wheels MUCH harder (~700-850 rpm) than forward (~156 rpm).
Those gains were tuned while `RD_WHEEL_TRACK` was 0.43 — a ~39% oversized track, which sized the
commanded wheel differential (Δv = ω × track). The allocation they were implicitly compensating for
has changed now that it is 0.31. The gyro-closed rate loop hides much of this in steady state, so
expect the difference mainly in feedforward/transient response. Re-check after a real floor run.

### 21. Use the camera IMU alongside the FC IMUs (user idea, 2026-07-21) — ✅ **ITEM 1 SHIPPED**
The Gemini 336L has its own IMU (`/camera/accel/sample`, `/camera/gyro/sample`; enable with
`enable_accel:=true enable_gyro:=true`, now on by default in `rover-camera.service`). Ranked by
value, honestly:
1. ✅✅ **SHIPPED 2026-08-09 AND VERIFIED — `yaw_source: camera_gyro` is LIVE in `rover_odometry`.**
   ⚠️ **Corrected 09-19: this item was still filed as OPEN, and the "historical list" note below
   asserted "#21 gyro-yaw remains OPEN". It is not.** Skid-steer yaw from wheel speeds is inherently
   bad — all four wheels *must* slip laterally to turn — so wheels now carry forward distance only
   and the **camera** gyro carries heading. 🔴 **It went to the CAMERA gyro, not the FC's, because
   the FC heading is UNUSABLE** (it is the EKF's fused yaw, not the gyro; 2 untested suspects,
   `bmm350` and GPS, and the DRONE shares that FC).
   ⏭ **The one piece left is the QUEUED index item:** bridge `vehicle_angular_velocity` to DDS
   (`dds_topics.yaml:60`) to decouple odometry from the camera — **needs an FC flash.**
   ⛔ Verify any reflash by GIT HASH (our own build carries the hardfault fix).
2. **Independent cross-check of FC IMU health.** The camera IMU is a genuinely independent gravity
   reference — it is what let the camera mount pitch/roll be measured tonight. Useful for sanity-
   checking accel calibration (cf. the "accel 0 inconsistency" episode), where the FC's own IMUs
   cannot arbitrate between themselves.
3. **VIO (visual-inertial odometry)** — the ambitious option: camera IMU + depth/colour for
   drift-free-ish motion estimation that survives wheel slip entirely. Real payoff for GPS-denied
   nav, but heavy on the RPi5, which already shares compute with vision streaming (`/scan` alone
   drops to ~13-19 Hz under load). Do NOT start here; revisit only after Nav2 works.
4. **Feeding the camera IMU into EKF2 as an extra IMU: not practical.** PX4 EKF2 has no external-IMU
   input path; only external *vision* pose/velocity, which is what `rover_ekf_bridge` already uses.
**Recommendation: do (1) first — it is cheap, principled and helps SLAM immediately. Keep (2) as a
diagnostic. Defer (3). Drop (4).**

### 14. Rotate the GitHub PAT embedded in the codex-work remote URL
✅ **Remote switched to SSH — verified 10-30** (`git@github.com:…`). 🔴 **Still open: the operator must REVOKE the token(s) in a browser** (`~/git_key` is still on disk, root-owned).
See `project_codexwork_token_in_remote.md`.

---

## [ROVER OUTDOOR — PRIMARY TARGET] — added 2026-07-23 (see ros2_ws/docs/roadmap.md §4, O1-O5)
Goal: rover drives itself to a **GPS waypoint** in open outdoor space, **360° obstacle avoidance**, no
operator. Indoor GPS-denied (L0-L4 done, L5/L6 next) is the stepping-stone + GPS-loss fallback. These
outdoor tasks come AFTER the indoor brain is proven (L5+L6). Both O1 and O2 need hardware the user is fitting.

### O1. Fit a 2D 360° LiDAR — ⛔ **THE STL-19 IS GONE (11-10: given to another person's Ackermann rover).** ✅ **D500 BOUGHT + FITTED 12-20, Nav2 source `64cb54c`, reflex 12-21; ⬜ localization.** (was: To buy: RPLIDAR C1 or D500 / STL-19P.) Order: Nav2 obstacle source → reflex → localization. *(STL-19 notes below = reference for an LDRobot-family unit only)*
LDRobot STL-19: 360° 2D, **0.02-25 m, ~10 Hz** LaserScan; UART **ttyAMA3 @ 230400, RX-only** (lidar TX →
RPi RX, no commands); `dtoverlay=uart3-pi5`, TF `base_link→base_laser` 0.18 m (re-measure mount).
- Hardware went to another team 2026-04-17 → **need the physical unit back first**.
- Driver `ldlidar_stl_ros2` (node LD19) is **NOT in `ros2_ws/src` any more** (removed 04-17, verified 10-30) — re-clone,
  then apply `codex-work/archive/ldlidar_stl_local_edits_20260417.patch` (pthread include + hardcoded `/dev/ttyAMA3`).
- Steps: reconnect hw → re-clone + patch → enable `ttyAMA3` → build → install/enable `ldlidar.service` (unit template in
  `codex-work/archive/ldlidar_stl19_install_guide.md`).
- ⚠️ **`/scan` conflict**: lidar driver AND `depth_to_scan` both publish `/scan`. Fix: **lidar owns `/scan`**
  (SLAM + 360° costmap); remap depth to **`/scan_depth`** as a separate Nav2 costmap layer.

### O2. Integrate the DroneCAN GPS ~~(blocked on module choice + fitting)~~ ✅ **FITTED + SEEN ON DRONECAN 12-12 (node 125, see revisit step 7)** — ⏫ **PULLED FORWARD 12-12 (outdoor testing) = revisit step 7**
- DroneCAN/UAVCAN bus already live (VESC ESCs addr 10-13) → GPS is one more node on it.
- PX4: enable `UAVCAN_ENABLE` (GPS subclass) + set `EKF2_GPS_CTRL` to fuse GPS (**FC param path, MAVLink-only,
  not DDS**). Verify `/fmu/out/vehicle_gps_position` populates + `vehicle_global_position` goes valid.
- Nav2: outdoor GPS nav via `navsat_transform_node` (robot_localization) or Nav2 GPS waypoint follower.
- **Module make/model: TBD — user to confirm** (sets the exact DroneCAN GPS driver params).

### O3. Outdoor 2D-lidar SLAM (builds on L6) — ⏸ **PARKED 12-12 until M3**
slam_toolbox on the lidar `/scan` (2D-lidar SLAM is far better than depth-derived scan) + fold the 336L
forward depth in as a costmap layer for low/overhang obstacles the flat 2D plane misses.

### O4. Outdoor Nav2 with GPS waypoints (builds on L5) — ⏸ **PARKED 12-12 until M3** · 🔄 **12-21: its first slice is LIVE work — the motion-free GPS/QGC/Nav2 route PREVIEW** (top of this file; contract `REVIEW_CLOSEOUT` §4). Execution stays parked.
`navsat_transform` / GPS-waypoint-follower launch config (distinct from the indoor SLAM launch); global
plan to a GPS coordinate, local costmap from lidar+depth, controller → `/cmd_vel` → autonav_mode.

### O5. Outdoor safety hardening (extends L7) — ⏫ **PULLED FORWARD 12-12 = revisit step 1**
Terrain handling, dynamic obstacles, and **GPS-loss failsafe → wheel/gyro dead-reckoning + reflex stop,
never an uncontrolled state**. Caveat to design around: STL-19 is a **2D** lidar (fixed-height plane) — on
uneven terrain it can miss low obstacles or read a slope as a wall; the forward 3D 336L covers that gap.

## OPEN ITEMS RAISED 2026-07-26 (the "closed today" log has been removed)

### Opened today
*(Item 1 removed 09-19 — `dtoverlay=disable-wifi` was verified closed 09-10, nothing further.)*
2. **Establish what NIC RELAY-STN actually has.** `wlx90de80d824d6` is on the companion now, so the
   relay's documented uplink is gone and `.221` does not answer. See [[project_relay2_relaystn]].
   🔴 **09-03: `wlx90de80d824d6` IS NOT ON THE COMPANION EITHER — `0bda:c811` is absent from
   `lsusb`.** The companion uplink is a **TP-Link Archer T2U PLUS `2357:0120` (RTL8821AU)** =
   `wlx8c86dd5beed9`. **So that adapter is loose/elsewhere — find the physical hardware before
   planning around it.** → [[project_boxb_pcie_usb]], [[reference_this_machine]]
3. **Fit the printed camera bracket, then run the 4-step as-built check** at the foot of
   `ros2_ws/launch/depth_to_scan.launch.py` (measure to the left IR imager, re-derive pitch/roll from
   `/camera/accel/sample`, restart rover-scan, tape-measure a `/scan` return). **Blocks L5.**
4. 🗄 **CLOSED 12-12 — effectively done (`ground_hazard` x_min 0.45, costmap min range 0.40)** — **Crop the rover's own deck out of the depth cloud before the L5 Nav2 voxel layer** — at cam_z
   0.305 with cam_x 0 the top plate fills the bottom ~third of the frame (11.5°/83 px). Harmless for
   `/scan` (±20 px band) but Nav2 would mark a permanent obstacle around its own nose.
5. 🗄 **DROPPED 12-12 (two Pis now)** — **Profile `wheel_odometry_node`** — 26.9% CPU for 100 Hz arithmetic is high, and it is in the
   autonomy path where L5 will need the headroom. Suspect the same unthrottled per-message logging
   pattern as tfmini / ros2_ws todo #17.
6. ✅ **CONFIRMED 2026-09-09/10 — the VESCs DO doze off, and it is reproducible.** Measured
   `esc_count 5, esc_online_flags 8` (bit 3 only = addr 13 rear-left) at rest, **before and after an
   FC reboot**; the other three were absent from the bus until the operator powered them for the
   brake test, after which all four reported. ⚠️ **Still UNKNOWN and still the thing that matters:
   can they sleep again WHILE ARMED?** If so `/odom` drops out under the EKF bridge, in the safety
   path. 🔑 **`esc_online_flags` is the cheap check — read it before trusting per-wheel ESC data,
   and never read a missing ESC as a silent one.**
7. ✅ **`/var/lib/aide/aide.db.feb22.bak` DELETED 10-30** (operator). `aide.db.new` (129 MB) deleted too.
8. **Fix `system_files_sync`'s armed-skip** — it skips entirely when the FC reports armed, so it is
   an unreliable backstop during work sessions (this is how the WFB_NICS mitigation was lost on 07-25).

## 2026-07-28 — camera bitrate control (OPEN, agreed, not started)
⚠️ **Deduplicated 09-19 — this was a second copy of item 8b(c) above. Kept here, because this is the
version with the SYMPTOM:** raising the camera to 1280x720 left `bitrate = 2000K`, dropping
bits/pixel 0.129 → 0.072 (soft picture). Design + constraints are in 8b(c) and
`~/ros2_ws/docs/vision_streaming.md`; ⛔ don't maintain two lists.
✅ **One constraint there is now ANSWERED: "radio headroom UNMEASURED" is false** — W6 measured
**~34% airtime of a 13 Mbit/s MCS1 PHY.** There is room. 🔑 The binding constraint is **CPU**, and
the cheaper first lever is still `-preset ultrafast` → `veryfast` (better quality at the same
bitrate, zero extra radio load). ⛔ Do NOT hand-edit the conf — [[feedback_camera_qgc_only]].

---

## OPEN ITEMS RAISED 2026-07-30 (the "closed/killed today" log has been removed)

⚠️ **One retraction worth keeping:** *"See3CAM only does ~16 fps on the 480M bus"* was **WRONG**. It
does a real **60 fps** at 720p MJPG over USB 2.0 — the 16 fps was auto-exposure in a dark room.
**You do NOT need a blue USB3 port for full frame rate.** Correct this if it resurfaces anywhere.

### Opened today
*(Item 1 — See3CAM soak — removed 10-30: passed 07-31, and the LG is now the FPV camera, so its reboot check is moot.)*
2. **Discriminate LG-faulty vs connector-6-2-bad-under-load.** The swap confounds them: See3CAM
   100 mA vs LG 500 mA. Test = put the LG in the free port **`4-1`** (different host controller and
   power path) and soak. **Blocked: enclosure is assembled.** Do it next time it's open.
3. **Apply the vision_streaming_node.py fixes** (all verified live 07-30, all unapplied):
   - `-g 30` + `-tune zerolatency` + `-pkt_size 1400` — **highest value**; x264 default keyint is
     250 frames ≈ 8.3 s at 30 fps, so one lost keyframe smears for up to 8 s over the radio.
   - wire the `fps` conf key through to `-framerate` (currently read by QGC, **never used**).
   - `frame=0` counts as progress → 30 s grace silently becomes ~50 s.
   - backoff reset on the stall path (= item 8b(a)).
   - `rclpy.shutdown()` RCLError — fires on **every QGC camera change**, dumps a traceback exactly
     when you'd be checking whether the swap worked.
   - cap consecutive cold-start failures → log "camera requires physical replug" instead of looping.
*(Items 4 and 5 removed 09-19: **4** was a superseded copy of the antenna table that just pointed at
W3 above, and **5** was the already-deleted "trim PX4 MAVLink stream rates" — ⛔ which stays deleted:
it fixes nothing, downlink already delivers ~100%, and the bitrate item no longer depends on it.)*
7. **Boot-time clock is wrong until NTP steps it.** `systemd` claimed services started `Jul 29
   00:31`, `last -x reboot` said `Jul 25 11:36`, `uptime -s` said `Jul 30 22:41:45` — all three
   disagree on the same boot. **Journal timestamps around a boot are not trustworthy**; don't
   correlate a WFB event against a vision event across a reboot without checking. Companion has
   internet + NTP synced, so this is boot-window skew only. Related: [[project_relay_ntp_setup]].
8. **`camera_name` fallback in the conf is dangerous.** `/dev/video0` did not exist for most of
   07-30 (nodes were video8/video9). If sysfs `usbcam-*` resolution ever fails, ffmpeg is pointed
   at a node that is not the camera. Consider failing loudly instead of falling back.
9. **Verification method note (about MY checking, not a hardware bug).** A drone-side packet-flow
   check (`wfb_tx video incoming` ~200 pkt/s, 0 drops) does not by itself prove the picture is
   moving. Confirm at the GS when it matters. **No dup-padding problem has ever been observed on
   the See3CAM** — it ran 11:49 clean and the user saw a normal moving picture throughout.

---

## 🔧 PX4 PARAMETER AUDIT — 2026-08-14
> 📄 **FULL AUDIT + CHANGE LOG: `~/ros2_ws/docs/px4_param_audit.md`** (every value as read, the
> verified-correct list, findings P1-P9, and the derivations). **Pull from there — not duplicated here.**
> Applied changes also land in `setup_manual.md` §A7, the canonical param changelog.

**Open items:** ✅ **P1 `RO_MAX_THR_SPEED` — CLOSED 09-13, removed from the open list 09-19.** The
sweep it asked for was answered in the negative under torque mode, and the RPM migration then made
the question moot: the value is now **4.93**, floor-validated. ⛔ Don't re-run an 08-14 sweep. ·
P4 `RO_SPEED_TH` −1 would kill the 0.14 floor but is **GATED ON THE ESC-DROPOUT FIX** ·
~~P5 `RC_MAP_KILL_SW`=12 vs docs "ch8"~~ ✅ **DONE 2026-09-12 — docs/tools fixed (`ros2_ws` `6506bdb`).** 🔴 **It had already cost an armed run before anyone actioned it: the operator was told to hit ch8, moved ch5 (ARM) instead, and S1 came back inconclusive.** · P6 read `si_motor_poles` ×4
in VESC Tool — ✅ **SETTLED 09-12, leave it alone** (`si_motor_poles` is a LINKED PAIR; "fixing"
poles silently HALVES `/odom`) · P8 outdoor/M4 params · P9 not audited: `EKF2_*` (SHARED WITH
DRONE), sensor/RC cal, per-ESC output index.

⛔ **SUPERSEDED — DO NOT RE-APPLY.** `RO_DECEL_LIM` 0.5 / `RO_ACCEL_LIM` 0.3 / `RO_SPEED_LIM` 0.60
were applied, saved and reboot-verified on 08-14 — and then **CAUSED A HARD WALL HIT IN MANUAL
DRIVE the same day and were ALL THREE REVERTED.** This entry recorded step 1 and was never updated
for step 2; read as-was it invites someone to restore the crash configuration.

✅ **READ FROM FLASH 2026-08-16, DISARMED — the reverted values are what the FC actually holds:**
`RO_ACCEL_LIM` **−1.0** · `RO_DECEL_LIM` **−1.0** · `RO_SPEED_LIM` **0.70**.
🔑 **The `param save` question (old item (c)) is CLOSED.** The FC hardfaulted and rebooted **≥9
times on 08-16**; RAM-only values cannot survive that, so the revert is provably **in flash**.
The reboot loop accidentally performed the verification nobody had run.
🔴 **SUPERSEDED 2026-09-14 — `RO_DECEL_LIM` IS NOW 5, DELIBERATELY. `RO_ACCEL_LIM` STAYS −1.**
⛔ Do NOT "restore" −1 on the strength of the paragraph above. The 08-14 crash was decel **0.5**
with `RO_MAX_THR_SPEED` **0.60** — a 1.2 s powered ramp-down. That divisor is now **4.93**, so
📏 **ramp = decel ÷ `RO_MAX_THR_SPEED`**: decel 5 ÷ 4.93 = **0.99 s** at FULL throttle, and only
0.05-0.5 s at the 3-30% stick actually used. ⛔ **Never reuse an August decel figure without
redoing that division.**
🔴 They still slew the MANUAL stick **and the collision reflex** (which publishes a fake
`ManualControlSetpoint`), so ⚠️ **re-verify the 0.69 m reflex standoff after any decel change** —
it was sized against a 0.19 m stop. 🔴 And `RO_SPEED_LIM` **does not limit Manual at all**: full
stick is 4.93 m/s, not 0.70. → [[px4_rover_control_scope]], [[scope_px4_params_by_control_flags]]

⏭ **STILL OPEN: ramp-tracking is NOT verified on the vehicle.** ⚠️ **Corrected 09-19 — this used to
read "moot while both limiters are −1". That stopped being true on 09-14, when `RO_DECEL_LIM` was
set to 5 deliberately.** There IS a ramp now, it slews the manual stick **and the reflex**, and it
has only ever been checked by **arithmetic** (09-18: +0.057 m at 0.75 m/s, worst case ~0.25 m against
0.69 m of clearance) — ⛔ **which is enough not to book floor time for it, but it is an open number,
not a measured one.** **Gate on MEASURED speed, never the command.**

---

## ✅ FC HARDFAULTS — CLOSED 2026-08-29. ⛔ DO NOT SWAP THE FC. DO NOT REOPEN THIS.

🔴 **The only live hazard, and it is a real one:** the firmware running is **OUR OWN BUILD** with the
NXP fix (PR #28141) cherry-picked. **Any reflash from upstream, or from `~/fc_firmware`, brings the
hardfaults back.** ⇒ **verify by GIT HASH, never by `flight_sw_version`.** Detail: `HARDFAULT.md`,
[[project_fc_hardfaults]].
⚠️ **3 fault logs are still on the SD card, so QGC re-announces them every boot.** That is cosmetic.

## 🗺️ 2D OCCUPANCY GRID — CHECKED 2026-08-16, CLOSED

✅ **The `house_map_v4` grid is roughly correct. ⛔ My earlier "unusable" call was WRONG.**
Method: `tools/grid_review.py`. ⛔ **Do NOT "fix" it:** `MaxGroundHeight` 0.28 is 3× the truth —
**keep 0.10**; and `NormalsSegmentation false` is what produced the ray-tracing spikes that got the
v5 reprocess rejected. **Changing either makes the grid worse, not better.**

### 🔴🔴 THE REAL CONSTRAINT IS THE ROOM, NOT THE MAP — ✅ **ANSWERED 09-14/16, kept as the reason why**
**Rover footprint 0.73 × 0.450 m ≈ 0.33 m² vs ~2 m² of open floor** (≈ a 1.4 × 1.4 m clear patch).
⚠️ **Width corrected 09-19: this said 0.56 m.** **0.450 is what the CODE uses** — verified in
`src/rover_nav2/config/nav2_forward.yaml` (both footprints are `±0.225` in y, `+0.345/−0.385` in x);
**0.560 came from a SALES QUOTATION** and four docs copied it. 🔑 No gap unless a tape disagrees.
**The rover is still ~a sixth of the room's free space**; add Nav2 inflation and there is almost
nothing to plan through.
⛔ **T2 CANNOT RUN IN *THIS ROOM*** — its spec is a clear 2 m corridor and `t2_straight_goal_test.py`
refuses to start below `distance × 1.35 + stop_distance` ≈ **3.05 m** of clearance.
✅✅ **BUT T2 IS NOT BLOCKED ANY MORE — the venue decision was taken 09-14 (CORRIDOR) and T2 PASSED
n=3 on 09-16, tape-adjudicated** (2.130 / 2.025 / 2.000 m against a 2.0 m goal). ⚠️ **The old
"OPEN GOAL-LEVEL DECISION — corridor / re-scope to 0.8 m / drop this room" was removed 09-19; it had
been answered for five days.**
🔑 **T2 ADJUDICATES ON TAPE, NOT `/odom`** — and that rule outlives the fix. ⚠️ **The "~24% under-read
at crawl" quoted here is superseded:** the error is **SPEED-DEPENDENT** — 0.946 @0.15 · 1.000 @0.25 ·
1.030 @0.75 m/s (3 tape points, 09-16). ⇒ **quote every odom distance with its speed** → `rover_odometry`.

## ⛔⛔ WITHDRAWN — "THE CAMERA WAS PHYSICALLY ROTATED" (claimed 2026-08-16)

**IT WAS NOT ROTATED. THE MOUNT IS AND WAS CORRECT. THE OPERATOR SAID SO REPEATEDLY AND HE WAS
RIGHT — DO NOT RAISE THIS AGAIN.** Withdrawn 2026-09-04, **re-measured 2026-09-10: pitch 1.436°,
roll −0.447°, |g| 9.7769, sd 0.006, 12,145 samples** (`tools/cam_mount_probe.py`). A normal level
mount. Every camera-referenced constant it declared "suspect" — `front_overhang` 0.337, `/scan`
scale 0.9845, the 0.345 m standoff, the gyro heading TF — **stands.**

🔑 **The only real defect was a STALE CONFIG, now fixed:** `depth_to_scan.launch.py` still carried
the 07-27 values (`cam_pitch` 0.0406, `cam_roll` 0.0100) from before the camera came off and went
back on the top plate. The remount landed ~1° different in each axis — ordinary variation. Updated
2026-09-10 to the measured values, **made live by the 2026-09-11 boot, and VERIFIED against a flat
wall that night — both constants held to 4.6 mm on tape.** ✅ **This sub-item is now CLOSED.**

### 📌 Surviving fact from the deleted 08-16 ESC experiment — ✅ **fully closed 10-24**
🔑 **What IS proven: the LEFT/RIGHT allocation.** A 0.3 rad/s yaw drove the right pair (10, 12) and
the left pair (11, 13) in opposite directions with the correct differential, matching
`actuator_function` 102=right / 101=left, and the **addr-10 sign inversion is confirmed** (09-16: the
old `-1` would have read HALF; it read 8% more).
✅✅ **FRONT vs REAR is now PROVEN too — 2026-10-24, each wheel spun ALONE and named by the operator:
10=FR 11=FL 12=RR 13=RL.** → `esc_telemetry`.

---

# 🔗 ITEMS 22–27 — RECONCILED 2026-09-18. These were cited in `MEMORY.md` but never written here.

`MEMORY.md` pointed at `#22`, `#25`, `#26`, `#27` for weeks while this file's numbering stopped at
**21** — the references resolved to nothing. Content recovered from the index one-liners and given
real entries. 🔑 **Numbers are the contract between the two files. Never cite one here that does not
exist.** ℹ️ **#23 and #24 were never used** — the gap is deliberate, don't "fill" it.

⛔ **`5. Antenna tracker HW` — DROPPED 2026-09-19 ON THE OPERATOR'S CALL.** It was cited in
`MEMORY.md` as existing "ONLY there" while having **no content in either file** — a citation pointing
at nothing. Both mentions are now deleted. **Do not resurrect it from an old copy of the index.**

### 22. Reseat drone NIC-A ant0 — the last WFB action, and it is HARDWARE
⏸ The whole WFB block is PARKED and this is the only thing left in it. **Not a software item; do not
re-debug the radio to avoid doing it.** 🔑 Standing rule: the drone TX is healthy — when video breaks,
WFB's input queue is EMPTY ⇒ **suspect the source, not the link.** → `reference_wfb_ng.md`

### 25. `camera_sw_node` still keys `/dev/video0`
⛔ **Never key a camera by `/dev/videoN`** — the numbering reshuffles. Must key on
`usbcam-<vidpid>-<serial>-i<iface>` like the rest of the vision stack.
→ `docs/vision_streaming.md` · `project_vision_multicam_upgrade`

### 26. The Orbbec clone is GITIGNORED — a re-clone silently restores this bug
🔴 The fix is a local patch that is **not tracked**. Anyone re-cloning gets the broken tree back with
no warning. Patch is preserved at `codex-work 16665f5` — reapply after any re-clone.
⚠️ Related: `align_mode:=HW` is still **untested**; it would kill the depth-glitch class and save
~71% of a core.

### 27. Reflex still reads `/scan`, not `/scan_3d` — and it is only a param
`collision.scan_topic` is configurable; nothing needs rewriting. **The blocker is proof, not code:
it needs ONE low object that `/scan` misses**, to show the 3D topic catches what the 2D one cannot.
Gated behind G4 (wire `/scan_3d` into a Nav2 `voxel_layer`); measure R6 first.
