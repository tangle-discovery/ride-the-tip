# overlaps between parts in flat sections of blade 2, from the finished meshes: OUT of z in metres
import sys, json, pathlib, numpy as np; from shapely.geometry import Polygon, MultiPolygon; from shapely.ops import polygonize, unary_union; from shapely.geometry import LineString; from shapely.strtree import STRtree; from shapely import make_valid
D = pathlib.Path(sys.argv[1]); zs = [float(z) for z in sys.argv[2].split(',')]; R = json.load(open(D/'parts.json')); FR = 'blade_2'
root = next(r for r in R if r['part'] == 'shell_ss' and not r['name'].endswith('_open')); print(root['frame']); i0 = root['frame'].index(FR) if FR in root['frame'] else 0; M0 = np.linalg.inv(np.array(root['matrices'][i0]))
secs = {z: [] for z in zs}
for r in R:
    if r['name'].endswith('_open'): continue
    ms = [np.array(m) for m, f in zip(r['matrices'], r['frame'])] if len(r['frame']) == len(r['matrices']) else [np.array(m) for m in r['matrices']]
    fr = r['frame'] if len(r['frame']) == len(r['matrices']) else r['frame']*len(r['matrices']); q = None
    for k, (m, f) in enumerate(zip(ms, fr)):
        if f != FR: continue
        if q is None: q = np.load(D/f"{r['name']}.npz"); V, F = q['V'].astype(float), q['F']
        A = M0@m; W = (V@A[:3, :3].T+A[:3, 3])*1000; z0, z1 = W[:, 2].min(), W[:, 2].max()
        for z in zs:
            h = z*1000+.0137
            if not z0 < h < z1: continue
            d = W[:, 2]-h; s = (d > 0)[F]; c = s.sum(1); T = F[(c > 0) & (c < 3)]; E = []
            for t in T:
                P = []
                for a, b in ((0, 1), (1, 2), (2, 0)):
                    i, j = t[a], t[b]
                    if (d[i] > 0) != (d[j] > 0): i, j = min(i, j), max(i, j); w = d[i]/(d[i]-d[j]); P.append(tuple(np.round((W[i]+(W[j]-W[i])*w)[:2], 4)))
                if len(P) == 2 and P[0] != P[1]: E.append(LineString(P))
            G = [g for g in polygonize(unary_union(E)) if g.area > .5] if E else []
            if not G: continue
            G.sort(key=lambda g: -g.area); out = G[0]                         # rings: drop what is a hole of another
            keep = []
            for g in G:
                p = g.representative_point(); x = np.array([p.x, p.y]); n = 0      # inside or not: crossings of a ray
                for l in E:
                    (x0, y0), (x1, y1) = l.coords
                    if (y0 > x[1]) != (y1 > x[1]) and x0+(x[1]-y0)/(y1-y0)*(x1-x0) > x[0]: n += 1
                if n % 2: keep.append(g)
            if keep: secs[z].append((f"{r['name']}#{k}", unary_union(keep)))
for z, L in secs.items():
    g = [p for _, p in L]; T = STRtree(g); hit = []
    for i, p in enumerate(g):
        for j in T.query(p):
            if j <= i: continue
            a = p.intersection(g[j])
            if a.area > 4 and not a.is_empty: t = a.buffer(-.75).area; hit.append((round(t, 1), round(a.area, 1), L[i][0], L[j][0], tuple(int(v) for v in a.centroid.coords[0])))
    hit.sort(reverse=True); print(f'z {z} m: {len(L)} pieces, {len(hit)} overlaps above 4 mm2, thicker than 1.5 mm: {sum(h[0] > 1 for h in hit)}'); [print('   ', h) for h in hit[:14]]
