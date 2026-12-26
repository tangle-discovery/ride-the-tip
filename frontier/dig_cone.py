#!/usr/bin/env python3
"""Row dig-tighter-with-every-push: our tower foot standing on the pile by a cone alone.   usage: python frontier/dig_cone.py
Prediction: dig-runs.md. By hand, thin rings: 10 m wide, tower 39.5 mm over pile 41 mm, slope 1.74 degrees, overlap 10 and 15 m, friction .1 to .5.
squeeze   weight W is carried by the slope and by friction on the whole face:  p = W / (area (sin + mu cos)).  Each ring stretches or shrinks as a hoop, so the tower sinks (stretch + shrink) / slope after it first touches all round.
bending   carried as a couple of side pressures, p1 cos(angle), strongest at both ends of the overlap: p1 = 6 M / (pi R L^2). While p1 is above the squeeze p, one side opens there. 'closed' = the squeeze at which nothing opens. Two bounds:
          no help: friction carries only the weight.   full help: what friction is left over takes bending too, up on one side and down on the other, 4 mu' p R^2 L.
crane     pull to lift it off = friction turned round, less the slope."""
import sys, json; from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent.parent / 'analysis')]
import numpy as np; from common.loads import Loads; E, FY = 2.1e11, 345e6; R, TO, TI, TH = 5., .0395, .041, np.radians(1.74)
G = 9.81; W = 1800e3 * G; L_ = Loads(); M, RUN = L_.extreme(lambda d: np.hypot(d['tower_fa_Nm'], d['tower_ss_Nm']))      # the largest bending at the tower foot in our runs
def give(p): return p * R**2 / E * (1 / TO + 1 / TI)                       # metres of radial closing for a squeeze p
rows = []
for L in (10., 15.):
    A = 2 * np.pi * R * L / np.cos(TH); p1 = 6 * M / (np.pi * R * L**2)
    for mu in (.1, .2, .3, .5):
        p = W / (A * (np.sin(TH) + mu * np.cos(TH))); lo, hi = p, p1 + p
        for _ in range(60): q = .5 * (lo + hi); left = max(0., mu - W / (q * A)); lo, hi = (q, hi) if q * np.pi * R * L**2 / 6 + 4 * left * q * R**2 * L < M else (lo, q)
        o = dict(overlap_m=L, friction=mu, squeeze_MPa=p / 1e6, ring_MPa=p * R / TO / 1e6, sinks_mm=give(p) / np.tan(TH) * 1e3, side_pressure_from_bending_MPa=p1 / 1e6, one_side_opens=bool(hi > p), crane_pull_over_weight=float(1 + (mu * np.cos(TH) - np.sin(TH)) / (mu * np.cos(TH) + np.sin(TH))))
        for nm, c in (('no help', max(p1, p)), ('full help', max(hi, p))): o['closed, ' + nm] = dict(squeeze_MPa=c / 1e6, ring_mean_MPa=c * R / TO / 1e6, ring_worst_side_MPa=(c + min(c, p1)) * R / TO / 1e6, further_sinking_mm=(give(c) - give(p)) / np.tan(TH) * 1e3)
        rows.append(o); print({k: (round(v, 3) if isinstance(v, float) else v if not isinstance(v, dict) else {i: round(float(j), 2) for i, j in v.items()}) for k, v in o.items()})
hold = np.tan(TH); out = dict(weight_MN=W / 1e6, bending_MNm=M / 1e6, bending_from=RUN, loads=L_.src, holds_above_friction=float(hold), rows=rows); print('stays put by itself above friction %.3f' % hold)
Path(__file__).with_name('dig_cone.json').write_text(json.dumps(out, indent=1, default=float))
