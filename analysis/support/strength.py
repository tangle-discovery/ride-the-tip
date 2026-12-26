#!/usr/bin/env python3
"""Tower and pile: shell buckling (EN 1993-1-6 by hand, CalculiX eigenvalue), weld and flange-bolt fatigue, pile head in the soil."""
from model import *; from common import ccx; from common.loads import *
GF, GM1 = 1.35, 1.1
def ec3(D, t, L, Q=25.):
    """meridional buckling resistance, fabrication class B, long cylinder in mainly bending"""
    r = (D - t) / 2; scr = .605 * E * t / r; dw = np.sqrt(r / t) / Q; al = .62 / (1 + 1.91 * dw**1.44); lam = np.sqrt(FY / scr); lp = np.sqrt(al / .4); b, l0 = .6, .2
    chi = 1. if lam <= l0 else 1 - b * (lam - l0) / (lp - l0) if lam < lp else al / lam**2; return scr, chi * FY, al
def can_fe(D, t, H, N, M, nth, nz):
    """one 13 m can, bottom clamped, top ring held round, axial line load from N and M; returns lowest factor"""
    r = (D - t) / 2; X = []; id_ = {}; o = []
    for i in range(2 * nz + 1):
        for j in range(nth * 2):
            if i % 2 and j % 2: continue
            id_[i, j] = len(X) + 1; a = np.pi * j / nth; X.append((r * np.cos(a), r * np.sin(a), H * i / 2 / nz))
    o = ['*NODE, NSET=ALL'] + [f'{i+1}, {p[0]:.8f}, {p[1]:.8f}, {p[2]:.6f}' for i, p in enumerate(X)] + ['*ELEMENT, TYPE=S8R, ELSET=S']; e = 0; q = lambda a, b: id_[a, b % (2 * nth)]
    for i in range(0, 2 * nz, 2):
        for j in range(0, 2 * nth, 2): e += 1; o.append(f'{e}, ' + ', '.join(map(str, [q(i, j), q(i, j+2), q(i+2, j+2), q(i+2, j), q(i, j+1), q(i+1, j+2), q(i+2, j+1), q(i+1, j)])))
    A = 2 * np.pi * r * t; W = np.pi * r * r * t; o += ['*MATERIAL, NAME=ST', '*ELASTIC', f'{E}, .3', '*SHELL SECTION, ELSET=S, MATERIAL=ST', f'{t}', '*NSET, NSET=B', ccx.lines([q(0, j) for j in range(2 * nth)]), '*NSET, NSET=T', ccx.lines([q(2 * nz, j) for j in range(2 * nth)]),
          '*BOUNDARY', 'B, 1, 3', 'T, 1, 2', '*STEP', '*BUCKLE', '4', '*CLOAD']
    for j in range(2 * nth): a = np.pi * j / nth; s = N / A + M / W * np.cos(a); w = (1/3 if j % 2 == 0 else 2/3) * 2 * np.pi * r / nth; o.append(f'{q(2*nz, j)}, 3, {-s*t*w:.6g}')
    return float(ccx.buckling(ccx.run(f'buckle_{int(D*1000)}_{nth}', '\n'.join(o + ['*END STEP']) + '\n'))[0]), N / A + M / W
def dnv_D(rg, n, t, sea):                                               # DNV-RP-C203 curve D; constants quoted from memory, standard not opened
    k = max(t / .025, 1)**.2; s = rg / 1e6 * k; a1, a2, Nk = (11.764, 15.606, 1e6) if sea else (12.164, 15.606, 1e7); s = np.maximum(s, 1e-6)
    N1 = 10**(a1 - 3 * np.log10(s)); N = np.where(N1 <= Nk, N1, 10**(a2 - 5 * np.log10(s))); return float(np.sum(n / N))
def bolt(Z, Fv, a, b, p):
    """Schmidt/Neuper L-flange: bolt force from shell force of one segment"""
    lam = (.7 * a + b) / (.7 * a); Z1 = (a - .5 * b) / (a + b) * Fv; Z2 = Fv / (lam * (1 - p)); T1 = Fv + p * Z1; T2 = lam * Z2; Z = np.asarray(Z, float)
    return np.where(Z <= Z1, Fv + p * Z, np.where(Z <= Z2, T1 + (T2 - T1) * (Z - Z1) / (Z2 - Z1), lam * Z)), Z1, Z2
if __name__ == '__main__':
    R = Results('support', 'strength.py'); Lo = Loads(); src = 'Load series: ' + Lo.src; mag = lambda d: np.hypot(d['tower_fa_Nm'], d['tower_ss_Nm'])
    Mb, f = Lo.extreme(mag); Mm, fm = Lo.extreme(lambda d: np.abs(d['mudline_Nm'])); run = next(r for r in Lo.runs if r['file'] == f)['d']; S = run['thrust_N'][np.argmax(mag(run))]; print('extreme base %.0f MNm (%s) thrust %.2f MN; mudline %.0f MNm (%s)' % (Mb/1e6, f, S/1e6, Mm/1e6, fm)); rows = []
    core = json.loads((AN / 'support/ring_moment.json').read_text())['runs']; top = max(core, key=lambda k: core[k]['ring']); ring = core[top]['ring']; sea = max(core, key=lambda k: core[k]['seabed']); Mm = max(Mm, core[sea]['seabed']); print('straight from the core: ring at 106 m %.0f MNm in %s, sea bed %.0f in %s' % (ring/1e6, top, core[sea]['seabed']/1e6, sea))      # both directions; the files hold the fore-aft part only
    for i in range(10):
        z = TZ[i]; D, t, A, I = sec(z + .01); M = GF * (ring if z == 106 else max(Mb - S * (z - 15), Mb * .12)); zz = np.linspace(z, 144.386, 200); N = GF * 9.81 * (RNA['m'] + np.trapezoid([sec(q)[2] * RHO * OUTFIT for q in zz], zz)); s = N / A + M * D / 2 / I
        scr, rk, al = ec3(D, t, 13); rows.append(dict(z=z, D=D, t=t, sigma=s, scr=scr, resist=rk / GM1, util=s * GM1 / rk, yield_util=s * GM1 / FY)); print({k: round(v / (1e6 if v > 1e4 else 1), 3) for k, v in rows[-1].items()})
    w = max(rows, key=lambda r: r['util']); fe = {}; old = json.loads((AN / 'support/results_strength.json').read_text())['data'] if 'fe' not in sys.argv[1:] else {}      # the critical stress does not depend on the loads: kept from the last run unless called with 'fe'
    if old and max(old['rows'], key=lambda r: r['util'])['z'] == w['z']: fe = old['fe']
    for nm, r in ({} if fe else dict(base=rows[0], worst=w)).items():
        A = np.pi * r['D'] * r['t']; W = np.pi * r['D']**2 / 4 * r['t']
        for nth, nz in ((36, 14), (56, 22), (80, 32)): k, s = can_fe(r['D'], r['t'], 13., .15 * r['sigma'] * A, .85 * r['sigma'] * W, nth, nz); fe[f'{nm}_{nth}'] = k * s; print(nm, nth, 'FE critical stress %.0f MPa, classical %.0f' % (k * s / 1e6, r['scr'] / 1e6))
    # welds: 25 years, both directions, worst angle
    def weld(Lo, ch, D, t, sea, dff):
        Z = np.pi / 32 * (D**4 - (D - 2*t)**4) / D; best = 0
        for a in np.arange(0, np.pi, np.pi / 6) if ch == 'base' else [0]:
            d = 0
            for r in Lo.fatigue: x = r['d']['tower_fa_Nm'] * np.cos(a) + r['d']['tower_ss_Nm'] * np.sin(a) if ch == 'base' else r['d']['mudline_Nm']; rg, m, n = rainflow(x); d += dnv_D(rg / Z, n, t, sea) * r['reps']
            best = max(best, d)
        return best * dff
    sets = [Lo] + Lo.each(); wb = [weld(q, 'base', 10, .039496, False, 3) for q in sets]; wm = [weld(q, 'mud', 10, .055341, True, 3) for q in sets]; print('weld damage with factor 3: tower base', wb, 'mudline', wm)
    # base flange, dimensions from cad/support.py: M72 x 200
    n, d = 200, .072; As = 3460e-6; Fv = .7 * 1000e6 * As; wd = 5.1 * d; rb = 5 - .0395 - 2.05 * d; b = 2.05 * d + .0395 / 2; a = rb - (5 - wd); p = .15; Nw = 9.81 * (RNA['m'] + 853463)
    Zx = (4 * GF * Mb / (10 - .0395) - Nw) / n; Fb, Z1, Z2 = bolt(Zx, Fv, a, b, p); sc = 50e6 * (30 / 72)**.25 / 1.15; bd = []
    for L_ in sets:
        q = 0
        for r in L_.fatigue: x = mag(r['d']) * np.sign(r['d']['tower_fa_Nm']); Fs = bolt((4 * x / 9.96 - Nw) / n, Fv, a, b, p)[0]; rg, m, nn = rainflow(Fs / As); q += sn_damage(rg, nn, sc * .4**(1/3), 3., 5., 5e6) * r['reps']
        bd.append(q)
    print('flange: Z extreme %.0f kN, bolt %.0f of preload %.0f kN; opens from %.0f kN; bolt damage' % (Zx/1e3, float(Fb)/1e3, Fv/1e3, Z1/1e3), bd)
    # pile head: static solve on the soil springs, factored extreme
    pile = {}
    for nm, k in dict(published=dict(), sand=dict(law='api')).items():
        z, K, M, fx = beam_model(**k); i = int(np.argmin(abs(z + 30))); F = np.zeros(len(K)); H = GF * S * 1.6; F[6*i] = H; F[6*i+4] = GF * Mm; fr = np.setdiff1d(np.arange(len(K)), fx); u = np.zeros(len(K)); u[fr] = np.linalg.solve(K[np.ix_(fr, fr)], F[fr]); j = np.arange(i + 1)
        pr = np.array([k_soil(z[q], law=k.get('law', 'published'))[0] * u[6*q] for q in j]); dep = -30 - z[j]; C = (3.42, 4.0, 60.) ; pu = .9 * np.minimum((C[0] * dep + C[1] * 10) * 1e4 * dep, C[2] * 10 * 1e4 * dep)    # API sand 36 deg, submerged 10 kN/m3
        pile[nm] = dict(head=u[6*i], rot_deg=np.degrees(u[6*i+4]), toe=u[0], max_pressure_ratio=float(np.max(np.abs(pr[dep > 2]) / np.maximum(pu[dep > 2], 1)))); print('pile', nm, pile[nm])
    u0, v = rows[0], w; R.computed('base_moment', 'Highest tower base moment in the runs, before load factor', Mb, 'N m', was('analysis.support.base_moment') + f'in {f}'); R.computed('buckling_util', 'Highest buckling utilisation, EN 1993-1-6 class B', v['util'], '-', was('analysis.support.buckling_util') + f'With load factor 1.35 and material factor 1.1; strength formula from memory. The ring at 106 m has {rows[7]["util"]:.2f}, with its moment straight from the core; the others from thrust times arm. Can at z = {v["z"]:.0f} m, D/t = {v["D"]/v["t"]:.0f}')
    R.computed('ring_moment', 'Highest bending moment at the 106 m ring in the runs, before load factor', ring, 'N m', f'straight from the core, in {top}; the ring folds at 183 MN m with no safety factors (gust_buckling.py). In the parked 50 m/s storm it carries {core["dlc61_U50"]["ring"]/1e6:.0f}'); R.computed('seabed_moment', 'Highest bending moment at the sea bed in the runs, before load factor', Mm, 'N m', f'both directions together, in {sea}')
    R.computed('sigma_cr', 'Elastic critical stress of the lowest can, CalculiX', fe['base_80'], 'Pa', f'hand 0.605 E t/r = {u0["scr"]/1e6:.0f} MPa; coarser meshes {fe["base_36"]/1e6:.0f}, {fe["base_56"]/1e6:.0f}; both assume a perfect shell, a real one keeps about a quarter'); R.computed('weld_base', 'Tower base weld life, DNV curve D in air, design factor 3', 25 / wb[0], 'years', was('analysis.support.weld_base') + spread([25 / q for q in wb[1:]]) + 'Curve constants from memory')
    R.computed('weld_mud', 'Pile weld life at the mudline, curve D in sea water with cathodic protection, design factor 3', 25 / wm[0], 'years', was('analysis.support.weld_mud') + spread([25 / q for q in wm[1:]]) + f'Curve constants from memory; the reference says it was designed without fatigue'); R.computed('bolt_base', 'Tower base bolt life, category 50', 25 / bd[0], 'years', was('analysis.support.bolt_base') + spread([25 / q for q in bd[1:]]) + 'Flat, perfectly mated flanges; curve constants from memory')
    R.computed('pile_rot', 'Pile rotation at the sea bed at the factored extreme, published soil', pile['published']['rot_deg'], 'deg', was('analysis.support.pile_rot') + f'{pile["sand"]["rot_deg"]:.2f} deg in API dense sand; common installation-plus-permanent limit is 0.5 deg')
    R.data.update(rows=rows, fe=fe, weld=dict(base=wb, mud=wm), bolt=bd, pile=pile, flange=dict(Z=Zx, F=Fb, Z1=Z1)); R.save()
