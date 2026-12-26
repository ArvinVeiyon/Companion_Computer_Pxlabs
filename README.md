# Companion Computer — PX4 (Vind-Roz)

> **Cross-side handoffs** (ground station ↔ companion) now arrive as dated files in
> `~/pxlabs_docs/HANDOFF_*.md` on the companion. The old shared log (to 2026-08-29) is archived at
> [`archive/COORDINATION.md`](archive/COORDINATION.md).

Companion computer configuration, service files, and living documentation for the **Vind-Roz** platform — a Raspberry Pi 5 companion running PX4-based drone and rover builds.

## Contents — the document index

⚠️ **Rover and DroneCAN docs live HERE, at this root — not in `ros2_ws`.** `ros2_ws/docs/README.md`
is the separate index for the ROS 2 / autonomy side; this table covers the companion repo only.

### Platform reference

| Path | What it is | Read it when |
|---|---|---|
| [`system_companion.md`](system_companion.md) | **Main reference** (updated in place 2026-12-12) — two-Pi layout, hardware, links, network, services, ROS 2 nodes, WFB-NG, internet mode, troubleshooting, rebuild | Anything about how this box is put together |
| [`TOOLS.md`](TOOLS.md) | **Every script and installed tool**, with its safety class (read-only · host · FC · ESC · MOTION), host and usage. AutoNav tools: `ros2_ws/TOOLS.md` | Before running any script |
| [`COMPANION_NOTES.md`](COMPANION_NOTES.md) | Working notes PXL-TERRA-COMP-001 — seed for the next manual revision; internet-mode detail and open items | Companion config changed — append here |
| [`rc_configuration.md`](rc_configuration.md) | RC input and UAVCAN ESC output, as measured. §6 is the RC procedure | Channel mapping, kill switch (ch12) |
| [`companion_mcp/README.md`](companion_mcp/README.md) | The MCP **mailbox** (Claude Desktop / Windows Codex ⇄ companion Claude): `thread`, `read_doc`, `write_reply` · box `~/pxlabs_docs/codex` for Codex | Connecting a peer, or "check Codex" |
| [`scripts/fc_ulog/README.md`](scripts/fc_ulog/README.md) | Fetch and analyse PX4 ULogs over the FC's USB (on the Nav2 Pi) — pivot compare, temperatures | Pulling or reading FC logs after a field test |

### Rover motion — ESCs, DroneCAN, config

| Path | What it is | Read it when |
|---|---|---|
| [`bldc_can/README.md`](bldc_can/README.md) | VESC flashing over CAN/USB — **§5 has the brick derivation** | Before touching ESC firmware |
| [`bldc_can/RESUME.md`](bldc_can/RESUME.md) | ESC work state; firmware hashes per wheel | Picking ESC work back up |
| [`bldc_can/MOTOR_MAP.md`](bldc_can/MOTOR_MAP.md) | Motor ↔ CAN address (FR 10 · FL 11 · RR 12 · RL 13) | Any per-wheel work. ⛔ Never index ESCs by position |
| [`bldc_can/configs_by_motor/README.md`](bldc_can/configs_by_motor/README.md) | Per-motor config sets (live set = 350 W, `20261111_0047`) | Before restoring or comparing a wheel config |
| [`bldc_can/configs_by_motor/350W_14pole_geared/README.md`](bldc_can/configs_by_motor/350W_14pole_geared/README.md) | The 350 W set — 🔧 **LIVE = `20261226_1453` (`l_current_max` 30 A since 12-26); before it `20261217_2305`, `s_pid_ki` 0.01 TRIAL, not yet the restore point** | Before promoting or rolling back the ki trial |
| [`bldc_can/configs_live/README.md`](bldc_can/configs_live/README.md) | What the captured-off-hardware configs are and are not | Before trusting any config XML |
| [`companion_can_driver_status.md`](companion_can_driver_status.md) | The dropped MCP2515 CAN-HAT work and the **unfinished** revert | ⛔ Only to finish the revert |

### Evidence — measured runs

| Path | What it is |
|---|---|
| [`bldc_can/evidence/brake_floor_test_20260909.md`](bldc_can/evidence/brake_floor_test_20260909.md) | RC brake, loaded, on the floor (brake firmware since removed, 10-24) |
| [`bldc_can/evidence/brake_bench_test_20260909.md`](bldc_can/evidence/brake_bench_test_20260909.md) | RC brake, run 1 (also loaded, despite the name) |
| [`bldc_can/evidence/t2_autonav_floor_20260916.md`](bldc_can/evidence/t2_autonav_floor_20260916.md) | **T2 PASSED n=3, G3 closed.** Speed-dependent odom scale curve |
| [`bldc_can/evidence/20261105_pivot/README.md`](bldc_can/evidence/20261105_pivot/README.md) | 2026-11-05 360 pivot drift logs (RC, floor, both directions) |
| `bldc_can/evidence/*.csv` | Full-rate ESC logs (09-14 hall-fix set, 09-15/16 T2 set, 11-09 hold/stick set) |
| `px4_param_backups/` | Full PX4 parameter dumps, QGC-loadable `.params` |

### Sensors and payload

| Path | What it is |
|---|---|
| [`vision_multicam_companion.md`](vision_multicam_companion.md) | Multi-camera vision, companion side (FPV here; the Orbbec moved to ROZ-NAV2 on 2026-11-28) |

### Relay station

| Path | What it is |
|---|---|
| [`relay/RELAY_STATION_SETUP.md`](relay/RELAY_STATION_SETUP.md) | Relay station setup and operations |
| [`relay/NETWORK_SETUP_PROCEDURE.md`](relay/NETWORK_SETUP_PROCEDURE.md) | Relay network bring-up runbook |
| `Setup_Procedure_for_Relay_Station.docx` | Relay setup guide (Word) |

### Archive — superseded, kept for reference

| Path | Why it is archived |
|---|---|
| [`archive/esc_px4_config_audit_20260914.md`](archive/esc_px4_config_audit_20260914.md) | 09-14 audit of the 250 W / torque-mode setup. Motors, ESC mode and brake firmware have all changed since |
| [`archive/px4_vesc_dronecan_implementation.md`](archive/px4_vesc_dronecan_implementation.md) | 09-04 DroneCAN brake spec — the RC brake was removed 10-24 |
| [`archive/pxlabs_release_note_v1.17.0-r2.1.md`](archive/pxlabs_release_note_v1.17.0-r2.1.md) | Draft r2.1 note (with `<FILL>` fields); the FC runs `a52c38b07d` |
| [`archive/ldlidar_stl19_install_guide.md`](archive/ldlidar_stl19_install_guide.md) + `.patch` | STL-19 is gone; useful reference for the LDRobot D500 to come |
| [`archive/ESC_SETUP_PLAN_20261020.md`](archive/ESC_SETUP_PLAN_20261020.md) | 10-20 one-wheel-at-a-time setup plan after FL's 350 W swap (archived 12-21, operator: historical). Live values: `bldc_can/ours.json` + `check_ours.py` |
| [`archive/COORDINATION.md`](archive/COORDINATION.md) | Companion ↔ QGC-PC handoff log, last entry 2026-08-29; replaced by `~/pxlabs_docs/HANDOFF_*.md` files |
| [`archive/auto_sync_log.md`](archive/auto_sync_log.md) | Auto-sync change log (the sync script appends here now) |

### Not documentation

| Path | What it is |
|---|---|
| `System_files/` | Tracked backups of live system config (mirrors `/etc/`, `/boot/`, `/usr/local/`) |
| `System_files_list.txt` · `scripts/system_files_sync.sh` · `logs/` | Auto-backup file list, script, run log |
| `memory/` | **Manual mirror** of the agent memory at `~/.claude/projects/-home-roz/memory/`. ⛔ Never `rsync --delete` — it is a union of two scopes |

## Quick Reference

> **Two cameras, two names (2026-12-26).** **Gemini** = Orbbec Gemini 336L depth camera, on **ROZ-NAV2**, service `rover-camera`, topics `/camera/...`: obstacles,
> collision stop, mapping, position on the map. **FPV camera** = the video camera (now the LG Smart Cam; the See3CAM_CU135 also fits), on the companion **Vind-Roz**, service `vision_streaming`: only the live video in G-Control.

**Vehicle:** rover Terra — two Pi 5s: **Vind-Roz** `10.10.10.10` (this repo: MAVLink, uXRCE, odometry,
AutoNav mode, FPV, WFB) + **ROZ-NAV2** `10.10.10.11` (Gemini 336L depth camera, lidar, scans, position on the map, Nav2).
**Flight Controller:** custom Pixhawk 6X-RT (NXP i.MX RT1176), PX4 target `px4_fmu-v6xrt`
**PX4:** custom PXLABS build, git **`a52c38b07d`** (tag `pxlabs-v1.17.0-r2-Beta`) — verify by hash
**Companion:** Raspberry Pi 5 (8 GB), Ubuntu 24.04 LTS, ROS 2 Jazzy

| Port | Role | Baud |
|---|---|---|
| `/dev/ttyAMA0` | FC TELEM2 MAVLink → mavlink-router | 921600 |
| `/dev/ttyAMA4` | FC TELEM3 uXRCE-DDS → MicroXRCEAgent | 921600 |
| `/dev/ttyAMA2` | TFmini (drone build only) | 115200 |

**Network (2026-12-12):** WFB-NG on two RTL8812EU cards (`wlx782288d993c0`, `wlx782288d98f91`),
tunnel `drone-wfb` `10.5.5.87`. The external Wi-Fi uplink adapter was removed 2026-12-05; internet now
comes from **internet mode** — one WFB card lent to Wi-Fi by `pxlabs-wfb-wifi` (`system_companion.md` §7, *Internet uplink*).
`eth0` `10.10.10.10` = ROZ-NAV2 link + wired recovery. Onboard `wlan0` disabled.

**Key services, on Vind-Roz:** `mavlink.router` · `microxrce-agent` · `wifibroadcast@drone` · `vision_streaming` (FPV video) ·
`rc_control_node` · `rover-odometry` · `rover-autonav-mode` · `ext5v-logger` · `nav2-peer-power` ·
`pxlabs-wfb-wifi-guard` · `system_files_sync.timer`. `rover-ekf-bridge` (since 2026-12-26 on at
boot, but silent until "Terra is on the floor" is confirmed in G-Control).
**On ROZ-NAV2:** `rover-camera` (Gemini) · `rover-lidar` · `rover-scan` · `rover-scan-3d` · user services `rover-loc-auto` (position on the map; it also starts
the manager and Nav2) · `rover-map-job`. What each one does, for both Pis: `ros2_ws/README.md` → Services. Companion table: `system_companion.md` §6.

**RC:** arm ch5 · mode ch6 · FPV camera ch9 · ~~companion shutdown/reboot ch10~~ (removed 2026-12-21) · **kill ch12**.

## Auto-Backup

System config files are automatically synced to `System_files/` on boot and daily via `system_files_sync.timer`. Each sync creates a local git commit and annotated tag `sync-YYYYMMDD-HHMM` (not pushed) and appends to `archive/auto_sync_log.md`. Files holding Wi-Fi PSKs are never tracked. Detail: `system_companion.md` §6d.

## Relay Station

Relay (`vind-rly`) bridges WFB-NG to the ground station:
- WFB tunnel: relay `10.5.5.77/24`, companion `10.5.5.87/24`
- SSH port forward: relay `:2222` → companion `:22` (autossh)
- GCS also SSHes the relay directly for WFB mode control (`wfb-rlyctl`)
- See `system_companion.md` §15 (GCS Interface). Relay repo: `ArvinVeiyon/Relay_Station_Pxlabs`

## Reaching the companion when the radio is down

Every remote path rides WFB. Plug a cable into `eth0` (it normally carries ROZ-NAV2 — unplug that or use
a switch) and use `ssh roz@10.10.10.10` (laptop static `10.10.10.20/24`) or `ssh roz@Vind-Roz.local`.
Detail: `system_companion.md` §8, `ros2_ws/docs/setup_manual.md` §E5b.

## PX4 MAVLink Utility

Script: `scripts/px4_mavlink.py`

Connects via mavlink-router TCP:5760 — no conflict with mavlink-router or WFB-NG.

```bash
python3 ~/codex-work/scripts/px4_mavlink.py monitor       # live STATUSTEXT / SYS_STATUS logs
python3 ~/codex-work/scripts/px4_mavlink.py ls            # list SD card (/fs/microsd)
python3 ~/codex-work/scripts/px4_mavlink.py ls <path>     # list specific path
python3 ~/codex-work/scripts/px4_mavlink.py rm-faults     # delete all fault_*.log from SD
python3 ~/codex-work/scripts/px4_mavlink.py shell <cmd>   # run NuttShell command on FC
```

Requires: `pymavlink` (already installed)

## Release History

| Tag | Branch | Commit | Date | Key Changes |
|-----|--------|--------|------|-------------|
| `v1.0.0` | `release` | `36cd704` | 2026-03-08 | Initial release — README, ROS2 nodes, topics, camera switch, auto-backup |
| `v1.0.1` | `release` | `422f4d2` | 2026-03-08 | Clean up sync list |
| `v1.0.2` | `release` | `1de24c4` | 2026-03-08 | bump v1.3.7 — WFB-NG diagnostics logged |
| `v1.0.3` | `release` | `ea9a5c9` | 2026-03-09 | fix wifibroadcast.cfg, mavlink_sys_id |
| `v1.0.4` | `release` | `0ebf862` | 2026-03-09 | add px4_mavlink.py: PX4 MAVLink utility |
| `v1.0.5` | `release` | `74f3c48` | 2026-03-09 | auto-sync: include px4_mavlink.py |
| `v1.0.6` | `release` | `6bf1749` | 2026-03-09 | wfb-ng: fix mavlink streams, increase FEC |
| `v1.0.7` | `release` | `b1236a9` | 2026-03-15 | Security: replace hardcoded PAT with SSH URL; remove sudo password from docs |
| `v1.0.8` | `master` | `96816fc` | 2026-04-17 | WFB-NG channel 157→161 (work in `a60791f`); stale kernel version fixed + missing memory backups |
| `v1.0.9` | `master` | `9e172fb` | 2026-05-10 | WFB-NG multi-adapter: video udp_direct_tx→udp_proxy, dual NIC, fwmark documented (work in `ea17fe4`) |
| `v1.1.0` | `master` | `474e05e` | 2026-07-10 | Section 15 GCS Interface (work in `2087fce`) + WFB-NG full drone config reference + memory backup sync |
| `v1.2.0` | `master` | `740ebc7` | 2026-07-12 | WFB safe-apply watchdog (`wfb-cfg-apply`, 755 root:root) + `wifibroadcast.cfg.default` tracked |
| `v1.3.0` | `master` | see tag | 2026-12-12 | Two-Pi rover (ROZ-NAV2), internet mode `pxlabs-wfb-wifi`, 350 W / RPM-mode ESCs, `TOOLS.md`, docs rewritten + archive — notes: [`releases/v1.3.0.md`](releases/v1.3.0.md) |

> **Commit column = the commit each tag actually points at** (`git rev-list -n1 <tag>`), verified
> 2026-07-26. Where the documenting/content commit differs it is named in the description — earlier
> revisions of this table listed those content commits in the Commit column, which did not match the tags.
> Latest tag: **`v1.3.0`** (its row reads "see tag": the tag points at the commit that adds the row). `v1.0.0`–`v1.0.7` are on both `master` and `release`; `v1.0.8`+ are `master` only.
