"""Where the skin mesh of a proposal cuts through itself, so that no mesher fills it: triangles that cross are listed by place and by the faces of the solid they lie on.   python mesh_where.py bedplate|hub ARGS OF fe_castings.py      on the farm"""
import sys, os, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); A = sys.argv[1:]; import numpy as np, fe_castings as F; from scipy.spatial import cKDTree; from build123d import export_brep, Compound
q = dict(a.split('=', 1) for a in A[1:] if '=' in a); s, _ = F.solid(A[0], q); size = float(q['size']); import gmsh
for alg2, fac in ((6, 1.), (5, 1.), (6, .6)):
    F.OUT.mkdir(parents=True, exist_ok=True); f = F.OUT / 'tmp_w.brep'; export_brep(s, str(f)); gmsh.initialize(); o = gmsh.option.setNumber; o('General.Terminal', 0); gmsh.model.occ.importShapes(str(f)); gmsh.model.occ.synchronize(); f.unlink()
    for k, v in {'Mesh.MeshSizeMax': size, 'Mesh.MeshSizeMin': 28, 'Mesh.MeshSizeFromCurvature': 14, 'Mesh.Algorithm': alg2, 'Mesh.MeshSizeFactor': fac}.items(): o(k, v)
    if 'fine' in q:
        a = [float(b) for b in q['fine'].split(':')]; g = gmsh.model.mesh.field; L = []
        for i in range(2, len(a), 3): n = g.add('Ball'); L.append(n); [g.setNumber(n, k, v) for k, v in dict(VIn=a[0], VOut=size, Radius=a[1], Thickness=2 * a[1], XCenter=a[i], YCenter=a[i+1], ZCenter=a[i+2]).items()]
        n = g.add('Min'); g.setNumbers(n, 'FieldsList', L); g.setAsBackgroundMesh(n)
    gmsh.model.mesh.generate(2); t, X, _ = gmsh.model.mesh.getNodes(); X = X.reshape(-1, 3); new = np.zeros(int(t.max()) + 1, int); new[t] = np.arange(len(t)); T, own = [], []
    for _, e in gmsh.model.getEntities(2):
        for k, _, n in zip(*gmsh.model.mesh.getElements(2, e)):
            if k == 2: n = new[n].reshape(-1, 3); T.append(n); own += [e] * len(n)
    T = np.concatenate(T); own = np.array(own); P = X[T]; c = P.mean(1); rad = np.linalg.norm(P - c[:, None], axis=2).max(1); tree = cKDTree(c); hit = {}
    print(f'surface algorithm {alg2}, sizes x {fac}: {len(T)} triangles, smallest edge {min(np.linalg.norm(P[:, i] - P[:, (i + 1) % 3], axis=1).min() for i in range(3)):.2f} mm', flush=True)
    for i, near in enumerate(tree.query_ball_point(c, rad + np.percentile(rad, 99.5))):
        j = np.array([k for k in near if k != i and not set(T[k]) & set(T[i])])
        if not len(j): continue
        a, b, d = P[i]; n = np.cross(b - a, d - a)
        for u, v in ((0, 1), (1, 2), (2, 0)):                          # sides of the others through this triangle
            p, r = P[j, u], P[j, v] - P[j, u]; den = r @ n; ok = np.abs(den) > 1e-9; t_ = np.where(ok, ((a - p) @ n) / np.where(ok, den, 1), -1); x = p + t_[:, None] * r; w = lambda y, z: np.cross(z - y, x - y) @ n; ins = ok & (t_ > 1e-6) & (t_ < 1 - 1e-6) & (w(a, b) > 0) & (w(b, d) > 0) & (w(d, a) > 0)
            for k in np.nonzero(ins)[0]: hit.setdefault(tuple(sorted((int(own[i]), int(own[j[k]])))), []).append(x[k])
    for (e1, e2), x in sorted(hit.items(), key=lambda z: -len(z[1])): x = np.array(x); print(f'  faces {e1} ({gmsh.model.getType(2, e1)}) and {e2} ({gmsh.model.getType(2, e2)}): {len(x)} crossings, middle {x.mean(0).round().tolist()}, from {x.min(0).round().tolist()} to {x.max(0).round().tolist()}', flush=True)
    if not hit: print('  no crossing', flush=True)
    gmsh.finalize()
