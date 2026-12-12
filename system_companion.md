# Vind-Roz — PX4 Companion Computer (Rover "Terra" / Drone)

This document is the living reference for the **Vind-Roz** companion computer.
Hostname: `Vind-Roz` | Platform: PX4 — used across aerial drone and ground rover builds.

> **Revised 2026-12-12** against the live box (units, interfaces, USB, routes read that day). Sections
> that no longer applied were removed; history moved to [`archive/`](archive/). The working notes for the
> next revision are in [`COMPANION_NOTES.md`](COMPANION_NOTES.md) (PXL-TERRA-COMP-001).
> 🔴 **Read the box, not this file, before acting on a NIC name, a unit state or a PX4 parameter.**

## 1) System Overview
**Vehicle:** ground rover **Terra** (4WD differential / skid-steer, 6S, four VESC ESCs on DroneCAN).
The same companion also serves the aerial drone build (vehicle-specific PX4 airframe; see §6 for the
one service the drone needs back).

**Two computers on the rover since 2026-11-28/29:**

| Host | Address (eth0, direct cable) | Runs |
|---|---|---|
| **Vind-Roz** (this box) | `10.10.10.10/24` | MAVLink router, uXRCE-DDS agent, wheel odometry, AutoNav external mode + collision reflex, FPV video, WFB-NG, chrony server |
| **ROZ-NAV2** (2nd Pi 5) | `10.10.10.11/24` | Orbbec camera, `/scan` + `/scan_3d`, **Nav2 (`rover-nav2` enabled there)** |

The two share DDS domain 0 over eth0 (`/odom` age at ROZ-NAV2: median 1.2 ms). ROZ-NAV2 has no
internet; it takes time from this box (`/etc/chrony/conf.d/nav2-eth0.conf`). It is powered off with
this box by `nav2-peer-power.service` (poweroff/halt only, not reboot). Full record:
`ros2_ws/docs/roz_nav2_compute_node.md`.

## 2) Hardware
**Flight Controller (FC):**
- Custom in-house board based on the Pixhawk 6X-RT reference design — NXP i.MX RT1176
  (dual-core Cortex-M7 + M4), PX4 target `px4_fmu-v6xrt`. Not the off-the-shelf Holybro unit.

**Companion Computer:**
- Raspberry Pi 5 Model B Rev 1.0 — BCM2712, Cortex-A76 ×4, 8 GB
- Storage: ~64 GB SD (`/dev/mmcblk0p2` 58 G, 61 % used as of 2026-12-12)
- RTC battery fitted 2026-11-15 — boot clock is right from that date on (older journals are not)
- OS: Ubuntu 24.04.1 LTS, kernel `6.8.0-1048-raspi`

**USB devices on the companion (`lsusb`, 2026-12-12):**

| Device | ID | Role |
|---|---|---|
| 2 × RTL8812EU | `0bda:a81a` (`rtl88x2eu`) | WFB-NG cards `wlx782288d993c0`, `wlx782288d98f91` (one can be the internet uplink, §7b) |
| LG Smart Cam | `30c9:009d` | FPV camera |
| 4 × VESC (ChibiOS VCP) | `0483:5740` → `ttyACM0-3` | ESC USB ports — configuration and diagnostics only (`bldc_can/`). ⛔ Never key a wheel by `ttyACM` number; key it by CAN address |
| USB 2.0 hub | `214b:7260` | |

Onboard Wi-Fi is **disabled on purpose** (`dtoverlay=disable-wifi-pi5`; the plain `disable-wifi`
overlay is silently ignored on a Pi 5) — no `wlan*` exists. The external uplink adapter
`wlx8c86dd5beed9` was **removed 2026-12-05**.

**Drive train:** 4 × VESC on DroneCAN to the FC, CAN address **10 = FR · 11 = FL · 12 = RR · 13 = RL**
(verified 2026-10-24). 350 W 14-pole geared hub motors, all four in **RPM mode**. The RC brake firmware
was removed 2026-10-24 (all four on the r1 brake-free build). Live configs and tools: `bldc_can/`.
The MCP2515 CAN-HAT on the companion was **dropped** — see `companion_can_driver_status.md` for the
unfinished revert.

**Sensors:**
- FPV: LG Smart Cam, id `usbcam-30c9009d-01.00.00-i00` — resolution/fps/bitrate are operator-set from
  QGC and change without notice; read `/etc/vision_streaming.conf` for the live mode.
- Autonomy camera: **Orbbec Gemini 336L — now on ROZ-NAV2**, not on this box (moved 2026-11-28).
- Cameras are keyed by **`usbcam-<vidpid>-<serial>-i<iface>`** sysfs ids, never `/dev/videoN` or
  `/dev/v4l/by-id` (neither is boot-stable). Detail: `vision_multicam_companion.md`.
- 2D LiDAR: **none fitted.** The STL-19 is gone (given away 2026-11-10). An LDROBOT **D500 (STL-19P)**
  is to be bought and will go on **ROZ-NAV2 USB** (outdoor item O1). Old STL-19 notes:
  `archive/ldlidar_stl19_install_guide.md`.
- TFmini rangefinder: aerial build only — not fitted on the rover, `tfmini.service` disabled.

**Power:** 6S LiPo on the rover (4S/6S on the drone builds). The companion 5 V rail was accepted by the
operator on 2026-11-29 (ROZ-NAV2 shares it; the WFB cards' power comes from a separate supply, USB is
data only). Rail, throttle flags and NIC TX drops are logged every 2 s by `ext5v-logger`
→ `/var/log/ext5v/ext5v.csv` (a fresh row also proves the box is alive).

## 3) Firmware / Software Versions
**PX4:** custom PXLABS build, git **`a52c38b07d`** (tag `pxlabs-v1.17.0-r2-Beta`, fork
`ArvinVeiyon/PXLABS_PX4-Autopilot`). 🔴 It carries the FC hardfault fixes — any reflash from upstream or
another tree brings the hardfaults back; **verify by git hash** (`ver all`), not by version string.
`~/PX4-Autopilot` (@ `c5b8445ffc`) is an upstream clone for tools only, not the firmware source.
The unpublished r2.1 release note is in `archive/`.

**Companion software:**
- ROS 2 Jazzy · Python 3.12.3 · Nav2 1.3.12 · slam_toolbox 2.8.5 (apt)
- mavlink-router: custom build at `/usr/local/bin/usr/bin/mavlink-routerd` (odd prefix, works as-is)
- Micro-XRCE-DDS Agent: `/usr/local/bin/MicroXRCEAgent` (v3.0.0-2-gb9d84ac, source in `~/Micro-XRCE-DDS-Agent`)
- WFB-NG: source build (`~/apps/`), unit `wifibroadcast@drone`
- AIDE 0.18.6 installed, daily timer **disabled** (2026-07-26 — it re-hashed the disk ~3.5 h/day and
  discarded the result, `COPYNEWDB=no`). Run by hand: `sudo nice -19 ionice -c3 aide --check`.

**ROS 2 workspace** `~/ros2_ws/src/` (repo `ArvinVeiyon/ros2_ws`, branch `main`):
`autonav_mode`, `rover_odometry`, `rover_ekf_bridge`, `rover_nav2`, `rc_control`, `vision_streaming`,
`OrbbecSDK_ROS2` (untracked), `px4_msgs`, `px4-ros2-interface-lib`, `px4_ros_com`, plus built-but-unused
`arm_drone`, `collision_manual_mode`, `obstacle_distance`, `optical_flow`, `rov_collision_stop`,
`rov_ext`, `rov_manual`, `tfmini_sensor`. Autonomy docs index: `ros2_ws/docs/README.md`.

## 4) FC ↔ Companion Links
Two serial links:

  <img width="1374" height="1378" alt="image" src="https://github.com/user-attachments/assets/68a07aec-7102-4c8d-a0a8-d24fa5e90b43" />

  <img width="1500" height="1500" alt="sec" src="https://github.com/user-attachments/assets/1a59625f-f050-4db5-88c7-4eb773e40612" />
  <img width="1500" height="1500" alt="RECENT" src="https://github.com/user-attachments/assets/57de142a-e412-4ab2-ba98-4ae954682a10" />

| FC Port | Pi UART | Device | Pi pins (TX / RX) | Baud | PX4 side | Role |
|---|---|---|---|---|---|---|
| TELEM1 | — | — | — | 57600 | MAVLink 0 (`MAV_0_CONFIG`=101, Normal) | Holybro radio → GCS |
| TELEM2 | UART0 | `/dev/ttyAMA0` | 8 GPIO14 / 10 GPIO15 | 921600 | MAVLink 1 (`MAV_1_CONFIG`=102, Onboard) | mavlink-router |
| TELEM3 | UART4 | `/dev/ttyAMA4` | 32 GPIO12 / 33 GPIO13 | 921600 | `UXRCE_DDS_CFG`=103 | MicroXRCEAgent → ROS 2 |

- TX always crosses to RX: FC pin 2 (TX) → Pi RX, Pi TX → FC pin 3 (RX), pin 6 GND. CTS/RTS unused,
  flow control off. JST-GH 6-pin: 1 5V · 2 TX · 3 RX · 4 CTS · 5 RTS · 6 GND.
- 🔑 **uXRCE was dead 11-15 → 11-28 because of a pin misconnection at the Pi header**, not a dead pad.
  0 RX bytes on `ttyAMA4` with the agent stopped ⇒ check the wiring first (the FC client pings nonstop).
- Other PX4 serial params (read 2026-05-09): `SER_TEL1_BAUD` 57600, `SER_TEL2_BAUD`/`SER_TEL3_BAUD`
  921600, `MAV_0_RATE` 5760, `MAV_1_RATE` 92160, `MAV_1_FORWARD` 0, `MAV_2_CONFIG` 0.
  Read live with `python3 ~/ros2_ws/tools/set_param.py NAME` — never trust a snapshot.

**RPi 5 UART map** (enabled in `/boot/firmware/config.txt`):

| ttyAMA | UART | GPIO TX/RX | Pins TX/RX | Use | Baud |
|---|---|---|---|---|---|
| ttyAMA0 | UART0 | 14 / 15 | 8 / 10 | FC MAVLink → mavlink-router | 921600 |
| ttyAMA2 | UART2 | 4 / 5 | 7 / 29 | TFmini (drone build) | 115200 |
| ttyAMA4 | UART4 | 12 / 13 | 32 / 33 | FC uXRCE-DDS → agent | 921600 |
| ttyAMA3 | UART3 | 8 / 9 | 24 / 21 | free (was STL-19; pins clash with the dropped CAN-HAT overlay) | — |
| ttyAMA1 | UART1 | 0 / 1 | 27 / 28 | free (needs `dtoverlay=uart1-pi5`) | — |
| ttyAMA10 | debug | — | 3-pin JST | SoC console, not for peripherals | 115200 |

**MAVLink router** (`/etc/mavlink-router/main.conf`, read 2026-12-12): UART `/dev/ttyAMA0` @ 921600
(section label `serial-AMA0`) · TCP server **5760** (GCS tools, NuttShell, `set_param.py`) · UDP
`127.0.0.1:14550` → WFB-NG mavlink stream — the only UDP endpoint.

## 5) Network
| Interface | Role | Address |
|---|---|---|
| `eth0` | Direct cable to ROZ-NAV2, and wired recovery | `10.10.10.10/24` (+ link-local; DHCP route metric 300) |
| `drone-wfb` | WFB-NG IP tunnel | `10.5.5.87/24` (relay `vind-rly` = `10.5.5.77`) |
| `wlx782288d993c0` | RTL8812EU, WFB card | — |
| `wlx782288d98f91` | RTL8812EU, WFB card — **or** Wi-Fi client in internet mode | DHCP, route metric 50 when in internet mode |

- **Remote access rides WFB:** GCS → relay `:2222` → this box `:22` (autossh on the relay). There is no
  separate Wi-Fi fallback since the uplink adapter was removed; internet is available only through
  internet mode (§7b).
- **eth0** (`/etc/netplan/60-eth0-recovery.yaml`, `optional`, `RequiredForOnline=no` drop-in): the
  ROZ-NAV2 link, and a laptop can use it for recovery — laptop `10.10.10.20/24` → `ssh roz@10.10.10.10`,
  or `ssh roz@Vind-Roz.local` with the laptop on "automatic". The address exists only with carrier.
- `/etc/netplan/50-cloud-init.yaml` is a plain static file since the 2026-10-29 OS trim (cloud-init
  disabled). It still holds a stanza for the removed uplink adapter — harmless.
- ROS 2 DDS multicast is blocked on `drone-wfb` (`block-traffic.service`).
- Time: `chrony` on this box serves ROZ-NAV2 (`conf.d/nav2-eth0.conf`) and the relay (`conf.d/wfb-server.conf`).

## 6) Services
Live state read 2026-12-12. 🔴 **`active` proves nothing about data flow — measure topic rates.**

**Core**

| Unit | State | Role |
|---|---|---|
| `mavlink.router.service` | enabled, active | MAVLink FC ↔ WFB / TCP 5760 |
| `microxrce-agent.service` | enabled, active | uXRCE-DDS FC ↔ ROS 2 (`ttyAMA4`) |
| `wifibroadcast@drone.service` | enabled, active | WFB-NG drone profile (§7) |
| `pxlabs-wfb-wifi-guard.service` | enabled | Boot guard for internet mode (§7b) |
| `block-traffic.service` | enabled, active | Block DDS multicast on `drone-wfb` |
| `rc_control_node.service` | enabled, active | RC CH9 camera switch, CH10 shutdown/reboot |
| `vision_streaming.service` | enabled, active | FFmpeg FPV → RTP → WFB |
| `ext5v-logger.service` | enabled, active | 5 V rail / throttling / NIC-drop log every 2 s |
| `nav2-peer-power.service` | enabled, active | Powers off ROZ-NAV2 when this box powers off (not on reboot) |
| `system_files_sync.timer` | enabled | Config backup to this repo, boot + daily (§10) |
| `chrony`, `avahi-daemon` | enabled, active | Time server for ROZ-NAV2 + relay; mDNS |
| `wpa_supplicant-nl80211@<card>` | only in internet mode | Generated by `pxlabs-wfb-wifi` |

**Rover autonomy — on this box**

| Unit | State | Role |
|---|---|---|
| `rover-odometry.service` | enabled, active | VESC ERPM from `/fmu/out/esc_status` → `/odom` + TF (~100 Hz) |
| `rover-autonav-mode.service` | enabled, active | `autonav_mode` PX4 external mode **+ the collision reflex + no-pivot guard** |
| `rover-ekf-bridge.service` | **disabled on purpose** | `/odom` → EKF2 EV velocity. Start by hand for an AutoNav run, **rover on the floor only**, stop it after (wheels-up = self-sustaining limit cycle). AutoNav will not arm without it |
| `rover-camera` / `rover-scan` / `rover-scan-3d` / `rover-nav2` | **disabled here** | Moved to ROZ-NAV2 2026-11-28/29. ⛔ Don't start them here and ⛔ never hand-launch Nav2 beside the service on ROZ-NAV2 |

**Disabled on purpose**

| Unit | Why |
|---|---|
| `tfmini.service` | Rover has no TFmini. ⚠️ **`sudo systemctl enable --now tfmini` when switching to the drone airframe.** With no sensor it burned ~38 % CPU and logged ~214 lines/s |
| `ros2_px4_translation_node.service`, `ros2_external_node_reg.service` | Not used |
| `ldlidar.service` | STL-19 gone |
| `ollama.service` | Offline Phi-3 — disabled, model kept |
| `dailyaidecheck.timer` | See §3 |

**OS trim (2026-10-29)** — stock Ubuntu-server daemons with no job here were disabled (tidying,
~120 MB RAM, not a CPU fix). Kept on purpose: `avahi-daemon`, `ollama` (disabled, model kept).

| Group | Units | Action |
|---|---|---|
| VM guest | `open-vm-tools`, `vgauth` | disabled |
| Server storage | `multipathd`(+socket), `open-iscsi`, `iscsid.socket`, `lvm2-monitor`, `lvm2-lvmpolld.socket`, `dm-event.socket`, `udisks2` | disabled |
| Cloud | `cloud-init-*`, `cloud-init-hotplugd.socket`, `pollinate`, `ubuntu-advantage`, `ua-reboot-cmds`, `ua-timer.timer` | disabled + `/etc/cloud/cloud-init.disabled` |
| Updates / noise | `fwupd` (masked), `fwupd-refresh.timer`, `snapd` + `snapd.socket` (masked), `motd-news.timer`, `update-notifier-*.timer`, `apport*`, `lxd-installer.socket` | disabled |
| Other | `postfix`, `lttng-sessiond` | disabled |

Undo: `sudo systemctl unmask <u>; sudo systemctl enable --now <u>`; cloud-init: `sudo rm /etc/cloud/cloud-init.disabled`.
If something stops working after a reboot, check this list first.

**Journal:** capped at 200 MB (`/etc/systemd/journald.conf.d/size.conf`). Since 2026-12-10
`20-pxlabs-boot-debug.conf` flushes to SD every 10 s and rate-limits to 1000 msgs/30 s per service, so a
boot that is power-cut early still leaves its log (cold-boot "no WFB on first switch-on" is unresolved).
`~/.ros/log`, `ros2_ws/log`, `/var/crash` are safe to clear any time.

### 6b) ROS 2 nodes

**The AutoNav chain — host, language, unit**

| # | Node | Package | Lang | Host · unit |
|---|---|---|---|---|
| 1 | Micro XRCE-DDS agent | — | C++ | Vind-Roz · `microxrce-agent` |
| 2 | Orbbec Gemini 336L wrapper | `orbbec_camera` | C++ | ROZ-NAV2 · `rover-camera` |
| 3 | `base_link→camera_link` static TF | `tf2_ros` | C++ | ROZ-NAV2 · inside `rover-scan` |
| 4 | `depthimage_to_laserscan` → `/scan` | stock | C++ | ROZ-NAV2 · `rover-scan` |
| 5 | `pointcloud_to_laserscan` → `/scan_3d` | stock | C++ | ROZ-NAV2 · `rover-scan-3d` |
| 6 | `wheel_odometry_node` → `/odom` + TF | `rover_odometry` | **Python** | Vind-Roz · `rover-odometry` |
| 7 | `autonav_mode` — external mode + collision reflex + no-pivot guard | `autonav_mode` | C++ | Vind-Roz · `rover-autonav-mode` |
| 8 | `rover_ekf_bridge` — `/odom` → EKF2 EV velocity | `rover_ekf_bridge` | C++ | Vind-Roz · `rover-ekf-bridge` ⛔ manual, floor only |
| 9-14 | Nav2: `controller_server` (DWB) · `planner_server` · `behavior_server` · `bt_navigator` · `velocity_smoother` · `lifecycle_manager` | stock | C++ | ROZ-NAV2 · `rover-nav2` (params `nav2_forward_flat.yaml`) |
| 15 | `rc_control_node` | `rc_control` | **Python** | Vind-Roz · `rc_control_node` |

- **The collision reflex lives inside `autonav_mode`**, the single funnel to the motors, so nothing
  publishing `/cmd_vel` can bypass it. `/cmd_vel` watchdog 0.5 s ⇒ ROZ-NAV2 or cable loss stops the rover.
  `rov_collision_stop` is superseded and not run.
- ⛔ Armed runs use `nav2_forward_flat.yaml` only — `nav2_forward.yaml` (voxel layer) commanded a
  max-rate spin. DWB reads critic `scale` / `sim_time` at initialise: edit YAML + restart the unit.
  Restarting `rover-nav2` is also the "clear both costmaps" step.
- Arming AutoNav, the `eph` gate, registration rules: `ros2_ws/docs/setup_manual.md` §C10 / §D6.
- Recovery when perception reads `active` but 0 Hz (on ROZ-NAV2): restart camera → scan → scan-3d, in that order.

**`rc_control_node`** — `ros2_ws/src/rc_control/`, config `config/rc_mapping.yaml`, subscribes `/fmu/out/input_rc`.
- CH9 (±50 PWM): camera switch via `vision_config_manager`. ⚠️ The mapping still uses pre-multicam
  `/dev/videoN` paths, which the v2 guard rejects (loud error, no silent switch) — migration to aliases pending (todos #8).
- CH10 (±100 PWM, hold 2 s): **1514 = shutdown · 2014 = reboot** · 1011 = safe. 🔑 Check CH10 before debugging an unexpected companion restart.
- Other RC: arm = ch5, flight mode = ch6, **kill switch = ch12** (`RC_MAP_KILL_SW`; nothing is on ch8). Detail: `rc_configuration.md`.

**`vision_streaming_node`** — `ros2_ws/src/vision_streaming/`, config `/etc/vision_streaming.conf` (INI:
`[general]` rtp_ip/port, `[primary]`, optional `[secondary]` PiP). Written by `vision_config_manager`
v2.1 (`/usr/local/bin`), which both the RC switch and the GCS panel call. The node resolves `camera_id`
on every (re)start, reaps a dead ffmpeg and restarts it with 2 s → 30 s backoff.
```
FPV cam (usbcam id → /dev/videoN) ─► FFmpeg libx264 ultrafast ─► RTP 127.0.0.1:5602 ─► WFB-NG video stream ─► GS
```
⛔ Do not modify the ffmpeg command line (operator veto). Streaming check: ffmpeg at ~110 % CPU and
`wfb-server` bound on UDP 5602 (`sudo ss -unap | grep 5602`).

**Built, not running:** `tfmini_node` (drone; `/fmu/in/distance_sensor`), `optical_flow_node`
(camera path stale), `obstacle_distance_publisher` (VL53L1X, I2C 0x29), `collision_manual_mode`,
`rov_manual`, `rov_ext`, `rov_collision_stop`, `arm_drone`. Library/examples: `px4_ros_com`,
`px4-ros2-interface-lib`, `px4_msgs`.

### 6c) DDS topics
The bridged `/fmu/` set is defined by the FC's `dds_topics.yaml` and appears **lazily** — after an FC
reboot only ~12 topics may exist. Check `ros2 topic list` before planning a measurement. Traps:
- Status is **`/fmu/out/vehicle_status_v1`** — the old name reads as "not published" while the FC is fine.
- `vehicle_angular_velocity` is **not** bridged (queued: add it, needs an FC flash).
- The `ros2` CLI is itself unreliable here (`hz`/`echo` can return nothing on a live topic) — measure with
  a direct rclpy subscriber or MAVLink.
Full topic notes: `ros2_ws/docs/px4_companion_interface.md`.

## 7) WFB-NG
Config `/etc/wifibroadcast.cfg`, profile **drone** only (the `[gs]` section is reference). Cards in
`WFB_NICS` of `/etc/default/wifibroadcast`. This wfb-ng build hands **both** cards to every
`wfb_tx`/`wfb_rx` and picks the TX card per packet (`tx_sel_rssi_delta = 3`) — there is no fixed TX card.

| Parameter | Value | Notes |
|---|---|---|
| `wifi_channel` | 161 (5805 MHz) | must match the relay |
| `wifi_region` | `BO` | set at every WFB start; disables 5 GHz ch36–48 |
| `wifi_txpower` | 3000 | 30 dBm × 100 (rtl8812eu unit) |
| `bandwidth` / `mcs_index` / `stbc` / `ldpc` / `short_gi` | 20 / 1 / 1 / 1 / False | |

**Streams (drone profile):**

| Stream | Stream IDs | Service | fwmark | Peer | FEC k/n |
|---|---|---|---|---|---|
| video | TX 0x00 | `udp_proxy` | 20 | `listen://127.0.0.1:5602` ← vision_streaming | 8/12 |
| mavlink | RX 0x90 / TX 0x10 | `mavlink` | 10 | `listen://0.0.0.0:14550` ← mavlink-router | 1/3 |
| tunnel | RX 0xa0 / TX 0x20 | `tunnel` | 30 | `drone-wfb` @ `10.5.5.87/24` | 2/4 |

- Video must be `udp_proxy` for multi-card TX (`udp_direct_tx` uses one card).
- Stream IDs pair with the relay's complementary IDs (drone TX 0x10 ↔ GS RX 0x10), not identical ones.
- `[drone_tunnel] default_route = False` — **critical**, never True.
- Keys: `/etc/drone.key`, `/etc/gs.key` (tracked in `System_files/etc/`); identical on companion and relay.
- Stats/API ports: drone 8002/8102, GS 8003/8103.
- Video breaks with WFB's queue empty ⇒ suspect the source (camera/encoder/CPU), not the radio.

<details><summary>Full drone-side reference config (restore baseline)</summary>

```ini
wifi_channel = 161
wifi_region = 'BO'
wifi_txpower = 3000
temp_measurement_interval = 2
temp_overheat_warning = 60

[drone]
streams = [
  {'name': 'video',   'stream_rx': None,  'stream_tx': 0x00, 'service_type': 'udp_proxy', 'profiles': ['base','drone_base','video','drone_video']},
  {'name': 'mavlink', 'stream_rx': 0x90,  'stream_tx': 0x10, 'service_type': 'mavlink',   'profiles': ['base','drone_base','mavlink','drone_mavlink']},
  {'name': 'tunnel',  'stream_rx': 0xa0,  'stream_tx': 0x20, 'service_type': 'tunnel',    'profiles': ['base','drone_base','tunnel','drone_tunnel']}
]
stats_port = 8002
api_port   = 8102

[drone_video]
fwmark = 20
peer = 'listen://127.0.0.1:5602'

[drone_mavlink]
fwmark = 10
peer = 'listen://0.0.0.0:14550'

[drone_tunnel]
fwmark = 30
ifname = 'drone-wfb'
ifaddr = '10.5.5.87/24'
default_route = False

[base]
bandwidth = 20
short_gi  = False
stbc      = 1
ldpc      = 1
mcs_index = 1

[drone_base]
keypair = 'drone.key'
```
The factory baseline for QGC's *Restore Default* is `/etc/wifibroadcast.cfg.default` (tracked).
</details>

**Verify:** `wfb-cli drone` · `systemctl status wifibroadcast@drone` · `ip addr show drone-wfb` ·
`cat /etc/default/wifibroadcast`.

### 7a) Safe config apply — `wfb-cfg-apply`
Every WFB config change from the ground (QGC → *Settings → WFB Config*) goes through
`/usr/local/sbin/wfb-cfg-apply` (**755 root:root**, byte-identical on companion and relay) — never by
editing `/etc/wifibroadcast.cfg` directly.

- Invocation (by `pxlabs_cli` over SSH): `sudo wfb-cfg-apply <new-cfg-path> [timeout-s]` (callers stage to `/tmp/wfb-new.cfg`).
- Flow: sanity-check → back up to `.bak` → install → restart the *running* WFB template unit → background
  watchdog waits for `/run/wfb-cfg-confirm` (the ground `touch`es it once it can reach the box again).
  **No confirm in time ⇒ restore `.bak` and restart** — a bad RF setting cannot permanently kill the link.
- Ground timeouts: single side 60 s; `set-both` relay N (60 / 120 for channel/bandwidth), companion 2·N+60.
  Channel/bandwidth are TIER2 (both ends, `--danger-ack`); MCS/TX power/STBC/LDPC/FEC are TIER1.
- Log `/var/log/wfb-cfg-apply.log`. Reference copy + design: `PXLABS_qgroundcontrol` `tools/reference/wfb-cfg-apply`,
  `WFB_CONFIG_EDITOR.md` — if they disagree, the device wins.

### 7b) Internet uplink on one WFB card — `pxlabs-wfb-wifi` *(2026-12-10/12)*
With the external uplink adapter gone, internet comes from lending **one** RTL8812EU card to Wi-Fi while
the other keeps WFB. Never 0 WFB cards.

| Mode | Cards |
|---|---|
| `full-wfb` (default) | both on WFB |
| `internet` | one card = Wi-Fi client (DHCP, route metric 50); the other = WFB alone |

| File | Purpose | In this repo? |
|---|---|---|
| `/usr/local/sbin/pxlabs-wfb-wifi` | `status · mode · net · config · rollback · log` | yes |
| `/etc/systemd/system/pxlabs-wfb-wifi-guard.service` | Boot guard: back to full-wfb if a switch was not confirmed; re-applies region in internet mode | yes |
| `/etc/pxlabs/wfb-wifi.conf` | `WFB_UNIT`, `WFB_ALL_NICS`, `CONFIRM_TIMEOUT`, `WIFI_REGION_INTERNET`, `FREQS_ALLOWED` | yes |
| `/etc/sudoers.d/pxlabs-wfb-wifi` | `roz` may run the script without a password | yes |
| `/etc/pxlabs/wfb-wifi-networks`, `/etc/wpa_supplicant/wpa_supplicant-nl80211-<card>.conf` | saved networks / generated config — **contain PSKs** | ⛔ never (in `.gitignore`) |
| `/etc/systemd/network/70-pxlabs-wifi-uplink.network` | generated per switch | no (runtime) |

- **Transaction:** WFB healthy within 30 s, Wi-Fi connected within 120 s, operator confirms within 60 s —
  otherwise automatic rollback to full-wfb.
- **Region:** WFB sets `BO` at every start (no ch36–48). In internet mode, after WFB is healthy, the script
  sets **`IN`** (keeps 5725–5875 MHz at 30 dBm, opens ch36–48). Rollback / full-wfb restarts WFB ⇒ `BO` again.
- **Channels:** client must be ≥ 60 MHz from the live WFB channel; **ch149–165 are always refused**
  (rtl88x2eu ignores `disable_ht40`/`disable_vht` and links at VHT80, which would cover ch161).
  2.4 GHz is allowed in config but the 8812EU cards are deaf on 2.4 GHz in hardware.
- **`/etc/default/wifibroadcast` is rewritten by the tool** — in internet mode it lists one card. The repo
  copy deliberately keeps the full-WFB value `"wlx782288d993c0 wlx782288d98f91"`.
- Control from the GS: `pxlabs-companion-wifi status | mode internet --card IFACE | mode full-wfb | net … | config … [--json] | rollback`
  (WSL repo `WSL_Ground_Station_Pxlabs/tools/companion_wifi/`) or the Windows app *PXLABS_Companion_WiFi* 1.4.
- State 2026-12-12: **internet mode**, `wlx782288d98f91` on Nilan_5GHz ch36 (`192.168.1.151`), WFB on `wlx782288d993c0`.
- Open: router channel is Automatic (pin to ch36–48); G-Control integration; no runtime failover if the
  remaining WFB card drops. Full notes: `COMPANION_NOTES.md` §3–5.

## 8) Troubleshooting
| Symptom | First check |
|---|---|
| Box silent — alive? | `tail -2 /var/log/ext5v/ext5v.csv` — a row from the last 2 s ⇒ alive. Before ever cutting power |
| Unexpected companion reboot/shutdown | RC **CH10** first. A journal that just stops (no systemd shutdown sequence) exonerates it |
| No MAVLink | `ttyAMA0` wiring + PX4 MAVLink instance. If DDS still flows the FC is alive — reboot it over DDS |
| No DDS / no `/fmu/out/*` | 0 RX bytes on `ttyAMA4` with the agent stopped ⇒ wiring (pins 32/33) |
| WFB down | `wifibroadcast@drone`; then the GCS end |
| No video | CPU starvation first (`ps -eo pid,pcpu --sort=-pcpu`), then ffmpeg / port 5602 |
| No `/scan` / cloud | On ROZ-NAV2: camera → scan → scan-3d, in that order |
| ESCs "offline" | Ask whether they are powered — a powered-off ESC looks exactly like a dead bus. `bldc_can/diag/read_values.py` (`v_in`) settles it |

**MAVLink diagnosis when the link is silent:**
```bash
cat /proc/$(pgrep mavlink-routerd)/io   # rchar climbing = FC → Pi works
# rchar climbs but wchar flat with a TCP client connected ⇒ Pi TX → FC RX wire open
```

**PX4 NuttShell:** `python3 ~/PX4-Autopilot/Tools/mavlink_shell.py tcp:127.0.0.1:5760`
(`dmesg`, `commander status`, `free`, `top`, `listener <topic>`, `ver all`).
🔴 **One `mavlink_shell.py` session per FC boot, close QGC's MAVLink Console first, and never retry an
empty result** — on 2026-08-16 retries killed the GCS MAVLink link (recovery = reboot over DDS).
For parameters use `~/ros2_ws/tools/set_param.py` instead; it does not wedge the link.

**Reaching the box with WFB down:** Ethernet cable into `eth0` (unplug ROZ-NAV2's cable, or use a
switch) → `ssh roz@10.10.10.10` (laptop `10.10.10.20/24`) or `ssh roz@Vind-Roz.local`.
Check with `networkctl status eth0` → `routable`. Detail: `ros2_ws/docs/setup_manual.md` §E5b.

## 9) Rebuild & Setup Guide
To reconstruct the companion after OS loss. Base image: Ubuntu Server 24.04 LTS 64-bit for Pi 5
(Raspberry Pi Imager), hostname `Vind-Roz`.

1. **Restore config files**
   ```bash
   git clone git@github.com:ArvinVeiyon/Companion_Computer_Pxlabs.git ~/codex-work
   sudo rsync -rlptD ~/codex-work/System_files/ /     # recreates wfb-cfg-apply / pxlabs-wfb-wifi as 755 root:root
   sudo systemctl daemon-reload
   ```
   Then re-add Wi-Fi networks with `pxlabs-wfb-wifi net add` (PSKs are not in the repo) and fix
   `/etc/default/wifibroadcast` if the snapshot was taken in internet mode.
2. **ROS 2 Jazzy:** `sudo apt install ros-jazzy-desktop python3-colcon-common-extensions ros-jazzy-navigation2 ros-jazzy-slam-toolbox`
3. **mavlink-router** @ `c20337b`: `meson setup build . && ninja -C build && sudo ninja -C build install`
   (installs to `/usr/local/bin/usr/bin/mavlink-routerd`).
4. **Micro-XRCE-DDS-Agent** @ `b9d84ac`: cmake Release, `make -j$(nproc)`, `sudo make install`.
5. **WFB-NG** @ `1b88185`: `sudo apt install libsodium-dev python3-all python3-twisted && sudo make install`;
   keys from `System_files/etc/`. RTL8812EU driver via DKMS (build for arm64).
6. **ros2_ws:** `git clone git@github.com:ArvinVeiyon/ros2_ws.git ~/ros2_ws && cd ~/ros2_ws && colcon build --symlink-install`.
   Rover units: installer in `ros2_ws/systemd/` (leaves `rover-ekf-bridge` and `rover-nav2` disabled).
7. **Python deps:** `pip3 install pyserial smbus2 numpy pymavlink`; `sudo apt install v4l-utils`.
8. **Enable units** as listed in §6 (core + `rover-odometry` + `rover-autonav-mode`); apply the OS trim
   only after netplan is confirmed.
9. **Validate:** `systemctl status mavlink.router microxrce-agent wifibroadcast@drone`; `ros2 topic list | grep fmu`;
   measure `/odom` at ~100 Hz with a direct subscriber.

| Component | Repo | Commit |
|---|---|---|
| PX4 firmware | `ArvinVeiyon/PXLABS_PX4-Autopilot` | `a52c38b07d` |
| PX4 upstream (tools only) | `PX4/PX4-Autopilot` | `c5b8445ffc` |
| mavlink-router | `mavlink-router/mavlink-router` | `c20337b` |
| Micro-XRCE-DDS-Agent | `eProsima/Micro-XRCE-DDS-Agent` | `b9d84ac` |
| wfb-ng | `svpcom/wfb-ng` | `1b88185` |

## 10) System Files Auto-Backup
- **What:** every path in `System_files_list.txt` is mirrored to `System_files/` (same layout as `/`).
  Includes the service units, `mavlink-router`, `wifibroadcast.cfg` (+ `.default`), keys, `sudoers` +
  `sudoers.d`, netplan, `config.txt`, `vision_streaming.conf`, `vision_cameras.yaml`, `wfb-cfg-apply`,
  `pxlabs-wfb-wifi` + guard + `wfb-wifi.conf`, `nav2-peer-power` + script, `ext5v-logger`, the journald
  boot-debug drop-in (`size.conf` is not tracked).
- ⛔ **Never add `etc/pxlabs` as a whole directory or `etc/wpa_supplicant`** — they hold Wi-Fi PSKs.
- **How:** `scripts/system_files_sync.sh`, run by `system_files_sync.timer` at boot + daily. On change it
  commits, tags `sync-YYYYMMDD-HHMM` and appends a summary to [`archive/auto_sync_log.md`](archive/auto_sync_log.md).
  It does **not** push.
- ⚠️ **Armed check skips the whole run** if a HEARTBEAT on `tcp:127.0.0.1:5760` reports armed — and
  currently *any* heartbeat source on that port counts (open bug). Don't rely on it to capture an `/etc`
  change you just made; copy and commit by hand.
- The `memory/` folder is a separate, **manual** mirror of the agent memory (never `rsync --delete`).

## 11) GCS Interface — G-Control (PXLABS QGC)
G-Control is a customised QGroundControl build (`ArvinVeiyon/PXLABS_qgroundcontrol`). It controls the
companion over SSH, with the relay in the middle:
```
G-Control.exe → PXLABSRunner (QML singleton) → pxlabs_cli.exe companion <action>
  → Paramiko SSH: PRIMARY relay 10.5.5.77:2222 (autossh → companion:22)
                  FALLBACK companion 10.5.5.87:22 (direct, if the GCS has a route)
```
Both paths ride WFB. SSH user `roz`; password from keyring / `PXLABS_COMPANION_PASSWORD`, always piped
with `printf` (never `echo`). `PXLABSRunner` runs one command at a time, no timeout, new SSH session per action.

| GCS action | Command on the companion |
|---|---|
| camera-list / apply / set-alias / params | `vision_config_manager list --json` · `apply <id-or-alias> [secondary]` · `set-alias <id> "<name>"` · `set-cam-params …` |
| front/bottom/split, capture-* (LEGACY) | `/dev/video0`/`2` paths — rejected by the v2 guard; to be repointed to ids/aliases (todos #8) |
| reboot / shutdown | `sudo systemd-run --on-active=0 systemctl reboot` / `poweroff` (poweroff also takes ROZ-NAV2 down) |
| services refresh / start / stop / enable | `systemctl is-active` + `is-enabled` loop · `sudo systemctl <action> <unit>` (list = `COMPANION_SERVICES` in `pxlabs_cli.py`) |
| wifi-temp | `/proc/net/rtl88x2eu/<iface>/thermal_state` → `wfb-cli drone` → hwmon; prints `N/A` on failure |
| WFB config | `sudo wfb-cfg-apply …` (§7a) |
| Relay WFB mode | `relay wfb switch --mode standalone|cluster` → `sudo wfb-rlyctl …` on the relay |

Internet mode (§7b) is driven by the WSL/Windows `pxlabs-companion-wifi` tool, not yet by G-Control.
Adding a companion action: a branch in `pxlabs_cli.py` `companion_actions()` + a QML button — no C++.
Cross-side handoffs: `~/pxlabs_docs/HANDOFF_*.md` (old log: `archive/COORDINATION.md`).

## 12) Release History
Tags and the release table: [`README.md`](README.md#release-history). Older material removed from this
file on 2026-12-12 (the auto-sync log, the 2026-02 AIDE run log, empty template sections, the per-file
backup inventory that had gone stale) is in git history and `archive/`.
