"""The joint between nose and bedplate as a solid: half the space from stud to stud, cut out of both castings, at the place where the tilting moment pulls most. Contact opens and closes, the stud carries preload, both flanges bend.
The pull is that of the thin ring of the nose tube at the worst angle, taken as if it were the same all round (as for tower flanges, after Petersen).       python nose_joint.py KEY=VALUE ...  [name=...] [write]
[mm] s along the shaft, joint face at `face`. Nose: tube 1000 to 1235 up to the back of the stator disc (s 6996), a face out to 1400 there for the disc's bolts, then a cone to ri..ro at the joint. The studs (n of size d on circle rs) sit blind in the nose, in the middle of its wall; their nuts stand inside the bedplate, on its ring (thick tb, from ri to bo).
The tube of the bedplate begins outside the nuts (bi to bo) and widens to 2050 / 2200 over `run`; rs2: a second circle of as many studs outside the tube, the ring then reaches to `re`, and the nose ends in a ring tn thick with its cone (ni to no) between the two circles; hold: so far behind that ring the tube stays bi to bo before it widens; sl: a sleeve so long under every nut, 1.9 d outside, which makes the stud longer and softer; s1: the smooth nose of nose_shape.py, growing from there on (inner, big, cor as there); cor: size of the corner between ring and tube"""
import sys, json, math, pathlib, time; import numpy as np; HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
AREA = {56: 2030., 64: 2676., 72: 3460., 80: 4344.}; MU = 110.7; SL = 6300.
D = dict(face=7300, ri=1440, ro=1690, rs=1565, n=64, d=72, bi=1655, bo=1830, tb=200, run=800, back=170, cor=60, h=1., rs2=0, re=2000, ni=1500, no=1760, tn=190, hold=0, s1=0, inner=7300, big=1200, bigi=800, sl=0)
def solve(p, loads, preload=.7, log=False):
    from netgen.occ import WorkPlane, Axes, Axis, Pnt, Dir, X, Y, Z, Cylinder, Box, Glue, OCCGeometry, Face, Wire, Segment, HalfSpace, OCCException; import ngsolve as ng
    g = {**D, **p}; m = 1e-3; F, n, d = g['face'], int(g['n']), g['d']; ang = 180. / n; lay = 4.; hole = d + 6
    def ring(pts):
        P = [Pnt(r * m, 0, s * m) for r, s in pts]; f = Face(Wire([Segment(a, b) for a, b in zip(P, P[1:] + P[:1])])); return f.Revolve(Axis(Pnt(0, 0, 0), Z), ang)
    ri, ro, rs, tb, bi, bo, cor = (g[k] for k in ('ri', 'ro', 'rs', 'tb', 'bi', 'bo', 'cor')); run = g['run']; hd = g['hold'] if g['rs2'] else 0; k_ = min(g['back'], F - lay - 6996 - 20)      # the last `back` mm of the nose are straight
    nose = ring([(1000, SL), (1235, SL), (1235, 6996), (1400, 6996), (ro, F - lay - k_), (ro, F - lay), (ri, F - lay), (ri, F - lay - k_ + 40), (1000, 7050)])
    e_ = F + tb; slope = (2050 - bi) / run; bed = ring([(ri, F), (bo, F), (bo, e_), (2200, e_ + run), (2200, e_ + run + 500), (2050, e_ + run + 500), (2050, e_ + run), (bi + slope * cor, e_ + cor), (bi - cor * .35, e_ + cor * .35), (bi - cor * .7, e_), (ri, e_)])
    if g['rs2']:
        re, ni, no, tn = (g[k] for k in ('re', 'ni', 'no', 'tn')); f0 = F - lay - tn; ro = re; c5 = 50; rc = 80; arc = [(1235 + rc - rc * math.cos(a), 6996 - rc + rc * math.sin(a)) for a in [math.pi / 2 * i / 4 for i in range(5)]]
        nose = ring([(1000, SL), (1235, SL)] + arc + [(1400, 6996), (no, f0 - c5), (no + c5 * .35, f0 - c5 * .35), (no + c5, f0), (re, f0), (re, F - lay), (ri, F - lay), (ri, f0), (ni - c5, f0), (ni - c5 * .35, f0 - c5 * .35), (ni, f0 - c5), (1000, 7050)])
        so = (2200 - bo) / run; er_ = e_ + hd + run; bed = ring([(ri, F), (re, F), (re, e_), (bo + cor, e_), (bo + cor * .35, e_ + cor * .35), (bo + (so * cor if not hd else 0), e_ + cor)] + ([(bo, e_ + hd)] if hd else []) + [(2200, er_), (2200, er_ + 500), (2050, er_ + 500), (2050, er_)] + ([(bi, e_ + hd)] if hd else []) + [(bi + (slope * cor if not hd else 0), e_ + cor), (bi - cor * .35, e_ + cor * .35), (bi - cor * .7, e_), (ri, e_)])
    if g['s1']:
        import nose_shape as NS; O_, I_ = NS.cone(face=F, s1=g['s1'], inner=g['inner'], big=g['big'], bigi=g['bigi'], ri=ri, re=g['re'], no=g['no'], tn=g['tn'], tb=tb, bi=bi, bo=bo, co=cor, hold=hd, run=run, end=500, seat=None); ro = g['re']; j_, i_ = [[k for k, q in enumerate(L_) if abs(q[0] - e_) < .1] for L_ in (O_, I_)]; flip = lambda L_: [(float(r), float(s_)) for s_, r in L_]
        nose = ring(flip(NS.rounded(O_[:j_[0]] + [(F - lay, ro)])) + flip(NS.rounded(I_[:i_[0]] + [(F - lay, ri)]))[::-1]); bed = ring([(ri, F), (ro, F)] + flip(NS.rounded(O_[j_[0]:])) + flip(NS.rounded(I_[i_[0]:]))[::-1])
    skin = ring([(ri, F - lay), (ro, F - lay), (ro, F), (ri, F)])
    half = ring([(500, 5000), (3000, 5000), (3000, 10500), (500, 10500)]); thr = F - lay - 20; bot = thr - 1.6 * d - 20; studs = []
    for q_ in [rs] + ([g['rs2']] if g['rs2'] else []):                    # shank of the stress area of the thread; the thread itself glued
        ax = lambda s0, s1, r: Cylinder(Pnt(q_ * m, 0, s0 * m), Z, r * m, (s1 - s0) * m); sl = g['sl']; studs.append((ax(bot, e_ + sl + .9 * d, d / 2 * .937) + ax(e_ + sl, e_ + sl + .9 * d, .85 * d)) * half); nose = nose - ax(thr, F, hole / 2) - ax(bot, thr + 1, d / 2 * .937); skin = skin - ax(F - lay - 1, F + 1, hole / 2); bed = bed - ax(F - 1, e_ + 1, hole / 2); slv = (ax(e_, e_ + sl, .95 * d) - ax(e_ - 1, e_ + sl + 1, hole / 2)) * half if sl else None; bed = bed + slv if sl else bed
    for s, nm, h in ((nose, 'nose', 60), (bed, 'bed', 70), (skin, 'skin', 28), *((q_, f'stud{i_}', 22) for i_, q_ in enumerate(studs))): s.mat(nm); s.maxh = h * m * g['h']
    G = Glue([nose, skin, bed, *studs])
    for f in G.faces:
        c = f.center; r, th, z = math.hypot(c.x, c.y), math.atan2(c.y, c.x), c.z
        if abs(z - SL * m) < 1e-6: f.name = 'pull'
        elif abs(z - (e_ + hd + run + 500) * m) < 1e-6: f.name = 'fix'
        elif abs(c.y) < 1e-7: f.name = 'side0'
        elif abs(th - math.radians(ang)) < 1e-6: f.name = 'side1'
        else: f.name = 'free'
    for s in G.solids:                                                    # the faces along the edges of the cone must be fine enough for its corners
        pass
    M = ng.Mesh(OCCGeometry(G).GenerateMesh(maxh=.09 * g['h'], grading=.4)); M.Curve(2); V = ng.VectorH1(M, order=2, dirichlet='fix', dirichlety='side0'); u, v = V.TnT(); I = ng.Id(3); ep = lambda w: .5 * (ng.Grad(w) + ng.Grad(w).trans)
    E = M.MaterialCF({'nose': 169e9, 'bed': 169e9, 'stud.*': 210e9, 'skin': 169e9}); nu = M.MaterialCF({'nose': .275, 'bed': .275, 'stud.*': .3, 'skin': 0.}); la, mu = E * nu / (1 + nu) / (1 - 2 * nu), E / 2 / (1 + nu); C = lambda e: 2 * mu * e + la * ng.Trace(e) * I
    body, dx = 'nose|bed|stud.*', ng.dx; nn = ng.CF((-math.sin(math.radians(ang)), math.cos(math.radians(ang)), 0)); R_ = ng.sqrt(ng.x**2 + ng.y**2); er = ng.CF((ng.x / R_, ng.y / R_, 0)); state = ng.GridFunction(ng.L2(M, order=2)); state.Set(ng.CF(1.)); w = ng.GridFunction(V)
    K = ng.BilinearForm(V, symmetric=True); K += ng.InnerProduct(C(ep(u)), ep(v)) * ng.dx(body); K += 1e14 * (u * nn) * (v * nn) * ng.ds('side1'); K += 1e13 * (u * er) * (v * er) * ng.ds('pull')
    act = ng.IfPos(-ng.Grad(w)[2, 2] + 1e-12, 1., 1e-5); K += 169e9 * act * ng.Grad(u)[2, 2] * ng.Grad(v)[2, 2] * ng.dx('skin'); K += (1e6 + 2e10 * act) * ng.InnerProduct(ng.Grad(u)[:, 2] - ng.Grad(u)[2, 2] * ng.CF((0, 0, 1)), ng.Grad(v)[:, 2] - ng.Grad(v)[2, 2] * ng.CF((0, 0, 1))) * ng.dx('skin'); K += 1e6 * ng.InnerProduct(ng.Grad(u), ng.Grad(v)) * ng.dx('skin')
    cut = ng.IfPos(ng.z - (F + .2 * tb) * m, 1, 0) * ng.IfPos((F + .85 * tb) * m - ng.z, 1, 0); e0 = ng.Parameter(0.); q = ng.Parameter(0.); f = ng.LinearForm(V); f += e0 * 210e9 * cut * ep(v)[2, 2] * ng.dx('stud.*'); f += -q * v[2] * ng.ds('pull')
    As = AREA[d] * 1e-6; vol = ng.Integrate(cut, M, definedon=M.Materials('stud0')); Ls = vol / (math.pi * (d / 2 * .937 * m)**2 / 2); sig = lambda: C(ep(w)) - M.MaterialCF({'stud.*': 1.}, default=0.) * e0 * 210e9 * cut * ng.OuterProduct(ng.CF((0, 0, 1)), ng.CF((0, 0, 1)))
    force = lambda: np.array([2 * float(ng.Integrate(cut * sig()[2, 2], M, definedon=M.Materials(f'stud{i_}'))) / Ls for i_ in range(len(studs))])
    qs = [rs] + ([g['rs2']] if g['rs2'] else [])
    def bends():
        """bending moment of each whole stud, MN m, at its first thread in the nose and under its nut: nothing touches the shank between, so it runs in a straight line; + pulls the side away from the shaft"""
        o = []; S = sig()[2, 2]; L_ = e_ + g['sl'] - thr
        for i_, q_ in enumerate(qs):
            zz, mm = [], []
            for a_ in range(4):
                z0, z1 = thr + L_ * a_ / 4, thr + L_ * (a_ + 1) / 4; box = ng.IfPos(ng.z - z0 * m, 1, 0) * ng.IfPos(z1 * m - ng.z, 1, 0); D_ = M.Materials(f'stud{i_}'); v_ = ng.Integrate(box, M, definedon=D_); A_ = math.pi * (d / 2 * .937 * m)**2 / 2; mm.append(2 * float(ng.Integrate(box * S * (ng.x - q_ * m), M, definedon=D_)) / v_ * A_ / 1e6); zz.append(float(ng.Integrate(box * ng.z, M, definedon=D_) / v_) / m)
            k_, c_ = np.polyfit(zz, mm, 1); o.append([k_ * thr + c_, k_ * (e_ + g['sl']) + c_])
        return o
    def go(tol=2e-3):
        old = None
        for it in range(25):
            with ng.TaskManager(): K.Assemble(); f.Assemble(); w.vec.data = K.mat.Inverse(V.FreeDofs(), inverse='sparsecholesky') * f.vec
            x = np.array([*force(), float(ng.Integrate(w[2], M, ng.BND, definedon=M.Boundaries('pull')))])
            if old is not None and np.abs(x - old).max() < tol * max(np.abs(x).max(), 1): break
            old = x
        return x[:-1], it
    aim = preload * As * 1000e6
    if aim:
        e = aim / As / 210e9 * 1.6
        for _ in range(4): e0.Set(e); F0, it = go(); e *= aim / F0.mean()
    el_vol = np.array(ng.Integrate(ng.CF(1.), M, element_wise=True)); idx = np.array([i for i, e_ in enumerate(M.Elements(ng.VOL)) if e_.mat in ('nose', 'bed')]); print(M.ne, 'elements', V.ndof, 'unknowns', flush=True) if log else None
    r0 = (1.235**4 - 1.0**4) * math.pi / 4; out = []
    cast = [e_ for e_ in M.Elements(ng.VOL) if e_.mat in ('nose', 'bed')]; pts = np.array([np.array([M[v_].point for v_ in e_.vertices]).mean(0) for e_ in cast]); rp = np.hypot(pts[:, 0], pts[:, 1]); near = np.min([np.hypot(pts[:, 0] - q_ * m, pts[:, 1]) for q_ in ([rs, g['rs2']] if g['rs2'] else [rs])], 0) < .95 * d * m
    for MM in loads:
        q.Set(-MM * 1e6 * 1.1175 / r0 * -1); t_ = time.time(); Fs, it = go(); S = sig(); P = np.stack([np.array(ng.Integrate(S[i_, j_], M, element_wise=True))[idx] / el_vol[idx] for i_ in range(3) for j_ in range(3)], 1).reshape(-1, 3, 3); vm = np.array([math.sqrt(1.5 * np.sum((s - np.trace(s) / 3 * np.eye(3))**2)) for s in P]); k = np.where(near, 0, vm); i = int(k.argmax())
        gap = float(w(M((ri + 3) * m, 1e-4, (F - lay) * m - 1e-5))[2] - w(M((ri + 3) * m, 1e-4, F * m + 1e-5))[2]); outg = float(w(M((ro - 3) * m, 1e-4, (F - lay) * m - 1e-5))[2] - w(M((ro - 3) * m, 1e-4, F * m + 1e-5))[2])
        out.append(dict(M=MM, stud=float(Fs.max()) / 1e6, both=(Fs / 1e6).round(4).tolist(), bend=bends(), cast=float(np.sort(k)[-4] / 1e6), at=[round(float(rp[i]) * 1e3), round(float(pts[i, 2]) * 1e3)], gap_in=-gap * 1e3, gap_out=-outg * 1e3, P=P, pts=pts, it=it, sec=round(time.time() - t_)))
        if log: print({a: (round(b, 3) if isinstance(b, float) else b) for a, b in out[-1].items() if a not in ('P', 'pts')}, flush=True)
    return g, out
def cycles(s=7.6, load=1.11):
    """swings of the moment in the joint over 25 years at eight places round it, MN m: [(low, high, cycles)]; the wind x 1.11 (base.LIFE_LOAD), weights as drawn"""
    from base import series, turning, standing, hub_moments, G; from common.loads import rainflow
    W = list(turning().values()) + list(standing().values()); Mw = sum(m * G * math.cos(math.radians(6)) * (s - x) for m, x in W if x < s); out = []
    for a in np.arange(8) * math.pi / 4:
        q = []
        for r in series().fatigue:
            My, Mz = hub_moments(r['d']); rg, me, n = rainflow(((My * load - Mw) * math.cos(a) + Mz * load * math.sin(a)) / 1e6); q.append((me - rg / 2, me + rg / 2, n * r['reps']))
        out.append([np.concatenate(c) for c in zip(*q)])
    return out
def stud_life(g, runs, cyc, gm=1.35):
    """largest share of the stress for 25 years over both circles, both ends and both sides of a stud. Pull and bending together; EN 1993-1-9 category 50 with (30/d)^.25, from memory; gm 1.35: a broken stud is costly and not seen at once"""
    from base import need_factor; from common.loads import sn_damage
    d = g['d']; As = AREA[d] * 1e-6; Wb = math.pi * (4 * As / math.pi)**1.5 / 32; M = [r['M'] for r in runs]; cat = 50e6 * (30 / d)**.25 / gm; best = []
    for c in range(len(runs[0]['both'])):
        for e in (0, 1):
            for sd in (1, -1):
                sg = np.array([r['both'][c] / As + sd * r['bend'][c][e] / Wb for r in runs]) * 1e6; f = lambda x: np.interp(x, M, sg)
                for k, (lo, hi, n) in enumerate(cyc): rg = np.abs(f(hi) - f(lo)); best.append((1 / need_factor(lambda q: sn_damage(q * rg, n, cat)), dict(circle=c, end=['thread', 'nut'][e], side=sd, angle=45 * k, largest_MPa=round(float(rg.max() / 1e6), 1))))
    return max(best, key=lambda b: b[0]), max((b for b in best if b[1]['circle'] == 0), key=lambda b: b[0])
if __name__ == '__main__':
    if 'rows' in sys.argv:                                                # on the farm, where the load series and the drawn weights are not: stud forces and bends only, to a file; `life FILE ...` judges them here
        p = {a.split('=')[0]: float(a.split('=')[1]) for a in sys.argv[1:] if '=' in a}; p = {k: int(v) if k in ('n', 'd') else v for k, v in p.items()}; g, r = solve(p, [-MU, -70., -35., 0., 35., 70., MU], .7 * .9, True); f = HERE.parent / 'work' / f'studs_sl{p.get("sl", 0):.0f}_tb{p["tb"]:.0f}.json'; f.write_text(json.dumps(dict(shape=g, rows=[{k: v for k, v in q.items() if k not in ('P', 'pts')} for q in r]), default=float)); sys.exit()
    if 'life' in sys.argv:
        for f in sys.argv[2:]: q = json.loads(pathlib.Path(f).read_text()); g = q['shape']; g['d'] = int(g['d']); print(pathlib.Path(f).stem, 'preload lost 0.1', stud_life(g, q['rows'], cycles(g['face'] / 1e3)), flush=True)
        sys.exit()
    if 'fatigue' in sys.argv:                                             # preload lost over the years: assumed 0, 10 and 20 % of 0.7 fub
        p = {a.split('=')[0]: float(a.split('=')[1]) for a in sys.argv[1:] if '=' in a}; p = {k: int(v) if k in ('n', 'd') else v for k, v in p.items()}; cyc = cycles(p.get('face', 7300) / 1e3); print('moment goes from %.0f to %.0f MN m' % (min(c[0].min() for c in cyc), max(c[1].max() for c in cyc)), flush=True)
        for loss in (.1,):
            g, r = solve(p, [-MU, -70., -35., 0., 35., 70., MU], .7 * (1 - loss), True); print('preload lost', loss, 'share of the stress for 25 years', stud_life(g, r, cyc), flush=True)
        sys.exit()
    p = {a.split('=')[0]: float(a.split('=')[1]) for a in sys.argv[1:] if '=' in a and a[:4] != 'name'}; p = {k: int(v) if k in ('n', 'd') else v for k, v in p.items()}; t = time.time(); g = {**D, **p}; Fr = .9 * AREA[int(g['d'])] * 1000 / 1.25 / 1e6; one = 2 * MU / g['n'] * max(g['rs'], g['rs2']) / (g['rs']**2 + g['rs2']**2) * 1e3
    print('stiff flange', round(one, 3), 'MN a stud, share', round(one / Fr, 2)); print('no preload, as the code counts prying'); _, a = solve(p, [MU], 0., True); print('share with prying', round(a[0]['stud'] / Fr, 2)); print('preloaded'); _, b = solve(p, [0., 40., 80., MU], .7, True); print(round(time.time() - t), 's')
