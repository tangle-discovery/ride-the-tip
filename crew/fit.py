"""Does every piece fit? The whole machine, every joint, by exact cutting: crew/slot python crew/fit.py [all | about=yaw | yaw,deck] [JOBS=2] [show=40]
  all        everything with everything; the only run that proves the machine
  about=yaw  one module with itself and with all its neighbours; the pieces of others count as held. This is what the owner of a module works with
Takes the closed solids of all modules (CREW_DIR/mod/*/closed) and cuts every piece with every neighbour whose box it meets (manifold3d, a kernel that is not the one that drew them).
  overlap   two solids share volume V; its thickness is t = 2 V / A, A the surface of the shared body. Told from THIN mm on, over what the facets of round faces are off.
            Cut in blocks where bodies have many triangles, but measured on the whole of each shared body: before 25 December every block was measured by itself, so a thick overlap could
            fall into thin slices and slip under the bar. Every `0 faults` before that is by this older, kinder test. `python crew/fit.py selftest` holds the program against four that had slipped and one true gap.
  below the bar   shared bodies under the bar are told, the largest volumes first, and are not counted as faults: 2 V / A calls a cube of 3 mm 1 mm thick and a round bar half its diameter.
  floating  what does not hang, through pieces that touch (gap up to NEAR mm), on what stands on the sea bed.
Overlaps that are meant stand in crew/fits/<module>.json: [{"a","b" (module.part, globs), "kind" (one of KINDS), "deep" (largest allowed thickness, mm), "why"}]. Everything else is a fault.
Writes CREW_DIR/fit.json (or fit_yaw.json), prints a summary and the worst; ends with 1 if there is a fault. Pieces in the same position to each other are cut once; answers are kept in CREW_DIR/fit.store/.
What it cannot see: an overlap thinner than THIN; two pieces closer than NEAR count as touching, whether or not a screw joins them."""
import os, sys, re, json, time, pathlib, fnmatch, collections, hashlib, pickle, multiprocessing as mp
os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np, manifold3d as m3, numba
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); OUT = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))); MOD = OUT/'mod'
THIN, NEAR = 1.0, 3.0; ENGINE = 'c2'
GRIP = 1.5                                                    # mm: a bolt holds what its shank, head, washer or nut comes this close to
KINDS = ('press', 'thread', 'weld', 'one casting', 'laminated', 'glued', 'moulded in', 'soft', 'grown', 'wound')   # reasons two solids may share space in a real machine
SEABED = -30000.                                         # what reaches down to it stands on it: the pile and the stones
import near
import clash                                              # its reader of files, its splitting into bodies, its broad search
T0 = time.time(); say = lambda *a: print(f'{time.time()-T0:5.0f} s', *a, flush=True)
def shape(V, F): return hashlib.md5(np.round(V, 2).tobytes()+F.tobytes()).digest()[:10]
def bar_of(p, q): return THIN+.5*(p.tol+q.tol if max(p.tol, q.tol) > .5 else .3)            # from which thickness on it is told: what the facets of both may be off comes on top
class Body:
    __slots__ = ('name', 'mod', 'V', 'F', 'lo', 'hi', 'sha', 'm', 'tol', 't', 'tree')
    def __init__(s, name, mod, V, F, tree=None, sha=None): s.tree = tree; s.name, s.mod, s.V, s.F = name, mod, V, F; s.lo, s.hi = V.min(0), V.max(0); s.m = s.t = None; d = float((s.hi-s.lo).max()); s.tol = 2.5 if d > 5000 else 2. if d > 300 else .5; s.sha = sha or shape(V, F)
    def solid(s):
        if s.m is None:
            try: s.m = m3.Manifold(m3.Mesh64(vert_properties=np.ascontiguousarray(s.V, np.float64), tri_verts=np.ascontiguousarray(s.F, np.uint64)))
            except m3.ManifoldError: s.m = False
        return s.m
B = []; BOX = [None, None]
KEPT = {}                                               # per module, what was read before: one file, because five thousand small ones take most of a minute
def read(f, r, mod):
    if mod not in KEPT:
        try: KEPT[mod] = pickle.loads((OUT/'fit.trees'/f'{mod}.pkl').read_bytes())
        except Exception: KEPT[mod] = {}
    st = f.stat(); st = (st.st_mtime_ns, st.st_size, r['solids']); q = KEPT[mod].get(r['name'])
    if not q or q[0] != st: q = KEPT[mod][r['name']] = (st, [(V, F, near.prepare(V, F), shape(V, F)) for V, F in split(f, r)]); NEW.add(mod)
    USED[mod].add(r['name']); return [Body(r['name'], mod, *b) for b in q[1]]
NEW, USED = set(), collections.defaultdict(set)
def keep(mods):
    """as soon as a module is read, so that a run that is stopped has not read for nothing. base has parts of several modules: written at the end"""
    for m in [m for m in mods if m in KEPT]:
        if m in NEW or set(KEPT[m])-USED[m]: q = OUT/'fit.trees'; q.mkdir(exist_ok=True); t = q/f'{m}.{os.getpid()}'; t.write_bytes(pickle.dumps({k: v for k, v in KEPT[m].items() if k in USED[m]}, 5)); os.replace(t, q/f'{m}.pkl'); NEW.discard(m)
def split(f, r):
    z = np.load(f); V, F = z['V'].astype(float)*1000, z['F'].astype(np.int64); return clash.bodies(V, F, r['solids'])
def load(only=None):
    gone = {n for b in clash.BUILDERS if (MOD/b/'closed/parts.json').exists() for n in clash.replaces(b)}; mi, T, who = [], [], []
    for d in sorted(MOD.iterdir()):
        f = d/'closed/parts.json'
        if not f.exists(): continue
        for r in json.loads(f.read_text()):
            if d.name == 'base' and r['name'] in gone: continue
            mod = r['group'] if d.name == 'base' else d.name
            if only and mod not in only: continue
            A = np.array(r['matrices'], float); A[:, :3, 3] *= 1000
            for b in read(d/'closed'/(r['name']+'.npz'), r, mod): B.append(b); mi += [len(B)-1]*len(A); T.append(A); who += [f'{mod}.{r["name"]}#{c}' for c in range(len(A))]
        if d.name != 'base': keep([d.name])
    keep(list(KEPT)); KEPT.clear(); return np.array(mi), np.concatenate(T), who
@numba.njit(cache=True)
def _sweep(lo, hi, name, st, ids, C, D, mine, out):
    """boxes that touch: every box lies in all the cells of a grid it covers; a pair counts in the cell that holds the lowest corner of what the two have in common"""
    k = 0
    for c in range(len(st)-1):
        x = name[c]//(D[1]*D[2]); y = (name[c]//D[2]) % D[1]; z = name[c] % D[2]
        for a in range(st[c], st[c+1]):
            i = ids[a]
            for b in range(a+1, st[c+1]):
                j = ids[b]
                if not (mine[i] or mine[j]): continue
                l0, l1, l2 = max(lo[i, 0], lo[j, 0]), max(lo[i, 1], lo[j, 1]), max(lo[i, 2], lo[j, 2])
                if l0 > min(hi[i, 0], hi[j, 0]) or l1 > min(hi[i, 1], hi[j, 1]) or l2 > min(hi[i, 2], hi[j, 2]): continue
                if int(l0//C) != x or int(l1//C) != y or int(l2//C) != z: continue
                if k < len(out): out[k, 0] = i; out[k, 1] = j
                k += 1
    return k
@numba.njit(cache=True)
def _cells(lo, hi, C, D, cell, ids):
    """(cell, box) for every cell a box covers"""
    k = 0
    for i in range(len(lo)):
        for x in range(int(lo[i, 0]//C), int(hi[i, 0]//C)+1):
            for y in range(int(lo[i, 1]//C), int(hi[i, 1]//C)+1):
                for z in range(int(lo[i, 2]//C), int(hi[i, 2]//C)+1):
                    if len(ids): cell[k] = (x*D[1]+y)*D[2]+z; ids[k] = i
                    k += 1
    return k
def _grid(lo, hi, C, mine):
    o = lo.min(0)-1; lo, hi = lo-o, hi-o; D = (hi.max(0)//C).astype(np.int64)+1; z = np.zeros(0, np.int64); n = _cells(lo, hi, C, D, z, z); cell, ids = np.zeros(n, np.int64), np.zeros(n, np.int64); _cells(lo, hi, C, D, cell, ids); q = np.argsort(cell, kind='stable'); cell, ids = cell[q], ids[q]
    st = np.flatnonzero(np.r_[True, cell[1:] != cell[:-1], True]); name = cell[st[:-1]]; out = np.zeros((0, 2), np.int32); k = _sweep(lo, hi, name, st, ids, C, D, mine, out); out = np.zeros((k, 2), np.int32); _sweep(lo, hi, name, st, ids, C, D, mine, out); return out
@numba.njit(cache=True)
def _big(lo, hi, I, big, mine, out):
    k = 0
    for i in I:
        for j in range(len(lo)):
            if (big[j] and j <= i) or not (mine[i] or mine[j]): continue
            if lo[i, 0] <= hi[j, 0] and lo[j, 0] <= hi[i, 0] and lo[i, 1] <= hi[j, 1] and lo[j, 1] <= hi[i, 1] and lo[i, 2] <= hi[j, 2] and lo[j, 2] <= hi[i, 2]:
                if k < len(out): out[k, 0] = i; out[k, 1] = j
                k += 1
    return k
def neighbours(lo, hi, gap, mine):
    lo, hi = lo-gap/2, hi+gap/2; big = (hi-lo).max(1) > 2500; s = np.flatnonzero(~big); P = s[_grid(lo[s], hi[s], 350., mine[s])]; I = np.flatnonzero(big); out = np.zeros((0, 2), np.int64)
    k = _big(lo, hi, I, big, mine, out); out = np.zeros((k, 2), np.int64); _big(lo, hi, I, big, mine, out); return np.concatenate([P, out])
@numba.njit(cache=True)
def _boxes(c, h, mi, T):
    n = len(mi); lo = np.empty((n, 3)); hi = np.empty((n, 3))
    for q in range(n):
        for a in range(3):
            m = T[q, a, 3]; e = 0.
            for b in range(3): m += T[q, a, b]*c[mi[q], b]; e += abs(T[q, a, b])*h[mi[q], b]
            lo[q, a] = m-e; hi[q, a] = m+e
    return lo, hi
def rel(a, b): R = np.einsum('nji,njk->nik', a[:, :3, :3], b[:, :3, :3]); t = np.einsum('nji,nj->ni', a[:, :3, :3], b[:, :3, 3]-a[:, :3, 3]); return R, t
def meet(i, j, R, t):
    """boxes of j in the frame of i and the other way round: which of the pairs can touch at all"""
    c, h = BOX
    d = np.einsum('nij,nj->ni', R, c[j])+t; k = (np.abs(d-c[i]) <= h[i]+np.einsum('nij,nj->ni', np.abs(R), h[j])).all(1)
    e = np.einsum('nji,nj->ni', R, c[i]-t); return k & (np.abs(e-c[j]) <= h[j]+np.einsum('nji,nj->ni', np.abs(R), h[i])).all(1)
def tiles(b):
    """a body with many triangles, cut into closed blocks of few: (boxes, blocks). Only blocks that meet are cut with each other"""
    if b.t is None:
        out = []; todo = [(b.solid(), 0)]
        while todo:
            s, d = todo.pop(); n = s.num_tri()
            if n == 0: continue
            bb = np.array(s.bounding_box())
            if n > 260 and d < 14:
                e = bb[3:]-bb[:3]; x = int(np.argmax(e)); M = s.to_mesh64(); c = float(np.median(np.asarray(M.vert_properties)[:, x])); c = min(max(c, bb[x]+.2*e[x]), bb[x]+.8*e[x])+.0137; v = [0., 0., 0.]; v[x] = 1.; p, q = s.split_by_plane(v, c)
                if max(p.num_tri(), q.num_tri()) < n: todo += [(p, d+1), (q, d+1)]; continue
            out.append((bb, s))
        b.t = (np.array([o[0] for o in out]).reshape(-1, 6), [o[1] for o in out])
    return b.t
def measure(s, best, V, pl):
    """what two bodies share, taken as a whole, each separate piece of it by itself: (thickness of the thickest, volume of all, its place, volume of the largest piece, the shortest side of that piece's box).
    best is what the blocks gave: never less than that, so that nothing found before is lost"""
    big = side = W = 0.
    for q in s.decompose():
        v = q.volume()
        if v < 1e-3: continue
        W += v; z = 2*v/max(q.surface_area(), 1e-9); bb = q.bounding_box()
        if z > best: best = z; pl = tuple(round((bb[w]+bb[w+3])/2, 1) for w in range(3))
        if v > big: big = v; side = min(bb[w+3]-bb[w] for w in range(3))
    if abs(W-V) > .02*V+1.: raise ValueError(f'the blocks share {V:.1f} mm3, the whole {W:.1f}')
    return best, V, pl, big, side
def cut(job):
    """one position of two bodies: (thickness, volume, place in the frame of the first) of what they share; or the gap between them"""
    k, i, j, M, gap = job
    try:
        a, b = B[i], B[j]
        if not a.solid() or not b.solid(): return k, None
        (Ab, At), (Bb, Bt) = tiles(a), tiles(b); R, t = M[:, :3], M[:, 3]; g = NEAR+.5 if gap else 0.
        c = (Bb[:, :3]+Bb[:, 3:])/2@R.T+t; h = (Bb[:, 3:]-Bb[:, :3])/2@np.abs(R).T; lo, hi = c-h-g, c+h+g
        X = (Ab[None, :, :3] <= hi[:, None]).all(2) & (Ab[None, :, 3:] >= lo[:, None]).all(2); best, V, pl = 0., 0., (0, 0, 0); near = 1e9
        c = (Ab[:, :3]+Ab[:, 3:])/2; h = (Ab[:, 3:]-Ab[:, :3])/2; c = (c-t)@R; h = h@np.abs(R); X &= ((c-h-g)[None] <= Bb[:, None, 3:]).all(2) & ((c+h+g)[None] >= Bb[:, None, :3]).all(2)
        for y in np.flatnonzero(X.any(1)):
            q = Bt[y].transform(M)
            for x in np.flatnonzero(X[y]):
                if gap:
                    near = min(near, float(At[x].min_gap(q, NEAR+1.)))
                    if near <= NEAR: return k, near
                    continue
                s = At[x] ^ q
                if s.is_empty(): continue
                v = s.volume()
                if v < 1e-3: continue
                V += v; z = 2*v/max(s.surface_area(), 1e-9)
                if z > best: bb = s.bounding_box(); best = z; pl = tuple(round((bb[w]+bb[w+3])/2, 1) for w in range(3))
        if gap: return k, near
        return k, (0., 0., (0, 0, 0), 0., 0.) if V <= 0 else measure(a.solid() ^ b.solid().transform(M) if len(At) > 1 or len(Bt) > 1 else s, best, V, pl)
    except Exception as e: return k, None
def jobs_run(jobs, n):
    jobs.sort(key=lambda q: (q[1], q[2])); out = {}
    with mp.get_context('fork').Pool(n, maxtasksperchild=None) as p:
        t = time.time()
        for c, (k, r) in enumerate(p.imap_unordered(cut, jobs, chunksize=100)):
            out[k] = r
            if time.time()-t > 30: t = time.time(); say(c, 'of', len(jobs))
    return out
def selftest(tell=True):
    """four real overlaps of 24 December that the measure in blocks let slip (crew/fits/selftest.npz, bodies as they were drawn then), one real gap of 0.2 mm, and two crossed wires of 5 mm, 4 mm through each other: is the program still able to see?"""
    z = np.load(HERE/'fits/selftest.npz'); T = [(a, b, w, *(Body(x, 'test', z[f'V{n}{s}'].astype(float), z[f'F{n}{s}'].astype(np.int64), 0) for x, s in ((a, 'a'), (b, 'b'))), z[f'M{n}']) for n, (a, b, w) in enumerate(json.loads(str(z['what'])))]
    def wire(): m = m3.Manifold.cylinder(40., 2.5, 2.5, 48, True).refine_to_length(3.).to_mesh64(); return Body('wire', 'test', np.asarray(m.vert_properties)[:, :3].astype(float), np.asarray(m.tri_verts).astype(np.int64), 0)
    T.append(('wire', 'crossed wire', None, wire(), wire(), np.array([[1., 0, 0, 1.], [0, 0, -1, 0], [0, 1, 0, 0]]))); bad = []; was = B[:]
    for a, b, want, p, q, M in T:
        B[:] = [p, q]; _, r = cut((0, 0, 1, M, False)); bar = bar_of(p, q); n = [len(tiles(x)[1]) for x in (p, q)]
        ok = r is not None and (r[0] >= bar if want is None else r[1] == 0 if want == 0 else r[0] >= bar and abs(r[0]-want) < .01) and max(n) > 1
        if not ok: bad.append(f'{a} | {b}')
        if tell: print(f"  {'ok   ' if ok else 'WRONG'} {a} | {b}: {'no answer' if r is None else f'{r[0]:.2f} mm, {r[1]:.1f} mm3'}, bar {bar:.2f}, {n[0]} and {n[1]} blocks; {'has to be clean' if want == 0 else 'has to be found'}")
    B[:] = was; return bad
def main():
    if (q := selftest('selftest' in sys.argv)): say('NOT PASSED: the test of the test itself fails, nothing is judged:', *q); sys.exit(5)
    if 'selftest' in sys.argv: say('self test passed'); sys.exit(0)
    a = [x for x in sys.argv[1:] if '=' not in x]; opt = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x); n = int(opt.get('JOBS', 2)); about = set(filter(None, opt.get('about', '').split(','))); only = None if about or not a or a[0] == 'all' else set(a[0].split(',')); tag = '_'.join(sorted(about or only or [])); numba.set_num_threads(n)
    import fcntl; OUT.mkdir(parents=True, exist_ok=True); gate = None; told = False
    while gate is None:                                   # two at a time on one computer: each holds the machine in memory
        for z in range(int(os.environ.get('FIT_GATES', 2))):
            g = open(OUT/f'fit.gate{z}', 'a')
            try: fcntl.flock(g, fcntl.LOCK_EX | fcntl.LOCK_NB); gate = g; break
            except OSError: g.close()
        if gate is None:
            if not told: say('waiting: other tests are running'); told = True
            time.sleep(2)
    try: mi, T, who = load(only)
    except FileNotFoundError as e: say('a module was swapped for a new build while it was read, run again:', e.filename); sys.exit(3)
    has = lambda m: (MOD/m/'closed/parts.json').exists() and json.loads((MOD/m/'closed/parts.json').read_text()); there = {m for m in clash.BUILDERS if has(m)}      # its own drawing: base also holds pieces of group hub
    need = set(about) | set(only or ()) | (set() if only else set(clash.BUILDERS)); gone = sorted(need-there); undrawn = {}
    for m in sorted(need): q = MOD/m/'closed/sum.json'; undrawn.update({f'{m}.{x[0]}': x[1] for x in (json.loads(q.read_text())['bad'] if q.exists() else [])})
    if gone and (not about or set(gone) & set(about)): say('NOT TESTED: no solids of', *gone, '- a machine with a part missing is never right'); sys.exit(4)
    if gone: say('PARTIAL: no solids of', *gone, '- joints with them are not tested, and what hangs on them counts as floating; this run can never pass')
    if undrawn: say(len(undrawn), 'kinds could not be drawn, each counts as a fault:', *[f'{k} ({w[:60]})' for k, w in list(undrawn.items())[:12]])
    l, h = np.array([b.lo for b in B]), np.array([b.hi for b in B]); lo, hi = _boxes((l+h)/2, (h-l)/2, mi, T); BOX[:] = [(l+h)/2, (h-l)/2+NEAR/2+.1]; name = np.array([f'{b.mod}.{b.name}' for b in B]); say(len(mi), 'pieces,', len(B), 'bodies')
    mine = np.array([not about or b.mod in about for b in B])[mi]; P = neighbours(lo, hi, NEAR, mine if about else np.ones(len(mi), bool)); say(len(P), 'pairs of boxes'); i, j = P[:, 0], P[:, 1]; s = mi[i] > mi[j]; i, j = np.where(s, j, i), np.where(s, i, j); keep = []; keys = []
    for c in np.array_split(np.arange(len(i)), max(1, len(i)//400000)):
        R, t = rel(T[i[c]], T[j[c]]); k = meet(mi[i[c]], mi[j[c]], R, t); keep.append(c[k]); keys.append(np.concatenate([mi[i[c]][k, None], mi[j[c]][k, None], np.round(R[k].reshape(-1, 9)*2e4), np.round(t[k]*10)], 1))
    c = np.concatenate(keep); i, j = i[c], j[c]; K = np.concatenate(keys); H = (K.astype(np.int64)*np.random.default_rng(7).integers(1, 2**62, 14)).sum(1); _, first, inv = np.unique(H, return_index=True, return_inverse=True); inv = inv.ravel(); U = K[first]; say(len(i), 'pairs of neighbours,', len(U), 'different positions')
    R, t = rel(T[i[first]], T[j[first]]); M = np.concatenate([R, t[:, :, None]], 2); sid = [B[int(u[0])].sha+B[int(u[1])].sha+u[2:].astype(np.int32).tobytes() for u in U]
    want = set(sid); store = {}; fs = OUT/'fit.store'; fs.mkdir(exist_ok=True)
    for q in fs.glob('*.pkl'):
        try: store.update({k: v for k, v in pickle.loads(q.read_bytes()).items() if k[0] in want})
        except Exception: pass
    # first how far apart (near.py: exact, compiled); only what touches or lies one in the other is cut
    new = np.array([x for x in range(len(U)) if (sid[x], 'd') not in store], np.int64); say(len(new), 'distances to measure, known', len(U)-len(new)); W = near.Set([b.tree for b in B]) if len(new) else None
    for c in np.array_split(new, max(1, len(new)//100000)) if len(new) else ():
        d, q = W.ask(U[c, 0], U[c, 1], R[c], t[c], NEAR+.5); [store.__setitem__((sid[x], 'd'), -1. if z else float(y)) for x, y, z in zip(c.tolist(), d, q)]
    del W; D = np.array([store[(sid[x], 'd')] for x in range(len(U))]); touch = np.flatnonzero(D < .02); say(len(touch), 'touch'); old = 0      # ENGINE marks the answers of this way of measuring. Of older ones only `they share nothing` still holds
    for x in touch.tolist():
        q = store.get((sid[x], 'c'))
        if (sid[x], ENGINE) not in store and q:
            if q[1] <= 0: store[(sid[x], ENGINE)] = (*q[:3], 0., 0.)
            else: old += 1
    new = [x for x in touch.tolist() if (sid[x], ENGINE) not in store]; say(len(new), 'to cut, known', len(touch)-len(new), f'; {old} of them had an answer of the older, kinder way of measuring')
    J = [(x, int(U[x, 0]), int(U[x, 1]), M[x], False) for x in new]; none = {}
    for x, r in (jobs_run(J, n) if J else {}).items(): (none if r is None else store)[(sid[x], ENGINE)] = r
    q = fs/f'{os.getpid()}.tmp'; q.write_bytes(pickle.dumps(store, 4)); os.replace(q, fs/f'{tag or "all"}.pkl'); C = {x: store.get((sid[x], ENGINE)) for x in touch.tolist()}
    un = [x for x in C if C[x] is None]; bad = {b for x in un for b in (int(U[x, 0]), int(U[x, 1])) if not B[b].solid()}
    # ---- floating
    par = np.arange(len(mi))
    def root(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    hit = D <= NEAR
    for x, y in zip(i[hit[inv]], j[hit[inv]]): x, y = root(x), root(y); par[max(x, y)] = min(x, y)
    ro = np.array([root(x) for x in range(len(mi))]); base = {ro[x] for x in range(len(mi)) if lo[x, 2] <= SEABED+10 or (about and not mine[x])} or {collections.Counter(ro.tolist()).most_common(1)[0][0]}
    fl = collections.defaultdict(list); [fl[ro[x]].append(x) for x in range(len(mi)) if ro[x] not in base]
    groups = collections.defaultdict(lambda: [0, 0, None, None])
    for g, X in fl.items(): g_ = max(X, key=lambda x: np.prod(hi[x]-lo[x])); q = groups[name[mi[g_]]]; q[0] += 1; q[1] += len(X); q[2] = ((lo[g_]+hi[g_])/2).round().tolist(); q[3] = who[g_]
    # ---- bolts that join nothing: a bolt has to go into two pieces that are no fasteners, or press on them through its washers and nuts
    fast = np.array([bool(re.search(r'(bolt|screw|stud|rivet)(_|$|s_|s$|_?[mx]?\d)', x.split('.')[1])) and not re.search(r'nut|washer|cap|cover|plug|mark|number|boss|plate|box|crate|hole|ring|pad|lug', x.split('.')[1]) for x in name])
    small = np.array([bool(re.search(r'(nut|washer|bolt|screw|stud|rivet)s?(_|\d|$)|sealant|_bead|paint|_mark|number|grease_film', x.split('.')[1])) for x in name]); hard = np.array([bool(re.search(r'(nut|washer)s?(_|\d|$)', x.split('.')[1])) for x in name])
    g = D[inv] <= GRIP; gi, gj = i[g], j[g]; adj = collections.defaultdict(set); s = small[mi[gi]] | small[mi[gj]]
    for x, y in zip(gi[s].tolist(), gj[s].tolist()): adj[x].add(y); adj[y].add(x)
    goes = {}                                                 # does the bolt itself go into the piece: corners of the piece close round the shank, over 1 mm of its length or more
    def shank(b):
        V = B[b].V; c = (V.min(0)+V.max(0))/2; W = V-c; S = (W.T@W)/len(W); best = min(range(3), key=lambda k: (abs(S[(k+1)%3, (k+1)%3]-S[(k+2)%3, (k+2)%3])+2*abs(S[(k+1)%3, (k+2)%3]))/(S[(k+1)%3, (k+1)%3]+S[(k+2)%3, (k+2)%3]))
        z = W[:, best]; r = np.hypot(W[:, (best+1) % 3], W[:, (best+2) % 3]); L = np.ptp(z); return c, best, z.min(), z.max(), min(r[z < z.min()+.3*L].max(), r[z > z.max()-.3*L].max())
    def rows_(b):                                            # several screws drawn as one body: far longer across than a screw is thick
        c, k, z0, z1, r = shank(b); w = np.ptp(B[b].V, 0); x, y = w[(k+1) % 3], w[(k+2) % 3]; return max(x, y) > 2.2*min(x, y)+1
    longest = collections.defaultdict(float); size_ = {b: shank(b) for b in np.flatnonzero(fast).tolist()}
    for b, q in size_.items(): longest[name[b]] = max(longest[name[b]], q[3]-q[2])
    def washer(b):                                           # a washer or nut drawn under its bolt's name: short, open right along its axis, and beside a longer body. A head without a shank has no hole and stays a bolt
        c, k, z0, z1, r = size_[b]; h = z1-z0; u, v = (k+1) % 3, (k+2) % 3; ro_ = np.ptp(B[b].V, 0)[[u, v]].min()/2
        if h > 2.2*ro_ or longest[name[b]] < 1.8*h: return False
        T_ = (B[b].V-c)[B[b].F][:, :, [u, v]]-np.array([.0137, .0071]); x_ = T_[:, [0, 1, 2], 0]*T_[:, [1, 2, 0], 1]-T_[:, [1, 2, 0], 0]*T_[:, [0, 1, 2], 1]
        return not ((x_ > 0).all(1) | (x_ < 0).all(1)).any()  # no triangle crosses the axis: there is a hole
    for b in [b for b in size_ if washer(b)]: fast[b] = False; hard[b] = True
    many = {b for b in np.flatnonzero(fast).tolist() if rows_(b)}
    SH = {}; G = {}
    for x in np.flatnonzero((D <= max(GRIP, 3.)) & (fast[U[:, 0].astype(int)] != fast[U[:, 1].astype(int)])).tolist():
        p, q = int(U[x, 0]), int(U[x, 1]); f = fast[p]; b, o = (p, q) if f else (q, p)
        if small[o]: continue
        if b not in SH: SH[b] = shank(b)
        c, k, z0, z1, r = SH[b]; far = r+max(2.5, .12*r)
        # the pose of the pair is that of its first place: near enough for a corner to be told from a corner
        A = B[o].V@R[x].T+t[x] if f else (B[o].V-t[x])@R[x]
        W = A-c; w = np.hypot(W[:, (k+1) % 3], W[:, (k+2) % 3]) < far; e = (min(W[w, k].max(), z1)-max(W[w, k].min(), z0)) if w.any() else 0.
        cut = C.get(x); G[x] = e >= 1. or bool(cut and cut[1] > 0 and cut[0] >= THIN)
    for x, y, u in zip(i.tolist(), j.tolist(), inv.tolist()):
        if G.get(u): goes.setdefault(x if fast[mi[x]] else y, set()).add(y if fast[mi[x]] else x)
    loose = collections.defaultdict(lambda: [0, 0, None, None])
    for x in np.flatnonzero(fast[mi] & (np.ones(len(mi), bool) if not about else mine)).tolist():
        seen = {x}; todo = [x]; held = set(goes.get(x, ()))
        while todo:
            z = todo.pop()
            for y in adj[z]:
                if y in seen: continue
                seen.add(y); m = mi[y]
                if hard[m]: todo.append(y)
                elif not small[m] and z != x: held.add(y)              # through a washer or nut; the bolt's own touch alone is not enough
        q = loose[name[mi[x]]]; q[0] += 1
        if len(held) < 2: q[1] += 1; q[2] = ((lo[x]+hi[x])/2).round().tolist(); q[3] = sorted({str(name[mi[y]]) for y in held})
    okf = HERE/'fits/loose_ok.jsonl'; ok = [json.loads(l) for l in okf.read_text().splitlines() if l.strip()] if okf.exists() else []   # {"name", "why"}: looked at, and rightly so
    if any(not q.get('why') for q in ok): say('crew/fits/loose_ok.jsonl: an entry without a reason'); sys.exit(2)
    right = [k for k in loose if any(fnmatch.fnmatch(k, q['name']) for q in ok)]; [loose.pop(k) for k in right]
    rowed = sorted({str(name[b]) for b in many}); loose = sorted(([k, v[1], v[0], v[2], v[3]] for k, v in loose.items() if v[1] and k not in rowed), key=lambda q: -q[1])
    # ---- overlaps by kind
    rows = {}; under = {}; cnt = np.bincount(inv, minlength=len(U))
    for x, r in C.items():
        if not r or r[1] <= 0: continue
        p, q = B[int(U[x, 0])], B[int(U[x, 1])]; 
        bar = bar_of(p, q); k = tuple(sorted((name[int(U[x, 0])], name[int(U[x, 1])])))
        if r[0] < bar:
            o = under.setdefault(k, dict(a=k[0], b=k[1], volume=0., places=0)); o['places'] += int(cnt[x])
            if r[3] > o['volume']*1000: w = i[first[x]]; o.update(volume=round(r[3]/1000, 4), thick=round(r[0], 2), bar=round(bar, 2), side=round(r[4], 2), at=(T[w, :3, :3]@np.array(r[2])+T[w, :3, 3]).round().tolist())
            continue
        w = i[first[x]]; pl = (T[w, :3, :3]@np.array(r[2])+T[w, :3, 3]).round().tolist(); o = rows.setdefault(k, dict(a=k[0], b=k[1], deep=0., volume=0., places=0, at=None))
        o['places'] += int((inv == x).sum()) if len(U) < 3000 else 0; o.setdefault('u', []).append(x)
        if r[0] > o['deep']: o.update(deep=round(r[0], 2), volume=round(r[1]/1000, 2), at=pl)
    [o.update(places=int(cnt[o.pop('u')].sum())) for o in rows.values()]
    fits = [dict(q, file=f.stem) for f in sorted((HERE/'fits').glob('*.json')) for q in json.loads(f.read_text())]; wrong = [q for q in fits if q.get('kind') not in KINDS or len(q.get('why', '')) < 12 or not q.get('deep') or any(len(q.get(x, '').split('.', 1)[-1].replace('*', '')) < 3 for x in 'ab')]
    if wrong: say('crew/fits: not a proper entry:', *wrong[:5]); sys.exit(2)
    used = collections.Counter()
    for o in rows.values():
        for z, q in enumerate(fits):
            if any(fnmatch.fnmatch(x, q['a']) and fnmatch.fnmatch(y, q['b']) for x, y in ((o['a'], o['b']), (o['b'], o['a']))) and o['deep'] <= q['deep']: o['meant'] = q['kind']; used[z] += 1; break
    for o in under.values(): o['meant'] = next((q['kind'] for q in fits if any(fnmatch.fnmatch(x, q['a']) and fnmatch.fnmatch(y, q['b']) for x, y in ((o['a'], o['b']), (o['b'], o['a'])))), None)
    low = sorted((o for o in under.values() if 'at' in o and not o['meant']), key=lambda o: -o['volume'])
    L = sorted(rows.values(), key=lambda o: -o['deep']); F = [o for o in L if 'meant' not in o]; fg = sorted(([k, *v] for k, v in groups.items()), key=lambda q: -q[2])
    (OUT/f'fit{"_"+tag if tag else ""}.json').write_text(json.dumps(dict(missing=gone, undrawn=undrawn, pieces=len(mi), pairs=len(i), positions=len(U), unread=sorted({name[b] for b in bad}), uncut=len(un), overlaps=L, below_the_bar=low, engine=ENGINE, floating=fg, loose=loose, rows_of_screws=rowed, unused=[q for z, q in enumerate(fits) if not used[z]] if not tag else []), indent=0))
    say(f'{len(mi)} pieces, {len(i)} pairs of neighbours, {len(U)} different positions cut. Overlaps by kind: {len(L)}, meant {len(L)-len(F)}, faults {len(F)}. Floating: {sum(q[1] for q in fg)} groups, {sum(q[2] for q in fg)} pieces. Not closed: {len({name[b] for b in bad})} kinds; {len(un)} positions could not be cut')
    for o in F[:int(opt.get('show', 40))]: print(f"{o['deep']:7.1f} mm {o['volume']:9.1f} cm3 {o['places']:5d} x  {o['a']} | {o['b']}  {o['at']}")
    for q in fg[:int(opt.get('show', 40))]: print(f'  floating {q[2]:5d} pieces in {q[1]:4d} groups: {q[0]}  {q[3]}')
    for m in sorted({x.split('.')[0] for x in name} if not about else about): print(f'  {m:11s} faults {sum(o["a"].startswith(m+".") or o["b"].startswith(m+".") for o in F):4d}   floating {sum(q[2] for q in fg if q[0].startswith(m+".")):5d}{"" if not (undrawn or gone) else "   NOT PASSED: not drawn: "+", ".join([*gone, *undrawn][:4])}')
    say(f'Below the bar (told, not counted): {len(low)} kinds of pairs share something thinner than it and are not in crew/fits, {sum(o["volume"] >= .1 for o in low)} of them 0.1 cm3 or more in one piece. The largest:')
    for o in low[:int(opt.get('low', 20))]: print(f"  below {o['volume']:9.2f} cm3  {o['thick']:5.2f} mm (bar {o['bar']:.2f}), shortest side {o['side']:6.1f} mm  {o['places']:5d} x  {o['a']} | {o['b']}  {o['at']}")
    say(f'Bolts that go into or press on fewer than two pieces (told, not yet a fault): {len(loose)} kinds, {sum(q[1] for q in loose)} pieces')
    if rowed: say(len(rowed), 'kinds are rows of screws in one body and are not judged here:', ', '.join(x for x in rowed if not about or x.split('.')[0] in about))
    for q in loose[:int(opt.get('show', 40))]: print(f'  joins nothing {q[1]:5d} of {q[2]:5d}: {q[0]}  holds only {q[4] or "nothing"}  at {q[3]}')
    old = []                                                 # a zero for solids of an older source is no zero for the source of now
    for m in sorted(need):
        q, f = MOD/m/'closed/sum.json', HERE/f'{m}.py'
        if q.exists() and f.exists():
            b = f.read_bytes(); h = hashlib.sha1(b'blob %d\0' % len(b)+b).hexdigest(); d = json.loads(q.read_text()).get('source')
            if d != h: old.append(m+('' if d else ' (no print kept)'))
    if old: say('OLDER THAN THE SOURCE HERE: these were drawn from another crew/NAME.py, so this result does not speak for the present one:', ', '.join(old))
    sys.exit(4 if gone else bool(F or fg or un or undrawn))
if __name__ == '__main__': main()
