#!/usr/bin/env python3
"""The one list of walls for tower, transition piece and pile. Each can is thick enough for buckling (stop and gust with the grid lost, extreme turbulence, storm with the sea of run/storm_sea.json) and for 25 years of its ring weld ground flush
(curve C1, design factor 3, loads x 1.11); then no wall is more than 10 % thicker than its neighbour (the ring welds stay within the misalignment the curve allows: DNV-RP-C203, from memory), and the first beat with soil is checked.
  The storm files are compulsory; a sea above 12 m counts as the ceiling and is left out of the design.
  python walls_list.py HEAD_t STORM.jsonl ...  -> results_walls_list.json.   Nothing was built."""
import sys, json, copy; args = sys.argv[1:]; sys.argv = sys.argv[:1]
import tower_curve as tc; from tower_curve import *
Z_T = [15, 28, 41, 54, 67, 80, 93, 106, 119, 132, 144.386]; Z_P = [-75, -60, -54, -48, -45, -42, -39, -36, -33, -30, -26.5, -23.5, -20, -15, -10, -5, 0, 5, 10, 15]
def rows(edges):
    o = []
    for a, b in zip(edges[:-1], edges[1:]):
        k = int(np.clip(np.searchsorted(PUB[:, 0], (a + b) / 2, 'right') - 1, 0, len(PUB) - 1)); q = PUB[k].copy(); D = lambda z: float(np.interp(z, PUB[:, 0], PUB[:, 1])); o += [[a, D(a), *q[2:]], [b, D(b), *q[2:]]]
    return np.array(o)
PUB = tb.ROW.copy(); tb.ROW = tc.R = rows(sorted(set(Z_P + Z_T)))
def renew():
    R = tc.R; tc.CAN = [(a[0], b[0], a[1], b[1], a[2] / 1e3) for a, b in zip(R[:-1:2], R[1::2])]; tc.n = len(tc.CAN); tc.T0 = np.array([c[4] for c in tc.CAN]); tc.LO = np.array([c[0] for c in tc.CAN]); tc.HI = np.array([c[1] for c in tc.CAN]); tc.MU = R[::2, 3].copy(); tc.MU[-1] -= (DAMPER + 1.6e3) / (tc.HI[-1] - tc.LO[-1]); tc.LIFE.clear()
renew()
def even(t, r=1.1):
    """raise thinner neighbours until no step is over 10 %. At 5 and 15 m a bolted flange stands between"""
    t = t.copy()
    for _ in range(40):
        for i in range(len(t) - 1):
            if tc.LO[i + 1] in (5., 15.): continue
            t[i] = max(t[i], np.ceil(t[i + 1] / r * 1e3) / 1e3); t[i + 1] = max(t[i + 1], np.ceil(t[i] / r * 1e3) / 1e3)
    return t
def share(M, t, i, only=None):
    """used part of the buckling strength of can i and the case"""
    z = tc.LO[i] + .1; D = float(np.interp(z, tc.R[:, 0], tc.R[:, 1])); add = STEEL_(t); up = (M + sum((tc.MU[j] + add[j] / (tc.HI[j] - tc.LO[j])) * (tc.HI[j] - max(tc.LO[j], z)) for j in range(tc.n) if tc.HI[j] > z)) * G * 1.1; mom, k = extreme(z, 'now'); return (mom / WZ(D, t[i]) + up / AREA(D, t[i])) * 1.1 / rb.ec3(D, t[i], 25.)[1], k
STEEL_ = lambda t: np.array([7850 * (AREA((c[2] + c[3]) / 2, t[i]) - AREA((c[2] + c[3]) / 2, tc.T0[i])) * (c[1] - c[0]) for i, c in enumerate(tc.CAN)]); tc.STEEL = STEEL_
HOLE = dict(w=.416, h=1.4, z=-25., k=1 + 2 * .208 / .7 + .2)      # true upright ellipse in tension along its long axis: 1 + 2 x half width / half height (Inglis), + 0.2 for the cable's slanted way through (guess); a slot with straight sides is worse, 1 + 2 sqrt(radius / half height)
def hole(t):
    """life of the edge of the sea-cable holes, ground plate, curve C1 in sea water with anodes, factor 3, loads x 1.11"""
    rg, H = swings(HOLE['z']); W = WZ(10., t) * (1 - HOLE['w'] * 2 / (np.pi * 10) * 2); return 25 / max(damage(LIFE_LOAD * HOLE['k'] * rg / W, h, 'C1 sea, protected', t, 3.) for h in H)
if __name__ == '__main__':
    M = float(args[0]) * 1e3; ex = tw.table(args[1:]) if args[1:] else {}; old = dict(tc.TAB); mild = {k: {u: v for u, v in c.items()} for k, c in ex.items()}; st = {}
    for f in args[1:]:
        for l in open(f): j = json.loads(l); st.setdefault((j.get('Hs', 9), j.get('Tp', 13)), []).append(j)
    line = {k: dict(M=[tw.top_half([q['M'][i] for q in v]) for i in range(10)], seabed=tw.top_half([q['seabed'] for q in v]), n=len(v)) for k, v in st.items()}
    for k, v in line.items(): print('storm sea', k, 'winds', v['n'], 'bed', round(v['seabed']), [round(x) for x in v['M']])
    out = {}; calm = [k for k in line if k[0] < 12]; assert calm, 'give the storm runs: without them the walls near the top come out too thin'
    for name, seas in (('design', calm), *([('ceiling 16.5 m', list(line))] if len(line) > len(calm) else [])):
        tc.TAB = {**old, **{('storm', 'drawn', 'storm'): {(50 + i / 100, None): line[k] for i, k in enumerate(seas)}}} if seas else old
        t, why = floor(M, 'flush', 'now'); t1 = np.maximum(even(t), 0); f = beat(M, t1); P1 = tb.P1; t2 = t1
        if f < 1.07 * P1: t2, f = stiffen(M, t1, 1.07 * P1); t2 = even(t2)
        f = beat(M, t2); S_ = STEEL_(t2).sum() / 1e3; u = [share(M, t2, i) for i in range(tc.n)]; L = [life_wall(i, 'flush') for i in range(tc.n)]; print(f'--- {name}: head {M/1e3:.0f} t, steel over the weighed walls {S_:+.0f} t, beat {f:.4f} Hz, {100*(f/P1-1):+.1f} %')
        for i in range(tc.n): print(f'{tc.LO[i]:7.1f} to {tc.HI[i]:7.1f}  was {1e3*tc.T0[i]:5.1f}  now {1e3*t2[i]:5.1f}  life needs {1e3*L[i]:5.1f}  strength used {u[i][0]:.2f} ({u[i][1]})')
        out[name] = dict(z=tc.LO.tolist(), top=tc.HI.tolist(), was_mm=(1e3 * tc.T0).round(1).tolist(), wall_mm=(1e3 * t2).round(1).tolist(), life_needs_mm=[round(1e3 * x, 1) for x in L], used=[round(float(a), 3) for a, _ in u], case=[b for _, b in u], steel_t=S_, Hz=f, margin=100 * (f / P1 - 1), head_t=M / 1e3)
        if name != 'design':
            d = out['design']['wall_mm']; ud = [share(M, np.array(d) / 1e3, i) for i in range(tc.n)]; k = max(range(tc.n), key=lambda i: ud[i][0]); print(f'the design walls under the ceiling sea: at most {ud[k][0]:.2f} at {tc.LO[k]:.0f} m ({ud[k][1]})'); out['design']['used_in_16.5_m'] = [round(float(a), 3) for a, _ in ud]
    out['cable_hole'] = {f'{q} mm': round(float(hole(q / 1e3)), 1) for q in (100, 110, 120, 130, 140, 150, 160)}; print('sea-cable hole, years:', out['cable_hole'], 'peak factor', round(HOLE['k'], 2)); (HERE / 'results_walls_list.json').write_text(json.dumps(out, indent=1))
