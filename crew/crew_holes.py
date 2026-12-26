"""Holes for the bolts, and pieces that are welded into one. Used by yaw.py and deck.py as the last step of parts().
    ps = drilled(ps, RULES, module)     RULES = [(bolts, plates, play, further), ...]: every bolt of a part that matches `bolts` (glob) makes its hole in every part that matches `plates`,
                                        `play` mm wider in radius than the shank and `further` mm beyond its tip. A plate at many places whose holes differ from place to place becomes several parts (_b, _c ...).
                                        play None: the plate gives way to the whole piece instead (a bore for a shaft, a slot, a coped end): used only where one really sits in the other.
    fused(f)                            the pieces of a shape welded into one solid
    less(a, *b)                         a with the room of b taken out, as solids
The holes are numbers in the plate's own frame, so build.py draws a plate again only when its own holes change. The list of holes is kept on disk until a source changes.
The name begins with crew_ because build.py reads the code of such functions for its fingerprint."""
import math, json, hashlib, pathlib, functools, fnmatch, os, sys
from build123d import Solid, Compound, Location, Vector, Plane, GeomType
from OCP.BRepAdaptor import BRepAdaptor_Surface
SLOW = ('bedplate',)                                      # takes minutes to draw: its box is not asked for, so only name bolts that really enter it
KEEP = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew')))/'holes'
def flat(s): return [s] if isinstance(s, Solid) else list(s.solids()) if hasattr(s, 'solids') else [v for q in s for v in flat(q)]
def pack(o): o = [q for q in o if q.volume > .5]; return o[0] if len(o) == 1 else Compound(children=o)
def apart(a, b): return any(getattr(a.max, k) < getattr(b.min, k) or getattr(b.max, k) < getattr(a.min, k) for k in 'XYZ')
def less(a, *b):
    b = [q for x in b for q in flat(x)]; B = [q.bounding_box() for q in b]; o = []
    for w in flat(a): W = w.bounding_box(); c = [q for q, bb in zip(b, B) if not apart(W, bb)]; o += flat(w.cut(*c)) if c else [w]
    return pack(o)
def weld_up(*s):
    q = [v for x in s for v in flat(x)]; return pack(flat(q[0].fuse(*q[1:]))) if len(q) > 1 else q[0]
def coped(f, tools): return less(f(), *[q.moved(Location(tuple(l[:3]), tuple(l[3:]))) for t, L in tools for q in flat(t()) for l in L])
def fused(f): return functools.partial(_fused, f)
def _fused(f): return weld_up(f())
def shank(s):
    """axis, radius and length of a bolt: its longest outer round face, from the head to the tip"""
    best = None; P = [Vector(*v) for v in s.vertices()]
    for f in s.faces():
        if f.geom_type != GeomType.CYLINDER: continue
        c = BRepAdaptor_Surface(f.wrapped).Cylinder(); p, d = c.Axis().Location(), c.Axis().Direction(); p, d, r = Vector(p.X(), p.Y(), p.Z()), Vector(d.X(), d.Y(), d.Z()), c.Radius(); t = [(Vector(*v)-p).dot(d) for v in f.vertices()]; a, b = min(t), max(t)
        if best is None or b-a > best[4]-best[3]+.01: best = p, d, r, a, b
    if best is None: return None
    p, d, r, a, b = best; t = [(v-p).dot(d) for v in P]; lo, hi = a-min(t), max(t)-b                # the head stands further out than the tip
    if hi < lo: return p+d*a, d, r, b-a, hi
    return p+d*b, d*-1, r, b-a, lo                        # from the head, towards the tip; what the tip's bevel adds
def num(p, z, *r): return [round(q, 2)+0. for q in (p.X, p.Y, p.Z)]+[round(q, 4)+0. for q in (z.X, z.Y, z.Z)]+[round(float(q), 2) for q in r]
def meets(lo, hi, c):
    p, n, r, t0, t1 = c[:3], c[3:6], c[6], -.4, c[7]
    for i in range(3):
        e = .8*r*math.sqrt(max(0, 1-n[i]**2)); l, h = lo[i]-e, hi[i]+e
        if abs(n[i]) < 1e-3:
            if not l < p[i] < h: return False
        else: u, v = sorted(((l-p[i])/n[i], (h-p[i])/n[i])); t0, t1 = max(t0, u), min(t1, v)
    return t1-t0 > .3
def box(s): b = s.bounding_box(); return [*b.min], [*b.max]
def cut_all(w, c):
    """w without all of c. The kernel sometimes loses the whole body when many tools are cut at once: then in halves, and a single tool a hair wider or longer"""
    def good(s, c, o): return o and s.volume*(1-2e-5)-sum(q.volume for q in c)*1.01 < sum(q.volume for q in o) < s.volume*(1+2e-5) and all(q.is_valid for q in o)
    def halves(s, c):
        try: o = flat(s.cut(*c))
        except Exception: o = []
        if good(s, c, o): return o
        if len(c) > 1: k = len(c)//2; return [q for p in halves(s, c[:k]) for q in halves_(p, c[k:])]
        for g in (1.003, .997, 1.01):
            b = c[0]; t = b.moved(Location((g-1, 1-g, .7*(g-1)))); o = [q for q in flat(s.cut(t)) if q.volume > .5]
            if o and sum(q.volume for q in o) > .5*s.volume: return o
        print('holes: a hole of', b.bounding_box(), 'could not be cut', flush=True); return [s]
    def halves_(s, c): W = s.bounding_box(); d = [t for t in c if not apart(W, t.bounding_box())]; return halves(s, d) if d else [s]
    if len(c) < 150: return halves(w, c)
    o = [w]
    for r in sorted({round(q.volume) for q in c}): o = [p for v in o for p in halves_(v, [q for q in c if round(q.volume) == r])]          # one size after the other
    return o
def bored(f, holes):
    o = []
    for w in flat(f()):
        lo, hi = box(w); c = [Solid.make_cylinder(h[6], h[7]+.4, Plane(origin=Vector(*h[:3])-Vector(*h[3:6])*.4, z_dir=Vector(*h[3:6]))) for h in holes if meets(lo, hi, h)]; o += cut_all(w, c) if c else [w]
    return pack(o)
def alike(a, b): return len(a) == len(b) and all(any(all(abs(x-y) < (.2 if i < 3 else .003 if i < 6 else .06) for i, (x, y) in enumerate(zip(p, q))) for q in b) for p in a)
def source(m):
    src = [m.__file__, __file__]+[str(pathlib.Path(__file__).with_name(n)) for n in ('kit.py', 'layout.py')]+[str(pathlib.Path(__file__).parent.parent/'cad'/n) for n in ('lib.py', 'params.py')]; return hashlib.sha1(b''.join(open(q, 'rb').read() for q in src)).hexdigest()[:16]
def drilled(ps, rules, m):
    kf = KEEP/(m.__name__+'.'+source(m)+'.json')
    if kf.exists(): plan = json.loads(kf.read_text())
    else: plan = make_plan(ps, rules); KEEP.mkdir(parents=True, exist_ok=True); [q.unlink(missing_ok=True) for q in KEEP.glob(m.__name__+'.*.json')]; t = kf.with_suffix(f'.{os.getpid()}'); t.write_text(json.dumps(plan)); os.replace(t, kf)
    out = []; by = {p.name: p for p in ps}; names = set(by); from lib import Part
    for p in ps:
        if p.name not in plan: out.append(p); continue
        rule = m.OPEN.get(p.name)
        for k, (places, holes, cuts) in enumerate(plan[p.name]):
            nm = p.name if k == 0 else p.name+'_'+'bcdefghijklmnopqrstuvwxyz'[(k-1) % 25]*(1+(k-1)//25)
            if k: assert nm not in names, nm; names.add(nm)
            f = p.shape if not cuts else functools.partial(coped, p.shape, tuple((by[n].shape, tuple(map(tuple, L))) for n, L in cuts))
            f = functools.partial(bored, f, tuple(map(tuple, holes))) if holes else f
            q = Part(**{**{a: getattr(p, a) for a in p.__dataclass_fields__ if not a.startswith('_')}, 'name': nm, 'shape': f, 'at': [p.at[i] for i in places]}); out.append(q)
            if k:
                if rule: m.OPEN[nm] = 'whole' if isinstance(rule, tuple) else rule
                for D in (m.COAT, m.BARE, getattr(m, 'FINE', {})):
                    if p.name in D: D[nm] = D[p.name]
    return out
def same(a, b): return len(a) == len(b) and all(any(m == n and all(abs(x-y) < (.05 if i < 3 else .02) or i > 2 and abs(abs(x-y)-360) < .02 for i, (x, y) in enumerate(zip(p, q))) for n, q in b) for m, p in a)
def inside(s, at, tool):
    """the places of a tool, in the frame of s, where it really enters s"""
    lo, hi = box(Compound(children=flat(s))); a, b = box(Compound(children=flat(tool))); K = [Vector(x, y, z) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]; o = []
    for l in at:
        q = [tuple((l*Location(k)).position) for k in K]
        if any(max(p[i] for p in q) < lo[i] or min(p[i] for p in q) > hi[i] for i in range(3)): continue
        t = [v.moved(l) for v in flat(tool)]; n = 0
        for w in flat(s):
            W = w.bounding_box(); c = [v for v in t if not apart(W, v.bounding_box())]
            if c and w.volume-sum(v.volume for v in flat(w.cut(*c))) > 1: n = 1; break
        if n: o.append([round(v, 4)+0. for v in (*l.position, *l.orientation)])
    return o
def make_plan(ps, rules):
    S = {}; plan = {}
    def solid(p):
        if p.name not in S: S[p.name] = p.shape() if callable(p.shape) and not hasattr(p.shape, 'wrapped') else p.shape
        return S[p.name]
    def bolts(p):
        k = 'b:'+p.name
        if k not in S: S[k] = [q for q in map(shank, flat(solid(p))) if q]
        return S[k]
    want = {}
    for bg, pg, play, more in rules:
        hit = 0
        for t in ps:
            if any(fnmatch.fnmatch(t.name, g) for g in pg.split()): want.setdefault(t.name, []).append((bg, play, more)); hit = 1
        if not hit or not any(fnmatch.fnmatch(b.name, g) for b in ps for g in bg.split()): print('holes: nothing named', bg, '|', pg, flush=True)
    for t in ps:
        if t.name not in want: continue
        lo, hi = ([-1e4]*3, [1e4]*3) if t.name in SLOW else box(Compound(children=flat(solid(t)))); R = sum(max(abs(a), abs(b))**2 for a, b in zip(lo, hi))**.5; G = []
        for i, A in enumerate(t.at):
            I = A.inverse(); H = []; C = []
            for bg, play, more in want[t.name]:
                for b in ps:
                    if b.name == t.name or not any(fnmatch.fnmatch(b.name, g) for g in bg.split()): continue
                    if play is None: C += [[b.name, l] for l in inside(solid(t), [I*B for B in b.at], solid(b))]; continue
                    for B in b.at:
                        for p, d, r, L, tip in bolts(b):
                            w = (B*Location(p)).position
                            if (w-A.position).length > R+L+50: continue
                            q = (I*Location(w)).position; e = (B*Location(p+d)).position; e = (I*Location(e)).position-q; h = num(q, e, r+play, L+tip+more)
                            if meets(lo, hi, h): H.append(h)
            g = next((g for g in G if alike(g[1], H) and same(g[2], C)), None)
            if g: g[0].append(i)
            else: G.append([[i], H, C])
        if any(h or c for _, h, c in G): plan[t.name] = [[i, h, [[n, [l for m, l in c if m == n]] for n in sorted({m for m, _ in c})]] for i, h, c in G]
        if len(G) > 1: print('holes:', t.name, 'in', len(G), 'kinds:', [(len(a), len(h), len(c)) for a, h, c in G][:9], flush=True)
        if not any(h or c for _, h, c in G): print('holes: nothing meets', t.name, flush=True)
    return plan
def with_bolts(body, bolts, play=.1, spot=0.):
    """a body and its own bolts as one shape: the body gets their holes, and with `spot` a round recess of that radius for every head"""
    b = flat(bolts); c = []
    for q in b:
        p, d, r, L, tip = shank(q); c.append(Solid.make_cylinder(r+play, L+tip+.4+2, Plane(origin=p-d*.4, z_dir=d)))
        if spot: c.append(Solid.make_cylinder(spot, 60, Plane(origin=p, z_dir=d*-1)))
    return Compound(children=flat(less(body, *c))+b)
