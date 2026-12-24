---
name: project_pi2_mavlink_integration
description: "PLAN (operator 12-24, 'we work it out later'): G-Control/QGC command + control of the 2nd Pi (Nav2, maps, missions, nav commands) over MAVLink instead of the SSH command bus. Waiting on WSL's full list of QGC commands. Phases, message choices, constraints, open questions."
metadata:
  node_type: memory
  type: project
  originSessionId: 57542e30-b94c-4374-ba23-c36a41d55f1e
  modified: 2026-12-24T05:34:47.713Z
---

# 2nd Pi (ROZ-NAV2) into MAVLink: plan (2026-12-24, NOT STARTED)

**Operator, 12-24:** QGC talks only to the companion today. Later, integrate the 2nd Pi through MAVLink.
They asked WSL for the list of ALL QGC command + control, to be moved onto MAVLink. "We will work out
later." ⏳ **Blocked on that list (WSL).** Nothing built.

## Today (what this replaces)
- **Command path:** G-Control → `pxlabs_cli.exe` → SSH relay:2222 → companion → `rover-map` → SSH
  `roz@10.10.10.11` (internal link 1.2 ms). Every rover-map command is a separate SSH call, with JSON
  replies and exit codes 0/1/2/3 (`outbox/2026-12-23_rover_map_contract.md`). See [[reference_gcs_companion_interface]].
- **MAVLink today:** companion `mavlink.router` (`/etc/mavlink-router/main.conf`): FC `ttyAMA0` 921600 ↔
  UDP 127.0.0.1:14550 (WFB → GCS) + TCP 5760. **The 2nd Pi is not on MAVLink at all.**

## Phases
- **P0, classify (needs WSL's list):** sort every G-Control command or stream into one of four classes:
  - (A) **small command + ack**: nav-start/stop/cancel, goto/mission-load, record start/stop, build start/stop, camera switch, reboot.
  - (B) **status stream**: nav-status (⚠️ it is also the **keep-alive**), recorder status, build status.
  - (C) **bulk data**: map PNG/YAML, places/missions JSON, plan-preview paths, `rover-map live` scan (4.3 KB/s).
  - (D) **stays on SSH**: shell, logs, software update, anything rare and large.
- **P1, the 2nd Pi joins the MAVLink network:**
  - Add a `UdpEndpoint` to 10.10.10.11 in the companion router.
  - The 2nd Pi runs a small **MAVLink agent** with its own component id (an onboard-computer compid, distinct from the companion's), heartbeats at 1 Hz.
  - The agent calls the **same backends** as rover-map (the nav manager spool, the places/missions store, the recorder), so the rules live in one place and the safety logic doesn't fork.
- **P2, messages (decide with WSL / Windows Codex, which owns the QGC fork):**
  - (A) `COMMAND_LONG`/`COMMAND_INT` addressed to the 2nd Pi's compid, answered with `COMMAND_ACK` (result + progress). Preferred: a custom dialect `pxlabs.xml` (QGC fork + pymavlink regenerated). Stopgap: `MAV_CMD_USER_*`.
  - (B) a custom status message at 1-2 Hz (stopgap: `NAMED_VALUE_*` + `STATUSTEXT`). The keep-alive could become **the GCS HEARTBEAT** (QGC already sends it at 1 Hz) instead of the nav-status poll lease. ⚠️ Same link-loss semantics: 5 s ⇒ `holding link_lost`.
  - (C) **MAVLink FTP** (QGC has a client), served by the agent, for map, places and mission files. Scan: `OBSTACLE_DISTANCE` (standard, 72 sectors) or custom.
  - 🔴 **Mission protocol only addressed to the 2nd Pi's compid, NEVER the autopilot.** Job 1 (12-21): MAVLink mission/fence/rally to PX4 writes executable state. QGC Plan View targets the autopilot by default, so this needs fork work.
- **P3, migrate one command at a time, SSH kept in parallel:** same reply semantics, so G-Control can switch per command. Order: status first, then the nav commands, then bulk.

## Constraints (from rules already in memory)
- 🔑 **Two links, don't mix them up (operator asked 12-24):** QGC ↔ FC = **MAVLink** (mavlink.router → WFB), unchanged. Companion / 2nd Pi ↔ FC = **DDS**. The 2nd Pi joins the MAVLink network QGC already uses, but only as a GCS-facing component; its FC data stays on DDS.
- **WFB bandwidth** is shared with video ⇒ a byte budget per stream; bulk only on request, never streamed by default.
- [[feedback_use_dds_not_mavlink]]: the agent talks to the **GCS**, never to the FC. No `REQUEST_MESSAGE` bursts or parameter traffic towards PX4 (that once tripped the `autonav_mode` watchdog). FC data on the 2nd Pi keeps coming over DDS.
- [[mavlink_shell_session_exhaustion]]: no shell-over-MAVLink tricks.
- **Security:** SSH is authenticated today; MAVLink is not. Anything that **drives** (nav-start) needs **MAVLink 2 signing** or an equivalent before it moves off SSH. Operator decision.
- Arm and mode stay as they are: RC arms, the companion never arms ([[project_rover_autonav]] start-sequence rule).

## Open questions (operator / WSL)
1. The full command list (P0). 2. Is a custom dialect in the QGC fork OK? 3. Signing: required before any drive command moves? 4. Which command goes first? 5. Does the companion's own SSH command bus (cameras, reboot) move too, or only the 2nd Pi side?
