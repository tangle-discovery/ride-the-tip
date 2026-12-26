"""Decks, crane, hatches, ladders, handrails, lamps and workshop inside the nacelle. Frame 'nacelle', millimetres. All shapes, loads and places are ours: assumed.
Main floor 1270..1330 in panels, two upper decks 5200..5460 on columns, crane beam hanging from two portals at x -2900 and 3300.
Pool collects pieces under a name; equal solids become one part placed many times."""
import math, json, hashlib, inspect, pathlib, os, functools, sys, re
import numpy as np, shapely
from layout import P, S, FLOOR, MEZZ, HATCH, RAIL_Z
from build123d import *
from lib import Part
import kit
from kit import cube, rod, prism, _ext, _face, _poly, _all, _one, X
from crew_holes import drilled, fused, weld_up, less, with_bolts, flat
from shapely.geometry import Polygon, box as sbox, Point, MultiPoint, MultiPolygon, LineString
from shapely.ops import unary_union
from shapely.affinity import translate

REPLACES = ['floor', 'service_crane', 'crane_hook', 'handrail', 'roof_ladder', 'work_lamp', 'work_lamp_lens']
OPEN = {}
COAT, BARE = {}, {}
HERE = pathlib.Path(__file__).resolve().parent
GALV, YEL, BOLT = 'galvanised', 'steel_yellow', 'zinc_flake'
RZ = lambda a: Location((0, 0, 0), (0, 0, a))
RX = lambda a: Location((0, 0, 0), (a, 0, 0))
RY = lambda a: Location((0, 0, 0), (0, a, 0))
def T(x, y, z, rx=0, ry=0, rz=0):
    """turned about x, then y, then z of the machine, then moved"""
    return Location((x, y, z))*RZ(rz)*RY(ry)*RX(rx)
def wall(x, y, z, az):
    """place on an upright face that looks in direction az (degrees from +x to +y): local x sideways, y up, z out of the wall"""
    return T(x, y, z, 90, 0, az+90)
I = Location()
SIDES = (1, -1)

def twin(q):
    """what two equal solids have in common, however often they were made: volume, centre, inertia. A mirrored one differs"""
    try:
        from OCP.GProp import GProp_GProps; from OCP.BRepGProp import BRepGProp
        g = GProp_GProps(); BRepGProp.VolumeProperties_s(q.wrapped, g); v = g.Mass(); c = g.CentreOfMass(); m = g.MatrixOfInertia(); t = m.Value(1, 1)+m.Value(2, 2)+m.Value(3, 3)
        return (f'{v:.5g}', *[round(x, 1)+0. for x in (c.X(), c.Y(), c.Z())], *[round(m.Value(i, j)/t, 4)+0. for i in (1, 2, 3) for j in range(i, 4)])
    except Exception: return id(q)
class Pool:
    def __init__(s): s.d = {}; s.ids = {}
    def __call__(s, name, mat, shape, at=None, what='', held='', coat=None):
        e = s.d.setdefault(name, dict(mat=mat, what=what, held=held, g={})); at = [I] if at is None else [at] if isinstance(at, Location) else list(at)
        assert e['mat'] == mat, name
        if coat: COAT[name] = coat
        k = s.ids.get(id(shape)) or s.ids.setdefault(id(shape), (twin(shape), shape)); e['g'].setdefault(k[0], (shape, []))[1].extend(at)
        if what: e['what'] = what
        if held: e['held'] = held
    def groups(s):
        """name, group: a solid with many places, or the odd ones together in one compound"""
        for n, e in s.d.items():
            g = [(q, l) for q, l in e['g'].values() if len(l) > 1]; one = [q.moved(l[0]) for q, l in e['g'].values() if len(l) == 1]
            if one: g.append((one[0] if len(one) == 1 else _all(*one), [I]))
            for q, l in g: yield n, e, q, l

def axle(pool, name, r, b, at, what):
    """axle of a small wheel between two cheeks, whose outer faces are b from its middle; own y along the axle, head at +y. Pushed in from there, a ring in front of the other cheek holds it"""
    pool(name+'_axle_pin', 'steel_machined', _all(kit.rev([(0, -b-5), (r-1, -b-5), (r, -b-4), (r, -b-3), (r-1.2, -b-3), (r-1.2, -b-1), (r, -b-1), (r, b+.1), (r+4, b+.1), (r+4, b+3), (0, b+3)])).moved(RX(-90)), at, 'axle of '+what+', with a head', 'ring in its groove')
    pool(name+'_axle_ring', 'stainless', _one(kit.tube(r+4, r-1.1, 1.8, -b-2.9)-cube(-3, 3, 0, 2*r, -b-9, -b+9)).moved(RX(-90)), at, 'open ring in the groove of an axle', 'its own spring')
# ---- cables and wires as strips of flat faces: a tenth of the kernel's triangles
def strand(p, d, n=10):
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections; from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon; from OCP.gp import gp_Pnt
    p = np.asarray([tuple(q) for q in p], float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; x = np.cross(t[0], [0, 0, 1.] if abs(t[0][2]) < .9 else [1., 0, 0]); m = BRepOffsetAPI_ThruSections(True, True, 1e-4); r = d/2/math.cos(math.pi/n)**.5
    for c, a in zip(p, t):
        x = x-a*(x@a); x /= np.linalg.norm(x); y = np.cross(a, x); w = BRepBuilderAPI_MakePolygon()
        for u in np.linspace(0, 2*math.pi, n+1)[:-1]: w.Add(gp_Pnt(*map(float, c+r*(x*math.cos(u)+y*math.sin(u)))))
        w.Close(); m.AddWire(w.Wire())
    m.CheckCompatibility(False); m.Build(); s = Solid(kit._so(m.Shape())); return s if s.volume > 0 else Solid(kit._so(s.wrapped.Reversed()))
def soft(q, d, tangents=None, n=10, turn=13):
    """cable along a spline: stations where it has turned 13 degrees or run a twelfth of its length"""
    e = Edge.make_spline([Vector(*tuple(p)) for p in q], tangents=tangents) if tangents else Edge.make_spline([Vector(*tuple(p)) for p in q]); m = max(60, 24*len(q)); p = np.array([tuple(e.position_at(i/m)) for i in range(m+1)]); t = np.diff(p, axis=0); l = np.linalg.norm(t, axis=1); t /= l[:, None]; k = [0]; a = run = 0.
    for i in range(1, m):
        a += math.degrees(math.acos(min(1, max(-1, float(t[i]@t[i-1]))))); run += l[i-1]
        if a > turn or run > l.sum()/12: k.append(i); a = run = 0.
    return strand(p[k+[m]] if m-k[-1] > 1 or len(k) == 1 else p[k[:-1]+[m]], d, n)
def wirebend(q, d, r, n=8, k=3):
    """rod through corner points, bent with radius r"""
    q = [np.array(p, float) for p in q]; o = [q[0]]
    for a, b, c in zip(q, q[1:], q[2:]):
        u = (a-b)/np.linalg.norm(a-b); v = (c-b)/np.linalg.norm(c-b); h = math.acos(max(-1, min(1, u@v)))/2; f = r/math.tan(h); w = (u+v)/np.linalg.norm(u+v); m = b+w*(r/math.sin(h)); A = b+u*f-m; B = b+v*f-m; g = math.pi-2*h
        o += [m+(A*math.sin(g*(1-i/k))+B*math.sin(g*i/k))/math.sin(g) for i in range(k+1)]
    return strand(o+[q[-1]], d, n)
def turns(r, p, n, d, z0=0.):
    """one layer of rope on a drum: n turns side by side, each a round of its own on a common tube"""
    q = [(r-d*.28, z0), (r-d*.28, z0+n*p)]
    for i in range(n-1, -1, -1): q += [(r+d/2*math.sin(t), z0+p*(i+.5)-p/2*math.cos(t)) for t in (math.pi*.97, math.pi*.78, math.pi*.5, math.pi*.22)]
    return kit.rev(q+[(r+d/2*math.sin(.03*math.pi), z0)])

# ---- a section that has not changed comes from the disk
STORE_ = str(pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew')))/'deck_store')+'/'; STORE = pathlib.Path(STORE_)
def load(h):
    from OCP.BinTools import BinTools; from OCP.TopoDS import TopoDS_Shape; from OCP.TopAbs import TopAbs_ShapeEnum
    t = TopoDS_Shape(); BinTools.Read_s(t, STORE_+h+'.bin'); return Compound(t) if t.ShapeType() == TopAbs_ShapeEnum.TopAbs_COMPOUND else Solid(t)
def section(name, *a):
    """runs a section, or reads what it gave last time: [name, material, what, held, coat, hash of the solid, places]"""
    from OCP.BinTools import BinTools; from OCP.gp import gp_Trsf
    me = globals()[name]; src = open(__file__).read(); own = inspect.getsource(me); rest = src
    for q in SECTIONS+('main_floor', 'upper', 'ladder', 'parts'): rest = rest.replace(inspect.getsource(globals()[q]), '')
    k = hashlib.sha1((own+rest+repr(a)).encode()+repr(sorted(P.overrides.items())).encode()+b''.join((HERE/x).read_bytes() for x in ('kit.py', 'layout.py', '../cad/params.py'))).hexdigest(); f = STORE/f'{name}{"".join(map(str, a))}.json'
    if f.exists():
        d = json.loads(f.read_text())
        if d['key'] == k and all((STORE/(r[5]+'.bin')).exists() for r in d['rows']): return d['rows']
    pool = Pool(); me(pool, *a); rows = []; STORE.mkdir(parents=True, exist_ok=True)
    for n, e, q, l in pool.groups():
        t = STORE/f'tmp{os.getpid()}'; BinTools.Write_s(q.wrapped, str(t)); h = hashlib.sha1(t.read_bytes()).hexdigest()[:20]; os.replace(t, STORE/(h+'.bin'))
        rows.append([n, e['mat'], e['what'], e['held'], COAT.get(n), h, [[*x.position, *x.orientation] for x in l]])
    f.write_text(json.dumps(dict(key=k, rows=rows))); return rows

# ---- inside of the cover
def side(x, z, top, gap):
    """half width at height z, gap from the outer skin of the cover"""
    q = P.cover_half(top, gap); n = len(q[0])//2; X_ = []; Y = []
    for c in q[:-1]: o = np.argsort(c[:n, 2]); X_.append(np.interp(z, c[o, 2], c[o, 0])); Y.append(np.interp(z, c[o, 2], c[o, 1]))
    return float(np.interp(x, X_, Y))

# ---- panels
def polys(p): return [q for q in (p.geoms if hasattr(p, 'geoms') else [p]) if isinstance(q, Polygon) and q.area > 400]
def sheet(p, z, h):
    """a shapely polygon with holes, pushed up"""
    p = p.simplify(.2); w = lambda r: _poly([(x, y, z) for x, y in list(r.coords)[:-1]]); return _ext(_face(w(p.exterior), *[w(r) for r in p.interiors]), (0, 0, h))
def grate(p, z=0., h=30., pitch=41., cross=100., band=5.):
    """grating cut to any outline: bearing bars along x, banded edge"""
    x0, y0, x1, y1 = p.bounds; nx = max(1, round((x1-x0-2*band)/cross)); ny = max(1, round((y1-y0-2*band)/pitch)); dx, dy = (x1-x0-2*band+4)/nx, (y1-y0-2*band+4)/ny
    inner = p.buffer(-band, join_style=2); o = []
    for i in range(nx):
        for j in range(ny):
            c = sbox(x0+band+i*dx, y0+band+j*dy, x0+band+(i+1)*dx-4, y0+band+(j+1)*dy-4)
            q = c if inner.contains(c) else c.intersection(inner)
            for r in polys(q):
                if r.area > 500 and r.buffer(-3).area > 60: o.append(r)
    m = [list(p.exterior.coords)[:-1]]+[list(r.coords)[:-1] for r in p.interiors]+[list(r.exterior.coords)[:-1] for r in o]
    w = [_poly([(x, y, z) for x, y in q]) for q in m]; return _ext(_face(w[0], *w[1:]), (0, 0, h))
_same = {}
def rect_grate(L, w, h=30.):
    k = (round(L, 1), round(w, 1), h)
    if k not in _same: _same[k] = grate(sbox(-L/2, -w/2, L/2, w/2), h=h)
    return _same[k]
def rect_plate(L, w):
    k = ('p', round(L, 1), round(w, 1))
    if k not in _same: _same[k] = plate_of(sbox(-L/2, -w/2, L/2, w/2))
    return _same[k]
def plate_of(p):
    """chequered plate 6 mm with a stiffening frame below, lifting holes near two edges; top at 0"""
    x0, y0, x1, y1 = p.bounds; c = p.centroid; q = p
    for s in (1, -1):
        h = LineString([(c.x+s*((x1-x0)/2-90), c.y-14), (c.x+s*((x1-x0)/2-90), c.y+14)]).buffer(9, quad_segs=3)
        if p.buffer(-40).contains(h): q = q.difference(h)
    a = sheet(polys(q)[0], -6, 6); r = p.buffer(-12, join_style=2)
    if r.is_empty or r.geom_type != 'Polygon': return _all(a)
    k = r.difference(r.buffer(-6, join_style=2)); return _all(a, *[sheet(u, -30, 24) for u in polys(k)])

@kit.part
def clip():
    """saddle clip over two bearing bars, its screw goes down between them"""
    return _all(_ext(_face(_poly([(x, -15, z) for x, z in ((-38, 0), (-14, 0), (-10, -10), (10, -10), (14, 0), (38, 0), (38, 3), (12, 3), (8, -7), (-8, -7), (-12, 3), (-38, 3))])), (0, 30, 0)), kit.bolt(8, 32.8, 'hex').moved(T(0, 0, -7)))
@kit.part
def screw(L=40): return kit.bolt(10, L, 'button')
def snap(q, x, y, pitch=41., cross=100., band=5.):
    """the middle of the opening of a grating (see grate) nearest to x, y"""
    x0, y0, x1, y1 = q; nx = max(1, round((x1-x0-2*band)/cross)); ny = max(1, round((y1-y0-2*band)/pitch)); dx, dy = (x1-x0-2*band+4)/nx, (y1-y0-2*band+4)/ny; i = min(nx-1, max(0, round((x-x0-band+2)/dx-.5))); j = min(ny-1, max(0, round((y-y0-band+2)/dy-.5)))
    return x0+band+(i+.5)*dx-2, y0+band+(j+.5)*dy-2

def cells(region, xs, ys, kind):
    """cut the region into panels: number of the column and row, 'g' or 'p', outline, the full field. A sliver that no bar could hold is drawn in one piece with the panel beside it"""
    k_ = lambda i, j: kind((xs[i]+xs[i+1])/2, (ys[j]+ys[j+1])/2); cell = lambda i, j, j_: sbox(xs[i]+2, ys[j]+2, xs[i+1]-2, ys[j_+1]-2)
    good = lambda q: q.area >= 9000 and not q.buffer(-22).is_empty; thin = lambda q: min(q.bounds[2]-q.bounds[0], q.bounds[3]-q.bounds[1]) < 215
    for i in range(len(xs)-1):
        rows = {j: [q for q in polys(cell(i, j, j).intersection(region)) if good(q)] if k_(i, j) else [] for j in range(len(ys)-1)}; done = set()
        for j in rows:
            for q in [q for q in rows[j] if thin(q)]:
                for j_ in (j-1, j+1):
                    if j in done or j_ in done or j_ not in rows or k_(i, j_) != k_(i, j): continue
                    a, b = min(j, j_), max(j, j_); c = cell(i, a, b); w = [r for r in polys(c.intersection(region)) if r.contains(q.representative_point()) and good(r) and r.area > q.area*1.5]
                    if w and len(rows[j]) == 1 and len(rows[j_]) == 1: done |= {j, j_}; yield i, a, k_(i, j), w[0], c
        for j in rows:
            if j not in done:
                for q in rows[j]: yield i, j, k_(i, j), q, cell(i, j, j)
def deck_panels(pool, name, region, xs, ys, z, kind, tag=''):
    """kind(x, y) -> 'g' grating, 'p' chequered plate, None. Equal panels share one solid. Their clips and screws are set at the end, by hold_down"""
    for i, j, k, q, cell in cells(region, xs, ys, kind):
        full = q.area > cell.area*.9999; x0, y0, x1, y1 = q.bounds; m = T((xs[i]+xs[i+1])/2, (ys[j]+ys[j+1])/2, z)
        if k == 'g':
            pool('floor_grating'+tag, 'grating', rect_grate(xs[i+1]-xs[i]-4, ys[j+1]-ys[j]-4) if full else grate(q, z-30), m*T(0, 0, -30) if full else I, 'banded grating panel, bearing bars 5 x 30 along x every 41, lifted out for access below', 'four saddle clips')
        else:
            pool('floor_plate'+tag, GALV, rect_plate(xs[i+1]-xs[i]-4, ys[j+1]-ys[j]-4) if full else plate_of(q).moved(T(0, 0, z)), m if full else I, 'chequered plate 6 mm on a welded frame, with lifting holes', 'countersunk M10', coat=(.20, .19, .18))
def footprint(p, bands):
    """outlines, seen from above, of what a part has between two heights at each of its places; what is closed round counts as full unless it is wide. One list for every band"""
    q = flat(p.shape()); b = [v.bounding_box() for v in q]; O = [[] for _ in bands]; T_ = {}
    for l in p.at:
        R_ = np.array([tuple((l*Location(q_)).position) for q_ in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))]); M = (R_[1:]-R_[0]).T
        for k, (v, a) in enumerate(zip(q, b)):
            c = (np.array([*a.min])+np.array([*a.max]))/2; h = (np.array([*a.max])-np.array([*a.min]))/2; zc = R_[0, 2]+M[2]@c; zh = np.abs(M[2])@h
            for o, (z0, z1) in zip(O, bands):
                if zc+zh <= z0 or zc-zh >= z1: continue
                if k not in T_: V, F = v.tessellate(1., .5); T_[k] = np.array([tuple(u) for u in V]), np.array(F)
                V, F = T_[k]; t = (V@M.T+R_[0])[F]; lo, hi = t[..., 2].min(1), t[..., 2].max(1); w_ = (hi > z0) & (lo < z1) & (hi-lo < 150) & ((hi-lo < 40) | (np.ptp(t[..., :2], axis=1).max(1) < 60)); whole, t = t[w_], t[(hi > z0) & (lo < z1) & ~w_]; G = list(shapely.buffer(shapely.polygons(whole[..., :2]), .3, quad_segs=1)) if len(whole) else []
                for a_ in t:
                    for h_, up in ((z0, 1), (z1, -1)):
                        if (up*(a_[:, 2]-h_) >= 0).all(): continue
                        c_ = []
                        for u, w in zip(a_, np.roll(a_, -1, 0)):
                            du, dw = up*(u[2]-h_), up*(w[2]-h_)
                            if du >= 0: c_.append(u)
                            if du*dw < 0: c_.append(u+(w-u)*du/(du-dw))
                        a_ = np.array(c_)
                        if len(a_) < 3: break
                    if len(a_) >= 3: G.append(MultiPoint(a_[:, :2]).convex_hull.buffer(.3, quad_segs=1))
                if G: g = unary_union(G); o += [Polygon(q_.exterior) if max(q_.bounds[2]-q_.bounds[0], q_.bounds[3]-q_.bounds[1]) < 700 else q_ for q_ in polys_(g)]
    return O
def polys_(p): return [q for q in (p.geoms if hasattr(p, 'geoms') else [p]) if isinstance(q, Polygon)]
def hold_down(P_, floor):
    """a clip for every grating, a screw for every plate: over a support, clear of all that stands there, one near each corner"""
    z, panels, sup = floor; on = [sbox(a, c, b, d) for a, b, c, d in FEET[z]]; under = []; who = ['neighbour']*len(on); below = []
    for d, L, h, l in GUESTS:          # neighbours' screws with head above and plate washer below
        if abs(h-z) < 60: g = [Point(x, y).buffer(d*1.2) for x, y in l]; on += g; who += ['screw of a neighbour']*len(g); g = [sbox(x-w, y-w, x+w, y+w) for w in [max(2*d-1, 26)] for x, y in l]; under += g; below += ['screw of a neighbour']*len(g)
    for p in P_:
        if re.match('floor_|landing_|guest_foot', p.name): continue
        a, b = footprint(p, ((z+.2, z+42), (z-44, z-30.3)))
        if not re.match('yaw_hatch|hatch_l', p.name): on += a; who += [p.name]*len(a)
        if not re.match('deck_(cross|joist|edge|outer)', p.name): under += b; below += [p.name]*len(b)
    from shapely.strtree import STRtree; A, B = STRtree(on), STRtree(under); clear = lambda t, L, g: not any(L[i].distance(g) < 1.5 for i in t.query(g.buffer(2)))
    sup = unary_union(sup); C, S = [], []
    for i, j, k, q, cell in panels:
        x0, y0, x1, y1 = q.bounds; W = []; w_ = q.buffer(-24, join_style=2)
        if k == 'g':
            nx = max(1, round((x1-x0-10)/100)); ny = max(1, round((y1-y0-10)/41)); dx, dy = (x1-x0-6)/nx, (y1-y0-6)/ny; inn = q.buffer(-5.5, join_style=2)
            for a in range(nx):
                for u in [q_ for q_ in (x0+23.5, x1-23.5, *np.arange(x0+5+a*dx+17, x0+5+(a+1)*dx-4-16, 5)) if x0+5+a*dx+16 < q_ < x0+5+(a+1)*dx-19]:
                    for b in range(ny):
                        v = y0+5+(b+.5)*dy-2
                        if sup.contains(Point(u, v)) and inn.contains(sbox(u-16, v-11, u+16, v+11)) and q.contains(sbox(u-15, v-38, u+15, v+38)): W.append((u, v, sbox(u-15.5, v-38.5, u+15.5, v+38.5)))
        else:
            c = q.centroid; hole = [LineString([(c.x+g*((x1-x0)/2-90), c.y-14), (c.x+g*((x1-x0)/2-90), c.y+14)]).buffer(24) for g in SIDES]
            for u in (x0+24.5, x1-24.5, *np.arange(x0+29.5, x1-29, 5)):
                for v in np.arange(y0+30, y1-29, 15):
                    if sup.contains(Point(u, v)) and w_.contains(Point(u, v)) and not any(h.contains(Point(u, v)) for h in hole): W.append((u, v, Point(u, v).buffer(10.5)))
        o = []; far = 90 if k == 'g' else 60
        for a, b in ((x0+26, y0+62), (x1-26, y1-62), (x1-26, y0+62), (x0+26, y1-62)):
            for u, v, g in sorted(W, key=lambda w: math.hypot(w[0]-a, w[1]-b)):
                if all(math.hypot(u-e, v-f) > far for e, f in o) and clear(A, on, g) and clear(B, under, Point(u, v).buffer(6)): o.append((u, v)); break
        if len(o) < (4 if q.area > 2.5e5 else 2): print(f'deck: panel {k} at z {z}, x {x0:.0f}..{x1:.0f}, y {y0:.0f}..{y1:.0f}: {len(o)} of 4 held, {len(W)} places over a support; in the way:', *sorted({who[i] for u, v, g in W for i in A.query(g) if on[i].intersects(g)} | {below[i]+' below' for u, v, g in W for i in B.query(g) if under[i].intersects(g)}), flush=True)
        (C if k == 'g' else S).extend(o)
    return [(z, C, S)]

# ---- handrails
RT, RK = 42.4, 33.7
@kit.part
def post(h, foot=True, knee=None):
    """tube 42.4 x 3.2, saddle for the top rail, holes for the knee rail; along x. knee=0: a post on its own with a cap"""
    kz = h*.52 if knee is None else knee; H = h-RT/2; t = kit.tube(RT/2, RT/2-3.2, H, 0)
    if kz: t = _one(t-rod((-60, 0, H), (60, 0, H), RT/2+.1)-rod((-60, 0, kz), (60, 0, kz), RK/2+.15))
    s = [t]+([] if kz else [kit.rev([(0, H), (RT/2+1, H), (RT/2+1, H+4), (RT/2-4, H+9), (0, H+10)])])
    s += [_one(kit.plate(120, 70, 10, 8).moved(T(0, 0, 0))-kit.cyl(RT/2+.05, 30, -5))] if foot else []
    return _all(*s)
@kit.part
def anchor(): return _all(kit.washer(12), kit.bolt(12, 34).moved(T(0, 0, 2)))
@kit.part
def sleeve(d): return kit.tube(d/2+3.2, d/2+.05, 46).moved(X).moved(T(-23, 0, 0))
@kit.part
def toe(L): return _all(cube(-L/2, L/2, -2.5, 2.5, 12, 112))
def rail(pool, pts, z, first=True, last=True, kick=True, pitch=1050, inward=1, h=1100, foot=True, chain=()):
    """a handrail through the corner points: top rail in one piece with bent corners, knee rail between, posts with feet and bolts, toe board. inward: side of the toe board"""
    p = [Vector(*q, 0) for q in pts]; Q = [Vector(a.X, a.Y, z+h-RT/2) for a in p]
    pool('rail_top', YEL, kit.pipe([tuple(q) for q in Q], RT, 90), I, 'top rail, tube 42.4, corners bent', 'welded to the posts')
    pool('rail_knee', YEL, kit.pipe([(a.X, a.Y, z+h*.52) for a in p], RK, 90), I, 'knee rail, tube 33.7', 'through the posts, welded')
    for i, (a, b) in enumerate(zip(p[:-1], p[1:])):
        d = b-a; L = d.length; u = d/L; ang = math.degrees(math.atan2(u.Y, u.X)); c0 = 130 if i > 0 else 0; c1 = 130 if i < len(p)-2 else 0; n = max(1, math.ceil((L-c0-c1)/pitch))
        for k in range(n+1):
            t = c0+(L-c0-c1)*k/n; q = a+u*t; l = T(q.X, q.Y, z, 0, 0, ang)
            if foot: pool('rail_post', YEL, post(h), l, 'handrail post with foot plate', 'two M12'); pool('rail_anchor', BOLT, anchor(), [l*T(s*44, 0, 10) for s in (1, -1)], 'M12 with washer, holds a post down', 'thread in the edge beam')
            else: pool('rail_post_side', YEL, _all(post(h+150, False).moved(T(0, 0, -150))), l, 'handrail post, bolted to the side of the edge beam', 'two M12')
        if kick:
            m = max(1, math.ceil(L/1600)); g = L/m
            for k in range(m): q = a+u*(g*(k+.5)); pool('toe_board', YEL, toe(round(g-6, 1)), T(q.X, q.Y, z, 0, 0, ang)*T(0, inward*(RT/2+3), 0), 'toe board 100 x 5: nothing rolls over the edge', 'clamped to the posts')
            for k in range(1, m): q = a+u*(g*k); pool('toe_joint', GALV, cube(-50, 50, 0, 4, 22, 102), T(q.X, q.Y, z, 0, 0, ang)*T(0, inward*(RT/2+3)+(2.5 if inward > 0 else -6.5), 0), 'cover plate over a joint of the toe board', 'two rivets')

# ================================================================ the decks
XS = [-3300+i*1100 for i in range(8)]                        # cross beams of the upper decks
COL_IN, COL_OUT = (-1100, 1100), (-2600, 3065, 4345)     # columns: inner row on the long girders at |y| 3895, outer row in the gaps between the zones below
def col_y(x, y): return min(y, 5815) if x < -2000 else y      # the lower cover is narrow in front
def yo(x, top=True, z=MEZZ, gap=355): return side(x, z, top, gap)
def upper_plan(s):
    xs = np.linspace(-3300, 4400, 15); out = [(x, min(yo(x, True, 5210), yo(x, True, 5460))) for x in xs]; edge = lambda x: float(np.interp(x, [a for a, _ in out], [b for _, b in out]))
    reg = Polygon([(-3300, 4050)]+out+[(4400, 4050)]); reg_ = Polygon([(x, s*y) for x, y in reg.exterior.coords])
    Q = [q for q in PEN_DECK if q[2]*s > 0]; reg_ = reg_.difference(unary_union(pen(Q)+[Point(x, y).buffer(d/2+14, quad_segs=6) for x, y, d in RISERS if y*s > 0]+[Point(x, y).buffer(r, quad_segs=6) for x, y, r in ROUND_DECK if y*s > 0])); rows = [4050, 4750, 5450, 6300]
    bars = []
    for x in XS: x_ = min(max(x, -3300+60), 4400-60); y1 = min(edge(x_-50), edge(x_+50))-91; bars += [(x_+a, x_+b, 4139, y1-1) for a, b in ((-43, -12), (12, 43))]
    for i in range(7): bars += [(max(XS[i], -3240)+60, min(XS[i+1], 4340)-60, y-22, y+22) for y in (4750, 5450)]
    return out, edge, reg_, rows if s > 0 else [-r for r in rows[::-1]], lambda x, y: 'g' if abs(y) < 5450 else 'p', [sbox(a, min(s*c, s*d), b, max(s*c, s*d)) for a, b, c, d in bars], Q
def upper(pool, s):
    m = lambda x, y, z, *r: T(x, s*y, z, *r); out, edge, reg_, ys, kind, _, Q = upper_plan(s)
    # inner edge beam: channel 230 with its web inboard, in two lengths with a bolted splice
    L = 7700/2
    for i in (0, 1):
        pool('deck_edge_beam', GALV, kit.channel(L-4, 230, 85, 10), m(-3300+i*L+(0 if s > 0 else L-4), 4050 if s > 0 else 4050, 5315, 0, 0, 0 if s > 0 else 180), 'edge beam of the upper deck, channel 230', 'bolted to the columns')
    pool('deck_splice', GALV, kit.plate(360, 160, 12, 4), m(550, 4050-.5, 5315, 90*s, 0, 0), 'splice plate of the edge beam', 'eight M16')
    pool('deck_bolt', BOLT, kit.bolt(16, 45), [m(550+a, 4037.4, 5315+b, 90*s, 0, 0) for a in (-140, -60, 60, 140) for b in (-45, 45)], 'M16 of the deck steelwork', 'nut and washer')
    # outer edge beam, follows the cover
    for a, b in zip(out[:-1:2], out[2::2]):
        p, q = Vector(a[0], s*(a[1]-2), 5315), Vector(b[0], s*(b[1]-2), 5315); d = q-p; an = math.degrees(math.atan2(d.Y, d.X)); l = (T(p.X, p.Y, p.Z, 0, 0, an) if s < 0 else T(q.X, q.Y, q.Z, 0, 0, an+180))*T(6, 0, 0)
        pool('deck_outer_beam', GALV, kit.channel(round(d.length-12, 1), 230, 85, 10), l, 'outer edge beam, follows the cover 350 mm inside its skin', 'bolted to the cross beams')
    # cross beams I 200 with end plates and bolts
    for i, x in enumerate(XS):
        x_ = min(max(x, -3300+60), 4400-60); e = min(edge(x_-50), edge(x_+50))-3; y1 = e-88; Lb = round(y1-4138, 0)
        pool('deck_cross_beam', GALV, kit.ibeam(Lb, 200, 100, 6, 9), m(x_, 4138, 5330, 0, 0, 90*s), 'cross beam I 200 every 1100 mm', 'fin plates, three M16 at each end')
        for y, L_ in ((4060.5, 170), (y1-90, e-11.5-y1+90)): pool('deck_fin_plate', GALV, cube(-5, 5, 0, round(L_, 0), -78, 78), m(x_+8.2, y if s > 0 else y+L_, 5328), 'fin plate: joins a cross beam to the edge beam', 'welded to the edge beam')
        for y in (4185, y1-45): pool('deck_bolt', BOLT, kit.bolt(16, 45), [m(x_+13.2, y, 5328+b, 0, 90, 0) for b in (-50, 0, 50)]); pool('deck_nut', BOLT, kit.nut(16), [m(x_-3.2, y, 5328+b, 0, -90, 0) for b in (-50, 0, 50)], 'nut M16', 'washer')
        for f in (.33, .67): pool('deck_stiffener', GALV, cube(-47, -3.2, -4, 4, -90, 90), [m(x_, 4138+f*Lb, 5330, 0, 0, r) for r in (0, 180)], 'web stiffener of a cross beam', 'welded')
    # secondary bars carry the edges of the panels
    for i in range(7):
        a, b = max(XS[i], -3240), min(XS[i+1], 4340)
        for y in (4750, 5450): pool('deck_joist', GALV, kit.box(round(b-a-112, 0), 60, 40, 4), m(a+56, y, 5410), 'joist between the cross beams under a joint of the panels', 'cleats')
    upstand(pool, Q, MEZZ)
    for x, y, d in RISERS:
        if y*s > 0: pool('riser_collar', YEL, less(_all(kit.tube(d/2+13, d/2+10, 100, -30), kit.tube(d/2+10, d/2+.5, 14, 40)), *([cube(43, 99, *sorted((s*39, s*99)), -.1, 99)] if abs(y) < 4700 else [])), T(x, y, MEZZ), 'collar with a rubber ring where a coolant riser passes the deck', 'welded to the panel')
    # panels
    deck_panels(pool, 'deck', reg_, XS, ys, MEZZ, kind, '_upper')
    # columns
    for x in COL_IN:
        column(pool, m, s, x, 3895, 5200, 0)
        pool('deck_seat', GALV, _all(cube(-90, 90, -70, 238, -16, 0), _ext(_face(_poly([(-6, 50, -16), (-6, 230, -16), (-6, 50, -170)])), (12, 0, 0))), m(x, 3895, 5200, 0, 0, 0 if s > 0 else 180), 'seat with a rib, carries the edge beam beside the column', 'welded to the column')
        pool('deck_bolt', BOLT, kit.bolt(16, 45), [m(x+a, 4100, 5184, 180, 0, 0) for a in (-50, 50)])
    for x in COL_OUT:
        e = edge(x)-52; y = col_y(x, e); column(pool, m, s, x, y, 5200, 0 if y < e else 1)
        if y < e:
            w = e+45-y; pool('deck_seat_long', GALV, _all(cube(-90, 90, -70, w, -16, 0), *[_ext(_face(_poly([(a, 50, -16), (a, w-10, -16), (a, 50, -240)])), (8, 0, 0)) for a in (-26, 18)]), m(x, y, 5200, 0, 0, 0 if s > 0 else 180), 'seat with two ribs: the cover narrows below, so the column stands further in than the edge beam', 'welded to the column'); pool('deck_bolt', BOLT, kit.bolt(16, 45), [m(x+a, e, 5184, 180, 0, 0) for a in (-60, 60)])
    for x in (-2900, 3300):                                    # brackets on the crane portals
        pool('portal_bracket', YEL, _all(cube(-90, 90, 0, 12, -260, 0), cube(-90, 90, 12, 290, -16, 0), *[_ext(_face(_poly([(a, 12, -16), (a, 280, -16), (a, 12, -240)])), (10, 0, 0)) for a in (-60, 50)]), m(x, 3850, 5200, 0, 0, 0 if s > 0 else 180), 'bracket on the portal post, carries the edge beam', 'four M20')
        pool('portal_bracket_bolt', BOLT, kit.bolt(20, 40), [m(x+a, 3862, 5200+b, -90*s, 0, 0) for a in (-75, 75) for b in (-60, -200)], 'M20 of the brackets', 'thread insert in the post')
    # rails: inner edge with a gate opening at the stair, both ends
    z = MEZZ; e0, e1 = edge(-3265)-60, edge(4365)-60; g0, g1 = 3390, 3990
    rail(pool, [(-3265, s*e0), (-3265, s*4085), (900, s*4085)], z, inward=s)
    rail(pool, [(2150, s*4085), (g0, s*4085)], z, inward=-s)
    rail(pool, [(g1, s*4085), (4365, s*4085), (4365, s*e1)], z, inward=-s)
    # loading place with a hinged gate of two leaves and a chain
    for x, r in ((925, 0), (2125, 180)): gate(pool, m(x, 4085, z, 0, 0, r), 585)
    gate(pool, m(g1-25, 4085, z, 0, 0, 180 if s > 0 else 180), 550)
def column(pool, m, s, x, y, top, kind):
    h = top-1290
    pool('deck_column', GALV, kit.box(h-16 if kind == 0 else h, 100, 100, 6), m(x, y, 1290, 0, -90, 0), 'column of the upper deck, hollow section 100 x 100', 'base plate, four M16')
    pool('column_foot', GALV, _all(kit.plate(200, 180, 20, 8), *[_ext(_face(_poly([(50, 0, 20), (92, 0, 20), (50, 0, 130)])), (0, 8, 0)).moved(RZ(a)*T(0, -4, 0)) for a in (0, 180)]), m(x, y, 1270), 'base plate with two gussets', 'four M16')
    pool('deck_bolt', BOLT, kit.bolt(16, 45), [m(x+a, y+b, 1290) for a in (-78, 78) for b in (-66, 66)])
def gate(pool, at, w):
    """a gate leaf, hinge at the origin, runs along +x"""
    p = [(30, 0, 160), (w-20, 0, 160), (w-20, 0, 1060), (30, 0, 1060)]; h = 1060
    pool('gate_leaf', YEL, _all(kit.pipe([(30, 0, 600), (30, 0, h), (w-20, 0, h), (w-20, 0, 160), (30, 0, 160), (30, 0, 600)], RK, 80), rod((46, 0, 600), (w-36, 0, 600), 13)), at, 'leaf of a gate in the handrail', 'two hinges')
    pool('gate_hinge', GALV, weld_up(rod((0, 0, -22), (0, 0, 22), 6), cube(3, 10.4, -4, 4, -14, 14), cube(-6.9, -3, -4, 4, -14, 14)), [at*T(3, 0, q) for q in (250, 960)], 'gate hinge with a rising pin: the gate falls shut', 'welded')
    pool('gate_latch', GALV, _all(cube(-24, 24, 17, 23, -40, 40), rod((-10, 29.6, 0), (60, 29.6, 0), 7), cube(-14, 14, 23, 36, -12, 12)), at*T(w-20, 0, 860), 'spring latch of the gate', 'two screws')

# ================================================================ main floor
FX = [-4300+1050*i for i in range(11)]+[6620]; FY = [0, 800, 1600, 2300, 3000, 3700, 4400, 5200, 5800, 6400]
# what the neighbours bring through the floors: x0, x1, y0, y1 (with their own size; the cut is 25 mm wider and gets an upstand)
PEN_FLOOR = [(2950, 3260, -300, 300), (2950, 3150, -1040, -600), (-3440, -3320, -3480, -3420)]
PEN_CAST = [(2950, 3060, -455, -400), (2950, 3060, 400, 455), (1620, 1880, -2620, -2380), (1820, 2025, 2215, 2390)]      # ribs and pads of the bedplate reach through the inner edge of the ring
MOUNT = [(-1000, 6241), (1000, 6312), (5900, 6178)]; HOIST = getattr(P, 'hoist_column', (6290, 3950, 200))      # feet of the cover, 160 x 160, and the columns of its own hoist, x, |y|, side (crew/cover.py draws them; layout.P may carry the three numbers for both): both stand on the girders and pass the floor
PEN_DECK = [(-2160, -1740, -5640, -5488), (65, 435, -5615, -5505), (1520, 1700, -5290, -5155), (-2720, -2600, 5245, 5355), (-2150, -1625, 5245, 5400), (-1325, -1165, 5255, 5345), (-1045, -815, 5255, 5345)]      # electrical, cables
ROUND_FLOOR = [(-500, -4500, 90), (2300, -4500, 90), (1700, -4315, 14)]+[(x, s*y, 22) for s in (1, -1) for x, l in ((5088, (3785, 3950, 4115)), (5465, (3785, 3950, 4115)), (5320, (3785, 4115))) for y in l]; ROUND_DECK = [(1290, 5530, 34.5), (1385, 5530, 34.5), (640, -5045, 28.5)]          # round holes for pipes and grommets of cooling and electrical: x, y, radius as cut
RISERS = [(3700, s*y, 114.3) for s in SIDES for y in (4600, 4960)]       # cooling, x, y, diameter, through the upper decks
def pen(L): return [sbox(a-25, c-25, b+25, d+25) for a, b, c, d in L]
def upstand(pool, L, z):
    for a, b, c, d in L:
        q = sbox(a-24, c-24, b+24, d+24); pool('upstand', YEL, sheet(q.difference(q.buffer(-4, join_style=2)), z-30, 100 if z == FLOOR else 69), I, 'upstand round a pipe or cable opening: keeps tools and oil on the floor', 'welded to the panel frame')
TOE_GAPS = [(-3925, 300), (-2600, 110)]+[(x, 100) for x, _ in MOUNT]      # feet of the front posts of the coolers, of a column and of the cover: x, half width
XR = 6620                                                    # rear edge of the main floor
def floor_edge():
    """the floor closes up to the ribs of the cover, 185 mm inside its skin"""
    xs = np.linspace(-4300, XR, 22); return xs, [min(yo(x, False, 1270, 232), yo(x, False, 1330, 232)) for x in xs]
def floor_region():
    xs, w = floor_edge()
    r = Polygon([*zip(xs, w), *zip(xs[::-1], [-q for q in w[::-1]])]); hole = unary_union([Point(0, 0).buffer(3690, quad_segs=18), sbox(-9000, -2300, 0, 2300)]+[Point(l.position.X, l.position.Y).buffer(306, quad_segs=6) for l in P.yaw_marks[0]])
    return r, hole
def main_plan():
    """outline of the floor in panels, and of the support bars under the joints"""
    r, hole = floor_region(); hatch = sbox(HATCH[0]-20, HATCH[2]-20, HATCH[1]+20, HATCH[3]+20); cut = [hole, hatch]
    for s in SIDES:
        for x in (-2900, 3300): cut.append(sbox(x-215, s*3750-215, x+215, s*3750+215))
        for x in COL_IN: cut.append(sbox(x-112, s*3895-102, x+112, s*3895+102))
        for x in COL_OUT: y = min(yo(x, True, 5210), yo(x, True, 5460))-52; cut.append(sbox(x-112, s*col_y(x, y)-102, x+112, s*col_y(x, y)+102))
    cut += [sbox(x-90, s*y-90, x+90, s*y+190) if s > 0 else sbox(x-90, -y-190, x+90, -y+90) for s in SIDES for x, y in MOUNT]+[sbox(HOIST[0]-HOIST[2]/2-18, s*HOIST[1]-HOIST[2]/2-18, HOIST[0]+HOIST[2]/2+18, s*HOIST[1]+HOIST[2]/2+18) for s in SIDES]
    cut += [Point(x, y).buffer(r, quad_segs=6) for x, y, r in ROUND_FLOOR]+pen(PEN_FLOOR)+[sbox(3370, min(s*3990, s*4200), 3700, max(s*3990, s*4200)) for s in SIDES]          # the last: back stays of the cooler portal
    reg = r.difference(unary_union(cut)); ys = [-y for y in FY[:0:-1]]+FY
    def kind(x, y):
        y = abs(y); return 'g' if (2300 < y < 4400 and x < 4200) or (y < 4400 and 2000 < x < 4100) or (x > 5150 and y < 4400) else 'p'
    sup = r.difference(unary_union(cut[:2]+[c.buffer(3) for c in cut[2:]]+[sbox(HOIST[0]-215, s*HOIST[1]-175, HOIST[0]+115, s*HOIST[1]+175) for s in SIDES])).buffer(-6); bars = []
    for x in FX:
        x_ = min(max(x, -4300+39), XR-39)
        for q in polys(sbox(x_-35, -7000, x_+35, 7000).intersection(sup)):
            if q.bounds[3]-q.bounds[1] > 90: bars.append((x_, q.bounds[1], q.bounds[3]))
    for x_, a, b in ((-2800, 2470, 3700), (-600, 3500, 4180), (600, 3560, 4180)):          # short bars from the girder inwards: the narrow panels beside the yaw ring have no joint over a bar
        for s in SIDES: bars += [(x_, q.bounds[1], q.bounds[3]) for q in polys(sbox(x_-35, min(s*a, s*b), x_+35, max(s*a, s*b)).intersection(sup)) if q.bounds[3]-q.bounds[1] > 90]
    return reg, ys, kind, bars
def main_floor(pool):
    reg, ys, kind, bars = main_plan(); upstand(pool, PEN_FLOOR[2:], FLOOR)
    deck_panels(pool, 'main', reg, FX, ys, FLOOR, kind)
    for x_, a, b in bars: pool('floor_support', GALV, kit.box(round(b-a, 0), 70, 30, 3), T(x_, a, 1285, 0, 0, 90), 'support bar 70 x 30 under the panel joints', 'welded to the girders')
    # yaw drive openings: sector hatches between the drives, a coaming round each
    dr = [l.position for l in P.yaw_marks[0]]; bars = unary_union([Point(p.X, p.Y).buffer(305, quad_segs=6) for p in dr]); ring = Point(0, 0).buffer(3684, quad_segs=18).difference(Point(0, 0).buffer(3040, quad_segs=18)).difference(bars).difference(unary_union(pen(PEN_FLOOR+PEN_CAST)))
    A = sorted(math.degrees(math.atan2(p.Y, p.X)) for p in dr); A = [a for a in A]
    for a, b in list(zip(A[:4], A[1:5]))+list(zip(A[5:9], A[6:10]))+[(A[4], A[5])]:
        n = 3 if b-a > 60 else 1
        for k in range(n):
            a0, a1 = a+(b-a)*k/n+.25, a+(b-a)*(k+1)/n-.25; w = Polygon([(0, 0)]+[(5000*math.cos(math.radians(t)), 5000*math.sin(math.radians(t))) for t in np.linspace(a0, a1, 6)])
            for q in polys(ring.intersection(w)):
                if q.area < 20000: continue
                pool('yaw_hatch', GALV, plate_of(q).moved(T(0, 0, FLOOR)), I, 'hinged plate over the yaw gear, between two yaw drives', 'two hinges and a turn latch', coat=(.20, .19, .18)); m_ = math.radians((a0+a1)/2); R = 3684; rp = next(r_ for r_ in (3140, 3340, 3540) if q.buffer(-60).contains(Point(r_*math.cos(m_), r_*math.sin(m_))) or r_ == 3540)
                pool('hatch_hinge', GALV, kit.hinge(110), [T(R*math.cos(m_+d), R*math.sin(m_+d), FLOOR, 0, 0, math.degrees(m_+d)) for d in (-.07, .07)], 'butt hinge of a floor hatch', 'six screws')
                pool('hatch_pull', 'stainless', kit.handle(120), T(rp*math.cos(m_), rp*math.sin(m_), FLOOR, 0, 0, math.degrees(m_)+90), 'pull handle of a floor hatch', 'two screws')
    pool('drive_coaming', YEL, kit.tube(300, 294, 150, -45), [T(p.X, p.Y, FLOOR) for p in dr], 'coaming round a yaw drive: keeps oil and tools out of the gear', 'welded to the hatch frame')
    # rail and toe boards round the opening before the bedplate
    for s in SIDES: rail(pool, [(-3080, s*2350), (-4265, s*2350), (-4265, s*4700)], FLOOR, inward=s, pitch=1200)
    rail(pool, [(XR-35, -5600), (XR-35, 5600)], FLOOR, inward=1)
    # toe angle along the cover
    xs, w = floor_edge()
    for s in SIDES:
        seg = []                                                       # open where a foot stands in the line
        for xa, xb in zip(xs[:-1], xs[1:]):
            c = [xa]+[v for q, h in TOE_GAPS if xa < q+h and q-h < xb for v in (max(xa, q-h), min(xb, q+h))]+[xb]; seg += [(a, b) for a, b in zip(c[::2], c[1::2]) if b-a > 60]
        for xa, xb in seg:
            ya, yb = np.interp([xa, xb], xs, w); d = math.hypot(xb-xa, yb-ya); an = math.degrees(math.atan2(yb-ya, xb-xa)); l = T(xa, ya-6, FLOOR, 0, 0, an) if s > 0 else T(xb, -yb+6, FLOOR, 0, 0, 180-an)
            pool('toe_angle', GALV, kit._ext(kit._face(kit._poly([(2, -50, 0), (2, 0, 0), (2, 0, 100), (2, -4, 100), (2, -4, 4), (2, -50, 4)])), (round(d-24, 0), 0, 0)), l*T(12, 0, 0), 'angle 100 x 50 along the cover: kick plate and edge of the floor', 'M10, two a piece'); pool('toe_screw', BOLT, screw(29.5), [l*T(d*next(g for g in (f, f+.12, f-.12, f+.2, f-.2) if all(abs((l*T(d*g, -28, 4)).position.X-x) > 75 for x in COL_OUT)), -28, 4) for f in (.25, .75)])

# ================================================================ letters
# strokes on a grid 4 wide and 6 high: letters do not depend on the fonts of the computer
_R = [(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)]; _P = [(0, 0), (0, 6), (2.8, 6), (4, 5.1), (4, 3.8), (2.8, 2.9), (0, 2.9)]; _C = [(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1)]
GLYPH = {'A': [[(0, 0), (2, 6), (4, 0)], [(.75, 2.1), (3.25, 2.1)]], 'B': [[(0, 0), (0, 6), (2.6, 6), (3.6, 5.2), (3.6, 4), (2.6, 3.2), (0, 3.2)], [(2.6, 3.2), (4, 2.3), (4, .9), (2.8, 0), (0, 0)]], 'C': [_C], 'D': [[(0, 0), (0, 6), (2.5, 6), (4, 4.6), (4, 1.4), (2.5, 0), (0, 0)]], 'E': [[(3.8, 6), (0, 6), (0, 0), (3.8, 0)], [(0, 3.1), (3.2, 3.1)]], 'F': [[(3.8, 6), (0, 6), (0, 0)], [(0, 3.1), (3.2, 3.1)]], 'G': [_C+[(4, 2.8), (2.4, 2.8)]],
 'H': [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3.1), (4, 3.1)]], 'I': [[(0, 0), (0, 6)]], 'J': [[(3.4, 6), (3.4, 1), (2.4, 0), (1, 0), (0, 1)]], 'K': [[(0, 0), (0, 6)], [(4, 6), (0, 2.4)], [(1.3, 3.6), (4, 0)]], 'L': [[(0, 6), (0, 0), (3.6, 0)]], 'M': [[(0, 0), (0, 6), (2.4, 2.4), (4.8, 6), (4.8, 0)]], 'N': [[(0, 0), (0, 6), (4, 0), (4, 6)]], 'O': [_R], 'P': [_P], 'R': [_P, [(2.2, 2.9), (4, 0)]],
 'S': [[(4, 5), (3, 6), (1, 6), (0, 5.1), (0, 4), (1, 3.2), (3, 2.8), (4, 2), (4, .9), (3, 0), (1, 0), (0, 1)]], 'T': [[(0, 6), (4, 6)], [(2, 6), (2, 0)]], 'U': [[(0, 6), (0, 1), (1, 0), (3, 0), (4, 1), (4, 6)]], 'V': [[(0, 6), (2, 0), (4, 6)]], 'W': [[(0, 6), (1.3, 0), (2.7, 4.4), (4.1, 0), (5.4, 6)]], 'X': [[(0, 0), (4, 6)], [(0, 6), (4, 0)]], 'Y': [[(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)]], 'Z': [[(0, 6), (4, 6), (0, 0), (4, 0)]],
 '0': [_R], '1': [[(0, 4.6), (1.6, 6), (1.6, 0)]], '2': [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 3.8), (0, 0), (4, 0)]], '3': [[(0, 5.2), (1, 6), (3, 6), (4, 5.2), (4, 4), (3, 3.2), (1.6, 3.2)], [(3, 3.2), (4, 2.3), (4, .9), (3, 0), (1, 0), (0, .9)]], '4': [[(3, 0), (3, 6), (0, 1.8), (4, 1.8)]], '5': [[(3.7, 6), (.3, 6), (0, 3.3), (2.8, 3.6), (4, 2.6), (4, 1), (3, 0), (1, 0), (0, .9)]],
 'k': [[(0, 0), (0, 6)], [(3, 4), (0, 1.6)], [(1, 2.5), (3.1, 0)]], 'g': [[(3, 4), (1, 4), (0, 3), (0, 1), (1, 0), (3, 0)], [(3, 4), (3, -1), (2.2, -2), (.4, -2)]], 'm': [[(0, 0), (0, 4)], [(0, 3.4), (1.2, 4), (2.3, 3.4), (2.3, 0)], [(2.3, 3.4), (3.5, 4), (4.6, 3.4), (4.6, 0)]], '/': [[(0, -.6), (2.6, 6.6)]]}
_txt = {}
def text(t, h, d=1., bold=True):
    """raised letters h high, centred, in the xy plane"""
    k = (t, h, d, bold)
    if k not in _txt:
        u = h/6; w = u*(.52 if bold else .4); x = 0; o = []
        for c in t:
            if c == ' ': x += 3.2; continue
            g = GLYPH[c]; W = max(p[0] for q in g for p in q); o.append(unary_union([LineString([((x+a)*u, (b-3)*u) for a, b in q]).buffer(w, quad_segs=2, cap_style=2, join_style=1) for q in g])); x += W+1.7
        _txt[k] = _all(*[sheet(translate(q, -(x-1.7)*u/2, 0), 0, d) for g in o for q in getattr(g, 'geoms', [g])])
    return _txt[k]
def sign(pool, at, t, w, h, size, bg='label_yellow', fg='plastic_black', name='sign'):
    """printed plate with letters and four rivets; at: centre, plate looks up z"""
    k = ('sign', w, h)
    if k not in _same: _same[k] = _all(kit.plate(w, h, 2, 8), *[kit.cyl(3.5, 1.4, 2, a*(w/2-10), b*(h/2-10)) for a in SIDES for b in SIDES])
    pool(name+'_plate', bg, _same[k], at, 'sign, printed plate with rivets', 'four rivets'); n = t.split('|')
    for i, q in enumerate(n): pool(name+'_letters', fg, text(q, size), at*T(0, ((len(n)-1)/2-i)*size*1.45, 2), 'letters of a sign', 'printed')

# ================================================================ crane
XP = (-2900, 3300); XT = 2650            # portals; the four-fall trolley for lifts inside stands aft of the bedplate
XH = XT+130                              # hook
def portals(pool):
    Lp = 9400-1300
    for x in XP:
        for s in SIDES:
            m = T(x, s*3750, 0)
            pool('portal_post', YEL, kit.box(Lp, 200, 200, 10), m*T(0, 0, 1300, 0, -90), 'post of the crane portal, hollow section 200 x 200', 'base plate, eight M24')
            pool('portal_foot', YEL, _all(_one(kit.plate(410, 410, 30, 12)-cube(-86, 86, -86, 86, -1, 31)) , *[_ext(_face(_poly([(100, 0, 30), (198, 0, 30), (198, 0, 44), (112, 0, 230), (100, 0, 230)])), (0, 12, 0)).moved(RZ(a)*T(0, q-6, 0)) for a in (0, 90, 180, 270) for q in (0,)]), m*T(0, 0, 1270), 'base plate with four gussets', 'eight M24')
            pool('portal_foot_bolt', BOLT, _all(kit.washer(24), kit.bolt(24, 70).moved(T(0, 0, 4))), [m*T(a, b, 1300) for a in (-160, -80, 80, 160) for b in (-160, 160)], 'M24 of a portal foot', 'nut below the girder flange')
            pool('portal_cap', YEL, kit.plate(200, 200, 12, 12), m*T(0, 0, 9400), 'cap of the post', 'welded')
            pool('portal_end_plate', YEL, cube(-160, 160, 0, 20, -260, 180), T(x, s*3610, 9250) if s > 0 else T(x, s*3630, 9250), 'end plate of the cross beam', 'ten M20'); pool('portal_seat', YEL, cube(-160, 160, 0, 20, -260, 180), T(x, s*3630, 9250) if s > 0 else T(x, s*3650, 9250), 'plate on the post for the end plate of the cross beam, wider than the post, so that the bolts pass beside it', 'welded to the post')
            PB = lambda q, r: [T(x+a, s*q, 9250+b, r*s, 0, 0) for a in (-134, 134) for b in (-210, -112, -66, 20, 76)]
            pool('portal_bolt', BOLT, kit.bolt(20, 70), PB(3610, 90), 'M20 of the portal frame', 'nut behind the plate of the post'); pool('portal_nut', BOLT, _all(kit.washer(20), kit.nut(20).moved(T(0, 0, 3.1))), PB(3650, -90), 'nut and washer of the portal frame, beside the post', 'torque')
            pool('portal_haunch', YEL, _ext(_face(_poly([(-7, 0, 0), (-7, 330, 0), (-7, 0, -240)])), (14, 0, 0)), T(x, s*3610, 9100, 0, 0, 180 if s > 0 else 0), 'haunch plate in the corner of the portal', 'welded')
        pool('portal_beam', YEL, kit.ibeam(7220, 300, 300, 11, 19), T(x, -3610, 9250, 0, 0, 90), 'cross beam of the portal, wide flange 300', 'end plates')
        pool('portal_stiffener', YEL, cube(-140, -6, -5, 5, -130, 130), [T(x, y, 9250, 0, 0, r) for y in (-2400, -1200, -130, 130, 1200, 2400) for r in (0, 180)], 'web stiffener of the portal beam', 'welded')
        pool('crane_hanger', YEL, _all(cube(-130, 130, -110, 110, 9000, 9018), cube(-130, 130, -110, 110, 9082, 9100), cube(-110, 110, -8, 8, 9018, 9082), *[cube(a-6, a+6, -90, 90, 9018, 9082) for a in (-60, 60)]), T(x, 0, 0), 'hanger between portal and crane beam', 'four M24 above, four below')
        UD = [T(x+a, b, 0) for a in (-98, 98) for b in (-78, 78)]          # the bolts come from the flanges of the two beams, the nuts sit between the plates of the hanger
        pool('crane_hanger_bolt', BOLT, _all(kit.washer(24), kit.bolt(24, 76).moved(T(0, 0, 4.1))), [m*T(0, 0, 8975, 180, 0, 0) for m in UD], 'M24 of the hangers, up through the flange of the crane beam', 'nut'); pool('crane_hanger_bolt_top', BOLT, _all(kit.washer(24), kit.bolt(24, 70).moved(T(0, 0, 4.1))), [m*T(0, 0, 9119) for m in UD], 'M24 of the hangers, down through the flange of the portal beam', 'nut')
        pool('crane_hanger_nut', BOLT, _all(kit.washer(24), kit.nut(24).moved(T(0, 0, 4.1))), [m*T(0, 0, 9018) for m in UD]+[m*T(0, 0, 9082, 180, 0, 0) for m in UD], 'nut and washer of a hanger bolt', 'torque')
    for s in SIDES:
        pool('portal_tie', YEL, kit.box(6200-200-32, 120, 120, 6), T(-2900+116, s*3750, 9290), 'tie between the two portals, carries lamps and light cables', 'end plates, four M16')
        for x, r in ((-2800, 0), (3200, 180)): pool('tie_plate', YEL, cube(0, 16, -90, 90, -90, 90), T(x, s*3750, 9290, 0, 0, r), 'end plate of the tie', 'four M16'); pool('deck_bolt', BOLT, kit.bolt(16, 45), [T(x, s*3750, 9290, 0, 0, r)*T(16, a, b, 0, 90, 0) for a in (-74, 74) for b in (-74, 74)])
        for x, r in ((-2800, 0), (3200, 180)): pool('portal_brace', YEL, kit.box(1000, 70, 70, 5), T(x, s*3750, 8500, 0, 0, r)*T(16, 0, 0, 0, -45, 0), 'knee brace of the portal', 'gussets, two M16'); pool('brace_gusset', YEL, _ext(_face(_poly([(0, -5, -90), (150, -5, 30), (150, -5, 150), (0, -5, 130)])), (0, 10, 0)), T(x, s*3750, 8500, 0, 0, r), 'gusset of the knee brace', 'welded')
STIFF = [-2955]+[x for x in range(-2535, 4600, 475) if abs(x-900) > 430]+[480, 1320, 4900]; ARMS = [-2955, -2060, -1110, -160, 480, 1320, 2215, 3165, 4115, 4900]
def crane_beam(pool):
    zc = RAIL_Z+240; a, j, b = -3120, 900, 5040
    pool('crane_beam', YEL, kit.ibeam(j-a-2, 480, 220, 14, 25), T(a, 0, zc), 'crane beam, front length: welded I 480 x 220', 'hangers on both portals'); pool('crane_beam', YEL, kit.ibeam(b-j-2, 480, 220, 14, 25), T(j+2, 0, zc))
    pool('crane_splice_web', YEL, cube(-230, 230, 0, 12, -170, 170), [T(j, 7.2, zc), T(j, -19.2, zc)], 'web splice plate of the crane beam', '24 M20'); pool('crane_splice_flange', YEL, cube(-300, 300, -108, 108, 0, 18), T(j, 0, zc+240), 'flange splice plate', 'twelve M20')
    pool('crane_splice_bolt', BOLT, kit.bolt(20, 66), [T(j+s*x, 19.2, zc+z, -90, 0, 0) for s in SIDES for x in (60, 150) for z in (-110, 0, 110)]+[T(j+s*x, y, zc+258) for s in SIDES for x in (70, 160, 250) for y in (-70, 70)], 'M20 of the splice', 'nut'); pool('crane_splice_nut', BOLT, kit.nut(20), [T(j+s*x, -19.2, zc+z, 90, 0, 0) for s in SIDES for x in (60, 150) for z in (-110, 0, 110)], 'nut M20', 'torque')
    pool('crane_stiffener', YEL, _ext(_face(_poly([(-5, 8, -160), (-5, 100, -160), (-5, 100, 150), (-5, 100, 214), (-5, 24, 214), (-5, 8, 198)])), (10, 0, 0)), [T(x, 0, zc, 0, 0, r) for x in STIFF for r in (0, 180)], 'web stiffener of the crane beam, stops short of the lower flange so that the wheels pass', 'fillet weld')
    pool('crane_rail', 'steel_machined', cube(0, (b-a)/2-2, -15, 15, 0, 22), [T(q, y, RAIL_Z+25) for q in (a, (a+b)/2) for y in (-78, 78)], 'flat rail for the trolley wheels, worn bright', 'welded to the lower flange')
    for x, r in ((a, 0), (b, 180)):
        l = T(x, 0, 0, 0, 0, r); pool('crane_end_stop', YEL, _all(*[cube(6, 26, *sorted((s*12, s*150)), RAIL_Z+48, RAIL_Z+300) for s in SIDES], cube(6, 26, -150, 150, RAIL_Z-70, RAIL_Z-2)), l, 'end stop of the crane beam', 'welded')
        pool('crane_buffer', 'rubber', kit.rev([(0, 0), (34, 0), (34, 8), (28, 14), (32, 40), (30, 62), (18, 74), (0, 76)]), [l*T(26, y, RAIL_Z+130, 0, 90, 0) for y in (-120, 120)], 'rubber buffer', 'M12 stud'); pool('crane_buffer_nut', BOLT, kit.nut(12), [l*T(6, y, RAIL_Z+130, 0, -90, 0) for y in (-120, 120)], 'nut of the buffer', 'spring washer')
    for s, x in ((1, 2452), (-1, 2452), (1, -1348), (-1, -1348)): sign(pool, T(x, s*8.2, zc+20, 90, 0, 180 if s > 0 else 0), 'SWL 5000 kg', 420, 110, 52, 'label', name='load_sign')
def trolley(pool):
    zr = RAIL_Z+47; R = 78; zw = zr+R; m = T(XT, 0, 0)
    pl = _one(kit.prism([(-340, 8420-8440), (340, 8420-8440), (340, 60), (250, 260), (-250, 260), (-340, 60)], 14)-[kit.cyl(18, 60, -20, x, zw-8440) for x in (-210, 210)])
    pool('trolley_plate', YEL, pl, [m*T(0, s*147+(7 if s > 0 else 7), 8440, 90, 0, 0) for s in SIDES], 'side plate of the hoist trolley', 'spacer bolts')
    pool('trolley_wheel', 'steel_machined', kit.rev([(18, 0), (R+10, 0), (R+10, 9), (R, 13), (R-1.5, 46), (34, 46), (34, 54), (18, 54)]), [m*T(x, s*134, zw, 90*s, 0, 0) for x in (-210, 210) for s in SIDES], 'flanged trolley wheel, tread worn bright', 'ball bearings on the axle')
    pool('trolley_axle', 'steel_machined', kit.rev([(0, -10), (17.8, -10), (17.8, 64), (12, 64), (12, 84), (0, 84)]), [m*T(x, s*90, zw, -90*s, 0, 0) for x in (-210, 210) for s in SIDES], 'wheel axle', 'castle nut'); pool('trolley_nut', BOLT, kit.nut(22), [m*T(x, s*154, zw, -90*s, 0, 0) for x in (-210, 210) for s in SIDES], 'nut of the wheel axle', 'split pin')
    pool('trolley_cross', YEL, kit.channel(280, 60, 40, 6), [m*T(x, -140, 8450, 0, 0, 90) for x in (-300, 0, 260)], 'cross member of the trolley', 'welded')
    pool('trolley_roller', 'steel_machined', kit.rev([(0, .1), (8, .1), (8, 34), (14, 34), (14, 62), (8, 62), (8, 68), (0, 68)]), [m*T(x, s*124.3, 8480) for x in (-280, 280) for s in SIDES], 'side guide roller at the edge of the lower flange', 'pin in the cross member'); 
    # travel drive
    pool('travel_motor', 'paint_blue', kit.motor(140, 240), m*T(-120, 330, 8570, 0, 0, 90)*T(0, 0, 0), 'travel motor with brake', 'flange, four M8'); pool('travel_gearbox', 'paint_blue', kit.gearbox(150, 150), m*T(-120, 165, 8570, 0, 0, 90), 'gearbox of the travel drive', 'flange')
    # hoist: drum between two end plates
    zd = 8120; x0, x1 = XT-330, XT+330; r = 160
    ep = _one(prism([(-245, -190), (245, -190), (245, 60), (150, 300), (-150, 300), (-245, 60)], 16)-kit.cyl(62, 40, -10))
    for x in (x0-16, x1): pool('hoist_end_plate', YEL, ep, T(x, 0, zd, 90, 0, 90), 'end plate of the hoist frame', 'cross bars, trolley plates')
    pool('hoist_cross_bar', YEL, kit.pipe([(x0, 0, 0), (x1, 0, 0)], 48), [T(0, s*205, zd-140) for s in SIDES]+[T(0, s*190, zd+125) for s in SIDES], 'cross bar between the end plates', 'M24 through'); pool('hoist_bar_nut', BOLT, kit.nut(24), [T(x, s*y_, zd+q, 0, b, 0) for s in SIDES for y_, q in ((205, -140), (190, 125)) for x, b in ((x0-16, -90), (x1+16, 90))], 'nut M24', 'spring washer')
    n = 30; p = 17; L = n*p; g = [(0, -40), (r+34, -40), (r+34, -26), (r, -24)]
    for i in range(n): g += [(r, i*p), (r-3.2, i*p+3.2), (r-4.6, i*p+p/2), (r-3.2, i*p+p-3.2)]
    g += [(r, L+2), (r, L+24), (r+34, L+26), (r+34, L+40), (0, L+40)]
    pool('hoist_drum', 'steel_machined', less(kit.rev(g), kit.cyl(r-24, L-10, 6)), T(XT-L/2, 0, zd, 0, 90, 0), 'rope drum of the hoist for lifts inside: 30 grooves hold 31 m of rope, on four falls the hook travels under 8 m (calculated)', 'bearings in the end plates')
    pool('hoist_rope_turns', 'hose_braid', turns(r+2.6, p, 20, 14), T(XT-L/2, 0, zd, 0, 90, 0), 'rope 14 mm on the drum', 'three clamps at the end')
    pool('rope_guide', 'bronze', weld_up(_one(kit.tube(r+21, r+12, 60)-cube(-300, 300, -300, -60, -5, 90)), rod((177*.564, 177*.826, 30), (224.3*.564, 224.3*.826, 30), 12)), T(XT+112, 0, zd, 0, 90, 0), 'rope guide ring: lays the rope in the grooves', 'runs in the groove, held by a lower cross bar')
    pool('hoist_motor', 'paint_blue', kit.motor(280, 400), T(x0-60, 0, zd, 0, 0, 180), 'hoist motor with brake', 'flange, eight M12'); pool('hoist_flange', YEL, kit.tube(170, 66, 44), T(x0-60, 0, zd, 0, 90, 0), 'lantern between motor and end plate', 'eight M12')
    pool('hoist_gearbox', 'paint_blue', kit.gearbox(330, 230), T(x1+18, 0, zd), 'planetary hoist gearbox', 'flange, sixteen M12')
    pool('hoist_control', 'cabinet', kit.junction_box(360, 260, 150), T(XT+5, -154.1, 8670, 90, 0, 0), 'hoist control box', 'four M8 on the trolley plate'); sign(pool, T(XT+5, -304.3, 8700, 90, 0, 0), '400 V', 110, 50, 24, name='volt_sign')
    # rope falls, sheaves, dead end
    zs = 7770; zb = 6760; xa, xb = XH-42, XH+42; w = 100
    falls = [((XT-L/2+20.5*p, r+4, zd), (xa, w, zb)), ((xa, -w, zb), (xa, -w, zs)), ((xb, w, zs), (xb, w, zb)), ((xb, -w, zb), (xb, -w, 7789.8))]
    pool('hoist_rope', 'hose_braid', _all(*[rod(p_, q_, 7) for p_, q_ in falls]), I, 'rope 14 mm, four falls', 'wedge socket at the dead end')
    sh = kit.rev([(20, -14), (40, -14), (40, -7), (88, -7), (93, -14), (112, -14), (100, -6), (95, 0), (100, 6), (112, 14), (93, 14), (88, 7), (40, 7), (40, 14), (20, 14)])
    an = math.degrees(math.atan2(2*w, 84)); pool('rope_sheave', 'cast_iron_painted', sh, [T(xa, 0, zb, 0, 90, 0), T(xb, 0, zb, 0, 90, 0)]+[T(XH, 0, zs, 0, 0, an-90)*T(0, 0, 0, 0, 90, 0)], 'rope sheave, groove polished by the rope', 'needle bearing')
    pool('hoist_sheave_strap', YEL, _all(*[cube(a, a+8, -30, 30, zs-60, 7899.9) for a in (-34, 26)]), T(XH, 0, 0, 0, 0, an-90), 'strap of the upper sheave', 'pin on the cross beam'); pool('hoist_cross_beam', YEL, less(weld_up(cube(XH-80, XH+80, -229, 229, 7900, 7922), *[cube(XH-80, XH+80, *sorted((s*197, s*213)), 7922, 7970) for s in SIDES]), *[rod((x0, s*205, zd-140), (x1, s*205, zd-140), 24.1) for s in SIDES], rod((XH-32, 153, 7980), (XH-33, 146, 7850), 14)), I, 'cross plate that carries the upper sheave and the dead end; the running fall passes a hole', 'welded to the lower bars of the frame')
    pool('sheave_pin', 'steel_machined', kit.rod((-50, 0, 0), (50, 0, 0), 19.5), [T(XH, 0, zs, 0, 0, an-90)], 'sheave pin', 'keeper plate')
    pool('wedge_socket', 'galvanised', _one(prism([(-26, 0), (26, 0), (16, -110), (-16, -110)], 36, -18)), T(xb, -w, 7899.9, 90, 0, 0), 'wedge socket at the dead end of the rope', 'pin'); 
    # hook block
    c = Polygon([(-150, 90), (150, 90), (150, -20), (90, -150), (-90, -150), (-150, -20)]).buffer(20); ck = sheet(c.difference(Point(0, 0).buffer(21)), 0, 12)
    HS = ((-130, 70), (130, 70), (-70, -130), (70, -130))
    pool('hook_block_cheek', 'paint_dark', ck, [T(XH+a, 0, zb, 90, 0, 90) for a in (-86, 74)], 'cheek plate of the hook block', 'sheave axle, four spacer bolts'); pool('hook_block_weight', YEL, ck, [T(XH+a, 0, zb, 90, 0, 90) for a in (-98, 86)], 'yellow weight plate: keeps the rope tight when the hook is empty', 'cheek plates')
    pool('hook_block_stripe', 'plastic_black', _one(prism([(-150, -70), (-110, -70), (30, 90), (-10, 90)], 1.5)), [T(XH+99, y, zb, 90, 0, 90) for y in (0, 110)]+[T(XH-98.6, -y, zb, 90, 0, -90) for y in (0, 110)], 'warning stripe', 'paint')
    pool('hook_block_axle', 'steel_machined', _one(rod((XH-98.3, 0, zb), (XH+98.3, 0, zb), 19.5)+rod((XH-129, 0, zb), (XH+129, 0, zb), 17.95)), I, 'axle of the two sheaves', 'a nut on each side'); pool('hook_block_nut', 'steel_machined', kit.nut(36), [T(XH+a, 0, zb, 0, b, 0) for a, b in ((98.5, 90), (-98.5, -90))], 'nut on the axle of the hook block', 'locking plate')
    pool('hook_block_spacer', BOLT, rod((XH-114, 0, 0), (XH+114, 0, 0), 8.95), [T(0, a, zb+b) for a, b in HS], 'spacer bolt of the hook block', 'nuts'); pool('hook_spacer_nut', BOLT, kit.nut(18), [T(XH+c, a, zb+b, 0, r, 0) for a, b in HS for c, r in ((98.5, 90), (-98.5, -90))], 'nut of a spacer bolt of the hook block', 'torque')
    pool('hook_crosshead', 'steel_machined', _one(cube(XH-61.8, XH+61.8, -38, 38, zb-227, zb-152)-kit.cyl(25, 200, zb-250, XH)), I, 'crosshead: lets the hook turn', 'trunnions in the cheeks'); pool('hook_strap', 'paint_dark', cube(-6, 6, -45, 45, zb-237, zb-60), [T(XH+a, 0, 0) for a in (-67.9, 67.9)], 'strap that carries the crosshead', 'welded to the cheek')
    pool('hook_nut', 'steel_machined', kit.nut(46), T(XH, 0, zb-152), 'hook nut on a thrust bearing', 'locking plate'); zh = zb-227
    A = [(0, 0, 112), (0, 0, 40), (0, 0, -30), (0, 0, -90), (0, 48, -150), (0, 70, -205), (0, 50, -262), (0, 0, -285), (0, -52, -262), (0, -74, -210)]
    pool('crane_hook_', 'paint_red', _all(soft([Vector(*q) for q in A], 44, n=16), rod((0, -74, -211), (0, -84, -178), 15), kit.cyl(33, 26, -50)), T(XH, 0, zh), 'forged hook, turns on a ball bearing', 'nut'); pool('hook_latch', 'zinc_flake', _all(_ext(_face(_poly([(-13, -4, -106), (-13, -80, -166), (-13, -80, -171), (-13, -2, -113)])), (26, 0, 0)), rod((-26, -3, -110), (26, -3, -110), 5)), T(XH, 0, zh), 'spring latch across the mouth of the hook', 'pin')
    # limit switch weight, load cell box
    pool('limit_weight', 'paint_red', _one(kit.tube(34, 11, 90)-cube(-5, 5, -60, 0, -5, 95)), T(xb, w, 7450), 'weight of the upper limit switch, slides on the rope', 'chain'); pool('limit_cord', 'stainless', rod((xb, w+28, 7540), (xb, w+60, 7839.9), 2), I, 'cord to the limit switch', 'shackle'); pool('limit_switch', 'plastic_grey', _all(kit.plate(50, 90, 60, 4), kit.gland(12).moved(T(25, 0, 30, 0, 90, 0))), T(xb, w+60, 7899.9, 180, 0, 0), 'upper limit switch', 'two M5')
def festoon(pool):
    y0 = 330; z = 8805; a, b = -3100, 5020; n = 14; X0, X1 = -2860, XT-520
    pool('festoon_track', GALV, _ext(_face(_poly([(0, -20, 0), (0, -20, 40), (0, 20, 40), (0, 20, 0), (0, 8, 0), (0, 8, 3), (0, 17, 3), (0, 17, 37), (0, -17, 37), (0, -17, 3), (0, -8, 3), (0, -8, 0)])), ((b-a)/2-2, 0, 0)), [T(a, y0, z), T((a+b)/2, y0, z)], 'C-rail of the festoon', 'arms on the crane beam'); pool('festoon_track_joint', GALV, kit.box(120, 47, 47, 3), T((a+b)/2-60, y0, z+20), 'joint sleeve of the C-rail', 'four set screws')
    for x in ARMS: pool('festoon_arm', GALV, _all(cube(-20, 20, 102, y0+30, 44, 49), cube(-20, 20, 100, 106, -30, 49), _ext(_face(_poly([(-3, 106, 44), (-3, 250, 44), (-3, 106, -26)])), (6, 0, 0))), T(x, 0, z), 'arm that carries the C-rail', 'welded to a stiffener'); pool('festoon_arm_bolt', BOLT, kit.bolt(10, 30), [T(x, y0+q, z+49) for q in (-12, 14)], 'M10 of the track', 'slot nut')
    xs = np.linspace(X0, X1, n+1)
    car = _all(cube(-32, 32, -3, 3, -46, 6), *[kit.cyl(9, 7).moved(T(q, c*3.2, 14, -90*c, 0, 0)) for q in (-20, 20) for c in SIDES], )
    pool('festoon_car', GALV, car, [T(x, y0, z) for x in xs], 'cable trolley in the C-rail', 'four rollers'); pool('festoon_saddle', 'plastic_black', _one(prism([(46*math.cos(t), 46*math.sin(t)-46) for t in np.linspace(0, math.pi, 13)], 108, -54)), [T(x, y0, z-46-0, 90, 0, 0) for x in xs], 'saddle: bends the cables gently', 'two M6'); pool('festoon_clamp', GALV, _all(*[cube(-18, 18, *sorted((s*3.2, s*54)), 22.2, 26) for s in SIDES]), [T(x, y0, z-46) for x in xs], 'clamp bars over the cables, one on each side of the trolley plate', 'two M6'); pool('festoon_bolt', BOLT, kit.bolt(6, 32), [T(x, y0+q, z-20) for x in xs for q in (-49, 49)], 'M6 that clamps the cables on the saddle', 'thread in the saddle')
    d = (X1-X0)/n
    for k, (dy, D, mt) in enumerate(((-34, 22, 'cable_black'), (-11.5, 16, 'cable_yellow'), (11.5, 16, 'cable_yellow'), (30, 14, 'cable_yellow'))):
        for v in range(3):
            sag = 620+45*v+25*k; e = 1.6*math.sin(2.1*k+v); ro = 46.4+D/2; ar = [(ro*math.sin(t), dy, ro*math.cos(t)-46) for t in (0, .25, .5, .8, 1.1, 1.5)]; q = [*ar, (62+D/2, dy+e, -260), (d*.36, dy+e, -sag+30), (d*.5+12*(v-1), dy-e, -sag), (d*.64, dy-e, -sag+32), (d-62-D/2, dy+e, -260), *[(d-x_, y_, z_) for x_, y_, z_ in ar[::-1]]]
            c = soft([Vector(*w) for w in q], D)
            pool('festoon_cable' if mt == 'cable_yellow' else 'festoon_cable_power', 'cable_yellow_green' if mt == 'cable_yellow' else mt, c, [T(xs[i], y0, z-46) for i in range(n) if (i*7+i//4) % 3 == v], 'control cable, hangs in loops from the cable trolleys' if mt == 'cable_yellow' else 'power cable of the hoist', 'clamped on every trolley', coat=(.75, .47, .02) if mt == 'cable_yellow' else None)
    pool('festoon_box', 'cabinet', kit.junction_box(220, 160, 110), wall(-2985, 330, 8626, 90)*T(0, 0, -55.9), 'junction box at the end of the festoon', 'bracket'); pool('festoon_box_bracket', GALV, weld_up(cube(-3085, -2885, 268, 274, 8546, 8774), cube(-3003, -2997, 7.2, 268, 8660, 8774)), I, 'bracket of the box', 'welded to the web')
    for k, (dy, D, ze) in enumerate(((-34, 22, 8445), (-11.5, 16, 8466), (11.5, 16, 8484))):
        ro = 46.4+D/2; ye = 154.3+D/2; pool('festoon_tail', 'cable_black', soft([Vector(*q) for q in [(X1+ro*math.sin(t), y0+dy, z-92+ro*math.cos(t)) for t in (0, .5, 1.05, 1.5)]+[(X1+75, y0+dy-10, 8620), (X1+110+12*k, y0+dy-55, 8520+8*k), (X1+190+8*k, ye+45, ze+22), (X1+290, ye, ze), (X1+360, ye, ze), (X1+430, ye, ze)]], D), I, 'tail from the last trolley to the hoist, under the travel drive', 'clips on the trolley plate')
def winch(pool):
    """service winch for lifts from the vessel through the floor hatch: one fall, drum at the front portal so that the rope runs long enough to lie straight in its grooves (2 degrees), sheave at the rear end of the beam"""
    y = -580; xd, zd = -2900, 8680; d, p = 13, 13.4; n = 40; L = n*p; r0 = 210; lay = [r0+d/2+11.3*i for i in range(3)]          # three layers: pi*(433+455.6+478.2)*40 = 172 m
    rt = lay[2]; z_top = zd+rt; xs, rs = 4700, 200; zs = z_top-rs-d/2; xf = xs+rs+d/2; zh = 4250
    W = 'drum of the service winch: 420 across, 40 turns in three layers hold 172 m of 13 mm rope (calculated from drum, layers and rope); on one fall that reaches from here to a vessel 150 m below, with three turns left. Load 2000 kg assumed'
    pool('winch_drum', 'paint_blue', less(kit.rev([(0, -L/2-30), (70, -L/2-30), (70, -L/2-16), (285, -L/2-16), (285, -L/2), (r0, -L/2), (r0, L/2), (285, L/2), (285, L/2+16), (70, L/2+16), (70, L/2+30), (0, L/2+30)]), kit.cyl(r0-24, L-8, -L/2+4)), T(xd, y, zd, 90, 0, 0), W, 'bearings in both side plates')
    pool('winch_rope_inner', 'hose_braid', kit.tube(r0+22, r0+.2, L-2, -L/2+1), T(xd, y, zd, 90, 0, 0), 'first two layers of the winch rope', 'wedge in the flange'); pool('winch_rope_turns', 'hose_braid', turns(rt, p, 36, d), T(xd, y, zd, 90, 0, 0)*T(0, 0, -L/2+4), 'third layer of the winch rope, 13 mm', 'lies in the valleys of the layer below')
    pl = _one(prism([(-330, 400), (330, 400), (330, 330), (170, -120), (100, -190), (-100, -190), (-170, -120), (-330, 330)], 16)-kit.cyl(72, 40, -10)); Y = (L/2+44, -L/2-44)
    pool('winch_side', YEL, pl, [T(xd, y+q+8, zd, 90, 0, 0) for q in Y], 'side plate of the winch frame', 'top plate, bolted to the portal beam'); pool('winch_bearing', 'cast_iron_painted', with_bolts(kit.rev([(40, 0), (120, 0), (120, 14), (84, 14.1), (80, 44), (40, 44)]), [kit.bolt(12, 30).moved(l) for l in kit.bolt_circle(102, 8, 14.1)]), [T(xd, y+Y[0]+8, zd, -90, 0, 0)], 'bearing housing of the drum', 'eight M12')
    pool('winch_top', YEL, cube(-345, 345, -L/2-70, L/2+70, 0, 20), T(xd, y, zd+400-.0), 'top plate of the winch frame', 'hangers on the portal beam')
    pool('winch_tie', YEL, rod((0, Y[1]+8, 0), (0, Y[0]-8, 0), 17), [T(xd+a, y, zd-140+b) for a, b in ((-280, 430), (280, 430))], 'tie bar between the side plates', 'nuts'); pool('winch_tie_nut', BOLT, kit.nut(24), [T(xd+a, y+q, zd+290, -90*k, 0, 0) for a in (-280, 280) for q, k in ((Y[0]+8, 1), (Y[1]-8, -1))], 'nut M24', 'spring washer')
    pool('winch_bolt', BOLT, _all(kit.washer(24), kit.bolt(24, 40).moved(T(0, 0, 4))), [T(x, y+q, zd+400, 180, 0, 0) for x in (-2990, -2810) for q in (-200, -70, 70, 200)], 'M24 of the winch frame', 'nut in the portal beam')
    pool('winch_gearbox', 'paint_blue', kit.gearbox(300, 220), T(xd, y+Y[1]-8, zd, 0, 0, -90), 'planetary gearbox of the winch', 'flange, sixteen M12'); pool('winch_motor', 'paint_blue', kit.motor(240, 380), T(xd, y+Y[1]-228-112, zd, 0, 0, -90), 'winch motor with brake', 'flange'); pool('winch_lantern', 'paint_blue', _one(kit.tube(140, 118, 111, .5)-cube(-60, 60, -200, 200, 25, 85)), T(xd, y+Y[1]-228, zd, 90, 0, 0), 'lantern round the coupling, with two windows', 'eight M10')
    pool('winch_press_roller', 'rubber', kit.tube(26, 12, L-30, -L/2+15), T(xd-rt-34, y, zd-20, 90, 0, 0), 'roller pressed on the rope: keeps slack turns in place', 'two spring arms'); pool('winch_press_arm', GALV, _one(prism(list(LineString([(0, 0), (18, 225)]).buffer(19, quad_segs=4).exterior.coords)[:-1], 6, -3)-kit.cyl(11.7, 20, -10)-kit.cyl(10.2, 20, -10, 18, 225)), [T(xd-rt-34, y+q, zd-20, 90, 0, 0) for q in (-L/2+8, L/2-8)], 'arm of the pressing roller', 'cross shaft with springs'); pool('winch_press_shaft', 'steel_machined', rod((0, -L/2-35.8, 0), (0, L/2+35.8, 0), 10), T(xd-rt-16, y, zd+205), 'cross shaft of the pressing roller', 'side plates of the winch'); pool('winch_press_axle', 'steel_machined', rod((0, -L/2+3, 0), (0, L/2-3, 0), 11.5), T(xd-rt-34, y, zd-20), 'axle of the pressing roller', 'its two arms')
    pool('winch_encoder', 'plastic_grey', kit.junction_box(110, 110, 80), T(xd, y+Y[0]+52, zd, -90, 0, 0), 'encoder and cam switches: stop the hook at both ends of its way', 'four M6'); pool('winch_control', 'cabinet', _all(kit.plate(400, 500, 180, 10), kit.plate(380, 480, 4, 8).moved(T(0, 0, 180))), T(-2900, -2700, 9100, 180, 0, 0), 'control box of the service winch', 'four M10 under the portal beam')
    pool('winch_cable', 'cable_black', soft([Vector(xd+51, y+Y[1]-471, zd+144), Vector(xd+88, y+Y[1]-471, zd+144), Vector(xd+130, y+Y[1]-530, zd+175), Vector(xd+130, -1700, zd+250), Vector(xd+120, -2000, 8960), Vector(xd+70, -2300, 9005), Vector(xd+40, -2380, 9010), Vector(xd+40, -2449.8, 9010)], 16), I, 'cable of the winch motor', 'glands')
    # rope along the beam, support rollers, sheave at the end, single fall
    pool('winch_rope', 'hose_braid', _all(rod((xd+82, y, z_top), (xs, y, z_top), d/2), rod((xf, y, zs), (xf, y, zh+330), d/2)), I, 'rope 13 mm: along the beam to the end sheave, then one fall through the hatch', 'wedge socket at the hook')
    for x in (-160, 2215): pool('rope_roller', 'plastic_black', kit.rev([(9, -55), (30, -55), (30, -46), (20, -40), (20, 40), (30, 46), (30, 55), (9, 55)]), T(x, y, z_top-d/2-20, 90, 0, 0), 'support roller of the winch rope', 'pin'); pool('rope_roller_arm', GALV, _all(cube(x-22, x+22, y+68, -102, z_top-64, z_top-54), cube(x-22, x+22, y-62, y+68, z_top-74, z_top-64), cube(x-14, x+14, y-62, y-57, z_top-64, z_top-10), cube(x-14, x+14, y+57, y+62, z_top-64, z_top-10)), I, 'arm of the support roller', 'welded to a stiffener'); axle(pool, 'rope_roller', 8.5, 62, [T(x, y, z_top-d/2-20, 0, 0, 180)], 'a support roller')
    pool('winch_sheave', 'cast_iron_painted', kit.rev([(26, -24), (60, -24), (60, -8), (170, -8), (176, -20), (rs+22, -20), (rs+4, -8), (rs-1, 0), (rs+4, 8), (rs+22, 20), (176, 20), (170, 8), (60, 8), (60, 24), (26, 24)]), T(xs, y, zs, 90, 0, 0), 'end sheave of the service winch, 400 across, with rope guard', 'roller bearings')
    pool('winch_cheek', YEL, _one(prism([(-190, 9000-zs-.5), (190, 9000-zs-.5), (120, -110), (-120, -110)], 14)-kit.cyl(25, 40, -10)), [T(xs, y+q, zs, 90, 0, 0) for q in (44, -30)], 'cheek plate of the end sheave', 'welded to the arm'); pool('winch_axle', 'steel_machined', _one(rod((0, -45.9, 0), (0, 45.9, 0), 24.5)+rod((0, -82, 0), (0, 82, 0), 20.95)), T(xs, y, zs), 'axle of the end sheave with load pin', 'a nut on each side'); pool('winch_axle_nut', 'steel_machined', kit.nut(42), [T(xs, y+46.1, zs, -90, 0, 0), T(xs, y-46.1, zs, 90, 0, 0)], 'nut on the axle of the end sheave', 'locking plate')
    pool('winch_arm', YEL, kit.box(742, 140, 90, 10), T(xs, 115, 9046, 0, 0, -90), 'arm across the crane beam, carries the end sheave', 'four M20 through the top flange'); pool('winch_arm_bolt', BOLT, kit.bolt(20, 130), [T(xs+a, q, 9091) for a in (-48, 48) for q in (-75, 75)], 'M20 through the arm and the top flange', 'nut')
    pool('winch_rope_guard', GALV, _one(kit.tube(rs+34, rs+28, 60, -30)-cube(-400, 400, -400, 20, -40, 40)-cube(-400, -20, -400, 400, -40, 40)), T(xs, y, zs, 90, 0, 0), 'guard: the rope cannot jump off the sheave', 'cheek plates')
    # hook with ball weight, parked over the hatch
    pool('winch_socket', GALV, _all(_one(prism([(-24, 0), (24, 0), (14, 120), (-14, 120)], 34, -17)-kit.rod((0, 60, 0), (0, 130, 0), 6.6)), cube(-10, 10, -30, 0, -8, 8)), T(xf, y, zh+215, 90, 0, 0), 'wedge socket', 'pin'); pool('winch_ball', YEL, _all(_one(Solid.make_sphere(110, Plane(origin=(0, 0, 90)))-cube(-200, 200, -200, 200, 186, 300)), kit.cyl(34, 30, 180), kit.cyl(30, 60, -50)), T(xf, y, zh), 'ball weight 40 kg: pulls the empty rope down', 'swivel')
    A = [(0, 0, 6), (0, 0, -30), (0, 0, -70), (0, 36, -112), (0, 52, -154), (0, 36, -198), (0, 0, -214), (0, -40, -196), (0, -56, -158)]
    pool('winch_hook', 'paint_red', _all(soft([Vector(*q) for q in A], 34, n=16), rod((0, -56, -159), (0, -64, -132), 11)), T(xf, y, zh-46), 'swivel hook 2000 kg', 'ball bearing'); pool('winch_latch', BOLT, _ext(_face(_poly([(-10, -4, -80), (-10, -62, -124), (-10, -62, -129), (-10, -2, -87)])), (20, 0, 0)), T(xf, y, zh-46), 'latch', 'spring pin')
    pool('winch_block_lamp', 'plastic_red', kit.rev([(0, 0), (22, 0), (22, 16), (14, 26), (0, 28)]), [T(xf, y, zh+90)*RZ(a)*T(0, 107.5, 0, -90, 0, 0) for a in (0, 180)], 'lamp on the ball: seen from the vessel at night', 'four screws')
    sign(pool, T(xs, y-44.5, zs+100, 90, 0, 0), 'SWL 2000 kg', 230, 60, 24, 'label', name='load_sign')
def pendant(pool):
    x, y, zt, zb = XT+690, 640, 8440, 2760
    pool('pendant_arm', YEL, weld_up(kit.box(580, 50, 50, 4).moved(T(XT+345, 165, 8432, 0, 0, 54)), cube(XT+270, XT+355, 154.1, 172, 8411, 8453)), I, 'arm of the pendant', 'welded to the trolley'); q = [(x+20, y-20, zt), (x+4, y, zt-900), (x, y+6, 5200), (x-3, y-4, 3600), (x, y, zb+330), (x, y, zb+240.6)]
    pool('pendant_cable', 'cable_black', soft([Vector(*p) for p in q], 18), I, 'cable of the pendant control', 'steel wire beside it'); pool('pendant_wire', 'stainless', rod((x+20, y+0, zt), (x+8, y+14, zb+262), 2), I, 'wire that takes the weight', 'thimble'); pool('cable_tie', 'plastic_black', kit.cable_tie(24), [T(x+6, y+6, z, 0, 90, 30*i) for i, z in enumerate(range(3300, 8200, 350))], 'cable tie', '')
    pool('pendant_body', YEL, _all(kit.plate(78, 260, 62, 12)), T(x, y, zb+110, 90, 0, 20)*T(0, 0, -31), 'pendant control', 'cable gland'); m = T(x, y, zb+110, 90, 0, 20)*T(0, 0, 31)
    pool('pendant_button', 'plastic_black', kit.rev([(0, 0), (12, 0), (12, 5), (10, 8), (0, 8)]), [m*T(a, b, 0) for a in (-17, 17) for b in (-90, -50, -10)], 'push button: up, down, forward, back, slow, fast', 'nut behind'); pool('pendant_stop', 'plastic_red', kit.rev([(0, 0), (12, 0), (12, 10), (19, 12), (19, 20), (14, 25), (0, 26)]), m*T(0, 60, 0), 'stop button of the pendant', 'nut behind'); pool('pendant_gland', 'plastic_black', kit.rev([(9.2, 0), (24, 0), (22, 20), (14, 60), (11, 100), (9.2, 100)]), T(x, y, zb+240.1), 'rubber sleeve against kinks', 'gland')

# ================================================================ chains, second hoist
@kit.part
def link(p, d):
    """chain link, pitch p, wire d; lies along x"""
    r = d*.95+.15*d; a = p/2-r+d/2+.0; a = max(a, .1); w = Wire([Edge.make_line((-a, r, 0), (a, r, 0)), Edge.make_three_point_arc((a, r, 0), (a+r, 0, 0), (a, -r, 0)), Edge.make_line((a, -r, 0), (-a, -r, 0)), Edge.make_three_point_arc((-a, -r, 0), (-a-r, 0, 0), (-a, r, 0))])
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
    s = Solid(kit._so(BRepOffsetAPI_MakePipe(w.wrapped, _face(Wire([Edge.make_circle(d/2, Plane(origin=(0, r, 0), z_dir=(1, 0, 0)))]).wrapped)).Shape())); return s if s.volume > 0 else Solid(kit._so(s.wrapped.Reversed()))
def chain(pool, name, pts, p=30, d=7, mats=('galvanised',)):
    """links along a curve through the points"""
    c = Edge.make_spline([Vector(*q) for q in pts]) if len(pts) > 2 else Edge.make_line(Vector(*pts[0]), Vector(*pts[1])); n = max(2, round(c.length/p))
    for i in range(n):
        t = (i+.5)/n; o, u = c.position_at(t), c.tangent_at(t); ref = Vector(0, 0, 1) if abs(u.Z) < .9 else Vector(1, 0, 0); pl = Plane(origin=o, x_dir=u, z_dir=u.cross(ref).normalized().cross(u))
        k = i % len(mats); pool(name if k == 0 else name+'_'+str(k+1), mats[k], link(p, d), pl.location*RX(90*(i % 2)+8*math.sin(i)), 'chain link', 'its neighbours')
def sag(p, q, s, n=5): p, q = Vector(*p), Vector(*q); return [tuple(p+(q-p)*(i/n)-Vector(0, 0, s*4*(i/n)*(1-i/n))) for i in range(n+1)]
def chain_hoist(pool):
    x, y = 3300, -2050; zt = 9100+19; m = T(x, y, 0)
    pool('chain_trolley_plate', 'paint_dark', _all(prism([(-110, -120), (110, -120), (110, 40), (70, 90), (-70, 90), (-110, 40)], 8)), [m*T(s*164-(0 if s < 0 else 8)+(0), 0, zt-20, 90, 0, 90) for s in SIDES], 'side plate of the small trolley', 'spacer tube'); pool('chain_trolley_wheel', 'steel_machined', kit.rev([(0, 0), (36, 0), (36, 5), (30, 8), (28, 30), (0, 30)]), [m*T(s*(150), b, zt+29, 0, -90*s, 0) for s in SIDES for b in (-62, 62)], 'wheel of the small trolley', 'axle stub')
    pool('chain_trolley_bar', 'steel_machined', rod((-172, 0, 0), (172, 0, 0), 14), m*T(0, 0, zt-110), 'load bar between the trolley plates', 'nuts'); zb = 8861.4
    pool('chain_hoist_body', YEL, _all(cube(-95, 95, -90, 90, zb-90, zb+90), _one(prism([(-45, zb+90), (45, zb+90), (45, zb+104), (20, zt-110), *[(20*math.cos(t), zt-110+20*math.sin(t)) for t in np.linspace(.3, math.pi-.3, 7)], (-20, zt-110), (-45, zb+104)], 24, -12).moved(Location((0, 0, 0), (0, 0, 90))*Location((0, 0, 0), (90, 0, 0)))-rod((-30, 0, zt-110), (30, 0, zt-110), 14.4))), m, 'body of the 500 kg chain hoist', 'lug on the load bar', coat=(.80, .22, .02)); pool('chain_hoist_motor', YEL, kit.motor(170, 230), m*T(0, 90, zb, 0, 0, 90)); pool('chain_hoist_cover', 'plastic_black', _all(kit.plate(170, 170, 60, 24)), m*T(0, -90, zb, 90, 0, 0), 'gear cover', 'four screws')
    pool('chain_hoist_motor', YEL, kit.motor(170, 230), [], 'motor of the chain hoist', 'flange', coat=(.80, .22, .02)); chain(pool, 'hoist_chain', [(x-30, y, zb-98), (x-30, y, 7347)], 27, 8, ('zinc_flake',)); 
    pool('chain_hook', 'paint_red', _all(soft([Vector(*q) for q in ((0, 0, 0), (0, 0, -40), (0, 24, -80), (0, 30, -112), (0, 0, -140), (0, -32, -120), (0, -36, -100))], 20), kit.cyl(24, 60, -10)), T(x-30, y, 7290), 'hook with latch', 'chain pin')
    pool('chain_bag', 'webbing', _all(_one(prism([(-90, -70), (90, -70), (90, 70), (-90, 70)], 300)-cube(-86, 86, -66, 66, 4, 400)), rod((-90, -70, 300), (90, -70, 300), 5), rod((-90, 70, 300), (90, 70, 300), 5)), m*T(120, 0, zb-420), 'bag for the slack chain', 'two shackles', coat=(.03, .05, .12)); chain(pool, 'hoist_chain', sag((x+30, y, zb-98), (x+110, y, zb-330), 40), 27, 8, ('zinc_flake',))
    pool('chain_pendant_cable', 'cable_black', soft([Vector(x-60, y-120, zb-85.2), Vector(x-60, y-122, zb-160), Vector(x-62, y-190, 8000), Vector(x-60, y-226, 6000), Vector(x-60, y-226, 3400), Vector(x-60, y-226, 2900.2)], 13), I, 'control cable of the chain hoist', 'gland'); pool('chain_pendant', YEL, kit.plate(58, 180, 46, 14), T(x-60, y-203, 2810, 90, 0, 0), 'control of the chain hoist', 'cable'); pool('pendant_button', 'plastic_black', kit.rev([(0, 0), (12, 0), (12, 5), (10, 8), (0, 8)]), [T(x-60, y-249, 2810+q, 90, 0, 0) for q in (-40, 0, 40)])

# ================================================================ crane hatch
def hatch(pool):
    x0, x1, y0, y1 = HATCH; z = FLOOR; L = x1-x0; w = y1-2
    for s in SIDES:
        pool('hatch_frame', GALV, _all(cube(x0-14, x1+14, *sorted((s*(y1+4), s*(y1+12))), z-60, z), cube(*((x0-14, x0-6) if s > 0 else (x1+6, x1+14)), -y1-4, y1+4, z-60, z)), I, 'frame of the crane hatch, flat 60 x 8 on edge', 'welded to the girders')
        # leaf stands open, hinged at the long edge
        a = 96; m = T((x0+x1)/2, s*(y1+34), z+22, 0, 0, 0 if s > 0 else 180)*RX(-a)             # leaf plane: local y from the hinge inwards when shut
        pool('hatch_leaf', GALV, _all(_one(cube(-L/2+4, L/2-4, -w+8, -20, -6, 0)-[cube(q-60, q+60, -w+60, -w+95, -9, 3) for q in (-400, 400)])), m, 'leaf of the crane hatch, chequered plate 6 mm; stands open', 'three hinges, two gas springs, stay', coat=(.20, .19, .18))
        for q in np.linspace(-L/2+30, L/2-30, 4): pool('hatch_rib', GALV, cube(-4, 4, -w+30, -30, -56, -6), m*T(q, 0, 0), 'rib under the leaf', 'welded')
        for q in (-w+14, -w/2, -26): pool('hatch_rib_long', GALV, cube(-L/2+36, L/2-36, -4, 4, -44, -6), m*T(0, q, 0), 'long rib under the leaf', 'welded')
        for q in (-560, 0, 560): pool('hatch_leaf_hinge', GALV, _all(rod((-60, 0, 0), (-21, 0, 0), 13), rod((-19, 0, 0), (19, 0, 0), 13), rod((21, 0, 0), (60, 0, 0), 13), cube(-60, -21, -80, -10, -8, 6), cube(21, 60, -80, -10, -8, 6)), m*T(q, 0, 6), 'hinge of the hatch leaf', 'welded'); pool('hatch_hinge_lug', GALV, _all(cube(q-18, q+18, -14, 14, z, z+14)), T((x0+x1)/2, s*(y1+34), 0), 'lug of the hinge on the frame', 'welded')
        for q in (-640, 640):
            A_ = Vector((x0+x1)/2+q, s*(y1+96), z+60); B_ = (m*T(q*s, -520, 14)).position; d = B_-A_; u = d/d.length
            pool('gas_spring_tube', 'paint_dark', rod(tuple(A_+u*18), tuple(A_+u*(d.length*.58)), 14), I, 'cylinder of the gas spring', 'ball stud'); pool('gas_spring_rod', 'steel_ground', rod(tuple(A_+u*(d.length*.58)), tuple(B_-u*16), 6), I, 'rod of the gas spring', 'ball stud'); pool('gas_spring_eye', BOLT, Solid.make_sphere(15), [T(*tuple(A_)), T(*tuple(B_))], 'ball joint of the gas spring', 'M10 stud'); pool('gas_spring_foot', GALV, _all(cube(-20, 20, -20, 20, 0, 6), cube(-4, 4, -14, 14, 6, 44)), T(A_.X, A_.Y, z), 'foot of the gas spring', 'two M8')
        pool('hatch_pull', 'stainless', kit.handle(120), [m*T(q, -w+150, 0) for q in (-200, 200)])
        pool('hatch_bolt_', 'stainless', _all(rod((-70, 0, 0), (70, 0, 0), 8), cube(-40, -20, -14, 14, -14, 6), cube(20, 40, -14, 14, -14, 6), rod((10, 0, 0), (10, 0, 38), 5)), [m*T(q, -w+26, 14) for q in (-520, 520)], 'shoot bolt of the hatch leaf', 'two screws')
    rail(pool, [(5710, 1130), (4080, 1130), (4080, -1130), (5710, -1130)], z, inward=1)
    for s in SIDES: chain(pool, 'safety_chain', sag((5710, s*1092.3, z+1060), (5710, s*41, z+1010), 90, 6), 34, 7, ('paint_red', 'paint_white')); chain(pool, 'safety_chain', sag((5710, s*1092.3, z+560), (5710, s*41, z+540), 70, 6), 34, 7, ('paint_red', 'paint_white'))
    pool('chain_post', YEL, post(1100, knee=0), T(5710, 0, z), 'middle post, lifts out', 'socket in the floor'); pool('chain_eye', BOLT, kit.eyebolt(8), [T(5710, s*1108.6, z+q, 90*s, 0, 0) for s in SIDES for q in (1060, 560)]+[T(5710, s*21.4, z+q, -90*s, 0, 0) for s in SIDES for q in (1010, 540)], 'eye for the safety chain', 'M8 in the post')
    sign(pool, T(4056, 0, z+800, 90, 0, -90), 'CRANE HATCH|KEEP CLEAR', 420, 170, 44, name='sign')

# ================================================================ stairs and ladders
def stairs(pool):
    xt, xb, zt, zb = 3900, 4640, MEZZ-30, FLOOR; n = 17; H = zt-zb; al = math.degrees(math.atan2(H, xb-xt)); Ls = math.hypot(H, xb-xt); u = Vector(-(xb-xt)/Ls, 0, H/Ls)
    for s in SIDES:
        for y in (3500, 4030):
            f = 1 if y == 3500 else -1; l_ = T(xb-14, s*y, zb+6)*Location(Plane(origin=(0, 0, 0), x_dir=u, z_dir=(0, f*s, 0)))*RX(90)*T(-40, 0, 0); pool('stair_stringer', GALV, less(kit.channel(Ls, 180, 60, 7), cube(xb-600, xb+600, s*y-300, s*y+300, zb-300, zb+10).moved(l_.inverse())), l_, 'stringer of the steep stair, channel 180', 'foot plate, bolts to the landing')
            pool('stair_foot', GALV, cube(-110, 110, -60, 60, 0, 10), T(xb-20, s*(y-f*10), FLOOR), 'foot plate of a stringer', 'two M16'); pool('rail_anchor', BOLT, anchor(), [T(xb-20+a, s*(y-f*44), FLOOR+10) for a in (-80, 80)])
            o = 28 if f > 0 else -4; a0, a1 = Vector(xb+60, s*(y-f*o), zb+1000), Vector(xt+60, s*(y-f*o), zt+930)
            pool('stair_rail', YEL, kit.pipe([(xb+100, s*(y-f*o), zb+640), tuple(a0), tuple(a1), (xt-60, s*(y-f*o), zt+1080)], 38, 90), I, 'handrail of the stair', 'brackets on the stringer')
            for t in (1.5/18, 6.5/18, 11.5/18, 16.5/18): c = Vector(xb-14, 0, zb)+u*(Ls*t); w = a0+(a1-a0)*max(0, (t-.02)); pool('stair_rail_post', YEL, wirebend([(c.X+10, s*(y-f*13.7), c.Z), (c.X+104, s*(y-f*13.7), c.Z+20), (c.X+110, s*(y-f*o), c.Z+76), (c.X+112, s*(y-f*o), a0.Z+(c.X+112-a0.X)*(a1.Z-a0.Z)/(a1.X-a0.X))], 27, 40, 14), I, 'bracket of the stair rail', 'welded')
        tr = _all(rect_grate(150, 516, 25), cube(75, 80, -195, 195, -14, 25), *[cube(-60, 60, k*258-(5 if k > 0 else 0), k*258+(0 if k > 0 else 5), -30, 0) for k in SIDES])
        for i in range(1, n+1): f = i/(n+1); pool('stair_tread', GALV, tr, T(xb-14+(xt-xb)*f, s*3765, zb+H*f), 'tread, grating with a yellow nosing', 'four M10'); pool('stair_bolt', BOLT, kit.bolt(10, 20), [T(xb-14+(xt-xb)*f+a, s*3765+k*251, zb+H*f-15, 90*k, 0, 0) for a in (-40, 40) for k in SIDES], 'M10 of the treads', 'nut')
        pool('stair_nosing', YEL, cube(0, 10, -195, 195, -16, 26.5), [T(xb-14+(xt-xb)*i/(n+1)+80.1, s*3765, zb+H*i/(n+1)) for i in range(1, n+1)], 'nosing, painted yellow', 'riveted')
        # landing
        r = sbox(3412, 3500, 3896, 4040); r = r if s > 0 else sbox(3412, -4040, 3896, -3500); c = r.centroid
        pool('landing_grating', 'grating', rect_grate(480, 536), T(c.x, c.y, MEZZ-30), 'landing at the head of the stair', 'saddle clips'); pool('grating_clip', GALV, clip(), [T(*snap((c.x-240, c.y-268, c.x+240, c.y+268), c.x+a, c.y+s*b), MEZZ, 0, 0, 90) for a, b in ((-150, 0), (-150, 81), (150, -110), (150, 110))])
        pool('landing_frame', GALV, kit.channel(386, 100, 50, 6), [T(3414, 3508, MEZZ-80.1, 0, 0, 0), T(3414, 4000, MEZZ-80.1)] if s > 0 else [T(3800, -3508, MEZZ-80.1, 0, 0, 180), T(3800, -4000, MEZZ-80.1, 0, 0, 180)], 'frame of the landing', 'bracket on the portal post'); pool('landing_cross', GALV, kit.channel(441.6, 100, 50, 6), [T(3414.1, s*3779+220.8, MEZZ-80.1, 0, 0, -90), T(3799.9, s*3779-220.8, MEZZ-80.1, 0, 0, 90)], 'cross member of the landing', 'welded')
        rail(pool, [(3860, s*3530), (3440, s*3530), (3440, s*3985)], MEZZ, inward=-s, kick=True)
def ladder(pool, s):
    x = 2350; z0, z1 = FLOOR, 9755; y = s*3400                    # ends below the gas springs of the roof hatch
    for q in SIDES:
        pool('ladder_side', 'aluminium', _one(kit.box((z1-z0)/2-2, 25, 65, 3)), [T(x, y+q*212, z0+i*(z1-z0)/2, 0, -90, 0) for i in (0, 1)], 'side rail of the ladder, aluminium 65 x 25', 'brackets'); pool('ladder_joint', 'stainless', with_bolts(cube(-20, 20, 0, 5, -130, 130), [kit.bolt(10, 24).moved(T(0, 5, b, -90, 0, 0)) for b in (-90, -35, 35, 90)]), T(x, y+q*225, (z0+z1)/2, 0, 0, 0 if q > 0 else 180), 'joint plate of the ladder', 'four M10')
        pool('ladder_foot', 'stainless', _all(cube(-60, 60, -30, 60, 0, 6), cube(-30, 30, 13, 18, 6, 90)), T(x, y+q*212, z0, 0, 0, 0 if q > 0 else 180), 'foot bracket of the ladder', 'two M10')
    rg = _all(kit.rev([(12.4, 0), (15.5, 0)]+[(15.5 if i % 2 else 14.2, i*8) for i in range(1, 49)]+[(15.5, 398), (12.4, 398)]))
    pool('ladder_rung', 'aluminium', rg, [T(x, y-199, z, -90, 0, 0) for z in np.arange(z0+280, z1-60, 280)], 'ribbed rung', 'pressed and welded')
    # fall arrest rail with runner
    pool('fall_rail', 'stainless', _ext(_face(_poly([(0, a, b) for a, b in ((-20, 0), (20, 0), (20, 4), (3, 4), (3, 22), (14, 22), (14, 28), (-14, 28), (-14, 22), (-3, 22), (-3, 4), (-20, 4))])), ((z1-z0-40)/2-4, 0, 0)), [T(x-17, y, z0+40+i*(z1-z0-40)/2)*Location(Plane(origin=(0, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))) for i in (0, 1)], 'fall-arrest rail', 'clamped to every third rung'); pool('fall_rail_clamp', 'stainless', with_bolts(_all(cube(15.6, 20, -36, 36, -13, 28), *[weld_up(cube(-27, -21.1, *sorted((q*8, q*36)), -12, 28), cube(-21.1, -17.1, *sorted((q*20.2, q*36)), -12, 28)) for q in SIDES]), [kit.bolt(8, 50, 'socket').moved(T(-27, q*28, 21, 0, -90, 0)) for q in SIDES]), [T(x, y, z) for z in np.arange(z0+560, z1-60, 840)], 'clamp of the fall-arrest rail: two claws over its foot and a strip behind the rung', 'two M8')
    zr = 2300 if s > 0 else 6500; pool('fall_runner', 'steel_machined', _all(cube(20, 62, -26, 26, -70, 70), kit.rod((40, -30, 40), (40, 30, 40), 12), Solid.make_torus(24, 5, Plane(origin=(84, 0, -10), z_dir=(0, 1, 0)))), T(x-17, y, zr, 0, 0, 180), 'runner of the fall arrester with its ring', 'locks in the notches when it falls')
    # stand-offs: to the upper deck and to the tie beam
    for q in SIDES:
        yy = y+q*225
        if q == s: pool('ladder_bracket', GALV, _all(cube(-26, 26, *sorted((yy, s*4050)), 5296, 5302), cube(-26, 26, *sorted((s*4044, s*4050)), 5240, 5296)), T(x, 0, 0), 'stand-off of the ladder', 'two M10'); pool('ladder_bracket', GALV, cube(-26, 26, *sorted((yy, s*3690)), 9270, 9280), T(x, 0, 0))
    pool('ladder_top', GALV, _all(cube(x+33, 2417, y-240, y+240, 9735, 9741), cube(2411, 2417, y-240, y+240, 9681, 9735)), I, 'angle that ties the ladder to the curb of the roof hatch', 'four M10'); pool('small_bolt', BOLT, kit.bolt(8, 14), [T(2411, y+q, 9722, 0, -90, 0) for q in (-200, -70, 70, 200)])
    if s < 0:                                                 # cage of hoops
        R = 350; H = [T(x, y, z, 0, 0, 180) for z in np.arange(3745, 9000, 800)]; hp = soft([Vector(*p) for p in [(0, -235.8, 0), (60, -238, 0), (140, -330, 0), (360, -330, 0), (640, -200, 0), (720, 0, 0), (640, 200, 0), (360, 330, 0), (140, 330, 0), (60, 238, 0), (0, 235.8, 0)]], 22)
        pool('cage_hoop', GALV, hp, H, 'hoop of the ladder cage', 'two M10 on the ladder sides'); pool('cage_bar', GALV, cube(-3, 3, -20, 20, 0, 4880), [T(x-a, y+b, 3690, 0, 0, -c) for a, b, c in ((360, -313, 90), (622, -192, 25), (703, 0, 0), (622, 192, -25), (360, 313, 90))], 'upright bar of the ladder cage', 'M8 at every hoop')
        pool('cage_bolt', BOLT, kit.bolt(10, 30, 'button'), [l*T(709-6, 0, 12, 0, -90, 0) for l in H], 'bolt of the cage', 'nut')
    sign(pool, T(x-46, y, 2200, 90, 0, -90), 'USE FALL ARREST', 330, 80, 28, 'paint_blue', 'label', 'sign_blue')

# ================================================================ lamps, conduits, cables
@functools.lru_cache(None)
def lamp_guard(): return _all(*[wirebend([(q, -62.6, -16), (q, -74, -64), (q, -44, -92), (q, 44, -92), (q, 74, -64), (q, 62.6, -16)], 5, 14, 6, 2) for q in (-440, -264, -88, 88, 264, 440)], *[rod((-460, a, b), (460, a, b), 2.5) for a, b in ((-20, -96.9), (20, -96.9), (-73.2, -40), (73.2, -40))])
def lamps(pool):
    L = 1000
    def one(l, guard, cable=True, on=True):
        pool('lamp', 'cabinet', kit.lamp(L), l, 'linear lamp, damp-proof', 'two clips on the rail'); pool('lamp_lens' if on else 'lamp_lens_dark', 'led' if on else 'glass', kit.lamp_lens(L), l, 'lens and light strip', 'six clips')
        if guard: pool('lamp_guard', GALV, lamp_guard(), l, 'wire guard of the lamp', 'four screws')
    zc = 5230
    for s in SIDES:
        for i in range(7):
            y = s*(4560 if i < 6 else 4330); c = (XS[i]+XS[i+1])/2
            pool('lamp_rail', GALV, kit.channel(1096, 41, 41, 2.5), T(XS[i]+2, y, zc)*RX(-90), 'mounting channel 41 under the cross beams', 'beam clamps')
            pool('beam_clamp', GALV, with_bolts(cube(-20, 20, -18, 18, -8, 0), [kit.bolt(10, 30).moved(T(0, 0, -8, 180, 0, 0))]), [T(XS[i]+q, y+34*s, zc) for q in (40,)], 'clamp on the flange of the cross beam', 'M10')
            on = (i, s) != (4, 1)
            for l in (T(c, y, zc-41),): one(l, True, on=on)
        # tray for the light circuits
        yt = s*4800; pool('light_tray', GALV, kit.tray(1925-4, 150), [T(-3300+1925*i, yt, 5130) for i in range(4)], 'ladder tray for the light circuits', 'hangers every 1100 mm')
        for x in XS[1:-1]:
            pool('tray_hanger', GALV, _all(*[rod((0, q, 3), (0, q, 103), 4) for q in (-88, 88)], cube(-20, 20, -105, 105, 0, 3)), T(x, yt, 5127), 'hanger of the tray: two rods and a strip', 'nuts'); pool('small_nut', BOLT, kit.nut(8), [T(x, yt+q, 5127, 180, 0, 0) for q in (-88, 88)], 'nut M8', 'washer')
        for k in range(7):
            e = (k-3)*19; D = 14 if k < 5 else 11; zl = 5145+D/2          # all lie on the rungs
            pool('light_cable' if k % 3 else 'light_cable_b', 'cable_grey' if k % 3 else 'cable_black', kit.cable([(-3240, yt+e, zl)]+[(x, yt+e+6*math.sin(k*2+x), zl) for x in range(-2200, 4300, 1300)]+[(4330-40*k, yt+e, zl)], D), I, 'cable of the light circuits', 'ties on the tray')
        for i in range(7):
            c = (XS[i]+XS[i+1])/2; X_ = c-430; y4 = 4560 if i < 6 else 4330
            pool('lamp_box', 'plastic_grey', kit.junction_box(110, 90, 60), wall(X_, s*4705, 5140, -90*s), 'junction box of a lamp circuit', 'angle plate')
            pool('lamp_box_plate', GALV, weld_up(cube(X_-55, X_+55, *sorted((s*4705.1, s*4708)), 5095, 5196), cube(X_-55, X_+55, *sorted((s*(y4+20.6), s*4708)), 5193, 5196), cube(X_-55, X_+55, *sorted((s*(y4+20.6), s*(y4+23.6))), 5196, 5226)), I, 'angle plate that carries the junction box', 'bolt in the mounting channel')
            pool('lamp_lead', 'cable_black', soft([Vector(*q) for q in ((X_+55.2, s*4676, 5140), (X_+90, s*4674, 5142), *([(X_+130, s*4640, 5150), (X_+175, s*4480, 5165)] if i == 6 else [(X_+190, s*4666, 5156)]), (c+300, s*(y4+93), 5172), (c+470, s*(y4+91), 5165), (c+545, s*(y4+62), 5161), (c+550, s*(y4+22), 5161), (c+530, s*(y4+3), 5161), (c+500.5, s*y4, 5161))], 9), I, 'lead from the box to the lamp', 'glands')
    # under the ties between the portals and on the portal beams
    for s in SIDES:
        for x in (-1480, -380, 720, 1820): one(T(x, s*3750, 9230), False)
        pool('tie_conduit', 'plastic_grey', kit.pipe([(-2760, s*3820, 9262), (3160, s*3820, 9262)], 25), I, 'conduit along the tie', 'saddles')
        pool('conduit_saddle', 'plastic_black', _all(_one(cube(-9, 9, 0, 24, -20, 20)-kit.cyl(12.6, 40, -20).moved(RY(90)).moved(T(0, 10, 0)))), [T(x, s*3810, 9262, 0, 0, 0 if s > 0 else 180) for x in range(-2600, 3200, 420)], 'snap saddle of the conduit', 'one screw')
        pool('tie_box', 'plastic_grey', kit.junction_box(100, 100, 60), [T(x, s*3810, 9335, -90*s, 0, 0) for x in (-1010, 90, 1190, 2290)], 'junction box at the tie', 'two screws')
        for x in (-1010, 90, 1190, 2290): pool('tie_lead', 'cable_black', soft([Vector(*q) for q in ((x+20, s*3843, 9284.8), (x+26, s*3844, 9245), (x+70, s*3828, 9212), (x+90, s*3790, 9201), (x+76, s*3757, 9202), (x+30.5, s*3750, 9202))], 9), I, 'lead to a lamp', 'gland')
    for x in XP:
        for y in (-1700, 1700): one(T(x, y, 9100, 0, 0, 90), False)
    # emergency lamps and exit signs
    for x, y, az in ((-2900, 3650, -90), (-2900, -3650, 90), (3400, 3750, 0), (3400, -3750, 0), (-2900, 3850, 90), (-2900, -3850, -90)):
        for z in (3350, 7700):
            m = wall(x, y, z, az)
            pool('emergency_lamp', 'cabinet', _all(kit.plate(300, 140, 62, 12), kit.plate(150, 70, 6, 6).moved(T(-40, 20, 62))), m, 'emergency lamp with its battery', 'four screws'); pool('emergency_head', 'led', kit.rev([(0, 0), (36, 0), (40, 6), (40, 24), (30, 30), (0, 30)]), [m*T(q, -20, 77.7, 22, 14*(1 if q > 0 else -1), 0) for q in (-85, 85)], 'lamp head, turns', 'clamp ring'); pool('emergency_led', 'led_green', kit.cyl(4, 3), m*T(100, 45, 62), 'charge light', '')
    for x, y, z, az in ((3200, 3750, 3000, 180), (3200, -3750, 3000, 180), (3400, 3750, 7000, 0), (3400, -3750, 7000, 0)):
        m = wall(x, y, z, az); pool('exit_case', 'cabinet', kit.plate(360, 180, 46, 6), m, 'lit exit sign', 'two screws'); pool('exit_face', 'led_green', kit.plate(344, 164, 2, 4), m*T(0, 0, 46), 'green face', 'clips', coat=(.0, .38, .12)); pool('exit_letters', 'led', text('EXIT', 74), m*T(-52, 0, 48), 'letters', 'printed'); pool('exit_arrow', 'led', prism([(-36, 10), (0, 10), (0, 30), (38, 0), (0, -30), (0, -10), (-36, -10)], 1), m*T(118, 0, 48), 'arrow', 'printed')

# ================================================================ workshop
def shp(p, h, z=0.): return _all(*[sheet(q, z, h) for q in polys(p)])
@kit.part
def spanner(a):
    """combination spanner for a nut of a mm across flats, lies along y from the jaw (top) down"""
    L = 60+8.2*a; j = Point(0, 0).buffer(1.08*a, quad_segs=6).difference(sbox(-a/2, -.35*a, a/2, 3*a)); r = Point(0, -L).buffer(.78*a, quad_segs=6); sh = sbox(-.24*a-1, -L+.5*a, .24*a+1, -.7*a)
    return shp(unary_union([j, r, sh]).difference(Point(0, -L).buffer(.51*a, quad_segs=3)), 3+.2*a)
@kit.part
def screwdriver(L): return _all(kit.rev([(0, 0), (9, 0), (13, 8), (14, 40), (11, 70), (13, 88), (8, 96), (0, 96)]).moved(T(0, 0, 0, 180, 0, 0)), kit.rev([(0, -1), (3.2, -1), (3.2, L-12), (4.4, L-4), (3, L), (0, L)]).moved(T(0, 0, -95, 180, 0, 0)))
@kit.part
def hammer(w): return [_one(kit.rev([(0, 0), (12, 0), (13, 60), (15, 160), (13, 230), (10, 300), (0, 300)]).moved(T(0, 0, 0, 180, 0, 0))), _all(prism([(-w*.5, -13), (-w*.5, 13), (w*.15, 14), (w*.5, 4), (w*.5, -4), (w*.15, -14)], 30, 0))]
@kit.part
def pliers():
    a = unary_union([LineString([(-3, 0), (-5, -45)]).buffer(6), LineString([(-3, 0), (4, 40), (2, 52)]).buffer(5)]); h = LineString([(-6, -40), (-22, -90), (-14, -170)]).buffer(7, quad_segs=3)
    return [_all(sheet(a, 0, 8), sheet(Polygon([(-x, y) for x, y in a.exterior.coords]), 8.1, 8), kit.cyl(6, 20, -1)), _all(sheet(h, -1, 14), sheet(Polygon([(-x, y) for x, y in h.exterior.coords]), 2, 14))]
def bench(pool):
    xb = 4700; y0, y1 = 4260, 5740; z = FLOOR; m = T(xb, (y0+y1)/2, z)             # board looks to +x, bench before it; local x aft, y to port
    for q in SIDES:
        pool('bench_upright', 'cabinet', kit.box(2150, 60, 60, 4), m*T(-34, q*690, 8, 0, -90, 0), 'upright of the workshop board', 'foot plate, two M10'); pool('bench_foot', GALV, with_bolts(kit.plate(110, 110, 8, 6), [kit.bolt(10, 24).moved(T(a, a, 8)) for a in (-42, 42)]), m*T(-34, q*690, 0), 'foot of the upright', 'two M10')
    for h in (1010, 2100): pool('bench_rail_bar', 'cabinet', kit.box(1320, 40, 40, 3), m*T(-34, -660, h, 0, 0, 90), 'cross bar between the uprights', 'welded')
    W, H = 1440, 1040; holes = [[(a, b), (a+9, b), (a+9, b+9), (a, b+9)] for a in range(-680, 690, 76) for b in range(-480, 490, 64)]; brd = _ext(_face(_poly([(-W/2, -H/2, 0), (W/2, -H/2, 0), (W/2, H/2, 0), (-W/2, H/2, 0)]), *[_poly([(*p, 0) for p in h]) for h in holes]), (0, 0, 2))
    B = wall(xb+4, (y0+y1)/2, z+1590, 0); pool('tool_board', 'paint_blue', _all(brd, *[cube(-W/2, W/2, *sorted((s*H/2, s*(H/2-3))), -14, 0) for s in SIDES], *[cube(*sorted((s*W/2, s*(W/2-3))), -H/2+3, H/2-3, -14, 0) for s in SIDES]), B, 'perforated tool board with folded rim', 'six M8'); peg = _all(rod((0, 0, 0), (0, 0, 26), 3), rod((0, 0, 26), (0, 9, 33), 3))
    x = -650
    for a in (8, 10, 13, 16, 17, 19, 22, 24, 27, 30, 32, 36, 41, 46): pool('spanner', 'stainless', spanner(a), B*T(x, 430-a*.6, 8)*RZ(math.sin(a)), 'combination spanner', 'pegs'); pool('board_peg', GALV, peg, [B*T(x+q, 430-a*1.9, 2) for q in (-.24*a-4.4, .24*a+4.4)], 'peg of the tool board', 'hooked in the holes'); x += 44+1.5*a
    for i in range(7): L = 80+22*i; pool('screwdriver_grip', 'plastic_red' if i % 2 else 'plastic_black', screwdriver(L).solids()[0], B*T(-650+46*i, 60, 24)*RX(-90), 'screwdriver', 'clip') if i % 2 else pool('screwdriver_grip_b', 'label_yellow', screwdriver(L).solids()[0], B*T(-650+46*i, 60, 24)*RX(-90), 'screwdriver', 'clip'); pool('screwdriver_blade', 'steel_machined', screwdriver(L).solids()[1], B*T(-650+46*i, 60, 24)*RX(-90), 'blade', 'pressed in the grip')
    pool('board_rack', GALV, _all(cube(-330, 10, 0, 3, 0, 40), cube(-330, 10, 0, 30, 0, 3)), B*T(-320, 32, 2), 'rack for the screwdrivers', 'pegs')
    for i, w in enumerate((110, 130)): h, k = hammer(w); pool('hammer_shaft', 'oak', h, B*T(-160+130*i, 60, 24)*RX(-90), 'hammer shaft', 'wedge'); pool('hammer_head', 'steel_machined', k, B*T(-160+130*i, 60, 24-13+0)*RX(-90)*T(0, -0, -20), 'hammer head', 'wedge')
    for i in range(3): a, b = pliers(); pool('pliers', 'steel_machined', a, B*T(120+85*i, -95, 4.5), 'pliers', 'peg'); pool('pliers_grip', 'plastic_red', b, B*T(120+85*i, -95, 4.5), 'grips of the pliers', 'dipped')
    pool('torque_wrench', 'stainless', _all(kit.rev([(0, 0), (11, 0), (11, 420), (15, 420), (15, 560), (0, 560)]).moved(T(0, 0, 0, 0, 90, 0)), kit.cyl(26, 30, -15).moved(T(-10, 0, 0)), cube(-19, -1, -9, 9, 15, 36)), B*T(-620, -275, 17), 'torque wrench', 'two pegs'); pool('board_peg', GALV, peg, [B*T(q, -275-w, 2) for q in (-560, -260) for w in (14.2,)]+[B*T(q, -345-w, 2) for q in (-480, 60) for w in (19.2,)]); pool('torque_wrench', 'stainless', _all(kit.rev([(0, 0), (16, 0), (16, 760), (21, 760), (21, 960), (0, 960)]).moved(T(0, 0, 0, 0, 90, 0)), kit.cyl(36, 40, -20).moved(T(-14, 0, 0)), cube(-27, -1, -13, 13, 20, 48)), B*T(-560, -345, 22.5))
    pool('hacksaw', 'paint_red', _all(kit.pipe([(0, 0, 0), (0, 110, 0), (330, 110, 0), (330, 0, 0)], 11, 20), cube(-14, 344, -8, 6, -1, 1)), B*T(200, -434, 12), 'hacksaw', 'two pegs'); pool('hacksaw_grip', 'plastic_black', shp(LineString([(-10, 10), (-60, 30), (-90, -30)]).buffer(14), 24, -12), B*T(200, -434, 14), 'grip of the hacksaw', 'screw')
    for i, a in enumerate((60, 52, 46, 41, 36, 32, 30, 27, 24)): pool('socket', 'stainless', _one(kit.rev([(0, 0), (a*.7, 0), (a*.7, a*1.1), (0, a*1.1)])-kit._hex(a, a, a*.4)), B*T(-640+sum((60, 52, 46, 41, 36, 32, 30, 27, 24)[:i])*1.55, -470, 44)*RX(-90), 'socket for the power wrench', 'stands on the shelf')
    pool('board_shelf', GALV, _all(cube(-690, 0, -475, -472, 0, 90), cube(-690, 0, -472, -452, 87, 90)), B, 'shelf for the sockets', 'pegs')
    # bench
    for a in (120, 720):
        for b in (-690, 690): pool('bench_leg', 'paint_blue', kit.box(830, 60, 60, 4), m*T(a, b, 0, 0, -90, 0), 'leg of the bench', 'floor bolts')
    for b in SIDES: pool('bench_side_bar', 'paint_blue', kit.box(536, 50, 50, 4), [m*T(152, b*690, h) for h in (140, 800)], 'side bar of the bench', 'welded')
    pool('bench_front_bar', 'paint_blue', kit.box(1316, 50, 50, 4), [m*T(a, -658, h, 0, 0, 90) for a, h in ((120, 140), (120, 800), (720, 800))], 'long bar of the bench', 'welded')
    for i in range(4): pool('bench_top', 'oak', kit.plate(1500, 176, 45, 3), m*T(60+178*(i+.5), 0, 832, 0, 0, 90), 'plank of the bench top, beech', 'coach screws')
    pool('bench_shelf', GALV, kit.plate(1400, 538, 3, 3), m*T(420, 0, 165.1, 0, 0, 90), 'shelf under the bench', 'screws')
    # drawers
    c = m*T(410, -330, 0); pool('drawer_case', 'cabinet', _all(cube(-250, 290, -300, -297, 175, 773), cube(-250, 290, 297, 300, 175, 773), cube(-250, 290, -297, 297, 770, 773), cube(-250, 290, -297, 297, 175, 178), cube(-250, -247, -297, 297, 178, 770)), c, 'case of the drawers', 'bench frame'); h = 178
    for i, k in enumerate((80, 85, 115, 140, 165)): h_ = 770-sum((80, 85, 115, 140, 165)[:i+1]); o = 120 if i == 1 else 0; pool('drawer', 'paint_blue', _all(cube(290, 308, -294, 294, h_+2, h_+k-2), cube(-230, 290, -296.8, -293.8, h_+8, h_+k-14), cube(-230, 290, 293.8, 296.8, h_+8, h_+k-14), cube(-230, 290, -293.8, 293.8, h_+8, h_+10)), c*T(o, 0, 0), 'drawer, one left ajar', 'ball slides'); pool('drawer_pull', 'aluminium', _all(cube(308, 330, -240, 240, h_+k-18, h_+k-15), cube(327, 330, -240, 240, h_+k-34, h_+k-18)), c*T(o, 0, 0), 'pull strip of a drawer', 'riveted'); pool('drawer_label', 'label', kit.plate(70, 22, 1, 2), c*T(308+o, -180, h_+k-30, 90, 0, 90), 'label', 'holder')
    # vice
    v = m*T(700, 420, 877); pool('vice_body', 'paint_blue', _all(kit.rev([(0, 0), (75, 0), (75, 14), (52, 22), (44, 60), (0, 60)]), _one(cube(-90, 40, -45, 45, 60, 118)-cube(-100, 50, -24, 24, 70, 100)), cube(10, 40, -62, 62, 118, 165), cube(-90, -20, -34, 34, 118, 140)), v, 'bench vice, fixed jaw with anvil', 'three M12'); pool('vice_slide', 'paint_blue', _all(cube(-60, 118, -22, 22, 72, 98), cube(118, 156, -45, 45, 60, 120), cube(88, 156, -62, 62, 120.5, 165)), v, 'moving jaw', 'screw'); pool('vice_jaw', 'steel_machined', cube(0, 8, -62, 62, 132, 168), [v*T(40, 0, 0), v*T(80, 0, 0)], 'hardened jaw plate', 'two screws'); pool('vice_screw', 'steel_machined', _all(rod((156, 0, 84), (196, 0, 84), 15), rod((184, -20, -30), (184, 34, 200), 6), Solid.make_sphere(10).moved(T(184, -20, -30)), Solid.make_sphere(10).moved(T(184, 34, 200))), v, 'screw with its handle', 'nut in the body')
    # on the bench and below it
    for i, (a, b, r) in enumerate(((300, -490, 25), (330, -690, 8))): g = m*T(a, b, 908.2, 0, 90, r); pool('grease_gun', 'paint_red' if i else 'zinc_flake', kit.rev([(0, 0), (28, 0), (28, 230), (31, 232), (31, 262), (14, 270), (10, 300), (0, 300)]), g, 'grease gun', 'loose') if i == 0 else pool('grease_gun_b', 'paint_blue', kit.rev([(0, 0), (28, 0), (28, 230), (31, 232), (31, 262), (14, 270), (10, 300), (0, 300)]), g, 'grease gun', 'loose'); pool('grease_gun_lever', 'steel_machined', _all(rod((37.2, 0, 250), (62, 0, 90), 6), rod((0, 0, 300.1), (0, 0, 329.9), 5)), g*RZ(90), 'lever', 'pin'); pool('grease_gun_hose', 'hose_black', soft([Vector(0, 0, 330), Vector(1, 6, 370), Vector(4, 30, 420), Vector(20, 110, 460), Vector(24, 190, 420)], 10), g, 'hose of the grease gun', 'screwed')
    for i, (a, b, r) in enumerate(((250, -8, 6), (260, -5, 11))): pool('folder', 'cable_blue' if i else 'plastic_red', _all(cube(-150, 150, -115, 115, 0, 2.5), cube(-150, 150, -115, 115, 34, 36.5), cube(-150, 150, -115, -112.5, 2.5, 34)), m*T(a, b, 877+37*i, 0, 0, r), 'service folder', 'loose') if i == 0 else pool('folder_b', 'paint_blue', _all(cube(-150, 150, -115, 115, 0, 2.5), cube(-150, 150, -115, 115, 34, 36.5), cube(-150, 150, -115, -112.5, 2.5, 34)), m*T(a, b, 877+37*i, 0, 0, r), 'service folder', 'loose'); pool('folder_paper', 'label', cube(-144, 142, -110, 108, 3, 30), m*T(a, b, 877+37*i, 0, 0, r), 'sheets', 'rings')
    pool('oil_can', 'copper', kit.rev([(0, 0), (48, 0), (50, 6), (50, 70), (30, 100), (10, 112), (5, 114), (3, 260), (0, 260)]), m*T(200, -300, 877), 'oil can', 'loose')
    for i in range(6): pool('parts_bin', 'plastic_red', _one(prism([(-55, -80), (55, -80), (55, 80), (-55, 80)], 75)-cube(-52, 52, -77, 77, 3, 80)-cube(-52, 52, -90, -70, 45, 80)), m*T(150, 180+116*i-0 if i < 5 else 180, 877 if i < 5 else 953, 0, 0, 90)*RZ(0), 'bin with small parts', 'stacked')
    pool('loose_bolt', BOLT, kit.bolt(12, 40), [m*T(150+16*(-1)**i, 180+116*(i % 5)+25*(i//5-1.5), 891.3, 90, 0, 90+180*(i % 2)) for i in range(20)], 'spare bolts in the bins', 'loose')
    pool('toolbox', 'paint_red', _all(_one(cube(-110, 110, -230, 230, 0, 150)-cube(-107, 107, -227, 227, 3, 151)), prism([(-112, -232), (112, -232), (112, 232), (-112, 232)], 3, 150.5), kit.pipe([(0, -150, 153), (0, -150, 195), (0, 150, 195), (0, 150, 153)], 14, 20)), m*T(420, 380, 168.1), 'toolbox', 'loose')
    pool('rubber_mat', 'rubber', _all(cube(-230, 230, -170, 170, 0, 8), *[cube(-215, 215, q-6, q+6, 8, 11) for q in range(-150, 151, 30)]), T(5740, 4775, z), 'rubber mat, ribbed', 'its weight')
def crate(pool, at, L, W, H):
    b = 90; n = max(2, round(H/(b+8)))
    for k in range(n): h = 80+k*(H-80)/n; t = (H-80)/n-6; pool('crate_board', 'oak', cube(-L/2, L/2, -9, 9, 0, round(t, 1)), [at*T(0, s*(W/2-9), h) for s in SIDES], 'board of a crate, spruce', 'nails'); pool('crate_board', 'oak', cube(-W/2+19, W/2-19, -9, 9, 0, round(t, 1)), [at*T(s*(L/2-9), 0, h, 0, 0, 90) for s in SIDES])
    for k in range(int(W//110)): pool('crate_lid', 'oak', cube(-L/2-6, L/2+6, -W/int(W//110)/2+3, W/int(W//110)/2-3, 0, 18), at*T(0, -W/2+W/int(W//110)*(k+.5), H+0), 'lid board', 'screws')
    pool('crate_post', 'oak', cube(-22, 22, -22, 22, 80, H-1), [at*T(a*(L/2-41), b_*(W/2-41), 0) for a in SIDES for b_ in SIDES], 'corner post', 'nails'); pool('crate_foot', 'oak', cube(-40, 40, -W/2, W/2, 0, 80), [at*T(q*(L/2-60), 0, 0) for q in SIDES], 'skid under the crate', 'coach screws'); pool('crate_batten', 'oak', cube(-30, 30, -W/2-2, W/2+2, 18, 36), [at*T(q*L*.3, 0, H) for q in SIDES], 'batten on the lid', 'screws')
def strap(pool, at, W, H, w=50):
    """lashing over a load, ends in two rings on the floor"""
    o = [(-W/2-150, 65.4), (-W/2-3, H-20), (-W/2+16, H+4), (W/2-16, H+4), (W/2+3, H-20), (W/2+150, 65.4)]; ls = LineString(o); pool('lashing_strap', 'webbing', kit._ext(kit._face(kit._poly([(-w/2, y, z) for y, z in list(ls.buffer(2.2, cap_style=2, join_style=2).exterior.coords)[:-1]])), (w, 0, 0)), at, 'lashing strap 50', 'ratchet')
    pool('lashing_ratchet', 'zinc_flake', _all(cube(-34, 34, -60, 60, 0, 6), cube(-34, -29, -60, 60, 6, 34), cube(29, 34, -60, 60, 6, 34), rod((-40, 0, 20), (40, 0, 20), 9), cube(-36, 36, -30, 90, 36, 42)), at*T(0, W/2+72, H*.55, math.degrees(math.atan2(H-60, -147))+180, 0, 0)*T(0, 0, 5.6), 'ratchet of the strap', 'strap')
    for s in SIDES: pool('lashing_ring', YEL, _all(kit.plate(80, 80, 8, 8), kit.rev([(26+7*math.cos(t), 7*math.sin(t)) for t in np.linspace(0, 2*math.pi, 9)[:-1]]).moved(Plane(origin=(0, 0, 30), z_dir=(1, 0, .2)).location)), at*T(0, s*(W/2+150), 0), 'lashing ring in the floor', 'four M10')
@kit.part
def coil(R, d, n, seed, w=60):
    """a coil of cable, loops not quite equal"""
    r = np.random.default_rng(seed); k = 9; a = r.uniform(-1, 1, n*k+1)*R*.035; b = r.uniform(-1, 1, n*k+1)*d*.35; q = [Vector((R+d*.9*(i//k % 3)+a[i])*math.cos(2*math.pi*i/k), (R+d*.9*(i//k % 3)+a[i])*math.sin(2*math.pi*i/k), w*(i/(n*k)-.5)+b[i]) for i in range(n*k+1)]
    return soft(q, d, n=6, turn=24)
def stores(pool):
    z = FLOOR; crates = ((5920, 2300, 760, 560, 470, 4), (5900, -2290, 820, 600, 520, -3))          # 650 mm and more stay free between them and the rail of the crane hatch: the way to the hatch
    for x, y, L, W, H, r in crates:
        at = T(x-0, y, z, 0, 0, 90+r); crate(pool, at, L, W, H); [strap(pool, at*T(q, 0, 0), W, H+36) for q in (-L*.17, L*.17)]
        sign(pool, at*T(0, -W/2-0, H*.58, 90, 0, 0), 'SPARES', 220, 90, 40, 'label', name='crate_sign')
    # oil drums on their tray
    m = T(5760, 5330-0, z); pool('drum_tray', GALV, _one(cube(-330, 330, -330, 330, 0, 170)-cube(-326, 326, -326, 326, 4, 171)), m, 'catch tray under the drums', 'stands on the floor'); pool('drum_grate', 'grating', rect_grate(648, 648, 30), m*T(0, 0, 135), 'grating in the tray', 'lies on four lugs')
    dr = kit.rev([(0, 0), (138, 0), (140, 4), (140, 125), (145, 131), (145, 139), (140, 145), (140, 250), (145, 256), (145, 264), (140, 270), (140, 385), (144, 389), (144, 396), (134, 396), (134, 388), (0, 388)])
    for i, (a, b) in enumerate(((-165, -165), (-165, 165), (165, -165), (165, 165))): pool('oil_drum' if i % 2 else 'oil_drum_b', 'paint_blue' if i % 2 else 'paint_red', dr, m*T(a, b, 165, 0, 0, 50*i), 'oil drum, 25 litres', 'strap'); pool('drum_bung', 'stainless', _all(kit.rev([(0, 388), (26, 388), (26, 398), (16, 400), (0, 400)]).moved(T(80, 0, 0)), kit.rev([(0, 388), (12, 388), (12, 396), (0, 396)]).moved(T(-90, 0, 0)), wirebend([(20, -50, 388), (20, -50, 412), (20, 50, 412), (20, 50, 388)], 8, 10, 8, 2)), m*T(a, b, 165, 0, 0, 50*i), 'bungs and handle', 'thread'); pool('drum_label', 'label', _one(kit.tube(140.8, 140.1, 90, 155)-cube(-300, 300, -300, 40, 100, 300)), m*T(a, b, 165, 0, 0, 200+30*i), 'label', 'glued')
    # reels, coils, bin, broom
    for x, y, R, D in ((5700, 4390, 260, 34),):
        at = T(x, y, z+R+4, 90, 0, 12); pool('reel_flange', 'oak', _one(kit.cyl(R, 22)-kit.cyl(30, 60, -10)), [at*T(0, 0, q) for q in (-150, 128)], 'flange of a cable reel, plywood', 'four tie bolts'); pool('reel_core', 'oak', kit.tube(120, 100, 256, -128), at, 'core of the reel', 'tie bolts')
        pool('reel_cable', 'cable_black', _all(*[strand([((120+D/2+D*.88*j)*math.cos(t), (120+D/2+D*.88*j)*math.sin(t), -128+D/2+(D+2.6)*i+(D/2 if j % 2 else 0)) for t in np.linspace(0, 2*math.pi, 25)], D, 8) for j in range(3) for i in range(7-(j % 2))]), at, 'cable on the reel', 'end stapled'); RB = [at*T(70*math.cos(t), 70*math.sin(t), 0) for t in (0, 1.57, 3.14, 4.71)]; pool('reel_bolt', BOLT, rod((0, 0, -161), (0, 0, 161), 6), RB, 'tie bolt of the reel', 'nuts'); pool('reel_nut', BOLT, _all(kit.nut(12).moved(T(0, 0, 150)), kit.nut(12).moved(T(0, 0, -160))), RB, 'nuts of a tie bolt of the reel', 'thread'); pool('reel_chock', 'oak', prism([(0, 0), (85, 0), (0, 70)], 200), [at.__class__((x, y, z))*RZ(12)*T(q*160, 100, 0, 90, 0, 0)*(I if q > 0 else RY(180)*T(0, 0, -200)) for q in SIDES], 'wedge under the reel', 'nailed')
    pool('waste_bin', 'paint_green', _one(kit.rev([(0, 0), (150, 0), (185, 520), (195, 520), (195, 532), (178, 532), (144, 6), (0, 6)])), T(5990, 4075, z), 'waste bin', 'chain'); pool('waste_lid', 'paint_green', kit.rev([(0, 575), (90, 570), (170, 548), (198, 534), (198, 526), (201, 526), (201, 538), (172, 553), (92, 575), (0, 580)]), T(5990, 4075, z), 'lid', 'loose'); pool('waste_bag', 'plastic_black', kit.tube(197.5, 196, 60, 470), T(5990, 4075, z), 'bag over the rim', 'lid')
def wallkit(pool):
    """things on the portal posts, columns and rails"""
    def ext(x, y, z, az):
        m = wall(x, y, z, az); pool('extinguisher', 'paint_red', kit.rev([(0, 0), (62, 0), (68, 8), (68, 400), (56, 440), (24, 458), (18, 480), (0, 480)]), m*T(0, -240, 82, -90, 0, 0), 'fire extinguisher, 6 kg', 'bracket with strap'); pool('extinguisher_head', 'plastic_black', _all(kit.rev([(0, 478), (15, 478), (15, 520), (0, 520)]), cube(-12, 78, -9, 9, 520, 530), cube(-12, 70, -8, 8, 540, 548), rod((0, 0, 518), (0, 0, 545), 6)), m*T(0, -240, 82, -90, 0, 0), 'valve with levers and pin', 'thread'); pool('extinguisher_hose', 'hose_black', soft([Vector(-14, 0, 505), Vector(-60, 10, 520), Vector(-92, 16, 430), Vector(-86, 14, 260), Vector(-78, 10, 140)], 20), m*T(0, -240, 82, -90, 0, 0), 'hose', 'clip'); pool('extinguisher_bracket', 'paint_red', _all(cube(-30, 30, -200, 220, 0, 6), cube(-74, 74, 60, 90, 6, 13), cube(-40, 40, -254, -240.1, 0, 120)), m, 'wall bracket', 'two M8'); pool('extinguisher_strap', 'stainless', _one(kit.tube(70, 68.1, 26, 300)), m*T(0, -240, 82, -90, 0, 0), 'strap', 'buckle'); pool('gauge_dot', 'led_green', kit.cyl(9, 4), m*T(0, 262, 97), 'pressure gauge', 'thread')
        sign(pool, m*T(0, 440, 0), 'FIRE', 150, 150, 40, 'plastic_red', 'label', 'fire_sign')
    ext(3400, 3750, 2100, 0); ext(-2900, -3650, 2100, 90); ext(3400, -3750, 2100, 0); ext(-2900, 3650, 2100, -90); ext(3400, 3750, 6300, 0); ext(3400, -3750, 6300, 0)
    # stop buttons with conduit, phones, loudspeakers, cameras
    for x, y, z, az in ((3300, 3650, 2600, -90), (3300, -3650, 2600, 90), (-2800, 3750, 2600, 0), (-2800, -3750, 2600, 0), (3300, 3650, 6700, -90), (3300, -3650, 6700, 90), (-2800, 3750, 6700, 0), (-2800, -3750, 6700, 0)):
        m = wall(x, y, z, az); b = kit.stop_button().solids(); pool('stop_box', 'label_yellow', _all(b[0], b[1]), m, 'emergency stop, yellow box', 'four screws'); pool('stop_knob', 'plastic_red', _all(*b[2:4]), m, 'stop button', 'turn to release'); pool('stop_screw', 'stainless', _all(*[_all(rod((i*27, j*27, -9), (i*27, j*27, 64.2), 2.4)+b[4+k]) for k, (i, j) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1)))]), m, 'M5 through the box into the post of the portal', 'thread in the post'); pool('stop_conduit', 'plastic_grey', kit.pipe([(0, 36, 22), (0, 560, 22)], 20), m, 'conduit to the stop button', 'saddles'); pool('conduit_saddle_b', 'plastic_black', _one(cube(-20, 20, -8, 8, 0, 24)-kit.cyl(10.1, 40, -20).moved(RX(90)).moved(T(0, 0, 22))), [m*T(0, q, 0) for q in (140, 330, 520)], 'saddle', 'one screw'); pool('stop_gland', 'plastic_black', kit.gland(20), m*T(0, 36, 22, -90, 0, 0), 'gland', 'thread'); sign(pool, m*T(0, -80, 0), 'STOP', 110, 50, 28, name='stop_sign')
    for x, y, z, az in ((3300, -3650, 3335, 90), (-2800, 3750, 6050, 0)):
        m = wall(x, y, z, az); pool('phone_case', 'cabinet', _all(kit.plate(190, 260, 70, 14)), m, 'telephone in a tight case', 'four screws'); pool('phone_handset', 'plastic_black', shp(unary_union([LineString([(-62, 90), (-62, -70)]).buffer(15), Point(-62, 92).buffer(27, quad_segs=4), Point(-62, -72).buffer(27, quad_segs=4)]), 34, 78), m, 'handset', 'cradle'); pool('phone_cradle', 'plastic_black', _all(cube(-84, -40, 60, 84, 70, 78), cube(-84, -40, -62, -40, 70, 78)), m, 'cradle', 'screws'); pool('phone_key', 'stainless', cube(-9, 9, -7, 7, 70, 74), [m*T(10+26*a, 30-24*b, 0) for a in range(3) for b in range(4)], 'key', ''); pool('phone_cord', 'cable_black', strand([(6*math.cos(u), 6*math.sin(u), 2+u*20/(2*math.pi)) for u in np.linspace(0, 2*math.pi*13, 13*7+1)], 5, 5), m*T(-62, -98, 95, 90, 0, 0), 'curly cord', 'sleeve')
    for x, y, z, az in ((3400, 3750, 8300, 0), (3400, -3750, 8300, 0), (-2800, 3750, 8300-0, 0), (-3000, -3750, 4300, 180)):
        m = wall(x, y, z, az); pool('horn', 'cabinet', _all(_one(kit.rev([(30, 60), (45, 60), (60, 110), (100, 190), (150, 240), (158, 240), (158, 246), (148, 246), (96, 196), (56, 114), (40, 66), (30, 66)])), kit.rev([(0, -30), (55, -30), (58, 0), (58, 50), (45, 60), (0, 60)]), kit.rev([(0, 90), (18, 90), (30, 200), (0, 214)]), rod((0, 0, 40), (0, 0, 92), 6)), m*T(0, 0, 90, 22, 0, 0), 'loudspeaker horn', 'bracket'); pool('horn_bracket', GALV, _all(cube(-30, 30, -60, 60, 0, 6), cube(-64, 64, -10, 10, 6, 12), *[cube(*sorted((s*64, s*60)), -10, 10, 6, 110) for s in SIDES]), m, 'bracket of the loudspeaker', 'two M8')
    for x, y, z, az in ((3400, 3700, 8750, 0), (-2800, -3700, 8300, 0)):
        m = wall(x, y, z, az); pool('camera_arm', 'cabinet', _all(kit.plate(80, 110, 10, 8), rod((0, 0, 10), (0, 0, 120), 16)), m, 'arm of the camera', 'four screws'); pool('camera', 'cabinet', _all(cube(-45, 45, -40, 40, -40, 190), cube(-50, 50, 41, 45, -20, 230)), m*T(0, 30, 150, 30, 24, 0), 'camera with sun shield', 'ball joint'); pool('camera_eye', 'glass', kit.cyl(30, 5, 190), m*T(0, 30, 150, 30, 24, 0), 'window', 'seal')
    # sockets
    for x, y, z, az in ((-1100, 3845, 2500, -90), (1100, 3845, 2500, -90), (-1100, -3845, 2500, 90), (1100, -3845, 2500, 90)):
        m = wall(x, y, z, az); pool('socket_box', 'plastic_grey', kit.junction_box(260, 330, 120), m, 'box with sockets', 'four screws'); [pool('socket_red' if q < 0 else 'socket_blue', 'plastic_red' if q < 0 else 'cable_blue', _all(kit.tube(36, 27, 50), kit.cyl(27, 8), cube(-30, 30, 30, 37, 40, 52)), m*T(q, -70, 118, 25, 0, 0), 'socket with flap', 'four screws') for q in (-62, 62)]; pool('breaker_window', 'glass', kit.plate(180, 80, 6, 6), m*T(0, 80, 120), 'window over the breakers', 'hinge'); pool('stop_conduit', 'plastic_grey', kit.pipe([(0, 165, 22), (0, 2560, 22)], 20), m); pool('conduit_saddle_b', 'plastic_black', _one(cube(-20, 20, -8, 8, 0, 24)-kit.cyl(10.1, 40, -20).moved(RX(90)).moved(T(0, 0, 22))), [m*T(0, q, 0) for q in range(400, 2500, 420)])
    # first aid, eye wash, fire blanket, evacuation bag, hats on the workshop side
    m = wall(3300, 3850, 2450, 90); pool('first_aid_box', 'paint_green', _all(kit.plate(300, 380, 120, 14)), m, 'first-aid box', 'two screws'); pool('first_aid_cross', 'label', shp(unary_union([sbox(-60, -20, 60, 20), sbox(-20, -60, 20, 60)]), 1.5, 120), m*T(0, 40, 0), 'white cross', 'glued'); pool('first_aid_catch', 'stainless', kit.plate(24, 50, 8, 4), m*T(120, -20, 120), 'catch', 'rivets')
    m = wall(-2900, 3650, 2900, -90); pool('first_aid_box', 'paint_green', _all(kit.plate(300, 380, 120, 14)), m); pool('first_aid_cross', 'label', shp(unary_union([sbox(-60, -20, 60, 20), sbox(-20, -60, 20, 60)]), 1.5, 120), m*T(0, 40, 0)); pool('first_aid_catch', 'stainless', kit.plate(24, 50, 8, 4), m*T(120, -20, 120))
def board_side(pool):
    """right of the tool board, on its own posts: hats, eye wash, blanket, evacuation bag, broom"""
    z = FLOOR; x = 4700; m0 = T(x, 4000, z)
    pool('bench_upright', 'cabinet', kit.box(2150, 60, 60, 4), T(x-34, 4200, z+8, 0, -90, 0)); pool('bench_foot', GALV, with_bolts(kit.plate(110, 110, 8, 6), [kit.bolt(10, 24).moved(T(a, a, 8)) for a in (-42, 42)]), T(x-34, 4200, z)); pool('hook_board', 'oak', cube(x-4, x+16, 3730, 4240, z+1950, z+2070), I, 'hook board', 'coach screws'); pool('hook_board', 'oak', cube(x-4, x+16, 3730, 4240, z+1180, z+1300), I)
    hat = _all(kit.rev([(0, 128)]+[(118*math.sin(t), 128*math.cos(t)) for t in (.25, .5, .75, 1., 1.25, 1.5)]+[(121, 0), (138, -4), (138, -7), (118, -4)]+[(114*math.sin(t), 123*math.cos(t)) for t in (1.5, 1.25, 1., .75, .5, .25)]+[(0, 123)]), cube(-9, 9, -80, 80, 118, 130)); 
    for i, (y, c) in enumerate(((3850, 'paint_white'), (4140, 'steel_yellow'))): pool('hard_hat' if c == 'paint_white' else 'hard_hat_b', c, hat, T(x+87.6, y, z+1890, 0, 62, 0), 'hard hat', 'hangs on a hook'); pool('coat_hook', 'stainless', kit.pipe([(x+16, y, z+2030), (x+60, y, z+2020), (x+70, y, z+2050)], 8, 12), I, 'hook', 'two screws')
    m = wall(x+16, 3860, z+1240, 0); pool('fire_blanket', 'plastic_red', _all(kit.plate(240, 330, 70, 12), *[cube(q-9, q+9, -215, -165, 30, 34) for q in (-50, 50)]), m*T(0, -60, 0), 'fire blanket, two pull tabs', 'two screws'); pool('blanket_label', 'label', kit.plate(180, 120, 1, 6), m*T(0, -20, 70), 'instructions', 'glued')
    m = wall(x+16, 4130, z+1240, 0); pool('eye_wash_box', 'paint_green', _all(cube(-120, 120, -150, 150, 0, 6), cube(-120, 120, -150, -144, 6, 90), cube(-120, 120, -40, -36, 6, 90)), m, 'eye-wash station', 'two screws'); pool('eye_wash_bottle', 'glass', kit.rev([(0, 0), (34, 0), (36, 5), (36, 120), (20, 145), (0, 145)]), [m*T(q, -143, 48, -90, 0, 0) for q in (-55, 55)], 'eye-wash bottle', 'clip'); pool('eye_wash_cap', 'paint_green', kit.rev([(0, 145), (30, 145), (36, 175), (12, 182), (0, 182)]), [m*T(q, -143, 48, -90, 0, 0) for q in (-55, 55)], 'cap shaped to the eye', 'thread')
    # evacuation bag on the floor below, with the descent device clipped on
    g = Location((x+190, 3985, z+166.2))*RZ(4); bag = kit.rev([(0, -230), (120, -230), (150, -215), (160, -170), (162, 0), (160, 170), (150, 215), (120, 230), (0, 230)]); pool('evacuation_bag', 'webbing', bag, g*RX(90), 'evacuation bag with 200 m of rope', 'stands ready', coat=(.80, .22, .02)); pool('bag_band', 'webbing', kit.tube(166, 161, 44), [g*RX(90)*T(0, 0, q-22) for q in (-80, 80)], 'band round the bag', 'sewn', coat=(.05, .05, .06)); pool('bag_grip', 'webbing', kit.pipe([(0, -118, 160), (0, -118, 230), (0, 118, 230), (0, 118, 160)], 18, 40), g, 'handles', 'sewn', coat=(.05, .05, .06))
    pool('descent_device', 'aluminium', _all(kit.rev([(0, 0), (70, 0), (74, 6), (74, 60), (66, 70), (0, 70)]), kit.rev([(20, 70), (52, 70), (52, 84), (20, 84)]), cube(-14, 14, 60, 120, 20, 40)), T(x+190, 3625, z), 'descent device with its brake drum', 'carabiner to the bag'); pool('descent_rope', 'rope', coil(72, 11, 6, 3, 40), T(x+190, 3625, z+97), 'rope of the descent device', 'coiled')
    # broom and shovel lean on the upright
    pool('broom_stick', 'oak', rod((x+56, 5800, z+70), (x+19.8, 5700, z+1450), 13), I, 'broom stick', 'clip'); pool('broom_head', 'oak', T(x+56, 5800, z+62)*cube(-30, 30, -190, 190, -14, 18), I, 'broom head', 'screw'); pool('broom_hair', 'rope', _all(*[T(x+56, 5800, z)*prism([(-24, q-13), (24, q-13), (28, q+13), (-28, q+13)], 48) for q in range(-175, 180, 29)]), I, 'bristles', 'glued', coat=(.25, .05, .03))
def coil_tie(d):
    """strap round a coil and the knee rail behind it, x along the radius of the coil, z out of the wall; HOLES presses it round both"""
    b = sbox(-1.25*d, -61, 1.25*d, 81+.85*d); o = b.buffer(12, quad_segs=3); w = lambda r: _poly([(x, -10, z) for x, z in list(r.coords)[:-1]]); return _ext(_face(w(o.exterior), w(b.exterior)), (0, 20, 0))
DRAINS = (4700, 4950); TROLLEY = (4060, 1960)
# ---- how heavy parts leave the nacelle: a davit that stands on any of twelve foot points beside them, a flat trolley to the hatch, the crane or the service winch down to the ship
DAVIT = [(x, s*3950) for s in SIDES for x in (-2450, -1675, 425, 1500, 2650)]+[(4045, s*2480) for s in SIDES]
def handling(pool):
    at4 = [(x+a, y+b) for x, y in DAVIT for a in (-118, 118) for b in (-118, 118)]
    pool('davit_bush', 'steel_machined', _one(kit.cyl(22, 59.9, .1)-kit.cyl(12.05, 80, 2)), [T(x, y, 1270) for x, y in at4], 'threaded bush M24 for the foot of the davit, level with the floor', 'welded to the girder or cross beam under the floor')
    x, y = DAVIT[-2]; own = [(x+a, y+b) for a in (-118, 118) for b in (-118, 118)]
    pool('davit_plug', 'plastic_black', kit.rev([(0, -16), (11.8, -16), (11.8, 0), (27, 0), (25, 2), (0, 2)]), [T(p, q, FLOOR+.1) for p, q in at4 if (p, q) not in own], 'plug that keeps dirt out of a foot point', 'pressed in')
    m = T(x, y, FLOOR, 0, 0, -115)          # stowed here, the arm over the way to the hatch
    pool('davit_mast', YEL, weld_up(_one(kit.plate(320, 320, 25, 20)-kit.cyl(70, 80, -20)), kit.tube(84, 74, 1500, 0), *[prism([(83, 24), (150, 24), (83, 190)], 12, -6).moved(RX(90)).moved(RZ(a)) for a in (0, 90, 180, 270)]), T(x, y, FLOOR+.1), 'mast of the davit: tube 168 x 10 on a foot plate 25 mm', 'four M24 in the bushes')
    pool('davit_bolt', BOLT, _all(kit.washer(24), kit.bolt(24, 70).moved(T(0, 0, 4.2))), [T(p, q, FLOOR+25.2) for p, q in own], 'M24 10.9 of the davit foot, turned in by hand and tightened', 'thread in the bush')
    arm = weld_up(kit.tube(73.4, 65, 1400, 900), kit.tube(84, 73.3, 40, 1500.2), kit.box(2130, 80, 120, 6).moved(T(60, 0, 2230)), rod((66, 0, 1700), (900, 0, 2180), 30))
    pool('davit_arm', YEL, arm, m, 'arm of the davit, turns in the mast: 1,000 kg at 1.4 m, 500 kg at 2.1 m', 'stands in the mast, collar on its rim')
    pool('davit_trolley', 'paint_dark', _all(*[cube(1200, 1320, *sorted((k*40.2, k*48)), 2120, 2330) for k in SIDES], rod((1260, -40, 2150), (1260, 40, 2150), 12), rod((1260, -40, 2305), (1260, 40, 2305), 14.9)), m, 'trolley on the arm of the davit', 'roller on the arm')
    pool('davit_hoist', YEL, weld_up(kit.rev([(0, -55), (95, -55), (105, -40), (105, 40), (95, 55), (0, 55)]).moved(T(1260, 0, 1960, 90, 0, 0)), _one(cube(1235, 1285, -10, 10, 2050, 2168)-rod((1260, -20, 2150), (1260, 20, 2150), 12.1))), m, 'hand chain hoist, 1,000 kg', 'lug on the bar of the trolley'); chain(pool, 'davit_chain', [tuple((m*T(1230, 0, 1854)).position), tuple((m*T(1230, 0, 1500)).position)], 27, 8, ('zinc_flake',)); chain(pool, 'davit_chain', [tuple((m*T(1330, 0, 1874)).position), tuple((m*T(1330, 0, 1000)).position)], 27, 6, ('zinc_flake',))
    pool('davit_hook', 'paint_red', _all(soft([Vector(*q) for q in ((0, 0, 0), (0, 0, -40), (0, 24, -80), (0, 30, -112), (0, 0, -140), (0, -32, -120), (0, -36, -100))], 20), kit.cyl(24, 60, -10)), m*T(1230, 0, 1442), 'hook of the hand hoist', 'chain pin')
    sign(pool, m*T(700, -40.1, 2230, 90, 0, 0), '1000 KG TO 1400 MM   500 KG TO 2100 MM', 660, 60, 20, 'label', name='davit_sign')
    x, y = TROLLEY; m = T(x, y, FLOOR)
    pool('load_trolley', 'paint_blue', _all(_one(weld_up(cube(-500, 500, -325, 325, 194, 200), *[cube(-500, 500, *sorted((k*325, k*319)), 150, 200) for k in SIDES], *[cube(*sorted((k*500, k*494)), -325, 325, 150, 200) for k in SIDES], *[cube(-70+q, 70+q, k*245-70, k*245+70, 184, 195) for q in (-410, 410) for k in SIDES])), ), m, 'flat trolley for 1,000 kg: carries motors, pumps and modules from the davit to the crane hatch', 'four castors, two with brakes')
    pool('load_trolley_fork', GALV, _all(cube(-45, 45, -45, 45, 176, 183.9), *[cube(-30, 30, *sorted((k*28, k*33)), 62, 176.1) for k in SIDES]), [m*T(q, k*245, 0) for q in (-410, 410) for k in SIDES], 'fork of a castor', 'four screws'); axle(pool, 'load_trolley', 9.8, 33, [m*T(q, k*245, 75, 0, 0, 0 if k > 0 else 180) for q in (-410, 410) for k in SIDES], 'a castor'); pool('load_trolley_wheel', 'rubber', kit.rev([(10, -25), (70, -25), (75, -20), (75, 20), (70, 25), (10, 25)]), [m*T(q, k*245, 75.1, 90, 0, 0) for q in (-410, 410) for k in SIDES], 'wheel of the load trolley, 150', 'axle')
    pool('load_trolley_strap', 'webbing', _all(*[cube(q-25, q+25, -327.5, 327.5, 200.1, 202.6) for q in (-200, 200)]), m, 'lashing straps of the load trolley', 'hooks under its edge')
def stay_box(pool):
    """what four people need when the weather keeps them on the turbine: on the main floor beside the way to the hatch"""
    m = T(4060, -2010, FLOOR); L, W, H = 500, 290, 560
    pool('stay_box', 'paint_red', _one(cube(-L, L, -W, W, 60, H)-cube(-L+3, L-3, -W+3, W-3, 63, H+10)), m, 'box for a night on the turbine: food, water and warmth for four people for three days', 'four clamps on the grating')
    pool('stay_box_lid', 'paint_red', _one(cube(-L-4, L+4, -W-4, W+4, H-30, H+3)-cube(-L-.6, L+.6, -W-.6, W+.6, H-40, H+.2)), m, 'lid of the box, with a seal; locked, the key hangs in the glass beside it', 'three hinges'); pool('stay_box_foot', GALV, _all(*[cube(q-40, q+40, -W-60, W+60, 0, 59.9) for q in (-380, 380)]), m, 'feet of the box', 'M10 through the grating')
    for q in (-380, 380):          # the one foot stands on a grating, the other on plate: there a tube fills the height
        pool('stay_box_bolt', BOLT, _all(kit.washer(10), kit.bolt(10, 105).moved(T(0, 0, 1.8)), _one(cube(-25, 25, -25, 25, -95.2, -90.1)-kit.cyl(5.3, 200, -150)), kit.nut(10).moved(T(0, 0, -95.3, 180, 0, 0)), *([kit.tube(12, 5.4, 23.8, -90)] if q > 0 else [])), [m*T(q, k*(W+30), 60) for k in SIDES], 'M10 with a plate under the floor: holds the box when the nacelle shakes', 'nut')
    pool('stay_box_hasp', 'stainless', _all(cube(-20, 20, -W-9, -W-4.1, H-120, H-4), kit.rev([(0, 0), (22, 0), (22, 24), (0, 24)]).moved(T(0, -W-9.1, H-140, 90, 0, 0))), m, 'hasp and lock of the box', 'riveted')
    pool('sleeping_bag', 'webbing', kit.rev([(0, 0), (105, 0), (112, 8), (112, 432), (105, 440), (0, 440)]), [m*T(-490+q, -170, 63.1+113+w, 0, 90, 0) for q in (0, 445) for w in (0, 226)], 'sleeping bag, rolled in its sack', 'lies in the box', coat=(.10, .18, .42))
    pool('water_can', 'plastic_grey', _all(kit.plate(230, 180, 300, 22), kit.cyl(22, 24, 300.1, 70, 0)), [m*T(-370+240*k, 190, 63.2) for k in range(3)], 'drinking water, 12 litres', 'stands in the box', coat=(.55, .72, .86)); pool('ration_box', 'oak', cube(-100, 100, -90, 90, 0, 140), [m*T(376, 190, 63.1+141*k) for k in range(3)], 'food for one day for four people', 'lies in the box', coat=(.42, .27, .14))
    pool('stay_lamp', YEL, kit.rev([(0, 0), (55, 0), (55, 40), (42, 50), (42, 150), (55, 160), (55, 185), (0, 185)]), m*T(438, -45, 63.1), 'lamp with a battery for sixty hours', 'stands in the box'); pool('radio_battery', 'plastic_black', kit.plate(60, 120, 40, 6), [m*T(320, 15, 63.1+41*k) for k in range(2)], 'spare battery of the hand radio', 'lies in the box'); pool('heat_pack', 'label_yellow', kit.plate(90, 170, 60, 14), [m*T(446, -197, 63.1+60.1*j) for j in range(6)], 'packs that warm food and hands without a flame', 'lie in the box'); pool('toilet_bag', 'plastic_grey', kit.plate(260, 200, 90, 20), m*T(-250, 180, 387.4), 'bags with absorber: a toilet without water', 'lie on the cans')
    sign(pool, m*T(0, -W-.2, 300, 90, 0, 0), 'EMERGENCY STAY   4 PEOPLE   3 DAYS', 700, 90, 22, 'label', name='stay_sign')
def odds(pool):
    """anchor points, load signs, drains, coils, slings: the small life of a nacelle"""
    a = with_bolts(_one(kit.plate(120, 120, 12, 10)-kit.cyl(10.4, 40, -10)), [kit.bolt(12, 30).moved(T(i*44, j*44, 12)) for i in SIDES for j in SIDES]); ring = _one(kit.eyebolt(20).moved(T(0, 0, 12))-cube(-40, 40, -40, 40, -80, .3))
    L_ = [wall(x+f*100, s*3750, z, 0 if f > 0 else 180) for x, f in ((-2900, 1), (3300, -1)) for s in SIDES for z in (2750-450, 6900-380, 8000)]+[wall(x, s*3690, 9290, -90*s) for x in (-1800, -400, 1000, 2200) for s in SIDES]
    # over the crane hatch, under the end of the crane beam where the trolley never comes: for a rope down through both hatches, 580 mm and more from every edge of both. 15 kN by hand: 3.8 kN in each M12, 20 MPa in the flange of 25, 26 kNm = 9 MPa in the beam behind its last hanger; the 5 t crane loads the same end more
    L_.append(T(4930, 0, RAIL_Z, 180, 0, 0))
    pool('anchor_plate', YEL, a, L_, 'anchor point for fall protection, painted yellow', 'four M12'); pool('anchor_eye', YEL, ring, L_, 'eye of the anchor point, 15 kN', 'thread M20')
    for s in SIDES:
        for x in (-1750, 1650): sign(pool, wall(x, s*4048.5, 5315, -90*s), '500 kg/m2', 420, 110, 54, 'label', name='load_sign')
        for x in DRAINS:          # over the two oil trays of the cover, which are the catch tanks: each has a level switch
            pool('floor_drain_pipe', 'stainless', _all(weld_up(kit.tube(30, 27.6, 1650, 0), cube(-25, 25, -90, -29, 1462, 1468))), T(x, s*1700, FLOOR-1650.2, 0, 0, 0 if s > 0 else 180), 'pipe from a floor drain down into the oil tray under the floor', 'welded to a bracket under the floor joist'); pool('floor_drain_screw', BOLT, kit.bolt(6, 14, 'button'), [T(x+93*math.cos(a), s*1700+93*math.sin(a), FLOOR+5) for a in (.5, 2.6, 4.71)], 'M6 of a floor drain, tapped in the plate')
        for x in DRAINS: pool('floor_drain', 'stainless', _all(kit.tube(105, 82, 5), _ext(_face(kit._circ(82), *[_poly([(b-5, -c, 0), (b+5, -c, 0), (b+5, c, 0), (b-5, c, 0)]) for b, c in ((-56, 46), (-28, 66), (0, 72), (28, 66), (56, 46))]), (0, 0, 4))), T(x, s*1700, FLOOR), 'floor drain with its strainer: oil and water go to the oil tray under the floor, which calls when it fills', 'three screws')
    # coils of cable tied on the rails, a sling round the tie, a clipped ladder
    for i, (x, y, z, R) in enumerate(((-2300, 4040, MEZZ+720, 170), (-300, -4040, MEZZ+700, 190), (2700, 4040, MEZZ+730, 150), (3050, -4040, MEZZ+700, 180), (XR-80, 2300, FLOOR+700, 190), (-3500, 2305, FLOOR+710, 160))):
        az = -90 if y > 0 else 90; az = 180 if x > 6000 else az; pool('spare_coil', 'cable_black', coil(R, (18, 14, 22, 16, 18, 14)[i], (6, 8, 5, 7, 6, 8)[i], i, 90), wall(x, y, z, az)*T(0, 0, 40), 'coil of spare cable, tied to the handrail', 'three ties'); d_ = (18, 14, 22, 16, 18, 14)[i]; ky = 572-z+(MEZZ if z > MEZZ else FLOOR); kx = ((R+.9*d_)**2-ky**2)**.5; [pool('coil_tie', 'rubber', coil_tie(d_), wall(x, y, z, az)*T(q*kx, ky, 0)*RZ(math.degrees(math.atan2(ky, q*kx))), 'rubber strap of a coil, round the knee rail', 'its buckle') for q in SIDES]
    o = [(153, 153), (153, -153), (30, -740), (0, -800), (-30, -740), (-153, -153), (-153, 153), (153, 153)]; b = LineString(o).buffer(2.8, join_style=1, quad_segs=2); sl = kit._ext(kit._face(kit._poly([(y, -30, z) for y, z in list(b.exterior.coords)[:-1]]), kit._poly([(y, -30, z) for y, z in list(b.interiors[0].coords)[:-1]])), (0, 60, 0))
    for x in XP: pool('sling', 'webbing', sl, T(x, 1000, 9250), 'round sling left on the portal beam', 'basket hitch', coat=(.35, .05, .30))
    # folding ladder clipped to the rear rail
    pool('hand_ladder', 'aluminium', _all(*[kit.box(2600, 60, 22, 2).moved(T(0, 0, q)) for q in (-190, 190)], *[rod((160+280*i, 0, -186), (160+280*i, 0, 186), 14) for i in range(9)]), wall(XR-60, -2200, FLOOR+640, 180)*T(-1300, 0, 34, 90, 0, 0)*RX(-0), 'hand ladder clipped to the rail', 'two straps'); pool('ladder_strap', 'webbing', kit.tube(56, 53, 40), [T(XR-57, y, FLOOR+640, 90, 0, 0) for y in (-3300, -1500)], 'strap', 'buckle')

def guards(pool):
    """hoops over the yaw motors that come up through the floor"""
    for i, l in enumerate(P.yaw_marks[0]):
        a = math.degrees(math.atan2(l.position.Y, l.position.X)); h = kit.pipe([(-345, 0, 0), (-345, 0, 520), (345, 0, 520), (345, 0, 0)], 34, 120)
        pool('drive_hoop', YEL, h, [T(l.position.X, l.position.Y, FLOOR, 0, 0, a+90)*T(0, q, 6, 0, 0, 0) for q in (-100, 100)], 'hoop that keeps feet and loads off a yaw motor', 'foot plates'); pool('drive_hoop_bar', YEL, rod((0, -100, 0), (0, 100, 0), 13), [T(l.position.X, l.position.Y, FLOOR+526, 0, 0, a+90)*T(q, 0, 0) for q in (-120, 120)], 'cross bar between the hoops', 'welded')
        pool('drive_hoop_foot', YEL, with_bolts(kit.plate(90, 90, 6, 8), [kit.bolt(10, 20).moved(T(s*31, 0, 6)) for s in SIDES]), [T(l.position.X, l.position.Y, FLOOR, 0, 0, a+90)*T(q, w, 0, 0, 0, 90) for q in (-345, 345) for w in (-100, 100)], 'foot of the hoop', 'two M10')
def shelves(pool):
    """rack with spares on the starboard upper deck, behind the switchgear"""
    x0, x1, y0, y1, z = 3345, 4260, -6060, -5620, MEZZ
    up = _all(_one(_ext(_face(_poly([(0, 0, 0), (45, 0, 0), (45, 3, 0), (3, 3, 0), (3, 45, 0), (0, 45, 0)])), (0, 0, 2044.9)).moved(T(0, 0, 5.1))-[cube(18, 30, -1, 4, q, q+22) for q in range(60, 1900, 160)]-[cube(-1, 4, 18, 30, q, q+22) for q in range(60, 1900, 160)]))
    for x, y, r in ((x0, y0, 0), (x1, y0, 90), (x1, y1, 180), (x0, y1, 270)): pool('rack_post', GALV, up, T(x, y, z, 0, 0, r), 'slotted post of the spares rack', 'foot plate'); pool('rack_foot', GALV, _one(kit.plate(104, 104, 5, 6)), T(x, y, z, 0, 0, r)*T(38, 38, 0), 'foot of the rack', 'two M10 through the floor'); RF = [T(x, y, z+5.1, 0, 0, r)*T(a, b, 0) for a, b in ((70, 24), (24, 70))]; pool('rack_foot_bolt', BOLT, kit.bolt(10, 28).moved(T(0, 0, 1.8)), RF, 'M10 through the floor with a plate under it: holds the spares rack when the nacelle shakes', 'nut'); pool('rack_foot_nut', BOLT, _all(kit.washer(10), _one(cube(-20, 20, -20, 20, -16.2, -11.1)-kit.cyl(5.3, 20, -20)), kit.nut(10).moved(T(0, 0, -16.3, 180, 0, 0))), RF, 'washer above, plate and nut under the floor', 'torque')
    for h in (150, 640, 1130, 1620, 2020): pool('rack_shelf', GALV, _all(cube(x0+4, x1-4, y0+4, y1-4, z+h, z+h+2), *[cube(x0+4, x1-4, *sorted((y, y+t)), z+h-34, z+h) for y, t in ((y0+4, 3), (y1-4, -3))]), I, 'shelf with folded edges', 'four M8'); SB = [T(x, y, z+h-16, r, 0, 0) for y, r in ((y1, -90), (y0, 90)) for x in (x0+24, x1-24)]; pool('shelf_bolt', BOLT, kit.bolt(8, 16), SB, 'M8 through the post and the folded edge of a shelf', 'nut'); pool('shelf_nut', BOLT, kit.nut(8), [m*T(0, 0, -7.1, 180, 0, 0) for m in SB], 'nut M8 of a shelf', 'torque')
    pool('rack_brace', GALV, _all(rod((x0+30, y0-3, z+180), (x1-30, y0-3, z+1960), 5), rod((x1-30, y0-10, z+180), (x0+30, y0-10, z+1960), 5)), I, 'cross brace', 'M8'); pool('rack_strap', 'webbing', cube(x0+10, x1-10, y1+1, y1+4, z+330, z+370), [T(0, 0, q) for q in (0, 490, 980)], 'strap across the shelf', 'buckle')
    r = np.random.default_rng(4)
    for k, h in enumerate((152, 642, 1132, 1622)):
        x = x0+60
        while x < x1-150:
            w = float(r.choice([130, 170, 210, 260])); H = float(r.choice([150, 200, 260, 310])); c = r.integers(0, 4); D = 330
            if x+w > x1-60: break
            if c == 0: R = w/2-6; pool('filter_cartridge', 'paint_white', kit.rev([(0, 0), (R, 0), (R, 14), (R-6, 16), (R-6, H-16), (R, H-14), (R, H), (0, H)]), T(x+w/2, (y0+y1)/2+40*r.uniform(-1, 1), z+h), 'spare filter element', 'strap')
            elif c == 1: pool('spare_bin', 'paint_blue', _one(prism([(-w/2+4, -D/2), (w/2-4, -D/2), (w/2-4, D/2), (-w/2+4, D/2)], 170)-cube(-w/2+7, w/2-7, -D/2+3, D/2-3, 3, 200)-cube(-w/2+7, w/2-7, D/2-40, D/2+40, 95, 200)), T(x+w/2, (y0+y1)/2, z+h), 'bin with spares', 'strap'); pool('spare_nut', BOLT, kit.nut(24), [T(x+w/2+43*(q % nc-(nc-1)/2), (y0+y1)/2+45*(q//nc % 6-2.5), z+h+3+19.3*(q//nc//6), 0, 0, 60*r.uniform(0, 1)) for nc in [int((w-20)//43)] for q in range(14)], 'spare nuts', '')
            else: pool('spare_box', 'oak', _all(cube(-w/2+4, w/2-4, -D/2, D/2, 0, H), cube(-24, 24, D/2, D/2+.6, 0, H), cube(-24, 24, -D/2, D/2, H, H+.6)), (lb := T(x+w/2, (y0+y1)/2+25*r.uniform(-1, 1), z+h, 0, 0, 4*r.uniform(-1, 1))), 'cardboard box with tape', 'strap', coat=(.42, .27, .14)); pool('box_label', 'label', kit.label(70, 50), lb*T(r.uniform(-20, 20), D/2+.7, H*.62, -90, 0, 0)*RZ(180), 'label', 'glued')
            x += w+14
    sign(pool, wall((x0+x1)/2, y1-3.9, z+1990, 90), 'SPARES  MAX 150 kg / SHELF', 620, 60, 26, 'label', name='rack_sign')
AIR_Z = 2493.8                                          # under the bowl of the filter
def air_line(pool):
    """service air along the edge beams with taps at the columns, detectors and signs under the decks"""
    for s in SIDES:
        y = s*4022; z = 5222; pool('air_pipe', 'stainless', kit.pipe([(-3200, y, z), (3180, y, z)], 27), I, 'service air, pipe 26.9', 'clips on the edge beam'); pool('air_clip', GALV, _all(_one(kit.tube(16, 13.6, 24, -12).moved(RY(90))), cube(-12, 12, 16, 24, -9, 9), cube(-16, 16, 24, 28, -13, 13)), [T(x, y, z, 0, 0, 0 if s > 0 else 180) for x in (-3050, -2330, -1550, -750, 100, 900, 1650, 2500, 3050)], 'clip of the air pipe', 'web of the edge beam')
        pool('air_cap', 'brass', kit._all(kit._hexc(36, 22, 0, True)), [T(-3200, y, z, 0, -90, 0), T(3180, y, z, 0, 90, 0)], 'end cap', 'thread')
        for x in (-1100, 1100):
            x_ = 970 if x > 0 else -1230 if s > 0 else -970; pool('air_drop', 'stainless', kit.pipe([(x_, y, z-14), (x_, y, z-120), (x_, s*3895, z-235), (x_, s*3895, 2700)], 21, 60), I, 'drop to an air tap', 'clips')
            pool('air_valve', 'brass', kit.valve(21), T(x_, s*3895, 2660, 0, 90, 0), 'ball valve of the air tap', 'thread'); pool('air_filter', 'plastic_grey', kit.filter_bowl(60), T(x_, s*3895, 2620), 'filter with regulator', 'thread'); pool('air_hose', 'hose_black', soft([Vector(x_+e*a_, s*b_, c_) for e in [-1 if x > 0 or s > 0 else 1] for a_, b_, c_ in ((0, 3895, AIR_Z), (0, 3895, AIR_Z-40), (22, 3886, 2320), (36, 3877, 1960), (30, 3888, 1700), (30, 3888, 1610.3))], 17), I, 'air hose, hangs beside the column', 'quick coupling'); pool('air_coupling', 'brass', kit.rev([(0, 0), (11, 0), (11, 12), (14, 16), (14, 40), (10, 48), (6, 52), (6, 70), (0, 70)]), T(x_+30*(-1 if x > 0 or s > 0 else 1), s*3888, 1540), 'quick coupling', 'hose clamp')
        for x in (-2200, 0, 2200): pool('detector', 'cabinet', _all(kit.rev([(0, 0), (52, 0), (52, -14), (0, -14)]), kit.rev([(0, -14), (46, -14), (44, -34), (30, -48), (0, -50)])), T(x, s*5030, 5230), 'smoke detector under the deck', 'base plate')
        for x, t in ((-1440, 'TRANSFORMER' if s < 0 else 'CONVERTER'), (1650, 'TRANSFORMER' if s < 0 else 'CONVERTER')): pool('hang_sign_rod', 'stainless', _all(*[rod((x+q, s*4095, 4990), (x+q, s*4095, 5200), 3) for q in (-190, 190)]), I, 'rod of a hanging sign', 'edge beam'); sign(pool, wall(x, s*4096, 4930, -90*s), t, 460, 120, 44, 'paint_blue', 'label', 'hang_sign')
def cart(pool):
    """tool cart, bolt tensioner pump with hoses, oil pads, cones: work goes on behind the hatch"""
    m = T(5870, 3150, FLOOR, 0, 0, 82); pool('cart_body', 'paint_red', _all(cube(-330, 330, -220, -216, 150, 860), cube(-330, 330, 216, 220, 150, 860), cube(-330, -326, -216, 216, 150, 860), cube(-326, 326, -216, 216, 150, 154), cube(326-20, 330-20, -216, 216, 150, 860)), m, 'tool cart', 'wheels with a brake'); pool('cart_top', 'rubber', _one(kit.plate(700, 480, 30, 20)-cube(-320, 320, -210, 210, 8, 40)), m*T(0, 0, 860), 'tray on the cart', 'clips')
    for i, h in enumerate((80, 80, 110, 110, 150, 150)): z = 850-sum((80, 80, 110, 110, 150, 150)[:i+1]); pool('cart_drawer', 'paint_red', _all(cube(310, 330, -212, 212, z+3, z+h-2), cube(330, 344, -180, 180, z+h-20, z+h-16)), m, 'drawer of the cart', 'ball slides')
    pool('cart_wheel', 'rubber', kit.rev([(20, -16), (58, -16), (62, -10), (62, 10), (58, 16), (20, 16)]), [m*T(a, b, 62, 90, 0, 0) for a in (-270, 270) for b in (-170, 170)], 'wheel', 'axle'); pool('cart_fork', GALV, _all(cube(-24, 24, -24, 24, 142, 150), *[cube(-26, 26, *sorted((s*20, s*24)), 36, 142) for s in SIDES]), [m*T(a, b, 0) for a in (-270, 270) for b in (-170, 170)], 'fork of a wheel', 'four screws'); axle(pool, 'cart', 19.9, 24, [m*T(a, b, 62, 0, 0, 0 if b > 0 else 180) for a in (-270, 270) for b in (-170, 170)], 'a wheel'); pool('cart_grip', 'stainless', kit.pipe([(-330, -170, 800), (-400, -170, 850), (-400, 170, 850), (-330, 170, 800)], 24, 40), m, 'push bar', 'two bolts')
    pool('spanner_loose', 'stainless', spanner(36), m*T(-262, 62, 868.1, 0, 0, 90), 'spanner left on the cart', ''); pool('spanner_loose', 'stainless', spanner(24), m*T(-262, -62, 868.1, 0, 0, 90)); pool('big_socket', 'paint_dark', kit._all(_one(kit.tube(60, 40, 130)-kit._hex(94, 60, 90))), [m*T(250, -145, 868), m*T(250, 145, 868)], 'impact socket for the big studs', '')
    p = T(5880, -3050, FLOOR, 0, 0, 100); pool('tensioner_tank', 'paint_blue', _all(_one(kit.plate(360, 260, 220, 20))), p*T(0, 0, 40), 'tank of the hydraulic pump for the bolt tensioners', 'frame'); pool('tensioner_motor', 'paint_dark', kit.motor(170, 260), p*T(-140, 0, 356), 'motor of the pump', 'four bolts'); pool('tensioner_frame', YEL, _all(*[kit.pipe([(a, -150, .1), (a, -150, 560), (a, 150, 560), (a, 150, .1)], 27, 60) for a in (-200, 200)], *[rod((-187, b, 40), (187, b, 40), 11) for b in (-150, 150)], *[rod((-187, b, 560), (187, b, 560), 11) for b in (-60, 60)]), p, 'carrying frame of the pump', 'bolts'); pool('tensioner_gauge', 'stainless', kit.gauge(), p*T(146, 90, 260), 'pressure gauge', 'thread')
    for i in range(2): pool('tensioner_hose', 'hose_black', soft([(p*T(e*a_, b_, c_)).position for e in [2*i-1] for a_, b_, c_ in ((35, 130.2, 200), (35, 175, 197), (42, 245, 120), (65, 310, 25), (110, 350, 7), (190, 365, 7), (270, 330, 7), (300, 260, 7), (285, 200, 7))], 13), I, 'pressure hose', 'couplings')
    pool('cone', 'webbing', _all(kit.rev([(108, 24), (120, 24), (32, 486), (22, 490), (18, 486)]), _one(kit.plate(300, 300, 24, 20)-kit.cyl(104, 60, -10))), [T(3800, 1330, FLOOR, 0, 0, 20), T(3790, -1320, FLOOR, 0, 0, 50)], 'warning cone beside the open hatch', '', coat=(.80, .20, .02)); pool('cone_band', 'label', kit.rev([(92.3, 170), (95, 170), (72, 292), (69.2, 292)]), [T(3800, 1330, FLOOR, 0, 0, 20), T(3790, -1320, FLOOR, 0, 0, 50)], 'white band', 'glued')

# ---- what neighbours stand on the floors and screw through them (nacelle, mm): their feet, x0, x1, y0, y1; their screws, size, length below the head, height of the head, places
FEET = {FLOOR: [(-4310, -4300, -4210, -4090), (-4310, -4300, -3110, -2990), (-4310, -4300, -2310, -2190), (-4310, -4300, 2190, 2310), (-4310, -4300, 2990, 3110), (-4310, -4300, 4090, 4210), (-4270, -4150, -3899, -3824), (-4270, -4150, -3158, -3084), (-4255, -4165, -2868, -2748), (-4220, -3960, -5030, -4770), (-4220, -3960, 4770, 5030), (-4113, -4087, -3389, -3191), (-4100, -4059, 2740, 2840), (-4100, -4059, 2840, 2940), (-4100, -4059, 2940, 3040), (-4100, -4059, 3040, 3140), (-4100, -4059, 3140, 3240), (-4100, -4059, 3240, 3340), (-4100, -4059, 3340, 3440), (-4100, -4059, 3440, 3540), (-4100, -4059, 3540, 3640), (-4100, -4059, 3640, 3740), (-4100, -4000, 2640, 2740), (-4100, -4000, 3740, 3840), (-4100, -4000, 3840, 3901), (-3890, -3630, -4770, -4510), (-3890, -3630, 4510, 4770), (-3835, -3745, -3908, -3787), (-3835, -3745, -2868, -2748), (-3760, -3240, -3140, -3060), (-3723, -3697, -3389, -3191), (-3674, -3306, -3814, -3446), (-3433, -3407, -2834, -2636), (-3270, -3170, -2905, -2871), (-3270, -3170, -2599, -2564), (-3253, -3227, -2834, -2636), (-3170, -3070, -2905, -2871), (-3170, -3070, -2599, -2564), (-3161, -3100, 2640, 2740), (-3141, -3100, 2740, 2840), (-3141, -3100, 2840, 2940), (-3141, -3100, 2940, 3040), (-3141, -3100, 3040, 3140), (-3141, -3100, 3140, 3240), (-3141, -3100, 3240, 3340), (-3141, -3100, 3340, 3440), (-3141, -3100, 3440, 3511), (-3127, -3093, 2659, 2692), (-3117, -3042, -2199, -2103), (-3111, -3036, 2109, 2205), (-3100, -3059, 2640, 2740), (-3100, -3000, 3140, 3240), (-3100, -3000, 3240, 3340), (-3072, -2737, -2201, -1866), (-3072, -2737, 1866, 2201), (-3070, -2970, -2905, -2871), (-3070, -2970, -2599, -2564), (-3000, -2900, 3229, 3240), (-3000, -2900, 3240, 3311), (-2970, -2870, -2905, -2871), (-2970, -2870, -2599, -2564), (-2900, -2819, 3229, 3240), (-2900, -2819, 3240, 3311), (-2882, -2800, 2790, 3500), (-2870, -2809, -2905, -2871), (-2870, -2809, -2599, -2564), (-2843, -2817, -2834, -2636), (-2770, -2729, 2531, 2594), (-2770, -2729, 2593, 2652), (-2433, -2407, -2834, -2636), (-2398, -2298, 4450, 4511), (-2398, -2298, 5339, 5350), (-2398, -2298, 5350, 5401), (-2298, -2254, 4450, 4511), (-2298, -2254, 5339, 5350), (-2298, -2254, 5350, 5401), (-2270, -2229, 2493, 2594), (-2270, -2229, 2593, 2614), (-2116, -2098, 4450, 4511), (-2116, -2098, 5339, 5350), (-2116, -2098, 5350, 5401), (-2098, -1998, 4450, 4511), (-2098, -1998, 5339, 5350), (-2098, -1998, 5350, 5401), (-1998, -1898, 4450, 4511), (-1998, -1898, 5339, 5350), (-1998, -1898, 5350, 5401), (-1993, -1967, -2834, -2636), (-1898, -1824, 4450, 4511), (-1898, -1824, 5339, 5350), (-1898, -1824, 5350, 5401), (-1804, -1470, -3312, -2978), (-1804, -1470, 2978, 3312), (-1787, -1686, -3361, -3295), (-1782, -1681, 3301, 3367), (-1686, -1598, 4450, 4511), (-1686, -1598, 5339, 5350), (-1686, -1598, 5350, 5401), (-1598, -1541, 4450, 4511), (-1598, -1541, 5339, 5350), (-1598, -1541, 5350, 5401), (-1573, -1547, -2834, -2636), (-1518, -1418, 4450, 4511), (-1518, -1418, 5339, 5350), (-1518, -1418, 5350, 5401), (-1418, -1374, 4450, 4511), (-1418, -1374, 5339, 5350), (-1418, -1374, 5350, 5401), (-1370, 2550, -6020, -5980), (-1370, 2550, -5520, -5480), (-1370, 2550, -5070, -5030), (-1370, 2550, -4920, -4880), (-1370, 2550, -4420, -4380), (-1236, -1218, 4450, 4511), (-1236, -1218, 5339, 5350), (-1236, -1218, 5350, 5401), (-1218, -1118, 4450, 4511), (-1218, -1118, 5339, 5350), (-1218, -1118, 5350, 5401), (-1118, -1018, 4450, 4511), (-1118, -1018, 5339, 5350), (-1118, -1018, 5350, 5401), (-1111, -876, 6461, 6491), (-1111, -875, -6491, -6461), (-1018, -944, 4450, 4511), (-1018, -944, 5339, 5350), (-1018, -944, 5350, 5401), (-1010, -890, -5720, -5600), (-1010, -890, -4760, -4640), (-1008, -992, -6249, -6232), (-1008, -992, 6232, 6249), (-806, -718, 4450, 4511), (-806, -718, 5339, 5350), (-806, -718, 5350, 5401), (-718, -661, 4450, 4511), (-718, -661, 5339, 5350), (-718, -661, 5350, 5401), (-638, -538, 4450, 4511), (-638, -538, 5339, 5350), (-638, -538, 5350, 5401), (-584, -483, -4584, -4483), (-583, -483, -4484, -4415), (-538, -494, 4450, 4511), (-538, -494, 5339, 5350), (-538, -494, 5350, 5401), (-509, -500, -3204, -3103), (-509, -500, -3104, -3003), (-509, -500, -3004, -2943), (-509, -500, 2943, 3044), (-509, -500, 3043, 3144), (-509, -500, 3143, 3205), (-484, -417, -4484, -4417), (-484, -415, -4583, -4483), (-356, -338, 4450, 4511), (-356, -338, 5339, 5350), (-356, -338, 5350, 5401), (-338, -238, 4450, 4511), (-338, -238, 5339, 5350), (-338, -238, 5350, 5401), (-238, -138, 4450, 4511), (-238, -138, 5339, 5350), (-238, -138, 5350, 5401), (-167, 167, -3713, -3378), (-167, 167, 3378, 3713), (-138, -64, 4450, 4511), (-138, -64, 5339, 5350), (-138, -64, 5350, 5401), (-54, 50, -3778, -3732), (-50, 54, 3732, 3778), (74, 162, 4450, 4511), (74, 162, 5339, 5350), (74, 162, 5350, 5401), (162, 219, 4450, 4511), (162, 219, 5339, 5350), (162, 219, 5350, 5401), (242, 342, 4450, 4511), (242, 342, 5339, 5350), (242, 342, 5350, 5401), (342, 386, 4450, 4511), (342, 386, 5339, 5350), (342, 386, 5350, 5401), (440, 560, -5720, -5600), (440, 560, -4760, -4640), (500, 509, -3204, -3103), (500, 509, -3104, -3003), (500, 509, -3004, -2943), (500, 509, 2943, 3044), (500, 509, 3043, 3144), (500, 509, 3143, 3205), (524, 542, 4450, 4511), (524, 542, 5339, 5350), (524, 542, 5350, 5401), (542, 642, 4450, 4511), (542, 642, 5339, 5350), (542, 642, 5350, 5401), (642, 742, 4450, 4511), (642, 742, 5339, 5350), (642, 742, 5350, 5401), (742, 816, 4450, 4511), (742, 816, 5339, 5350), (742, 816, 5350, 5401), (954, 1042, 4450, 4511), (954, 1042, 5339, 5350), (954, 1042, 5350, 5401), (992, 1008, -6320, -6303), (992, 1008, 6303, 6320), (1042, 1099, 4450, 4511), (1042, 1099, 5339, 5350), (1042, 1099, 5350, 5401), (1122, 1222, 4450, 4511), (1122, 1222, 5339, 5350), (1122, 1222, 5350, 5401), (1222, 1266, 4450, 4511), (1222, 1266, 5339, 5350), (1222, 1266, 5350, 5401), (1404, 1422, 4450, 4511), (1404, 1422, 5339, 5350), (1404, 1422, 5350, 5401), (1422, 1522, 4450, 4511), (1422, 1522, 5339, 5350), (1422, 1522, 5350, 5401), (1470, 1804, -3312, -2978), (1470, 1804, 2978, 3312), (1522, 1622, 4450, 4511), (1522, 1622, 5339, 5350), (1522, 1622, 5350, 5401), (1622, 1696, 4450, 4511), (1622, 1696, 5339, 5350), (1622, 1696, 5350, 5401), (1630, 1731, -2516, -2425), (1660, 1731, -2597, -2515), (1681, 1782, -3367, -3301), (1686, 1787, 3295, 3361), (1730, 1831, -2616, -2515), (1730, 1831, -2516, -2415), (1743, 1806, -2416, -2390), (1830, 1849, -2516, -2435), (1830, 1870, -2562, -2515), (1834, 1922, 4450, 4511), (1834, 1922, 5339, 5350), (1834, 1922, 5350, 5401), (1890, 2010, -5720, -5600), (1890, 2010, -4760, -4640), (1922, 1979, 4450, 4511), (1922, 1979, 5339, 5350), (1922, 1979, 5350, 5401), (2002, 2102, 4450, 4511), (2002, 2102, 5339, 5350), (2002, 2102, 5350, 5401), (2102, 2146, 4450, 4511), (2102, 2146, 5339, 5350), (2102, 2146, 5350, 5401), (2216, 2317, -4584, -4483), (2217, 2317, -4484, -4415), (2284, 2302, 4450, 4511), (2284, 2302, 5339, 5350), (2284, 2302, 5350, 5401), (2302, 2402, 4450, 4511), (2302, 2402, 5339, 5350), (2302, 2402, 5350, 5401), (2316, 2383, -4484, -4417), (2316, 2385, -4583, -4483), (2402, 2502, 4450, 4511), (2402, 2502, 5339, 5350), (2402, 2502, 5350, 5401), (2502, 2576, 4450, 4511), (2502, 2576, 5339, 5350), (2502, 2576, 5350, 5401), (2714, 2802, 4450, 4511), (2714, 2802, 5339, 5350), (2714, 2802, 5350, 5401), (2737, 3072, -2201, -1866), (2737, 3072, 1866, 2201), (2770, 2950, -5260, -5100), (2770, 2950, -4640, -4480), (2802, 2859, 4450, 4511), (2802, 2859, 5339, 5350), (2802, 2859, 5350, 5401), (2816, 2879, -1023, -988), (2839, 2902, -952, -917), (2870, 3050, -2610, -2430), (2870, 3050, 2430, 2610), (2904, 3013, 967, 1633), (2920, 2944, 4390, 5469), (3005, 3155, -5670, -5570), (3005, 3155, -4530, -4430), (3005, 3155, 4430, 4530), (3005, 3155, 5570, 5670), (3036, 3111, -2205, -2109), (3042, 3117, 2103, 2199), (3050, 3151, -252, -247), (3050, 3151, 248, 253), (3072, 3142, -234, 217), (3150, 3243, -252, -247), (3150, 3243, 248, 253), (3205, 3435, -4373, -4223), (3419, 3591, -4128, -4051), (3419, 3591, 4051, 4128), (3625, 3775, -5670, -5570), (3625, 3775, -4530, -4430), (3625, 3775, 4430, 4530), (3625, 3775, 5570, 5670), (3965, 4195, 4223, 4373), (4245, 4395, -5670, -5570), (4245, 4395, -4530, -4430), (4245, 4395, 4430, 4530), (4245, 4395, 5570, 5670), (4580, 5220, -5100, -5050), (4580, 5220, -4650, -4600), (5048, 5510, -4160, -3740), (5048, 5510, 3740, 4160), (5345, 5850, -5699, -5641), (5345, 5850, -5159, -5101), (5345, 5850, -4619, -4561), (5345, 5850, -4229, -4171), (5771, 6006, -6420, -6371), (5771, 6006, 6371, 6420), (5788, 5817, -6491, -6403), (5788, 5817, 6403, 6491), (5793, 5821, -6498, -6471), (5793, 5821, 6471, 6498), (5855, 6005, -5735, -5605), (5855, 6005, -4845, -4715), (5855, 6005, -4125, -3994), (5892, 5908, -6187, -6170), (5892, 5908, 6170, 6187), (6190, 6290, -4051, -3950), (6190, 6290, -3951, -3850), (6190, 6290, 3849, 3950), (6190, 6290, 3949, 4050), (6290, 6390, -4051, -3950), (6290, 6390, -3951, -3850), (6290, 6390, 3849, 3950), (6290, 6390, 3949, 4050)],
 MEZZ: [(-3290, 1072, 5150, 5210), (-3290, 1072, 5640, 5700), (-3200, 110, -5920, -5820), (-3200, 110, -5340, -5240), (-3170, -3130, -5981, -5920), (-3170, -3130, -5401, -5340), (-3075, -2965, 4975, 5085), (-3010, -710, 5735, 6065), (-2848, -2748, -5240, -5179), (-2848, -2748, -4981, -4940), (-2848, -2748, -4940, -4919), (-2748, -2744, -5240, -5179), (-2748, -2744, -4981, -4940), (-2748, -2744, -4940, -4919), (-2683, -2623, 5275, 5333), (-2606, -2548, -5240, -5179), (-2606, -2548, -4981, -4940), (-2606, -2548, -4940, -4919), (-2548, -2448, -5240, -5179), (-2548, -2448, -4981, -4940), (-2548, -2448, -4940, -4919), (-2448, -2394, -5240, -5179), (-2448, -2394, -4981, -4940), (-2448, -2394, -4940, -4919), (-2256, -2248, -5240, -5179), (-2256, -2248, -4981, -4940), (-2256, -2248, -4940, -4919), (-2248, -2151, -5240, -5179), (-2248, -2151, -4981, -4940), (-2248, -2151, -4940, -4919), (-2220, -2180, -5981, -5920), (-2220, -2180, -5401, -5340), (-2145, -2035, 4975, 5085), (-2116, -2054, -5591, -5529), (-2005, -1895, -4965, -4855), (-1981, -1919, -5591, -5529), (-1846, -1784, -5591, -5529), (-1787, -1733, 5330, 5390), (-1748, -1648, -5240, -5179), (-1748, -1648, -4981, -4940), (-1748, -1648, -4940, -4919), (-1704, -1656, 5273, 5327), (-1648, -1644, -5240, -5179), (-1648, -1644, -4981, -4940), (-1648, -1644, -4940, -4919), (-1506, -1448, -5240, -5179), (-1506, -1448, -4981, -4940), (-1506, -1448, -4940, -4919), (-1448, -1348, -5240, -5179), (-1448, -1348, -4981, -4940), (-1448, -1348, -4940, -4919), (-1348, -1294, -5240, -5179), (-1348, -1294, -4981, -4940), (-1348, -1294, -4940, -4919), (-1313, -1267, 5277, 5323), (-1233, -1187, 5277, 5323), (-1156, -1148, -5240, -5179), (-1156, -1148, -4981, -4940), (-1156, -1148, -4940, -4919), (-1148, -1051, -5240, -5179), (-1148, -1051, -4981, -4940), (-1148, -1051, -4940, -4919), (-1120, -1080, -5981, -5920), (-1120, -1080, -5401, -5340), (-1033, -987, 5277, 5323), (-963, -917, 5277, 5323), (-955, -845, 4975, 5085), (-905, -795, -4965, -4855), (-881, -839, 5277, 5323), (-648, -548, -5240, -5179), (-648, -548, -4981, -4940), (-648, -548, -4940, -4919), (-548, -544, -5240, -5179), (-548, -544, -4981, -4940), (-548, -544, -4940, -4919), (-406, -348, -5240, -5179), (-406, -348, -4981, -4940), (-406, -348, -4940, -4919), (-348, -248, -5240, -5179), (-348, -248, -4981, -4940), (-348, -248, -4940, -4919), (-248, -194, -5240, -5179), (-248, -194, -4981, -4940), (-248, -194, -4940, -4919), (-56, -48, -5240, -5179), (-56, -48, -4981, -4940), (-56, -48, -4940, -4919), (-48, 49, -5240, -5179), (-48, 49, -4981, -4940), (-48, 49, -4940, -4919), (-20, 20, -5981, -5920), (-20, 20, -5401, -5340), (84, 146, -5591, -5529), (219, 281, -5591, -5529), (354, 416, -5591, -5529), (365, 475, 4975, 5085), (505, 615, -4965, -4855), (560, 601, -5230, -5130), (560, 601, -5130, -5030), (560, 601, -5030, -4930), (602, 678, -5083, -5007), (899, 941, -5230, -5130), (899, 941, -5130, -5030), (899, 941, -5030, -4930), (899, 941, -4930, -4859), (1060, 3290, -5610, -5510), (1060, 3290, -5190, -5090), (1080, 1120, -5510, -5449), (1080, 1120, -5090, -5029), (1095, 1186, 5200, 5291), (1095, 1186, 5609, 5700), (1180, 1815, 6078, 6210), (1246, 1334, 5486, 5574), (1341, 1429, 5486, 5574), (1504, 1595, 5200, 5291), (1504, 1595, 5609, 5700), (1531, 1559, -5244, -5216), (1596, 1624, -5232, -5204), (1605, 1715, 4975, 5085), (1661, 1689, -5220, -5192), (1714, 1786, 5184, 5256), (2180, 2220, -5510, -5449), (2180, 2220, -5090, -5029), (2245, 2355, -4965, -4855), (2545, 2605, -5864, -5804), (2614, 2686, 5184, 5256), (2614, 2686, 6094, 6166), (2894, 2906, 5240, 5277), (2940, 3050, 5285, 5395), (2940, 3050, 5665, 5775), (3054, 3066, 5240, 5277), (3095, 3155, -5864, -5804), (3154, 3166, 5240, 5277), (3170, 3210, -5510, -5449), (3170, 3210, -5090, -5029), (3260, 3370, 5285, 5395), (3260, 3370, 5665, 5775), (3345, 3455, -4965, -4855), (3480, 3581, -4150, -4049), (3481, 3582, 4025, 4126), (3481, 3582, 4125, 4204), (3490, 3581, -4204, -4149), (3505, 3581, -4050, -4024), (3524, 3596, 5164, 5236), (3524, 3596, 5824, 5896), (3580, 3653, -4050, -4026), (3580, 3681, -4237, -4149), (3580, 3681, -4150, -4049), (3581, 3682, 4026, 4126), (3581, 3682, 4125, 4226), (3643, 3757, -5017, -4903), (3643, 3757, -4657, -4543), (3643, 3757, 4543, 4657), (3643, 3757, 4903, 5017), (3645, 3682, 4225, 4237), (3680, 3781, -4250, -4149), (3680, 3781, -4150, -4059), (3681, 3782, 4059, 4126), (3681, 3782, 4125, 4226), (3681, 3782, 4225, 4270), (3720, 3781, -4270, -4249), (3764, 3964, -4840, -4640), (3764, 3964, 4640, 4840), (3780, 3881, -4303, -4249), (3780, 3881, -4250, -4149), (3780, 3881, -4150, -4091), (3781, 3882, 4091, 4126), (3781, 3882, 4125, 4226), (3781, 3882, 4225, 4303), (3880, 3958, -4150, -4124), (3880, 3981, -4336, -4249), (3880, 3981, -4250, -4149), (3881, 3982, 4125, 4226), (3881, 3982, 4225, 4326), (3949, 3982, 4325, 4336), (3980, 4081, -4350, -4249), (3980, 4081, -4250, -4157), (3981, 4082, 4157, 4226), (3981, 4082, 4225, 4326), (3981, 4082, 4325, 4369), (4025, 4081, -4369, -4349), (4080, 4181, -4402, -4349), (4080, 4181, -4350, -4249), (4080, 4181, -4250, -4190), (4081, 4182, 4190, 4226), (4081, 4182, 4225, 4326), (4081, 4182, 4325, 4402), (4180, 4262, -4250, -4223), (4180, 4281, -4434, -4349), (4180, 4281, -4350, -4249), (4181, 4282, 4225, 4326), (4181, 4282, 4325, 4426), (4254, 4282, 4425, 4435), (4254, 4326, 5164, 5236), (4254, 4326, 5824, 5896), (4280, 4381, -4450, -4349), (4280, 4381, -4350, -4256), (4281, 4382, 4256, 4326), (4281, 4382, 4325, 4426), (4281, 4382, 4425, 4467), (4329, 4381, -4467, -4449), (4380, 4481, -4500, -4449), (4380, 4481, -4450, -4349), (4380, 4481, -4350, -4289), (4381, 4482, 4289, 4326), (4381, 4482, 4325, 4426), (4381, 4482, 4425, 4500), (4480, 4566, -4350, -4321), (4480, 4581, -4533, -4449), (4480, 4581, -4450, -4349), (4481, 4491, 4322, 4326), (4481, 4582, 4325, 4426), (4481, 4582, 4425, 4526), (4558, 4582, 4525, 4533), (4580, 4681, -4550, -4449), (4580, 4681, -4450, -4354), (4581, 4682, 4354, 4426), (4581, 4682, 4425, 4526), (4581, 4682, 4525, 4566), (4633, 4681, -4566, -4549), (4680, 4781, -4599, -4549), (4680, 4781, -4550, -4449), (4680, 4781, -4450, -4387), (4681, 4782, 4387, 4426), (4681, 4782, 4425, 4526), (4681, 4782, 4525, 4599), (4780, 4871, -4450, -4420), (4780, 4881, -4632, -4549), (4780, 4881, -4550, -4449), (4781, 4795, 4420, 4426), (4781, 4882, 4425, 4526), (4781, 4882, 4525, 4626), (4862, 4882, 4625, 4632), (4880, 4981, -4650, -4549), (4880, 4981, -4550, -4453), (4881, 4982, 4453, 4526), (4881, 4982, 4525, 4626), (4881, 4982, 4625, 4665), (4937, 4981, -4664, -4649), (4980, 5081, -4697, -4649), (4980, 5081, -4650, -4549), (4980, 5081, -4550, -4486), (4981, 5082, 4486, 4526), (4981, 5082, 4525, 4626), (4981, 5082, 4625, 4697), (5080, 5175, -4550, -4519), (5080, 5181, -4730, -4649), (5080, 5181, -4650, -4549), (5081, 5100, 4519, 4526), (5081, 5182, 4525, 4626), (5081, 5182, 4625, 4726), (5167, 5182, 4725, 4730), (5180, 5281, -4750, -4649), (5180, 5281, -4650, -4551), (5181, 5282, 4552, 4626), (5181, 5282, 4625, 4726), (5181, 5282, 4725, 4751), (5280, 5339, -4650, -4584), (5280, 5340, -4747, -4649), (5281, 5315, 4725, 4747), (5281, 5330, 4584, 4626), (5281, 5340, 4625, 4726)]}
GUESTS = [(12, 60, 5470, [(580, -5212), (920, -5212), (580, -4878), (920, -4878), (1170, 5275), (1580, 5275)]), (10, 60, 5470, [(x+a, y+b) for y, l in ((-4910, (3415, 2335, 480, -850, -1950)), (5030, (1660, 420, -900, -2090, -3020))) for x in l for a in (-42, 42) for b in (-42, 42)]),
 (16, 66, 1343.2, [(-3560+x, 3270+y) for x, y in ((-490, -595), (450, -595), (-490, 595), (680, 0))]),
 (16, 66, 1343, [(x, y) for x in (-2285, -1620, -1405, -740, -525, 140, 355, 1020, 1235, 1900, 2115, 2780) for y in (4486, 5364)]+[(x, y) for x in (5875, 5985) for y in (-5718, -5622, -4828, -4732, -4108, -4012)]),
 (16, 66, 5473, [(x, y) for l, r in (((-2775, -2285, -1675, -1185, -575, -85), (-5204, -4956)), ((-3100, -2480, -2280, -1660, -1460, -840), (5180, 5670)), ((2575, 3125), (-5834, -5586)), ((1750, 2650), (5220, 6130))) for x in l for y in r]),
 (12, 22, 1340, [(x, y) for x in (2750, 2890) for y in (-5240, -5120, -4620, -4500)]),
 (16, 60, 5472, [(x, s*y) for s in SIDES for x in (3769, 3959) for y in (4665, 4815)])]
def guests(): return [Part(f'guest_{i}', BOLT, 'nacelle', functools.partial(kit.bolt, d, L), at=[T(x, y, z) for x, y in l]) for i, (d, L, z, l) in enumerate(GUESTS+[(12, 66, 1340, P.station_bolts[0]), (12, 100, 1340, P.station_bolts[1])])]
# ---- holes: the screws, the plates they pass, play in radius, further than the tip. Play None: the first sits in the second, which gives way to it (a bore, a slot, a coped end)
FLOORS = 'floor_grating* floor_plate* landing_grating* yaw_hatch*'
HOLES = [
 ('deck_bolt*', 'column_foot* deck_seat* tie_plate* deck_splice* deck_edge_beam* deck_outer_beam* deck_fin_plate* deck_cross_beam* portal_post*', .5, 4), ('portal_foot_bolt*', 'portal_foot', .5, 4), ('portal_bolt*', 'portal_end_plate* portal_seat*', .5, 4), ('portal_bracket_bolt*', 'portal_bracket portal_post*', .5, 4),
 ('crane_hanger_bolt*', 'crane_beam* portal_beam* crane_hanger', .5, 4), ('crane_splice_bolt*', 'crane_beam* crane_splice_flange crane_splice_web*', .5, 4), ('winch_bolt*', 'winch_top portal_beam*', .5, 4), ('winch_arm_bolt', 'winch_arm crane_beam*', .5, 4), ('winch_bearing', 'winch_side*', .2, 2),
 ('beam_clamp grating_clip* plate_screw*', 'deck_cross_beam*', .3, 2), ('grating_clip* plate_screw* toe_screw', 'floor_support* deck_joist*', .1, 2), ('festoon_arm_bolt', 'festoon_arm festoon_track*', .3, 2), ('festoon_bolt', 'festoon_clamp', .2, 2), ('festoon_bolt', 'festoon_saddle', .1, 2), ('shelf_bolt', 'rack_post* rack_shelf*', .4, 3), ('stop_screw*', 'stop_box* portal_post*', .1, 3), ('anchor_plate', 'portal_post* portal_tie* crane_beam*', .2, 3), ('anchor_eye', 'portal_post* portal_tie*', .3, 3), ('chain_eye', 'chain_post rail_post*', .1, 3),
 ('rack_foot_bolt', 'rack_foot '+FLOORS, .5, 3), ('davit_bush', FLOORS, 1, 3), ('floor_drain_pipe', FLOORS, 4, 3), ('davit_bolt', 'davit_mast', 1, 2), ('floor_drain_screw', 'floor_drain '+FLOORS, .1, 3), ('stay_box_bolt*', 'stay_box_foot '+FLOORS, .6, 3), ('rail_anchor', 'stair_foot* rail_post* '+FLOORS, .3, 3), ('toe_screw', 'toe_angle* '+FLOORS, .3, 3), ('plate_screw*', FLOORS, .3, 3), ('drive_hoop_foot bench_foot*', FLOORS, .3, 3), ('guest_*', FLOORS, 1, 6), (f'guest_{len(GUESTS)+1}', 'floor_support*', 1, 6), ('stair_bolt', 'stair_stringer* stair_tread', .3, 3), ('ladder_joint', 'ladder_side', .3, 3), ('reel_bolt', 'reel_flange', .3, 0),
 ('hoist_motor', 'hoist_drum', None, 0), ('travel_motor', 'travel_gearbox', None, 0), ('chain_hoist_motor', 'chain_hoist_body', None, 0), ('chain_trolley_bar', 'chain_trolley_plate', None, 0), ('sheave_pin', 'hoist_sheave_strap', None, 0), ('hook_block_spacer', 'hook_block_cheek hook_block_weight', .15, 2), ('hook_block_nut hook_spacer_nut hook_block_axle', 'hook_block_stripe', None, 0), ('*_axle_pin', 'load_trolley_fork cart_fork rope_roller_arm', .1, 2),
 ('winch_socket winch_hook', 'winch_ball', None, 0), ('winch_ball', 'winch_block_lamp', None, 0), ('winch_hook', 'winch_latch', None, 0), ('crane_hook_', 'hook_latch', None, 0), ('fall_rail', 'fall_runner*', None, 0), ('tie_lead', 'lamp lamp_[2-9]', None, 0), ('brace_gusset', 'portal_brace', None, 0), ('drive_hoop', 'drive_hoop_bar', None, 0),
 ('stair_rail', 'stair_rail_post*', None, 0), ('hatch_leaf_hinge*', 'hatch_hinge_lug*', None, 0), ('hatch_rib', 'hatch_rib_long*', None, 0), ('cage_hoop', 'cage_bar*', None, 0), ('socket_red socket_blue', 'socket_box', None, 0), ('camera_arm', 'camera', None, 0), ('bag_grip', 'evacuation_bag', None, 0),
 ('spare_coil* rail_knee* rail_post*', 'coil_tie*', None, 0), ('eye_wash_bottle', 'eye_wash_box', None, 0), ('hammer_shaft', 'hammer_head*', None, 0), ('pliers', 'pliers_grip', None, 0), ('hacksaw', 'hacksaw_grip', None, 0), ('broom_stick', 'broom_head', None, 0)]
# ---- pieces of one part that are welded, forged or cast together: joined into one solid
FUSE = """gate_leaf gate_hinge gate_latch crane_hook_ hook_latch winch_ball winch_hook rope_roller_arm chain_hook hoist_motor travel_motor winch_motor chain_hoist_motor tensioner_motor hoist_gearbox travel_gearbox winch_gearbox fall_runner festoon_arm hatch_leaf_hinge hatch_bolt_ torque_wrench pliers
 davit_hook load_trolley_fork lashing_ring lashing_ratchet cart_fork descent_device extinguisher_head hard_hat hard_hat_b horn socket_red socket_blue vice_screw crane_hanger tensioner_frame hammer_head portal_foot column_foot hatch_frame""".split()
# ---- share of the drawn volume that is metal or oil: drawn as full blocks, in truth cases, tanks and machines with room inside
FILL = {'sleeping_bag': .12, 'water_can': .95, 'ration_box': .4, 'stay_lamp': .5, 'heat_pack': .8, 'toilet_bag': .3, 'davit_hoist': .6, 'lamp': .1, 'emergency_lamp': .15, 'exit_case': .1, 'winch_control': .15, 'hoist_control': .25, 'festoon_box': .25, 'phone_case': .3, 'first_aid_box': .05, 'camera': .3, 'horn': .4,      # sheet cases with a battery, relays or bandages
 'oil_drum': .13, 'oil_drum_b': .13, 'extinguisher': .2, 'tensioner_tank': .2,                      # steel sheet 1 to 2 mm round oil or powder: 25 kg a drum, 10 kg an extinguisher, 32 kg the tank
 'hoist_motor': .7, 'travel_motor': .7, 'winch_motor': .7, 'chain_hoist_motor': .7, 'tensioner_motor': .7, 'hoist_gearbox': .7, 'travel_gearbox': .7, 'winch_gearbox': .7, 'chain_hoist_body': .5,      # winding, air gap, gears in oil
 'filter_cartridge': .1, 'spare_box': .4, 'eye_wash_box': 1.}                                         # paper and thin tin; boxes half full
SECTIONS = ('portals', 'crane_beam', 'trolley', 'festoon', 'winch', 'pendant', 'chain_hoist', 'hatch', 'stairs', 'lamps', 'bench', 'stores', 'wallkit', 'board_side', 'odds', 'guards', 'shelves', 'air_line', 'cart', 'handling', 'stay_box')
def seats(ps):
    """where the clips and screws of all panels go; kept on the disk while nothing changes"""
    import crew_holes; kf = crew_holes.KEEP/(__name__+'_seats.'+crew_holes.source(sys.modules[__name__])+'.json')
    if kf.exists(): return json.loads(kf.read_text())
    reg, ys, kind, bars = main_plan(); o = hold_down(ps, (FLOOR, list(cells(reg, FX, ys, kind)), [sbox(x-27, a+8, x+27, b-8) for x, a, b in bars]))
    for s in SIDES: out, edge, reg_, ys, kind, bars, Q = upper_plan(s); o += hold_down(ps, (MEZZ, list(cells(reg_, XS, ys, kind)), bars))
    kf.parent.mkdir(parents=True, exist_ok=True); kf.write_text(json.dumps(o)); return o
def parts(P_, N):
    D = {}
    for n, *a in [('main_floor',), ('upper', 1), ('upper', -1), ('ladder', 1), ('ladder', -1)]+[(q,) for q in SECTIONS]:
        try: rows = section(n, *a)
        except Exception as e: import traceback; print('FAILED section', n, a, flush=True); traceback.print_exc(limit=-2); continue
        for nm, mat, what, held, coat, h, at in rows:
            e = D.setdefault(nm, dict(mat=mat, what='', held='', g={})); assert e['mat'] == mat, nm; e['what'] = e['what'] or what; e['held'] = e['held'] or held; e['g'].setdefault(h, []).extend(at)
            if coat: COAT[nm] = tuple(coat)
    out = []
    for n, e in D.items():
        for i, (h, at) in enumerate(sorted(e['g'].items(), key=lambda q: -len(q[1]))):
            nm = n if i == 0 else f'{n}_{i+1}'; f = functools.partial(load, h); out.append(Part(nm, e['mat'], 'nacelle', fused(f) if n in FUSE else f, at=[Location(tuple(q[:3]), tuple(q[3:])) for q in at], group='deck', what=e['what'], held_by=e['held'], located_by='frame', process='assumed', fill=FILL.get(n, 1.)))
            if n in COAT: COAT[nm] = COAT[n]
    me = sys.modules[__name__]; feet = [Part('guest_foot', GALV, 'nacelle', functools.partial(cube, a, b, c, d, z, z+30)) for z, l in FEET.items() for a, b, c, d in l]
    held_ = seats(out+feet)
    for nm, mat, f, k, w, h in (('grating_clip', GALV, clip, 0, 'saddle clip with M8, holds a grating panel down', 'M8 through the flange of the beam'), ('plate_screw', BOLT, screw, 1, 'button head M10 holds the plate down', 'thread in the support bar')):
        old = next((p for p in out if p.name == nm), None); at = [T(x, y, z, 0, 0, 0 if k else 90) for z, *l in held_ for x, y in l[k]]; out.append(Part(nm if old is None and nm != 'plate_screw' else nm+'_deck', mat, 'nacelle', f, at=at, group='deck', what=w, held_by=h, located_by='frame', process='assumed'))
    return [p for p in drilled(out+guests(), HOLES, me) if not p.name.startswith('guest_')]
