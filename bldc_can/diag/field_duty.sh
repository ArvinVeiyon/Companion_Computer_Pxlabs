#!/usr/bin/env bash
# Field ESC duty logger -- the ESC side of a field test, next to the FC ULog.  (2026-12-20)
#
# The FC ULog has esc_status (rpm, current, temp) but NO DUTY. This logs duty, i_mot, iq, i_in,
# v_in and faults from each VESC's own USB at 25 Hz, so a pivot stall can be classed as
# voltage-limited (duty ~0.95) or current-limited (i_mot ~25 A).
#
# Runs on the COMPANION (VESC USB hub 214b:7260). The VESC ports only appear with the PACK ON;
# starting before power-on is fine -- ESCs are picked up when they enumerate.
#   bldc_can/diag/field_duty.sh start [label]   # e.g. start pivots_outdoor
#   bldc_can/diag/field_duty.sh status          # running? rows per wheel? live check
#   bldc_can/diag/field_duty.sh stop
# Output: ~/rover_data/field_duty/<YYYYmmdd_HHMMSS>_<label>/{FR,FL,RR,RL}.csv + log.txt
#
# ⛔ READ-ONLY: never commands a wheel, never touches a config. Detached (setsid), so a dead
#    laptop / dropped SSH does not stop it; it self-stops after 3 h.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$HOME/rover_data/field_duty"
PIDF="$ROOT/.pid"
DIRF="$ROOT/.dir"
mkdir -p "$ROOT"

running() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; }

case "${1:-}" in
  start)
    if running; then echo "already logging -> $(cat "$DIRF")"; exit 1; fi
    out="$ROOT/$(date +%Y%m%d_%H%M%S)_${2:-run}"
    mkdir -p "$out"
    setsid nohup python3 "$HERE/field_duty_log.py" "$out" >"$out/log.txt" 2>&1 < /dev/null &
    echo $! >"$PIDF"; echo "$out" >"$DIRF"
    sleep 6
    if running; then echo "logging -> $out"; else echo "FAILED to start:"; cat "$out/log.txt"; exit 1; fi
    "$0" status
    ;;
  status)
    if running; then echo "RUNNING pid $(cat "$PIDF") -> $(cat "$DIRF")"; else echo "not running (last: $(cat "$DIRF" 2>/dev/null))"; fi
    d="$(cat "$DIRF" 2>/dev/null)"; [ -n "$d" ] || exit 0
    echo "ESC USB ports: $(ls /dev/ttyACM* 2>/dev/null | tr '\n' ' ' || true)"
    for w in FR FL RR RL; do
      f="$d/$w.csv"
      if [ -f "$f" ]; then
        n1=$(wc -l <"$f"); sleep 1; n2=$(wc -l <"$f")
        last=$(tail -1 "$f" | cut -d, -f3-9)
        printf '  %-2s %7d rows  %3d rows/s  last erpm,duty,i_mot,iq,id,i_in,v_in = %s\n' "$w" "$n1" "$((n2-n1))" "$last"
      else
        printf '  %-2s MISSING (ESC not on USB / pack off?)\n' "$w"
      fi
    done
    tail -2 "$d/log.txt"
    ;;
  stop)
    if running; then kill "$(cat "$PIDF")"; sleep 3; fi
    running && { echo "still alive -- kill -9 $(cat "$PIDF")"; exit 1; }
    rm -f "$PIDF"; echo "stopped -> $(cat "$DIRF" 2>/dev/null)"
    d="$(cat "$DIRF" 2>/dev/null)"; [ -n "$d" ] && { tail -1 "$d/log.txt"; du -sh "$d"; }
    ;;
  *) sed -n 2,17p "$0"; exit 1 ;;
esac
