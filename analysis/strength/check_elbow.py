#!/usr/bin/env python3
"""Does the element code give the known behaviour of a bent thin tube? A 90 degree bend with straight ends is bent in its plane. Beam theory is far too stiff: the tube goes oval. Against von Karman (flexibility 1.65/h, in the piping codes) and the peak stress across the wall, 1.80/h^(2/3) times M/W (Clark and Reissner), h = tR/r2. Both from memory; they hold for long bends without end effects.
   python check_elbow.py [threads] [only=thick] -> results_check_elbow.json"""
import sys; from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np, gmsh, tet10; import fe_castings as fe; from common import Results
def tube(r, t, R, L, size, n):
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); o = gmsh.model.occ; V = []
    a, b = o.addDisk(0, 0, 0, r + t / 2, r + t / 2), o.addDisk(0, 0, 0, r - t / 2, r - t / 2); f, _ = o.cut([(2, a)], [(2, b)]); V += [e for e in o.extrude(f, 0, 0, L) if e[0] == 3]
    o.synchronize(); end = [e for e in gmsh.model.getEntities(2) if abs(gmsh.model.occ.getCenterOfMass(*e)[2] - L) < 1e-6 and gmsh.model.occ.getMass(*e) < 7 * r * t]; q = o.revolve(end, R, 0, L, 0, 1, 0, np.pi / 2); V += [e for e in q if e[0] == 3]
    o.synchronize(); end = [e for e in q if e[0] == 2 and abs(o.getCenterOfMass(*e)[0] - R) < 1e-6 and abs(o.getCenterOfMass(*e)[2] - L - R) < .3 * r][:1]; V += [e for e in o.extrude(end, L, 0, 0) if e[0] == 3]
    o.fuse(V[:1], V[1:]); o.synchronize(); [gmsh.option.setNumber(k, v) for k, v in {'Mesh.MeshSizeMax': size, 'Mesh.MeshSizeMin': size * .5, 'Mesh.MeshSizeFromCurvature': n, 'Mesh.Optimize': 1, 'General.NumThreads': 4}.items()]; gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2)
    t_, X, _ = gmsh.model.mesh.getNodes(); X = X.reshape(-1, 3); new = np.zeros(int(t_.max()) + 1, int); new[t_] = np.arange(len(t_)); et, _, en = gmsh.model.mesh.getElements(3); T = new[en[list(et).index(11)].reshape(-1, 10)][:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]; st, _, sn = gmsh.model.mesh.getElements(2); S = new[sn[list(st).index(9)].reshape(-1, 6)]; gmsh.finalize(); u = np.unique(T); m = np.full(len(X), -1); m[u] = np.arange(len(u)); return X[u], m[T], m[S]
if __name__ == '__main__':
    n = next((int(q.split('=')[-1]) for q in sys.argv[1:] if q.split('=')[-1].isdigit()), 2); only = next((q[5:] for q in sys.argv[1:] if q.startswith('only=')), ''); res = Results('strength', 'check_elbow.py'); E = 210e9
    for name, r, t, R, size in [q for q in (('thick', .5, .05, 1.5, .14), ('pipe', .5, .025, 1.5, .06), ('casting', 2.0, .062, 5.3, .16)) if only in q[0]]:
        L = 5 * r; X, T, S = tube(r, t, R, L, size, 48); tet10.sound(X, T); C, nn = fe.faces(X, S); xe = X[:, 0].max(); top = (nn[:, 0] > .999) & (C[:, 0] > xe - 1e-4); cs, A, _ = fe.ring_loads(X, S, top, np.array([xe, 0, L + R]), np.eye(3)); fix = np.nonzero(X[:, 2] < 1e-6)[0]; U, Q = tet10.solve(X, T, fix, [cs[4]], E, .3, n)
        k = np.unique(S[top]); z = X[k, 2]; rot = abs(np.polyfit(z, U[0][k, 0], 1)[0]); I = np.pi / 4 * ((r + t / 2)**4 - (r - t / 2)**4); W = I / (r + t / 2); beam = 2 * L / E / I; h = t * R / r**2; flex = (rot - beam) / (R * np.pi / 2 / E / I); bend = (X[:, 2] > L) & (X[:, 0] < R); peak = float(np.abs(np.linalg.eigvalsh(np.array([[Q[0][bend][:, 0], Q[0][bend][:, 3], Q[0][bend][:, 5]], [Q[0][bend][:, 3], Q[0][bend][:, 1], Q[0][bend][:, 4]], [Q[0][bend][:, 5], Q[0][bend][:, 4], Q[0][bend][:, 2]]]).transpose(2, 0, 1))).max() * W)
        res.computed(f'elbow_{name}_flex', f'Bend r {r} t {t} R {R} m: times softer than a beam', flex, '1', f'von Karman 1.65/h = {1.65/h:.1f} at h = {h:.3f}; {len(X)} nodes'); res.computed(f'elbow_{name}_peak', f'Same bend: largest stress over M/W', peak, '1', f'Clark and Reissner 1.80/h^(2/3) = {1.8/h**(2/3):.1f}')
        straight = (X[:, 2] > 1.5 * r) & (X[:, 2] < L - 2.5 * r); far = float(fe.vm(Q[0][straight]).max() * W); print(name, len(X), 'nodes: straight part', round(far, 3), 'x M/W; softer', round(flex, 2), 'theory', round(1.65 / h, 2), '; peak', round(peak, 2), 'theory', round(1.8 / h**(2 / 3), 2), flush=True)
    res.save()
