---
name: project-ground-hazard-design
description: "2026-12-12 operator design intent for terrain/hole/uneven-surface detection + path planning — front camera only, REMEMBER seen ground, forward/reverse/360 motion. Thresholds still pending."
metadata:
  node_type: memory
  type: project
  originSessionId: aabd428e-0585-4738-9961-02db618460b3
  modified: 2026-12-18T21:05:06.001Z
---

**Operator, 2026-12-12:** wants path planning + detection of holes / uneven surface + front obstacles.

- ✅ **No rear/side sensing needed now.** A ledge (cliff) sensor is planned, but not soon.
- ✅ **The design REMEMBERS the ground it has already seen** (previous estimation), because the camera never sees under its own bumper (min depth ~0.31 m) — hazards marked while approaching must persist after they leave the view.
- ✅ Motion = **forward, reverse, and 360° rotation in place when required.**
- Proposed (by me, not yet approved): CPU "ground check" node on ROZ-NAV2 — RANSAC floor plane → 5 cm cells: step / hole (incl. missing floor = hole) / slope / roughness → hazard points into the existing Nav2 costmap. Reverse and rotation only over ground already seen or driven.
- 🔴 **Conflict to settle with the operator:** 360° rotation vs the no-pivot guard in `autonav_mode` `mode.hpp` (11-29, deliberate) and the FR+RL stall when scrubbing (`todos.md` pivot item). ⛔ don't remove the guard on my own.
- ⏳ Waiting on: max step height (cm), max hole depth (cm), max slope (deg), first venue (indoor floor / outdoor yard).

Current gap (measured from config 12-12): costmap marks only 0.12–0.45 m height ⇒ bumps < 12 cm and anything BELOW the floor are invisible. Related: [[project_deployment_architecture]], [[project_rover_autonav]].

## 📏 MEASURED 2026-12-12, corridor, wall at ~2.3 m — WHERE THE DEPTH CAMERA FIRST SEES THE FLOOR
- Camera z 0.305, x 0.00 in `base_link`; front edge x 0.345 ⇒ camera is 0.345 m BEHIND the front edge.
- 🔴 **Something on the rover at x≈0.32, z 0.22–0.235 (front plate top edge, to be confirmed by the operator) BLOCKS every centre ray below ~−12°.** Nothing returns between −15° and the FOV's own lower edge (~−31°): those rays hit the body inside the 0.31 m min depth.
- ⇒ **floor first seen ~1.2 m from camera (~0.85 m past the front edge), RELIABLE from ~1.65 m (~1.3 m past the edge).** Without the blockage the FOV alone would reach ~0.51 m from camera (~0.17 m past the edge).
- ⇒ low obstacles / holes inside ~1.1 m of the front edge are INVISIBLE; only things above the line camera→plate edge show.
- 🔑 Tilting the camera does NOT fix this (the blocker is fixed relative to the camera); the fixes are to lower/trim the blocker or move the camera forward/up. Script: `/tmp/floor_reach2.py` on ROZ-NAV2 (read-only).

## ✅ OPERATOR DECISION 2026-12-12 (after the measurement)
- ~~**~0.85 m floor blind zone is ACCEPTED.** The camera/plate mount stays as it is ("fixed for a reason"); moving it may come later, ⛔ **not now — don't propose it again unprompted.**~~ 🔄 **SUPERSEDED 2026-12-18: the operator decided to MOVE the camera to the front edge, LEVEL (CAMMOUNT v1.1) → [[camera_front_mount]].** The 12-19 CAD says the 12-12 "blocker at x≈0.32" is most likely the deck lift hole (fan cover below), not the plate edge; v1.1 closes that hole.
- ❌ CORRECTED same day: ground-hazard detection is NOT future — operator wants it NOW with the current camera ("additional future" = additional FEATURE). v0.1 package `ros2_ws/src/ground_hazard` written 12-12 (OccupancyGrid in odom → Nav2 StaticLayer; NOT yet run live, NOT wired into Nav2). Thresholds in its yaml are PROVISIONAL (step/hole 4 cm, slope 12°).
