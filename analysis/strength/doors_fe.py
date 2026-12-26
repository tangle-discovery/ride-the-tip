#!/usr/bin/env python3
"""The entrance door in the tower wall as solids: how much larger is the stress at the weld of the frame than in the plain wall? Half the tube, cut through the middle of the door; the ring flange 2.6 m below the door is held stiff.
   doors_fe.py [size=30] [t=mm] [frame=thickness,inwards,outwards] [noframe=1] [threads=4]     one run -> ../work/fe/door_*.json; all stresses as shares of the bending stress of the plain wall at the door
Check of the model: noframe=1 against a long hole in a plate and its raise by the curve of the wall; with the frame against the 1.8 that a study quoted in the literature calls typical for tower doors."""
import sys, json, time; from pathlib import Path; HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np
OUT = HERE.parent / 'work/fe'
# outer radius of the wall, wall, height and width of the hole in it (= outside of the frame), frame thickness, inwards and outwards of the outer face, flange, far end (from the middle of the door). From crew/tower.py: slot(), door_frame
D0 = dict(r=5000., t=39.4, h=2560., w=1260., f=128., i=130., o=70., near=-2600., far=8000.)
def main():
    q = dict(a.split('=', 1) for a in sys.argv[1:]); d = dict(D0); size = float(q.get('size', 30)); d['t'] = float(q.get('t', d['t'])); bare = 'noframe' in q; th = int(q.get('threads', 4)); t0 = time.time()
    if 'frame' in q: d['f'], d['i'], d['o'] = (float(v) for v in q['frame'].split(','))
    R, t, h, w, lo, hi = d['r'], d['t'], d['h'], d['w'], d['near'], d['far']; import gmsh; gmsh.initialize(); O = gmsh.model.occ; opt = gmsh.option.setNumber; opt('General.Terminal', 0); opt('General.NumThreads', th)
    def slot(H, W, x0, x1): return O.fuse([(3, O.addBox(x0, -W / 2, -(H - W) / 2, x1 - x0, W, H - W))], [(3, O.addCylinder(x0, 0, s * (H - W) / 2, x1 - x0, 0, 0, W / 2)) for s in (1, -1)])[0]
    tube = O.cut([(3, O.addCylinder(0, 0, lo, 0, 0, hi - lo, R))], [(3, O.addCylinder(0, 0, lo, 0, 0, hi - lo, R - t))])[0]
    if bare: body = O.cut(tube, slot(h, w, R - 900, R + 900))[0]
    else: tube = O.cut(tube, slot(h - 2, w - 2, R - 900, R + 900))[0]; body = O.fuse(tube, O.cut(slot(h, w, R - d['i'], R + d['o']), slot(h - 2 * d['f'], w - 2 * d['f'], R - 900, R + 900))[0])[0]
    body = O.intersect(body, [(3, O.addBox(-2 * R, 0, lo - 1, 4 * R, 2 * R, hi - lo + 2))])[0]; O.synchronize(); assert len(gmsh.model.getEntities(3)) == 1, gmsh.model.getEntities(3)
    hx, wx = (h - w) / 2, w / 2
    def want(dim, tag, x, y, z, lc):                                      # element size: small round the outline of the door, growing away from it, 400 mm in the plain tube
        if x < 0: return 400.
        a = abs(np.hypot(y, max(abs(z) - hx, 0)) - wx); return min(400., size + .22 * max(a - 2.5 * t, 0))
    gmsh.model.mesh.setSizeCallback(want)
    for k_, v in {'Mesh.MeshSizeExtendFromBoundary': 0, 'Mesh.MeshSizeFromPoints': 0, 'Mesh.MeshSizeFromCurvature': 0, 'Mesh.Algorithm': 6, 'Mesh.Algorithm3D': 10, 'Mesh.Optimize': 1}.items(): opt(k_, v)
    gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2); tg, X, _ = gmsh.model.mesh.getNodes(); X = X.reshape(-1, 3); new = np.zeros(int(tg.max()) + 1, int); new[tg] = np.arange(len(tg)); et, _, en = gmsh.model.mesh.getElements(3); T = new[en[list(et).index(11)].reshape(-1, 10)][:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]; st, _, sn = gmsh.model.mesh.getElements(2); S = new[sn[list(st).index(9)].reshape(-1, 6)]; gmsh.finalize()
    used = np.unique(T); mp = np.full(len(X), -1); mp[used] = np.arange(len(used)); X, T, S = X[used] / 1e3, mp[T], mp[S]; print(len(X), 'nodes', len(T), 'tets', round(time.time() - t0), 's', flush=True)
    import tet10; from fe_castings import press; near, far, tm, Rm = lo / 1e3, hi / 1e3, t / 1e3, R / 1e3; e = np.abs(X[S][:, :, 2] - far).max(1) < 1e-6
    F = press(X, S, e, lambda p: np.stack([0 * p[:, 0], 0 * p[:, 0], p[:, 0] / (Rm - tm / 2) * 1e6], 1)); fix = np.zeros((len(X), 3), bool); fix[np.abs(X[:, 2] - near) < 1e-6] = True; fix[np.abs(X[:, 1]) < 1e-7, 1] = True
    U, Q = tet10.solve(X, T, ('dof', np.nonzero(fix.ravel())[0]), [F], 210e9, .3, th); s = np.asarray(Q[0], float) / 1e6; print('solved', round(time.time() - t0), 's', flush=True)
    A = np.zeros((len(s), 3, 3))                                            # tet10 gives xx yy zz xy yz zx
    for k, (i, j) in enumerate(((0, 0), (1, 1), (2, 2), (0, 1), (1, 2), (0, 2))): A[:, i, j] = A[:, j, i] = s[:, k]
    p1 = np.linalg.eigvalsh(A)[:, 2]; rad = np.hypot(X[:, 0], X[:, 1]); z = X[:, 2]; hx, wx = hx / 1e3, wx / 1e3; dd = np.hypot(X[:, 1], np.maximum(np.abs(z) - hx, 0)) - wx; plain = (np.abs(z - 5) < .6) & (X[:, 0] > .995 * Rm * .99)
    res = dict(bare=bare, size=size, **{k: d[k] for k in ('r', 't', 'h', 'w', 'f', 'i', 'o')}, nodes=len(X), plain_wall=float(np.median(s[plain, 2] / X[plain, 0] * (Rm - tm / 2))))
    if bare: k = np.nonzero((np.abs(dd) < 2e-3) & (X[:, 0] > 0))[0]; j = k[np.argmax(p1[k])]; res |= dict(edge=float(p1[j]), edge_at=X[j].round(3).tolist())
    else:
        from scipy.interpolate import LinearNDInterpolator
        def at(x): return np.array([(wx + x, v) for v in np.linspace(-hx, hx, 60)] + [((wx + x) * np.cos(g), sg * (hx + (wx + x) * np.sin(g))) for g in np.linspace(0, np.pi / 2 * .97, 60) for sg in (1, -1)])      # along the outline of the frame, x away from it
        res['hot'] = 0.
        for side, r_ in (('outside', Rm), ('inside', Rm - tm)):
            k = np.nonzero((np.abs(rad - r_) < 1e-5) & (X[:, 0] > 0) & (dd > 5e-3) & (dd < 8 * tm))[0]; I = LinearNDInterpolator(np.stack([X[k, 1], z[k]], 1), p1[k]); toe = .010; a, b = I(at(toe + .4 * tm)), I(at(toe + tm)); hs = 1.67 * a - .67 * b; j = int(np.nanargmax(hs)); res[side] = dict(hot_spot=float(hs[j]), at_y_z=at(toe)[j].round(3).tolist(), at_04t=float(a[j]), at_10t=float(b[j])); res['hot'] = max(res['hot'], float(hs[j]))
        c = np.nonzero((np.abs(X[:, 1]) < .06) & (z > 0) & (dd < 1e-3) & (dd > -d['f'] / 1e3 - 1e-3) & (X[:, 0] > 0))[0]; res['crown'] = dict(sideways=[float(s[c, 1].min()), float(s[c, 1].max())], largest_principal=float(np.abs(np.linalg.eigvalsh(A[c])).max()))      # top centre of the frame, where the camera cable may go through
        k = np.nonzero((np.abs(dd + d['f'] / 1e3) < 2e-3) & (X[:, 0] > 0))[0]; j = k[np.argmax(p1[k])]; res |= dict(inner_edge=float(p1[j]), inner_edge_at=X[j].round(3).tolist())
    OUT.mkdir(parents=True, exist_ok=True); tag = f"door_t{t:g}" + ('_bare' if bare else f"_f{d['f']:g}i{d['i']:g}o{d['o']:g}") + f'_s{size:g}'; (OUT / f'{tag}.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res)); print('done', round(time.time() - t0), 's', flush=True)
main()
