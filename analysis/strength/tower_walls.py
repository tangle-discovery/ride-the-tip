#!/usr/bin/env python3
"""The walls the tower needs, ring by ring: strength of every can (EN 1993-1-6, class B, written out in ring_buckle.py) against the moments of the stop with the grid gone, the gust with the grid gone and the storm
(tower_stop.mjs, computed with these very walls and weights), and the first beat with soil (tower_beat.py). Characteristic value of a case: mean of the highest half of the peaks of its winds (IEC 61400-1 for load cases 2.1 and 5.1, from memory).
  python tower_walls.py FILE.jsonl ...  -> table;   python tower_walls.py limits  -> ring_limits.json"""
import sys, json; from pathlib import Path; HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parent), str(HERE.parent / 'support')]
import numpy as np, tower_beat as tb, ring_buckle as rb
Z = [15, 28, 41, 54, 67, 80, 93, 106, 119, 132, 144.386]; D = [10, 10, 9.926, 9.443, 8.833, 8.151, 7.390, 6.909, 6.748, 6.572, 6.5]; T0 = [39.496, 36.456, 33.779, 32.192, 30.708, 29.101, 27.213, 24.009, 20.826, 23.998]   # published outside and walls, mm: also the drawn ones
GS = dict(stop=1.35, storm=1.35, gust=1.1); G, GW, GM = 9.81, 1.1, 1.1
HEAD = {'drawn': tb.M0, 'clean': tb.M0 - tb.FAULTS['top']}
def above(z, w, walls=None):
    """weight above a height, N (tower part from the weighed rows)"""
    q = np.linspace(z, 144.386, 400); r = tb.ROW; j = np.clip(np.searchsorted(r[:, 0], q, 'right') - 1, 0, len(r) - 1); mu = r[j, 3].copy()
    for lo, hi, f in walls or []: k = (q >= lo) & (q < hi); mu[k] += 7850 * np.pi * r[j, 1][k] * r[j, 2][k] / 1e3 * (f - 1)
    return (HEAD[w] + np.trapezoid(mu, q)) * G
def used(z, d, t, M, w, f, walls=None, Q=25.):
    """share of the design strength: moment M (characteristic, N m) x f and weight x 1.1 against the buckling stress / 1.1"""
    A = np.pi / 4 * (d**2 - (d - 2 * t)**2); W = np.pi / 32 * (d**4 - (d - 2 * t)**4) / d; return (M * f / W + above(z, w, walls) * GW / A) * GM / rb.ec3(d, t, Q)[1]
def need(z, d, M, w, f, u=1., walls=None):
    a, b = .008, .15
    for _ in range(40): c = (a + b) / 2; a, b = (c, b) if used(z, d, c, M, w, f, walls) > u else (a, c)
    return b
def top_half(v): v = np.sort(v)[::-1]; return float(v[:max(1, (len(v) + 1) // 2)].mean())
def case(j): return 'storm' if j.get('storm') else 'gust' if j.get('gust') else 'stop'
def table(files):
    """{(program, weights, case): {(wind, moment of the gust): characteristic moments at the ten rings, highest speed ...}}"""
    g = {}
    for f in files:
        for l in open(f):
            j = json.loads(l); assert not j['broken'], j; g.setdefault((j['name'], j['weights'], case(j)), {}).setdefault((j['U'], j.get('gust')), {})[j['seed']] = j
    pick = lambda k: max if k == 'gust' else top_half
    return {k: {u: dict(n=len(v), M=[pick(k[2])([q['M'][i] for q in v.values()]) for i in range(10)], seabed=pick(k[2])([q['seabed'] for q in v.values()]), rpm=max(q['rpm'] for q in v.values()), root=max(q['root'] for q in v.values())) for u, v in c.items()} for k, c in g.items()}
def walls(t, program, w='drawn', gust=None):
    """mm at the foot of each can for storm, stop and gust, and which decides. The weight of the thicker cans is counted"""
    W = [(67, 80, 1.05), (80, 93, 1.1), (93, 106, 1.15), (106, 119, 1.25), (119, 132, 1.35), (132, 145, 1.1)]; o = []
    for i in range(10):
        c = {}
        for (n, w_, k), v in t.items():
            if w_ != w or not (k == 'storm' or n == program): continue
            for u, q in v.items(): c[f'{k} {u[0]}'] = max(c.get(f'{k} {u[0]}', 0), 1e3 * need(Z[i], D[i], q['M'][i] * 1e6, w, GS[k], walls=W))
        n = max(c, key=c.get); o.append(dict(z=Z[i], top=Z[i + 1], before=T0[i], need=round(c[n], 1), by=n, all={a: round(b, 1) for a, b in c.items()}))
    return o
def limits():
    """what every ring of the weighed tower carries (run/machine_drawn.json) -> ring_limits.json, read by run/"""
    r = tb.ROW; o = []
    for i in range(len(r) - 1):
        if r[i, 0] < 15 - 1e-6 or r[i + 1, 0] - r[i, 0] < .01: continue
        z, d, t = r[i, 0], r[i, 1], r[i, 2] / 1e3; N = tb.M0 * G + np.trapezoid(np.interp(q := np.linspace(z, 144.386, 600), r[:, 0], r[:, 3]), q) * G; A = np.pi / 4 * (d**2 - (d - 2 * t)**2); W = np.pi / 32 * (d**4 - (d - 2 * t)**4) / d
        o.append(dict(z=round(float(z), 2), D_m=round(float(d), 4), wall_mm=round(float(r[i, 2]), 3), weight_above_t=round(float(N / G / 1e3), 1), A_m2=round(float(A), 5), W_m3=round(float(W), 5), resistance_MPa=round(float(rb.ec3(d, t)[1] / 1e6), 2), carries_MNm=round(float(rb.moment(d, t, N) / 1e6), 2)))
    (HERE / 'ring_limits.json').write_text(json.dumps(dict(what='bending moment at which the wall of the tower buckles at the foot of every can: EN 1993-1-6 annex D, fabrication class B, yield 345 MPa, formula from memory; walls and weights as weighed in run/machine_drawn.json; no factors in carries_MNm; computed, nothing was built (analysis/strength/tower_walls.py limits)', gamma_material=GM, gamma_weight=GW, gamma_load=GS, rings=o), indent=1)); return o
if __name__ == '__main__':
    if sys.argv[1:] == ['limits']: [print(q) for q in limits()]; sys.exit()
    t = table(sys.argv[1:])
    for k, c in sorted(t.items(), key=str):
        for u, v in sorted(c.items(), key=str): print(*k, u, 'winds', v['n'], 'rpm', v['rpm'], 'root', round(v['root']), 'bed', round(v['seabed']), [round(x) for x in v['M']])
    for p in sorted({k[0] for k in t if k[2] != 'storm'}):
        print('---', p, '| cases', sorted({f'{k[2]} {u[0]}' for k in t if k[0] == p for u in t[k]}))
        for q in walls(t, p): print(q['z'], 'to', q['top'], 'before', q['before'], 'needs', q['need'], 'by', q['by'], q['all'])
