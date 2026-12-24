---
name: feedback-automate-not-tape
description: Operator wants mapping and driving automated; don't ask for tape measurements the sensors or recordings can give
metadata:
  type: feedback
---

Operator, 2026-12-25: mapping must be automatic, no manual work; while driving, obstacle detection, collision stop and path planning handle small changes. Asking them to measure with a tape "will be totally manual work".

**Why:** the product is an autonomous rover; a per-site manual survey defeats it.
**How to apply:** first get the number from recordings (`/scan_lidar` + matched poses gave the doorway width, 4 passes, 0.70-0.75 m). Map clean-up belongs in the map build. Ask the operator only for what no sensor sees (e.g. GLASS), and as one tap / yes-no, not a measurement. Related: [[feedback-independent-rulers]]
