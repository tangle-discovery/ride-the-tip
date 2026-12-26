#!/usr/bin/env python3
"""A study, nothing of it is drawn: larger rollers in the two main bearings with the published 1.2 m between them. Do they fit between shaft and nose, what must move, what does it weigh, how long does it last?
Prints the table, writes larger_rollers.png (half sections, drawn and studied) and results_larger_rollers.json. Rules of the sketch (ours): 60 mm of ring over and 40 under the raceway where it is thinnest, 25 mm beside a
roller for the cage, 10 mm of ring beyond it."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np; import bearings as B; from common import *; from common.loads import Loads
C1, C2 = 4970., 6170.; RHO = 7.85e-9; TOP, UNDER, CAGE, LIP, GAP = 60., 40., 25., 10., .15; CROWN = 9000.                       # stations of both bearings, mm behind the hub centre; tonnes per mm^3
def ring_mass(p):
    """mass of an outline (s, r) turned round the axis, by Pappus"""
    p = np.asarray(p); s, r = p.T; s2, r2 = np.roll(s, -1), np.roll(r, -1); return abs(np.sum((r**2 + r * r2 + r2**2) * (s2 - s))) * np.pi / 3 * RHO
def pair(D, L1, L2, dp, al, Z=None, bore=None, od=None, w1=None, w2=None):
    """both bearings in one bore of the shaft and on one nose; mm, degrees"""
    a = np.radians(al); pr = dp / 2; Z = Z or int(np.pi * dp / (D * 1.2)); x2 = pr * np.tan(a)
    front = pr + D / 2 + GAP, lambda z: pr + D / 2 + GAP - z * z / 2 / CROWN; Rs = np.hypot(x2 + D / 2 * np.sin(a), pr + D / 2 * np.cos(a)) + GAP; sph = lambda z: np.sqrt(Rs**2 - z * z); cone = lambda z: pr - (abs(z) - x2) * np.tan(a) - (D / 2 + GAP) / np.cos(a)
    h2 = x2 + L2 / 2 * np.cos(a) + D / 2 * np.sin(a); W1 = w1 or L1 + 2 * (CAGE + LIP); W2 = w2 or 2 * (h2 + CAGE + LIP); between_rows = 2 * (x2 - L2 / 2 * np.cos(a) - D / 2 * np.sin(a))
    od = od or np.ceil((max(Rs, front[0]) + TOP) / 5) * 5; bore = bore or np.floor((min(cone(W2 / 2), pr - D / 2 - L1**2 / 8 / CROWN) - UNDER) / 5) * 5; z1, z2 = np.linspace(-W1 / 2, W1 / 2, 25), np.linspace(-W2 / 2, W2 / 2, 41)
    S = dict(front_outer=[(C1 - W1 / 2, od), *[(C1 + z, front[1](z)) for z in z1], (C1 + W1 / 2, od)], front_inner=[(C1 - W1 / 2, bore), *[(C1 + z, pr - D / 2 - GAP + z * z / 2 / CROWN) for z in z1], (C1 + W1 / 2, bore)],
             rear_outer=[(C2 - W2 / 2, od), *[(C2 + z, sph(z)) for z in z2], (C2 + W2 / 2, od)], rear_inner=[(C2 - W2 / 2, bore), *[(C2 + z, cone(z)) for z in z2 if abs(z) > x2 / 3], (C2 + W2 / 2, bore)])
    box = lambda c, r, L, t: [(c + u * np.cos(t) + v * np.sin(t), r - u * np.sin(t) + v * np.cos(t)) for u, v in ((-L / 2, -D / 2), (L / 2, -D / 2), (L / 2, D / 2), (-L / 2, D / 2))]
    rol = [box(C1, pr, L1, 0), box(C2 + x2, pr, L2, a), box(C2 - x2, pr, L2, -a)]; m = {k: ring_mass(v) for k, v in S.items()}; m['front_rollers'], m['rear_rollers'] = (n * Z * np.pi / 4 * D**2 * L * RHO for n, L in ((1, L1), (2, L2)))
    return dict(D=D, L1=L1, L2=L2, dp=dp, al=al, Z=Z, x2=x2, W1=W1, W2=W2, bore=bore, od=od, rows_gap=between_rows, gap=C2 - W2 / 2 - C1 - W1 / 2, end=C2 + W2 / 2, start=C1 - W1 / 2, sections=S, rollers=rol, mass=m, total=sum(m.values()))
def life(g, W, Lo):
    B.W.clear(); B.W.update(W); f = dict(B.CARB, D=g['D'] / 1e3, L=g['L1'] / 1e3, Z=g['Z'], Dpw=g['dp'] / 1e3); r = dict(B.SRB, D=g['D'] / 1e3, L=g['L2'] / 1e3, Z=g['Z'], Dpw=g['dp'] / 1e3, alpha=np.radians(g['al'])); C = B.rating(f)[0], B.rating(r)[0]; D = [0., 0.]; up = tot = 0
    for run in Lo.fatigue:
        d = run['d']; F1, F2, Fa, *_ = B.reactions(d['thrust_N'], *B.hub_moments(d)); n = d['omega_rad_s'] / 2 / np.pi * run['hours'] * 3600 / len(F1); up += np.mean(Fa / F2 > 1.5 * np.tan(r['alpha'])) * run['hours']; tot += run['hours']
        for i, P in enumerate((F1, B.Peq(r, F2, Fa))): D[i] += float(np.sum(n * (P / C[i])**(10/3))) / 1e6
    L = [25 / q for q in D]; return dict(C=[c / 1e6 for c in C], life=L, need=[c / 1e6 * (25 / l)**.3 for c, l in zip(C, L)], pair=(L[0]**-1.125 + L[1]**-1.125)**(-1/1.125), one_row=100 * up / tot)
if __name__ == '__main__':
    R = Results('bearings', 'larger_rollers.py'); Lo = Loads(); PUB = dict(B.W); DRAWN = dict(rotor=(440.1e3, 6.08), gen_rotor=(190.6e3, -.25), lss=(71.1e3, -.11))      # weights as drawn on 24 December, before the new weighing (analysis/strength)
    cases = {'drawn': pair(135, 500, 215, 2500, B.BG['beta'], 49, 1100, 1400, 620, 600)}
    for al in (6.9, 10, 12): cases[f'2.9 m, 260 mm, {al:g} deg'] = pair(260, 600, 300, 2900, al)
    for al in (10, 12): cases[f'2.9 m, 260 x 650 and 2 x 350, {al:g} deg'] = pair(260, 650, 350, 2900, al); cases[f'3.1 m, 300 x 700 and 2 x 350, {al:g} deg'] = pair(300, 700, 350, 3100, al)
    print(f'{"":42s} rollers  bore    od  width front rear | between rows, rings | rear end | t | rating | need, years, pair with published weights | the same with drawn weights | one row idle %'); keep = {}
    for k, g in cases.items():
        p, q = life(g, PUB, Lo), life(g, DRAWN, Lo); keep[k] = dict({x: y for x, y in g.items() if x not in ('sections', 'rollers')}, published=p, drawn_weights=q); j = lambda v, n=1: '/'.join(f'{x:.{n}f}' for x in v)
        print(f'{k:42s} {g["Z"]:3d} {2*g["bore"]:7.0f} {2*g["od"]:6.0f} {g["W1"]:6.0f} {g["W2"]:6.0f} | {g["rows_gap"]:5.0f} {g["gap"]:5.0f} | {g["end"]:6.0f} | {g["total"]:5.1f} | {j(p["C"])} | {j(p["need"])}  {j(p["life"])}  {p["pair"]:.1f} | {j(q["need"])}  {j(q["life"])}  {q["pair"]:.1f} | {p["one_row"]:.0f}')
    for k in list(cases)[:3]: print(k, {a: round(b, 1) for a, b in cases[k]['mass'].items()})
    R.data.update(cases=keep); R.save()
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; ks = ['drawn', '2.9 m, 260 mm, 10 deg', '2.9 m, 260 mm, 12 deg']; fg, ax = plt.subplots(3, 1, figsize=(11, 13), sharex=True)
    for x, k in zip(ax, ks):
        g = cases[k]
        for n, s in g['sections'].items(): x.fill(*zip(*s), color='#9fb2c6' if 'outer' in n else '#c9b79a', ec='#333', lw=.8)
        for s in g['rollers']: x.fill(*zip(*s), color='#e9ecef', ec='#333', lw=.8)
        for s0, s1, r0, r1, t, c in ((4320, 6485, 1400, 1600, 'shaft as drawn', '#3366aa'), (4565, 6880, 1000, 1100, 'nose as drawn', '#886622'), (6486, 6616, 1195, 1600, 'end cover', '#3366aa'), (6680, 6760, 1100, 1800, 'stator disc', '#227744'), (6170, 6680, 1650, 1690, 'stator tube', '#227744'), (4575, 4660, 1100, 1190, 'locknut', '#886622')): x.plot([s0, s1, s1, s0, s0], [r0, r0, r1, r1, r0], '--', color=c, lw=1); x.text(s0 + 6, r1 + 8, t, fontsize=7, color=c)
        x.set_title(f'{k}: bore {2*g["bore"]:.0f}, outside {2*g["od"]:.0f}, widths {g["W1"]:.0f} and {g["W2"]:.0f}, {g["total"]:.1f} t', fontsize=10); x.set_aspect('equal'); x.set_ylabel('radius, mm'); x.set_ylim(980, 1900); x.set_xlim(4300, 6900)
    ax[-1].set_xlabel('mm behind the hub centre; dashed: neighbours as they are drawn today'); fg.tight_layout(); fg.savefig(Path(__file__).with_name('larger_rollers.png'), dpi=110)
