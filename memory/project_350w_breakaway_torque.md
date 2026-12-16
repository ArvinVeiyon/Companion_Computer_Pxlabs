---
name: 350w_breakaway_torque
description: "350 W hub motors give weak/NO push from rest while the ESC shows ~20 A — the 12-13 field-log analysis, the 250 W comparison, what is proven (voltage-limited stall), what is ruled out, and the open Hall suspicion. Handoff written 12-17."
metadata:
  node_type: memory
  type: project
  originSessionId: 15df6192-e889-4a87-9cbd-02af2a708b1c
  modified: 2026-12-16T18:48:13.003Z
---

**Handoff (self-contained, for web/Desktop Claude): `~/pxlabs_docs/HANDOFF_2026-12-17_350W_initial_torque.md`.** Builds on [[esc_config_audit]] (11-05…11-11 entries) and [[esc_golden_config]].

**Operator symptom (12-17):** holding a tyre by hand, a LIGHT grip stops it; ESC shows ≥ 20 A but the push feels weak; **sometimes NO push at all at the start.** 250 W set "worked well indoor AND outdoor".

✅ **PROVEN:**
- **Stall is VOLTAGE-LIMITED:** 11-09 ESC logs (`bldc_can/evidence/hold_test_*`) — ⚠️ **ALL NINE ARE `--listen` (set_erpm empty) = recorded WHILE DRIVING BY RC: the 0-rpm rows are PIVOT STALLS ON THE FLOOR, NOT HAND HOLDS; a commanded hold test was NEVER run** — stalled wheel at **duty 0.95, ~18-20 A**, R_eff (duty·V/√3)/I ≈ 0.59-0.64 Ω vs detected 0.42-0.56, never 25 A ⇒ ⛔ **raising `l_current_max` does NOTHING** (I wrongly recommended 30-35 A on 12-17 before re-reading 11-11 — check the hold-test CSVs FIRST).
- **12-13 field log 660** (outdoor, Manual): straight driving **1-5 A/wheel**, all wheels equal, GPS speed = wheel speed (`erpm_to_ms` 0.0039 confirmed by GPS ≈ 3.9 m/s per 1000 rpm). Pivots: 13-23 A median, peaks 25 A; **FR+RL stuck at 0 rpm on 21-25 A** while same-side partner spins free on 1-9 A (26 episodes); LEFT pivots load FR+RL, RIGHT more even.
- **250 W 09-26 (logs 351-354): same currents at the same steering**, gentler pivots (0.2-0.5 vs 0.4-1.0); FL light in left pivots then too.
- ≈ **14.4 electrical rev per wheel rev** (GPS) ⇒ gear question irrelevant to torque/amp.

⛔ **RULED OUT by operator:** overheating/demag (350 W barely used) · weight imbalance (wheels checked balanced). ⛔ Not direction-finding: Hall mode (`foc_sensor_mode` 2) — BUT ⚠️ **`id≈0` is in the ESC's OWN frame and does NOT prove the hall angle right** (I overclaimed once).

⏭ **OPEN, ranked:** (1) **Hall angle/signal at standstill** — position-dependent weak/zero push fits "sometimes none"; ⚠️ **MTPA = 1 (ON) since 11-09 17:08**, not off (my handoff said 0; Desktop Claude caught it). Field log: **`esc_power` = 0 always ⇒ DUTY NOT LOGGED by PX4**, `esc_rpm` = ERPM/7; during stalls **body yaw ≈ 0** and the same-side partner SLIPS (260-770 rpm, 1-17 A); **no 'command but no current' episode ≥ 0.3 s** in log 660. (2) real Nm/A below the flux numbers (350 W λ ≈ 0.016 vs 250 W ≈ 0.011 although operator says identical motors ⇒ one detection set is wrong); (3) +0.15 Ω path resistance. **Bench test proposed, NOT run:** free spin 1000 ERPM per wheel · hold at 6 positions at 300 ERPM (`hold_test_log.py`) · luggage-scale Nm/A. Needs operator present + go.
- 🔋 **PACK (operator 12-17): 2 × 6S NMC 20 Ah, 3C each (60 A cont. each, 120 A pair), PARALLEL, from Robu; BMS rating unknown.** Log 660: **source R ≈ 43 mΩ, ALL between cells and power module; PM→each ESC ≈ 0 mΩ**; peak 56.5 A @ 22.09 V; >40 A for 68 s (103 bursts, longest 6.6 s); NO BMS cut-out (ESCs online, no flat-top). 43 mΩ ≈ 2× the ~15-20 mΩ expected for two 3C packs ⇒ ⏭ check per-pack resting V / warmth / parallel joint (one pack carrying it?). Worth only ~5-7 % stall current — not the main cause. ⚠️ PX4 `esc_current` = MOTOR current (exceeds `l_in_current_max` 20); ESC input current NOT logged.
- Field-test extras 12-13: **GPS 3D 16-23 sats, `eph` 2.5-4 m, EKF `cs_gnss_pos` 100 %, local eph ~0.9 m** ⇒ outdoor armed refusal (`COM_POS_FS_EPH` 5) likely gone. **Depth valid 17-35 % at dusk ⇒ reflex `BLOCK (BLIND)` for minutes** (AutoNav only). ULogs: Nav2 Pi `~/ulogs_20261213/`, `~/ulogs_250W/`; FC logs reach the Nav2 Pi over USB `/dev/ttyACM0` — scripts: `codex-work/scripts/fc_ulog/` (README there).
