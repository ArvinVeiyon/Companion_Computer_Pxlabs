---
name: feedback-symptom-first-model-it
description: Vinoth's reported symptom is the first hypothesis - model it from the settings and logs before suggesting weight, mounting or other hardware causes
metadata:
  type: feedback
---

When Vinoth reports a symptom (e.g. "weak torque at the initial start", "wheel stalls"), treat it as the first hypothesis. Calculate what the live settings should produce (amps, Nm over time), compare with the logs, and run one controlled test BEFORE suggesting weight, chassis, mounting or tyre checks.

**Why:** For over a month (Nov-Dec 2026) the 350 W motor problem was steered to corner weights, mounting and grip. His own read, "it's INITIAL (breakaway) torque", was in the notes from 2026-11-06, and the kp/ki arithmetic that explains the slow start was never done until 12-17. `s_pid_ki` was even tried 11-09 and reverted with no reason recorded. He was justifiably frustrated (2026-12-17).

**How to apply:** Symptom -> model -> one test -> then other causes, each with evidence. Record why every trial setting was kept or reverted. Be honest about limits: ki fixes slow build-up at small stick; a hard-stick stall is the voltage/power limit. Simulator: https://claude.ai/artifact/HrZy7Ent1D93CpRayK3Q8L (fits RL hold tests within ~0.5 A; grip/weight/load share are guesses).
