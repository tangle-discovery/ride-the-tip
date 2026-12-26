#!/usr/bin/env python3
"""Second look at the generator power factor: reactance by hand, a second field code written from scratch (first-order triangles in
scipy, same cross-section, own mesh density), and the current advanced off the torque axis at constant torque."""
from magnetics import *
import scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.interpolate import PchipInterpolator
def hand_L():
    """phase inductance per turn squared, all 80 coils of a phase in series [H]; iron infinitely permeable"""
    hs = R['so'] - R['si']; bs = (SLOTA[1] - SLOTA[0]) * D2R * (R['so'] + R['si']) / 2; bo = (OPENA[1] - OPENA[0]) * D2R * R['st']; P = hs / 3 / bs + (R['st'] - R['so']) / bo
    slot = 80 * MU0 * LEN * P * 3.5                                      # one side of each coil shares its slot with its own phase (2 NI), the other with a neighbour at 60 deg (1.5 NI)
    ge = R['mi'] - R['st'] + (R['mo'] - R['mi']) / MUR; r = (R['st'] + R['mi']) / 2; gap = 6 * MU0 * (.933 * 80)**2 * r * LEN / (np.pi * 100**2 * ge)
    return dict(slot=slot, gap=gap, harmonic=.97 * gap, P=P, total=slot + 1.97 * gap)     # 0.97: harmonic leakage factor of a 12-slot 10-pole double-layer winding
class P1:
    """nonlinear first-order FE, periodic edges, Newton on the vector potential"""
    def __init__(s, h, dg=0.):
        mesh, geo = geometry(0., h, dg); s.geo = geo; s.X = np.array([v.point for v in mesh.vertices]); s.T = np.array([[v.nr for v in e.vertices] for e in mesh.Elements(VOL)]); s.m = np.array([e.mat for e in mesh.Elements(VOL)])
        x, y = s.X.T; a = np.arctan2(y, x) / D2R; r = np.hypot(x, y); lo, hi = np.where(abs(a) < 1e-6)[0], np.where(abs(a - 18) < 1e-6)[0]; lo, hi = lo[np.argsort(r[lo])], hi[np.argsort(r[hi])]; assert np.allclose(r[lo], r[hi])
        s.map = np.arange(len(x)); s.map[hi] = lo; s.free = np.setdiff1d(np.unique(s.map), np.where((abs(r - geo['yi']) < 1e-6) | (abs(r - geo['ro']) < 1e-6))[0])
        p = s.X[s.T]; d1, d2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; s.ar = abs(det) / 2
        b = np.stack([p[:, 1, 1] - p[:, 2, 1], p[:, 2, 1] - p[:, 0, 1], p[:, 0, 1] - p[:, 1, 1]], 1) / det[:, None]; c = np.stack([p[:, 2, 0] - p[:, 1, 0], p[:, 0, 0] - p[:, 2, 0], p[:, 1, 0] - p[:, 0, 0]], 1) / det[:, None]
        s.g = np.stack([c, -b], 1); s.c = p.mean(1); s.A = np.zeros(len(x)); s.H = PchipInterpolator(BH[:, 0], BH[:, 1]); s.dH = s.H.derivative()      # B = g A
        s.fe = s.m == 'fe'; s.mg = np.char.startswith(s.m.astype(str), 'mag'); s.er = s.c / np.hypot(*s.c.T)[:, None]; s.M = np.where(s.m == 'magN', 1., -1.)[:, None] * s.er * BR
        s.acu = {k: s.ar[s.m == k].sum() for k in set(s.m) if k.startswith('cu')}
    def solve(s, ni, elec):
        J = phases(ni, elec); jz = np.zeros(len(s.T)); 
        for k, q in J.items(): jz[s.m == k] = q / s.acu[k]
        n = len(s.X); idx = s.map[s.T]; F = np.zeros(n); np.add.at(F, idx, np.repeat((jz * s.ar / 3)[:, None], 3, 1)); I = np.repeat(idx, 3, 1).ravel(); K_ = np.tile(idx, (1, 3)).ravel(); f = s.free
        def field(A): return np.einsum('eij,ej->ei', s.g, A[idx])
        def H_(B):
            H = B / MU0; H[s.mg] = (B[s.mg] - s.M[s.mg]) / MU0 / MUR; b = np.maximum(np.hypot(*B[s.fe].T), 1e-9); H[s.fe] = (s.H(b) / b)[:, None] * B[s.fe]; return H
        def res(A): r = np.zeros(n); np.add.at(r, idx, np.einsum('eij,ei->ej', s.g, H_(field(A))) * s.ar[:, None]); return r - F
        r0 = res(s.A); ref = max(np.linalg.norm(F), np.linalg.norm(res(0 * s.A)))
        for it in range(60):
            B = field(s.A); nu = np.zeros((len(B), 2, 2)); nu[:, 0, 0] = nu[:, 1, 1] = np.where(s.mg, 1 / MU0 / MUR, 1 / MU0); b = np.maximum(np.hypot(*B[s.fe].T), 1e-6); v = s.H(b) / b; dv = (s.dH(b) - v) / b**2
            nu[s.fe] = v[:, None, None] * np.eye(2) + dv[:, None, None] * np.einsum('ei,ej->eij', B[s.fe], B[s.fe]); Ke = np.einsum('eia,eij,ejb->eab', s.g, nu, s.g) * s.ar[:, None, None]
            K = sp.csr_matrix((Ke.ravel(), (I, K_)), shape=(n, n))[f][:, f]; d = np.zeros(n); d[f] = sl.spsolve(K.tocsc(), r0[f]); t = 1.; old = s.A.copy()
            while True:
                s.A = old - t * d; r1 = res(s.A)
                if np.linalg.norm(r1[f]) < np.linalg.norm(r0[f]) or t < 1e-3: break
                t /= 2
            r0 = r1
            if np.linalg.norm(r0[f]) < 1e-7 * ref: break
        s.it, s.res = it, np.linalg.norm(r0[f]) / ref; s.B_ = field(s.A); return s
    def torque(s):
        g = s.m == 'gap'; B = s.B_[g]; er = s.er[g]; br = (B * er).sum(1); bt = -B[:, 0] * er[:, 1] + B[:, 1] * er[:, 0]; return -LEN / MU0 / ((R['mi'] - R['st']) / 3) * NSEC * np.sum(np.hypot(*s.c[g].T) * br * bt * s.ar[g])
    def pull(s): g = s.m == 'gap'; B = s.B_[g]; er = s.er[g]; br = (B * er).sum(1); bt = -B[:, 0] * er[:, 1] + B[:, 1] * er[:, 0]; return np.sum((br**2 - bt**2) / 2 / MU0 * s.ar[g]) / s.ar[g].sum()
    def linkage(s):
        L = np.zeros(3); e = s.A[s.map[s.T]].mean(1); mean = lambda k: np.sum(e[s.m == k] * s.ar[s.m == k]) / s.acu[k]
        for k in range(12):
            th = k * 150.; ph, sg = min(((ph, sg) for ph in range(3) for sg in (1, -1)), key=lambda q: abs((th - 15 - (120 * q[0] + (0 if q[1] > 0 else 180)) + 180) % 360 - 180)); L[ph] += sg * (mean(f'cu{(k+1)%12}l') - mean(f'cu{k}r')) * LEN * NSEC
        return L
def dq(L, d): return 2 / 3 * np.sum(L * np.exp(2j * np.pi / 3 * np.arange(3))) * np.exp(-1j * d)
def pf(v, i): return abs(np.imag(np.conj(v) * i)) / abs(v) / abs(i)                # resistance left out: 1 % of the power
if __name__ == '__main__':
    Rz = Results('generator', 'power_factor.py'); d0 = json.loads((AN / 'generator/results_magnetics.json').read_text())['data']; ni0, sg = d0['NI'], d0['sign']; H = hand_L(); psi = d0['linkage']; q = H['total'] * ni0; hp = psi / np.hypot(psi, q)
    print('hand inductance per turn^2', H, 'q-axis linkage %.1f Wb, power factor %.3f' % (q, hp), flush=True); m = Machine(); m.solve(); d, _ = m.dqangle(); m.solve(.05 * ni0, d + sg * np.pi / 2); Lu = abs(dq(m.linkage(), d).imag) / .05 / ni0; print('FE unsaturated Lq', Lu, flush=True)
    sec = {}
    for h in (.7, .45):
        w = P1(h); w.solve(0, 0); L = w.linkage(); dp = np.angle(np.sum(L * np.exp(2j * np.pi / 3 * np.arange(3)))); lam = abs(dq(L, dp)); w.solve(ni0, dp + sg * np.pi / 2); v = dq(w.linkage(), dp); sec[h] = dict(ne=len(w.T), linkage=lam, torque=abs(w.torque()), pf=pf(v, 1j * sg), ld=v.real, lq=v.imag, it=w.it, res=w.res); print('second code', h, sec[h], flush=True)
    rows = []; ni = ni0
    for beta in (0, 15, 30, 40, 50):
        i = 1j * sg * np.exp(1j * sg * beta * D2R)
        for _ in range(3): m.solve(ni, d + np.angle(i)); ni *= TRATED / abs(m.torque())
        m.solve(ni, d + np.angle(i)); T = abs(m.torque()); v = dq(m.linkage(), d); rows.append(dict(beta=beta, NI=ni, torque=T, pf=pf(v, i), linkage=abs(v), ld=v.real, lq=v.imag, copper=(ni / ni0)**2, mva=1.5 * 2 * np.pi * F_E * abs(v) * ni / 1e6, T_dq=150 * abs(np.imag(np.conj(v) * i)) * ni)); print({k: round(float(x), 3) for k, x in rows[-1].items()}, flush=True)
    m2 = Machine(rot=.45); m2.solve(); dd, _ = m2.dqangle(); m2.solve(ni0, dd + sg * np.pi / 2); v2 = dq(m2.linkage(), dd); print('other rotor position', pf(v2, 1j * sg), m2.torque() / 1e6)
    best = max(rows, key=lambda r: r['pf']); a = rows[0]; s2 = sec[.45]
    Rz.computed('pf_hand', 'Power factor by hand, current on the torque axis', hp, '-', f'slot leakage {H["slot"]*1e3:.2f} mH per turn squared of {H["total"]*1e3:.2f}; field code without saturation {Lu*1e3:.2f}. Hand ignores saturation')
    Rz.computed('pf_code2', 'Power factor, second field code, current on the torque axis', s2['pf'], '-', f'NGSolve {a["pf"]:.3f}; torque {s2["torque"]/1e6:.2f} against {a["torque"]/1e6:.2f} MN m; no-load linkage {s2["linkage"]:.2f} against {psi:.2f} Wb')
    Rz.computed('pf_best', 'Best power factor at rated torque with the current advanced', best['pf'], '-', f'{best["beta"]} degrees of advance, {100*(best["NI"]/a["NI"]-1):+.1f} % current, copper loss x {best["copper"]/a["copper"]:.2f}; the reference design tool assumes 0.85')
    Rz.computed('converter_mva', 'Apparent power the converter must carry at rated torque, best angle', best['mva'], 'MVA', f'{a["mva"]:.1f} with the current on the torque axis; 17.6 MVA would do at power factor 0.85 for 15 MW')
    Rz.data.update(hand=H, L_unsat=Lu, sweep=rows, second={str(k): v for k, v in sec.items()}, other_position=pf(v2, 1j * sg)); Rz.save()
