"""Transition piece, boat landing, external platform, davit, inside decks with the cable hang-off, pile top, anodes, growth and scour stones.
Frame world: sea level, tower axis, x downwind = side of the boat landing and of the tower door, z up. Angles from +x towards +y.
Main dimensions as in cad/support.py: wall r 5000, flange plane z 5000, tower face z 15000, platform top z 14400 out to r 7600, fender face x 6480.
Everything smaller is our design: assumed. One window (WIN) is cut into the wall for the opened machine; what sat on that piece of wall goes with it."""
from layout import P
import lib
import math, random, functools, os, sys, json, hashlib
import numpy as np
from build123d import *
import kit as K
import fitted
import params
from letters import lettering, NUMBER
from OCP.BRepPrimAPI import BRepPrimAPI_MakeRevol
from OCP.gp import gp_Pnt, gp_Ax1, gp_Dir
REPLACES = ['transition_piece', 'monopile', 'tp_bolt', 'external_platform', 'platform_rail', 'platform_stanchion', 'boat_landing']
OPEN = {}; COAT = {}
R = 5000.; ZF = 5000.; ZT = 15000.; ZP = 14400.; RO = 7600.; HF = 169.2; RI = 4632.8; RB, RBT = params.FLANGES[5][2], params.FLANGES[15][2]      # stud circles set by the strength sums
WIN = (-3100., 3100., 1000., 9000., 1700., 12700.)               # the window of the opened machine
ZD1, ZD2 = 3400., 9300.                                          # tops of the two decks inside
Y = 'steel_yellow'; GA = 'galvanised'; SS = 'stainless'; PR = 'steel_painted'
# ---------------------------------------------------------------- places and shapes
def L(x=0, y=0, z=0, rx=0, ry=0, rz=0): return Location((x, y, z), (rx, ry, rz))
def A(a, r=0, z=0): return Location((0, 0, z), (0, 0, a))*Location((r, 0, 0))
WALL = Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)).location    # a plate drawn in xy, looking up z: stands upright and looks along +x
def W(a, r, z): return A(a, r, z)*WALL                            # ... on the wall at angle a
FACE_Y = Plane(origin=(0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)).location # upright, looking along -y
def arc(rz, a0, a1):
    f = K._face(K._poly([(r, 0, z) for r, z in rz])); s = Solid(K._so(BRepPrimAPI_MakeRevol(f, gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), math.radians(a1-a0)).Shape()))
    return s.moved(A(a0))
def arcbox(r0, r1, z0, z1, a0, a1): return arc([(r0, z0), (r1, z0), (r1, z1), (r0, z1)], a0, a1)
def arcrod(r, z, d, a0, a1, n=12): return arc([(r+d/2*math.cos(2*math.pi*i/n), z+d/2*math.sin(2*math.pi*i/n)) for i in range(n)], a0, a1)
def seg(p, q): p, q = Vector(*p), Vector(*q); return Plane(origin=p, z_dir=q-p).location, (q-p).length
def htube(p, q, d, w): l, n = seg(p, q); return K.tube(d/2, d/2-w, n).moved(l)
def one(s): return K._one(s)
def many(*s): return K._all(*s)
def turned(pts, h, z=0): return K.prism(pts, h, z)
def ringplate(ro, ri, t, z, n, rb, d):
    """flat ring with a bolt circle of drilled holes, pushed up"""
    f = K._face(K._circ(ro, z), K._circ(ri, z), *[K._poly([(l.position.X+d/2*math.cos(q), l.position.Y+d/2*math.sin(q), z) for q in np.linspace(0, 2*math.pi, 13)[:-1]]) for l in K.bolt_circle(rb, n)]); return K._ext(f, (0, 0, t))
def holed(outer, holes, t):
    """plate in xy with outlines cut out; holes are point lists or (x, y, d)"""
    return K._ext(K._face(K._poly([(*p, 0) for p in outer]), *[K._circ(h[2]/2, 0, h[0], h[1]) if len(h) == 3 and not isinstance(h[0], (tuple, list)) else K._poly([(*p, 0) for p in h]) for h in holes]), (0, 0, t))
def rect(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def fused(s):
    """pieces that touch or cross made one body"""
    q = list(s.solids()); r = q[0].fuse(*q[1:]) if len(q) > 1 else q[0]; return one(r) if hasattr(r, 'solids') else many(*r)
# ---- letters
_s5 = [(0, 0), (.52, 0), (.6, .08), (.6, .5), (.52, .58), (.16, .58), (.16, .84), (.56, .84), (.56, 1), (0, 1), (0, .42), (.44, .42), (.44, .16), (0, .16)]
_o = [(.08, 0), (.52, 0), (.6, .08), (.6, .92), (.52, 1), (.08, 1), (0, .92), (0, .08)]
_6 = [(.08, 0), (.52, 0), (.6, .08), (.6, .5), (.52, .58), (.16, .58), (.16, .84), (.56, .84), (.56, 1), (.08, 1), (0, .92), (0, .08)]
GLY = {'I': ([(.2, 0), (.38, 0), (.38, 1), (.2, 1)],), 'E': ([(0, 0), (.58, 0), (.58, .16), (.17, .16), (.17, .42), (.5, .42), (.5, .58), (.17, .58), (.17, .84), (.58, .84), (.58, 1), (0, 1)],),
 'A': ([(0, 0), (.17, 0), (.225, .22), (.415, .22), (.47, 0), (.64, 0), (.42, 1), (.22, 1)], [(.26, .36), (.38, .36), (.32, .64)]), '.': ([(.1, 0), (.3, 0), (.3, .18), (.1, .18)],), '1': ([(.25, 0), (.42, 0), (.42, 1), (.28, 1), (.08, .84), (.08, .66), (.25, .78)],), '5': (_s5,),
 '0': (_o, [(.17, .16), (.43, .16), (.43, .84), (.17, .84)]), '2': ([(0, 0), (.6, 0), (.6, .16), (.17, .16), (.17, .42), (.52, .42), (.6, .5), (.6, .92), (.52, 1), (.04, 1), (.04, .84), (.43, .84), (.43, .58), (.08, .58), (0, .5)],),
 '3': ([(0, 0), (.52, 0), (.6, .08), (.6, .92), (.52, 1), (0, 1), (0, .84), (.43, .84), (.43, .58), (.12, .58), (.12, .42), (.43, .42), (.43, .16), (0, .16)],), '4': ([(0, 1), (.17, 1), (.17, .5), (.43, .5), (.43, 1), (.6, 1), (.6, 0), (.43, 0), (.43, .34), (0, .34)],),
 '6': (_6, [(.17, .16), (.43, .16), (.43, .42), (.17, .42)]), '7': ([(0, 1), (.6, 1), (.6, .84), (.32, 0), (.14, 0), (.42, .84), (0, .84)],), '8': (_o, [(.17, .16), (.43, .16), (.43, .42), (.17, .42)], [(.17, .58), (.43, .58), (.43, .84), (.17, .84)]),
 '9': ([(.6-x, 1-y) for x, y in _6], [(.17, .58), (.43, .58), (.43, .84), (.17, .84)]), 't': ([(.2, 0), (.5, 0), (.5, .13), (.34, .13), (.34, .5), (.5, .5), (.5, .62), (.34, .62), (.34, .82), (.2, .82), (.2, .62), (.08, .62), (.08, .5), (.2, .5)],),
 'M': ([(0, 0), (.15, 0), (.15, .66), (.32, .3), (.49, .66), (.49, 0), (.64, 0), (.64, 1), (.49, 1), (.32, .62), (.15, 1), (0, 1)],), 'X': ([(0, 0), (.18, 0), (.32, .34), (.46, 0), (.64, 0), (.41, .5), (.64, 1), (.46, 1), (.32, .66), (.18, 1), (0, 1), (.23, .5)],)}
@functools.lru_cache(None)
def glyph(c, h, t=2.):
    o, *i = GLY[c]; k = lambda q: [((x-.3)*h, (y-.5)*h) for x, y in q]; return holed(k(o), [k(q) for q in i], t)
def word(s, h, t=2.):
    o = []; w = .78*h; x0 = -(len(s)-1)*w/2
    for i, c in enumerate(s):
        if c != ' ': o.append(glyph(c, h, t).moved(L(x0+i*w)))
    return many(*o)
# ---- grating with real bars, any convex outline
def clip(poly, box_):
    x0, x1, y0, y1 = box_; q = list(poly)
    for ax, v, s in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        o = []
        for i in range(len(q)):
            a, b = q[i-1], q[i]; da, db = s*(a[ax]-v), s*(b[ax]-v)
            if (da >= 0) != (db >= 0): t = da/(da-db); o.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])))
            if db >= 0: o.append(b)
        q = o
        if len(q) < 3: return []
    r = []
    for p in q:
        if not r or math.dist(p, r[-1]) > .5: r.append(p)
    if len(r) > 1 and math.dist(r[0], r[-1]) <= .5: r.pop()
    return r if len(r) > 2 else []
def area(q): return .5*sum(q[i-1][0]*q[i][1]-q[i][0]*q[i-1][1] for i in range(len(q)))
def inset(q, d):
    n = len(q); o = []
    for i in range(n):
        a, b, c = Vector(*q[i-1], 0), Vector(*q[i], 0), Vector(*q[(i+1) % n], 0); u, v = (b-a).normalized(), (c-b).normalized(); m = Vector(-u.Y, u.X, 0); k = Vector(-v.Y, v.X, 0); w = m+k; w = w*(d/(1+m.dot(k))); o.append((b.X+w.X, b.Y+w.Y))
    return o
def grate(outline, pitch=41., cross=101., t=5., hole=None, h=30.):
    """bearing bars along y every pitch, twisted bars along x every cross, banded edge; hole = polygon with its own frame. One solid."""
    if area(outline) < 0: outline = outline[::-1]
    q = inset(outline, t); xs = [p[0] for p in q]; ys = [p[1] for p in q]; cells = []; nx = math.ceil((max(xs)-min(xs))/pitch); ny = math.ceil((max(ys)-min(ys))/cross); y0 = -ny*cross/2
    hb = (min(p[0] for p in hole)-t, max(p[0] for p in hole)+t, min(p[1] for p in hole)-t, max(p[1] for p in hole)+t) if hole else None
    for i in range(nx):
        for j in range(ny):
            b = [min(xs)+i*pitch, min(xs)+(i+1)*pitch-t, y0+j*cross, y0+(j+1)*cross-t]
            if hb and b[0] < hb[1] and b[1] > hb[0] and b[2] < hb[3] and b[3] > hb[2]:
                if b[2] < hb[2] < b[3]: b[3] = hb[2]-t
                elif b[2] < hb[3] < b[3]: b[2] = hb[3]+t
                else: continue
            c = clip(q, b)
            if c and abs(area(c)) > 250: cells.append(c)
    return holed(outline, cells+([hole] if hole else []), h)
def cell(o, x, y=None):
    """middle of the opening of a grating next to a place, so that a bolt goes between the bars"""
    q = inset(o if area(o) > 0 else o[::-1], 5.); m = min(p[0] for p in q); ys = [p[1] for p in q]; y0 = -math.ceil((max(ys)-min(ys))/101.)*50.5; u = m+18+41*round((x-m-18)/41); return u if y is None else (u, y0+48+101*round((y-y0-48)/101))
def chain(pts, h=22., w=7., bend=60.):
    """places of the links along a line, each hooked into the next: link 2h+w long outside, drawn along x"""
    l = K._path(pts, bend); L_ = l.length; p = 2*h-w; n = int((L_-2*h-w)/p+.5)+1; f = (L_-2*h-w)/((n-1)*p); o = []
    for i in range(n): a, b = (l.position_at(max(0., min(1., (h+w/2+i*p*f+e)/L_))) for e in (-h, h)); d = (b-a).normalized(); u = Vector(0, 0, 1).cross(d); o.append(Plane(origin=(a+b)/2, x_dir=d, z_dir=d.cross(u.normalized())).location*L(rx=90*(i % 2)))
    return o
# ---- stones and lumps: polyhedra
@functools.lru_cache(None)
def ico(n):
    g = (1+5**.5)/2; V = [(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)]; V = [np.array(v)/np.linalg.norm(v) for v in V]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(n):
        m = {}; G = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in m: v = V[a]+V[b]; V.append(v/np.linalg.norm(v)); m[k] = len(V)-1
            return m[k]
        for a, b, c in F: x, y, z = mid(a, b), mid(b, c), mid(c, a); G += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        F = G
    return np.array(V), F
def poly(V, F):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid; from OCP.TopoDS import TopoDS
    s = BRepBuilderAPI_Sewing(1e-3)
    for f in F: s.Add(K._face(K._poly([V[i] for i in f])))
    s.Perform(); from OCP.TopExp import TopExp_Explorer; from OCP.TopAbs import TopAbs_SHELL; sh = TopExp_Explorer(s.SewedShape(), TopAbs_SHELL).Current(); c = getattr(TopoDS, 'Shell_s', getattr(TopoDS, 'Shell', None))(sh)
    o = Solid(BRepBuilderAPI_MakeSolid(c).Solid()); return o if o.volume > 0 else Solid(K._so(o.wrapped.Reversed()))
def stone(seed, a, b, c, rough=.16, n=1):
    r = random.Random(seed); V, F = ico(n); pl = [np.array([r.gauss(0, 1) for _ in range(3)]) for _ in range(9)]; pl = [p/np.linalg.norm(p) for p in pl]; d = [r.uniform(.62, .95) for _ in pl]
    o = []
    for v in V:                                                   # a ball cut by nine planes: broken rock
        k = min([1.]+[q/max(1e-6, v@p) for p, q in zip(pl, d) if v@p > 0]); o.append(v*k*(1+r.uniform(-rough, rough)*.35)*np.array([a, b, c]))
    return poly(o, F)
def _tri(s):
    """corners and faces of a stone, as the mesh has them"""
    v, f = s.tessellate(.1, 1.); return np.array([tuple(p) for p in v]), np.array(f)
def travel(P, F, Q, G, d):
    """how far P may go along d until it meets Q: corners on faces, both ways, and edges on edges"""
    def ray(o, T, d):
        a, b, c = T[:, 0], T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]; h = np.cross(d, c); D = (b*h).sum(1); k = np.abs(D) > 1e-9; a, b, c, h, D = a[k], b[k], c[k], h[k], D[k]
        s = o[:, None]-a[None]; u = (s*h[None]).sum(2)/D; q = np.cross(s, b[None]); v = (q@d)/D; t = (q*c[None]).sum(2)/D; t = t[(u >= -1e-6) & (v >= -1e-6) & (u+v <= 1+1e-6)]; t = t[t > -1e3]; return t.min() if len(t) else 1e9
    E = lambda F: np.array(sorted({tuple(sorted((f[i], f[(i+1) % 3]))) for f in F.tolist() for i in range(3)})); e, g = E(F), E(G); a, u = P[e[:, 0]], P[e[:, 1]]-P[e[:, 0]]; b, v = Q[g[:, 0]], Q[g[:, 1]]-Q[g[:, 0]]
    n = np.cross(u[:, None], v[None]); D = n@d; w = b[None]-a[:, None]; D = np.where(np.abs(D) < 1e-9, np.nan, D); t = (w*n).sum(2)/D; m = w-t[:, :, None]*d; x = np.cross(m, v[None]); nn = (n*n).sum(2); s1 = (x*n).sum(2)/nn; s2 = (np.cross(m, u[:, None])*n).sum(2)/nn
    with np.errstate(invalid='ignore'): t = t[(s1 >= 0) & (s1 <= 1) & (s2 >= 0) & (s2 <= 1) & (t > -1e3)]
    return min(ray(P, Q[G], d), ray(Q, P[F], -d), t.min() if len(t) else 1e9)
BED = -30000.; FT = BED+500.; RS_ = 20000.      # sea bed, top of the filter layer, radius of the scour bed: 4 pile diameters across
def settle(shapes, n=900, n2=3000):
    """two layers of rock on the filter: every stone of the first is rolled inwards until it leans on the pile or on another, those of the second are dropped on top. None goes through another; a lane over each sea cable stays free"""
    q = random.Random(8); M = [_tri(s) for s in shapes]; pl = {}; C = np.zeros((0, 2)); Rr = np.zeros(0); D_ = []
    lane = lambda p, rr: p[1] < 0 and abs(abs(p[0])-1300) < rr+(420 if math.hypot(p[0], p[1]) < 8200 else 100)
    def turned(k, t): l = L(rx=q.uniform(-t, t), ry=q.uniform(-t, t), rz=q.uniform(0, 360)); return l, M[k][0]@np.array(_mat(l))[:, :3].T
    def near(p, rr): return np.nonzero(np.hypot(*(C-p[:2]).T) < Rr+rr)[0]
    for i in range(n+n2):
        k = q.randrange(6); a = i*2.39996+q.uniform(-.1, .1); l, V = turned(k, 25 if i < n else 18); F = M[k][1]; e = np.array([math.cos(a), math.sin(a), 0.]); rr = np.hypot(*(V[:, :2]).T).max()
        if i < n:
            p = 26000*e+np.array([0, 0, FT-V[:, 2].min()+.4]); d = -e; W_ = V@d; side = np.array([-e[1], e[0], 0.]); c = V+p; b = c@d; s_ = c@side; k_ = np.abs(s_) < 5003; t = (-np.sqrt(5003.**2-s_[k_]**2)-b[k_]).min()
            along = (C-p[:2])@d[:2]; off = np.abs((C-p[:2])@side[:2]); idx = np.nonzero((off < Rr+rr) & (along > 0))[0]
            for m in idx[np.argsort(along[idx]-Rr[idx])]:
                if along[m]-Rr[m]-rr > t: break
                t = min(t, travel(c, F, *D_[m], d))
            p = p+d*(t-.8)
        else:
            best = None
            for _ in range(3):
                r_ = math.sqrt(q.uniform((5000+1.3*rr)**2, (RS_-700)**2)); b_ = a+q.uniform(-.5, .5); p = np.array([r_*math.cos(b_), r_*math.sin(b_), FT+4000.]); c = V+p; t = c[:, 2].min()-FT-.4
                if lane(p, rr): continue
                for m in near(p, rr): t = min(t, travel(c, F, *D_[m], np.array([0, 0, -1.])))
                if t < 1e8 and (best is None or p[2]-t < best[2]): best = p-np.array([0, 0, t-.8])
            if best is None: continue
            p = best
        c = V+p
        if lane(p, rr) or math.hypot(p[0], p[1])+.6*rr > RS_ or c[:, 2].max() > FT+1500: continue
        D_.append((c, F)); C = np.vstack([C, p[:2]]); Rr = np.append(Rr, rr); pl.setdefault(k, []).append(L(*map(float, p))*l)
    return pl
def bed(shapes):
    """settle() takes minutes: its places are kept as long as it, the stones and their numbers stay the same"""
    import inspect; k = hashlib.sha1((''.join(map(inspect.getsource, (settle, travel, stone, _tri)))+repr((BED, FT, RS_, [round(s.volume) for s in shapes]))).encode()).hexdigest(); j = f'{STORE}bed.{k}.json'
    if not os.path.exists(j): os.makedirs(STORE, exist_ok=True); d = {k_: [_mat(l) for l in v] for k_, v in settle(shapes).items()}; json.dump(d, open(j+'.tmp', 'w')); os.replace(j+'.tmp', j)
    return {int(k_): [_loc(m) for m in v] for k_, v in json.load(open(j)).items()}
def onto(v, rc): return np.array((v[0], v[1], v[2]+math.sqrt(max(0., rc*rc-v[0]**2))-rc))
def lump(seed, a, h, n=2, rc=R):
    """growth: a knobbly cake on a drum of radius rc round the y axis, radius about a; flat below, so that it sits on its base"""
    r = random.Random(seed); V, F = ico(n); o = []; ph = [r.uniform(0, 6.3) for _ in range(4)]
    for x, y, z in V: t = math.atan2(y, x); k = a*(1+.18*math.sin(2*t+ph[0])+.12*math.sin(3*t+ph[1])+.08*math.sin(5*t+ph[2])); o.append(onto((x*k, y*k, (max(.02*h, h*z*(.75+r.uniform(-.35, .45))) if z > -.05 else -1.5)), rc))
    return poly(o, F)
# ---------------------------------------------------------------- the list
STORE = os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))+'/cache/transition_steps/'
def _read(h):
    """a solid from the store, named after its content"""
    from OCP.BinTools import BinTools; from OCP.TopoDS import TopoDS_Shape
    q = TopoDS_Shape(); BinTools.Read_s(q, os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))+'/cache/transition_steps/'+h+'.bin'); return Compound(q) if q.ShapeType().value == 0 else Solid(q)
def _write(sh):
    from OCP.BinTools import BinTools; t = f'{STORE}{os.getpid()}.tmp'; BinTools.Write_s(sh.wrapped, t); h = hashlib.sha1(open(t, 'rb').read()).hexdigest(); os.replace(t, f'{STORE}{h}.bin'); return h
def _mat(l): t = l.wrapped.Transformation(); return [[t.Value(r, c) for c in range(1, 5)] for r in range(1, 4)]
def _loc(m):
    from OCP.gp import gp_Trsf; from OCP.TopLoc import TopLoc_Location
    t = gp_Trsf(); t.SetValues(*[x for r in m for x in r]); return Location(TopLoc_Location(t))
class Book:
    def __init__(s): s.out = []; s.rec = []
    def __call__(s, name, mat, shape, at=None, what='', held='', cut=None, by='', how='', kind='assumed', fill=1.):
        """cut: None = copies on the window go with the wall; 'box' = sawn along the window; 'stay' = always whole"""
        sh = shape() if callable(shape) and not isinstance(shape, Shape) else shape
        if isinstance(sh, (list, tuple)): sh = many(*sh)
        at = list(at) if at else [Location()]; h = _write(sh); mk = lambda n, l, o=None: s.rec.append(dict(n=n, mat=mat, h=h, fill=fill, at=[_mat(x) for x in l], what=what, held=held, by=by, how=how, kind=kind, open=o))
        if cut == 'box': mk(name, at, ['box', *WIN]); return
        if cut == 'stay': mk(name, at); return
        b = sh.bounding_box(); c = Location(((b.min.X+b.max.X)/2, (b.min.Y+b.max.Y)/2, (b.min.Z+b.max.Z)/2)); i, o = [], []
        for l in at: p = (l*c).position; (i if WIN[0]-30 < p.X < WIN[1]+30 and p.Y > 0 and math.hypot(p.X, p.Y) > 4540 and WIN[4] < p.Z < WIN[5] else o).append(l)
        if o: mk(name, o)
        if i: mk(name+'_window' if o else name, i, 'drop')
    def where(s, n): return [_loc(m) for q in s.rec if q['n'] == n for m in q['at']]
    def run(s, f):
        """statement by statement, so that one bad shape costs one part and not the chapter"""
        import ast, inspect, textwrap
        lines, n0 = inspect.getsourcelines(f); t = ast.parse(textwrap.dedent(''.join(lines))).body[0]; ns = dict(globals()); ns[t.args.args[0].arg] = s; bad = []
        for st in t.body:
            ast.increment_lineno(st, n0-1)
            try: exec(compile(ast.Module([st], []), __file__, 'exec'), ns)
            except Exception as e: bad.append(f'{f.__name__} line {st.lineno}: {ast.unparse(st)[:70]} ... {e!r}'[:260])
        return bad
    def step(s, f):
        """runs one chapter, or takes it from the store while neither it nor the helpers have changed"""
        import inspect
        os.makedirs(STORE, exist_ok=True); src = open(__file__).read(); base = src[:src.rindex('def parts(')]
        for g in STEPS: base = base.replace(inspect.getsource(g), '')
        k = hashlib.sha1((base+inspect.getsource(f)+open(K.__file__).read()+repr(sorted(P.overrides.items()))+open(sys.modules['params'].__file__).read()).encode()).hexdigest(); j = f'{STORE}{f.__name__}.{k}.json'
        if os.path.exists(j): d = json.load(open(j))
        else:
            COAT.clear(); s.rec = []; bad = s.run(f); d = dict(rec=s.rec, coat=dict(COAT), bad=bad); json.dump(d, open(j+'.tmp', 'w')); os.replace(j+'.tmp', j)
        [print('BAD', q, flush=True) for q in d['bad']]
        s.coat.update({k_: tuple(v) for k_, v in d['coat'].items()})
        for r in d['rec']:
            if r['open']: OPEN[r['n']] = r['open'] if isinstance(r['open'], str) else tuple(r['open'])
            if r['n'].endswith('_window') and r['n'][:-7] in s.coat: s.coat[r['n']] = s.coat[r['n'][:-7]]
            s.out.append(lib.Part(r['n'], r['mat'], 'world', functools.partial(_read, r['h']), at=[_loc(m) for m in r['at']], group='transition', what=r['what'], held_by=r['held'], located_by=r['by'], process=r['how'], kind=r['kind'], fill=r['fill']))
# ================================================================ wall: cans, flanges, seams
CANS_T = [5000+HF, 7500, 10000, 12500, 15000-HF]; CANS_P = [5000-HF, 2500, 0, -3000, -5000, -7500, -10000, -12500, -15000, -17500, -20000, -23500, -26500, -30000]+[-30000-3000*i for i in range(1, 16)]
def wt(z): return next(t for a, b, t in P.pile_t if a <= z <= b)
# ---- the way of the sea cable, in the plane x = +-XT: down the tube, round by 45 degrees with a radius of 4 m, through the middle of the oval hole and on at 45 degrees to the bed
XT, YT = 1300., -900.; HW, HH, HZ = 416., 1400., -25000.; RC = 4000.; HR = R-75.; HY = -math.sqrt(HR*HR-XT*XT)      # hole: wide, high, middle; HY: where the axis of the cable meets the middle of the wall
ZK = HZ+(YT-RC*(1-.5**.5)-HY)+RC*.5**.5; ZBELL = ZK                       # height where the bend begins: the tube ends there, about -19.5 m
def hole_at(s): return A(math.degrees(math.atan2(HY, s*XT)), HR, HZ)      # x outwards through the wall, y along it, z up
def hole_cut(d, t):
    """true ellipse through a wall of t mm whose middle lies on x = 0, edges rounded by 12 mm"""
    e = lambda x, g: K._poly([(x, (HW/2+g)*math.cos(2*math.pi*k/72), (HH/2+g)*math.sin(2*math.pi*k/72)) for k in range(72)]); c = 12.; q = K._ext(K._face(e(-t/2-70, 0)), (t+140, 0, 0)); face = lambda y, s_: s_*(math.sqrt(max(0, (R if s_ > 0 else R-t)**2-y*y))-HR)
    for s_ in (1, -1):
        x = [(t/2+(-c if k == 0 else 45) if s_ > 0 else -t/2+(c+5 if k == 0 else -45)) for k in (0, 1)]; w = [Wire(e(x[0], 0)), Wire(e(x[1], c*(1+45/c)*.9))]; q = q.fuse(Solid.make_loft(w, True)); q = one(q)
    return q
def slope(s, d=0.):
    """frame on the axis of the cable d mm outside the middle of the wall: z along the cable, outwards and down; x across it"""
    h = .5**.5; return Plane(origin=(s*XT, HY-d*h, HZ-d*h), x_dir=(1, 0, 0), z_dir=(0, -h, -h)).location
ZB = (-2550, -450, 1650, 3750, 5850, 7350)      # brackets of the landing ladder
def onwall():
    """what is fixed to the wall outside: (angle, half its width in degrees, from z, to z). Seams are laid between, beads are ground flush there, growth keeps clear"""
    B = [15*k for k in range(24)]; o = [(s*11.54, 3.5, z-340, z+340) for s in (1, -1) for z in (-3000, 1500, 6000, 10175)]+[(s*2.95, 1.3, z-92, z+92) for s in (1, -1) for z in ZB]
    o += [(a, 1.7, 12355, 12905) for a in B]+[(a, 1.6, ZP-335, ZP-20) for a in B]+[(22.5, 4.1, z-82, z+82) for z in (8700, 10500, 12300, 13950)]+[(0, 1.5, 10375, 11025), (307.5, 2.8, 12295, 14185), (352.5, 2.3, 8255, 8645)]+[(a, 3.9, 13015, 13685) for a in (37.5, 157.5, 203.5, 336.5)]
    o += [(a, 1.2, z-95, z+95) for a in (20, 50, 130, 160, 200, 250, 280, 310, 340) for z in (3900, 6400)]+[(a, 1.9, 13635, 13965) for a in (75, 165, 255, 345)]+[(a, 28, 10560, 11740) for a in (207, 318, 87)]+[(a+5, 5.3, -1100, 14300) for a in (41, 262)]+[(a, .5, 14570, 14670) for a in (24, 140, 200, 326)]
    return o+[(7.5+15*k, 1.7, z-132, z+132) for k in range(24) for z in (-5500, -7700)]+[(a, 1.8, ZR-1425, ZR-1075) for a in (4.82, 16.7, 34.9)]+[(a, 1.8, ZR-165, ZR-15) for a in (4.82, 16.7, 34.3)]
def free(a, z0, z1):
    """degrees between a line at angle a and the nearest fitting at that height"""
    return min([90.]+[abs((a-b+180) % 360-180)-h for b, h, c, d in onwall() if c < z1 and d > z0])
def shellwork(add):
    f = 26.; BLK = (.035, .036, .038)      # dark epoxy under water, yellow above
    for i, (a, b) in enumerate(zip(CANS_T, CANS_T[1:])):
        t = wt((a+b)/2); q = [(R, a), (R, b)]+([(R-t-f, b), (R-t, b-f)] if i == 3 else [(R-t, b)])+([(R-t, a+f), (R-t-f, a)] if i == 0 else [(R-t, a)])
        add(f'transition_piece_can_{i+1}', Y, K.rev(q), what=f'can {i+1} of the transition piece, plate {t:.1f} mm', held='submerged-arc weld all round', cut='box', kind='computed', how='S355 plate, rolled')
    for i, (a, b) in enumerate(zip(CANS_P[1:], CANS_P)):
        t = wt((a+b)/2); q = [(R, a), (R, b)]+([(R-t-f, b), (R-t, b-f)] if i == 0 else [(R-t, b)])+[(R-t, a)]
        if (a, b) == (-26500, -23500):      # the thick can of the two cable holes: thicker inwards, its edges run out 1 to 4
            u, v = wt(b+10), wt(a-10); g = K.rev([(R, a), (R, b), (R-u, b), (R-t, b-4*(t-u)), (R-t, a+4*(t-v)), (R-v, a)])
            for s in (1, -1): g = one(g-hole_cut(0, t).moved(hole_at(s)))
            add(f'pile_can_{i+1:02d}', 'steel_painted', g, what=f'pile can z {a/1000:.1f} to {b/1000:.1f} m, plate {t:.0f} mm, with the two oval holes for the sea cables, {HW:.0f} x {HH:.0f} mm, edges rounded', held='submerged-arc weld', cut='stay', kind='computed'); COAT[f'pile_can_{i+1:02d}'] = BLK; continue
        add(f'pile_can_{i+1:02d}', Y if a >= -3000 else 'steel_painted' if a > -33500 else 'steel_bare', K.rev(q), what=f'pile can z {a/1000:.1f} to {b/1000:.1f} m, plate {t:.1f} mm'+(', painted down to 3 m below the sea bed' if -33500 < a < -29000 else ''), held='submerged-arc weld', cut='box' if b > WIN[4] else 'stay', kind='computed' if -45100 < a < -100 else 'published')
        if -33500 < a < -3000: COAT[f'pile_can_{i+1:02d}'] = BLK
    fl = lambda z, n, rb: ringplate(R, RI, HF, z, n, rb, 78)
    add('tp_flange_foot', Y, fl(ZF, 208, RB), what='forged ring flange of the transition piece, holes 78 for M72', held='welded to can 1', cut='box'); add('pile_flange', Y, fl(ZF-HF-0., 208, RB), what='forged ring flange of the pile', held='welded to the pile', cut='box')
    add('tp_flange_head', Y, fl(ZT-HF, 200, RBT), what='flange the tower stands on, holes 78 for the tower\'s M72', held='welded to can 4', cut='box')
    bead = lambda r, s: K.rev([(r-s*3, -20), (r, -19), (r+s*3, -11), (r+s*4.5, 0), (r+s*3, 11), (r, 19), (r-s*3, 20)])
    ring = lambda z: K.rev([(R-1, z-14), (R, z-14), (R+.4, z-10), (R+.4, z+10), (R, z+14), (R-1, z+14)]); inner = lambda z, r: K.rev([(r+1, z-14), (r, z-14), (r-.4, z-10), (r-.4, z+10), (r, z+14), (r+1, z+14)])      # every ring weld from 45 m down to the top is ground flush inside and outside
    zs = CANS_T+CANS_P[:13]; add('girth_weld_outside', Y, many(*[ring(z) for z in zs if z > 100 and not WIN[4] < z < WIN[5]]), None, 'ring weld of a can joint, ground flush with the plate, painted over', cut='stay')
    for i, z in enumerate([z for z in zs if max(WIN[4], 100) < z < WIN[5]]): add(f'girth_weld_window_{i+1}', Y, ring(z), what='ring weld of a can joint, ground flush with the plate, painted over', cut='box'); abs(z-ZF) > 200 and add(f'girth_weld_inner_{i+1}', Y, inner(z, R-max(wt(z-1), wt(z+1))), what='ring weld on the inner side, ground flush, painted over', cut='box')      # those under water lie under paint and growth and are not drawn
    sb = lambda n: K.cube(R-1, R+4, -15, 15, 0, n); pr = [(a, b if b < 14000 else ZP-340) for q in (CANS_T, CANS_P[:13]) for a, b in zip(q, q[1:])]; best = lambda a, b: max(np.arange(0, 120, .5), key=lambda x: (min(1.5, *[free(x+120*k, a, b) for k in range(3)]), -abs(x-(23+41*round(a/2500)) % 120))); sa = [float(best(min(q), max(q))) for q in pr]
    for nm, m, u in (('seam_weld_painted', Y, 1), ('seam_weld_coated', 'steel_painted', 0)):
        for ln in sorted({round(abs(b-a)-44) for a, b in pr if (min(a, b) >= -3000) == bool(u)}): u or COAT.update({f'{nm}_{ln}': BLK}); add(f'{nm}_{ln}', m, sb(ln), [A(sa[i]+120*k, 0, min(a, b)+22) for i, (a, b) in enumerate(pr) for k in range(3) if (min(a, b) >= -3000) == bool(u) and round(abs(b-a)-44) == ln], 'long seam of a rolled plate, three to a can, never in line with the next', 'submerged-arc weld')
# ================================================================ flange joint z 5000
def joint(add):
    rnd = random.Random(4); C = K.bolt_circle(RB, 208); hp = HF; tw = 14.
    add('tp_stud', 'zinc_flake', K.stud(72, 2*hp+2*tw+2*57.6+52), [l*L(0, 0, ZF-hp-tw-57.6-26) for l in C], 'M72 stud, 208 round the joint', 'tensioned from above, 10.9', kind='published' if False else 'assumed')
    ws = K.tube(68, 37.5, tw); add('tp_washer', 'zinc_flake', ws, [l*L(0, 0, z) for l in C for z in (ZF+hp, ZF-hp-tw)], 'thick washer under each nut, spreads the load on the flange')
    nt = K.nut(72); nz = lambda z: [l*L(0, 0, z, rz=rnd.uniform(0, 60)) for l in C]
    add('tp_nut_top', 'zinc_flake', nt, nz(ZF+hp+tw), 'nut the tensioner turns down'); add('tp_nut_foot', 'zinc_flake', nt, nz(ZF-hp-tw-57.6), 'lower nut')
    cap = one(K.rev([(69, 0), (72.3, 0), (72.3, 8), (68.5, 13), (66, 100), (56, 112), (0, 116), (0, 110), (54, 106), (62.6, 98), (64.5, 16), (69, 11)]))
    add('nut_cap', 'plastic_grey', cap, [l*L(0, 0, ZF+hp) for i, l in enumerate(C) if i not in (150, 152, 153, 155, 156)], 'grease-filled cap over nut and thread; five are off for the check of the pretension', 'pressed on the washer')
    add('nut_mark', 'paint_red', K.cube(30, 66, -2.5, 2.5, 0, 1.2), [l*L(0, 0, ZF-hp-tw-57.6-1.2, rz=rnd.uniform(-20, 20)) for l in C], 'paint line over the lower nut: shows if it has turned')
    add('flange_seal_outer', 'rubber', K.rev([(R+1, -26), (R+16, -26), (R+22, -8), (R+22, 8), (R+16, 26), (R+1, 26)]).moved(L(0, 0, ZF)), what='rubber band over the joint outside, keeps the spray out', held='two steel bands', cut='box')
    add('seal_band', SS, K.rev([(R+22, -7), (R+24, -7), (R+24, 7), (R+22, 7)]).moved(L(0, 0, ZF)), what='tightening band of the seal', cut='box')
    add('seal_buckle', SS, many(K.cube(R+24, R+36, -40, 40, -10, 10), K.cube(R+36, R+44, -30, 30, -4, 4), K.bolt(8, 60).moved(L(R+34, 45, 0, 90))), [A(15+30*i, 0, ZF) for i in range(12)], 'buckle that pulls the seal band tight')
    strap = K.prism([(0, -170), (6, -150), (26, -70), (30, 0), (26, 70), (6, 150), (0, 170), (-3, 170), (-3, 148), (18, 68), (22, 0), (18, -68), (-3, -148), (-3, -170)], 40).moved(L(0, 20, 0, 90)); lug = K.cyl(9, 6)
    add('bonding_strap', 'copper', strap, [A(15+30*i, RI-4, ZF)*L(rz=180) for i in range(12)], 'woven copper strap across the joint: lightning current goes round the bolts, not through them', 'M12 at both ends')
    add('bonding_bolt', SS, K.bolt(12, 30), [A(15+30*i, RI-4, ZF+z)*L(ry=-90) for i in range(12) for z in (-158, 158)], 'screw of the bonding strap')
    add('guide_pin', 'steel_machined', K.rev([(0, -150), (36, -150), (36, 60), (12, 150), (0, 150)]), [A(360*(i+.5)/208, RB-120, ZF+10) for i in (20, 85, 170)], 'tapered pin that led the transition piece onto the pile')
# ================================================================ external platform
def outline(x0, x1, a=7.5, g=4., arc_out=0):
    t = math.tan(math.radians(a)); w = lambda x: x*t-g/math.cos(math.radians(a)); q = [(x0, -w(x0)), (x1, -w(x1))]
    if arc_out: q = [(x0, -w(x0))]+[(arc_out*math.cos(math.radians(b)), arc_out*math.sin(math.radians(b))) for b in np.linspace(-a+g/arc_out*57.3, a-g/arc_out*57.3, 6)]+[(x0, w(x0))]; return q
    return q+[(x1, w(x1)), (x0, w(x0))]
SEC = [7.5+15*k for k in range(24)]; HATCH = 1; DAV = 20; XM = 6246.
DAV_R = 6850.; DAV_A = SEC[DAV]
OUT = outline(XM+4, 0, arc_out=7517)                              # the outer gratings end inside the flange of the rim channel
def platform(add):
    B = [15*k for k in range(24)]; zb = ZP-140
    add('platform_beam', Y, K.ibeam(2470, 220, 140, 8, 13).moved(L(5045, 0, zb)), [A(a) for a in B], 'radial beam under the working platform', 'end plate with four bolts')
    add('beam_end_plate', Y, K.cube(5025, 5045, -95, 95, ZP-326, ZP-32), [A(a) for a in B], 'end plate of the radial beam'); add('beam_wall_pad', Y, arcbox(R-1, 5025, ZP-330, ZP-25, -1.5, 1.5), [A(a) for a in B], 'doubler pad on the wall, spreads the beam load', 'fillet weld all round')
    add('beam_bolt', 'zinc_flake', K.bolt(24, 44), [A(a, 5045, ZP+z)*L(0, y, 0, ry=90) for a in B for y in (-66, 66) for z in (-293, -112)], 'M24 of the beam\'s end plate')
    st = K.prism([(0, -98), (66, -98), (66, 98), (0, 98)], 8)
    add('beam_stiffener', Y, st, [A(a, r, zb)*L(4*0, s*4 if s > 0 else -4, 0)*L(0, 0, 0, 90, 0, 0)*L(0, 0, 0, 0, 90*s, 0)*L(rz=0 if s > 0 else 0) for a in B for r in (6900,) for s in (1, -1)], 'web stiffener over the brace') if False else None
    add('beam_stiffener', Y, many(*[K.cube(-5, 5, 4.5 if s > 0 else -69, 69 if s > 0 else -4.5, -96, 96) for s in (1, -1)]), [A(a, r, zb) for a in B for r in (5600, 6900)], 'pair of web stiffeners in the radial beam, over the brace and over the toe')
    # knee braces
    p, q = (5190, 0, 12640), (6830, 0, ZP-330); add('knee_brace', Y, htube(p, q, 139.7, 8), [A(a) for a in B if a != DAV_A], 'knee brace from the wall to the beam', 'gusset plates, welded')
    add('brace_gusset_wall', Y, K.prism([(0, 0), (0, 420), (60, 420), (290, 300), (330, 210), (130, 0)], 20).moved(L(5024, 10, 12420, 90)), [A(a) for a in B], 'gusset that takes the brace at the wall'); add('brace_pad', Y, arcbox(R-1, 5025, 12360, 12900, -1.6, 1.6), [A(a) for a in B], 'pad under the brace gusset')
    add('brace_gusset_beam', Y, K.prism([(0, 0), (420, 0), (330, -60), (190, -220), (90, -190), (60, -60)], 20).moved(L(6660, 10, ZP-250, 90)), [A(a) for a in B], 'gusset that hangs the brace under the beam')
    # chord beams, cleats
    y = XM*math.tan(math.radians(7.5))-80; add('platform_chord_beam', Y, K.channel(2*y, 160, 70, 9).moved(L(XM-35, -y, ZP-110, rz=90)), [A(a) for a in SEC], 'cross beam under the joint between inner and outer gratings', 'cleats to the radial beams')
    tw = math.tan(math.radians(7.5)); fy = lambda x: x*tw-4.05/math.cos(math.radians(7.5)); xc = XM-34.9; add('chord_cleat', Y, many(*[K.prism([(xc, s*(y-95)), (xc+10, s*(y-95)), (xc+10, s*fy(xc+10)), (xc, s*fy(xc))][::s], 130, ZP-175) for s in (1, -1)]), [A(a) for a in SEC], 'fin plate on the web of the radial beam: the cross beam is bolted to it', 'welded to the radial beam')
    cb = [A(a, xc+10, ZP-110)*L(0, s*(y-q), z, ry=90) for a in SEC for s in (1, -1) for q, z in ((30, -40), (68, 40))]; add('chord_cleat_bolt', 'zinc_flake', K.bolt(16, 40), cb, 'M16 of the cross beam on its fin plate'); add('chord_cleat_nut', 'zinc_flake', K.nut(16), [l*L(0, 0, -19.1, 180) for l in cb], 'nut of the fin plate')
    add('platform_rim', Y, arc([(7520, ZP-250), (RO, ZP-250), (RO, ZP), (7520, ZP), (7520, ZP-13), (7590, ZP-13), (7590, ZP-237), (7520, ZP-237)], -7.45, 7.45), [A(a) for a in SEC], 'rim channel of the platform')
    add('rim_splice', Y, arcbox(7581, 7590, ZP-215, ZP-35, -.9, .9), [A(a) for a in B], 'splice plate behind each joint of the rim'); add('rim_splice_bolt', 'zinc_flake', K.bolt(16, 40), [A(a+s, RO, ZP-125+z)*L(ry=90) for a in B for s in (-.55, .55) for z in (-55, 55)], 'M16 of the rim splice')
    add('drip_edge', Y, arc([(7588, ZP-278), (7594, ZP-278), (7594, ZP-256), (7600, ZP-250.5), (7576, ZP-250.5), (7576, ZP-254), (7588, ZP-256)], -7.4, 7.4), [A(a) for a in SEC], 'drip edge: rain falls clear of the wall'); add('toe_plate', Y, arcbox(7590, 7598, ZP, ZP+150, -7.4, 7.4), [A(a) for a in SEC], 'toe plate, 150 high: nothing rolls onto the boat', 'welded to the rim')
    add('inner_ledge', Y, arc([(R, ZP-110), (5008, ZP-110), (5008, ZP-38), (5075, ZP-38), (5075, ZP-30), (R, ZP-30)], -5.8, 5.8), [A(a) for a in SEC], 'ledge angle on the wall under the inner gratings')
    # gratings
    inn, out = outline(5030, XM-4), OUT; hh = rect(5310, 6120, -400, 400); dh = [(DAV_R+330*math.cos(t), 330*math.sin(t)) for t in np.linspace(0, 2*math.pi, 25)[:-1]]
    add('grating_tubes', 'grating', grate(inn, hole=rect(5042, 5118, 82, 366)), [A(217.5, 0, ZP-30)], 'grating with the opening for two cable tubes'); add('grating_inner', 'grating', grate(inn), [A(a, 0, ZP-30) for k, a in enumerate(SEC) if k != HATCH and a != 217.5], 'galvanised grating, bars 30 x 5', 'four clips'); add('grating_hatch', 'grating', grate(inn, hole=hh), [A(SEC[HATCH], 0, ZP-30)], 'grating with the hatch opening of the ladder')
    add('grating_outer', 'grating', grate(out), [A(a, 0, ZP-30) for k, a in enumerate(SEC) if k != DAV], 'galvanised grating, outer row'); add('grating_davit', 'grating', grate(out, hole=dh), [A(SEC[DAV], 0, ZP-30)], 'grating round the davit\'s column')
    cl = one(K.prism([(-32, 6), (-21, 6), (-21, 0), (21, 0), (21, 6), (32, 6), (32, 3), (24, 3), (24, -3), (-24, -3), (-24, 3), (-32, 3)][::-1], 36).moved(L(0, 18, 0, 90))-K.cyl(5, 30, -10)); xs = (5120, 5700, 6170, 6318, 6900, 7425)
    cp = [A(a, x, ZP+.5)*L(0, s*(x*math.tan(math.radians(7.5))-48), 0) for a in SEC for x in xs for s in (1, -1)]; pw = A(64, 5760).inverse(); lw = [A(a, 7405).position for a in (195., 333., 97.5)]
    ok = lambda p: min(math.hypot(p.X-q.X, p.Y-q.Y) for q in lw) > 160 and not (lambda v: abs(v.X) < 420 and abs(abs(v.Y)-450) < 90)((pw*L(p.X, p.Y)).position); cp = [l for l in cp if ok(l.position)]
    add('grating_clip', GA, cl, cp, 'saddle clip that holds the grating down', 'M8 in the flange of the beam'); add('grating_clip_bolt', 'zinc_flake', K.bolt(8, 45, 'button'), [l*L(0, 0, .2) for l in cp], 'M8 of the grating clip')
def railing(add):
    rr = 7548.; pa = [7.5*k for k in range(48)]; gate = (285., 292.5)
    foot = holed([(-32, -75), (32, -75), (32, 75), (-32, 75)], [(-21, -52, 14), (21, -52, 14), (-21, 52, 14), (21, 52, 14)], 12); add('rail_foot', GA, foot, [A(a, rr+6, ZP) for a in pa], 'foot plate of the rail post'); add('rail_foot_bolt', 'zinc_flake', K.bolt(12, 40), [A(a, rr+6, ZP+12)*L(x, y) for a in pa for x in (-21, 21) for y in (-52, 52)], 'M12 of the post foot')
    add('rail_post', Y, K.tube(24.15, 20.9, 1064, 12), [A(a, rr, ZP) for a in pa], 'rail post, tube 48.3'); add('rail_post_gusset', Y, K.prism([(-30, 0), (30, 0), (22, 8), (-22, 8)], 6).moved(L(0, 3, 0, 90)).moved(L(0, 0, 12)) if False else many(*[K.prism([(24, 0), (62, 0), (24, 70)], 6).moved(L(0, 3, 12, 90)).moved(L(rz=s)) for s in (90, -90)]), [A(a, rr, ZP) for a in pa], 'small gussets at the foot of the post')
    gg = lambda a: gate[0]-.1 < a < gate[1]+.1
    d = 24.2/rr*57.3; add('rail_mid', Y, arcrod(rr, 0, 42, d, 7.5-d), [A(a, 0, ZP+z) for a in pa for z in (400, 760) if a != gate[0]], 'middle rail between two posts')
    add('rail_top', Y, arcrod(rr, ZP+1100, 48.3, .02, 7.48), [A(a) for a in pa if a != gate[0]], 'top rail, 1.1 m above the grating'); add('rail_sleeve', Y, K.tube(28, 24.2, 110).moved(L(0, 55, 0, 90)), [A(a, rr, ZP+1100) for a in pa if a not in gate], 'sleeve over the joint of the top rail', 'two set screws')
    add('rail_end_ball', Y, Solid.make_sphere(34, Plane.XY).moved(L(0, 0, 0)) if False else K.rev([(0, 0), (24.1, 0), (24.1, 5), (18, 17), (0, 23)]), [A(a-e*.015, rr, ZP+1100)*L(rx=-90*e) for a, e in zip(gate, (1, -1))], 'closed end of the rail at the gate')
    # gate at the davit
    c_ = lambda a, r: (r*math.cos(math.radians(a)), r*math.sin(math.radians(a)))
    c = lambda a: (rr*math.cos(math.radians(a)), rr*math.sin(math.radians(a))); w = 2*rr*math.sin(math.radians(3.75))-110
    g = [K.pipe([(-w/2, 0, 200), (w/2, 0, 200), (w/2, 0, 1080), (-w/2, 0, 1080), (-w/2, 0, 230)], 42, 70)]+[K.rod((-w/2+21, 0, z), (w/2-21, 0, z), 14) for z in (490, 780)]; add('load_gate', Y, many(*g), [A(288.75, rr*math.cos(math.radians(3.75)), ZP)*L(rz=90)], 'gate in the rail: opens for loads from the davit', 'two hinges')
    add('load_gate_hinge', GA, many(K.tube(33.8, 24.3, 70, -35), K.cube(30, 36, -10, 10, -25, 25)), [A(285, rr, ZP+z)*L(rz=93.75) for z in (300, 980)], 'hinge clamped on the post'); add('load_gate_latch', SS, many(K.tube(31, 24.3, 50, -25), K.cube(30, 36, -9, 9, -20, 20)), [A(292.5, rr, ZP+z)*L(rz=-93.75) for z in (560, 880)], 'latch of the gate, clamped on the post')
    add('gate_chain_link', SS, one(K.pipe([(0, 14, 0), (22, 14, 0), (22, -14, 0), (-22, -14, 0), (-22, 14, 0), (-1, 14, 0)], 7, 12.)), chain([(*c_(a, rr-e), ZP+925-d) for a, e, d in ((285, 24.6, 0), (285, 120, 12), (286.9, 120, 118), (288.75, 120, 160), (290.6, 120, 118), (292.5, 120, 12), (292.5, 24.6, 0))]), 'safety chain behind the gate')

# ================================================================ boat landing
FX, FY, FR = 6255., 1000., 225.; ZR = 7800.; STUBS = (-3000., 1500., 6000.); LX = 5700.; LA = SEC[HATCH]
def stubcyl(r=R): return K.cyl(r, 60000, -40000)
def skin(poly_yz, r, t):
    """thin curved patch on a drum of radius r, outline (across, up)"""
    ys = [p[0] for p in poly_yz]; zs = [p[1] for p in poly_yz]; f = K._ext(K._face(K._poly([(r*.5, y, z) for y, z in poly_yz])), (r*.5+t+5, 0, 0)); return one(f & K.tube(r+t, r-.2, max(zs)-min(zs)+4, min(zs)-2))
def ragged(seed, w, h, n=9, rough=.25):
    q = random.Random(seed); l = [(-w/2*(1+q.uniform(-rough, rough)), h*(i+.5)/n) for i in range(n)]; r = [(w/2*(1+q.uniform(-rough, rough)), h*(i+.5)/n) for i in range(n)]
    return l[::-1]+[(q.uniform(-.2, .2)*w, q.uniform(-.06, 0)*h)]+r+[(q.uniform(-.2, .2)*w, h*(1+q.uniform(0, .08)))]
def landing(add):
    S = (1, -1); bead = lambda r, a: K.rev([(r+.62*a*math.cos(t*math.pi/3), .62*a*math.sin(t*math.pi/3)) for t in range(6)])
    for i, (a, b) in enumerate(((-3600, 700), (700, 5200), (5200, 9500))): add(f'fender_tube_{i+1}', Y, K.tube(FR, FR-20, b-a, a), [L(FX, s*FY) for s in S], 'fender tube 450 x 20: the vessel pushes its bow against it', 'stubs to the wall', cut='stay')
    add('fender_top_bend', Y, many(*[one(K.pipe([(FX, s*FY, 9500), (FX, s*FY, 10175), (4700, s*FY, 10175)], 450, 675, 20)-stubcyl(5022)) for s in S]), what='upper end of the fender tube, bent back to the wall', held='welded to a pad', cut='stay')
    add('fender_foot_cone', Y, K.rev([(0, -3860), (150, -3850), (FR, -3600), (FR-20, -3600), (140, -3838), (0, -3848)]), [L(FX, s*FY) for s in S], 'closed foot of the fender tube, sloped so no line catches', cut='stay')
    add('fender_girth_weld', Y, bead(FR, 9), [L(FX, s*FY, z) for s in S for z in (-3600, 700, 5200, 9500)], 'weld bead of the fender tube', cut='stay')
    fl, bp, bs = K.flange(323.9); xf = 5440.; NE = fl.bounding_box().max.Z+.3
    hole = lambda s, z: K.cyl(FR, 1400, z-700, FX, s*FY)
    def halves(z0): return many(*[one(htube((4700, s*FY, 0), (xf-NE, s*FY, 0), 323.9, 16)-stubcyl(5022)) for s in S])
    add('stub_wall_half', Y, halves(0), [L(0, 0, z) for z in STUBS], 'stub on the wall that carries the fender', 'welded to the pad', cut='stay')
    add('stub_fender_half', Y, many(*[one(htube((xf+NE, s*FY, 0), (FX, s*FY, 0), 323.9, 16)-hole(s, 0)) for s in S]), [L(0, 0, z) for z in STUBS], 'outer half of the stub: comes off with the fender tube', 'bolted flange', cut='stay')
    add('stub_sleeve', Y, many(*[one(htube((FX-420, s*FY, 0), (FX, s*FY, 0), 368, 21.9)-hole(s, 0)) for s in S]), [L(0, 0, z) for z in STUBS], 'thicker sleeve where the stub meets the fender tube', 'fillet welds', cut='stay')
    fp = [L(xf, s*FY, z)*L(ry=90*d) for z in STUBS for s in S for d in (1, -1)]; add('stub_flange', Y, fl, fp, 'flange in the stub: the landing can be changed', cut='stay')
    add('stub_flange_bolt', 'zinc_flake', K.bolt(bs, 100), [l*b for l in fp[::2] for b in bp], f'M{bs} of the stub flange', cut='stay'); add('stub_flange_nut', 'zinc_flake', K.nut(bs), [l*b for l in fp[1::2] for b in bp], 'nut of the stub flange', cut='stay')
    ap = math.degrees(math.asin(FY/5010)); add('stub_pad', Y, arcbox(R-1, 5022, -290, 290, -3.4, 3.4), [A(s*ap, 0, z) for s in S for z in STUBS+(10175,)], 'curved doubler plate on the wall', 'fillet weld all round', cut='stay')
    rib = K.prism([(0, 0), (330, 0), (330, 14), (20, 170), (0, 170)], 16).moved(L(4926, 8, 161.5, 90)); add('stub_rib', Y, many(rib, K.prism([(0, 0), (330, 0), (330, -14), (20, -170), (0, -170)], 16).moved(L(4926, 8, -161.5, 90))), [L(0, s*FY, z) for s in S for z in STUBS], 'stiffener plates over and under the stub', cut='stay')
    add('stub_weld', Y, bead(162, 7), [L(x, s*FY, z)*L(ry=90) for s in S for z in STUBS for x in (xf-NE, xf+NE)], 'weld bead at the flange neck', cut='stay'); add('sleeve_weld', Y, bead(173, 9), [L(FX-420, s*FY, z)*L(ry=90) for s in S for z in STUBS], 'weld bead at the end of the sleeve', cut='stay')
    # rubbed stripes: the bow fender takes the paint off
    q = random.Random(9); wr = {}
    for i in range(7):
        w = q.uniform(90, 230); h = q.uniform(500, 1900); wr[i] = one(skin([(y, z) for y, z in ragged(i, w, h, 11, .3)], FR, .8))
        add(f'fender_rub_{i+1}', 'steel_bare', wr[i], [L(FX, s*FY, z)*L(rz=a) for s, z, a in ((1 if i % 2 else -1, [3300, 3900, 3100, 5200, 4300, 6100, 2500][i], q.uniform(-14, 14)), (-1 if i % 2 else 1, [4500, 3000, 5100, 3700, 6200, 2900, 4100][i], q.uniform(-14, 14)))], 'stripe where the vessel\'s bow has rubbed the paint off the fender tube', cut='stay')
    # ladder between the fenders
    z0, z1 = -3300, ZR+1150; y = 235
    zf = 4150; add('landing_ladder_stile', Y, K.prism([(-40, 0), (40, 0), (40, 16), (-40, 16)], z1-zf), [L(LX, y, zf), L(LX, -y-16, zf)], 'stile of the landing ladder, flat 80 x 16', 'brackets on the wall', cut='stay')
    rp = [(0, 0)]+[p for i in range(24) for p in ((15.5 if i % 2 else 13.5, i*2*(y)/24+1), (15.5 if i % 2 else 13.5, (i+1)*2*y/24-1))]+[(0, 2*y)]; rp = [(0, 0), (15, 0)]+[p for i in range(1, 23) for p in ((15.5 if i % 2 else 13.3, 2*y*i/23-8), (15.5 if i % 2 else 13.3, 2*y*i/23+8))]+[(15, 2*y), (0, 2*y)]
    rungs = [L(LX, y, -3000+300*i)*L(rx=90) for i in range(36)]; add('ladder_rung_fouled', 'rubber', K.rev([(r*1.14, z) for r, z in rp]), rungs[:24], 'rung under growth', cut='stay'); add('landing_ladder_rung', GA, K.rev([(r, z) for r, z in rp]), rungs[24:], 'ribbed rung, 300 apart', 'welded through the stile', cut='stay')
    FOUL = (.030, .028, .016); COAT['ladder_stile_fouled'] = COAT['ladder_rung_fouled'] = FOUL; add('ladder_stile_fouled', 'rubber', K.prism([(-43, -3), (30, -4), (43, 0), (44, 16), (20, 19), (-42, 18)], zf-z0), [L(LX, y, z0), L(LX, -y-16, z0)], 'foot of the ladder, grown over', cut='stay')
    add('rung_weld', Y, K.ring_weld(17, 5), [l*L(0, 0, z) for l in rungs for z in (-16, 2*y+16)], 'weld bead where the rung comes through the stile', cut='stay')
    zb = ZB; xs = LX+40
    add('ladder_bracket', Y, many(K.cube(5016.3, xs, y+16.5, y+30, -40, 40), K.cube(5016.3, xs, -y-30, -y-16.5, -40, 40), K.cube(5300, 5312, -y-16, y+16, -38, 38)), [L(0, 0, z) for z in zb], 'bracket pair of the ladder with a cross tie', cut='stay')
    add('ladder_bracket_pad', Y, arcbox(R-1, 5023, -90, 90, -1.1, 1.1), [A(s*2.95, 0, z) for z in zb for s in S], 'pad of the ladder bracket', cut='stay'); add('ladder_bracket_bolt', SS, K.bolt(16, 50), [L(LX+dx, s*(y+31), z)*L(rx=-90*s) for z in zb for s in S for dx in (-22, 22)], 'M16 between bracket and stile', cut='stay')
    # fall arrest wire
    add('fall_wire', SS, K.cyl(4, 11600, -2700, LX+75, 0), what='fall-arrest wire: the climber\'s catch runs on it', held='anchor on top, spring tensioner at the foot', cut='stay')
    add('fall_wire_anchor', 'label_yellow', many(K.cube(LX+20, LX+110, -45, 45, 8900, 8914), K.cube(LX+16, LX+20, -y+1, y-1, 8850, 8925), K.tube(18, 5, 130, 8915).moved(L(LX+75, 0)), *[Solid.make_torus(21.6, 3.5).moved(L(LX+75, 0, 8919+17.4*i)) for i in range(8)], K.cyl(28, 8, 9046, LX+75, 0), K.nut(14).moved(L(LX+75, 0, 9054))), what='anchor with shock absorber', cut='stay')
    add('fall_wire_tensioner', SS, many(K.tube(15.8, 5, 205, -2900).moved(L(LX+75, 0)), *[Solid.make_torus(19, 3).moved(L(LX+75, 0, -2896+16.8*i)) for i in range(10)], K.cube(LX+16, LX+100, -20, 20, -2925, -2902), K.cube(LX+15.5, LX+16, -30, 30, -2925, -2900)), what='spring tensioner at the foot of the wire', cut='stay')
    add('fall_wire_guide', 'plastic_black', many(K.tube(13, 4.2, 26, -13).moved(L(LX+75)), K.cube(LX+16, LX+62, -5, 5, -8, 8)), [L(0, 0, z) for z in (-300, 2100, 4500, 6900)]+[A(LA)*L(5450-LX, 0, ZR+280+300*i) for i in (1, 10, 20)]+[A(IL)*L(IR, 0, ZD1+220+280*i)*L(rz=180)*L(-LX) for i in (3, 14, 25, 36, 44)], 'guide that keeps the wire off the rungs', cut='stay')
    # self-retracting block over the ladder
    arm = 10900.; add('srl_arm', Y, many(K.box(840, 100, 100, 6).moved(L(5025, 0, arm)), K.prism([(0, 0), (0, -420), (30, -420), (560, -20), (560, 0)], 12).moved(L(5024, 6, arm-50, 90)), arcbox(R-1, 5024, arm-520, arm+120, -1.4, 1.4)), what='arm over the ladder for the fall-arrest block', held='welded pad', cut='stay')
    add('srl_eye', SS, K.eyebolt(20).moved(L(5790, 0, arm-50, 180)), what='eye for the block', cut='stay')
    blk = one(K.prism(K._rr(210, 270, 70), 90).moved(L(5790, 45, arm-300, 90))); add('srl_block', 'label_yellow', many(blk, K.prism(K._rr(150, 200, 50), 10).moved(L(5790, 56, arm-300, 90)), K.prism(K._rr(150, 200, 50), 10).moved(L(5790, -45, arm-300, 90)), K.pipe([(5790, 0, arm-165), (5790, 0, arm-114)], 12)), what='self-retracting fall-arrest block', held='shackle', cut='stay')
    add('srl_line', 'webbing', K.cable([(5790, 0, arm-436), (5862, 12, 8900), (5866, 12, 7000), (5855, -20, 3600), (5862, 10, 1800)], 9), what='line down to the vessel, tag end within reach of the deck', cut='stay'); add('srl_snap_hook', SS, many(K.pipe([(5862, 10, 1800), (5862, 10, 1770), (5862, 45, 1730), (5862, 45, 1660), (5862, 10, 1630), (5862, -22, 1660), (5862, -22, 1720)], 11, 14)), what='snap hook on the line', cut='stay')
    # rest platform
    p1 = [(5034, 330), (5950, 330), (5950, 1500), (4818, 1500)]; p2 = [(4818, 1506), (5950, 1506), (5950, 2100), (5450, 2950), (4130, 2950)]
    for i, p in enumerate((p1, p2)): add(f'rest_grating_{i+1}', 'grating', grate(inset(p if area(p) > 0 else p[::-1], 6)), [L(0, 0, ZR-30)], 'grating of the rest platform', 'clips', cut='stay')
    def ch(a, b, h=120, c=55, t=8, side=1): l, n = seg(a, b); d = (Vector(*b)-Vector(*a)).normalized(); return K.channel(n, h, c, t).moved(Plane(origin=a, x_dir=d, z_dir=(0, 0, 1)).location if side > 0 else Plane(origin=b, x_dir=d*-1, z_dir=(0, 0, 1)).location)
    zc = ZR-90; fr = [ch((5950, 330, zc), (5950, 2100, zc)), ch((5950, 2100, zc), (5450, 2950, zc)), ch((5445, 2950, zc), (4130, 2950, zc)), ch((5058, 330, zc), (5890, 330, zc))]; fr = [f for f in fr]
    add('rest_frame', Y, many(*fr, ch((5890, 1475, zc), (4850, 1475, zc))), what='edge channels of the rest platform', held='knee braces and wall pads', cut='stay')
    add('rest_brace', Y, many(*[one((htube((x0, yy, ZR-1360), (x1, yy, ZR-80), 88.9, 6)-K.cyl(5016, 3000, ZR-2000)) & K.cube(0, 7000, 0, 4000, ZR-2000, ZR-150.4)) for yy, x0, x1 in ((420, 4920, 5830), (1440, 4730, 5830), (2870, 4040, 5260))]), what='knee braces of the rest platform', cut='stay')
    for i, (yy, an) in enumerate(((420, 4.82), (1440, 16.7), (2870, 34.9))): add(f'rest_pad_{i+1}', Y, arcbox(R-1, 5016, ZR-1420, ZR-1080, an-1.7, an+1.7), what='pad under a knee brace', cut='stay'); add(f'rest_beam_pad_{i+1}', Y, arcbox(R-1, 5012, ZR-160, ZR-20, an-1.7, an+1.7), what='pad at the platform\'s beam', cut='stay')
    pp = [(5925, 365), (5925, 1230), (5925, 2085), (5440, 2915), (4800, 2925), (4160, 2925)]; add('rest_rail_post', Y, many(K.tube(24.15, 20.9, 1076, 12), one(K.tube(60, 24.2, 12) & K.cube(-60, 24.6, -60, 24.6, -1, 20))), [L(x, y_, ZR) for x, y_ in pp], 'rail post of the rest platform', cut='stay')
    run = lambda z: [K.rod((*a, z), (*b, z), 21) for a, b in ((tuple(Vector(*u, 0)+(Vector(*v, 0)-Vector(*u, 0)).normalized()*25)[:2], tuple(Vector(*v, 0)-(Vector(*v, 0)-Vector(*u, 0)).normalized()*25)[:2]) for u, v in zip(pp, pp[1:]))]
    add('rest_rail_mid', Y, many(*run(ZR+380), *run(ZR+740)), what='middle rails of the rest platform', cut='stay'); add('rest_rail_top', Y, K.pipe([(5925, 341, ZR+1112), (5925, 2085, ZR+1112), (5440, 2920, ZR+1112), (4100, 2925, ZR+1112)], 48.3, 150), what='top rail of the rest platform', cut='stay')
    add('rest_toe_plate', GA, many(K.cube(5950.2, 5956.2, 340, 2095, ZR-20, ZR+120), K.cube(4160, 5440, 2950.2, 2956.2, ZR-20, ZR+120)), what='toe plates of the rest platform', cut='stay')
    g = lambda *p: K.rod(*p, 14); add('rest_gate', 'label_yellow', many(K.pipe([(5292, 345, ZR+350), (5872, 345, ZR+350), (5872, 345, ZR+1080), (5292, 345, ZR+1080), (5292, 345, ZR+380)], 33.7, 60), g((5309, 345, ZR+590), (5855, 345, ZR+590)), g((5309, 345, ZR+830), (5855, 345, ZR+830))), what='self-closing gate at the top of the landing ladder', held='two spring hinges', cut='stay')
    add('rest_gate_hinge', GA, many(K.tube(32, 24.5, 60, -30).moved(L(5925, 365)), K.cube(5889.5, 5897, 345, 365, -22, 22)), [L(0, 0, ZR+z) for z in (480, 1000)], 'spring hinge of the gate', cut='stay')
    # upper ladder with guard cage
    xi = 5450.; z2 = ZP+1100
    add('upper_ladder_stile', Y, K.prism([(-35, 0), (35, 0), (35, 14), (-35, 14)], z2-ZR-5, ZR+5), [A(LA)*L(xi, 215), A(LA)*L(xi, -229)], 'stile of the upper ladder', cut='stay')
    ru = [A(LA)*L(xi, 215, ZR+280+300*i)*L(rx=90) for i in range(23)]; add('upper_ladder_rung', GA, K.rev([(r, z*430/470) for r, z in rp]), ru, 'rung of the upper ladder', cut='stay')
    n = 14; ho = [(xi-20, 350)]+[(xi+350+350*math.sin(math.pi*i/n), 350*math.cos(math.pi*i/n)) for i in range(n+1)]+[(xi-20, -350)]; hi = [(x, y_*344/350 if abs(y_) > 349 else y_*344/350) for x, y_ in ho]; hi = [(xi-20, 344)]+[(xi+350+344*math.sin(math.pi*i/n), 344*math.cos(math.pi*i/n)) for i in range(n+1)]+[(xi-20, -344)]
    zh = [ZR+2300+i*720 for i in range(6)]; add('cage_hoop', Y, many(K.prism(ho+hi[::-1], 60), K.cube(xi-20, xi-14, 230, 344, 0, 60), K.cube(xi-20, xi-14, -344, -230, 0, 60)), [A(LA)*L(0, 0, z) for z in zh], 'hoop of the ladder\'s guard cage', 'bolted to the stiles', cut='stay')
    add('cage_flat', Y, K.cube(337.5, 343.5, -20, 20, zh[0], zh[-1]+60), [A(LA)*L(xi+350, 0)*L(rz=a) for a in (-88, -58, -29, 0, 29, 58, 88)], 'upright flat of the cage', cut='stay'); rv = [A(LA)*L(xi+350, 0)*L(rz=a)*L(350, 0, z+30, ry=90) for a in (-88, -58, -29, 0, 29, 58, 88) for z in zh]; add('cage_rivet', SS, K.bolt(10, 24, 'button'), rv, 'M10 through hoop and flat of the cage', cut='stay'); add('cage_rivet_nut', SS, K.nut(10), [l*L(0, 0, -12.7, 180) for l in rv], 'nut of the cage bolt', cut='stay')
    zu = (ZR+900, ZR+2700, ZR+4500, ZR+6150); add('upper_ladder_bracket', Y, many(K.cube(5018, xi-35, 217, 229, -35, 35), K.cube(5018, xi-35, -229, -217, -35, 35), K.cube(5210, 5222, -216, 216, -33, 33), arcbox(R-1, 5023, -80, 80, 1.2, 4.0), arcbox(R-1, 5023, -80, 80, -4.0, -1.2)), [A(LA, 0, z) for z in zu], 'wall bracket of the upper ladder', cut='stay')
    add('upper_fall_wire', SS, K.cyl(4, z2-ZR-250, ZR+150), [A(LA)*L(xi+75)], 'fall-arrest wire of the upper ladder', cut='stay')
    hd = K.handle(420); add('grab_handle', 'label_yellow', hd, [W(a, R+.3, z)*L(rz=90) for a, z in ((3.3, ZR+1300), (9, ZR+1250), (33, ZR+1300))], 'grab handle on the wall', 'welded', cut='stay')
    # hatch lid
    add('hatch_frame', Y, many(K.cube(5304, 5310, -406, 406, 0, 60), K.cube(6120, 6126, -406, 406, 0, 60), K.cube(5310, 6120, -406, -400, 0, 60), K.cube(5310, 6120, 400, 406, 0, 60)), [A(LA, 0, ZP)], 'coaming of the ladder hatch', cut='stay')
    lid = many(K.cube(5312, 6118, 0, 8, 0, 800), K.cube(5312, 6118, 8, 40, 0, 6), K.cube(5312, 6118, 8, 40, 794, 800), K.cube(5312, 5318, 8, 40, 6, 794), K.cube(6112, 6118, 8, 40, 6, 794), K.cube(5700, 5706, 8, 36, 6, 794)); add('hatch_lid', 'aluminium', lid, [A(LA)*L(0, 420.5, ZP+66)*L(rx=-12)], 'lid of the ladder hatch, open and leaning on its stay', 'three hinges', cut='stay')
    add('hatch_hinge', SS, K.hinge(120), [A(LA)*L(x, 409.5, ZP+60.5, 0, 0, 90) for x in (5480, 5715, 5950)], 'hinge of the hatch lid', cut='stay'); add('hatch_stay', SS, many(K.rod((6105.5, 300, ZP+45), (6119.8, 300, ZP+45), 7), K.rod((6105.5, 300, ZP+38), (6105.5, 480.5, ZP+400), 9), K.rod((6105.5, 335.3, ZP+108.8), (6105.5, 435.8, ZP+310.3), 14)), [A(LA)], 'gas strut that holds the lid', cut='stay')
# ================================================================ under water
def sea(add):
    q = random.Random(3); ga = (.030, .042, .018); mu = (.035, .034, .036); ba = (.42, .40, .34); br = (.10, .085, .03)
    # films with a ragged upper edge: black slime on top, brown weed below it, thicker; both climb higher near the landing, where the bow throws the water up
    wob = lambda t, g, f=1.: g*(.5*math.sin(3*t+1)+.32*math.sin(7*t+2)+.22*math.sin(17*t)+.16*math.sin(41*t+f))
    def top_b(t): return 2550+620*max(0., math.cos(t))**2+wob(t, 330)+q.uniform(-75, 75)+(q.uniform(0, 260) if q.random() < .10 else 0)
    def top_g(t): return 1000+380*max(0., math.cos(t))**2+wob(t+2, 420, 2.)+q.uniform(-130, 130)+(q.uniform(0, 330) if q.random() < .14 else 0)
    def film(fun, z0, t, n=34):
        o = []; w = math.radians(7.5); e = {k: fun(math.radians(15*k)) for k in range(24)}
        for k in range(24):
            y = [R*math.sin(-w+2*w*j/n) for j in range(n+1)]; h = [e[k]]+[fun(math.radians(15*k)+2*w*j/n) for j in range(1, n)]+[e[(k+1) % 24]]; o.append(skin([(y[0], z0), (y[-1], z0)]+list(zip(y, h))[::-1], R, t).moved(A(7.5+15*k)))
        return many(*o)
    def film_tube(r, fun, z0, t, n=9):
        o = []; e = [fun() for _ in range(4)]
        for k in range(4):
            y = [r*math.sin(math.radians(-45+90*j/n)) for j in range(n+1)]; h = [e[k]]+[fun() for _ in range(n-1)]+[e[(k+1) % 4]]; o.append(skin([(y[0], z0), (y[-1], z0)]+list(zip(y, h))[::-1], r, t).moved(L(rz=90*k)))
        return many(*o)
    BL_, GN = (.013, .015, .011), (.075, .058, .020); COAT['slime_film'] = BL_; COAT['weed_film'] = GN
    add('slime_film', 'rubber', film(top_b, 700, 6.5), what='black film of young growth up to where the waves reach, ragged on top', cut='box'); add('weed_film', 'rubber', film(top_g, -5200, 9), what='brown and green weed below it, thicker', cut='box')
    for nm, cs, r in (('fender', [(FX, s_*FY) for s_ in (1, -1)], FR),):
        for lay, c, h0, t in (('slime', BL_, 4750 if nm == 'fender' else 2850, 3), ('weed', GN, 2300 if nm == 'fender' else 1500, 6)): COAT[f'{lay}_{nm}'] = c; add(f'{lay}_{nm}', 'rubber', film_tube(r, lambda: h0+q.uniform(-260, 260)+(q.uniform(0, 500) if q.random() < .2 else 0), -3500 if nm == 'fender' else -5200, t), [L(*p) if i == 0 else L(*p, rz=180) for i, p in enumerate(cs)], 'growth on the tube', cut='stay')
    LU = [lump(k, a, h, 2) for k, (a, h) in enumerate(((250, 70), (170, 85), (215, 60), (130, 75), (270, 105), (100, 45)))]; TU = [tuft(k) for k in range(5)]; BA = [barn(k) for k in range(4)]
    SM = [lump(20+k, a, h, 2, 214.) for k, (a, h) in enumerate(((80, 34), (62, 42), (48, 26)))]; ST = [tuft(k, .5, 214.) for k in range(5)]; SB = [barn(k, .55, 214.) for k in range(4)]
    src = {'m': ('mussel_cluster', LU, mu, 'cake of mussels and weed grown on the wall'), 't': ('weed_tuft', TU, ga, 'tuft of weed hanging from the wall'), 'b': ('barnacle_patch', BA, ba, 'patch of barnacles'), 'n': ('mussel_small', SM, mu, 'mussels on a tube'), 'u': ('weed_small', ST, br, 'small tuft of weed on a tube'), 'c': ('barnacle_small', SB, ba, 'barnacles on a tube')}
    size = {(k, i): (lambda b: (max(abs(b.min.X), abs(b.max.X)), b.min.Y, b.max.Y))(c.bounding_box()) for k, v in src.items() for i, c in enumerate(v[1])}
    def dens(z): return 1. if z < -200 else max(0., 1-(z+200)/2500)**1.35      # how much grows at height z: all below the low water, nothing over +3 m
    pl = {}; ON = onwall(); there = {}
    def put(kind, drum, r, a, z, base, flip, no):
        """one growth, if there is room: each keeps its own place, none through another or through a fitting"""
        w, lo, hi = size[kind]; lo, hi = (-hi, -lo) if flip else (lo, hi); T = there.setdefault(drum, [])
        for a_, h, c, d in no:
            if z+lo < d+4 and z+hi > c-4 and abs((a-a_+180) % 360-180) < h+math.degrees(w/r)+.1: return
        for a_, w_, c, d in T:
            u = math.radians(abs((a-a_+180) % 360-180))*r
            if u < w+w_ and z+lo < d and z+hi > c and (kind[0] in 'tu' or c < z+lo+.99e9 and (u/(w+w_))**3+(abs(z+(lo+hi)/2-(c+d)/2)/((hi-lo+d-c)/2))**3 < 1.04): return
        T.append((a, w, z+lo, z+hi)); pl.setdefault(kind, []).append(base*W(a, r, z)*L(rz=180 if flip else 0))
    for i in range(2400):
        z = q.uniform(-4700, 2000)
        if q.random() > dens(z): continue
        k = q.random(); kind = ('m', q.randrange(6)) if k < (.62 if z < 200 else .25) else ('t', q.randrange(5)) if k < (.85 if z < 1500 else .75) else ('b', q.randrange(4)); put(kind, 0, R, q.uniform(0, 360), z, L(), kind[0] != 't' and q.random() < .5, ON)
    def tubes(j, cx, cy, r, n, no, z0=-3300, z1=2300):
        for _ in range(n):
            z = q.uniform(z0, z1)
            if q.random() > dens(z+300): continue
            k = q.random(); kind = ('n', q.randrange(3)) if k < .6 else ('u', q.randrange(5)) if k < .85 else ('c', q.randrange(4)); put(kind, j, r, q.uniform(0, 360), z, L(cx, cy), kind[0] != 'u' and q.random() < .5, no)
    for s in (1, -1): tubes(s, FX, s*FY, FR, 260, [(180, 62, z-190, z+190) for z in STUBS]+[(0, 180, 690, 710)])
    for (k, i), l in sorted(pl.items()): n, sh, c, w = src[k]; COAT[f'{n}_{i+1}'] = tuple(x*(.8+.12*i) for x in c); add(f'{n}_{i+1}', 'rubber', sh[i], l, w, 'grown on', cut='stay')
    # anode cage
    for z in (-5500, -7700): add(f'anode_ring_{"upper" if z > -6000 else "lower"}', 'steel_bare', many(*[one(arc([(5420+84*math.cos(math.pi*i/6), z+84*math.sin(math.pi*i/6)) for i in range(12)], a, b)-arc([(5420+74*math.cos(math.pi*i/6), z+74*math.sin(math.pi*i/6)) for i in range(12)], a+.1, b-.1)) for a, b in ((.1, 89.9), (90.1, 179.9), (180.1, 269.9), (270.1, 359.9))]), what='ring tube of the anode cage, four quarters', held='stand-offs clamped to the pile', cut='stay')
    add('anode_standoff', 'steel_bare', many(htube((5020, 0, 0), (5345, 0, 0), 114, 8), arcbox(R-1, 5020, -130, 130, -1.6, 1.6)), [A(7.5+15*k, 0, z) for k in range(24) for z in (-5500, -7700)], 'stand-off with its pad', cut='stay')
    an = K.prism([(-90, 0), (90, 0), (70, 150), (-70, 150)], 1500).moved(L(5545, 0, -7350, 0, 0, 90)).moved(L(0, 0, 0)); an = K.prism([(0, -95), (150, -72), (150, 72), (0, 95)], 1500, -7350).moved(L(5445, 0)); COAT['anode_bar'] = (.42, .43, .42)
    AN = [(k+.5)*360/70 for k in range(70)]; add('anode_bar', 'zinc_anode', an, [A(a) for a in AN], 'sacrificial anode, aluminium alloy, 1.5 m', 'cast on its steel core', cut='stay'); add('anode_core', 'steel_bare', many(K.pipe([(5461, 0, -7624), (5520, 0, -7520), (5520, 0, -7351)], 34, 60), K.pipe([(5520, 0, -5849), (5520, 0, -5680), (5461, 0, -5576)], 34, 60)), [A(a) for a in AN], 'ends of the anode\'s core, welded to the rings', cut='stay')
    add('anode_cable', 'cable_black', K.cable([(5400, 90, -5420), (5120, 150, -5200), (5012, 160, -4950)], 22), [A(45+90*k) for k in range(4)], 'bonding cable from the cage to the pile', cut='stay')
    # stones round the foot
    ST_ = [stone(40+k, a, b, c) for k, (a, b, c) in enumerate(((430, 330, 260), (560, 400, 330), (330, 300, 210), (690, 470, 380), (480, 440, 290), (270, 220, 190)))]; pl = bed(ST_)
    for k, l in sorted(pl.items()): COAT[f'scour_stone_{k+1}'] = [(.20, .20, .19), (.24, .23, .21), (.17, .18, .18), (.22, .21, .18), (.19, .19, .20), (.26, .25, .23)][k]; add(f'scour_stone_{k+1}', 'rock', ST_[k], l, 'broken rock against scour round the pile, one to three stones deep, out to 20 m', 'its own weight', cut='stay')
    COAT['scour_filter'] = (.25, .235, .20); add('scour_filter', 'rock', K.rev([(5000.6, BED), (21000, BED), (RS_+100, FT), (5000.6, FT)]), what='filter layer of small stone, half a metre: keeps the sand from being sucked out between the big stones', held='its own weight', cut='stay', fill=.6)
def tuft(seed, f=1., rc=R):
    """weed hanging down from the origin: a few flat fronds"""
    q = random.Random(100+seed); o = []
    for i in range(7):
        x = q.uniform(-70, 70)*f; n = q.uniform(160, 420)*f; w = q.uniform(14, 34)*f; b = q.uniform(-60, 60)*f; d = q.uniform(8, 45)*f; k = 5; l = []
        c = [(x+b*(j/k)**1.5+q.uniform(-6, 6)*f, -n*j/k, -1.5+d*math.sin(2.6*j/k)*(1+.12*i)+i*1.5*f*j/k) for j in range(k+1)]; hw = [w*(.5+.6*math.sin(3*(j+.35)/k))/2 if j < k else 1.2*f for j in range(k+1)]
        V = []; [V.extend([(cx-h, cy, cz), (cx+h, cy, cz), (cx+h*.6, cy, cz+5*f), (cx-h*.6, cy, cz+5*f)]) for (cx, cy, cz), h in zip(c, hw)]; F = [(3, 2, 1), (3, 1, 0)]
        for j in range(k):
            for e in range(4): a0, a1 = 4*j+e, 4*j+(e+1) % 4; F += [(a0, a1, a1+4), (a0, a1+4, a0+4)]
        F += [(4*k, 4*k+1, 4*k+2), (4*k, 4*k+2, 4*k+3)]; o.append(poly([onto(v, rc) for v in V], F))
    return many(*o)
def barn(seed, f=1., rc=R):
    q = random.Random(200+seed); o = []; pts = []
    for _ in range(400):
        r = 120*f*math.sqrt(q.random()); t = q.uniform(0, 6.3); d = q.uniform(8, 17)*f**.5; p = (r*math.cos(t), r*math.sin(t))
        if all(math.dist(p, u[:2]) > .95*(d+u[2]) for u in pts): pts.append((*p, d))
        if len(pts) == 22: break
    for x, y, d in pts: h = d*q.uniform(.7, 1.1); o.append(frust(x, y, d, d*.45, h, rc=rc))
    return many(*o)
def frust(x, y, r0, r1, h, n=7, rc=R):
    a = [2*math.pi*k/n for k in range(n)]; V = [np.array((x+r0*math.cos(t), y+r0*math.sin(t), -2.)) for t in a]+[np.array((x+r1*math.cos(t), y+r1*math.sin(t), h)) for t in a]+[np.array((x, y, h*.55))]; F = [(0, k+1, k) for k in range(1, n-1)]
    for i in range(n): j = (i+1) % n; F += [(i, j, n+j, n+i) if False else (i, j, n+j), (i, n+j, n+i), (n+i, n+j, 2*n)]
    return poly([onto(v, rc) for v in V], F)
# ================================================================ letters, marks, rust
def marks(add):
    for i, (c, l) in enumerate(zip(NUMBER, lettering(NUMBER, None, 1150.))):
        n = f'letter_{i}_{c}'; COAT[n] = (.012, .012, .013); g = one(K._ext(K._face(*[K._poly([(4500, y, z) for y, z in q]) for q in l]), (700, 0, 0)) & K.tube(R+3, R-.5, 1300, -650)); add(n, 'paint_dark', g, [A(b, 0, 11150) for b in (207, 318, 87)], f'character {c} of the number of the machine, black, 1.15 m high, on three sides')
    bar = lambda w, h: arcbox(R-.5, R+2.5, -h/2, h/2, 0, math.degrees(w/R)); at0 = 41.
    for nm, a0 in (('landing', at0), ('upwind', 262.)):
        COAT[f'tide_bar_{nm}'] = COAT[f'tide_tick_{nm}'] = (.012, .012, .013); add(f'tide_bar_{nm}', 'paint_dark', bar(330, 60), [A(a0, 0, 1000*k) for k in range(-1, 14) if k not in (5,)], 'height scale: bar at every metre'); add(f'tide_tick_{nm}', 'paint_dark', bar(150, 40), [A(a0, 0, 1000*k+500) for k in range(-1, 13)], 'height scale: half metre')
        for d in '0123456789': COAT[f'tide_digit_{nm}_{d}'] = (.012, .012, .013); l = [W(a0+math.degrees((200+150*j+30)/R), R, 1000*k+190) for k in range(0, 14) for j, e in enumerate(str(k)) if e == d]; add(f'tide_digit_{nm}_{d}', 'paint_dark', glyph(d, 220, 3).moved(L(0, 0, -.5)), l, 'height scale: metres above the sea')
    # rust below things: thin irregular runs
    q = random.Random(12); runs = [one(skin([(y, -z) for y, z in run(i, q.uniform(26, 60), q.uniform(280, 1100))], R, .5)) for i in range(8)]; src = [(15*k+s*1.2, 12370) for k in range(24) for s in (-1, 1)]+[(15*k+s, ZP-335) for k in range(24) for s in (-1.1, 1.1)]+[(s*2.95+.6, z-92) for s in (1, -1) for z in (1650, 3750, 5850, 7350)]+[(s*11.5+t, z-292) for s in (1, -1) for z in (1500, 6000, 10175) for t in (-2, .4, 2.2)]+[(q.uniform(0, 360), ZF-24) for _ in range(46)]+[(LA+s*2.6, z-82) for z in (ZR+900, ZR+2700, ZR+4500) for s in (1, -1)]
    pl = {}
    for a, z in src:
        if q.random() < .8: pl.setdefault(q.randrange(8), []).append(A(a+q.uniform(-.5, .5), 0, z))
    for i, l in sorted(pl.items()): COAT[f'rust_run_{i+1}'] = [(.30, .13, .05), (.26, .11, .045), (.34, .17, .07), (.22, .10, .05)][i % 4]; add(f'rust_run_{i+1}', 'steel_bare', runs[i], l, 'rust that ran down from an edge or a bolt', 'half a millimetre thick')
def run(seed, w, h):
    q = random.Random(seed+70); n = 9; c = 0.; l, r = [], []
    for i in range(n+1): f = i/n; k = w/2*(1.15-f)**.8*(1+q.uniform(-.25, .25)); c += q.uniform(-5, 5); l.append((c-k, h*f)); r.append((c+k, h*f))
    return l+r[::-1]

# ================================================================ davit
DZ = 15220.; STOW = -97.
def davit(add):
    hs = lambda p, d, r: many(K.pipe(p, d, r), *[K.tube(.72*d, .5*d+.05, 1.9*d).moved(Plane(origin=Vector(*o), z_dir=Vector(*n)-Vector(*o)).location) for o, n in ((p[0], p[1]), (p[-1], p[-2]))])
    B = A(DAV_A); C = A(DAV_A, DAV_R); D = A(DAV_A, DAV_R, DZ)*L(rz=STOW); k = 'stay'; one_ = lambda n, m, s, w, h='', at=None: add(n, m, s, [B*l for l in at] if at else [B], w, h, cut=k)
    # the column under the crane, carried by the wall
    add('davit_column', Y, K.tube(254, 238, 2160, 12910), [C], 'column of the davit, goes through the platform', 'box bracket on the wall', cut=k); add('davit_column_foot', Y, K.rev([(0, 12890), (254, 12890), (254, 12909), (0, 12909)]), [C], 'closed foot of the column', cut=k)
    web = K.prism([(5024, 12450), (5024, 14060), (DAV_R-256, 14060), (DAV_R-256, 12960)], 16).moved(L(rx=90)); one_('davit_bracket_web', Y, web, 'side plate of the davit\'s bracket', 'fillet welds', [L(0, 140), L(0, -124)])
    ang = math.degrees(math.atan2(510, DAV_R-256-5024)); one_('davit_bracket_flange', Y, many(K.cube(5024, DAV_R-256, -170, 170, 14061, 14077), K.cube(0, math.hypot(DAV_R-256-5024, 510)-84, -170, 170, 0, 16).moved(L(5024, 0, 12432, 0, -ang))), 'top and bottom plate of the bracket'); one_('davit_bracket_pad', Y, arcbox(R-1, 5023, 12300, 14180, -2.7, 2.7), 'doubler plate under the bracket')
    add('davit_column_ring', Y, K.tube(320, 255, 14, 14078), [C, C*L(0, 0, -1140)], 'stiffener ring round the column', cut=k); add('davit_kick_ring', Y, K.tube(328, 323, 110, ZP-30), [C], 'ring round the opening in the grating', cut=k)
    top = 15100.; add('davit_column_flange', Y, ringplate(370, 238, 30, top-30, 16, 325, 22), [C], 'bolting flange on the column', cut=k); add('davit_flange_rib', Y, K.prism([(255, 0), (355, 0), (268, -190), (255, -190)], 12).moved(L(0, 6, 15070, 90)), [C*L(rz=22.5*i+11.25) for i in range(16)], 'rib under the flange', cut=k)
    # slewing bearing: the outer ring stands and carries the teeth, the inner one turns with the crane, 70 balls between them
    ri = K.bolt_circle(325, 16); zb_ = top+60; gro = lambda r, s_: [(r+s_*max(0., 10.3*math.cos(math.radians(t))-abs(282-r)), zb_+10.3*math.sin(math.radians(t))) for t in range(-80, 81, 16) if 10.3*math.cos(math.radians(t)) > abs(282-r)]
    AP = math.radians(11.25); RP = lambda r_: (r_*math.cos(AP), r_*math.sin(AP), zb_)          # way in for the balls: a hole below the teeth, half way between two bolts
    def outer(): g = K.rev([(365, top), (365, top+118), (283.5, top+118)]+gro(283.5, 1)[::-1]+[(283.5, top)]); g = one(g-[K.cyl(10.1, 70, top-9, l.position.X, l.position.Y) for l in ri]-K.rod(RP(275), RP(400), 10.4)-K.cyl(3, 63, top-1, *RP(345)[:2])); return one(g.fuse(K.tube(372, 350, 44, top+74), K.gear_ring(384, 96, 8, 44).moved(L(0, 0, top+74))))
    add('slew_ring_fixed', 'steel_machined', outer(), [C], 'standing ring of the slewing bearing with its teeth: the pinion walks round it', '16 M20 from below', cut=k)
    add('slew_ring_plug', 'steel_ground', one(K.rod(RP(282), RP(364.8), 10.35)-Solid.make_cylinder(283.5, 60, Plane(origin=(0, 0, zb_-30)))-Solid.make_torus(282, 10.3, Plane(origin=(0, 0, zb_)))-K.cyl(3, 63, top-1, *RP(345)[:2])), [C], 'plug of the hole through which the balls went in, its end ground as part of the race', 'pinned from below', cut=k); add('slew_ring_plug_pin', 'steel_machined', K.cyl(2.95, 60, top+.2, *RP(345)[:2]), [C], 'pin that keeps the plug; the flange of the column shuts it in', 'flange below it', cut=k)
    TB = [L(245*math.cos(math.radians(a)), 245*math.sin(math.radians(a)), 0) for a in (10, 25, 70, 110, 155, 170, 190, 205, 250, 290, 335, 350)]
    add('slew_ring_turning', 'steel_machined', one(K.rev([(215, top+4), (280.5, top+4)]+gro(280.5, -1)+[(280.5, top+121.9), (215, top+121.9)])-[K.cyl(10.1, 60, top+70, l.position.X, l.position.Y) for l in TB]), [D*L(0, 0, -120)*L(0, 0, -top)*L(0, 0, 0)], 'turning ring of the slewing bearing', 'balls; 12 M20 to the turntable', cut=k)
    add('slew_ball', 'steel_machined', Solid.make_sphere(10, Plane.XY), [C*L(rz=360*i/70)*L(282, 0, zb_) for i in range(70)], 'ball of the slewing bearing, 20 mm, 70 of them; plastic pieces between them are not drawn', cut=k)
    add('slew_seal', 'rubber', K.tube(283.3, 280.7, 6), [C*L(0, 0, z) for z in (top+111, top+6)], 'seal between the two rings, above and below the balls', cut=k); add('slew_bolt', 'zinc_flake', K.bolt(20, 90), [C*L(0, 0, top-30)*l*L(rx=180) for l in ri], 'M20 from below into the standing ring', cut=k)
    # crane, boom along x, z = 0 on the slewing ring
    b = lambda n, m, s, w, h='', at=None: add(n, m, s, [D*l for l in at] if at else [D], w, h, cut=k); BL = 'paint_white'
    b('davit_turntable', BL, one(K.tube(340, 60, 28, 2)-[K.cyl(11, 60, -10, l.position.X, l.position.Y) for l in TB]), 'turntable of the crane'); b('davit_turntable_bolt', 'zinc_flake', K.bolt(20, 60), 'M20 of the turntable into the turning ring', at=[l*L(0, 0, 30) for l in TB])
    b('davit_slew_drive', 'paint_dark', many(K.motor(130, 185).moved(L(-445, 0, 250, 0, -90)), K.gearbox(130, 150).moved(L(-445, 0, 249, 0, 90)), K.cyl(52.6, 141.3, -42, -445, 0)), 'slewing motor with its gear and pinion'); b('davit_slew_bracket', BL, one(K.cube(-560, -231, -100, 100, 84, 98)-K.cyl(56, 40, 70, -445, 0)), 'bracket of the slewing motor')
    ck = holed([(-230, 30), (210, 30), (230, 90), (150, 1130), (110, 1190), (20, 1190), (-30, 1130), (-230, 520)], [(65, 1100, 62), (165, 200, 42), (-120, 260, 90), (0, 560, 120)], 16)
    b('davit_cheek', BL, ck.moved(L(rx=90)), 'side plate of the crane\'s post', 'welded to the turntable', [L(0, 160), L(0, -144)]); b('davit_post_web', BL, many(K.cube(-229, -215, -143, 143, 62, 500), K.cube(-190, 120, -143, 143, 640, 654), K.cube(190, 204, -143, 143, 32, 130)), 'cross plates of the post')
    bo = [(-120, 1000), (300, 985), (1500, 1010), (2900, 1050), (2900, 1165), (300, 1215), (-120, 1190)]; bi = inset(bo, 9)
    b('davit_boom', BL, one(K.prism(bo, 180).moved(L(0, 90, 0, 90))-K.prism(bi, 162).moved(L(0, 81, 0, 90))-K.rod((65, -200, 1100), (65, 200, 1100), 31)), 'boom, welded box', 'pivot pin'); b('davit_boom_boss', BL, K.tube(58, 31, 50, 0).moved(L(rx=90)), 'boss of the pivot in the boom', at=[L(65, 141, 1100), L(65, -91, 1100)])
    b('davit_boom_pin', 'steel_machined', many(K.rod((65, -180, 1100), (65, 180, 1100), 30.5), K.cube(20, 110, 180, 188, 1080, 1120)), 'pivot pin with its keeper'); b('davit_boom_head', BL, K.prism([(2880, 1035), (3130, 1010), (3190, 1070), (3150, 1160), (2880, 1180)], 12).moved(L(0, 0, 0, 90)), 'cheek at the boom\'s head', at=[L(0, 103), L(0, -91)])
    shv = K.rev([(18, -20), (95, -20), (95, -14), (80, 0), (95, 14), (95, 20), (18, 20)]); b('davit_sheave', 'steel_machined', shv.moved(L(3085, 0, 1090, 90)), 'rope sheave at the head'); b('davit_sheave_pin', SS, K.rod((3085, -112, 1090), (3085, 112, 1090), 17.5), 'pin of the sheave'); b('davit_sheave_spacer', SS, K.tube(28, 18, 68, 21).moved(L(3085, 0, 1090, 90)), 'spacer beside the sheave', at=[L(), L(0, 110)])
    b('davit_cylinder', 'paint_dark', many(htube((190, 0, 250), (690, 0, 700), 100, 10), K.tube(38, 21, 60, -30).moved(L(165, 0, 200, 90)), K.cyl(50, 24).moved(seg((172, 0, 228), (690, 0, 700))[0])), 'hydraulic cylinder that lifts the boom'); b('davit_cylinder_gland', SS, K.tube(56, 29, 34).moved(seg((690, 0, 700), (1010, 0, 988))[0]), 'gland of the cylinder')
    b('davit_piston_rod', 'steel_ground', many(K.rod((690, 0, 700), (980, 0, 942), 28), K.tube(32, 19, 56, -28).moved(L(1010, 0, 968, 90))), 'piston rod with its eye'); b('davit_rod_eye', BL, holed([(940, 998), (1080, 1001), (1050, 940), (1010, 925), (970, 940)], [(1010, 968, 38)], 12).moved(L(rx=90)), 'eye plate under the boom', at=[L(0, 42), L(0, -30)]); b('davit_ram_pin', SS, K.rod((0, -190, 0), (0, 190, 0), 19), 'pin of the cylinder', at=[L(165, 0, 200)]); b('davit_rod_pin', SS, K.rod((1010, -56, 968), (1010, 56, 968), 18.5), 'pin at the piston rod')
    b('davit_hose', 'hose_black', hs([(330, 60, 460), (330, 130, 520), (120, 135, 620), (-60, 120, 420), (-150, 100, 240)], 17, 90), 'pressure hose of the cylinder'); b('davit_hose_return', 'hose_black', hs([(600, -60, 690), (600, -128, 760), (300, -132, 700), (20, -128, 520), (-170, -60, 230)], 17, 90), 'return hose')
    # winch behind the post
    wx, wz = -400., 700.; b('davit_winch_frame', BL, many(K.cube(-640, -231, -190, -178, 480, 880), K.cube(-640, -231, 178, 190, 480, 880), K.cube(-640, -231, -177, 177, 470, 479)), 'frame of the winch', 'bolted to the post'); b('davit_winch_drum', GA, K.rev([(20, -160), (150, -160), (150, -150), (85, -150), (85, 150), (150, 150), (150, 160), (20, 160)]).moved(L(wx, 0, wz, 90)), 'winch drum'); b('davit_winch_shaft', 'steel_machined', K.rod((wx, -230, wz), (wx, 190, wz), 19.5), 'shaft of the winch')
    b('davit_rope_turn', SS, Solid.make_torus(91, 5), 'turn of rope on the drum', at=[L(wx, -140+10.4*i, wz, 90, 0, 0) for i in range(27)]); b('davit_winch_gear', 'paint_dark', K.gearbox(170, 190).moved(L(wx, 191, wz, 0, 0, 90)), 'gear of the winch'); b('davit_winch_motor', 'paint_dark', many(*K.motor(140, 230).solids()[1:]).moved(L(wx, 384, wz, 0, 0, 90)), 'motor of the winch, with brake')
    b('davit_drip_tray', SS, many(K.cube(-660, -240, -200, 200, 440, 442), K.cube(-660, -658, -200, 200, 442, 468), K.cube(-242, -240, -200, 200, 442, 468), K.cube(-658, -242, -200, -198, 442, 468), K.cube(-658, -242, 198, 200, 442, 468)), 'drip tray under the winch')
    hk = 420.; b('davit_rope', SS, K.cable([(wx+30, 0, wz+91), (-200, 0, 1190), (-90, 0, 1262), (700, 0, 1261), (1700, 0, 1242), (3085, 0, 1181)], 10), 'rope from the drum over the boom'); b('davit_rope_fall', SS, K.cyl(5, 1090-hk, hk, 3170, 0), 'rope down to the hook'); b('davit_rope_roller', 'plastic_black', K.rev([(8, -30), (26, -30), (20, 0), (26, 30), (8, 30)]).moved(L(rx=90)), 'guide roller for the rope', at=[L(x, 0, z) for x, z in ((700, 1235), (1700, 1216))])
    b('davit_hook_ball', 'label_yellow', K.rev([(6, 420), (40, 415), (75, 370), (85, 320), (70, 270), (35, 240), (6, 240)]).moved(L(3170)), 'weight over the hook: keeps the rope taut'); hkp = [(3170, 0, 239), (3170, 0, 170), (3120, 0, 120), (3115, 0, 60), (3170, 0, 20), (3230, 0, 55), (3235, 0, 100)]; b('davit_hook', 'paint_red', many(K.pipe(hkp, 26, 38), K.rod((3160, 0, 165), (3228, 0, 108), 4)), 'swivel hook with safety latch')
    b('davit_tie_strap', 'webbing', K.cable([(3165, 0, 9.4), (2900, 40, -200), (2700, 260, -340)], 14), 'strap that holds the hook in rest'); b('davit_limit_switch', 'plastic_grey', many(K.cube(2960, 3030, 105, 150, 1060, 1110), K.rod((3030, 125, 1085), (3120, 125, 1030), 4)), 'end switch: stops the hook under the head')
    for n, t_, x, h in (('load', 'MAX 1t', 1500, 95), ('reach', '3.2 M', 2560, 60)): COAT[f'davit_text_{n}'] = (.02, .02, .022); b(f'davit_text_{n}', 'label', word(t_, h, 1.), 'safe load on the boom, assumed 1 t at 3.2 m', at=[L(x, -90.1, 1107, 90), L(x, 90.1, 1107)*L(rz=180)*L(rx=90)])
    b('davit_data_plate', 'aluminium', K.data_plate(160, 100), 'data plate', at=[L(20, -160.2, 800, 90)]); b('davit_cable', 'cable_black', K.cable([(3000, 130, 1056), (2700, 112, 1000), (1500, 104, 962), (600, 98, 940), (240, 110, 900), (-150, 128, 800), (-203, 130, 660), (-203, 130, 440)], 13), 'cable to the end switch'); b('davit_cable_tie', 'plastic_black', K.cable_tie(15), 'cable tie', at=[L(x, 101+(x-600)*.0066, 940+(x-600)*.0245) for x in (700, 1000, 1300, 1600, 1900, 2200, 2500)])
    # controls on the column
    b('davit_control_box', 'plastic_grey', K.junction_box(300, 420, 170), 'control box', 'on the column', at=[L(-254, 0, -505, 0, -90, 0)]); b('davit_gland', 'plastic_black', K.gland(16), 'cable gland', at=[L(-330, y, -655, 180) for y in (-120, -40, 40, 120)]); b('davit_stop', 'plastic_red', K.stop_button(), 'emergency stop', at=[L(-425.5, 60, -475, 0, -90, 0)])
    b('davit_feed_cable', 'cable_black', K.cable([(-330, y, -604), (-330, y, -720-20*i), (-300, 100+30*i, -770), (-262, 130+20*i, -830)], 14), 'feed cable') if False else b('davit_feed_cable', 'cable_black', many(*[K.cable([(-330, y, -679), (-318, y*.95, -715), (-285, y*.8, -745), (-275, y*.75, -838)], 14) for i, y in enumerate((-120, -40, 40, 120))]), 'feed cables')
    b('davit_pendant', 'label_yellow', many(K.prism(K._rr(70, 220, 20), 55), *[K.cyl(13, 12, 55, 0, y) for y in (-60, -20, 20)]), 'hanging push-button box', at=[L(-425.5, -120, -545, 0, -90, 0)*L(rz=90)]); b('davit_power_pack', 'paint_dark', many(K.prism(K._rr(270, 220, 14), 190, 32).moved(L(-60, 0)), K.rev([(0, 222), (60, 222), (60, 380), (50, 395), (0, 395)]).moved(L(-60)), K.cyl(22, 30, 222, 30, 50)), 'hydraulic power pack inside the post')
    # rest for the boom
    g = D*L(2250, 0, 0); q = (g.position.X, g.position.Y); rl = L(*q, 0)*L(rz=DAV_A+STOW); u = DZ+1031-60
    add('boom_rest_post', Y, many(htube((0, 0, ZP+16), (0, 0, u-16), 114.3, 8), K.cube(-130, 130, -130, 130, ZP+1, ZP+15), *[K.prism([(58, 0), (125, 0), (58, 150)], 10).moved(L(0, 5, ZP+15.5, 90)).moved(L(rz=a)) for a in (45, 135, 225, 315)]), [rl], 'post on which the boom rests', 'four bolts', cut=k)
    add('boom_rest_cradle', Y, many(K.cube(-70, 70, -140, 140, u-15, u), one(K.cube(-70, 70, -140, -126, u, u+150)-K.rod((0, -160, u+110), (0, -100, u+110), 11.6)), K.cube(-70, 70, 126, 140, u, u+150)), [rl], 'cradle of the boom rest', cut=k); add('boom_rest_pad', 'rubber', K.cube(-65, 65, -92, 92, u+1, u+58), [rl], 'rubber under the boom', cut=k); add('boom_rest_pin', SS, many(K.rod((0, -190, u+110), (0, -95, u+110), 11), Solid.make_torus(28, 5, Plane(origin=(0, -222, u+110), z_dir=(1, 0, 0)))), [rl], 'lock pin of the boom', cut=k); rb = [rl*L(x, y, ZP+15) for x in (-100, 100) for y in (-100, 100)]; add('boom_rest_bolt', 'zinc_flake', K.bolt(16, 76), rb, 'M16 of the rest, through the grating', cut=k); add('boom_rest_nut', 'zinc_flake', K.nut(16), [l*L(0, 0, -58.2, 180) for l in rb], 'nut of the rest', cut=k); add('boom_rest_plate', GA, holed(rect(-130, 130, -130, 130), [(100*i, 100*j, 17) for i in (1, -1) for j in (1, -1)], 12.9), [rl*L(0, 0, ZP-43)], 'plate under the grating that the rest is bolted to', cut=k)
# ================================================================ lights, horn, boards, conduits, loads
def aids(add):
    k = 'stay'; zr = ZP; rl = 7405.; BK = (.012, .012, .013)
    AN = (195., 333., 97.5); at = [A(a, rl, zr) for a in AN]; m = lambda n, mt, s, w, l=at, h='', fill=1.: add(n, mt, s, l, w, h, cut=k, fill=fill)
    m('lantern_post', Y, many(K.tube(57, 51, 1500, 14), K.tube(110, 57.2, 13, 1), *[K.prism([(57, 0), (104, 0), (57, 90)], 8).moved(L(0, 4, 14, 90)).moved(L(rz=a)) for a in (0, 90, 180, 270)]), 'post of the navigation light', h='four bolts'); lb = [l*c for l in at for c in K.bolt_circle(84, 4, 14, 45)]; m('lantern_post_bolt', 'zinc_flake', K.bolt(16, 75), 'M16 of the post, through the grating', lb); m('lantern_post_nut', 'zinc_flake', K.nut(16), 'nut of the post', [l*L(0, 0, -57.3, 180) for l in lb]); m('lantern_post_plate', GA, holed(rect(-110, 110, -110, 110), [(59.4*i, 59.4*j, 17) for i in (1, -1) for j in (1, -1)], 12.9), 'plate under the grating that the post is bolted to', [l*L(0, 0, -43) for l in at[1:]])
    m('lantern_table', Y, K.cyl(150, 10, 1515), 'table of the lantern'); m('lantern_body', 'plastic_grey', K.rev([(0, 1526), (105, 1526), (105, 1590), (88, 1600), (0, 1600)]), 'body with battery and flasher'); m('lantern_lens', 'glass', K.rev([(0, 1601)]+[p for i in range(7) for p in ((84+6*(1-abs(i-3)/3.5), 1604+i*22), (92+8*(1-abs(i-3)/3.5), 1620+i*22))]+[(0, 1760)]), 'ribbed lens, seen all round')
    COAT['lantern_cap'] = (.85, .55, .03); m('lantern_cap', 'label_yellow', K.rev([(0, 1761), (104, 1761), (100, 1790), (60, 1822), (0, 1832)]), 'cap of the lantern, yellow light'); m('lantern_spike', SS, K.rev([(0, 0), (2, 0), (1.6, 120), (0, 128)]), 'spike against birds', [l*L(0, 0, 1822.5)*L(rz=60*i)*L(55, 0, 0, 0, 14) for l in at for i in range(6)])
    m('lantern_cage', GA, many(*[K.pipe([(140, 0, 1526), (140, 0, 1880), (20, 0, 1950)], 10, 40).moved(L(rz=60*i+30)) for i in range(6)], *[Solid.make_torus(151, 5, Plane(origin=(0, 0, z))) for z in (1640, 1780)], K.cyl(30, 10, 1946)), 'cage round the lantern'); m('lantern_cable', 'cable_black', K.cable([(60, -40, 1514), (110, -50, 1440), (63, -26, 1300), (63, -26, 300), (62, -28, 40)], 14), 'cable of the lantern')
    m('lantern_box', 'plastic_grey', K.junction_box(240, 320, 150), 'battery box of the light', [l*L(-57, 0, 760, 0, -90, 0)*L(rz=90) for l in at])
    # fog horn
    fh = [A(219, rl, zr)]; m('fog_post', Y, many(K.tube(70, 63, 1650, 14), K.tube(130, 70.2, 13, 1), K.cube(-190, 190, -190, 190, 1665, 1677)), 'post of the fog signal', fh); hn = K.rev([(20, 0), (62, 0), (62, 90), (45, 100), (42, 180), (60, 260), (110, 330), (190, 380), (190, 388), (104, 338), (52, 266), (34, 182), (20, 100)]); m('fog_horn', 'plastic_red', hn, 'horn of the fog signal', [fh[0]*L(163.2, y, 1880, 0, 90, 0)*L(rx=t) for y, t in ((-200, 12), (200, -12))]); m('fog_driver', 'paint_dark', many(K.prism(K._rr(300, 500, 20), 380).moved(L(0, 0, 1678)), K.cube(-80, 150, -260, 260, 2060, 2070)), 'driver box of the fog signal', fh)
    m('fog_detector', 'paint_white', many(K.rod((0, -260, 2230), (0, 260, 2230), 24), K.cyl(20, 140, 2071), *[K.rev([(23, 0), (62, 0), (62, 150), (55, 150), (55, 8), (23, 8)]).moved(L(0, y, 2230, 90 if y < 0 else -90)*L(0, 0, -40)) for y in (-250, 250)]), 'visibility sensor that starts the horn', fh)
    # boards on the rail: yellow letters on black
    ab = (203., 351., 111.); h = 640; COAT['name_board'] = BK; m('name_board', 'label', K.prism(K._rr(2150, h, 40), 4), 'name board on the rail', [W(a, 7587.2, ZP+680) for a in ab], 'four clamps'); m('name_board_rib', GA, K.channel(2100, 40, 14, 3).moved(L(-1050)).moved(L(rx=90)), 'stiffener behind the board', [W(a, 7573.1, ZP+680+y) for a in ab for y in (-220, 220)])
    for i, (c, l) in enumerate(zip(NUMBER, lettering(NUMBER, None, 430.))): COAT[f'board_letter_{i}_{c}'] = (.92, .62, .03); m(f'board_letter_{i}_{c}', 'label_yellow', K._ext(K._face(*[K._poly([(x, y, 0) for x, y in q]) for q in l]), (0, 0, 1.5)), f'character {c} of the number on the name board', [W(a, 7591.3, ZP+680) for a in ab])
    # the board is held on the posts of the rail by U-bolts through its stiffeners
    ub = [(a, (W(a, 7573.1, ZP+680).inverse()*A(7.5*q, 7548., ZP+680)).position) for a in ab for q in range(48) if abs((7.5*q-a+180) % 360-180) < 9]; ub = [(a, p) for a, p in ub if abs(p.X) < 1005]
    m('name_board_ubolt', SS, [K.pipe([(p.X-28.5, y, 12), (p.X-28.5, y, p.Z-28.5), (p.X+28.5, y, p.Z-28.5), (p.X+28.5, y, 12)], 8, 28.4).moved(W(a, 7573.1, ZP+680)) for a, p in ub for y in (-220, 220)], 'U-bolt M8 round a post of the rail', None); m('name_board_ubolt_nut', SS, K.nut(8), 'nut of the U-bolt', [W(a, 7576.2, ZP+680)*L(p.X+e*28.5, y) for a, p in ub for y in (-220, 220) for e in (1, -1)])
    m('name_board_saddle', 'plastic_black', [one(K.cube(p.X-23, p.X+23, y-18, y+18, p.Z, -.1)-K.rod((p.X, y-50, p.Z), (p.X, y+50, p.Z), 24.25)).moved(W(a, 7573.1, ZP+680)) for a, p in ub for y in (-220, 220)], 'block between post and stiffener', None)
    xs_ = {a: [x for x in range(-1010, 1011, 10) if all(abs(x-p.X) > 70 for b_, p in ub if b_ == a)] for a in ab}; nb = [W(a, 7591.2, ZP+680)*L(x, y) for a in ab for x in (xs_[a][0], min(xs_[a], key=lambda x: abs(x+400)), min(xs_[a], key=lambda x: abs(x-400)), xs_[a][-1]) for y in (-220, 220)]; m('name_board_bolt', SS, K.bolt(10, 30), 'bolt of the board on its stiffeners', nb); m('name_board_nut', SS, K.nut(10), 'nut of the board', [l*L(0, 0, -18.3, 180) for l in nb]); m('reflector', 'label', K.cube(-1000, 1000, -14, 14, 0, .8), 'reflective tape', [W(a, 7591.3, ZP+680)*L(0, y) for a in ab for y in (-295, 295)])
    # flood lamps
    lp = [A(26.25+45*i, 7425, ZP) for i in range(8)]; m('flood_post', GA, K.pipe([(0, 0, 2), (0, 0, 2380), (-245, 0, 2522)], 60, 160), 'lamp post', lp); m('flood_foot', GA, many(one(K.tube(90, 30.2, 10, .5)-[K.cyl(6.2, 40, -9, 60*s_) for s_ in (1, -1)]), K.bolt(12, 10).moved(L(60, 0, 10.5)), K.bolt(12, 10).moved(L(-60, 0, 10.5))), 'foot of the lamp post', lp); m('flood_lamp', 'plastic_grey', many(K.prism(K._rr(420, 190, 30), 46), *[K.cube(-180+36*i, -174+36*i, -80, 80, 46, 66) for i in range(11)]), 'lamp over the walkway', [l*L(-467.2, 0, 2470, 0, -8) for l in lp]); m('flood_lens', 'led', K.prism(K._rr(380, 150, 20), 8), 'lens of the lamp', [l*L(-467.2, 0, 2470, 0, -8)*L(0, 0, -8.5) for l in lp])
    # conduits under the platform
    grp = ((200.6, 5), (339.4, 4), (302.5, 4)); cd = K.pipe([(5001, 0, ZP-470), (5400, 0, ZP-470), (5700, 0, ZP-300), (7480, 0, ZP-300), (7480, 0, ZP-420)], 33.7, 130); m('conduit', GA, cd, 'steel conduit under the platform: cables of lights, horn and davit', [A(b)*L(0, 58*i) for b, n in grp for i in range(n)]); m('conduit_gland', 'brass', K.gland(26), 'gland at the end of a conduit', [A(b)*L(7480, 58*i, ZP-420, 180) for b, n in grp for i in range(n)])
    m('conduit_rail', GA, K.channel(330, 41, 21, 2.5), 'rail that carries the conduits', [A(b)*L(r, -58, ZP-276, 0, 0, 90)*L(rx=90) for b, n in grp for r in (5900, 6480, 7100)]); m('conduit_clip', GA, K.saddle(33.7, 1), 'clamp of a conduit', [A(b)*L(r+(12.6 if i % 2 else -12.6), 58*i, ZP-300, 180) for b, n in grp for i in range(n) for r in (5900, 6480, 7100)])
    m('cable_loop', 'cable_black', K.cable([(7480, 0, ZP-440), (7470, 20, ZP-700), (7380, 180, ZP-800), (7350, 330, ZP-560), (7400, 360, ZP-270)], 21), 'cable that leaves a conduit and goes up through the grating', [A(b)*L(0, 58*i) for b, n in grp for i in range(0, n, 2)])
    # laydown area
    tp = outline(5075, XM-40, g=30); pads = [A(a, 0, ZP) for a in (262.5, 277.5)]; m('laydown_plate', GA, K.prism(tp, 8, 7), 'tread plate over the grating: loads are set down here', pads, 'countersunk screws')
    stud = many(*[K.prism([(-15, 0), (0, -5), (15, 0), (0, 5)], 1.6).moved(L(x, y, 15, rz=45 if (i+j) % 2 else -45)) for i, x in enumerate(range(5160, 6120, 80)) for j, y in enumerate(range(-520, 521, 80))]); m('laydown_tread', GA, stud, 'raised studs of the tread plate', pads); m('laydown_edge', 'label_yellow', many(K.cube(5080, 5130, -590, 590, 15.2, 15.9), K.cube(XM-100, XM-50, -720, 720, 15.2, 15.9)), 'yellow border of the laydown area', pads)
    m('laydown_timber', 'oak', K.prism(K._rr(1100, 95, 5), 95), 'timber the load stands on', [A(262.5, 5500, ZP+17)*L(rz=90), A(262.5, 5890, ZP+17)*L(rz=87), A(277.5, 5580, ZP+17)*L(rz=92), A(277.5, 6000, ZP+17)*L(rz=90)])
    lx = [A(262.5, 5695, ZP+13)*L(rz=90)]; cr = many(K.cube(-480, 480, -330, 330, 100, 112), *[K.cube(x, x+10, -330, 330, 113, 700) for x in (-480, 470)], *[K.cube(-469, 469, y, y+10, 113, 700) for y in (-330, 320)], *[K.cube(x, x+45, y, y+20, 113, 700) for x in (-460, -20, 415) for y in (-351, 331)]); COAT['load_crate'] = (.12, .16, .19); m('load_crate', 'paint_dark', cr, 'transport box with tools, set down by the davit', lx); m('load_crate_lid', 'aluminium', many(K.prism(K._rr(1000, 720, 20), 26).moved(L(0, 0, 701)), K.handle(180).moved(L(-250, 0, 727)), K.handle(180).moved(L(250, 0, 727))), 'lid of the box', lx)
    m('load_sling', 'webbing', many(*[K.cable([(sx*470, sy*320, 736), (sx*300, sy*200, 750), (sx*60, sy*20, 742+14*(sx+1)+7*(sy+1))], 14) for sx in (1, -1) for sy in (1, -1)]), 'slings left on the box', lx); m('load_sign', 'label', K.prism(K._rr(620, 420, 20), 3), 'load sign of the laydown area, 2 t assumed', [A(270, 7518, ZP+700)*L(ry=-90)*L(rz=-90)]); COAT['load_sign_text'] = (.55, .02, .02); m('load_sign_text', 'plastic_red', word('MAX 2t', 110, 1.), 'text of the load sign', [A(270, 7514.8, ZP+700)*L(ry=-90)*L(rz=-90)])
    # what stands about: power box, life ring, extinguisher, ropes
    pb = [A(64, 5760, ZP+2)]; m('power_box', 'paint_white', many(K.cube(-380, 380, -600, 600, 110, 1450), *[K.cube(-380, 380, y-50, y+50, 0, 109) for y in (-450, 450)], K.prism([(-420, 1451), (420, 1451), (420, 1466), (0, 1500), (-420, 1466)], 1280).moved(L(0, 640, 0, 90))), 'socket box for a generator set, used while the machine has no grid', pb, fill=.15)      # 3 mm sheet, transformer and switches inside: 1.5 t instead of a 10 t block
    m('power_box_door', 'paint_white', K.door(560, 1240), 'door of the power box', [pb[0]*L(381, y, 780)*WALL for y in (-290, 290)]); m('power_box_hinge', SS, K.hinge(90), 'hinge', [pb[0]*L(406, s*565, 780+z)*WALL for s in (1, -1) for z in (-450, 0, 450)]); m('power_box_latch', SS, K.latch(), 'latch', [pb[0]*L(406, s*60, 760)*WALL for s in (1, -1)]); m('power_box_louvre', 'paint_white', K.louvre(360, 200, 7), 'louvre', [pb[0]*L(406, s*300, 1230)*WALL for s in (1, -1)]); m('power_box_sign', 'label_yellow', K.prism([(-60, -50), (60, -50), (0, 54)], 1), 'warning sign', [pb[0]*L(406.2, s*300, 950)*WALL for s in (1, -1)])
    m('power_box_lashing', 'webbing', K.pipe([(-430, 0, 3), (-430, 0, 1484), (0, 0, 1518), (430, 0, 1484), (430, 0, 3)], 16, 22), 'lashing over the box', [pb[0]*L(0, y) for y in (-580, 580)])
    rg = [W(a, 7463, ZP+640)*L(rx=180) for a in (30, 150, 243.75)]; m('life_ring', 'webbing', Solid.make_torus(310, 58), 'life ring', rg, 'bracket on the rail'); m('life_ring_band', 'label', one(arcrod(310, 0, 122, -6.5, 6.5, 24)-arcrod(310, 0, 117.6, -7, 7, 24)), 'reflective band on the ring', [r*L(rz=90*i) for r in rg for i in range(4)])
    m('life_ring_rope', 'rope', many(*[K.cable([((375+55*math.sin(math.pi*u/8))*math.cos(t+1.5*u/8), (375+55*math.sin(math.pi*u/8))*math.sin(t+1.5*u/8), 0) for u in range(9)], 9) for t in np.linspace(.03, 6.28+.03, 5)[:-1]]), 'grab line', rg)
    ex = [A(a, R+105, zr) for a in (45, 160, 236)]; m('extinguisher', 'paint_red', K.rev([(0, 420), (70, 420), (75, 430), (75, 880), (60, 930), (24, 950), (24, 975), (0, 975)]), 'fire extinguisher', ex); m('extinguisher_head', 'plastic_black', many(K.cube(-16, 16, -20, 20, 976, 1010), K.cube(-60, 40, -9, 9, 1011, 1022), K.pipe([(0, 21, 990), (0, 60, 985), (0, 95, 900), (0, 88, 560)], 16, 40)), 'valve and hose', ex); m('extinguisher_bracket', GA, many(K.tube(78, 75.2, 40, 560), K.tube(78, 75.2, 40, 800), K.cube(-104, -78.2, -25, 25, 540, 860)), 'bracket on the wall', ex)
    m('rope_coil', 'rope', many(*[Solid.make_torus(190+(i % 2)*6, 9, Plane(origin=(0, 0, 9.4+i*17.1))) for i in range(8)]), 'coil of rope', [A(150, 5900, ZP), A(82, 6700, ZP)])
    # lifting trunnions and D rings on the wall, vents, drains, coupons
    tn = [A(a, 0, 13350) for a in (37.5, 157.5, 203.5, 336.5)]; m('trunnion', Y, many(htube((5021, 0, 0), (5330, 0, 0), 355.6, 25), arcbox(R-1, 5020, -330, 330, -3.8, 3.8), K.tube(230, 178.2, 22).moved(L(5308, 0, 0, 0, 90))), 'trunnion on which the piece was lifted', tn, 'welded pad'); m('trunnion_rib', Y, many(*[K.prism([(5021, 180), (5021, 300), (5290, 180)], 16).moved(L(0, 8, 0, 90)).moved(L(rx=a)) for a in (0, 180)]), 'rib of the trunnion', tn); m('trunnion_keeper', Y, K.cyl(228, 14).moved(L(5331, 0, 0, 0, 90)), 'closing plate of the trunnion', tn)
    dr = [A(a, 0, z) for a in (20, 50, 130, 160, 200, 250, 280, 310, 340) for z in (3900, 6400)]; m('d_ring', Y, many(arcbox(R-1, 5016, -90, 90, -1.1, 1.1), K.pipe([(5012, -60, 0), (5090, -60, 0), (5090, 60, 0), (5012, 60, 0)], 22, 45)), 'eye for rope access and for tying up', dr)
    vt = [A(a, 0, 13800) for a in (75, 165, 255, 345)]; m('air_vent', Y, many(K.pipe([(4957, 0, 0), (5190, 0, 0), (5190, 0, -190)], 168, 120, 6), arcbox(R-1, 5010, -160, 160, -1.8, 1.8)), 'air vent, turned down against spray', vt); m('drain_nozzle', SS, htube((5001, 0, 0), (5070, 0, -20), 60, 4), 'drain nozzle', [A(a, 0, 9240) for a in (40, 130, 200, 310)])
    m('corrosion_coupon', 'steel_machined', many(K.cube(5025, 5031, -40, 40, 60, 210), K.cube(5025, 5031, -40, 40, -210, -60), K.cube(5000.5, 5024.5, -8, 8, -240, 240)), 'coupons: weighed every few years to see how fast steel rusts here', [A(a, 0, 3300) for a in (150, 168, 262)])

# ================================================================ inside: three decks
RW = 4950.; XJ, YJ = XT, YT; ZD3 = 13600.; BX = (-3500., -2100., -700., 700., 2100., 3500.); IL, IR = 290., 4480.
def circ(r, n=96): return [(r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n)) for i in range(n)]
def strips(r, holes, t, gap=2.):
    xs = (-r-9,)+BX+(r+9,); o = []
    for a, b in zip(xs, xs[1:]): o.append(holed(clip(circ(r), (a+gap, b-gap, -9e3, 9e3)), [h for h in holes if a < (h[0] if not isinstance(h[0], (tuple, list)) else sum(p[0] for p in h)/len(h)) < b], t))
    return o
def upright(p, x, z): return Plane(origin=p, x_dir=x, z_dir=z).location
def decks(add):
    k = 'stay'; q_ = lambda x, y: tuple((A(IL)*L(x, y)).position)[:2]; lo = [q_(3960, -330), q_(4700, -330), q_(4700, 330), q_(3960, 330)]; ln = lambda x, r: 2*math.sqrt(r*r-x*x)
    # deck 1: air-tight, hung from the flange of the pile
    man = rect(-400, 400, 1300, 2100); add('airtight_deck_plate', PR, many(*strips(4560, [man]+[(s*XJ, YJ, 440) for s in (1, -1)], 12)), [L(0, 0, ZD1-12)], 'plate of the air-tight deck: below it the pile keeps its own stale air, and rust starves', 'welded seams on the beams', cut=k)
    add('deck_beam', PR, many(*[K.ibeam(ln(abs(x)+75, 4490), 260, 150, 8, 12).moved(L(x, -ln(abs(x)+75, 4490)/2, ZD1-12.5-130, 0, 0, 90)) for x in BX]), what='beam under the air-tight deck', held='ring channel', cut=k)
    add('deck_ring', PR, arc([(4500, ZD1-280), (4556, ZD1-280), (4556, ZD1-12.5), (4500, ZD1-12.5), (4500, ZD1-22), (4546, ZD1-22), (4546, ZD1-270), (4500, ZD1-270)], -7.45, 7.45), [A(a) for a in SEC], 'ring channel round the deck', cut=k)
    add('deck_hanger', GA, many(K.cube(4602, 4616, -45, 45, ZD1-270, 4990), K.cube(4556.5, 4601.5, -45, 45, ZD1-260, ZD1-60)), [A(a) for a in SEC], 'hanger: the deck hangs on the flange, nothing is welded to the driven pile', 'M20'); add('hanger_pad', GA, K.cube(4616.5, 4630, -50, 50, 4850, 4980), [A(a) for a in SEC], 'packing between hanger and flange')
    add('hanger_bolt', 'zinc_flake', K.bolt(20, 50), [A(a, 4602, z)*L(0, y, 0, 0, -90) for a in SEC for z, y in ((4880, -22), (4880, 22), (4950, 0))], 'M20 of the hanger')
    add('deck_seal', 'rubber', K.rev([(4470, ZD1+1), (4590, ZD1+1), (4700, ZD1+60), (4810, ZD1+60), (R-wt(ZD1)-1.5, ZD1+20), (R-wt(ZD1)-1.5, ZD1+32), (4812, ZD1+70), (4694, ZD1+70), (4586, ZD1+10), (4470, ZD1+10)]), what='rubber skirt that closes the gap to the pile wall', held='clamp bar', cut='box')
    add('deck_seal_bar', SS, arcbox(4480, 4540, ZD1+10.5, ZD1+18, -7.4, 7.4), [A(a) for a in SEC], 'clamp bar on the skirt', cut=k); add('deck_seal_bolt', SS, K.bolt(12, 40), [A(3.75*i+1.8, 4510, ZD1+18) for i in range(96)], 'M12 of the clamp bar', cut=k)
    M_ = L(0, 1700, ZD1); add('manhole_frame', PR, one(K.prism(K._rr(900, 900, 60), 90)-K.prism(K._rr(780, 780, 40), 200, -50)), [M_*L(0, 0, .5)], 'raised frame of the manhole', cut=k); add('manhole_lid', PR, many(K.prism(K._rr(930, 930, 60), 14, 100), *[K.cube(-400, 400, y-5, y+5, 114, 150) for y in (-150, 150)]), [M_], 'lid of the manhole with ribs', cut=k); add('manhole_seal', 'rubber', one(K.prism(K._rr(890, 890, 55), 8.6, 91)-K.prism(K._rr(820, 820, 45), 60, 60)), [M_], 'seal of the lid', cut=k)
    add('manhole_dog', SS, many(K.cyl(9, 60, 116), K.cube(-60, 60, -7, 7, 150, 164), K.nut(18).moved(L(0, 0, 164))), [M_*L(rz=45*i)*L(430 if i % 2 == 0 else 510, 0) for i in range(8)], 'wing screw that presses the lid down', cut=k); add('manhole_hinge', SS, K.hinge(110), [L(x, 2160, ZD1+115, 0, 0, 90) for x in (-250, 250)], 'hinge of the lid', cut=k); add('manhole_handle', 'label_yellow', K.handle(200), [L(0, 1700, ZD1+114.5)], 'handle', cut=k)
    # deck 2
    zb = ZD2; slot = [rect(s*XJ-330, s*XJ+330, -2300, -1960) for s in (1, -1)]; go = rect(-560, 560, 2050, 3250); hat = [rect(s*XJ-250, s*XJ+250, YJ-250, YJ+250) for s in (1, -1)]; add('deck2_plate', GA, many(*strips(4900, [lo, go]+slot+hat, 8)), [L(0, 0, zb-8)], 'floor plates of the working deck', 'countersunk screws', cut='box')
    HV = (700., 2100.); bw = lambda x: 120 if abs(x) in HV else 75; bl = lambda x: ln(abs(x)+bw(x), 4874)
    add('deck2_beam', PR, many(*[K.ibeam(bl(x), 240, 150, 7, 11).moved(L(x, -bl(x)/2, zb-8.5-120, 0, 0, 90)) for x in BX if abs(x) not in HV]), what='beam of the working deck, I 240', held='seats on the wall', cut=k)
    add('deck2_beam_heavy', PR, many(*[K.ibeam(bl(x), 240, 240, 10, 17).moved(L(x, -bl(x)/2, zb-8.5-120, 0, 0, 90)) for x in BX if abs(x) in HV]), what='beam HEB 240 of the working deck: carries the pulling frame for the sea cables', held='seats on the wall', cut=k)
    cr = [(x, y) for y in (-3300, -1800, 1800, 3420) for x in (-2822.5, -1400, 0, 1400, 2822.5) if math.hypot(abs(x)+640, y) < 4850]
    for nm, l_, big in (('deck2_cross', 1156, 0), ('deck2_cross_outer', 1201, 1)): add(nm, PR, K.channel(l_, 140, 60, 7).moved(L(-l_/2, 0, 0)), [L(x, y, zb-80) for x, y in cr if (abs(x) > 2000) == bool(big)], 'cross member between the beams', cut=k)
    sa = [(math.degrees(math.atan2(s*bl(x)/2, x)), abs(x) in HV) for x in BX for s in (1, -1)]
    for nm, w, big in (('deck2_seat', 90, False), ('deck2_seat_wide', 125, True)): add(nm, PR, many(arcbox(4930, RW, zb-480, zb-92, -1.9, 1.9), K.cube(4780, 4929, -w, w, zb-270, zb-249.5), K.prism([(4929, zb-271), (4790, zb-271), (4915, zb-460), (4929, zb-460)], 12).moved(L(0, 6, 0, 90))), [A(a) for a, h in sa if h == big], 'seat of a beam on the wall', 'fillet weld')
    # two hatches over the cable tubes, for the pulling frame: lids level with the floor and locked shut
    J2 = [L(s*XJ, YJ, zb) for s in (1, -1)]; tr = one(K.ibeam(1156, 240, 106, 8.7, 13).moved(L(-578, 0, -128.5))+[K.cube(*sorted((e*577, e*693)), -4.3, 4.3, -230, -27) for e in (1, -1)]); add('deck2_trimmer', PR, tr, [L(s*1400, YJ+y, zb) for s in (1, -1) for y in (285, -285)], 'beam I 240 beside a hatch: carries the cut edge of the floor and the lid', 'web welded to the webs of the deck beams', cut=k)
    lk_ = [(x, e*216, 180 if e < 0 else 0) for x in (-120, 120) for e in (1, -1)]; lid = one(K.cube(-247, 247, -247, 247, -8, 0)+[K.cube(-225, 225, y-4, y+4, -48, -7) for y in (-120, 0, 120)]-[K.cyl(10.6, 40, -20, x, y) for x, y, _ in lk_]-[K.prism(K._rr(110, 30, 14), 30, -20).moved(L(x, 0)) for x in (-170, 170)]); add('deck2_hatch_lid', 'aluminium', lid, J2, 'lid of a hatch in the working deck, 500 x 500, lifted out by its two slots', 'four locks', cut=k)
    add('deck2_hatch_lock', SS, one(K.cyl(10, 37, -38)+K.cube(-9, 9, -9, 44, -31, -21.7)-K.cube(-1.5, 1.5, -8, 8, -4, 5)), [j*L(x, y, 0, 0, 0, r) for j in J2 for x, y, r in lk_], 'lock of the lid, turned with a key: its tongue grips under the beam', 'collar in the lid', cut=k)
    add('deck2_hatch_socket', PR, K.tube(26, 21.8, 90, -98.3), [j*L(x, y) for j in J2 for x in (-300, 300) for y in (-375, 375)], 'socket under the floor for the posts of the guard rail', 'welded under the plate', cut=k); G_ = L(0, -250, zb)
    pan = lambda: one(K.pipe([(-300, 0, 60), (-300, 0, 1100), (300, 0, 1100), (300, 0, 60)], 42, 60)+[K.rod((-290, 0, z), (290, 0, z), 14) for z in (560,)]+K.cube(-285, 285, -3, 3, 70, 175)); add('deck2_hatch_guard', 'steel_yellow', pan(), [G_*L(0, 46*i-69, -59) for i in range(4)], 'side of the guard rail with kick plate, parked: four of them stand in the sockets round a hatch while it is open', 'strap', cut=k)
    add('deck2_hatch_strap', 'webbing', one(K.cube(-340, 340, -96, 96, 800, 840)-K.cube(-336, 336, -92, 92, 790, 850)), [G_], 'strap round the parked guard rail', 'buckle', cut=k)
    add('deck2_edge', PR, arc([(4880, zb-90), (RW, zb-90), (RW, zb-82), (4888, zb-82), (4888, zb-9), (4880, zb-9)], -7.3, 7.3), [A(a) for a in SEC], 'edge angle under the floor plates')
    add('deck2_screw', SS, K.bolt(10, 24, 'button'), [L(x+dx, y, zb) for x in BX for dx in (-40, 40) for y in range(-4500, 4501, 500) if math.hypot(x+dx, y) < 4840], 'screw of the floor plate, thread in the flange of the beam', cut=k)
    add('well_post', 'steel_yellow', many(K.tube(21.2, 18, 1080), K.tube(50, 21.4, 10)), [L(x, y, zb+.5) for x, y in ((-600, 2010), (600, 2010), (600, 3290), (-600, 3290))], 'post round the goods opening', cut=k); add('well_rail', 'steel_yellow', many(*[K.rod((*a, zb+h), (*b, zb+h), 16) for h in (520, 1060) for a, b in (((-600, 2032), (-600, 3268)), ((600, 2032), (600, 3268)), ((-578, 3290), (578, 3290)))]), what='rail round the goods opening', cut=k)
    lk = one(K.pipe([(0, 9, 0), (13, 9, 0), (13, -9, 0), (-13, -9, 0), (-13, 9, 0), (-1, 9, 0)], 5, 8.)); add('well_chain', SS, lk, chain([(-578.6, 2010, zb+1060), (-300, 2010, zb+995), (0, 2010, zb+970), (300, 2010, zb+995), (578.6, 2010, zb+1060)], 13., 5.), 'link of the chain across the open side', cut=k); add('well_toe', 'steel_yellow', many(K.cube(-572, -566, 2050, 3250, zb+.5, zb+100), K.cube(566, 572, 2050, 3250, zb+.5, zb+100), K.cube(-560, 560, 3256, 3262, zb+.5, zb+100)), what='toe plate round the opening', cut=k)
    # deck 3: ring under the bolts of the tower
    o3 = outline(3340, 0, arc_out=4900); hl = rect(3880, 4740, -480, 175); add('deck3_grating', 'grating', grate(o3), [A(a, 0, ZD3-30) for a in SEC if a not in (292.5, 82.5, 172.5)], 'grating of the ring platform under the tower flange'); gv = grate(o3, hole=rect(4738, 4872, -452, -306)); half = lambda e: many(*one(gv-K.cube(3000, 5200, *sorted((-379+e*1.5, -379-e*3000)), -5, 40)).solids(), K.cube(3346, 4731, *sorted((-379+e*1.5, -379+e*6.5)), 0, 30))
    for i, e in enumerate((1, -1)): add(f'deck3_grating_vent_{i+1}', 'grating', fused(half(e)), [A(a, 0, ZD3-30) for a in (82.5, 172.5)], 'half of the grating round the vent pipe: goes in after the pipe', cut=k)
    add('deck3_grating_hatch', 'grating', grate(o3, hole=hl), [A(292.5, 0, ZD3-30)], 'grating with the opening for the ladder', cut=k)
    add('deck3_bracket', PR, many(K.cube(4937, RW-1, -70, 70, ZD3-520, ZD3-34), K.ibeam(1580, 140, 73, 5, 7).moved(L(3356, 0, ZD3-101)), K.prism([(4936, ZD3-172), (4350, ZD3-172), (4900, ZD3-500), (4936, ZD3-500)], 10).moved(L(0, 5, 0, 90))), [A(15*i) for i in range(24)], 'bracket of the ring platform', 'weld'); add('deck3_edge', PR, arcbox(3330, 3338, ZD3-140, ZD3+100, -7.45, 7.45), [A(a) for a in SEC], 'inner edge with toe plate', cut=k)
    add('deck3_post', 'steel_yellow', K.tube(21.2, 18, 1190), [A(15*i, 3308, ZD3-100) for i in range(24)], 'rail post', cut=k); add('deck3_rail', 'steel_yellow', many(arcrod(3308, ZD3+1112, 42.4, 0.02, 14.98), arcrod(3308, ZD3+550, 34, .4, 14.6)), [A(15*i) for i in range(24)], 'rail of the ring platform', cut=k)
    # ladder all the way up to the entry floor of the tower
    z0, z1 = ZD1+20, 16400.; lh = (z1-z0)/3; add('inner_ladder_rail', 'aluminium', K.box(lh-4, 25, 66, 3).moved(L(0, 0, 0, 0, -90)), [A(IL, IR, z0+lh*i)*L(0, s*225) for i in range(3) for s in (1, -1)], 'side rail of the ladder', 'struts on the wall', cut=k)
    add('inner_ladder_rung', 'aluminium', K.rev([(0, -212), (15, -212)]+[p for i in range(21) for p in ((15 if i % 2 else 13.5, -210+20*i+1), (15 if i % 2 else 13.5, -210+20*i+19))]+[(15, 212), (0, 212)]).moved(L(rx=90)), [A(IL, IR, float(z)) for z in np.arange(z0+200, z1, 280)], 'ribbed rung', cut=k)
    zs = (5600, 6600, 7600, 9000, 10700, 12420, 13300); add('inner_ladder_strut', GA, many(K.angle(RW-IR-40.5, 50, 5).moved(L(IR+34, 200, 0)), K.angle(RW-IR-40.5, 50, 5).moved(L(IR+34, -250, 0))), [A(IL, 0, z) for z in zs], 'strut of the ladder', cut=k); add('inner_ladder_wire', SS, K.cyl(4, z1-z0-500, z0+100), [A(IL, IR-75)], 'fall-arrest wire', cut=k); add('inner_ladder_splice', 'aluminium', K.cube(-26, 26, 13, 19, -150, 150), [A(IL, IR, z0+lh*i)*L(0, s*225)*L(rz=0 if s > 0 else 180) for i in (1, 2) for s in (1, -1)], 'splice of the side rails', cut=k)
    pl = [upright(tuple(A(a, RW-12, z).position), (0, 0, 1), (math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) for a, z in [(22.5+45*i, 11700) for i in range(8)]+[(12+60*i, 7600) for i in range(6)]]
    add('inside_lamp', 'plastic_grey', K.lamp(1200), pl, 'lamp on the wall'); add('inside_lamp_lens', 'led', K.lamp_lens(1200), pl, 'lens of the lamp'); add('inside_lamp_lug', PR, K.cube(-14, 14, -40, 40, .3, 11.5), [l*L(x) for l in pl for x in (-400, 400)], 'lug of the lamp on the wall')
def cables(add):
    k = 'stay'; J = [L(s*XJ, YJ) for s in (1, -1)]; fl, bp, bs = K.flange(406); H = fl.bounding_box().max.Z; zt = ZD1+420; pc = math.hypot(bp[0].position.X, bp[0].position.Y); rf = fl.bounding_box().max.X; tb = bp[0].position.Z
    zj = -8000.; zb1 = ZBELL+440
    add('inner_tube', PR, K.tube(203, 187, zt-H-zj-1.5, zj+1.5), J, 'tube for the sea cable inside the pile, upper length', 'collar in the deck, spacers', cut=k); add('inner_tube_lower', PR, K.tube(203, 187, zj-1.5-zb1, zb1), J, 'tube for the sea cable, lower length; both are joined on the vessel and go in with the deck', 'sleeve', cut=k); add('inner_tube_joint', PR, K.tube(219, 203.1, 400, zj-200), J, 'sleeve over the joint of the tube', 'fillet welds', cut=k); add('inner_tube_flange', PR, fl, [j*L(0, 0, zt)*L(rx=180) for j in J], 'flange on the tube: the cable hangs here', cut=k)
    add('inner_tube_bell', PR, K.rev([(203.1, 0), (212, 0), (230, 160), (290, 330), (378, 440), (370, 448), (276, 338), (214, 163), (203.1, 100)]), [j*L(0, 0, zb1)*L(rx=180) for j in J], 'bell mouth at the lower end of the tube: from here the cable hangs free inside the pile and bends towards the hole', cut=k)
    add('deck_collar', PR, K.tube(219, 206, 150), [j*L(0, 0, ZD1+.5) for j in J], 'collar round the tube', cut=k); add('deck_collar_boot', 'rubber', K.rev([(220, 100), (232, 100), (232, 146), (212, 172), (212, 215), (204, 215), (204, 166), (220, 150)]), [j*L(0, 0, ZD1) for j in J], 'rubber boot over the collar', cut=k); add('deck_collar_band', SS, K.tube(215, 212.2, 14, 185), [j*L(0, 0, ZD1) for j in J], 'steel band of the boot', cut=k)
    # spacers: clamped on the tubes, lean on the wall with rubber, nothing welded to the pile. The arms fold up on a pin to pass the flange of the pile (r 4633)
    ZS = (-1500., -6500., -11500., -15500., -18700.); XA = 4330.; cr_ = lambda s_: one(one(K.tube(224, 206.2, 130, -65)-K.cube(-300, 300, -300, -75, -90, 90))+[K.cube(*sorted((e*203, e*285)), -79, -65, -65, 65) for e in (1, -1)]-[K.rod((e*262, -90, q), (e*262, -50, q), 8.5) for e in (1, -1) for q in (-46, 46)]-K.cyl(206.2, 200, -100)).moved(L(s_*XJ, YJ))
    cap = one(one(K.tube(224, 206.2, 130, -65)-K.cube(-300, 300, -80.5, 300, -90, 90))+[K.cube(*sorted((e*203, e*285)), -94.5, -80.5, -65, 65) for e in (1, -1)]-[K.rod((e*262, -110, q), (e*262, -50, q), 8.5) for e in (1, -1) for q in (-46, 46)]-K.cyl(206.2, 200, -100))
    fork = lambda s_: [K.cube(*sorted((s_*(XA-60), s_*(XA+60))), YJ+e*36-8, YJ+e*36+8, -57, 57) for e in (1, -1)]+[K.cube(*sorted((s_*(XA-61), s_*(XA-46))), YJ-57, YJ+57, -57, 57)]
    body = lambda: fused(many(cr_(1), cr_(-1), htube((-XJ+215, YJ, 0), (XJ-215, YJ, 0), 114, 8), *[htube((s_*(XJ+215), YJ, 0), (s_*(XA-60), YJ, 0), 114, 8) for s_ in (1, -1)], *fork(1), *fork(-1))); add('inner_tube_spacer', PR, one(body()-[K.rod((s_*XA, YJ-90, 0), (s_*XA, YJ+90, 0), 15.2) for s_ in (1, -1)]), [L(0, 0, z) for z in ZS], 'spacer clamped on both tubes: keeps them in the pile, no weld on the driven wall', 'clamps with rubber on the tubes', cut=k)
    add('inner_tube_spacer_liner', 'rubber', K.tube(206.1, 203.1, 130, -65), [j*L(0, 0, z) for j in J for z in ZS], 'rubber between clamp and tube', 'clamped', cut=k); add('inner_tube_spacer_cap', PR, cap, [j*L(0, 0, z) for j in J for z in ZS], 'front half of the clamp', 'four M16', cut=k); sb_ = [j*L(e*262, -94.6, z+q, 90) for j in J for z in ZS for e in (1, -1) for q in (-46, 46)]; add('inner_tube_spacer_bolt', SS, K.bolt(16, 50), sb_, 'M16 that closes the clamp', cut=k); add('inner_tube_spacer_nut', SS, K.nut(16), [l*L(0, 0, -29.7, 180) for l in sb_], 'nut of the clamp', cut=k)
    add('inner_tube_spacer_pin', SS, many(K.rod((0, -52, 0), (0, 52, 0), 15), K.rod((0, 52, 0), (0, 60, 0), 24)), [L(s_*XA, YJ, z) for s_ in (1, -1) for z in ZS], 'pin on which the arm folds', 'split pin', cut=k)
    wa = lambda z: R-(max(wt(z-90), wt(z+90))); arm, pad_ = [], []
    for z in ZS:
        r = wa(z)
        for s_ in (1, -1):
            a = math.degrees(math.atan2(YJ, s_*math.sqrt(r*r-YJ*YJ))); xe = math.sqrt((r-54)**2-(abs(YJ)+45)**2)
            arm.append(fused(many(one(K.cube(*sorted((s_*(XA-38), s_*(XA+150))), YJ-27, YJ+27, z-45, z+45)-K.rod((s_*XA, YJ-90, z), (s_*XA, YJ+90, z), 15.3)), htube((s_*(XA+140), YJ, z), (s_*xe, YJ, z), 89, 8), arcbox(r-76, r-50.5, z-90, z+90, a-1.5, a+1.5)))); pad_.append(arcbox(r-50.4, r-.5, z-85, z+85, a-1.4, a+1.4))
    add('inner_tube_spacer_arm', PR, many(*arm), None, 'arm of a spacer: a moving piece, folded up while the tubes go down past the pile flange, then it falls level on its stop', 'pin and stop', cut=k); add('inner_tube_spacer_pad', 'rubber', many(*pad_), None, 'rubber pad of the spacer on the wall of the pile', 'vulcanised', cut=k)
    # hang-off, from the flange up
    z = zt; h = lambda n, m, s, w, at=None: add(n, m, s, [j*L(0, 0, z)*l for j in J for l in (at or [L()])], w, cut=k); hp = [L(l.position.X, l.position.Y, 38) for l in bp]
    h('hangoff_base', 'steel_machined', many(*[one(ringplate(rf, 140, 36, 2, len(bp), pc, bs*1.12).moved(L(rz=180/len(bp))) & K.cube(-999, 999, 1 if s > 0 else -999, 999 if s > 0 else -1, 0, 99)) for s in (1, -1)]), 'base of the hang-off, two halves round the cable'); h('hangoff_gasket', 'rubber', K.tube(pc-bs, 192, 1.6, .2), 'gasket'); h('hangoff_bolt', 'zinc_flake', K.bolt(bs, 100), f'M{bs} of the hang-off', hp); h('hangoff_nut', 'zinc_flake', K.nut(bs), 'nut under the flange', [L(l.position.X, l.position.Y, -tb-.82*bs) for l in bp])
    h('hangoff_body', PR, K.tube(160, 140, 250, 38.5), 'body of the hang-off, filled with resin'); h('hangoff_rib', PR, K.prism([(161, 39), (pc-1.4*bs, 39), (175, 260), (161, 260)], 10).moved(L(0, 5, 0, 90)), 'rib of the body', [L(rz=360/len(bp)*i) for i in range(0, len(bp), 2)]); h('hangoff_resin', 'grease', K.tube(139, 81, 60, 226), 'resin that locks the armour wires')
    h('armour_wire', GA, K.pipe([(90, 0, 286), (90, 0, 320), (188, 0, 322)], 6, 14), 'armour wire of the sea cable, bent out and clamped: it carries all the weight', [L(rz=10*i) for i in range(36)]); h('armour_ring_lower', 'steel_machined', ringplate(215, 112, 26, 291, 12, 203, 18), 'lower clamp ring of the armour wires'); h('armour_ring_upper', 'steel_machined', ringplate(215, 112, 26, 326.5, 12, 203, 18), 'upper clamp ring'); h('armour_ring_bolt', 'zinc_flake', K.bolt(16, 80), 'M16 that presses the wires', K.bolt_circle(203, 12, 352.5))
    q45 = lambda y: (0, y, HZ-(HY-YJ-y)); y_ = lambda z_: HY-YJ+(z_-HZ); ZC_ = ZK-RC*math.tan(math.radians(22.5)); bd_ = FT+80.3      # the corner of the bend; cable on the filter
    add('sea_cable', 'cable_black', K.pipe([(0, 0, z+224), (0, 0, ZC_), q45(HY-YJ)], 160, RC), J, 'sea cable 66 kV, three cores and glass fibre, 160 mm, assumed; bent with a radius of 4 m', cut=k); h('cable_inner_sheath', 'cable_grey', K.cyl(66, 220, 225), 'inner sheath above the armour'); h('trefoil_boot', 'rubber', K.rev([(0, 446), (74, 446), (78, 470), (78, 560), (70, 610), (0, 618)]), 'shrink boot where the three cores part'); h('hose_clip_boot', SS, K.tube(80.5, 78.2, 14, 490), 'band of the boot')
    add('sea_cable_tail', 'cable_black', K.pipe([(0, HY-YJ-.35, HZ-.35), (0, y_(bd_), bd_), (0, -20000, bd_), (0, -22400, BED+80.3), (0, -24400, BED+80.3)], 160, RC), J, 'sea cable on its way to the sea bed. Between the hole and the sea bed about six metres hang free. What holds them against the current is not designed yet', cut=k)
    # flexible sleeve round the cable in the hole, held inside and outside by two wings that are wider than the hole
    SJ = [slope(s) for s in (1, -1)]; gr = [p for i in range(20) for p in ((130, 420+45*i), (118, 432+45*i), (118, 443+45*i), (130, 455+45*i))]; add('cable_sleeve', 'plastic_black', K.rev([(81, -620), (122, -620), (130, -600)]+gr+[(130, 1330), (112, 1400), (81, 1400)]), SJ, 'flexible sleeve 260 mm round the sea cable: guards it at the edge of the hole and lets it bend no tighter than its grooves allow; pulled in with the cable', 'wings inside and outside the wall', cut=k)
    def wing(s, inside):
        r0, r1 = (R-150-60, R-150-.4) if inside else (R+.4, R+55); H_ = hole_at(s); ax = H_.inverse()*slope(s); rm = (r0+r1)/2-HR; p0 = (ax*L(0, 0, 0)).position; p1 = (ax*L(0, 0, 1000)).position; zc_ = p0.Z+(p1.Z-p0.Z)*(rm-p0.X)/(p1.X-p0.X); w = one(K.prism(K._rr(660, 520, 60), 300, -150).moved(WALL).moved(L(rm, 0, zc_)).moved(H_) & arcbox(r0, r1, HZ-1500, HZ+1500, -120, -60)); c = slope(s); return one(one(w-K.cyl(130.4, 3000, -1500).moved(c)-K.cyl(9, 3000, -1500, -s*172, 0).moved(c))-K.cube(-3000, 3000, -.6, .6, -3000, 3000).moved(c*L(rz=90)))
    add('sleeve_latch', SS, many(*[wing(s, True) for s in (1, -1)]), None, 'latch of the sleeve: two wings that fold against the cable while it is pulled in and spring open behind the hole; a moving piece, drawn open against the wall', 'hinges on the sleeve', cut=k); add('sleeve_stop', 'plastic_black', many(*[wing(s, False) for s in (1, -1)]), None, 'stop of the sleeve outside: wider than the hole, in two halves', 'clamped on the sleeve', cut=k)
    h('earth_braid', 'copper', K.cable([(0, 78, 520), (0, 130, 500), (0, 226, 420), (0, 228, 60)], 18), 'copper braid: screen and armour to earth'); h('hangoff_tag', 'label_yellow', K.cube(160.5, 162, -60, 60, 120, 200), 'cable tag')
    # three cores to the rack
    yr = -2130.; ph = ((.36, .16, .07), (.03, .03, .035), (.32, .33, .34)); zb = z+600
    for i in range(3):
        n = f'phase_core_{i+1}'; d = i-1; a = math.radians(90+120*i); a = math.radians((210, 90, 330)[i]); add(n, 'cable_black', many(*[K.cable([(s*XJ+37.6*math.cos(a), YJ+37.6*math.sin(a), zb+18.6), (s*XJ+54*math.cos(a), YJ+54*math.sin(a), zb+190), (s*XJ+d*170, yr+30, zb+900+60*abs(d)), (s*XJ+d*170, yr, zb+1500), (s*XJ+d*170, yr, ZD2+260)], 64) for s in (1, -1)]), what=f'phase {i+1} of the sea cable on its way to the coupling cabinet', cut=k)
        COAT[f'phase_mark_{i+1}'] = ph[i]; add(f'phase_mark_{i+1}', 'cable_grey', K.tube(33.4, 32.1, 60), [L(s*XJ+d*170, yr, zz) for s in (1, -1) for zz in (6350, 7750, 8700)], 'colour band of the phase', cut=k)
    rk = (6100, 6800, 7500, 8200, 8850); hc = K.clip_height(64); add('cable_rack_post', GA, K.box(ZD2-265-ZD1-14, 60, 40, 3).moved(L(0, 0, 0, 0, -90)), [L(s*XJ+e*300, yr-hc-52, ZD1+13) for s in (1, -1) for e in (1, -1)], 'post of the cable rack', cut=k); add('cable_rack_foot', GA, K.plate(140, 120, 12, 8), [L(s*XJ+e*300, yr-hc-52, ZD1+.4) for s in (1, -1) for e in (1, -1)], 'foot of the rack', cut=k); add('cable_rack_bar', GA, K.channel(660, 41, 21, 2.5).moved(L(-330, 0, 0, 90)), [L(s*XJ, yr-hc-21.5, zz) for s in (1, -1) for zz in rk+(4300, 5300)], 'cross bar of the rack', cut=k)
    cl = K.saddle(64, 1); T = upright((0, 0, 0), (0, 0, 1), (0, 1, 0)); cp = [L(s*XJ+d*170, yr, zz)*T for s in (1, -1) for d in (-1, 0, 1) for zz in rk]; add('core_clamp', 'plastic_black', many(*cl.solids()[:2]), cp, 'clamp of a core, holds it when a short circuit throws the phases apart', cut=k); add('core_clamp_plate', SS, many(*cl.solids()[2:]), cp, 'plate and bolts of the clamp', cut=k)
    for s in (1, -1): add('fibre_cable_'+('left' if s < 0 else 'right'), 'cable_blue', K.cable([(s*XJ+s*40, YJ+23, z+619), (s*XJ+s*48, YJ+28, z+680), (s*XJ+s*140, YJ+60, z+800), (s*XJ+s*250, yr+120, z+1300), (s*XJ+s*250, yr+120, 5776)], 16), what='glass-fibre cable from the sea cable', cut=k)
    add('splice_box', 'cabinet', K.junction_box(420, 340, 150), [upright((s*(XJ+180), yr+60, 5970), (1, 0, 0), (0, 1, 0)) for s in (1, -1)], 'box where the glass fibres are spliced', 'on the rack', cut=k); add('splice_box_gland', 'plastic_black', K.gland(16), [L(s*(XJ+180)+e, yr+120, 5800, 180) for s in (1, -1) for e in (-120, 0, 70)], 'gland of the splice box', cut=k); add('splice_arm', GA, K.cube(-4, 4, -hc-21.6, 59.5, -20, 20), [L(s*(XJ+285), yr, zz) for s in (1, -1) for zz in (5880, 6050)], 'arm that holds the splice box', cut=k)
    # earth bar on the deck
    add('earth_bar', 'copper', holed(rect(-600, 600, -30, 30), [(x, 0, 13) for x in range(-560, 561, 80)], 8).moved(FACE_Y), [L(0, -2350, ZD1+520)], 'earth bar', cut=k); add('earth_bar_post', PR, K.box(560, 40, 40, 3).moved(L(0, 0, 0, 0, -90)), [L(x, -2322, ZD1+1) for x in (-400, 400)], 'post of the earth bar', cut=k); add('earth_bar_insulator', 'paint_red', K.cyl(14, 7.6).moved(L(rx=90)), [L(x, -2342.2, ZD1+520) for x in (-400, 400)], 'stand-off of the earth bar', cut=k)
    eb = [L(x, -2361.2, ZD1+520, 90) for x in range(-560, 561, 80) if abs(x) != 400]; add('earth_bar_bolt', SS, K.bolt(12, 30), eb, 'M12 on the earth bar', cut=k); add('earth_bar_nut', SS, K.nut(12), [l*L(0, 0, -11.3, 180) for l in eb], 'nut behind the earth bar', cut=k); add('earth_bar_lug', 'copper', many(one(K.cube(-12, 12, -52, 12, -3, -.1)-K.cyl(6.6, 20, -10)), K.tube(8.5, 6, 30).moved(L(0, -52.2, 5.4, 90))), eb, 'cable lug on the earth bar', cut=k); add('earth_lead', 'cable_yellow_green', many(*[K.cable([(s*XJ, YJ+228, z+58), (s*XJ, YJ+rf+14, z+50), (s*XJ, YJ+rf+14, z-90), (s*XJ, YJ+rf-10, ZD1+60), (s*(XJ-330), YJ+200, ZD1+30), (s*(XJ-420), -2100, ZD1+30), (s*560, -2385, ZD1+60), (s*560, -2385, ZD1+490)], 18) for s in (1, -1)]), what='earth lead from the hang-off to the bar', cut=k)
    # coupling cabinet on deck 2
    zc = ZD2+100; xb = (-1300, 0, 1300); y0, y1 = -2650., -1640.; add('coupling_bay', 'cabinet', one(K.cube(-645, 645, y0, y1, 0, 2150)-K.cube(-637, 637, y0+8, y1+9, 8, 2142)-K.cube(-560, 560, y0+100, y1-100, -9, 30)), [L(x, 0, zc) for x in xb], 'carcass of the 66 kV coupling cabinet: both sea cables and the machine meet here, assumed', 'plinth', cut=k)
    add('coupling_plinth', 'paint_dark', one(K.cube(-1945, 1945, y0+20, y1-20, 0, 99)-K.cube(-1939, 1939, y0+26, y1-26, -9, 93)-[K.cyl(36, 20, 85, s*XJ+d*170, yr) for s in (1, -1) for d in (-1, 0, 1)]), [L(0, 0, ZD2+.5)], 'plinth of the cabinet', cut=k); DF = lambda x, zz, d=0.: upright((x, y1+1+d, zz), (-1, 0, 0), (0, 1, 0))
    add('coupling_door', 'cabinet', K.door(636, 1300), [DF(x+e*318.4, zc+690) for x in xb for e in (1, -1)], 'door of the cable room', cut=k); add('coupling_panel', 'cabinet', K.plate(1274, 760, 20, 8), [DF(x, zc+1750) for x in xb], 'front of the switch', cut=k); add('coupling_hinge', SS, K.hinge(100), [DF(x+e*625, zc+690+q, 26) for x in xb for e in (1, -1) for q in (-480, 0, 480)], 'hinge', cut=k); add('coupling_latch', SS, K.latch(), [DF(x+e*50, zc+700, 25) for x in xb for e in (1, -1)], 'latch', cut=k)
    F2 = lambda x, zz: DF(x, zz, 20.2); wp = [F2(x+e, zc+1950) for x in xb for e in (-330, 0, 330)]; add('coupling_window', 'glass', K.cyl(60, 10), wp, 'window: the open gap of the switch is seen with the eye', cut=k); add('coupling_window_ring', SS, K.tube(74, 60.2, 14), wp, 'ring of the window', cut=k); COAT['coupling_diagram'] = (.02, .02, .02); add('coupling_diagram', 'paint_dark', many(K.cube(-4, 4, -300, 59.9, 0, 1.2), K.cube(-420, 420, 60, 68, 0, 1.2), K.cube(-60, -4.2, -120, -112, 0, 1.2), K.tube(34, 28, 1.2).moved(L(0, -335))), [F2(x, zc+1750) for x in xb], 'line diagram on the front', cut=k)
    add('coupling_lever', 'paint_red', many(K.cyl(30, 24), K.cube(-11, 11, -10, 190, 24.5, 44)), [F2(x+q, zc+1700)*L(0, 0, 89.8)*L(rz=a) for x, q, a in ((-1300, 300, 0), (0, 300, 90), (1300, 300, 0), (0, -300, 0))], 'lever of the switch, for the hand if the motor drive fails', cut=k); add('coupling_lamp', 'led_green', K.rev([(0, 0), (11, 0), (11, 8), (6, 13), (0, 14)]), [F2(x-300-40*i, zc+1560) for x in xb for i in range(3)], 'voltage lamp', cut=k); add('coupling_gauge', 'plastic_black', K.gauge(), [L(x+500, y1+35.2, zc+1430, 0, 0, 180) for x in xb], 'gas pressure gauge', cut=k); add('coupling_sign', 'label_yellow', K.prism([(-70, -60), (70, -60), (0, 62)], 1), [DF(x+160, zc+1080, 25.2) for x in xb], 'sign: high voltage', cut=k); add('coupling_plate', 'aluminium', K.data_plate(180, 110), [F2(x-512, zc+1800) for x in xb], 'data plate', cut=k)
    add('cable_plug', 'silicone', many(K.rev([(32.5, -140), (52, -120), (60, 0), (60, 180), (48, 260), (48, 300), (32.5, 300)]), K.rod((0, 0, 330), (0, -230, 330), 58)), [L(s*XJ+d*170, yr, ZD2+290) for s in (1, -1) for d in (-1, 0, 1)], 'plug-in cable end inside the cabinet', cut=k)
    # up to the tower: three cables at r 1400, 170, 180, 190 degrees
    zt3 = zc+2150; pr = [(-1430, 243), (-1430, 0), (-1430, -243)]
    for i, (x, y) in enumerate(pr): x0 = -1570+270*(2-i); add(f'riser_cable_{i+1}', 'cable_black', K.cable([(x0, -2200, zt3+2), (x0, -2200, zt3+500), (x, y, zt3+1500+90*i), (x, y, ZT)], 62), what=f'66 kV cable {i+1} up to the nacelle, passes the flange at r 1430', held='clamps on the riser', cut=k); add(f'riser_gland_{i+1}', 'plastic_black', K.gland(62), [L(x0, -2200, zt3+.5)], 'gland in the roof of the cabinet', cut=k)
    hr = K.clip_height(62); zr = (13750, 14250, 14750); T3 = upright((0, 0, 0), (0, 0, 1), (1, 0, 0)); s1 = K.saddle(62, 1); cq = [L(x, y, zz)*T3 for x, y in pr for zz in zr]; add('riser_clamp', 'plastic_black', many(*s1.solids()[:2]), cq, 'cable clamp of the riser', cut=k); add('riser_clamp_plate', SS, many(*s1.solids()[2:]), cq, 'plate and bolts of the clamp', cut=k)
    xb_ = -1430-hr; add('riser_bar', GA, K.box(1000, 40, 60, 3).moved(L(xb_-20.5, -500, 0, 0, 0, 90)), [L(0, 0, zz) for zz in zr], 'cross bar of the riser', cut=k); add('riser_post', GA, K.box(ZT-60-ZD2-14, 80, 80, 5).moved(L(0, 0, 0, 0, -90)), [L(xb_-81, s*430, ZD2+13) for s in (1, -1)], 'post of the cable riser, from deck to flange', cut=k); add('riser_foot', GA, K.plate(200, 200, 12, 10), [L(xb_-81, s*430, ZD2+.5) for s in (1, -1)], 'foot of the riser', cut=k); add('riser_strut', GA, many(*[htube((xb_-122, s*430, 0), (-3300, s*430, 0), 48.3, 4) for s in (1, -1)]), [L(0, 0, ZD3-70)], 'strut from the riser to the ring platform', cut=k)
def rooms(add):
    hs = lambda p, d, r: many(K.pipe(p, d, r), *[K.tube(.72*d, .5*d+.05, 1.9*d).moved(Plane(origin=Vector(*o), z_dir=Vector(*n)-Vector(*o)).location) for o, n in ((p[0], p[1]), (p[-1], p[-2]))])
    k = 'stay'; F = lambda a, r, z: A(a, r, z)*L(rz=180)*WALL      # upright plate on the wall, looking inwards
    # low-voltage cabinets on the wall of deck 2
    al = (212, 226, 326, 340); r0 = 4560.; D0 = [F(a, r0, ZD2+90) for a in al]; D = [d*L(0, 950, 301) for d in D0]; c = lambda n, m, s, at, w, fill=1.: add(n, m, s, at, w, cut=k, fill=fill)
    c('wall_cabinet', 'cabinet', one(K.cube(-380, 380, 0, 1900, 0, 300)-K.cube(-374, 374, 6, 1894, 6, 310)), D0, 'cabinet: heating, light, pumps, crane'); c('wall_cabinet_plinth', 'paint_dark', one(K.cube(-370, 370, -89, -1, 10, 290)-K.cube(-366, 366, -99, -5, 14, 286)), D0, 'plinth'); c('wall_cabinet_door', 'cabinet', K.door(752, 1890), D, 'cabinet door'); c('wall_cabinet_latch', SS, K.latch(), [d*L(330, 0, 25) for d in D], 'latch'); c('wall_cabinet_hinge', SS, K.hinge(100), [d*L(-378, y, 25) for d in D for y in (-700, 0, 700)], 'hinge')
    c('wall_cabinet_louvre', 'cabinet', K.louvre(320, 220, 8), [d*L(0, y, 25) for d in D for y in (-760, 760)], 'louvre with filter'); c('wall_cabinet_sign', 'label_yellow', K.prism([(-55, -45), (55, -45), (0, 50)], 1), [d*L(0, 420, 25.2) for d in D], 'warning sign'); c('wall_cabinet_lamp', 'led_green', K.rev([(0, 0), (11, 0), (11, 8), (6, 13), (0, 14)]), [d*L(-60+40*i, 250, 25.2) for d in D for i in range(4)], 'signal lamp'); c('wall_cabinet_switch', 'plastic_red', many(K.cyl(34, 14), K.cube(-9, 9, -40, 40, 14, 34)), [d*L(120, 250, 25.2) for d in D], 'main switch'); c('wall_cabinet_plate', 'aluminium', K.data_plate(150, 90), [d*L(0, 100, 25) for d in D], 'data plate')
    g = [d*L(x, 1900, y) for d in D0 for x in (-250, -150, -50, 50, 150, 250) for y in (110, 210)]; c('wall_cabinet_gland', 'plastic_black', K.gland(20), [q*L(rx=-90) for q in g], 'gland in the roof of the cabinet')
    for v in range(3): add(f'wall_cable_{v+1}', ('cable_black', 'cable_grey', 'cable_black')[v], K.cable([(0, 24, 0), (0, 200+30*v, 3*v), (6*v-5, 420, 20), (0, 640, 30), (0, 1190, 30)], 20), g[v::3], 'cable from the cabinet up to the tray', cut=k)
    # tray round the wall
    add('ring_tray', GA, arc([(4640, 12500), (4925, 12500), (4925, 12560), (4923.5, 12560), (4923.5, 12501.5), (4641.5, 12501.5), (4641.5, 12560), (4640, 12560)], -7.4, 7.4), [A(a) for a in SEC], 'cable tray round the wall'); add('ring_tray_arm', GA, many(K.cube(4630, 4943, -20, 20, 12470, 12499), K.cube(4944, RW-1, -40, 40, 12380, 12560)), [A(15*i) for i in range(24)], 'arm of the tray')
    for v, (r, z, d, m) in enumerate(((4660, 12514, 22, 'cable_black'), (4686, 12513, 20, 'cable_grey'), (4715, 12516, 26, 'cable_black'), (4748, 12514, 22, 'cable_black'), (4780, 12512, 18, 'cable_blue'), (4818, 12519, 32, 'cable_black'), (4860, 12514, 22, 'cable_grey'))): add(f'tray_cable_{v+1}', m, arcrod(r, z, d, 0, 14.99, 8), [A(15*i+3) for i in range(24)], 'cable in the tray')
    # dehumidifier on deck 1 and its duct
    dh = A(150, 3650, ZD1+.5)*L(rz=180); c('dehumidifier', 'paint_white', many(K.cube(-350, 350, -300, 300, 60, 1150), *[K.cube(x-30, x+30, -280, 280, 0, 59) for x in (-280, 280)]), [dh], 'dehumidifier: keeps the air below 50 per cent, so bare bolts do not rust', fill=.083)     # sheet, rotor and fan: 0.3 t
    c('dehumidifier_louvre', 'paint_white', K.louvre(420, 420, 12), [dh*L(351, -60, z)*WALL for z in (800, 330)], 'air inlet with filter'); c('dehumidifier_panel', 'plastic_black', K.junction_box(110, 160, 40), [dh*L(351, 235, 1020)*WALL], 'control panel')
    dd = [(0, 0, 0), (0, 0, 420), (-700, 0, 800), (-700, 0, 5900)]; c('air_duct', GA, K.pipe(dd, 200, 260, 3), [dh*L(100, 0, 1152)], 'duct for dry air'); c('air_duct_band', SS, K.tube(108, 100.2, 30), [dh*L(-600, 0, 1152+z) for z in (1300, 2600, 3900, 5200)], 'band of the duct'); add('air_duct_arm', GA, K.cube(-1300, -811, -20, 20, 0, 8) if False else K.cube(-1290, -709, -20, 20, 0, 8), [dh*L(0, 0, 1152+z+11) for z in (1300, 2600, 3900, 5200)], 'arm of the duct on the wall', cut=k); c('air_duct_nozzle', GA, K.rev([(100, 0), (103, 0), (190, 160), (186, 162)]), [dh*L(-600, 0, 1152+5901)], 'outlet of the duct')
    # tensioner, pump, hoses: a check of the pretension under way
    C = K.bolt_circle(RB, 208); tl = [C[i]*L(0, 0, ZF+HF+14) for i in (152, 155)]; c('tensioner', 'paint_blue', K.rev([(40, 60), (66, 60), (66, 0), (76, 0), (76, 90), (74, 96), (74, 190), (60, 200), (40, 200)]), tl, 'hydraulic tensioner on a stud: pulls it long, the nut is turned down, the stud stays tight'); c('tensioner_nut', 'zinc_flake', K.tube(56, 36.4, 40, 201), tl, 'puller nut of the tensioner')
    pm = A(262, 3300, ZD1).position; c('tensioner_pump', 'paint_red', many(K.cube(-260, 260, -170, 170, 40, 330), K.cube(-280, 280, -190, 190, 0, 39), K.motor(150, 230).moved(L(-120, 0, 415)), K.pipe([(-250, -150, 331), (-250, -150, 700), (250, -150, 700), (250, -150, 331)], 27, 60), K.pipe([(-250, 150, 331), (-250, 150, 700), (250, 150, 700), (250, 150, 331)], 27, 60)), [A(262, 3300, ZD1+1)*L(rz=90)], 'high-pressure pump of the tensioners', fill=.25)     # oil tank, motor, valve: 0.13 t
    for i, l in enumerate(tl): p = l.position; u = Vector(p.X, p.Y, 0).normalized(); c(f'tensioner_hose_{i+1}', 'hose_black', hs([(p.X-u.X*82, p.Y-u.Y*82, p.Z+130), (p.X-u.X*370, p.Y-u.Y*370+(30-60*i), p.Z-100), (p.X-u.X*440, p.Y-u.Y*440, 4300), (pm.X+u.X*620+90*i, pm.Y+u.Y*620, ZD1+260), (pm.X+(60 if i else -60), pm.Y-200, ZD1+440), (pm.X+(60 if i else -60), pm.Y-120, ZD1+333)], 15, 140), None, 'high-pressure hose')
    # hoist beam under the ring platform
    c('hoist_beam', 'steel_yellow', K.ibeam(6640, 200, 100, 7, 11).moved(L(0, -3320, ZD3-290, 0, 0, 90)), None, 'beam of the chain hoist, 500 kg assumed, hung under the ring platform'); c('hoist_hanger', 'steel_yellow', K.cube(-50, 50, -40, 40, ZD3-189.5, ZD3-141), [L(0, s*3300) for s in (1, -1)], 'hanger plate of the hoist beam')
    hz = ZD3-440; T = L(0, 2650, hz); c('hoist_trolley', 'paint_dark', many(*[K.cube(s*58-5, s*58+5, -110, 110, 0, 150) for s in (1, -1)], K.rod((-52, 0, 12), (52, 0, 12), 10)), [T], 'trolley of the hoist'); c('hoist_wheel', 'steel_machined', K.cyl(36, 20).moved(L(ry=90)), [T*L(s*32-10, y, 98) for s in (1, -1) for y in (-60, 60)], 'wheel on the lower flange'); c('hoist_body', 'webbing', many(K.rod((0, -200, -130), (0, 200, -130), 95), K.cube(-20, 20, -40, 40, -34, 1)), [T], 'electric chain hoist'); c('hoist_end_cap', 'plastic_black', K.rev([(0, 0), (97, 0), (97, 40), (80, 60), (0, 60)]), [T*L(0, 200.5, -130, -90), T*L(0, -200.5, -130, 90)], 'cap of the hoist')
    dc = hz-236-ZD2-1516.2; nl = int(dc/13)+1; c('hoist_chain', SS, one(K.pipe([(0, 6, 0), (9, 6, 0), (9, -6, 0), (-9, -6, 0), (-9, 6, 0), (-1, 6, 0)], 5, 5.5)).moved(L(ry=90)), [L(0, 2650, hz-236-dc/(nl-1)*i, 0, 0, 90*(i % 2)) for i in range(nl)], 'link of the hoist chain'); c('hoist_hook', 'paint_red', many(K.pipe([(0, 2650, ZD2+1400), (0, 2650, ZD2+1340), (0, 2606, ZD2+1300), (0, 2606, ZD2+1240), (0, 2650, ZD2+1210), (0, 2694, ZD2+1245), (0, 2694, ZD2+1275)], 20, 28), K.rev([(0, 0), (30, 0), (34, 20), (34, 80), (20, 104), (0, 104)]).moved(L(0, 2650, ZD2+1400.5))), None, 'hook of the hoist'); c('hoist_chain_bag', 'cable_black', K.rev([(0, -330), (60, -325), (88, -240), (95, -20), (95, 0), (0, 0)]), [L(0, 3040, hz-140)], 'bag for the slack chain'); c('hoist_bag_arm', GA, K.cube(-15, 15, 2911, 3080, hz-139.5, hz-131), None, 'arm of the bag')
    # small things on the walls and floors
    ex = [A(a, RW-125, ZD2+500) for a in (196, 352)]; c('inside_extinguisher', 'paint_red', K.rev([(0, 0), (70, 0), (75, 10), (75, 460), (60, 510), (24, 530), (24, 555), (0, 555)]), ex, 'fire extinguisher'); c('extinguisher_strap', GA, many(K.tube(78, 75.2, 40, 100), K.tube(78, 75.2, 40, 400), K.cube(78.2, 124, -25, 25, 90, 450)), ex, 'bracket of the extinguisher'); c('first_aid', 'webbing', K.prism(K._rr(400, 300, 30), 130), [F(200, RW-5, ZD2+1400)], 'first-aid box'); c('first_aid_cross', 'label', many(K.cube(-60, 60, -18, 18, 130.2, 131), K.cube(-18, 18, 18.2, 60, 130.2, 131), K.cube(-18, 18, -60, -18.2, 130.2, 131)), [F(200, RW-5, ZD2+1400)], 'cross on the box')
    add('wall_sign', 'label', K.prism(K._rr(300, 200, 12), 2), [F(a, RW-2.6, z) for a, z in ((205, 11050), (310, 11050), (350, 11050), (240, 8300), (300, 8300))], 'sign on the wall'); so = [F(a, RW-1.5, ZD2+1200) for a in (204, 333, 347)]; c('wall_socket', 'cabinet', K.junction_box(180, 260, 110), so, 'socket box'); c('wall_socket_cover', 'plastic_red', K.rev([(0, 0), (42, 0), (42, 40), (38, 46), (0, 46)]), [s*L(0, y, 110.4) for s in so for y in (-60, 60)], 'cover of the socket')
    tc = A(12, 4180, ZD2+.5)*L(rz=90); c('tool_chest', 'paint_red', many(K.cube(-450, 450, -260, 260, 120, 880), *[K.cube(-430, 430, 261, 268, 150+145*i, 285+145*i) for i in range(5)], *[K.cube(x-20, x+20, y-40, y+40, 0, 119) for x in (-380, 380) for y in (-200, 200)]), [tc], 'tool chest with drawers', fill=.21)     # sheet drawers and the tools: 0.6 t
    c('tool_chest_grip', SS, K.pipe([(-300, 269, 0), (-300, 300, 0), (300, 300, 0), (300, 269, 0)], 12, 20), [tc*L(0, 0, 240+145*i) for i in range(5)], 'grip of the drawer')
    sc = A(20, 3500, ZD1+.5)*L(rz=70); c('spare_stud_crate', 'oak', many(K.cube(-450, 450, -210, 210, 0, 22), *[K.cube(-450, 450, y, y+22, 23, 260) for y in (-210, 188)], *[K.cube(x, x+22, -187, 187, 23, 260) for x in (-450, 428)]), [sc], 'crate for spare studs'); c('spare_stud', 'zinc_flake', K.stud(72, 540).moved(L(0, 0, 0, 0, 90)), [sc*L(-270, -130+88*i, 60) for i in range(4)], 'spare stud M72')
    # anodes inside the pile, on ropes
    aa = (30, 90, 150, 205, 335); c('inner_anode_rope', SS, K.cyl(7, 9500, ZD1-420.4-9500), [A(a, 3150) for a in aa], 'rope that carries the anodes inside the pile'); c('inner_anode', 'zinc_anode', K.rev([(8, 0), (90, 0), (100, 20), (100, 880), (90, 900), (8, 900)]), [A(a, 3150, -1200-1500*j) for a in aa for j in range(4)], 'anode inside the pile'); c('inner_anode_eye', PR, K.cube(-8, 8, -30, 30, ZD1-420, ZD1-12.5), [A(a, 3150) for a in aa], 'eye plate under the deck')
# ================================================================ closed space under the air-tight deck: air, gas, potential
def safety(add):
    k = 'stay'; c = lambda n, m, s, at=None, w='', h='', fill=1.: add(n, m, s, at, w, h, cut=k, fill=fill); rv = 4366.; ZL = 2600.      # the pipe on the 75 degree side starts low, the other right under the deck: warm or light gas rises in one, fresh air falls in the other
    def way(a, z): u = 3.; q = lambda r, b, zz: tuple(A(b, r, zz).position); return [q(rv, a+u, z), q(rv, a+u, 12700), q(4830, a+u, 13150), q(4830, a+u, 13800), q(4830, a, 13800), q(4954.5, a, 13800)]
    zv = 12150., 13380.; mk = lambda w, z_, i: tuple(A(w+3, rv if i == 0 else 4830, z_).position)      # joints below and above the ring tray, so that every length goes in by itself
    for nm, a, z, t in (('in', 75, ZL, 'fresh air: from an outside vent down to one metre above the water in the pile'), ('out', 165, ZD1-45, 'foul air: from right under the air-tight deck to an outside vent 13.8 m above the sea')):
        w = way(a, z); m0, m1 = Vector(*mk(a, zv[0], 0)), Vector(*mk(a, zv[1], 1)); e = Vector(0, 0, 1.)
        for x, p in (('', [w[0], tuple(m0-e)]), ('_middle', [tuple(m0+e), w[1], w[2], tuple(m1-e)]), ('_upper', [tuple(m1+e)]+w[3:])): c(f'vent_pipe_{nm}{x}', SS, K.pipe(p, 114.3, 115, 3), None, 'vent pipe, '+t+{'': '', '_middle': '; length past the ring tray', '_upper': '; length above the ring tray'}[x], 'collar in the deck, clamps' if not x else 'sleeves')
    c('vent_pipe_sleeve', 'rubber', K.tube(63, 57.3, 160, -80), [L(*mk(a, z, i)) for a in (75, 165) for i, z in enumerate(zv)], 'sleeve over the joint of the vent pipe', 'two hose clips'); c('vent_pipe_clip', SS, K.tube(64.4, 63.05, 14), [L(*mk(a, z+q, i)) for a in (75, 165) for i, z in enumerate(zv) for q in (-70, 56)], 'hose clip of the sleeve', 'its screw')
    va = [A(a) for a in (75, 165)]; c('vent_adapter', SS, one(K.tube(100, 57.4, 9)-K.cube(-.4, .4, -200, 200, -5, 20)).moved(L(4941.5, 0, 13800, 0, 90)), va, 'plate in two halves that closes the ring between vent pipe and air vent', 'weld on the pipe, four studs')
    vd = [A(a+3, rv) for a in (75, 165)]; c('vent_deck_collar', SS, K.tube(95, 57.4, 12), [l*L(0, 0, ZD1+.4) for l in vd], 'collar: closes the deck air-tight round the vent pipe', 'weld'); c('vent_deck_collar_2', SS, K.tube(95, 57.4, 8), [l*L(0, 0, ZD2+.4) for l in vd], 'collar round the vent pipe on the working deck', 'countersunk screws')
    c('vent_label', 'label_yellow', K.tube(58.4, 57.3, 120), [l*L(0, 0, z) for l in vd for z in (4900, 10700)], 'band on the vent pipe: gas from the pile, no flame', 'glue')
    # sampling stub and gas detector beside the manhole
    g = L(850, 1700, ZD1); c('gas_sample_pipe', SS, many(K.tube(10.6, 7.5, 380, -100), K.tube(40, 10.7, 8, .4)), [g], 'sampling pipe through the air-tight deck: the air below is tested before the lid is opened', 'collar welded on the deck')
    c('gas_sample_valve', 'brass', many(one(K.prism(K._rr(38, 38, 6), 46, 280.4)-K.cyl(6, 80, 270)), K.cube(19.2, 30, -5, 5, 298, 308), K.cube(30.2, 34, -7, 80, 296, 310)), [g], 'valve on the sampling pipe', 'thread'); c('gas_sample_cap', 'brass', K.tube(17, 5, 8, 326.8), [g], 'nipple for the hose of the hand-held meter, with cap', 'thread')
    d = L(850, 1420, ZD1); c('gas_detector_post', SS, many(K.tube(17, 13, 1140, -140), K.tube(60, 17.1, 10, .4)), [d], 'post of the gas detector, cables inside', 'collar welded on the deck'); c('gas_detector_head', 'steel_machined', K.rev([(0, -230), (24, -230), (30, -222), (30, -160), (24, -140.4), (0, -140.4)]), [d], 'gas detector under the deck: hydrogen, hydrogen sulphide, oxygen', 'thread')
    c('gas_detector_box', 'plastic_grey', K.junction_box(220, 180, 90), [d*L(0, 0, 1000.4)], 'evaluation unit of the gas detector', 'post'); c('gas_beacon', 'led_red', K.rev([(0, 0), (30, 0), (30, 40), (22, 58), (0, 62)]), [d*L(0, 0, 1090.6)], 'lamp beside the manhole: red means keep the lid shut', 'thread')
    c('gas_sign', 'label_yellow', K.label(260, 180), [L(0, 1700+320, ZD1+114.5)], 'sign on the lid: test the air first; hydrogen and hydrogen sulphide', 'glue')
    # reference electrodes: two outside at the mouths of the cable tubes, the place farthest from the anodes, two inside
    XE = XJ-172.; ZG = ZD1+250.; eg = [L(s*(XJ-203.4), YJ, ZG)*L(0, 0, 0, 0, -90*s) for s in (1, -1)]; EO = 900.; RL = RC; zc_ = ZK-RC*math.tan(math.radians(22.5)); pe = [(slope(s)*L(-s*172, 0, EO)).position for s in (1, -1)]
    c('electrode_gland', 'brass', K.gland(9), eg, 'gland in the cable tube: the cable of the reference electrode comes out here', 'thread')
    c('electrode_cable_outer', 'cable_blue', many(*[K.pipe([(s*XE, YJ, ZG-160), (s*XE, YJ, zc_), tuple(p)], 9, RL) for s, p in zip((1, -1), pe)]), None, 'cable of the outside reference electrode: goes in with the sea cable, down its tube and out through the same hole', 'gland; clips on the sleeve')
    be = [slope(s)*L(-s*172, 0, EO) for s in (1, -1)]; c('electrode', 'plastic_grey', K.rev([(0, .4), (12, .4), (20, 10), (20, 113), (12, 120), (0, 120)]), be, 'reference electrode, silver in silver chloride: tells whether the anodes protect the steel; wanted -0.80 V or lower', 'holder on the sleeve of the sea cable')
    c('electrode_holder', 'plastic_black', one(K.tube(140, 130.2, 24)+K.cube(136, 200, -14, 14, 0, 24)-K.cyl(20.2, 60, -10, 172, 0)), [slope(s)*L(0, 0, EO+45)*L(rz=180 if s > 0 else 0) for s in (1, -1)], 'holder of the electrode on the sleeve: plastic, so that it touches no steel', 'clamped round the sleeve')
    c('electrode_gland_deck', 'brass', K.gland(9), [L(0, -3150, ZD1+.3)], 'gland in the air-tight deck: the string of inner electrodes hangs in it', 'thread'); c('electrode_cable_inner', 'cable_blue', K.cyl(4.5, ZD1+18+12000, -12000, 0, -3150), None, 'cable with steel core, carries the inner reference electrodes', 'gland in the deck')
    c('electrode_inner', 'plastic_grey', K.tube(24, 4.6, 120), [L(0, -3150, z) for z in (-2500, -11000)], 'reference electrode inside the pile', 'moulded on the cable'); c('electrode_sinker', 'steel_bare', K.rev([(0, -12180), (30, -12180), (30, -12000.3), (0, -12000.3)]), [L(0, -3150)], 'weight that keeps the string straight', 'eye')
    # box on the back of the cable rack; from there one cable to the relay cabinet
    hc = K.clip_height(64); yb = -2130.-hc-52-30.4; zbx = 4700.; xs = XJ+300
    c('monitor_box', 'plastic_grey', K.junction_box(200, 260, 90), [upright((xs, yb, zbx), (-1, 0, 0), (0, -1, 0))], 'box of the potential measurement and the gas detector, with sockets for a hand-held meter', 'two screws in the post')
    bot = lambda i: (xs-60+30*i, yb-40, zbx-130.8); c('monitor_gland', 'plastic_black', K.gland(9), [L(*bot(i), 180) for i in range(4)], 'gland of the measuring box', 'thread')
    zf = ZD1+5.2; run = [[(s*(XJ-203.4-35-15), YJ, ZG), (s*(XJ-330), YJ, ZG-20), (s*(XJ-420), YJ-60, ZD1+90), (s*560, -1250, zf), (s*130, -2050, zf), (60+60*s, -2640-30*s, zf), (1360, -2640-30*s, zf), (bot(i)[0], bot(i)[1]-0, ZD1+150), (bot(i)[0], bot(i)[1], bot(i)[2]-25)] for s, i in ((1, 1), (-1, 0))]
    run += [[(0, -3150, ZD1+22), (0, -3150, ZD1+90), (140, -2980, zf), (1420, -2760, zf), (bot(2)[0], bot(2)[1], ZD1+190), (bot(2)[0], bot(2)[1], bot(2)[2]-25)], [(850+70, 1420, ZD1+960), (980, 1420, ZD1+860), (1000, 1420, ZD1+120), (1300, 1300, zf), (2200, 900, zf), (2200, -1500, zf), (1880, -2500, zf), (bot(3)[0], bot(3)[1], ZD1+160), (bot(3)[0], bot(3)[1], bot(3)[2]-25)]]
    c('gas_detector_gland', 'plastic_black', K.gland(9), [d*L(70, 0, 999.8, 180)], 'gland under the evaluation unit', 'thread')
    for i, (n, w) in enumerate((('electrode_lead_1', 'lead of the right outer electrode'), ('electrode_lead_2', 'lead of the left outer electrode'), ('electrode_lead_3', 'lead of the inner electrodes'), ('gas_detector_lead', 'lead of the gas detector'))): c(n, 'cable_blue' if i < 3 else 'cable_grey', K.cable(run[i], 9), None, w+', along the deck to the measuring box', 'glands, glued clips')
    c('monitor_cable', 'cable_grey', K.cable([(xs, yb-45, zbx+155), (xs, yb-12, zbx+320), (xs, yb-6.2, zbx+500), (xs, yb-6.2, 8550), (2280, -2450, 8900), (2300, -2450, 9020), (2300, -2450, ZD2+330)], 12), None, 'cable of the measuring box up to the relay cabinet on the working deck', 'ties on the post of the cable rack'); c('monitor_gland_top', 'plastic_black', K.gland(12), [L(xs, yb-45, zbx+130.8)], 'gland on the measuring box', 'thread')
    c('monitor_tie', 'plastic_black', one(K.cube(-23, 23, yb-15, yb+63.6, 0, 8)-K.cube(-20.3, 20.3, yb-12.4, yb+60.7, -5, 15)), [L(xs, 0, z) for z in (5350, 5700, 6400, 7100, 7800, 8450)], 'tie round post and cable', 'its own latch')
# ================================================================ breaker, drives and relay of the 66 kV cabinets
def switching(add):
    """66 kV: the middle cabinet holds the circuit breaker of the machine, the outer two the switch-disconnectors of the string. Every lever sits on a motor drive"""
    k = 'stay'; c = lambda n, m, s, at=None, w='', h='', fill=1.: add(n, m, s, at, w, h, cut=k, fill=fill); zc = ZD2+100; y1 = -1640.; F2 = lambda x, zz, d=0.: upright((x, y1+21.6+d, zz), (-1, 0, 0), (0, 1, 0)); q = ((-1300, 300, 0), (0, 300, 90), (1300, 300, 0), (0, -300, 0))
    c('coupling_drive', 'cabinet', K.junction_box(190, 150, 88), [F2(x+e, zc+1700) for x, e, _ in q], 'motor drive of the switch: opens and closes from the relay cabinet or from outside the room', 'four screws')
    tk_ = [L(x, 0, zc) for x in (-1300, 0, 1300)]; fb = [(x, z) for x in range(-600, 601, 150) for z in (782, 2038)]+[(x, z) for x in (-608, 608) for z in range(930, 1950, 180)]; c('coupling_tank_cover', 'stainless', one(K.cube(-630, 630, -1764.9, -1759, 760, 2060)-[K.rod((x, -1800, z), (x, -1700, z), 5.5) for x, z in fb]), tk_, 'front cover of the tank: comes off to work on the breaker', 'M10 all round'); c('coupling_tank_bolt', SS, K.bolt(10, 25, 'button'), [t*L(x, -1758.9, z, -90) for t in tk_ for x, z in fb], 'M10 of the cover')
    c('coupling_tank', 'stainless', many(one(K.cube(-630, 630, -2640.5, -1765, 760, 2060)-K.cube(-626, 626, -2636.5, -1700, 764, 2056)+[K.cube(-627, 627, -1785, -1765, *z) for z in ((763, 804), (2016, 2057))]+[K.cube(*x, -1785, -1765, 763, 2057) for x in ((-627, -588), (588, 627))]-[K.rod((x, -1850, z), (x, -1700, z), 5) for x, z in fb]), *[K.cube(s*633.4-3, s*633.4+3, -2600, -1800, 740, 800) for s in (1, -1)]), [L(x, 0, zc) for x in (-1300, 0, 1300)], 'tank of the switch, filled with dry air, assumed', 'brackets on the side walls')
    c('breaker_pole', 'paint_red', one(K.cyl(85, 60, 764.4)+K.cyl(60, 770, 820)+K.cyl(85, 40, 1584.8)), [L(x, -2200, zc) for x in (-330, 0, 330)], 'vacuum breaker, one pole: cuts the machine and its riser cable from the string in less than a tenth of a second', 'bolted to the floor of the tank')
    ct = [L(-1570+270*i, -2200, zc+2150+150) for i in range(3)]; c('current_transformer', 'paint_dark', K.tube(78, 31.15, 70), ct, 'current transformer round the riser cable: tells the relay of a short circuit', 'clamped on the cable')
    # relay cabinet at the right end of the row
    x0, x1, ya, yb = 1960., 2560., -2620., -2240.; z0 = ZD2+.5; c('relay_cabinet', 'cabinet', one(K.cube(x0, x1, ya, yb, z0+100, z0+1900)-K.cube(x0+3, x1-3, ya+3, yb+9, z0+103, z0+1897)-K.cyl(10, 40, z0+80, 2300, -2450)), None, 'relay cabinet: protection relay, battery for the trip coil, controls of the three switches', 'plinth')
    c('relay_plinth', 'paint_dark', one(K.cube(x0+10, x1-10, ya+10, yb-10, z0, z0+99.5)-K.cube(x0+14, x1-14, ya+14, yb-14, z0-9, z0+110)), None, 'plinth of the relay cabinet', 'four screws'); D = upright(((x0+x1)/2, yb+.6, z0+1000), (-1, 0, 0), (0, 1, 0)); c('relay_door', 'cabinet', K.door(592, 1788), [D], 'door of the relay cabinet', 'hinges, lock'); c('relay_hinge', SS, K.hinge(100), [D*L(293, y, 25) for y in (-700, 0, 700)], 'hinge', 'rivets'); c('relay_latch', SS, K.latch(), [D*L(-255, 0, 25)], 'latch', 'nut')
    c('protection_relay', 'plastic_black', many(K.cube(-90, 90, -120, 120, 0, 34), K.cube(-60, 60, 10, 90, 34.2, 35)), [D*L(0, 420, 25.2)], 'protection relay: trips the breaker on overcurrent, earth fault and loss of its own battery', 'four clamps'); c('relay_lamp', 'led_green', K.rev([(0, 0), (11, 0), (11, 8), (6, 13), (0, 14)]), [D*L(-60+40*i, 230, 25.2) for i in range(4)], 'lamp: switch open, closed, gas low, trip', 'nut'); c('relay_key', SS, many(K.cyl(18, 8), K.cube(-3, 3, -12, 12, 8.2, 26)), [D*L(e, 130, 25.2) for e in (-60, 60)], 'key switch: here or from outside; the key is taken along by whoever works on the machine', 'nut')
    c('relay_battery', 'plastic_grey', K.cube(2340, 2540, -2590, -2300, z0+103.4, z0+330), None, 'battery: the breaker still opens when the grid is dark', 'strap', fill=.6)
    # duct over the fronts, leads to the drives
    zd = zc+2080; c('drive_duct', 'plastic_grey', one(K.cube(-1430, 1958, y1+21.6, y1+61, zd-22, zd+22)-K.cube(-1427, 1955, y1+24, y1+58.6, zd-19.6, zd+19.6)), None, 'duct for the leads of the motor drives', 'screws in the fronts')
    c('drive_lead', 'cable_grey', many(*[K.cable([(x+e+s*148, y1+42, zd-22.2), (x+e+s*148, y1+42, zc+1740), (x+e+s*128, y1+42, zc+1700), (x+e+s*104, y1+42, zc+1700)], 10) for x, e, _ in q for s in ((-1,) if e > 0 else (1,))]), None, 'lead of a motor drive', 'gland, duct')
    c('relay_lead', 'cable_grey', K.cable([(1958.4, y1+42, zd), (2040, y1+42, zd), (2160, y1-100, zd+20), (2160, y1-800, zd+40), (2160, -2440, z0+2020), (2160, -2440, z0+1925)], 18), None, 'leads of the drives, bundled, from the duct to the relay cabinet', 'gland'); c('trip_lead', 'cable_black', K.cable([(-1570+540+80, -2200, zc+2335), (-880, -2230, zc+2335), (-800, -2440, zc+2156.4), (1900, -2440, zc+2156.4), (2220, -2500, zc+2110), (2220, -2500, z0+1925)], 12), None, 'lead of the current transformers to the relay', 'gland')
    g = [(2160, -2440, 18), (2220, -2500, 12), (2400, -2440, 16)]; [c(f'relay_gland_{i+1}', 'plastic_black', K.gland(d), [L(x, y, z0+1900.3)], 'gland in the roof of the relay cabinet', 'thread') for i, (x, y, d) in enumerate(g)]
    # control from outside the room: on the ring platform, one deck higher
    F = A(302, 4942.8, ZD3+900)*L(rz=180)*WALL; c('remote_magnet', 'steel_painted', one(K.cyl(20, 9.8, .2)-K.cyl(3, 7, 4)), [F*L(0, y, -10.1) for y in (-136, 136)], 'pot magnet behind the box: holds without weld or hole', 'its own pull')
    An = A(302.55, 4816, ZD3); c('remote_anchor', SS, one(K.cube(-30, 30, -30, 30, .1, 5.1).fuse(K.cyl(4, 45, -40)).fuse(Solid.make_torus(9.2, 2.7, Plane(origin=(0, 0, 15.5), z_dir=(1, 0, 0))))), [An], 'eye bolt M8 on a plate, through the grating of the ring platform', 'screwed into the plate under the grating'); c('remote_anchor_plate', SS, one(K.cube(-30, 30, -30, 30, -35.1, -30.1)-K.cyl(4.05, 40, -60)), [An], 'tapped plate under the grating', 'the eye bolt')
    pw = min(((F*L(x, -160.1, 25)).position for x in (-75, 75)), key=lambda q: abs(q-An.position)); c('remote_wire', SS, K.rod(tuple(pw), tuple((An*L(0, 0, 27.5)).position), 1.5), None, 'thin steel wire from the box to the eye bolt: the box cannot fall if its magnets let go', 'eye at both ends')
    c('remote_box', 'plastic_grey', K.junction_box(260, 320, 100), [F], 'remote control of the 66 kV switches: whoever switches stands one deck higher, not in front of the cabinet', 'magnets and safety wire'); c('remote_button', 'plastic_red', K.rev([(0, 0), (20, 0), (20, 14), (26, 16), (26, 26), (0, 30)]), [F*L(-60, 60, 100.4)], 'button: open the breaker', 'nut'); c('remote_key', SS, many(K.cyl(18, 8), K.cube(-3, 3, -12, 12, 8.2, 26)), [F*L(60, 60, 100.4)], 'key switch: frees the button that closes', 'nut'); c('remote_lamp', 'led_green', K.rev([(0, 0), (11, 0), (11, 8), (6, 13), (0, 14)]), [F*L(x, -40, 100.4) for x in (-60, 0, 60)], 'lamp: open, closed, locked', 'nut')
    p = lambda a, r_, z: tuple(A(a, r_, z).position); c('remote_gland', 'plastic_black', K.gland(16), [F*L(0, -160.4, 45, 90)], 'gland of the remote control', 'thread')
    c('remote_cable', 'cable_grey', K.cable([(2400, -2440, z0+1925), (2400, -2440, 12000), p(312, 4300, 12750), p(306, 4560, 12860), p(303.5, 4880, 13000), p(302, 4908, 13500), p(302, 4908, 13700), p(302, 4897.8, ZD3+900-190)], 16), None, 'cable from the relay cabinet to the remote control', 'glands, ties on the ring tray')
# ================================================================ wear, dirt, and what people hang on a platform in the course of years
def splat(seed, w, h, n=16, rough=.35):
    q = random.Random(300+seed); return [(w/2*math.cos(t)*(1+q.uniform(-rough, rough)), h/2*math.sin(t)*(1+q.uniform(-rough, rough))) for t in np.linspace(0, 2*math.pi, n+1)[:-1]]
def wear(add):
    k = 'stay'; q = random.Random(21)
    for i in range(6):                                            # paint chipped to the grey primer
        l = [A(q.choice((1, -1))*abs(q.gauss(0, 13)), 0, q.uniform(2600, 7600)) for _ in range(9)]+[A(q.uniform(0, 360), 0, q.uniform(2300, 13500)) for _ in range(7)]+[A(q.uniform(200, 214), 0, q.uniform(2500, 9500)) for _ in range(2)]
        add(f'paint_chip_{i+1}', 'primer_grey', one(skin(splat(i, (46, 90, 30, 130, 60, 26)[i], (70, 40, 110, 60, 160, 40)[i]), R, .6)), l, 'paint knocked off down to the primer', 'half a millimetre')
    for i in range(4):                                            # salt and guano washed down from the platform
        COAT[f'salt_run_{i+1}'] = [(.80, .72, .45), (.84, .78, .55), (.78, .74, .58), (.86, .80, .62)][i]; add(f'salt_run_{i+1}', 'label', one(skin([(y, -z) for y, z in run(40+i, (34, 62, 24, 80)[i], (1500, 2600, 900, 3300)[i])], R, .4)), [A(q.uniform(0, 360), 0, q.uniform(11800, 12350)) for _ in range(6)], 'pale run of salt washed off the platform')
    for i in range(4):
        sp = K.prism(splat(20+i, (26, 40, 18, 55)[i], (30, 26, 44, 34)[i]), 1.2); add(f'gull_dropping_{i+1}', 'label', sp, [A(q.uniform(0, 360), q.choice((7556, 7535)), ZP+.2)*L(rz=q.uniform(0, 360)) for _ in range(9)], 'left by a gull on the rim', cut=k)
    # eyes, hooks and lines
    te = [A(a, r, ZP+.5) for a in (15, 45, 75, 105, 135, 165, 195, 225, 240, 315) for r in (6050,)]; add('tie_down_eye', GA, many(K.prism(K._rr(130, 90, 10), 10), K.pipe([(-30, 0, 9), (-30, 0, 60), (30, 0, 60), (30, 0, 9)], 16, 24)), te, 'tie-down eye bolted through the grating to a beam', cut=k); add('tie_down_bolt', 'zinc_flake', K.bolt(12, 50), [l*L(x, 0, 10.5) for l in te for x in (-52, 52)], 'M12 of the eye', cut=k)
    ca = [A(a, 7470, ZP+1420) for a in (2, 300.5)]; add('camera_post', GA, K.tube(24.2, 21, 758, -760+340), [l*L(30, 0) for l in ca], 'post of the camera, clamped to the rail', cut=k)
    add('camera_body', 'paint_white', many(K.prism(K._rr(300, 110, 20), 100).moved(L(0, 0, 345)), K.cube(-190, 130, -65, 65, 446, 451), K.cyl(30, 40).moved(L(-190, 0, 392, 0, 90))), [l*L(0, 0, -20, 0, -14) for l in ca], 'camera that looks down on the landing and the davit', cut=k)
    sp = [A(a, 7548, ZP+1240) for a in (348, 170)]; add('loudspeaker', 'plastic_grey', many(K.rev([(20, 0), (50, 0), (50, 90), (40, 100), (46, 170), (110, 260), (106, 262), (40, 176), (30, 100), (20, 90)]).moved(L(0, 0, 0, 0, 90)), K.cube(-20, 20, -30, 30, -115, -51)), sp, 'loudspeaker', cut=k)
    ulp = [A(a, 6900, ZP-280)*L(rz=90) for a in (7.5, 352.5, 22.5, 187.5, 232.5)]; add('under_lamp', 'plastic_grey', many(K.prism(K._rr(360, 160, 30), 70), *[K.cube(-150+36*i, -145+36*i, -70, 70, 70.2, 92) for i in range(9)]), [l*L(0, 0, -70) for l in ulp], 'flood lamp under the platform, lights ladder and sea', cut=k); add('under_lamp_lens', 'led', K.prism(K._rr(320, 120, 20), 6), [l*L(0, 0, -76.5) for l in ulp], 'lens of the lamp', cut=k); add('under_lamp_bracket', GA, many(K.cube(-870, 870, -20, 20, 23.4, 29.4)), [l for l in ulp], 'bar between two beams that carries the lamp', cut=k)
    # life lines and gear at the landing
    add('rescue_box', 'webbing', many(K.prism(K._rr(540, 300, 30), 560), K.prism(K._rr(560, 320, 30), 40).moved(L(0, 0, 561)), *[K.cube(x-20, x+20, 160.3, 168, 500, 580) for x in (-160, 160)]), [L(4645, 2660, ZR+1)], 'box with rescue gear on the rest platform, in the corner beside the ladder cage', cut=k)
    add('boat_hook', 'aluminium', many(K.rod((0, 0, 0), (0, 0, 2400), 14), K.pipe([(0, 0, 2400), (0, 0, 2520), (60, 0, 2500), (60, 0, 2440)], 14, 20)), [L(5827.3, 1300, ZR+13, 0, 0, 90)*L(0, 0, 0, 3)], 'boat hook tied to the rail', cut=k)
    bo = [A(a, 0, 8450) for a in (352.5,)]; add('mooring_bollard', Y, many(htube((5021, 0, 0), (5210, 0, 0), 168, 12), K.cyl(110, 14).moved(L(5210.5, 0, 0, 0, 90)), arcbox(R-1, 5020, -190, 190, -2.2, 2.2)), bo, 'bollard on the wall for a line of the vessel', cut=k)
    add('landing_sign', 'label', K.prism(K._rr(520, 360, 20), 3), [L(5947, 1700, ZR+640)*WALL], 'sign at the landing: who may climb, which radio channel to call', cut=k); COAT['landing_sign_bar'] = (.55, .03, .02); add('landing_sign_bar', 'plastic_red', many(K.cube(-240, 240, 110, 160, 0, .8), *[K.cube(-220, 60+40*(i % 3), 70-40*i, 82-40*i, 0, .8) for i in range(6)]), [L(5950.1, 1700, ZR+640)*WALL], 'print on the sign', cut=k)
    add('height_reflector', 'label', arcbox(R-.5, R+2, -25, 25, -.45, .45), [A(s*(16. if abs(z-6000) < 320 or z < 3300 else 14.5), 0, z) for z in range(3000, 7600, 450) for s in (1, -1)], 'reflective tape beside the landing, found by the search light', cut=k)
    add('fender_reflector', 'label', K.tube(FR+1.2, FR+.1, 50), [L(FX, s*FY, z) for s in (1, -1) for z in (8300, 8900, 9400)], 'reflective band on the fender tube', cut=k)
def extras(add):
    k = 'stay'; pp = [(5925, 365), (5925, 1230), (5925, 2085), (5440, 2915), (4800, 2925), (4160, 2925)]; b = []
    for (x0, y0), (x1, y1) in zip(pp, pp[1:]):
        n = max(2, round(math.hypot(x1-x0, y1-y0)/125)); d = Vector(x1-x0, y1-y0, 0).normalized(); m = Vector(-d.Y, d.X, 0)*30
        b += [L(x0+(x1-x0)*i/n+m.X, y0+(y1-y0)*i/n+m.Y, ZR+130) for i in range(1, n)]
    add('rest_baluster', Y, K.cyl(8, 985), b, 'upright bar of the rest platform\'s rail, welded inside the rails', cut=k)
    # earth leads over the flange joint: from the tower's four earthing points to four of ours
    ea = [A(a) for a in (24, 140, 200, 326)]; ze = 14620
    add('joint_earth_boss', SS, many(one(K.cyl(30, 38.5)-K.cyl(7.6, 40, 11.5)).moved(L(4998.5, 0, 0, 0, 90)), K.bolt(16, 30).moved(L(5042, 0, 0, 0, 90))), [l*L(0, 0, ze) for l in ea], 'earthing point under the flange joint', 'weld', cut=k)
    add('joint_earth_lug', 'copper', many(K.tube(24, 14.4, 4.8).moved(L(5037.1, 0, 0, 0, 90)), K.cube(5037.1, 5041.9, -9, 9, -76, -23.7)), [l*L(0, 0, z, rx=r) for l in ea for z, r in ((15100, 0), (ze, 180))], 'cable lug', 'M16 of the earthing point', cut=k)
    add('joint_earth_lead', 'cable_yellow_green', K.cable([(5050, 0, 15034), (5050, 0, 14975), (5110, 40, 14860), (5050, 0, 14745), (5050, 0, ze+66)], 16), ea, 'earth lead over the flange joint, so that lightning does not pass through the studs', 'lugs', cut=k)
def parts(P_, N):
    OPEN.clear(); COAT.clear(); add = Book(); add.coat = {}; w = os.environ.get('TP_STEPS'); [add.step(f) for f in STEPS if not w or f.__name__ in w.split(',')]; COAT.clear(); COAT.update(add.coat); return add.out if w else fitted.fit(add.out, DRILL, COPE, FUSE)
PF = ('pile_flange', 'tp_flange_foot')
DRILL = [('airtight_deck_plate', 'deck_seal_bolt', 13), ('deck_ring', 'deck_seal_bolt', 13), ('deck_seal', 'deck_seal_bolt', 13), ('deck_seal_bar', 'deck_seal_bolt', 13), ('beam_end_plate', 'beam_bolt', 26), ('beam_wall_pad', 'beam_bolt', 26), ('bonding_strap', 'bonding_bolt', 13), (PF, 'bonding_bolt', 11.4),
    ('deck_hanger', 'hanger_bolt', 22), ('hanger_pad', 'hanger_bolt', 22), ('pile_flange', 'hanger_bolt', 19), (PF, 'guide_pin', 74, -160., 160.), ('chord_cleat', 'chord_cleat_bolt', 17), ('platform_rim', 'rim_splice_bolt', 17), ('rim_splice', 'rim_splice_bolt', 17), ('platform_rim', 'rail_foot_bolt', 12.4), ('rail_foot', 'rail_foot_bolt', 13),
    ('tie_down_eye', 'tie_down_bolt', 13), ('platform_beam', 'tie_down_bolt', 11.4), ('platform_beam', 'grating_clip_bolt', 7.6), ('lantern_post', 'lantern_post_bolt', 17), ('platform_beam', 'lantern_post_bolt', 17), ('boom_rest_post', 'boom_rest_bolt', 17), ('ladder_bracket', 'ladder_bracket_bolt', 17), ('landing_ladder_stile', 'ladder_bracket_bolt', 17), ('ladder_stile_fouled', 'ladder_bracket_bolt', 17),
    ('airtight_deck_plate', 'vent_deck_collar', 116, -40., 5.), ('deck2_plate', 'vent_deck_collar_2', 118, -40., 5.), ('airtight_deck_plate', 'gas_sample_pipe', 21.6, -40., 5.), ('airtight_deck_plate', 'gas_detector_post', 34.6, -40., 5.), ('airtight_deck_plate', 'electrode_gland_deck', 10, -40., 5.), ('inner_tube', 'electrode_gland', 10, -40., 5.), ('deck2_plate', 'relay_cabinet', 14, -40., 5., L(2300, -2450, ZD2)),
    ('transition_piece_can_?', 'air_vent', 171, 0., 130., L(4930, 0, 0, 0, 90)),
    ('cage_hoop', 'cage_rivet', 11), ('cage_flat', 'cage_rivet', 11), ('deck2_plate', 'deck2_screw', 10.8), (('deck2_beam', 'deck2_beam_heavy'), 'deck2_screw', 9.4), (('name_board', 'name_board_rib'), 'name_board_bolt', 11), ('name_board_rib', 'name_board_ubolt', 9), ('platform_chord_beam', 'chord_cleat_bolt', 17), ('deck2_plate', 'deck2_hatch_socket', 44, -40., 5.)]
COPE = [('knee_brace', ('brace_gusset_wall', 'brace_gusset_beam')), ('davit_boom_head', 'davit_sheave_pin'), ('davit_bracket_web', 'davit_column_ring'), ('davit_winch_frame', 'davit_winch_shaft'), ('deck_seal', 'deck_hanger'), ('grating_outer', 'lantern_post_bolt'), (('grating_outer', 'grating_inner', 'grating_davit'), ('boom_rest_bolt',)), ('srl_arm', 'srl_eye')]
FUSE = ['air_vent', 'd_ring', 'davit_cylinder', 'davit_hook', 'davit_slew_drive', 'davit_winch_gear', 'davit_winch_motor', 'fog_detector', 'lantern_cage', 'manhole_dog', 'rest_frame', 'riser_bar', 'tensioner_pump', 'cable_plug', 'hatch_stay', 'boom_rest_cradle', 'load_gate_hinge', 'rest_gate_hinge']
STEPS = [shellwork, joint, platform, railing, landing, marks, sea, davit, aids, decks, cables, rooms, safety, switching, wear, extras]
