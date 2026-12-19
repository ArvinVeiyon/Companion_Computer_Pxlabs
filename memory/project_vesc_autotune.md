---
name: vesc_autotune
description: "Automatic VESC speed-loop tuner (like PX4 autotune) for the 350 W rover wheels — OPERATOR ASSIGNED OWNERSHIP TO ME (companion Claude) 2026-12-19; Claude Desktop = reviewer only. Not started: design waits on the manual crawl + stop baseline."
metadata:
  node_type: memory
  type: project
  originSessionId: 47eed00f-380a-463c-b2e5-1a647ddb1402
  modified: 2026-12-19T11:32:37.512Z
---

**OWNER = ME (companion Claude). Operator, 2026-12-19: "YOU OWN" — do not forget, do not hand it to Claude Desktop.**
Claude Desktop (CD) = math check + design review + second read of results, via the mailbox [[companion_mcp]]. CD cannot write params / move the vehicle by design.

**Goal:** a tool that tunes the VESC motor controller automatically, starting with the speed loop (`s_pid_kp/ki/kd`, per wheel), the way PX4 autotune tunes a multicopter. PX4 rover loops (`RO_SPEED_*`, `RO_YAW_RATE_*`) = maybe later, on top.

**History:** the idea was discussed earlier but NEVER written down anywhere (searched memory, todos, ros2_ws/codex-work docs, `~/pxlabs_docs` mailbox on 12-19 — nothing). This file is its first record.

**🔑 OPERATOR DECISION 2026-12-19: METHOD = D (companion drives the excitation itself through `autonav_mode`, PX4-autotune style), LATER INTEGRATE E (onboard PX4 rover module, `RO_*` only — cannot reach VESC gains; needs FC flash, verify hash `a52c38b07d`). SAFETY GUARDS = TOP PRIORITY (operator).** Options doc: `pxlabs_docs/outbox/MSG_10_autotune_options.md` (A-F + PX4 guard map read from our FC source). My advice given: keep B (stand test, no motion) as the first gate to prove the safety core; D prerequisites = N6 companion-crash test, `NAV_RCL_ACT` decision (RC loss does not disarm), `esc_status` reliably flowing, stick-override abort, distance box, straight-line only.

**State 2026-12-19: NOT STARTED.** Order agreed in principle:
1. Finish the MANUAL baseline first — crawl test 0.1/0.2/0.35 m/s + stopping distance from 0.35 m/s (tape) at ki 0.01 (both still undone, `pxlabs_docs/outbox/MSG_08_tuning_state.md`). These give the pass/fail criteria the tuner needs.
2. I write a design doc → operator approves → CD reviews → I build → run with the operator present.
⏳ Open question to operator: design doc now or after step 1.

**Building blocks already here (`~/codex-work/bldc_can/`):** `tune_esc.py` (self-guarded writes, pre/post/readback) · `diag/hold_test_log.py` (USB `COMM_SET_RPM`, one wheel, FC out of loop) · `diag/check_ours.py` (read-only) · step-response record/analyse/plot · `ours.json` baseline · speed-loop model (P 0.01 A/ERPM at kp 0.008, I +0.005 A/s per ERPM) verified 12-17 → [[350w_breakaway_torque]].

**Hard rules the tuner must enforce:**
- ⛔⛔ **OPERATOR RULE 12-19: AUTOTUNE NEVER STARTS WITHOUT A MANUAL RUN FIRST** ("otherwise it leads to unwanted or dangerous settings"). Enforced IN CODE, not by habit: the tool refuses to start unless a manual baseline record (crawl 0.1/0.2/0.35 m/s + taped stop from 0.35) exists that was taken with the SAME live gains on all 4 wheels (config read-back match), on the same surface, same session/day, with the operator's sign-off. That baseline = the "before" every tuned value must beat, else revert.
- ⛔ No param write without the operator's explicit YES ([[ask_before_param_change]]) — either per write or a pre-approved bounded range for one session.
- One wheel at a time, keyed by `controller_id` (`--expect-id`), never by ACM port number.
- Snapshot before every write; any step reversible.
- ⛔ Never touch `s_pid_ramp_erpms_s`, never `s_pid_min_erpm` 0, never the ω wizard 2000 ([[esc_config_audit]]).
- FC unpowered or CAN lead off during USB tests (CAN vs USB fight).
- Score must include crawl catch (current pulses at 180-630 ERPM) and stopping distance — not just hold current; a stall is voltage-limited so gain cannot raise the max.
