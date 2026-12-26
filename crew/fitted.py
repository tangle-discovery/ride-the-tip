"""Holes where the bolts are, slots where a plate goes through, welded pieces made one body: told in a table, worked out from the places of the parts. For tower.py and transition.py.
    out = fitted.fit(out, DRILL, COPE, FUSE)
FUSE   [name]                             the bodies of a part that are welded or cast together become one solid
DRILL  (plate, bolt, d[, z0, z1[, off[, tol]]])  holes of diameter d in the plate along the z axis of every place of the bolt, from z0 to z1 (default -400 .. 2: a kit bolt has its head on z = 0, its shank below; the hole ends where the plate ends),
                                          off = Location when the bolt is drawn away from its frame; tol: places nearer than this share one hole
COPE   (a, b)                             a is cut out to the shape of b, where the places of b meet it
A name means the part and what was set apart from it (name_window, name_front); * and tuples are understood. A plate placed many times gets the holes of all its copies: it must be the same pattern everywhere. FIT_SAY=1 tells where it is not."""
import os, math, hashlib, fnmatch, functools, collections
import numpy as np
from build123d import *
from build123d.topology import Shape
import kit as K
VERSION = 5
def _m(l): t = l.wrapped.Transformation(); return np.array([[t.Value(r, c) for c in range(1, 5)] for r in range(1, 4)]+[[0, 0, 0, 1.]])
def _loc(m):
    """twelve numbers, row by row. Through two axes and not number by number: rounded numbers carry a scale of .9999999, and the kernel then cuts nothing without a word"""
    return Plane(origin=(m[3], m[7], m[11]), x_dir=(m[0], m[4], m[8]), z_dir=(m[2], m[6], m[10])).location
def _shape(s): s = s() if callable(s) and not isinstance(s, Shape) else s; return K._all(*s) if isinstance(s, (list, tuple)) else s
def _box(s): b = s.bounding_box(); return np.array([*b.min, *b.max])
W12 = np.array([4e3, 4e3, 4e3, 1.]*3)      # two places are the same when they differ by less than 1 mm four metres from the axis
STORE = os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))+'/cache/fitted/'
def _load(h):
    from OCP.BinTools import BinTools; from OCP.TopoDS import TopoDS_Shape
    q = TopoDS_Shape(); BinTools.Read_s(q, STORE+h+'.bin'); return Compound(q) if q.ShapeType().value == 0 else Solid(q)
def _keep(s):
    """a solid drawn on the spot goes into a store under its content, so that build.py can tell whether it has changed"""
    if not isinstance(s, Shape): return s
    from OCP.BinTools import BinTools; os.makedirs(STORE, exist_ok=True); t = f'{STORE}{os.getpid()}.tmp'; BinTools.Write_s(s.wrapped, t); h = hashlib.sha1(open(t, 'rb').read()).hexdigest(); os.replace(t, STORE+h+'.bin'); return functools.partial(_load, h)
def _pick(out, n):
    n = (n,) if isinstance(n, str) else n; r = [p for p in out if any(fnmatch.fnmatch(q, w) for w in n for q in {p.name, p.name.removesuffix('_window'), p.name.removesuffix('_front')})]
    if not r: print('BAD fitted: no part named', n, flush=True)
    return r
def drill(p, q, d, n):
    p, q = Vector(*p), Vector(*q); R = d/2/math.cos(math.pi/n); return K.prism([(R*math.cos(2*math.pi*(k+.5)/n), R*math.sin(2*math.pi*(k+.5)/n)) for k in range(n)], (q-p).length).moved(Plane(origin=p, z_dir=q-p).location)
def left(x, w, n):
    """x without the tools w. The kernel sometimes leaves tools out without a word when it gets many at once: what is still filled is cut again, one by one"""
    so = lambda y: list(y.solids()) if hasattr(y, 'solids') else [z for q in y or [] for z in q.solids()]; vol = lambda y: sum(z.volume for z in so(y)); o = so(x)
    for g in (w[:n], *[[t] for t in w[n:]]):      # the holes in one go, slots one after the other: together they spoil each other
        if g: o = [q for z in o for q in so(z-g)]
    for t in w:
        c = _box(t)
        k = []
        for z in o:
            b = _box(z)
            if (c[:3] < b[3:]).all() and (c[3:] > b[:3]).all() and vol(z & t) > 1.:
                n = so(z-t); k += n
                if any(vol(q & t) > 1. for q in n): print('BAD fitted: a tool leaves no hole', c.round(1).tolist(), flush=True)
            else: k.append(z)
        o = k
    return o
def made(version, base, fuse, holes, copes):
    """the shape itself, when it is asked for"""
    s = _shape(base).solids()
    if fuse and len(s) > 1: r = s[0].fuse(*s[1:]); s = r.solids() if hasattr(r, 'solids') else [x for y in r for x in y.solids()]
    T = [drill(h[:3], h[3:6], h[6], 8 if h[6] < 60 else 24) for h in holes]
    for b, m in copes: T += [x.moved(_loc(m)) for x in _shape(b).solids()]
    B = [_box(t) for t in T]; o = []
    for x in s:
        b = _box(x); W = [(t, i < len(holes)) for i, (t, c) in enumerate(zip(T, B)) if (c[:3] < b[3:]).all() and (c[3:] > b[:3]).all()]; w = [t for t, _ in W]
        if w: x = left(x, w, sum(h for _, h in W))
        else: x = [x]
        o += [z for z in x if z.volume > 60]
    return o[0] if len(o) == 1 else Compound(children=o)
def fit(out, DRILL=(), COPE=(), FUSE=()):
    say = os.environ.get('FIT_SAY'); H = collections.defaultdict(list); C = collections.defaultdict(list); box = {}; mats = {}
    M = lambda p: mats.setdefault(p.name, np.array([_m(l) for l in p.at])) if p.name not in mats else mats[p.name]
    def bb(p):
        if p.name not in box: box[p.name] = _box(_shape(p.shape))
        return box[p.name]
    def same(L, k, tol):
        for i, (o, c) in enumerate(L):
            if np.abs(o-k).max() < tol: L[i] = (o, c+1); return
        L.append((k, 1))
    for r in DRILL:
        a, b, d = r[:3]; z0, z1 = r[3:5] if len(r) > 3 else (-400., 2.); off = _m(r[5]) if len(r) > 5 and r[5] else np.eye(4); Q = np.concatenate([M(q) for q in _pick(out, b)] or [np.zeros((0, 4, 4))])@off; E = np.stack([Q@np.array([0, 0, z, 1.]) for z in (z0, z1)], 1); hit = 0
        for p in _pick(out, a):
            if len(r) < 4: ln = max(-bb(q)[2] for q in _pick(out, b)); E = np.stack([Q@np.array([0, 0, z, 1.]) for z in (-ln-2, 2.)], 1)
            B = bb(p); L = []
            for m in M(p):
                e = E@np.linalg.inv(m).T; lo, hi = e.min(1)[:, :3]-d/2, e.max(1)[:, :3]+d/2
                for k in e[(lo < B[3:]).all(1) & (hi > B[:3]).all(1)][:, :, :3]:
                    u = k[1]-k[0]; i = int(np.argmax(np.abs(u) > .02*np.linalg.norm(u))); k = k[::-1] if u[i] < 0 else k; same(L, k.reshape(6), r[6] if len(r) > 6 else 1.) if len(M(p)) > 1 else L.append((k.reshape(6), 1))
            hit += len(L); H[p.name] += [(*(round(float(x), 2) for x in k), float(d)) for k, _ in L]; odd = [c for _, c in L if c < len(M(p))]
            if say: print(f'  {p.name} {len(L)} holes for {b}'+(f': {len(odd)} not in all {len(M(p))} copies, {sorted(odd)[:8]}' if odd else ''), flush=True)
        if not hit: print('BAD fitted: no hole for', b, 'in', a, flush=True)
    for a, b in COPE:
        hit = 0
        for p in _pick(out, a):
            B = bb(p); L = collections.defaultdict(list); P_ = {q.name: q for q in _pick(out, b)}
            for q in P_.values():
                c = bb(q); X = np.array([[c[3*i], c[3*j+1], c[3*k+2], 1.] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
                for m in M(p):
                    for t in np.linalg.inv(m)@M(q):
                        v = X@t.T
                        if (v[:, :3].min(0) < B[3:]).all() and (v[:, :3].max(0) > B[:3]).all(): same(L[q.name], t[:3].reshape(12)*W12, 1. if len(M(p)) > 1 else 1e-9)
            for n, l in L.items(): hit += len(l); C[p.name] += [(_keep(P_[n].shape), tuple(round(float(x), 7) for x in k/W12)) for k, _ in l]
            if say: print(f'  {p.name} cut to', {n: (len(l), len(M(p))) for n, l in L.items()}, flush=True)
        if not hit: print('BAD fitted: nothing of', b, 'meets', a, flush=True)
    F = {p.name for n in FUSE for p in _pick(out, n)}
    for p in out:
        if p.name in F or H.get(p.name) or C.get(p.name): p.shape = functools.partial(made, VERSION, _keep(p.shape), p.name in F, tuple(sorted(set(H.get(p.name, ())))), tuple(C.get(p.name, ())))
    return out
