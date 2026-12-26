"""Sums with the head of table 2 on the farm, where the drawn solids are not: hub of 227 t in place of 108, shaft and bearings 24 t heavier.
  python head_there.py record      here: notes the weights and frames the sums ask for, to work/head_there.json
  python head_there.py judge NAME  there: bed_judge.py for one result (wind x 1.11 is in it)
  python head_there.py nose FILE ...  there: life of the nose studs from the forces of nose_joint.py rows
  python head_there.py shaft       there: hub studs and shaft, the wind x 1.11 (base.LIFE_LOAD), which shaft_variants.py and the register leave out"""
import sys, json, pathlib; HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]; WHAT = sys.argv[1]; NAME = [a for a in sys.argv[2:] if '=' not in a]; REST = [a for a in sys.argv[2:] if '=' in a]; sys.argv = sys.argv[:1]
import numpy as np, geo; NOTES = HERE.parent / 'work/head_there.json'; ADD_HUB, ADD_SHAFT = 119e3, 50e3; KEPT = {} if WHAT == 'record' else json.loads(NOTES.read_text())
def wrap(n):
    f = getattr(geo, n)
    def g(*a, **k):
        key = n + repr(a) + repr(sorted(k.items()))
        if WHAT == 'record':
            v = f(*a, **k); KEPT[key] = [float(v[0]), np.asarray(v[1]).tolist()] if n == 'mass' else np.asarray(v).tolist(); return v
        if key not in KEPT: raise LookupError(key + ' was not recorded')
        v = KEPT[key]; return (v[0], np.array(v[1])) if n == 'mass' else np.array(v)
    setattr(geo, n, g)
[wrap(n) for n in ('mass', 'frame')]
import base
DRAWN = dict(base.turning()); base.standing(); base.axis()
if WHAT == 'record':
    base.head(); base.shaft_line(3.87); import shaft_variants; NOTES.write_text(json.dumps(KEPT)); print(len(KEPT), 'values:', *[k[:60] for k in KEPT], sep='\n  '); sys.exit()
HEAVY = dict(DRAWN); m, x = DRAWN['rotor']; HEAVY['rotor'] = (m + ADD_HUB, m * x / (m + ADD_HUB)); m, x = DRAWN['shaft']; HEAVY['shaft'] = (m + ADD_SHAFT, x); base.turning = lambda: HEAVY; base.shaft_line.cache_clear()
if WHAT == 'sweep':                                                       # life over the whole skin, see sweep.py
    sys.argv = ['sweep.py', *NAME, *REST]; f = str(HERE / 'sweep.py'); exec(compile(open(f).read(), f, 'exec'), globals()); sys.exit()
if WHAT == 'judge':
    sys.argv = ['bed_judge.py', *NAME]; f = str(HERE / 'bed_judge.py'); exec(compile(open(f).read(), f, 'exec'), dict(__name__='__main__', __file__=f)); sys.exit()
if WHAT == 'nosecast':                                                   # the nose tube by itself: skin stress of a round tube under the moment there, no mesh: which stress under the greatest moment gives 25 years as cast, and what plain tubes reach
    import nose_joint as N; from base import cast_damage, need_factor, GOOD
    for s_ in (5.2, 6.3, 6.8, 7.04, 7.9):
        cyc = N.cycles(s_); top = max(np.abs(c[1]).max() for c in cyc); lowest = min(c[0].min() for c in cyc)
        def life(k, **g): return 25 / max(cast_damage(k * (hi - lo) * 1e6, n, .12, mean=k * (hi + lo) / 2 * 1e6, **g) for lo, hi, n in cyc)      # k: N/mm2 of skin stress for a MN m
        f = lambda **g: need_factor(lambda k: 25 / life(k, **g)); a, b = f(), f(**GOOD); W = lambda ro, ri: np.pi / 4 * (ro**4 - ri**4) / ro
        print(f's {s_}: moment in life {lowest:.0f} to {top:.0f} MN m; 25 years at {a:.3f} N/mm2 for a MN m as cast ({110.7 * a:.0f} under the greatest 110.7), ground best iron {b:.3f} ({110.7 * b:.0f}); plain tube 1235/1000: {110.7 / W(1.235, 1.):.0f}, {life(1 / W(1.235, 1.)):.3g} years, ground {life(1 / W(1.235, 1.), **GOOD):.3g}; with a corner of 1.3: {life(1.3 / W(1.235, 1.)):.3g}, ground {life(1.3 / W(1.235, 1.), **GOOD):.3g}; bore 900: {life(1 / W(1.235, .9)):.3g}, 800: {life(1 / W(1.235, .8)):.3g}', flush=True)
    sys.exit()
if WHAT == 'nose':
    import nose_joint as N; cyc = N.cycles(7.9); print('moment in the joint %.0f to %.0f MN m' % (min(c[0].min() for c in cyc), max(c[1].max() for c in cyc)), flush=True)
    for f in NAME: q = json.loads(pathlib.Path(f).read_text()); g = q['shape']; g['d'] = int(g['d']); print(pathlib.Path(f).stem, 'share of the stress for 25 years: worst, inner circle', N.stud_life(g, q['rows'], cyc), flush=True)
    sys.exit()
from base import *; import shaft_variants as SV
mr, xr = HEAVY['rotor']; Wm = mr * G * np.cos(np.radians(6)) * (3.87 - xr); M, Tt, V_, Q, f = shaft_line(3.87)
rg, H_ = spectrum('hub_flange_heavy', lambda q: (lambda a, b: (LIFE_LOAD * a - Wm, LIFE_LOAD * b, q['azimuth_rad']))(*hub_moments(q)), 4, Wm); print(f'hub flange: {M/1e6:.1f} MN m, turning {Q/1e6:.1f}')
for n, d, R in ((72, 64, 1.78), (80, 64, 1.78), (72, 72, 1.78)):
    F_ = ring_bolts(M, Tt, n, R); slip = np.hypot(Q / R, V_) / (.3 * (n * preload(d) - Tt) / GM2); life, u = bolt_life(phi(d / 1e3, .35) * 2 * rg / (n * R), H_, d); print(f'{n} M{d} on r {R}: tension {F_/ft(d):.2f}, friction {slip:.2f}, fatigue {u:.2f}, {life:.0f} years', flush=True)
S = SV.S; ct = np.cos(np.radians(6)) * G; bend0 = S.bend; shapes = {220: SV.V['A 1.87 m, wall 220, corner 1600 x 350']}; nr = 0
for w in (240, 260, 280): v = dict(shapes[220]); v['ro'] = 1.665 + w / 1e3; v['rf'] = max(2.215, 1.665 + (w + 550) / 1e3); shapes[w] = v
for tag, (mr, xr), L in (('drawn hub, wind x 1 (control: 0.95 and 1.00 at the corner of 220)', DRAWN['rotor'], 1.), ('hub 227 t, wind x 1.11', HEAVY['rotor'], LIFE_LOAD)):
    for w, v in shapes.items():
        if L == 1. and w != 220: continue
        s1, s2 = v['b'][0][0], v['b'][1][0]; sp = s2 - s1; W2 = -(mr * (s1 - xr) + SV.mg * (s1 - SV.xg)) * ct / sp; W1 = (mr + SV.mg) * ct - W2; S.SB = sp; S.WR, S.WG, S.W1, S.W2 = (mr, s1 - xr), (SV.mg, s1 - SV.xg), W1, W2; dead = -S.G9 * S.CT * (mr * (s1 - xr) + SV.mg * (s1 - SV.xg))
        def forces(d): My, Mz, az = bend0(d, 0.); My = dead + (My - dead) * L; Mz = Mz * L; return (W1 + W2 - My / sp, -Mz / sp), (My / sp, Mz / sp), az
        S.forces = forces
        for rings in (True, False):
            for site, (pts, a1, a2) in SV.model(v, rings, 1.).items():
                u = 0
                for j in {int(np.argmax(np.abs(a1 * W1 + a2 * W2))), int(np.argmax(np.abs(a1 - a2)))}:
                    nr += 1; c = (float(a1[j]), float(a2[j])); rg, h = spectrum('shaft_there', S.at_fillet(c), 4, nr); k = 1 / need_factor(lambda k: max(damage(k * rg, n, 'C1 air') for n in h))
                    if k > u: u, best = k, (25 / max(damage(rg, n, 'C1 air') for n in h), [round(float(q), 2) for q in pts[j]])
                print(f'{tag}; wall {w}, {"rings" if rings else "bare"} {site}: {u:.2f}, {best[0]:.1f} years at {best[1]}', flush=True)
print('ALL DONE')
