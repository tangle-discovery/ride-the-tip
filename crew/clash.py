"""Do the pieces fit? crew/slot python crew/clash.py [note]     (numpy only)
Takes every module in ~/scratch/crew/mod/*/closed and writes ~/scratch/crew/clash.txt: for each builder
  overlaps   solids that go into each other by more than 5 mm (beyond what the triangles themselves are off a round face)
  floating   pieces with no neighbour within 3 mm, and groups that hold together but hang on nothing
and adds a line to crew/COUNT.md. Places are in the frame nacelle, mm; for tower and transition in the world.
How: points along the edges of one piece are tested against the triangles of the other, along the three axes of its frame: how often a ray goes in and out says whether the point is inside,
the nearest face says how deep. Pieces that stand to each other in the same way are tested once. Depth is an estimate, a few mm coarse on large pieces. A plate thinner than 10 mm run through by a rod is not found."""
import os, sys, json, time, pathlib, ast, fnmatch, collections, math, hashlib, pickle
import numpy as np
OUT = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))); MOD = OUT/'mod'; HERE = pathlib.Path(__file__).resolve().parent
BUILDERS = ('hub', 'blade', 'bearing', 'genrotor', 'stator', 'yaw', 'electrical', 'cooling', 'deck', 'cover', 'tower', 'transition')
DEEP, NEAR = 5., 3.; ONLY = set(filter(None, os.environ.get('CLASH_ONLY', '').split(','))) # CLASH_ONLY=deck,yaw looks at these builders alone, writes clash_deck_yaw.txt and leaves COUNT.md as it is
BUDGET = float(os.environ.get('CLASH_TIME', 105))   # seconds; what is not reached is looked at in the next run, what is known is kept
# what may sit inside what: (piece, what it sits in). 'same' = only within one builder's file. Order does not matter
FAST = ('*bolt*', '*stud*', '*screw*', '*nut*', '*washer*', '*rivet*', '*dowel*', '*insert*', '*sleeve*')
ALLOWED = [(f, 'same') for f in FAST]+[('*bolt*', '*flange*'), ('*bolt*', 'tower_section*'), ('*bolt*', '*casting*'), ('*bolt*', 'bedplate*'), ('*bolt*', '*ring*'), ('*stud*', '*casting*'), ('*stud*', '*shaft*'), ('*stud*', '*ring*'), ('*stud*', 'shell_*'), ('*insert*', '*'), ('*tooth*', '*ring*'), ('*oring*', '*'), ('*seal*', 'same'), ('*gland*', 'same')]
# drawn into the casting on purpose, so that no gap shows: forgiven down to this depth only, a pad quite inside the wall is still told
EMBED = [(q, 'bedplate', 25.) for q in ('core_cover_seat', 'cast_pad', 'flank_rib', 'belly_rib', '*_boss', 'riser_scar', 'parting_line')]
CROSS = set(filter(None, os.environ.get('CLASH_CROSS', '').split(','))) # CLASH_CROSS=cooling: only pairs between two different builders, and everything inside cooling; floating is told for cooling alone
def embedded(a, b): return max([t for q, r, t in EMBED for x, y in ((a.name, b.name), (b.name, a.name)) if fnmatch.fnmatch(x, q) and x != r and y == r], default=0.)
SKIP = ('weld', 'grease_film')          # weld beads lie half in their plates on purpose
ROOT = ('bedplate*', 'tower_section*', 'tower_shell*', 'transition_piece*')
rng = np.random.default_rng(1); T0 = time.time(); say = lambda *a: print(f'{time.time()-T0:5.0f} s', *a, flush=True)
def allowed(a, b):
    na, nb, same = a.name, b.name, a.mod == b.mod
    for p, q in ALLOWED:
        for x, y in ((na, nb), (nb, na)):
            if fnmatch.fnmatch(x, p) and (same if q == 'same' else fnmatch.fnmatch(y, q)): return True
    return False
def replaces(b): # the names a builder draws better, read without running the file
    f = HERE/f'{b}.py'
    if not f.exists(): return []
    try:
        for n in ast.parse(f.read_text()).body:
            if isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'REPLACES' for t in n.targets): return list(eval(compile(ast.Expression(n.value), str(f), 'eval'), {'__builtins__': {}}))
    except Exception as e: say('cannot read REPLACES of', b, repr(e)[:80])
    return []
class Mesh:
    """one closed body, mm, in its own frame"""
    def __init__(s, name, mod, V, F):
        s.name, s.mod, s.V, s.F = name, mod, V, F; s.lo, s.hi = V.min(0), V.max(0); s.d = float((s.hi-s.lo).max()); s.tol = 5. if s.d > 5000 else 2. if s.d > 300 else .5; s.g = None; s.pts = None; s.sha = hashlib.md5(np.round(V, 2).tobytes()+F.tobytes()).digest()[:9]
    def points(s):
        if s.pts is not None: return s.pts
        E = edges(s.F, len(s.V))[0]; a, b = s.V[E[:, 0]], s.V[E[:, 1]]; L = np.linalg.norm(b-a, axis=1); h = 6. if s.d < 100 else 12. if s.d < 600 else 25. if s.d < 4000 else 50.
        cap = 450 if s.d < 300 else 2600 if s.d < 3000 else 40000; h = max(h, L.sum()/cap); n = np.maximum(1, np.ceil(L/h)).astype(int); i = np.repeat(np.arange(len(E)), n); k = np.arange(len(i))-np.repeat(np.cumsum(n)-n, n); t = (k+rng.random(len(E))[i]*.9+.05)/n[i]
        P = a[i]+(b[i]-a[i])*t[:, None]
        if len(P) > cap*1.5: P = P[rng.choice(len(P), int(cap*1.5), replace=False)]
        P = np.concatenate([P, s.V if len(s.V) < 400 else s.V[rng.choice(len(s.V), 400, replace=False)]]); s.pts = P+rng.uniform(-.03, .03, P.shape)
        if len(s.pts) > 4000: # sorted into cells, so that a small neighbour picks its part quickly
            s.cell = max(100., s.d/60); c = np.floor((s.pts-s.lo)/s.cell).astype(np.int64)+1; s.dim = c.max(0)+2; key = (c[:, 0]*s.dim[1]+c[:, 1])*s.dim[2]+c[:, 2]; o = np.argsort(key); s.pts = s.pts[o]; s.key = key[o]
        return s.pts
    def near_box(s, lo, hi): # points inside a box of the own frame
        P = s.points()
        if len(P) <= 4000: return P
        a = np.clip(np.floor((lo-s.lo)/s.cell).astype(int)+1, 0, s.dim-1); b = np.clip(np.floor((hi-s.lo)/s.cell).astype(int)+1, 0, s.dim-1)
        if np.prod(b-a+1) > 3000 or (b-a+1)[:2].prod() > 900: return P[((P >= lo) & (P <= hi)).all(1)]
        X, Y = np.meshgrid(np.arange(a[0], b[0]+1), np.arange(a[1], b[1]+1), indexing='ij'); k = (X.ravel()*s.dim[1]+Y.ravel())*s.dim[2]; i, j = np.searchsorted(s.key, k+a[2]), np.searchsorted(s.key, k+b[2], 'right'); m = j > i
        return np.concatenate([P[p:q] for p, q in zip(i[m], j[m])]) if m.any() else P[:0]
    def __getstate__(s): return {**s.__dict__, 'g': None}
    def grids(s):
        if s.g is not None: return s.g
        T = s.V[s.F]; n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); A = np.linalg.norm(n, axis=1); ok = A > 1e-6; T, n = T[ok], n[ok]/A[ok][:, None]; s.g = []
        for a in range(3):
            u, v = [k for k in range(3) if k != a]; m = np.abs(n[:, a]) > 1e-4; t, nn = T[m], n[m]; lo, hi = t.min(1), t.max(1); G = int(np.clip(math.sqrt(len(t))*.8, 1, 160)); o = s.lo[[u, v]]-1; w = (s.hi-s.lo)[[u, v]]+2; c = w/G
            i0, i1 = np.floor((lo[:, [u, v]]-o)/c).astype(int), np.floor((hi[:, [u, v]]-o)/c).astype(int); k = i1-i0+1; q = k.prod(1); r = np.repeat(np.arange(len(t)), q); j = np.arange(len(r))-np.repeat(np.cumsum(q)-q, q); cu, cv = i0[r, 0]+j//k[r, 1], i0[r, 1]+j % k[r, 1]; key = cu*G+cv; z = np.argsort(key, kind='stable'); r = r[z]; st = np.searchsorted(key[z], np.arange(G*G+1))
            # in the plane u, v: three edge functions; and the height of the plane along a
            p0, p1, p2 = t[:, 0][:, [u, v]], t[:, 1][:, [u, v]], t[:, 2][:, [u, v]]; ar = (p1-p0)[:, 0]*(p2-p0)[:, 1]-(p1-p0)[:, 1]*(p2-p0)[:, 0]
            s.g.append((a, u, v, G, o, c, r, st, p0, p1-p0, p2-p0, ar, t[:, 0, a], t[:, 1, a]-t[:, 0, a], t[:, 2, a]-t[:, 0, a], nn[:, a], len(r)/(G*G)))
        return s.g
    def ask(s, P): # -> depth inside (0 outside), distance to the nearest face seen along an axis
        n = len(P); vote = np.zeros(n); dist = np.full(n, 1e9); use = sorted(s.grids(), key=lambda g: g[-1]); used = 0
        for g in use:
            a, u, v, G, o, c, r, st, p0, e1, e2, ar, z0, z1, z2, na, mean = g; i = np.floor((P[:, [u, v]]-o)/c).astype(int); inn = ((i >= 0) & (i < G)).all(1); w = np.zeros(n); used += 1
            idx = np.flatnonzero(inn); key = i[idx, 0]*G+i[idx, 1]; cnt = st[key+1]-st[key]
            for part in np.array_split(np.arange(len(idx)), max(1, int(cnt.sum()/3e6)+1)):
                q = cnt[part]
                if q.sum() == 0: continue
                pi = np.repeat(idx[part], q); ti = r[np.repeat(st[key[part]], q)+np.arange(q.sum())-np.repeat(np.cumsum(q)-q, q)]
                x, y = P[pi, u]-p0[ti, 0], P[pi, v]-p0[ti, 1]; b = (x*e2[ti, 1]-y*e2[ti, 0])/ar[ti]; d = (e1[ti, 0]*y-e1[ti, 1]*x)/ar[ti]; h = (b >= 0) & (d >= 0) & (b+d <= 1); pi, ti, b, d = pi[h], ti[h], b[h], d[h]
                t = z0[ti]+b*z1[ti]+d*z2[ti]-P[pi, a]; up = t > 0; w += np.bincount(pi[up], np.sign(na[ti[up]]), n); k = np.abs(na[ti]); np.minimum.at(dist, pi, np.abs(t)*np.where(k > .5, k, 1))
            vote += w > .5
        return np.where(vote >= 2, dist, 0), dist
def edges(F, n): # each edge once, and how many triangles meet there
    a, b = np.concatenate([F[:, 0], F[:, 1], F[:, 2]]), np.concatenate([F[:, 1], F[:, 2], F[:, 0]]); k, c = np.unique(np.minimum(a, b)*n+np.maximum(a, b), return_counts=True); return np.stack([k//n, k % n], 1), c
def bodies(V, F, ns):
    """weld the corners, split what is several solids; a hollow stays with the solid round it"""
    lo = V.min(0); st = max(.02, float(np.ptp(V, axis=0).max())/2e6); q = np.round((V-lo)/st).astype(np.int64); _, i, inv = np.unique((q[:, 0]*2097152+q[:, 1])*2097152+q[:, 2], return_index=True, return_inverse=True); F = inv.reshape(-1)[F]; V = V[i]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    vol = lambda f: float(np.einsum('ij,ij->i', V[f[:, 0]], np.cross(V[f[:, 1]], V[f[:, 2]])).sum())/6
    if ns <= 1: return [(V, F if vol(F) > 0 else F[:, ::-1])]
    lab = np.arange(len(V))
    for _ in range(400):
        m = lab[F].min(1); new = lab.copy(); np.minimum.at(new, F.ravel(), np.repeat(m, 3)); new = new[new]
        if (new == lab).all(): break
        lab = new
    fl = lab[F[:, 0]]; o = np.argsort(fl, kind='stable'); cut = np.flatnonzero(np.diff(fl[o]))+1; pos, neg = [], []
    for g in np.split(o, cut): f = F[g]; u, k = np.unique(f, return_inverse=True); (pos if vol(f) > 0 else neg).append((V[u], k.reshape(-1, 3)))
    for v, f in neg:
        w = [i for i, (pv, _) in enumerate(pos) if (pv.min(0) <= v.min(0)+.1).all() and (pv.max(0) >= v.max(0)-.1).all()]
        if not w: pos.append((v, f[:, ::-1])); continue
        i = min(w, key=lambda i: np.ptp(pos[i][0], axis=0).prod()); pos[i] = (np.concatenate([pos[i][0], v]), np.concatenate([pos[i][1], f+len(pos[i][0])]))
    return pos
SEEN = {} # shapes made ready by earlier runs
def load():
    try: SEEN.update(pickle.loads((OUT/'clash.shapes').read_bytes()))
    except Exception: pass
    gone = {n for b in BUILDERS if (MOD/b/'closed/parts.json').exists() for n in replaces(b)}; M, mi, T, cp = [], [], [], []; count = collections.defaultdict(lambda: [0, 0]); opened = []; keep = {}; fresh = 0
    for d in sorted(MOD.iterdir()):
        f = d/'closed/parts.json'
        if not f.exists(): continue
        try: J = json.loads(f.read_text())
        except Exception: continue
        for r in J:
            if d.name == 'base' and r['name'] in gone: continue
            mod = r['group'] if d.name == 'base' else d.name
            if ONLY and mod not in ONLY: continue
            count[mod][0] += 1; count[mod][1] += len(r['matrices'])*r['solids']
            if any(k in r['name'] for k in SKIP): continue
            f = d/'closed'/(r['name']+'.npz')
            try: st = f.stat(); key = f'{d.name}/{r["name"]}'; stamp = (st.st_mtime_ns, st.st_size, r['solids'])
            except OSError: continue # being swapped just now
            if SEEN.get(key, (0,))[0] != stamp:
                try: z = np.load(f); V, F = z['V'].astype(float)*1000, z['F'].astype(np.int64)
                except Exception: continue
                B = [Mesh(r['name'], mod, *b) for b in bodies(V, F, r['solids'])]; bad = sum(int((edges(b.F, len(b.V))[1] % 2).sum()) for b in B); [b.points() for b in B if not CROSS or mod in CROSS]; SEEN[key] = (stamp, B, bad); fresh += 1
            _, B, bad = SEEN[key]; keep[key] = SEEN[key]; A = np.array(r['matrices'], float); A[:, :3, 3] *= 1000
            if bad > 4: opened.append((mod, r['name'], bad))
            for b in B: b.mod = mod; M.append(b); mi += [len(M)-1]*len(A); T.append(A); cp += [(d.name, r['name'], c) for c in range(len(A))]
    say(fresh, 'files new,', len(keep)-fresh, 'as before'); keep = {**SEEN, **keep} if ONLY else keep; (OUT/'clash.shapes').write_bytes(pickle.dumps(keep, 4))
    return M, np.array(mi), np.concatenate(T), cp, count, opened
def boxes(M, mi, T):
    lo, hi = np.zeros((len(mi), 3)), np.zeros((len(mi), 3))
    for m in np.unique(mi):
        I = np.flatnonzero(mi == m); V = M[m].V
        if len(V)*len(I) > 2e6: V = np.array([[x, y, z] for x in (M[m].lo[0], M[m].hi[0]) for y in (M[m].lo[1], M[m].hi[1]) for z in (M[m].lo[2], M[m].hi[2])])
        for c in np.array_split(I, max(1, len(V)*len(I)//500000)): W = np.einsum('nij,vj->nvi', T[c, :3, :3], V)+T[c, None, :3, 3]; lo[c], hi[c] = W.min(1), W.max(1)
    return lo, hi
def candidates(lo, hi, cp_id, gap, only=None, grp=None): # grp: pieces with the same number are not compared
    n = len(lo); size = (hi-lo).max(1); big = size > 1200; C = 400.; pairs = []
    a = np.flatnonzero(~big); i0 = np.floor((lo[a]-gap)/C).astype(np.int64); i1 = np.floor((hi[a]+gap)/C).astype(np.int64); k = i1-i0+1; q = k.prod(1); r = np.repeat(np.arange(len(a)), q); j = np.arange(len(r))-np.repeat(np.cumsum(q)-q, q)
    c = np.stack([i0[r, 0]+j//(k[r, 1]*k[r, 2]), i0[r, 1]+(j//k[r, 2]) % k[r, 1], i0[r, 2]+j % k[r, 2]], 1)-i0.min(0); D = c.max(0)+1; key = (c[:, 0]*D[1]+c[:, 1])*D[2]+c[:, 2]; o = np.argsort(key, kind='stable'); key, r = key[o], a[r[o]]; st = np.flatnonzero(np.r_[True, np.diff(key) > 0, True])
    meet = lambda p, q: ((lo[p] <= hi[q]+gap) & (lo[q] <= hi[p]+gap)).all(1)
    for s, e in zip(st[:-1], st[1:]):
        if e-s < 2: continue
        g = r[s:e]
        for x in range(0, len(g), 1500):
            h = g[x:x+1500]; p, q = np.repeat(h, len(g)), np.tile(g, len(h)); m = p < q; p, q = p[m], q[m]
            if only is not None: m = only[p] | only[q]; p, q = p[m], q[m]
            if grp is not None: m = grp[p] != grp[q]; p, q = p[m], q[m]
            m = meet(p, q); pairs.append(np.stack([p[m], q[m]], 1))
    every = np.arange(n)
    for b in np.flatnonzero(big):
        t = every if only is None or only[b] else np.flatnonzero(only); m = meet(np.full(len(t), b), t) & ((~big[t]) | (t > b)) & (t != b); m = m if grp is None else m & (grp[t] != grp[b]); t = t[m]; pairs.append(np.stack([np.full(len(t), b), t], 1))
    P = np.concatenate(pairs); P = np.unique(np.sort(P, 1), axis=0); return P[cp_id[P[:, 0]] != cp_id[P[:, 1]]]
def close(M, mi, T, P, gap): # the box of one, tilted as it lies, against the box of the other
    LO, HI = np.array([m.lo for m in M]), np.array([m.hi for m in M]); ce, he = (LO+HI)/2, (HI-LO)/2; Ri = np.transpose(T[:, :3, :3], (0, 2, 1)); ti = -np.einsum('nij,nj->ni', Ri, T[:, :3, 3]); keep = np.ones(len(P), bool)
    for part in np.array_split(np.arange(len(P)), len(P)//200000+1):
        for p, q in ((P[part, 0], P[part, 1]), (P[part, 1], P[part, 0])): R = np.einsum('nij,njk->nik', Ri[q], T[p, :3, :3]); t = np.einsum('nij,nj->ni', Ri[q], T[p, :3, 3])+ti[q]; c = np.einsum('nij,nj->ni', R, ce[mi[p]])+t; e = np.einsum('nij,nj->ni', np.abs(R), he[mi[p]]); keep[part] &= (np.abs(c-ce[mi[q]]) <= e+he[mi[q]]+gap).all(1)
    return P[keep]
MEM = {}; NEW = {} # what earlier runs measured: (shape, shape, how they lie) -> depth, distance, place
def test(M, mi, T, P, gap):
    """for each pair: how deep, how near, where"""
    n = len(P); deep, near, at = np.zeros(n), np.full(n, 1e9), np.zeros((n, 3)); A, B = mi[P[:, 0]], mi[P[:, 1]]; 
    Ri = np.transpose(T[:, :3, :3], (0, 2, 1)); ti = -np.einsum('nij,nj->ni', Ri, T[:, :3, 3])
    for way in (0, 1): # points of p into the solid q, then the other way round
        p, q = (P[:, 0], P[:, 1]) if way == 0 else (P[:, 1], P[:, 0]); R = np.einsum('nij,njk->nik', Ri[q], T[p, :3, :3]); t = np.einsum('nij,nj->ni', Ri[q], T[p, :3, 3])+ti[q]
        key = np.concatenate([mi[p][:, None], mi[q][:, None], np.round(R.reshape(n, 9)*2000), np.round(t*5)], 1).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
        dp, nr, wh = np.zeros(len(first)), np.full(len(first), 1e9), np.zeros((len(first), 3)); o = first; mb = mi[q[o]]; ma = mi[p[o]]; names = [M[x].sha+M[y].sha+bytes([int(gap)])+key[i, 2:].astype(np.int32).tobytes() for x, y, i in zip(ma, mb, o)]; new = []
        for i, w in enumerate(names):
            if w in MEM: dp[i], nr[i], wh[i] = NEW[w] = MEM[w]
            else: new.append(i)
        new = np.array(new, int); order = new[np.lexsort((ma[new], mb[new]))]; say(len(new), 'new,', len(first)-len(new), 'known from before')
        for g in np.split(order, np.flatnonzero(np.diff(mb[order]))+1) if len(order) else []:
            b = M[mb[g[0]]]; X, I = [], []; tot = 0
            def flush():
                nonlocal X, I, tot
                if not X: return
                x = np.concatenate(X); i = np.concatenate(I); d, s = b.ask(x); m = np.lexsort((d, i)); last = np.flatnonzero(np.r_[np.diff(i[m]) > 0, True]); k = i[m[last]]; dp[k] = d[m[last]]; wh[k] = x[m[last]]; np.minimum.at(nr, i, s); no = d[m[last]] == 0
                if no.any(): m2 = np.lexsort((-s, i)); l2 = np.flatnonzero(np.r_[np.diff(i[m2]) > 0, True]); wh[i[m2[l2]][no]] = x[m2[l2]][no]
                X, I, tot = [], [], 0
            for h in np.split(g, np.flatnonzero(np.diff(ma[g]))+1): # all that have the same two shapes
                a = M[ma[h[0]]]; many = len(a.points()) <= 4000; step = max(1, 1500000//len(a.pts)) if many else 1
                for w in range(0, len(h), step):
                    k = h[w:w+step]
                    if many: x = np.einsum('kij,vj->kvi', R[o[k]], a.pts)+t[o[k]][:, None]; m = ((x > b.lo-gap) & (x < b.hi+gap)).all(2); i = np.nonzero(m)[0]; x = x[m]; i = k[i]
                    else: r, s = R[o[k[0]]], t[o[k[0]]]; c = ((b.lo+b.hi)/2-s)@r; e = np.abs(r).T@((b.hi-b.lo)/2+gap); x = a.near_box(c-e, c+e)@r.T+s; x = x[((x > b.lo-gap) & (x < b.hi+gap)).all(1)]; i = np.full(len(x), k[0])
                    if len(x) > 900*len(k): z = rng.random(len(x)) < 900*len(k)/len(x); x, i = x[z], i[z]
                    if len(x): X.append(x); I.append(i); tot += len(x)
                    if tot > 150000: flush()
            flush()
        for i in new: NEW[names[i]] = (dp[i], nr[i], tuple(wh[i]))
        d, s = dp[inv], nr[inv]; W = np.einsum('nij,nj->ni', T[q, :3, :3], wh[inv])+T[q, :3, 3]; better = (d > deep) | ((deep == 0) & (d == 0) & (s < near)); at[better] = W[better]; deep = np.maximum(deep, d); near = np.minimum(near, s)
    return deep, near, at
def save(): t = OUT/f'clash.mem.{os.getpid()}'; t.write_bytes(pickle.dumps({**MEM, **NEW} if len(MEM)+len(NEW) < 400000 else NEW)); t.replace(OUT/'clash.mem')
def main():
    try: MEM.update(pickle.loads((OUT/'clash.mem').read_bytes()))
    except Exception: pass
    M, mi, T, cp, count, opened = load(); u = {}; cid = np.array([u.setdefault(c, len(u)) for c in cp]); say(len(M), 'shapes,', len(mi), 'pieces to test'); lo, hi = boxes(M, mi, T); code = {b: i for i, b in enumerate(sorted({m.mod for m in M}))}; grp = np.array([-1-i if M[k].mod in CROSS else code[M[k].mod] for i, k in enumerate(mi)]) if CROSS else None; P = candidates(lo, hi, cid, NEAR+3, grp=grp); say(len(P), 'pairs near each other')
    P = close(M, mi, T, P, NEAR+3); tol = np.array([m.tol for m in M]); slack = np.maximum(tol[mi[P[:, 0]]], tol[mi[P[:, 1]]]); n = len(P); d, s, at, done = np.zeros(n), np.full(n, 1e9), np.zeros((n, 3)), np.zeros(n, bool)
    _, kp = np.unique(np.sort(mi[P], 1)@np.array([len(M), 1]), return_inverse=True); kp = kp.reshape(-1); K = kp.max()+1; many = np.bincount(kp, minlength=K); _, one = np.unique(kp, return_index=True); deep_ok = slack+np.array([embedded(M[a], M[b]) for a, b in mi[P[one]]])[kp]; say(n, 'really close,', K, 'kinds of pair'); TB = time.time() # the budget is for looking at pairs; reading and finding them comes on top
    okay = {}; late = []
    def go(I):
        cross = np.array([M[a].mod != M[b].mod for a, b in mi[P[I]]], bool); I = np.concatenate([I[cross], I[~cross]]) if len(I) else I
        for part in np.array_split(I, len(I)//5000+1) if len(I) else []:
            if time.time()-TB > BUDGET: late.append(len(part)); continue
            d[part], s[part], at[part] = test(M, mi, T, P[part], NEAR+3); done[part] = True
        save()
    def spread(k): # k of each kind of pair, spread over all of them
        o = np.argsort(kp, kind='stable'); rank = np.empty(n, int); rank[o] = np.arange(n)-np.repeat(np.cumsum(many)-many, many); step = np.maximum(1, many/k)[kp]; return np.floor(rank/step) != np.floor((rank-1)/step)
    go(np.flatnonzero(spread(16))); touch = (d > 0) | (s <= NEAR+slack); hit = d > DEEP+deep_ok; say('first look: %d tested' % done.sum())
    bad = np.bincount(kp[hit], minlength=K); first = {k: i for i, k in zip(np.flatnonzero(hit)[::-1], kp[hit][::-1])}
    for k, i in first.items(): okay[k] = allowed(M[mi[P[i, 0]]], M[mi[P[i, 1]]])
    more = np.array([bad[k] > 0 and not okay[k] for k in range(K)]); go(np.flatnonzero(spread(120) & more[kp] & ~done)); say('second look: %d tested' % done.sum())
    name = lambda i: (M[mi[i]].mod, M[mi[i]].name); place = lambda x, m: '(%d, %d, %d)%s' % (*(x-(0, 0, 0 if m in ('tower', 'transition') else 144386)).round(), ' world' if m in ('tower', 'transition') else '')
    hit = d > DEEP+deep_ok; seen, over, tried, there = {}, collections.defaultdict(list), collections.Counter(), collections.Counter()
    for k in np.flatnonzero(more): i = first[k]; key = tuple(sorted((name(P[i, 0]), name(P[i, 1])))); tried[key] += int((done & (kp == k)).sum()); there[key] += int(many[k])
    for k in np.flatnonzero(hit):
        a, b = P[k]; key = tuple(sorted((name(a), name(b))))
        if key not in seen: seen[key] = allowed(M[mi[a]], M[mi[b]])
        if not seen[key]: over[key].append((d[k], tuple(at[k])))
    # what hangs together
    par = np.arange(len(mi))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    def join(I):
        for a, b in P[I[(d[I] > 0) | (s[I] <= NEAR+slack[I])]]: a, b = find(a), find(b); par[max(a, b)] = min(a, b)
    join(np.flatnonzero(done)); isroot = [i for i in range(len(mi)) if any(fnmatch.fnmatch(M[mi[i]].name, q) for q in ROOT) or CROSS and M[mi[i]].mod not in CROSS]
    for turn in range(9): # whatever does not hang on the machine yet is tried on its likeliest neighbours first
        r = np.array([find(i) for i in range(len(mi))]); roots = {r[i] for i in isroot}; loose = ~np.isin(r, list(roots)); left = np.flatnonzero(~done & (loose[P[:, 0]] | loose[P[:, 1]]) & (r[P[:, 0]] != r[P[:, 1]])); say(int(loose.sum()), 'pieces hang on nothing yet,', len(left), 'pairs left to try')
        if not len(left) or time.time()-TB > BUDGET: break
        td = np.bincount(kp[done], minlength=K); tt = np.bincount(kp[done & ((d > 0) | (s <= NEAR+slack))], minlength=K); like = ((tt+.1)/(td+1))[kp[left]]+rng.random(len(left))*1e-3; pick = np.zeros(len(left), bool); want = 1 if turn < 3 else 3 if turn < 6 else 60
        for side in (0, 1): g = P[left, side]; o = np.lexsort((-like, g)); f = np.r_[True, np.diff(g[o]) > 0]; pos = np.arange(len(o))-np.maximum.accumulate(np.where(f, np.arange(len(o)), 0)); pick[o[(pos < want) & loose[g[o]]]] = True
        I = left[pick]; go(I); join(I)
    r = np.array([find(i) for i in range(len(mi))]); loose = ~np.isin(r, [r[i] for i in isroot]); size = np.bincount(r, minlength=len(mi)); say(int(loose.sum()), 'pieces hang on nothing')
    if late or len(left): open_ = np.flatnonzero(~done & (loose[P[:, 0]] | loose[P[:, 1]])); unsure = np.zeros(len(mi), bool); unsure[P[open_].ravel()] = True; g = np.unique(r[unsure & loose]); n_un = int(np.isin(r, g).sum() if len(g) else 0); loose &= ~np.isin(r, g); say(n_un, 'of them not looked at to the end')
    else: n_un = 0
    lines = collections.defaultdict(list); mid = (lo+hi)/2; fl = collections.defaultdict(list)
    if loose.any() and loose.sum() < 6000 and time.time()-TB < BUDGET+20:
        Q = candidates(lo, hi, cid, 60., loose); Q = close(M, mi, T, Q[r[Q[:, 0]] != r[Q[:, 1]]], 60.); nd = {}
        if len(Q) > 20000: Q = Q[rng.choice(len(Q), 20000, replace=False)]
        if len(Q):
            _, s2, _ = test(M, mi, T, Q, 60.)
            for (a, b), x in zip(Q, s2):
                for i, j in ((a, b), (b, a)):
                    g = r[i]
                    if loose[i] and x < nd.get(g, (60, 0))[0]: nd[g] = (float(x), j)
    else: nd = {}
    for g in np.unique(r[loose]) if loose.any() else []:
        I = np.flatnonzero(r == g); big = I[np.argmax((hi[I]-lo[I]).max(1))]; fl[(name(big), len(I) if len(I) < 9 else 9)].append((big, len(I), nd.get(g)))
    for (nm, _), L in fl.items():
        i, n, nx = L[0]; near = f'; nearest is {M[mi[nx[1]]].mod}.{M[mi[nx[1]]].name}, {nx[0]:.0f} mm away' if nx else '; nothing within 60 mm'
        lines[nm[0]].append((sum(l[1] for l in L)+(100 if n > 50 else 0), f'floating   {len(L)} x {nm[1]}'+(f' with {n-1} pieces that hold to it' if n > 1 else '')+f' at {place(mid[i], nm[0])}'+near))
    tot = collections.Counter()
    for (a, b), L in over.items():
        x, w = max(L)
        for me, he in ((a, b), (b, a)) if a[0] != b[0] else ((a, b),): lines[me[0]].append((x+1000*0, f'{x:5.0f} mm   {me[1]} in {he[0]+"." if he[0] != me[0] else ""}{he[1]}, {len(L)} place{"s" if len(L) > 1 else ""}{f" of {tried[(a, b)]} tried ({there[(a, b)]} such pairs)" if there[(a, b)] > tried[(a, b)] else ""}, deepest at {place(np.array(w), me[0])}')); tot[me[0]] += len(L)
    for m, n, k in opened: lines[m].append((1, f'not closed {n}: {k} open edges'))
    txt = [f'clash.py {time.strftime("%H:%M", time.gmtime())} UTC. {len(mi)} pieces tested, {len(P)} pairs. Overlaps deeper than {DEEP:.0f} mm, floating pieces, open solids. Frame nacelle (tower, transition: world), mm.'+(f' Time was up: {sum(late)} pairs and {n_un} loose pieces are left for the next run.' if late or n_un else '')]
    order = {}
    for b in sorted(set(count)|set(lines), key=lambda b: BUILDERS.index(b) if b in BUILDERS else 99):
        L = lines[b]; f = sorted([l for l in L if l[1].startswith('floating')], reverse=True); o = sorted([l for l in L if not l[1].startswith('floating')], reverse=True); own = 'its own file' if (MOD/b/'closed/parts.json').exists() else 'old parts of cad/ only'
        mix = [x for z in zip(o, f) for x in z]+o[len(f):]+f[len(o):]; order[b] = [x[1] for x in mix]; txt.append(f'\n{b}: {count[b][1]} pieces, {count[b][0]} kinds ({own}); {len(o)} overlaps by kind, {sum(l[0] for l in f) % 100000} pieces floating'); txt += ['  '+x for x in order[b][:25]]
    name = '_'.join(['clash', *sorted(ONLY)]); (OUT/(name+'.txt')).write_text('\n'.join(txt)+'\n'); (OUT/(name+'.json')).write_text(json.dumps(dict(order=order, count=count)))
    if ONLY: return say(name+'.txt written')
    f = HERE/'COUNT.md'; B = list(BUILDERS)
    if not f.exists(): f.write_text('# How many pieces\n\nOne line a version, written by `clash.py`. Pieces are closed solids in their places, copies counted; the number after the stroke is kinds of part. In brackets: still the old parts of `cad/`, the builder\'s own file was not built yet.\n\n| time UTC | all | '+' | '.join(B)+' | overlaps, floating | note |\n|'+'---|'*(len(B)+5)+'\n')
    cell = lambda b: ('%d / %d' if (MOD/b/'closed/parts.json').exists() else '(%d / %d)') % (count[b][1], count[b][0]); row = f'| {time.strftime("%H:%M", time.gmtime())} | {sum(c[1] for c in count.values())} / {sum(c[0] for c in count.values())} | '+' | '.join(cell(b) for b in B)+f' | {len(over)} kinds, {int(loose.sum())} | {" ".join(sys.argv[1:])}{" (not all looked at)" if late or n_un else ""} |\n'
    with f.open('a') as h: h.write(row)
    say(row.strip())
if __name__ == '__main__': main()
