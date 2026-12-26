"""Pack the whole machine for the browser: python crew/pack.py [OUT]   (numpy and node only, about a minute; no CAD, so no crew/slot)
Reads the closed build of every module in ~/scratch/crew/mod (parts.json and meshes), writes page/src/machine.pack (page/src/unpack.js reads it, crew/pack_test.mjs checks it).
The order of assembly (crew/order.json, or the file in PACK_ORDER) goes in with it: which run of which step brings each copy; crew/pack_order.py.
head: names, materials, texts, frames, groups in order of assembly; places: copies as runs of one constant small move (a circle of bolts is one run); then per group a far and a near chunk of triangles, all deflated."""
import sys, os, json, re, ast, gzip, time, zlib, pathlib, subprocess, struct, hashlib, pickle
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; MOD = pathlib.Path(os.environ.get('CREW_MOD', os.path.expanduser('~/scratch/crew/mod'))); JOB = pathlib.Path(os.environ.get('PACK_DIR', os.path.expanduser('~/scratch/pack')))/'job'; STORE = JOB.parent/'src'
LIMIT = int(float(os.environ.get('PACK_MB', 3.49))*1e6); TRI, ALL = 1470000, 1485000          # different triangles: finest level, and both levels together (the page's texture)
ORDER = ['transition', 'tower', 'yaw', 'deck', 'bearing', 'stator', 'genrotor', 'electrical', 'cooling', 'hub', 'cover', 'blade']     # as it is put together: foot, tower, then the nacelle from its bedplate up, last the blades
OUTSIDE = {'transition', 'tower', 'cover', 'hub', 'genrotor', 'blade'}                                                                   # what is seen of the closed machine
WEIGHT = dict(hub=2, bearing=2, genrotor=2, stator=2, yaw=2, cover=2, transition=2, tower=1.5, blade=.5)
HERO = re.compile(r'^(hub_casting|bedplate|main_shaft|nose$|spinner|nacelle_cover|cover_(skin|shell|panel)|roof_skin|pitch_ring|yaw_ring|stator_drum|main_frame|transition_piece|tp_shell|panel_outer_skin|rear_outer_skin|rear_rim|tower_shell)')       # large castings and skins seen from close by: three times the weight
SKIN = re.compile(r'^(shell_(ss|ps)$|web_(skin|foam)_|web_\d|web_(le|te|fore|aft)$)')                                                                       # the page bends these itself, from the same sections
say = lambda *a: print(f'{time.time()-T0:5.1f} s', *a, flush=True); T0 = time.time()
def replaces(name):
    """names in cad/ that a builder draws better, read from the text of the file"""
    try:
        for n in ast.parse((HERE/f'{name}.py').read_text()).body:
            if isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'REPLACES' for t in n.targets):
                try: return set(eval(compile(ast.Expression(n.value), name, 'eval'), {}))
                except Exception: return {c.value for c in ast.walk(n.value) if isinstance(c, ast.Constant) and isinstance(c.value, str)}
    except Exception as e: say('cannot read', name, e)
    return set()
def records():
    built = [d.name for d in sorted(MOD.iterdir()) if (d/'closed/parts.json').exists()]; gone = set().union(*[replaces(b) for b in built if b != 'base']); out = []; names = {}
    for d in sorted(built, key=lambda b: b == 'base'):
        when = (MOD/d/'closed/parts.json').stat().st_mtime
        for r in json.loads((MOD/d/'closed/parts.json').read_text()):
            if d == 'base' and (r['name'] in gone or r['name'] in names): continue
            f = MOD/d/'closed'/(r['name']+'.npz'); r['own'] = r['name']
            if r['name'] in names: r['name'] = f"{d}__{r['name']}"
            names[r['name']] = d; r['file'] = f; r['module'] = d; r['when'] = when; out.append(r)
    lost = [f'{d}.{x[0]}' for d in built if (MOD/d/'closed/sum.json').exists() for x in json.loads((MOD/d/'closed/sum.json').read_text()).get('bad', [])]   # the same rule as crew/assemble.py: no machine with a part that could not be drawn
    if lost and not os.environ.get('PARTIAL'): sys.exit(f'not packed, these parts could not be drawn: {", ".join(lost[:12])}')
    say(f'modules {built}, {len(out)} kinds, {sum(r["solids"]*len(r["matrices"]) for r in out)} pieces'); return out
def quat(A):
    """turns of rotation matrices, x y z w, w >= 0"""
    A = np.asarray(A); t = np.stack([1+A[:, 0, 0]-A[:, 1, 1]-A[:, 2, 2], 1-A[:, 0, 0]+A[:, 1, 1]-A[:, 2, 2], 1-A[:, 0, 0]-A[:, 1, 1]+A[:, 2, 2], 1+A[:, 0, 0]+A[:, 1, 1]+A[:, 2, 2]], 1); k = t.argmax(1); q = np.zeros((len(A), 4)); s = np.sqrt(t[np.arange(len(A)), k])*2; a, b, c = A[:, 2, 1]-A[:, 1, 2], A[:, 0, 2]-A[:, 2, 0], A[:, 1, 0]-A[:, 0, 1]; d, e, f = A[:, 0, 1]+A[:, 1, 0], A[:, 0, 2]+A[:, 2, 0], A[:, 1, 2]+A[:, 2, 1]
    for i, col in enumerate(((s*s/4, d, e, a), (d, s*s/4, f, b), (e, f, s*s/4, c), (a, b, c, s*s/4))): m = k == i; q[m] = (np.stack(col, 1)/s[:, None])[m]
    q[np.abs(q) < 3e-8] = 0; return q*np.where(q[:, 3:] < 0, -1, 1)
def mat(q, p):
    x, y, z, w = np.asarray(q, float).T; A = np.zeros((len(x), 4, 4)); A[:, 0, :3] = np.stack([1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], 1); A[:, 1, :3] = np.stack([2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], 1); A[:, 2, :3] = np.stack([2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)], 1); A[:, :3, 3] = p; A[:, 3, 3] = 1; return A
class Places:
    """sets of copies as runs; a set used twice is stored once"""
    def __init__(s): s.sets = []; s.known = {}; s.q = {}; s.st = {}; s.run = []; s.new = {}; s.f = JOB.parent/'runs.pickle'; s.old = pickle.loads(s.f.read_bytes()) if s.f.exists() else {}
    def keep(s): s.f.write_bytes(pickle.dumps(s.new))
    def add(s, M, size):
        M = np.asarray(M, float); key = np.round(M[:, :3], 6).tobytes()
        if key in s.known: return s.known[key]
        k0 = len(s.run); h = hashlib.sha1(M.tobytes()+repr(round(size, 4)).encode()).digest(); rows = s.old.get(h)
        if rows is None: rows = s.runs(M, size)
        s.new[h] = rows
        for q, c, step, p in rows: s.run.append((s.q.setdefault(q, len(s.q)), c, 0 if step is None else s.st.setdefault(step, len(s.st)), *p))
        s.known[key] = len(s.sets); s.sets.append(len(s.run)-k0); return s.known[key]
    def runs(s, M, size):
        n = len(M); inv = np.linalg.inv(M); L = inv[:-1]@M[1:]; i = 0; q = quat(M[:, :3, :3]); rows = []; turn = lambda q, bits: tuple((np.round(q*2.**bits)/2.**bits+0.).tolist())      # few bits where the copy is small: 2**-15 is 0.02 mm at the rim of a 0.7 m part
        same = lambda a, b: np.abs(a-b)[:3, :3].max()*size < 2e-5 and np.abs(a-b)[:3, 3].max() < 2e-5
        while i < n:
            j = i+1
            while j < n and j > i and same(L[j-1], L[i]): j += 1
            c = j-i
            while c > 2:                                                   # the whole run must stay within 0.1 mm of the drawing
                lq, lp = quat(L[i:i+1, :3, :3])[0], L[i, :3, 3]; k = (tuple(np.float32(lq).tolist()), tuple(np.float32(np.where(np.abs(lp) < 1e-7, 0, lp)).tolist())); A = mat([np.array(k[0], float)/np.linalg.norm(k[0])], [k[1]])[0]; T = M[i].copy(); e = 0
                for h in range(1, c): T = T@A; e = max(e, np.abs(T-M[i+h])[:3, 3].max()+np.abs(T-M[i+h])[:3, :3].max()*size)
                if e < 1e-4: break
                c = c*2//3
            p = tuple(np.round(M[i, :3, 3]*1e5).astype(np.int64).tolist())
            if c > 2: rows.append((turn(q[i], 22), c, k, p)); i += c
            else: rows.append((turn(q[i], 15 if size < .7 else 18 if size < 5 else 22), 1, None, p)); i += 1
        return rows
    def bytes(s):
        sid = [s.q.setdefault(k[0], len(s.q)) for k in s.st]
        Q = np.array(list(s.q), np.float32).reshape(-1, 4); R = np.array(s.run, np.int64).reshape(-1, 6); P = np.array([k[1] for k in s.st], np.float32).reshape(-1, 3); d = np.diff(R[:, 3:], axis=0, prepend=np.zeros((1, 3), np.int64)); z = np.where(d < 0, -2*d-1, 2*d).astype(np.uint32)
        cols = [Q[:, i] for i in range(4)]+[R[:, i].astype(np.uint32) for i in range(3)]+[z[:, i] for i in range(3)]+[np.array(sid, np.uint32)]+[P[:, i] for i in range(3)]
        return b''.join(np.ascontiguousarray(c).view(np.uint8).reshape(-1, 4).T.tobytes() for c in cols), [len(Q), len(R), len(P)]
squeeze = lambda b: (lambda c: c.compress(b)+c.flush())(zlib.compressobj(9, zlib.DEFLATED, -15, 9))
try: from pack_bars import bars
except ImportError: bars = None      # without shapely: gratings stay plates with holes
from pack_order import Plan
import one_machine
def solids(V, T, n):
    """boxes of the solids of a mesh in the numbering of crew/order.py (clash.bodies, the same rules, only faster); None if they cannot be told apart"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    V = V.astype(float)*1000; T = T.astype(np.int64); lo = V.min(0); st = max(.02, float(np.ptp(V, axis=0).max())/2e6); q = np.round((V-lo)/st).astype(np.int64); _, i, inv = np.unique((q[:, 0]*2097152+q[:, 1])*2097152+q[:, 2], return_index=True, return_inverse=True); F = inv.reshape(-1)[T]; V = V[i]; m = len(V)
    _, c = connected_components(coo_matrix((np.ones(2*len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (m, m)), False); first = np.full(c.max()+1, m); np.minimum.at(first, c, np.arange(m)); fl = first[c[F[:, 0]]]; o = np.argsort(fl, kind='stable'); at = np.r_[0, np.flatnonzero(np.diff(fl[o]))+1]; P = V[F[o]]
    vol = np.add.reduceat(np.einsum('ij,ij->i', P[:, 0], np.cross(P[:, 1], P[:, 2])), at); L, H = np.minimum.reduceat(P.min(1), at), np.maximum.reduceat(P.max(1), at); pos = [k for k in range(len(at)) if vol[k] > 0]
    for k in np.flatnonzero(vol <= 0):
        if not any((L[j] <= L[k]+.1).all() and (H[j] >= H[k]-.1).all() for j in pos): pos.append(k)
    return [[*(L[k]/1000), *(H[k]/1000)] for k in pos] if len(pos) == n else None
def main(out):
    JOB.mkdir(parents=True, exist_ok=True); STORE.mkdir(exist_ok=True); [q.unlink() for q in STORE.iterdir() if time.time()-q.stat().st_mtime > 7200]; R = records(); F = {k: np.array(m) for k, m in json.loads((MOD.parent/'now/closed/frames.json').read_text()).items()}; Fi = {k: np.linalg.inv(m) for k, m in F.items()}
    left = [r['name'] for r in R if r['group'] == 'blade' and SKIN.match(r['name'])]; gl = [g for g in ORDER if any(r['group'] == g for r in R)]+sorted({r['group'] for r in R}-set(ORDER)); R = [r for r in R if r['name'] not in left]; R.sort(key=lambda r: gl.index(r['group']))
    pl = Places(); fs = []; jobs = []; vo = fo = 0; fv, ff = open(JOB/'v.bin', 'wb'), open(JOB/'f.bin', 'wb'); boxes = []; world = []; colours = [None]; copies = {}; keep = []; gbox = {g: [np.full(3, 9e9), np.full(3, -9e9)] for g in gl}
    def read(r):
        V, T = plain(r); k = r['store'].with_suffix('.bars')                       # gratings and wire meshes as crossing bars
        if k.exists(): k.touch(); r['bars'] = pickle.loads(k.read_bytes()); return V, T
        r['bars'] = bars(V, T, r['solids']) if bars else []; t = k.with_suffix('.tmp'); t.write_bytes(pickle.dumps(r['bars'])); os.replace(t, k); return V, T
    def plain(r):
        """the fine mesh; the coarse one of the same solid where it is small or a cable: big round things keep their many sides"""
        f = r['file'].parent/'light'/r['file'].name; k = STORE/f"{r['module']}.{r['file'].stem}.{r['file'].stat().st_mtime_ns}.{int(f.exists())}.npy"; r['store'] = k      # unpacked once
        if k.exists(): a = np.load(k); n = a[0]; r['light'] = int(a[1]); k.touch(); return a[2:2+3*n].view(np.float32).reshape(-1, 3), a[2+3*n:].reshape(-1, 3)
        with np.load(r['file']) as z: V, T = z['V'], z['F']
        if len(T) > 500 and f.exists():
            a = np.linalg.norm(np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]), axis=1).sum()/2/r['solids']; s = float(np.linalg.norm(V.max(0)-V.min(0)))
            if s < .5 or a < .25*max(s, 1):
                with np.load(f) as z: V, T = z['V'], z['F']; r['light'] = 1
        a = np.concatenate([np.array([len(V), r.get('light', 0)], np.int32), np.ascontiguousarray(V, np.float32).view(np.int32).ravel(), np.ascontiguousarray(T, np.int32).ravel()]); t = k.with_suffix('.tmp.npy'); np.save(t, a); os.replace(t, k); return V, T
    def wide(r): V, T = read(r); return float(np.linalg.norm(V.max(0)-V.min(0)))/r['solids']**.5        # about one piece of it
    with ThreadPoolExecutor(4) as ex: across = list(ex.map(wide, R))
    of = pathlib.Path(os.environ.get('PACK_ORDER', HERE/'order.json')); ordered = of.read_bytes() if of.exists() else b''; plan = Plan(of, R, across, ordered); say(plan.told()); torn = 0
    for pi, (r, (V, T)) in enumerate(zip(R, ThreadPoolExecutor(4).map(read, R))):
        c = plan.classes(pi); sol = None
        if c is not None:                                                      # pieces of one drawing that arrive at different times: told apart by their boxes
            with np.load(r['file']) as z: B = solids(z['V'], z['F'], r['n'])
            if B: sol = [[round(float(x), 5) for x in b]+[int(k)] for b, k in zip(B, c)]
            else: torn += 1
        first = {int(k): int(np.flatnonzero(c == k)[0]) for k in set(c.tolist())} if sol else {0: 0}
        lo, hi = V.min(0), V.max(0); size = float(np.linalg.norm(hi-lo)); by = {}; num = {}; K = np.array(np.meshgrid(*zip(lo, hi), indexing='ij')).reshape(3, -1); K = np.vstack([K, np.ones(8)])
        for q, (f, m) in enumerate(zip(r['frame'], r['matrices'])): by.setdefault(f, []).append(Fi[f]@np.array(m)); num.setdefault(f, []).append(q)
        both = [[], []]; b = [np.full(3, 9e9), np.full(3, -9e9)]; ww = [np.full(3, 9e9), np.full(3, -9e9)]
        for f, m in by.items():
            m = np.array(m); d = np.linalg.det(m[:, :3, :3]); c = (m@K)[:, :3]; b = [np.minimum(b[0], c.min((0, 2))), np.maximum(b[1], c.max((0, 2)))]; w = (F[f]@m@K)[:, :3]; ww = [np.minimum(ww[0], w.min((0, 2))), np.maximum(ww[1], w.max((0, 2)))]; g = gbox[r['group']]; g[0] = np.minimum(g[0], w.min((0, 2))); g[1] = np.maximum(g[1], w.max((0, 2)))
            for flip in (0, 1):
                q = m[(d < 0) == bool(flip)]; nq = np.array(num[f])[(d < 0) == bool(flip)]
                if not len(q): continue
                if flip: q = q@np.diag([-1., 1, 1, 1])
                h = next((h for h in both[flip] if len(h[1]) == len(q) and np.abs(h[1]-q)[:, :3, 3].max() < 1e-4 and np.abs(h[1]-q)[:, :3, :3].max()*size < 1e-4), None)
                if h: h[0].append(f); h[2].append(nq)
                else: both[flip].append([[f], q, [nq]])
        boxes.append([*b[0], *b[1]]); world.append(ww)
        for flip in (0, 1):
            if not both[flip]: continue
            v = V*np.array([-1, 1, 1], np.float32) if flip else V; t = T[:, ::-1] if flip else T; fv.write(np.ascontiguousarray(v, np.float32).tobytes()); ff.write(np.ascontiguousarray(t, np.uint32).tobytes()); S = []
            bl = []
            for bx, bv, bt in r['bars']:
                if flip: bv = bv*np.array([-1, 1, 1], np.float32); bt = bt[:, ::-1]; bx = [-bx[3], bx[1], bx[2], -bx[0], bx[4], bx[5]]
                bl.append(dict(box=bx, P=np.round(bv.astype(float), 6).ravel().tolist(), F=bt.ravel().tolist()))
            for fr, q, nq in both[flip]:
                if fr not in fs: fs.append(fr)
                S.append((fs.index(fr), pl.add(q, size), len(q))); copies.setdefault(len(jobs), []).append(nq)
            if sol and flip: sol = [[-b[3], b[1], b[2], -b[0], *b[4:]] for b in sol]
            keep.append((pi, first, flip))
            jobs.append(dict(part=pi, name=r['name'], group=r['group'], v=vo, nv=len(V), f=fo, nt=len(T), solids=r['solids'], material=r['material'], w=3 if HERO.match(r['name']) else 1, sol=sol, n=sum(len(q)*len(fr) for fr, q, _ in both[flip]), sets=S, bars=bl)); vo += len(V); fo += len(T)
    fv.close(); ff.close(); a0, _ = pl.bytes(); texts = len(squeeze(json.dumps([[r['name'], r['what']] for r in R]).encode())); room = LIMIT-len(squeeze(a0))-texts-200000; say(f'{len(R)} parts, {fo} triangles read, {len(pl.run)} runs, {sum(r.get("light", 0) for r in R)} from the light meshes, {len(pl.st)} steps, places {len(squeeze(a0))} bytes, names and texts {texts}; left for triangles {room}')      # 200000: what the head and the finer places take beyond this first count (184 kB with 6,639 kinds)
    (JOB/'job.json').write_text(json.dumps(dict(parts=jobs, groups=gl, outside=sorted(OUTSIDE), weight=WEIGHT, triangles=TRI, all=ALL, bytes=room))); subprocess.run(['node', '--max-old-space-size=6000', str(HERE/'pack_mesh.mjs'), str(JOB)], check=True); m = json.loads((JOB/'mesh.json').read_text()); say('triangles written')
    hidden = lambda j: int(not (j['group'] in OUTSIDE or j['group'] == 'cooling' and world[j['part']][1][2] > 153.05))      # the coolers on the roof are seen of the closed machine too
    it = {k: [] for k in 'part frames set sub count radius crease inside flip'.split()}; count = {}; slots = []; swap = []
    for ji, (j, ms) in enumerate(zip(jobs, m['parts'])):
        pi, first, flip = keep[ji]; of, away, ns = plan.of[pi], plan.out[pi], R[pi]['n']
        for q in ms:
            sub = -1; sol = np.array([first.get(c, 0) for c in (q.get('cls') or [0]*(len(q['at']) if q['at'] else 1))])
            if q['at']: sub = pl.add(np.array([np.vstack([a, [0, 0, 0, 1]]) for a in q['at']]), q['size'])
            for (f, s, n), nq in zip(j['sets'], copies[ji]):
                for a in nq: p = (np.asarray(a)[:, None]*ns+sol[None]).ravel(); slots.append(of[p]); swap.append(away[p])     # frame after frame, copy after copy, repeated solid after repeated solid
                for k, v in zip(it, (j['part'], f, s, sub, n*(len(q['at']) if q['at'] else 1), round(q['size']*500), 32, hidden(j), flip)): it[k].append(v)
    pl.keep(); place, dims = pl.bytes(); place = squeeze(place); u = lambda l: (lambda t: (t, [t.index(x) for x in l]))(list(dict.fromkeys(l))); mats, mi = u([r['material'] for r in R]); wh, wi = u([r['what'] for r in R]); cs, ci = u([tuple(r['colour']) if r['colour'] else None for r in R]); B = np.round(np.array(boxes)*1e3).astype(int)
    hl = sorted({r['module'] for r in R}); head = dict(marks=one_machine.marks(MOD), name=[r['name'] for r in R], homes=hl, home=[hl.index(r['module']) for r in R], material=mi, materials=mats, colour=ci, colours=cs, group=[gl.index(r['group']) for r in R], pieces=[r['solids']*len(r['matrices']) for r in R], what=wi, whats=wh, box=B.T.tolist(), item=it, sets=pl.sets, frameSets=fs, place=dims, frames={k: np.round(v, 9).tolist() for k, v in F.items()}, leftOut=left,
        groups=[dict(name=g, order=i+1, outside=int(g in OUTSIDE), box=[round(float(x), 2) for x in np.concatenate(gbox[g])], far=m['groups'][g]['far'][:2], near=m['groups'][g]['near'][:2], triangles=dict(far=m['groups'][g]['far'][2], near=m['groups'][g]['near'][2])) for i, g in enumerate(gl)])
    slots, swap = np.concatenate(slots), np.concatenate(swap); od = np.concatenate([np.diff(slots, prepend=0), np.diff(swap, prepend=0)]).astype(np.int64); od = np.where(od < 0, -2*od-1, 2*od).astype(np.uint32); head['order'] = dict(plan.columns(), slots=len(slots)); order = squeeze(np.ascontiguousarray(od).view(np.uint8).reshape(-1, 4).T.tobytes()); head['order']['bytes'] = len(order); say(f'{len(slots)} places in the film, {len(order)} bytes; {int((slots < 0).sum())} without a step; {torn} kinds whose solids could not be told apart')
    h = squeeze(json.dumps(head, separators=(',', ':'), ensure_ascii=False).encode()); b = struct.pack('<4sII', b'MPCK', len(h), len(place))+h+place+(JOB/'mesh.bin').read_bytes()+order; tmp = out.with_suffix('.tmp'); tmp.write_bytes(b); os.replace(tmp, out)
    for g in gl: count[g] = sum(p for p, r in zip(head['pieces'], R) if r['group'] == g); x = m['groups'][g]; say(f"{g:11} {sum(r['group'] == g for r in R):5} kinds {count[g]:6} pieces | far {x['far'][1]:7} bytes {x['far'][2]:7} triangles {x['far'][3]:4} meshes | near {x['near'][1]:7} bytes {x['near'][2]:7} triangles {x['near'][3]:4} meshes")
    if ordered and out == HERE.parent/'page/src/machine.pack': (out.parent/'order.json.gz').write_bytes(gzip.compress(ordered, 9, mtime=0))      # the page takes its words from the very order its pieces were packed with
    (JOB/'src.json').write_text(json.dumps([dict(name=r['name'], module=r['module'], when=r['when'], file=str(r['file']), n=len(r['matrices']), solids=r['solids']) for r in R]+[dict(name=n, left=1) for n in left]))
    say(f'{out}: {len(b)} bytes (head {len(h)}, places {len(place)}), {sum(count.values())} pieces, {len(it["part"])} items, {sum(c for c in it["count"])} copies; open solids at the source {len(m["open"])}, after packing {len(m["bad"])} {m["bad"][:8]}; left out {len(left)}: {left[:12]}')
if __name__ == '__main__': main(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent/'page/src/machine.pack')
