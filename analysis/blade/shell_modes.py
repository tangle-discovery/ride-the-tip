#!/usr/bin/env python3
"""Second code for the blade frequencies: CalculiX shell model of the whole blade, layup taken element by element.
No beam theory and no section integration: S8R shells on the airfoil surface with two shear webs. Each element carries the
membrane stiffness and mass of its real stack; wall thickness is held at one value so the element bending stiffness is only
representative (it matters for panels, not for the global modes)."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from common import *; from common import ccx; import section as S
g = S._load(); Z = g['zmax']
def T0_(e): return float(np.interp(e, [0, .6, .9, 1], [.05, .05, .02, .008]))     # wall thickness of the shell elements (membrane stiffness is kept)
MAT = {m['name']: m for m in ontology()['materials']}
def Q(name):
    m = MAT[name]; f = lambda v: v if isinstance(v, list) else [v] * 3
    E1, E2 = f(m['E'])[:2]; n = f(m['nu'])[0]; G = f(m['G'])[0]; d = 1 - n * n * E2 / E1
    return np.array([E1 / d, E2 / d, n * E2 / d, G]), m['rho']
QM = {n: Q(n) for n in MAT}

def stack(eta, s, web=None):
    A = np.zeros(4); rho = 0; t = 0; ez = 0
    for l in g['layers']:
        if (l.get('web') or None) != web: continue
        th = S.gv(l['thickness'], eta)
        if th <= 0: continue
        if web is None and not S.anchor(eta, l['start_nd_arc']) <= s <= S.anchor(eta, l['end_nd_arc']): continue
        q, r = QM[l['material']]; A += q * th; rho += r * th; ez += q[0] * th * (t + th / 2); t += th
    return A, rho, ez / A[0] if A[0] else 0.

def model(ns=60, dens=1.0):
    eta = np.linspace(0, .985, 2 * ns + 1)                              # the last 1.8 m, where the chord closes, is left off (20 kg)
    H = lambda n, h, e: S.gv(g['anch'][n][h], e); W0 = 0.08
    segs = [max(1, round(k * dens)) for k in (2, 5, 1, 2, 1, 3, 2, 2, 3, 1, 2, 1, 5, 2)]
    def keys(e):
        w0a, w0b, w1a, w1b = H('web0', 'start_nd_arc', e), H('web0', 'end_nd_arc', e), H('web1', 'start_nd_arc', e), H('web1', 'end_nd_arc', e)
        L = lambda n, h: S.anchor(e, dict(anchor=dict(name=n, handle=h)))
        k = [0, max(L('TE_reinforcement_SS', 'end_nd_arc'), .05), L('Spar_Cap_SS', 'start_nd_arc'), w1a, w0a, L('Spar_Cap_SS', 'end_nd_arc'), min(L('LE_reinforcement', 'start_nd_arc'), .47), .5,
             max(L('LE_reinforcement', 'end_nd_arc'), .53), L('Spar_Cap_PS', 'start_nd_arc'), w0b, w1b, L('Spar_Cap_PS', 'end_nd_arc'), min(L('TE_reinforcement_PS', 'start_nd_arc'), .95), 1]
        k = np.array(k); 
        for i in range(1, len(k) - 1): k[i] = max(k[i], k[i-1] + .006)
        for i in range(len(k) - 2, 0, -1): k[i] = min(k[i], k[i+1] - .006)
        return k
    nc = 2 * sum(segs); nodes = {}; X = []; nid = {}
    def node(key, x):
        if key not in nid: X.append(x); nid[key] = len(X)
        return nid[key]
    webn = max(2, round(4 * dens)); grid = []; wgrid = []
    kk = [keys(e) for e in eta]; pos = np.r_[0, np.cumsum(segs)] * 2
    for i, e in enumerate(eta):
        P = S.outline(e); a = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; L = a[-1]
        s = np.concatenate([np.linspace(kk[i][j], kk[i][j+1], 2*n + 1)[:-1] for j, n in enumerate(segs)])
        P2 = np.c_[np.interp(s * L, a, P[:, 0]), np.interp(s * L, a, P[:, 1])]; P2[0] = .5 * (P[0] + P[-1])
        # put the mesh on the stiffness-weighted depth of the wall, smoothed over one element
        dp = np.array([.5 * (stack(e, q - .008)[2] + stack(e, min(q + .008, 1))[2]) if 0 < q < 1 else 0.0 for q in s])
        tn = np.roll(P2, -1, 0) - np.roll(P2, 1, 0); tn /= np.hypot(*tn.T)[:, None]; nr = np.c_[tn[:, 1], -tn[:, 0]]
        if ((P2.mean(0) - P2) * nr).sum() < 0: nr = -nr
        nr[0] = 0; other = np.interp(1 - s, s, P2[:, 0]); dep = np.minimum(dp, .25 * np.abs(P2[:, 0] - other) + 1e-4 * 0)
        dep = np.where(np.abs(s - .5) < .06, dp, dep) if e < .9 else dep
        P2 = P2 + nr * dep[:, None]
        th = np.radians(S.gv(g['shape']['twist'], e)); R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])   # local (x',y') to blade frame
        pre = np.interp(e, g['axis']['x']['grid'], g['axis']['x']['values'])
        B = P2 @ np.array([[np.cos(th), np.sin(th)], [-np.sin(th), np.cos(th)]]); B[:, 0] += pre
        grid.append([(tuple([*b, e * Z])) for b in B])
    els = []; info = []
    N = lambda i, j: node(('s', i, j % nc), grid[i][j % nc])
    def quad(n8, info_): els.append(n8); info.append(info_)
    for i in range(0, 2 * ns, 2):
        em = eta[i + 1]; k = kk[i + 1]
        for j in range(0, nc, 2):
            sg = np.searchsorted(pos, j, 'right') - 1; f = (j + 1 - pos[sg]) / (2 * segs[sg]); sm = k[sg] + f * (k[sg+1] - k[sg])
            quad([N(i, j), N(i, j+2), N(i+2, j+2), N(i+2, j), N(i, j+1), N(i+1, j+2), N(i+2, j+1), N(i+1, j)], (em, sm, None))
        if em < W0: continue
        for w, (ja, jb) in dict(web1=(pos[3], pos[11]), web0=(pos[4], pos[10])).items():
            def Wn(ii, q):
                if q == 0: return N(ii, ja)
                if q == 2 * webn: return N(ii, jb)
                a, b = np.array(grid[ii][ja]), np.array(grid[ii][jb]); return node((w, ii, q), tuple(a + (b - a) * q / 2 / webn))
            for q in range(0, 2 * webn, 2):
                if stack(em, 0, w)[1] == 0: continue
                quad([Wn(i, q), Wn(i, q+2), Wn(i+2, q+2), Wn(i+2, q), Wn(i, q+1), Wn(i+1, q+2), Wn(i+2, q+1), Wn(i+1, q)], (em, 0, w))
    X = np.array(X); o = ['*NODE, NSET=ALL'] + [f'{i+1}, {x:.6f}, {y:.6f}, {z:.6f}' for i, (x, y, z) in enumerate(X)] + ['*ELEMENT, TYPE=S8R, ELSET=EALL']
    o += [f'{i+1}, ' + ', '.join(map(str, e)) for i, e in enumerate(els)]
    o += ['*NODAL THICKNESS'] + [f'{i+1}, {T0_(p[2]/Z):.6f}' for i, p in enumerate(X)]
    cache = {}
    for i, (e, s, w) in enumerate(info): cache.setdefault(tuple(np.round(np.r_[stack(e, s, w)[0] / 1e3, stack(e, s, w)[1]], 3)) + (e, w), []).append(i)
    mass = 0
    for m, (key, ids) in enumerate(cache.items()):
        A = np.array(key[:4]) * 1e3; rho = key[4]; T0 = T0_(key[5]); E1 = (A[0] * A[1] - A[2]**2) / A[1] / T0; E2 = (A[0] * A[1] - A[2]**2) / A[0] / T0; nu = A[2] / A[1]; G = A[3] / T0
        o += [f'*ELSET, ELSET=S{m}', ccx.lines([i + 1 for i in ids]), f'*MATERIAL, NAME=M{m}', '*ELASTIC, TYPE=ENGINEERING CONSTANTS',
              f'{E1:.5e}, {E2:.5e}, {E2:.5e}, {nu:.4f}, {nu:.4f}, 0.3, {G:.5e}, {G:.5e}', f'{E2/2.6:.5e}', '*DENSITY', f'{rho/T0:.5e}']
        for i in ids:                                                    # one orientation per element: 1 = span, 2 = round the section
            c = X[np.array(els[i][:4]) - 1]; t = .5 * (c[1] + c[2] - c[0] - c[3]); z = .5 * (c[2] + c[3] - c[0] - c[1])
            o += [f'*ORIENTATION, NAME=O{i+1}', ', '.join(f'{v:.5f}' for v in np.r_[z / np.linalg.norm(z), t / np.linalg.norm(t)]),
                  f'*ELSET, ELSET=E{i+1}', f'{i+1}', f'*SHELL SECTION, ELSET=E{i+1}, MATERIAL=M{m}, NODAL THICKNESS, ORIENTATION=O{i+1}', f'{T0}']
            mass += rho * np.linalg.norm(np.cross(c[2] - c[0], c[3] - c[1])) / 2
    root = [i + 1 for i, p in enumerate(X) if p[2] < 1e-6]
    o += ['*NSET, NSET=ROOT', ccx.lines(root), '*BOUNDARY', 'ROOT, 1, 6', '*STEP', '*FREQUENCY', '14', '*NODE FILE, OUTPUT=2D', 'U', '*END STEP']
    return '\n'.join(o) + '\n', X, mass, len(els)

def solve(ns, dens):
    t, X, mass, ne = model(ns, dens); b = ccx.run(f'blade_shell_{ns}', t); f = ccx.eigen(b); D = ccx.frd_fields(b)
    out = []; tip = [i + 1 for i, p in enumerate(X) if p[2] > .95 * Z]
    for fr, d in zip(f, D):
        # rigid-body fit of every spanwise band would be better; the tip band is enough to name the mode
        U = np.array([d.get(i, [0, 0, 0]) for i in tip])[:, :3]; P = X[np.array(tip) - 1]; u = U.mean(0); r = P - P.mean(0)
        rot = (r[:, 0] * U[:, 1] - r[:, 1] * U[:, 0]).sum() / (r[:, 0]**2 + r[:, 1]**2).sum()
        amp = np.abs([u[0], u[1], 2 * rot]); out.append((round(float(fr), 4), ('flap', 'edge', 'torsion')[int(np.argmax(amp))]))
    return out, mass, ne
if __name__ == '__main__':
    R = Results('blade', 'shell_modes.py'); res = {}
    for ns, d in ((30, .6), (60, 1.0)):
        o, m, ne = solve(ns, d); print(ns, ne, 'elements, mass', round(m), o); res[ne] = dict(modes=o, mass=m)
    o = list(res.values())[-1]['modes']; first = lambda k: next((f for f, n in o if n == k), None)
    b = json.loads((AN / 'blade/results_beam_modes.json').read_text())['data']['published']
    for k in ('flap', 'edge', 'torsion'):
        if first(k): R.computed(f'freq_{k}_shell', f'Blade first {k} frequency, CalculiX shell model of the layup', first(k), 'Hz', f'published {b[k]:.3f} Hz; gap {100*(first(k)/b[k]-1):+.1f} %')
    R.data.update(meshes=res); R.save()
