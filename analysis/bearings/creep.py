#!/usr/bin/env python3
"""Does the outer ring of a main bearing walk in the shaft bore? Plane finite elements (9-node) for ring and shaft, contact with friction on
the seat, a roller load that travels round. The shaft's stiffness against each wave
round the bore comes from a three-dimensional model of the real shaft, because a slice cut out of it goes oval far too easily. The outer ring turns with the shaft under a load that stands still, so seen from the ring the load
turns. Creep = how far the ring has slid along the bore after one whole turn of the load."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np; from common import *
E, NU, A, RI = 206e9, .3, 1.4, 1.3175                                    # seat radius, raceway radius of the ring we drew
def ring(r0, r1, nt, nr):
    """stiffness of a ring of unit width, plane stress, 9-node elements, in polar node order; DOF = (radial, tangential) at each node"""
    rs = np.linspace(r0, r1, 2 * nr + 1); n = 2 * nt; th = np.arange(n) * 2 * np.pi / n; N = lambda i, j: i * n + j % n; K = np.zeros((2 * n * len(rs),) * 2); D = E / (1 - NU**2) * np.array([[1, NU, 0], [NU, 1, 0], [0, 0, (1 - NU) / 2]])
    g, w = np.polynomial.legendre.leggauss(3); L = lambda x: np.array([x * (x - 1) / 2, 1 - x * x, x * (x + 1) / 2]); dL = lambda x: np.array([x - .5, -2 * x, x + .5]); h = np.pi / nt
    for i in range(0, 2 * nr, 2):
        ke = np.zeros((18, 18)); dr = (rs[i + 2] - rs[i]) / 2
        for a, wa in zip(g, w):
            for b, wb in zip(g, w):
                r = L(a) @ rs[i:i+3]; s = np.outer(L(a), L(b)).ravel(); sr = np.outer(dL(a), L(b)).ravel() / dr; st = np.outer(L(a), dL(b)).ravel() / h; B = np.zeros((3, 18))      # polar strains: err = ur', ett = (ut_t + ur)/r, grt = ur_t/r + ut' - ut/r
                B[0, ::2] = sr; B[1, ::2] = s / r; B[1, 1::2] = st / r; B[2, ::2] = st / r; B[2, 1::2] = sr - s / r; ke += B.T @ D @ B * r * dr * h * wa * wb
        for j in range(0, n, 2): q = np.array([[2 * N(i + a, j + b), 2 * N(i + a, j + b) + 1] for a in range(3) for b in range(3)]).ravel(); K[np.ix_(q, q)] += ke
    return K, rs, th, N
def condense(K, keep): d = np.setdiff1d(np.arange(len(K)), keep); X = np.linalg.solve(K[np.ix_(d, d)], K[np.ix_(d, keep)]); return K[np.ix_(keep, keep)] - K[np.ix_(keep, d)] @ X, d, X
def shaft3d(ro, smooth, nmax, width=.62, h=.05):
    """compliance of the shaft bore, mean over the ring width, to pressure cos(n t) / shear sin(n t) on the seat: solid of revolution, one Fourier
    wave at a time, hub flange face held. Returns [n][radial, tangential][pressure, shear] in m/Pa"""
    from ngsolve import H1, VectorH1, BilinearForm, LinearForm, GridFunction, Mesh, CF, Grad, dx, ds, y, InnerProduct, Integrate; from netgen.occ import WorkPlane, OCCGeometry
    F0, F1, S0, END, MB = 3.970, 4.170, 4.660, 6.485, 4.970; a, b = MB - width / 2, MB + width / 2; lip = [] if smooth else [(F0, 1.34), (S0, 1.34)]
    P = (lip or [(F0, A)]) + ([(S0, A)] if a - S0 > 1e-3 or smooth else []) + [(max(a, S0 + 1e-6), A), (b, A), (END, A), (END, ro), (F1, ro), (F1, 1.9), (F0, 1.9)]; w = WorkPlane().MoveTo(*P[0]); [w.LineTo(*p) for p in P[1:]]; f = w.Close().Face()
    for e in f.edges:
        c = e.center
        if abs(c.y - A) < 1e-6 and abs(c.x - MB) < .02: e.name = 'seat'
        if abs(c.x - F0) < 1e-6: e.name = 'hub'
    m = Mesh(OCCGeometry(f, dim=2).GenerateMesh(maxh=h)); V = VectorH1(m, order=3, dirichlet='hub') * H1(m, order=3, dirichlet='hub'); (u, t), (v, q) = V.TnT(); la, mu = E * NU / (1 + NU) / (1 - 2 * NU), E / 2 / (1 + NU); r = y; out = np.zeros((nmax + 1, 2, 2)); L = Integrate(CF(1) * ds('seat'), m)
    ep = lambda u, t, n: (CF((Grad(u)[1, 1], (u[1] + n * t) / r, Grad(u)[0, 0])), CF((-n * u[1] / r + Grad(t)[1] - t / r, Grad(t)[0] - n * u[0] / r, Grad(u)[1, 0] + Grad(u)[0, 1])))
    for n in range(nmax + 1):
        (e, g), (e2, g2) = ep(u, t, n), ep(v, q, n); K = BilinearForm(V); K += (2 * mu * InnerProduct(e, e2) + la * (e[0] + e[1] + e[2]) * (e2[0] + e2[1] + e2[2]) + mu * InnerProduct(g, g2)) * r * dx; K.Assemble(); inv = K.mat.Inverse(V.FreeDofs(), inverse='sparsecholesky')
        for j, tr in enumerate((v[1], q)):
            F = LinearForm(V); F += tr * r * ds('seat'); F.Assemble(); G = GridFunction(V); G.vec.data = inv * F.vec; out[n, 0, j], out[n, 1, j] = Integrate(G.components[0][1] * ds('seat'), m) / L, Integrate(G.components[1] * ds('seat'), m) / L
    return out
class Seat:
    def __init__(s, ro=1.5, nt=30, nr=2, solid=True, smooth=False):
        """ro: outside radius of the shaft; solid: shaft stiffness from shaft3d, otherwise a loose slice of it; smooth: bore without the shoulder"""
        s.nt = nt; n = s.n = 2 * nt; Kr, r1, s.th, N = ring(RI, A, nt, nr); Ks, r2, _, N2 = ring(A, ro, nt, nr); s.w = np.where(np.arange(n) % 2, 4, 2) / 6 * 2 * np.pi / nt; s.solid = solid; s.smooth = smooth
        # condense each body to its seat nodes; loads on the raceway and on the shaft's middle fibre go along
        def body(K, ns, nl):
            k = np.r_[2 * ns, 2 * ns + 1]; Kc, d, X = condense(K + 1e-9 * np.eye(len(K)) * K.max(), k); idx = np.searchsorted(d, np.r_[2 * nl, 2 * nl + 1]); return Kc, X[idx].T      # seat stiffness; (radial, tangential) seat forces equivalent to loads at nl
        s.Kr, s.Tr = body(Kr, N(2 * nr, np.arange(n)), N(0, np.arange(n))); s.Ks, s.Ts = body(Ks, N2(0, np.arange(n)), N2(2 * nr, np.arange(n))); s.ro = ro
        c, q = np.cos(s.th), np.sin(s.th); M = np.array([np.r_[c, -q], np.r_[q, c], np.r_[0 * c, 1 + 0 * c]]) / np.sqrt(n / 1.); s.Ks = s.Ks + 1e-0 * 0 + M.T @ M * 1e10       # shaft held softly as a rigid body; its loads balance, so this carries nothing
    def load(s, F, phi):
        """F per metre of ring width: rollers push the ring out over half the round (cos^1.1 law); the shaft passes the net force on as shear flow"""
        c = np.maximum(np.cos(s.th - phi), 0)**1.11; W = s.w; p = c * F / np.sum(c * np.cos(s.th - phi) * W); fr = np.r_[p * W, 0 * p]; t = np.r_[0 * c, F * np.sin(s.th - phi) * W / np.pi]; return np.r_[-(-s.Tr) @ fr * -1, s.Ts @ t * -1]
    def setup(s):
        """relative motion at the seat for unit contact forces: w = w0 - C lam + R alpha, alpha = the ring's three rigid motions"""
        n = s.n; c, q = np.cos(s.th), np.sin(s.th); s.R = np.array([np.r_[c, -q], np.r_[q, c], np.r_[0 * c, 1 + 0 * c]]).T; O = np.linalg.qr(s.R)[0]; big = np.trace(s.Kr) / n
        s.Pi = np.linalg.inv(s.Kr + big * O @ O.T); s.Pi = s.Pi - O @ (O.T @ s.Pi @ O) @ O.T; s.Ci = np.linalg.inv(s.Ks)
        if s.solid:
            s.wave = shaft3d(s.ro, s.smooth, s.nt - 1); D = s.th[:, None] - s.th[None]; s.Ci = np.zeros((2 * n,) * 2)
            for k, W in enumerate(s.wave): co, si = np.cos(k * D), np.sin(k * D); s.Ci += np.block([[W[0, 0] * co, -W[0, 1] * si], [W[1, 0] * si, W[1, 1] * co]]) / ((2 if k == 0 else 1) * np.pi * A)
            s.Ts = 0 * s.Ts                                              # the net force leaves through the hub flange of the solid, not as a shear flow
        s.C = s.Pi + s.Ci
    def run(s, F, delta, mu, turns=2, step=2, eps=1e-7, hold=False):
        """delta: tightness on the diameter. Hard contact; Coulomb friction rounded off below a slide of eps per load step (T = mu N d/sqrt(d2+eps2)),
        found by Newton with eps lowered in stages. Returns creep per turn [m], lowest seat pressure under load [Pa], steps whose friction
        and contact balance missed 1e-6, history of the mean slide. hold: the ring may not turn against the shaft; the history is then the moment
        that holds it, N m per metre of width"""
        if not hasattr(s, 'C'): s.setup()
        n = s.n; per = n // step; q0 = 1 / np.diag(s.C)[:n].mean(); C = s.C * q0; i = np.arange(n); g0 = np.r_[np.full(n, delta / 2), np.zeros(n)]; st = np.zeros(n); l = np.zeros(2 * n); al = np.zeros(3); hist = []; pmin = 9e99; bad = 0; stages = [e for e in (1e-3, 3e-4, 1e-4, 3e-5, 1e-5, 3e-6, 1e-6, 3e-7, 1e-7) if e > eps * 1.01] + [eps]
        for lf, phi in [(k / 10, 0.) for k in range(11)] + [(1., 2 * np.pi * k * step / n) for k in range(1, turns * per + 1)]:
            f = s.load(F * lf, phi); w0 = s.Pi @ f[:2*n] - (0 if s.solid else s.Ci @ f[2*n:]) + g0; Rf = s.R.T @ f[:2*n] / q0
            def turn(b, al): return np.r_[b[:2], al[2]] if hold else b
            def res(l, al, e):
                w = w0 - C @ l + s.R @ al; t = l[:n] + w[:n]; d = w[n:] - st; h = np.sqrt(d * d + e * e); N_ = np.maximum(l[:n], 0); return np.r_[l[:n] - np.maximum(t, 0), l[n:] - mu * N_ * d / h, turn(s.R.T @ l + 1e-7 * al - Rf, al)], t, d, h, N_, w
            for e in stages:
                r, t, d, h, N_, w = res(l, al, e); sc = max(np.abs(l[:n]).max(), np.abs(Rf).max(), delta / 2, 1e-9)
                for it in range(60):
                    if np.abs(r).max() < 1e-7 * sc: break
                    J = np.zeros((2 * n + 3,) * 2); on = t > 0; J[i, i] = 1.; J[i[on], i[on]] -= 1; J[:n, :2*n][on] += C[:n][on]; J[:n, 2*n:][on] = -s.R[:n][on]
                    c = mu * N_ * e * e / h**3; J[n:2*n, :2*n] = c[:, None] * C[n:]; J[n:2*n, 2*n:] = -c[:, None] * s.R[n:]; J[n + i, n + i] += 1; J[n + i, i] -= mu * d / h * (l[:n] > 0); J[2*n:, :2*n] = s.R.T; J[2*n:, 2*n:] = 1e-7 * np.eye(3)
                    if hold: J[-1] = 0; J[-1, -1] = 1
                    x = np.linalg.solve(J, -r); a_ = min(1., 5e-4 / max(np.abs(x[2*n:]).max(), 1e-12)); n0 = np.linalg.norm(r)
                    while True:
                        q = res(l + a_ * x[:2*n], al + a_ * x[2*n:], e)
                        if np.linalg.norm(q[0]) < n0 * (1 - 1e-4 * a_) or a_ < 1e-4: break
                        a_ *= .5
                    l, al = l + a_ * x[:2*n], al + a_ * x[2*n:]; r, t, d, h, N_, w = q
            bad += np.abs(r).max() > 1e-6 * sc; st = np.where(l[:n] > 1e-9 * sc, w[n:], w[n:])
            if lf == 1: hist.append(l[n:].sum() * q0 * A if hold else np.average(w[n:], weights=s.w)); pmin = min(pmin, (l[:n] * q0 / s.w / A).min())
        return (hist[-1] - hist[-1 - per] if turns else 0.), pmin, bad, hist
FITS = np.array([.24, .45, .65, .85, 1.1, 1.4, 1.7, 2., 2.4, 3., 4.]) * 1e-3; SMALL = 1e-4
def sweep(s, F, mu, fits=FITS):
    r = [s.run(F, d, mu) for d in fits]; w = np.array([q[0] for q in r]); return dict(fit=fits, walk=w, pmin=np.array([q[1] for q in r]), bad=int(sum(q[2] for q in r)), stop=stop(fits, np.abs(w)))
def stop(d, w):
    """tightness beyond which the walk stays under 0.1 mm a turn"""
    i = np.where(w > SMALL)[0]
    if not len(i): return d[0]
    i = i[-1]; return np.nan if i == len(d) - 1 else d[i] + (d[i + 1] - d[i]) * (w[i] - SMALL) / (w[i] - w[i + 1])
CASES = dict(weight=13.15e6, wind_mean=16.4e6)                            # front bearing: weight alone, and the life-equivalent mean load of the first runs. Fixed on purpose: the walk hardly depends on the last per cent
def claims(R):
    o = R.data['out']; f = np.array(o['weight']['fit']); mm = lambda nm: stop(f, np.abs(np.array(o[nm]['walk']))) * 1e3; w = lambda nm, d: abs(float(np.interp(d, f, o[nm]['walk']))) * 1e3; t = lambda nm: 'more than 4' if np.isnan(mm(nm)) else f'{mm(nm):.1f}'
    left = max(abs(v) for d, v in zip(f, o['weight']['walk']) if d > 1.9e-3) * 1e3; fine = [abs(v) * 1e3 for v in R.data['fine']]
    R.computed('creep_drawn', 'Main bearing outer ring walk per turn at our tightest drawn fit (0.45 mm), rotor weight alone', w('weight', .45e-3), 'mm', f'{w("weight", .24e-3):.1f} at the loosest, 0.24 mm; finer mesh {fine[0]:.2f}; friction 0.15 assumed; no keys in the model')
    R.computed('creep_hand', 'The same at the tightness a frictionless hand estimate asks for (0.85 mm)', w('weight', .85e-3), 'mm', f'finer mesh {fine[1]:.2f}. The hand estimate leaves out that the ring lifts off the far side')
    R.computed('creep_stop', 'Tightness on the diameter that brings the walk under 0.1 mm a turn, rotor weight alone', mm('weight'), 'mm', f'{t("weight_mu0.1")} at friction 0.10, {t("weight_mu0.2")} at 0.20. A trace of up to {left:.2f} mm a turn stays at any tightness tried (to 4 mm), so the ring needs a key or a clamp as well')
    R.computed('creep_stop_wind', 'The same under the mean load in wind', mm('wind_mean'), 'mm', 'plane ring, smooth roller pressure, no heat; single gusts not run')
    R.computed('creep_stop_new', 'The same for the thicker shaft (3.2 m outside) in mean wind', mm('thick_wind_mean'), 'mm', f'{t("thick_weight")} under weight alone. At the 1.5 mm we now draw the ring still walks {w("thick_wind_mean", 1.5e-3):.2f} mm a turn, so it is clamped as well')
    R.computed('creep_hold', 'Moment that stops the ring from walking in the thicker shaft, 1.5 mm tight, mean load in wind', R.data['hold'], 'N m', 'reached after three turns and steady from there. The clamp we draw holds 5.9 MN m by hand (17.8 MN, friction 0.12 assumed); a single strong gust was not run')
def holding(t, F, W, turns=5):
    h = t.run(F / W, 1.5e-3, .15, turns=turns, step=4, hold=True)[3]; return abs(h[-1]) * W
if __name__ == '__main__':
    R = Results('bearings', 'creep.py'); W = .62
    if 'claims' in sys.argv: R.data.update(json.loads((AN / 'bearings/results_creep.json').read_text())['data']); claims(R); R.save(); sys.exit()
    s = Seat(); f0 = Seat(solid=False).run(1., 1e-3, .15, turns=0)[1]; loose = s.run(2e5, -.5e-3, .15, step=1); print('checks: fit pressure at 1 mm in a plain slice %.3f MPa, Lame 2.37; a ring 0.5 mm loose walks %.3f mm a turn, pi x 0.5 = 1.571' % (f0 / 1e6, loose[0] * 1e3), flush=True)
    out = {}; show = lambda q: ' '.join('%.2f:%.3f' % (d * 1e3, v * 1e3) for d, v in zip(q['fit'], q['walk'])) + ' | under 0.1 mm from %.2f mm | missed %d' % (q['stop'] * 1e3, q['bad'])
    for nm, F in CASES.items(): out[nm] = sweep(s, F / W, .15); print(nm, '%.1f MN' % (F / 1e6), show(out[nm]), flush=True)
    for mu in (.10, .20): out[f'weight_mu{mu}'] = sweep(s, CASES['weight'] / W, mu); print('friction', mu, show(out[f'weight_mu{mu}']), flush=True)
    f = Seat(nt=60); fine = [f.run(CASES['weight'] / W, d, .15, step=4)[0] for d in (.45e-3, .85e-3)]; print('finer mesh at 0.45, 0.85 mm', fine, flush=True); t = Seat(ro=1.6, smooth=True)
    for nm in ('weight', 'wind_mean'): out['thick_' + nm] = sweep(t, CASES[nm] / W, .15); print('shaft 3.2 m outside', nm, show(out['thick_' + nm]), flush=True)
    hold = holding(t, CASES['wind_mean'], W); print('moment to hold the ring %.2f MN m' % (hold / 1e6))
    R.data.update(out=out, fine=fine, loose=loose[0], fit_check=f0, loads=CASES, hold=hold); claims(R); R.save()
