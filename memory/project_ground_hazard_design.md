---
name: project-ground-hazard-design
description: 2026-12-12 operator design intent for terrain/hole/uneven-surface detection + path planning — front camera only, REMEMBER seen ground, forward/reverse/360 motion. Thresholds still pending.
metadata:
  type: project
---

**Operator, 2026-12-12:** wants path planning + detection of holes / uneven surface + front obstacles.

- ✅ **No rear/side sensing needed now.** A ledge (cliff) sensor is planned, but not soon.
- ✅ **The design REMEMBERS the ground it has already seen** (previous estimation), because the camera never sees under its own bumper (min depth ~0.31 m) — hazards marked while approaching must persist after they leave the view.
- ✅ Motion = **forward, reverse, and 360° rotation in place when required.**
- Proposed (by me, not yet approved): CPU "ground check" node on ROZ-NAV2 — RANSAC floor plane → 5 cm cells: step / hole (incl. missing floor = hole) / slope / roughness → hazard points into the existing Nav2 costmap. Reverse and rotation only over ground already seen or driven.
- 🔴 **Conflict to settle with the operator:** 360° rotation vs the no-pivot guard in `autonav_mode` `mode.hpp` (11-29, deliberate) and the FR+RL stall when scrubbing (`todos.md` pivot item). ⛔ don't remove the guard on my own.
- ⏳ Waiting on: max step height (cm), max hole depth (cm), max slope (deg), first venue (indoor floor / outdoor yard).

Current gap (measured from config 12-12): costmap marks only 0.12–0.45 m height ⇒ bumps < 12 cm and anything BELOW the floor are invisible. Related: [[project_deployment_architecture]], [[project_rover_autonav]].
