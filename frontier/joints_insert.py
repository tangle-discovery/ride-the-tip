#!/usr/bin/env python3
"""Glued-in root bolts: where along the insert does the glue work, and who carries the load when a stud is gone?   usage: python frontier/joints_insert.py
Row: five-per-cent-after-nine-years. Prediction: old-joints.md. Our root joint is analysis/root_joint/joint_fe.py V2: 200 x M42, insert 68 mm x 620 mm in a 100 mm glass wall.
1 insert   shear lag by hand and an axisymmetric solid model, three deep ends: flat, bored hollow to a thin edge (the 1983 idea), tapered outside (ours).
2 ring     the blade wall as an elastic edge standing on 200 studs and a pressed face that can open; one stud taken out, then three in a row."""
import sys, json; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent / 'analysis/root_joint'), str(H.parent / 'analysis')]
import numpy as np; from scipy.linalg import solve; from joint_fe import V2, props, hand, WALL, PCD, E_ST, RING; from fatigue import cat, GM; from common.loads import Loads, rainflow, sn_damage
P_ = props(V2); RI, LI, RC = V2['insert_od'] / 2, V2['insert_len'], P_['RC']; TG, GG = 1., 4560 / 2.7        # glue 1 mm, stiffness published, Poisson ratio .35: assumed
EZ, ER, GRZ, NU = 28700., 16700., 3490., .3; ZT = .55 * LI; TH = (V2['setback'], V2['setback'] + V2['engage']); RB = V2['d'] / 2; OVER = 5.          # peaks are means over 5 mm of glue
TIP = {'outside taper': 10., 'outside, to a point': 2.}; EDGE = {'bored hollow': 2., 'bored, thin edge': .5}      # mm: radius of steel left at the tip; wall left round the bore
def shape(end, z):
    """outside radius and hole radius of the steel at depth z"""
    f = np.clip((z - ZT) / (LI - ZT), 0, 1); ro = RI - f * (RI - TIP.get(end, RI)); hole = np.where(z < TH[1] + 20, RB, 0. * z)
    if end in EDGE: hole = np.maximum(hole, f * (RI - EDGE[end]))
    return ro, hole
def lag(end, n=4000):
    """Volkersen: two bars, steel and glass, joined by a soft layer = glue + part of the glass; a third of a tube's shear give. The stud pulls along its thread, the glass is held at the deep end."""
    z = (np.arange(n) + .5) * LI / n; dz = LI / n; ro, hole = shape(end, z); As, Al = np.pi * (ro**2 - hole**2), np.pi * (RC**2 - (ro + TG)**2); r = ro + TG
    soft = TG / GG + r / GRZ * (RC**4 / (RC**2 - r**2)**2 * np.log(RC / r) - (3 * RC**2 - r**2) / (4 * (RC**2 - r**2)))      # give of a tube loaded in shear at its bore, mean over its section
    k = 2 * np.pi * r / soft * dz; ks, kl = E_ST * np.maximum(As, 1.) / dz, EZ * Al / dz; K = np.zeros((3, 2 * n)); from scipy.sparse import coo_matrix; from scipy.sparse.linalg import spsolve
    I, J, V = [], [], []; spring = lambda a, b, c: (I.extend([a, b, a, b]), J.extend([a, b, b, a]), V.extend([c, c, -c, -c]))
    for i in range(n):
        spring(2 * i, 2 * i + 1, k[i])
        if i < n - 1: spring(2 * i, 2 * i + 2, 2 / (1 / ks[i] + 1 / ks[i+1])); spring(2 * i + 1, 2 * i + 3, 2 / (1 / kl[i] + 1 / kl[i+1]))
    I.append(2 * n - 1); J.append(2 * n - 1); V.append(2 * kl[-1]); b = np.zeros(2 * n); on = (z > TH[0]) & (z < TH[1]); b[::2][on] = 1. / on.sum(); u = spsolve(coo_matrix((V, (I, J))).tocsc(), -b); q = k * (u[1::2] - u[::2]) / dz
    m = max(1, round(OVER / dz)); tau = np.convolve(q / (2 * np.pi * ro), np.ones(m) / m, 'valid'); mean = 1 / (2 * np.pi * RI * LI); i = np.abs(tau).argmax(); return dict(peak_over_mean=float(abs(tau[i]) / mean), at_mm=float(i * dz + OVER / 2), carried_check=float(q.sum() * dz), steel_over_glass_at_tip=float(E_ST * As[-1] / EZ / Al[-1]), curve=[[round(float(z[j]), 1), round(float(tau[j] / mean), 3)] for j in range(0, len(tau), 80)])
def closed():
    """pocket version of the flat end: peak / mean = lam L x steel / (steel + glass), lam from the same soft layer"""
    r = RI + TG; soft = TG / GG + r / GRZ * (RC**4 / (RC**2 - r**2)**2 * np.log(RC / r) - (3 * RC**2 - r**2) / (4 * (RC**2 - r**2))); As, Al = E_ST * np.pi * RI**2, EZ * np.pi * (RC**2 - r**2); lam = np.sqrt(2 * np.pi * r / soft * (1 / As + 1 / Al)); return dict(reach_mm=1 / lam, peak_over_mean=lam * LI * As / (As + Al), steel_over_glass=As / Al)
def solid(end, h=1., order=2):
    import ngsolve as ng; from netgen.occ import MoveTo, OCCGeometry, Glue; ng.SetNumThreads(2); L = LI + 300; tip = TIP.get(end, RI)
    def poly(p):
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) < 0: p = p[::-1]       # the mesher wants every outline drawn anticlockwise
        w = MoveTo(*p[0])
        for q in p[1:]: w = w.LineTo(*q)
        return w.Close().Face()
    o = [(RI, 0), (RI, ZT), (tip, LI)] if end in TIP else [(RI, 0), (RI, LI)]; zb = TH[1] + 20
    inner = [(RB, 0), (RB, zb), (0, zb)] + ([(0, ZT), (RI - EDGE[end], LI)] if end in EDGE else [(0, LI)]); steel = poly(inner + o[::-1]); gl = poly(o + [(a + TG, b) for a, b in o[::-1]]); g_out = [(a + TG, b) for a, b in o]
    hollow = poly([(0, LI + 2), (tip + TG, LI + 2), (tip + TG, L), (0, L)])        # glass beyond the insert; the end face of the steel is not counted on to hold, so a gap of 2 mm is left there
    lam = poly(g_out + [(tip + TG, L), (RC, L), (RC, 0)]); F = []
    for f, m in ((steel, 'steel'), (gl, 'glue'), (lam, 'glass'), (hollow, 'glass')): f.faces.name = m; F.append(f)
    sh = Glue(F)
    for v in sh.vertices:
        if abs(v.p.y - LI) < 1 or v.p.y < 1e-6 and v.p.x > RI - 1: v.maxh = h / 4
    for e in sh.edges:
        c = e.center
        if RI - 30 < c.x < RI + 2 and (abs(c.x - RI) < 1.5 * TG or c.y > ZT) and c.y < LI: e.maxh = 2 * h
        e.name = 'axis' if c.x < 1e-6 else 'top' if abs(c.y - L) < 1e-6 else 'side' if abs(c.x - RC) < 1e-6 else 'thread' if abs(c.x - RB) < 1e-6 and c.y < zb else e.name
    mesh = ng.Mesh(OCCGeometry(sh, dim=2).GenerateMesh(maxh=10, grading=.3)); r, z = ng.x, ng.y
    def C4(E1, E2, E3, n12, n13, n23, G): S = np.array([[1/E1, -n12/E1, -n13/E1], [-n12/E1, 1/E2, -n23/E2], [-n13/E1, -n23/E2, 1/E3]]); C = np.zeros((4, 4)); C[:3, :3] = np.linalg.inv(S); C[3, 3] = G; return C       # r, z, hoop, rz
    D_ = dict(steel=C4(E_ST, E_ST, E_ST, .3, .3, .3, E_ST / 2.6), glue=C4(4560, 4560, 4560, .35, .35, .35, GG), glass=C4(ER, EZ, 16600., .13 * ER / EZ * 28.7 / 16.7, NU, NU, GRZ))
    D_['glass'] = C4(ER, EZ, 16600., .13, .3, .3, GRZ); D = ng.CoefficientFunction([ng.CoefficientFunction(tuple(D_[m].ravel()), dims=(4, 4)) for m in mesh.GetMaterials()])
    V = ng.VectorH1(mesh, order=order, dirichletx='axis|side', dirichlety='top'); u, v = V.TnT(); eps = lambda w: ng.CoefficientFunction((ng.grad(w)[0, 0], ng.grad(w)[1, 1], w[0] / (r + 1e-9), ng.grad(w)[0, 1] + ng.grad(w)[1, 0]))
    a = ng.BilinearForm(V, symmetric=True); a += ng.InnerProduct(D * eps(u), eps(v)) * r * ng.dx; f = ng.LinearForm(V); on = ng.IfPos(z - TH[0], ng.IfPos(TH[1] - z, 1, 0), 0); f += -1 / (2 * np.pi * RB * (TH[1] - TH[0])) * on * v[1] * r * ng.ds('thread', bonus_intorder=6)
    a.Assemble(); f.Assemble(); w = ng.GridFunction(V); w.vec.data = a.mat.Inverse(V.FreeDofs(), 'sparsecholesky') * f.vec; sg = D * eps(w); zz = np.arange(.05, LI, .1); rr = shape(end, zz)[0] + TG / 2; al = np.where(zz > ZT, np.arctan((RI - tip) / (LI - ZT)), 0.)
    s = np.array([sg(mesh(x, y)) for x, y in zip(rr, zz)]); sn, c = np.sin(al), np.cos(al); tau = (s[:, 3] * (c * c - sn * sn) + (s[:, 0] - s[:, 1]) * sn * c); pe = s[:, 0] * c * c + s[:, 1] * sn * sn + 2 * s[:, 3] * sn * c      # along and across the glue
    m = round(OVER / .1); A = lambda q: np.convolve(q, np.ones(m) / m, 'valid'); t, p = A(tau), A(pe); mean = 1 / (2 * np.pi * RI * LI); i = np.abs(t).argmax(); return dict(peak_over_mean=float(abs(t[i]) / mean), at_mm=float(zz[i] + OVER / 2), pull_apart_over_mean=float(p.max() / mean), elements=mesh.ne, h=h, curve=[[round(float(zz[j]), 1), round(float(abs(t[j]) / mean), 3)] for j in range(0, len(t), 100)])
# ---- 2 the ring
def edge_give():
    """how far the straight edge of a big glass plate gives under a load that waves along it: depth / (load x wave number). 2/E for a plain material"""
    ez, es, n, G = 28700e6, 16600e6, .5, 8400e6; azz, ass, azs, g = 1 / ez, 1 / es, -n / ez, 1 / G; l2 = np.roots([ass, -(2 * azs + g), azz]); l = np.sqrt(l2.astype(complex)); return float((azz * l.sum() / l.prod()).real)
KS = 1e3 / ((RING + V2['sleeve'] + V2['setback'] + .4 * V2['d']) / (E_ST * P_['Aw']) + .4 * V2['d'] / (E_ST * P_['As'])); PHI = json.loads((H.parent / 'analysis/root_joint/results_joint_fe.json').read_text())['data']['cases']['v2_back']['phi']; KC = KS * (1 - PHI) / PHI        # N/m, stud and pressed face; the share comes from the contact model of the joint
N, SUB, R_ = V2["n"], 5, PCD / 2e3; FP = P_['Fp']; GIVE = edge_give(); TURN = {}
def ring(gone, Fx, studs_only=False, sub=SUB, stiff=1.):
    """worst stud at angle 0 carries Fx of outside load when all are sound; gone = numbers of the missing studs. Returns stud pulls and what each stud's own arc of wall hands over."""
    n = N * sub; th = 2 * np.pi * np.arange(n) / n; f = Fx * np.cos(th) / sub; m = np.abs(np.fft.fftfreq(n, 1 / n)); q = m / R_; kq = np.where(m < 2, 0., q * WALL / 1e3 / GIVE * stiff) * (2 * np.pi * R_ / n); row = np.real(np.fft.ifft(kq)); K = row[(np.arange(n)[:, None] - np.arange(n)) % n]
    has = np.zeros(n); has[::sub] = 1; has[[(g * sub) % n for g in gone]] = 0; full = np.zeros(n); full[::sub] = 1; ks = KS * has; kc = np.full(n, KC / sub) * (0 if studs_only else 1); turn = 0 if studs_only else TURN[sub]; w = np.zeros(n)
    for it in range(40):                                        # outside pull + push of the pressed face = stud pull + what the wall passes to its neighbours; w is the opening of the face
        shut = (w < 0) & (kc > 0); res = f - np.where(shut, kc * w, 0) - ks * (w + turn) - K @ w; dw = solve(K + np.diag(ks + np.where(shut, kc, 0)), res, assume_a='pos'); w = w + dw
        if np.abs(dw).max() < 1e-10: break
    S = (ks * (w + turn))[::sub]; face = np.where((w < 0) & (kc > 0), -kc * w, 0); arc = np.array([np.roll(face, sub // 2)[i * sub:(i + 1) * sub].sum() for i in range(N)]); return S, S - arc, w[::sub], arc
def tighten(sub=SUB):
    """how far each nut is turned so that every stud pulls with the full preload once all are tight"""
    TURN[sub] = FP / KS; TURN[sub] *= FP / ring([], 0., sub=sub)[0][0]
def ring_hand(k, m):
    """studs joined by a wall that only shears: each side takes half the lost load, fading by the factor r from stud to stud"""
    S = 8.4e9 * WALL / 1e3 * LI / 1e3 * 5 / 6 / (P_['pitch'] / 1e3); a = k / S; r = 1 + a / 2 - np.sqrt(a + a * a / 4); return 1 + m * (1 - r) / 2
if __name__ == '__main__':
    f = H / 'joints_insert.json'; old = json.loads(f.read_text()) if f.exists() and '--loads-only' in sys.argv else None; ends = ('flat', *EDGE, *TIP); out = dict(insert=old['insert']) if old else dict(insert=dict(by_hand_flat=closed()))
    if not old:
        print('pocket', closed())
        for e in ends:
            a = lag(e); print(e, 'lag', {k: v for k, v in a.items() if k != 'curve'}, flush=True); b = [solid(e, h) for h in (1., .5)]; out['insert'][e] = dict(shear_lag=a, solid=b[1], solid_coarser={k: v for k, v in b[0].items() if k != 'curve'}); print('   solid', [{k: v for k, v in q.items() if k != 'curve'} for q in b], flush=True)
    Lo = Loads(); M = Lo.extreme(lambda d: np.hypot(d['flap1_Nm'], d['edge1_Nm']))[0]; F1 = 2 * M / (N * R_); r_ = out['ring'] = dict(stud_spring_N_per_m=KS, face_spring_N_per_m=KC, largest_outside_load_kN=F1 / 1e3, with_load_factor_kN=1.35 * F1 / 1e3, preload_kN=FP / 1e3, cases={})
    tighten(); gaps = dict(none=[], one=[1], three=[1, 2, 3])               # stud 0 is the next one and sits at the worst place
    for nm, g in gaps.items():
        q = {}
        for lb, Fx in (('rough_day', .5 * F1), ('largest', F1), ('largest_with_factor', 1.35 * F1)): S, H_, w, arc = ring(g, Fx); q[lb] = dict(outside_kN=Fx / 1e3, stud_kN=S[0] / 1e3, handed_over_kN=H_[0] / 1e3, second_kN=H_[-1] / 1e3, face_left_kN=arc[0] / 1e3, gap_at_missing_mm=float(w[len(g) // 2 + 1]) * 1e3 if g else 0.)
        So = ring(g, F1, True); q['studs_only_overload'] = So[0][0] / F1; q['studs_only_overload_coarse'] = ring(g, F1, True, 1)[0][0] / F1; q['by_hand_studs_only'] = ring_hand(KS, len(g)); q['by_hand_closed'] = ring_hand(KS + KC, len(g)); r_['cases'][nm] = q
    for nm, q in r_['cases'].items():
        for lb in ('rough_day', 'largest', 'largest_with_factor'): q[lb]['overload'] = q[lb]['handed_over_kN'] / r_['cases']['none'][lb]['handed_over_kN']
    # life of the next stud: its pull as a function of the outside load, run through the load series
    X = np.linspace(-.6, 1.5, 22) * F1; sc = cat(V2['d']) / GM * (2 / 5)**(1 / 3); Aw = P_['As'] * 1e-6
    for nm, g in gaps.items():
        Y = np.array([ring(g, x)[0][0] for x in X]); worst = 1e99
        for i in range(12):
            a = np.pi * i / 12; D = 0
            for r in Lo.fatigue: rg, _, n = rainflow(np.interp(2 * (r['d']['flap1_Nm'] * np.cos(a) + r['d']['edge1_Nm'] * np.sin(a)) / (N * R_), X, Y)); D += sn_damage(rg / Aw / 1e6, n, sc, 3., 5., 5e6) * r['reps']
            worst = min(worst, 25 / D)
        r_['cases'][nm]['next_stud_life_years'] = worst; print(nm, json.dumps(r_['cases'][nm], default=float), flush=True)
    out['loads'] = Lo.src; f.write_text(json.dumps(out, indent=1, default=float) + '\n')
