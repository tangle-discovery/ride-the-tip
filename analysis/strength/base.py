"""Register of load-carrying kinds, common loads and common formulas. SI units. Every chapter file of this folder adds its kinds here; analysis/check.py runs them all.
Loads: the series in analysis/loads (sim/turbine.js), analysis/strength/top_motion.json and stops.json (same core), weights from the parts as they are now."""
import sys, json, functools, re
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import geo; from geo import ROOT, TOP
G = 9.81; GF, GF_AB, GW = 1.35, 1.1, 1.1                    # IEC 61400-1 load factors: normal cases 1.35, abnormal (grid lost in a gust) 1.1, weight 1.1. From memory
GM0, GM1, GM2 = 1.0, 1.1, 1.25                              # EN 1993 material factors: yielding, stability, bolts and welds. From memory
E, NU = 210e9, .3
FY = dict(S355=lambda t: 355e6 if t <= .016 else 345e6 if t <= .040 else 335e6 if t <= .063 else 325e6 if t <= .080 else 315e6 if t <= .100 else 295e6)   # EN 10025-3 by thickness, from memory
GJS400 = dict(fy=220e6, fu=370e6)                          # EN-GJS-400-18-LT, walls 60 to 200 mm: Rp0.2 220, Rm 370 MPa, EN 1563 from memory
AS = {5: 14.2, 6: 20.1, 8: 36.6, 10: 58., 12: 84.3, 16: 157., 20: 245., 24: 353., 27: 459., 30: 561., 33: 694., 36: 817., 42: 1120., 48: 1470., 56: 2030., 64: 2680., 72: 3460.}    # stress area of ISO threads, mm2
KINDS, EYE, NOT = [], [], []
def fy(t): return FY['S355'](t)
def kind(id, title, parts, where, case, source, std):
    """a computed kind. where: place on the path of the force. The function returns util and what it wants to say"""
    def d(f): KINDS.append(dict(id=id, title=title, parts=parts.split(), where=where, case=case, source=source, std=std, file=f'analysis/strength/{Path(f.__code__.co_filename).name}', f=f)); return f
    return d
def eye(id, title, parts, where, case, why): EYE.append(dict(id=id, title=title, parts=parts.split(), where=where, case=case, why=why))
def idle(parts, why): NOT.append((parts.split(), why))
def out(util, limit, value='', **n): return dict(util=float(util), limit=limit, value=value, numbers={k: (float(f'{v:.4g}') if isinstance(v, (int, float, np.floating)) else v) for k, v in n.items()})
# ---- loads
@functools.lru_cache(None)
def series():
    from common.loads import Loads; return Loads()
@functools.lru_cache(None)
def result(path): return json.loads((HERE.parent / path).read_text())
def claim(path, name): return next(c['value'] for c in result(path)['claims'] if c['id'].endswith('.' + name))
@functools.lru_cache(None)
def motion(): return json.loads((HERE / 'top_motion.json').read_text())['runs']
@functools.lru_cache(None)
def stops(): return json.loads((HERE / 'stops.json').read_text())['runs']
def shake():
    """design acceleration of the nacelle, m/s2: the larger of the normal cases x 1.35 and the hardest stop at full blade speed x 1.1; a tenth more for the height above the yaw ring"""
    m = motion(); a = max(v['both'] for k, v in m.items() if k.startswith('dlc')) * GF; b = max(v['acc'] for k, v in stops().items() if '_rate_' not in k) * GF_AB; return 1.1 * max(a, b)
S_HUB = 0.
@functools.lru_cache(None)
def still():
    """moment at the hub that the blades' weight alone leaves in the load series (still.mjs: no air, rotor held), N m, negative: nose down. By hand it is half of weight x distance ahead of the roots: the other half turns the level blades about their own axis and is not in a flap moment"""
    return float(np.mean([r['My'] for r in json.loads((HERE / 'still.json').read_text())['runs'] if r['gravity']]))
def hub_moments(d):
    """tilting and yawing moment of the three blades at the hub centre, fixed axes; a root moment grows to the hub centre by the thrust arm of a blade, 75 m (as in analysis/bearings). Air and motion only: the blades' own weight is taken out (still), because every sum that uses this hangs the drawn blades at their centre of mass"""
    az = d['azimuth_rad']; f = [d['flap1_Nm'], d['flap2_Nm'], d['flap3_Nm']]; sc = 1 + 3.97 / 75
    return sum(q * np.cos(az + i * 2 * np.pi / 3) for i, q in enumerate(f)) * sc - still() * sc, sum(q * np.sin(az + i * 2 * np.pi / 3) for i, q in enumerate(f)) * sc
@functools.lru_cache(None)
def axis():
    m = geo.frame('nacelle_shaft'); return m[:3, 3], m[:3, 0]
def along(X): o, a = axis(); return (np.asarray(X) - o) @ a
@functools.lru_cache(None)
def turning():
    """what hangs on the shaft: [(mass, place along the shaft)] of hub with blades, generator rotor, shaft itself; from the parts drawn"""
    o = {}
    for k, g in (('rotor', ['hub.*', 'blade.*']), ('gen_rotor', ['genrotor.*']), ('shaft', ['bearing.main_shaft', 'bearing.front_sleeve', 'bearing.outer_spacer', 'bearing.*_outer', 'bearing.*_roller', 'bearing.shaft_end_cover*'])):
        try: m, c = geo.mass(*g)
        except LookupError: m, c = geo.mass(g[0])
        o[k] = (m, float(along(c)))
    return o
@functools.lru_cache(None)
def standing():
    m, c = geo.mass('stator.*'); return dict(stator=(m, float(along(c))))
@functools.lru_cache(None)
def shaft_line(s, fixed=False, factor=GF):
    """largest bending moment (N m), with the thrust (N) and weight shear (N) of that moment, at a section s metres behind the hub centre: weight x 1.1, wind x its factor. fixed: the nose, which carries the stator too"""
    W = list(turning().values()) + (list(standing().values()) if fixed else []); ct = np.cos(np.radians(6)); Mw = sum(m * G * ct * (s - x) for m, x in W if x < s); V = sum(m * G * ct for m, x in W if x < s)
    best = (0,)
    for r in series().runs:
        My, Mz = hub_moments(r['d']); M = np.hypot(My * factor - Mw * GW, Mz * factor); i = int(np.argmax(M))
        if M[i] > best[0]: best = (float(M[i]), float(abs(r['d']['thrust_N'][i]) * factor), V * GW, float(r['d']['torque_Nm'].max() * factor), r['file'])
    return best
@functools.lru_cache(None)
def head():
    """everything above the yaw bearing as drawn: mass and centre, world"""
    P = [geo.mass(f'{m}.*') for m in ('hub', 'blade', 'bearing', 'genrotor', 'stator', 'yaw', 'electrical', 'cooling', 'deck', 'cover')]; M = sum(m for m, _ in P); return M, sum(m * c for m, c in P) / M
@functools.lru_cache(None)
def yaw_ring():
    """largest overturning moment at the tower's top flange, with weight and shear: blades' moments, thrust times its arm, the overhang of the drawn weights, the sway of the head"""
    M, c = head(); hz = axis()[0][2] - TOP; xc, zc = c[0], c[2] - TOP; best = (0,)
    for r in series().runs:
        d = r['d']; My, Mz = hub_moments(d); T = d['thrust_N']; a = motion().get(r['file'].split('.')[0], {}).get('both', .8)       # sway taken at its largest at the same moment: safe side
        fa = My * GF + T * hz * GF + M * G * xc * GW; m = np.hypot(np.abs(fa) + M * a * GF * zc, d['torque_Nm'] * GF * .1045); i = int(np.argmax(m))
        if m[i] > best[0]: best = (float(m[i]), M * G * GW, float((abs(T[i]) + M * a) * GF), float(np.abs(Mz).max() * GF), r['file'])
    return best
# ---- formulas
def preload(d, grade=10.9): return .7 * {10.9: 1000e6, 8.8: 800e6, 12.9: 1200e6}[grade] * AS[d] * 1e-6                      # EN 1090-2, 0.7 fub As
def ft(d, grade=10.9): return .9 * {10.9: 1000e6, 8.8: 800e6, 12.9: 1200e6}[grade] * AS[d] * 1e-6 / GM2                      # EN 1993-1-8 table 3.4
def fv(d, grade=10.9): return {10.9: .5, 8.8: .6, 12.9: .5}[grade] * {10.9: 1000e6, 8.8: 800e6, 12.9: 1200e6}[grade] * AS[d] * 1e-6 / GM2
def ring_bolts(M, N, n, R):
    """pull on the worst of n bolts on a circle of radius R under a moment and an axial pull (weight negative)"""
    return 2 * M / (n * R) + N / n
def chi(A, I, L, f=355e6, al=.49):
    """buckling of a column, EN 1993-1-1 6.3.1, curve c"""
    lam = L * np.sqrt(A * f / (np.pi**2 * E * I)); p = .5 * (1 + al * (lam - .2) + lam**2); return min(1., 1 / (p + np.sqrt(max(p * p - lam * lam, 0))))
def fillet(F, a, L, fu=470e6, bw=.9): return F / (a * L) * np.sqrt(3) * bw * GM2 / fu                                            # simplified method EN 1993-1-8 4.5.3.3: share of the strength
def damage(rg, n, curve, t=.025, dff=1.):
    """rg stress ranges Pa, n cycles. Curves of DNV-RP-C203 as printed in Della Santa et al. 2024 (strathprints 90630, tables 2 to 5 and 7) and in Mehmanparast and Lotsberg 2025 (strathprints 92837, table 1)"""
    a1, a2, m1, m2, N1, k = SN[curve]; s = np.maximum(np.asarray(rg) / 1e6 * max(t / .025, 1)**k, 1e-6); q = np.where(np.log10(s) * -m1 + a1 <= np.log10(N1), 10**(a1 - m1 * np.log10(s)), 10**(a2 - m2 * np.log10(s))); return dff * float(np.sum(n / q))
SN = {'B1 air': (15.117, 17.146, 4, 5, 1e7, 0.), 'D air': (12.164, 15.606, 3, 5, 1e7, .2), 'D sea, protected': (11.764, 15.606, 3, 5, 1e6, .2), 'D sea, bare': (11.687, 11.687, 3, 3, 1e9, .2), 'C1 air': (12.449, 16.081, 3, 5, 1e7, .10), 'C1 sea, protected': (12.049, 16.081, 3, 5, 1e6, .10), 'C1 sea, bare': (11.972, 11.972, 3, 3, 1e9, .15), 'D monopile air 2024': (13.043, 17.325, 3.45, 5.7, 3e6, .2)}
def cast_curve(t=.10, Rz=200., Rm=370., R=0., gm=1.25, q=.85):
    """S-N curve of nodular cast iron that nobody welded: the synthetic curve of the GL wind guideline 2010 (5.B.3.3), from memory: (range at the knee Pa, knee cycles, slopes). Local stress, two thirds of a class for 97.7 % survival, casting quality one class below the best, wall t, skin Rz (200 as cast, 20 turned)"""
    a, b = np.log10(Rz), np.log10(Rm); Fo = 1 - .22 * a**.64 * b + .45 * a**.53; Fk = 1 / Fo; M = .00035 * Rm + .08; m = 5.5 / Fk**2 + 6; sw = (.27 * Rm + 100) / Fk / (1 + M * (1 + R) / (1 - R)); return 2 * sw * q * (max(t, .025) / .025)**-.15 * 2 / 3 / gm * 1e6, 10**(6.8 - 3.6 / m), m, 2 * m - 1
LIFE_LOAD = 1.11                                                        # on every load of the life sums of castings, shaft and bolts: at 24 m/s our blade roots swing 10 to 13 % less than those of the published simulator in the same wind (validation/hub_moments.json); a patch until the cause is found
GOOD = dict(Rz=20., Rm=480., q=1.)                                      # what the drawing must promise at a hot corner: ground skin, EN-GJS-500-14 (480 at this thickness from memory), best casting class with a full test
def cast_damage(rg, n, t=.10, Rz=200., mean=None, f=1., Rm=370., q=.85):
    """mean: the mean stress of each cycle. Without it every cycle counts as swinging up from zero (R = 0); with it the curve is taken at the cycle's own ratio, a mean in compression counts as none and one beyond four times the amplitude as four. f multiplies range and mean"""
    s0, N0, m1, m2 = cast_curve(t, Rz, Rm, q=q); rg = f * np.asarray(rg)
    if mean is not None: M = .00035 * Rm + .08; rg = rg * (1 + M * np.clip(f * np.asarray(mean) / np.maximum(rg / 2, 1.), 0, 4)) / (1 + M)
    s = np.maximum(rg / s0, 1e-9); return float(np.sum(np.asarray(n) / (N0 * np.where(s > 1, s**-m1, s**-m2))))
def need_factor(f, lo=.05, hi=20.):
    """factor on stress at which a damage function f(factor) is exactly 1"""
    for _ in range(18):
        m = np.sqrt(lo * hi); lo, hi = (m, hi) if f(m) < 1 else (lo, m)
    return lo
CACHE = geo.CREW / 'strength_cache'
def kept(tag, f, *deps):
    """a slow number, kept beside the solids until its inputs change; deps are whatever it depends on"""
    import hashlib; CACHE.mkdir(parents=True, exist_ok=True); h = hashlib.sha1((tag + repr(deps) + (HERE.parent / 'loads/index.json').read_text()).encode()).hexdigest()[:16]; p = CACHE / f'{tag}.{h}.json'
    if p.exists(): return json.loads(p.read_text())
    v = f(); [q.unlink(missing_ok=True) for q in CACHE.glob(f'{tag}.*.json')]; p.write_text(json.dumps(v)); return v
def spectrum(tag, moment, angles=4, *deps):
    """ranges and cycles of 25 years, for the worst places round a ring: moment(d) -> (a, b, turn): two fixed components and the angle the part itself turns by. Returned as a histogram of 200 ranges per angle"""
    def go():
        from common.loads import rainflow
        dat = [(moment(r['d']), r['reps']) for r in series().fatigue]; top = 2.02 * max(np.hypot(a, b).max() for (a, b, _), _ in dat); edge = np.linspace(0, top, 201); H = np.zeros((angles, 200))
        for i in range(angles):
            for (a, b, t), reps in dat: rg, _, n = rainflow(a * np.cos(t + np.pi * i / angles) + b * np.sin(t + np.pi * i / angles)); H[i] += np.histogram(rg, edge, weights=n)[0] * reps
        return dict(mid=list((edge[1:] + edge[:-1]) / 2), n=H.tolist())
    q = kept('spectrum_' + tag, go, angles, *[round(float(x), -3) if abs(x) > 1e4 else round(float(x), 2) for x in deps]); return np.array(q['mid']), np.array(q['n'])
def bolt_life(rg_force, H, d, gm=1.15):
    """life in years of a bolt under ranges of its own force; EN 1993-1-9 detail category 50 with the size factor (30/d)^0.25, slopes 3 and 5, from memory. Also the share of the stress it may have for 25 years"""
    from common.loads import sn_damage
    s5 = 50e6 * min(1, (30 / d)**.25) / gm * .4**(1 / 3); D = lambda k: max(sn_damage(k * np.asarray(rg_force) / (AS[d] * 1e-6), n, s5) for n in H); return 25 / max(D(1.), 1e-9), 1 / need_factor(D)
def phi(d, L, Dw=None):
    """share of an outside load that a preloaded bolt feels: hand value after VDI 2230, load entering half way (n = 0.5), clamped sleeve three bolt diameters wide at most. Finite elements gave a third of it at the blade root"""
    D = Dw or 1.55 * d; De = min(D + .58 * L, 3 * d); Ap = np.pi / 4 * (De**2 - (d + .004)**2); ks, kp = E * np.pi / 4 * d**2 / (L + .8 * d), E * Ap / L; return .5 * ks / (ks + kp)
def grip(name, d):
    """clamped length of a bolt [m]: its longest side in its own axes less head, nut and thread end, 2.6 diameters"""
    return max(float(max(geo.own(name))) - 2.6 * d / 1e3, d / 1e3)
def bend(M, name=None, axis=None, W=None, t=.01, solid=None, at=.47):
    """share of the yield strength of S355 under a bending moment"""
    if W is None: W = profile(name, axis, solid, at).Wv
    return M / (W * fy(t) / GM0)
@functools.lru_cache(None)
def profile(name, axis=None, solid=None, at=.47):
    """middle section of a part, or of one of its pieces, square to its longest side"""
    V = geo.split(name)[solid][0] if solid is not None else geo.mesh(name)[0]; o = V.max(0) - V.min(0); return geo.cut_own(name, axis or 'xyz'[int(np.argmax(o))], at, solid=solid)
def pieces(name):
    """separate pieces of one part: [(running number, box sides, centre)] in its own axes"""
    return [(i, V.max(0) - V.min(0), (V.max(0) + V.min(0)) / 2) for i, (V, F) in enumerate(geo.split(name)) if len(V)]
def worst(d, names=None):
    """largest of several shares: (share, its name)"""
    k = max(d, key=d.get); return d[k], (names or {}).get(k, k)
def script(path):
    """an older script of analysis/ as a module"""
    import importlib.util; sys.path.insert(0, str((HERE.parent / path).parent)); s = importlib.util.spec_from_file_location('old_' + path.replace('/', '_'), HERE.parent / (path + '.py')); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
