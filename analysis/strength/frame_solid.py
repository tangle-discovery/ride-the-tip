"""Give of the stator's frame as a solid half: forged nose (held at the joint, s 7900) with its ring, foot, inner tube, disc of 80 with the twelve man-holes of 1040, drum of 45, twelve ribs of 30 with their flange of 160 x 22. All welds full. Loads: 1 MN and 1 MN m of magnetic pull on the drum over the length of the coils (tilting: a pull that grows evenly from one end to the other), 1 MN on each seat of the bearings.
python frame_solid.py size=90 [rib=30] [nrib=12] [foot=80] [disc=80] [drum=45] [tube=65] [seat=94] [flange=160] [man=520] tag=NAME      on the farm only. Writes frame_NAME.json: shift [mm] and tilt [mrad] of the drum at the middle of the coils, shift of the seats.
yoke=E: the back iron of the coils, r 4520 to 4613, as 24 blocks of 15 degrees with slits of 40 mm between them (they only touch, and the pull opens their joints), with E times the stiffness of steel (joints between the sheets; assumed); 0: none. shims=1: each block stands on 12 shims of 110 x 55 (three places along, four round; drawn 1.8 thick, here 10, else no mesh) and touches nowhere else; shims=0: stuck to the drum with its whole back. rdo: outside of the drum. feet=1: iron 20 off the drum, each block on 2 x 13 feet of 80 x 36 instead of shims. deep: depth of the front hoop; from 300 on an angle, web hw, flange hb x ht pointing to the disc; bw: a second web of that thickness at the flange's far edge, which closes it to a box. ribf=depth: ribs run on to the front hoop with that depth there. hoops=1: the three hoops inside the drum, 16 x 90 with a flange of 84 x 16.
Left out: teeth and copper of the coils (they would stiffen a little), windows and small holes in the drum, slots for the rotor lock, the bolts (foot and ring are one piece), the bedplate's own bending round the joint. Nothing here was built."""
import sys, os, json, math, time, pathlib; H = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent)]; A = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a); sys.argv = sys.argv[:1]; f = lambda k, d: float(A.get(k, d))
import numpy as np, gmsh, rotor_centre as R, tet10, fe_castings as F; COIL = R.COIL; t0 = time.time()
size, rib, nrib, foot, disc, drum, tube, seat, flange, man = (f(*q) for q in (('size', 90), ('rib', 30), ('nrib', 12), ('foot', 80), ('disc', 80), ('drum', 45), ('tube', 65), ('seat', 94), ('flange', 160), ('man', 520))); yoke, hoops, shims, deep = f('yoke', .5), f('hoops', 1), f('shims', 1), f('deep', 90); hw, hb, ht, ribf, bw = f('hw', 26), f('hb', 84), f('ht', 16), f('ribf', 0), f('bw', 0); RDO, feet = f('rdo', 4520), f('feet', 0); GAP = (20. if feet else 10.) if shims and yoke else 0.
nose, _ = R.outlines(); D0, D1, TI, TO, DI = 6679.75, 6759.75, 1995., 1995.+tube, RDO-drum; f0 = 7096.-foot; k = nose.index((7016., 1500.)); q = [p for p in nose]
q = [((f0 if p[0] == 7016. else p[0]), p[1]) for p in q]; q = [(p[0], {2060.: TO, 4475.: DI, 4520.: RDO}.get(p[1], p[1])) for p in q]; q = [((D1-disc if p[0] == 6679.75 else p[0]), p[1]) for p in q]; q = [((7096.+seat if p[0] == 7190. else p[0]), p[1]) for p in q]; q = [p for i, p in enumerate(q) if not i or np.hypot(*np.subtract(p, q[i-1])) > .5]; D0 = D1-disc
gmsh.initialize(); o = gmsh.option.setNumber; o('General.Terminal', 0); o('General.NumThreads', 1); G = gmsh.model.occ
def poly(P, y=0.): v = [G.addPoint(p[0], y, p[1]) for p in P]; return G.addPlaneSurface([G.addCurveLoop([G.addLine(v[i], v[(i+1) % len(v)]) for i in range(len(v))])])
def turn(e, a): G.rotate(e, 0, 0, 0, 1, 0, 0, a)
s = poly(q); body = [e for e in G.revolve([(2, s)], 0, 0, 0, 1, 0, 0, math.pi) if e[0] == 3]; turn(body, -math.pi/2 if False else 0.)      # the half whose y has one sign; found out below
YS = None; add = []
P = [(6170., TO-8), (D0+8, TO-8), (D0+8, DI-15), (D0+8, DI+8), (4905.25, DI+8), (4905.25, 4385.), (5910., 3955.), (6170., 3575.)]; E_ = [(4905.25, 4385.), (5910., 3955.), (6170., 3575.), (6170., TO-8)]; IN = [(4905.25, 4363.), (5896., 3938.), (6150., 3571.), (6150., TO-8)]
if ribf: P[4:7] = [(4440., DI+8), (4440., DI-ribf), (5910., min(3955., DI-ribf))]; E_[:2] = P[5:7]; IN[:2] = [(4440., DI-ribf-22), (5896., min(3938., DI-ribf-22))]      # ribs run on to the front ring
side = 1 if G.getCenterOfMass(*body[0])[1] > 0 else -1; n2 = int(nrib/2)
for i in range(n2):
    a = side*-math.pi/nrib*(2*i+1); w = [(P, rib)]+([(E_+IN[::-1], flange)] if flange else [])
    for L, w_ in w: e = [x for x in G.extrude([(2, poly(L, -w_/2))], 0, w_, 0) if x[0] == 3]; turn(e, a); add += e
if hoops:
    for x in (4405.25-16, 4405.25+445, 4405.25+865): add += [e for e in G.revolve([(2, poly([(x, DI+8), (x+16, DI+8), (x+16, DI-90), (x+50, DI-90), (x+50, DI-106), (x-34, DI-106), (x-34, DI-90), (x, DI-90)]))], 0, 0, 0, 1, 0, 0, math.pi) if e[0] == 3] if x > 4405.25 else [e for e in G.revolve([(2, poly([(x, DI), (x+16, DI), (x+16, DI+45), (x+24, DI+45), *([(x+24, DI-deep), (x+50, DI-deep), (x+50, DI-deep-16), (x-34, DI-deep-16), (x-34, DI-deep), (x, DI-deep)] if deep < 300 else [(x+24, DI-hw), (x+24+hw, DI-hw), (x+24+hw, DI-deep), (x+24+hb, DI-deep), (x+24+hb, DI-deep-ht), (x+24, DI-deep-ht), (x+24, DI-45), (x, DI-45)])]))], 0, 0, 0, 1, 0, 0, math.pi) if e[0] == 3]
if bw: x = 4405.25-16+24+hb; add += [e for e in G.revolve([(2, poly([(x-bw, DI+8), (x, DI+8), (x, DI-deep-ht/2), (x-bw, DI-deep-ht/2)]))], 0, 0, 0, 1, 0, 0, math.pi) if e[0] == 3]
body, _ = G.fuse(body, add); G.synchronize()
if man:
    c = []
    for i in range(7):
        t = G.addCylinder(D0-20, 0, 2900., disc+40, 0, 0, man); turn([(3, t)], side*-math.pi/6*i); c.append((3, t))
    body, _ = G.cut(body, c)
b = G.addBox(3000, 0 if side > 0 else -6000, -6000, 6000, 6000, 12000); body, _ = G.intersect(body, [(3, b)]); G.synchronize(); V = gmsh.model.getEntities(3); assert len(V) == 1, V; vol = G.getMass(*V[0])
if yoke:
    ys = []; w = 40/4520/2
    for i in range(12): e = [x for x in G.revolve([(2, poly([(4405.25, RDO+GAP), (6574.75, RDO+GAP), (6574.75, RDO+GAP+93.2), (4405.25, RDO+GAP+93.2)]))], 0, 0, 0, 1, 0, 0, math.pi/12-2*w) if x[0] == 3]; turn(e, math.pi/12*i+w); ys += e
    pads = []
    if shims and feet:                                                    # 13 feet a bar, two bars a block, 80 along and 36 round
        for i in range(12):
            for al in (3.75, 11.25):
                for x in [4405.25+90+k_*(2169.5-180)/12 for k_ in range(13)]:
                    a = 36./RDO; e = [q_ for q_ in G.revolve([(2, poly([(x-40, RDO), (x+40, RDO), (x+40, RDO+GAP), (x-40, RDO+GAP)]))], 0, 0, 0, 1, 0, 0, a) if q_[0] == 3]; turn(e, math.radians(15*i+al)-a/2); pads += e
        ys, _ = G.fuse(ys, pads)
    elif shims:
        for i in range(12):
            for j in range(4):
                for x in (4405.25+250, COIL*1e3, 6574.75-250):
                    a = .055/4.52; e = [q_ for q_ in G.revolve([(2, poly([(x-55, RDO), (x+55, RDO), (x+55, RDO+GAP), (x-55, RDO+GAP)]))], 0, 0, 0, 1, 0, 0, a) if q_[0] == 3]; turn(e, math.pi/12*(i+(j+.5)/4)-a/2); pads += e
        ys, _ = G.fuse(ys, pads)
    vol += sum(G.getMass(*e) for e in ys); G.fragment(V, ys); G.synchronize()
print('solid', round(2*vol*7.85e-9, 1), 't, side', side, round(time.time()-t0), 's', flush=True)
g = gmsh.model.mesh.field; g.add('MathEval', 1); g.setString(1, 'F', f'Min({size}, {size*.45}+0.35*Sqrt((Sqrt(y*y+z*z)-1950)^2+(x-7000)^2)/3)'); g.setAsBackgroundMesh(1)
for k_, v in {'Mesh.MeshSizeExtendFromBoundary': 0, 'Mesh.MeshSizeFromPoints': 0, 'Mesh.MeshSizeFromCurvature': 0, 'Mesh.SecondOrderLinear': 1, 'Mesh.Algorithm3D': 10, 'Mesh.Optimize': 1}.items(): o(k_, v)
gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2); n_, X, _ = gmsh.model.mesh.getNodes(); X = X.reshape(-1, 3)/1e3; new = np.zeros(int(n_.max())+1, int); new[n_] = np.arange(len(n_)); et, _, en = gmsh.model.mesh.getElements(3); T = new[en[list(et).index(11)].reshape(-1, 10)][:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]; st, _, sn = gmsh.model.mesh.getElements(2); S = new[sn[list(st).index(9)].reshape(-1, 6)]; gmsh.finalize()
u = np.unique(T); k = np.full(len(X), -1); k[u] = np.arange(len(u)); X, T, S = X[u], k[T], k[S]; tet10.sound(X, T); C, n = F.faces(X, S); r = np.hypot(C[:, 1], C[:, 2]); wt = np.abs(np.einsum('ij,ij->i', np.cross(X[T[:, 1]]-X[T[:, 0]], X[T[:, 2]]-X[T[:, 0]]), X[T[:, 3]]-X[T[:, 0]])).sum()/6*2*7.85; print(len(X), 'nodes, mesh weighs', round(float(wt), 1), 't', round(time.time()-t0), 's', flush=True); assert abs(wt/(2*vol*7.85e-9)-1) < .01
on = lambda rr, a, b: (np.abs(r-rr) < .02) & (np.abs(n[:, 0]) < .1) & (C[:, 0] > a) & (C[:, 0] < b); Zs = dict(coil=on((RDO+93.2+GAP)/1e3 if yoke else RDO/1e3, 4.40525, 6.57475), b1=on(1.235, R.C1-R.W1/2, R.C1+R.W1/2), b2=on(1.235, R.C2-R.W2/2, R.C2+R.W2/2))
def pull(z, tilt=0):                                                        # normal pressure that goes round with the cosine from +z; half of 1 MN, or half of 1 MN m
    def t(x): h = np.hypot(x[:, 1], x[:, 2]); c = x[:, 2]/h; return np.c_[0*c, x[:, 1]/h, c]*(c*((x[:, 0]-COIL) if tilt else 1))[:, None]
    L = F.press(X, S, Zs[z], t); tot = (L[:, 2]*(X[:, 0]-COIL)).sum() if tilt else L[:, 2].sum(); return L*.5e6/tot
HL = 2.1695/2; SH = (lambda q: 1+0*q, lambda q: q, lambda q: (3*q*q-1)/2)            # patterns of pull along the coils: even, tilted, bulged
def wave(n, k=0):                                                           # 1 Pa cos(n a) x pattern on the drum
    def t(x): h = np.hypot(x[:, 1], x[:, 2]); a = np.arctan2(x[:, 1], x[:, 2]); return np.c_[0*h, x[:, 1]/h, x[:, 2]/h]*(np.cos(n*a)*SH[k]((x[:, 0]-COIL)/HL))[:, None]
    return F.press(X, S, Zs['coil'], t)
Ls = [pull('coil'), pull('coil', 1), pull('b1'), pull('b2'), *[wave(n_, k_) for n_ in (2, 3) for k_ in range(3)]]; print('loads', [l.sum(0).round(1).tolist() for l in Ls]); fix = X[:, 0] > 7.9-1e-5; sym = np.abs(X[:, 1]) < 1e-6; print('held', int(fix.sum()), 'on the cut', int(sym.sum()), 'areas', {k: int(v.sum()) for k, v in Zs.items()}, flush=True)
U, _ = tet10.solve(X, T, (None, np.unique(np.r_[(3*np.nonzero(fix)[0][:, None]+np.arange(3)).ravel(), 3*np.nonzero(sym)[0]+1])), Ls, 210e9, .3, int(f('threads', 4)), **(dict(soft=np.where(np.hypot(*X[T[:, :4]].mean(1)[:, 1:].T) > (RDO+(GAP if feet else .5))/1e3, yoke, 1.)) if yoke else {})); out = dict(args=A, nodes=len(X), steel_t=round(float(wt), 1))
def see(z, u):                                                             # work-conjugate: mean of the push of a unit load
    return float((pull(z)*u).sum()/.5e6)*1e3
for nm, u in zip(('coil 1 MN', 'coil 1 MNm', 'b1 1 MN', 'b2 1 MN'), U): out[nm] = dict(coil_mm=round(see('coil', u), 4), coil_mrad=round(float((pull('coil', 1)*u).sum()/.5e6)*1e3, 5), b1_mm=round(see('b1', u), 4), b2_mm=round(see('b2', u), 4)); print(nm, out[nm], flush=True)
RD = (RDO+93.2+GAP)/1e3*(1-40/4520/(math.pi/12)) if yoke else RDO/1e3
for i, n_ in enumerate((2, 3)):                                              # give, m for a pull of 1 Pa, pattern k answered in pattern j; scaled to the loaded area; rotor_waves.py puts it together with the rotor's
    M_ = np.array([[float((wave(n_, j_)*U[4+3*i+k_]).sum())/(math.pi/2*RD*2*HL/(2*j_+1)) for k_ in range(3)] for j_ in range(3)]); out[f'give {n_} waves'] = M_.tolist(); print('frame alone,', n_, 'waves, pull over stiffness %.3f' % max(np.linalg.eigvals(M_*12159800.).real), flush=True)
(H.parent/'work/fe'/f"frame_{A.get('tag', 'x')}.json").write_text(json.dumps(out, indent=1)+'\n'); print('ALL DONE', round(time.time()-t0), 's')
