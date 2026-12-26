"""Second road to a solid mesh, for shapes whose skin gmsh cannot fill.   mesher=netgen: Netgen makes skin and volume straight from the drawn solid.   mesher=wild: the skin by gmsh, the volume by fTetWild, which allows a skin that cuts through itself and stays within EPS of it.
Both give (X in m, T ten nodes, S six nodes, outward) as fe_castings.mesh does. A mesher counts only once it has given the stresses of a shape that gmsh meshed within 5 %.      python mesh2.py netgen|wild   tests one on a block with a hole"""
import sys, os, pathlib, itertools, numpy as np; HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1] / 'wild')]
from tet10 import IJ
EPS = .5                                                                 # mm that fTetWild may leave the skin
def balls(fine): a = [float(b) for b in fine.split(':')] if fine else []; return [(a[0], a[1], np.array(a[i:i + 3])) for i in range(2, len(a), 3)]
def skin(X, T):
    """outer triangles of the tetrahedra with their middle nodes, outward"""
    W = ((1, 2, 3), (0, 2, 3), (0, 1, 3), (0, 1, 2)); mid = {(i, j): k + 4 for k, (i, j) in enumerate(IJ)}; mid.update({(j, i): v for (i, j), v in list(mid.items())}); F = np.concatenate([T[:, list(f)] for f in W]); opp = np.concatenate([T[:, i] for i in range(4)]); M = np.concatenate([T[:, [mid[a, b], mid[b, c], mid[c, a]]] for a, b, c in W])
    _, i, n = np.unique(np.sort(F, 1), axis=0, return_index=True, return_counts=True); assert n.max() <= 2, 'a face with three elements'; i = i[n == 1]; F, M, opp = F[i], M[i], opp[i]; a, b, c = X[F[:, 0]], X[F[:, 1]], X[F[:, 2]]; w = np.einsum('ij,ij->i', np.cross(b - a, c - a), a - X[opp]) < 0
    F[w] = F[w][:, [0, 2, 1]]; M[w] = M[w][:, [2, 1, 0]]; return np.c_[F, M]
def ten(X, T):
    """straight sided ten-node elements from four-node ones"""
    E = np.sort(np.concatenate([T[:, list(e)] for e in IJ]), 1); u, inv = np.unique(E, axis=0, return_inverse=True); return np.r_[X, X[u].mean(1)], np.c_[T, len(X) + inv.reshape(6, -1).T]
def netgen(s, size, threads, fine, out):
    from build123d import export_brep; from netgen.occ import OCCGeometry; import pyngcore; f = out / f'tmp_n{os.getpid()}.brep'; export_brep(s, str(f)); g = OCCGeometry(str(f)); f.unlink(); h = out / f'tmp_n{os.getpid()}.msz'; P = []
    for v, r, c in balls(fine):
        k = np.arange(-r, r + 1, v); G = np.stack(np.meshgrid(k, k, k), -1).reshape(-1, 3); P += [(*p, v) for p in G[np.linalg.norm(G, axis=1) <= r] + c]
    h.write_text(f'{len(P)}\n' + '\n'.join(' '.join(f'{q:.2f}' for q in p) for p in P) + '\n0\n')
    with pyngcore.TaskManager(): m = g.GenerateMesh(maxh=size, minh=size * .1, grading=.35, curvaturesafety=2.3, segmentsperedge=1, **(dict(meshsizefilename=str(h)) if P else {}))
    h.unlink(); m.SecondOrder(); X = np.array([p.p for p in m.Points()]); T = np.array([[v.nr - 1 for v in e.points] for e in m.Elements3D()]); return X, T[:, [0, 1, 2, 3, 4, 7, 5, 6, 8, 9]]
def wild(s, size, threads, fine, out):
    import gmsh, pytetwild; from build123d import export_brep; from scipy.spatial import cKDTree; f = out / f'tmp_w{os.getpid()}.brep'; export_brep(s, str(f)); gmsh.initialize(); o = gmsh.option.setNumber; o('General.Terminal', 0); gmsh.model.occ.importShapes(str(f)); gmsh.model.occ.synchronize(); f.unlink(); B = balls(fine); lo = min([size] + [b[0] for b in B]) * .4
    for k, v in {'Mesh.MeshSizeMax': size, 'Mesh.MeshSizeMin': lo, 'Mesh.MeshSizeFromCurvature': 20, 'Mesh.Algorithm': 6, 'Mesh.MeshSizeFactor': .7}.items(): o(k, v)
    if B:
        g = gmsh.model.mesh.field; L = []
        for v, r, c in B: n = g.add('Ball'); L.append(n); [g.setNumber(n, k, w) for k, w in dict(VIn=v, VOut=size, Radius=r, Thickness=2 * r, XCenter=c[0], YCenter=c[1], ZCenter=c[2]).items()]
        n = g.add('Min'); g.setNumbers(n, 'FieldsList', L); g.setAsBackgroundMesh(n)
    gmsh.model.mesh.generate(2); t, X, _ = gmsh.model.mesh.getNodes(); X = X.reshape(-1, 3); new = np.zeros(int(t.max()) + 1, int); new[t] = np.arange(len(t)); et, _, en = gmsh.model.mesh.getElements(2); F = new[en[list(et).index(2)].reshape(-1, 3)]; gmsh.finalize()
    P = X[F]; e = np.max([np.linalg.norm(P[:, i] - P[:, (i + 1) % 3], axis=1) for i in range(3)], 0) / .7; tree = cKDTree(P.mean(1)); a, b = X.min(0) - 50, X.max(0) + 50; d = 110.; n = np.ceil((b - a) / d).astype(int) + 1; G = np.stack(np.meshgrid(*[a[i] + d * np.arange(n[i]) for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
    D, I = tree.query(G, k=min(40, len(P))); H = np.minimum((e[I] + .35 * D).min(1), size)
    for v, r, c in B: H = np.minimum(H, np.maximum(v, v + (np.linalg.norm(G - c, axis=1) - r) / (2 * r) * (size - v)))
    N = np.arange(np.prod(n)).reshape(n); K = []; c0 = np.stack(np.meshgrid(*[np.arange(q - 1) for q in n], indexing='ij'), -1).reshape(-1, 3)
    for p in itertools.permutations(range(3)):                           # six tetrahedra to a cube
        v = [c0]
        for ax in p: v.append(v[-1] + np.eye(3, dtype=int)[ax])
        k = np.stack([N[tuple(w.T)] for w in v], 1); K.append(k if np.linalg.det(np.eye(3)[list(p)]) > 0 else k[:, [0, 2, 1, 3]])
    print(f'  skin of {len(F)} triangles for fTetWild, envelope {EPS} mm', flush=True); Y, T = pytetwild.tetrahedralize(X, F.astype(np.int32), edge_length_abs=float(size), epsilon=EPS / np.linalg.norm(X.max(0) - X.min(0)), stop_energy=8., num_threads=threads, quiet=True, bg_vertices=G, bg_tets=np.concatenate(K).astype(np.int32), bg_values=H); used = np.unique(T); m = np.full(len(Y), -1); m[used] = np.arange(len(used)); return ten(Y[used], m[T].astype(int))
def mesh(way, s, size, threads, fine=''):
    out = HERE.parent / 'work/fe'; out.mkdir(parents=True, exist_ok=True); X, T = dict(netgen=netgen, wild=wild)[way](s, float(size), threads, fine, out); X = X / 1e3; used = np.unique(T); m = np.full(len(X), -1); m[used] = np.arange(len(used)); X, T = X[used], m[T]
    off = max(np.median(np.linalg.norm(X[T[:, 4 + k]] - (X[T[:, i]] + X[T[:, j]]) / 2, axis=1) / np.linalg.norm(X[T[:, i]] - X[T[:, j]], axis=1)) for k, (i, j) in enumerate(IJ)); assert off < .01, f'middle nodes out of order ({off:.2f})'
    V = np.abs(np.linalg.det(X[T[:, 1:4]] - X[T[:, :1]])).sum() / 6; v = s.volume / 1e9; print(f'  {way}: {len(T)} elements, volume {V:.4f} of {v:.4f} m3 (straight sides)', flush=True); assert abs(V / v - 1) < .02, 'the mesh does not fill the solid'; return X, T, skin(X, T)
if __name__ == '__main__':
    from build123d import Box, Cylinder; import tet10; b = Box(1000, 400, 400) - Cylinder(100, 400); way = sys.argv[1]; X, T, S = mesh(way, b, 90, 4, '30:150:0:100:0'); tet10.sound(X, T); import fe_castings as F; C, n = F.faces(X, S); fix = np.nonzero(X[:, 0] < -.4999)[0]; L = F.press(X, S, n[:, 0] > .999, lambda x: np.tile([1e8, 0, 0], (len(x), 1))); _, Q = tet10.solve(X, T, fix, [L], 169e9, .28, 4); k = np.abs(np.hypot(X[:, 0], X[:, 1]) - .1) < .002; print(way, f'load {L.sum(0)[0]/1e6:.3f} MN of 16.000, pull at the hole {F.vm(np.asarray(Q[0]))[k].max()/1e6:.1f} N/mm2')
