# Vind-Roz — PX4 Companion Computer (Drone + Rover)

This document is the living reference for the **Vind-Roz** companion computer.
Hostname: `Vind-Roz` | Platform: PX4 — used across aerial drone and ground rover builds.

> **Updated in place 2026-12-12** against the live box. Facts that changed are corrected where they
> stand and marked *(updated 2026-12-12)*; nothing was removed except the auto-sync log, which moved to
> [`archive/auto_sync_log.md`](archive/auto_sync_log.md). Working notes for the next revision:
> [`COMPANION_NOTES.md`](COMPANION_NOTES.md). Tools: [`TOOLS.md`](TOOLS.md).

## 1) System Overview
**Vehicle Types:** Aerial drone / Ground rover (same companion, vehicle-specific PX4 airframe config)
**Primary Goal:** Autonomy / offboard control / vision / manual RC modes

**Two computers on the rover "Terra" since 2026-11-28/29** *(updated 2026-12-12)*:

| Host | Address (eth0, direct cable) | Runs |
|---|---|---|
| **Vind-Roz** (this box) | `10.10.10.10/24` | MAVLink router, uXRCE-DDS agent, wheel odometry, AutoNav external mode + collision reflex, FPV video, WFB-NG, chrony server |
| **ROZ-NAV2** (2nd Pi 5) | `10.10.10.11/24` | Orbbec camera, `/scan` + `/scan_3d`, D500 lidar, position on the map, **Nav2 (started by the user service `rover-loc-auto`; `rover-nav2` is disabled there too, 2026-12-26)** |

The two share DDS domain 0 over eth0 (`/odom` age at ROZ-NAV2: median 1.2 ms). ROZ-NAV2 has no
internet and takes time from this box (`/etc/chrony/conf.d/nav2-eth0.conf`). It is powered off with
this box by `nav2-peer-power.service` (poweroff/halt only, not reboot). Full record:
`ros2_ws/docs/roz_nav2_compute_node.md`.

## 2) Hardware
**Flight Controller (FC):**
- Model: Custom board based on Pixhawk 6X-RT reference design (NXP)
- MCU family: NXP i.MX RT1176 (RT11xx, dual-core Cortex-M7 + M4)
- PX4 support status: supported (px4_fmu-v6xrt target)
- Note: custom in-house PCB — not the off-the-shelf Holybro unit

**Companion Computer:**
- Board model: Raspberry Pi 5 Model B Rev 1.0
- CPU/SoC: Broadcom BCM2712, ARM Cortex-A76 quad-core, aarch64
- RAM: 8 GB LPDDR4X
- Storage: ~64 GB SD card (`/dev/mmcblk0p2` 58 G, 58% used / 24 G free as of 2026-07-26; **61 % used / 22 G free on 2026-12-12**)
- RTC battery fitted 2026-11-15 — boot clock is right from that date on (older journals are not) *(updated 2026-12-12)*
- OS: Ubuntu 24.04.1 LTS (Noble Numbat), kernel 6.8.0-1048-raspi

**Sensors:**
- GNSS: (document port/model)
- IMU (if external): (document)
- Camera(s) (updated 2026-07-26, see `vision_multicam_companion.md`): LG Smart Cam = FPV, id
  `usbcam-30c9009d-01.00.00-i00` (**resolution/fps/bitrate deliberately not documented — operator-set
  from QGC, changes without notice; read `/etc/vision_streaming.conf` for the live mode**);
  Orbbec Gemini 336L = autonomy-only, color id
  `usbcam-2bc50807-CPC7B53000AB-i04` (depth/IR/color, ROS2 wrapper, never ffmpeg). Old front/bottom
  cams removed. `/dev/videoN` shuffles per boot — key cameras by the **`usbcam-<vidpid>-<serial>-i<iface>`
  sysfs ids** (v2.1, 2026-07-19). **Never** key them by `/dev/v4l/by-id` — that index order is *not*
  boot-stable (that was the v2.0 scheme; legacy by-id ids still resolve, but must not be used for new work).
- Lidar/sonar: TFmini (ROS2 node: `tfmini.service`) | Orbbec depth → `/scan` (rover-scan.service)
- Other: Optical flow node in ros2_ws
- *(updated 2026-12-12)* **Orbbec Gemini 336L moved to ROZ-NAV2** on 2026-11-28 with `rover-camera`/`-scan`/`-scan-3d`;
  only the LG Smart Cam (FPV) is on this box now. **TFmini is aerial-build only** — not fitted on the rover,
  `tfmini.service` disabled. **No 2D LiDAR fitted:** the STL-19 is gone (given away 2026-11-10); an LDROBOT
  **D500 (STL-19P)** is to be bought and will go on ROZ-NAV2 USB (outdoor item O1).

**USB devices on the companion** (`lsusb`, 2026-12-12):

| Device | ID | Role |
|---|---|---|
| 2 × RTL8812EU | `0bda:a81a` (`rtl88x2eu`) | WFB-NG cards `wlx782288d993c0`, `wlx782288d98f91` (one can be the internet uplink, §7) |
| LG Smart Cam | `30c9:009d` | FPV camera |
| 4 × VESC (ChibiOS VCP) | `0483:5740` → `ttyACM0-3` | ESC USB ports — configuration/diagnostics only (`bldc_can/`). ⛔ Never key a wheel by `ttyACM` number |
| USB 2.0 hub | `214b:7260` | |

The external uplink adapter `wlx8c86dd5beed9` was **removed 2026-12-05**.

**Drive train (rover)** *(added 2026-12-12)*: 4 × VESC on DroneCAN to the FC, CAN address
**10 = FR · 11 = FL · 12 = RR · 13 = RL** (verified 2026-10-24). 350 W 14-pole geared hub motors, all four
in **RPM mode**; RC brake firmware removed 2026-10-24 (r1 brake-free build on all four). Configs and tools:
`bldc_can/`. The MCP2515 CAN-HAT on the companion was **dropped** — `companion_can_driver_status.md`.

**Power:**
- Battery: LiPo 4S (14.8 V nominal) or 6S (22.2 V nominal) depending on build
- Power distribution: (document PDB/ESC setup per vehicle)
- FC power input: (document)
- Companion power input: (document)
- *(updated 2026-12-12)* Companion 5 V rail accepted by the operator 2026-11-29 (ROZ-NAV2 shares it; the WFB
  cards are powered from a separate supply, USB = data only). `ext5v-logger` writes rail / throttle / NIC-drop
  rows every 2 s to `/var/log/ext5v/ext5v.csv` — a fresh row also proves the box is alive; `ext5v-report [min]` summarises.

## 3) Firmware / Software Versions
**PX4:**
- Version: pxlabs-v1.17.0-2.0.0
- Build type: custom (PXLABS fork), built 2026-05-31, FC reflashed same day
- Git commit: a52c38b07d (branch `pxlabs-fw`, remote `pxlabs` = ArvinVeiyon/PXLABS_PX4-Autopilot)
- Verified 2026-07-19 via NuttShell `ver all`
- *(updated 2026-12-12)* Tag `pxlabs-v1.17.0-r2-Beta`. 🔴 It carries the FC hardfault fixes — any reflash
  from upstream or another tree brings them back; **verify by git hash** (`ver all`), not by version string.
- Note: earlier records said v1.16.0-rc1 @ c5b8445ffc — that is **wrong**. `~/PX4-Autopilot`
  (@ c5b8445) is an upstream clone used for tools/reference only, NOT the firmware source.

**Companion Software:**
- OS: Ubuntu 24.04.1 LTS, kernel 6.8.0-1048-raspi
- ROS2: Jazzy (ros-jazzy-*)
- Python: 3.12.3
- MAVLink toolchain: mavlink-router (custom build, `/usr/local/bin/usr/bin/mavlink-routerd`)
- Micro-XRCE-DDS Agent: `/usr/local/bin/MicroXRCEAgent` (source build in `~/Micro-XRCE-DDS-Agent`)
- WFB-NG: `~/wfb-ng` (WiFi broadcast link)
- AIDE: 0.18.6 (integrity monitoring) — daily timer **disabled 2026-07-26** (see §13)

**ROS2 Workspace packages** (`~/ros2_ws/src/`, verified 2026-07-26):
- arm_drone, autonav_mode, collision_manual_mode, obstacle_distance, optical_flow
- OrbbecSDK_ROS2 (Gemini 336L wrapper — untracked in git, see ros2_ws todo #16)
- px4_msgs, px4-ros2-interface-lib, px4_ros_com
- rc_control, rov_collision_stop, rov_ext, rov_manual
- rover_ekf_bridge, rover_odometry, rover_nav2
- tfmini_sensor, vision_streaming
- ldlidar_stl_ros2 (nested repo, deliberately untracked — STL-19 driver)

**Autonomy stack (added 2026-07-21):** Nav2 `1.3.12` + slam_toolbox `2.8.5` (apt, `ros-jazzy-*`).

> See Section 6b for detailed per-package documentation.

## 4) Connections
**FC <-> Companion Links (two serial connections):**

  <img width="1374" height="1378" alt="image" src="https://github.com/user-attachments/assets/68a07aec-7102-4c8d-a0a8-d24fa5e90b43" />

- MAVLink: `/dev/ttyAMA0` @ 921600 baud → mavlink-router
- uXRCE-DDS: `/dev/ttyAMA4` @ 921600 baud → MicroXRCEAgent
  <img width="1500" height="1500" alt="sec" src="https://github.com/user-attachments/assets/1a59625f-f050-4db5-88c7-4eb773e40612" />
  <img width="1500" height="1500" alt="RECENT" src="https://github.com/user-attachments/assets/57de142a-e412-4ab2-ba98-4ae954682a10" />



**Peripheral Connections:**
- GNSS: (document)
- Radio/Telemetry: WFB-NG via WiFi adapter (wfb-ng)
- Camera: CSI (auto-detect)
- *(updated 2026-12-12)* STL-19: **gone** (given away 2026-11-10); the replacement D500 goes on ROZ-NAV2 USB, not a Pi UART.
- Sonar/Lidar: TFmini (UART, via tfmini_sensor ROS2 node) | STL-19 LiDAR: **hardware still with the
  other team (moved 2026-04-17) — but as of 2026-07-23 it is a PRIMARY-TARGET sensor again** (outdoor
  360° + SLAM, roadmap item O1); user is re-fitting, unit needs to come back. On re-integration the
  lidar **owns `/scan`** and `depth_to_scan` remaps to `/scan_depth`.

**RPi5 UART Map (full):**
| ttyAMA   | UART   | GPIO TX | GPIO RX | Phys TX | Phys RX | Use                              | Baud   |
|----------|--------|---------|---------|---------|---------|----------------------------------|--------|
| ttyAMA0  | UART0  | GPIO14  | GPIO15  | Pin 8   | Pin 10  | FC MAVLink → mavlink-router      | 921600 |
| ttyAMA2  | UART2  | GPIO4   | GPIO5   | Pin 7   | Pin 29  | TFmini lidar                     | 115200 |
| ttyAMA4  | UART4  | GPIO12  | GPIO13  | Pin 32  | Pin 33  | FC uXRCE-DDS → MicroXRCEAgent    | 921600 |
| ttyAMA1  | UART1  | GPIO0   | GPIO1   | Pin 27  | Pin 28  | FREE (needs dtoverlay=uart1-pi5) | —      |
| ttyAMA3  | UART3  | GPIO8   | GPIO9   | Pin 24  | Pin 21  | ~~STL-19 LiDAR (RX only, no PWM)~~ free — STL-19 gone; pins clash with the dropped CAN-HAT overlay | 230400 |
| ttyAMA10 | UART10 | —       | —       | —       | —       | Internal SoC + 3-pin JST debug header (BT freed) | 115200 |
Enabled in `/boot/firmware/config.txt`: uart0, uart2, uart3-pi5, uart4
> 🔑 *(added 2026-12-12)* **uXRCE-DDS was dead 2026-11-15 → 11-28 because of a pin misconnection at the Pi
> header** (pins 32/33), not a dead pad. 0 RX bytes on `ttyAMA4` with the agent stopped ⇒ check the wiring first.

> **Debug UART:** `ttyAMA10` = `soc/serial@7d001000` = 3-pin JST connector on RPi5 board edge. Used for U-Boot/kernel console at 115200. Not for peripherals.



## 5) PX4 Configuration

### FC Telemetry Port Mapping
Three telemetry ports are active. TELEM3 is repurposed for uXRCE-DDS (not standard MAVLink).

| FC Port | RPi UART      | Device       | GPIO TX/RX   | Baud   | PX4 Instance / Function         | Mode        | Role                          |
|---------|---------------|--------------|--------------|--------|---------------------------------|-------------|-------------------------------|
| TELEM1  | —             | —            | —            | 57600  | MAVLink instance 0 (MAV_0_CONFIG=101) | Normal (0) | Holybro telemetry radio → GCS RF |
| TELEM2  | UART0 (AMA0)  | /dev/ttyAMA0 | GPIO14 / GPIO15 | 921600 | MAVLink instance 1 (MAV_1_CONFIG=102) | Onboard (2) | mavlink-router → WFB-NG + TCP:5760 |
| TELEM3  | UART4 (AMA4)  | /dev/ttyAMA4 | GPIO12 / GPIO13 | 921600 | uXRCE-DDS (UXRCE_DDS_CFG=103) | —           | MicroXRCEAgent → ROS2 DDS     |

**Key PX4 params (live verified 2026-05-09 via MAVLink TCP:5760):**
```
SER_TEL1_BAUD  = 57600    # TELEM1 — Holybro radio
SER_TEL2_BAUD  = 921600   # TELEM2 — companion MAVLink
SER_TEL3_BAUD  = 921600   # TELEM3 — uXRCE-DDS

MAV_0_CONFIG   = 101      # MAVLink instance 0 → TELEM1
MAV_0_MODE     = 0        # Normal (GCS radio)
MAV_0_RATE     = 5760     # B/s

MAV_1_CONFIG   = 102      # MAVLink instance 1 → TELEM2
MAV_1_MODE     = 2        # Onboard (companion) — enables high-rate LOCAL_POSITION_NED etc.
MAV_1_RATE     = 92160    # B/s (~921600/10)
MAV_1_FORWARD  = 0        # no forwarding

MAV_2_CONFIG   = 0        # instance 2 disabled

UXRCE_DDS_CFG  = 103      # uXRCE-DDS → TELEM3
```

**FC Telemetry Connector Pinout (JST-GH 6-pin, same for TELEM1/2/3):**
| Pin | Signal | Direction (FC) |
|-----|--------|----------------|
| 1   | 5V     | Power out      |
| 2   | TX     | FC transmits   |
| 3   | RX     | FC receives    |
| 4   | CTS    | —              |
| 5   | RTS    | —              |
| 6   | GND    | Ground         |

**Wiring — TELEM2 → RPi UART0 (`ttyAMA0`):**
| FC TELEM2 | Signal | → | RPi Pin | GPIO    | Signal |
|-----------|--------|---|---------|---------|--------|
| Pin 2     | TX     | → | Pin 10  | GPIO15  | RX     |
| Pin 3     | RX     | ← | Pin 8   | GPIO14  | TX     |
| Pin 6     | GND    | — | GND     | —       | GND    |

**Wiring — TELEM3 → RPi UART4 (`ttyAMA4`):**
| FC TELEM3 | Signal | → | RPi Pin | GPIO    | Signal |
|-----------|--------|---|---------|---------|--------|
| Pin 2     | TX     | → | Pin 33  | GPIO13  | RX     |
| Pin 3     | RX     | ← | Pin 32  | GPIO12  | TX     |
| Pin 6     | GND    | — | GND     | —       | GND    |

> TX always crosses to RX — FC Pin 2 (TX) → RPi RX, RPi TX → FC Pin 3 (RX). CTS/RTS (pins 4/5) not connected; flow control disabled in PX4 (`MAV_1_FLOW_CTRL`) and mavlink-router.

> **Note:** mavlink-router config names the UART endpoint `[UartEndpoint serial-AMA4]` — this is just the config section label, the actual device is `/dev/ttyAMA0`. Section name ≠ device path. *(updated 2026-12-12: the live label is now `[UartEndpoint serial-AMA0]`.)*

**MAVLink router (`/etc/mavlink-router/main.conf`):**
- UART endpoint: `/dev/ttyAMA0` @ 921600 (FC TELEM2)
- TCP server: port 5760 (GCS / NuttShell)
- UDP → `127.0.0.1:14550` (WFB-NG mavlink stream)

**uXRCE-DDS:**
- Serial: `/dev/ttyAMA4` @ 921600 (FC TELEM3) → MicroXRCEAgent → ROS2

**Autonomy / Offboard:**
- Offboard: enabled (ros2_px4_translation_node + rc_control_node)
- DDS multicast blocked on drone-wfb interface (`block-traffic.service`)

## 6) Companion Setup
**Active Systemd Services:**
| Service | Description |
|---|---|
| `mavlink.router.service` | MAVLink routing FC ↔ GCS/network |
| `microxrce-agent.service` | uXRCE-DDS bridge FC ↔ ROS2 |
| `ros2_px4_translation_node.service` | ROS2/PX4 message translation — **DISABLED** (verified 2026-12-12) |
| `rc_control_node.service` | RC input handling |
| `ros2_external_node_reg.service` | External ROS2 node registration — **DISABLED** (verified 2026-07-26) |
| `tfmini.service` | TFmini lidar ROS2 node — **DISABLED on the rover** (2026-07-26); ⚠️ `sudo systemctl enable --now tfmini` for the drone airframe |
| `ldlidar.service` | LDRobot STL-19 LiDAR — **DISABLED** (hardware with other team since 2026-04-17; re-fit planned, roadmap O1) |
| `vision_streaming.service` | FPV camera (LG Smart Cam) → live video in G-Control; not the Gemini |
| `block-traffic.service` | Firewall: block DDS multicast on WFB iface |
| `wifibroadcast.service` + `wifibroadcast@drone.service` | WFB-NG (oneshot setup + drone profile instance) |
| `system_files_sync.timer` | Config auto-backup to codex-work (boot + daily) |
| `ollama.service` | Offline AI (phi3:mini) — **DISABLED** (2026-10-10), model kept |
| `ext5v-logger.service` | Power watchdog — logs EXT5V / `throttled` / per-NIC TX drops @2 s to `/var/log/ext5v/` (added 2026-07-25, see §2 Power) |
| `dailyaidecheck.timer` | AIDE integrity check (§13) — **DISABLED** 2026-07-26 |
| `nav2-peer-power.service` | *(added 2026-11-29)* Powers off ROZ-NAV2 when this box powers off (not on reboot) — `/usr/local/bin/nav2-peer-poweroff` |
| `pxlabs-wfb-wifi-guard.service` | *(added 2026-12-10)* Boot guard for internet mode (§7 *Internet uplink*) |
| `chrony.service` | Time server for ROZ-NAV2 (`conf.d/nav2-eth0.conf`) and the relay (`conf.d/wfb-server.conf`) |
| `wpa_supplicant-nl80211@<card>` | Only in internet mode — generated by `pxlabs-wfb-wifi` |

**Rover autonomy services** (added 2026-07-21, replace the old manual `setsid` launches):
> *(updated 2026-12-12)* **`rover-camera`, `rover-scan`, `rover-scan-3d` and `rover-nav2` now run on ROZ-NAV2**
> (moved 2026-11-28/29) and are **disabled on this box** — the states below for those four describe ROZ-NAV2.
> ⛔ Don't start them here, and never hand-launch Nav2 beside the service on ROZ-NAV2.
| Service | State | Description |
|---|---|---|
| `rover-camera.service` | **ROZ-NAV2: enabled, active** · companion: disabled | Orbbec Gemini 336L ROS2 wrapper |
| `rover-scan.service` | **ROZ-NAV2: enabled, active** · companion: disabled | depth → `/scan` LaserScan (~20 Hz) |
| `rover-scan-3d.service` | **ROZ-NAV2: enabled, active** · companion: disabled | height-aware `/scan_3d` from the depth cloud. Runs **alongside** `rover-scan`, not instead of it — it publishes no TF, and the live collision reflex still reads `/scan` |
| `rover-odometry.service` | enabled, active | wheel/gyro odometry → `/odom` (~100 Hz) |
| `rover-autonav-mode.service` | enabled, active | `autonav_mode` px4_ros2 mode + reflex collision-stop |
| `rover-ekf-bridge.service` | ✅ enabled since 2026-12-26, **silent until the floor is confirmed in G-Control** | EV velocity → EKF2. Wheels-up + closed-loop = self-sustaining limit cycle: never confirm the floor on the stands (`ros2_ws/docs/setup_manual.md` C10.3) |
| `rover-nav2.service` | **disabled on both Pis** (added 2026-09-20); on ROZ-NAV2 `rover-loc-auto` starts Nav2 | The six Nav2 servers — `controller_server` (DWB), `planner_server`, `behavior_server`, `bt_navigator`, `velocity_smoother`, `lifecycle_manager`. This is the unit that publishes `/cmd_vel`, so it is the unit that moves the rover: start it for a run, stop it after. **Restarting it is also the "clear both costmaps" step.** Params default to `nav2_forward_flat.yaml` (the armed-run config) via `Environment=NAV2_PARAMS=`; override with `systemctl edit rover-nav2`. ⛔ Never run `nav2_forward.yaml` armed — voxel layer active commanded a sustained max-rate spin. See `ros2_ws/docs/setup_manual.md` §C6b |

### OS trim — stock Ubuntu services disabled *(2026-10-29)*
Stock Ubuntu-server daemons with no job on this rover were disabled (tidying — ~120 MB RAM, ~0 CPU; **not** a performance fix). **Kept on purpose:** `avahi-daemon` (mDNS), `ollama` (Phi-3, left as it was — disabled, model kept).

| Group | Units | Action |
|---|---|---|
| VM guest | `open-vm-tools`, `vgauth` | disabled |
| Server storage | `multipathd`(+socket), `open-iscsi`, `iscsid.socket`, `lvm2-monitor`, `lvm2-lvmpolld.socket`, `dm-event.socket`, `udisks2` | disabled (root is plain `mmcblk0p2`, no LVM/SAN) |
| Cloud | `cloud-init-local/-init/-config/-final`, `cloud-init-hotplugd.socket`, `pollinate`, `ubuntu-advantage`, `ua-reboot-cmds`, `ua-timer.timer` | disabled + `/etc/cloud/cloud-init.disabled`. ⚠️ `/etc/netplan/50-cloud-init.yaml` is now a **plain static file** — edit it by hand, nothing regenerates it |
| Updates / noise | `fwupd` (**masked**), `fwupd-refresh.timer`, `snapd` + `snapd.socket` (**masked**, all `snapd.*` disabled — only snapd itself was installed), `motd-news.timer`, `update-notifier-*.timer`, `apport*`, `lxd-installer.socket` | disabled |
| Other | `postfix`, `lttng-sessiond` | disabled |

**Logs:** *(added 2026-12-12)* `/etc/systemd/journald.conf.d/20-pxlabs-boot-debug.conf` (2026-12-10) flushes the
journal to SD every 10 s and rate-limits to 1000 msgs/30 s per service, so a boot that is power-cut early still
leaves its log (cold-boot "no WFB on first switch-on" is unresolved).
**Logs:** journal capped at **200 MB** via `/etc/systemd/journald.conf.d/size.conf` (`SystemMaxUse=200M`; was 593 MB). `~/.ros/log`, `ros2_ws/log` and `/var/crash` cleared the same day — safe to clear again any time.

Undo any unit: `sudo systemctl unmask <u>; sudo systemctl enable --now <u>`; cloud-init: `sudo rm /etc/cloud/cloud-init.disabled`.

**Video Pipeline:**
```
FPV cam (LG, by-id → /dev/videoN) ─► FFmpeg (libx264 ultrafast) ─► RTP → 127.0.0.1:5602 ─► WFB-NG ─► GS 10.5.6.50:5600
optional secondary cam ────────────┘    PiP overlay
```
- ROS2 node: `vision_streaming_node` (Python, package `vision_streaming`)
- Config file: `/etc/vision_streaming.conf` — written by `vision_config_manager` **v2.2.4** (v2.1.0 on 2026-07-19; since 12-25 the chosen resolution persists):
  each section carries `camera_id` (stable **`usbcam-<vidpid>-<serial>-i<iface>` sysfs key**; legacy
  by-id keys still resolve but are deprecated — by-id index order is not boot-stable) + `camera_name`
  (resolved /dev/videoN); node prefers `camera_id`, re-resolves on every (re)start, so boot-time
  /dev/videoN shuffles can't break the stream
- ffmpeg watchdog in node: dead ffmpeg is reaped, error logged to journal, restart with 2s→30s backoff (no more silent black feed)
- late-video watchdog in node (12-25): video more than 2 s behind the FPV camera for 6 s → restart, drops the old pictures; detail: `ros2_ws/docs/vision_streaming.md` §2.2
- Current FPV (live `/etc/vision_streaming.conf`, 2026-07-26): LG cam **1280×720 MJPG 30fps 2000K**
  (user-applied from QGC) — full detail: `vision_multicam_companion.md`. *(2026-12-12: the live conf reads
  640×480 30 fps 2000K — the mode is operator-set from QGC and changes without notice; read the conf.)*
- Encoder: `libx264 ultrafast`, output format `yuv420p`
- RTP destination: `127.0.0.1:5602` → picked up by WFB-NG `drone_video` stream

**Micro XRCE-DDS Agent:**
- Binary: `/usr/local/bin/MicroXRCEAgent` (installed from source build in `~/Micro-XRCE-DDS-Agent`)
- Version: v3.0.0-2-gb9d84ac (2 commits past v3.0.0 tag)
- Transport: `serial --dev /dev/ttyAMA4 -b 921600`
- Role: bridges PX4 uORB topics ↔ ROS2 DDS middleware
- Depends on: `mavlink-router.service` (After + Wants in unit file)
- LD_LIBRARY_PATH: `/opt/ros/jazzy/lib:/usr/local/lib:/usr/lib:/lib`
- Available UART ports on this board: `ttyAMA0`, `ttyAMA2`, `ttyAMA3`, `ttyAMA4` (active) | `ttyAMA1` (free, GPIO header) | `ttyAMA10` (internal SoC only)
  - `ttyAMA0` → MAVLink (mavlink-router)
  - `ttyAMA4` → uXRCE-DDS (microxrce-agent)

**MAVLink Router (`/etc/mavlink-router/main.conf`):**
- Binary: `/usr/local/bin/usr/bin/mavlink-routerd` (unusual path — installed with bad `--prefix`, but correct and working as-is)
- UART endpoint: `/dev/ttyAMA0` @ 921600 baud (FC MAVLink)
- TCP server: port 5760 (GCS)
- UDP → `127.0.0.1:14550` (WFB-NG mavlink stream) — **the only active UDP endpoint**
- The `192.168.1.100` / `192.168.1.215` / ZeroTier UDP endpoints are **commented out** in the live
  `main.conf` (verified 2026-07-26) — kept as reference blocks only

**Network (updated 2026-09-03):**
> 🔴 *(updated 2026-12-12)* **The uplink adapter `wlx8c86dd5beed9` below was REMOVED on 2026-12-05.** There is
> no separate Wi-Fi uplink any more: internet comes from **internet mode** — one WFB card lent to Wi-Fi by
> `pxlabs-wfb-wifi` (§7, *Internet uplink*). On 2026-12-12: `wlx782288d98f91` = Wi-Fi client on Nilan_5GHz ch36
> (`192.168.1.151`, DHCP, route metric 50), `wlx782288d993c0` = WFB alone. **`eth0` is now also the direct
> cable to ROZ-NAV2** (`10.10.10.11`). `/etc/netplan/50-cloud-init.yaml` still holds the removed adapter's
> stanza (harmless).
- WFB tunnel drone side: `10.5.5.87/24` (`drone-wfb`)
- WFB tunnel relay side: `10.5.5.77/24`
- **Mgmt / internet uplink: `wlx8c86dd5beed9`, netplan STATIC `192.168.1.240/24` on SSID `Nilan`,
  route metric 50** — this is the PRIMARY uplink.
  🔴 **THE ADAPTER WAS SWAPPED AND THIS DOC MISSED IT.** Measured 09-03: it is a **TP-Link Archer
  T2U PLUS, `2357:0120`, RTL8821AU**, on driver **`rtl88xxau_wfb`**, at USB syspath **`4-2`**.
  It is **not** the RTL8821CU this doc claimed — `0bda:c811` does not appear in `lsusb` at all,
  and `wlx90de80d824d6` (that adapter's MAC-derived name) is commented out in
  `50-cloud-init.yaml`. **Read `ip -br addr` + `lsusb`, never an adapter name out of a doc.**
- **Onboard Wi-Fi (`wlan0`, brcmfmac): GONE — not merely down.** ✅ Verified 09-03:
  `ip -br link` shows **no `wlan*` at all** and `lsmod | grep brcmfmac` is **empty**.
  `/boot/firmware/config.txt:76 dtoverlay=disable-wifi-pi5` is live and in effect.
  🔑 The Pi 5 needs the **`-pi5`** variant; plain `disable-wifi.dtbo` is silently ignored on
  this board, which is why this was twice recorded as done while the radio was still up.
- **`eth0` — WIRED RECOVERY FALLBACK, added 09-03** (`/etc/netplan/60-eth0-recovery.yaml`):
  `optional`, so an unplugged cable never delays boot. DHCP (**route metric 300**, so it can
  never outrank the uplink's 50) + IPv4 link-local + static **`10.10.10.10/24`**.
  Direct cable → `ssh roz@10.10.10.10` (laptop side `10.10.10.20/24`) or
  `ssh roz@Vind-Roz.local` (avahi, works with the laptop left on "automatic").
  ⚠️ The address exists **only while carrier is present** — an empty `ip -br addr show eth0`
  with no cable in is correct, not a fault. **Cable-untested as of 09-03.**
  Full procedure: `ros2_ws/docs/setup_manual.md` §E5b.
- WFB NICs (`/etc/default/wifibroadcast`): `WFB_NICS="wlx782288d993c0 wlx782288d98f91"` — both
  *(updated 2026-12-12: in internet mode `pxlabs-wfb-wifi` rewrites this to the one remaining card; the repo
  copy keeps the full-WFB value)*
- ROS2 DDS: multicast blocked on WFB interface (block-traffic.service)

## 6b) ROS2 Node Details

### rc_control_node (`rc_control` package)
- **Service:** `rc_control_node.service`
- **Node name:** `rc_control_node`
- **Source:** `ros2_ws/src/rc_control/rc_control/rc_control_node.py`
- **Config:** `ros2_ws/src/rc_control/config/rc_mapping.yaml` (master config, loaded at startup from installed share dir)
- **Subscribes:** `/fmu/out/input_rc` (px4_msgs/InputRc, BEST_EFFORT QoS)
- **Function 1 — FPV camera switching:**
  - RC channel: CH9 (index 8, 0-based), tolerance ±50 PWM
  - Calls `/usr/local/bin/vision_config_manager` with device path args
  - PWM positions: front=1012 (`/dev/video0`), bottom=1514 (`/dev/video2`), split=2014 (both cameras, PiP)
  - **STALE (2026-07-19):** these device paths predate the multicam upgrade — `/dev/video0` is now
    the Orbbec depth node, so the v2 guard rejects these calls (loud error, no silent failure).
    Phase D (todos #8) migrates `rc_mapping.yaml` to aliases (FPV / NAV-COLOR).
  - Camera config is **remotely configurable** by editing `rc_mapping.yaml` and restarting the node
- **Function 2 — Shutdown/reboot via RC: ✅ REMOVED 2026-12-21** (operator: not needed). History below:
  - RC channel: CH10 (index 9), tolerance ±100 PWM, hold_time 2.0 s
  - PWM: 1514 → shutdown, 2014 → reboot (must hold for 2 s); 1011 = safe. 🔑 Check CH10 before debugging an
    unexpected companion restart — a journal that just stops (no shutdown sequence) exonerates it.
- *(added 2026-12-12)* Other RC: arm = ch5, flight mode = ch6, **kill switch = ch12** (`RC_MAP_KILL_SW`; nothing is on ch8) — `rc_configuration.md`

### vision_streaming_node (`vision_streaming` package)
- **Service:** `vision_streaming.service`
- **Node name:** `vision_streaming_node`
- **Source:** `ros2_ws/src/vision_streaming/vision_streaming/vision_streaming_node.py`
- **Config:** `/etc/vision_streaming.conf` (INI format, **remotely configurable**)
  - `[general]`: `rtp_ip`, `rtp_port`
  - `[primary]`: `camera_name`, `resolution`, `bitrate`, `fps`, `format`
  - `[secondary]` (optional): `camera_name`, `resolution`, `bitrate`, `pip_position`, `pip_size`
- **Function:** Launches FFmpeg to encode and RTP-stream the FPV camera(s) to WFB-NG
- **Camera switch integration:** `vision_config_manager` binary rewrites `/etc/vision_streaming.conf` and restarts this service when RC switch fires
- **PiP positions supported:** `bottom-right`, `bottom-left`, `top-right`, `top-left`, `center`

### tfmini_node (`tfmini_sensor` package)
- **Service:** `tfmini.service`
- **Node name:** `tfmini_node`
- **Source:** `ros2_ws/src/tfmini_sensor/tfmini_sensor/tfmini_node.py`
- **Hardware:** TFmini lidar on `/dev/ttyAMA2` @ 115200 baud
- **Publishes:** `/fmu/in/distance_sensor` (px4_msgs/DistanceSensor) @ 50 Hz
- **Sensor params:** range 0.3–12.0 m, downward-facing, FOV 3.6°, device_id=1987
- *(updated 2026-12-12)* **Service disabled on the rover since 2026-07-26** (no sensor fitted; with no sensor it burned
  ~38 % CPU and logged ~214 lines/s — the log-rate bug is still in the source). Re-enable for the drone.

### ldlidar_stl_ros2_node (`ldlidar_stl_ros2` package)
> **STATUS: TESTING ONLY — hardware (STL-19) moved to other team 2026-04-17. Service disabled locally. Package kept in ros2_ws for future integration.**
> *(updated 2026-12-12)* The STL-19 is **gone** (given away 2026-11-10). The install guide moved to `archive/ldlidar_stl19_install_guide.md`;
> it stays useful for the LDRobot D500 (STL-19P) to come, which goes on ROZ-NAV2 USB.
- **Service:** `ldlidar.service` (disabled)
- **Node name:** `LD19`
- **Source:** `ros2_ws/src/ldlidar_stl_ros2/` (upstream: ldrobotSensorTeam/ldlidar_stl_ros2)
- **Hardware:** LDRobot STL-19 360° LiDAR on `/dev/ttyAMA3` @ 230400 baud (RX-only, no PWM)
- **Publishes:** `/scan` (sensor_msgs/LaserScan) | TF: `base_link` → `base_laser`
- **Install guide:** `archive/ldlidar_stl19_install_guide.md` (shared with other team)
- **Build fix (2026-04-17):** Added `#include <pthread.h>` to `ldlidar_driver/src/logger/log_module.cpp` (GCC 14+)
- **Port fix (2026-04-17):** Hardcoded `/dev/ttyAMA3` in `launch/ld19.launch.py` line 35 — CLI `port_name:=` arg silently ignored by upstream

### optical_flow_node (`optical_flow` package)
- **Node name:** `optical_flow_node`
- **Source:** `ros2_ws/src/optical_flow/optical_flow/optical_flow_node.py`
- **Hardware:** Camera at `/dev/video3` (640×480) — **STALE (2026-07-19):** /dev/video3 is now an Orbbec IR node; needs by-id param before next use (phase D, design doc §2.4)
- **Subscribes:** `/fmu/in/distance_sensor` (TFmini altitude), `/fmu/out/sensor_combined` (gyro)
- **Publishes:** `/fmu/in/sensor_optical_flow` (px4_msgs/SensorOpticalFlow) @ 10 Hz
- **Algorithm:** OpenCV Farneback dense optical flow
- **Note:** Not managed by a systemd service — may be launched manually or via launch file

### obstacle_distance_publisher (`obstacle_distance` package)
- **Node name:** `obstacle_distance_publisher`
- **Source:** `ros2_ws/src/obstacle_distance/obstacle_distance/obstacle_distance_node.py`
- **Hardware:** VL53L1X ToF sensor (I2C bus 1, addr 0x29), long-distance mode (mode 3)
- **Publishes:** `/fmu/in/obstacle_distance` (px4_msgs/ObstacleDistance) @ 10 Hz
- **Coverage:** Front sector (indices 0–5 of 72-element array), 5° increment, 20–400 cm range

### rov_collision_stop (`rov_collision_stop` package)
- **Source:** `ros2_ws/src/rov_collision_stop/src/main.cpp` (C++ node)
- **Function:** Emergency collision stop for rover mode
- ⛔ **Not running, no service, superseded** (noted 2026-09-20): the live collision reflex lives
  **inside the `autonav_mode` executor**, which is the single funnel to the motors and therefore
  cannot be bypassed by anything publishing `/cmd_vel`. A second independent brake would make it
  ambiguous which one stopped the rover. Slated for deletion — see `setup_manual.md` §C9.

### The AutoNav chain — every node, and which language it is *(added 2026-09-20)*

The whole autonomy stack is ROS 2 nodes, so any of them can in principle run on any machine that
shares the DDS domain. Only two of the fifteen are Python.

| # | Node | Package | Lang | Service |
|---|---|---|---|---|
| 1 | Micro XRCE-DDS agent | `microxrce-agent` | C++ | `microxrce-agent.service` ✅ |
| 2 | Orbbec Gemini 336L wrapper | `orbbec_camera` | C++ | `rover-camera.service` ✅ on ROZ-NAV2 |
| 3 | `base_link→camera_link` static TF | `tf2_ros` | C++ | inside `rover-scan.service` ✅ on ROZ-NAV2 |
| 4 | `depthimage_to_laserscan` → `/scan` | stock | C++ | `rover-scan.service` ✅ on ROZ-NAV2 |
| 5 | `pointcloud_to_laserscan` → `/scan_3d` | stock | C++ | `rover-scan-3d.service` ✅ on ROZ-NAV2 |
| 6 | `wheel_odometry_node` → `/odom` + TF | `rover_odometry` | **Python** | `rover-odometry.service` ✅ |
| 7 | `autonav_mode` — PX4 external mode **+ the collision reflex** (+ no-pivot guard, 2026-11-29: `\|yaw\| ≤ \|v\|/0.30 m`, applied after the reflex) | `autonav_mode` | C++ | `rover-autonav-mode.service` ✅ |
| 8 | `rover_ekf_bridge` — `/odom` → EKF2 EV velocity | `rover_ekf_bridge` | C++ | `rover-ekf-bridge.service` ✅ from boot, silent until the floor is confirmed |
| 9-14 | `controller_server` (DWB) · `planner_server` · `behavior_server` · `bt_navigator` · `velocity_smoother` · `lifecycle_manager` | stock Nav2 | C++ | ROZ-NAV2: started by `rover-loc-auto`; `rover-nav2.service` disabled |
| 15 | `rc_control_node` — CH9 FPV camera (CH10 shutdown-reboot removed 12-21) | `rc_control` | **Python** | `rc_control_node.service` ✅ |

> *(updated 2026-12-12)* **Where they run now:** rows 2–5 and 9–14 (Gemini, TF, scans, Nav2) run on **ROZ-NAV2**;
> rows 1, 6, 7, 8, 15 on this box. Nav2 on ROZ-NAV2 uses `nav2_forward_flat.yaml`; the `/cmd_vel` watchdog (0.5 s) in
> `autonav_mode` stops the rover if ROZ-NAV2 or the cable dies.

Built but deliberately not running: `rov_collision_stop`, `obstacle_distance`, `collision_manual_mode`,
`optical_flow`, `rov_manual`, `rov_ext`, `tfmini_sensor` (⚠️ the last one must be re-enabled for the
drone airframe). RTAB-Map localization has no unit because R1 is unresolved.

🔴 **A unit reading `active` proves nothing about whether data is flowing.** Verified again
2026-09-20: all four perception/odometry units read `active`, the Gemini container was burning 46% of
a core and the Gemini was present on USB, yet depth, `/scan`, `/odom` and `/tf` were all at
**0.00 Hz** measured with a direct rclpy subscriber. Measure rates, never `is-active`. Recovery order
is Gemini (`rover-camera`) → scan → scan-3d → odometry, in that order.

### Other packages (no active service, reference/example)
- `arm_drone` — arm/disarm utilities
- `collision_manual_mode` — C++ manual mode with collision avoidance
- `rov_ext`, `rov_manual` — rover external/manual control C++ nodes
- `px4_ros_com` — PX4 ROS2 example nodes and frame transform lib
- `px4-ros2-interface-lib` — PX4 ROS2 interface library (modes, navigation)
- `px4_msgs` — PX4 uORB message definitions for ROS2

## 6c) Live ROS2 Topics (as of 2026-03-08)
> Captured while MicroXRCEAgent + PX4 DDS bridge was active.
> *(updated 2026-12-12)* The bridged set is defined by the FC's `dds_topics.yaml` and appears **lazily** — after an FC
> reboot only ~12 topics may exist; check `ros2 topic list` first. Status is **`/fmu/out/vehicle_status_v1`** (the
> old name reads "not published" while the FC is fine). `/fmu/out/esc_status` feeds `rover-odometry`.
> `vehicle_angular_velocity` is not bridged. The `ros2` CLI itself can return nothing on a live topic — measure
> with a direct rclpy subscriber or MAVLink. Full notes: `ros2_ws/docs/px4_companion_interface.md`.

**FMU → Companion (subscriptions from PX4):**
- `/fmu/out/input_rc` — RC channel values (used by rc_control_node)
- `/fmu/out/vehicle_attitude` — quaternion attitude
- `/fmu/out/vehicle_local_position` / `/fmu/out/vehicle_local_position_v1`
- `/fmu/out/vehicle_global_position`
- `/fmu/out/vehicle_gps_position`
- `/fmu/out/vehicle_status` / `/fmu/out/vehicle_status_v1`
- `/fmu/out/vehicle_control_mode`
- `/fmu/out/vehicle_land_detected`
- `/fmu/out/vehicle_odometry`
- `/fmu/out/sensor_combined` — IMU gyro/accel data
- `/fmu/out/battery_status`
- `/fmu/out/home_position` / `/fmu/out/home_position_v1`
- `/fmu/out/estimator_status_flags`
- `/fmu/out/failsafe_flags`
- `/fmu/out/collision_constraints`
- `/fmu/out/manual_control_setpoint`
- `/fmu/out/timesync_status`
- `/fmu/out/airspeed_validated`
- `/fmu/out/position_setpoint_triplet`
- `/fmu/out/vtol_vehicle_status`
- `/fmu/out/event`

**Companion → FMU (published to PX4):**
- `/fmu/in/distance_sensor` — TFmini altitude lidar
- `/fmu/in/obstacle_distance` — VL53L1X front obstacle
- `/fmu/in/sensor_optical_flow` — camera optical flow
- `/fmu/in/vehicle_command` — arm/mode commands
- `/fmu/in/offboard_control_mode` — offboard enable
- `/fmu/in/trajectory_setpoint` — position/velocity targets
- `/fmu/in/manual_control_input` — RC override
- `/fmu/in/vehicle_attitude_setpoint` / `/fmu/in/vehicle_rates_setpoint`
- `/fmu/in/vehicle_thrust_setpoint` / `/fmu/in/vehicle_torque_setpoint`
- `/fmu/in/actuator_motors` / `/fmu/in/actuator_servos`
- `/fmu/in/onboard_computer_status`
- `/fmu/in/goto_setpoint`
- `/fmu/in/rover_attitude_setpoint`, `rover_position_setpoint`, `rover_rate_setpoint`, `rover_steering_setpoint`, `rover_throttle_setpoint`
- `/fmu/in/arming_check_reply` / `/fmu/in/arming_check_request`
- `/fmu/in/register_ext_component_request` / `/fmu/in/unregister_ext_component`
- `/fmu/in/config_overrides_request`
- `/fmu/in/mode_completed`
- `/fmu/in/vehicle_visual_odometry` / `/fmu/in/vehicle_mocap_odometry`
- `/fmu/in/telemetry_status`
- `/parameter_events`, `/rosout`

## 6d) System Files Auto-Backup
- **Script:** `codex-work/scripts/system_files_sync.sh`
- **Timer:** `system_files_sync.timer` — enabled, runs on boot + once daily (24 h)
- **Run cadence:** on boot + every 24 h (see the *Auto Sync Log* at the end of this file for the real
  run history — the last entries there are always current; do not record a "last/next run" here)
- **Crontab:** No user crontab entries (`crontab -l` → no crontab for roz)
- ⚠️ **Not a reliable backstop during work sessions:** the sync **skips entirely** whenever the FC
  reports armed (see *Flight safety* below). Do not rely on it to capture an `/etc` change you just made.
- **What is backed up:** Files listed in `System_files_list.txt` *(that file is authoritative — the list below is
  partial; since added: rover units, `nav2-peer-power` + script, `ext5v-logger`/`-report`, `pxlabs-wfb-wifi` + guard +
  `/etc/pxlabs/wfb-wifi.conf`, journald boot-debug drop-in, netplan, sshd configs)*:
  - All active systemd service files (mavlink-router, microxrce-agent, rc_control, tfmini, vision_streaming, ros2 nodes, block-traffic)
  - `/etc/mavlink-router/main.conf`
  - `/etc/vision_streaming.conf` + `.bak`
  - `/etc/wifibroadcast.cfg` + `/etc/wifibroadcast.cfg.default` (QGC *Restore Default* baseline)
  - `/etc/sys_version` (image changelog; was `/etc/sid.conf` until 10/10/2026 — compat symlink left in place), `/etc/gnutls/config`
  - `/etc/pam.d/sshd`
  - `/etc/drone.key`, `/etc/gs.key`
  - `/etc/sudoers`
  - `/boot/firmware/config.txt`
  - `/usr/local/bin/block-traffic.sh`
  - `/usr/local/sbin/wfb-cfg-apply` (WFB safe-apply watchdog — restore as `755 root:root`; see §7)
  - `/home/roz/mavlink.sh`
  - **Not yet synced (require sudo):** `/etc/ssh/sshd_config`, `/etc/netplan/50-cloud-init.yaml` *(updated 2026-12-12: both are in the list now)*
  - ⛔ *(added 2026-12-12)* **Never add `etc/pxlabs` as a whole directory or `etc/wpa_supplicant`** — they hold
    Wi-Fi PSKs (also in `.gitignore`).
- **On change:** auto-commits to git with tag `sync-YYYYMMDD-HHMM` and appends summary to this doc
  *(updated 2026-12-12: the summary now goes to `archive/auto_sync_log.md`; commits are local, not pushed)*
- ⚠️ *(added 2026-12-12)* Open bug: **any** HEARTBEAT source on tcp:5760 that reports armed counts, not only the FC.
- **Flight safety:** checks FC arming state via MAVLink (`tcp:127.0.0.1:5760`) before syncing — skips entirely if drone is armed. Falls back to DISARMED (proceeds) if FC unreachable. Does not interfere with QGC (QGC uses UDP 14550, check uses TCP 5760, read-only)

## 6e) Rebuild & Setup Guide
> Follow this section to reconstruct the companion computer from scratch after OS loss.

### Base OS
- **Image:** Ubuntu 24.04 LTS for Raspberry Pi 5 (ARM64)
- **Kernel:** `6.8.0-1048-raspi`
- **Hostname:** `Vind-Roz`
- Flash with Raspberry Pi Imager → Ubuntu Server 24.04 LTS (64-bit)

### Step 1 — Restore Config Files
Clone this repo and run the sync script in reverse (copy `System_files/` back to `/`):
```bash
git clone https://github.com/ArvinVeiyon/Companion_Computer_Pxlabs.git ~/codex-work
sudo rsync -rlptD ~/codex-work/System_files/ /
sudo systemctl daemon-reload
```
*(added 2026-12-12)* Use the SSH URL `git@github.com:ArvinVeiyon/Companion_Computer_Pxlabs.git` (HTTPS needs a
token). Then re-add Wi-Fi networks with `pxlabs-wfb-wifi net add` (PSKs are not in the repo), and if the snapshot
was taken in internet mode put both cards back in `/etc/default/wifibroadcast`.

### Step 2 — Install ROS2 Jazzy
Follow official ROS2 Jazzy install guide for Ubuntu 24.04:
```bash
# Add ROS2 apt repo, then:
sudo apt install ros-jazzy-desktop python3-colcon-common-extensions
echo "source /opt/ros/jazzy/setup.bash" >> ~/.bashrc
```

### Step 3 — Build mavlink-router
```bash
git clone https://github.com/mavlink-router/mavlink-router.git ~/mavlink-router
cd ~/mavlink-router
# Pinned commit: c20337b
git checkout c20337b
git submodule update --init --recursive
sudo apt install meson ninja-build pkg-config
meson setup build .
ninja -C build
sudo ninja -C build install
# Binary installs to: /usr/local/bin/usr/bin/mavlink-routerd
```

### Step 4 — Build Micro-XRCE-DDS-Agent
```bash
git clone https://github.com/eProsima/Micro-XRCE-DDS-Agent.git ~/Micro-XRCE-DDS-Agent
cd ~/Micro-XRCE-DDS-Agent
# Pinned commit: b9d84ac
git checkout b9d84ac
git submodule update --init --recursive
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
sudo make install
# Binary: /usr/local/bin/MicroXRCEAgent
```

### Step 5 — Build & Install WFB-NG
```bash
git clone https://github.com/svpcom/wfb-ng.git ~/wfb-ng
cd ~/wfb-ng
# Pinned commit: 1b88185
git checkout 1b88185
sudo apt install libsodium-dev python3-all python3-twisted
sudo make install
sudo systemctl enable wifibroadcast
# Restore keys from codex-work:
sudo cp ~/codex-work/System_files/etc/drone.key /etc/drone.key
sudo cp ~/codex-work/System_files/etc/gs.key /etc/gs.key
```

### Step 6 — Build ROS2 Workspace
```bash
git clone git@github.com:ArvinVeiyon/ros2_ws.git ~/ros2_ws   # (updated 2026-12-12) or restore from backup
cd ~/ros2_ws
source /opt/ros/jazzy/setup.bash
sudo apt install ros-jazzy-px4-msgs  # if available, else build from src
colcon build --symlink-install
echo "source ~/ros2_ws/install/setup.bash" >> ~/.bashrc
```
*(added 2026-12-12)* Rover units: `ros2_ws/systemd/install_rover_units.sh` (leaves `rover-nav2` disabled; enables `rover-ekf-bridge` since 2026-12-26).

### Step 7 — Install vision_config_manager
```bash
sudo cp ~/codex-work/System_files/usr/local/bin/vision_config_manager /usr/local/bin/
sudo chmod +x /usr/local/bin/vision_config_manager
# Requires v4l2-ctl:
sudo apt install v4l-utils
```

### Step 8 — Install Python Dependencies
```bash
pip3 install pyserial smbus2 numpy pymavlink
# opencv-python if optical_flow_node is used:
pip3 install opencv-python
```

### Step 9 — Enable Systemd Services
```bash
sudo systemctl enable mavlink.router.service microxrce-agent.service \
  rc_control_node.service tfmini.service vision_streaming.service \
  ros2_px4_translation_node.service block-traffic.service \
  system_files_sync.timer wifibroadcast@drone.service
sudo systemctl start mavlink.router.service microxrce-agent.service
```

### Step 9b — OS trim (optional, after the network works)
Apply the disable/mask list and the journal cap from §6 "OS trim" above. Do it **after** netplan is confirmed, since it stops cloud-init.

### Step 10 — Validate
```bash
# Check FC link
mavlink-routerd --version
systemctl status mavlink.router.service

# Check DDS bridge
systemctl status microxrce-agent.service

# Check ROS2 topics (should show /fmu/out/*)
source ~/ros2_ws/install/setup.bash
ros2 topic list

# Check WFB-NG
systemctl status wifibroadcast@drone.service

# PX4 NuttShell (NSH) — FC health / boot log via MAVLink
# NOTE: uses TCP:5760 (not UDP:14550, that port is bound by mavlink-router)
python3 ~/PX4-Autopilot/Tools/mavlink_shell.py tcp:127.0.0.1:5760
# Useful NSH commands:
#   dmesg              → FC kernel boot log
#   commander status   → arming/mode/health summary
#   free               → FC memory usage
#   top                → FC task list + CPU usage
#   listener sensor_combined   → live IMU data
```

### Key Source Versions (pinned commits)
| Component | Repo | Commit |
|---|---|---|
| PX4 firmware (real) | github.com/ArvinVeiyon/PXLABS_PX4-Autopilot (branch `pxlabs-fw`) | `a52c38b07d` |
| PX4-Autopilot (upstream clone, tools/reference only — **not** the firmware) | github.com/PX4/PX4-Autopilot | `c5b8445ffc` |
| mavlink-router | github.com/mavlink-router/mavlink-router | `c20337b` |
| Micro-XRCE-DDS-Agent | github.com/eProsima/Micro-XRCE-DDS-Agent | `b9d84ac` |
| wfb-ng | github.com/svpcom/wfb-ng | `1b88185` |

---

## 7) WFB-NG (WiFi Broadcast) Configuration

Config file: `/etc/wifibroadcast.cfg` | Profile used: **drone**
Companion runs only the `drone` profile — never `gs`. The `[gs]` section in the config is present for reference only.

### RF Settings
| Parameter | Value | Notes |
|---|---|---|
| `wifi_channel` | 161 | 5 GHz — must match relay side exactly |
| `wifi_region` | BO | Bolivia — allows higher TX power |
| `wifi_txpower` | 3000 | 30 dBm × 100 (rtl8812eu driver unit) |
| `bandwidth` | 20 MHz | 20 MHz channel width |
| `mcs_index` | 1 | BPSK 1/2 — robust low-rate modulation |
| `stbc` | 1 | Space-time block coding enabled |
| `ldpc` | 1 | Low-density parity check enabled |
| `short_gi` | False | Standard guard interval |

### Adapters — Multi-NIC TX
Both RTL8812EU adapters TX simultaneously. `/etc/default/wifibroadcast`:
```
WFB_NICS="wlx782288d993c0 wlx782288d98f91"
```
WFB-NG selects best path per-packet based on RSSI delta (`tx_sel_rssi_delta = 3`).
*(updated 2026-12-12)* This wfb-ng build hands **both** cards to every `wfb_tx`/`wfb_rx` — there is no fixed TX card.
In internet mode one card is lent to Wi-Fi and `WFB_NICS` lists only the other (see *Internet uplink* below).
`wifi_region = 'BO'` disables 5 GHz ch36–48.

### Drone Profile Streams
| Stream | Direction | Stream ID | Service type | fwmark | Peer |
|---|---|---|---|---|---|
| video | TX only | 0x00 | `udp_proxy` | 20 | `listen://127.0.0.1:5602` ← vision_streaming |
| mavlink | RX 0x90 / TX 0x10 | — | `mavlink` | 10 | `listen://0.0.0.0:14550` ← mavlink-router |
| tunnel | RX 0xa0 / TX 0x20 | — | `tunnel` | 30 | ifname `drone-wfb` @ `10.5.5.87/24` |

> **`udp_proxy` for video** — required for multi-NIC TX. `udp_direct_tx` only uses one adapter.
> `udp_proxy` routes packets via fwmark + tc rules across all NICs in `WFB_NICS`. Changed from
> `udp_direct_tx` in v1.0.9 (2026-05-10) when second NIC was added.

> **Mavlink stream IDs** — drone TX=0x10 pairs with relay GS RX=0x10 ✓
> drone RX=0x90 pairs with relay GS TX=0x90 ✓. These must be complementary — not identical.
> The relay's initial config had both sides with the same IDs (broken). Fixed 2026-02-22.

### FEC Settings
| Stream | fec_k | fec_n | Max recoverable loss |
|---|---|---|---|
| video | 8 | 12 | 4 packets per block |
| mavlink | 1 | 3 | 2 packets per block |
| tunnel | 2 | 4 | 2 packets per block |

### Full Reference Config (drone side — current correct state)
> Use this to restore `/etc/wifibroadcast.cfg` on the companion if ever wiped or misconfigured.

```ini
# ===== RF — same values on both drone and relay =====
wifi_channel = 161          # 5 GHz, must match relay
wifi_region = 'BO'
wifi_txpower = 3000         # 30 dBm × 100 (8812eu)
temp_measurement_interval = 2
temp_overheat_warning = 60

# ===== CLUSTER — companion does NOT use cluster, section stays commented =====
#[cluster]
#nodes = {}

# ===== DRONE PROFILE — this is what runs on companion =====
[drone]
streams = [
  {'name': 'video',   'stream_rx': None,  'stream_tx': 0x00, 'service_type': 'udp_proxy',      'profiles': ['base','drone_base','video','drone_video']},
  {'name': 'mavlink', 'stream_rx': 0x90,  'stream_tx': 0x10, 'service_type': 'mavlink',         'profiles': ['base','drone_base','mavlink','drone_mavlink']},
  {'name': 'tunnel',  'stream_rx': 0xa0,  'stream_tx': 0x20, 'service_type': 'tunnel',          'profiles': ['base','drone_base','tunnel','drone_tunnel']}
]
stats_port = 8002
api_port   = 8102

# ===== DRONE LOW-LEVEL PROFILES =====
[drone_video]
fwmark = 20
peer = 'listen://127.0.0.1:5602'   # FFmpeg/vision_streaming sends video here

[drone_mavlink]
fwmark = 10
peer = 'listen://0.0.0.0:14550'    # mavlink-router UDP endpoint

[drone_tunnel]
fwmark = 30
ifname = 'drone-wfb'
ifaddr = '10.5.5.87/24'            # drone side of WFB IP tunnel
default_route = False               # CRITICAL — do not set True

# ===== RF BASE SETTINGS =====
[base]
bandwidth = 20
short_gi  = False
stbc      = 1
ldpc      = 1
mcs_index = 1

[drone_base]
keypair = 'drone.key'   # /etc/drone.key
```

### Keys
- `/etc/drone.key` — drone TX/RX keypair (tracked in `System_files/etc/drone.key`)
- `/etc/gs.key` — GS keypair (also on relay, must match)
- Both keys must be identical on companion and relay — generated once, copied to both

### Stats / API Ports
| Side | Stats port | API port |
|---|---|---|
| Drone (companion) | 8002 | 8102 |
| GS (relay) | 8003 | 8103 |

### Verify WFB-NG on Companion
```bash
wfb-cli drone                          # live link stats, RSSI, packet loss
systemctl status wifibroadcast@drone   # service health
ip addr show drone-wfb                 # tunnel interface: should show 10.5.5.87/24
cat /etc/default/wifibroadcast         # confirm both NICs in WFB_NICS
```

### Safe Config Apply & Watchdog — `wfb-cfg-apply`
Every WFB/`wifibroadcast.cfg` change pushed from the ground (QGC → *Settings → WFB Config*)
is applied through this script, **never** by editing `/etc/wifibroadcast.cfg` directly. It is the
safety net that guarantees a bad RF setting can never permanently kill the link.

- **Script:** `/usr/local/sbin/wfb-cfg-apply` — **must be `755 root:root`** (tracked in
  `System_files/usr/local/sbin/wfb-cfg-apply`). Byte-identical on companion and relay.
- **Log:** `/var/log/wfb-cfg-apply.log`
- **Confirm file:** `/run/wfb-cfg-confirm` — the ground station `touch`es it over SSH once it can
  reach this device again after the restart. Its presence = "keep the new config".
- **Backup:** `/etc/wifibroadcast.cfg.bak` (auto, per apply). **Default baseline:**
  `/etc/wifibroadcast.cfg.default` (factory config for QGC's *Restore Default* — tracked in
  `System_files/etc/wifibroadcast.cfg.default`).

**Invocation** (by `pxlabs_cli` over SSH; QGC is the authoring UI):
```bash
sudo wfb-cfg-apply <new-cfg-path> [timeout-seconds]   # callers upload to /tmp/wfb-new.cfg
```
QGC/`pxlabs_cli` commands: `wfb-config set` (one side), `wfb-config set-both` (synchronized both
ends, relay first then companion — neither confirmed until both applied, any failure rolls both
back so the two configs always match), `wfb-config restore-default` (applies `.default`).

**Flow:**
1. Sanity-check new cfg — must contain `[common]`/`[base]`/`[video]` sections; refuses if the
   target path is `/etc/wifibroadcast.cfg` itself (callers stage to `/tmp/wfb-new.cfg`).
2. Back up `/etc/wifibroadcast.cfg` → `.bak`, install the new cfg.
3. Restart the **active** WFB unit — auto-detected: only template instances in `running` state
   (`wifibroadcast@*` / `wifibroadcast-cluster@*`); the oneshot `wifibroadcast.service`
   (`active (exited)` in both modes) is deliberately excluded. Companion → `wifibroadcast@drone`;
   relay → `wifibroadcast-cluster@gs`. Fallback to any loaded instance if the service is dead
   (recovering from a broken cfg).
4. Start a background watchdog (`nohup` + `disown` — survives SSH drop) that waits up to
   `timeout` seconds for `/run/wfb-cfg-confirm`. **No confirm in time → restore `.bak` + restart
   the unit** (self-healing, even if the new cfg killed the radio link).

**Timeouts the ground uses:** single-side apply **60 s**; `set-both` (companion window outlives
the relay phase) — relay `N` (60 normal / 120 for channel/bandwidth), companion `2·N+60`
(180 / 300 s). Channel/bandwidth are TIER2 "danger" params (must match both ends, require
`--danger-ack`); MCS/TX-power/STBC/LDPC/FEC are TIER1 (one side, other adapts).

> **Reflash note:** the restore rsync in *Step 1* runs as root with `-p`, so it recreates
> `/usr/local/sbin/wfb-cfg-apply` as **755 root:root** automatically. Source of record is this
> device — a PC-side reference copy lives at `tools/reference/wfb-cfg-apply` in the QGC repo
> (`PXLABS_qgroundcontrol`), full design in its `WFB_CONFIG_EDITOR.md`; if they disagree, the
> device wins.

### Internet uplink on one WFB card — `pxlabs-wfb-wifi` *(added 2026-12-12)*
With the external uplink adapter gone (2026-12-05), internet comes from lending **one** RTL8812EU card to Wi-Fi
while the other keeps WFB. Never 0 WFB cards.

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
| `/etc/pxlabs/wfb-wifi-networks`, `/etc/wpa_supplicant/wpa_supplicant-nl80211-<card>.conf` | saved networks / generated config — **contain PSKs** | ⛔ never (`.gitignore`) |
| `/etc/systemd/network/70-pxlabs-wifi-uplink.network` | generated per switch | no (runtime) |

- **Transaction:** WFB healthy within 30 s, Wi-Fi connected within 120 s, operator confirms within 60 s — otherwise
  automatic rollback to full-wfb.
- **Region:** WFB sets `BO` at every start. In internet mode, after WFB is healthy, the script sets **`IN`** (keeps
  5725–5875 MHz at 30 dBm, opens ch36–48). Rollback / full-wfb restarts WFB ⇒ `BO` again.
- **Channels:** the 20 MHz client needs a **≥ 40 MHz edge gap to the range WFB really occupies** *(width-aware
  since 2026-12-16: widest `bandwidth` in `/etc/wifibroadcast.cfg`; 20 = c±10, 40 = HT40+ c−10..c+30, 80 = the
  whole VHT80 block)*. At WFB 20 MHz this equals the old "≥ 60 MHz centre" rule. **WFB ≥ 80 MHz ⇒ internet mode
  refused**, and the boot guard returns an internet-mode boot to full-wfb. `config show` prints `wfb_bandwidth`,
  `wfb_low`, `wfb_high`. **ch149 allowed only while `rtw_bw_mode`=0** (`/etc/modprobe.d/8812eu-pxlabs.conf`,
  2026-12-16: rtl88x2eu ignores `disable_ht40`/`disable_vht`, obeys only this module cap); **ch153–165 never**.
  2.4 GHz is allowed in config but the 8812EU cards are deaf on 2.4 GHz in hardware.
- Control from the GS: `pxlabs-companion-wifi status | mode internet --card IFACE | mode full-wfb | net … | config … [--json] | rollback`
  (WSL repo `WSL_Ground_Station_Pxlabs/tools/companion_wifi/`) or the Windows app *PXLABS_Companion_WiFi* 1.4.
- State 2026-12-12: **internet mode**, `wlx782288d98f91` on Nilan_5GHz ch36 (`192.168.1.151`), WFB on `wlx782288d993c0`.
  2026-12-16: same cards, router now on **ch149 at 20 MHz** (driver cap). Full width reasoning: GS repo
  `docs/WIFI_CHANNEL_WIDTH.md` (copy in `~/pxlabs_docs/`).
- Open: router channel on Automatic (pin to ch36–48); G-Control integration; no runtime failover if the remaining WFB
  card drops. Full notes: `COMPANION_NOTES.md` §3–5.

## 8) Testing Checklist
1. FC boots and PX4 console accessible
2. Companion boots and services start
3. MAVLink link stable
4. Heartbeat from companion visible in QGC
5. Sensor data valid
6. Offboard control test (if used)

## 8) Troubleshooting
*(added 2026-12-12)* **Quick table:**

| Symptom | First check |
|---|---|
| Box silent — alive? | `tail -2 /var/log/ext5v/ext5v.csv` — a row from the last 2 s ⇒ alive. Before ever cutting power |
| Unexpected companion reboot/shutdown | ~~RC CH10~~ removed 12-21 — check `journalctl -b -1` for who ran shutdown |
| No MAVLink | `ttyAMA0` wiring + PX4 MAVLink instance. If DDS still flows the FC is alive — reboot it over DDS (`bldc_can/diag/fc_reboot.py`) |
| No DDS / no `/fmu/out/*` | 0 RX bytes on `ttyAMA4` with the agent stopped ⇒ wiring (pins 32/33) |
| WFB down | `wifibroadcast@drone`; then the GCS end |
| No video | CPU starvation first (`ps -eo pid,pcpu --sort=-pcpu`), then ffmpeg / port 5602 |
| No `/scan` / cloud | On ROZ-NAV2: restart Gemini (`rover-camera`) → scan → scan-3d, in that order |
| ESCs "offline" | Ask whether they are powered — a powered-off ESC looks like a dead bus. `bldc_can/diag/read_values.py` (`v_in`) |

**No MAVLink connection:**
- Check port, baud, and PX4 MAVLink instance
- Verify wiring (TX/RX and ground) — **TX swap is the #1 cause of silent failure**
- Diagnosis method:
  ```bash
  # Step 1 — is mavlink-router reading UART data from FC?
  cat /proc/$(pgrep mavlink-routerd)/io   # rchar must be climbing
  # Step 2 — is it forwarding to clients?
  # wchar must ALSO climb when a TCP client is connected
  # If rchar climbs but wchar stays flat → TX wire disconnected (FC not receiving our heartbeat)
  ```
- Root cause of rchar↑ / wchar=0: **RPi TX → FC RX wire was open** — FC never saw our heartbeat so never sent data back. Fix: reseat TELEM2 TX pin.
- Quick live battery+sysid check once MAVLink is working:
  ```bash
  timeout 12 python3 - <<'EOF'
  from pymavlink import mavutil
  import time, threading, struct
  m = mavutil.mavlink_connection('tcp:127.0.0.1:5760', source_system=255, source_component=190)
  stop=False
  def hb():
      while not stop: m.mav.heartbeat_send(6,8,0,0,0); time.sleep(1)
  threading.Thread(target=hb,daemon=True).start()
  deadline=time.time()+10
  while time.time()<deadline:
      msg=m.recv_match(blocking=True,timeout=1)
      if msg and msg.get_type()=='SYS_STATUS':
          print(f"Battery: {msg.battery_remaining}%  Voltage: {msg.voltage_battery/1000:.2f}V")
          break
  stop=True
  EOF
  ```

**Cannot reach the companion at all (WFB down AND Wi-Fi uplink down):**
- There is **no onboard Wi-Fi** to fall back to — the radio is gone at device-tree level (§4).
- **Plug an Ethernet cable into `eth0`** *(updated 2026-12-12: eth0 normally carries the ROZ-NAV2 cable — unplug it
  or use a switch)*, then, in order of what the far end offers:

  | Far end | Companion address | Connect with |
  |---|---|---|
  | Laptop, static `10.10.10.20/24` | `10.10.10.10/24` | `ssh roz@10.10.10.10` |
  | Laptop on "automatic" (no DHCP server) | `169.254.x.x` link-local | `ssh roz@Vind-Roz.local` |
  | Router / phone tether | DHCP lease (metric 300) | whatever it hands out |

- Verify with `networkctl status eth0` → expect `State: routable`. ⚠️ Do **not** judge it by
  `ip -br addr` before the cable is in: no carrier means no address, by design.
- Config: `/etc/netplan/60-eth0-recovery.yaml` + `RequiredForOnline=no` drop-in under
  `/etc/systemd/network/10-netplan-eth0.network.d/`. Detail: `setup_manual.md` §E5b.

**Companion cannot control vehicle:**
- Confirm arming rules and OFFBOARD enable
- Check failsafe and mode switching

**Sensor data missing:**
- Verify wiring and PX4 parameters

**FC Health Check via PX4 NSH (NuttShell):**
```bash
# Connect to PX4 shell over MAVLink (requires mavlink-router running)
python3 ~/PX4-Autopilot/Tools/mavlink_shell.py tcp:127.0.0.1:5760
```
- Uses TCP:5760 — do NOT use UDP:14550 (port bound by mavlink-router)
- 🔴 *(added 2026-12-12)* **One `mavlink_shell.py` session per FC boot; never retry an empty result** — on 2026-08-16
  retries killed the GCS MAVLink link (recovery = reboot over DDS). For parameters use `~/ros2_ws/tools/set_param.py`.
- pymavlink v2.4.42 installed at `/usr/local/lib/python3.12/dist-packages`
- Tool: `~/PX4-Autopilot/Tools/mavlink_shell.py`
```
nsh> dmesg                    # FC boot log
nsh> commander status         # arming state, health flags
nsh> free                     # heap/stack memory
nsh> top                      # tasks + CPU load
nsh> listener sensor_combined # live IMU
nsh> ver all                  # firmware version info
```

## 9) Notes / Decisions Log
- 
- 
- 

## 10) Attachments
- Wiring diagram:
- Parameter dump:
- Photos:

## 11) Local Backup Inventory (System_files)
All backup files are stored under `System_files` in the Codex repo and mirror their original paths.
*(updated 2026-12-12)* This inventory is partial — `System_files_list.txt` is the authoritative list (§6d).

**ROS2 workspace**
- Managed in its own repo (`~/ros2_ws`) and not backed up under `System_files`.

**Systemd services**
- `System_files/etc/systemd/system/mavlink.router.service`
- `System_files/etc/systemd/system/microxrce-agent.service`
- `System_files/etc/systemd/system/rc_control_node.service`
- `System_files/etc/systemd/system/ros2_external_node_reg.service`
- `System_files/etc/systemd/system/ros2_px4_translation_node.service`
- `System_files/etc/systemd/system/tfmini.service`
- `System_files/etc/systemd/system/vision_streaming.service`

**System configs and keys**
- `System_files/etc/mavlink-router/main.conf`
- `System_files/etc/vision_streaming.conf`
- `System_files/etc/vision_streaming.conf.bak`
- `System_files/etc/sys_version`
- `System_files/etc/sys_version.save`
- `System_files/etc/wifibroadcast.cfg`
- `System_files/etc/default/wifibroadcast`
- `System_files/etc/default/wifibroadcast.dpkg-old`
- `System_files/etc/default/wifibroadcast.drone_bind`
- `System_files/etc/default/wifibroadcast.gs_bind`
- `System_files/etc/logrotate.d/wifibroadcast`
- `System_files/etc/gnutls/config`
- `System_files/etc/pam.d/sshd`
- `System_files/etc/gs.key`
- `System_files/etc/drone.key`
- `System_files/etc/sudoers`

**Boot and runtime tools**
- `System_files/boot/firmware/config.txt`
- `System_files/usr/local/bin/block-traffic.sh`
- `System_files/etc/systemd/system/block-traffic.service`
- `System_files/home/roz/mavlink.sh`

## 12) Auto Sync (Boot + Daily)
Auto sync uses:
- File list: `System_files_list.txt`
- Script: `scripts/system_files_sync.sh`
- Log: `logs/system_files_sync.log`

Behavior:
- On boot and once per day, syncs originals into `System_files`.
- **Armed check first:** reads FC HEARTBEAT via `tcp:127.0.0.1:5760` — skips all operations if drone is armed. Safe fallback to DISARMED if FC unreachable.
- If changes exist, appends a change summary to `archive/auto_sync_log.md` *(was this file until 2026-12-12)* and creates a git commit.
- Creates an annotated tag `sync-YYYYMMDD-HHMM` with the same change summary.

## Auto Sync Log
Moved 2026-12-12 to [`archive/auto_sync_log.md`](archive/auto_sync_log.md) (full history, and where new entries go).

## 13) AIDE Integrity Monitoring
> *(updated 2026-12-12)* **`dailyaidecheck.timer` DISABLED 2026-07-26.** `COPYNEWDB=no` kept the baseline frozen at
> 2026-02-22, so every run produced a ~305 k-line diff and cost a core for ~3.5 h/day. A fresh baseline was promoted
> (Feb DB kept as `/var/lib/aide/aide.db.feb22.bak`). Run by hand: `sudo nice -19 ionice -c3 aide --check`. If
> re-enabled, set `COPYNEWDB=yes` and give the service `Nice=19` + `IOSchedulingClass=idle`. The record below is history.

Status captured on **2026-02-22**:
- `aide` installed (`AIDE 0.18.6`).
- `dailyaidecheck.timer` is enabled and active.
- Timer next trigger: **2026-02-23 02:35:19 IST**.
- Manual start was executed: `sudo systemctl start dailyaidecheck.service`.
- `dailyaidecheck.service` entered `activating (start)` and ran `aide --update`.

Observed files:
- `/var/log/aide/first-check-2026-02-22_17-59.log` (0 bytes)
- `/var/log/aide/first-check-2026-02-22_17-51.log` (0 bytes)
- `/var/log/aide/first-check-2026-02-22_17-49.log` (0 bytes)
- `/var/log/aide/first-check-2026-02-22_17-48.log` (0 bytes)
- `/var/log/aide/first-check-2026-02-22_17-40.log` (0 bytes)

Notes:
- Reading root-owned AIDE logs may require sudo password (`sudo -n` can fail depending on session).
- To re-check quickly:
  - `sudo systemctl status dailyaidecheck.timer --no-pager`
  - `sudo systemctl status dailyaidecheck.service --no-pager`
  - `sudo ls -lt /var/log/aide/first-check-*.log`

### AIDE Run Log
Use this block format for each new run:

**YYYY-MM-DD HH:MM TZ**
- Trigger: manual (`systemctl start dailyaidecheck.service`) / timer
- Service result: success / failed / timeout
- Database action: update / check / init
- Log file: `/var/log/aide/<file>.log`
- Findings summary: no changes / expected changes / unexpected changes
- Follow-up action: none / reviewed / fixed / pending

First recorded entry:

**2026-02-22 18:21 IST**
- Trigger: manual (`sudo systemctl start dailyaidecheck.service`)
- Service result: in progress at capture time (`activating (start)`)
- Database action: `aide --update`
- Log file(s): `/var/log/aide/first-check-2026-02-22_17-59.log` and earlier same-day files
- Findings summary: pending (log content requires sudo access)
- Follow-up action: re-check after service completes

## 14) MAVLink Shell (PX4 NuttShell)

- `mavlink_shell.py` uses `SERIAL_CONTROL` exclusive lock — **QGC MAVLink Console must be closed first**
- Only one client can hold the shell at a time (PX4 firmware enforcement, not mavlink-router)
- 🔴 *(added 2026-12-12)* One session per FC boot — never retry an empty result (see §8)
```bash
# Close QGC MAVLink Console first, then:
python3 ~/PX4-Autopilot/Tools/mavlink_shell.py tcp:127.0.0.1:5760
```
Useful NSH commands:
```
nsh> dmesg                    # FC boot log
nsh> commander status         # arming state + health
nsh> free                     # memory usage
nsh> top                      # tasks + CPU load
nsh> listener sensor_combined # live IMU
nsh> ver all                  # firmware version
```

> Relay station install/recovery runbook, mavlink-router config, and antenna tracker implementation
> are documented in `system_relay.md` on vind-rly (`~/codex-relay/system_relay.md`).

## 15) GCS Interface — G-Control (PXLABS QGC)

G-Control is a customized QGroundControl v5.0.8 build (ArvinVeiyon/PXLABS_qgroundcontrol, branch: master).
It controls the companion over SSH — **the relay station is always in the middle**.

### Full Call Chain

```
G-Control.exe  (Windows GCS, 10.5.6.50)
  └─ FlyViewCustomLayer.qml  [button click]
       └─ PXLABSRunner.run("companion <action>")   [QML C++ singleton]
            └─ PXLABSCommandRunner.cc  [QProcess wrapper]
                 └─ pxlabs_cli.exe companion <action>   [PyInstaller .exe]
                      └─ pick_companion_host()  [TCP probe primary → fallback]
                           └─ Paramiko SSH
                                ├─ PRIMARY:  relay (10.5.5.77):2222
                                │             └─ autossh → companion:22  [ssh-tunnel-to-companion.service]
                                └─ FALLBACK: companion (10.5.5.87):22   [direct WFB tunnel, if GCS has route]
                                     └─ command executes on Vind-Roz
                                          └─ stdout streamed back → GCS status label
```

**SSH user on companion:** `roz`
**Password source:** keyring / env `PXLABS_COMPANION_PASSWORD`
**Relay tunnel:** `ssh-tunnel-to-companion.service` (autossh) on vind-rly — always must be running for GCS→companion SSH to work.
⚠️ **Both branches above ride WFB.** If WFB is down, G-Control has no path at all — the wired
`eth0` fallback (§4, §8) is a **manual laptop-at-the-rover** recovery, not something `pxlabs_cli`
can probe or select.

### Binaries Called on Companion (must exist)

| GCS Action | SSH Command on Companion |
|---|---|
| front-switch (LEGACY) | `sudo vision_config_manager /dev/video0` — now rejected by v2 guard (video0 = Orbbec depth); repoint to ids/aliases (todos #8) |
| bottom-switch (LEGACY) | `sudo vision_config_manager /dev/video2` — same, video2 = Orbbec IR |
| split (LEGACY) | `sudo vision_config_manager <dev> <dev>` — same |
| camera-list (v2, NEW) | `vision_config_manager list --json` |
| camera-apply (v2, NEW) | `sudo vision_config_manager apply <id-or-alias> [secondary]` |
| camera-set-alias (v2, NEW) | `sudo vision_config_manager set-alias <id> "<name>"` |
| camera-params | `sudo vision_config_manager set-cam-params <dev-or-id-or-alias> <res> <fps> --format <fmt>` |
| capture-front/bottom (LEGACY) | `Rozcam -i /dev/video0` / `Rozcam -i /dev/video2` — devices stale, repoint to `usbcam-*` ids / aliases (todos #8) |
| reboot | `sudo systemd-run --on-active=0 systemctl reboot` |
| shutdown | `sudo systemd-run --on-active=0 systemctl poweroff` — *(2026-11-29)* also powers off ROZ-NAV2 (`nav2-peer-power`) |
| services refresh | `systemctl is-active + is-enabled` loop |
| services start/stop/restart | `sudo systemctl <action> <service>` |
| services enable/disable | `sudo systemctl enable/disable --now <service>` |
| wifi-temp | read `/proc/net/rtl88x2eu/<iface>/thermal_state` → `wfb-cli drone` → sysfs hwmon |
| ssh-terminal | opens new terminal window → `ssh roz@<companion_ip>` |

**`vision_config_manager`** — custom PXLABS script, installed at `/usr/local/bin/vision_config_manager`.
Rewrites `/etc/vision_streaming.conf` and restarts `vision_streaming.service`. Both the RC switch (rc_control_node) and the GCS panel call this same binary.
**`Rozcam`** — custom image capture tool. Location: `/usr/local/bin/Rozcam` (verify with `which Rozcam`).

### FPV Camera Device Mapping

**Superseded 2026-07-19** by the multicam model (`vision_multicam_companion.md`): cameras are
identified by stable **`usbcam-<vidpid>-<serial>-i<iface>` sysfs ids** (v2.1 — the earlier v2.0
`/dev/v4l/by-id` scheme proved *not* boot-stable) with user aliases in `/etc/vision_cameras.yaml`
(current: `FPV` = LG Smart Cam, `NAV-COLOR` = Orbbec color, role-locked to autonomy).
The old front/back `--swap` model no longer applies. RC CH9 and the GCS panel still call the
same `vision_config_manager` binary; both paths migrate to aliases in phase D (todos #8).

### wifi-temp Probe (3-Layer Fallback)

GCS polls this every N seconds to display Air-TX temperature in the toolbar chip (green <60°C / orange 60–74°C / red ≥75°C).
1. `/proc/net/rtl88x2eu/<iface>/thermal_state` — NIC driver thermal register (preferred, fastest)
2. `wfb-cli drone` output → grep temperature
3. `/sys/class/hwmon/hwmon*/temp1_input` — sysfs (value >200 → divide by 1000 for millidegrees)

NIC name resolved from `WFB_NICS` in `/etc/default/wifibroadcast`.
Always exits 0 and prints `N/A` on failure — never crashes GCS.
Reuses a single SSH session for all 3 probe attempts.

### Sudo Security

All sudo calls use `printf` (not `echo`) to avoid password exposure in `ps` output:
```bash
printf '%s\n' 'password' | sudo -S <command>
```
Companion `/etc/sudoers` must allow `roz` to run `vision_config_manager`, `systemctl`, `systemd-run` without TTY (`NOPASSWD` or password via stdin).

### PXLABSRunner Constraints

- **Singleton** — only one SSH command runs at a time across all GCS panels
- **No timeout** — if companion SSH hangs, GCS blocks until complete or manually aborted
- **Stateless** — new SSH connection per action (except wifi-temp: one session, 3 probes)
- **Busy guard** — if a background poll is running when user clicks, it is aborted and the user's command is queued with a 400ms retry timer
- **Dev mode** — if cli path ends in `.py`, prepends `python` automatically (no recompile for testing)

### WFB Mode Control (Relay-side, via same CLI)

GCS also controls the relay directly (not via companion):
```
pxlabs_cli.exe relay wfb switch --mode standalone|cluster
  → SSH roz@10.5.5.77:22  [relay, direct]
  → sudo /usr/local/sbin/wfb-rlyctl use-standalone|use-cluster
```
WFB mode shown in pull-tab: ◉ standalone (green) / ⬡ cluster (blue).
After switch, GCS waits 4 s then re-queries `relay wfb refresh` to confirm new mode.

### Future Dev — Adding New GCS-Controllable Features

To expose a new companion capability to G-Control without touching C++:

1. Add branch in `tools/pxlabs_cli.py` → `companion_actions()`:
   ```python
   if action == "my-action":
       return run_cmd(*ssh_exec(ip, port, username, password, "my-command"))
   ```
2. Add QML button in `src/FlightDisplay/FlyViewCustomLayer.qml`:
   ```qml
   MouseArea { onClicked: _runPanelCmd("companion my-action", "Running…") }
   ```
3. No C++ changes needed — `PXLABSRunner` passes args as-is.

**Candidates from autonomy roadmap:**
| Future Action | Companion Command | Phase |
|---|---|---|
| `companion offboard-start` | start phase2 mission ROS2 node | phase2 |
| `companion offboard-stop` | stop mission node + disarm | phase2 |
| `companion ros2-status` | `ros2 node list` or service health check | phase2 |
| `companion arm` / `disarm` | pymavlink via tcp:127.0.0.1:5760 | phase2 |
| `companion ai-query "msg"` | `ollama run phi3:mini "msg"` | phase6 |
| `companion mission-status` | read `/fmu/out/vehicle_status` via ros2 echo | phase2 |

*(added 2026-12-12)* **Internet mode** (§7, *Internet uplink*) is driven by the WSL/Windows `pxlabs-companion-wifi` tool,
not yet by G-Control (planned via `--json`). `ollama` (the `ai-query` candidate) is disabled since 2026-10-10.
Cross-side handoffs now arrive as `~/pxlabs_docs/HANDOFF_*.md`; the old log is `archive/COORDINATION.md`.

**Services manageable from GCS now** (via `services` subcommand): any `systemctl` service.
To add a new service to the GCS Services panel, add it to `COMPANION_SERVICES` list in `pxlabs_cli.py`.

---

## 18) Release History

| Tag | Branch | Commit | Date | Key Changes |
|-----|--------|--------|------|-------------|
| `v1.0.0` | `release` | `36cd704` | 2026-03-08 | Initial release — README, all ROS2 nodes documented, live topics, camera switch, auto-backup |
| `v1.0.1` | `release` | `422f4d2` | 2026-03-08 | Clean up sync list: remove .bak, .dpkg-old, drone_bind, gs_bind variants |
| `v1.0.2` | `release` | `1de24c4` | 2026-03-08 | bump system version to v1.3.7 — WFB-NG diagnostics logged |
| `v1.0.3` | `release` | `ea9a5c9` | 2026-03-09 | fix wifibroadcast.cfg: revert experimental changes, fix mavlink_sys_id |
| `v1.0.4` | `release` | `0ebf862` | 2026-03-09 | add px4_mavlink.py: PX4 MAVLink utility via mavlink-router TCP:5760 |
| `v1.0.5` | `release` | `74f3c48` | 2026-03-09 | auto-sync: include scripts/px4_mavlink.py in git add step |
| `v1.0.6` | `release` | `6bf1749` | 2026-03-09 | wfb-ng: fix mavlink streams, increase video+mavlink FEC (SID-2 2026-03-09) |
| `v1.0.7` | `release` | `b1236a9` | 2026-03-15 | Security: replace hardcoded PAT with SSH URL in relay_git_sync.sh; remove sudo password from docs |
| `v1.0.8` | `master` | `96816fc` | 2026-04-17 | WFB-NG channel updated 157→161 (content commit `a60791f`, 2026-04-16); stale kernel version fixed + missing memory backups added |
| `v1.0.9` | `master` | `9e172fb` | 2026-05-10 | WFB-NG multi-adapter: video service_type udp_direct_tx→udp_proxy, dual NIC (wlx782288d993c0 + wlx782288d98f91) in WFB_NICS, fwmark table documented, peer restored in drone_tunnel/gs_tunnel (content commit `ea17fe4`) |
| `v1.1.0` | `master` | `474e05e` | 2026-07-10 | GCS interface docs (Section 15, content commit `2087fce`), WFB-NG full drone config reference (Section 7), memory backup sync (MEMORY.md, GCS interface ref, rover odometry) |
| `v1.2.0` | `master` | `740ebc7` | 2026-07-12 | WFB safe-apply watchdog (wfb-cfg-apply, 755 root:root) + wifibroadcast.cfg.default added to tracked System_files (§7) |
| `v1.3.0` | `master` | `c7aded9` | 2026-12-12 | Two-Pi rover (ROZ-NAV2), internet mode `pxlabs-wfb-wifi`, 350 W / RPM-mode ESCs, `TOOLS.md`, archive — notes `releases/v1.3.0.md` |

> **Commit column = the commit the tag points at** (`git rev-list -n1 <tag>`), re-verified 2026-07-26.
> `v1.0.8`/`v1.0.9` previously listed their *content* commits (`a60791f` / `ea17fe4`), which are one
> commit behind the tags. Latest tag: **`v1.3.0`** (2026-12-12; was `v1.2.0` 2026-07-12). Also note there are three older non-semver tags: `release-2026-02-22` (`cef1fba`),
> `release-2026-03-08` (`a4b2426`), `release-2026-03-08-full` (`36cd704`, same commit as `v1.0.0`).
