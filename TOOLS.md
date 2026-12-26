# Tools — Companion repo (`Companion_Computer_Pxlabs`)

Every script and tool in this repo, plus the custom programs installed on the companion. Catalogued
2026-12-12. The AutoNav tools live in the other repo: **`ros2_ws/TOOLS.md`**.

Tools stay where they are — services, docs and memory refer to them by path. Obsolete tools are in
`archive/` folders, not deleted.

## Safety classes

| Class | Meaning | Before running |
|---|---|---|
| 🟢 **READ** | Reads only. Commands nothing, writes nothing on the vehicle | Nothing |
| 🟡 **HOST** | Changes the companion (files, services, network) but not the vehicle | Know what it restarts |
| 🟠 **FC** | Writes PX4 parameters, changes mode, or reboots the FC | ⛔ Explicit operator yes for any parameter write. Refuses while armed where noted |
| 🟠 **ESC** | Writes VESC configuration (mcconf / appconf) or firmware | ⛔ Explicit operator yes. One wheel at a time, key by CAN address. Back up first |
| 🔴 **MOTION** | Spins a wheel or drives the rover | Wheels-up or clear floor, operator present, **hand on the kill switch (RC ch12)** |

Host column: **VR** = Vind-Roz (this companion) · **any** = any machine with the repo.

## 1. Companion system scripts — `scripts/`

| Tool | Class | Host | What it does · how to run |
|---|---|---|---|
| `system_files_sync.sh` | 🟡 HOST | VR | Mirrors `System_files_list.txt` into `System_files/`, commits + tags `sync-*` locally, appends to `archive/auto_sync_log.md`. Run by `system_files_sync.timer`. ⚠️ skips everything if any heartbeat on tcp:5760 reads armed (open bug). Does not push |
| `px4_mavlink.py` | 🟢 READ / 🟠 FC | VR | MAVLink utility over tcp:5760: `monitor`, `ls [path]`, `rm-faults` (deletes `fault_*.log` on the FC SD), `shell <cmd>`. 🔴 `shell` uses the NuttShell — **one session per FC boot, never retry an empty result** |
| `sys_version_stamp.sh` | 🟡 HOST | VR | Regenerates the machine-stamped header of `/etc/sys_version` (the SD-image changelog); never touches the hand-written part |
| `claude_wakeup.sh` | 🟢 READ | VR | Prints a system-state brief on SSH login (called from `~/.bashrc`) |
| `ai` | 🟢 READ | VR | Routes a prompt to Claude when online, else Ollama/Phi-3 (`ollama` is disabled, so offline mode needs it started). Installed copy: `/usr/local/bin/ai` |
| `relay_git_sync.sh` | 🟡 HOST | VR | Pulls the relay's `codex-relay` repo over the WFB tunnel and pushes it to GitHub (the relay has no internet). Run by hand |
| `wfbng_install.sh` | 🟡 HOST | VR / relay | WFB-NG source installer for drone / GS / relay on a Pi 5 (root; backs up existing config and keys first). For a rebuild — see `system_companion.md` §6e |
| `railtest.sh` | 🟢 READ (+load) | VR / ROZ-NAV2 | 5 V rail test: 20 s idle, 120 s 4-core load, 20 s recovery, samples `EXT5V_V` + `get_throttled` every 0.5 s. `bash scripts/railtest.sh out.csv`. Used for the 11-28/29 rail acceptance |

## 2. Installed programs (`/usr/local/…`) — tracked under `System_files/`

| Program | Class | What it does |
|---|---|---|
| `/usr/local/sbin/pxlabs-wfb-wifi` | 🟡 HOST | Internet mode: lends one WFB card to Wi-Fi, with automatic rollback. `status · mode internet --card IF · mode full-wfb · net · config · rollback · log`. Detail: `system_companion.md` §7 *Internet uplink* |
| `companion_mcp/companion_mcp.py` | 🟢 READ (+ writes only `~/pxlabs_docs/inbox/`) | Claude Desktop ⇄ companion mailbox, started by Desktop over SSH. `list_docs · read_doc · write_reply · thread · status · journal`. Detail + setup: `companion_mcp/README.md` |
| `/usr/local/sbin/wfb-cfg-apply` | 🟡 HOST | Applies a new `wifibroadcast.cfg` with a confirm-or-rollback watchdog. Called by the GCS. `system_companion.md` §7 |
| `/usr/local/bin/vision_config_manager` | 🟡 HOST | FPV camera list / apply / alias / params; rewrites `/etc/vision_streaming.conf` and restarts the video. Called by RC CH9 and the GCS. `vision_multicam_companion.md` |
| `/usr/local/bin/ext5v-logger` | 🟢 READ | Service: logs the 5 V rail, throttle flags and NIC TX drops every 2 s to `/var/log/ext5v/` |
| `/usr/local/bin/ext5v-report` | 🟢 READ | Summarises that log: `ext5v-report [minutes]` |
| `/usr/local/bin/nav2-peer-poweroff` | 🟡 HOST | `ExecStop` of `nav2-peer-power.service`: powers off ROZ-NAV2 when this box powers off (not on reboot) |
| `/usr/local/bin/block-traffic.sh` | 🟡 HOST | `block-traffic.service`: blocks DDS multicast on `drone-wfb` |

**Installed but not tracked, on purpose:**

| Program | Why not |
|---|---|
| `/usr/local/bin/Rozcam`, `/usr/local/bin/capture_image` | 🔴 **Contain a hard-coded SSH password** (`sshpass` to a ground PC). They also use stale `/dev/videoN` paths. Fix (key auth, camera ids) before tracking |
| ~~`/usr/local/bin/vision_config_manager.bak.*` (9 files), `vision_config_manager_v1.2.1`~~ | Old versions; git history has them. *(Deleted 2026-12-12; only the live v2.2.3 `vision_config_manager` remains)* |
| `/usr/local/bin/mav*.py`, `MAVExplorer.py`, `magfit*.py`, … | Installed by `pymavlink`/`MAVProxy` (pip) — not ours |
| `~/bin/claude-tmux.sh` | Personal session helper with a fixed resume id; the `claude()` wrapper in `~/.bashrc` replaces it |
| `~/bin/post_reboot_check.sh` | One-off check for the 2026-07-26 reboot (Wi-Fi overlay); done |
| `System_files/home/roz/mavlink.sh` | ⛔ **Obsolete** — starts the XRCE agent on `ttyAMA0` @ 115200, which is now the MAVLink port. Never run it |

## 3. ESC / VESC tools — `bldc_can/`

Read `bldc_can/README.md` (§5: the brick derivation) before any firmware work, and `MOTOR_MAP.md`
(10 = FR · 11 = FL · 12 = RR · 13 = RL). ESC USB ports appear as `/dev/ttyACM0-3` in no fixed
order — tools that write take `--expect-id` / `--expect` and refuse the wrong wheel.

**Current — over each ESC's own USB port**

| Tool | Class | What it does · how to run |
|---|---|---|
| `diag/read_values.py` | 🟢 READ | `COMM_GET_VALUES` from each VESC: `v_in`, rpm, currents, temps. 🔑 `v_in` tells "board on USB 5 V, pack off" from "pack on" |
| `diag/check_ours.py` | 🟢 READ | Compares the ESC on USB against `ours.json` (the golden config), reports deviations only. `--expect FL` |
| `diag/backup_live_configs.py` | 🟢 READ | Reads mcconf + appconf off every ESC and saves them with a label → `configs_live/` |
| `diag/config_audit.py` | 🟢 READ | Four-way audit, wheel vs wheel and vs baseline, from a backup label |
| `catalog_configs.py` | 🟢 READ | Catalogues the reference XMLs in `configs_from_repo/` |
| `tune_esc.py` | 🟠 ESC | Applies the agreed speed-loop tuning to one ESC, idempotent; `--dry-run` changes nothing |
| `diag/set_mcconf_field.py` | 🟠 ESC | Sets one mcconf field on one ESC (`--expect-id N`), with readback |
| `diag/timeout_watch.py` | 🟢 READ | ESC time-out recorder over USB + `esc_status`, `record` / `judge`; tests in `test_timeout_watch.py`. **Not used on drives:** the operator decided 2026-12-26 on no CAN interruption test; ESCs are watched over CAN (`/fmu/out/esc_status`), USB is for settings and firmware only |
| `diag/set_appconf_field.py` | 🟠 ESC | Sets appconf field(s) on one ESC (`--expect-id N`), with readback |
| `diag/spin_one_wheel.py` | 🔴 MOTION | Spins one VESC over its own USB (FC not involved) — maps CAN address → corner. Wheels up |
| `diag/hold_test_log.py` | 🔴 MOTION | Commands a constant low RPM on one wheel while the operator holds and releases the tyre; logs at ~50 Hz |

**Current — PX4 side, over DDS / MAVLink**

| Tool | Class | What it does |
|---|---|---|
| `diag/fc_reboot.py` | 🟠 FC | Reboots the FC over DDS (`VehicleCommand` 246); refuses if armed. The recovery when MAVLink is wedged |
| `diag/param_save.py` | 🟠 FC | Commits PX4 RAM parameters to flash (`set_param.py` writes are RAM-only) |
| `diag/set_param_int.py` | 🟠 FC | Sets an INT32 PX4 parameter with readback (`ros2_ws/tools/set_param.py` sends REAL32, which PX4 refuses for INT32) |

**Recorders and analysers (read-only, DDS)**

| Tool | What it does |
|---|---|
| `diag/step_response_record.py` → `step_response_analyse.py`, `step_response_plot.py` | Throttle-step response: commanded vs achieved wheel speed; dead time / torque limit / PID |
| `diag/response_curve_compare.py` | RC input → response curve across runs (current vs RPM mode) |
| `diag/brake_run_record.py` → `brake_run_analyse.py` | Stop run with vehicle-side evidence (loaded or not, from `esc_current`) |
| `diag/brake_fullrate.py` | Records every `esc_status` message (~98 Hz) for stop transients |
| `diag/stop_analyse.py` | Stop time and distance after stick release, from a recorder CSV |
| `diag/min_erpm_compare.py` | Compares `s_pid_min_erpm` settings from bench runs |
| `diag/stick_log.py` | RC stick + arming state on the wall clock, to pair with `hold_test_log.py` |

**Needs the dropped CAN-HAT (`can0`) — kept for reference, will not run on the current box**

| Tool | Class | Note |
|---|---|---|
| `flash.py` | 🟠 ESC | Flash one VESC over DroneCAN. 🔴 `60_mk5.bin` over DroneCAN = brick — read `README.md` §5 |
| `scan.py`, `backup_params.py` | 🟢 READ | List DroneCAN nodes / read the 8 DroneCAN-exposed params |
| `bringup.sh`, `setup.sh` | 🟡 HOST | Bring up `can0` on the MCP2515 HAT / create the tools' venv |

**Archived — `bldc_can/diag/archive/`**

| Tool | Why |
|---|---|
| `int_probe.py`, `spi_probe.py`, `wrb_probe.py` | MCP2515 CAN-HAT bring-up probes — the HAT was dropped |
| `restore_rr_hall.py` (09-14), `restore_fl_identity.py` (10-20) | One-off repairs, done. ⚠️ They write ESC config — never re-run blindly |
| `brake_test_record.py`, `brake_test_analyse.py` | Superseded by `brake_run_*`; the RC brake firmware was removed 10-24 |

## 4. Relay — `relay/`

| Tool | Class | What it does |
|---|---|---|
| `relay/relay_bootstrap.sh` | 🟡 HOST (relay) | One-shot installer for a fresh relay station (Pi 4/5): driver, WFB-NG, mavlink-router, configs, services. Secrets (WFB keys, SSH keys, P2P PSK) are supplied separately, never embedded |
