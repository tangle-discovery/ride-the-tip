# does anything inside come out through the skin? sections every 1.7 m, blade 1 of the closed machine: how far each inner part stands outside the outline of the shells, and how close it comes to it
import os, json, pathlib, numpy as np, sys; from shapely.geometry import Polygon, LineString, MultiPoint, Point; from shapely.ops import polygonize, unary_union
D = pathlib.Path(os.path.expanduser('~/scratch/crew/mod/blade/closed')); R = json.load(open(D/'parts.json')); IN = ('cap_plank', 'core_board', 'te_uni', 'le_uni', 'inner_skin', 'web_', 'te_glue', 'le_glue', 'tip_lead'); L = {}
r0 = next(r for r in R if r['part'] == 'shell_ss'); M0 = np.linalg.inv(np.array(r0['matrices'][0])); res = []
def sec(W, F, h):
    d = W[:, 2]-h; s = (d > 0)[F]; c = s.sum(1); T = F[(c > 0) & (c < 3)]; out = []
    for t in T:
        P = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            i, j = t[a], t[b]
            if (d[i] > 0) != (d[j] > 0): i, j = min(i, j), max(i, j); P.append((W[i]+(W[j]-W[i])*d[i]/(d[i]-d[j]))[:2])
        if len(P) == 2: out.append(P)
    return np.array(out)
P_ = []
for r in R:
    if not r['name'].startswith(IN+('shell_',)): continue
    q = np.load(D/f"{r['name']}.npz"); V, F = q['V'].astype(float), q['F']; A = M0@np.array(r['matrices'][0]); W = (V@A[:3, :3].T+A[:3, 3])*1000; P_.append((r['name'], W, F, W[:, 2].min(), W[:, 2].max()))
for z in np.r_[np.arange(12.4, 116, 1.7), 24.3, 27.1, 29.7, 34.4, 36.6, 41.6, 44.2]:
    h = z*1000+.013; E = [sec(W, F, h) for n, W, F, a, c in P_ if n.startswith('shell_') and a < h < c]; g = unary_union([LineString(np.round(p, 2)) for e in E for p in e if np.abs(p[0]-p[1]).max() > .02]).buffer(9); hull = max((Polygon(p.exterior) for p in (g.geoms if hasattr(g, 'geoms') else [g])), key=lambda p: p.area).buffer(-9)
    if len(E) < 2 or hull.area < .3*np.ptp(np.vstack(E)[..., 0])*np.ptp(np.vstack(E)[..., 1]): print('no closed outline at', z); continue
    for n, W, F, a, c in P_:
        if n.startswith('shell_') or not a < h < c: continue
        e = sec(W, F, h)
        if not len(e): continue
        p = MultiPoint(np.round(e.reshape(-1, 2), 2)); o = p.difference(hull); far = 0 if o.is_empty else max(hull.distance(Point(q.x, q.y)) for q in (o.geoms if hasattr(o, 'geoms') else [o]))
        if far > .05: res.append((round(far, 1), n, round(z, 1)))
res.sort(reverse=True); print(len(res), 'places where something stands outside the skin'); print(res[:30])
