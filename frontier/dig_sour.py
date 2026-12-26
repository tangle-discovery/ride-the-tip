#!/usr/bin/env python3
"""Row dig-sour-water: what half a millimetre a year off the inside of our pile does to it, what free rusting does to the weld, and where a hole would do no harm.   usage: python frontier/dig_sour.py
Prediction: dig-runs.md. Sections: analysis/support/model.py. Loads, rainflow and the curve for protected steel: as analysis/support/strength.py. Between sea bed and tower foot the bending is drawn as a straight line, which leaves out the waves' push on the way.
Curves from memory of DNV-RP-C203, standard not opened: weld D protected log a 11.764 / 15.606; weld D rusting freely 11.687, one slope of 3; plain steel at a smooth cut edge, C protected 12.192 / 16.320.  Life with design factor 3."""
import sys, json; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent / 'analysis/support'), str(H.parent / 'analysis')]
import numpy as np; from model import *; from common.loads import Loads, rainflow
L = Loads(); CUR = dict(protected=(11.764, 15.606), rusting=(11.687, None), plate=(12.192, 16.320))
def cycles(z):
    """stress-free: bending ranges at height z over 25 years, worst direction at the tower foot"""
    w = np.clip((z + 30) / 45, 0, 1); out = []
    for r in L.fatigue: d = r['d']; x = d['mudline_Nm'] if w == 0 else (1 - w) * d['mudline_Nm'] + w * d['tower_fa_Nm']; rg, _, n = rainflow(x); out.append((rg, n * r['reps']))
    return np.concatenate([a for a, _ in out]), np.concatenate([b for _, b in out])
def Zof(D, t): return np.pi / 32 * (D**4 - (D - 2 * t)**4) / D
def damage(rg, n, D, t, curve, scf=1.):
    a1, a2 = CUR[curve]; s = np.maximum(rg / Zof(D, t) / 1e6 * scf * max(t / .025, 1)**.2, 1e-6); N = 10**(a1 - 3 * np.log10(s))
    if a2: N = np.where(N <= 1e6, N, 10**(a2 - 5 * np.log10(s)))
    return float(np.sum(n / N))
def life(rg, n, D, t0, curve, rate=0.):
    """years until damage times 3 is one, the wall losing `rate` metres a year from inside"""
    d, y = 0., 0.
    while d < 1 and y < 400: t = t0 - rate * (y + .5); d += 3 * damage(rg, n, D, max(t, .005), curve) / 25; y += 1
    return y - (d - 1) / (3 * damage(rg, n, D, max(t, .005), curve) / 25) if d >= 1 else y
out = dict(loads=L.src, wall=[], holes=[]); bed = cycles(-30.); D0, tb, *_ = sec(-30.01)
for nm, z in (('sea bed', -30.01), ('water line', -.01)):
    D, t, *_ = sec(z); rg, n = bed if z < -29 else cycles(z)
    for yr in (0, 10, 25): t1 = t - .0005 * yr; out['wall'].append(dict(where=nm, years=yr, wall_mm=t1 * 1e3, stress_up_pct=100 * (Zof(D, t) / Zof(D, t1) - 1))); print(out['wall'][-1])
    out.setdefault('wear_when_thin', {})[nm] = damage(rg, n, D, t - .0125, 'protected') / damage(rg, n, D, t, 'protected'); print('12.5 mm thinner wears', out['wear_when_thin'][nm], 'times as fast')
    q = {f'{c}, {"thinning" if r else "wall kept"}': life(rg, n, D, t, c, r) for c in ('protected', 'rusting') for r in (0., .0005)}; out['life ' + nm] = q; print(nm, 'weld life, years', {k: round(v, 1) for k, v in q.items()})
ref = damage(*bed, D0, tb, 'protected')
for z in (-30, -20, -10, 0, 5, 10, 14.9): D, t, *_ = sec(z - .01 if z == -30 else z); rg, n = cycles(z); out['holes'].append(dict(height_m=z, wall_mm=t * 1e3, weld_here_over_sea_bed_weld=damage(rg, n, D, t, 'protected') / ref, hole_over_sea_bed_weld=damage(rg, n, D, t, 'plate', 3.) / ref, hole_life_years=25 / 3 / damage(rg, n, D, t, 'plate', 3.))); print({k: round(v, 2) for k, v in out['holes'][-1].items()}, flush=True)
(H / 'dig_sour.json').write_text(json.dumps(out, indent=1))
