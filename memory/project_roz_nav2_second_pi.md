---
name: project_roz_nav2_second_pi
description: "ROZ-NAV2 (10.10.10.11) = camera + scans + Nav2 SERVICE (enabled 11-29); companion keeps MAVLink/uXRCE/odometry/WFB. 14 companion units masked, disk cleaned. Peer-shutdown hook PROPOSED. Resume section inside."
metadata:
  node_type: memory
  type: project
  originSessionId: b3ab384f-c06c-418b-8ff7-a7ffd73ccca0
  modified: 2026-11-29T07:57:42.777Z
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

### ⏭ RESUME HERE after the 11-29 restart
1. Re-verify after reboot: `rover-nav2` active on ROZ-NAV2, "Managed nodes are active", 1 `/odom` publisher, TF across the link.
2. **PROPOSED, awaiting operator yes — peer shutdown:** companion unit `nav2-peer-power` (oneshot, RemainAfterExit, `After=network-online`,
   `User=roz`) whose **ExecStop** ssh's `sudo -n systemctl poweroff` to 10.10.10.11 and waits ≤30 s for ping to stop (gives up fast if
   unreachable); ROZ-NAV2 sudoers drop-in = NOPASSWD for `systemctl poweroff`/`reboot` ONLY. Companion **reboot ⇒ leave ROZ-NAV2 up**
   (proposed). Covers CH10 (rc_control_node runs `sudo shutdown -h now` / `sudo reboot`), ssh and G-Control. Test = 1 real shutdown, operator present.
   Interim manual: `ssh roz@10.10.10.11 sudo systemctl poweroff`.
3. Then the autonav order of work (`todos.md` top): 1 dry-floor pivot → 2 yaw → 3 PreferForward → 4 standoff/T4/T5.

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
