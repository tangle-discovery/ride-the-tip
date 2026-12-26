"""The foot of the stator on the larger nose (CREW_BED=new): ring 80 thick from the nose's ring (r 1650) out to the inner tube of the spider (r 1995), the tube, the inner part of the stator disc and the ribs, as one solid half (all welds full). The model ends at r 3000, where the disc goes on in truth; the load enters at that cut edge, so what stands beside it (r 2600 to 3000) says nothing about the disc and is listed apart. Limit: the nose's ring itself is taken as stiff, which makes the foot look better at its inner edge than it is.
crew/checks/lock_hold.sh foot     on the farm, never here: python crew/checks/foot_hold.py [size=34]
The foot is held behind in two ways: over the whole seat, r 1500 to 1650, and only round the bolts, r 1530 to 1622, because it can lift off elsewhere. The bolts' own pull is left out. The weight of the stator, the magnetic pull and the pins push sideways and tilt it; the torque is pure shear and added by hand.
Greatest load, all at once: weight x 1.35 with the design acceleration of the nacelle across it, pull with the rotor 3 mm off centre x 1.35 (3 mm is assumed), a push of 2.46 MN of the lock pins that nothing else answers, and 3 times the rated torque x 1.35 (assumed for a short circuit).
Every day, without factors, for the weld: tilting and shear per 0.1 m/s2 of nacelle acceleration and per 0.1 mm of off-centre, so that ranges can be put in. By hand: friction of the 72 M56 on r 1576 holds 38.7 MN m, less than the 71.3 of that short circuit, so the bolts must be fitted in foot and ring, reamed together, and carry it in shear: about 134 MN m. The bolt figures are from memory, the 3 times rated is an assumption. Nothing here has been built."""
import sys, os, json, math, time, pathlib; H = pathlib.Path(__file__).resolve(); os.environ['CREW_BED'] = 'new'; sys.path[:0] = [str(H.parents[2]/p) for p in ('analysis/strength', 'analysis', 'crew', 'cad', 'renders', '.')]
ROOT = float(next((a[5:] for a in sys.argv if a.startswith('root=')), .4)); SHAPE = '--shape' in sys.argv; THREADS = 1 if '--one' in sys.argv else 2; size = float(next((a[5:] for a in sys.argv if a.startswith('size=')), 34)); sys.argv = sys.argv[:1]
import numpy as np
MASS, CG = 307458., 5.694                                        # stator as drawn, from analysis/strength/base.py standing(); place along the shaft
GRAD = 12159800.*math.pi*5.07*2.17                                # N per m off centre, results_pull.json
WELD = 6870.                                                     # s of the butt weld between forging and tube, 146 mm ahead of the foot, 110 behind the stator disc
WD, WT = 2200., 6570.                                            # r of the weld between forging and stator disc; s of the weld of the forging in the tube, 110 ahead of the disc
ACC, PIN, SHORT = 2.56, 2.46e6, 3*17.6e6*1.35                    # m/s2, load_path.json; lock_hold.py three; assumed
BACK = 125.
RIBR = 40.                       # radius between the root of a rib and the skin of the tube
def main(more=0., R=0., RJ=0., tube=0., front=0., rib=''):
    """rib: '' plain plates welded to the tube, without their flange; 'flange': the same with the flange of 160 x 22 on the front edge down to the tube; 'turned': the first 60 mm of every rib turned and milled from the forging with radii of RIBR mm to the skin of the tube, the weld in the rib at r TO+60, the flange ending 250 mm above the tube; 'back': as turned, but the rib starts BACK mm behind the front edge of the tube with a round nose and the same radius round it, and its front edge runs forward to the plane of the flange, which ends 300 mm above the tube. tube: outer radius of the tube if not as drawn; front: how much thicker the foot is in front, mm, its corner moves with it. RJ: the joint of tube and stator disc forged in one piece with the foot, corners of radius RJ mm on both faces of the disc, the weld out in the disc at r WD and in the tube at s WT. R: foot and the end of the tube turned from one forging, the corner between them inside the tube a true radius of R mm, the weld in the tube at s = WELD, dressed flush. more: how much thicker the foot is behind, from r 1670 out, mm; there the nose leaves room"""
    import build as B, gmsh; m = B.load('stator'); from build123d import Solid, Plane, export_brep; import fe_castings as F, tet10; t = time.time(); D0, D1, TI, TO, mb = m.D0, m.D1, m.TI, m.TO, m.S['mb2']; E0, E1, EB, _ = m.HD['disc']; E0 -= front; TO = tube or TO; RO = 3000.; print('== foot thicker behind by', more, E0, E1, EB, 'tube', TI, TO, 'disc', D0, D1)
    X = lambda r, a, b: Solid.make_cylinder(r, b-a, Plane(origin=(a, 0, 0), z_dir=(1, 0, 0))); s = (X(TO+20, E0, E1)-X(EB, E0-1, E1+1))+(X(TO+20, E1-1, E1+more)-X(1670, E1-2, E1+more+1) if more else [])+(X(TO, mb, E0+2)-X(TI, mb-1, E0+3))+(X(RO, D0, D1)-X(TO-5, D0-1, D1+1))
    if R: s = s+((X(TI+1, E0-R, E0+1)-X(TI-R, E0-R-1, E0+2))-Solid.make_torus(TI-R, R, Plane(origin=(E0-R, 0, 0), z_dir=(1, 0, 0))))
    if RJ:
        for x0, x1, xc in ((D1-1, D1+RJ, D1+RJ), (D0-RJ, D0+1, D0-RJ)): s = s+((X(TO+RJ, x0, x1)-X(TO-1, x0-1, x1+1))-Solid.make_torus(TO+RJ, RJ, Plane(origin=(xc, 0, 0), z_dir=(1, 0, 0))))
    x_n = mb+(BACK+15 if rib == 'back' else -1000)
    for k in range(12 if rib != 'back' else 0): s = s+m._one(m.sr([(mb, TO-5), (D0+5, TO-5), (D0+5, RO), (mb, RO)], 30)).moved(m.at(15+30*k))
    if rib:
        re_ = TO+dict(turned=250, back=300).get(rib, 0); fl = m.cube(mb-22, mb+.5, -80, 80, re_, RO)
        if re_ > TO:                                     # the end of the flange: narrowed 1 to 4 on both sides from 160 to the 30 of the rib, and sloped 1 to 4 through its 22 mm to an edge of 4
            from build123d import Polyline as PL_, make_face as mf_, extrude as ex_
            for g_ in (1, -1): fl = fl-ex_(mf_(PL_((mb-30, g_*15, re_-1), (mb-30, g_*81, re_-1), (mb-30, g_*81, re_+264), (mb-30, g_*15, re_), close=True)), 40, dir=(1, 0, 0))
            fl = m._one(fl-ex_(mf_(PL_((mb-23, -90, re_-1), (mb-4, -90, re_-1), (mb-4, -90, re_), (mb-23, -90, re_+76), close=True)), 180, dir=(0, 1, 0)))
        for k in range(12): s = s+fl.moved(m.at(15+30*k))
    if rib in ('turned', 'back'):
        zc = math.sqrt((TO+RIBR)**2-(15+RIBR)**2); yt = (15+RIBR)*TO/(TO+RIBR); q = m.cube(max(mb, x_n), D0+5, -yt, yt, TO-10, zc)
        for g_ in (1, -1): q = q-Solid.make_cylinder(RIBR, D0-mb+200, Plane(origin=(mb-100, g_*(15+RIBR), zc), z_dir=(1, 0, 0)))
        q = m._one(q)
        if rib == 'back':                                # round nose turned as one profile, then the plate of the rib on top
            from build123d import BuildSketch, BuildLine, Polyline, RadiusArc, make_face, revolve, Axis, Location
            with BuildSketch(Plane.XZ) as sk:
                with BuildLine(): z1 = zc-math.sqrt(RIBR**2-(15+RIBR-yt)**2); Polyline((0, TO+60), (0, TO-10), (yt, TO-10), (yt, z1)); RadiusArc((yt, z1), (15, zc), RIBR); Polyline((15, zc), (15, TO+60), (0, TO+60))
                make_face()
            q = q+(revolve(sk.sketch, axis=Axis.Z).moved(Location((x_n, 0, 0))).solids()[0] & m.cube(x_n-200, x_n, -200, 200, TO-20, TO+200)); q = m._one(q+m._one(m.sr([(x_n, zc), (D0+5, zc), (D0+5, RO), (mb, RO), (mb, TO+300), (mb+BACK, TO+60), (x_n, TO+60)], 30)))
        v_ = s.volume; print('root %.0f cm3, valid %s' % (q.volume/1e3, q.is_valid))
        for k in range(12): s = s+q.moved(m.at(15+30*k)); assert s.volume >= v_-1, ('root lost the body', k); v_ = s.volume
    s = s & m.cube(5000, 8000, 0, 4000, -4000, 4000); s = max(s.solids(), key=lambda q: q.volume)
    if rib:                                              # before anything is solved: is the body whole, in its place, and iron where the pieces join?
        from OCP.BRepClass3d import BRepClass3d_SolidClassifier as CL; from OCP.gp import gp_Pnt; from OCP.TopAbs import TopAbs_IN; cl = CL(s.wrapped); bad = []; n_p = 0
        def iron(nm_, x, r, a):
            nonlocal n_p; cl.Perform(gp_Pnt(x, r*math.sin(math.radians(a))*1., r*math.cos(math.radians(a))), .01); n_p += 1
            if cl.State() != TopAbs_IN: bad.append((nm_, x, r, a))
        for a in range(3, 180, 6): [iron('foot', E0+20, r_, a) for r_ in (EB+20, 1650, TI-20)]; [iron('foot to tube', E0+d_, (TI+TO)/2, a) for d_ in (-60, 0, 40)]; [iron('tube to disc', (D0+D1)/2, TO+d_, a) for d_ in (-20, 0, 20, 60)]; [iron('tube', x_, (TI+TO)/2, a) for x_ in (mb+5, 6400)]
        for a in range(15, 180, 30): [iron('rib to tube', x_, TO+d_, a) for x_ in ((mb+BACK+20 if rib == 'back' else mb+10), 6400, D0-60) for d_ in (-10, 0, 10, 59, 61, 100)]; [iron('rib to disc', D0+d_, r_, a) for d_ in (-10, 0, 10) for r_ in (2300, 2900)]; [iron('flange to rib', mb+d_, r_, a) for d_ in (-15, 0, 10) for r_ in (TO+400, 2900)]
        cm = s.center(); print(f'iron at {n_p-len(bad)} of {n_p} places in the joints; volume {s.volume/1e9:.4f} m3; middle s {cm.X:.0f}, up {cm.Z:.1f} mm; valid {s.is_valid if isinstance(s.is_valid, bool) else s.is_valid()}', bad[:4], flush=True); assert not bad and abs(cm.Z) < 1.; VOL = s.volume/1e9
    if SHAPE: print('shape only: volume %.4f m3, valid %s, faces %d' % (s.volume/1e9, s.is_valid if isinstance(s.is_valid, bool) else s.is_valid(), len(s.faces())), 'box', s.bounding_box()); return s
    f = pathlib.Path(os.environ.get('TMPDIR', '/tmp'))/f'foot_{os.getpid()}.brep'; export_brep(s, str(f)); gmsh.initialize(); o = gmsh.option.setNumber; o('General.Terminal', 0); o('General.NumThreads', THREADS); gmsh.model.occ.importShapes(str(f)); gmsh.model.occ.synchronize(); f.unlink()
    g = gmsh.model.mesh.field; g.add('Box', 1)
    for k, v in dict(VIn=size, VOut=size*2.5, XMin=(D0-150 if RJ else E0-160), XMax=E1+5+more, YMin=-1, YMax=TO+60+2*RJ, ZMin=-TO-60-2*RJ, ZMax=TO+60+2*RJ, Thickness=400).items(): g.setNumber(1, k, v)
    if R:
        g.add('MathEval', 2); g.setString(2, 'F', f'{size*.4}+0.5*Sqrt((Sqrt(y*y+z*z)-{TI-.3*R})^2+(x-{E0-.3*R})^2)'); L_ = [1, 2]; ps = lambda e, w: f'(({e})-{w}+Sqrt((({e})-{w})^2))/2'; ab = lambda e, c_: f'Sqrt(({e}-{c_})^2)'; ca, sa = math.cos(math.radians(15)), math.sin(math.radians(15)); yy, zz = f'({ca}*y-{sa}*z)', f'({sa}*y+{ca}*z)'      # the rib nearest to the top, where the tilting works most: fine along its welds to tube and disc; only this one is read
        for i, (x0, x1, z0, z1) in enumerate(((mb, D1+80, TI, TO+130), (D0-130, D1, TI, 2650))): g.add('MathEval', 20+i); g.setString(20+i, 'F', f'{size*ROOT}+0.5*({ps(ab("x", (x0+x1)/2), (x1-x0)/2)}+{ps(ab(yy, 0), 60)}+{ps(ab(zz, (z0+z1)/2), (z1-z0)/2)})'); L_.append(20+i)
        if rib in ('turned', 'back'): g.add('MathEval', 30); g.setString(30, 'F', f'{size*.4}+0.5*Sqrt((x-{mb})^2+{yy}^2+({zz}-{re_})^2)'); L_.append(30)
        [(g.add('MathEval', 10+i), g.setString(10+i, 'F', f'{size*.4}+0.5*Sqrt((Sqrt(y*y+z*z)-{TO+.3*RJ})^2+(x-{x_})^2)'), L_.append(10+i)) for i, x_ in enumerate((D1+.3*RJ, D0-.3*RJ)) if RJ]; g.add('Min', 3); g.setNumbers(3, 'FieldsList', L_)
    g.setAsBackgroundMesh(3 if R else 1)
    for k, v in {'Mesh.MeshSizeExtendFromBoundary': 0, 'Mesh.MeshSizeFromPoints': 0, 'Mesh.MeshSizeFromCurvature': 0, 'Mesh.SecondOrderLinear': 1, 'Mesh.Algorithm3D': 10, 'Mesh.Optimize': 1}.items(): o(k, v)
    gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2); n_, P, _ = gmsh.model.mesh.getNodes(); P = P.reshape(-1, 3)/1e3; new = np.zeros(int(n_.max())+1, int); new[n_] = np.arange(len(n_)); et, _, en = gmsh.model.mesh.getElements(3); T = new[en[list(et).index(11)].reshape(-1, 10)][:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]; st, _, sn = gmsh.model.mesh.getElements(2); S = new[sn[list(st).index(9)].reshape(-1, 6)]; gmsh.finalize()
    u = np.unique(T); k = np.full(len(P), -1); k[u] = np.arange(len(u)); P, T, S = P[u], k[T], k[S]; tet10.sound(P, T); print(len(P), 'nodes', round(time.time()-t), 's', flush=True)
    if rib: q = P[T[:, :4]]; vm_ = np.abs(np.einsum('ij,ij->i', np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]), q[:, 3]-q[:, 0])).sum()/6; print(f'mesh {vm_:.4f} m3 of {VOL:.4f}', flush=True); assert abs(vm_/VOL-1) < .01
    C, n = F.faces(P, S); rc = np.hypot(C[:, 1], C[:, 2]); rim = (rc > RO/1e3-.02) & (np.abs(n[:, 0]) < .3); Q = S[rim]; a = np.linalg.norm(np.cross(P[Q[:, 1]]-P[Q[:, 0]], P[Q[:, 2]]-P[Q[:, 0]]), axis=1)/2; A, I = a.sum(), (a*C[rim, 2]**2).sum(); sx = (a*C[rim, 0]).sum()/A
    # half of 1 MN down and half of 1 MN m of tilting on this half; the sideways force acts at s = sx, its lever to there is put into the moment
    L = [F.press(P, S, rim, lambda x: np.tile([0, 0, -.5e6/A], (len(x), 1))), F.press(P, S, rim, lambda x: np.c_[-.5e6*x[:, 2]/I, 0*x[:, 1], 0*x[:, 2]])]; print('loads N', [l.sum(0).round().tolist() for l in L], 'tilt N m', [round(float((P[:, 2]*l[:, 0]-(P[:, 0]-sx)*l[:, 2]).sum())) for l in L], flush=True)
    r = np.hypot(P[:, 1], P[:, 2]); side = 3*np.nonzero(np.abs(P[:, 1]) < 1e-6)[0]+1; back = np.abs(P[:, 0]-E1/1e3) < 1e-5; act = (m.A0+m.A1)/2e3; pull = GRAD*.003*1.35; W = MASS*9.81*1.35; pin = (m.B0+m.B1)/2e3
    out = dict(size=size, thicker_behind=more, corner_radius=R, disc_radius=RJ, tube_mm=TO-TI, foot_mm=E1-E0, nodes=len(P), pull_MN=round(pull/1e6, 2)); c = P[T[:, :4]].mean(1); vol = np.abs(np.einsum('ij,ij->i', np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]), P[T[:, 3]]-P[T[:, 0]]))/6; h = np.hypot(c[:, 1], c[:, 2])
    comb = lambda fs: (sum(f for f, _ in fs)/1e6, sum(f*(sx-x) for f, x in fs)/1e6)                       # MN, MN m at the middle of the disc; a force ahead of it tilts the disc like the weight does
    big = comb([(W*math.hypot(1, ACC/9.81/1.35), CG), (pull, act), (PIN, pin)]); acc = comb([(MASS*.1, CG)]); ecc = comb([(GRAD*1e-4, act)]); foot = big[1]+big[0]*(E1/1e3-sx); print('greatest load: %.2f MN, %.2f MN m at the disc, %.2f MN m at the seat' % (*big, foot), flush=True); out.update(greatest_MN=round(big[0], 2), greatest_MNm_at_seat=round(foot, 2))
    for nm, hold in (('whole seat', back & (r < 1.651)), ('round the bolts', back & (r > 1.53) & (r < 1.622))):
        U, G = tet10.solve(P, T, (None, np.unique(np.concatenate([(3*np.nonzero(hold)[0][:, None]+np.arange(3)).ravel(), side]))), L, 210e9, .3, THREADS); G = np.asarray(G).astype(float); e = out[nm] = {}
        # stress across the weld at the worst place round the ring, 0.4 and 1.0 plate thicknesses away from it, drawn out to the weld: on the front of the foot inside the tube, and on the tube inside and outside
        def hot(sig):
            if R:
                q = np.abs(np.hypot(P[:, 0]-(E0-R)/1e3, r-(TI-R)/1e3)-R/1e3) < 5e-4; q &= (P[:, 0] > (E0-R)/1e3-1e-6) & (r > (TI-R)/1e3-1e-6); g = sig[q]; pr = np.abs(np.linalg.eigvalsh(np.array([[g[:, 0], g[:, 3], g[:, 5]], [g[:, 3], g[:, 1], g[:, 4]], [g[:, 5], g[:, 4], g[:, 2]]]).transpose(2, 0, 1))).max(1); b = np.abs(P[:, 0]-WELD/1e3) < size*.4e-3
                def toe(face, d1, d2):                     # the weld between the tube and the stator disc, stress drawn out to it: along the tube behind the disc, and on the rear face of the disc beside the tube
                    v = []
                    for d in (d1, d2):
                        if face == 'tube': v.append(max(np.abs(sig[(np.abs(P[:, 0]-(D1/1e3+d)) < size*.15e-3) & (np.abs(r-w/1e3) < 2e-4)][:, 0]).max() for w in (TI, TO)))
                        else: q_ = (np.abs(r-(TO/1e3+d)) < size*.15e-3) & (np.abs(P[:, 0]-D1/1e3) < 1e-5); w = P[q_]/r[q_][:, None]; g_ = sig[q_]; v.append(np.abs(g_[:, 1]*w[:, 1]**2+g_[:, 2]*w[:, 2]**2+2*g_[:, 4]*w[:, 1]*w[:, 2]).max())
                    return round(float(1.67*v[0]-.67*v[1])/1e6, 2)
                pr_ = lambda g_: np.abs(np.linalg.eigvalsh(np.array([[g_[:, 0], g_[:, 3], g_[:, 5]], [g_[:, 3], g_[:, 1], g_[:, 4]], [g_[:, 5], g_[:, 4], g_[:, 2]]]).transpose(2, 0, 1))).max(1)
                seen = []
                def ribs(where):                          # welds of the ribs, 30 thick: greatest principal stress on the skin of the plate beside the weld, 0.4 and 1.0 thicknesses away, drawn out to it; the worst rib and the worst place along it, out to r 2600
                    v = []; b_ = size*.15e-3; xe = (D0-max(RJ, 15)-15)/1e3      # the last centimetres before the disc, where rib, tube and disc meet, are left out: there the sum has a sharp point
                    for d in ((.026, .065) if where == 'tube' else (.012, .030)):
                        top = 0.
                        for k_ in (0,):
                            a_ = math.radians(15+30*k_); y_, z_ = P[:, 1]*math.cos(a_)-P[:, 2]*math.sin(a_), P[:, 1]*math.sin(a_)+P[:, 2]*math.cos(a_); on = np.abs(np.abs(y_)-.015) < 1e-4
                            if where == 'tube': q_ = (np.abs(r-TO/1e3) < 2e-4) & (np.abs(np.abs(y_)-.015-d) < b_) & (z_ > 0) & (P[:, 0] < xe)
                            elif where == 'rib at tube': q_ = on & (np.abs(z_-TO/1e3-d) < b_) & (P[:, 0] < xe)
                            else: q_ = on & (np.abs(D0/1e3-P[:, 0]-d) < b_) & (z_ > (TO+max(RJ, 15)+15)/1e3) & (z_ < 2.6)
                            g_ = pr_(sig[q_]) if q_.any() else np.zeros(1); top = max(top, float(g_.max())); seen.append((where, d, int(q_.sum()), P[q_][int(g_.argmax())].round(3).tolist() if q_.any() else None, round(top/1e6, 1)))
                        v.append(top)
                    return round((1.67*v[0]-.67*v[1])/1e6 if v[0] > v[1] else v[0]/1e6, 2)
                if RJ:
                    far = np.min([np.abs(P[:, 1]*math.cos(math.radians(15+30*k_))-P[:, 2]*math.sin(math.radians(15+30*k_))) for k_ in range(6)], 0) > .06      # clear of the ribs, which have a line of their own
                    cor = lambda xc, sg: (np.abs(np.hypot(P[:, 0]-xc/1e3, r-(TO+RJ)/1e3)-RJ/1e3) < 5e-4) & ((P[:, 0]-xc/1e3)*sg > -1e-6) & (r < (TO+RJ)/1e3+1e-6) & far
                    rad_ = lambda q_: (lambda w, g_: float(np.abs(g_[:, 1]*w[:, 1]**2+g_[:, 2]*w[:, 2]**2+2*g_[:, 4]*w[:, 1]*w[:, 2]).max())/1e6)(P[q_]/r[q_][:, None], sig[q_])
                    more_ = {'corner behind the disc, plain steel': round(float(np.quantile(pr_(sig[cor(D1+RJ, -1)]), .999))/1e6, 2), 'corner before the disc, plain steel': round(float(np.quantile(pr_(sig[cor(D0-RJ, 1)]), .999))/1e6, 2), 'weld in the stator disc': round(max(rad_((np.abs(r-WD/1e3) < size*.4e-3) & (np.abs(P[:, 0]-x_/1e3) < 1e-5) & far) for x_ in (D0, D1)), 2), 'front weld in the tube': round(float(max(np.abs(sig[(np.abs(P[:, 0]-WT/1e3) < size*.4e-3) & (np.abs(r-v/1e3) < 2e-4)][:, 0]).max() for v in (TI, TO)))/1e6, 2)}
                else: more_ = {'tube at the stator disc': toe('tube', .026, .065), 'stator disc at the tube': toe('disc', .032, .08)}
                q_ = {'tube at a rib': ribs('tube'), 'rib at the tube': ribs('rib at tube'), 'rib at the stator disc': ribs('disc')}; print('ribs, nodes read and worst place', seen, flush=True)
                if rib:                  # the free front edge of the tube, both skins and the end face, beside the rib nearest the top and up to halfway to the next
                    a_ = math.radians(15); y_, z_ = np.abs(P[:, 1]*math.cos(a_)-P[:, 2]*math.sin(a_)), P[:, 1]*math.sin(a_)+P[:, 2]*math.cos(a_); ed = (P[:, 0] < mb/1e3+.03) & (r < TO/1e3+3e-4) & (r > TI/1e3-3e-4) & (y_ > dict(turned=.057, back=0.).get(rib, .041)) & (y_ < .5) & (z_ > 0); ed &= (np.abs(r-TO/1e3) < 3e-4) | (np.abs(r-TI/1e3) < 3e-4) | (P[:, 0] < mb/1e3+1e-5); g_ = pr_(sig[ed]); print('front edge of the tube', int(ed.sum()), 'nodes, highest at', P[ed][int(g_.argmax())].round(3).tolist(), flush=True); q_['front edge of the tube, plain steel'] = round(float(np.quantile(g_, .999))/1e6, 2)
                if rib in ('turned', 'back'):      # end of the flange on the front edge of the rib, stress drawn out to it from 12 and 30 mm below
                    a_ = math.radians(15); y_, z_ = np.abs(P[:, 1]*math.cos(a_)-P[:, 2]*math.sin(a_)), P[:, 1]*math.sin(a_)+P[:, 2]*math.cos(a_); u_ = np.array([BACK, -240.] if rib == 'back' else [0., -1.]); u_ /= np.hypot(*u_); dx, dz = P[:, 0]-mb/1e3, z_-re_/1e3; al = dx*u_[0]+dz*u_[1]; of = np.abs(dx*u_[1]-dz*u_[0]); v = []
                    for d in (.012, .030): qf = (of < 3e-4) & (y_ < .0151) & (np.abs(al-d) < size*.15e-3); v.append(float(pr_(sig[qf]).max()) if qf.any() else float('nan'))
                    q_['end of the flange on the rib'] = round((1.67*v[0]-.67*v[1] if v[0] > v[1] else v[0])/1e6, 2); print('end of the flange, drawn out from', [round(x/1e6, 1) for x in v], flush=True)
                if rib in ('turned', 'back'):      # rib nearest the top: the radii as plain steel, front edge included, and the weld out in the rib, across the whole thickness
                    a_ = math.radians(15); y_, z_ = np.abs(P[:, 1]*math.cos(a_)-P[:, 2]*math.sin(a_)), P[:, 1]*math.sin(a_)+P[:, 2]*math.cos(a_); zc_ = math.sqrt((TO+RIBR)**2-(15+RIBR)**2); xe = (D0-max(RJ, 15)-15)/1e3
                    y_ = np.where(P[:, 0] < x_n/1e3, np.hypot(y_, P[:, 0]-x_n/1e3), y_); rt = (np.abs(np.hypot(y_-(15+RIBR)/1e3, z_-zc_/1e3)-RIBR/1e3) < 5e-4) & (z_ < zc_/1e3+1e-6) & (y_ < (15+RIBR)/1e3+1e-6) & (P[:, 0] < xe); wd = (np.abs(z_-(TO+60)/1e3) < size*.25e-3) & (y_ < .0151) & (P[:, 0] < xe) & (P[:, 0] > mb/1e3-1e-5); g_ = pr_(sig[rt]); w_ = pr_(sig[wd]); i_ = int(g_.argmax()); j_ = int(w_.argmax())
                    q_ = {k_: v_ for k_, v_ in q_.items() if k_ == 'rib at the stator disc' or k_[:5] == 'front' or k_[:3] == 'end'}; q_.update({'root of a rib, plain steel': round(float(np.quantile(g_, .999))/1e6, 2), 'weld in the rib above its root': round(float(w_.max())/1e6, 2)}); print('root of the rib', int(rt.sum()), 'nodes, highest at', P[rt][i_].round(3).tolist(), 'weld', int(wd.sum()), P[wd][j_].round(3).tolist(), flush=True)
                return {**more_, **q_, 'corner, plain steel': round(float(np.quantile(pr, .999))/1e6, 2), 'weld in the tube': round(float(max(np.abs(sig[b & (np.abs(r-v/1e3) < 2e-4)][:, 0]).max() for v in (TI, TO)))/1e6, 2), 'nodes there': [int(q.sum()), int(b.sum())]}
            o_ = {}
            for nm_, th in (('foot', (E1-E0+more)/1e3), ('tube inside', (TO-TI)/1e3), ('tube outside', (TO-TI)/1e3)):
                v = []
                for d in (.4*th, th):
                    if nm_ == 'foot': q = (np.abs(r-(TI/1e3-d)) < size*.35e-3) & (np.abs(P[:, 0]-E0/1e3) < 1e-5); w = P[q]/r[q][:, None]; g = sig[q]; v.append(np.abs(g[:, 1]*w[:, 1]**2+g[:, 2]*w[:, 2]**2+2*g[:, 4]*w[:, 1]*w[:, 2]).max())
                    else: q = (np.abs(P[:, 0]-(E0/1e3-d)) < size*.35e-3) & (np.abs(r-(TI if nm_[5] == 'i' else TO)/1e3) < 2e-4); v.append(np.abs(sig[q][:, 0]).max())
                o_[nm_] = round(float(1.67*v[0]-.67*v[1])/1e6, 2)
            return o_
        s_ = big[0]*G[0]+big[1]*G[1]; ta = SHORT/(2*math.pi*np.maximum(r, 1.5)**2*np.where(P[:, 0] > E0/1e3-1e-6, (E1-E0)/1e3, (TO-TI)/1e3))*(r < (TO+21)/1e3); ve = np.median(np.sqrt(F.vm(s_)**2+3*ta**2)[T]/1e6, axis=1)
        for z, j, lim in (('foot', c[:, 0] > E0/1e3, 325/1.1), ('tube and disc to r 2600', (c[:, 0] <= E0/1e3) & (h < 2.6), 325/1.1), ('loaded edge, r 2600 to 3000', (c[:, 0] <= E0/1e3) & (h >= 2.6), 325/1.1)):
            w, V = ve[j], vol[j]; i = np.argsort(-w); cv = np.cumsum(V[i])*1e6; e[z] = dict(allowed=round(lim), highest=round(float(w[i[0]])), at=c[j][i[0]].round(3).tolist(), **{f'cm3_{q}': round(float(w[i][np.searchsorted(cv, q)])) for q in (10, 50, 200, 1000)}, over_cm3=round(float(V[w > lim].sum()*1e6))); print(nm, z, e[z], flush=True)
        e['weld_greatest'], e['weld_per_0.1_m_s2'], e['weld_per_0.1_mm'] = hot(s_), hot(acc[0]*G[0]+acc[1]*G[1]), hot(ecc[0]*G[0]+ecc[1]*G[1])
        rm = np.abs(r-RO/1e3) < 1e-4; d = big[0]*U[0]+big[1]*U[1]; z = P[rm, 2]; e['tilt_mrad'] = round(float((d[rm, 0]*z).sum()/(z*z).sum()*1e3), 4); e['down_mm'] = round(float(d[rm, 2].mean()*1e3), 3); e['weight_alone_at_coils_mm'] = round(float(abs((lambda q: q[rm, 2].mean()*1e3+(q[rm, 0]*z).sum()/(z*z).sum()*(sx-act)*1e3)(MASS*9.81/1e6*U[0]+MASS*9.81*(sx-CG)/1e6*U[1]))), 3); e['gives'] = dict(zip(('mm_per_MN', 'mrad_per_MN', 'mm_per_MNm', 'mrad_per_MNm'), [round(float((L[i_]*np.asarray(U[j_]).reshape(-1, 3)).sum())/.5e6*1e3, 5) for j_ in (0, 1) for i_ in (0, 1)]))      # movement of the loaded edge at s = sx where the load acts, from the work of the load, so no count of nodes in it: down in mm and tilt in mrad for 1 MN down and for 1 MN m on the whole machine
        print(nm, 'gives, at s %.3f' % sx, e['gives'], flush=True); print(nm, {k_: v for k_, v in e.items() if k_[:4] in ('weld', 'tilt')}, flush=True)
    f = H.with_name('foot_forged.json' if R else 'foot_hold.json'); d = json.loads(f.read_text()) if f.exists() else {}; d[f'{size:.0f}'+(f', {more:.0f} thicker' if more else '')+(f', forged, radius {R:.0f}' if R else '')+(f', with the disc joint, radius {RJ:.0f}' if RJ else '')+(f', tube {TO-TI:.0f}, foot {E1-E0:.0f}' if tube or front else '')+(f', ribs {rib}' if rib else '')+(f', root {ROOT:g}' if ROOT != .4 else '')] = out; f.write_text(json.dumps(d, indent=1)+'\n'); print(round(time.time()-t), 's')
if __name__ == '__main__': [main(q) for q in (0., 40., 60.)]
