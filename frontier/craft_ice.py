#!/usr/bin/env python3
"""Row turn-it-and-it-sheds: does the blade's own weight, turning slowly, stretch the front edge enough to crack and peel a skin of ice?   usage: python frontier/craft_ice.py
Prediction: old-joints.md. Loads: weight by hand from the published mass (any speed), and the coupled model at work (craft_ice.mjs -> craft_ice_moments.json). Sections: analysis/blade/section.py.
Ice: 12.7 mm thick as Putnam saw. It cracks at 0.82 MPa (-4 C) to 1.17 MPa (-12 C and colder) and lets go in shear at 0.07 (-5 C) to 0.26 MPa (-20 C): read off fig. 4 of arXiv 2108.05230. Stiffness 9 GPa for clear ice: assumed, textbook; 3 GPa stands for white rime, a guess."""
import sys, json; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent / 'analysis/blade'), str(H.parent / 'analysis')]
import numpy as np; from section import section, outline; from common import reference
HI, RHO, CRACK, HOLD, HUB = .0127, 917., (.82e6, 1.17e6), (.07e6, .26e6), 3.97; E_ICE = dict(clear=9e9, white=3e9)
eta = np.r_[.02, .1, np.arange(.2, .91, .1), .95, .97, .985]; Z = section(.5)['r'] / .5; S = [section(e) for e in eta]; r = eta * Z
x = np.linspace(0, 1, 2001); EL = np.array(reference()['elastic']['rows']); m = np.interp(x, EL[:, 0], EL[:, 3])
def weight(e): k = x >= e; return 9.81 * np.trapezoid(m[k] * (x[k] - e), x[k]) * Z**2             # N m, blade level, about the cut at e
def pull(e, w): k = x >= e; return w**2 * np.trapezoid(m[k] * (x[k] * Z + HUB), x[k]) * Z           # N, spin
def edge(s, Mz_edge, M_flap=0., N=0.):
    """stretch at the foremost point of the section; bending about both axes together, tension at the elastic centre"""
    P = outline(s['eta']); i = P[:, 1].argmin(); X, Y = P[i] - s['ec']; A = np.array([[s['EIflap'], s['EIfe']], [s['EIfe'], s['EIedge']]]); c = np.linalg.solve(A, [M_flap, Mz_edge]); return c[0] * X + c[1] * Y + N / s['EA']
rows = []
for e, s in zip(eta, S):
    t = np.deg2rad(s['twist']); M = weight(e); a = abs(edge(s, M * np.cos(t), M * np.sin(t))); rows.append(dict(eta=float(e), r_m=float(e * Z), chord=s['chord'], weight_moment_MNm=M / 1e6, swing_microstrain=a * 1e6, spin_microstrain=pull(e, .79) / s['EA'] * 1e6))
sw = np.array([q['swing_microstrain'] for q in rows]); mom = json.loads((H / 'craft_ice_moments.json').read_text()) if (H / 'craft_ice_moments.json').exists() else None
def reach(limit): b = sw >= limit * 1e6; return float(eta[b].max()) if b.any() else 0.                 # outermost station where the weight alone does it
lam = np.sqrt(3 / (2 * 1.3)); out = dict(ice=dict(thickness_m=HI, crack_MPa=[c / 1e6 for c in CRACK], hold_MPa=[c / 1e6 for c in HOLD]), rows=rows, limits={}, peak_swing=float(sw.max()), peak_at_eta=float(eta[sw.argmax()]))
# peel at a crack: ice of thickness h on a stiff base passes its pull E eps h back over a length ~ h; largest shear = 1.07 E eps (shear lag, a third of the ice's own shear give)
for k, E in E_ICE.items():
    for i, w in enumerate(('warm', 'cold')): out['limits'][f'{k}, {w}'] = dict(cracks_at=CRACK[i] / E * 1e6, cracks_out_to_eta=reach(CRACK[i] / E), peels_at=HOLD[i] / (lam * E) * 1e6, peels_out_to_eta=reach(HOLD[i] / (lam * E)), sticky_1MPa_peels_at=1e6 / (lam * E) * 1e6)
L = r[-1] + HUB; out['spin'] = dict(ours_tip_kPa=RHO * HI * .79**2 * L / 1e3, putnam_tip_kPa=RHO * HI * (28.7 * np.pi / 30)**2 * 26.7 / 1e3, needed_kPa=[h / 1e3 for h in HOLD])
band = .5; k = (x > 2 / 3); out['unbalance'] = dict(ice_kg=float(RHO * HI * band * Z / 3), force_kN=float(RHO * HI * band * np.trapezoid(x[k] * Z + HUB, x[k]) * Z * .79**2 / 1e3))
if mom:
    out['at_work'] = []
    for c in mom['cases']:
        q = []
        for a, f, g in zip(mom['eta'], c['flap'], c['edge']): s = section(a); u, v = edge(s, 1.), edge(s, 0., 1.); e = u * np.array(g) + v * np.array(f); q.append(float((e.max() - e.min()) / 2 * 1e6))
        out['at_work'].append(dict(U=c['U'], rpm=c['omega'] * 30 / np.pi, eta=mom['eta'], half_swing_microstrain=q))
# hand check at mid blade: the moment of the outer half as one lump, and the section as two strips
s = section(.5); k = x >= .5; W = np.trapezoid(m[k], x[k]) * Z * 9.81; cg = np.trapezoid(m[k] * x[k], x[k]) / np.trapezoid(m[k], x[k]) - .5; yl = -(outline(.5)[:, 1].min() - s['ec'][1]); out['hand'] = dict(eta=.5, moment_MNm=float(W * cg * Z / 1e6), microstrain=float(W * cg * Z * yl / np.interp(.5, EL[:, 0], EL[:, 5]) * 1e6))
(H / 'craft_ice.json').write_text(json.dumps(out, indent=1, default=lambda v: round(float(v), 4)))
for q in rows: print(' '.join(f'{k} {v:.4g}' for k, v in q.items()))
print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=0, default=float))
