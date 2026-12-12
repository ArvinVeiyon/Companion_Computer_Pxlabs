#!/bin/bash
# 20 s idle, 120 s 4-core load, 20 s recovery; samples EXT5V + throttled every 0.5 s
OUT=$1
sample() { # phase
  v=$(vcgencmd pmic_read_adc EXT5V_V | sed 's/.*=//;s/V//'); t=$(vcgencmd get_throttled | cut -d= -f2)
  echo "$(date +%s.%N),$1,$v,$t" >> $OUT; }
echo "ts,phase,ext5v,throttled" > $OUT
end=$((SECONDS+20)); while ((SECONDS<end)); do sample idle; sleep 0.5; done
pids=(); for i in 1 2 3 4; do nice -n 19 python3 -c "while 1: pass" & pids+=($!); done
end=$((SECONDS+120)); while ((SECONDS<end)); do sample load; sleep 0.5; done
kill ${pids[@]}
end=$((SECONDS+20)); while ((SECONDS<end)); do sample recover; sleep 0.5; done
