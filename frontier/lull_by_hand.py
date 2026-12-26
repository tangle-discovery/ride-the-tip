"""The standard's gust pushing a swinging mast, nothing else: how much of the swing is owed to the drop that comes first? -> frontier/lull_by_hand.json
One mass on a spring, damping 8 % (air on the rotor included, assumed), pushed by the shape of the IEC extreme operating gust, 10.5 s. Force follows wind at once."""
import json, numpy as np
from pathlib import Path
T, dt, z = 10.5, .005, .08; t = np.arange(0, 60, dt); s = np.clip(t / T, 0, 1); whole = -.37 * np.sin(3 * np.pi * s) * (1 - np.cos(2 * np.pi * s)); filled = np.where(s < .5, np.maximum(0, whole), whole)
def swing(force, Tn):
    w = 2 * np.pi / Tn; x = v = m = 0.
    for a in force: v += dt * (w * w * (a - x) - 2 * z * w * v); x += dt * v; m = max(m, x)
    return m
rows = [dict(sway_s=Tn, with_drop=round(swing(whole, Tn), 3), without=round(swing(filled, Tn), 3)) for Tn in (1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 5.8, 6.5, 7, 8, 9, 10, 12)]
for r in rows: r['owed_to_the_drop_percent'] = round(100 * (1 - r['without'] / r['with_drop'])); print(r)
Path(__file__).with_suffix('.json').write_text(json.dumps(dict(damping=z, gust_s=T, rows=rows), indent=1))
