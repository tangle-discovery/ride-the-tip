"""The disc of the stator spider under a lock housing and under a mount of the turning tool: solid model of an eighth-and-more of the disc (90 degrees), four ribs, drum and inner tube, with the drawn housing or mount on it, all one body (welds full).
The load is what turner_hold.py gives with the factors for people's work. Held at both cuts and at the front of the inner tube.     python stator_feet.py lock|mount [size]   (farm)      python stator_feet.py read"""
import sys, os, json, math, pathlib, time; sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1])]
import numpy as np; HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; OUT = ROOT / 'analysis' / 'work' / 'fe'
OPT = dict(a.split('=') for a in sys.argv[1:] if '=' in a and not a.startswith('threads'))      # in=4100 plate=100: a housing of our own shape: foot down to that radius, front plate so thick
def body(which):
    """x along the shaft, y round, z out; the foot stands at angle 0"""
    sys.path[:0] = [str(ROOT), str(ROOT / 'crew'), str(ROOT / 'cad')]; import build as B, kit; m = B.load('stator'); from build123d import Solid, Plane, Box, Location; N = B.nodes(B.P); B.all_parts(B.P); ps = m.parts(B.P, N); get = lambda n: (lambda p: p.shape() if callable(p.shape) and not hasattr(p.shape, 'wrapped') else p.shape)(next(p for p in ps if p.name == n))
    D0, D1, YI, mb = m.D0, m.D1, m.YI, m.S['mb2']; A0 = m.A0; fr = YI - 45; X = lambda r, x0, x1: Solid.make_cylinder(r, x1 - x0, Plane(origin=(x0, 0, 0), z_dir=(1, 0, 0))); at = m.at; off = 0. if which == 'mount' else 15.
    s = X(YI + 20, D0, D1) - X(1650, D0 - 1, D1 + 1) + (X(1690, mb, D0 + 5) - X(1650, mb - 1, D0 + 6)) + (X(YI - 2, 5400, D0 + 5) - X(fr, 5399, D0 + 6)); from stator import cube
    for k in range(-2, 2) if off else range(-1, 2): a = off + 30 * k; s = s + m._one(m.sr([(mb, 1685), (D0 + 5, 1685), (D0 + 5, fr + 5), (5400, fr + 5), (5400, fr - 90), (mb - 260, fr - 520), (mb, fr - 900)], 30)).moved(at(a))
    for k in range(-2, 3): a = 30 * k + off - 15; s = s - Solid.make_cylinder(520, 300, Plane(origin=(D0 - 100, 0, 2900), z_dir=(1, 0, 0))).moved(at(a))
    if which == 'mount':
        foot = get('turner_mount'); s = s + foot.moved(Location((-.4, 0, 0)))      # 0.4 mm into the disc, so that the two are one
    else:                                                                # lockbody of crew/stator.py again, its plates 0.2 mm longer: there they stand apart by the gap of a weld
        B1, RL, HF = m.B1, 5044., 190.; q, e = B1 + 34, B1 + 238; rod = kit.rod; bore = rod((B1, 0, RL), (B1 + 300, 0, RL), 96.2); foot = cube(D1 - .4, D1 + 60, -510, 250, 4405, 4528) + cube(D1 + 50, D1 + HF, -250, 250, 4405, 4528)
        for a in (.75, 2.25, -.75, -2.25, -3.75, -5.25): foot = foot - cube(6780.5, 6803.5, -22, 22, 4395, 4560).moved(at(a))
        foot = foot - cube(D1 - 1, 6787, -9.6, 9.6, 4390, 4545).moved(at(-6))
        for y in (-225, 155): foot = foot + m.sr([(6812, 4527), (6812, 4620), (6840, 4620), (q, 4680), (q, 5126), (e, 5126), (e, 4527)], 50, y)
        foot = foot + cube(q, q + 40, -201, 131, 4527, 5126) + cube(6910, D1 + HF, -201, 131, 4527, 4900) + cube(e - 40, e, -201, 131, 4527, 5126) + rod((q, 0, RL), (e, 0, RL), 108) - bore
        if OPT:
            ri, tp = float(OPT.get('in', 4405)), float(OPT.get('plate', 40)); foot = cube(D1 - .4, D1 + 60, -510, 250, ri, 4528) + cube(D1 + 50, q + 20, -350, 250, ri + 40, 4528) + m.sr([(q, ri + 40), (q, 5180), (q + tp, 5180), (q + tp, ri + 40)], 600, -350) + rod((q, 0, RL), (e, 0, RL), 150)
            for y in (-350, -225, 155): foot = foot + m.sr([(q + tp - 1, ri + 40), (q + tp - 1, 5126), (e, 5126), (e, 4900)], 50 if y > -300 else 50, y)
            foot = foot + cube(e - 40, e, -225, 205, 4850, 5126) - bore
        if 'through' in OPT:                                             # two side plates that go through slots of the disc and on in front of it as ribs down to that radius, welded to disc and drum; between them behind the disc a web plate: the twist becomes a pair of forces in the side plates
            rt, tp, ts = float(OPT['through']), float(OPT.get('plate', 80)), float(OPT.get('side', 60)); y0, y1 = -float(OPT.get('left', 350)), float(OPT.get('right', 250)); q = q - float(OPT.get('near', 0)); bore = rod((B1, 0, RL), (B1 + 300, 0, RL), 96.2); foot = cube(D1 - .4, q + 20, y0, y1, 4405, 4517) + m.sr([(q, 4405), (q, 5190), (q + tp, 5190), (q + tp, 4405)], y1 - y0, y0) + rod((q, 0, RL), (e, 0, RL), 150)
            for y in (y0 - 8, y1 - ts + 8): foot = foot + m.sr([(D1 - 8, 4390), (D1 - 8, 4515), (q + 6, 4640), (q + 6, 5200), (e + 5, 5200), (e + 5, 4660), (6995, 4390)], ts, y) + cube(6500, D1 + 12, y + 1, y + ts - 1, rt, 4500)      # nowhere two faces in one plane: the mesher stumbles over them
            foot = foot + cube(e - 40, e, y0, y1, 4850, 5185) - bore
        s = s + foot
    w = cube(4000, 8000, -9000, 9000, 0, 9000); s = s & w; s = s - cube(4000, 8000, 0, 9000, 0, 9000).moved(at(45)) - cube(4000, 8000, -9000, 0, 0, 9000).moved(at(-45)); b = max(s.solids(), key=lambda q: q.volume); print(which, 'bodies', [round(q.volume / 1e9 * 7850) for q in s.solids()], flush=True); return b, m
def main(which, size, threads):
    import fe_castings as F, tet10; t = time.time(); s, m = body(which); B0, B1, D1 = m.B0 / 1e3, m.B1 / 1e3, m.D1 / 1e3; import gmsh
    X, T, S = mesh(s, size, threads, D1 * 1e3); tet10.sound(X, T); C, n = F.faces(X, S); print(which, len(X), 'nodes', round(time.time() - t), 's', flush=True)
    if which == 'lock':                                                  # force of the pin in the bore of the sleeve; its line of action is the middle of the brake disc
        P = 1e6; r = np.hypot(C[:, 1], C[:, 2] - 5.044); pick = (np.abs(r - .0962) < .0012) & (np.abs(n[:, 0]) < .3); xs = C[pick, 0]; Q = S[pick]; a = np.linalg.norm(np.cross(X[Q[:, 1]] - X[Q[:, 0]], X[Q[:, 2]] - X[Q[:, 0]]), axis=1) / 2; x0 = (a * xs).sum() / a.sum(); I = (a * (xs - x0)**2).sum(); e = (B0 + B1) / 2 - x0
        L = F.press(X, S, pick, lambda x: np.outer(1 / a.sum() + (x[:, 0] - x0) * e / I, [0, P, 0])); dirs = [L]
    else:
        dirs = []
        for ang in (15, 24):
            r = np.hypot(C[:, 1], C[:, 2] - 4.78); pick = (np.abs(r - .0555) < .001) & (np.abs(n[:, 0]) < .3); d = np.array([0, 4.8 * math.sin(math.radians(ang)), 4.8 * math.cos(math.radians(ang)) - 4.78]); d /= np.linalg.norm(d); Q = S[pick]; a = np.linalg.norm(np.cross(X[Q[:, 1]] - X[Q[:, 0]], X[Q[:, 2]] - X[Q[:, 0]]), axis=1) / 2; dirs.append(F.press(X, S, pick, lambda x: np.tile(-1e6 * d / a.sum(), (len(x), 1))))
    print('load', [q.sum(0).round(-2).tolist() for q in dirs], 'on', int(pick.sum()), 'faces', flush=True); an = np.degrees(np.arctan2(X[:, 1], X[:, 2])); fix = np.nonzero((np.abs(np.abs(an) - 45) < .02) | ((X[:, 0] < m.S['mb2'] / 1e3 + .001) & (np.hypot(X[:, 1], X[:, 2]) < 1.692)))[0]
    U, Q = tet10.solve(X, T, fix, dirs, 210e9, .3, threads); k = np.unique(S); Q = np.asarray(Q, np.float32)[:, k]; v = max((F.vm(q.astype(float)) for q in Q), key=lambda q: q.max()); o = np.argsort(-v)[:12000]
    np.savez_compressed(OUT / (f'feet_{which}_{size:.0f}' + ''.join(f'_{k}{v}' for k, v in OPT.items()) + '.npz'), X=X[k][o].astype(np.float32), Q=Q[:, o], D1=D1, nodes=len(X), move=[float(np.linalg.norm(u, axis=1).max()) for u in U]); print('done', round(time.time() - t), 's, moves by [mm per MN]', [round(float(np.linalg.norm(u, axis=1).max()) * 1e3, 2) for u in U], flush=True)
def mesh(s, size, threads, d1):
    import gmsh; from build123d import export_brep; OUT.mkdir(parents=True, exist_ok=True); f = OUT / f'tmp_{os.getpid()}.brep'; export_brep(s, str(f)); gmsh.initialize(); o = gmsh.option.setNumber; o('General.Terminal', 0); o('General.NumThreads', threads); gmsh.model.occ.importShapes(str(f)); gmsh.model.occ.synchronize(); f.unlink()
    g = gmsh.model.mesh.field; g.add('Box', 1)
    for k, v in dict(VIn=size, VOut=size * 5, XMin=d1 - 90, XMax=d1 + 350, YMin=-560, YMax=560, ZMin=4330, ZMax=5200, Thickness=500).items(): g.setNumber(1, k, v)
    g.setAsBackgroundMesh(1)
    for k, v in {'Mesh.MeshSizeExtendFromBoundary': 0, 'Mesh.MeshSizeFromPoints': 0, 'Mesh.MeshSizeFromCurvature': 10, 'Mesh.MeshSizeMin': size * .35, 'Mesh.Algorithm3D': 1 if OPT else 10, 'Mesh.Optimize': 1}.items(): o(k, v)
    gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2); t, X, _ = gmsh.model.mesh.getNodes(); X = X.reshape(-1, 3) / 1e3; new = np.zeros(int(t.max()) + 1, int); new[t] = np.arange(len(t)); et, _, en = gmsh.model.mesh.getElements(3); T = new[en[list(et).index(11)].reshape(-1, 10)][:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]; st, _, sn = gmsh.model.mesh.getElements(2); S = new[sn[list(st).index(9)].reshape(-1, 6)]; gmsh.finalize(); u = np.unique(T); m = np.full(len(X), -1); m[u] = np.arange(len(u)); return X[u], m[T], m[S]
def read():
    import fe_castings as F; o = {}
    for p in sorted(OUT.glob('feet_*.npz')):
        d = np.load(p); X, D1 = d['X'], float(d['D1']); w = p.stem.split('_')[1]; P = dict(lock=[3.69], mount=[1.40, 2.19])[w]     # MN with factors, turner_hold.py
        for q, f, nm in zip(d['Q'], P, ('drawn in', 'drawn out') if w == 'mount' else ('both pins',)):
            v = F.vm(q.astype(float)) * f / 1e6; r = np.hypot(X[:, 1], X[:, 2]); z = {'disc, rear face': (X[:, 0] < D1 + .001) & (X[:, 0] > D1 - .003), 'disc, front, ribs': X[:, 0] <= D1 - .003, 'foot and what stands on it': X[:, 0] >= D1 + .001}
            for a, k in z.items():
                if k.any(): s = np.sort(v[k])[::-1]; i = np.nonzero(k)[0][np.argmax(v[k])]; o[f'{p.stem}, {nm}, {a}'] = dict(peak=float(s[0]), twentieth=float(s[min(20, len(s) - 1)]), at=X[i].round(3).tolist()); print(f'{p.stem:16s} {nm:10s} {a:28s} {s[0]:5.0f} MPa, 20th {s[min(20, len(s)-1)]:5.0f}, 100th {s[min(100, len(s)-1)]:5.0f} at', X[i].round(3), 'nodes', int(d['nodes']))
    return o
if __name__ == '__main__':
    if sys.argv[1] == 'read': (HERE / 'results_stator_feet.json').write_text(json.dumps(read(), indent=1))
    else: main(sys.argv[1], float(sys.argv[2]), int(sys.argv[-1].split('=')[-1]) if 'threads' in sys.argv[-1] else 2)
