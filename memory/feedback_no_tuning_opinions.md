---
name: no_tuning_opinions
description: "Operator 12-20: no motor-tuning opinions, no guessed causes (e.g. sun), and DON'T diagnose hardware — operator owns hardware and will tell me; my job is software/firmware/config/data"
metadata:
  type: feedback
---

**Report what the logs MEASURE. Don't volunteer opinions about what motor tuning can or can't achieve, and never present a guessed cause as fact.**

**Why:** 12-20, after the outdoor field test I told the operator that tuning had "probably reached its limit" for the 360 and blamed sunlight for the camera reflex going blind. There was no sun at all, and the operator knows the motors/tuning: "stop assuming and do not tell or throw your assumption to me on tuning, i know what it has."

**How to apply:** give the numbers (currents, stall %, duty once logged) and say what they do or don't settle. Before naming a cause like weather, light or heat, ask the operator about conditions. Tuning decisions are the operator's. Related: [[symptom_first]], [[test_before_concluding]].

**Also (operator 12-20, same session): don't default to HARDWARE.** After the operator said the front suspension rod was FIXED, I still ended with "if FR still dips, look at the wheel/rod". The operator: "you always conclude about a hardware issue". Our own records already held a software-side lead I had skipped: the **12-17 bench free-spin surge (wheel IN THE AIR, 0-520 ERPM at a steady 300 ERPM, same at ki 0.004 and 0.01)**. And the field trace shows speed-loop hunting: drive 23 A → overshoot → negative current (brake) → 0 → drive. **How to apply:** for any wheel symptom, list the controller/firmware/config mechanisms from the saved configs (`bldc_can/configs_live/vesc_mcconf_*`) and our records FIRST, weigh them equally with mechanical ones, and once the operator says a part is fixed, don't bring it back. The discriminator that needs no write: **stands + `field_duty.sh` + RC** (stutter in the air = controller).

**Division of work (operator 12-20): "if it is hardware I can inform you, that is why I am here."** The operator owns hardware diagnosis and will TELL me about mechanical state. My job = software / firmware / config / data analysis. Don't diagnose or suggest hardware causes; if the data can't be explained by software, report the measurement and ask.
