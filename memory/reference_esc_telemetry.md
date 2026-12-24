---
name: reference-esc-telemetry
description: "ESC/DroneCAN telemetry on the rover — what esc_status actually means, that esc_rpm is MECHANICAL rpm (÷7 from ERPM), the two brake slots (5 = RC, 6 = software), the UAVCAN_EC scaling, the per-address mode split (13 = RPM, 10/11/12 = CURRENT), and why zero throttle is not braking. Read before diagnosing any ESC, setting uavcan_raw_rpm_max, or quoting a stopping figure."
metadata: 
  node_type: memory
  type: reference
  originSessionId: 3d6fddee-7330-454a-a767-3665b8dfbebf
  modified: 2026-10-24T05:42:26.530Z
---

# ESC / DroneCAN telemetry — how to read it, and what it does NOT mean

Consolidated 2026-09-11 out of four overlong `MEMORY.md` lines. `MEMORY.md` keeps only the
traps; the reasoning lives here. Related: [[project_vesc_can_flashing]], [[rover_odometry]],
`codex-work/rc_configuration.md` §6, `codex-work/archive/px4_vesc_dronecan_implementation.md`.

## 🔴🔴 OPEN FAULT 2026-10-24 — `esc_status` IS SILENT, AND IT IS THE *TELEMETRY* DIRECTION ONLY
> 🆕 **2026-12-24 ~10:45: `/fmu/out/esc_status` measured FLOWING at 25.8 Hz** (direct rclpy subscriber, 6 s, rover idle/disarmed) — the silence was NOT present today. Cause of the 10-24 silence still unknown; re-measure before relying on it (`tools/autonav_stop_test.py` warns when it goes silent).

**0 messages in 30 s** on `/fmu/out/esc_status` while `/fmu/out/vehicle_status_v1` flowed normally
in the same process, same QoS. ⛔ **I first called this "the FC↔ESC CAN path is down" and THAT WAS
WRONG** — the operator corrected it: **the rover drives from RC**, so the FC→ESC *command*
direction works. 🔑🔑 **COMMAND AND STATUS ARE TWO DIRECTIONS ON ONE BUS — NAME WHICH ONE BEFORE
CONCLUDING ANYTHING.** Only ESC→FC status is missing.

**Ruled out as causes:** the topic IS bridged (it appears in `ros2 topic list`, the agent created
its datawriter); the agent is `active`; the subscriber works (`vehicle_status` arrived on it); the
ESCs are **powered and healthy** (24.5-24.8 V, fw V6.06/60_MK5, FETs 39-41 °C, all four answering
on USB); `can_mode` 1 and `can_baud_rate` 3 on all four; `uavcan_raw_mode` 3 on all four after the
10-24 fix. ⚠️ A 30 s watch with "drive now" was inconclusive — **unconfirmed whether the operator
actually drove inside the window.** Re-run that first, it is free.
**Operator's hypothesis, untested: the ESC-side DroneCAN driver itself.** Source IS on this box at
`~/apps/bldc_vesc6_mk5/libcanard/canard_driver.c`. Also unexamined: `can_status_rate_1` 50 /
`can_status_msgs_r1` 1 / `can_status_rate_2` 5 / `can_status_msgs_r2` 0 / `uavcan_status_current_mode`
0 — these are the VESC-native CAN status fields and it is **not established** that they gate the
DroneCAN broadcast.
⛔ **Do NOT spend the one-per-FC-boot `mavlink_shell` on `uavcan status` without asking** —
[[mavlink_shell_session_exhaustion]]. ⛔ can0 on the companion is NOT the route; that integration
is dropped ([[project_vesc_can_flashing]]).
⇒ **Consequence while this lasts: every per-wheel diagnostic that reads `esc_status` is blind**,
including the `esc_online_flags` method below and anything keyed on `esc_rpm`. Use
`diag/read_values.py` over USB as the substitute ruler.

## 🔴 READING `esc_status` — three things that are routinely got wrong

**1. `esc_errorcount` IS NOT A FAULT CODE.** `EscReport.msg` defines it as *"Number of reported
errors by ESC"* — a **cumulative count**. A reading of **51 means 51 accumulated errors, NOT
fault code 51.** Memory asserted the opposite until 2026-09-11; that claim is **withdrawn**.

**2. The fault IDENTITY is `failures`**, a `uint16` **bitmask**, with named bits in the message:
`OVER_CURRENT` · `OVER_VOLTAGE` · `MOTOR_OVER_TEMPERATURE` · `OVER_RPM` · `INCONSISTENT_CMD` ·
`MOTOR_STUCK` · `GENERIC` · motor/ESC temperature warnings. That is the field to read for *what
went wrong*, not `esc_errorcount`.

**3. `EscReport[8] esc` is ALWAYS 8 entries long**, whatever is connected. Only **`esc_count`**
and **`esc_online_flags`** (bit N = ESC N online) say which entries are real. Iterating the array
blind returns zero-filled phantoms that look exactly like a dead ESC.

🔑 `input_rc` / `manual_control_setpoint` / `esc_status` are **all on DDS** ⇒ diagnose ESCs with
**no VESC Tool and no `mavlink_shell`**.

## 🔑 SLOTS 5 AND 6 ARE BRAKES — and they have broken QGC's ESC health (2026-09-11/12)

🔴 **UPDATED 2026-09-12: `esc_count` now reads 6.** Slot 5 (array index 4) is the **RC brake** on
`UAVCAN_EC_FUNC5 = 407` (`RC_AUX1`, pure stick passthrough). Slot 6 (index 5) was added by the
operator the same day as `UAVCAN_EC_FUNC6 = 301` = **`Peripheral_via_Actuator_Set1`**, a
**software-commandable** brake channel so the collision reflex can finally reach the brake — see
[[project_rover_autonav]] 2026-09-12. Measured live after the change: `esc_armed_flags` **63**
(six bits) against `esc_online_flags` **15** (four bits). **Neither brake is ever online**, because
a brake output is not a telemetry-reporting ESC. (Before 09-12 the readings were 5 and 31.)

🔑 **BOTH GO OUT ON THE SAME DroneCAN `RawCommand`.** `esc.cpp:104-123` fills `cmd` from the mixer
then `msg.cmd.resize(min_size)`, where `min_size` is the highest slot with `UAVCAN_EC_FUNCn > 0`.
Five entries before, six now. ⛔ **The VESC firmware must bounds-check `cmd.len` before reading
index 5** — the array is 5 long whenever `FUNC6` is 0.
⏭ **Slot 6 IS INERT until all four ESCs are reflashed** to read index 5 (`canard_driver.c`,
`max(idx4, idx5)`). ⛔ **−1.0 = off, 0.0 ≈ 50% brake**, and the value **latches**.

⇒ **QGC's "ESC 5 not connected" error is EXPECTED, not a fault.**
🔴 **BUT it permanently lights QGC's ESC health, so ⛔ QGC CAN NO LONGER FLAG A REAL DISCONNECT.**
Before the brake, a dropped ESC cleared its bit and QGC named it. Now there is always an error
showing and a genuine failure does not stand out. **Read `esc_online_flags` bit-by-bit over DDS.**
⚠️ This matters most during **G2**, which is exactly when an ESC zero-dropout must be caught.

⛔ **NEVER index `esc[]` by array position.** Key on `esc_address` and drop `timestamp == 0`.
Fixed 2026-09-11 in `tools/l2_test.py` and `tools/yaw_response_log.py`; `wheel_erpm_log.py`,
`odom_scale_measure.py`, `speed_command_test.py`, `s1_kill_test.py`, `t2_straight_goal_test.py`
and `collision_standoff_test.py` already did it correctly.
✅✅ **ADDRESS ↔ CORNER IS VERIFIED — 2026-10-24, each wheel spun ALONE and named by the operator:
`10 = FR · 11 = FL · 12 = RR · 13 = RL`.** Exactly as `MOTOR_MAP.md` and the appconfs said. The
long-standing "never verified against one turning wheel" caveat is **CLOSED**; stop hedging it.
🔑 **HOW, because PX4 cannot do it:** `UAVCAN_EC_FUNC1/3` are both Motor1 and `2/4` both Motor2, so
every FC-side command reaches **two wheels**. One wheel alone needs `COMM_SET_RPM` straight down
that ESC's own USB port — `codex-work/bldc_can/diag/spin_one_wheel.py`, FC entirely out of the
loop, so no arming and no EKF bridge. → [[vesc-tool-cli]]

## 🔑🔑 "ESC 1" / "ESC 2" IN A PX4 MESSAGE NAMES A **SIDE**, NOT A WHEEL — and 3/4 CANNOT EXIST

**Read live off the FC 2026-09-20** (`tools/set_param.py <NAME>`, read-only):

| param | value | meaning |
|---|---|---|
| `UAVCAN_EC_FUNC1` | **101** | **Motor 1** |
| `UAVCAN_EC_FUNC2` | **102** | **Motor 2** |
| `UAVCAN_EC_FUNC3` | **101** | **Motor 1 — again** |
| `UAVCAN_EC_FUNC4` | **102** | **Motor 2 — again** |
| `UAVCAN_EC_FUNC5` | 407 | `RC_AUX1` — RC brake |
| `UAVCAN_EC_FUNC6` | 301 | `Peripheral_via_Actuator_Set1` — software brake |

🔑 **This is correct for a differential drive and must not be "fixed": one command per SIDE,
broadcast to the two wheels on that side.** But it means **PX4 knows only two motors**, so:

- **`ESC 1` = the RIGHT pair = array pos 0 + 2 = addresses 10 + 12.**
- **`ESC 2` = the LEFT pair = array pos 1 + 3 = addresses 11 + 13.**
- ⛔ **`Motor 3` and `Motor 4` DO NOT EXIST ⇒ a PX4 health message can never print 3 or 4.**
  The operator read that as "it shows the wrong ESC number"; the number is right, it is just
  **naming a side**. ⛔ **PX4 CANNOT TELL YOU WHICH WHEEL DIED — only which side.**

🔑 **The exact string is `ESC {1} offline`** — found in `~/apps/fc_firmware/CLEAN_v1.17.0-2.0.0_px4_fmu-v6xrt_default.elf`
(`strings`), so it is a PX4 *event* with a templated argument, not free text to grep for verbatim.
⚠️ **The PX4 SOURCE IS NOT ON THIS MACHINE** (only `.bin`/`.elf`/`.px4`), so the check's loop was
**not** read. The two-motor conclusion rests on the params above **plus** the operator's own
observation that it never prints 3, 4, 5 **or 6** — if it iterated `esc_count` it would name the
two permanently-offline brake slots every time. Strong, but **inferred**; the firmware tree closes it.

### The live layout, measured the same day
```
esc_count 6   esc_online_flags 13 = 0b001101   esc_armed_flags 63
pos0 online addr 10 | pos1 OFFLINE addr 0 ts 0 | pos2 online addr 12 | pos3 online addr 13
```
Node **11 was the one down**, and PX4 would call that **"ESC 2"** because 11 is on the left.
✅ **pos → addr is 0→10, 1→11, 2→12, 3→13 and was IDENTICAL across all 30 messages** — it is each
VESC's own **`uavcan_esc_index`** (see `codex-work/bldc_can/MOTOR_MAP.md`), not arrival order.
⚠️ **That still does NOT verify the corner labels** — it verifies index↔address, not address↔wheel.
🔑 `addr 0 + timestamp 0` is the **powered-off-or-dead-bus** signature; ask before diagnosing CAN.

⇒ **To identify a failed wheel: `esc_online_flags` bit-by-bit, keyed on `esc_address`. Never the
PX4 message, and never QGC.**

## ⛔ `UAVCAN_EC_MIN1..4` = 110 / `MAX1..4` = 8082 ARE DELIBERATE
**Never "tidy" them back to 10/8191.** Sum 8192 ⇒ neutral lands exactly on 4096; **10 is dead
full-reverse.** Set 2026-09-04. ⚠️ Those were **bench only** — stands, unloaded, never driven.

## ⛔⛔ ZERO THROTTLE IS FREE-FLOW COAST, NOT BRAKING
Regenerative drive ⇒ **≈zero torque at standstill**, and **a hand test cannot measure it.**
This is why the standoff guarantee is **speed-bound**: the collision reflex only zeroes the
setpoint, so the rover *coasts*. The threshold fired within **1–6 mm** of its 0.350 m spec every
time; the coast is what ran out of room, and at ~0.9 m/s it **contacted the wall with 0.020 m
left.** Holding brake = `set_handbrake_rel`. ⚠️ `timeout_brake_current` = 2 A on 300 ms command loss.

🔴 **THE REFLEX STILL ONLY ZEROES THE SETPOINT — IT NEVER COMMANDS THE BRAKE.** Wiring it in is
the highest-value unmade change, and **0.69 vs ~0.20 m/s² is the argument for it.**

### The brake itself — MEASURED 2026-09-09, loaded, on the floor
All four wheels, ch3 → AUX1 → `UAVCAN_EC_FUNC5` slot 5 → idx 4: **0.69 m/s², stopping in
0.30–0.50 m from ~0.8 m/s.** Proportional `aux1` confirmed, `RC3_TRIM` 1487.5, `esc_errorcount`
0 under load. ⚠️ **Coast baseline is n=2, so the 3.4× ratio and the "saves 1.4 m" are PROVISIONAL.**
→ `codex-work/bldc_can/evidence/brake_floor_test_20260909.md` (`_bench_` = run 1) ·
procedure `rc_configuration.md` §6.

## 🔑 RULERS — and the comparisons that are invalid
**`esc_current` is the loaded/unloaded discriminator:** ±1 A at rest against −12…+8 A moving.
**`/odom` DRIFTS AT STANDSTILL** (~0.38 m/min at 0 rpm, the camera-gyro term) ⇒ corroborate with
IMU `sensor_combined`; never trust `/odom` alone.

⛔ **The 0.345 m standoff (n=3, tape) and the "~0.30 m coast at 0.9 m/s" are NOT the same kind of
number.** The latter is **distance-before-contact** — it left 0.020 m and **contacted**. It is not
a stopping distance and **must never be compared against a braking figure.**

⚠️ **S1's recorded "<20 ms to wheels zero" is SUSPECT.** Disarm cannot physically stop a rolling
rover in 20 ms; that is very likely the **ESC zero-dropout** reporting 0 rpm while the wheel still
turns. **Re-measure against `esc_current` when S1 is re-run.**

**`/scan` reads SHORT** (scale 0.9845) ⇒ the reflex fires **early**, which is the safe direction.
⚠️ Read `autonav_reference` §5 / §12 / §13 before quoting any of these.

## 🔑🔑 `esc_rpm` IS **MECHANICAL** RPM — THE FACTOR AGAINST ERPM IS **7** (MEASURED 2026-09-12)

⛔ **`uavcan_raw_rpm_max` is ELECTRICAL RPM (`set_pid_speed` takes ERPM); `esc_rpm` on DDS is
MECHANICAL.** The ESC divides by pole pairs = `si_motor_poles`/2 = **7**. Measured twice on addr 13,
at two caps 4.67× apart:

| `uavcan_raw_rpm_max` | predicted ÷7 | measured plateau | n |
|---|---|---|---|
| 300 | 42.9 | **42** (40–43) | ~20 |
| 1400 | 200 | **194** (192–197) | ~25 |
| 8000 | 1143 | **1136** | 672 |
| 9000 | 1286 | **1273** | 729 |

⛔ **DO NOT compute a cap as `target_m_s / 0.0039` and write it to `uavcan_raw_rpm_max`** — that
gives the MECH number; multiply by 7. 🔑 Tracking is 97–99% of setpoint (loop sits just under).
🔑 **Geometry cross-check, NOT a reason to re-open the scale:** the tyre is **6 inch** (0.1524 m,
NOT the `si_wheel_diameter` 0.083 in the mcconf), which predicts 0.0080 m/s per reported rpm vs the
tape-validated 0.0039 — almost exactly 2×. That is the known `si_motor_poles` 14-vs-28 pairing; the
two errors cancel. ⛔ **`erpm_to_ms` 0.0039 STAYS — fixing poles silently halves `/odom`.**

## ✅✅ ALL FOUR ESCs ARE IN RPM MODE AS OF 2026-09-12 — THE TORQUE-MODE ERA IS OVER

⛔⛔ **THE SECTION BELOW IS HISTORY. Do NOT quote "the ESCs run in CURRENT/torque mode" — it was
true until 2026-09-12 and is now FALSE on all four.** Every wheel: `uavcan_raw_mode` 3 ·
`uavcan_raw_rpm_max` 9000 · `s_pid_min_erpm` 200 · `s_pid_ramp_erpms_s` 20000.
✅ **VERIFIED ON STANDS, all four at once:** forward means **985.4 / 982.6 / 986.7 / 983.5** (FR/FL/
RR/RL) — **4 rpm spread, 0.4%** — peaks 1261–1272 against the 1286 cap, 499/499 samples POSITIVE on
every address, reverse −932…−941. 🔑 **Cap = 1265 rpm ≈ 4.93 m/s ≈ 17.8 km/h**, and
**`RO_MAX_THR_SPEED` was set 0.60 → 4.93** to match (RAM write 09-12).
⚠️ **ALL OF IT IS UNLOADED.** Stands cannot show sag, slip or turn scrub. ⏭ the floor run is what
validates commanded-vs-measured.
⚠️ **NEW BEHAVIOUR TO WATCH: four INDEPENDENT speed loops do not share load.** In torque mode the
wheels slipped and shared during a turn; now each one forces its own number ⇒ expect scrub and
higher current in turns. Unverified.
📂 **The live configs are in git:** `PXLABS_BLDC_VESC6_MK5`, branch **`pxlabs-6.06-rover-uavcan_main`**,
`Motor_Config_Bldc/*_12_Sep_Rc.xml` — verified against the files, and the `controller_id` →
`uavcan_esc_index` map is correct (10→0, 12→2, 13→3). ⇒ `configs_live/` in codex-work is SUPERSEDED.

### ⛔ HISTORY — the CURRENT-mode finding, TRUE ONLY BEFORE 2026-09-12

All four `configs_from_repo/vesc_appconf_*.xml` carry **`uavcan_raw_mode = 0` =
`UAVCAN_RAW_MODE_CURRENT`**, and a wheels-up ladder confirmed it behaviourally: **speed was FLAT at
~1505 ERPM from 0.148 stick to full stick**, ~2.0 A throughout. With no load, any torque above
friction accelerates to the same back-EMF ceiling; the stick only changes how fast it gets there.
⚠️ The config value has **never been read off live hardware** (needs USB) — open in `RESUME.md`.

🔑 **CONSEQUENCES, and they are structural:**
- `RO_MAX_THR_SPEED` assumes **throttle ∝ speed**, which is a DUTY-mode property. ⛔ **It cannot be
  calibrated to a single correct value** — in torque mode speed depends on the load/surface.
- ⛔ **A WHEELS-UP TEST CANNOT MEASURE A THROTTLE→SPEED CURVE HERE.** It saturates. Run it loaded.
- **Lower stick is REVERSE, not brake** — which is exactly why a separate brake slot had to exist.

→ full reasoning, numbers and the unresolved ~10× speed-scale conflict: [[project_rover_autonav]]
2026-09-12.


## Index lines moved out of `MEMORY.md` at the 2026-11-15 compaction (verbatim, as they stood)
- 🔴🔴 **10-24 OPEN: `esc_status` 0 msgs/30 s while `vehicle_status_v1` FLOWED ⇒ ESC→FC *TELEMETRY* ONLY — RC DRIVING WORKS, so COMMANDS ARE FINE.** 🔑 **NAME THE DIRECTION BEFORE BLAMING "CAN".** ⇒ `esc_status` rulers BLIND; use `read_values.py`. → `esc_telemetry`
- 🔑🔑 **"ESC 1/2" IN A PX4 MESSAGE NAMES A SIDE, NOT A WHEEL — and 3/4 CAN NEVER APPEAR.** `EC_FUNC1/3`=101=Motor1=**RIGHT** (addr 10+12) · `FUNC2/4`=102=Motor2=**LEFT** (addr 11+13) — correct for a diff drive, ⛔ don't "fix" it. ⇒ **PX4 CANNOT SAY WHICH WHEEL DIED, only which side.** → `esc_telemetry`
- ✅✅ **ODOMETRY: `erpm_to_ms`=0.003900 ⛔ NEVER RE-OPEN THE SCALE.** 🔑🔑 **THE ERROR IS SPEED-DEPENDENT** (dropout under-reads slow, slip over-reads fast, crossover ~0.25 m/s) ⇒ "8.1% over" and "24% under" are ONE curve. 🔑 **QUOTE EVERY ODOM DISTANCE WITH ITS SPEED.** 🔴 `si_motor_poles` is a LINKED PAIR — "fixing" poles SILENTLY HALVES `/odom`. ✅✅ **ADDR 10=FR 11=FL 12=RR 13=RL — ALL FOUR VERIFIED 10-24, each spun ALONE.** → `esc_telemetry`
- 🔑 **`esc_current` = the LOADED/UNLOADED ruler; NEGATIVE current proves the brake engaged.** ✅✅ **09-19 RETRACTION: "`/odom` DRIFTS AT STANDSTILL" IS FALSE** (0 m over 10 s disarmed, once `deadband_erpm` went 40→5). ⚠️ **unchecked ARMED.**
