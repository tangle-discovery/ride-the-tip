#!/usr/bin/env python3
"""Main shaft (cad/drivetrain.py, drawing RWT-201): bending once a turn under weight and wind. Notch factors from an axisymmetric finite element
model of the real outline; rainflow on the load series; three fatigue rules side by side. ALL S-N constants are from memory, see README."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np; from common import *; from common.loads import *; sys.path.append(str(Path(__file__).resolve().parents[1] / 'bearings')); import bearings as BRG
G9, CT = 9.81, np.cos(np.radians(6)); WR, WG = BRG.W['rotor'], BRG.W['gen_rotor']          # hub with blades, generator rotor: kg, metres ahead of the front bearing; one source with the bearings
MB1, F0, F1, S0, END = 4.970, 3.970, 4.170, 4.660, 6.485; RO, RI, RB = 1.5, 1.4, 1.34      # stations from the hub centre: front bearing, flange faces, bearing shoulder, shaft end; outside, seat and front-bore radii
Zw = lambda ro, ri: np.pi / 4 * (ro**4 - ri**4) / ro
SB = BRG.SPAN; W1, W2 = (float(q) for q in BRG.reactions(0, 0, 0)[3:])          # bearing spacing; bearing forces under weight alone
def outline(rf, r1, wall, h, ro, smooth, f0, rings=False):
    """half section of the shaft with its two corners rounded; mesh, bore radius, front-bore radius, angles round a fillet"""
    from ngsolve import Mesh; from netgen.occ import WorkPlane, OCCGeometry
    ri2 = RI - wall; rb = ri2 if smooth else RB - wall; P = ([(f0, ri2)] if smooth else [(f0, rb), (S0, rb), (S0, ri2)]) + [(END, ri2), (END, ro), (F1, ro), (F1, 1.9), (f0, 1.9)]; w = WorkPlane().MoveTo(*P[0]); [w.LineTo(*p) for p in P[1:]]; f = w.Close().Face()
    def fil(sh, px, py, r, sx, sy):                                      # fill an inside corner at (px,py) with radius r; the quadrant of air is (sx, sy)
        sq = WorkPlane().MoveTo(min(px, px + sx * r), min(py, py + sy * r)).Rectangle(r, r).Face(); return sh + (sq - WorkPlane().MoveTo(px + sx * r, py + sy * r).Circle(r).Face())
    f = fil(f, F1, ro, r1, 1, 1); f = fil(f, S0, ri2, rf, 1, -1) if rf and not smooth else f
    if rings:                                                            # bearing outer rings glued into the bore, rollers press on their raceways
        for c0, w0 in ((MB1, .62), (MB1 + SB, .60)):
            a, b = max(c0 - w0 / 2, S0 + .010), c0 + w0 / 2; q = WorkPlane().MoveTo(a, ri2 - .0825).Rectangle(b - a, .0825).Face(); f = f + q
    for e in f.edges:
        c = e.center; 
        if abs(c.x - END) < 1e-6: e.name = 'pull'
        if min(abs(c.x - F1), 9) < r1 * 1.01 and abs(c.y - ro) < r1 * 1.01 and c.y > ro + 1e-4: e.name = 'fil1'; e.maxh = r1 / 6 * h
        if abs(c.x - S0) < rf * 1.01 and abs(c.y - ri2) < rf * 1.01 and c.y < ri2 - 1e-5: e.name = 'fil2'; e.maxh = rf / 5 * h
        if abs(c.x - f0) < 1e-6: e.name = 'hub'
        if abs(c.y - (ri2 - .0825 if rings else ri2)) < 1e-6: e.name = 'bore'
    return Mesh(OCCGeometry(f, dim=2).GenerateMesh(maxh=.04 * h, grading=.25)).Curve(4), ri2, rb, np.linspace(.02, np.pi / 2 - .02, 60)
def kt(rf=.006, r1=.040, wall=0., h=1., held=(1.49, 1.79), ro=RO, smooth=False, f0=F0):
    """axisymmetric model under axial load: at this size bending is near enough even through the wall. Returns skin stress over nominal bending stress at the flange fillet, the bearing shoulder and mid seat"""
    from ngsolve import H1, VectorH1, BilinearForm, LinearForm, GridFunction, Mesh, CF, Grad, dx, ds, x, y, sqrt, Integrate, InnerProduct
    m, ri2, rb, th = outline(rf, r1, wall, h, ro, smooth, f0); V = VectorH1(m, order=4); u, v = V.TnT(); E, nu = 210e9, .3; la, mu = E * nu / (1 + nu) / (1 - 2 * nu), E / 2 / (1 + nu); r = y
    ep = lambda q: CF((Grad(q)[0, 0], Grad(q)[1, 1], q[1] / r, Grad(q)[0, 1] + Grad(q)[1, 0])); sg = lambda e: CF((2 * mu * e[0] + la * (e[0] + e[1] + e[2]), 2 * mu * e[1] + la * (e[0] + e[1] + e[2]), 2 * mu * e[2] + la * (e[0] + e[1] + e[2]), mu * e[3]))
    a = BilinearForm(V); a += InnerProduct(sg(ep(u)), ep(v)) * r * dx; from ngsolve import IfPos; bolt = IfPos(y - held[0], 1, 0) * IfPos(held[1] - y, 1, 0); a += 1e13 * bolt * u[0] * v[0] * r * ds('hub'); a += 1e3 * (u[0] * v[0] + u[1] * v[1]) * dx      # held where the hub studs (3.28 m circle) keep the joint face shut: 150 mm either side, assumed
    F = LinearForm(V); F += v[0] * r * ds('pull'); a.Assemble(); F.Assemble(); g = GridFunction(V); g.vec.data = a.mat.Inverse(V.FreeDofs(), inverse='sparsecholesky') * F.vec; s = sg(ep(g)); I = [s[i] for i in range(4)]; pr = (I[0] + I[1]) / 2 + sqrt(((I[0] - I[1]) / 2)**2 + I[3]**2)
    N = (ro**2 - ri2**2) / 2; A = lambda ro, ri: (ro**2 - ri**2) / 2; at = lambda z_, r_: pr(m(z_, r_))
    s1 = max(at(F1 + r1 - r1 * np.sin(q) * 1.002, ro + r1 - r1 * np.cos(q) * 1.002) for q in th); s2 = max(at(S0 + rf - rf * np.sin(q) * 1.002, ri2 - rf + rf * np.cos(q) * 1.002) for q in th) if not smooth else np.nan
    return s1 * A(ro, rb) / N, s2 * A(ro, ri2) / N, at(MB1, ro - 1e-4) * A(ro, ri2) / N, m.ne
def press(rf=.006, r1=.040, wall=0., h=1., ro=RO, smooth=False, f0=F0, held=(1.49, 1.79), rings=True):
    """the same outline as a solid bent by its own two bearings (first Fourier wave, cos theta): skin stress along each fillet per newton of front
    and of rear bearing force. This sees what kt() cannot: the front bearing pushes on the bore right beside the shoulder.
    rings: outer rings glued in (the least the shaft can feel); without them the rollers press on the bare bore (the most). Returns {site: [(Pa/N front, Pa/N rear), ...]} for one or two candidate points; site 'tube' is the plain skin, inside and out"""
    from ngsolve import H1, VectorH1, BilinearForm, LinearForm, GridFunction, CF, Grad, dx, ds, x, y, IfPos, InnerProduct
    m, ri2, rb, th = outline(rf, r1, wall, h, ro, smooth, f0, rings); V = VectorH1(m, order=4) * H1(m, order=4); (u, t), (v, q) = V.TnT(); E, nu = 210e9, .3; la, mu = E * nu / (1 + nu) / (1 - 2 * nu), E / 2 / (1 + nu); r = y
    ep = lambda u, t: (CF((Grad(u)[1, 1], (u[1] + t) / r, Grad(u)[0, 0])), CF((-u[1] / r + Grad(t)[1] - t / r, Grad(t)[0] - u[0] / r, Grad(u)[1, 0] + Grad(u)[0, 1]))); (e, g), (e2, g2) = ep(u, t), ep(v, q)
    K = BilinearForm(V); K += (2 * mu * InnerProduct(e, e2) + la * (e[0] + e[1] + e[2]) * (e2[0] + e2[1] + e2[2]) + mu * InnerProduct(g, g2)) * r * dx; bolt = IfPos(y - held[0], 1, 0) * IfPos(held[1] - y, 1, 0); K += 1e13 * bolt * (u[0] * v[0] + u[1] * v[1] + t * q) * r * ds('hub'); K.Assemble(); inv = K.mat.Inverse(V.FreeDofs(), inverse='sparsecholesky')
    pts = dict(flange_fillet=[(F1 + r1 - r1 * np.sin(a) * 1.002, ro + r1 - r1 * np.cos(a) * 1.002) for a in th]); pts.update({} if smooth else dict(shoulder=[(S0 + rf - rf * np.sin(a) * 1.002, ri2 - rf + rf * np.cos(a) * 1.002) for a in th])); pts['tube'] = [(z_, ro - 1e-4) for z_ in np.linspace(F1 + r1 + .03, END - .02, 60)] + [(z_, ri2 + 1e-4) for z_ in np.linspace((f0 if smooth else S0) + .03, END - .02, 60) if not rings or z_ < S0 or .32 < z_ - MB1 < SB - .31]; S = {k: [] for k in pts}
    rp = ri2 - .0825 * rings
    for c, w in ((MB1, .50), (MB1 + SB, .43)):
        F = LinearForm(V); F += IfPos(x - c + w / 2, 1, 0) * IfPos(c + w / 2 - x, 1, 0) / (np.pi * rp * w) * v[1] * r * ds('bore', bonus_intorder=8); F.Assemble(); G = GridFunction(V); G.vec.data = inv * F.vec; e, g = ep(*G.components); skin = 2 * mu * (e[0] + e[2]) + 2 * la * (e[0] + e[1] + e[2])      # on a free skin the sum of the two stresses in the section is the one along it
        for k in pts: S[k].append(np.array([skin(m(*p)) for p in pts[k]]))
    out = {}
    for k, (a1, a2) in S.items():                                        # the wind bends the shaft as a pure couple on the two bearings, on top of weight: keep the point worst in either
        out[k] = [(float(a1[j]), float(a2[j])) for j in {int(np.argmax(np.abs(a1 * W1 + a2 * W2))), int(np.argmax(np.abs(a1 - a2)))}]
    return out
def forces(d):
    """front and rear bearing force in fixed directions (vertical, sideways)"""
    My, Mz, az = bend(d, 0.); return (W1 + W2 - My / SB, -Mz / SB), (My / SB, Mz / SB), az
def bend(d, x, dy=0.):
    """bending moment in shaft-fixed directions at a section x metres ahead of the front bearing centre; the generator rotor hangs on the shaft flange, so its weight is in every section used here"""
    az = d['azimuth_rad']; f = [d['flap1_Nm'], d['flap2_Nm'], d['flap3_Nm']]; sc = 1 + 3.97 / 75; My = sum(q * np.cos(az + i * 2 * np.pi / 3) for i, q in enumerate(f)) * sc; Mz = sum(q * np.sin(az + i * 2 * np.pi / 3) for i, q in enumerate(f)) * sc
    Mw = G9 * CT * (WR[0] * (WR[1] - x) + WG[0] * (WG[1] - x)); return My - BRG.STILL * sc - Mw, Mz, az     # STILL, 1.94 MN m nose down: weight of the blades that the series already holds (analysis/strength/still.mjs)
def sn(name):
    """stress range [Pa] and cycles -> damage; constants from memory"""
    def ec(cat, gM=1.35, cut=True):
        sC = cat * 1e6 / gM; sD = sC * .4**(1/3); sL = sD * .05**.2; return lambda r, n: float(np.sum(np.where(r >= sD, n / (5e6 * (sD / np.maximum(r, 1))**3), np.where((r >= sL) | (not cut), n / (5e6 * (sD / np.maximum(r, 1))**5), 0))))
    def dnv(r, n): s = np.maximum(r / 1e6, 1e-6); N1 = 10**(15.117 - 4 * np.log10(s)); return 3 * float(np.sum(n / np.where(N1 < 1e7, N1, 10**(17.146 - 5 * np.log10(s)))))      # B1 in air, design factor 3
    def endur(r, n): sw = .45 * 700e6 * .7 * .9 / 1.35; a = r / 2; N = 2e6 * (sw / np.maximum(a, 1))**5; return float(np.sum(n / np.where(a > sw, N, 2e6 * (sw / np.maximum(a, 1))**9)))    # forging Rm 700 MPa, size 0.7, surface 0.9, factor 1.35, slope 5 then 9
    return dict(EN160=ec(160), EN125=ec(125), DNV_B1=dnv, endurance=endur)[name]
RULES = ('EN160', 'EN125', 'DNV_B1', 'endurance')
def lives(Lo, stress):
    """stress(d) -> skin stress in two fixed directions and the azimuth; the shaft turns through it. Worst of six places round the shaft"""
    top = 0; best = {q: 0. for q in RULES}; dat = [(stress(r['d']), r['reps']) for r in Lo.fatigue]
    for ph in np.arange(0, np.pi, np.pi / 6):
        D = dict.fromkeys(RULES, 0.)
        for (a, b, az), reps in dat:
            rg, _, n = rainflow(a * np.cos(az + ph) + b * np.sin(az + ph)); top = max(top, rg.max())
            for q in RULES: D[q] += sn(q)(rg, n) * reps
        best = {q: max(best[q], D[q]) for q in RULES}
    return {q: YEARS / max(v, 1e-9) for q, v in best.items()}, top
def at_fillet(c):
    def f(d): (a1, b1), (a2, b2), az = forces(d); return c[0] * a1 + c[1] * a2, c[0] * b1 + c[1] * b2, az
    return f
def at_seat(ro, ri): return lambda d: (lambda a, b, az: (a / Zw(ro, ri), b / Zw(ro, ri), az))(*bend(d, 0.))
if __name__ == '__main__':
    R = Results('shaft', 'fatigue.py'); Lo = Loads(); out = {}; nom = dict(flange_fillet=lambda ro, rb, ri: abs(W1 * (MB1 - F1) + W2 * (MB1 + SB - F1)) / Zw(ro, rb), shoulder=lambda ro, rb, ri: abs(W1 * (MB1 - S0) + W2 * (MB1 + SB - S0)) / (Zw(ro, ri) * ro / ri))
    K, Kf = kt(), kt(h=.6); print('pull only, factors on nominal: flange corner, shoulder, seat', K[:3], 'finer', Kf[:3])
    cases = dict(drawn={}, drawn_fine=dict(h=.6), drawn_bare=dict(rings=False), shoulder_R20=dict(rf=.02, rings=False), smooth32=dict(smooth=True, ro=1.6, r1=.15, f0=F1 - .30), smooth32_bare=dict(smooth=True, ro=1.6, r1=.15, f0=F1 - .30, rings=False))
    for nm, q in cases.items():
        ro, wl = q.get('ro', RO), q.get('wall', 0.); ri = RI - wl; rb = ri if q.get('smooth') else RB - wl; P = press(**q); out[nm] = dict(tonnes=np.pi * (ro**2 - ri**2) * (END - F1) * 7.85)
        for site, cs in P.items():
            (l, top), c = min(((lives(Lo, at_fillet(c)), c) for c in cs), key=lambda q: q[0][0]['DNV_B1']); w = abs(c[0] * W1 + c[1] * W2); out[nm][site] = dict(per_newton=c, factor=w / nom.get(site, lambda *_: abs(W2) * SB / Zw(ro, ri))(ro, rb, ri), weight_amp=w, life=l, top_range=top)
        l, top = lives(Lo, at_seat(ro, ri)); out[nm]['seat'] = dict(factor=1., weight_amp=abs(W2) * SB / Zw(ro, ri), life=l, top_range=top)
        for site, v in out[nm].items():
            if site != 'tonnes': print(f'{nm:17s}{site:14s} factor {v["factor"]:.2f} weight +-{v["weight_amp"]/1e6:.0f} MPa, largest swing {v["top_range"]/1e6:.0f} MPa, years', {a: float('%.3g' % b) for a, b in v['life'].items()}, flush=True)
    seeds = {f'{c}.{s}': [lives(L, at_fillet(out[c][s]['per_newton']))[0]['endurance'] for L in Lo.each()] for c, s in (('drawn', 'shoulder'), ('drawn', 'tube'), ('smooth32', 'tube'))}; print('forging curve, by seed', seeds)
    y = lambda v: ', '.join(f'{t} {v["life"][k]:.2g}' for k, t in (('endurance', 'forging curve'), ('DNV_B1', 'DNV B1 with factor 3'), ('EN160', 'Eurocode 160'), ('EN125', 'Eurocode 125'))); mem = 'All fatigue constants from memory. '
    d, n, b = out['drawn'], out['smooth32'], out['drawn_bare']
    R.computed('shoulder', 'Fatigue life of the inside corner (R6) beside the front bearing, as we first drew it', d['shoulder']['life']['endurance'], 'years', was('analysis.shaft.shoulder') + spread(seeds['drawn.shoulder'], '.2g') + f'On the kindest of four curves. Years by curve: {y(d["shoulder"])}. Local stress {d["shoulder"]["factor"]:.1f} times the plain bending figure (finer mesh {out["drawn_fine"]["shoulder"]["factor"]:.1f}, {b["shoulder"]["factor"]:.1f} if the bearing ring lends no stiffness). ' + mem)
    R.computed('wall', 'Fatigue life of the published plain wall, 3.0 m outside and 100 mm thick, under the front bearing', d['tube']['life']['endurance'], 'years', was('analysis.shaft.wall') + spread(seeds['drawn.tube'], '.2g') + f'Forging curve. By curve: {y(d["tube"])}. The bearing bends the thin wall locally to {d["tube"]["factor"]:.1f} times the hand figure M/Z; M/Z alone gives {y(d["seat"])}. ' + mem)
    R.computed('wall_swing', 'Largest swing of stress in that wall in the runs', d['tube']['top_range'], 'Pa', f'hand M/Z {d["seat"]["top_range"]/1e6:.0f} MPa')
    R.computed('wall_new', 'Fatigue life of the shaft we propose: 3.2 m outside, plain bore, R150 at the flange', n['tube']['life']['endurance'], 'years', was('analysis.shaft.wall_new') + spread(seeds['smooth32.tube'], '.2g') + f'Forging curve. By curve: {y(n["tube"])}; flange corner {y(n["flange_fillet"])}. {n["tonnes"]-d["tonnes"]:.0f} t heavier. On plate curves it still falls short of 25 years. ' + mem)
    R.data.update(out=out, pull_only=K, pull_only_fine=Kf, seeds=seeds); R.save()
