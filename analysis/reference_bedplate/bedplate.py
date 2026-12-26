#!/usr/bin/env python3
"""Does the published bedplate of the IEA 15 MW reference turbine hold as a shell? A steel tube of 50 mm, bent from the tower top to the nose. The design tool (WISDEM, drivetrainse) sizes it as a frame of beams and says so; a beam cannot
see a thin bent tube go oval. This file asks what lies outside that sum. Every input is read from the reference files (inputs()); what is assumed is said where it stands.
   bedplate.py inputs                                             read the reference files -> inputs.json, and repeat the tool's own weight of the bedplate
   bedplate.py run [shape=ref|ours] n=96 [t=50] [rings=both|foot|none] [foot=clamped|soft] [webs=.25,.5,.75] [wt=100] [hole=900] [ccx=1] [threads=8] [lweb=900,70]      unit loads on the shell -> ../work/fe/bed_*.npz
       lweb=y,thickness: two webs along the tube, upright in the plane of the bend, y mm either side of the middle, from ring to ring: they hold the bend against going oval. n must be a multiple of 4
   bedplate.py limit n=64 load=Fx,Fy,Fz,Mx,My,Mz [small=1] [led=1 reach=3] [fy=MPa] [same options]   raise the load with yielding steel and large deflections until the tube gives way
   bedplate.py take                                               all results -> results_ref.json, and the instants of the loads that count -> peaks/instants_ref.npz
   bedplate.py small                                              from every full result the nodes that carry the largest stresses -> peaks/*.npz (kept with the source)
   bedplate.py check                                              the stresses and ratios of results_ref.json again, from peaks/ alone; exit 1 when one differs by 1 in 1000
   bedplate.py figure                                             figure.png
all.sh runs the whole chain."""
import sys, json, os, time, re; from pathlib import Path; HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / 'strength')]
import numpy as np, tet10
OUT = Path(os.environ.get('BED_OUT', HERE.parent / 'work/fe')); PEAKS = HERE / 'peaks'; RH, RW = .2, .3                                                                              # end ring: height along the tube and width inwards, assumed
SHAPE = next((a[6:] for a in sys.argv if a.startswith('shape=')), 'ref'); opt = lambda k, d: next((a[len(k) + 1:] for a in sys.argv if a.startswith(k + '=')), d); WT, HOLE = float(opt('wt', 100)) / 1e3, float(opt('hole', 900)) / 1e3; TN = float(opt('tn', 0)) / 1e3; U0 = float(opt('from', .35)); LW = [float(v) / 1e3 for v in opt('lweb', '').split(',') if v]          # tn: wall at the nose end, growing from t at the share `from` of the bend
def inputs():
    """what the reference files say, and what the design tool makes of it (layout.py, class DirectLayout, repeated)"""
    from common import ontology, REFREPO; import openpyxl; from scipy.special import ellipeinc; o = ontology();
    c = o['components']; d = c['drivetrain']; m = next(q for q in o['materials'] if q['name'] == d['bedplate']['material']); s = d['outer_shape']; D_hub = c['hub']['outer_shape']['diameter'] if 'outer_shape' in c['hub'] else c['hub']['diameter']; DT = c['tower']['outer_shape']['outer_diameter']['values'][-1]
    tilt = np.radians(s['uptilt']); L12, Lh1, Lg = s['distance_mb_mb'], s['distance_hub_mb'], d['generator']['length']; Ld = 2 * (Lg - .5 * Lh1 - L12) + L12 + Lh1; L, H = s['overhang'] - (Ld + D_hub / 2) * np.cos(tilt), s['distance_tt_hub'] - (Ld + D_hub / 2) * np.sin(tilt); t = d['bedplate']['wall_thickness']['values'][0]; DN = d['nose']['diameter'][0]
    a = np.linspace(0, np.pi / 2, 12); D = np.hypot(DT * np.cos(a), DN * np.sin(a)); A = np.pi / 4 * (D**2 - (D - 2 * t)**2); arc = L * np.diff(ellipeinc(a, np.sqrt(1 - (H / L)**2))); M = float(((A[1:] + A[:-1]) / 2 * arc * m['rho']).sum())      # the tool's own sum, 12 points
    tab = {r[0]: r[1:5] for r in openpyxl.load_workbook(REFREPO / 'Documentation/IEA-15-240-RWT_tabular.xlsx', data_only=True)['Nacelle Mass Properties'].iter_rows(values_only=True) if r[0]}
    q = dict(files=['WT_Ontology/IEA-15-240-RWT.yaml', 'Documentation/IEA-15-240-RWT_tabular.xlsx (sheet Nacelle Mass Properties)', 'WISDEM drivetrainse/layout.py, drive_structure.py'], L=float(L), H=float(H), DF=DT, DN=DN, t=t, tilt=s['uptilt'], steel=m['description'], E=m['E'], nu=m['nu'], rho=m['rho'], fy=m['Xy'], bedplate_published_kg=tab['bedplate'][0], bedplate_by_the_tools_sum_kg=M, end_of_bedplate=[float(-L), float(H)],
        hung={k: [tab[v][0], tab[v][1]] for k, v in dict(blades='Blades', hub='Hub_System', mb1='mb1', mb2='mb2', lss='lss', brake='brake', generator='generator', hvac='hvac', nose='nose').items()})
    (HERE / 'inputs.json').write_text(json.dumps(q, indent=1)); print(json.dumps(q, indent=1)); assert abs(M / q['bedplate_published_kg'] - 1) < 1e-6; return q
if sys.argv[1:2] == ['inputs']: inputs(); sys.exit()
I_ = json.loads((HERE / 'inputs.json').read_text()); L, H, DF, DN = I_['L'], I_['H'], I_['DF'], I_['DN']; MASS = {k: tuple(v) for k, v in I_['hung'].items()}; E, NU, RHO, FY = I_['E'], I_['nu'], I_['rho'], I_['fy']; END = np.array([-L, 0, H])
P0, ZB, R0, R1, TILT = np.array([-5.189, 4.895]), .46, float(opt('r0', 1300)) / 1e3, 3.19, 6.                                                        # our own casting: crew/yaw.py, body()
if SHAPE == 'ours': E, NU, RHO, FY = 169e9, .275, 7100., 220e6; END = np.array([P0[0], 0, P0[1]])                                # EN-GJS-400-18-LT in thick walls, from memory
AX = np.eye(3) if SHAPE == 'ref' else np.array([[np.cos(np.radians(6)), 0, -np.sin(np.radians(6))], [0, 1, 0], [np.sin(np.radians(6)), 0, np.cos(np.radians(6))]]).T                     # axes of the unit loads
def section_ours(a):
    a = np.asarray(a, float); f = a / (np.pi / 2); u = np.pi / 2 - a; tx, tz = -P0[0] * np.cos(u), -(P0[1] - ZB) * np.sin(u); g = np.arctan2(-tz, tx) + np.radians(TILT) * f; return np.stack([P0[0] * (1 - np.sin(u)), ZB + (P0[1] - ZB) * np.cos(u)], -1), np.stack([np.sin(g), np.cos(g)], -1), 2 * (R0 + (R1 - R0) * (1 - f)**1.15)
def section(a):
    return section_ours(a) if SHAPE == 'ours' else section_ref(a)
def section_ref(a):
    """centre, outward unit vector in the plane of the bend, outer diameter at the ellipse angle a (0 tower, pi/2 nose)"""
    a = np.asarray(a, float); c, s = np.cos(a), np.sin(a); o, i = np.stack([(L + DF / 2) * c, (H + DN / 2) * s], -1), np.stack([(L - DF / 2) * c, (H - DN / 2) * s], -1); d = o - i; D = np.linalg.norm(d, axis=-1); m = (o + i) / 2; m[..., 0] -= L; return m, d / D[..., None], D
def arc():
    a = np.linspace(0, np.pi / 2, 4001); m, _, _ = section(a); return a, np.r_[0, np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=1))]
def grid(n, t, rings='both', webs=(), layers=None):
    """second-order tetrahedra on the curved wall itself: n elements round, about square along the tube. Every node lies on the true surface"""
    A, S = arc(); T = S[-1]; k = max(8, round(n * T / (np.pi * 4.6))); st = [0., RH, T - RH, T]; zone = dict(both=[(0., RH), (T - RH, T)], foot=[(0., RH)], none=[])[rings]
    for w in webs: st += [w * T - WT / 2, w * T + WT / 2]; zone.append((w * T - WT / 2, w * T + WT / 2))
    st = np.unique(np.round(st, 6)); s = [0.]
    for a, b in zip(st, st[1:]): q = max(1, round((b - a) / (T / k))); s += list(a + (b - a) * np.arange(1, q + 1) / q)
    s = np.array(s); lay = layers or (2 if n > 110 else 1); m = max(2, round(n / 32)); ns = len(s) - 1; s2 = np.empty(2 * ns + 1); s2[::2] = s; s2[1::2] = (s[1:] + s[:-1]) / 2; cen, u, D = section(np.interp(s2, S, A))
    inz = [any(a - 1e-9 <= (p + q) / 2 <= b + 1e-9 for a, b in zone) for p, q in zip(s, s[1:])]; isweb = [any(w * T - WT / 2 - 1e-9 <= (p + q) / 2 <= w * T + WT / 2 + 1e-9 for w in webs) for p, q in zip(s, s[1:])]
    tw = wall(t, s2 / T); wd = np.full(2 * ns + 1, RW)
    for i in range(ns):
        if isweb[i]: wd[2*i:2*i+3] = np.maximum(D[2*i:2*i+3] / 2 - tw[2*i:2*i+3] - HOLE / 2, .1)
    cells = [(i, j, r) for i in range(ns) for j in range(n) for r in range(-m if inz[i] else 0, lay)]
    C = np.array(cells); perms = [(0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)]; tets = []
    for p in perms:
        v = np.zeros((4, 3), int)
        for q in range(3): v[q + 1] = v[q]; v[q + 1, p[q]] = 1
        if np.linalg.det((v[1:] - v[0]).astype(float)) < 0: v = v[[0, 2, 1, 3]]
        e = [v[a] + v[b] for a, b in ((0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3))]; tets.append(np.vstack([2 * v, e]))                   # half steps
    turned = LW and (C[:, 1] >= n // 4) & (C[:, 1] < 3 * n // 4)                      # with webs along the tube the diagonals of the inner half of the bend are mirrored: both ends of a web then meet the same triangles
    I = np.concatenate([2 * C[:, None, :] + (np.where(turned[:, None, None], q[None] * [1, -1, 1] + [0, 2, 0], q[None]) if LW else q[None]) for q in tets]); I[..., 1] %= 2 * n; key = (I[..., 0] * (2 * n) + I[..., 1]) * 1000 + I[..., 2] + 500; uq, Tt = np.unique(key, return_inverse=True); Tt = Tt.reshape(I.shape[:2])
    if LW: LWJ[0] = web_at(n, D, tw)
    ii, rr = uq // 1000, uq % 1000 - 500; jj = ii % (2 * n); ii = ii // (2 * n); ro = D[ii] / 2; ri = ro - tw[ii]; th = 2 * np.pi * jj / (2 * n) if not LW else round_(jj, ri, n, D, tw); rad = np.where(rr >= 0, ri + tw[ii] * rr / (2 * lay), ri + wd[ii] * rr / (2 * m)); rad = np.maximum(rad, .05)
    X = np.stack([cen[ii, 0] + rad * np.cos(th) * u[ii, 0], rad * np.sin(th), cen[ii, 1] + rad * np.cos(th) * u[ii, 1]], 1); v = np.linalg.det(X[Tt[:, 1:4]] - X[Tt[:, :1]]) / 6
    if LW: X, Tt, ii, rr, th = along(X, Tt, ii, jj, rr, th, uq, inz, n); v = np.linalg.det(X[Tt[:, 1:4]] - X[Tt[:, :1]]) / 6; neg = v < 0; Tt[neg] = Tt[neg][:, [0, 2, 1, 3, 6, 5, 4, 7, 9, 8]]; v = np.abs(v)
    if v.mean() < 0: Tt = Tt[:, [0, 2, 1, 3, 6, 5, 4, 7, 9, 8]]; v = -v
    assert v.min() > 0, (v.min(), (v <= 0).sum()); return X, Tt, s2[ii], rr, th, float(v.sum()) * RHO, dict(s=s, T=T, lay=lay)
def web_at(n, D, tw): return min(max(1, round(np.arcsin(min(.95, LW[0] / float(np.mean(D / 2 - tw)))) / (2 * np.pi / n) - .5)), n // 4 - 2)
def round_(jj, ri, n, D, tw):
    """angles of the nodes round the tube, moved so that one element is as wide as a web and stands where the web stands"""
    j0 = web_at(n, D, tw); q = n / 4; a = np.arcsin(np.clip((LW[0] - LW[1] / 2) / ri, 0, .97)); b = np.arcsin(np.clip((LW[0] + LW[1] / 2) / ri, 0, .985)); j = jj / 2; w = np.minimum(j, n - j); k = np.where(w > n / 2 - w, n / 2 - w, w); f = np.where(k <= j0, a * k / j0, np.where(k <= j0 + 1, a + (b - a) * (k - j0), b + (np.pi / 2 - b) * (k - j0 - 1) / (q - j0 - 1))); f = np.where(w > n / 4, np.pi - f, f); return np.where(j > n / 2, 2 * np.pi - f, f)
def along(X, T, ii, jj, rr, th, uq, inz, n):
    """adds the two webs: from the inner face on the outside of the bend straight across to the inner face on its inside"""
    j0 = LWJ[0]; mh = max(6, n // 5); find = {int(k): i for i, k in enumerate(uq)}; key = lambda i, j: find[(i * (2 * n) + j % (2 * n)) * 1000 + 500]; new, P, o, more = {}, [], [], []
    def node(side, i, j, h):                                              # j: half steps across the web, h: half steps along its height
        top = 2 * j0 + j if side > 0 else 2 * n - 2 * j0 - 2 + j; a, b = key(i, top), key(i, n - top)
        if h == 0: return a
        if h == 2 * mh: return b
        k = (side, i, j, h)
        if k not in new: new[k] = len(X) + len(P); P.append(X[a] + (X[b] - X[a]) * h / (2 * mh)); more.append((i, th[a]))
        return new[k]
    import itertools
    for p in itertools.permutations(range(3)):
        v = np.zeros((4, 3), int)
        for q in range(3): v[q + 1] = v[q]; v[q + 1, p[q]] = 1
        e = np.vstack([2 * v, [v[a] + v[b] for a, b in ((0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3))]])
        for side in (1, -1):
            for i in range(len(inz)):
                if not inz[i]:
                    for h in range(mh): o.append([node(side, 2 * i + a, b, 2 * h + c) for a, b, c in e])
    T2 = np.vstack([T, np.array(o)]); f = np.sort(np.concatenate([T2[:, list(c)] for c in ((0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3))]), 1); _, inv, cnt = np.unique(f, axis=0, return_inverse=True, return_counts=True); m = len(T2); w0 = len(T); isweb = np.tile(np.arange(m) >= w0, 4); end = isweb & (f < len(X)).all(1); assert cnt.max() == 2 and (cnt[inv.ravel()][end] == 2).all(), 'a web does not meet the tube'
    more = np.array(more); return np.vstack([X, np.array(P)]), T2, np.r_[ii, more[:, 0].astype(int)], np.r_[rr, np.zeros(len(P), int)], np.r_[th, more[:, 1]]
LWJ = [0]
def wall(t, u):
    q = np.clip((np.asarray(u) - U0) / (1 - U0), 0, 1); return t + ((TN - t) * q * q * (3 - 2 * q) if TN else 0 * q)
def endface(X, T, on):
    f = [(0, 1, 2, 4, 5, 6), (0, 3, 1, 7, 8, 4), (1, 3, 2, 8, 9, 5), (0, 2, 3, 6, 9, 7)]; return np.concatenate([T[on[T[:, q]].all(1)][:, q] for q in f])
def loads_one(d, wind, weight):
    from base import hub_moments, G
    ct, st = np.cos(np.radians(TILT)), np.sin(np.radians(TILT)); W = sum(m for m, _ in MASS.values()) * G; Mw = -sum(m * G * (-L - x) for m, x in MASS.values()); My, Mz = hub_moments(d); T, Q = d['thrust_N'], d['torque_Nm']
    return np.array([T * ct * wind, 0 * T, -T * st * wind - W * weight, (Q * ct + Mz * st) * wind, My * wind + Mw * weight, (Mz * ct - Q * st) * wind])
def loads_openfast(wind, weight):
    """the same at the instants of the largest hub moment in OpenFAST: there the moment at the apex already holds the weight of the rotor about it, so the rotor hangs at the apex here"""
    q = json.loads((HERE / 'openfast_hub.json').read_text()); A = np.array(q['dlc13_U24'] + q['dlc12_U24_s2']).T * 1e6; ct, st = np.cos(np.radians(6)), np.sin(np.radians(6)); g = 9.80665; rot = MASS['blades'][0] + MASS['hub'][0]; W = sum(m for m, _ in MASS.values()) * g; apex = -12.0313
    Mw = -sum(m * g * (-L - x) for k, (m, x) in MASS.items() if k not in ('blades', 'hub')) - rot * g * (-L - apex); T, Q, My, Mz = A[1] - rot * g * st, A[2], A[3], A[4]
    return np.array([T * ct * wind, 0 * T, -T * st * wind - W * weight, (Q * ct + Mz * st) * wind, My * wind + Mw * weight, (Mz * ct - Q * st) * wind])
def beam(t, h):
    """largest stresses of the tube as a beam under the end loads h, over its length: normal stress, von Mises, and where"""
    a = np.linspace(.03, np.pi / 2, 200); c, u, D = section(a); w = (0,)
    for i in range(len(a)):
        r = np.array([-L - c[i, 0], 0, H - c[i, 1]]); M = h[3:] + np.cross(r, h[:3]); ax = np.array([-u[i, 1], 0, u[i, 0]]); A = np.pi * t * (D[i] - t); I = np.pi / 64 * (D[i]**4 - (D[i] - 2 * t)**4); Mt = M @ ax; Mb = np.linalg.norm(M - Mt * ax); N = h[:3] @ ax; V = np.linalg.norm(h[:3] - N * ax); sg = Mb * D[i] / 2 / I + abs(N) / A; tau = abs(Mt) * D[i] / 4 / I + 2 * V / A; q = float(np.hypot(sg, np.sqrt(3) * tau))
        if q > w[0]: w = (q, float(sg), float(a[i]), float(D[i]), float(Mb))
    return w
def bend(t, a):
    """h = t R / r2 of the bend at the angle a, and the oval stress factor 1.8 / h^(2/3) (Clark and Reissner, from memory)"""
    c, s = np.cos(a), np.sin(a); R = (L**2 * s**2 + H**2 * c**2)**1.5 / (L * H); r = section(a)[2] / 2 - t / 2; h = t * R / r**2; return float(h), float(1.8 / h**(2 / 3))
def solve(tag, X, T, fix, cs, q):
    """fix: nodes, or (node, direction) pairs"""
    if 'ccx' not in q: return tet10.solve(X, T, fix, cs, E, NU, int(q.get('threads', 4)))
    import fe_castings as fe; return fe.solve(tag, X, T, fix, cs, E, NU)
def build(q):
    n, t = int(q.get('n', 96)), float(q.get('t', I_['t'] * 1e3)) / 1e3; webs = [float(v) for v in q['webs'].split(',')] if 'webs' in q else []; tag = ('' if SHAPE == 'ref' else 'ours_') + f't{t*1e3:.0f}' + (f'to{TN*1e3:.0f}' if TN else '') + (f'_r{R0*1e3:.0f}' if R0 != 1.3 else '') + (f'_from{U0:g}' if U0 != .35 else '') + ('' if q.get('rings', 'both') == 'both' else f"_ring{q['rings']}") + (f"_{q['foot']}foot" if q.get('foot', 'clamped') != 'clamped' else '') + (f'_webs{len(webs)}x{WT*1e3:.0f}h{HOLE*1e3:.0f}' if webs else '') + (f'_along{LW[0]*1e3:.0f}x{LW[1]*1e3:.0f}' if LW else '') + f'_n{n}' + ('_ccx' if 'ccx' in q else '')
    X, T, s, rr, th, mass, info = grid(n, t, q.get('rings', 'both'), webs); print(tag, len(X), 'nodes', len(T), 'tets', f'{mass/1e3:.1f} t', flush=True); import fe_castings as fe; end = s > info['T'] - 1e-6; S = endface(X, T, end); cs, _, _ = fe.ring_loads(X, S, np.ones(len(S), bool), END, AX); foot = np.nonzero(s < 1e-6)[0]
    if q.get('foot') == 'soft':                                            # the other bound: the foot may go oval freely, held up and down all round, sideways only at four places by a tangent
        g = th[foot] % (np.pi / 2); four = foot[np.minimum(g, np.pi / 2 - g) < 1e-6]; side = np.abs(np.sin(th[four])) < .5; free = np.ones((len(X), 3), bool); free[foot, 2] = False; free[four[side], 1] = False; free[four[~side], 0] = False; foot = np.nonzero(~free.ravel())[0]
        return tag, n, t, webs, X, T, s, rr, th, mass, info, end, cs, ('dof', foot)
    return tag, n, t, webs, X, T, s, rr, th, mass, info, end, cs, foot
def curves(d):
    """for unit tilt, yaw and torque: largest von Mises stress of every ring of nodes, over the largest beam stress of the same section"""
    s = np.round(d['s'], 6); S = np.unique(s); a = np.interp(S, arc()[1], arc()[0]); c, u, D = section(a); t = float(d['t']) if 'tn' not in d or not d['tn'] else float(d['t']) + (float(d['tn']) - float(d['t'])) * (lambda q: q * q * (3 - 2 * q))(np.clip((S / float(d['T']) - float(d['u0'])) / (1 - float(d['u0'])), 0, 1)); o = {}
    from castings import vm
    for i, k in ((4, 'tilt'), (5, 'yaw'), (3, 'torque')):
        m = AX[:, i - 3]; tan = np.stack([-u[:, 1], 0 * a, u[:, 0]], 1); mt = tan @ m; mb = np.sqrt(np.maximum(1 - mt**2, 0)); I = np.pi / 64 * (D**4 - (D - 2 * t)**4); beam = np.hypot(mb * D / 2 / I, np.sqrt(3) * mt * D / 4 / I); v = vm(d['Q'][i].astype(float)); o[k] = (np.array([v[s == q].max() for q in S]) / beam).round(3).tolist()
    return dict(s=(S / float(d['T'])).round(4).tolist(), **o)
LEAD = np.array([1.2e6, 1e5, 8.4e6, 3e7, 1.14e8, 3.3e7])                                                                  # about the largest value of every load: only used to choose which nodes are kept
def peaks(d, n=2500):
    """the few nodes of a result that decide: the n most stressed of the whole tube away from its rings, as many of its middle, and the worst node of every ring of nodes for tilt, yaw, torque"""
    from castings import vm
    s, T, Q = d['s'], float(d['T']), d['Q']; v = [vm(q_.astype(float)) for q_ in Q]; e = sum(a * b for a, b in zip(v, LEAD)); far = np.minimum(s, T - s) > RH + .3; mid = (s / T > .3) & (s / T < .7); keep = [np.argsort(-np.where(z, e, 0))[:n] for z in (far, mid)]; r = np.round(s, 6)
    for a, b in ((4, 5), (4, 3), (4, 2), (5, 3)):                                     # and those most stressed when two loads act together, with either sign: the sum above cannot see which way they add
        for g in (1, -1): w = vm(Q[a].astype(float) * LEAD[a] + g * Q[b].astype(float) * LEAD[b]); keep += [np.argsort(-np.where(z, w, 0))[:n // 4] for z in (far, mid)]
    for i in (3, 4, 5): j = np.lexsort((v[i], r)); keep.append(j[np.r_[r[j][1:] != r[j][:-1], True]])
    k = np.unique(np.concatenate(keep)); return {a: (np.asarray(d[a])[k] if a in ('X', 's', 'th', 'out') else np.asarray(d[a])[:, k] if a == 'Q' else d[a]) for a in d if a != 'U'} | dict(part=len(k) / len(s))
if __name__ == '__main__':
    q = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a); import fe_castings as fe; t0 = time.time()
    if sys.argv[1] == 'run':
        tag, n, t, webs, X, T, s, rr, th, mass, info, end, cs, fix = build(q); U, Q = solve(tag, X, T, fix, cs, q); skin = (rr == 0) | (rr == 2 * info['lay']) | (rr < 0); zones = [0, info['T']] + [w * info['T'] for w in webs]; OUT.mkdir(parents=True, exist_ok=True)
        res = dict(X=X[skin].astype(np.float32), s=s[skin], th=th[skin], Q=np.asarray(Q)[:, skin].astype(np.float32), U=np.asarray(U)[:, skin].astype(np.float32), out=rr[skin] > 0, mass=mass, t=t, n=n, nodes=len(X), T=info['T'], webs=webs, shape=SHAPE, tn=TN, u0=U0, r0=R0); np.savez_compressed(OUT / f'bed_{tag}.npz', **(peaks(res) if q.get('keep') == 'peaks' else res)); print('done', round(time.time() - t0), 's', flush=True)
    elif sys.argv[1] == 'limit':
        from common import ccx; tag, n, t, webs, X, T, s, rr, th, mass, info, end, cs, fix = build(q); fy = float(q.get('fy', FY / 1e6 / 1.1)) * 1e6; h = [float(v) for v in q['load'].split(',')]; F = sum(a * c for a, c in zip(h, cs)); k = np.nonzero(np.abs(F).max(1) > 0)[0]; tag = 'bedlim_' + tag + ('_hard' + q['hard'] if 'hard' in q else '') + ('_small' if q.get('small') else '') + ('_led' if q.get('led') else '') + (f'_fy{fy/1e6:.0f}' if 'fy' in q else ''); top = float(q.get('top', 1.5))
        S = np.unique(np.round(s, 6)); mid = S[np.argmin(np.abs(S - .5 * info['T']))]; ring = np.nonzero((np.abs(s - mid) < 1e-5) & (rr == 2 * info['lay']))[0]; e = np.nonzero(end)[0]; tb = [int(e[np.argmax(X[e, 2])]), int(e[np.argmin(X[e, 2])])]; cl = lambda f: [f'{i+1}, {j+1}, {f*F[i, j]:.8g}' for i in k for j in range(3) if F[i, j]]; bc = [f'{d // 3 + 1}, {d % 3 + 1}' for d in fix[1]] if isinstance(fix, tuple) else [f'{i+1}, 1, 3' for i in fix]
        se = s[T].mean(1); rg = np.minimum(se, info['T'] - se) < RH                       # the ends, where loads go in, stay elastic: a flange and the nose are stiffer than the tube
        o = ['*NODE, NSET=ALL'] + [f'{i+1}, {p[0]:.7f}, {p[1]:.7f}, {p[2]:.7f}' for i, p in enumerate(X)] + ['*ELEMENT, TYPE=C3D10, ELSET=S'] + [f'{i+1}, ' + ', '.join(str(a + 1) for a in e_) for i, e_ in enumerate(T)] + ['*NSET, NSET=EN', ccx.lines([*(np.array(tb) + 1), *(ring + 1)]), '*MATERIAL, NAME=ST', '*ELASTIC', f'{E}, {NU}', '*PLASTIC', f'{fy}, 0.', f'{fy + .1 * float(q.get("hard", 20)) * 1e6}, .1', '*MATERIAL, NAME=EL', '*ELASTIC', f'{E}, {NU}', '*ELSET, ELSET=RNG', ccx.lines(np.nonzero(rg)[0] + 1), '*ELSET, ELSET=TUBE', ccx.lines(np.nonzero(~rg)[0] + 1), '*SOLID SECTION, ELSET=TUBE, MATERIAL=ST', '*SOLID SECTION, ELSET=RNG, MATERIAL=EL', '*BOUNDARY'] + bc
        cen = X[T].mean(1); se = s[T].mean(1); mide = np.nonzero(np.abs(se - .5 * info['T']) < .2 * info['T'])[0]; o[o.index('*MATERIAL, NAME=ST'):o.index('*MATERIAL, NAME=ST')] = ['*ELSET, ELSET=MID', ccx.lines(mide + 1)]
        o += ['*STEP, NLGEOM' + ('=NO' if q.get('small') else '') + ', INC=200', '*STATIC', f"{.1/top:.4f}, 1., 1e-6, {.05/top:.4f}", '*CONTROLS, PARAMETERS=TIME INCREMENTATION', '8, 12, 9, 25, 10, 4, , 8, , ', '.25, .5, .75, .85, , , 1.5, ', *(['*CONTROLS, PARAMETERS=FIELD', '.02, .05, , , .05'] if q.get('loose') else []), '*CLOAD'] + cl(top) + ['*NODE PRINT, NSET=EN', 'U', '*EL PRINT, ELSET=MID', 'PEEQ', '*END STEP']
        if q.get('led'):                                                              # the way of the end is prescribed, not the load: all loads stay in proportion through one equation, and their common factor is the force that the leading point needs. It can fall, so a peak shows itself
            U, _ = solve(tag, X, T, fix, cs, q); size = float(np.linalg.norm(np.array(h)[3:])); lin = float(sum(a * (F / size * u).sum() for a, u in zip(h, U))); del U; terms = sorted(((F[i, j] / size, i + 1, j + 1) for i in k for j in range(3) if F[i, j]), key=lambda a: -abs(a[0])); R_ = len(X) + 1; eq = [f'{i}, {j}, {a:.9g}' for a, i, j in terms] + [f'{R_}, 1, -1.']; a0 = o.index('*ELEMENT, TYPE=C3D10, ELSET=S'); o[a0:a0] = [f'{R_}, 9., 9., 9.']; b0 = o.index('*BOUNDARY'); o[b0:b0] = ['*NSET, NSET=LED', f'{R_},', '*EQUATION', str(len(eq))] + eq
            reach = float(q.get('reach', 3)); c0 = o.index('*CLOAD'); c1 = o.index('*NODE PRINT, NSET=EN'); o[c0:c1] = ['*BOUNDARY', f'{R_}, 1, 1, {reach * lin:.8g}', '*NODE PRINT, NSET=LED', 'RF']; k0 = next(i for i, v in enumerate(o) if v == '*STATIC'); o[k0 + 1] = f'{.2/reach:.4f}, 1., 1e-7, {.1/reach:.4f}'; top = reach; print('loads led by the way of the end: elastic way at the design load %.5g, led to %.1f times that' % (lin, reach), flush=True)
        try: ccx.run(tag, '\n'.join(o) + '\n', threads=int(q.get('threads', 4)), timeout=int(q.get('limit', 3000)))
        except Exception as x: print('ended:', str(x)[-200:].replace('\n', ' | '), flush=True)
        path, pe, lam = [], [], {}; blocks = re.split(r'\n(?= displacements| equivalent plastic strain| forces)', '\n' + (ccx.WORK / tag / f'{tag}.dat').read_text())
        for b_ in blocks:
            m = re.search(r'time\s+(\S+)', b_)
            if not m: continue
            tm = float(m[1]) * top; rows = [l.split() for l in b_.splitlines()[1:] if re.match(r'\s+\d+\s+\S', l)]
            if b_.lstrip().startswith('forces'): lam[round(tm, 6)] = abs(float(rows[0][1])) / size; continue
            if 'displacements' in b_[:200]:
                u = {int(l[0]) - 1: np.array([float(v) for v in l[1:4]]) for l in rows}; Y = np.array([X[i] + u[i] for i in ring])[np.argsort(th[ring])]; N = len(Y) // 2; w = np.linalg.norm(Y[:N] - Y[N:2 * N], axis=1); path.append([tm, (u[tb[0]][0] - u[tb[1]][0]) / np.linalg.norm(X[tb[0]] - X[tb[1]]), float((w.max() - w.min()) / w.mean())])
            else: v = np.array([float(l[2]) for l in rows]); pe.append([tm, float(v.max()), float(np.quantile(v, .99)), float((v > 1e-5).mean())])
        if lam:                                                                       # from the way to the load it needed
            way = [a[0] for a in path]; path = [[lam.get(round(a[0], 6), np.nan), *a[1:]] for a in path]; pe = [[lam.get(round(a[0], 6), np.nan), *a[1:]] for a in pe]; j = int(np.nanargmax([a[0] for a in path])); print(tag, 'LARGEST LOAD x %.3f at %.2f of the way led; at the end of the run x %.3f: %s' % (path[j][0], way[j] / way[-1], path[-1][0], 'the load has passed its peak' if j < len(path) - 1 and path[-1][0] < .995 * path[j][0] else 'no peak seen'), flush=True)
        for a in path: print(tag, 'load x %.3f, end turns %.5f rad, oval %.4f' % tuple(a), flush=True)
        [print(tag, 'load x %.3f, middle: lasting strain at most %.4f, 1 in 100 %.4f, share that has yielded %.2f' % tuple(a), flush=True) for a in pe]; np.savez_compressed(OUT / f'{tag}.npz', path=np.array(path), strain=np.array(pe), t=t, n=n, mass=mass, load=h, fy=fy, nodes=len(X))
    elif sys.argv[1] == 'small':
        PEAKS.mkdir(exist_ok=True)
        for f in sorted(OUT.glob('bed_ours_*.npz' if SHAPE == 'ours' else 'bed_t*.npz')):
            d = np.load(f); d = {k: d[k] for k in d.files}; np.savez_compressed(PEAKS / f.name, **peaks(d, 400))
        for f in OUT.glob('bedlim_ours_*.npz' if SHAPE == 'ours' else 'bedlim_t*.npz'): (PEAKS / f.name).write_bytes(f.read_bytes())
    elif sys.argv[1] == 'check':
        import castings as C; r = json.loads((HERE / f'results_{SHAPE}.json').read_text()); HH = np.load(PEAKS / f'instants_{SHAPE}.npz'); bad = 0; allow = FY / 1.1; import functools; bm = functools.lru_cache(None)(lambda t, l: max(beam(t, h)[0] for h in HH[l].T[np.argsort(-np.linalg.norm(HH[l][3:], axis=0))[:40]]))                    # the 40 instants of the largest moments are enough for the beam
        for k, v in r['cases'].items():
            d = np.load(PEAKS / f'bed_{k}.npz'); globals().update(R0=float(d['r0']) if 'r0' in d else R0); s, T = d['s'], float(d['T']); far = np.minimum(s, T - s) > RH + .3; mid = (s / T > .3) & (s / T < .7) if SHAPE == 'ref' else far; e_ = []
            for l in HH.files:
                e, _ = C.envelope(d['Q'][:, far], HH[l]); e_ += [(e[mid[far]].max(), v[l]['middle']), (e.max(), v[l]['away_from_rings'])] + ([(bm(float(d['t']), l), v[l]['beam'])] if SHAPE == 'ref' else [])
            c = curves(d); z = (np.array(c['s']) > .3) & (np.array(c['s']) < .7); e_ += [(np.array(c[a])[z].max(), v['ratio_middle'][a]) for a in ('tilt', 'yaw', 'torque')]; e_.append((allow / C.vm(d['Q'][4][mid].astype(float)).max() / 1e6, v['tilt_moment_that_reaches_the_limit_MNm'])); off = max(abs(a / b - 1) for a, b in e_); bad += off > 1e-3; print(f'{k:42} {len(e_)} numbers, largest difference {off:.1e}', 'DIFFERS' if off > 1e-3 else '')
        sys.exit(int(bad > 0))
    elif sys.argv[1] == 'take':
        import castings as C; from base import series, damage, cast_damage, need_factor; from common import Results; from common.loads import rainflow; R = Results('reference_bedplate', 'bedplate.py'); runs = series().runs; fat = series().fatigue; o = {}
        WANT = {k: [(f, w, l) for f, w, l in ((1.35, 1.1, 'with factors'), (1., 1., 'without factors'))] for k in ('ref', 'ours')}
        def hist(d, f, w): return loads_one(d, f, w) if SHAPE == 'ref' else C.history('bedplate', d, f, w)
        def pick(f, w):
            c = [h[:, np.unique(np.concatenate([np.argsort(-np.abs(x))[:4] for x in h] + [np.argsort(-np.hypot(h[a], h[b]))[:6] for a, b in ((4, 5), (3, 4), (3, 5))]))] for h in (hist(r['d'], f, w) for r in runs)]; return np.concatenate(c, 1)
        HH = {l: pick(f, w) for f, w, l in WANT[SHAPE]}
        if SHAPE == 'ref': HH |= {'OpenFAST, with factors': loads_openfast(1.35, 1.1), 'OpenFAST, without factors': loads_openfast(1., 1.)}
        PEAKS.mkdir(exist_ok=True); np.savez_compressed(PEAKS / f'instants_{SHAPE}.npz', **HH); print({l: h.shape[1] for l, h in HH.items()}, 'instants', flush=True); lead = {l: np.abs(h).max(1) for l, h in HH.items()}; full = [(hist(r['d'], 1, 1), r['reps']) for r in fat]; allow = FY / 1.1
        pat = 'bed_ours_*.npz' if SHAPE == 'ours' else 'bed_t*.npz'
        part = opt('only', ''); old = HERE / f'results_{SHAPE}.json'; old = json.loads(old.read_text()).get('cases', {}) if part and old.exists() else {}
        for f in sorted(OUT.glob(pat)):
            if part and f.stem[4:] in old and not re.search(part, f.stem): o[f.stem[4:]] = old[f.stem[4:]]; continue
            d = np.load(f)
            if 'r0' in d: globals().update(R0=float(d['r0']))
            Q, s, T, t = d['Q'], d['s'], float(d['T']), float(d['t']); u = s / T; far = np.minimum(s, T - s) > RH + .3; mid = (u > .3) & (u < .7) if SHAPE == 'ref' else far; v = o[f.stem[4:]] = dict(t_mm=t * 1e3, webs=d['webs'].tolist(), nodes=int(d['nodes']), mass_t=float(d['mass']) / 1e3); k = np.nonzero(far)[0]
            for l, Hh in HH.items():
                e = np.zeros(len(k)); w = np.zeros(len(k), int); g = np.unique(np.argsort(-np.sum([C.vm(q_[k].astype(float)) * x for q_, x in zip(Q, lead[l])], 0))[:12000]); ee, ww = C.envelope(Q[:, k[g]], Hh); e[g], w[g] = ee, ww; low = np.setdiff1d(np.arange(len(k)), g); mt = Hh[:, np.unique(w[np.argsort(-e)[:3000]])[:60]]; e[low], _ = C.envelope(Q[:, k[low]], mt) if len(low) else (e[low], 0); m = mid[k]; i = int(np.argmax(np.where(m, e, 0))); bm = max((beam(t, h) for h in Hh.T), key=lambda b: b[0]) if SHAPE == 'ref' else (0,); v[l] = dict(middle=float(e[m].max()), away_from_rings=float(e.max()), one_in_100=None if 'part' in d else float(np.quantile(e, .99)), over_allowed=None if 'part' in d else float((e[m] > allow).mean()), at=d['X'][k[i]].round(2).tolist(), load=[float(f'{x:.4g}') for x in Hh[:, w[i]]], beam=bm[0], used=float(e[m].max() / allow), used_beam=bm[0] / allow)
                if l == 'with factors': node = k[i]
            e = C.vm(Q[4].astype(float)); v['tilt_moment_that_reaches_the_limit_MNm'] = float(allow / e[mid].max() / 1e6); v['ratio'] = curves(d); r = v['ratio']; z = (np.array(r['s']) > .3) & (np.array(r['s']) < .7); v['ratio_middle'] = {a: float(np.array(r[a])[z].max()) for a in ('tilt', 'yaw', 'torque')}
            v['fatigue'] = None
            if SHAPE == 'ours' or re.fullmatch(r't50_(ringnone_softfoot_)?n96|t(100|150|200)_n96|t50_webs.*', f.stem[4:]):
                sw = np.zeros(len(k)); hs = [h[:, ::12] for h, _ in full[::6]]
                g = np.nonzero(mid[k])[0]; g = g[np.argsort(-np.sum([C.vm(q_[k[g]].astype(float)) * x for q_, x in zip(Q, lead['without factors'])], 0))[:3000]]
                for a in range(0, len(g), 3000): P = np.einsum('cns,ks->cnk', Q[:, k[g[a:a+3000]]], C.VOIGT, optimize=True); P = P.reshape(len(P), -1); sw[g[a:a+3000]] = np.max([np.ptp(h.T @ P, axis=0) for h in hs], 0).reshape(-1, len(C.DIRS)).max(1)
                n = k[int(np.argmax(np.where(mid[k], sw, 0)))]; P = Q[:, n].astype(float) @ C.VOIGT.T; j = int(np.argmax(np.max([np.ptp(P.T @ h, axis=1) for h in hs], 0))); rg = [(*rainflow(P[:, j] @ h), p) for h, p in full]; a = np.concatenate([q_[0] for q_ in rg]); c = np.concatenate([q_[2] * q_[3] for q_ in rg]); D = cast_damage if SHAPE == 'ours' else (lambda x, y: damage(x, y, 'C1 air')); v['fatigue'] = dict(curve='cast iron, GL 2010, from memory' if SHAPE == 'ours' else 'C1 in air, DNV-RP-C203 as printed in strathprints 90630', largest_range=float(a.max()), years=25 / max(D(a, c), 1e-12), factor_on_stress_for_25_years=float(need_factor(lambda x: D(x * a, c))), at=d['X'][n].round(2).tolist())
            print(f.stem, '%.1f t' % v['mass_t'], {l: tuple(round(v[l][a] / 1e6) for a in ('middle', 'away_from_rings', 'beam')) for l in HH}, 'ratio', v['ratio_middle'], 'limit tilt %.0f' % v['tilt_moment_that_reaches_the_limit_MNm'], *(('life %.2g a' % v['fatigue']['years'], 'factor %.2f' % v['fatigue']['factor_on_stress_for_25_years']) if v['fatigue'] else ()), flush=True)
        lim = {}
        for f in sorted(OUT.glob('bedlim_ours_*.npz' if SHAPE == 'ours' else 'bedlim_t*.npz')): d = np.load(f); lim[f.stem[7:]] = dict(path=d['path'].round(5).tolist(), strain=d['strain'].tolist(), load=d['load'].tolist(), nodes=int(d['nodes']) if 'nodes' in d else None, reached=float(d['path'][-1, 0]) if len(d['path']) else 0)
        R.data.update(cases=o, collapse=lim, allowed=allow); (HERE / f'results_{SHAPE}.json').write_text(json.dumps(R.data, indent=1)); print('written', f'results_{SHAPE}.json')
    elif sys.argv[1] == 'figure':
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; r = json.loads((HERE / 'results_ref.json').read_text()); C_ = r['cases']; INK, SOFT, HUE = '#1a1a19', '#6b6a66', ['#2a78d6', '#1baf7a', '#eda100']; plt.rcParams.update({'font.size': 10, 'text.color': INK, 'axes.labelcolor': INK, 'xtick.color': SOFT, 'ytick.color': SOFT, 'axes.edgecolor': '#c9c8c2', 'axes.spines.top': False, 'axes.spines.right': False})
        fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.8), facecolor='#fcfcfb', layout='constrained'); groups = [('stiff ring at both ends', 'both', [k for k in C_ if re.fullmatch(r't50_n\d+(_ccx)?', k)], HUE[0]), ('ring at the tower, nose free', 'nose', [k for k in C_ if k.startswith('t50_ringfoot_n')], HUE[1]), ('no rings, foot free to go oval', 'none', [k for k in C_ if k.startswith('t50_ringnone_softfoot')], HUE[2])]; big = 1
        for name, _, ks, col in groups:
            for i, k in enumerate(sorted(ks)):
                q = C_[k]['ratio']; s = np.array(q['s']); y = np.array(q['tilt']); z = (s > .06) & (s < .94); ax[0].plot(s[z], y[z], color=col, lw=2 if i == 0 else 1.2, ls=':' if 'ccx' in k else '-', label=name if i == 0 else None); big = max(big, y[z].max())
        ax[0].axhline(1, color=SOFT, lw=1, ls='--'); ax[0].text(.5, 1.15, 'what a beam sees', color=SOFT, ha='center', va='bottom'); ax[0].set(xlabel='along the bend, 0 tower, 1 nose', ylabel='shell stress over beam stress, unit tilting moment', ylim=(0, big * 1.08), xlim=(0, 1)); ax[0].legend(frameon=False, loc='upper left'); ax[0].set_title('Largest stress of the shell, in beam stresses', loc='left', fontsize=11)
        for i, (k, d) in enumerate([q for q in sorted(r['collapse'].items()) if q[1]['path']][:3]): a = np.array(d['path']); ax[1].plot(np.r_[0, np.abs(a[:, 1])] * 1e3, np.r_[0, a[:, 0]], color=HUE[i], lw=2, label=k.replace('t50_', '').replace('_', ' '))
        ax[1].axhline(1, color=SOFT, lw=1, ls='--'); ax[1].set(xlabel='turn of the nose end, thousandths of a radian', ylabel='load over our design load', ylim=0); ax[1].text(ax[1].get_xlim()[1], 1.02, 'our design load', color=SOFT, ha='right', va='bottom'); ax[1].set_title('The same tube with yielding steel', loc='left', fontsize=11); ax[1].legend(frameon=False, loc='lower right')
        for a in ax: a.set_facecolor('#fcfcfb'); a.grid(color='#e6e5e0', lw=.7); a.set_axisbelow(True)
        fig.savefig(HERE / 'figure.png', dpi=160); print('figure.png')
