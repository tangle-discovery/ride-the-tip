"""How much of the damage of 25 years comes from winds of 21 m/s and more, and the life when the swings there are larger than LIFE_LOAD (1.11) says. From the stored load series, no new solves. Every angle or direction is added up by itself, then the worst counts.
python high_wind.py [hub=FILE.npz:x:y:z] [bedplate=FILE.npz:x:y:z]"""
import sys, pathlib; HERE = pathlib.Path(__file__).resolve().parent; ARG = [a.split('=', 1) for a in sys.argv[1:]]; sys.argv = sys.argv[:1]; sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np, base; from base import *; from common.loads import rainflow, sn_damage; CUT = 21.; RUNS = series().fatigue; HI = [r['U'] >= CUT for r in RUNS]; print('winds', sorted({r['U'] for r in RUNS}), 'runs', len(RUNS), 'share of the hours from 21 m/s up', round(sum(r['hours'] for r in RUNS if r['U'] >= CUT) / sum(r['hours'] for r in RUNS), 4), flush=True)
def tell(name, make, dmg, says='', low=1.11):
    """make(k) -> for one run and a load factor k on air and motion: per angle (ranges, means, cycles)"""
    keep = {k: [make(r, k) for r in RUNS] for k in (low, 1.15, 1.51)}; o = []
    for k in (low, 1.15, 1.51):
        D = np.array([[dmg(*a) * r['reps'] for a in (keep[k] if h else keep[low])[j]] for j, (r, h) in enumerate(zip(RUNS, HI))]); w = int(np.argmax(D.sum(0))); o.append((k, D[HI, w].sum() / D[:, w].sum(), 25 / D[:, w].sum()))
    print(f'{name}: ' + '; '.join(f'x {k}: {100 * a:.0f} % from 21 m/s up, {l:.3g} years' for k, a, l in o) + (f'   (table 1 or 2 says {says})' if says else ''), flush=True)
def ring(moment, scale, angles=4):
    def make(r, k):
        a, b, t = moment(r['d'], k); return [(lambda g, m, n: (g * scale, m * scale, n))(*rainflow(a * np.cos(t + np.pi * i / angles) + b * np.sin(t + np.pi * i / angles))) for i in range(angles)]
    return make
def bolt(d, gm=1.15): s5 = 50e6 * min(1, (30 / d)**.25) / gm * .4**(1 / 3); return lambda r, m, n: sn_damage(r, n, s5)
m0, x0 = base.turning()['rotor']; mr, xr = m0 + 119e3, m0 * x0 / (m0 + 119e3); WM = mr * G * np.cos(np.radians(6)) * (3.87 - xr)      # hub of 227 t, as in head_there.py
def flange(d, k): a, b = hub_moments(d); return k * a - WM, k * b, d['azimuth_rad']
tell('hub studs 72 M72 on r 1780', ring(flange, phi(.072, .35) * 2 / (72 * 1.78) / (AS[72] * 1e-6)), bolt(72), '43 years')
sys.path.insert(0, str(HERE.parent / 'root_joint')); from joint_fe import V2, props, PCD; fe = json.loads((HERE.parent / 'root_joint/results_joint_fe.json').read_text())['data']['cases']
for low in (1., 1.11): tell(f'blade root studs, 200 M42, all below 21 m/s x {low}', ring(lambda d, k: (k * d['flap1_Nm'], k * d['edge1_Nm'], 0.), fe['v2_back']['phi'] * 2 / (V2['n'] * PCD / 2e3) / props(V2)['As'], 12), lambda r, m, n: sn_damage(r, n, 50. * (30 / V2['d'])**.25 / 1.25 * .4**(1 / 3), 3., 5., 5e6), str(round(json.loads((HERE.parent / 'root_joint/results_fatigue.json').read_text())['data']['v2']['EN50'])) + ' years, x 1' if (HERE.parent / 'root_joint/results_fatigue.json').exists() else '', low)
import standing_line as SL, tower_beat as tb; q = json.loads((HERE / 'results_walls_list.json').read_text())['design']; WZ = lambda D, t: np.pi / 32 * (D**4 - (D - 2 * t)**4) / D; DIA = lambda z: float(np.interp(z, tb.ROW[:, 0], tb.ROW[:, 1]))
for a, b, t, need in zip(q['z'], q['top'], q['wall_mm'], q['life_needs_mm']):
    if a not in (-30., 15., 41., 67., 93., 119., 132.): continue
    bend = (lambda d, k: (k * d['mudline_Nm'], 0 * d['mudline_Nm'], 0.)) if a < 0 else (lambda f: lambda d, k: (k * f(d)[0], k * f(d)[1], f(d)[2]))(SL.bend_z(a + .6 if a < 132 else b - .6)); z = a if a < 0 else a + .6 if a < 132 else b - .6
    for cv in (('C1 sea, protected', 'D sea, protected') if a < 0 else ('C1 air', 'D air')): tell(f'tower wall at {z:.1f} m, {t:.0f} mm, {cv}, factor 3', ring(bend, 1 / WZ(DIA(z), t / 1e3)), lambda r, m, n, cv=cv, t=t: damage(r, n, cv, t / 1e3, 3.), f'25 years need {need} mm')
import castings as C; C.SKIN = {}
for which, a in ARG:
    f, *x = a.split(':'); d = np.load(f); x = np.array([float(v) for v in x]); i = int(np.argmin(np.linalg.norm(d['X'] - x, axis=1)))
    if which == 'bedplate': C.AT = float(d['at'])
    S6 = d['Q'][:, i].astype(float); P = S6 @ C.VOIGT.T; hs = {id(r): C.history(which, r['d']) for r in RUNS}; sw = np.max([np.ptp(P.T @ h[:, ::7], axis=1) for h in list(hs.values())[::4]], 0); t = .15 if which == 'hub' else .12; K = [int(k) for k in np.argsort(-sw)[:6] if sw[k] > .75 * sw.max()]; RF = {j: [rainflow(P[:, k] @ h) for k in K] for j, h in hs.items()}
    tell(f'{which} casting at {d["X"][i].round(2).tolist()}', lambda r, k: [(k * g, k * m, n) for g, m, n in RF[id(r)]], lambda g, m, n: cast_damage(g, n, t, mean=m), f'{25 / C.life(which, S6, t)[0]:.3g} by castings.life now')
