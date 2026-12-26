"""Holes where bolts, pipes and spindles really go through. Used by cooling.py and electrical.py.
Radius up to 14 (bolts), or given negative: eight flat sides round the circle (few facets).
A hole is a tuple of numbers in the frame of the part: (x, y, z, ax, ay, az, r, a, b) = a round hole of radius r along the axis from a to b. So the fingerprint of the part changes with its holes."""
import functools, math
from build123d import Plane, Solid, Vector, Location, Compound, Face, Wire
def hole(L, r, a, b):
    """the hole of a place L (its z is the axis) as numbers"""
    p, z = L.position, Plane(L).z_dir; return tuple(round(float(q), 2)+0. for q in p)+tuple(round(float(q), 4)+0. for q in z)+(r, a, b)
VERSION = 3      # raise it when bored() changes: the drawing program looks for changes only in the modules, not in here
def bored(f, cuts, version=0):
    s = f()
    for x, y, z, ax, ay, az, r, a, b in cuts:
        n = Vector(ax, ay, az).normalized(); p = Plane(origin=Vector(x, y, z)+n*a, z_dir=n); o = []
        c = Solid.make_cylinder(r, b-a, p) if r > 14 else Solid.extrude(Face(Wire.make_polygon([p.from_local_coords(Vector(abs(r)/math.cos(math.pi/8)*math.cos(math.pi*(i+.5)/4), abs(r)/math.cos(math.pi/8)*math.sin(math.pi*(i+.5)/4), 0)) for i in range(8)], close=True)), n*(b-a))
        for w in s.solids(): k = w-c; o += list(k.solids()) if hasattr(k, 'solids') else [v for q in k for v in q.solids()]
        s = Compound(children=o)
    q = [w for w in s.solids() if w.volume > 1.]; return q[0] if len(q) == 1 else Compound(children=q)
def wrap(f, cuts):
    cuts = tuple(sorted(set(cuts))); return functools.partial(bored, f, cuts, VERSION) if cuts else f      # a partial, because the drawing program reads its arguments; of a lambda made in here it reads only the name, and a changed part would keep its old mesh
BB = {}
def bbox(f):
    if id(f) not in BB: b = f().bounding_box(); BB[id(f)] = (f, tuple(b.min), tuple(b.max))
    return BB[id(f)][1:]
def through(lo, hi, c):
    """does the hole meet the box of the part"""
    p, n, r, t0, t1 = c[:3], c[3:6], abs(c[6]), c[7], c[8]
    for i in range(3):
        e = .8*r*math.sqrt(max(0, 1-n[i]**2)); l, h = lo[i]-e, hi[i]+e
        if abs(n[i]) < 1e-6:
            if not l < p[i] < h: return False
        else: u, v = sorted(((l-p[i])/n[i], (h-p[i])/n[i])); t0, t1 = max(t0, u), min(t1, v)
    return t1-t0 > .3
def alike(c, d): return all(abs(p-q) < (.3 if i < 3 else 2e-3 if i < 6 else .01) for i, (p, q) in enumerate(zip(c, d)))
def drill(f, places, tools, r, a, b, say=''):
    """the holes the tools (places; hole along z from a to b) make in the part f at its places; every copy gets the holes of all copies"""
    lo, hi = bbox(f); out = []; per = []; R = math.sqrt(sum(max(abs(p), abs(q))**2 for p, q in zip(lo, hi)))+abs(a)+abs(b)
    for A in places:
        I = A.inverse(); n = []
        for B in tools:
            if (A.position-B.position).length > R: continue
            c = hole(I*B, r, a, b)
            if through(lo, hi, c): n.append(c); any(alike(c, d) for d in out) or out.append(c)
        per.append(len(n))
    if say and (not out or min(per) != max(per) or len(out) != max(per)): print(f'bore: {say}: holes a copy {min(per)}..{max(per)}, together {len(out)}')
    return out
