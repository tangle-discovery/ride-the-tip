#!/usr/bin/env python3
"""Tower/monopile bending frequencies with and without soil: hand, own beam FE, CalculiX shell model."""
from model import *; from common import ccx
def f1(**k):
    z, K, M, fx = beam_model(**k); F, V = modes(K, M, fx, 6)
    d = [('fore-aft' if abs(V[-6, i]) > abs(V[-5, i]) else 'side-side') for i in range(6)]
    return F, d
def tower_only():
    """tower clamped at its own foot (z = 15 m), rotor locked: the case closest to the published 0.20 Hz"""
    z, K, M, _ = beam_model(base='fixed'); fx = np.arange(6 * (int(np.argmin(abs(z - 15))) + 1)); return modes(K, M, fx, 6)[0][0]
def hand():
    z = np.linspace(-30, 144.386, 2001); I = np.array([sec(q)[3] for q in z]); A = np.array([sec(q)[2] for q in z]); H = 174.386
    # unit load at the top: deflection by the moment-area integral; tower mass lumped at 0.24 of its total
    s = (144.386 - z); k = 1 / np.trapezoid(s**2 / (E * I), z); m = RNA['m'] + 0.24 * np.trapezoid(A * RHO * OUTFIT, z)
    return np.sqrt(k / m) / 2 / np.pi
def shell(nth=32, dz=3.0, base='soil', load=None, g=G_SOIL, imp=None, extra=None):
    """S8R model; returns deck text pieces. RNA = rigid body with six point masses that reproduce its mass and inertia."""
    z0 = -30. if base == 'fixed' else -75.; brk = [z for z in PZ[:-1] + TZ if z >= z0]; lev = [z0]; tz = []
    for a, b in zip(brk, brk[1:]):
        n = max(1, round((b - a) / dz)); lev += [a + (b - a) * i / 2 / n for i in range(1, 2 * n + 1)]; tz += [sec(.5 * (a + b))[1]] * n
    X, o = [], []; nid = {}
    for i, z in enumerate(lev):
        for j in range(2 * nth):
            if i % 2 and j % 2: continue
            nid[i, j] = len(X) + 1; th = np.pi * j / nth; r = wall(min(z, 144.38))[0] / 2; r += imp(z, th) if imp else 0
            X.append((r * np.cos(th), r * np.sin(th), z))
    o += ['*NODE, NSET=ALL'] + [f'{i+1}, {p[0]:.8f}, {p[1]:.8f}, {p[2]:.6f}' for i, p in enumerate(X)] + ['*ELEMENT, TYPE=S8R, ELSET=SHELL']; e = 0; sets = {}
    for i in range(0, len(lev) - 1, 2):
        for j in range(0, 2 * nth, 2):
            e += 1; q = lambda a, b: nid[a, b % (2 * nth)]
            o.append(f'{e}, ' + ', '.join(map(str, [q(i, j), q(i, j+2), q(i+2, j+2), q(i+2, j), q(i, j+1), q(i+1, j+2), q(i+2, j+1), q(i+1, j)]))); sets.setdefault(tz[i // 2], []).append(e)
    o += ['*MATERIAL, NAME=ST', '*ELASTIC', f'{E}, .3', '*DENSITY', f'{RHO*OUTFIT}']
    for k, (t, ids) in enumerate(sets.items()): o += [f'*ELSET, ELSET=T{k}', ccx.lines(ids), f'*SHELL SECTION, ELSET=T{k}, MATERIAL=ST', f'{t}']
    m, c = RNA['m'], RNA['c']; I = RNA['I']; Ic = I - m * np.array([c[1]**2 + c[2]**2, c[0]**2 + c[2]**2, c[0]**2 + c[1]**2]); s2 = Ic.sum() / 2 - Ic
    top = [nid[len(lev) - 1, j] for j in range(2 * nth)]; nn = len(X); ms = []
    for a in range(3):
        for sg in (1, -1): nn += 1; p = np.array([0, 0, 144.386]) + c; p[a] += sg * np.sqrt(3 * s2[a] / m); o += ['*NODE', f'{nn}, {p[0]:.6f}, {p[1]:.6f}, {p[2]:.6f}']; ms.append(nn)
    o += ['*ELEMENT, TYPE=MASS, ELSET=RNA'] + [f'{e+1+i}, {q}' for i, q in enumerate(ms)] + ['*MASS, ELSET=RNA', f'{m/6}']; e += 6
    # the nacelle is a stiff pin-jointed lattice of springs from the top ring to the six mass points (no expansion trouble with shells)
    even = top[::2]; rg = [(even[j], even[(j + len(even) // 2 + d) % len(even)]) for j in range(len(even)) for d in (0, 1)]
    pr = [(m_, t_) for m_ in ms for t_ in even] + rg
    o += ['*ELEMENT, TYPE=SPRINGA, ELSET=RIG'] + [f'{e+1+i}, {q[0]}, {q[1]}' for i, q in enumerate(pr)] + ['*SPRING, ELSET=RIG', '', '1.E11']; e += len(pr)
    i15 = int(np.argmin(np.abs(np.array(lev) - 15))); r15 = [nid[i15, j] for j in range(2 * nth)]; e0 = e
    wm = np.array([1/3 if j % 2 == 0 else 2/3 for j in range(2 * nth)]); 
    o += ['*ELEMENT, TYPE=MASS, ELSET=TP'] + [f'{e+1+i}, {q}' for i, q in enumerate(r15)] + ['*MASS, ELSET=TP', f'{1e5/len(r15)}']; e += len(r15)
    # hydrodynamic added mass and trapped water act on lateral motion only; put on as lumped masses (heave is irrelevant here)
    groups = {}
    for i, z in enumerate(lev):
        if -30 <= z <= 0 and i % 2 == 0:
            D, t, *_ = sec(z); dzl = (min(lev[min(i + 2, len(lev) - 1)], 0) - max(lev[max(i - 2, 0)], -30)) / 2
            groups[i] = 1025 * np.pi / 4 * (D**2 + (D - 2*t)**2) * dzl
    for i, mw in groups.items():
        ids = [nid[i, j] for j in range(0, 2 * nth, 2)]; o += [f'*ELEMENT, TYPE=MASS, ELSET=W{i}'] + [f'{e+1+k}, {q}' for k, q in enumerate(ids)] + [f'*MASS, ELSET=W{i}', f'{mw/len(ids)}']; e += len(ids)
    if base == 'fixed': o += ['*NSET, NSET=BASE', ccx.lines([nid[0, j] for j in range(2 * nth)]), '*BOUNDARY', 'BASE, 1, 6']
    else:
        for i, z in enumerate(lev):
            if z > -30 + 1e-6 or i % 2: continue
            L = (min(lev[i + 2], -30) - max(lev[max(i - 2, 0)], -75)) / 2 if z < -30 else (z - lev[i - 2]) / 2
            zs = z if -75 < z < -30 else (z + 0.0); kx, kz = k_soil(zs, g); ids = [nid[i, j] for j in range(0, 2 * nth, 2)]
            for ax, k in ((1, kx), (2, kx), (3, kz)): o += [f'*ELEMENT, TYPE=SPRING1, ELSET=K{i}_{ax}'] + [f'{e+1+q}, {v}' for q, v in enumerate(ids)] + [f'*SPRING, ELSET=K{i}_{ax}', f'{ax}', f'{k*L/len(ids)}']; e += len(ids)
    return o, dict(top=top, masses=ms, nel=e, X=X, nid=nid, lev=lev, nth=nth, tz=tz, sets=sets)
def shell_freq(**k):
    o, info = shell(**k); n = 'tower_' + '_'.join(str(v) for v in k.values()); b = ccx.run(n, '\n'.join(o + ['*STEP', '*FREQUENCY', '6', '*END STEP']) + '\n'); return ccx.eigen(b)
if __name__ == '__main__':
    R = Results('support', 'frequencies.py'); h = hand(); T = {}
    for n, k in dict(fixed=dict(base='fixed'), published_soil=dict(), soft_quarter_G=dict(g=35e6), stiff_double_G=dict(g=280e6), soil_wall_friction=dict(skin=True), api_sand=dict(law='api'), fixed_dry=dict(base='fixed', water=False), soil_with_weight=dict(P=RNA['m']*9.81)).items():
        F, d = f1(**k); T[n] = [(round(float(a), 4), b) for a, b in zip(F, d)]; print(n, T[n])
    conv = {dz: [float(x) for x in f1(dz=dz)[0][:4]] for dz in (8, 4, 2)}; print('mesh', conv, 'hand fixed', h)
    S = {}
    for k in (dict(base='fixed', nth=24, dz=4.0), dict(base='soil', nth=16, dz=6.0), dict(base='soil', nth=24, dz=4.0)): S[str(k)] = f = shell_freq(**k); print('ccx shell', k, f[:6])
    a = T['fixed'][0][0]; b = T['published_soil'][0][0]; sh = list(S.values())
    R.claim('freq_published', 'First tower fore-aft frequency (tower on a rigid base, HAWCStab2, 3 m/s)', 0.20, 'Hz', 'published', 'https://zenodo.org/records/4056090 COREWIND D1.1 Table 7 (PDF page 26)', 'aeroelastic, no pile, 2 decimals')
    tf = tower_only(); R.computed('freq_tower_only', 'First mode with the tower clamped at its foot, 15 m over water', tf, 'Hz', 'closest like-for-like to the published 0.20 Hz, which is given with the rotor turning at 3 m/s and rounded to two figures')
    R.computed('freq_fixed', 'First support mode, clamped at the mudline, as in the OpenFAST deck', a, 'Hz', f'hand {h:.3f}; CalculiX shell {sh[0][0]:.4f}; rigid rotor')
    R.computed('freq_soil', 'First support mode with the published soil springs', b, 'Hz', f'CalculiX shell {sh[2][0]:.4f}, which also feels vertical wall friction tilting the pile: beam with that added {T["soil_wall_friction"][0][0]:.4f}; the reference has no geotechnical data, only G = 140 MPa')
    R.computed('freq_soil_soft', 'First support mode with soil a quarter as stiff', T['soft_quarter_G'][0][0], 'Hz', 'sensitivity')
    R.computed('freq_soil_sand', 'First support mode in dense sand, API initial stiffness 22 MN/m3', T['api_sand'][0][0], 'Hz', 'closest to a real North Sea or US East Coast site')
    lo = 5 / 60; hi = 7.56 / 60; R.computed('margin_1P', 'First mode above 1P at 7.56 rpm (published soil)', 100 * (b / hi - 1), '%', f'1P band {lo:.3f}-{hi:.3f} Hz, 3P band {3*lo:.3f}-{3*hi:.3f} Hz: soft-stiff')
    R.data.update(tower_only=tf, cases=T, mesh=conv, hand_fixed=h, shell=S); R.save()
