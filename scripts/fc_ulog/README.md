# fc_ulog — fetch and analyse PX4 ULogs over the FC's USB port *(2026-12-17)*

The FC's USB is on the **Nav2 Pi** (`10.10.10.11`, `/dev/ttyACM0`). USB is its own MAVLink instance — it does NOT touch the GCS link.
Copy a script there and run it there (`pymavlink` + `pyulog` are installed on both Pis). 🟢 READ: nothing is written to the FC.

| Script | Does |
|---|---|
| `ulog_list.py [port]` | list FC logs: id, start time (IST), size |
| `ulog_get.py OUTDIR ID ...` | download logs (~1 MB/s) |
| `ulog_summary.py LOG...` | arming/nav_state, GPS fix/sats/eph, EKF, battery, per-ESC rpm/current, warnings |
| `ulog_pivots.py LOG...` | every turn-in-place: direction, per-wheel median/peak current, stalled wheels |
| `ulog_straight.py LOG` | straight segments: per-wheel rpm/current vs GPS speed (odometry check) |
| `ulog_wheel_idle.py LOG` | a wheel at 0 rpm while its same-side partner (same command) turns |

ESC address → wheel: 10 FR · 11 FL · 12 RR · 13 RL. Results 2026-12-13 / 09-26: memory `project_350w_breakaway_torque`, handoff `~/pxlabs_docs/HANDOFF_2026-12-17_350W_initial_torque.md`.
