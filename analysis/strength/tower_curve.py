#!/usr/bin/env python3
"""The lightest tower, transition piece and pile that carry a head of 1,200 to 1,450 t: every can thick enough for buckling (EN 1993-1-6, class B) and for 25 years of its ring weld with the loads x 1.11,
and the first beat with soil 10 % (second line 7 %) above one turn of the rotor. Steel for the beat goes, 3 mm at a time, to the can that lifts the beat most per tonne. Without the damper of 35.3 t in the tower's top.
  python tower_curve.py [as_laid|flush] [now|slow] [plain] [sea15]   -> results_tower_curve.json (all four when nothing is given)
as_laid, flush: ring welds left as laid (curve D) or ground (C1), nothing else welded on or drilled. now, slow: the control as it is with the grid lost, or the slower pitch stop of tower_stop.mjs, which is not yet shown to hold in all winds.
Not in it: a heavier head and a stiffer tower change the swings themselves (the moments are those of the drawn machine); the door, flanges, necks and studs; the weight of a thicker flange. No can is made thinner than drawn. Nothing was built."""
import sys, json; from pathlib import Path; HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parent), str(HERE.parent / 'support'), str(HERE)]
import numpy as np, tower_beat as tb, tower_walls as tw, ring_buckle as rb, standing_line as S, model as m
from base import damage, spectrum, LIFE_LOAD
if 'plain' in sys.argv: LIFE_LOAD = 1.                                 # what the 11 % cost
SEA = 1.5 if 'sea15' in sys.argv else 1.                               # factor on the part of the sea-bed moment that the wind and the tower's motion do not explain (the straight line through hub and tower foot, prolonged); what larger waves add to the tower's own swinging is not in it
assert abs(tb.ROW[1, 0] + 30) < .01; R = tb.ROW = np.vstack([np.array([[q, *tb.ROW[0, 1:]] for a, b in ((-75, -60), (-60, -50), (-50, -45), (-45, -40), (-40, -35), (-35, -30)) for q in (a, b)]), tb.ROW[2:]])     # the lowest can of the drawing is 45 m long: cut in six, so that its wall can follow the moment
CAN = [(a[0], b[0], a[1], b[1], a[2] / 1e3) for a, b in zip(R[:-1:2], R[1::2])]; n = len(CAN); T0 = np.array([c[4] for c in CAN]); LO = np.array([c[0] for c in CAN]); HI = np.array([c[1] for c in CAN]); DAMPER = 35.3e3; G = 9.81
MU = R[::2, 3].copy(); MU[-1] -= DAMPER / (HI[-1] - LO[-1])
AREA = lambda D, t: np.pi / 4 * (D**2 - (D - 2 * t)**2); WZ = lambda D, t: np.pi / 32 * (D**4 - (D - 2 * t)**4) / D
STEEL = lambda t: np.array([7850 * (AREA((c[2] + c[3]) / 2, t[i]) - AREA((c[2] + c[3]) / 2, T0[i])) * (c[1] - c[0]) for i, c in enumerate(CAN)])     # kg more than drawn
def beat(M, t, base='soil'):
    """first beat, Hz, scaled as in tower_beat.py"""
    keep = R[-2:, 3].copy(); R[-2:, 3] = MU[-1]
    try: return tb.first(base, less_top=tb.M0 - M, wall=lambda z: float((t / T0)[int(np.clip(np.searchsorted(LO, z, 'right') - 1, 0, n - 1))]))[0] * CAL
    finally: R[-2:, 3] = keep
CAL = .1405 / tb.first('fixed')[0]
def ground():
    """bending moment below the sea bed over that at the sea bed: beam on the soil springs, pushed at the tower's top"""
    z, K, _, fx = m.beam_model(base='soil', law='published'); z = np.asarray(z); F = np.zeros(K.shape[0]); F[6 * (len(z) - 1)] = 1.; fx = np.asarray(fx); free = np.nonzero(fx)[0] if fx.dtype == bool else (fx.astype(int) if len(fx) > len(F) / 2 else np.setdiff1d(np.arange(len(F)), fx.astype(int))); u = np.zeros(len(F)); u[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])
    th = u[4::6]; zm = (z[1:] + z[:-1]) / 2; EI = np.array([(lambda D, t: np.pi / 64 * (D**4 - (D - 2 * t)**4))(np.interp(q, R[:, 0], R[:, 1]), T0[int(np.clip(np.searchsorted(LO, q, 'right') - 1, 0, n - 1))]) for q in zm]); M = np.abs(EI * np.diff(th) / np.diff(z)); return zm, M / np.interp(-30., zm, M)
ZG, MG = ground()
TAB = tw.table([str(HERE / 'evidence/strength-tower-4.jsonl')])
def extreme(z, ctrl):
    """design bending moment at a height, N m, and its case"""
    below = float(np.interp(z, ZG, MG)) if z < -30 else 1.; q = max(z, -30.); o = {k: v for k, v in S.M_at(q).items() if ctrl == 'now' or 'grid' not in k}
    for (name, w, k), c in TAB.items():
        if k != 'storm' and name != '.5': continue
        for u, v in c.items(): o[f'{k} {u[0]}'] = max(o.get(f'{k} {u[0]}', 0), 1e6 * tw.GS[k] * float(np.interp(q, [-30, *tw.Z[:-1], 144.386], [v['seabed'] + (SEA - 1) * max(v['seabed'] - v['M'][0] - (v['M'][0] - v['M'][3]) / 39 * 45, 0), *v['M'][:10], v['M'][-1]])))
    k = max(o, key=o.get); return o[k] * below, k
def swings(z):
    if z >= 15: return spectrum(f'tower_{z:.0f}', S.bend_z(z), 4)
    rm, Hm = spectrum('mudline' if SEA == 1 else 'mudline_sea15', lambda d: (d['mudline_Nm'] + (SEA - 1) * (d['mudline_Nm'] - S.bend_z(-30.)(d)[0]), 0 * d['mudline_Nm'], 0.), 1); rf, Hf = spectrum('tower_15', S.bend_z(15.), 4)
    if z <= -30: return rm * float(np.interp(z, ZG, MG)), Hm
    dem = lambda r, H: max((r**4 * h).sum() for h in H)**.25; return rm * ((dem(rm, Hm) * (15 - z) + dem(rf, Hf) * (z + 30)) / 45 / dem(rm, Hm)), Hm     # shape of the sea bed's spectrum, size in between
SW = {}; LIFE = {}
def life_wall(i, weld):
    """wall for 25 years, m: worse of the two ends of a can"""
    if (i, weld) in LIFE: return LIFE[i, weld]
    tf = 0.
    for z in (LO[i] + (.6 if LO[i] >= 15 else .1), HI[i] - (.6 if LO[i] >= 15 else .1)):
        z = float(z); k = round(z, 1)
        if k not in SW: SW[k] = swings(z)
        rg, H = SW[k]; d = float(np.interp(z, R[:, 0], R[:, 1])); c = ('C1' if weld == 'flush' else 'D') + (' air' if z > 5 else ' sea, protected'); a, b = .008, .25
        for _ in range(22): q = (a + b) / 2; a, b = (q, b) if max(damage(LIFE_LOAD * rg / WZ(d, q), h, c, q, 3.) for h in H) > 1 else (a, q)
        tf = max(tf, b)
    LIFE[i, weld] = tf; return tf
def floor(M, weld, ctrl):
    """thinnest wall of every can for strength and life, m, and what decides"""
    t = T0.copy(); why = [''] * n
    for _ in range(2):
        add = STEEL(t)
        for i in range(n):
            z = LO[i] + .1; D = float(np.interp(z, R[:, 0], R[:, 1])); mom, k = extreme(z, ctrl); up = (M + sum((MU[j] + add[j] / (HI[j] - LO[j])) * (HI[j] - max(LO[j], z)) for j in range(n) if HI[j] > z)) * G * 1.1; use = lambda q: (mom / WZ(D, q) + up / AREA(D, q)) * 1.1 / rb.ec3(D, q, 25.)[1]; a, b = .008, .25
            for _ in range(26): c = (a + b) / 2; a, b = (c, b) if use(c) > 1 else (a, c)
            tf = life_wall(i, weld); new = max(T0[i], b, tf); why[i] = 'drawn' if new == T0[i] else f'strength, {k}' if b > tf else 'life'; t[i] = np.ceil(new * 1e3 - 1e-6) / 1e3 if new > T0[i] else new
    return t, why
TOP = .160                                                              # thickest wall a maker of monopiles offers: sif-group.com/products-services/monopiles, 160 mm to 11 m across
def stiffen(M, t, target):
    t = t.copy(); f = beat(M, t); step = 0; one = lambda i: .003 * (np.arange(n) == i)
    while f < target:
        if step % 6 == 0: g = np.array([(beat(M, t + one(i)) - f) / (STEEL(t + one(i))[i] - STEEL(t)[i]) if t[i] < TOP and HI[i] > -45 else -1 for i in range(n)]); o = np.argsort(-g)
        t[o[step % 3]] += .003; step += 1; f = beat(M, t)
        if step > 180: return None, f
    return t, f
if __name__ == '__main__':
    P1 = tb.P1; J = HERE / f'results_tower_curve{"_plain" if "plain" in sys.argv else ""}{"_sea15" if SEA > 1 else ""}.json'; out = {}; a = [q for q in sys.argv[1:] if q not in ('plain', 'sea15')]; b_ = ZG < -30; print(f'check: head {tb.M0/1e3:.0f} t as in the model, drawn walls, no damper: {beat(tb.M0, T0):.4f} Hz; moment below the bed at most x {MG[b_].max():.2f} at {ZG[b_][MG[b_].argmax()]:.0f} m', flush=True)
    for weld in [w for w in ('as_laid', 'flush') if not set(a) & {'as_laid', 'flush'} or w in a]:
        for ctrl in [c for c in ('now', 'slow') if not set(a) & {'now', 'slow'} or c in a]:
            for M in (1200, 1250, 1300, 1350, 1400, 1450):
                t0, why = floor(M * 1e3, weld, ctrl); f0 = beat(M * 1e3, t0); r = dict(head_t=M, floor_mm=(t0 * 1e3).round(1).tolist(), why=why, floor_steel_t=float(STEEL(t0).sum() / 1e3), floor_Hz=f0, floor_margin=100 * (f0 / P1 - 1), z=LO.tolist(), drawn_mm=(T0 * 1e3).round(1).tolist())
                for pc in (7, 10): t, f = stiffen(M * 1e3, t0, (1 + pc / 100) * P1); r[f'beat_{pc}'] = dict(steel_t=float(STEEL(t).sum() / 1e3), walls_mm=(t * 1e3).round(1).tolist(), Hz=f, thickest=float(t.max() * 1e3)) if t is not None else None
                out[f'{weld} {ctrl} {M}'] = r; J.write_text(json.dumps(out, indent=1)); print(weld, ctrl, M, f'strength and life {r["floor_steel_t"]:+.0f} t, beat {r["floor_margin"]:+.1f} %;', '; '.join(f'{pc} %: {r[f"beat_{pc}"]["steel_t"]:+.0f} t, thickest {r[f"beat_{pc}"]["thickest"]:.0f}' if r[f'beat_{pc}'] else f'{pc} %: not reached' for pc in (7, 10)), flush=True)
            print('  walls', ' '.join(f'{a:.0f}:{b:.0f}->{c:.0f} {w[:10]};' for a, b, c, w in zip(LO, T0 * 1e3, t0 * 1e3, why)), flush=True)
