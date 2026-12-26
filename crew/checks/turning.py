"""Does the rotor turn free? The whole turn, not the position drawn: crew/slot python crew/checks/turning.py [show=40] [gap=1]
Every closed solid is cut by planes square to the shaft, one each millimetre; in every plane stand the radii it reaches, from the smallest to the largest, with what is hollow left out.
A part that turns sweeps those radii all the way round, so does (seen from it) a part that stands: where both hold the same radius in the same plane they collide somewhere in the turn.
Turning: hub, spinner, shaft, generator rotor (frames rotor, blade_*, pitch_*). Standing: stator, nose, nacelle with all that is in it. Rollers and cages go round at their own pace and are tested against both.
Left out: blades, tower, transition piece (the blade passes the tower: crew/checks does not know its bending).
What is meant to touch stands in MEANT with its reason and the most it may reach in, mm. Ends with 1 if anything else does. Also prints the narrowest places, and what of the air gap (5068.7 to 5078.7) is not empty.
Limits: facets of round faces count at the radius of their corners; a thing thinner than 1 mm along the shaft can slip between two planes."""
import sys, json, math, time, fnmatch, pathlib, os, collections, concurrent.futures
import numpy as np, numba
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent)); import clash
MOD = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew')))/'mod'; T0 = time.time(); opt = dict(x.split('=') for x in sys.argv[1:] if '=' in x); GAP = float(opt.get('gap', 1)); SHOW = int(opt.get('show', 40)); TOL = .3
MODS = 'hub bearing genrotor stator yaw electrical cooling deck cover'.split(); c6, s6 = np.cos(np.radians(6)), np.sin(np.radians(6)); HUB = np.array([-12031.3, 0, 150000.]); AX = np.array([[c6, 0, -s6], [0, 1, 0], [s6, 0, c6]])      # world to (along the shaft, port, up)
MEANT = [  # turning, standing, reach in mm, why
 ('*_seal_lip', 'bearing.*', 1.2, 'rubber lips run on their sleeves'), ('bearing.*', '*_vring', 1.5, 'lip of a V-ring runs on the face beside it'), ('*earth_track', '*earth_brush', .6, 'carbon brush on its track'),
 ('bearing.slip_power_ring', 'bearing.brush_carbon', .6, 'carbon brush on its ring'), ('bearing.slip_signal_*', 'bearing.signal_brush', 3., 'wire brushes in the grooves of the signal rings'),
 ('*', 'stator.seal_brush', 4., 'bristles of the brush seal'), ('*', 'cover.*brush*', 40., 'bristles of the brush strip between drum and cover'), ('bearing.*', 'bearing.grease_bead', 9., 'grease between turning and standing parts'), ('bearing.grease*', 'bearing.*', 9., 'grease between turning and standing parts'),
 ('bearing.srb_roller', 'bearing.srb_*', .5, 'rollers run on the rings'), ('bearing.carb_roller', 'bearing.carb_*', .5, 'rollers run on the rings'), ('bearing.*', 'bearing.slip_bearing', 12.5, 'its inner ring turns, its outer ring stands; drawn as one part')]
def group(f): return 1 if f == 'rotor' or f.startswith(('blade', 'pitch')) else 2 if f.startswith('cage') else 0
@numba.njit(cache=True, nogil=True)
def curved(V, R, F):
    """facets of a round face about the shaft: a neighbour across an edge is turned by 0.1 to 13 degrees and all corners of both lie at the radius their place along the shaft gives"""
    n = len(F); N = np.zeros((n, 3)); o = np.zeros(n, np.bool_)
    for i in range(n):
        a, b, c = V[F[i, 0]], V[F[i, 1]], V[F[i, 2]]; u, v = b-a, c-a; w = np.array([u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]); l = np.sqrt((w*w).sum()); N[i] = w/max(l, 1e-12)
    E = np.empty((3*n, 3), np.int64)
    for i in range(n):
        for k in range(3): p, q = F[i, k], F[i, (k+1) % 3]; E[3*i+k, 0] = min(p, q)*np.int64(len(V))+max(p, q); E[3*i+k, 1] = i; E[3*i+k, 2] = F[i, (k+2) % 3]
    s = np.argsort(E[:, 0])
    for x in range(len(s)-1):
        p, q = s[x], s[x+1]
        if E[p, 0] != E[q, 0]: continue
        i, j = E[p, 1], E[q, 1]; d = N[i, 0]*N[j, 0]+N[i, 1]*N[j, 1]+N[i, 2]*N[j, 2]
        if .974 < d < 1-1.5e-6: o[i] = True; o[j] = True
    for i in range(n):
        if o[i]:                                      # its own normal has to look towards or away from the shaft
            c = (V[F[i, 0]]+V[F[i, 1]]+V[F[i, 2]])/3; h = np.sqrt(c[1]**2+c[2]**2); t = np.sqrt(max(0., 1-N[i, 0]**2))
            if t < .05 or abs(N[i, 1]*c[1]+N[i, 2]*c[2])/max(h, 1e-9) < .985*t: o[i] = False
    return o
@numba.njit(cache=True, nogil=True)
def planes(V, R, F, O, k0, k1, H, keep):
    """for the planes s = k+.37, k0 <= k < k1: radii each holds: list of (k, from, to). keep[k-k0]: planes wanted"""
    m = k1-k0; cnt = np.zeros(m+1, np.int64); pos = np.zeros(m+1, np.int64); st = np.zeros(m+1, np.int64); S = np.zeros((1, 6))
    for q in range(2):
        for i in range(len(F)):
            a, b, c = V[F[i, 0], 0], V[F[i, 1], 0], V[F[i, 2], 0]; lo, hi = min(a, b, c), max(a, b, c)
            for k in range(max(k0, int(np.ceil(lo-.37))), min(k1, int(np.floor(hi-.37))+1)):
                s = k+.37
                if not keep[k-k0] or not (lo < s < hi): continue
                if q == 0: cnt[k-k0+1] += 1; continue
                n = 0; P = np.empty((3, 2)); Q = np.empty(3)
                for e in range(3):
                    u, v = F[i, e], F[i, (e+1) % 3]; x, y = V[u, 0], V[v, 0]
                    if (x < s) != (y < s): t = (s-x)/(y-x); P[n, 0] = V[u, 1]+t*(V[v, 1]-V[u, 1]); P[n, 1] = V[u, 2]+t*(V[v, 2]-V[u, 2]); Q[n] = R[u]+t*(R[v]-R[u]); n += 1
                w = pos[k-k0]; pos[k-k0] += 1
                if n < 2: S[w] = 0; continue
                S[w, 0:2] = P[0]; S[w, 2:4] = P[1]
                if O[i]: S[w, 4] = min(Q[0], Q[1]); S[w, 5] = max(Q[0], Q[1])
                else:
                    d = P[1]-P[0]; l = d[0]**2+d[1]**2; t = 0. if l < 1e-12 else min(1., max(0., -(P[0, 0]*d[0]+P[0, 1]*d[1])/l)); z = P[0]+t*d; S[w, 4] = np.sqrt(z[0]**2+z[1]**2); S[w, 5] = np.sqrt(max(P[0, 0]**2+P[0, 1]**2, P[1, 0]**2+P[1, 1]**2))
        if q == 0:
            st = np.cumsum(cnt); pos = st[:-1].copy(); S = np.zeros((st[-1], 6))
    out = []
    for k in range(m):
        A = S[st[k]:st[k+1]]
        if not len(A): continue
        A = A[np.argsort(A[:, 4])]; lo, hi = A[0, 4], A[0, 5]
        for i in range(1, len(A)+1):
            if i < len(A) and A[i, 4] <= hi+.01: hi = max(hi, A[i, 5]); continue
            if i < len(A):                            # between two rings of edges: full or hollow? a circle there meets no edge, so one point tells: how often does the way outwards from it cross an edge
                r = (hi+A[i, 4])/2; y, z = r*.8191520442889918, r*.5735764363510461; w = 0
                for j in range(len(A)):
                    y0, z0, y1, z1 = A[j, 0], A[j, 1], A[j, 2], A[j, 3]
                    if (z0 > z) != (z1 > z) and y0+(z-z0)/(z1-z0)*(y1-y0) > y: w += 1
                if w % 2: hi = max(hi, A[i, 5]); continue
            out.append((float(k+k0), lo, hi))
            if i < len(A): lo, hi = A[i, 4], A[i, 5]
    return out
B = []; S0 = -6000; N = 16000; REACH = np.zeros(N+1)      # (group, name, s from, to, r from, to, V, R, F); REACH: how far out something turns in each plane
LIST = [(m, q) for m in MODS for q in json.loads((MOD/m/'closed/parts.json').read_text())]; frs = lambda q: q['frame'] if isinstance(q['frame'], list) else [q['frame']]
LIST.sort(key=lambda x: not any(group(f) for f in frs(x[1])))      # what turns first
for m, q in LIST:
        z = np.load(MOD/m/'closed'/(q['name']+'.npz')); V, F = z['V'].astype(float)*1000, z['F'].astype(np.int64); seen = set(); fr = q['frame'] if isinstance(q['frame'], list) else [q['frame']]*len(q['matrices']); bodies = None; z_ = {'box': np.array([[x, y, w] for x in (V[:, 0].min(), V[:, 0].max()) for y in (V[:, 1].min(), V[:, 1].max()) for w in (V[:, 2].min(), V[:, 2].max())])}
        for A, f in zip(q['matrices'], fr):
            A = np.array(A, float).reshape(-1, 4)[:3].copy(); A[:, 3] *= 1000; A[:, 3] -= HUB; A = AX@A; W = A[1:].T@A[1:]; W[3] /= 1000; W[:, 3] /= 1000; key = (group(f), tuple(np.round(A[0], 3)), tuple(np.round(W.ravel(), 3)))
            if key in seen: continue                  # the same part at another angle holds the same radii
            seen.add(key)
            if not group(f):                          # what stands far from everything that turns is not cut at all
                c = z_['box']@A[:, :3].T+A[:, 3]; lo, hi = c.min(0), c.max(0); near = math.hypot(*np.maximum(0, np.maximum(lo[1:], -hi[1:])).tolist()); i, j = max(0, int(lo[0])-S0-2), min(N, int(hi[0])-S0+3)
                if j <= i or REACH[i:j].max() < near-GAP: continue
            if bodies is None: bodies = clash.bodies(V, F, q['solids'])
            for v, t in bodies:
                v = v@A[:, :3].T+A[:, 3]; r = np.hypot(v[:, 1], v[:, 2])
                B.append((group(f), f'{m}.{q["name"]}', v[:, 0].min(), v[:, 0].max(), 0., r.max(), v, r, t))
                if group(f): i, j = max(0, int(v[:, 0].min())-S0-2), min(N, int(v[:, 0].max())-S0+3); REACH[i:max(i, j)] = np.maximum(REACH[i:max(i, j)], r.max())
print(f'{time.time()-T0:.0f} s, {len(B)} different bodies', flush=True)
top = np.zeros((3, N))                                # which planes are of interest: somebody of another group reaches there
for g, n, a, b, _, r, *_x in B: i, j = max(0, int(a)-S0-2), min(N, int(b)-S0+3); top[g, i:j] = np.maximum(top[g, i:j], r) if j > i else 0
ROW = [[], [], []]; NAME = []
def rings(x):
    g, n, a, b, _, r, V, R, F = x; k0, k1 = max(S0, int(np.floor(a))), min(S0+N, int(np.ceil(b))+1)
    if k1 <= k0 or g != 1 and b < 2000: return []
    keep = (OTHER[g][k0-S0:k1-S0] > 0)
    return planes(V, R, F, curved(V, R, F), k0, k1, 0., keep) if keep.any() else []
OTHER = [np.delete(top, g, 0).max(0) for g in range(3)]; rings(B[0])
with concurrent.futures.ThreadPoolExecutor(int(os.environ.get('FARM_CPUS', 0)) or min(8, os.cpu_count())) as pool:
    for x, L in zip(B, pool.map(rings, B, chunksize=16)):
        if L: ROW[x[0]].append(np.column_stack([np.array(L), np.full(len(L), len(NAME))])); NAME.append(x[1])
ROW = [np.concatenate(x) if x else np.zeros((0, 4)) for x in ROW]; ROW = [x[np.lexsort((x[:, 1], x[:, 0]))] for x in ROW]; print(f'{time.time()-T0:.0f} s, {sum(map(len, ROW))} rings', flush=True)
@numba.njit(cache=True)
def pairs(A, Q, gap):
    out = []; j0 = 0
    for i in range(len(A)):
        while j0 < len(Q) and Q[j0, 0] < A[i, 0]: j0 += 1
        j = j0
        while j < len(Q) and Q[j, 0] == A[i, 0] and Q[j, 1] < A[i, 2]+gap:
            d = min(A[i, 2], Q[j, 2])-max(A[i, 1], Q[j, 1])
            if d > -gap: out.append((A[i, 3], Q[j, 3], A[i, 0], d, max(A[i, 1], Q[j, 1])))
            j += 1
    return out
hits = {}
for a, b in ((1, 0), (2, 0), (1, 2)):
    for i, j, s, d, r in pairs(ROW[a], ROW[b], GAP):
        k = (NAME[int(i)], NAME[int(j)])
        if k not in hits or d > hits[k][0]: hits[k] = (d, s, r)
def meant(a, b): return max([q[2] for q in MEANT if fnmatch.fnmatch(a, q[0]) and fnmatch.fnmatch(b, q[1]) or fnmatch.fnmatch(b, q[0]) and fnmatch.fnmatch(a, q[1])], default=0.)
bad = sorted(((d, a, b, s, r) for (a, b), (d, s, r) in hits.items() if d > max(TOL, meant(a, b))), reverse=True); ok = sorted((d, a, b, s, r) for (a, b), (d, s, r) in hits.items() if d <= max(TOL, meant(a, b)))
for d, a, b, s, r in bad[:SHOW]: print(f'COLLISION {a} with {b}: {d:.1f} mm at s {s:.0f}, r {r:.0f}')
g0, g1 = 4405.2, 6574.8; gap = collections.Counter(NAME[int(x[3])] for R_ in ROW for x in R_ if g0 < x[0] < g1 and x[2] > 5068.7+TOL and x[1] < 5078.7-TOL)
for n, c in gap.items(): print('IN THE AIR GAP', n, c)
print('closest that is not meant to touch:', ', '.join(f'{a} / {b} {-d:.2f} mm (s {s:.0f}, r {r:.0f})' for d, a, b, s, r in sorted(ok, reverse=True) if not meant(a, b))[:1500] or f'nothing nearer than {GAP:g} mm')
print('meant to touch:', len([1 for q in ok if meant(q[1], q[2]) and q[0] > 0]), 'kinds'); print(f'{time.time()-T0:.0f} s; collisions {len(bad)}, parts in the air gap {len(gap)}'); sys.exit(bool(bad or gap))
