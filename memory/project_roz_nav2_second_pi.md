---
name: project_roz_nav2_second_pi
description: "ROZ-NAV2 (10.10.10.11) = camera + scans + Nav2 SERVICE (enabled 11-29); companion keeps MAVLink/uXRCE/odometry/WFB. 14 companion units masked. Link 1.2 ms. Peer shutdown INSTALLED 11-29 (poweroff only, real test pending). Resume section inside."
metadata:
  node_type: memory
  type: project
  originSessionId: b3ab384f-c06c-418b-8ff7-a7ffd73ccca0
  modified: 2026-12-20T07:43:02.943Z
---

# ROZ-NAV2 — the second Pi 5 (set up 2026-11-28)

**Operator decision 11-28 (plan 1):** the new Pi is the **standalone depth camera + Nav2 box**.
The companion (Vind-Roz, 10.10.10.10) keeps **MAVLink router, uXRCE agent, rover-odometry, WFB**.
This SUPERSEDES `autonav_goal.md` "2nd Pi = telemetry + WFB only" — ⚠️ that doc is not yet edited.

**Access:** `ssh roz@10.10.10.11` (key installed; sudo password = ask the operator, never stored).
Link-local 169.254.x on eth0 CHANGES with machine-id — don't use it. Direct cable, ~0.2 ms RTT.

## Done + verified
- Was a straight CLONE of the companion: same hostname, same `10.10.10.10`, same machine-id → all fixed.
  Hostname `ROZ-NAV2` pinned in `/boot/firmware/user-data` (backup `.bak.20261128`) **and**
  `/etc/cloud/cloud.cfg.d/99-preserve-hostname.cfg` — 🔴 cloud-init reverted `hostnamectl` alone on reboot.
- eth0 static moved to `10.10.10.11/24` in `/etc/netplan/60-eth0-recovery.yaml`.
- DISABLED there: mavlink.router, microxrce-agent, rc_control_node, rover-odometry, rover-autonav-mode,
  wifibroadcast, `system_files_sync.timer` (🔴 it would auto-push a clone's files to codex-work).
- Clock: no internet there → `systemd-timesyncd` drop-in `NTP=10.10.10.10`; companion chrony got
  `/etc/chrony/conf.d/nav2-eth0.conf` (`allow 10.10.10.0/24`). Was 7 weeks wrong before.
- ros2_ws fast-forwarded to `9a33d8c` (pushed as ref `sync-from-companion`); px4_msgs `86d8239` +
  iflib `4a3370f` IDENTICAL both sides; rover_nav2 rebuilt.
- 🔑🔑 **`loginctl enable-linger roz` IS REQUIRED on a headless box:** logind `RemoveIPC` deleted the
  camera's Fast DDS `/dev/shm` segments every time the last SSH session closed ⇒ LOCAL subscribers got
  0 Hz while the REMOTE Pi (UDP) got 30 Hz. ⚠️ companion has linger=no too — safe only while a session is open.
- Camera stack MOVED: rover-camera/-scan/-scan-3d DISABLED on the companion, live on ROZ-NAV2.
- `usb_max_current_enable=1` in ROZ-NAV2 config.txt (backup `.bak.20261128`): under the 600 mA cap the
  Gemini reset-looped every ~2.9 s at stream start (40 resets). Pi reports PSU max_current 3000 (no PD).

## ✅ 11-28 ~11:00 AFTER PSU SWAP — rail PASSED; full record = `ros2_ws/docs/roz_nav2_compute_node.md` (`f1dc0a5`)
- ROZ-NAV2 30 fps: mean 5.147 · min 5.037 · 0/346 <4.9 · `0x0`. Camera back at `depth_fps:=30`; camera/scan/scan-3d ENABLED.
  `rover-nav2` started (flat yaml), waits on TF. Companion idle rail 5.09 mean, 0 dips — ⚠️ LOADED verify still not done.
- ✅✅ **FC uXRCE-DDS RESTORED 11-28 21:20 — CAUSE = PIN MISCONNECTION at the header (operator), NOT a dead pad.**
  Dead ~11-15→11-28 (0 bytes on `ttyAMA4` even with the agent stopped). Correct map: FC **TELEM3** (`UXRCE_DDS_CFG` 103,
  921600) → Pi **pin 32 GPIO12 = Pi TX → FC RX** · **pin 33 GPIO13 = Pi RX ← FC TX** · MAVLink = TELEM2 → pins 8/10
  (GPIO14/15, `ttyAMA0`). 🔑 **0 RX bytes with the agent stopped ⇒ check the wiring FIRST** (the client pings nonstop).
  After restore: `sensor_combined` 91 Hz · `vehicle_status_v1` 1.9 Hz. ⚠️ new session ⇒ re-register `autonav-mode` DISARMED.
- 🔴 **`rover-nav2` has `Wants=rover-odometry rover-autonav-mode`** ⇒ starting Nav2 on ROZ-NAV2 STARTED them there (dup `/odom`
  once DDS returns). ⏭ mask both on ROZ-NAV2 — **classifier DENIED it 11-28, needs operator OK.** Also `wifibroadcast@drone`
  still ENABLED there (inactive) — disable, same approval.

## ✅✅ 11-29 — NAV2 LIVE ON ROZ-NAV2 AS A SERVICE (operator OK for every step below)
- **`rover-nav2` ENABLED + ACTIVE on ROZ-NAV2** (flat yaml via the unit's `NAV2_PARAMS`), "Managed nodes are active", 1 benign WARN
  (bt_navigator error_code defaults). ⛔ **Never run it by hand alongside the service** — a manual launch ignored SIGINT, the
  service's `controller_server` then FAILED to activate (same node name); fix was kill the session-scope procs + restart the unit.
  🔑 `ros2 topic info` showed 2 publishers afterwards = **ros2 daemon CACHE ghost** — `--no-daemon` showed 1.
- Verified from ROZ-NAV2: `/odom` + `/tf` 100 Hz from the companion over eth0 (1 `/odom` publisher) · `/scan` `/scan_3d` 30 · depth 30 ·
  TF `odom→base_link` + `base_link→camera_link` (0.305) complete · timesyncd offset **+1.1 ms** to 10.10.10.10 · 0 TF drops ·
  both costmaps populated (local 1.5 Hz pub vs 2.0 set, global 0.6 vs 1.0). Rates set: controller 10 · smoother 10 · bt 10 ms ·
  replan 1 Hz (stock `navigate_w_replanning_time.xml`) · local costmap 5/2 · global 2/1. **NOT yet driven armed in the 2-Pi setup.**
- **MASKED on ROZ-NAV2 (14):** rover-odometry, rover-autonav-mode, mavlink.router, microxrce-agent, rc_control_node, rover-ekf-bridge,
  vision_streaming, system_files_sync .timer+.service, block-traffic, wifibroadcast, wifibroadcast@drone, wfb-cluster, wfb-cluster-node.
  🔑 Their unit files lived IN `/etc/systemd/system` (mask can't overwrite) ⇒ moved to
  `/etc/systemd/system/.companion-units-removed-20261129/` first. Undo = `unmask` + mv back. Nav2's `Wants=` on them is now harmless.
- **Disk cleaned 34 → 21 GB used:** removed bags (all 56 also on companion), PX4/fc_firmware/ubuntu-server/XRCE/mavlink-router/wfb-ng
  (+backups)/VESC/pyocd/py_app/py_env/stray_home_ws, `.ollama`, codex-work, codex-relay-mirror, bin, quotes, fc_param_backups, old CSV/PNG.
  **Secrets removed there:** `git_key`, `.claude/.credentials.json`, `.codex/auth.json` (NOT revoked — companion copies still live).
  KEPT: ros2_ws, rover_data/maps+logs+fc, probe scripts, railtest.sh, Claude install (.nvm/.local/.claude — operator didn't say), rtl driver srcs.
- CPU 11-29 ~12:07: companion 70 % idle (wheel_odometry 51 %, ffmpeg 30, claude 18, XRCE 11) · ROZ-NAV2 73 % idle (camera 49, Nav2 ~43 total).
- ⚠️ Colour fps **27.5 → 20.8** (set 30) by 12:54, rail 0x0, load ~2 — cause unknown; depth unaffected. ⚠️ `depth_registration:=true`
  ⇒ a colour death takes depth with it. ⏭ log colour rate over minutes.
- ⚠️ Companion `throttled=0x50000` this boot (past UV, not live) — unexplained.
- 🔴 Operator pasted the sudo password into the chat 11-29 — recommended a change. ⛔ still never store it.

## ✅ 11-29 PM — re-verified, latency measured, guard + peer shutdown (operator OK each step)
- After reboot: `rover-nav2` active, "Managed nodes are active", 1 `/odom` publisher, TF across the link ✅.
- **Link latency:** `/odom` header age at ROZ-NAV2 median **1.2 ms**, p95 2.1, max 4.3 (clock offset 35 µs, ping 0.24 ms)
  ⇒ uXRCE agent STAYS on the companion (FC TELEM3 wired there); Nav2 cycle is 100 ms. ⛔ don't re-open.
- **No heartbeat needed between the Pis:** `/cmd_vel` watchdog 0.5 s in autonav_mode covers ROZ-NAV2/cable death.
- **Peer shutdown INSTALLED + ENABLED** (operator: shut ROZ-NAV2 on companion POWEROFF only): `nav2-peer-power.service` +
  `/usr/local/bin/nav2-peer-poweroff` (sources in `codex-work/System_files/`). Acts only if a poweroff/halt job is
  queued; reboot / manual stop ⇒ peer stays up (✅ manual stop tested). ROZ-NAV2 already had NOPASSWD `/sbin/shutdown`.
  ⚠️ script is 644 (sudo `cp` only, no chmod) ⇒ ExecStop runs it via `/bin/bash`. ⏭ **test ONE real companion poweroff, operator present.**
- 🔑 sudo on the companion: NOPASSWD for `/usr/bin/systemctl`, `/usr/bin/cp`, `/usr/bin/tee`, journalctl, apt (not chmod).
- **Spin guard** → see [[project_rover_autonav]] / `todos.md` item 3: `PreferForward` added (`cd3a046`) but it is NOT a pivot
  guard; the real guard is in `autonav_mode` (`5f167e4`). Keep/drop PreferForward = operator, pending.

## ✅ 12-20 22:4x — D500 LIDAR WORKS (operator reconnected; mounted on the TOP COVER)
- Measured: `/scan_lidar` **7.8 Hz, 502 pts/scan, 0-360° @0.72°, 94 % valid**, no driver errors; hand-run `ros2 launch ~/ros2_ws/launch/d500_lidar.launch.py` (ttyUSB0 = CP2102), stops cleanly. NOT a service yet; TF still unpublished.
- ✅✅ **D500 TF FINAL 12-20 (VERIFIED): x 0.331, y 0.0475, z 0.37 (est.), YAW −90° (`-1.5708`) — lidar 0° faces rover RIGHT, rover FRONT = lidar 90°.** Proof: `codex-work/scripts/lidar_vs_depth.py` (lidar→base_link via live TF vs camera depth image sliced 0.30-0.45 m) = **median |diff| 0.05 m over 18 sectors**. Gemini IMU tilt 1.7° (lidar sits on it ⇒ same) ⇒ floor impossible.
- ✅✅ **12-20 ~23:3x LIDAR WIRED INTO NAV2 (`ros2_ws` `64cb54c`):** `rover-lidar.service` INSTALLED + ENABLED on ROZ-NAV2 (driver → `/scan_lidar_raw` → `tools/scan_self_filter.py` → `/scan_lidar`, + static TF). Self-filter = footprint box x −0.385…+0.345, y ±0.225 (+3 cm), same polygon as Nav2; live: 596 on-rover returns/6 s raw → 0. `nav2_forward_flat.yaml` both costmaps `observation_sources: scan lidar` (lidar: mark 5 m, raytrace 6 m); verified "Subscribed to Topics: scan lidar", `/scan_lidar` 8.8 Hz, local costmap marking. Restarted `rover-nav2` DISARMED. ⛔ **The AutoNav collision REFLEX still reads ONLY `/scan` (camera)** — moving it = separate deliberate step. ⚠️ ROZ-NAV2 sudo = operator gives it per session; ⛔ never store it.
- ✅ **LOCATION OK (12-20, operator asked):** 100 % valid returns in all 8 × 45° sectors. **Self-hits = 3.35 % of returns, all BEHIND (rover bearing 160-180°; lidar 252/274/286°, 0.43-0.58 m, 3-4 cm wide) = the TWO MAST PILLARS + GPS ANTENNA (operator: PERMANENT).** ❌ I first called them 'furniture legs' — wrong. ⏭ before `/scan_lidar` feeds anything: FOOTPRINT SELF-FILTER (drop points inside 0.73 × 0.45 + margin, keep returns beyond, not an angle crop). `ros-jazzy-laser-filters` NOT installed and ROZ-NAV2 has NO internet (github/apt unresolvable) ⇒ own small node. Committed `ros2_ws` `0596027` (pushed via the companion: fetch ssh://roz@10.10.10.11/home/roz/ros2_ws, ff, push; then `git update-ref refs/remotes/origin/main` on ROZ-NAV2).
- ❌ **MY 12-20 ERRORS (don't repeat):** (1) read the book test as front=355° — the FRONT book went in during the 4 s BASELINE and was never flagged; detections 355/265/182 were RIGHT/BACK/LEFT. A side that "never registers" = check the baseline window first. (2) then invented a 15° nose-down tilt / "floor" — the Gemini IMU (operator: the lidar sits on it) gave 1.7°. ⇒ For lidar yaw: trust the camera-depth match, and take a baseline BEFORE the operator moves.
- ⚠️ `timeout -s INT ros2 launch d500…` once left `ldlidar_stl_ros2_node` ORPHANED ⇒ after a hand-run always `pgrep -af "[l]dlidar"` and kill. `systemd/rover-lidar.service` exists (uncommitted, not installed).
- (earlier, before reconnect:) DEVICE NOT ENUMERATING (bad cable)
- D500 fitted ABOVE the Gemini on ROZ-NAV2; powered + spinning, but **0 kernel USB events on replug ⇒ cable** (charge-only/dead).
  Operator replacing it. Not on the companion either. Adapter VID:PID still unknown (expect CP2102 `10c4:ea60` / CH340).
- **Depth vs lidar A/B (10 s, `/tmp/depthq.py` on ROZ-NAV2): NO INTERFERENCE.** on→off→on flicker 9.4→1.7→1.8 %
  (first 9.4 = scene motion — `/scan` changed too); valid 87-88 %, jitter 0.6 mm @0.75 m, 25-27 Hz, left ~50 px stereo dead band normal.
  ⛔ don't re-open "lidar blinds the depth cam" without a controlled (static-scene) A/B.
- **Driver:** `src/ldlidar_stl_ros2` (upstream `bf668a8`, vendored, .git stripped) — **patched** `log_module.h:40`
  `#include <pthread.h>` (upstream commented out; Jazzy won't build). Built on ROZ-NAV2 ✅. `product_name LDLiDAR_LD19`, 230400.
- `launch/d500_lidar.launch.py` → **`/scan_lidar`** (⛔ NOT `/scan` = depth reflex input), frame `lidar_link`,
  **`publish_tf:=false` until operator gives mount offset+facing** (args x/y/z/yaw). Dry run: dies cleanly "no /dev/ttyUSB0" = expected.
- `systemd/rover-lidar.service` WRITTEN, ⛔ NOT installed/enabled (needs sudo + operator OK).
- ⚠️ **UNCOMMITTED** in companion `~/ros2_ws` (driver + launch + unit; rsync'd to ROZ-NAV2). Commit+push after the lidar is proven.
- ⏭ next: new cable → `lsusb`/`ttyUSB*` → hand-run launch, `/scan_lidar` ~10 Hz sane ranges → udev symlink if not ttyUSB0
  → (OK) install+enable unit → get mount TF → commit+push.

### ⏭ RESUME HERE (next session)
1. Re-verify: `rover-nav2` active on ROZ-NAV2, 1 `/odom` publisher; `nav2-peer-power` active on the companion.
2. Real-poweroff test of the peer shutdown (operator present).
3. Disarmed funnel test of the no-pivot guard (switch to AutoNav disarmed, send pivot `/cmd_vel`, expect yaw 0) — awaiting operator go.
4. Autonav order (`todos.md` top): 1 dry-floor pivot → 2 yaw → 4 standoff/T4/T5. Lidar: operator will buy the **LDROBOT D500
   (STL-19P)** (indoor now, outdoor planned) → USB on ROZ-NAV2; need its mount offset (cm) + facing from the operator.

## 📸 STATE AT END OF DAY 11-28 22:30 (read live; operator resting, resume 11-29)
- ROZ-NAV2: rover-camera/-scan/-scan-3d **active+enabled** · `rover-nav2` **inactive, disabled** (NOT running now — start by hand on ROZ-NAV2, not the companion) · rover-odometry/autonav-mode inactive+disabled but ⚠️ NOT masked (Nav2's `Wants=` will start them) · `wifibroadcast@drone` still ENABLED · throttled 0x0.
- Companion: camera/scan/nav2/ekf-bridge inactive+disabled · rover-odometry, rover-autonav-mode, microxrce-agent **active**.
- No PX4/ESC/Nav2 YAML parameter changed in the 22:00+ session (power-rail checks only). Doc `roz_nav2_compute_node.md` = `f1dc0a5`, pushed to `origin/main`.
- ⏭ 11-29: (1) operator OK → mask odometry+autonav-mode and disable WFB on ROZ-NAV2 · (2) start `rover-nav2` on ROZ-NAV2 (flat yaml), verify TF/odom across the link · (3) companion 5 V wiring fix + re-run `~/tools/railtest.sh` (see `todos.md`) · ⛔ armed hold stays until (3) passes.

## (superseded) Open at shutdown 11-28 ~10:35, operator swapping BOTH PSUs
- 5 V rail on ROZ-NAV2 (PMIC ADC — one ruler): camera OFF 5.16 V flat; streaming @30 fps mean 5.03,
  **min 4.62**, `0x50000` set from the first image stream; @15 fps mean 5.07, min 4.67 (38/235 <4.9 V).
  ⇒ short dips, not a low rail. Operator: DC-DC is 5 A-capable ⇒ suspect cable/connector; set 5.2 V.
- @30 fps a service RESTART left images dead (IMU only) while reboot worked — NOT proven to be power.
- **Test state left:** camera override `depth_fps:=15` (backup `~/10-point-cloud-decimation.conf.bak.20261128`
  on ROZ-NAV2); camera/scan services **DISABLED** (started by hand for the test).
- ⏭ After PSU swap: rail camera-off → 15 fps → 30 fps (throttle flag clears at boot), then enable the
  camera stack, move `rover-nav2` there (stop it on the companion), measure TF/odom across the link with
  the FC up. Probe scripts: `~/hz_probe.py`, `~/graph_probe.py` on ROZ-NAV2.

Related: [[project_rover_autonav]] (09 parked plan + 4 constraints), [[reference_this_machine]], [[reference_services]].
