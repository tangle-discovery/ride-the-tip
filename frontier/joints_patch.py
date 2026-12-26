#!/usr/bin/env python3
"""A stiff repair on the blade, 14.3 m from the root: what does the edge of the patch do to the skin under it?   usage: python frontier/joints_patch.py
Row: the-repair-that-cut-it. Prediction: old-joints.md. Laminate from the published layup (analysis/blade/section.py), bending from analysis/loads through common/loads.py.
Patch: glass of the same kind as the skin, 10 mm thick, 1 m long, on a 0.5 mm glue line. Four ends: blunt, a real taper in 1 mm plies, a perfect 1:20, a perfect 1:100; and a slip of the grinder, 2 mm deep.
Corner of a blunt end: the strain there has no limit on paper, so nothing is read at the point. Every figure is the mean over the first ply, 1 mm deep, the published ply thickness."""
import sys, json; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent / 'analysis/blade'), str(H.parent / 'analysis')]
import numpy as np; from scipy.special import exp1; from scipy.integrate import quad
import section as S; from common.loads import Loads, rainflow
MOM = json.loads((H / 'joints_blade_moments.json').read_text()); K_ = 1; R = MOM['r_m'][K_]; g = S._load(); eta = R / g['zmax']; sec = S.section(eta)
T = {l['name']: S.gv(l['thickness'], eta) * 1e3 for l in g['layers']}; t_in, t_c, t_out = T['Shell_skin_inner'], T['Spar_Cap_PS'], T['Shell_skin']   # mm
TP, LP, TG = 10., 500., .5                                       # patch thickness, half length, glue line (assumed)
# E1 along the blade, E2 across, E3 through the thickness; MPa. Published material table; the carbon's own thickness values are the published ones. Glue Poisson ratio .35 assumed (the table's .49 is that of rubber)
MAT = dict(triax=(28700, 16600, 16700, .5, 0., .17, 3490), carbon=(114500, 8390, 8390, .27, .27, .27, 5990), uni=(44600, 17000, 16700, .262, .35, .264, 3500), glue=(4560, 4560, 4560, .35, .35, .35, 4560 / 2.7))
def plane(m):
    """stiffness for (exx, eyy, gxy), x along the blade, y through the thickness, no strain across the cap (it is a metre wide)"""
    E1, E2, E3, n12, n13, n23, G13 = MAT[m]
    if m == 'triax': n13 = .3                                    # the table has 0 here, which no laminate has; .3 as analysis/root_joint uses
    C = np.array([[1 / E1, -n12 / E1, -n13 / E1], [-n12 / E1, 1 / E2, -n23 / E2], [-n13 / E1, -n23 / E2, 1 / E3]]); Q = np.linalg.inv(C); return np.array([[Q[0, 0], Q[0, 2], 0], [Q[0, 2], Q[2, 2], 0], [0, 0, G13]])
def ortho_surface(m):
    """an elastic half space pushed along its surface: stress beside the push = c x push / distance; c = 2/pi if it were steel (Lekhnitskii's radial field, integrated here)"""
    D = np.linalg.inv(plane(m)); L = lambda a: D[0, 0] * np.cos(a)**4 + (2 * D[0, 1] + D[2, 2]) * (np.sin(a) * np.cos(a))**2 + D[1, 1] * np.sin(a)**4
    return 1 / (D[0, 0] * quad(lambda a: np.cos(a)**2 / L(a), 0, np.pi)[0])
def by_hand(pm='triax'):
    """shear lag: the patch picks up its load through glue and its own shear within 1/lam of the end; that shear pulls on the skin's surface just outside"""
    Ep, Es, Ec = plane(pm)[0, 0], plane('triax')[0, 0], plane('carbon')[0, 0]; Ap, As = Ep * TP, Es * (t_in + t_out) + Ec * t_c
    k = 1 / (TG / plane('glue')[2, 2] + TP / (3 * plane(pm)[2, 2]) + t_out / (3 * plane('triax')[2, 2])); lam = np.sqrt(k * (1 / Ap + 1 / As)); tau = lam * Ap * As / (As + Ap)       # per unit strain, MPa
    d = .5; f = 1 + ortho_surface('triax') * tau / Es * np.exp(lam * d) * exp1(lam * d); return dict(transfer_mm=1 / lam, glue_shear_per_strain=tau, first_ply=f, stiffer_by=Ap / As)
def fe(end='blunt', slope=0, h=.1, pm='triax', held=True, groove=0., order=3, ply=1.):
    import ngsolve as ng; from netgen.occ import WorkPlane, OCCGeometry, Glue, Rectangle, MoveTo, Ellipse, Axes, X
    ng.SetNumThreads(2); L = LP + (slope * TP if slope else 0) + 600; W = lambda x0, y0, a, b: MoveTo(x0, y0).Rectangle(a, b).Face(); yt = t_in + t_c + t_out
    parts = [(W(0, 0, L, t_in), 'triax'), (W(0, t_in, L, t_c), 'carbon'), (W(0, t_in + t_c, L, t_out), 'triax')]; y1 = yt + TG; tip = LP
    if end == 'blunt': parts += [(W(0, yt, LP, TG), 'glue'), (W(0, y1, LP, TP), pm)]
    elif end == 'none': pass
    elif end == 'taper':                                        # full thickness for 1 m, then run out to nothing: a perfect feather edge
        tip = LP + slope * TP; parts += [(W(0, yt, tip, TG), 'glue'), (MoveTo(0, y1).Line(tip, 0).LineTo(LP, y1 + TP).LineTo(0, y1 + TP).Close().Face(), pm)]
    elif end == 'plies':                                        # the same slope as a man lays it: 1 mm cloths, each shorter than the one below
        n = int(TP / ply); tip = LP + slope * ply * (n - 1); parts += [(W(0, yt, tip, TG), 'glue')]
        w = MoveTo(0, y1).Line(tip, 0)
        for i in range(n): w = w.LineTo(tip - i * slope * ply, y1 + (i + 1) * ply); w = w.LineTo(tip - (i + 1) * slope * ply if i < n - 1 else 0, y1 + (i + 1) * ply)
        parts += [(w.Close().Face(), pm)]
    if groove:                                                  # the edge of a grinding disc just outside the patch: half an ellipse, 10 mm along the blade
        parts[2] = (parts[2][0] - WorkPlane(Axes((tip + 5, yt, 0), n=(0, 0, 1), h=X)).Ellipse(5, groove).Face(), 'triax')
    F = []
    for f, m in parts: f.faces.name = m; F.append(f)
    sh = Glue(F)
    for v in sh.vertices:
        x, y, _ = v.p
        if y > yt - groove - 1e-6 and (abs(x - tip) < 11 or end == 'plies' and y < y1 + 1.01 * ply and x > tip - 2 * slope): v.maxh = h
    for e in sh.edges:
        c = e.center
        if abs(c.y - yt) < 1.5 * TG + groove: e.maxh = 1.2 if end != 'none' else 3
        if groove and abs(c.x - tip - 5) < 5 and c.y < yt - .1 and c.y > yt - groove - .1: e.maxh = max(.2, h)
        if abs(c.x) < 1e-6: e.name = 'mid'
        elif abs(c.x - L) < 1e-6: e.name = 'far'
        elif abs(c.y) < 1e-6: e.name = 'inner'
    mesh = ng.Mesh(OCCGeometry(sh, dim=2).GenerateMesh(maxh=12, grading=.25))
    D = ng.CoefficientFunction([ng.CoefficientFunction(tuple(plane(m).ravel()), dims=(3, 3)) for m in mesh.GetMaterials()]); V = ng.VectorH1(mesh, order=order, dirichletx='mid|far', dirichlety='inner' if held else '')
    if not held: V = ng.VectorH1(mesh, order=order, dirichletx='mid')
    u, v = V.TnT(); eps = lambda w: ng.CoefficientFunction((ng.grad(w)[0, 0], ng.grad(w)[1, 1], ng.grad(w)[0, 1] + ng.grad(w)[1, 0]))
    a = ng.BilinearForm(V, symmetric=True); a += ng.InnerProduct(D * eps(u), eps(v)) * ng.dx
    f = ng.LinearForm(V); E0 = 1e-3
    if held: a.Assemble(); f.Assemble(); w = ng.GridFunction(V); w.Set(ng.CoefficientFunction((E0 * L, 0)), definedon=mesh.Boundaries('far'))
    else:                                                       # nothing holds it flat: pulled by the stress of an even stretch, one far corner pinned against floating
        Exx = ng.CoefficientFunction([plane(m)[0, 0] - plane(m)[0, 1]**2 / plane(m)[1, 1] for m in mesh.GetMaterials()]); f += E0 * ng.BoundaryFromVolumeCF(Exx) * v[0] * ng.ds('far'); a += 1e-3 * u[1] * v[1] * ng.ds('far'); a.Assemble(); f.Assemble(); w = ng.GridFunction(V)
    r = f.vec - a.mat * w.vec; w.vec.data += a.mat.Inverse(V.FreeDofs(), 'sparsecholesky') * r
    ex = ng.grad(w)[0, 0]; gp, gw = np.polynomial.legendre.leggauss(8); gp, gw = (gp + 1) / 2, gw / 2
    sig = D * eps(w); far = np.mean([ex(mesh(L - 150, y)) for y in np.linspace(1, yt - 1, 9)])
    def ply_mean(x, top=yt, th=1.): 
        q = (x - tip - 5) / 5; y0 = top - (groove * np.sqrt(1 - q * q) if groove and abs(q) < 1 and top == yt else 0); return float(sum(wi * ex(mesh(x, y0 - 1e-6 - p * th)) for p, wi in zip(gp, gw)))
    xs = np.unique(np.r_[np.arange(tip - 6, tip + 12, .1) + .03, np.linspace(max(50., tip - max(slope, 1) * TP - 30), tip + 60, 300)]); s = np.array([ply_mean(x) for x in xs]) / far; i = s.argmax()
    ci = np.array([ply_mean(x, t_in + t_c) for x in xs[::3]]) / far
    out = dict(end=end, slope=slope, h=h, ply=ply, patch=pm, held=held, groove=groove, elements=mesh.ne, first_ply=float(s[i]), peak_at_mm=float(xs[i] - tip), half_mm=float(ply_mean(xs[i], th=.5) / far), two_mm=float(ply_mean(xs[i], th=2.) / far), carbon_top=float(ci.max()), under_patch=float(ply_mean(60.) / far), far_over_applied=float(far / E0))
    if end != 'none':                                           # glue, mean over the last millimetre, MPa at one thousandth of stretch
        gm = lambda k, n: float(sum(wi * sig(mesh(tip - 1e-4 - p, yt + TG / 2))[k] for p, wi in zip(gp, gw)) / far * 1e-3); out.update(glue_shear=gm(2, 0), glue_peel=gm(1, 0))
    return out
def strains(sign):
    """stretch of the skin over the middle of the pressure-side cap at R, from the root bending of a run. The wind pushes that side, so it is the stretched side."""
    l = next(q for q in g['layers'] if q['name'] == 'Spar_Cap_PS'); mid = .5 * (S.anchor(eta, l['start_nd_arc']) + S.anchor(eta, l['end_nd_arc'])); P = S.outline(eta); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s /= s[-1]
    x, y = [np.interp(mid, s, P[:, i]) - sec['ec'][i] for i in (0, 1)]; A = np.linalg.inv([[sec['EIflap'], sec['EIfe']], [sec['EIfe'], sec['EIedge']]])
    def of(d):
        Mo, Mi = MOM['outOfPlane'][K_] * d['flap1_Nm'], MOM['inPlane'][K_] * d['edge1_Nm']; w = MOM['twist_rad'][K_] + d['pitch1_rad']; F, E = np.cos(w) * Mo + np.sin(w) * Mi, -np.sin(w) * Mo + np.cos(w) * Mi       # to the blade's own directions at R
        k = A @ np.vstack([F, sign * E]); return -(k[0] * x + k[1] * y)
    return of, x, y
ET, EC = 396 / 28700, 448.9 / 28700                                # published strengths over published stiffness of the skin glass; slope 10 published too
def life(Lo, of, K):
    """years the first ply lasts when everything there is K times the plain skin: rainflow, straight Goodman line between the two strengths, Miner. No safety factor."""
    D = 0.
    for r in Lo.fatigue: rg, m, n = rainflow(of(r['d'])); N = (np.maximum(ET + EC - np.abs(2 * K * m - ET + EC), 1e-6) / np.maximum(K * rg, 1e-12))**10; D += np.sum(n / np.maximum(N, .5)) * r['reps']
    return 25 / D
CASES = [dict(end='none'), dict(end='blunt', h=.3), dict(end='blunt', h=.1), dict(end='blunt', h=.05), dict(end='plies', slope=20, h=.2), dict(end='plies', slope=20), dict(end='plies', slope=100), dict(end='taper', slope=20), dict(end='taper', slope=100),
         dict(end='plies', slope=20, ply=.25), dict(end='blunt', held=False), dict(end='plies', slope=20, held=False), dict(end='blunt', pm='uni'), dict(end='blunt', pm='carbon'), dict(end='none', groove=2.), dict(end='none', groove=2., h=.05), dict(end='blunt', groove=2.), dict(end='plies', slope=20, groove=2.), dict(end='plies', slope=100, groove=2.)]
if __name__ == '__main__':
    out = H / 'joints_patch.json'; old = json.loads(out.read_text()) if out.exists() and '--loads-only' in sys.argv else None            # --loads-only: new load series, same patch
    hd = by_hand(); res = old['cases'] if old else []
    for kw in [] if old else CASES: q = fe(**kw); res.append(q); print(json.dumps(q), flush=True)
    Lo = Loads(); of = max((strains(s) for s in (1, -1)), key=lambda q: -life(Lo, q[0], 1.)); fmax = max(float(of[0](r['d']).max()) for r in Lo.runs); L0 = life(Lo, of[0], 1.)   # the sign of the small edgewise part is taken the worse way round
    fine = {}
    for q in res: q.update(life_over_plain=life(Lo, of[0], q['first_ply']) / L0, tenth_power=q['first_ply']**-10)
    a = [of[0](r['d']) for r in Lo.fatigue]; out.write_text(json.dumps(dict(station_m=R, laminate_mm=dict(inner_skin=t_in, carbon=t_c, outer_skin=t_out), patch=dict(thick_mm=TP, long_mm=2 * LP, glue_mm=TG), by_hand=dict(blunt=hd, perfect_taper={k: 1 + ortho_surface('triax') * plane('triax')[0, 0] / plane('triax')[0, 0] / k * (np.log(k * TP / 1.) + 1) for k in (20, 100)}, surface_push=ortho_surface('triax')),
        plain_skin=dict(largest_stretch=fmax, mean_stretch=float(np.average([x.mean() for x in a], weights=[r['hours'] for r in Lo.fatigue])), life_years_no_safety_factor=L0, cap_place_from_centre_m=of[1:]), loads=Lo.src, cases=res), indent=1, default=float) + '\n')
    print('by hand', hd); print('plain skin: largest stretch', fmax, 'life', L0)
    for q in res: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in q.items() if k in ('end', 'slope', 'h', 'patch', 'held', 'groove', 'ply', 'first_ply', 'half_mm', 'two_mm', 'glue_shear', 'glue_peel', 'life_over_plain', 'tenth_power')})
