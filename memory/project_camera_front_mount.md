---
name: camera_front_mount
description: "12-18/19 operator decision: Gemini 336L moves from rover centre to the FRONT EDGE, LEVEL — Desktop designed CAMMOUNT v1.1; awaiting print/fit + operator tape; then TF + wall check + standoff re-run"
metadata:
  node_type: memory
  type: project
  originSessionId: aabd428e-0585-4738-9961-02db618460b3
  modified: 2026-12-18T21:05:03.204Z
---

**Operator decided 2026-12-18 to move the depth camera forward.** It replaces the 12-12 "0.85 m blind zone ACCEPTED, don't propose moving it" stance in [[ground_hazard_design]]. Reasons: the top plate fills about 35% of every colour frame, and it hides the floor for ~0.85 m past the bumper (potholes/kerbs, outdoor testing).

**Final design = CAMMOUNT v1.1** (Claude Desktop, mailbox `~/pxlabs_docs/inbox/MSG_05_reply…`, `MSG_06_reply…`, **`MSG_07_camera_mount_v1.1_final.md`** = authoritative; my side `outbox/MSG_05` + `MSG_06`). The operator holds `CAMMOUNT_v1.1_20261219.zip` (STEP/STL/2D sheet); it is NOT on the Pi.
- **Lens centre in base_link: x 0.330, y 0, z 0.332 (deck + 65 mm), pitch 0, roll 0, yaw 0.** One-piece PETG base, 8 × M4 into the deck; its floor closes the old lift hole (operator OK). Rain hood with a 5 mm crash frame; camera 39 mm behind the nudge-bar front.
- Ray-traced: 0/7503 rays blocked at 0/5/10/15°. Folded mast 72 mm above the camera. Floor first seen (level) at x 0.897 = 0.53 m past the nudge-bar front.
- **Nudge bar T7 IS FITTED** (operator 12-18); its top front edge (x 0.369) is the real limit (lens x ≥ 0.29 at 10°), not the plate.
- Tilt detents 0/5/10/15° exist for LATER only.

**Why level (my decision; operator "leave it to you"):** `/scan` = `depthimage_to_laserscan`, 40-row band at the image centre (`ros2_ws/launch/depth_to_scan.launch.py`). Tilted 10° down, that band hits the floor at ~1.3 m ⇒ the reflex sees the floor as a wall. **Tilt only after the reflex moves to `/scan_3d`.**

🔴 **Deck height conflict:** operator taped floor → deck top = **0.267 m** (12-18). The config assumes **0.235** (`cam_z` 0.305 = 0.235 + 0.070) ⇒ either the live `cam_z` has been ~32 mm low, or the old 0.235 used a different reference point. Don't change the live TF for this alone; **set `cam_z` from the operator's tape of the new lens.**

⚠️ **USB-C bend ~14 mm radius** (20–25 recommended); port on the camera bottom at y +0.037. I recommended a 90° plug from the start; operator: cable = PENDING. Watch for camera drop-outs on rough ground.

**Lidar D500:** own riser at x 0, scan plane z 0.402 (deck + 135); mast-post shadows ±146°, 6.2° each (mask them). Riser not designed yet (needs D500 body size). **GPS mount position STILL OPEN**: mast crossbar OK, NOT on the deck near x 0.

✅ **2026-12-19 TF LIVE (`a6fe477`, rover-scan restarted on ROZ-NAV2, `/scan` 23.6 Hz):** `(0.331, +0.0475, 0.332)`, pitch **0.0315** (1.81° nose-down vs deck = camera IMU 2.76° vs gravity − PX4 pitch 0.95°), roll 0. Operator: "tilt you take care, rest you take" ⇒ x/z = CAD, NOT taped. 🔑 `camera_link` = depth optical centre = **LEFT IR lens** (driver TF) ⇒ y +0.0475; colour is 24 mm right of it, NOT at the centre opening (told CD, MSG_12). Docs updated in place across 8 files, `11d951f`. ⏭ STILL OWED: `mode.hpp` `kFrontOverhang` 0.337 STALE (~0.038 nominal; reflex stops ~0.30 m early) + footprint rejection → fix/rebuild needs operator go · Nav2 `obstacle_min_range` 0.40 + `cloud_to_scan` self-filters re-derive · wall check (yaw) at a TAPED distance (zero-gap impossible now) · standoff re-run before ANY armed run · 1.8° vs 0° design = CD's ">1.5° lock not seated" flag, operator accepted.

**How to apply / next:** operator prints + fits v1.1 → tapes lens x, z, tilt → I update the camera TF (`depth_to_scan.launch.py` `cam_x`/`cam_z`/`cam_pitch` + every other consumer; grep `cam_z`, `0.305`), re-check the `/scan` band + `range_max` comments, wall check (as G0 09-11), reflex/footprint distances, **standoff re-run before any armed run**. The reflex and `ground_hazard` geometry change with x. Visual summary: https://claude.ai/artifact/4Bjm924J3wdQ9LD3mJMwNH (based on my estimates; v1.1 numbers win).
