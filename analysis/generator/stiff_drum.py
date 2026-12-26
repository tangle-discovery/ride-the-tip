#!/usr/bin/env python3
"""A drum stiff enough for our own machine. CalculiX shells on a regular polar mesh; the worst shape of each order n round the ring is found by
feeding the magnet pull of the last shape back in (power iteration), so the ratio is a true eigenvalue. Checked against the solid model of
own_drum.py on two shapes."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np; from common import *; from common import ccx
RM, RC, KM, E = 5.201, 1.9, 1.19e7 * 5.0789 / 5.201, 200e9; ACT = (.153 + .04, 2.323 + .04); LR = 2.478 + .04      # rim measured from the middle of an 82 mm disc
class Drum:
    def __init__(s, td=.0818, t=.1273, brake=.04, holes=True, ribs=None, box=None, out=None, rc=RC, rb=None, tin=None, nth=96, fz=1, tag='d'):
        """ribs = (n, thickness, depth in, depth out) on the hub side; box = (skin, depth, web, number of webs); out = (depth, thickness) outward flange on the open edge;
        rc = radius where the shaft flange lets go of the disc; rb = inner radius of the box; tin = thickness of the bare disc inside rb"""; s.rc = rc; rb = rb or rc
        s.tag, s.nth, s.X, s.id, s.el, s.sec = tag, nth, [], {}, [], {}; s.m2 = 2 * nth
        rd = np.r_[np.linspace(rc, 3.24, 3 * fz + 1) if rb == rc else np.r_[np.linspace(rc, rb, 2 * fz + 1), np.linspace(rb, 3.24, 2 * fz + 1)[1:]], np.linspace(3.24, 3.86, 2 * fz + 1)[1:], np.linspace(3.86, RM, 3 * fz + 1)[1:]]; zz = np.r_[0, ACT[0], np.linspace(ACT[0], ACT[1], 6 * fz + 1)[1:], LR]
        s.surf('DISC', td, [(r, 0.) for r in rd if r > rb - 1e-6], hole=holes); rx = rd[rd > rb - 1e-6]
        if rb > rc: s.surf('DISCIN', tin or td, [(r, 0.) for r in rd if r < rb + 1e-6])
        s.surf('RIM', t, [(RM, z) for z in zz]); s.zz = zz
        if brake: s.surf('BRAKE', brake, [(r, LR) for r in np.linspace(RM, 4.64, 2 * fz + 1)])
        if out: s.surf('OUT', out[1], [(r, LR) for r in np.linspace(RM, RM + .064 + out[0], fz + 1)])
        web = lambda n, prof, tk, nm: [s.web(nm, tk, rx, prof, (2 * i + 1) * nth // n) for i in range(n)]
        if ribs: n, w, d0, d1 = ribs; web(n, lambda r: d0 + (d1 - d0) * (r - rc) / (RM - rc), w, 'RIB')
        if box:
            tk, dp, tw, n = box; s.surf('SKIN', tk, [(r, -dp) for r in rx], hole=holes); s.surf('INNER', 1.5 * tw, [(rb, -q) for q in np.linspace(0, dp, 2)]); s.surf('OUTER', 2 * tw, [(RM, -q) for q in np.linspace(0, dp, 2)]); web(n, lambda r: dp, tw, 'RIB')
    def node(s, r, z, j):
        k = (round(r, 5), round(z, 5), j % s.m2)
        if k not in s.id: s.id[k] = len(s.X) + 1; a = np.pi * k[2] / s.nth; s.X.append((r * np.cos(a), r * np.sin(a), z))
        return s.id[k]
    def surf(s, nm, t, pts, hole=False):
        s.sec[nm] = t; p = [np.array(q) for q in pts]; tm = 0
        for a, b in zip(p, p[1:]):
            for j in range(0, s.m2, 2):
                if hole and 3.23 < a[0] < 3.85 and 3.23 < b[0] < 3.87 and (j // 2 + 2 * s.nth // 96) % (s.nth // 16) < 4 * s.nth // 96: continue
                c = (a + b) / 2; s.el.append((nm, [s.node(*a, j), s.node(*a, j + 2), s.node(*b, j + 2), s.node(*b, j), s.node(*a, j + 1), s.node(*c, j + 2), s.node(*b, j + 1), s.node(*c, j)], s.area(a, b) / s.nth, t))
    def area(s, a, b): return np.pi * (a[0] + b[0]) * np.hypot(*(a - b))
    def web(s, nm, t, rd, prof, j):
        s.sec[nm] = t
        for a, b in zip(rd, rd[1:]): c = (a + b) / 2; s.el.append((nm, [s.node(a, 0., j), s.node(b, 0., j), s.node(b, -prof(b), j), s.node(a, -prof(a), j), s.node(c, 0., j), s.node(b, -prof(b) / 2, j), s.node(c, -prof(c), j), s.node(a, -prof(a) / 2, j)], (b - a) * (prof(a) + prof(b)) / 2, t))
    def mass(s): return sum(a * t for _, _, a, t in s.el) * 7.85
    def ratio(s, n, its=5, sin=False):
        fix = sorted({v for k, v in s.id.items() if abs(k[0] - s.rc) < 1e-4 and abs(k[1]) < 1e-4}); o = ['*NODE, NSET=ALL'] + [f'{i+1}, {p[0]:.8f}, {p[1]:.8f}, {p[2]:.6f}' for i, p in enumerate(s.X)]; e = 0
        for nm in s.sec: o.append(f'*ELEMENT, TYPE=S8R, ELSET={nm}'); o += [f'{(e := e + 1)}, ' + ', '.join(map(str, c)) for m, c, _, _ in s.el if m == nm]
        o += ['*MATERIAL, NAME=ST', '*ELASTIC', f'{E}, .3'] + [q for nm, t in s.sec.items() for q in (f'*SHELL SECTION, ELSET={nm}, MATERIAL=ST', f'{t}')] + ['*NSET, NSET=HUB', ccx.lines(fix), '*BOUNDARY', 'HUB, 1, 6', '*STEP', '*STATIC', '*CLOAD']
        W = {}                                                           # area belonging to each rim node under the magnets
        for nm, c, a, t in s.el:
            if nm == 'RIM' and all(ACT[0] - 1e-4 < s.X[i-1][2] < ACT[1] + 1e-4 for i in c):
                for i, w in zip(c, [-1/12] * 4 + [1/3] * 4): W[i] = W.get(i, 0) + w * a
        th = {i: np.arctan2(s.X[i-1][1], s.X[i-1][0]) for i in W}; g = np.sin if sin else np.cos; u = {i: g(n * th[i]) * (s.X[i-1][2] / LR if n else 1) for i in W}; last = 0
        for it in range(its):
            f = {i: KM * W[i] * u[i] for i in W}; U = ccx.frd_fields(ccx.run(f'{s.tag}_{n}', '\n'.join(o + [q for i, v in f.items() for q in (f'{i}, 1, {v*np.cos(th[i]):.9g}', f'{i}, 2, {v*np.sin(th[i]):.9g}')] + ['*NODE FILE, OUTPUT=2D', 'U', '*END STEP']) + '\n'))[0]
            new = {i: U[i][0] * np.cos(th[i]) + U[i][1] * np.sin(th[i]) for i in W}; mu = sum(W[i] * new[i]**2 for i in W) / sum(W[i] * new[i] * u[i] for i in W); u = {i: v / mu for i, v in new.items()}
            if abs(mu / last - 1 if last else 1) < 2e-3: break
            last = mu
        return mu
TODAY, NEW = {}, dict(td=.04, tin=.1, box=[.025, .5, .015, 16], brake=.1, out=[.3, .06], rc=2.05, rb=2.56)      # what cad/drivetrain.py drew first; the proposal, fitted round the hub casting
if __name__ == '__main__':
    old = AN / 'generator/results_stiff_drum.json'                       # 'claims' as argument: rewrite the claims from the stored runs
    if sys.argv[1:] == ['claims']: out = {k: dict(v, ratio={int(n): q for n, q in v['ratio'].items()}) for k, v in json.loads(old.read_text())['data']['out'].items()}; todo = {}; sys.argv.pop()
    else: out = None
    if out is None: todo, out = json.loads(sys.argv[1]) if len(sys.argv) > 1 else dict(today=TODAY, new=NEW, new_fine=dict(NEW, fz=2)), {}
    for nm, k in todo.items(): d = Drum(tag='drum_' + nm, **k); out[nm] = dict(k, steel_t=d.mass(), ratio={n: float(d.ratio(n)) for n in (1, 2, 3)}); print(nm, k, 'steel %.1f t' % out[nm]['steel_t'], {n: round(v, 3) for n, v in out[nm]['ratio'].items()}, flush=True)
    if len(sys.argv) == 1:
        R = Results('generator', 'stiff_drum.py'); so = json.loads((AN / 'generator/results_drum_check.json').read_text())['data']['out']['o4']['ratio']; S = json.loads((AN / 'generator/results_own_drum.json').read_text())['data']['out']['new3']['ratio']; T, N, F = out['today'], out['new'], out['new_fine']; w = max(N['ratio'].values())
        R.computed('drum_published', 'Drawn as published, with one disc at one end, this rotor drum is softer than the pull of its own magnets: 2.1 to 2.8 times too soft to stay round and square, in two codes', so[0], 'x', f"oval; tipping {so[2]:.2f} (solids, NGSolve). CalculiX shells: 2.79 and 2.13. The design tool's open source checks that the drum does not swell. It works out the force on an off-centre rotor and then multiplies its effect by zero. We could not read the design report, which may describe a stiffener. Tool read: WISDEM commit 552bb4a, newer than the version the design was made with; the same lines stand in release 3.0.0")
        R.computed('drum_today', 'The same ratio for the first drum we drew ourselves', max(T['ratio'].values()), 'x', f"tipping; oval {T['ratio'][2]:.2f}; {T['steel_t']:.0f} t of steel")
        R.computed('drum_new', 'The same ratio for our stiffened drum: boxed disc, thicker brake ring, flange on the open edge', w, 'x', f"oval; tipping {N['ratio'][1]:.2f}; finer mesh {max(F['ratio'].values()):.2f}. Below 1 the drum holds. Solids (NGSolve) {S[0]:.2f} and {S[2]:.2f}")
        R.computed('drum_new_steel', 'Steel the stiffening adds', N['steel_t'] - T['steel_t'], 't', f"{N['steel_t']:.0f} t against {T['steel_t']:.0f} t, magnets not counted in either"); R.data.update(out=out); R.save()
