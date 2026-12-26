"""Small real hardware as closed solids, millimetres. Draw nothing twice:  from kit import *
Everything is cached: the same call gives the same object back, so place it with .moved(Location) and never change it in place.
Lists of points are fine as arguments. Functions that make more than one body return a Compound; take the pieces with .solids().

WHERE THINGS SIT
  screws, nuts, washers  axis z. Bolt head sits on z = 0 and points up, shank goes down. Nut, washer, dome nut stand on z = 0. stud runs from 0 to L.
  bolt_circle            round z at height z; local x points outwards. line and grid: no turn; grid is centred.
  flange                 axis z, sealing face at z = 0, neck up. Returns (solid, bolt places, bolt size); the places lie on the back of the flange, for bolt() heads.
  pipe, hose, cable      through the points given.   elbow: starts at the origin going up z, bends towards +x.
  valve                  pipe along x, centre at the origin, lever on top (+z), ends at +-valve_length(d)/2
  p_clip, saddle, cable_tie   pipe along x with its centre at the origin; the wall it is fixed to is at z = -clip_height(d). Saddle pipes lie side by side in y, saddle_pitch(d) apart.
  gland, gauge, grease_nipple, eyebolt, lifting_lug, stop_button, junction_box, filter_bowl(hangs down)  stand on the plane z = 0. The dial looks along -y.
  plates, doors, louvres, labels, hinges, handles, latches, fans    lie in the xy plane, centred, and look up z. Turn them into place.
  angle, channel, ibeam, box, tray, gearbox, motor, pump      along x. Profiles run from x = 0 to L with the section centred (angle: corner at the origin). Tray floor at z = 0.
  motor                  shaft end at x = 0 pointing to -x, body from 0 to L, feet at z = -motor_height(d).   gearbox: output face at x = 0, body to L.
  lamp, lamp_lens        fixed to z = 0, hanging down, along x. The lens is a separate part so that it can shine.
  weld, ring_weld        a round bead on the line of the corner: half of it lies inside the plates on purpose. Leave beads out of overlap checks."""
import math, functools, warnings; warnings.filterwarnings('ignore')
from build123d import *
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism, BRepPrimAPI_MakeRevol
from OCP.gp import gp_Pnt, gp_Vec, gp_Ax1, gp_Dir
from OCP.TopoDS import TopoDS_Solid, TopoDS
def _so(s):
    """the kernel hands back a nameless shape: make it a solid again"""
    if isinstance(s, TopoDS_Solid): return s
    from OCP.TopExp import TopExp_Explorer; from OCP.TopAbs import TopAbs_SOLID
    return getattr(TopoDS, "Solid_s", getattr(TopoDS, "Solid", None))(TopExp_Explorer(s, TopAbs_SOLID).Current())

def _fz(a): return tuple(_fz(q) for q in a) if isinstance(a, (list, tuple)) or type(a).__name__ == 'ndarray' else tuple(a) if isinstance(a, Vector) else a
def part(f):
    c = functools.lru_cache(None)(f)
    @functools.wraps(f)
    def g(*a, **k): return c(*map(_fz, a), **{q: _fz(v) for q, v in k.items()})
    g.plain = f; return g
# ---- fast shapes
def _poly(p, close=True):
    m = BRepBuilderAPI_MakePolygon(); [m.Add(gp_Pnt(*map(float, q))) for q in p]; m.Close(); return m.Wire()
def _face(outer, *inner):
    m = BRepBuilderAPI_MakeFace(outer, True); [m.Add(w) for w in inner]; f = m.Face()
    if inner: from OCP.ShapeFix import ShapeFix_Face; x = ShapeFix_Face(f); x.FixOrientation(); x.Perform(); f = x.Face()
    return f
def _ext(f, v): return Solid(_so(BRepPrimAPI_MakePrism(f, gp_Vec(*map(float, v))).Shape()))
def _circ(r, z=0, x=0, y=0): return Wire([Edge.make_circle(r, Plane(origin=(x, y, z)))]).wrapped
def prism(pts, h, z=0.):
    """outline in xy, pushed up by h"""
    return _ext(_face(_poly([(*p, z) for p in pts])), (0, 0, h))
def rev(rz):
    """(radius, z) outline turned round z"""
    f = _face(_poly([(r, 0, z) for r, z in rz])); return Solid(_so(BRepPrimAPI_MakeRevol(f, gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))).Shape()))
def cyl(r, h, z=0., x=0., y=0.): return Solid.make_cylinder(r, h, Plane(origin=(x, y, z)))
def rod(p, q, r): p, q = Vector(*p), Vector(*q); return Solid.make_cylinder(r, (q-p).length, Plane(origin=p, z_dir=q-p))
def tube(R, r, h, z=0.): return rev([(r, z), (R, z), (R, z+h), (r, z+h)])
def cube(x0, x1, y0, y1, z0, z1): return Solid.make_box(x1-x0, y1-y0, z1-z0, Plane(origin=(x0, y0, z0)))
def _hex(af, h, z=0.): return prism([(af/3**.5*math.cos(math.radians(60*i)), af/3**.5*math.sin(math.radians(60*i))) for i in range(6)], h, z)
@functools.lru_cache(None)
def _hexc(af, h, z=0., both=False):
    """hexagon with the turned chamfer of a real head or nut"""
    R = af/3**.5*1.001; c = (R-af/2*.95); k = c*.55
    return _one(_hex(af, h, z) & rev([(0, z), (af/2*.95, z), (R, z+k), (R, z+h-k), (af/2*.95, z+h), (0, z+h)] if both else [(0, z), (R, z), (R, z+h-k), (af/2*.95, z+h), (0, z+h)]))
def _one(s): q = s.solids(); return q[0] if len(q) == 1 else Compound(children=list(q))
def _all(*s):
    o = []
    for q in s: o += list(q.solids()) if hasattr(q, 'solids') else [z for x in q for z in x.solids()]
    return Compound(children=o)
X = Location((0, 0, 0), (0, 90, 0))                              # turns a part drawn along z to lie along x
# ---- screws
AF = lambda d: 1.5*d if d > 14 else 1.62*d
@part
def bolt(d, L, head='hex'):
    c = .1*d; sh = [(0, -L), (d/2-c, -L), (d/2, -L+c)]
    if head == 'hex': return _one(_hexc(AF(d), .625*d, .03*d)+rev(sh+[(d/2, 0), (AF(d)*.47, 0), (AF(d)*.47, .031*d), (0, .031*d)]))
    if head == 'socket': return _one(rev(sh+[(d/2, 0), (.75*d, 0), (.75*d, .93*d), (.68*d, d), (0, d)])-_hex(.82*d, .6*d, .45*d))
    a = [(.95*d*math.cos(t), .55*d*math.sin(t)) for t in (0, .35, .7, 1.05)]
    return _one(rev(sh+[(d/2, 0)]+a+[(0, a[-1][1])])-_hex(.62*d, .5*d, .18*d))
@part
def washer(d): return tube(d, .54*d, .17*d)
@part
def nut(d): return _one(_hexc(AF(d), .8*d, 0, True)-cyl(d/2, 2*d, -d/2))
@part
def stud(d, L): c = .1*d; return rev([(0, 0), (d/2-c, 0), (d/2, c), (d/2, L-c), (d/2-c, L), (0, L)])
@part
def dome_nut(d): r = AF(d)*.47; return _one(_hexc(AF(d), .8*d)+rev([(0, .7*d)]+[(r*math.cos(t), .8*d+r*.95*math.sin(t)) for t in (0, .3, .6, .9, 1.2, 1.45)]+[(0, .8*d+r*.95)]))
# ---- places
def bolt_circle(r, n, z=0, start=0): return [Location((r*math.cos(a), r*math.sin(a), z), (0, 0, math.degrees(a))) for a in (math.radians(start)+2*math.pi*i/n for i in range(int(n)))]
def line(n, p0, p1): p, q = Vector(*p0), Vector(*p1); return [Location(p+(q-p)*(i/(n-1) if n > 1 else .5)) for i in range(n)]
def grid(nx, ny, dx, dy): return [Location(((i-(nx-1)/2)*dx, (j-(ny-1)/2)*dy, 0)) for i in range(nx) for j in range(ny)]
def put(p, places): """the same part at every place"""; return [p.moved(l) for l in places]
# ---- pipes and cables
def _path(pts, bend):
    """straight lines with every corner rounded, as tight as the legs demand"""
    p = [Vector(*q) for q in pts]; p = [q for i, q in enumerate(p) if i == 0 or (q-p[i-1]).length > 1e-6]; e = []; a = p[0]
    for i in range(1, len(p)-1):
        u, v = (p[i]-p[i-1]).normalized(), (p[i+1]-p[i]).normalized(); th = math.acos(max(-1, min(1, u.dot(v))))
        if th < 1e-3: continue
        t = min(bend*math.tan(th/2), .49*(p[i]-p[i-1]).length if i > 1 else .95*(p[i]-p[i-1]).length, .49*(p[i+1]-p[i]).length if i < len(p)-2 else .95*(p[i+1]-p[i]).length); r = t/math.tan(th/2)
        s, f = p[i]-u*t, p[i]+v*t; w = (v-u).normalized(); m = p[i]+w*(r/math.cos(th/2)-r); (s-a).length > 1e-6 and e.append(Edge.make_line(a, s)); e.append(Edge.make_three_point_arc(s, m, f)); a = f
    if (p[-1]-a).length > 1e-6: e.append(Edge.make_line(a, p[-1]))
    return Wire(e) if len(e) > 1 else Wire([e[0]])
def _sweep(w, d, wall=None):
    t = w.tangent_at(0) if hasattr(w, 'tangent_at') else w % 0; o = w.position_at(0); pl = Plane(origin=o, z_dir=t); c = lambda r: Wire([Edge.make_circle(r, pl)]).wrapped
    f = _face(c(d/2)) if not wall else _face(c(d/2), c(d/2-wall)); s = Solid(_so(BRepOffsetAPI_MakePipe(w.wrapped, f).Shape()))
    if s.volume < 0: s = Solid(_so(s.wrapped.Reversed()))
    return s
@part
def pipe(points, d, bend=None, wall=None): return _sweep(_path(points, bend or 1.5*d), d, wall)
def _dir(p, q): return (Vector(*q)-Vector(*p)).normalized()
@part
def hose(points, d):
    a, b = _dir(points[0], points[1]), _dir(points[-2], points[-1]); L = 1.9*d; p, q = Vector(*points[0]), Vector(*points[-1]); m = [Vector(*x) for x in points[1:-1]]
    s = _sweep(Wire([Edge.make_spline([p+a*L, *m, q-b*L], tangents=[a, b])]), d); f = rev([(0, 0), (.42*d, 0), (.42*d, .5*d), (.66*d, .5*d), (.7*d, .62*d), (.7*d, 1.72*d), (.62*d, L), (0, L)]); h = _one(_hexc(1.45*d, .42*d, .04*d, True)-cyl(.421*d, d))
    return _all(s, *[x.moved(Plane(origin=o, z_dir=z).location) for o, z in ((p, a), (q, b*-1)) for x in (f, h)])
@part
def cable(points, d): return _sweep(_path(points, 5*d), d)
@part
def bundle(points, d, n):
    """n cables side by side. Straight runs and arcs only (splines crashed the kernel on long bent runs); each run is a little wavy"""
    p = [Vector(*q) for q in points]; p = [q for i, q in enumerate(p) if i == 0 or (q-p[i-1]).length > 1e-6]; T = [(b-a).normalized() for a, b in zip(p, p[1:])]
    u = T[0].cross(Vector(0, 0, 1)); U = [(u if u.length > .1 else T[0].cross(Vector(1, 0, 0))).normalized()]
    for a, b in zip(T, T[1:]):                               # carry the cross direction round the corner without a twist
        ax = a.cross(b); u = U[-1]
        if ax.length > 1e-6: th = math.atan2(ax.length, a.dot(b)); ax = ax.normalized(); u = u*math.cos(th)+ax.cross(u)*math.sin(th)+ax*(ax.dot(u)*(1-math.cos(th)))
        U.append((u-b*u.dot(b)).normalized())
    V = [t.cross(u) for t, u in zip(T, U)]; bend = 6*d+2*d*math.sqrt(n); o = []
    hexes = sorted(((i+j/2, j*3**.5/2) for i in range(-9, 10) for j in range(-9, 10)), key=lambda q: (round(q[0]**2+q[1]**2, 6), math.atan2(q[1], q[0])))[:n]
    for c, (x, y) in enumerate(hexes):
        off = lambda i, w=0.: U[i]*(d*(1.13*x+w*math.sin(2.4*c+1.7*i+9*w)))+V[i]*(d*(1.13*y+w*math.cos(4.1*c+i))); q = [p[0]+off(0)]
        for i in range(len(T)):
            L = (p[i+1]-p[i]).length; m = int(L/(140*d)) if L > 90*d else 0
            for k in range(1, m+1): q.append(p[i]+T[i]*(L*(k-.5+.35*math.sin(3.1*c+k))/m if m > 1 else L/2)+U[i]*(d*(1.13*x+.055*math.sin(1.9*k+2.4*c)))+V[i]*(d*(1.13*y+.055*math.cos(1.3*k+4.1*c))))
            if i < len(T)-1:                                 # the parallel lines of two runs meet in the plane that halves the corner
                a = p[i+1]+off(i); h = T[i]+T[i+1]; h = h.normalized() if h.length > 1e-6 else T[i]; q.append(a+T[i]*((p[i+1]-a).dot(h)/T[i].dot(h)))
            else: q.append(p[-1]+off(i))
        o.append(_sweep(_path(q, bend), d))
    return o
_FL = ((20, 12, 4), (60, 16, 4), (110, 16, 8), (160, 20, 8), (260, 20, 12), (330, 24, 12), (420, 24, 16), (560, 27, 20), (1e9, 30, 24))
def _flange_dims(d, n=None):
    b, m = next((b, m) for lim, b, m in _FL if d <= lim); n = n or m; pc = d+2*b+max(14, .12*d); pc = max(pc, n*2.4*b/math.pi); return b, n, pc, pc+2.1*b, 10+.05*d+.35*b
@part
def flange(d_pipe, n=None):
    d = d_pipe; b, n, pc, D, t = _flange_dims(d, n); w = max(2.5, .035*d); L = bolt_circle(pc/2, n, start=180/n)
    f = _face(_circ(D/2, 2), _circ(d/2-w, 2), *[_circ(b*.56, 2, l.position.X, l.position.Y) for l in L]); s = _ext(f, (0, 0, t-2))
    s = s+rev([(d/2-w, 0), (pc/2-b*.95, 0), (pc/2-b*.95, 2.01), (d/2-w, 2.01)])+rev([(d/2-w, t-.01), (d/2+w*2.2, t-.01), (d/2, t+.22*d+8), (d/2-w, t+.22*d+8)])
    return _one(s), [l*Location((0, 0, t)) for l in L], b
@part
def elbow(d, R, angle):
    f = _face(Wire([Edge.make_circle(d/2, Plane.XY)]).wrapped); return Solid(_so(BRepPrimAPI_MakeRevol(f, gp_Ax1(gp_Pnt(R, 0, 0), gp_Dir(0, 1, 0)), math.radians(angle)).Shape()))
def valve_length(d): return 2.6*d+20
@part
def valve(d):
    L = valve_length(d)/2; R = .5*d; h = _hexc(1.5*d+4, .55*d, 0, True); b = rev([(R*.7, -L), (.66*d, -L), (.66*d, -.72*d)]+[(1.02*d*math.cos(t), .98*d*math.sin(t)) for t in (-.8, -.5, -.2, .2, .5, .8)]+[(.66*d, .72*d), (.66*d, L), (R*.7, L)]).moved(X)
    e = [_one(h-cyl(.661*d, d)).moved(Location((s, 0, 0), (0, 90, 0))) for s in (-L, L-.55*d)]; z = 1.02*d
    st = rev([(0, z-.05*d), (.3*d, z-.05*d), (.3*d, z+.3*d), (.18*d, z+.3*d), (.18*d, z+.62*d), (0, z+.62*d)]); w = .17*d; t = max(3, .08*d); zz = z+.34*d
    lv = _ext(_face(_poly([(-.3*d, -w, zz), (-.3*d, -w, zz+t), (1.1*d, -w, zz+t), (1.5*d, -w, zz+t+.35*d), (3.4*d, -w, zz+t+.35*d), (3.4*d, -w, zz+.35*d), (1.5*d+t*.4, -w, zz+.35*d), (1.1*d+t*.4, -w, zz)])), (0, 2*w, 0))-cyl(.181*d, 2*d, z)
    return _all(b, *e, st, lv, cyl(.3*d, .1*d, z+.62*d))
@part
def gauge():
    c = [(0, 0), (31, 0), (34, 3), (34, 26), (31, 30), (28.5, 30), (28.5, 27), (0, 27)]; T = Location((0, 14, 74), (90, 0, 0)); dial = rev(c)
    nd = prism([(-1.2, -6), (1.2, -6), (.4, 21), (-.4, 21)], .8, 27.3).moved(Location((0, 0, 0), (0, 0, 50))); tk = [cube(-.6, .6, 22.5, 26, 27, 27.4).moved(Location((0, 0, 0), (0, 0, a))) for a in range(-135, 136, 27)]
    return _all(rev([(0, 0), (6, 0), (6, 8), (9.5, 8), (9.5, 19), (7, 19), (7, 40.2), (0, 40.2)]), *[q.moved(T) for q in (dial, nd, *tk)])
@part
def filter_bowl(d): return _all(rev([(0, 0), (.62*d, 0), (.62*d, -.42*d), (.5*d, -.5*d), (0, -.5*d)]), rev([(0, -.5*d), (.55*d, -.5*d), (.55*d, -.62*d), (.48*d, -.62*d), (.48*d, -1.75*d), (.4*d, -1.9*d), (.12*d, -1.96*d), (0, -1.96*d)]), _hex(.34*d, .14*d, -2.1*d), *[cube(.48*d, .56*d, -.05*d, .05*d, -1.6*d, -.72*d).moved(Location((0, 0, 0), (0, 0, a))) for a in range(0, 360, 45)])
# ---- clamps
def clip_height(d): return .5*d+max(6, .14*d)
def saddle_pitch(d): return d+max(12, .3*d)
def _bs(d): return 6 if d < 26 else 8 if d < 50 else 10 if d < 90 else 12 if d < 160 else 16
@part
def p_clip(d):
    t = max(1.6, .035*d); w = max(12, .4*d); r = d/2+.05; b = _bs(d); H = clip_height(d); y1 = r+t+2.6*b; z = -H; c = math.asin(min(.95, (H-t-.3)/(r+t))) if H-t < r+t else 1.2
    o = [((r+t)*math.cos(a), (r+t)*math.sin(a)) for a in [math.pi+c-i*(math.pi+c+math.pi/2*.0+c)/24 for i in range(25)]]; i_ = [(r*math.cos(a), r*math.sin(a)) for a in [-c+i*(math.pi+2*c)/24 for i in range(25)]]
    q = None
    ring = _one(tube(r+t, r, w).moved(X).moved(Location((-w/2, 0, 0)))); foot = cube(-w/2, w/2, r*.55, y1, z, z+t); up = cube(-w/2, w/2, r+t*.15, r+t*1.1, z+t*.5, 0)
    s = _one(ring+foot+up-cyl(b*.55, 40, z-5, 0, r+t+1.4*b)) if up else ring
    return _all(s, bolt(b, 1.6*b+t).moved(Location((0, r+t+1.4*b, z+t))))
@part
def saddle(d, n=1):
    p = saddle_pitch(d); b = _bs(d); w = max(24, .55*d); y = (n-1)*p/2; Y = y+d/2+2.4*b; H = clip_height(d); top = .5*d+max(5, .12*d); ho = [cyl(d/2+.05, w+2, -w/2-1, 0, 0).moved(X).moved(Location((0, -y+i*p, 0))) for i in range(n)]
    lo, hi = cube(-w/2, w/2, -Y, Y, -H, -.6), cube(-w/2, w/2, -Y, Y, .6, top)
    for h in ho: lo, hi = lo-h, hi-h
    bs = [Location((0, s*(Y-1.2*b), 0)) for s in (1, -1)]; lo, hi = _one(lo), _one(hi); t = max(3, .06*d)
    hl = [cyl(b*.56, 4*H, -2*H).moved(l) for l in bs]; lo, hi, pl = _one(lo-hl), _one(hi-hl), _one(cube(-w/2, w/2, -Y, Y, top, top+t)-hl)
    return _all(lo, hi, pl, *[bolt(b, top+t+H).moved(l*Location((0, 0, top+t))) for l in bs])
@part
def cable_tie(d): w = max(3.5, .09*d); t = max(1.2, .03*d); return _all(tube(d/2+t, d/2+.02, w).moved(X).moved(Location((-w/2, 0, 0))), cube(-w*.8, w*.8, -w*.8, w*.8, d/2+t, d/2+t+1.1*w), cube(-w*.4, w*.4, w*.8, w*.8+1.6*w, d/2+t+.35*w, d/2+t+.6*w))
@part
def gland(d): r = d/2+.05; return _all(_one(_hexc(1.75*d+4, .5*d+3)-cyl(r, 9*d, -d)), _one(_hexc(1.6*d+4, .45*d+3, .5*d+3)+rev([(r, .95*d+5.5), (.8*d+1.7, .95*d+5.5), (.72*d+1, 1.25*d+6), (.56*d+1, 1.45*d+6), (r, 1.45*d+6)])-cyl(r, 9*d, -d)))
# ---- profiles and plates
def _prof(yz, L): return _ext(_face(_poly([(0, y, z) for y, z in yz])), (L, 0, 0))
def _rnd(cx, cy, r, a0, a1, n=4): return [(cx+r*math.cos(math.radians(a0+(a1-a0)*i/n)), cy+r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
@part
def angle(L, a, t): return _prof([(0, 0), (a, 0), (a, t*.6), (a-t*.4, t), *_rnd(2*t, 2*t, t, 270, 180, 3), (t, a-t*.4), (t*.6, a), (0, a)], L)
@part
def channel(L, h, b, t): return _prof([(0, -h/2), (b, -h/2), (b, -h/2+t), *_rnd(2*t, -h/2+2*t, t, 270, 180, 3), *_rnd(2*t, h/2-2*t, t, 180, 90, 3), (b, h/2-t), (b, h/2), (0, h/2)], L)
@part
def ibeam(L, h, b, tw, tf):
    r = min(1.2*tw, .1*h); q = [(-b/2, -h/2), (b/2, -h/2), (b/2, -h/2+tf), *_rnd(tw/2+r, -h/2+tf+r, r, 270, 180, 3), *_rnd(tw/2+r, h/2-tf-r, r, 180, 90, 3), (b/2, h/2-tf), (b/2, h/2), (-b/2, h/2), (-b/2, h/2-tf), *_rnd(-tw/2-r, h/2-tf-r, r, 90, 0, 3), *_rnd(-tw/2-r, -h/2+tf+r, r, 0, -90, 3), (-b/2, -h/2+tf)]
    return _prof(q, L)
def _rr(a, b, r, n=4): return _rnd(a/2-r, b/2-r, r, 0, 90, n)+_rnd(-a/2+r, b/2-r, r, 90, 180, n)+_rnd(-a/2+r, -b/2+r, r, 180, 270, n)+_rnd(a/2-r, -b/2+r, r, 270, 360, n)
@part
def box(L, a, b, t): w = lambda q: _poly([(0, y, z) for y, z in q]); return _ext(_face(w(_rr(a, b, 2*t)), w(_rr(a-2*t, b-2*t, t))), (L, 0, 0))
@part
def plate(L, w, t, r): return prism(_rr(L, w, min(r, .49*min(L, w)), 6), t) if r > 0 else cube(-L/2, L/2, -w/2, w/2, 0, t)
@part
def tray(L, w=300):
    s = [_prof([(-c*(w/2+1.5), 0), (-c*(w/2+1.5), 60), (-c*(w/2-12), 60), (-c*(w/2-12), 58.5), (-c*w/2, 58.5), (-c*w/2, 1.5), (-c*(w/2-12), 1.5), (-c*(w/2-12), 0)], L) for c in (1, -1)]; n = max(1, round(L/250))
    return _all(*s, *[cube(L*(i+.5)/n-15, L*(i+.5)/n+15, -w/2, w/2, 1.5, 13) for i in range(n)])
@part
def bracket(a, b, w, t):
    s = _ext(_face(_poly([(0, -w/2, 0), (a, -w/2, 0), (a, -w/2, t), (t, -w/2, t), (t, -w/2, b), (0, -w/2, b)])), (0, w, 0)); s = s+_ext(_face(_poly([(t*.9, -t/2, t*.9), (a*.88, -t/2, t*.9), (a*.88, -t/2, t*1.8), (t*1.8, -t/2, b*.88), (t*.9, -t/2, b*.88)])), (0, t, 0)); d = max(6, min(w*.13, 26))
    for y in (-w*.32, w*.32): s = s-cyl(d*.55, 4*t, -t, a*.66, y)-rod((-t, y, b*.66), (3*t, y, b*.66), d*.55)
    return _one(s)
@part
def grating(L, w, pitch=40):
    """bearing bars 5 x 30 along x, twisted bars every 100 across: cut out of one plate, so a single solid"""
    ny, nx = max(1, round((w-5)/pitch)), max(1, round((L-6)/100)); py, px = (w-5)/ny, (L-6)/nx; f = []
    for i in range(nx):
        for j in range(ny): x, y = -L/2+3+i*px, -w/2+2.5+j*py; f.append(_poly([(x+3, y+2.5, 0), (x+3, y+py-2.5, 0), (x+px-3, y+py-2.5, 0), (x+px-3, y+2.5, 0)]))
    m = BRepBuilderAPI_MakeFace(_poly([(-L/2, -w/2, 0), (L/2, -w/2, 0), (L/2, w/2, 0), (-L/2, w/2, 0)]), True); [m.Add(q) for q in f]; return _ext(m.Face(), (0, 0, 30))
# ---- doors and their hardware, in the xy plane, looking up z
@part
def hinge(L):
    r = max(4, .07*L); k = L/5; o = [_one(cube(s*r*.2 if s > 0 else -3.2*r-r*.2, 3.2*r+r*.2 if s > 0 else -r*.2, -L/2, L/2, 0, r*.45)-[cyl(r*.4, 9*r, -r, s*2.2*r, y) for y in (-L*.33, 0, L*.33)]) for s in (1, -1)]
    return _all(*o, *[rod((0, -L/2+i*k+.3, r*1.05+r*.4), (0, -L/2+(i+1)*k-.3, r*1.05+r*.4), r*.98) for i in range(5)], *[rev([(0, 0), (r*.4, 0), (r*.8, r*.45), (r*.5, r*.7), (0, r*.7)]).moved(Location((s*2.2*r, y, 0))) for s in (1, -1) for y in (-L*.33, 0, L*.33)])
@part
def handle(L): d = max(8, .09*L); h = max(36, .32*L); return _all(pipe([(-L/2, 0, .4*d), (-L/2, 0, h), (L/2, 0, h), (L/2, 0, .4*d)], d, 1.6*d), *[rev([(0, 0), (d, 0), (d, .28*d), (.7*d, .4*d), (0, .4*d)]).moved(Location((s*L/2, 0, 0))) for s in (1, -1)])
@part
def latch(): return _all(plate(34, 130, 4, 16), cyl(13, 10, 4), _one(prism(_rr(24, 118, 11), 9, 14).moved(Location((0, -30, 0)))-cyl(3, 30, 0, 0, -78)), _one(cyl(8, 3, 23)-_hex(8, 9, 21)))
@part
def louvre(w, h, n):
    p = (h-24)/n; f = _ext(_face(_poly([(*q, 0) for q in _rr(w, h, 5)]), _poly([(*q, 0) for q in _rr(w-24, h-24, 2)])), (0, 0, 3))
    s = _ext(_face(_poly([(-w/2+12, -p*.55, 0), (-w/2+12, -p*.55, 1.5), (-w/2+12, p*.35, 14), (-w/2+12, p*.42, 14), (-w/2+12, p*.42, 12.5), (-w/2+12, -p*.45, 0)])), (w-24, 0, 0)); return _all(f, *[s.moved(Location((0, -h/2+12+(i+.55)*p, 0))) for i in range(n)])
@part
def door(w, h):
    s = _ext(_face(_poly([(*q, 0) for q in _rr(w, h, 6)])), (0, 0, 25)); s = _one(s-cube(-w/2+2, w/2-2, -h/2+2, h/2-2, -1, 23)); r = [cube(x-20, x+20, -h/2+14, h/2-14, 19, 23) for x in (0,) if w > 300]
    lip = _ext(_face(_poly([(*q, 0) for q in _rr(w-4.1, h-4.1, 4)]), _poly([(*q, 0) for q in _rr(w-40, h-40, 4)])), (0, 0, 2)); return _all(s, lip, *r)
@part
def data_plate(w, h): m = min(w, h)*.09; return _all(plate(w, h, 1.2, m*.6), *[rev([(0, 1.2), (m*.42, 1.2), (m*.36, 1.2+m*.2), (0, 1.2+m*.3)]).moved(Location((s*(w/2-m), t*(h/2-m), 0))) for s in (1, -1) for t in (1, -1)], *[cube(-w*.36, w*(.3-.17*(i % 3 == 1)), h*(.26-.13*i)-h*.022, h*(.26-.13*i)+h*.022, 1.2, 1.4) for i in range(5)])
@part
def label(w, h): return plate(w, h, .6, min(w, h)*.12)
# ---- things that stand on a face
@part
def eyebolt(d): R = 1.15*d; r = .34*d; return _one(rev([(0, -1.6*d), (.42*d, -1.6*d), (.5*d, -1.5*d), (.5*d, 0), (d, 0), (d, .28*d), (.6*d, .5*d), (.45*d, .62*d), (0, .62*d)])+Solid.make_torus(R, r, Plane(origin=(0, 0, .5*d+R), z_dir=(0, 1, 0))))
@part
def lifting_lug(h): w = 1.1*h; t = .16*h; o = [(-w/2, 0), (w/2, 0), *_rnd(0, .62*h, .38*h, 0, 180, 12)]; return _one(_ext(_face(_poly([(x, -t/2, z) for x, z in o])), (0, t, 0))-rod((0, -h, .64*h), (0, h, .64*h), .17*h))
@part
def grease_nipple(): return _one(_hexc(10, 5, 0, True)+rev([(0, -7), (3.7, -7), (4, -6), (4, 0), (4, 5), (3.1, 6.5), (2.4, 9), (3.2, 10.5), (3.2, 12.2), (1.6, 13.8), (0, 13.8)]))
@part
def lamp(L):
    b = _prof([(-55, 0), (55, 0), (60, -14), (60, -44), (50, -44), (50, -40), (-50, -40), (-50, -44), (-60, -44), (-60, -14)], L-24).moved(Location((-L/2+12, 0, 0))); e = [_prof([(-58, 0), (58, 0), (63, -14), (63, -47), (52, -70), (-52, -70), (-63, -47), (-63, -14)], 12).moved(Location((x, 0, 0))) for x in (-L/2, L/2-12)]
    return _all(b, *e, *[cube(x-9, x+9, s*60-(3 if s < 0 else 0), s*60+(3 if s > 0 else 0), -46, -24) for x in (-L*.3, 0, L*.3) for s in (1, -1)], gland(12).moved(Location((L/2, 0, -28), (0, 90, 0))))
@part
def lamp_lens(L): return _prof([(-49.5, -40.3), (49.5, -40.3), (49.5, -52), *[(47*math.cos(t), -52-17*math.sin(t)) for t in (.3, .7, 1.1, math.pi/2, 2.04, 2.44, 2.84)], (-49.5, -52)], L-25).moved(Location((-L/2+12.5, 0, 0)))
@part
def junction_box(a, b, c):
    k = min(a, b); m = max(7, .07*k); s = max(4, .035*k); return _all(plate(a, b, .78*c, .05*k), plate(a*.995, b*.995, .2*c, .05*k).moved(Location((0, 0, .8*c))), plate(a*.97, b*.97, .02*c, .04*k).moved(Location((0, 0, .78*c))),
        *[rev([(0, c), (s, c), (s*.9, c+s*.4), (0, c+s*.55)]).moved(Location((i*(a/2-m), j*(b/2-m), 0))) for i in (1, -1) for j in (1, -1)], *[_one(plate(.16*k, .22*k, 3, .05*k)-cyl(.03*k, 9, -3)).moved(Location((i*(a/2+.08*k), j*b*.3, 0))) for i in (1, -1) for j in (1, -1)])
@part
def stop_button(): return _all(plate(72, 72, 46, 7), plate(70, 70, 18, 7).moved(Location((0, 0, 46))), rev([(0, 64), (15, 64), (15, 78), (0, 78)]), rev([(0, 78), (15, 78), (20, 81), (20, 90), (17, 95), (8, 98), (0, 98.5)]), *[rev([(0, 64), (3, 64), (2.6, 66), (0, 66.5)]).moved(Location((i*27, j*27, 0))) for i in (1, -1) for j in (1, -1)])
# ---- machines
@part
def fan(d):
    R = d/2; w = .22*d; c = .012*d+2; ho = _ext(_face(_poly([(*q, 0) for q in _rr(1.12*d, 1.12*d, .05*d)]), _circ(R)), (0, 0, 3)); sh = rev([(R, 3), (R+3, 3), (R+3, w), (R, w)]); hub = rev([(0, .05*w), (.17*d, .05*w), (.17*d, .62*w), (.12*d, .8*w), (0, .8*w)]); b = []
    for i in range(7):
        s = _ext(_face(_poly([(.165*d, -.07*d, 0), (.47*d, -.1*d, 0), (.485*d, .02*d, 0), (.46*d, .12*d, 0), (.165*d, .07*d, 0)])), (0, 0, max(2, .012*d))); b.append(s.moved(Location((0, 0, .38*w), (0, 0, 360/7*i))*Location((0, 0, 0), (28, 0, 0))))
    g = [Solid.make_torus(R*k, c/2, Plane(origin=(0, 0, w+c/2))) for k in (.2, .36, .52, .68, .84, .985)]; sp = [rod((.1*d, 0, w+1.45*c), (R*.985, 0, w+1.45*c), c/2).moved(Location((0, 0, 0), (0, 0, a))) for a in range(0, 360, 60)]
    return _all(ho, sh, hub, *b, *g, *sp, *[bolt(6 if d < 500 else 8, 14).moved(l*Location((0, 0, 3))) for l in grid(2, 2, 1.03*d, 1.03*d)])
def motor_height(d): return .56*d
@part
def motor(d, L):
    r = d/2; n = 32; fi = [(q*math.cos(a), q*math.sin(a)) for i in range(n) for q, a in ((.84*r, 2*math.pi*(i-.27)/n), (r, 2*math.pi*(i-.15)/n), (r, 2*math.pi*(i+.15)/n), (.84*r, 2*math.pi*(i+.27)/n))]; H = motor_height(d); z = lambda s: s.moved(X)
    sh = rev([(0, -.28*L), (.1*d, -.28*L), (.11*d, -.27*L), (.11*d, 0), (0, 0)]); fe = rev([(0, 0), (.38*r, 0), (.4*r, .015*L), (1.12*r, .02*L), (1.12*r, .07*L), (.86*r, .1*L), (.86*r, .12*L), (0, .12*L)]); be = rev([(0, .74*L), (.92*r, .74*L), (.92*r, .78*L), (0, .78*L)]); co = rev([(0, .78*L), (1.0*r, .78*L), (1.0*r, .96*L), (.9*r, L), (0, L)])
    ft = [_one(cube(x-.08*L, x+.08*L, s*.2*d if s > 0 else -.52*d, .52*d if s > 0 else s*.2*d, -H, -H+.05*d)-cyl(.03*d, d, -d, x, s*.44*d)) for x in (.24*L, .64*L) for s in (1, -1)]; rb = [cube(x-.02*L, x+.02*L, -.3*d, .3*d, -H+.05*d, -.44*d) for x in (.24*L, .64*L)]
    k = .3*L; return _all(z(sh), z(fe), z(prism(fi, .62*L, .12*L)), z(be), z(co), *ft, *rb, *[],
        plate(k, .42*d, .2*d, .03*d).moved(Location((.42*L, 0, .5*d))), plate(k*1.04, .45*d, .03*d, .03*d).moved(Location((.42*L, 0, .7*d))), *[gland(max(12, .07*d)).moved(Location((.42*L+x*k, .21*d, .6*d), (-90, 0, 0))) for x in (-.25, .25)], Solid.make_torus(.07*d, .018*d, Plane(origin=(.18*L, 0, .5*d+.08*d), z_dir=(0, 1, 0))), data_plate(.24*L, .14*d).moved(Location((.42*L, -.21*d, .6*d), (90, 0, 0))))
@part
def gearbox(d, L):
    r = d/2; q = [(0, 0), (r, 0), (r, .08*L), (.84*r, .08*L), (.84*r, .34*L), (.96*r, .34*L), (.96*r, .4*L), (.78*r, .4*L), (.78*r, .66*L), (.9*r, .66*L), (.9*r, .72*L), (.68*r, .72*L), (.68*r, .94*L), (.82*r, .94*L), (.82*r, L), (0, L)]; b = max(6, .045*d); o = [rev(q).moved(X)]
    for x, R, n, s in ((.08*L, .92*r, 16, 1), (.4*L, .875*r, 20, 1), (.72*L, .8*r, 20, 1)): o += [bolt(b if x < .2*L else b*.75, .06*L).moved(Location((x, 0, 0), (a, 0, 0))*Location((0, 0, R), (0, 90, 0))) for a in [360*i/n for i in range(n)]]
    o = o[:1]+[_hexc(AF(k), .625*k).moved(Location((x, 0, 0), (a, 0, 0))*Location((0, 0, R), (0, 90, 0))) for x, R, n, k in ((.08*L, .92*r, 16, b), (.4*L, .87*r, 20, .75*b), (.72*L, .79*r, 20, .75*b)) for a in [360*i/n for i in range(n)]]
    o += [cube(.1*L, .33*L, s*.8*r-.03*d, s*.8*r+.03*d, -.02*d, .02*d) for s in ()]+[_hexc(1.6*b, .8*b).moved(Location((.53*L, 0, .775*r))), eyebolt(max(8, .05*d)).moved(Location((.2*L, 0, .84*r)))]; return _all(*o)
@part
def pump(d):
    """volute along x: suction flange at x = 0 looking to -x, discharge up, d = suction pipe size"""
    fs, L1, b1 = flange(d); fd, L2, b2 = flange(.8*d); r = 1.55*d; t = _flange_dims(d)[4]; t2 = _flange_dims(.8*d)[4]; v = rev([(0, 0), (.52*d, 0), (.52*d, .3*d), (.8*d, .5*d), (r, .55*d), (r, 1.25*d), (.9*d, 1.4*d), (.7*d, 1.7*d), (0, 1.7*d)]).moved(X); x0 = t+.22*d+8
    a = Location((x0, 0, 0))*X; F = Location((0, 0, 0), (0, 90, 0)); zt = 2.5*d; o = [fs.moved(F), v.moved(Location((x0, 0, 0))), _one(cyl(.4*d, zt-t2-.22*.8*d-8, 0, x0+.9*d, .95*d)-v.moved(Location((x0, 0, 0)))), fd.moved(Location((x0+.9*d, .95*d, zt), (180, 0, 0)))]
    o += [_one(cube(x0+.65*d, x0+1.15*d, -1.1*d, 1.1*d, -2.2*d, -1.0*d)-v.moved(Location((x0, 0, 0)))), cube(x0+.5*d, x0+1.3*d, -1.35*d, 1.35*d, -2.3*d, -2.2*d)]+[_hexc(AF(.12*d), .08*d).moved(Location((x0+1.25*d, 0, 0), (q, 0, 0))*Location((0, 0, 1.4*d), (0, 90, 0))) for q in range(0, 360, 30)]
    return _all(*o)
# ---- beads, rings, springs, teeth
def _wave(r, i): return r*(1+(.07 if i % 2 else -.05))
@part
def weld(points, a):
    p = [Vector(*q) for q in points]; o = []
    for s, e in zip(p[:-1], p[1:]):
        L = (e-s).length; n = max(4, min(160, int(L/(.55*a)))); q = [Vector(_wave(a*.62, i), 0, L*i/n) for i in range(n+1)]; w = Wire([Edge.make_spline(q), Edge.make_line(q[-1], (0, 0, L)), Edge.make_line((0, 0, L), (0, 0, 0)), Edge.make_line((0, 0, 0), q[0])])
        o.append(Solid(_so(BRepPrimAPI_MakeRevol(_face(w.wrapped), gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))).Shape())).moved(Plane(origin=s, z_dir=e-s).location))
    return _all(*o) if len(o) > 1 else o[0]
@part
def ring_weld(r, a):
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    n = 2*max(6, min(36, int(math.pi*r/(1.1*a)))); o = []
    for h in (0, 1):
        t = BRepOffsetAPI_ThruSections(True, False, 1e-2)
        for i in range(n//2+1): k = i+h*n//2; b = 2*math.pi*k/n; t.AddWire(Wire([Edge.make_circle(_wave(a*.62, k), Plane(origin=(r*math.cos(b), r*math.sin(b), 0), x_dir=(0, 0, 1), z_dir=(-math.sin(b), math.cos(b), 0)))]).wrapped)
        t.CheckCompatibility(False); t.Build(); o.append(Solid(_so(t.Shape())))
    return _all(*o)
@part
def oring(d, s): return Solid.make_torus(d/2, s/2)
@part
def spring(d, L, n, wire):
    h = Edge.make_helix((L-wire)/n, L-wire, (d-wire)/2) if hasattr(Edge, 'make_helix') else Wire.make_helix((L-wire)/n, L-wire, (d-wire)/2).edges()[0]; w = Wire([h]); from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell; m = BRepOffsetAPI_MakePipeShell(w.wrapped); m.SetMode(True); m.Add(Wire([Edge.make_circle(wire/2, Plane(origin=w.position_at(0), z_dir=w.tangent_at(0)))]).wrapped); m.Build(); m.MakeSolid(); return Solid(_so(m.Shape())).moved(Location((0, 0, wire/2)))
@part
def gear_ring(r, n, m, b, inside=False):
    """n teeth of module m on pitch radius r, face width b from z = 0 up. Straight flanks with the angle of a real tooth"""
    s = -1 if inside else 1; q = []; g = 2*math.pi/n
    for i in range(n):
        for R, k in ((r-s*1.25*m, -.31), (r, -.245), (r+s*m, -.13), (r+s*m, .13), (r, .245), (r-s*1.25*m, .31)): q.append((R*math.cos(g*(i+k)), R*math.sin(g*(i+k)), 0))
    c = r+s*-4.5*m if not inside else r+4.5*m; return _ext(_face(_poly(q), _circ(c)) if not inside else _face(_circ(c), _poly(q)), (0, 0, b))
spline = gear_ring
TESTS = [('bolt', 24, 90), ('bolt', 16, 60, 'socket'), ('bolt', 10, 30, 'button'), ('washer', 24), ('nut', 24), ('stud', 24, 200), ('dome_nut', 16), ('pipe', [(0, 0, 0), (400, 0, 0), (400, 300, 0), (400, 300, 500)], 60), ('pipe', [(0, 0, 0), (400, 0, 0), (400, 300, 0)], 60, 90, 4),
 ('hose', [(0, 0, 0), (0, 0, 120), (200, 80, 260), (420, 0, 120), (420, 0, 0)], 25), ('cable', [(0, 0, 0), (900, 0, 0), (900, 700, 0), (900, 700, 600)], 40), ('bundle', [(0, 0, 0), (900, 0, 0), (900, 700, 0)], 18, 7), ('flange', 100), ('flange', 40), ('flange', 300), ('elbow', 80, 120, 90), ('valve', 50), ('gauge',), ('filter_bowl', 90),
 ('p_clip', 40), ('p_clip', 16), ('saddle', 48, 1), ('saddle', 30, 3), ('cable_tie', 60), ('gland', 30), ('tray', 2000, 300), ('bracket', 150, 200, 90, 10), ('angle', 1000, 60, 6), ('channel', 1000, 160, 65, 8), ('ibeam', 1000, 300, 150, 7, 11), ('box', 1000, 120, 80, 6), ('grating', 1000, 1000), ('plate', 300, 200, 10, 20), ('hinge', 100), ('handle', 160),
 ('latch',), ('louvre', 400, 300, 9), ('door', 600, 1800), ('data_plate', 160, 100), ('label', 80, 40), ('eyebolt', 20), ('lifting_lug', 90), ('grease_nipple',), ('lamp', 1200), ('lamp_lens', 1200), ('junction_box', 200, 150, 90), ('stop_button',), ('fan', 400), ('motor', 260, 420), ('gearbox', 400, 800), ('pump', 100), ('weld', [(0, 0, 0), (500, 0, 0), (500, 200, 0)], 8), ('ring_weld', 200, 8), ('oring', 100, 5), ('spring', 60, 160, 7, 8), ('gear_ring', 400, 80, 10, 60), ('gear_ring', 1000, 100, 20, 150, True)]
def test(names=()):
    import time
    bad = 0
    for n, *a in TESTS:
        if names and n not in names: continue
        t = time.time()
        try:
            s = globals()[n](*a); s = s[0] if isinstance(s, tuple) else Compound(children=s) if isinstance(s, list) else s; dt = time.time()-t; q = s.solids(); ok = s.is_valid and len(q) > 0 and all(x.is_valid and x.volume > 0 for x in q); b = s.bounding_box()
            closed = all(sh.wrapped.Closed() or __import__('OCP.BRep', fromlist=['BRep_Tool']).BRep_Tool.IsClosed_s(sh.wrapped) for x in q for sh in x.shells())
            print(f"{'ok  ' if ok and closed else 'BAD '} {n+str(tuple(a))[:44]:58s} {dt:5.2f} s {len(q):4d} solids {len(s.faces()):5d} faces  {[round(v) for v in (*b.min, *b.max)]}", flush=True); bad += not (ok and closed)
        except Exception as e: bad += 1; print('FAIL', n, a, repr(e)[:200], flush=True)
    print(bad, 'bad'); return bad
if __name__ == '__main__': import sys; sys.exit(1 if test(sys.argv[1:]) else 0)
