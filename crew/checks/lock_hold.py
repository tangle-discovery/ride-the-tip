"""The rotor lock housing with its two side plates carried through the stator disc, as one solid body (all welds taken as full), under the push of one lock pin.
crew/checks/lock_hold.sh     on the farm, never here: python crew/checks/lock_hold.py [size=30] [far=120] [through=0]     far: size of the elements away from the lock, 4 times size if not given; through=0: the same housing without the ribs, to see what they do
A quarter of the stator disc with drum, inner tube and four ribs, held at both cuts and at the front of the inner tube. Solved for 3.76 MN round the shaft at r 5044 in the plane of the brake disc (the push of one of two pins, before there were four) and scaled, for the sum is elastic, to the pushes of shares():
one blade level, two missing, weight x 1.35, wind of 12 m/s with gusts a fifth higher x 1.5, on four pins, and on three when one has not gone in; in both one hole stands 0.5 mm nearer than the others. The other housings stand 90 degrees away, beyond the cuts.
Steel by yield, material factor 1.1: housing and ribs S690 (690 N/mm2 up to 50 mm, 650 above), disc S355 (325 at 80 mm). Peaks in sharp corners grow with every finer mesh and say nothing by themselves; what counts is the stress a plate thickness away and along whole sections. Nothing here has been built."""
import sys, math, time, json, pathlib; H = pathlib.Path(__file__).resolve(); sys.path[:0] = [str(H.parents[2]/p) for p in ('analysis/strength', 'crew', 'cad', 'renders', '.')]
import numpy as np
O = {k: float(v) for k, v in (a.split('=') for a in sys.argv[1:] if '=' in a)}; size = O.get('size', 30.); far = O.get('far', 0.); thr = O.get('through', 1.)
def body():
    import build as B; m = B.load('stator'); from build123d import Solid, Plane; at, cube, sr, one = m.at, m.cube, m.sr, m._one
    D0, D1, YI, mb, B1, RL = m.D0, m.D1, m.YI, m.S['mb2'], m.B1, m.RLK; fr = YI-45; HF = 190.; q, e = B1+20, B1+238; X = lambda r, x0, x1: Solid.make_cylinder(r, x1-x0, Plane(origin=(x0, 0, 0), z_dir=(1, 0, 0)))
    s = (X(YI+20, D0, D1)-X(1650, D0-1, D1+1))+(X(1690, mb, D0+5)-X(1650, mb-1, D0+6))+(X(YI-2, 5400, D0+5)-X(fr, 5399, D0+6))
    for k in range(-2, 2): s = s+sr([(mb, 1685), (D0+5, 1685), (D0+5, fr+5), (5400, fr+5), (5400, fr-90), (mb-260, fr-520), (mb, fr-900)], 30).moved(at(15+30*k))
    for k in range(-2, 3): s = s-Solid.make_cylinder(520, 300, Plane(origin=(D0-100, 0, 2900), z_dir=(1, 0, 0))).moved(at(30*k))
    h0, h1 = m.LW[0][0], m.LW[1][1]; rod = m.kit.rod; bore = rod((B1, 0, RL), (B1+300, 0, RL), 96.2)
    f = cube(D1-.4, D1+60, -510, 250, 4405, 4528)+cube(D1+50, D1+HF, h0, 250, 4405, 4528)
    for a in (.75, 2.25, -.75, -2.25, -3.75, -5.25): f = f-cube(6780.5, 6803.5, -22, 22, 4395, 4560).moved(at(a))
    f = f-cube(D1-1, 6787, -9.6, 9.6, 4390, 4545).moved(at(-6))
    for y0, y1 in m.LW:
        f = f+sr([(D1-.4, 4385), (D1-.4, 4520), (6806, 4528), (6812, 4620), (6840, 4620), (q, 4680), (q, 5126), (e, 5126), (e, 4527), (6950, 4520), (6950, 4385)], y1-y0, (y0+y1)/2)+sr([(m.LX, 4387), (m.LX, 4528), (6812, 4528), (6812, 4618), (6840, 4618), (q+1, 4680), (q+1, 5124), (e-1, 5124), (e-1, 4527), (6948, 4520), (6948, 4387)], m.LD+5, (y1+m.LD-(m.LD+5)/2) if y0 < 0 else (y0-m.LD+(m.LD+5)/2))
        if thr: f = f+sr([(6400, fr+4), (6400, 4300), (6560, 3800), (D0+10, 3800), (D0+10, m.LS[0]), (D1+15, m.LS[0]), (D1+15, 4395), (D1+15, 4505), (D0-10, m.LS[1]), (D0-10, fr+4)], y1-y0-4, (y0+y1)/2)
    i0, i1 = m.LW[0][1]+m.LD-2, m.LW[1][0]-m.LD+2; f = f+cube(q+.5, q+70, i0, i1, 4526, 4910)+cube(6925, 6946, i0, i1, 4526, 4910)+cube(e-40, e-.5, i0, i1, 4526, 4910)+cube(q, e, i0, 240, 4900, 5126)+cube(q, e, 140, 240, 4700, 4910)+(rod((q, 0, RL), (e, 0, RL), 108)-cube(6700, 7300, -200, 200, 5139.5, 5300))-bore
    s = s+f; s = s & cube(4000, 8000, -9000, 9000, 0, 9000); s = s-cube(4000, 8000, 0, 9000, 0, 9000).moved(at(45))-cube(4000, 8000, -9000, 0, 0, 9000).moved(at(-45)); L = s.solids(); print('bodies', [round(v.volume/1e9*7850) for v in L], flush=True); return max(L, key=lambda v: v.volume), m
def mesh(s, d1):
    import gmsh, os; from build123d import export_brep; f = pathlib.Path(os.environ.get('TMPDIR', '/tmp'))/f'lock_{os.getpid()}.brep'; export_brep(s, str(f)); gmsh.initialize(); o = gmsh.option.setNumber; o('General.Terminal', 0); o('General.NumThreads', 2); gmsh.model.occ.importShapes(str(f)); gmsh.model.occ.synchronize(); f.unlink(); g = gmsh.model.mesh.field; g.add('Box', 1)
    for k, v in dict(VIn=size, VOut=far or size*4, XMin=d1-370, XMax=d1+350, YMin=-560, YMax=300, ZMin=3780, ZMax=5200, Thickness=500).items(): g.setNumber(1, k, v)
    g.setAsBackgroundMesh(1)
    for k, v in {'Mesh.MeshSizeExtendFromBoundary': 0, 'Mesh.MeshSizeFromPoints': 0, 'Mesh.MeshSizeFromCurvature': 30, 'Mesh.SecondOrderLinear': 1, 'Mesh.MeshSizeMin': size*.3, 'Mesh.Algorithm3D': 10, 'Mesh.Optimize': 1}.items(): o(k, v)
    gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2); t, X, _ = gmsh.model.mesh.getNodes(); X = X.reshape(-1, 3)/1e3; new = np.zeros(int(t.max())+1, int); new[t] = np.arange(len(t)); et, _, en = gmsh.model.mesh.getElements(3); T = new[en[list(et).index(11)].reshape(-1, 10)][:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]; st, _, sn = gmsh.model.mesh.getElements(2); S = new[sn[list(st).index(9)].reshape(-1, 6)]; gmsh.finalize(); u = np.unique(T); k = np.full(len(X), -1); k[u] = np.arange(len(u)); return X[u], k[T], k[S]
def shares(give, e=.5e-3):
    """push [MN] on the hardest pressed pin. give: how far housing and disc behind one pin yield, m per N. Pins and housings are springs side by side between a stiff rotor and a stiff stator; the play of the main bearing is not in it"""
    s = (H.parents[2]/'analysis/strength/turning_line.py').read_text(); ns = {'np': np}; exec(s[s.index('def lock_pin'):s.index("@kind('rotor_lock'")], ns); soft = ns['lock_pin'](1e6, .160, gap=.020, L=.218)[0]/1e6
    S = (21.55*1.35+3.2*1.5)*1e6/5.044; o = {}
    for n in (4, 3, 2):
        for nm, g in (('', give), (', housing taken as rigid', 0.)): o[f'{n} pins{nm}'] = (S/n+e/(soft+g)*(n-1)/n)/1e6
    return o
def three(give, one_out=0, G=3.0e-3, e=.5e-3):
    """three pins, one of four not in: the pushes no longer cancel, the rest goes sideways into the main bearings, and the rotor gives way to it by their play. By hand, with springs; hanging down by the play is taken out when the sleeves are set, with the rotor hanging.
    G: play across the rear bearing in m, assumed 3 mm, no maker's figure (about twice what is usual for a bearing of 1 m bore, from memory); the rotor is held in it only by the weight on the bearing: a push H moves it by H/W*G/2."""
    ns = {'np': np}; s = (H.parents[2]/'analysis/strength/turning_line.py').read_text(); exec(s[s.index('def lock_pin'):s.index("@kind('rotor_lock'")], ns); k = 1/(ns['lock_pin'](1e6, .160, gap=.020, L=.218)[0]/1e6+give); S = (21.55*1.35+3.2*1.5)*1e6/5.044
    a1, a2, ap = 4.350, 6.220, 6.780; W = {'hub casting': (227.4, -.006), 'rest of the hub': (117., 0.), 'one blade': (72.8, -2.78), 'shaft and rings': (130., 5.2), 'rotor of the generator': (250., 5.3)}      # t, m behind the hub centre; the last two estimated
    g9 = 9.81e3; R2 = sum(m*g9*(x-a1) for m, x in W.values())/(a2-a1); R1 = sum(m*g9 for m, _ in W.values())-R2; o = dict(front_weight_MN=round(R1/1e6, 1), rear_weight_MN=round(R2/1e6, 1), rear_push_per_MN=round((ap-a1)/(a2-a1), 2)); lever = (ap-a1)/(a2-a1); kb = abs(R2)/(G/2)/lever**2      # stiffness at the pins: push x lever at the bearing, its shift x lever back at the pins
    worst = 0
    for hard in (90, 180, 270):                                # the pin at 0 is out; one of the others stands e nearer than the rest. Unknowns: turning t, shift y (sideways), z (up)
        P = [(np.cos(np.radians(a)), -np.sin(np.radians(a)), e if a == hard else 0.) for a in (90, 180, 270)]; A = np.zeros((3, 3)); b = np.array([S, 0, 0])
        for ty, tz, g in P: v = np.array([1, ty, tz]); A += k*np.outer(v, v); b -= k*g*v
        A[1, 1] += kb; A[2, 2] += kb; q = np.linalg.solve(A, b); F = [k*(np.array([1, ty, tz])@q+g) for ty, tz, g in P]; side = kb*np.hypot(q[1], q[2]); worst = max(worst, max(F)); o[f'nearest at {hard}'] = dict(pins_MN=[round(f/1e6, 2) for f in F], sideways_MN=round(side/1e6, 2), at_rear_bearing_MN=round(side*lever/1e6, 2), shift_mm=round(float(np.hypot(q[1], q[2]))*1e3, 2))
    o['worst_pin_MN'] = round(worst/1e6, 2); return o
def main():          # sleeve and bushing in the bore are not counted, which is on the safe side
    import fe_castings as F, tet10; t = time.time(); s, m = body(); X, T, S = mesh(s, m.D1); tet10.sound(X, T); C, n = F.faces(X, S); print(len(X), 'nodes', round(time.time()-t), 's', flush=True); P = 3.76e6
    r = np.hypot(C[:, 1], C[:, 2]-m.RLK/1e3); L = []
    for w in (1, -1):                                             # the pin bears on a third of the bore, 60 degrees to both sides; it may push either way
        pick = (np.abs(r-.0962) < .0015) & (n[:, 1]*w < -.5) & (np.abs(n[:, 0]) < .3) & (C[:, 0] > m.B1/1e3); Q = S[pick]; a = np.linalg.norm(np.cross(X[Q[:, 1]]-X[Q[:, 0]], X[Q[:, 2]]-X[Q[:, 0]]), axis=1)/2; xs = C[pick, 0]; x0 = (a*xs).sum()/a.sum(); I = (a*(xs-x0)**2).sum(); e = (m.B0+m.B1)/2e3-x0
        l = F.press(X, S, pick, lambda x: np.outer(1/a.sum()+(x[:, 0]-x0)*e/I, [0, w*P, 0])); L.append(l); print('load N', l.sum(0).round(-2).tolist(), 'on', int(pick.sum()), 'faces; moment left over N m', round(float((l[:, 1]*(X[:, 0]-(m.B0+m.B1)/2e3)).sum())))
    an = np.degrees(np.arctan2(X[:, 1], X[:, 2])); fix = np.nonzero((np.abs(np.abs(an)-45) < .02) | ((X[:, 0] < m.S['mb2']/1e3+.001) & (np.hypot(X[:, 1], X[:, 2]) < 1.692)))[0]; U, Q = tet10.solve(X, T, fix, L, 210e9, .3, 2); v = np.maximum(*[F.vm(q.astype(float))/1e6 for q in np.asarray(Q)]); u = np.maximum(*[np.linalg.norm(q, axis=1) for q in U]); D0, D1 = m.D0/1e3, m.D1/1e3; Y, Z, x = X[:, 1], X[:, 2], X[:, 0]
    # volume of steel that sees more than a stress: a peak in one corner is a drop, a section that yields is not
    vol = np.abs(np.einsum('ij,ij->i', np.cross(X[T[:, 1]]-X[T[:, 0]], X[T[:, 2]]-X[T[:, 0]]), X[T[:, 3]]-X[T[:, 0]]))/6; ve = np.median(v[T], axis=1); c = X[T[:, :4]].mean(1); hyp = np.hypot(c[:, 1], c[:, 2])
    inplate = np.zeros(len(c), bool)
    for y0, y1 in m.LW: inplate |= (c[:, 1] > y0/1e3-.003) & (c[:, 1] < y1/1e3+.003)
    zones = {'housing behind the disc, S690': (c[:, 0] > D1+.001, 690/1.1), 'ribs and tongues, S690 above 50 mm': (inplate & (((c[:, 0] < D0) & (hyp > 3.79) & (hyp < 4.474)) | ((c[:, 0] >= D0) & (c[:, 0] <= D1) & (c[:, 2] > 3.965) & (c[:, 2] < 4.512))), 650/1.1)}
    dz = (c[:, 0] >= D0) & (c[:, 0] <= D1); zones['stator disc, S355'] = (dz & ~(inplate & (c[:, 2] > 3.965) & (c[:, 2] < 4.512)), 325/1.1); out = dict(size=size, through=bool(thr), nodes=len(X), move=round(float(u.max())*1e3, 2))
    print(f'moves by {u.max()*1e3:.2f} mm'); give = max(float((l*q).sum())/P**2 for l, q in zip(L, U)); sh = shares(give); out['give_mm_per_MN'] = round(give*1e9, 3); out['push_MN'] = {k: round(z, 2) for k, z in sh.items()}; print('housing gives', out['give_mm_per_MN'], 'mm per MN; push on the hardest pressed pin, MN:', out['push_MN'])
    for nm, (k, lim) in zones.items():
        if not k.any(): continue
        w, V, g = ve[k], vol[k], c[k]; o = np.argsort(-w); cv = np.cumsum(V[o])*1e6; i = o[0]; lev = {q: float(w[o][np.searchsorted(cv, q)]) for q in (10, 50, 200, 1000)}; over = V[w > lim].sum()*1e6
        print(f'{nm:38s} allowed {lim:4.0f}; highest element {w[i]:5.0f} at {g[i].round(3).tolist()}; stress passed by 10, 50, 200, 1000 cm3: '+', '.join(f'{q:.0f}' for q in lev.values())+f'; above the allowed: {over:.0f} cm3'); out[nm] = dict(allowed=round(lim), highest=round(float(w[i])), at=g[i].round(3).tolist(), **{f'cm3_{q}': round(z) for q, z in lev.items()}, over_cm3=round(float(over)))
        for q, f_ in sh.items():
            if q[0] != '2': a = f_*1e6/P; b = {f'cm3_{z}': round(lev[z]*a/lim, 2) for z in lev}; out[nm]['share, '+q] = dict(**b, over_cm3=round(float(V[w*a > lim].sum()*1e6))); print(f'      {q:36s} share of the allowed stress passed by 10, 50, 200, 1000 cm3:', *b.values(), '; above it', out[nm]['share, '+q]['over_cm3'], 'cm3')
    if 'keep' in sys.argv: np.savez_compressed(f'lock_{size:.0f}_{thr:.0f}.npz', X=X.astype(np.float32), T=T.astype(np.int32), v=v.astype(np.float32), U=U[0].astype(np.float32), vol=vol, ve=ve)
    f = H.with_suffix('.json'); d = json.loads(f.read_text()) if f.exists() else {}; d[f'{size:.0f}'+('' if thr else ' without ribs')] = out; f.write_text(json.dumps(d, indent=1)); print(round(time.time()-t), 's')
if __name__ == '__main__':
    if 'three' in sys.argv: [print(f'play {g} mm:', json.dumps(three(2.27e-9, G=g*1e-3))) for g in (0.01, 1.5, 3., 6.)]      # hand sum only, runs anywhere
    else: main()
