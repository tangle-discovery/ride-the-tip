#!/usr/bin/env python3
"""Row dig-teeth-out-of-line, parts 1 and 3: which way do the two faces of our outer blade point at the trailing edge, and how far off is a flat strip on the lower face?   usage: node frontier/dig_teeth.mjs && python frontier/dig_teeth.py
Prediction: dig-runs.md. Outlines: data/reference.json, sections 43 to 49 (one outline, 21 per cent thick). Down is positive, degrees from the chord. The middle line stands in for the way the air leaves; the real air leaves a little off it, more so at high angles.
Pitch above which bent teeth got louder: air speed / thickness of the slowed air at the edge, within 30 per cent (the earlier rule the paper names). Thickness: flat plate, .37 x / Re^.2, times 1 to 2 because a lifting blade has more on its upper side."""
import json; from pathlib import Path
import numpy as np; H = Path(__file__).resolve().parent; ref = json.loads((H.parent / 'data/reference.json').read_text()); out = dict(edge=[])
for i in (43, 46, 49):
    q = np.array(ref['airfoils'][i])[1:]; k = int(np.argmin(q[:, 0])); lo, up = q[:k + 1][::-1], q[k:]
    for back in (.025, .05, .10):
        s = lambda c: float(-np.degrees(np.arctan2(c[-1, 1] - np.interp(1 - back, c[:, 0], c[:, 1]), back))); a, b = s(lo), s(up); out['edge'].append(dict(section=i, last_pct=100 * back, lower_down_deg=a, upper_down_deg=b, middle_down_deg=(a + b) / 2, strip_on_lower_off_middle_deg=(b - a) / 2)); print(out['edge'][-1])
A = json.loads((H / 'dig_teeth_angle.json').read_text()); out['pitch'] = []
for r in A['rows'][:4]:
    c = float(np.median(A['chord_m'])); Re = r['airSpeed'] * c / 1.48e-5; d = .37 * c / Re**.2; out['pitch'].append(dict(wind=r['wind'], reynolds_million=Re / 1e6, slowed_air_mm=[d * 1e3, 2 * d * 1e3], louder_above_hz=[.7 * r['airSpeed'] / 2 / d, 1.3 * r['airSpeed'] / d])); print(out['pitch'][-1])
(H / 'dig_teeth.json').write_text(json.dumps(out, indent=1))
