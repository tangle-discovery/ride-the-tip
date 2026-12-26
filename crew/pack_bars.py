"""Gratings and wire meshes for crew/pack.py: a flat plate with hundreds of square holes told as crossing bars. The union of the bars is the plate itself (area checked), at about a twentieth of the triangles."""
import numpy as np, shapely
from shapely.geometry import Polygon, box
def comps(T, n):
    """number of the solid each triangle belongs to"""
    p = np.arange(n)
    while True:
        m = p[T].min(1); q = p.copy()
        for c in range(3): np.minimum.at(q, T[:, c], m)
        q = q[q]
        if (q == p).all(): break
        p = q
    return np.unique(p[T[:, 0]], return_inverse=True)[1]
def prism(g, lo, hi):
    """-> corners (a, b, k) and triangles of the closed prism over a polygon"""
    g = shapely.orient_polygons(g.simplify(2e-5)); rings = [np.array(r.coords)[:-1] for r in [g.exterior, *g.interiors]]; P = np.concatenate(rings); n = len(P); F = []
    if len(rings) == 1 and n == 4 and g.convex_hull.area < g.area*(1+1e-6): top = [(0, 1, 2), (0, 2, 3)]
    else:
        at = {tuple(p): i for i, p in enumerate(P.tolist())}; top = []
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(g)):
            i, j, k = [at[tuple(p)] for p in np.array(t.exterior.coords)[:3].tolist()]; u, v = P[j]-P[i], P[k]-P[i]; top.append((i, j, k) if u[0]*v[1]-u[1]*v[0] > 0 else (i, k, j))
    F += [(i+n, j+n, k+n) for i, j, k in top]+[(i, k, j) for i, j, k in top]; s = 0
    for r in rings:
        for i in range(len(r)): a, b = s+i, s+(i+1) % len(r); F += [(a, b, b+n), (a, b+n, a+n)]
        s += len(r)
    return np.vstack([np.c_[P, np.full(n, lo)], np.c_[P, np.full(n, hi)]]), np.array(F)
def gaps(iv, lo, hi):
    """what the holes' intervals leave free"""
    out = []; at = lo
    for a, b in sorted(iv):
        if a > at+1e-5: out.append((at, a))
        at = max(at, b)
    if hi > at+1e-5: out.append((at, hi))
    return out
def one(P, T):
    d = P.max(0)-P.min(0); k = int(d.argmin()); lo, hi = P[:, k].min(), P[:, k].max(); up = P[:, k] > (lo+hi)/2
    if np.minimum(P[:, k]-lo, hi-P[:, k]).max() > 2e-5 or d[k] > .06: return
    a, b = (k+1) % 3, (k+2) % 3; Q = np.round(P[:, [a, b]].astype(float), 6); t = T[up[T].all(1)]; R = shapely.coverage_union_all(shapely.polygons(Q[t]))
    if R.geom_type != 'Polygon' or not R.is_valid: return
    H = [Polygon(r) for r in R.interiors]; sq = [h.bounds for h in H if abs(h.area/box(*h.bounds).area-1) < 1e-3]
    if len(sq) < 12: return
    O = Polygon(R.exterior, [h.exterior for h in H if not abs(h.area/box(*h.bounds).area-1) < 1e-3]); x0, y0, x1, y1 = R.bounds; e = min(2e-4, .1*(hi-lo)); out = []
    X = shapely.union_all([box(x0-1, p, x1+1, q) for p, q in gaps([h[1::2] for h in sq], y0, y1)]); Y = shapely.union_all([box(p, y0-1, q, y1+1) for p, q in gaps([h[::2] for h in sq], x0, x1)])
    for i, g in enumerate((O & X, O & Y, (R-X)-Y)):
        for s in shapely.get_parts(g):
            if s.geom_type == 'Polygon' and s.area > 2e-7 and s.buffer(-2e-5).area > 0: out.append((s, *prism(s, lo+i*e, hi-i*e)))
    if not out or abs(shapely.union_all([o[0] for o in out]).area/R.area-1) > 2e-3 or sum(len(o[2]) for o in out) > .6*len(T): return
    V = np.concatenate([o[1] for o in out]); n = np.cumsum([0]+[len(o[1]) for o in out]); F = np.concatenate([o[2]+m for o, m in zip(out, n)]); W = np.empty((len(V), 3), np.float32); W[:, a] = V[:, 0]; W[:, b] = V[:, 1]; W[:, k] = V[:, 2]; return W, F
def bars(V, T, solids):
    """-> [(box of the solid, corners, triangles)] for every solid of a part that is such a plate"""
    if len(T) < 300 or len(T)/solids < 200: return []
    if solids == 1:
        d = V.max(0)-V.min(0); k = int(d.argmin())
        if np.minimum(V[:, k]-V[:, k].min(), V[:, k].max()-V[:, k]).max() > 2e-5: return []
    n = np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]); n = np.abs(n)/np.maximum(np.linalg.norm(n, axis=1), 1e-15)[:, None]
    if (n.max(1) > .9999).mean() < .85: return []
    P, i = np.unique(np.round(V, 5), axis=0, return_inverse=True); T = i.reshape(-1)[T]; c = comps(T, len(P)) if solids > 1 else np.zeros(len(T), int); out = []
    for s in range(c.max()+1):
        t = T[c == s]
        if len(t) < 200: continue
        u, j = np.unique(t, return_inverse=True); r = one(P[u], j.reshape(-1, 3))
        if r: out.append(([*P[u].min(0).tolist(), *P[u].max(0).tolist()], *r))
    return out
