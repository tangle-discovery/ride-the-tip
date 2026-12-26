"""How far the generator's rotor stands off the centre of the stator at the middle of the coils, and how near the magnets are to drawing it onto the stator.     python analysis/strength/rotor_centre.py NAME ... [times]     NAME: frame_NAME.json of frame_solid.py (or a path)
Stator side: solid half of frame, foot, nose ring and nose, held at the joint to the bedplate, which moves both sides alike and drops out. Rotor side: shaft with the ring of the rotor out to r 2560 as a body of revolution (first harmonic); box and rim beyond it by their ratio 0.276 (rotor_waves.py rotor, 144 round, rim of 70 as drawn; the older drum had 0.258), as tilting about the disc.
Bearings: front toroidal, rear spherical, neither holds against tilting. Rollers by Palmgren (from memory); radial play is an ASSUMPTION, no drawing or maker gives one (tolerances/stack.py: 0.35 mm; the rollers are drawn with 0.15 to each ring).
Magnets: 1.216e7 N/m3, difference of the pull at 0 and 1 mm smaller gap in the field model with the iron's saturation curve, open circuit (analysis/generator/machine.py); a straight line, although the pull grows faster the narrower the gap (4 % from the first to the second mm). Times pi r L: 4.2e8 N for a metre of shift.
Weight: sag of the stator's own frame and of the generator disc is taken as set out in every case. 'as hung': shaft, nose, rollers and play under the rotor's weight stay in. 'set out': these too, at standstill before the magnets pull.
Not in it: gaps opening in the studs, heat, wear, ovality, blades that twist, the iron of the coils as a stiffener. Nothing here has been built."""
import sys, json, math, pathlib; H = pathlib.Path(__file__).resolve(); R = H.parents[2]; sys.path[:0] = [str(H.parent), str(R/'analysis')]
import numpy as np, nose_shape as N; E, NU = 210e9, .3; C1, C2, W1, W2, COIL = 4.350, 6.220, .720, .971, 5.490; GRAD = 12159800.*math.pi*5.07*2.17; RATIO = .276
def outlines():
    c = dict(face=7900, front=((6795., 1235., 619.), (7200., 1351.1, 1158.)), inner=7300., bore=850., bigi=800., ri=1310., re=1990., no=1900., tn=190., seat=(7096., 7190., 1650., 150., 60.)); O, I = N.cone(**c); clip = lambda L: [tuple(map(float, p)) for p in N.rounded(L) if p[0] <= 7899]
    O, I = clip(O), clip(I); O[0] = (3895., 1235.); i = [k for k, p in enumerate(O) if abs(p[0]-7096) < .1 and p[1] > 1640][0]
    a = O[:i]; foot = [(7096., 1500.), (7016., 1500.), (7016., 1995.), (6170., 1995.), (6170., 2060.), (6679.75, 2060.), (6679.75, 4475.), (4905.25, 4475.), (4405.25, 4475.), (4405.25, 4520.), (6759.75, 4520.), (6759.75, 2060.), (7096., 2060.), (7096., 1650.)]
    a = [p for p in a if p[1] < 1499]; nose = a+[(7096., 1499.)]+foot+O[i+1:]+[(7900., 1990.), (7900., 1310.)]+[p for p in I if p[0] > 5900][::-1]+[(5900., 850.), (5450., 1000.), (3895., 1000.)]
    q = [(4170+1600*(1-math.cos(t)), 1945+350*(1-math.sin(t))) for t in np.linspace(0, math.pi/2, 12)]                       # quarter ellipse behind the flange, 1600 along, 350 up
    shaft = [(3870., 1665.), (3870., 2500.), (4170., 2500.), (4170., 2560.), (4270., 2560.), (4270., 2310.)]; k = next(i for i, p in enumerate(q) if p[1] < 2300 and p[0] > 4171)
    shaft += [(4170.5, 2310.), (4170.5, 2296.)]+[p for p in q[k:]]+[(6720., 1945.), (6720., 1665.)]; return nose, shaft
def body(L, fixs, h, marks, ribs=False):
    """marks: name -> (kind, s0, s1, r) stretches of the skin; returns a solver: loads {name: (radial N, or tilting N m)} -> [shift, tilt] of each mark"""
    import ngsolve as ng
    P = []; hit = lambda a, b: next((m for m, (k, x0, x1, r) in marks.items() if (k == 'r' and abs(a[1]-r) < .5 and abs(b[1]-r) < .5 and min(a[0], b[0]) > x0-.5 and max(a[0], b[0]) < x1+.5) or (k == 's' and abs(a[0]-r) < .5 and abs(b[0]-r) < .5 and min(a[1], b[1]) > x0-.5 and max(a[1], b[1]) < x1+.5)), None)
    for a, b in zip(L, L[1:]+L[:1]):                                       # cut the straight pieces where a mark begins or ends
        t = {0.}; d = np.subtract(b, a)
        for k, x0, x1, r in marks.values():
            i, j = (0, 1) if k == 'r' else (1, 0)
            if abs(a[j]-r) < .5 and abs(b[j]-r) < .5: t |= {float((x-a[i])/d[i]) for x in (x0, x1) if .3 < (x-a[i])*np.sign(d[i]) < abs(d[i])-.3}
        P += [tuple(np.add(a, d*x)) for x in sorted(t)]
    P = [p for i, p in enumerate(P) if np.hypot(*np.subtract(p, P[i-1])) > .2]; A = .5*sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(P, P[1:]+P[:1])); P = P if A > 0 else P[::-1]
    from netgen.occ import WorkPlane, Glue, OCCGeometry, Axes
    def face(Q): w = WorkPlane().MoveTo(Q[0][0]/1e3, Q[0][1]/1e3); [w.LineTo(q[0]/1e3, q[1]/1e3) for q in Q[1:]]; return w.Close().Face()
    f0 = face(P); f0.faces.name = 'steel'; fs = [f0]
    if ribs: f1 = face([(6170., 2060.), (6679.75, 2060.), (6679.75, 4475.), (4905.25, 4475.), (4905.25, 4385.), (5910., 3955.), (6170., 3575.)]); f1.faces.name = 'rib'; fs.append(f1)
    S_ = Glue(fs) if ribs else f0; seen = set()
    for e in S_.edges:
        a, b = ((v.p.x*1e3, v.p.y*1e3) for v in e.vertices); nm = 'fix' if fixs and min(a[0], b[0]) > fixs-.5 else hit(a, b) or 'free'; seen.add(nm); e.name = nm
    assert set(marks) <= seen, (set(marks)-seen); m = ng.Mesh(OCCGeometry(S_, dim=2).GenerateMesh(maxh=h/1e3)); V = ng.H1(m, order=3, dim=3, dirichlet='fix' if fixs else ''); u, v = V.TnT(); r = ng.y; mu, la = E/2/(1+NU), E*NU/(1+NU)/(1-2*NU)
    def eps(w): D = ng.Grad(w); return (D[0, 0], D[1, 1], (w[1]+w[2])/r, D[0, 1]+D[1, 0], D[2, 1]-(w[1]+w[2])/r, D[2, 0]-w[0]/r)
    def sig(e): t = la*(e[0]+e[1]+e[2]); return [t+2*mu*e[i] for i in range(3)]+[mu*e[i] for i in (3, 4, 5)]
    a_ = ng.BilinearForm(V, symmetric=True); a_ += sum(p*q for p, q in zip(sig(eps(u)), eps(v)))*r*ng.dx('steel')
    if ribs:                                                              # twelve plates of 30, flat: they carry along the shaft and outwards only
        fr = 12*.030/(2*math.pi*r); eu, ev = eps(u), eps(v); c = E/(1-NU*NU); a_ += fr*(c*(eu[0]+NU*eu[1])*ev[0]+c*(eu[1]+NU*eu[0])*ev[1]+mu*eu[3]*ev[3])*r*ng.dx('rib'); a_ += 1e-5*sum(p*q for p, q in zip(sig(eu), eps(v)))*r*ng.dx('rib')
    if not fixs:
        for nm in ('seat1', 'seat2'): a_ += 1e6*(u[1]*v[1])*r*ng.ds(nm)     # hair springs: only take out the free movement; loads are in balance
        a_ += 1e6*u[0]*v[0]*r*ng.ds('seat1')
    a_.Assemble(); inv = a_.mat.Inverse(V.FreeDofs(), inverse='sparsecholesky'); area = {nm: float(ng.Integrate(r*ng.ds(nm), m)) for nm in marks}; sm = {nm: float(ng.Integrate(ng.x*r*ng.ds(nm), m))/area[nm] for nm in marks}
    def run(loads):
        f = ng.LinearForm(V); f += 0*v[0]*ng.dx
        for (nm, kind), F in loads.items():                                   # real force = pi x the integral over the section, for loads that go round with the cosine
            f += (F/math.pi/area[nm]*v[1]*r*ng.ds(nm)) if kind == 'side' else (-F/math.pi/float(ng.Integrate(r**3*ng.ds(nm), m))*ng.y*v[0]*r*ng.ds(nm))    # tilt: pushes along the shaft, + brings larger s up
        f.Assemble(); w = ng.GridFunction(V); w.vec.data = inv*f.vec; o = {}
        for nm, (k, *_) in marks.items():
            I = lambda q: float(ng.Integrate(q*r*ng.ds(nm), m))/area[nm]
            o[nm] = (I(w[1]) if k == 'r' else I((w[1]-w[2])/2), -I(w[0]*r)/I(r*r), sm[nm])         # shift, tilt (rise per m of s), place
        return o
    return run, m.ne
L_, LC = C2-C1, 2.1695; KP = np.diag([GRAD, GRAD*LC**2/12])                       # what the magnets push, N and N m, for 1 m of shift and 1 rad of tilt at the middle of the coils
def shaft(h=60.):
    """rotor side, between its bearings, per N and N m: [shift, tilt] at the middle of the coils against the line through the two seats, and the shares on the two bearings; loads: tilting at the hub, force and tilting at the coils"""
    _, sh = outlines(); b, _ = body(sh, None, h, dict(seat1=('r', (C1-W1/2)*1e3, (C1+W1/2)*1e3, 1665.), seat2=('r', (C2-W2/2)*1e3, (C2+W2/2)*1e3, 1665.), hub=('s', 1690., 1900., 3870.), ring=('s', 2310., 2560., 4270.))); o = {}
    for nm, F, M, s, at in (('hub M', 0., 1e6, 3.87, 'hub'), ('coil F', 1e6, 1e6*(COIL-4.27), 4.27, 'ring'), ('coil M', 0., 1e6, 4.27, 'ring')):
        r2 = -(F*(s-C1)+M)/L_; r1 = -F-r2; q = b({(at, 'side'): F, (at, 'tilt'): M, ('seat1', 'side'): r1, ('seat2', 'side'): r2}); t = (q['seat2'][0]-q['seat1'][0])/L_; g = q['ring'][1]
        o[nm] = np.array([q['ring'][0]+g*(COIL-q['ring'][2])-q['seat1'][0]-t*(COIL-C1), g-t, -r1, -r2])/1e6
    return o
def drum():
    """box and rim of the rotor: its stored ratio is that of one pattern, a tilting about the middle of its disc (s 4.22)"""
    v = np.array([COIL-4.22, 1.]); return RATIO/(v@KP@v)*np.outer(v, v)
def rollers(F, l, z):
    """give of one bearing, m, without its play"""
    q = 4.6*np.abs(F)/z/np.cos(np.radians(10 if z == 58 else 0)); return 2*3.84e-5*q**.9/l**.8*1e-3
BR = ((600., 29), (300., 58)); LINE = np.array([[1-(COIL-C1)/L_, (COIL-C1)/L_], [-1/L_, 1/L_]])     # shift and tilt at the coils from the shifts of the two seats
def frame(name):
    """stator side from frame_solid.py: 2 x 2 at the coils, 2 x 2 at the bearing seats, 2 x 2 between them (m per N ...)"""
    p = pathlib.Path(name); d = json.loads((p if p.exists() else H.parent/f'frame_{name}.json').read_text()); a, b, c, e = (d[k] for k in ('coil 1 MN', 'coil 1 MNm', 'b1 1 MN', 'b2 1 MN')); m = lambda *q: np.array(q)*1e-9; x = (a['coil_mrad']+b['coil_mm'])/2; y = (c['b2_mm']+e['b1_mm'])/2
    return m([a['coil_mm'], x], [x, b['coil_mrad']]), m([c['b1_mm'], y], [y, e['b2_mm']]), m([c['coil_mm'], e['coil_mm']], [c['coil_mrad'], e['coil_mrad']])
def matrix(fr, sh, W):
    """all that gives way under the pull, rollers at the slope they have under the weight W; and its parts"""
    CS, CB, CX = fr; SB = np.stack([sh['coil F'][2:], sh['coil M'][2:]], 1); roll = np.diag([float(rollers(abs(w)*1.01, *b)-rollers(abs(w)*.99, *b))/(.02*abs(w)) for w, b in zip(W, BR)]); own = np.stack([sh['coil F'][:2], sh['coil M'][:2]], 1); own = (own+own.T)/2
    return dict(frame_with_nose=CS, nose_at_bearings=LINE@CB@SB-LINE@CX.T-CX@SB, rollers=LINE@roll@SB, shaft=own, drum=drum())
def edge(C):
    """pull over stiffness of the worst movement: 1 means the rotor draws itself onto the stator"""
    w, v = np.linalg.eig(C@KP); i = int(np.argmax(w.real)); q = v[:, i].real; return float(w.real[i]), q/np.abs(q).max()
def offset(fr, sh, My, Mz, W, play=.35e-3, pull=1., rest=0., out=None):
    """[shift, tilt] x [up, sideways] x time at the middle of the coils, m and rad, rotor against stator. My > 0 presses the rear bearing down on the nose, as in crew/checks/foot_life.py. W: (front, rear) load on the nose, N, down positive. rest: what is set out before the magnets pull"""
    CS, CB, CX = fr; mom = np.stack([-My, Mz]); P = matrix(fr, sh, W); G = np.linalg.inv(np.eye(2)-sum(P.values())@KP) if pull else np.eye(2); e = np.zeros((2, 2, len(My))); D = drum(); own = np.stack([sh['coil F'][:2], sh['coil M'][:2]], 1); SB = np.stack([sh['coil F'][2:], sh['coil M'][2:]], 1)
    for it in range(60):
        Q = np.einsum('ij,jkt->ikt', KP, e)*pull; B = np.einsum('i,kt->ikt', sh['hub M'][2:], mom)+np.einsum('ij,jkt->ikt', SB, Q); B[0, 0] -= W[0]; B[1, 0] -= W[1]; y = np.einsum('ij,jkt->ikt', CB, B)-np.einsum('ji,jkt->ikt', CX, Q)
        for i, b in enumerate(BR): f = np.hypot(*B[i]); y[i] += B[i]/np.sqrt(f*f+2e5**2)*(play+rollers(f, *b))
        new = np.einsum('ij,jkt->ikt', LINE, y)+np.einsum('i,kt->ikt', sh['hub M'][:2], mom)+np.einsum('ij,jkt->ikt', own+D, Q)-np.einsum('ij,jkt->ikt', CX, B)+np.einsum('ij,jkt->ikt', CS, Q)-rest; d = np.einsum('ij,jkt->ikt', G, new-e); e = e+d*(1. if it < 6 else .5)
        if np.abs(d[0]).max() < 2e-6: break
    if out is not None: out.append(float(np.abs(d[0]).max()))
    return e
def weights():
    W = ((347.3, 0.), (218.6, -2.78), (100.6, 5.2), (163.6, 5.3)); g = 9.81e3; r2 = sum(m*g*(s-C1) for m, s in W)/L_; return sum(m*g for m, _ in W)-r2, r2          # hub, blades, shaft, rotor of the generator: t and place, m behind the hub centre
def sag(fr, sh, W, play=.35e-3):
    """downwards, mm, under weight alone, no magnets: stator frame under its own 307.5 t (at s 5.694), rotor by nose, rollers, play and shaft; ring and shaft under the weight of the generator rotor (163.6 t at s 5.3); its box and rim by the drum's ratio"""
    g = 9.81; F = 307458*g; st = fr[0]@np.array([F, F*(5.694-COIL)]); z = np.zeros(1); ro = -offset(fr, sh, z, z, W, play, pull=0)[:, 0, 0]; G = 163600*g; own = np.stack([sh['coil F'][:2], sh['coil M'][:2]], 1); ri = (own+drum())@np.array([G, G*(5.3-COIL)])
    return {k: [round(float(v[0])*1e3, 2), round(float(v[1])*1e3, 3)] for k, v in dict(stator_frame=st, rotor_by_nose_rollers_play=ro, generator_rotor_itself=ri).items()}
def main():
    sh = shaft(); W = weights(); print('weights on the bearings, MN: front %.1f, rear %.1f' % (W[0]/1e6, W[1]/1e6)); print('pull: %.0f MN for a metre of shift, %.0f MN m for a radian of tilt' % (KP[0, 0]/1e6, KP[1, 1]/1e6)); old = H.parent/'results_rotor_centre.json'; out = json.loads(old.read_text()) if old.exists() else {}      # what stands there stays: the page reads it
    for nm in sys.argv[1:]:
        fr = frame(nm); P = matrix(fr, sh, W); C = sum(P.values()); w, v = edge(C); o = out[pathlib.Path(nm).stem] = dict(pull_over_stiffness=round(w, 3), grows=round(1/(1-w), 2) if w < 1 else None, tilt_mrad_for_1_mm=round(float(v[1]/v[0]), 3), alone={k: round(edge(q)[0], 3) for k, q in P.items()}, sag_mm_mrad_down=sag(fr, sh, W)); print(nm, json.dumps(o), flush=True)
    (H.parent/'results_rotor_centre.json').write_text(json.dumps(out, indent=1)+'\n'); return fr, sh, W, out
def times(fr, sh, W):
    from base import series, hub_moments; D = [(r, *hub_moments(r['d'])) for r in series().runs]; F = [(r, *hub_moments(r['d'])) for r in series().fatigue]; o = {}; z = np.zeros(1); ends = np.array([-LC/2, 0, LC/2]); err = []
    far = lambda e: np.max([np.hypot(*(e[0]+x*e[1])) for x in ends], 0)          # the farthest of both ends and the middle of the coils
    for play in (.35e-3, .7e-3, 1.0e-3):
        base = offset(fr, sh, z, z, W, play, pull=0)
        for t in ('as hung', 'set out', 'set out, 0.3 mm wrong'):
            rest = 0. if t == 'as hung' else base.copy()
            if 'wrong' in t: rest[0, 0] += .3e-3
            f = lambda a, b, k=1.: offset(fr, sh, a*k, b*k, W, play, rest=rest, out=err); u = [f(a, b) for _, a, b in F]; m = np.concatenate([np.hypot(*e[0]) for e in u]); w = np.concatenate([np.full(e.shape[2], r['reps']/e.shape[2]) for e, (r, *_) in zip(u, F)]); i = np.argsort(m); c = np.cumsum(w[i])/w.sum(); ends_ = np.concatenate([far(e) for e in u])
            q = o[f'play {play*1e3:.2f}, {t}'] = dict(no_wind=round(float(np.hypot(*f(z, z)[0])[0])*1e3, 2), everyday_mean=round(float((m*w).sum()/w.sum())*1e3, 2), below_it_95_in_100=round(float(m[i][np.searchsorted(c, .95)])*1e3, 2), everyday_largest=round(float(m.max())*1e3, 2), everyday_largest_at_the_ends_of_the_coils=round(float(ends_.max())*1e3, 2), swing_from_the_mean=round(max(float(np.hypot(*(e[0]-e[0].mean(1, keepdims=True))).max()) for e in u)*1e3, 2))
            for k in (1., 1.35): v = [(float(far(f(a, b, k)).max()), str(r.get('file') or r.get('name') or r.get('tag') or '')) for r, a, b in D]; q[f'worst run x {k}, at the ends'] = [round(max(v)[0]*1e3, 2), max(v)[1]]
            print(f'play {play*1e3:.2f}, {t}:', json.dumps(q), flush=True)
    print('largest rest of the search, mm', max(err)*1e3); return o
if __name__ == '__main__':
    T_ = 'times' in sys.argv and sys.argv.remove('times') is None; r = main()
    if T_: r[3]['mm, '+sys.argv[-1]] = times(*r[:3]); (H.parent/'results_rotor_centre.json').write_text(json.dumps(r[3], indent=1)+'\n')
