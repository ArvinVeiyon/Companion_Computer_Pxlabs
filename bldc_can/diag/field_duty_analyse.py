#!/usr/bin/env python3
"""Classify every stall in a field_duty_log session: voltage-limited, current-limited, or neither.
usage: field_duty_analyse.py DIR [--imax 25] [--dmax 0.95]   (READ-ONLY, reads the CSVs only)
Stall sample = |erpm| < 200 and |i_mot| >= 18 A.
  duty >= 0.9*dmax ........ VOLTAGE ceiling -> more l_current_max does nothing
  |i_mot| >= imax - 1 ..... CURRENT limit   -> l_current_max is what holds it
  both / neither .......... reported as such"""
import argparse, csv, pathlib
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('dir'); ap.add_argument('--imax', type=float, default=25); ap.add_argument('--dmax', type=float, default=0.95)
a = ap.parse_args()
print(f'{"wheel":5s} {"rows":>7s} {"Hz":>4s} {"stall s":>7s} | {"volt %":>6s} {"curr %":>6s} {"both %":>6s} {"neither %":>9s} | '
      f'{"max duty":>8s} {"max i_mot":>9s} {"min v_in":>8s} faults')
for w in ('FR', 'FL', 'RR', 'RL'):
    f = pathlib.Path(a.dir) / f'{w}.csv'
    if not f.exists():
        print(f'{w:5s} missing'); continue
    r = list(csv.DictReader(f.open()))
    if len(r) < 10:
        print(f'{w:5s} {len(r)} rows'); continue
    g = lambda k: np.array([float(x[k]) for x in r])
    t, erpm, duty, im, vin = g('t'), np.abs(g('erpm')), np.abs(g('duty')), np.abs(g('i_mot')), g('v_in')
    dt = np.median(np.diff(t)); st = (erpm < 200) & (im >= 18)
    vl = st & (duty >= 0.9 * a.dmax); cl = st & (im >= a.imax - 1)
    n = max(st.sum(), 1); pct = lambda m: 100 * m.sum() / n
    faults = sorted({x['fault'] for x in r} - {'0'})
    print(f'{w:5s} {len(r):7d} {1/dt:4.0f} {st.sum()*dt:7.1f} | {pct(vl & ~cl):6.0f} {pct(cl & ~vl):6.0f} {pct(vl & cl):6.0f} '
          f'{pct(st & ~vl & ~cl):9.0f} | {duty.max():8.3f} {im.max():9.1f} {vin.min():8.1f} {faults or "-"}')
