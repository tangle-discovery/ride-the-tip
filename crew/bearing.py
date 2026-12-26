"""Main bearing unit: hollow shaft, toroidal and spherical roller bearing, seals, fixed nose with everything in its bore, slip ring, grease lines and grease station.
Main dimensions of shaft, nose, rings, rollers and spacers are those of cad/drivetrain.py. All small hardware, seals, lines and cabinets are our own design: assumed.
Angles a: degrees round the shaft from +y (port) over up (90) to starboard (180) and down (270). The opened quarter is a = 0..90.
Grease and sensor lines reach the space between the bearings without a hole in the nose: round its front edge, then in grooves in the bores of locknut, front inner ring and spacer at the bottom, where the rings carry no load."""
import math, random, functools, hashlib
from build123d import *
from layout import P, S, FLOOR, MEZZ
from lib import Part, rev, tube, cyl, box, around
from drivetrain import bearing_geom
import kit
H = P.head; S = dict(S)                                          # H: the proposed larger set, see layout.py; None: as drawn today
def geom():
    """the roller sets: those of cad/params.py, or the proposed ones, whose rows stand off the middle by their angle"""
    if not H: return bearing_geom(P)
    d, l1, l2, n, a = H['rollers']; pr = (H['nose'][0]+H['shaft'][0])/2; return dict(bore=H['nose'][0], od=H['shaft'][0], pr=pr, d1=d, l1=l1, n1=n, d2=d, l2=l2, n2=n, w1=H['w1'], w2=H['w2'], beta=a)
if H: S.update(mb1=H['c1'], mb2=H['c2'], w1=H['w1'], w2=H['w2'], shaft_end=H['c2']+H['w2']/2+15, nose0=H['nose'][2], nflange0=H['disc'][1], nflange1=H['cone']['face'], sdisc0=H['disc'][0], sdisc1=H['disc'][1])
L = Location; rad = math.radians; B = geom(); C = lambda q: Compound(children=[z for x in q for z in (x.solids() if hasattr(x, 'solids') else x)])
No, Ni, Ro, Ri = (*H['nose'][:2], H['shaft'][1], H['shaft'][0]) if H else (1100., 1000., 1600., 1400.)
c1, w1, c2, w2, e = S['mb1'], S['w1'], S['mb2'], S['w2'], S['shaft_end']
f0, f1, n0, n1, n2 = S['flange0'], S['flange1'], S['nose0'], S['nflange0'], S['nflange1']
s0 = c1-w1/2; dF, dN, dR = s0-4660, No-1100, Ri-1400          # so far the places at the front bearing, on the nose and at the shaft's bore have moved from today's
pr = B['pr']; X90 = L((0, 0, 0), (0, 90, 0))
M0, M1 = c1+w1/2, c2-w2/2                                        # the space between the bearings, 5280..5870
def ax(s, r, a, d=1, spin=0): return L((s, 0, 0), (a, 0, 0))*L((0, r, 0), (0, 90*d, 0))*L((0, 0, 0), (0, 0, spin))   # kit part standing on a face that looks along the shaft (d = 1 rearwards)
def rd(s, r, a, d=1, spin=0): return L((s, 0, 0), (a, 0, 0))*L((0, r, 0), (-90*d, 0, 0))*L((0, 0, 0), (0, 0, spin))   # standing on a cylinder; local x stays along the shaft
def xc(s, r, a): return L((s, 0, 0), (a, 0, 0))*L((0, r, 0))      # parts drawn in shaft directions: x along, y out, z round
def ring(a, b, ri, ro, c=2.): return rev([(a+c, ri), (b-c, ri), (b, ri+c), (b, ro-c), (b-c, ro), (a+c, ro), (a, ro-c), (a, ri+c)])
def sec(pts, a0, a1):
    s = rev(pts, 'X', a1-a0); return s.moved(L((0, 0, 0), (a0, 0, 0)))
def secr(a, b, ri, ro, a0, a1, c=1.5): return sec([(a+c, ri), (b-c, ri), (b, ri+c), (b, ro-c), (b-c, ro), (a+c, ro), (a, ro-c), (a, ri+c)], a0, a1)
def reva(pts):
    """revolve an outline (axial, radius) where ('arc', a, r) makes a true arc through that point between its neighbours: one smooth face instead of facets"""
    e = []; q = pts+[pts[0]]; i = 0
    while i < len(q)-1:
        a = q[i]; b = q[i+1]
        if b[0] == 'arc': c = q[i+2]; e.append(Edge.make_three_point_arc((*a, 0), (b[1], b[2], 0), (*c, 0))); i += 2
        else: e.append(Edge.make_line((*a, 0), (*b, 0))); i += 1
    return revolve(make_face(Wire(e)), Axis.X)
def cp(s, r, a): return (s, r*math.cos(rad(a)), r*math.sin(rad(a)))
def path(pb):
    """wire through points, each corner with its own bend radius: lines and arcs only, so the sweep is quick and sure"""
    p = [Vector(*q) for q, _ in pb]; e = []; a = p[0]; m = len(p)
    for i in range(1, m-1):
        u, v = (p[i]-p[i-1]).normalized(), (p[i+1]-p[i]).normalized(); th = math.acos(max(-1, min(1, u.dot(v))))
        if th < 2e-3: continue
        t = min(pb[i][1]*math.tan(th/2), (.49 if i > 1 else .95)*(p[i]-p[i-1]).length, (.49 if i < m-2 else .95)*(p[i+1]-p[i]).length); r = t/math.tan(th/2)
        s, f = p[i]-u*t, p[i]+v*t; w = (v-u).normalized(); c = p[i]+w*(r/math.cos(th/2)-r)
        if (s-a).length > 1e-3: e.append(Edge.make_line(a, s))
        e.append(Edge.make_three_point_arc(s, c, f)); a = f
    if (p[-1]-a).length > 1e-3: e.append(Edge.make_line(a, p[-1]))
    return Wire(e)
def ctube(pts, d, bend=None, step=12):
    """tube bent round the shaft: points (s, r, angle); long ways round go along the circle"""
    b = bend or 3*d; o = [(cp(*pts[0]), b)]
    for (s, r, a), (s2, r2, a2) in zip(pts, pts[1:]):
        n = max(1, round(abs(a2-a)/step)); th = abs(a2-a)/n; f = lambda i: ((i+.5)/n)
        if abs(a2-a) > 3: o += [(cp(s+(s2-s)*f(i), (r+(r2-r)*f(i))/math.cos(rad(th/2)), a+(a2-a)*f(i)), 1e5) for i in range(n)]   # corners outside the circle, so that the arcs lie on it
        o.append((cp(s2, r2, a2), b))
    return thin(path(o), d)
def thin(w, d, n=0, step=26.):
    """tube with flat sides, one straight piece for each 26 degrees of a bend: a tenth of the triangles. The sides are turned along without twist"""
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    n = n or (8 if d < 11 else 10); P, T = [], []
    for e in w.edges() if len(w.edges()) > 1 else [w]:
        k = 1 if e.geom_type == GeomType.LINE else 40 if e.geom_type != GeomType.CIRCLE else max(1, math.ceil(math.degrees(e.length/e.radius)/step-1e-6))
        for i in range(k+1):
            q, t = e.position_at(i/k), e.tangent_at(i/k)
            if not P or (q-P[-1]).length > .02: P.append(q); T.append(t)
    u = T[0].cross(Vector(0, 0, 1)); u = (u if u.length > .1 else T[0].cross(Vector(1, 0, 0))).normalized(); m = BRepOffsetAPI_ThruSections(True, True); R = d/2
    for q, t in zip(P, T):
        u = (u-t*u.dot(t)).normalized(); v = t.cross(u); m.AddWire(kit._poly([tuple(q+u*(R*math.cos(2*math.pi*(i+.5)/n))+v*(R*math.sin(2*math.pi*(i+.5)/n))) for i in range(n)]))
    m.CheckCompatibility(False); m.Build(); s = Solid(kit._so(m.Shape())); return s if s.volume > 0 else Solid(kit._so(s.wrapped.Reversed()))
def _h(o, seen=None):
    """fingerprint of a shape function with everything it uses: unchanged solids come from the cache"""
    seen = set() if seen is None else seen
    if isinstance(o, functools.partial): return _h(o.func, seen)
    if hasattr(o, '__wrapped__'): o = o.__wrapped__
    if hasattr(o, 'co_code'): return (o.co_code, [_h(c, seen) for c in o.co_consts], o.co_names)
    if hasattr(o, '__code__'):
        if id(o) in seen or 'site-packages' in o.__code__.co_filename: return o.__name__
        seen.add(id(o)); g = o.__globals__; names = set(o.__code__.co_names)
        for c in o.__code__.co_consts: names |= set(getattr(c, 'co_names', ()))
        return (_h(o.__code__, seen), [_h(c.cell_contents, seen) for c in o.__closure__ or ()], repr(o.__defaults__), [(n, _h(g[n], seen) if hasattr(g[n], '__code__') else repr(g[n]) if isinstance(g[n], (int, float, str, dict, list, tuple)) and n not in ('OPEN', 'COAT', 'REPLACES') else '') for n in sorted(names) if n in g])
    if isinstance(o, (list, tuple)): return [_h(x, seen) for x in o]
    if hasattr(o, 'wrapped') and hasattr(o, 'volume'): return repr(o.volume)
    r = repr(o); return r if ' at 0x' not in r else type(o).__name__
def fingerprint(p): return 'bu'+hashlib.md5(repr(_h(p.shape)).encode()).hexdigest()[:12]
def drilled(shape, holes):
    def f():
        s = shape()
        for c, at in holes: k = c(); s = s-[k.moved(l) for l in at]
        return s
    return f
def vring(s, r, d=1, h=22, w=20):                                # V-ring: body on the ring at radius r, lip leaning towards d
    q = [(0, 0), (w*.62, 0), (w*.62, h*.55), (w*.45, h*.62), (w, h*1.02), (w*.93, h*1.1), (w*.2, h*.72), (0, h*.72)]; return rev([(s+d*x, r+y) for x, y in q])
def lipseal(s, r, R, w=20., d=1):                                # radial lip seal on radius r, seat R: rubber body with a lip that looks towards d; the spring lies in its groove
    q = [(0, R), (w, R), (w, R-3), (w*.42, R-4), (w*.36, r+13), (w*.8, r+12.5), (w*.86, r+9), (w*.98, r+8), (w, r+4), (w*.72, r), (w*.62, r+.2), (w*.2, r+8), (w*.12, R-6), (0, R-6)]
    return rev([(s+d*x, y) for x, y in q])
def _ball(r):
    """small ball: two eight-sided cones and a drum"""
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    t = BRepOffsetAPI_ThruSections(True, True)
    for z, q in ((-.92, .39), (-.38, .92), (.38, .92), (.92, .39)): t.AddWire(kit._poly([(r*q*math.cos(math.pi*i/4), r*q*math.sin(math.pi*i/4), r*z) for i in range(8)]))
    t.CheckCompatibility(False); t.Build(); s = Solid(kit._so(t.Shape())); return s if s.volume > 0 else Solid(kit._so(s.wrapped.Reversed()))
def garter(s, r): return bead(s, r, 3.4, 10)
def bead(s, r, q, n=10, k=1.): return rev([(s+k*q*math.cos(2*math.pi*(i+.5)/n), r+q*math.sin(2*math.pi*(i+.5)/n)) for i in range(n)])
def lump(k, h=1.):                                               # a smear of grease
    p = [(0, -2), (9+3*k, -2), (11+2*k, 2), (8+k, 5*h+k), (3+k, 8*h), (0, 8.5*h+k)]; return kit.rev(p)
def hx(a, b, r, n=12):
    """a hole along the shaft with n flat sides, all outside the circle of radius r: a round screw goes in, at a third of the triangles"""
    R = r/math.cos(math.pi/n); return kit._ext(kit._face(kit._poly([(a, R*math.cos(2*math.pi*(i+.5)/n), R*math.sin(2*math.pi*(i+.5)/n)) for i in range(n)])), (b-a, 0, 0))
def hz(r, z0, z1, x=0., y=0., n=12):
    """the same along z"""
    R = r/math.cos(math.pi/n); return kit.prism([(x+R*math.cos(2*math.pi*(i+.5)/n), y+R*math.sin(2*math.pi*(i+.5)/n)) for i in range(n)], z1-z0, z0)
def apart(first, *rest):
    """pieces of one part that would share space: the later ones get the shape of the earlier ones cut out (screws first, then the plate they go through)"""
    out = []; meet = lambda a, b: all(getattr(a.min, k) < getattr(b.max, k) and getattr(b.min, k) < getattr(a.max, k) for k in 'XYZ')
    for q in [z for x in (first, *rest) for y in (x if isinstance(x, (list, tuple)) else [x]) for z in y.solids()]:
        b = q.bounding_box(); k = [x for x, c in out if meet(b, c)]; s = q-k if k else q; out += [(z, z.bounding_box()) for z in s.solids()]
    return C([x for x, _ in out])
def coil(d, L_, n, wire, m=12):
    """spring of six-sided wire, m straight bits a turn"""
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    t = BRepOffsetAPI_ThruSections(True, True); R = (d-wire)/2; p = (L_-wire)/n; q = wire/2
    for i in range(n*m+1):
        a = 2*math.pi*i/m; c, s = math.cos(a), math.sin(a); t.AddWire(kit._poly([((R+q*math.cos(u))*c, (R+q*math.cos(u))*s, wire/2+p*i/m+q*math.sin(u)) for u in [math.pi/3*j for j in range(6)]]))
    t.CheckCompatibility(False); t.Build(); s = Solid(kit._so(t.Shape())); return s if s.volume > 0 else Solid(kit._so(s.wrapped.Reversed()))
REPLACES = ['main_shaft', 'front_sleeve', 'shaft_end_cover', 'end_cover_bolt', 'shaft_clamp_liner', 'shaft_clamp_band', 'nose_cable_band_0', 'nose_cable_band_1', 'nose_cable_band_2', 'hub_cable', 'slip_ring', 'outer_spacer', 'nose', 'nose_bolt',
            'inner_locknut', 'inner_spacer', 'inner_backing', 'carb_outer', 'carb_inner', 'carb_roller', 'carb_cage', 'srb_outer', 'srb_inner', 'srb_roller', 'srb_cage']
OPEN = {n: 'turn' for n in ('main_shaft', 'front_sleeve', 'outer_spacer', 'outer_spacer_rear', 'shaft_end_cover', 'carb_outer', 'srb_outer', 'end_seal_lip', 'end_seal_spring', 'end_seal_spacer', 'end_seal_retainer', 'front_seal_carrier', 'front_seal_lip', 'front_seal_spring', 'front_seal_retainer',
        'mid_seal_plate', 'mid_seal_lip', 'mid_seal_spring', 'speed_ring', 'shaft_clamp_band', 'shaft_clamp_liner', 'earth_track', 'slip_lid', 'front_earth_track', 'shaft_oring', 'grease_ring_dirt')}
FINE = {**{n: .15 for n in ('carb_roller', 'srb_roller')}, **{n: .5 for n in ('carb_outer', 'srb_outer', 'carb_inner', 'srb_inner', 'inner_backing', 'end_wear_sleeve', 'front_wear_sleeve', 'end_labyrinth', 'front_earth_track', 'earth_track', 'slip_flange', 'end_vring')},
        **{n: 1. for n in ('main_shaft', 'nose', 'shaft_end_cover', 'inner_spacer', 'outer_spacer', 'outer_spacer_rear', 'front_sleeve', 'inner_locknut', 'inner_clamp_ring_1', 'inner_clamp_ring_2', 'inner_clamp_ring_3', 'inner_clamp_ring_bottom', 'front_seal_carrier', 'carb_cage', 'carb_cage_side', 'srb_cage', 'srb_cage_side', 'srb_guide_ring', 'mid_seal_land', 'mid_seal_plate', 'front_seal_retainer', 'end_seal_retainer', 'grease_bead')}}
COAT = {'inner_spacer': (.17, .18, .19), 'mid_seal_land': (.36, .37, .38), 'inner_backing': (.30, .31, .32), 'outer_spacer': (.33, .34, .35), 'outer_spacer_rear': (.33, .34, .35), 'front_sleeve': (.33, .34, .35), 'inner_locknut': (.14, .15, .16), 'inner_locknut_grooved': (.14, .15, .16), 'nose': (.62, .66, .67)}
def parts(P, N):
    out = []; rnd = random.Random(7)
    def add(name, mat, node, shape, at=None, what='', held='', acc='', proc='', grp='shaft', **q): out.append(Part(name, mat, node, shape, at=at if at is not None else [L()], what=what, held_by=held, access=acc, process=proc, group=grp, **q)); return out[-1]
    R_, N_ = 'rotor', 'nacelle_shaft'
    shaft(add); bearings(add, rnd); seals(add, rnd); nose(add, rnd); mid(add, rnd); mains(add, rnd); slip(add, rnd); outside(add, rnd); bore(add, rnd); front(add, rnd); station(add, rnd)
    for p in out:
        if p.holes: p.shape, p.holes = drilled(p.shape, p.holes), []
        p.key = fingerprint(p)
    return out
# ------------------------------------------------------------------ shaft
def shaft(add):
    R_ = 'rotor'; rf_, fi = P.shaft_flange_r, P.shaft_fillet; c45 = fi*(1-math.sqrt(.5))
    sn, sd, sr, sl = H['hub_studs'] if H else (72, 64, 1640, 145); dc = H['dowel'] if H else 1760; gn, gr = H['disc_studs'] if H else (96, 1900); jr = H['jack'] if H else 1990
    if H: rf_ = H['flange']
    def sh():
        if H:                                                    # behind the flange a quarter of an ellipse instead of the round corner
            from build123d import Edge, Plane
            a_, b_ = H['taper']; L_ = [(f1+a_, Ro), (e-6, Ro), (e, Ro-6), (e, Ri+5), (e-5, Ri), (f0+8, Ri), (f0, Ri+8), (f0, rf_-5), (f0+5, rf_), (f1-5, rf_), (f1, rf_-5), (f1, Ro+b_)]; V_ = [Vector(*p, 0) for p in L_]
            el = Edge.make_ellipse(a_, b_, Plane(origin=(f1+a_, Ro+b_, 0), x_dir=(1, 0, 0), z_dir=(0, 0, 1)), 180, 270)          # one true quarter
            return revolve(make_face(Wire([el, *[Edge.make_line(p, q) for p, q in zip(V_, V_[1:]) if (q-p).length > 1e-6]])), Axis.X)
        q = [(f1, Ro+fi), (f1+c45, Ro+c45), (f1+fi, Ro)]
        w = [Polyline((f1+fi, Ro, 0), (e-6, Ro, 0), (e, Ro-6, 0), (e, Ri+5, 0), (e-5, Ri, 0), (f0+8, Ri, 0), (f0, Ri+8, 0), (f0, rf_-5, 0), (f0+5, rf_, 0), (f1-5, rf_, 0), (f1, rf_-5, 0), (f1, Ro+fi, 0)), ThreePointArc(*[(x, y, 0) for x, y in q])]
        return revolve(make_face(Wire([*w[0].edges(), *w[1].edges()])), Axis.X)
    p = add('main_shaft', 'steel_machined', R_, sh, tol=10, kind='computed', ref_mass='lss', what='hollow main shaft, 3.2 m outside, turning on two bearings round the fixed nose', held='bearing outer rings, front sleeve, end cover', acc='bearing change needs the rotor off', proc='one forging, pierced and rolled, without a weld between hub flange and front bearing; turned, bore ground')
    p.holes = [(lambda: hx(f0-5, f0+sl+5, sd/2+1), around(sn, sr)), (lambda: hx(f1-(150 if H else 130), f1+5, H['disc_stud']/2 if H else 24), around(gn, gr)), (lambda: hx(e-60, e+5, 12), around(72, Ri+70)), (lambda: hx(f0-5, f0+90, 25), around(8, dc, phase=2.5)), (lambda: cyl(-60, 5, 16).moved(L((0, 0, 0), (0, 0, 90))), [xc(s, rf_, a) for s, a in ((3950, 20), (4080, 20), (3950, 140), (4080, 260), (3950, 260))])]
    if H: dn, dd, da = H['disc_dowels']; p.holes.append((lambda: hx(f1-60, f1+5, dd/2+.05), around(dn, gr, phase=da)))          # for the dowels that place the generator disc
    add('hub_dowel', 'steel_ground', R_, lambda: ring(3822, 3958, 9, 24.9, 3), at=around(8, dc, phase=2.5), what='dowel sleeves: find the hub before the studs are drawn, and carry shear if the joint slips', held='press fit in the shaft flange')
    add('balance_plug', 'steel_bolt', R_, lambda: kit.cyl(15.9, 40, -45)-kit._hex(17, 12, -16), at=[rd(s, rf_, a) for s, a in ((3950, 20), (4080, 20), (3950, 140), (4080, 260), (3950, 260))], what='balance weights screwed into the flange rim', held='thread and a centre punch mark')
    add('flange_jack_screw', 'zinc_flake', R_, lambda: C([kit.bolt(30, 113), kit.nut(30).moved(L((0, 0, -24.1)))]), at=[ax(S['disc1']+24.2, jr, a+1.875) for a in range(15, 360, 45)], what='jacking screws with lock nuts, parked 11 mm short of the shaft flange: press the generator disc off it', held='tapped holes in the middle ring of the generator disc')
    def fs():
        q = [(f0+2, Ri-60), ((dF+4590), Ri-60), ((dF+4600), Ri-68), ((dF+4600), Ri-108), ((dF+4636), Ri-108), ((dF+4636), Ri-68), ((dF+4646), Ri-60), (s0, Ri-60), (s0, Ri-1), (s0-1, Ri), (f0+1, Ri), (f0, Ri-1), (f0, Ri-58)]
        for g in (f0+60, s0-60): q = q[:-3]+q[-3:]
        return rev(q)-[hx((dF+4560), (dF+4680), 5.2).moved(l) for l in around(48, (dR+1312), phase=3)]
    add('front_sleeve', 'steel_machined', R_, fs, what='loose sleeve between hub face and front outer ring, with an inner rib that carries the front seal', held='clamped: hub face, both outer rings, spacer and end cover are one stack', acc='rotor off')
    add('shaft_oring', 'rubber', R_, lambda: kit.oring(2*Ri-122, 8).moved(X90), at=[L((f0+4.2, 0, 0))], what='O-ring between sleeve and hub face: keeps rain and grease apart', held='groove')
    cut_ = (M0+M1)/2-30                                          # joint of the two rings: the rear one goes on first, then the inner spacer with its probes, then the front one
    def osp(rear):
        q = [(cut_, Ri-45), (M1-34, Ri-45), (M1-34, Ri-74), (M1-16, Ri-74), (M1-16, Ri-45), (M1, Ri-45), (M1, Ri), (cut_, Ri)] if rear else [(M0, Ri-45), (M0+16, Ri-45), (M0+16, Ri-74), (M0+34, Ri-74), (M0+34, Ri-45), (cut_, Ri-45), (cut_, Ri), (M0, Ri)]
        x = M1-35 if rear else M0+15; return rev(q)-[hx(x, x+20, 4.3).moved(xc(0, Ri-59, 7.5+15*i)) for i in range(24)]
    add('outer_spacer', 'steel_machined', R_, lambda: osp(False), what='front ring of the spacer between the outer rings; its rib carries the front inner seal plate', held='clamped by the end cover', acc='rotor off')
    add('outer_spacer_rear', 'steel_machined', R_, lambda: osp(True), what='rear ring of the spacer between the outer rings; its rib carries the rear inner seal plate', held='clamped by the end cover', acc='rotor off')
    # end cover
    gp, tc = 1., 130.; E0, E1 = e+gp, e+gp+tc; bo = B['bore']+95
    def ec():
        s = rev([(E0, bo), (E0, Ri-55), (e-15, Ri-55), (e-15, Ri-1), (E0, Ri-1), (E0, Ro-3), (E0+3, Ro), (E1-6, Ro), (E1, Ro-6), (E1, (dN+1286)), (E1-22, (dN+1286)), (E1-22, (dN+1240)), (E0+42, (dN+1240)), (E0+42, bo), (E0+34, bo), (E0+31, bo+7), (E0+25, bo+7), (E0+22, bo), (E0+16, bo), (E0+13, bo+7), (E0+7, bo+7), (E0+4, bo)])
        return s
    p = add('shaft_end_cover', 'steel_machined', R_, ec, what='end cover: clamps the bearing stack with its lip and carries the rear seals; labyrinth grooves in the bore', held='72 M24, 1 mm gap to the shaft face before tightening', acc='generator air space')
    p.holes = [(lambda: hx(e-20, E1+5, 13), around(72, Ri+70)), (lambda: hx(e-20, E1+5, 25), around(2, (dR+1400), phase=2.5)), (lambda: hx(E1-60, E1+5, 5), around(36, (dN+1264), phase=5)), (lambda: hx(E0-5, E1+5, 12), around(4, (dR+1550), phase=31)), (lambda: hx(E0-5, E1+5, 13), around(6, (dR+1330), phase=17))]
    bc = [ax(E1+4, Ri+70, a) for a in [5*i for i in range(72)]]
    add('end_cover_bolt', 'zinc_flake', R_, lambda: kit.bolt(24, tc+56), at=bc, what='M24 bolts, end cover to shaft end face', held='tensioned', acc='generator air space')
    add('end_cover_washer', 'steel_bolt', R_, lambda: kit.washer(24), at=[l*L((0, 0, -4.05)) for l in bc], what='hardened washers', held='bolt')
    add('end_cover_mark', 'paint_red', R_, lambda: C([kit.cube(3, 16, -1.6, 1.6, 15.75, 16.3), kit._one(kit.cube(17.3, 24.7, -1.6, 1.6, .05, .6)+kit.cube(24.1, 24.7, -1.6, 1.6, -3.95, .3)+kit.cube(24.1, 44, -1.6, 1.6, -3.95, -3.4))]), at=[l*L((0, 0, 0), (0, 0, 7*math.sin(5*i))) for i, l in enumerate(bc)], what='paint line over bolt, washer and cover: shows a bolt that has turned', held='paint')
    def lock():                                                  # lock plate for a pair: strip with two bent ears
        s = secr(E1+.1, E1+2, (dR+1508), (dR+1532), .1, 4.9, .3); return C([s, *[box(E1+2.1, E1+15, -8, 8, -1, 1).moved(xc(0, (dR+1492), a)*L((0, 0, 0), (90, 0, 0))).moved(L((0, 0, 0))) for a in ()]])
    add('end_cover_lockplate', 'stainless', R_, lambda: secr(E1+.05, E1+2.2, (dR+1492), (dR+1522), .3, 4.7, .3)+secr(E1+.1, E1+12, (dR+1489.5), (dR+1492.5), .7, 4.3, .3), at=around(36, 0), what='lock plates: one edge bent up against the flats of two bolt heads', held='spot of weld to the cover')
    add('end_cover_jack', 'steel_bolt', R_, lambda: kit.bolt(24, 90), at=[ax(E1+20, (dR+1550), 31+90*i) for i in range(4)], what='jacking screws that push the cover off, parked with a lock nut', held='tapped cover')
    add('end_cover_jack_nut', 'steel_bolt', R_, lambda: kit.nut(24), at=[ax(E1+.2, (dR+1550), 31+90*i) for i in range(4)], what='lock nut of the jacking screw')
    add('creep_window', 'glass', R_, lambda: kit.cyl(24.9, 12, -30), at=[ax(E1, (dR+1400), 2.5+180*i) for i in range(2)], what='inspection window over the creep marks of shaft and outer ring', held='retaining ring', acc='generator air space with a torch')
    add('creep_window_ring', 'brass', R_, lambda: kit.tube(25, 20, 16, -17), at=[ax(E1, (dR+1400), 2.5+180*i) for i in range(2)], what='threaded ring that holds the inspection window')
    add('grease_drain_plug', 'brass', R_, lambda: kit.bolt(24, 40, 'button'), at=[ax(E1+.1, (dR+1330), 17+60*i) for i in range(6)], what='plugs of the old-grease drains in the end cover: opened at service', held='thread')
    add('end_cover_plate', 'label', R_, lambda: kit.data_plate(120, 60), at=[ax(E1, (dR+1560), a, 1, 90) for a in (60, 240)], what='plate: bolt size, pretension and sequence', held='four drive rivets')
    add('turn_arrow', 'label_yellow', R_, lambda: kit.prism([(-60, -9), (20, -9), (20, -26), (60, 0), (20, 26), (20, 9), (-60, 9)], 1), at=[ax(E1, (dR+1560), a) for a in (100, 190, 280, 10)], what='arrow: sense of rotation', held='glued')
# ------------------------------------------------------------------ bearings
def bearings(add, rnd):
    R_, N_ = 'rotor', 'nacelle_shaft'; d1, l1 = B['d1'], B['l1']; d2, l2 = B['d2'], B['l2']; be = rad(B['beta']); nr = B['n1']; x2 = (pr-6)*math.tan(be) if H else w2/4; gap = .15; Rc = 9000.; g1, g2 = 'bearings', 'bearings'
    crown = lambda z, r: r-(Rc-math.sqrt(Rc*Rc-z*z)); zs = lambda w, n=13: [-w/2+w*i/(n-1) for i in range(n)]; k = 6.
    def outer(c, w, f, gw=12):                                   # chamfered ring with the lubrication groove in its outside
        q = [(c-w/2, B['od']-k), (c-w/2, f(-w/2+2)+2), (c-w/2+2, f(-w/2+2)), ('arc', c, f(0.)), (c+w/2-2, f(w/2-2)), (c+w/2, f(w/2-2)+2), (c+w/2, B['od']-k), (c+w/2-k, B['od']), (c+gw, B['od']), (c+gw-4, B['od']-9), (c-gw+4, B['od']-9), (c-gw, B['od']), (c-w/2+k, B['od'])]
        return reva(q)
    lift = lambda c, w: [(lambda: hx(c-w/2-5, c-w/2+45, 13), around(8, (dR+1365), phase=11)), (lambda: hx(c+w/2-45, c+w/2+5, 13), around(8, (dR+1365), phase=11)), (lambda: hx(-120, 10, 10).moved(L((0, 0, 0), (0, 0, 90))), [xc(c, (dR+1400), a) for a in range(8, 360, 45)])]
    f_c = lambda z: crown(z, pr+d1/2+gap)
    p = add('carb_outer', 'bearing_steel', R_, lambda: outer(c1, w1, f_c), what='toroidal roller bearing, outer ring, turns with the shaft; lubrication groove and eight holes in its outside', held='interference, sleeve and spacer', acc='rotor off', proc='bainitic, ground raceway', grp='bearings'); p.holes = lift(c1, w1)
    grv = lambda a, b: (lambda: box(a-5, b+5, No-8, No+14, -7, 7), [L((0, 0, 0), (270+(i-4.5)*2.2, 0, 0)) for i in range(10)])       # ten grooves at the bottom, for eight tubes and two cables
    p = add('carb_inner', 'bearing_steel', N_, lambda: reva([(c1-w1/2, B['bore']+k), (c1-w1/2, 2*pr-f_c(w1/2)-2), (c1-w1/2+2, 2*pr-f_c(w1/2-2)), ('arc', c1, 2*pr-f_c(0.)), (c1+w1/2-2, 2*pr-f_c(w1/2-2)), (c1+w1/2, 2*pr-f_c(w1/2)-2), (c1+w1/2, B['bore']+k), (c1+w1/2-k, B['bore']), (c1-w1/2+k, B['bore'])]), what='toroidal roller bearing, inner ring, stands still; ten grooves in the bore at the unloaded bottom let grease tubes and cables through', held='spacers and locknut', acc='rotor off', grp='bearings'); p.holes = [grv(c1-w1/2, c1+w1/2)]
    def roller(l, prof):
        s = reva([(-l/2+4, 0), (-l/2+4, 26), (-l/2, 30), (-l/2, prof[0][1]-5), (-l/2+3, prof[0][1]-.6), prof[1], ('arc', *prof[4]), prof[7], (l/2-3, prof[-1][1]-.6), (l/2, prof[-1][1]-5), (l/2, 30), (l/2-4, 26), (l/2-4, 0)])
        s = s-cyl(-l/2-1, -l/2+22, 8)-cyl(l/2-22, l/2+1, 8)
        for i, (w, y) in enumerate(((3, -12), (7, -4), (3, 4), (7, 12))): s = s-box(l/2-.8, l/2+1, y-1.4, y+1.4, 42-w, 42+w)
        return s
    lr = [(-l1/2+l1*i/8, d1/2-(Rc-math.sqrt(Rc*Rc-(-l1/2+l1*i/8)**2))) for i in range(9)]
    add('carb_roller', 'bearing_steel', 'cage_1', lambda: roller(l1, lr), at=around(nr, pr, s=c1), what='toroidal roller, crowned, recessed ends, etched number: lets the shaft grow and tilt', held='cage and rings', grp='bearings', tol=4)
    RR = 6.; rvh = lambda a, b: [hx(a, b, RR+.15).moved(xc(0, pr+y, (i+.5)*pt)) for i in range(nq-1) for y in (-16, 16)]          # holes of the rivets in a segment
    pt = 360/nr; nq = next((q for q in (7, 8, 6, 5, 9, 10) if nr % q == 0), nr); hq = (nq-.5)*pt; ta, tb = c1-l1/2, c1+l1/2                       # cage 1: seven segments, each a comb and a riveted side plate
    def comb1():
        s = sec([(ta-27, pr-34+3), (ta-24, pr-34), (ta-3, pr-34), (ta-3, pr-31), (tb+3, pr-31), (tb+3, pr+31), (ta-3, pr+31), (ta-3, pr+54), (ta-24, pr+54), (ta-27, pr+51)], -pt/2+.04, hq-.04)
        for i in range(nq): s = s-cyl(ta-3, tb+9, d1/2+2).moved(xc(0, pr, i*pt))
        return s-[cyl(ta-40, ta, 9).moved(xc(0, pr+30, i*pt)) for i in range(nq)]-rvh(ta-40, tb+9)
    seg = [L((0, 0, 0), (nq*pt*i, 0, 0)) for i in range(nr//nq)]
    add('carb_cage', 'brass', 'cage_1', comb1, at=seg, what='cage segments of the toroidal bearing: comb with ribs that follow the rollers', held='rollers; side plate riveted on', grp='bearings', proc='milled from a cast ring')
    add('carb_cage_side', 'brass', 'cage_1', lambda: sec([(tb+3.05, pr-34), (tb+24, pr-34), (tb+27, pr-31), (tb+27, pr+51), (tb+24, pr+54), (tb+6, pr+54), (tb+3.05, pr+51)], -pt/2+.04, hq-.04)-[cyl(tb, tb+40, 11).moved(xc(0, pr+30, i*pt)) for i in range(nq)]-rvh(tb, tb+40), at=seg, what='side plate of the cage, its rim runs on the shoulder of the outer ring', held='rivets', grp='bearings')
    rv = [ax(tb+27, pr+y, (i+.5)*pt) for i in range(nr) if i % nq != nq-1 for y in (-16, 16)]          # not in the ribs where two segments meet
    def rivet(l, flush=False):                                   # head at 0, l long under it; the second head is upset on the far side, or into a countersink
        return kit.rev([*([(0, -l), (9.5, -l), (RR, 3.5-l)] if flush else [(0, -l-7.7), (3, -l-7.4), (6.5, -l-6), (9, -l-3), (9.5, -l), (RR, -l)]), (RR, 0), (9.5, 0), (9, 3), (6.5, 6), (3, 7.4), (0, 7.7)])
    add('carb_cage_rivet', 'steel_machined', 'cage_1', lambda: rivet(tb-ta+54), at=rv, what='rivets through comb, rib and side plate of the cage', held='upset', grp='bearings')
    add('carb_cage_joint', 'steel_machined', 'cage_1', lambda: secr(tb+27.05, tb+33, pr+36, pr+50, -pt/2-1.2, -pt/2+1.2, 1), at=seg, what='fishplates that couple the cage segments', held='two rivets each', grp='bearings')
    # spherical
    prr = pr-6; row = lambda i: L((c2+i*x2, prr, 0), (0, 0, -i*B['beta'])); Rsp = math.hypot(x2+d2/2*math.sin(be), prr+d2/2*math.cos(be))+gap; sph = lambda z: math.sqrt(Rsp**2-z*z)+1.5
    in_r = lambda z: prr-(abs(z)-x2)*math.tan(be)-(d2/2+gap)/math.cos(be)-1.5
    p = add('srb_outer', 'bearing_steel', R_, lambda: outer(c2, w2, sph), what='spherical roller bearing, outer ring; groove and holes for the lubricant, lifting threads', held='spacer and end cover', acc='rotor off', grp='bearings'); p.holes = lift(c2, w2)
    add('srb_inner', 'bearing_steel', N_, lambda: rev([(c2-w2/2, B['bore']+k), (c2-w2/2, in_r(w2/2)-2), (c2-w2/2+2, in_r(w2/2)), (c2-22, in_r(22)), (c2-20, in_r(20)-4), (c2+20, in_r(20)-4), (c2+22, in_r(22)), (c2+w2/2-2, in_r(w2/2)), (c2+w2/2, in_r(w2/2)-2), (c2+w2/2, B['bore']+k), (c2+w2/2-k, B['bore']), (c2-w2/2+k, B['bore'])]), what='spherical roller inner ring; takes all the thrust', held='spacers', acc='rotor off', grp='bearings')
    barrel = [(-l2/2+l2*i/8, d2/2-(Rsp-math.sqrt(Rsp**2-(-l2/2+l2*i/8)**2))) for i in range(9)]
    phase = [L((0, 0, 0), (pt*(j+(.5 if i > 0 else 0)), 0, 0))*row(i) for i in (-1, 1) for j in range(nr)]
    add('srb_roller', 'bearing_steel', 'cage_2', lambda: roller(l2, barrel), at=phase, what='barrel rollers in two rows; under thrust the downwind row carries nearly everything', held='cage and rings', grp='bearings', tol=4)
    T = L((2*c2, 0, 0), (0, 0, 180)); cb, sb = math.cos(be), math.sin(be); uv = lambda u, v: (c2+x2+u*cb+v*sb, prr-u*sb+v*cb); h = l2/2; seg2 = [q*l for q in (L(), T) for l in seg]
    rvp = lambda J: [L((0, 0, 0), (pt*j, 0, 0))*L((c2+x2, prr, 0), (0, 0, -B['beta']))*L((0, y, 0)) for j in J for y in (-12, 14)]; rvs = lambda a, b: [hx(a, b, RR+.15).moved(l) for l in rvp(range(1, nq))]
    def comb2():
        s = sec([uv(*q) for q in ((-h-20, -30), (-h-3, -34), (-h-3, -28), (h+3, -28), (h+3, 28), (-h-3, 28), (-h-3, 44), (-h-20, 38))], .04, nq*pt-.04)
        for j in range(nq): s = s-cyl(-h-3, h+9, d2/2+2).moved(L((0, 0, 0), (pt*(j+.5), 0, 0))*row(1))
        return s-rvs(-h-30, h+9)-[rev([(-h-21, 0), (-h-21, 10.7), (-h-16.3, RR+.1), (-h-16.3, 0)]).moved(l) for l in rvp(range(1, nq))]
    add('srb_cage', 'brass', 'cage_2', comb2, at=seg2, what='cage segments of the spherical bearing, two rows of combs back to back', held='rollers; end plate riveted on', grp='bearings')
    add('srb_cage_side', 'brass', 'cage_2', lambda: sec([uv(*q) for q in ((h+3.05, -26), (h+18, -26), (h+20, -24), (h+20, 38), (h+18, 40), (h+3.05, 40))], .04, nq*pt-.04)-rvs(h, h+30), at=seg2, what='end plate of the cage comb', held='rivets', grp='bearings')
    rl = [l*L((h+20, 0, 0), (0, 90, 0)) for l in rvp([j for j in range(nr) if j % nq])]
    add('srb_cage_rivet', 'steel_machined', 'cage_2', lambda: rivet(2*h+40, True), at=[q*l for q in (L(), T) for l in rl], what='rivets through comb, rib and end plate of the cage, flush on the side of the guide ring', held='upset', grp='bearings')
    add('srb_guide_ring', 'bronze', 'cage_2', lambda: ring(c2-15, c2+15, in_r(20)-3.5, prr-44, 2)-[cyl(c2-20, c2+20, 7).moved(l) for l in around(24, pr-44)], what='floating guide ring between the two rows, with grease passages', held='rides on the inner ring', grp='bearings')
    add('lift_plug', 'brass', R_, lambda: kit.rev([(0, -20), (12.9, -20), (12.9, -.5), (0, -.5)])-kit._hex(12, 12, -10), at=[ax(c+d*w/2, (dR+1365), 11+45*i, d) for c, w in ((c1, w1), (c2, w2)) for d in (-1, 1) for i in range(8)], what='plugs in the lifting threads of the outer rings', held='thread', grp='bearings')
    add('ring_mark', 'label', N_, lambda: kit.label(60, 18), at=[rd(M0+40, No+65, a) for a in (25, 205)], what='mark: high point of the ring run-out', held='glued', grp='bearings')
    q_ = random.Random(11); ribs_ = q_.sample(range(nr), nr); tongue = lambda l, w, h: kit.rev([(0, -1), (w, -1), (w*.96, h*.4), (w*.6, h*.9), (0, h)]) if l == 0 else kit._one(kit._ext(kit._face(kit._poly([(-l/2, y, z) for y, z in ((-w, .45), (w, .45), (w*.9, h*.4), (w*.4, h), (-w*.4, h*.9), (-w*.9, h*.3))])), (l, 0, 0)))
    for k, l_ in enumerate((150, 85, 40)):
        add(f'cage_grease_{k}', 'grease', 'cage_1', lambda l_=l_, k=k: tongue(l_, 7-k, 4.5+k), at=[rd(c1+q_.uniform(-(l1-l_)/2+8, (l1-l_)/2-8), pr+30.6, (j+.5)*pt+q_.uniform(-.05, .05), 1, q_.uniform(-.6, .6)) for j in ribs_[k::3]], what='grease carried on the ribs of the cage', held='sticks', grp='bearings')
        if k: add(f'cage_grease_rear_{k}', 'grease', 'cage_2', lambda l_=l_, k=k: tongue(l_*.8, 7-k, 4+k), at=[q*L((0, 0, 0), (pt*j, 0, 0))*L((c2+x2, prr, 0), (0, 0, -B['beta']))*L((q_.uniform(-40, 40), 27.6, 0), (-90, 0, 0)) for q in (L(), T) for j in ribs_[k-1::2]], what='grease carried on the ribs of the cage', held='sticks', grp='bearings')
# ------------------------------------------------------------------ seals at both ends
def seals(add, rnd):
    R_, N_ = 'rotor', 'nacelle_shaft'; E0, E1 = e+1, e+131; b0, b1 = c2+w2/2, S['sdisc0']
    if H: b1 = E1+60
    def back():                                                 # larger nose: only the first 5 mm sit on it; then 5 mm clear of its curve, so that the sleeve cannot wedge; behind the seals it flares onto the front of the stator's foot, inside the washers of the foot's bolts
        f_, ri_ = S['sdisc0'], H['disc'][2]+2; k = f_-56; n = [b0+5+(k-b0-5)*i/12 for i in range(13)]
        return rev([(b0, No+.05), (b0+4, No+.05), *[(x, max(cone_r(x)+5, No+5)) for x in n], (f_-8, ri_-12), (f_, ri_), (f_, ri_+18), (f_-36, ri_+18), (b1-12, No+72), (b0+2, No+72), (b0, No+70)])
    add('inner_backing', 'steel_machined', N_, back if H else lambda: ring(b0, b1, No, No+72, 2), what='backing sleeve: stands on the foot of the stator and holds the inner ring of the rear bearing against the thrust of the rotor' if H else 'backing ring, spherical roller inner ring to stator disc', held='clamped', acc='rotor off')
    add('end_wear_sleeve', 'steel_ground', N_, lambda: ring(b0+3, b1-14, No+72.05, No+80, 1), what='hard sleeve on which the rear seal lips run: changed when it is grooved', held='shrunk on')
    add('end_labyrinth', 'steel_machined', N_, lambda: rev([(E0+2, No+80.05), (E0+40, No+80.05), (E0+40, No+91), (E0+30, No+91), (E0+29, No+94), (E0+27, No+94), (E0+26, No+91), (E0+12, No+91), (E0+11, No+94), (E0+9, No+94), (E0+8, No+91), (E0+2, No+91)]), at=[L()], what='labyrinth ring: its two teeth run 1 mm under the grooves of the end cover, which are filled with grease; low enough for the cover to go on over them', held='shrunk on the wear sleeve')
    q0 = E0+44; r, Rr = No+80, (dN+1239.9)
    add('end_seal_lip', 'rubber', R_, lambda: C([lipseal(q0, r, Rr, 22, 1).moved(L((0, 0, 0))), lipseal(q0+58, r, Rr, 22, -1)]), what='two lip seals back to back: the inner keeps grease in, the outer keeps dust out', held='retainer ring', acc='retainer off, seal is split', proc='nitrile, moulded')
    add('end_seal_spring', 'stainless', R_, lambda: C([garter(q0+22*.9, r+12.6+3.2), garter(q0+58-22*.9, r+12.6+3.2)]), what='garter springs of the lips', held='groove in the lip')
    add('end_seal_spacer', 'bronze', R_, lambda: rev([(q0+24, Rr), (q0+34, Rr), (q0+34, r+34), (q0+30.5, r+30), (q0+27.5, r+30), (q0+24, r+34)])-[cyl(-60, 60, 4).moved(L((0, 0, 0), (0, 0, 90))).moved(xc(q0+29, Rr-20, a)) for a in range(0, 360, 30)], what='lantern ring between the lips: grease comes through its holes', held='between the seals')
    add('end_seal_retainer', 'steel_machined', R_, lambda: ring(E1-21.9, E1-8, r+18, (dN+1285), 1.5)-[hx(E1-30, E1, 5.6).moved(l) for l in around(36, (dN+1264), phase=5)], what='retainer ring of the rear seals', held='36 M10')
    at = [ax(E1-6, (dN+1264), 5+10*i) for i in range(36)]
    add('end_seal_bolt', 'stainless', R_, lambda: kit.bolt(10, 35), at=at, what='M10 screws of the seal retainer', held='wired in pairs')
    add('end_seal_washer', 'stainless', R_, lambda: kit.washer(10), at=[l*L((0, 0, -1.8)) for l in at], what='washers')
    wire = lambda: ctube([(E1+2.5, (dN+1262), 5), (E1+2.5, (dN+1254), 8), (E1+2.5, (dN+1274), 12), (E1+2.5, (dN+1266), 15)], 1.6, 9)
    add('end_seal_wire', 'stainless', R_, wire, at=around(18, 0), what='locking wire, twisted between two screw heads so that either can only tighten', held='through the drilled heads')
    add('end_vring', 'rubber', N_, lambda: vring(E1+18, r+.05, -1, 24, 22), what='V-ring outside the retainer: throws dust off', held='its own tension')
    # front
    lo = s0-80
    add('front_wear_sleeve', 'steel_ground', N_, lambda: ring(n0-35, s0-6, No+85.05, No+93, 1), what='hard sleeve on the locknut for the front seal lips', held='shrunk on')
    rs, RR = No+93, (dN+1254.9); cr0 = (dF+4568.)
    add('front_seal_carrier', 'steel_machined', R_, lambda: rev([(cr0+2, (dN+1255)), (cr0, (dN+1257)), (cr0, (dR+1336)), (cr0+3, (dR+1339)), ((dF+4599.9), (dR+1339)), ((dF+4599.9), (dR+1291.5)), ((dF+4650), (dR+1291.5)), ((dF+4652), (dN+1289.5)), ((dF+4652), rs+14), ((dF+4642), rs+14), ((dF+4642), (dN+1255))])-[hx(cr0-5, (dF+4605), 6.6).moved(l) for l in around(48, (dR+1312), phase=3)]-[hx(cr0-5, cr0+30, 4).moved(l) for l in around(36, (dN+1276), phase=5)], what='front seal carrier, turns with the sleeve; bolted to its inner rib', held='48 M12', acc='from the hub')
    add('front_seal_lip', 'rubber', R_, lambda: C([lipseal((dF+4640), rs, RR, 22, -1), lipseal((dF+4640)-60, rs, RR, 22, 1)]), what='two lip seals back to back at the hub end', held='retainer', acc='from the hub', proc='nitrile, moulded, split')
    add('front_seal_spring', 'stainless', R_, lambda: C([garter((dF+4640)-22*.9, rs+15.8), garter((dF+4580)+22*.9, rs+15.8)]), what='garter springs', held='groove in the lip')
    add('front_seal_spacer', 'bronze', R_, lambda: ring((dF+4603), (dF+4617), rs+30, RR, 2), what='lantern ring between the front lips', held='between the seals'); OPEN['front_seal_spacer'] = 'turn'
    add('front_seal_retainer', 'steel_machined', R_, lambda: ring(cr0-12, cr0-.05, rs+16, (dN+1292), 1.5)-[hx(cr0-20, cr0+5, 4.5).moved(l) for l in around(36, (dN+1276), phase=5)], what='retainer ring of the front seals', held='36 M8')
    at = [ax(cr0-12, (dN+1276), 5+10*i, -1) for i in range(36)]; add('front_retainer_screw', 'stainless', R_, lambda: kit.bolt(8, 30, 'socket'), at=at, what='M8 socket screws of the front retainer', held='thread lock')
    at = [ax(cr0-2.2, (dR+1312), 3+7.5*i, -1) for i in range(48)]; add('front_carrier_bolt', 'zinc_flake', R_, lambda: kit.bolt(12, 60), at=at, what='M12 bolts, seal carrier to sleeve', held='torque')
    add('front_carrier_washer', 'steel_bolt', R_, lambda: kit.washer(12), at=[l*L((0, 0, -2.1)) for l in at], what='washers')
    add('front_vring', 'rubber', N_, lambda: vring(cr0-34, rs+.05, 1, 24, 22), what='V-ring that keeps rain of the hub off the front lips', held='its own tension')
    for i in range(3):
        at = [rd(cr0-12-rnd.uniform(4, 14), (dN+1240)+rnd.uniform(-8, 20), rnd.uniform(0, 360), 1) for _ in range(0)]
    add('grease_bead', 'grease', N_, lambda: C([bead(cr0-10, rs+7, 6.5, 9, 1.2), bead(E1+3, r+8, 6, 9, .8), bead(M0+6, (dN+1183), 7, 9, .9), bead(M1-6, (dN+1178), 7, 9, .9)]), what='beads of grease that crept out under the lips', held='sticks')
    add('grease_ring_dirt', 'grease', R_, lambda: bead(E1+.5, (dR+1300), 3.4, 8, .9), what='ring of old grease and dust on the end cover', held='sticks')
# ------------------------------------------------------------------ nose, locknut, spacer
EARTH = (104, 132, 160, 200, 336, 352)                              # arms of the front earthing brushes, degrees
def rounded(P):
    """points (s, r, corner radius) of a line, with its corners rounded"""
    o = [P[0][:2]]
    for a, b, c in zip(P, P[1:], P[2:]):
        q = Vector(*b[:2]); u = (Vector(*a[:2])-q).normalized(); v = (Vector(*c[:2])-q).normalized(); r = b[2] if len(b) > 2 else 0; al = math.acos(max(-1, min(1, u.dot(v))))
        if not r or al > math.pi-.01: o.append(b[:2]); continue
        t = r/math.tan(al/2); m = q+(u+v).normalized()*(r/math.sin(al/2)); p0, p1 = q+u*t, q+v*t; a0, a1 = (math.atan2(p.Y-m.Y, p.X-m.X) for p in (p0, p1)); d = (a1-a0+math.pi) % (2*math.pi)-math.pi; o += [(m.X+r*math.cos(a0+d*k/10), m.Y+r*math.sin(a0+d*k/10)) for k in range(11)]
    return o+[P[-1][:2]]
def blind(a, b, r, q=4):
    """a blind hole along the shaft from its ground a to b: the ground is flat with a round edge q, no sharp point"""
    return rev(rounded([(a, 0), (a, r, q), (b, r)])+[(b, 0)])
def through(a, b, r, q=1.5): return rev([(a-5, 0), (a-5, r+q), (a, r+q), (a+q, r), (b-q, r), (b, r+q), (b+5, r+q), (b+5, 0)])          # a fitted hole, both edges broken
def cone_line(): c = H['cone']; f = c['face']-c['tn']; return rounded([(n0+8, No), *c['front'], (f, c['no'], 80), (f, c['re']), (c['face'], c['re'])])
def cone_r(s):
    """outside of the proposed nose at s, without the ring of the stator disc"""
    o = cone_line(); a, b = next(((a, b) for a, b in zip(o, o[1:]) if a[0] <= s < b[0])); return a[1]+(b[1]-a[1])*(s-a[0])/(b[0]-a[0])
def arcs(P):
    """closed outline (s, r, corner radius) with true arcs at its corners, as a list of edges; no straight pieces, because a polygon in a loaded corner gives a stress that no mesh settles"""
    from build123d import Edge
    n = len(P); V = [Vector(p[0], p[1], 0) for p in P]; ends = []; e = []
    for i, q in enumerate(V):
        r = P[i][2] if len(P[i]) > 2 else 0; u, v = (V[i-1]-q).normalized(), (V[(i+1) % n]-q).normalized(); al = math.acos(max(-1, min(1, u.dot(v))))
        if not r or al > math.pi-1e-3: ends.append((q, q)); continue
        t = r/math.tan(al/2); m = q+(u+v).normalized()*(r/math.sin(al/2)); a, b = q+u*t, q+v*t; e.append(Edge.make_three_point_arc(a, m+(q-m).normalized()*r, b)); ends.append((a, b))
    for i in range(n):
        a, b = ends[i][1], ends[(i+1) % n][0]
        if (b-a).length > 1e-4: assert (b-a).dot(V[(i+1) % n]-V[i]) > 0, f'two corners of the outline overlap at s {a.X:.0f}'; e.append(Edge.make_line(a, b))
    return e
def cone_nose():
    """the proposed nose: straight through both bearings, then one smooth cone to the joint, with a ring for the stator disc. Every corner a true arc"""
    from build123d import Wire, revolve, make_face, Axis
    c = H['cone']; f = c['face']-c['tn']; s1, s2, rs, rf, rb = c['seat']
    body = make_face(Wire(arcs([(n0, No-8), (n0+8, No), *c['front'], (f, c['no'], 80), (f, c['re']), (c['face'], c['re']), (c['face'], c['ri']), (f, c['ri'], 60), (c['inner'], c['bore'][2], c['bigi']), (c['bore'][1], c['bore'][2], 600), (c['bore'][0], Ni, 600), (n0+12, Ni), (n0, Ni+12)])))
    ring = make_face(Wire(arcs([(s1, 1100), (s1, rs), (s2, rs), (s2, 1100)]))); w = (body+ring).faces(); assert len(w) == 1, 'ring and cone did not join'; w = w[0]
    for s_, r_ in ((s1, rf), (s2, rb)): w = w.fillet_2d(r_, [min(w.vertices(), key=lambda v: abs(v.X-s_)*50+abs(v.Y-cone_r(s_)))])
    return revolve(w, Axis.X, 360).solid()
def nose(add, rnd):
    N_ = 'nacelle_shaft'
    p = add('nose', 'steel_machined' if H else 'cast_iron', N_, cone_nose if H else lambda: rev([(n0, Ni+12), (n0, No-8), (n0+8, No), (s0-84, No), (s0-81, No-1.5), (n1-12, No-0), (n1, No+0), (n1, 1514), (n1+6, 1520), (n2-6, 1520), (n2, 1514), (n2, Ni+10), (n2-10, Ni), (n0+12, Ni)]), ref_mass='nose', tol=10, kind='published', what='fixed hollow nose that carries both bearings; people walk through it to the hub', held='120 M64 studs to the bedplate' if H else '84 M56 to the bedplate', acc='inside: 2.0 m clear', proc='one steel forging without a weld, machined all over, skin tested for flaws after machining, kept dry and painted; the joint face to the bedplate is blasted and clean, neither painted nor greased: friction of 0.3 is counted on there and is assumed, like the short circuit of three times rated torque. From 500 mm ahead of the ring for the stator to 10 mm behind it, apart from the fitted holes in the ring itself, the skin has no hole, thread, groove, stamp or clamp mark, so that it can be tested with ultrasound. Not shown safe: rubbing under the bearing rings, short of the wished safety by 8 percent' if H else 'ductile iron casting, seats ground')
    p.holes = [(lambda: hx(n1+8, n2+5, 28), around(84, 1430)), (lambda: hx(n1-5, n1+105, 29.5), around(72, 1290)), (lambda: hx(n0-5, n0+50, 13), around(6, 1050, phase=30)),
        (lambda: hx(n0-5, n0+35, 5.1), [L((0, 0, 0), (a, 0, 0))*L((0, 1070, z)) for a in EARTH for z in (18, -18)]+[L((0, 0, 0), (a, 0, 0))*L((0, 1060, z)) for a in (240, 300) for z in (15, -15)]), (lambda: hx(n2-30, n2+5, 5.1), around(1, 1062, phase=40)+around(1, 1062, phase=140)+around(1, 1062, phase=232)+around(1, 1062, phase=308))]          # tapped: earthing arms, brackets of the catch pan, earthing straps
    if H:
        c = H['cone']; d_, dp_, tb_ = H['stud'], H['stud_in'], H['ring']+H['sleeve']; SP = [(r, 360*(i+a)/n) for r, n, a in H['studs'] for i in range(n)]; j = n2+tb_; n_, ds, rs_ = H['disc'][3]
        p.holes = [(lambda: blind(n2-dp_-10, n2+5, d_/2+1), [xc(0, r, a) for r, a in SP]), (lambda: through(c['seat'][0], c['seat'][1], ds/2+.05), around(n_, rs_)), (lambda: hz(5.1, -34, 6), [rd(c['face']-35, c['ri'], a, -1) for a in (39, 141, 231, 309)])]+p.holes[2:4]
        nb = [ax(j+10, r, a) for r, a in SP]; nl = dp_+tb_+10+.8*d_+22; tor = [ax(n2-dp_, r, a) for r, a in SP]; nd = d_
    else: j = n2+110; nb = [ax(j+10, 1430, 360*i/84) for i in range(84)]; nl = j+10+45+22-n1-10; tor = [ax(n1+10, 1430, 360*i/84) for i in range(84)]; nd = 56
    add('nose_bolt', 'steel_bolt', N_, lambda: kit.stud(nd, nl), at=tor, what=f'M{nd} studs, nose to bedplate, tapped blind into the nose flange', held='tensioned nuts', acc='bedplate interior', proc='10.9')
    add('nose_nut', 'steel_bolt', N_, lambda: kit.nut(nd), at=nb, what=f'M{nd} nuts, tensioned hydraulically', held='pretension')
    add('nose_washer', 'steel_machined', N_, lambda: kit.tube(50*nd/56, nd/2+2.2, 9.5, 0), at=[l*L((0, 0, -9.6)) for l in nb], what='hardened washers')
    add('nose_nut_mark', 'paint_red', N_, lambda: kit.cube(26*nd/56, 42*nd/56, -3, 3, 0, .6), at=[l*L((0, 0, .8*nd+.1), (0, 0, rnd.uniform(-20, 20))) for l in nb], what='paint line: nut has not turned since it was tensioned', held='paint')
    if H: add('nose_sleeve', 'steel_machined', N_, lambda: kit.tube(.92*nd, nd/2+2.2, H['sleeve']-.1, .05), at=[ax(n2+H['ring'], r, a) for r, a in SP], what='sleeves under the nuts: they make the studs longer and so softer', held='clamped under the nut')
    add('nose_lift_plug', 'brass', N_, lambda: kit.rev([(0, -22), (12.9, -22), (12.9, 0), (17, 0), (17, 5), (0, 5)])-kit._hex(12, 9, -3), at=[ax(n0, 1050, 30+60*i, -1) for i in range(6)], what='plugs in the lifting threads of the nose', held='thread')
    # locknut in four segments
    lo = s0-80; gv = [box(lo-5, s0+5, No-8, No+14, -7, 7).moved(L((0, 0, 0), (270+(i-4.5)*2.2, 0, 0))) for i in range(10)]
    def ln(g=False):
        s = secr(lo, s0, No+.05, No+85, -44.7, 44.7, 3)-[cyl(lo-5, s0+5, 12.2).moved(xc(0, No+45, a)) for a in range(-40, 41, 10)]
        if g: s = s.moved(L((0, 0, 0), (270, 0, 0)))-gv
        return s
    if H:                                                        # no groove and no thread in the outside of the nose: a ring bolted to its front face holds the inner ring
        CL = dict(t=50, ri=1110, rb=1172, d=30, gap=2, heel=1130); a_ = n0-CL['gap']-CL['t']
        feet = [(q, 42) for q in (*EARTH, 240, 300)]              # notches: feet of the earthing arms and of the pan brackets, r 1145 to 1227
        cb = [q for q in [3.75+7.5*i for i in range(48)] if abs(q-270) > 17 and all(abs((q-w+180) % 360-180) > 4.2 for w, _ in feet) and abs(q % 90-45) > 2.4]
        def cr(q0):
            g_ = n0-CL['gap']; p = sec([(a_+3, CL['ri']), (n0-.05, CL['ri']), (n0-.05, CL['heel']), (g_, CL['heel']), (g_, No+.05), (s0-3, No+.05), (s0, No+3.05), (s0, No+82), (s0-3, No+85), (a_+3, No+85), (a_, No+82), (a_, CL['ri']+3)], -44.7, 44.7)
            p = p.moved(L((0, 0, 0), (q0, 0, 0)))
            p = p-[box(a_-5, n0+1, CL['ri']-20, 1232, -w, w).moved(L((0, 0, 0), (q, 0, 0))) for q, w in feet if abs((q-q0+180) % 360-180) < 50]-[hx(a_-5, n0, CL['d']/2+1.5).moved(xc(0, CL['rb'], q)) for q in cb if abs((q-q0+180) % 360-180) < 46]
            if q0 == 270: p = p-[secr(a_-5, lo, CL['ri']-20, No+90, 270-14, 270+14, .5)]-gv
            return kit._one(p)
        for q0, nm in ((0, '1'), (90, '2'), (180, '3'), (270, 'bottom')):
            add(f'inner_clamp_ring_{nm}', 'steel_machined', N_, lambda q0=q0: cr(q0), what='quarter of the clamp ring that holds the inner ring of the front bearing'+('; open at the bottom, with grooves for tubes and cables' if q0 == 270 else ''), held=f"M{CL['d']} into the front face of the nose; its inner edge stands on the face, 2 mm of gap beside it", acc='from the hub')
        add('inner_clamp_bolt', 'steel_bolt', N_, lambda: kit.bolt(CL['d'], CL['t']+CL['gap']+49), at=[xc(a_-4.1, CL['rb'], q)*L((0, 0, 0), (0, -90, 0)) for q in cb], what=f"M{CL['d']} bolts of the clamp ring, tapped 45 deep into the front face of the nose", held='pretension, torque wrench', proc='10.9')
        add('inner_clamp_washer', 'steel_machined', N_, lambda: kit.tube(28, CL['d']/2+1, 4, 0), at=[xc(a_-.05, CL['rb'], q)*L((0, 0, 0), (0, -90, 0)) for q in cb], what='washers of the clamp ring')
        p.holes.append((lambda: hx(n0-5, n0+60, CL['d']/2+.05), [xc(0, CL['rb'], q) for q in cb]))
    else:
        add('inner_locknut', 'steel_machined', N_, ln, at=[L((0, 0, 0), (q, 0, 0)) for q in (0, 90, 180)], what='locknut of the front bearing in four segments, seated in the groove of the nose', held='tangential bolts and key', acc='from the hub')
        add('inner_locknut_grooved', 'steel_machined', N_, lambda: ln(True), what='bottom segment of the locknut, with grooves for tubes and cables', held='tangential bolts')
        ls = [ax(lo-3, No+45, q+a, -1) for q in (0, 90, 180, 270) for a in range(-40, 41, 10)]
        add('locknut_screw', 'steel_bolt', N_, lambda: kit.bolt(24, 76, 'socket'), at=[l*L((0, 0, 3.02)) for l in ls if True][:36], what='locking screws: press on the inner ring, 24 mm', held='thread and lock tab')
        add('locknut_tab', 'stainless', N_, lambda: secr(lo-2.6, lo-.05, No+66, No+80, 1, 9, .4), at=[L((0, 0, 0), (q+a, 0, 0)) for q in (0, 90, 180, 270) for a in (-40, -20, 0, 20)], what='tab plates, bent against two screws', held='screw heads')
    # inner spacer
    def isp():
        s = ring(M0, M1, No, No+65, 3)-[box(M0-5, M1-40, No-8, No+14, -7, 7).moved(L((0, 0, 0), (270+(i-4.5)*2.2, 0, 0))) for i in range(10)]
        s = s-[cyl(-10, 100, 8.5).moved(L((0, 0, 0), (0, 0, 90))).moved(xc(MS(i), No, 270+(i-4.5)*2.2)) for i in range(10)]
        r = No+65; sm = (M0+M1)/2                              # tapped holes: joint straps, probe posts, bridge clamps
        return s-[hz(6.9, -40, 3, n=8).moved(rd(q, r, a+w)) for a in JA for q in JS_ for w in (-3.4, -2.1, -.8, .8, 2.1, 3.4)]-[hz(3.4, -21, 3, n=8).moved(rd(sm-10, r, a)*L((x, y, 0))) for a in PRB for x in (-28, 28) for y in (-20, 20)]-[hz(2.6, -9, 3, n=6).moved(rd(q, r, a)) for q in (MS(1)-12, MS(6)+12) for a in STRAPS]
    add('inner_spacer', 'steel_machined', N_, isp, what='spacer sleeve between the inner rings; carries the grease distributors; grooves in the bore bring the lines in', held='clamped', acc='rotor off')
JA, JS_, PRB, STRAPS = (45, 225), (M0+175, M1-222), [45+60*i for i in range(6)], [a for a in range(0, 360, 15) if not 262 < a < 278 and a not in (60, 150, 240, 330)]   # joints of the inner spacer, probe posts, bridge clamps (four are left out where a thermometer sits)
def MS(i): return M1-190+i*14.                                   # where line i comes up through the spacer
# ------------------------------------------------------------------ between the bearings
def mid(add, rnd):
    R_, N_ = 'rotor', 'nacelle_shaft'; r = No+65; land = r+38
    m = ((M0, 1), (M1, -1)); two = [L(), L((M0+M1, 0, 0), (0, 0, 180))]            # everything here is mirrored about the middle by a half turn
    add('mid_seal_land', 'steel_machined', N_, lambda: ring(M0+8, M0+52, r+.05, land, 3)-[hx(M0, M0+60, 5.05).moved(xc(0, r+19, 7.5+15*i)) for i in range(24)]-[hx(M0, M0+60, 4.1).moved(xc(0, r+14, a)) for a in range(30, 360, 30) if a % 90], at=two, what='static ring beside each bearing: seal seat, and holder of the 24 grease nozzles', held='grub screws on the spacer')
    add('mid_seal_plate', 'steel_machined', R_, lambda: C([q-[hx(M0, M1, 5.5).moved(xc(0, Ri-59, 7.5+15*i)) for i in range(24)] for a, d in m for q in [rev([(a, land+40), (a, Ri-46), (a+d*15.9, Ri-46), (a+d*15.9, Ri-48), (a+d*12, Ri-52), (a+d*12, land+40)]).solids()[0].moved(L((d*18+d*16.05, 0, 0)))]]), what='turning seal plates that keep the grease beside the rollers', held='24 M10 each to the ribs of the outer spacer')
    add('mid_seal_lip', 'rubber', R_, lambda: C([lipseal(M0+34, land, land+40, 16, 1), lipseal(M1-34, land, land+40, 16, -1)]), what='lip rings of the inner seals', held='pressed into the seal plates')
    add('mid_seal_spring', 'stainless', R_, lambda: C([garter(M0+34+14.4, land+15.8), garter(M1-34-14.4, land+15.8)]), what='garter springs of the inner seals')
    add('mid_plate_bolt', 'zinc_flake', R_, lambda: kit.bolt(10, 30), at=[ax(a+d*50.1, Ri-59, 7.5+15*i, d) for a, d in m for i in range(24)], what='M10 bolts of the inner seal plates', held='thread lock')
    # six progressive distributors, each with eight outlets
    D = [15+60*i for i in range(6)]; sm = (M0+M1)/2; h0 = r+8; T1_ = {0: 315, 1: 375, 5: 435, 2: 255, 3: 195, 4: 135}
    def block():
        o = [kit.plate(150, 74, 7.9, 5).moved(L((0, 0, 0)))]
        for i in range(6): o.append(_blk(i))
        return C(o+[kit.rod((-71, y, 36), (-66, y, 36), 6) for y in (-22, 22)]+[kit.rod((66, y, 36), (71, y, 36), 6) for y in (-22, 22)])
    def _blk(i): x = -66+22*i; return kit._one(kit.prism(kit._rr(21.6, 64, 3), 46, 8).moved(L((x+11, 0, 0)))-[hz(3.4, 22.5, 60, x+11, 0)])
    dl = [rd(sm, r, a) for a in D]
    add('distributor', 'zinc_flake', N_, block, at=dl, what='progressive distributor: pistons in the stacked elements serve one outlet after the other, so a blocked line is noticed', held='four M8 on the spacer', acc='rotor off; watched by its piston switch', grp='shaft')
    add('distributor_bolt', 'zinc_flake', N_, lambda: kit.bolt(8, 30, 'socket'), at=[l*L((x, y, 8)) for l in dl for x in (-69.5, 69.5) for y in (-26, 26)][:24] if False else [l*L((x, 0, 54.0)) for l in dl for x in (-55, -33, -11, 11, 33, 55)], what='closing screws of the distributor elements', held='thread')
    add('distributor_switch', 'brass', N_, lambda: C([kit.cyl(6, 34, 0), kit._one(kit._hexc(17, 5, 12, True)-kit.cyl(6.01, 40, 0)), kit.cyl(7, 14, 34)]), at=[l*L((71.05, 0, 30), (0, 90, 0)) for l in dl], what='piston switch: counts the strokes of the distributor', held='thread')
    fit = lambda: C([kit._hexc(12, 9, 0, True), kit._one(kit._hexc(13, 9, 10, True)-kit.cyl(4.05, 30, -1)), kit.tube(5.4, 4.05, 1.2, 8.9)])
    f_at, tubes, clip, noz = [], [], [], []
    for k, a in enumerate(D):
        base = L((0, 0, 0), (a, 0, 0))
        for j in range(8):
            d = -1 if j % 2 == 0 else 1; q = j//2; x = -45+30*q     # outlets: along the block, on both long sides
            f_at.append(rd(sm, r, a)*L((x, d*32, 30), (-90*d, 0, 0)))
    nz = [xc(M0+52, r+19, 7.5+15*i)*L((0, 0, 0), (0, 90, 0)) for i in range(24)]; nz += [xc(M1-52, r+19, 7.5+15*i)*L((0, 0, 0), (0, -90, 0)) for i in range(24)]
    add('outlet_fitting', 'zinc_flake', N_, fit, at=f_at, what='cutting-ring fittings on the distributor outlets', held='thread')
    add('grease_nozzle', 'brass', N_, lambda: C([kit._hexc(14, 10, 0, True), kit._one(kit._hexc(13, 9, 11, True)-kit.cyl(4.05, 30, 9)), kit.tube(5, 3, 47.9, -48)]), at=nz, what='nozzles that reach through the land ring to the roller ends, 24 to each bearing', held='thread in the land ring')
    hw = math.degrees(41/(r+30))                                 # outlet to the side of the block, degrees
    for j in range(8):
        d = 1 if j % 2 == 0 else -1; q = j//2; x = sm-45+30*q; front = q < 2; da = (d*(7.5 if q in (1, 2) else 22.5))
        s_n = M0+72 if front else M1-72; am = d*(hw+1.2); lane = sm+(-1 if front else 1)*(105 if q in (1, 2) else 128)
        pts = [(x, r+30, d*hw), (x, r+30, d*(hw+1.6)), (lane, r+30, d*(hw+1.6)), (lane, r+20, da-(d*3 if abs(da) > 10 else 0)), ]
        if abs(da) > 10: pts = [(x, r+30, d*hw), (x, r+30, d*(hw+2.2)), (lane, r+26, d*(hw+2.4)), (lane, r+24, da), (s_n, r+19, da)]
        else: u = -1 if front else 1; pts = [(x, r+30, d*hw), (x, r+30, d*(hw+1.3)), (x+u*20, r+41.5, d*(hw+1.3)), (x+u*46, r+41.5, d*(hw+1.2)), (s_n-u*25, r+19, da), (s_n, r+19, da)]       # over the tube of the outer outlet
        add(f'nozzle_tube_{j}', 'copper' if False else 'stainless', N_, lambda pts=pts: ctube(pts, 8, 16), at=[L((0, 0, 0), (a, 0, 0)) for a in D], what=f'grease tube D8 from outlet {j+1} of each distributor to its nozzle', held='fittings and clips')
    # sensors with cables
    ts = [(M0+30, a, 1) for a in (55, 145, 235, 325)]+[(M1-30, a, -1) for a in (55, 145, 235, 325)]
    add('temp_sensor', 'stainless', N_, lambda: C([kit.cyl(4, 45, -40), kit._hexc(14, 8, 5, True), kit.cyl(5, 26, 13)]), at=[ax(M0+52, r+14, a) for a in (60, 150, 240, 330)]+[ax(M1-52, r+14, a, -1) for a in (60, 150, 240, 330)], what='resistance thermometers against the side of the inner rings', held='spring-loaded in the land ring', grp='electrical')
    JS = ((MS(0)-20, MS(0)+20), (M1-85, M1-53)); fa = lambda port, p: 281.05-.26*p if port else 258.95+.26*p        # the two potted joints (from, to) and the places of the cables in them
    for k, s_ in enumerate((M0+91.1, M1-91.1)):                       # thermometer cables run under the mains to the two spare grooves
        cb = []
        for i, a in enumerate((60, 150, 240, 330)):
            port = a > 300; tg = fa(port, 6+i%3); j0, j1 = JS[port]; sl = (M0+112+6*i) if k == 0 else (M1-78+5*i-5*(i == 3)); up_ = 2 if tg > a else -2
            q = [(s_, r+14, a), (sl, r+12, a+up_), (sl, r+3, a+2*up_)]
            cb.append(q+([(sl, r+3, 281.27)] if port and k else [(sl, r+3, tg), (j0-.1 if sl < j0 else j1+.1, r+3, tg)]))
        add(f'sensor_cable_{k}', 'cable_black', N_, lambda cb=cb: C([ctube(q, 4, 14) for q in cb]), what='cables of the thermometers, round to the bottom', held='adhesive pads', grp='electrical')
    for k, (j0, j1) in enumerate(JS): add(f'sensor_joint_{k}', 'plastic_grey', N_, lambda l=j1-j0: C([kit.plate(l, 49, 12, 4).moved(L((0, 0, .1))), kit.plate(l-3, 46, 3, 3).moved(L((0, 0, 12.15)))]), at=[rd((j0+j1)/2, r, (259.99, 280.01)[k])], what='potted joint: the thin cables become one', held='two screws', grp='electrical')
    for k, (i, aa, sl, a2) in enumerate(((0, 260.1, 4620, 107.4), (9, 279.9, 4606, 464.))):
        add(f'sensor_trunk_{k}', 'cable_black', N_, lambda i=i, aa=aa, sl=sl, a2=a2: ctube([(MS(i), r-.1, aa), (MS(i), No+6, aa), (n0-53, No+6, aa), (n0-53, 968, aa), (sl, 968, aa), (sl, 992, aa+math.copysign(14, a2-aa)), (sl, 992, a2-math.copysign(14, a2-aa)), (sl, 974, a2), (4688, 974, a2)], 9, 16), what='sensor cable from between the bearings: groove, round the nose edge, into the conduit', held='grooves, ties', grp='electrical')
    sw = []
    for i, a in enumerate(D):
        port = a < 90 or a > 270; tg = fa(port, 3+i%3)-360*(a < 90); q = 1 if tg > a else -1; sl = sm+150+5*i
        sw.append([(sm+117, r+30, a), (sl, r+31, a), (sl, r+33, a+1.4*q), (sl, r+33, tg-1.6*q), (sl, r+3, tg), (JS[port][0]-.1 if port else JS[0][1]+.1, r+3, tg)])
    add('switch_cable', 'cable_blue', N_, lambda: C([ctube(q, 4, 12) for q in sw]), what='cables of the piston switches, tied over the tubes', held='ties and the potted joint', grp='electrical')
    ties = [xc(sm+162, r+33, a) for a in range(-70, 256, 12) if min(abs(a-x) for x in D) > 5 and not 74 < a < 136]
    add('switch_cable_tie', 'plastic_black', N_, lambda: C([box(-16, 16, 4.2, 5.4, -2, 2), box(-16, 16, -6.6, -5.4, -2, 2), box(-17.2, -16, -6.6, 5.4, -2, 2), box(16, 17.2, -6.6, 5.4, -2, 2), box(8, 13, 5.45, 9, -3.4, 3.4), box(13, 44, 6.6, 7.6, -1.6, 1.6)]), at=ties, what='cable ties, tails cut unevenly', grp='electrical')
    add('inlet_fitting', 'zinc_flake', N_, lambda: C([kit._hexc(17, 9, 0, True), kit._one(kit._hexc(17, 11, 10, True)-kit.cyl(5.05, 50, 0))]), at=[xc(sm+71.1, r+22, T1_[i]-1.1*(1 if T1_[i] > 270 else -1))*L((0, 0, 0), (0, 90, 0)) for i in range(6)], what='inlet fittings of the distributors', held='thread')
    PR = [45+60*i for i in range(6)]
    add('probe_post', 'galvanised', N_, lambda: kit._one(kit.plate(80, 60, 8, 5)+kit.cube(-4, 4, -25, 25, 7, 128)+kit.cube(-4, 40, -25, 25, 120, 128)+kit._ext(kit._face(kit._poly([(4, -3, 8), (36, -3, 8), (4, -3, 70)])), (0, 6, 0))-kit.cyl(9.1, 40, 110, 24, 0)-[hz(4.5, -5, 25, x, y) for x in (-28, 28) for y in (-20, 20)]), at=[rd(sm-10, r+.4, a) for a in PR], what='posts of the displacement probes', held='four M8 on the spacer', grp='electrical')
    add('probe_post_bolt', 'zinc_flake', N_, lambda: kit.bolt(8, 26), at=[rd(sm-10, r+8.4, a)*L((x, y, 0)) for a in PR for x in (-28, 28) for y in (-20, 20)], what='bolts of the probe posts', grp='electrical')
    add('displacement_probe', 'stainless', N_, lambda: C([kit.cyl(9, 78, 108), kit.cyl(8, 3, 186), kit.cyl(6, 12, 96)]+[kit._one(kit._hexc(24, 6, z, True)-kit.cyl(9.05, 300, 0)) for z in (117.9, 132.1)]), at=[rd(sm-10, r+.4, a)*L((24, 0, -4)) for a in PR], what='displacement probes: watch how far the shaft sinks as the bearings wear, 3 mm from the turning spacer', held='two lock nuts', grp='electrical')
    pc = []
    for i, a in enumerate(PR):
        port = a < 90 or a > 270; tg = fa(port, i%3)-360*(a < 90); q = 1 if tg > a else -1; sl = sm+182+5*(i%3)
        pc.append([(sm+14, r+92.3, a), (sm+14, r+60, a), (sm+40, r+44, a), (sl, r+33, a+1.2*q), (sl, r+33, tg-1.8*q), (sl, r+3, tg), (JS[port][0]-.1 if port else JS[0][1]+.1, r+3, tg)])
    add('probe_cable', 'cable_black', N_, lambda: C([ctube(q, 4, 12) for q in pc]), what='cables of the displacement probes', held='ties and the potted joint', grp='electrical')
    ja, js = JA, JS_
    add('spacer_joint', 'steel_machined', N_, lambda: secr(-29, 29, r+.05, r+14, -4.3, 4.3, 1.5)-[hz(8.8, -5, 30).moved(rd(0, r, w)) for w in (-3.4, -2.1, -.8, .8, 2.1, 3.4)], at=[L((s, 0, 0), (a, 0, 0)) for a in ja for s in js], what='straps that join the two halves of the inner spacer', held='six M16 and two pins')
    add('spacer_joint_screw', 'steel_bolt', N_, lambda: kit.bolt(16, 50, 'socket'), at=[rd(s, r+13.9, a+q) for a in ja for s in js for q in (-3.4, -2.1, -.8, .8, 2.1, 3.4)], what='screws of the joint straps', held='thread lock and paint line')
    add('spacer_plate', 'label', N_, lambda: kit.data_plate(110, 60), at=[rd(sm-40, r+.1, a, 1, 90) for a in (32, 212)], what='plate: mounting order and axial play of the bearing set', held='rivets')
    lay = []; q_ = random.Random(3); busy = [(sm-84, sm+84, x, 2.6) for x in D]+[(sm-54, sm+34, x, 2) for x in PR]+[(s-32, s+32, a, 4.8) for a in ja for s in js]+[(sm-74, sm-6, x, 3) for x in (32, 212)]+[(MS(1)-20, M1, x, 1) for x in range(0, 360, 15)]+[(M0, M1, 270, 14)]
    for k, (R1, h_) in enumerate(((16, 3.5), (24, 2.6), (11, 4.5))):
        pl = []
        while len(pl) < 46:
            s = q_.choice((q_.uniform(M0+53+R1, M0+108-R1), q_.uniform(M0+136+R1, MS(1)-8-R1))); a = q_.uniform(0, 360); m_ = math.degrees(R1/r)
            if all(not (s+R1 > s0 and s-R1 < s1 and abs((a-x+180) % 360-180) < w+m_) for s0, s1, x, w in busy) and all(math.hypot(s-s2, math.radians(a-a2)*r) > R1+R2+2 for s2, a2, R2 in pl+lay): pl.append((s, a, R1))
        lay = lay+pl
        add(f'grease_patch_{k}', 'grease', N_, lambda R1=R1, h_=h_: kit.rev([(0, -1.5+1.52), (R1, .02), (R1*.97, .4), (R1*.7, h_*.75), (R1*.3, h_), (0, h_)]), at=[rd(s, r, a) for s, a, _ in pl], what='old grease on the spacer', held='sticks')
    add('main_strap', 'stainless', N_, lambda: C([kit._one(q-[hz(3.05, -30, 30, n=8).moved(rd(x, r, 0)) for x in (MS(1)-12, MS(6)+12)]) for q in (secr(MS(1)-18, MS(6)+18, r+16.3, r+18.3, -.45, .45, .3), *[secr(x-6, x+6, r+.05, r+16.2, -.4, .4, .3) for x in (MS(1)-12, MS(6)+12)])]), at=[L((0, 0, 0), (a, 0, 0)) for a in STRAPS], what='bridge clamps over the main tubes', held='screws into the spacer')
    add('main_strap_screw', 'zinc_flake', N_, lambda: kit.bolt(6, 24, 'button'), at=[rd(s, r+18.3, a) for s in (MS(1)-12, MS(6)+12) for a in STRAPS], what='screws of the bridge clamps')
# ------------------------------------------------------------------ the eight main grease lines, station to bearings
def rake(n, pitch, d, h=14., w=26.):
    """two clamp halves for n tubes side by side in y, tubes along x with their centres at z = 0, wall at z = -h"""
    Y = (n-1)*pitch/2+d/2+13; ho = [hx(-w/2-1, w/2+1, d/2+.05).moved(L((0, -(n-1)*pitch/2+pitch*i, 0))) for i in range(n)]; bs = [(0, s*(Y-5.5)) for s in (1, -1)]
    lo = kit.cube(-w/2, w/2, -Y, Y, -h, -.5)-ho-[hz(2.6, -12, 2, x, y) for x, y in bs]; hi = kit.cube(-w/2, w/2, -Y, Y, .5, d/2+5)-ho-[hz(3.4, 0, 30, x, y) for x, y in bs]
    return C([kit._one(lo), kit._one(hi), kit.cube(-w/2, w/2, -Y, Y, d/2+5.02, d/2+7.5)]+[kit.bolt(6, 20).moved(L((x, y, d/2+7.52))) for x, y in bs]) if False else C([kit._one(lo), kit._one(hi), kit._one(kit.cube(-w/2, w/2, -Y, Y, d/2+5.02, d/2+7.5)-[hz(3.4, 0, 30, x, y) for x, y in bs])])
BR = [1179, 1327, 1430, 1546, 1667, 1793, 1922, 2054, 2191, 2329, 2470]                                              # inner wall of the bedplate on its way down, measured on cad's bedplate
def bed(i, a, off):
    """place on the bedplate's inner wall: i = 0 at the nose .. 10 near the starboard door, a degrees below the horizontal; x along the way down, z to the middle"""
    u = i/10*rad(62); X, Z = -5189*(1-math.sin(u)), 460+4435*math.cos(u); tx, tz = 5189*math.cos(u), -4435*math.sin(u); q = math.hypot(tx, tz); T = Vector(tx/q, 0, tz/q); up = Vector(-T.Z, 0, T.X)
    d = Vector(0, -math.cos(rad(a)), 0)-up*math.sin(rad(a)); f = min(int(i), 9); R = BR[f]+(BR[f+1]-BR[f])*(i-f)+10*min(1, a/25)-off
    return Plane(origin=Vector(X, 0, Z)+d*R, x_dir=T, z_dir=d*-1).location
BJ = (9.3, 8, 7, 6, 5, 4, 3, 2, 1)                                                                                       # corners of the main lines on the bedplate wall
WALL = ((41, 38), (45, 43), (45, 43), (45, 43), (44, 42), (44, 41), (44, 42), (43, 41))                                  # from the lines to the wall at both feet of each clamp, measured on the bedplate of 24 Dec 06:30
def wall_clamps():
    """a clamp in the middle of each straight stretch, square to the tubes: place, and where each of the nine tubes goes through it"""
    pt_ = lambda j, i: bed(j, 24.4+math.degrees(20*i/bedR(j)), 45).position; o = []
    for a, c in zip(BJ[:-1], BJ[1:]):
        M = [(pt_(a, i)+pt_(c, i))*.5 for i in range(9)]; D_ = [(pt_(c, i)-pt_(a, i)).normalized() for i in range(9)]; X = D_[4]; Y = M[8]-M[0]; Y = (Y-X*Y.dot(X)).normalized(); O = (M[0]+M[8])*.5; Z = X.cross(Y)
        if Z.Y < 0: Y, Z = Y*-1, Z*-1                              # z to the middle of the bedplate, which is to port of this wall
        q = [m+d*((O-m).dot(X)/d.dot(X))-O for m, d in zip(M, D_)]; o.append((Plane(origin=O, x_dir=X, z_dir=Z).location, [(v.dot(Y), v.dot(Z)) for v in q]))
    return o
def wall_clamp(q, feet, w=26.):
    ho = [hx(-w/2-1, w/2+1, 6.1).moved(L((0, y, z))) for y, z in q]; th = [hz(3.4, -.8, 30, 0, y) for y in (-93.5, 93.5)]
    lo = kit.cube(-w/2, w/2, -99, 99, -30, -1.7)+[kit.cube(-w/2, w/2, y-9, y+9, .6-h, -29) for y, h in zip((-90, 90), feet)]-ho-[hz(2.6, -12, 2, 0, y) for y in (-93.5, 93.5)]; hi = kit.cube(-w/2, w/2, -99, 99, -.7, 11)-ho-th
    return [kit._one(lo), kit._one(hi), kit._one(kit.cube(-w/2, w/2, -99, 99, 11.02, 13.5)-th)]
# the larger head: the bedplate is closed there, so the lines go through three round holes of 110 in it (crew/yaw.py): tube wall on starboard, lower and upper cross wall
HOLE3 = (((-1350., -2549., 1900.), (.47194, .84973, -.23499), 100.), ((-685.4, -2073.2, 2836.3), (-.5021, 0, .8648), 0.), ((-2279.4, -1399.6, 4316.5), (-.8476, 0, .5306), 0.))          # place, direction of the lines, and how far on along them the middle of the wall is; as in crew/yaw.py
ARM3 = ((7, .5, 197, (.2615, .9492, -.1751)), (9, .45, 298, (.113, .9888, .0974)), (10, .15, 292, (.0248, .9714, .236)))          # clamps: stretch, how far along it, from the lines to the wall along the arm, direction of the wall; measured on the casting of 24 Dec
def through():
    """corners of the nine lines from the floor through the three holes to the nose. Between the holes they run as a stiff bundle, three by three, 22 apart: every corner lies in the plane that halves the bend, so their distances stay the same. In front of the nose the three layers slide together into one flat row"""
    U = lambda v: Vector(*v).normalized() if not isinstance(v, Vector) else v.normalized(); (C_, nC), (A_, nA), (B_, nB) = [(Vector(*p), U(n)) for p, n, _ in HOLE3]; G = 22.; zf = FLOOR+27; w = L((-12031.3, 0, 5614), (0, 6, 0))
    p1 = C_-nC*330; K = Vector(p1.X, p1.Y, 1820); M = [K, p1, C_+nC*260, A_-nA*260, A_+nA*260, B_-nB*260, B_+nB*260]; e0 = Vector(-4987, -690, 4522); d = [U(b-a) for a, b in zip(M, M[1:]+[e0])]; Y = Vector(0, 1, 0); out = []
    for i in range(9):
        g, m = i//3-1, i%3-1; e = Y*(m*G)+nB.cross(Y)*(g*G); E, q = {5: e}, {}
        for k in range(5, 0, -1): h = d[k-1]+d[k]; q[k] = M[k]+E[k]-d[k]*(E[k].dot(h)/d[k].dot(h)); v = q[k]-M[k]; E[k-1] = v-d[k-1]*v.dot(d[k-1])
        h = d[5]+d[6]; q[6] = M[6]+e-d[5]*(e.dot(h)/d[5].dot(h)); q[0] = K+E[0]-Vector(0, 0, E[0].Z); v6 = U(d[6].cross(Y)); lay = M[6]+(e0-M[6])*.5+Y*((i-4)*20)+v6*(g*G)
        yr = -2815+20*i; xt = K.X-g*G; e1 = [(w*L((s_, -770+20*i, -350))).position for s_ in (7120, 6992+50*(i%2)*(i < 8))]
        out.append([Vector(-3480-20*i, yr, zf), Vector(xt, yr, zf), Vector(xt, yr, 1650)]+[q[k] for k in range(7)]+[lay]+e1)
    return out
def bundle(T, leg, t):
    """place square to the middle line, x across the rows, y from row to row, z along the lines; and where each line goes through: point and direction"""
    a, b = T[4][leg], T[4][leg+1]; O = a+(b-a)*t; n = (b-a).normalized(); q = []
    for r in T: u = (r[leg+1]-r[leg]).normalized(); q.append((r[leg]+u*((O-r[leg]).dot(n)/u.dot(n))-O, u))
    X = q[5][0]-q[3][0]; X = (X-n*X.dot(n)).normalized(); l = Plane(origin=O, x_dir=X, z_dir=n).location; Y = n.cross(X); return l, [((v.dot(X), v.dot(Y)), (u.dot(X), u.dot(Y), u.dot(n))) for v, u in q]
def comb3(q, w=26.):
    """clamp for three rows of three: four strips, cut through the middle of each row, on two screws"""
    r = abs(q[7][0][1]-q[4][0][1]); hw = max(abs(x) for (x, _), _ in q)+26; ho = [Solid.make_cylinder(6.1, 2*w, Plane(origin=(x-a*w/c, y-b*w/c, -w), z_dir=(a, b, c))) for (x, y), (a, b, c) in q]; sc = [Solid.make_cylinder(3.4, 200, Plane(origin=(x, -100, 0), z_dir=(0, 1, 0))) for x in (14-hw, hw-14)]
    return hw, r, [kit._one(kit.cube(-hw, hw, a+.2, b-.2, -w/2, w/2)-ho-sc) for a, b in ((-r-13, -r), (-r, 0), (0, r), (r, r+13))]
def plug3():
    """rubber plug with nine bores between two plates; four screws squeeze it against the hole and round the lines, so the casting needs no thread. Split along the rows"""
    ho = [kit.cyl(6.03, 120, -60, x, y) for x in (-22, 0, 22) for y in (-22, 0, 22)]; sc = [kit.cyl(3.2, 120, -60, *p) for p in ((44, 0), (-44, 0), (0, 44), (0, -44))]
    cut = lambda z0, z1, r: [kit._one((kit.cyl(r, z1-z0, z0)-ho-sc)&kit.cube(-60, 60, a+.1, b-.1, z0-1, z1+1)) for a, b in ((-60, -22), (-22, 0), (0, 22), (22, 60))]
    return C(cut(-30, 30, 54.95)), C(cut(30.05, 34, 52)+cut(-34, -30.05, 52))
def mains(add, rnd):
    N_, A = 'nacelle_shaft', 'nacelle'; g = dict(grp='grease'); r = No+65; sm = (M0+M1)/2
    aw = lambda i: 202.5+1.25*i; lane = lambda i: 4705+20*i; dn = lambda i: 270+(i+1-4.5)*2.2
    D = [15+60*i for i in range(6)]; T1 = {0: 315, 1: 375, 5: 435, 2: 255, 3: 195, 4: 135}         # the line that leaves first lies nearest to the distributors: none crosses another
    for i in range(8):
        y = -770+20*i; r0, a0 = math.hypot(y, 350), 180+math.degrees(math.atan2(350, -y)); s = MS(i+1)
        add(f'grease_line_bore_{i}', 'stainless', N_, lambda i=i, r0=r0, a0=a0: ctube(into([(6990+50*(i%2), r0, a0), (6955, r0, a0), (6830, 966, aw(i)), (4871+50*(i%2), 966, aw(i))]), 12, 60), what=f'main grease line {i+1} along the bore of the nose', held='clamps on the cable bands', **g)
        p = [(4869+50*(i%2), 966, aw(i)), (lane(i), 966, aw(i)), (lane(i), 990, 222), (lane(i), 990, 253), (lane(i), 966, dn(i)), (n0-55, 966, dn(i)), (n0-55, No+7, dn(i)), (s, No+7, dn(i)), (s, r+11, dn(i))]
        if i < 6: t1, sg = T1[i], 1 if T1[i] > 270 else -1; p += [(s, r+11, t1-3.2*sg), (sm+100, r+11, t1-2.6*sg), (sm+100, r+22, t1-1.1*sg), (sm+77, r+22, t1-1.1*sg)]
        else: p = p[:-1]+[(s, r+36, dn(i))]
        add(f'grease_line_front_{i}', 'stainless', N_, lambda p=p: ctube(p, 10, 26), what=f'main grease line {i+1}: round the front edge of the nose and in its groove under the front bearing to the space between the bearings', held='clamps, groove', **g)
    T3 = through() if H else None
    for i in range(9):                                            # on the nacelle's side: eight lines and the station's signal cable beside them
        ys = -3370+20*i; m = 7-i; yl = -3000+16*i; xk = -840+20*i; zk = 2010-25*i; zf = FLOOR+27; xt = -3480-20*i; yA = -2815+20*i; xB = -1330+20*i; y = -770+20*i
        q = [((-4000, ys, 2000), 20), ((-4000, ys, 2048), 30), ((-4140, ys, 2048), 30), ((-4140, ys, 1620), 30)] if i < 8 else [((-4071, -3317, FLOOR+805), 0), ((-4071, -3317, FLOOR+745), 25), ((-4163, -3300, FLOOR+745), 25), ((-4163, ys, FLOOR+690), 25), ((-4163, ys, 1620), 25)]
        q += [((-4214, ys, 1620), 30), ((-4214, ys, zf), 30), ((xt, ys, zf), 40), ((xt, yA, zf), 40), ((xB, yA, zf), 40), ((xB, yl, zf), 40), ((xk, yl, zf), 40), ((xk, yl, zk), 40), ((xk, -2390, zk), 40)]
        for j in () if H else BJ: v = bed(j, 24.4+math.degrees(20*i/bedR(j)), 45).position; q.append((tuple(v), 500 if j != 9.3 else 70))
        w = L((-12031.3, 0, 5614), (0, 6, 0)); e0 = [(w*L((s_, y, -350))).position for s_ in (7120, 6992+50*(i%2)*(i < 8))]; q += [(tuple(e0[0]), 80), (tuple(e0[1]), 0)]
        if H: q = q[:[p for p, _ in q].index((xt, yA, zf))+1]+[(tuple(v), b_) for v, b_ in zip(T3[i][1:], (40, 60, 70, 70, 100, 100, 100, 100, 100, 500, 80, 0))]
        nm, mt, wh = (f'grease_line_{i}', 'stainless', f'main grease line {i+1} from the station over the floor, through the starboard door and up the bedplate wall' if not H else f'main grease line {i+1} from the station over the floor and through three round holes of the bedplate to the nose') if i < 8 else ('station_signal_cable', 'cable_black', 'signal and supply cable of the grease station, laid beside its lines')
        add(nm, mt, A, lambda q=tuple(q), i=i: thin(path(q), 12 if i < 8 else 11.5), what=wh, held='clamps every half metre', **g)
    add('station_signal_nose', 'cable_black', N_, lambda: ctube(into([(6991, 703, 209.86), (6955, 703, 209.86), (6928, 966, 213), (6928, 966, 323.4), (6928, 906, 323.4), (6905, 906, 323.4)][:3]+[(6928, 990, 226), (6928, 990, 304), (6928, 966, 318), (6962, 906, 323.5), (6910.3, 906, 323.5)]), 11.5, 34), what='signal cable of the grease station, under the walkway to the junction box', held='ties, gland', grp='electrical')
    add('station_signal_gland', 'plastic_black', N_, lambda: kit.gland(12), at=[ax(6910.1, 906+Wn(6900), 323.5)], what='gland of the station cable', grp='electrical')
    fits = lambda: C([kit._one(kit._hexc(22, 16, 1, True)-kit.cyl(6.05, 40, -5)), kit._one(kit._hexc(19, 10, 18, True)-kit.cyl(6.05, 60, -5)), kit._one(kit._hexc(22, 16, -17, True)-kit.cyl(6.05, 60, -25))])
    w = L((-12031.3, 0, 5614), (0, 6, 0))
    add('grease_union', 'zinc_flake', N_, fits, at=[xc(4870+50*(i%2), 966, aw(i))*L((0, 0, 0), (0, 90, 0)) for i in range(8)], what='cutting-ring unions of the main lines, one hexagon after the other', held='tightened by hand and a turn', **g)
    add('grease_union_rear', 'zinc_flake', A, fits, at=[w*L((6991+50*(i%2), -770+20*i, -350), (0, 90, 0)) for i in range(8)], what='unions at the rear end of the nose', **g)
    add('station_fitting', 'zinc_flake', A, lambda: C([kit._one(kit._hexc(17, 14, 0, True)-kit.cyl(6.05, 40, -5)), kit._one(kit._hexc(17, 10, 15, True)-kit.cyl(6.05, 60, -5))]), at=[L((-4000, -3370+20*i, 1992.1)) for i in range(8)], what='fittings on the outlet block', **g)
    add('spare_plug', 'zinc_flake', N_, lambda: C([kit._hexc(17, 10, 0, True), kit._one(kit._hexc(14, 9, -10, True)-kit.cyl(5.05, 40, -30))]), at=[rd(MS(i+1), r+36.1, dn(i)) for i in (6, 7)], what='plugs on the two spare lines', **g)
    add('line_tag', 'label_yellow', A, lambda: kit.tube(6.9, 6.05, 22, -11), at=[L((-4000, -3370+20*i, 2024)) for i in range(8)]+[L((-3300, -3370+20*i, FLOOR+22), (0, 90, 0)) for i in range(8) if False]+[L((-1480 if not H else -1720, -2815+20*i, FLOOR+27), (0, 90, 0)) for i in range(8)], what='numbered sleeves on the grease lines', held='shrunk on', **g)
    add('line_tag_nose', 'label_yellow', N_, lambda: kit.tube(6.9, 6.05, 22, -11), at=[xc(s, 966+Wn(s), aw(i))*L((0, 0, 0), (0, 90, 0)) for s in (5010, 6700) for i in range(8)], what='numbered sleeves on the grease lines', held='shrunk on', **g)
    # clamps in the bore: a flat rake on each band and two on struts
    ra = 202.5+1.25*3.5
    rk = [x+30 for x in nose_bands()[1:4]] if H else [5190, 5790, 6390]
    for k, (x0_, w_) in enumerate([(0, rk)] if not H else [(0, rk[:1]), (-150, rk[1:])]): add('bore_rake'+'_rear'*k, 'aluminium', N_, lambda x0_=x0_: rake_c(8, 1.25, 966+x0_, 12, 988+x0_), at=[L((s, 0, 0), (ra, 0, 0)) for s in w_], what='clamps of the main lines on the cable bands', held='two M8 each', **g)
    add('bore_rake_screw', 'zinc_flake', N_, lambda: kit.bolt(8, 34), at=[rd(s, 951+Wn(s), ra+d*5.4, -1) for s in rk for d in (1, -1)], what='screws of the clamps', **g)
    fl = [L((x, -2735, FLOOR+27)) for x in (-3420, -3240, -2830, -2420, -1980, -1560 if not H else -1640)]+[L((x, -3290, FLOOR+27)) for x in (-4100, -3710)]
    wc = wall_clamps() if not H else []; wl = [l for l, _ in wc]
    add('line_rake', 'aluminium', A, lambda: rake(9, 20, 12, 26.9), at=fl, what='clamps of the main lines on the floor', held='two M6', **g)
    if not H: add('line_rake_wall', 'aluminium', A, lambda: C([s.moved(l) for (l, q), f in zip(wc, WALL) for s in wall_clamp(q, f)]), what='clamps of the main lines on the bedplate wall', held='two M6 in tapped pads', **g)
    add('line_rake_screw', 'zinc_flake', A, lambda: kit.bolt(6, 24), at=[l*L((0, y, 13.6)) for l in fl+wl for y in (-93.5, 93.5)], what='screws of the clamps', **g)
    # the lines cross two hinged plates over the yaw gear: with unions on both sides the stretch between them comes off when a plate must be opened
    add('floor_union', 'zinc_flake', A, fits, at=[L((x+50*(i%2), -2815+20*i, FLOOR+27), (0, 90, 0)) for x in (-2760,) for i in range(8)]+[L((-840+20*i, -3000+16*i, 1540+50*(i%2))) if not H else L((*tuple(T3[i][1])[:2], 1480+50*(i%2))) for i in range(8)], what='unions on both sides of the hinged plates over the yaw gear: the stretch between them comes off when a plate is opened', held='tightened by hand and a turn', acc='from the main floor', **g)
    if H: held3(add, T3, g)
    else: door_rake(add, g)
    # where people cross the lines on the floor: a tread cover
    add('line_cover', 'galvanised', A, lambda: kit._ext(kit._face(kit._poly([(0, y, z) for y, z in ((-2905, FLOOR+.1), (-2875, FLOOR+54), (-2595, FLOOR+54), (-2565, FLOOR+.1), (-2570, FLOOR+.1), (-2598, FLOOR+50), (-2872, FLOOR+50), (-2900, FLOOR+.1))])), (460, 0, 0)), at=[L((-3270, 0, 0))], what='tread cover over the lines where people walk', held='own weight, two screws', **g)
def door_rake(add, g):
    A = 'nacelle'
    # beside the door the lines stand up, clear of its rim: a bracket on the rim holds them
    dp = Plane(origin=(-760, -2936, 1700), x_dir=(0, 0, 1), z_dir=(.6247, -.7809, 0)).location; pd = math.hypot(20, 16); hit = Vector(-969.3, -2674.4, 1700.2); nn = Vector(-.344, -.914, .215).normalized(); fp = Plane(origin=hit+nn*.3, x_dir=(0, 0, 1), z_dir=nn).location
    add('door_rake', 'aluminium', A, lambda: rake(9, pd, 12, 21.9), at=[dp], what='clamp of the main lines beside the starboard door', held='two M6 on the bracket', **g)
    add('door_rake_screw', 'zinc_flake', A, lambda: kit.bolt(6, 24), at=[dp*L((0, d*(4*pd+13.5), 13.6)) for d in (1, -1)], what='screws of the clamp', **g)
    add('door_bracket', 'galvanised', A, lambda: kit._one((kit.cube(-20, 20, -4*pd-19, 4*pd+19, -32, -22)+kit.cube(-15, 15, -15, 15, -380, -31)).moved(dp)-kit.cube(-300, 300, -300, 300, -200, 4).moved(fp)+kit.plate(150, 90, 8, 5).moved(fp)-[kit.cyl(5.5, 60, -20, x, 0).moved(fp) for x in (-58, 58)]), what='bracket on the rim of the door for the main lines', held='two M10 in the rim', **g)
    add('door_bracket_bolt', 'zinc_flake', A, lambda: kit.bolt(10, 30), at=[fp*L((x, 0, 8.05)) for x in (-58, 58)], what='bolts of the bracket', **g)
def held3(add, T, g):
    """what holds the nine lines on their way through the larger bedplate"""
    A = 'nacelle'; f_ = lambda leg, p, n, o: (Vector(*p)+Vector(*n)*o-T[4][leg]).dot((T[4][leg+1]-T[4][leg]).normalized())/(T[4][leg+1]-T[4][leg]).length; at = [bundle(T, leg, f_(leg, *h))[0] for leg, h in zip((4, 6, 8), HOLE3)]
    add('line_plug', 'rubber', A, lambda: plug3()[0], at=at, what='rubber plug round the nine lines in a hole of the bedplate', held='four screws squeeze it', **g)
    add('line_plug_plate', 'stainless', A, lambda: plug3()[1], at=at, what='plates of the plug', held='four M6', **g)
    add('line_plug_screw', 'zinc_flake', A, lambda: C([kit.bolt(6, 74).moved(L((0, 0, 34.05))), kit._one(kit._hexc(10, 5, -39.1, True)-kit.cyl(3.05, 20, -45))]), at=[l*L((x, y, 0)) for l in at for x, y in ((44, 0), (-44, 0), (0, 44), (0, -44))], what='screws of the plug', **g)
    # three clamps between the holes and on the way to the nose, each on an arm from the wall
    for k, (leg, t, far, nw) in enumerate(ARM3):
        l, q = bundle(T, leg, t); hw, r, strips = comb3(q); y0 = r+13.2; add(f'line_comb_{k}', 'aluminium', A, lambda q=q: C(comb3(q)[2]), at=[l], what='clamp of the nine lines, four strips cut through the rows', held='two M6 on an arm', **g)
        n = Vector(*nw).normalized(); o = (l*L((-far, r+18, 0))).position; X = (l*L((0, 0, 1))).position-l.position; X = (X-n*X.dot(n)).normalized(); fp = Plane(origin=o+n*3, x_dir=X, z_dir=n).location
        add(f'line_arm_{k}', 'galvanised', A, lambda l=l, hw=hw, y0=y0, far=far, fp=fp: kit._one(((kit.cube(-far-60, hw, y0, y0+10, -20, 20)-[Solid.make_cylinder(3.4, 60, Plane(origin=(x, y0-20, 0), z_dir=(0, 1, 0))) for x in (14-hw, hw-14)]).moved(l)-kit.cube(-300, 300, -300, 300, -300, 4).moved(fp))+(kit.cube(-65, 65, -40, 40, 0, 10)-[kit.cyl(5.5, 60, -20, x) for x in (-46, 46)]).moved(fp)), what='arm of a clamp of the grease lines, welded to its foot', held='two M10 in tapped spots of the bedplate wall', **g)
        add(f'line_arm_bolt_{k}', 'zinc_flake', A, lambda: kit.bolt(10, 30), at=[fp*L((x, 0, 10.05)) for x in (-46, 46)], what='bolts of the arm', **g)
        ln = 10*math.ceil((2*r+36.4+8)/10); add(f'line_comb_screw_{k}', 'zinc_flake', A, lambda r=r, ln=ln: C([kit.bolt(6, ln), kit._one(kit._hexc(10, 5, -(2*r+36.4)-5.05, True)-kit.cyl(3.05, 20, -(2*r+36.4)-10))]), at=[l*L((x, y0+10.05, 0), (-90, 0, 0)) for x in (14-hw, hw-14)], what='screws of the clamp, through the arm and all four strips', **g)
def bedR(j): f = min(int(j), 9); return BR[f]+(BR[f+1]-BR[f])*(j-f)-35
def rake_c(n, da, r, d, rw):
    """the same clamp bent to the bore: tubes at radius r, da degrees apart, wall at radius rw"""
    a = (n-1)*da/2; H = [hx(-20, 20, d/2+.05).moved(xc(0, r, -a+da*i)) for i in range(n)]
    sc = lambda q: [hz(q, -45, 45).moved(rd(0, r, w)) for w in (a+1.025, -a-1.025)]; return C([kit._one(secr(-13, 13, r+.5, rw, -a-1.9, a+1.9, .5)-H-sc(3.4)), kit._one(secr(-13, 13, r-d/2-9, r-.5, -a-1.9, a+1.9, .5)-H-sc(4.5))])
# ------------------------------------------------------------------ slip ring
def cab(i): return (60.+4.9*i) if H else 62.5+4.2*i                                     # angles of the six power cables along the top of the nose
ZF, HB = -920., 320.                                              # underside of the floor through the nose, half its width
def slip(add, rnd):
    """It stands on the axis of the rotor and nowhere else: hung beside the axis, its cables to the hub would be dragged round a circle once a turn. So it is slim, hangs from the top on one hanger, and people pass below it: a round body of 700 mm between housing and floor."""
    R_, N_ = 'rotor', 'nacelle_shaft'; e = dict(grp='electrical'); a0 = 4640.; h0, h1 = a0+142, a0+690; Rh = 185.; up = L((0, 0, 0), (90, 0, 0)); six = [60*i for i in range(6)]
    # driven side, from the star in the hub: tube, rubber coupling, drum with the sockets
    t1 = a0-112; s3 = (90, 210, 330)                              # three thin cables of the safety chain, between those of the hub: plugs at r 70, combs at r 86
    add('slip_drive_tube', 'steel_painted', R_, lambda: kit._one(rev([(3600.05, 33), (3600.05, 76), (3612, 76), (3612, 44), (3620, 38), (t1, 38), (t1, 22), (t1+34, 22), (t1+34, 0), (t1-12, 0), (t1-12, 33)])-[hx(3590, 3620, 5.6).moved(l) for l in around(6, 60, phase=30)]), what='tube from the star in the hub to the slip ring: turns it and carries the six cables of the hub', held='six M10 on the star', acc='from the hub', **e)
    add('slip_drive_bolt', 'zinc_flake', R_, lambda: kit.bolt(10, 26), at=[ax(3612.05, 60, 30+q) for q in six], what='bolts of the drive tube', **e)
    def claw(a, d, k): return kit._one(ring(*sorted((a, a+34*d)), 22.05, 46, 1)+[secr(*sorted((a+33*d, a+48*d)), 27, 46, 120*i+k-25, 120*i+k+25, .5) for i in range(3)])
    add('slip_coupling_front', 'steel_machined', R_, lambda: claw(t1+.1, 1, 0), what='coupling half on the drive tube', held='key and grub screw', **e)
    add('slip_coupling_rear', 'steel_machined', R_, lambda: claw(a0-28, -1, 60), what='coupling half on the slip ring', held='key and grub screw', **e)
    add('slip_coupling_star', 'rubber', R_, lambda: kit._one(ring(t1+35, t1+48, 12, 26.5, .5)+[secr(t1+35.5, t1+47.5, 25, 45, 60*i+30-4.5, 60*i+30+4.5, .3) for i in range(6)]), what='rubber star between the coupling halves: takes the small wander of the hub off the slip ring bearings', held='shut in between the claws', **e)
    comb = lambda q0: kit._one((kit._one(ring(-15, 15, 38.05, 138, 1.5)-[hx(-20, 20, 24.1, 16).moved(xc(0, 110, q)) for q in six]-[box(-20, 20, 112, 150, -21, 21).moved(L((0, 0, 0), (q, 0, 0))) for q in six]-[hx(-20, 20, 7.1, 12).moved(xc(0, 86, q)) for q in s3]-[box(-20, 20, 87, 150, -6.6, 6.6).moved(L((0, 0, 0), (q, 0, 0))) for q in s3]))&sec([(-20, 0), (20, 0), (20, 150), (-20, 150)], q0+.05, q0+179.95))          # in two halves, cut between the slots: a whole one could not be put on the tube
    add('slip_comb', 'plastic_black', R_, lambda: comb(15), at=[L((s, 0, 0)) for s in (3800, 4080, 4360)], what='one half of a comb on the drive tube: each cable of the hub is laid in from outside', held='strap round both halves, two grub screws on the tube', **e)
    add('slip_comb_lower', 'plastic_black', R_, lambda: comb(195), at=[L((s, 0, 0)) for s in (3800, 4080, 4360)], what='other half of a comb on the drive tube: each cable of the hub is laid in from outside', held='strap round both halves, two grub screws on the tube', **e)
    add('slip_comb_strap', 'stainless', R_, lambda: C([ring(-6, 6, 138.05, 139.2, .2), box(-7, 7, 139.25, 146, -9, 9)]), at=[L((s, 0, 0)) for s in (3800, 4080, 4360)], what='straps that shut the combs', held='worm screw', **e)
    fq = [30+q for q in six]                                      # the drum is open in front until its shrink disc is drawn tight; then the plate with the sockets closes it
    add('slip_flange', 'steel_painted', R_, lambda: kit._one(rev([(a0+14.05, 155), (a0+14.05, 160), (a0+130, 160), (a0+130, 46.05), (a0+76, 46.05), (a0+76, 54), (a0+116, 54), (a0+116, 155)])-[hz(3.2, 150, 165, 0, 0, 8).moved(rd(a0+21, 0, q)) for q in fq]), what='driving drum of the slip ring: turned by the hub', held='shrink disc on the hollow shaft', acc='from the hub', **e)
    add('slip_front_plate', 'steel_painted', R_, lambda: kit._one(rev([(a0, 0), (a0, 160), (a0+14, 160), (a0+14, 0)])+[kit._one(sec([(a0+13, 146), (a0+13, 154.95), (a0+28, 154.95), (a0+28, 146)], q-7, q+7)) for q in fq]-[hx(a0-5, a0+30, 32, 16).moved(xc(0, 110, q)) for q in six]-[hx(a0-5, a0+30, 10, 12).moved(xc(0, 70, q)) for q in s3]-[hx(a0-5, a0+9, 4.05, 8).moved(xc(0, 36, 45+90*i)) for i in range(4)]-[hz(2.55, 140, 160, 0, 0, 8).moved(rd(a0+21, 0, q)) for q in fq]), what='front plate of the drum with the six plug sockets: it closes the drum when the shrink disc is tight', held='six M6 through the rim of the drum', acc='from the hub', **e)
    add('slip_front_screw', 'stainless', R_, lambda: kit._one(kit._one(hz(2.9, -12, .1)+hz(5, 0, 3.2))-hz(1.9, 1, 5, n=6)), at=[rd(a0+21, 160, q) for q in fq], what='M6 screws of the front plate', held='thread in the lugs of the plate', **e); OPEN['slip_front_plate'] = OPEN['slip_front_screw'] = 'whole'
    add('slip_drive_stub', 'steel_machined', R_, lambda: rev([(a0-60, 0), (a0-60, 22), (a0-10, 22), (a0-10, 46), (a0-.05, 46), (a0-.05, 0)])-[hx(a0-20, a0+5, 4.1, 8).moved(xc(0, 36, 45+90*i)) for i in range(4)], what='stub of the drum for the coupling', held='four M8', **e)
    add('slip_drive_screw', 'zinc_flake', R_, lambda: kit.bolt(8, 18, 'socket'), at=[ax(a0-10.05, 36, 45+90*i, -1) for i in range(4)], what='screws of the stub', **e)
    add('slip_socket', 'plastic_black', R_, lambda: apart([kit.cyl(4, 34, -8, 14*math.cos(t), 14*math.sin(t)) for t in (.5, 2.6, 4.7)], [kit.tube(31.9, 27, 60, -14), kit.tube(42, 32, 8, 14.05), kit.cyl(26.9, 20, 8)]), at=[ax(a0, 110, q) for q in six], what='plug sockets for the hub cables', held='four screws each', **e)
    add('slip_shaft', 'steel_machined', R_, lambda: ring(a0+77, h1+70, 34, 46, 2), what='hollow shaft of the slip ring', held='two ball bearings in the housing', **e)
    b = a0+63
    add('slip_shrink_disc', 'steel_machined', R_, lambda: C([rev([(b+15, 55), (b+24, 55), (b+24, 92), (b+15, 92)])-[hx(b, b+50, 4.45, 6).moved(xc(0, 74, 36*i)) for i in range(10)], rev([(b+26, 55), (b+35, 55), (b+35, 92), (b+26, 92)])-[hx(b, b+50, 3.4, 6).moved(xc(0, 74, 36*i)) for i in range(10)], rev([(b+17, 54.05), (b+33, 54.05), (b+33, 54.95), (b+17, 54.95)])]), what='shrink disc: clamps the driving drum on the hollow shaft without a key', held='ten M8', **e)
    add('slip_shrink_screw', 'zinc_flake', R_, lambda: kit._one(hz(3.85, -20, .1)+hz(6.5, 0, 5.3, n=6)), at=[ax(b+15, 74, 36*i, -1) for i in range(10)], what='screws of the shrink disc, drawn up crosswise from the front, through the open drum', **e); OPEN['slip_shrink_screw'] = 'whole'
    add('safety_socket', 'plastic_black', R_, lambda: kit._one(kit.rev([(7, -14), (9.8, -14), (9.8, -4.05), (15, -4.05), (15, -.05), (9.8, -.05), (9.8, 20), (0, 20), (0, 6), (7, 6)])), at=[ax(a0, 70, q) for q in s3], what='sockets of the safety chain on the slip ring, one a blade', held='nut behind the plate', **e)
    add('safety_rotor_cable', 'cable_yellow', R_, lambda: thin(path([(cp(a0+20.1, 70, 0), 0), (cp(a0+43, 70, 0), 9), (cp(a0+43, 8, 0), 9), (cp(a0+110, 8, 0), 0)]), 6), at=[L((0, 0, 0), (q, 0, 0)) for q in s3], what='cables from these sockets to the two signal rings of the safety chain', held='gland and terminal', **e)
    add('slip_rotor_cable', 'cable_black', R_, lambda: thin(path([(cp(a0+28.1, 110, 0), 0), (cp(a0+61, 110, 0), 17), (cp(a0+61, 21, 0), 17), (cp(a0+110, 21, 0), 0)]), 15), at=[L((0, 0, 0), (q, 0, 0)) for q in six], what='cables from the plug sockets into the hollow shaft and on to the rings', held='gland and terminal', **e); OPEN['slip_rotor_cable'] = OPEN['slip_socket'] = OPEN['slip_flange'] = 'whole'
    ps = [h0+62+46*i for i in range(8)]
    add('slip_power_ring', 'copper', R_, lambda: ring(-12, 12, 54, 120, 2)-ring(-3, 3, 116, 123, .5), at=[L((s, 0, 0)) for s in ps], what='power rings: three phases, neutral and earth for the pitch drives, the rest spare', held='on an insulating sleeve', **e)
    OPEN['slip_power_ring'] = OPEN['slip_insulator'] = 'whole'
    add('slip_insulator', 'glass_laminate', R_, lambda: rev([(-10.9, 54), (10.9, 54), (10.9, 114), (5, 118), (5, 132), (3, 135), (-3, 135), (-5, 132), (-5, 118), (-10.9, 114)]), at=[L((s+23, 0, 0)) for s in ps[:-1]]+[L((ps[0]-23, 0, 0)), L((ps[-1]+23, 0, 0))], what='insulating discs between the rings: long way for a creeping current', held='clamped in the stack', **e)
    ss = [ps[-1]+48+7*i for i in range(14)]
    add('slip_signal_ring', 'brass', R_, lambda: rev([(-2.2, 54), (2.2, 54), (2.2, 88), (.7, 86), (-.7, 86), (-2.2, 88)]), at=[L((s, 0, 0)) for s in ss], what='signal rings with a V groove for wire brushes', held='cast in the signal block', **e); OPEN['slip_signal_ring'] = OPEN['slip_signal_ins'] = 'whole'
    add('slip_signal_ins', 'plastic_red', R_, lambda: ring(-1.2, 1.2, 54, 91, .3), at=[L((s+3.5, 0, 0)) for s in ss], what='insulation between the signal rings', **e)
    add('slip_sleeve', 'winding_epoxy', R_, lambda: ring(h0+26, ss[-1]+8, 46.05, 53.9, 1), what='insulating sleeve on the shaft', **e)
    # housing
    H4 = [(r, z) for r in (212, 240) for z in (-40, 40)]
    for nm, s in (('front', h0), ('rear', h1-16)):
        add(f'slip_endplate_{nm}', 'steel_painted', N_, lambda s=s: kit._one(ring(s, s+16, 72, Rh, 2)+box(s, s+16, 150, 262, -60, 60).moved(up))-[hx(s-5, s+30, 6.1).moved(l) for l in around(8, Rh-16, phase=22.5)]-[hx(s-5, s+30, 6.9).moved(xc(0, r, 90)*L((0, 0, z))) for r, z in H4]-([hx(s-5, s+30, 2.6, 8).moved(xc(0, 177, q)) for q in (0, 90, 180, 270)] if s == h0 else []), what=f'{nm} end plate of the housing with the bearing seat and the ear for the hanger', held='tie rods', **e)
    add('slip_bearing', 'bearing_steel', N_, lambda: C([ring(-8, 8, 60, 71.9, 1), ring(-8, 8, 46.05, 54, 1)]+[_ball(5.5).moved(L((0, 57*math.cos(t), 57*math.sin(t)))) for t in [2*math.pi*i/14 for i in range(14)]]), at=[L((h0+8, 0, 0)), L((h1-8, 0, 0))], what='ball bearings of the slip ring', **e)
    add('slip_shell', 'steel_painted', N_, lambda: secr(h0+16.05, h1-16.05, Rh-4, Rh, 181, 359, .5), what='lower half of the housing: also the guard towards those who pass below', held='screwed to the end plates', **e)
    add('slip_lid', 'steel_painted', N_, lambda: secr(h0+16.05, h1-16.05, Rh-4, Rh, 1, 179, .5), what='hinged lid of the housing', held='two latches and a hinge', acc='standing beside it in the nose', **e)
    add('slip_lid_seal', 'rubber', N_, lambda: box(h0+17, h1-17, Rh-10, Rh-.2, -5, 5), at=[L((0, 0, 0), (q, 0, 0)) for q in (0, 180)], what='seal strip under the lid', **e)
    add('slip_hinge', 'stainless', N_, lambda: kit.hinge(90), at=[xc(s, Rh, 180)*L((0, .3, 0), (-90, 0, 0))*L((0, 0, 0), (0, 0, 90)) for s in (h0+120, h1-120)], what='hinges of the lid', held='screws', **e)
    add('slip_latch', 'stainless', N_, lambda: kit.latch(), at=[xc(s, Rh, 0)*L((0, 0, 0), (-90, 0, 0)) for s in (h0+120, h1-120)], what='latches of the lid', held='screws', **e)
    add('slip_tie_rod', 'steel_bolt', N_, lambda: C([cyl(h0-6.5, h1+14, 6)]+[kit._one(kit._hexc(18, 6 if d < 0 else 9.6, 0, True)-kit.cyl(6.01, 20, -2)).moved(L((s, 0, 0), (0, 90*d, 0))) for s, d in ((h0-.05, -1), (h1+.05, 1))]), at=around(8, Rh-16, phase=22.5), what='tie rods between the end plates', **e)
    # brush gear
    post = (45, 135)
    add('brush_post', 'winding_epoxy', N_, lambda: cyl(h0+16, h1-16, 9), at=[xc(0, 162, a)*L((0, 0, q)) for a in post for q in (-28, 28)], what='insulating posts that carry the brush holders', held='screwed into the end plates', **e)
    def holder(): return C([kit._one(kit.cube(-9, 9, -40, 40, 150, 171)-[kit.cyl(9.2, 60, -30).moved(L((0, 0, 0), (0, 90, 0))).moved(L((0, y, 162))) for y in (-28, 28)]), kit._one(kit.cube(-10, 10, -17, 17, 126, 149.9)-kit.cube(-7.9, 7.9, -12.9, 12.9, 120, 151)-kit.cube(-3, 3, 12, 20, 131, 151))])
    ha = [xc(s, 0, a)*L((0, 0, 0), (-90, 0, 0)) for s in ps for a in post]
    add('brush_holder', 'brass', N_, holder, at=ha, what='brush holders on the insulating posts', held='clamped', **e)
    add('brush_carbon', 'carbon', N_, lambda: kit.cube(-7.5, 7.5, -12.5, 12.5, 120.2, 137), at=ha, what='carbon brushes, worn part way', held='spring', **e)
    add('brush_spring', 'steel_bolt', N_, lambda: coil(12, 13, 4, 1.8, 10).moved(L((0, 0, 137))), at=ha, what='springs that press the brushes', **e)
    add('brush_pigtail', 'copper', N_, lambda: thin(Wire([Edge.make_spline([(0, 12.8, 134), (0, 21, 136), (7, 27, 142), (12.5, 29, 153), (12.5, 25, 166), (7, 18, 173.6), (0, 10, 173.6)])]), 4), at=ha, what='copper pigtails from brush to bus', **e)
    add('signal_brush', 'stainless', N_, lambda: C([kit.cube(-3, 3, -14, 14, 130, 142), kit.rod((-1.2, -10, 130), (-1.2, 2, 87), .8), kit.rod((1.2, 10, 130), (1.2, -2, 87), .8)]), at=[xc(s, 0, a)*L((0, 0, 0), (-90, 0, 0)) for s in ss for a in post], what='wire brushes of the signal rings', held='brush block', **e)
    add('signal_block', 'plastic_grey', N_, lambda: kit._one(kit.cube(ss[0]-8, ss[-1]+8, -22, 22, 142.05, 152)+kit.cube(ss[0]+20, ss[0]+40, -40, 40, 150, 171)-[kit.cyl(9.2, 200, -100).moved(L((ss[0], 0, 0), (0, 90, 0))).moved(L((0, y, 162))) for y in (-28, 28)]), at=[xc(0, 0, a)*L((0, 0, 0), (-90, 0, 0)) for a in post], what='brush blocks of the signal rings', held='on the insulating posts', **e)
    # one hanger from the top: carries the housing and keeps it from turning. Nothing at the sides, nothing below
    nb = nose_bands(); P6 = [(s, q, z) for s in nb[:2] for q in (13, 46) for z in (84.3, 95.7)]
    def hang():
        o = box(nb[0]+4, h1+42, 955, 963, -60, 60)+[box(nb[0]+4, h1+42, 962, 981, *q) for q in ((-60, -54), (54, 60))]
        for s in nb[:2]: o = o+secr(s+4, s+56, 978, 989.9, -8, 8, .5)
        for a, b, c, d in ((h0-12.1, h0-.1, h0-42, h0-12), (h1+.1, h1+12.1, h1+12, h1+42)): o = o+box(a, b, 190, 957, -60, 60)+[box(c, d, 200, 957, *q) for q in ((-60, -52), (52, 60))]
        return kit._one(o)-[hx(s-9, s+9, 6.9).moved(xc(0, r, 0)*L((0, 0, z))) for s in (h0-6, h1+6) for r, z in H4]-[hz(5.6, -20, 20).moved(rd(s+x, 980, w-90)) for s in nb[:2] for x in (13, 46) for w in (84.3, 95.7)]
    add('slip_hanger', 'steel_painted', N_, lambda: hang().moved(up), what='hanger: carries the slip ring from the top of the nose and holds its housing still, the only torque arm', held='eight M10 in the first two cable bands', acc='the slip ring goes in through the nose with its hanger on, lying on the floor plates, and is lifted with two chain hoists', **e)
    add('slip_hanger_bolt', 'zinc_flake', N_, lambda: kit.bolt(10, 21), at=[rd(s+x, 977.9, w, -1) for s, x, w in P6], what='bolts of the hanger in the cable bands', **e)
    add('slip_ear_bolt', 'zinc_flake', N_, lambda: C([kit.bolt(12, 42), kit.nut(12).moved(L((0, 0, -38)))]), at=[xc(h0-12.15, r, 90)*L((0, 0, z), (0, -90, 0)) for r, z in H4]+[xc(h1+12.15, r, 90)*L((0, 0, z), (0, 90, 0)) for r, z in H4], what='bolts between hanger and housing', **e)
    def guard(a): return kit._one(secr(4480, h0-9, 172, 174, a+.3, a+179.7, .3)-[box(4500+80*i, 4562+80*i, 160, 180, -14, 14).moved(L((0, 0, 0), (a+30+20*k, 0, 0))) for i in range(3) for k in range(7)]+[box(h0-34, h0-.1, 173.5, 181, -14, 14).moved(L((0, 0, 0), (a+q, 0, 0)))-hx(h0-40, h0+5, 3.3, 8).moved(xc(0, 177, a+q)) for q in (45, 135)])
    add('slip_guard', 'steel_yellow', N_, lambda: C([guard(-45), guard(135)]), what='guard in two halves over the turning drum and plugs', held='four M6 on the front end plate', acc='each half comes off to the side', **e)
    add('slip_guard_screw', 'zinc_flake', N_, lambda: kit.bolt(6, 46, 'button'), at=[ax(h0-34.05, 177, q, -1) for q in (0, 90, 180, 270)], what='screws of the guard', **e)
    # encoder, plugs of the fixed cables, plates
    add('encoder', 'aluminium', N_, lambda: C([kit.cyl(29, 40, 0), kit.cyl(25, 12, 40), kit.rev([(0, -30), (12, -30), (12, -20), (9, -18), (12, -16), (9, -14), (12, -12), (9, -10), (12, -8), (12, 0), (0, 0)]), gl(12).moved(L((29, 0, 20), (0, 90, 0)))]), at=[L((h1+102, 0, 0), (0, 90, 0))], what='encoder with bellows coupling: rotor position for the pitch control', held='bracket on the end plate', **e)
    add('encoder_bracket', 'aluminium', N_, lambda: C([ring(h1+103, h1+109, 29.05, 88, 1)]+[box(h1+.05, h1+102.9, 74.5, 86.5, -5, 5).moved(L((0, 0, 0), (q, 0, 0))) for q in (90, 210, 330)]), what='bracket of the encoder', held='three pillars', **e)
    add('slip_plug', 'plastic_black', N_, lambda: C([kit.rev([(0, 0), (26, 0), (26, 24), (22, 26), (22, 58), (0, 58)]), kit.tube(29, 26.05, 14, 10)]), at=[ax(h1, 128, a) for a in PP+PS], what='plugs of the fixed cables', held='bayonet ring', **e)
    add('slip_plate', 'label', N_, lambda: kit.data_plate(110, 70), at=[rd(h0+230, Rh, 330)], what='data plate of the slip ring', grp='electrical')
    add('slip_warning', 'label_yellow', N_, lambda: kit.label(120, 60), at=[rd(h1-160, Rh, 118), rd(h1-160, Rh, 330)], what='warning: live parts, isolate before opening', grp='electrical')
def gl(d): return kit.gland(d)
LAMPS = (4990, 6110) if H else (4990, 5850, 6375)
PP, PS = (36, 72, 108, 144, 180, 216), (252, 288, 324, 360)       # plugs on the slip ring, degrees: power cables, signal cables
def nose_bands(): return [4640., 5160., 5920., 6330., 6840.] if H else [4640., 5160., 5760., 6330., 6840.]
def Wn(x):
    """how far the wall of the bore has come in at x: the larger nose is bored 1000 in front, 850 behind"""
    if not H: return 0.
    a, b, r = H['cone']['bore']; return (r-Ni)*min(1., max(0., (x-a)/(b-a)))
def into(p):
    """a line of points (s, r, angle) along the wall (r over 850) follows the wall where the bore narrows"""
    if not H: return p
    a, b, _ = H['cone']['bore']; f = lambda q: (q[0], q[1]+Wn(q[0]), q[2]) if q[1] > 850 else q; o = [f(p[0])]
    for u, v in zip(p, p[1:]):
        if u[1] > 850 and v[1] > 850: o += [f((x, u[1]+(v[1]-u[1])*(x-u[0])/(v[0]-u[0]), u[2]+(v[2]-u[2])*(x-u[0])/(v[0]-u[0]))) for x in ((a-20, b+10) if v[0] > u[0] else (b+10, a-20)) if min(u[0], v[0])+15 < x < max(u[0], v[0])-15]
        o.append(f(v))
    return o
def fl(x): return ZF if not H else ZF+161*min(1., max(0., (x-5222.)/696.))          # underside of the floor: behind it climbs with the bore, as low as its corners allow
# ------------------------------------------------------------------ on the outside of the shaft
def outside(add, rnd):
    R_, N_ = 'rotor', 'nacelle_shaft'; b0 = f1+H['taper'][0]+20 if H else f1+260          # thick shaft: behind the taper, on the straight part
    add('shaft_clamp_liner', 'rubber', R_, lambda: tube(b0, b0+80, Ro, Ro+5), what='liner under the clamp band', held='band')
    if H:                                                        # thick shaft: flat, parallel lugs, so that head and nut sit square
        lug = lambda q, d: kit.cube(b0+5, b0+75, Ro+12, Ro+80, *sorted((d*5.3, d*34))).moved(L((0, 0, 0), (q, 0, 0)))
        half = lambda q: kit._one(secr(b0, b0+80, Ro+5.05, Ro+25, .16+q, 179.84+q, 2)+lug(q, 1)+lug(q+180, -1))-[kit.cyl(11, 160, -80).moved(xc(b0+20+40*i, Ro+55, w)) for i in (0, 1) for w in (0, 180)]
        band, bolt_, bat = lambda: C([half(0), half(180)]), lambda: C([kit.bolt(20, 100), kit.nut(20).moved(L((0, 0, -84.2)))]), [xc(b0+20+40*i, Ro+55, q)*L((0, 0, 34.05)) for i in (0, 1) for q in (0, 180)]
    else: band, bolt_, bat = lambda: C([secr(b0, b0+80, Ro+5.05, Ro+25, .15+q, 179.85+q, 2)+secr(b0+5, b0+75, Ro+20, Ro+80, .15+q, 1.1+q, 1)+secr(b0+5, b0+75, Ro+20, Ro+80, 178.9+q, 179.85+q, 1)-[kit.cyl(11, 160, -80).moved(xc(b0+20+40*i, Ro+55, w)) for i in (0, 1) for w in (0, 180)] for q in (0, 180)]), lambda: C([kit.bolt(20, 100), kit.nut(20).moved(L((0, 0, -80.6)))]), [xc(b0+20+40*i, Ro+55, 1.1+q) for i in (0, 1) for q in (0, 180)]
    add('shaft_clamp_band', 'steel_painted', R_, band, what='split clamp band for cable ties and the balance of the shaft', held='two bolts across each split')
    add('shaft_band_bolt', 'zinc_flake', R_, bolt_, at=bat, what='bolts of the clamp band')
    s1 = 6100.                                                   # speed ring: teeth for the pickups
    def sr():
        s = ring(s1, s1+14, Ro+.05, Ro+34, 1); return s-[box(s1-5, s1+20, Ro+18, Ro+40, -22, 22).moved(L((0, 0, 0), (6*i, 0, 0))) for i in range(60)]
    add('speed_ring', 'steel_machined', R_, sr, what='toothed ring, 60 teeth: speed and overspeed pickups count it', held='shrunk on, three set screws')
    add('earth_track', 'copper', R_, lambda: ring(5960, 6030, Ro+.05, Ro+8, 1), what='copper track for the earthing brushes: leads lightning and shaft currents past the bearings', held='bolted joints, conductive paste')
    st = 6162.                                                   # brackets on the front edge of the stator's inner cylinder (r 1650..1690; round the thick shaft 1995..2060)
    br = [a for a in (120, 150, 210, 240, 300, 330)]
    def bra(): return kit._one(kit.cube(-150, 0, -30, 30, 0, 8)+kit.cube(-8, 0, -30, 30, 0, 70)-kit.cyl(7, 30, -5, -20, 15)) if False else kit._one(kit.cube(-190, 0, -34, 34, 0, 8)+kit.cube(-8, 0, -34, 34, -46, 8)+kit.cube(-60, 0, -4, 4, -40, 1)-[hx(-20, 5, 6.6).moved(L((0, y, -30))) for y in (-20, 20)]-hz(5.4, -5, 15, -62.9, 16))
    add('earth_bracket', 'steel_painted', 'stator', bra, at=[rd(6169.9, Ro+100, a) for a in br], what='brackets of brushes and pickups', held='bolted to the front edge of the stator cylinder')
    hb = [rd(5995, Ro, a) for a in br]
    add('earth_holder', 'brass', 'stator', lambda: C([kit._one(kit.cube(-34, 34, -22, 22, 22, 78)-kit.cube(-26, 26, -14, 14, 10, 90)), kit.cube(-34, 34, -22, 22, 78.05, 86), kit.cube(-34, -26, -22, 22, 86.05, 99.9)]), at=hb, what='holders of the earthing brushes', held='bolted under the bracket')
    add('earth_brush', 'carbon', 'stator', lambda: kit.cube(-25.8, 25.8, -13.8, 13.8, 8.1, 56), at=hb, what='carbon brushes with copper: earth the shaft', held='spring in the holder')
    add('earth_spring', 'steel_bolt', 'stator', lambda: coil(20, 22, 5, 2.4).moved(L((0, 0, 56))), at=hb, what='springs of the earthing brushes')
    pk = [99, 189, 279]
    add('pickup_bracket', 'galvanised', 'stator', lambda: kit._one(kit.cube(-90, 0, -25, 25, 0, 6)+kit.cube(-6, 0, -25, 25, -60, 6)-kit.cyl(9.1, 30, -5, -56.9, 0)), at=[rd(6169.9, Ro+110, a) for a in pk], what='brackets of the speed pickups', held='two M8 on the stator cylinder')
    add('pickup', 'brass', 'stator', lambda: C([kit.cyl(9, 90, 0), kit.cyl(7.5, 14, 90)]+[kit._one(kit._hexc(24, 5, z, True)-kit.cyl(9.02, 200, -5)) for z in (66.95, 78.05)]), at=[rd(6168-55, Ro+38, a) for a in pk], what='inductive pickups over the speed ring, 4 mm gap', held='two lock nuts')
    ST = dict(grp='electrical')
    add('earth_bracket_bolt', 'zinc_flake', 'stator', lambda: kit.bolt(12, 36), at=[xc(6161.8, Ro+70, a)*L((0, 0, z), (0, -90, 0)) for a in br for z in (-20, 20)], what='bolts of the brush brackets', held='tapped tube of the stator frame')
    add('earth_lead', 'copper', 'stator', lambda: C([thin(path([((-34.1, 0, 93), 0), ((-52, 0, 93), 10), ((-52, 0, 116), 10), ((40, 16, 114), 30), ((101.5, 16, 112.7), 0)]), 9), kit.tube(10, 5.2, 4, 108.1).moved(L((112, 16, 0)))]), at=hb, what='braided leads from the holders to the brackets', held='lugs')
    add('earth_lead_bolt', 'stainless', 'stator', lambda: kit.bolt(10, 20), at=[l*L((112, 16, 112.15)) for l in hb], what='bolts of the leads')
    dT = 370 if H else 0                                         # the stator's inner tube is so much larger round the thick shaft: outside r 2060 instead of 1690
    add('pickup_cable', 'cable_black', 'stator', lambda: C([ctube([(6113, dT+1742.1, 0), (6113, dT+1790, 0), (6210, dT+1790, 0), (6300, dT+1716, 0), (6352, dT+1716, 0)], 7, 22), ctube([(6448, dT+1716, 0), (6500, dT+1716, .4), (6590, dT+1722, 0), (6679, dT+1726, 0)], 7, 40)]), at=[L((0, 0, 0), (a, 0, 0)) for a in pk], what='cables of the pickups, over the stator tube to the disc', held='box and gland', **ST)
    add('pickup_box', 'plastic_grey', 'stator', lambda: C([kit.junction_box(90, 70, 46), kit._one(kit._hexc(16, 7, 0, True)-kit.cyl(3.6, 20, -2)).moved(L((-45, 0, 26), (0, -90, 0))), kit._one(kit._hexc(16, 7, 0, True)-kit.cyl(3.6, 20, -2)).moved(L((45, 0, 26), (0, 90, 0)))]), at=[rd(6400, dT+1690, a) for a in pk], what='connection boxes of the pickups', held='two screws in the stator tube', **ST)
    add('pickup_gland', 'brass', 'stator', lambda: kit._one(kit._hexc(22, 12, 0, True)-kit.cyl(3.6, 30, -2)), at=[ax(6679.9, dT+1726, a, -1) for a in pk], what='glands in the stator disc', **ST)
# ------------------------------------------------------------------ bore of the nose
def bore(add, rnd):
    N_ = 'nacelle_shaft'; nb = nose_bands(); zf = -640.
    for k_, (Rb, sb_) in enumerate([(Ni, nb)] if not H else [(Ni, nb[:2]), (H['cone']['bore'][2], nb[2:])]): add('nose_cable_band'+'_rear'*k_, 'galvanised', N_, lambda Rb=Rb: secr(0, 60, Rb-10, Rb-.05, 1.2, 118.8, 1)+secr(4, 56, Rb-60, Rb-9, 1.2, 1.9, 1)+secr(4, 56, Rb-60, Rb-9, 118.1, 118.8, 1)-[kit.cyl(8.6, 90, -45).moved(xc(30, Rb-38, w)) for w in (0, 120)]-[hz(4.3, -3, 15, n=8).moved(rd(x, Rb-12, w)) for x in (13, 46) for w in (8.2, 12.6, 37.4, 41.8, 18.2, 22.6, 47.4, 51.8)]-[hz(4.3, -20, 20, n=8).moved(rd(x, Rb-12, w)) for x in (13, 46) for w in (79.3, 90.7)], at=[L((s, 0, 0), (q, 0, 0)) for s in sb_ for q in ((5, 125, 245) if s < nb[-1] else (355, 115, 235))], what='expanding bands in the nose bore: everything in the bore hangs on them, no hole in the nose', held='friction: bolts press the thirds apart', acc='walking through the nose')
    add('band_bolt', 'zinc_flake', N_, lambda: C([kit.cyl(8, 62, -31), *[kit._one(kit._hexc(24, 13, z, True)-kit.cyl(8.02, 80, -40)) for z in (-19.5, 6.5)]]), at=[xc(s+30, Ni-38+Wn(s+30), q) for s in nb for q in ((5, 125, 245) if s < nb[-1] else (355, 115, 235))], what='spreader bolts of the bands')
    # floor: lies as low as the bore allows, on one frame a band; in front it reaches over the catch pan to the hub, at the rear to the walkway of the bedplate
    zf, yb = ZF, HB; jo = [3985., *[s+30 for s in nb], 7342.]
    def panels(k):
        if not H: return flat(k)
        o = []
        for a, b in list(zip(jo, jo[1:]))[k]:
            if fl(a) == fl(b): o.append(kit.grating(b-a-5, 2*yb, 40).moved(L(((a+b)/2, 0, fl(a))))); continue
            u, v = 5222., 5918.; t = math.degrees(math.atan2(fl(v)-fl(u), v-u)); n_ = math.hypot(v-u, fl(v)-fl(u))          # the ramp, with a short level end on each frame
            o.append(kit._one(C([kit.grating(n_+6, 2*yb, 40).moved(L(((u+v)/2, 0, (fl(u)+fl(v))/2), (0, -t, 0)))]).solids()[0]+[kit.grating(y-x, 2*yb, 40).moved(L(((x+y)/2, 0, fl(x)))) for x, y in ((a+2.5, u+4), (v-4, b-2.5))]))
        return C(o)
    def flat(k): return C([kit.grating(b-a-5, 2*yb, 40).moved(L(((a+b)/2, 0, zf))) for a, b in list(zip(jo, jo[1:]))[k]])
    add('walkway_grating', 'grating', N_, lambda: panels(slice(1, -1)), what='grating panels of the floor through the nose, below the slip ring', held='four clips each', acc='lift out to reach the lines below', grp='nacelle')
    add('walkway_grating_front', 'grating', N_, lambda: panels(slice(0, 1)), what='grating panel over catch pan and grease bottles, to the hub', held='four clips', acc='lift out to change the bottles', grp='nacelle')
    add('walkway_grating_rear', 'grating', N_, lambda: panels(slice(-1, None)), what='grating panel between the nose and the walkway of the bedplate', held='four clips', acc='lift out to reach the unions of the grease lines', grp='nacelle')
    yk = 297.6; PB = [(s+30+d, y) for s in nb for d in (-22, 22) for y in (-yk, yk)]
    def frame(low, x=4640.):                                              # cross beam with two feet on the band
        w_ = Wn(x); k_ = 1+w_/Ni; z1 = fl(x)-(5.1 if low else .05); o = kit.cube(2, 58, -yb, yb, z1-6, z1)+kit.cube(26, 34, -210, 210, z1-26, z1-5)
        for y in (1, -1):
            u, v = sorted((170*k_*y, 318*k_*y)); a = 270+y*14.6; o = o+(kit.cube(22, 38, u, v, -986-w_, z1-5)&cyl(0, 60, 988+w_))+secr(4, 56, 983+w_, 989.9+w_, a-4.2, a+4.2, .5)
        return kit._one(o)-[hz(5.6, -9, 9).moved(rd(x_, 986+w_, 270+y*q)) for x_ in (13, 46) for y in (1, -1) for q in (12.4, 16.8)]-[hz(4.3, z1-9, z1+3, 30+d, y, 8) for d in (-22, 22) for y in (-yk, yk)]
    add('walkway_beam', 'galvanised', N_, lambda: frame(False, nb[2]), at=[L((nb[2], 0, 0))], what='cross frame of the floor on its two feet', held='four M10 in the cable band', grp='nacelle')
    add('walkway_beam_low', 'galvanised', N_, lambda: frame(True), at=[L((nb[i], 0, 0)) for i in ((0, 1) if H else (0, 1, 3, 4))], what='cross frames of the floor, with room for the side frames that lie on them', held='four M10 each in the cable bands', grp='nacelle')
    if H: add('walkway_beam_rear', 'galvanised', N_, lambda: frame(True, nb[3]), at=[L((nb[i], 0, 0)) for i in (3, 4)], what='cross frames of the floor in the narrower part of the bore', held='four M10 each in the cable bands', grp='nacelle')
    add('walkway_beam_bolt', 'zinc_flake', N_, lambda: kit.bolt(10, 16), at=[rd(s+q, 983+Wn(s+q), 270+d*m, -1) for s in nb for q in (13, 46) for d in (1, -1) for m in (12.4, 16.8)], what='bolts of the cross frames', grp='nacelle')
    def side(s0_, s1_, straps, bars, zf=zf): return kit._one(C([kit.cube(s0_, s1_, *sorted((y*(yb+2), y*(yb+16))), zf-2, zf+92) for y in (1,)]).solids()[0]+[kit.cube(s0_, s1_, -yb-16, -yb-2, zf-2, zf+92)]+[kit.cube(s+2, s+58, -yb-3, yb+3, zf-5, zf-.05) for s in straps]+[kit.cube(s, s+8, -yb-3, yb+3, zf-14, zf-.05) for s in bars]-[hz(4.3, zf-9, zf+3, s+30+d, y, 8) for s in straps for d in (-22, 22) for y in (-yk, yk)])
    add('walkway_front_frame', 'steel_yellow', N_, lambda: side(3982, nb[1]+60, nb[:2], (3984, 4300, 4556)), what='side frame of the floor in front: two flat bars on edge reach 0.6 m out of the nose, over the catch pan to the hub; they are the toe boards too', held='screws of the clips on the first two cross frames', grp='nacelle')
    add('walkway_rear_frame', 'steel_yellow', N_, lambda: side(nb[3], 7345, nb[3:], (7100, 7336), fl(nb[3])), what='side frame of the floor at the rear: reaches from the nose to the walkway of the bedplate', held='screws of the clips on the last two cross frames', grp='nacelle')
    add('grating_clip', 'galvanised', N_, lambda: C([kit._one(kit.plate(34, 34, 3, 2).moved(L((0, 0, 30.1)))-kit.cyl(4.4, 10, 27)), kit.bolt(8, 46, 'button').moved(L((0, 0, 33.2)))]), at=[L((x, y, fl(x))) for x, y in PB], what='clips of the grating, screwed through side frame and cross frame', held='thread in the cross frames', grp='nacelle')
    add('toe_plate', 'steel_yellow', N_, lambda: box(nb[1]+62, nb[3]-2, yb+2, yb+6, zf+2, zf+90) if not H else kit._ext(kit._face(kit._poly([(x, yb+2, fl(x)+h) for h, w in ((2, (nb[1]+62, 5222., 5918., nb[3]-2)), (90, (nb[3]-2, 5918., 5222., nb[1]+62))) for x in w])), (0, 4, 0)), at=[L(), L((0, -2*yb-8, 0))], what='toe plates between the two side frames', held='hooked on the grating', grp='nacelle')
    sl = lambda s: L((s, yb+10.3, zf+23), (-20, 0, 0))*L((0, 0, 0), (0, 0, 180))              # beside the floor, leaning towards the wall
    add('way_sledge', 'aluminium', N_, lambda: kit._one(kit.cube(-380, 380, -10, -.05, 0, 460)+[kit.cube(-380, 380, -34.9, -9, z, z+30) for z in (20, 215, 410)]-[kit.cube(x-45, x+45, -20, 5, 425-6, 451+3) for x in (-250, 250)]), at=[sl(4920 if H else 5700)], what='sledge: loads up to a pitch gearbox of 1 t and the stretcher are drawn over the floor on it', held='stands in two pockets beside the floor', acc='lifted out by hand', grp='nacelle')
    add('sledge_pocket', 'steel_yellow', N_, lambda: kit._one(kit.cube(-20, 20, 0, 4, -5, 120)+kit.cube(-20, 20, -39, 4, -5, -.05)+kit.cube(-20, 20, -39, -35, -5, 120)), at=[sl(s) for s in ((4640, 5200) if H else (5420, 5980))], what='pockets for the sledge', held='welded to the toe plate', grp='nacelle')
    hr = Ni-102
    for j, a in enumerate((12, 168)):
        add(f'nose_handrail_{j}', 'steel_yellow', N_, lambda a=a: kit.pipe([cp(*q) for q in into([(nb[0]+30, Ni-14, a), (nb[0]+30, hr, a), (nb[-1]+30, hr, a), (nb[-1]+30, Ni-14, a)])], 34, 60), what='handrail along the bore', held='standoffs on the bands', grp='nacelle')
    add('rail_standoff', 'steel_yellow', N_, lambda: C([box(-15, 15, hr+17, Ni-10.1, -5, 5), ]), at=[xc(s+30, Wn(s+30), a) for s in nb[1:-1] for a in (12, 168)], what='standoffs of the handrails', grp='nacelle')
    ar, hq = 142, Ni-88
    add('harness_rail', 'stainless', N_, lambda: kit.pipe([cp(*q) for q in into([(nb[0]+30, Ni-14, ar), (nb[0]+30, hq, ar), (nb[-1]+30, hq, ar), (nb[-1]+30, Ni-14, ar)])], 42, 65), what='rail for the harness, from the nacelle to the front edge of the nose', held='standoffs on every band', grp='nacelle')
    add('harness_standoff', 'stainless', N_, lambda: box(-20, 20, hq+21, Ni-10.1, -6, 6), at=[xc(s+30, Wn(s+30), ar) for s in nb[1:-1]], what='standoffs of the harness rail', held='welded to the bands', grp='nacelle')
    add('harness_slider', 'steel_yellow', N_, lambda: C([kit._one(ring(-30, 30, 21.6, 26, 1)-box(-40, 40, 0, 40, -8, 8)), kit._one(box(-6, 6, -58, -25.9, -18, 18)-kit.cyl(10, 40, -20).moved(L((0, -44, 0), (0, 90, 0))))]), at=[xc(s, hq+Wn(s), ar) for s in ((5300, 6500) if H else (5450, 6500))], what='sliders on the harness rail, open towards the wall so that they pass the standoffs', held='run on the rail', grp='nacelle')
    # a bar across the way to everything that turns: its key comes free only when both lock pins of the rotor are in
    aq = -21.; ry = 942*math.cos(rad(aq)); rz = 942*math.sin(rad(aq)); xb = nb[0]+80; inside = lambda s, w=0: s&cyl(4500, 6900, 989.9+w); sw = L((xb, ry, rz), (0, 0, -6.7))*L((-xb, -ry, -rz)) if H else L(); xr_, yr_ = (nb[2], ry-(nb[2]+30-xb)*math.tan(rad(6.7))) if H else (nb[3], ry)
    add('way_bar', 'steel_yellow', N_, lambda: kit._one(kit.pipe([(xb+10, ry, rz), (xb+1650, ry, rz)], 42)+kit.cyl(24, 50, -25).moved(L((xb, ry, rz)))-kit.cyl(8.1, 80, -40).moved(L((xb, ry, rz)))).moved(sw), what='bar across the way to the turning parts, drawn swung open along the wall', held='pin at the port side; shut, it lies in the catch at the starboard side', acc='opens only with the key from the rotor lock', grp='nacelle')
    add('way_bar_hinge', 'galvanised', N_, lambda: inside(kit._one(C([kit.cube(nb[0]+4, xb+22, ry-20, 1000, rz+a, rz+b) for a, b in ((26, 34), (-34, -26))]).solids()[0]+[kit.cube(nb[0]+4, xb+22, ry-20, 1000, rz-34, rz-26), kit.cube(nb[0]+4, nb[0]+56, 890, 1000, rz-34, rz+34)]-kit.cyl(8.1, 100, -50).moved(L((xb, ry, rz))))), what='hinge of the bar', held='welded to the first cable band', grp='nacelle')
    add('way_bar_pin', 'stainless', N_, lambda: C([kit.cyl(8, 74, -36), kit.cyl(12, 5, 38.05)]), at=[L((xb, ry, rz-4))], what='pin of the bar', held='head and split pin', grp='nacelle')
    add('way_bar_rest', 'galvanised', N_, lambda: inside(kit._one(kit.cube(xr_+10, xr_+50, yr_-32, 1000, rz-27, rz-21.05)+kit.cube(xr_+10, xr_+50, yr_-32, yr_-26, rz-27, rz+2)+kit.cube(xr_+10, xr_+50, 720 if H else 880, 1000, rz-60, rz-22)), Wn(xr_+30)), what='rest for the open bar', held='welded to a cable band', grp='nacelle')
    add('way_bar_catch', 'galvanised', N_, lambda: inside(kit._one(kit.cube(nb[0]+4, nb[0]+56, -1000, -730, rz-30, rz-22)+kit.cube(nb[0]+26, nb[0]+34, -1000, -740, rz-75, rz-29)+kit.cube(nb[0]+4, nb[0]+56, -1000, -880, rz-75, rz-22))), what='catch for the shut bar', held='welded to the first cable band', grp='nacelle')
    add('way_bar_lock', 'brass', N_, lambda: C([kit.cube(-22, 22, -30, 30, 0, 44), kit.cyl(9, 12, 44.05), kit.cube(-14, 14, -2, 2, 56.1, 84)]), at=[L((nb[0]+30, -800, rz-21.95))], what='key lock of the bar: the key hangs at the rotor lock and comes free there only when both pins are in', held='two M8 on the catch', grp='nacelle')
    # six power cables to the hub: from the slip ring up to the top of the bore, in one row along it, to the plugs where the machine's cables take over. Nothing in the middle of the way
    RLS = (6100, 6200, 6560) if H else (6060, 6200, 6560); ca = [cab(i) for i in range(6)]; cr, ce = Ni-32, 925.; h1 = 5330.
    for i, a in enumerate(ca):
        q = [(h1+58.05, 128, PP[i]), (h1+115+14*(5-i), 128, PP[i]), (h1+205+14*(5-i), 520, PP[i]*.4+a*.6), (h1+275+14*(5-i), cr, a), (6600, cr, a), (6720, ce, a), (6962, ce, a)]; q = into(q)
        add(f'hub_cable_{i}', 'cable_black', N_, lambda q=q: ctube(q, 30, 75), what=f'hub power cable {i+1}: from the slip ring along the top of the nose to the plug at its rear end', held='cleats on the bands', grp='electrical')
    add('hub_cleat', 'plastic_black', N_, lambda: kit.saddle(30, 1), at=[rd(s+30, cr+Wn(s+30), a, -1) for s in nb[2:4] for a in ca]+[rd(s, cr+Wn(s), a, -1) for s in RLS for a in ca]+[rd(s+28*(i%2), ce+Wn(s), a, -1) for s in ((6856,) if H else (6766, 6856)) for i, a in enumerate(ca)], what='cable cleats, two bolts each', held='bands, rails and stand-off blocks', grp='electrical')
    add('cleat_rail', 'galvanised', N_, lambda: secr(-14, 14, Ni-10.9+Wn(6200), Ni-.1+Wn(6200), cab(-2)-2.6, ca[-1]+2.6, .5), at=[L((s, 0, 0)) for s in RLS], what='rails for the cleats between the bands', held='glued to the wall and screwed to the clamp strip', grp='electrical')
    if not H: add('wall_cleat_block', 'galvanised', N_, lambda: kit.cube(-14, 14, -33, 33, -73.5, -21.05), at=[rd(6766+28*(i%2), ce, a, -1) for i, a in enumerate(ca)], what='stand-off blocks of the cleats, bent from strip', held='glued and screwed to the wall', grp='electrical')
    add('handover_block', 'galvanised', N_, lambda: kit.cube(-14, 14, -33, 33, -64, -21.05), at=[rd(6856+28*(i%2), ce+Wn(6856), a, -1) for i, a in enumerate(ca)], what='stand-off blocks on the last band', held='welded to the band', grp='electrical')
    add('hub_connector', 'plastic_black', N_, lambda: C([kit.rev([(15.05, 0), (24, 0), (24, 14), (21, 17), (21, 44), (17, 48), (17, 58), (15.05, 58)]), kit.tube(27, 24.05, 12, 1)]), at=[ax(6990, ce+Wn(6990), a, -1) for a in ca], what='plugs at the hand-over: hub side, one a cable', held='coupling ring', grp='electrical')
    add('hub_connector_pin', 'copper', N_, lambda: C([kit.cyl(3.2, 26, .1, 8*math.cos(q), 8*math.sin(q)) for q in (.4, 1.97, 3.54, 5.11)]), at=[ax(6990, ce+Wn(6990), a, -1) for a in ca], what='contacts of the plugs', grp='electrical')
    # signals: three thin cables into the junction box (the fourth plug of the slip ring belongs to the safety chain), one trunk out of it
    jm = 329.; ks = 1.19 if H else 1.; sa_ = [jm+ks*(-3.9+2.6*i) for i in range(3)]; w8 = Wn(6800); jr = 966.+w8
    for i, a in enumerate(sa_):
        q = [(h1+58.05, 128, PS[i]-360), (h1+110+12*i, 128, PS[i]-360), (h1+230+12*i, 600, -22+4*i), (h1+340+12*i, 977, a-360), (6560, 977, a-360), (6625, 906, a-360), (6689.6, 906, a-360)]; q = into(q)
        add(f'hub_signal_cable_{i}', 'cable_grey' if i % 2 else 'cable_blue', N_, lambda q=q: thin(kit._path([cp(*x) for x in q], 70), 14), what=f'signal cable {i+1} from the slip ring to the junction box', held='saddles', grp='electrical')
    add('hub_signal_cleat', 'plastic_grey', N_, lambda: kit.saddle(14, 1), at=[rd(s+30, 977+Wn(s+30), a, -1) for s in nb[2:4] for a in [*sa_, cab(-2)]]+[rd(s, 977+Wn(s), cab(-2), -1) for s in RLS], what='saddles of the signal cables', grp='electrical')
    # lamps
    la = [xc(s, Ni-62, 90)*L((0, 0, 0), (90, 0, 0))*L((0, 0, 0), (180, 0, 0)) if False else L((0, 0, 0), (a-90, 0, 0))*L((s, 0, 938+Wn(s)-bool(H))) for s, a in zip(LAMPS, (40, 92 if H else 90, 90))]
    add('nose_lamp', 'aluminium', N_, lambda: kit.lamp(420), at=la, what='lamps in the bore', held='on the bands', grp='electrical')
    add('nose_lamp_lens', 'led', N_, lambda: kit.lamp_lens(420), at=la, what='lamp lenses', grp='electrical')
    add('nose_lamp_bracket', 'galvanised', N_, lambda: kit._one(kit.cube(-15, 15, -57, 57, .05, 5)+kit.cube(-15, 15, -57, -52, .05, 60.2)+kit.cube(-15, 15, 52, 57, .05, 60.2)), at=[l*L((x, 0, 0)) for l in la for x in (-150, 150)], what='brackets of the lamps', held='glued pads on the wall, safety wire to the band', grp='electrical')
    add('lamp_box', 'plastic_grey', N_, lambda: kit.junction_box(80, 60, 45), at=[rd(s+420, 995+Wn(s+420), 99.4, -1) for s in LAMPS], what='tap-off boxes of the lamps', held='glued pads', grp='electrical')
    # legs, junction box, conduits, sensors
    add('nose_junction', 'cabinet', N_, lambda: kit.junction_box(220, 300, 120), fill=.15, at=[rd(6800, jr, jm, -1)], what='junction box of the sensors and hub signals', held='two rails on the wall bands', grp='electrical')
    add('nose_junction_rail', 'galvanised', N_, lambda: kit.cube(-150, 150, -16, 16, -8, -.05), at=[rd(6800, jr, jm, -1)*L((0, y, 0)) for y in (-100, 100)], what='rails that carry the junction box', held='bolted to the last bands', grp='electrical')
    add('junction_gland', 'plastic_black', N_, lambda: kit.gland(14), at=[ax(6689.9, 906+w8, a, -1) for a in [*sa_, jm+6.2*ks, jm+8.4*ks]], what='glands of the signal cables', held='thread', grp='electrical')
    add('junction_gland_rear', 'plastic_black', N_, lambda: kit.gland(20), at=[ax(6910.1, 906+w8, jm)], what='gland of the outgoing trunk', grp='electrical')
    add('junction_blank', 'plastic_grey', N_, lambda: kit._hexc(26, 5, 0), at=[ax(6910.1, 906+w8, jm+d*ks) for d in (-2.8, 2.8, 5.5)], what='blanking plugs in the unused holes', grp='electrical')
    tr = 985.95-kit.clip_height(20); at_ = cab(-1)
    add('signal_trunk', 'cable_black', N_, lambda: ctube(into([(6910.3, 906, jm-360), (6978, 906, jm-360), (6978, tr, -18), (6978, tr, 34), (6930, ce, 46), (6930, ce, at_-.1), (6975, ce, at_)]), 20, 30, 3), what='signal trunk of nose and hub, up the port wall, handed over beside the power cables', held='gland, two saddles', grp='electrical')
    add('trunk_arm', 'galvanised', N_, lambda: box(6844, 7006, 986+w8, 989.9+w8, -16, 16), at=[L((0, 0, 0), (q, 0, 0)) for q in (0, 26)], what='strips from the last band that hold the signal trunk behind the nose', held='welded to the band', grp='electrical')
    add('trunk_saddle', 'plastic_black', N_, lambda: kit.saddle(20, 1), at=[rd(6978, tr+w8, q, -1, 90) for q in (0, 26)], what='saddles of the signal trunk', held='strips', grp='electrical')
    add('signal_connector', 'plastic_black', N_, lambda: kit.rev([(10.05, 0), (18, 0), (18, 12), (15, 14), (15, 40), (10.05, 44)]), at=[ax(6990, ce+w8, at_, -1)], what='plug of the signal trunk', grp='electrical')
    # the safety chain has two signal rings, a cable and a plug of its own: from the slip ring along the port edge of the row of power cables
    sa2 = cab(-2)
    add('safety_signal_cable', 'cable_yellow', N_, lambda: thin(kit._path([cp(*x) for x in into([(h1+58.05, 128, 0), (h1+199, 128, 0), (h1+289, 520, sa2*.6), (h1+359, 977, sa2), (6590, 977, sa2), (6680, 955, sa2), (6946.2, 955, sa2)])], 70), 14), what='cable of the safety chain: from two signal rings of its own to a plug of its own', held='saddles', grp='electrical')
    add('safety_connector', 'plastic_black', N_, lambda: kit.rev([(7.05, 0), (18, 0), (18, 12), (15, 14), (15, 40), (7.05, 44)]), at=[ax(6990, 955+w8, sa2, -1)], what='plug of the safety chain', grp='electrical')
    cl = 340.
    def cond():                                                  # ribbed conduit, 25 mm
        q = []; n = int(cl/34)
        for i in range(n): q += [(34*i, 12.5), (34*i+17, 12.5), (34*i+17, 11), (34*i+34, 11)]
        return rev([(0, 9.5)]+q+[(cl, 9.5)])
    cr_ = [(s, a) for a in (104, 107.4) for s in ([4700, 5040, 5920, 6260] if H else [4700+cl*i for i in range(5)])]
    add('nose_conduit', 'plastic_black', N_, cond, at=[xc(s, 974+Wn(s), a) for s, a in cr_], what='ribbed conduits for sensor and lamp cables', held='saddles', grp='electrical')
    add('nose_conduit_saddle', 'plastic_grey', N_, lambda: C([kit.saddle(25, 1), kit.cube(-12, 12, -20, 20, -25.4, -18.55)]), at=[rd(s+20-8*(s == 5720), 974+Wn(s+20), a, -1) for s, a in cr_]+[rd(4700+5*cl-105+190*bool(H), 974+Wn(6300), a, -1) for a in (104, 107.4)], what='saddles of the conduits', held='glued pads and bands', grp='electrical')
    add('nose_conduit_cable', 'cable_grey', N_, lambda: C([ctube(into([(4690, 974, a), (s-40, 974, a), (s, 896, a-4), (s, 896, 78), (s, 934, 56), (s, 934, b), (s+32, 906, b), (6689.6, 906, b)]), 14, 24) for a, b, s in ((104, jm+6.2*ks-360, 6600+30*bool(H)), (107.4, jm+8.4*ks-360, 6622+30*bool(H)))]), what='cables in the conduits, at the rear round to the junction box', grp='electrical')
    vb = [(4970, 122), (4970, 60), (6170, 122), (6170, 60)]
    add('vibration_sensor', 'stainless', N_, lambda: C([kit.cyl(16, 6, 0), kit._hexc(24, 28, 6.05, True), kit.cyl(10, 14, 34.1)]), at=[rd(s, Ni-.05+Wn(s), a, -1) for s, a in vb], what='vibration sensors on the nose wall under each bearing', held='glued stud', grp='electrical')
    add('vibration_cable', 'cable_blue', N_, lambda: C([thin(path([(cp(s, 951.8+Wn(s), a), 0), (cp(s, 930+Wn(s), a), 25), (cp(s+60, 930+Wn(s), a), 25), (cp(s+90, 982+Wn(s), a+(3 if a > 90 else -3)), 40), *[(cp(s+(130 if s < 5500 else 135), 996.8+Wn(s), a+(109.7-a if a > 90 else 101.8-a)*k/6), 1e4) for k in range(1, 7)]]), 6) for s, a in vb]), what='cables of the vibration sensors', held='ties and pads', grp='electrical')
    add('lamp_cable', 'cable_black', N_, lambda: C([thin(path([(cp(s+230, 910+Wn(s), 90+2*bool(H)), 0), (cp(s+240, 910+Wn(s), 90+2*bool(H)), 8), (cp(s+247, 983+Wn(s), 90.6+2*bool(H)), 10), (cp(s+330, 983+Wn(s), 91+2*bool(H)), 40), (cp(s+352, 975+Wn(s), 98.6), 30), (cp(s+379.6, 975+Wn(s), 99.4), 0)]), 9) for s in LAMPS[1:]]+[ctube([(5220, 910, 40), (5238, 910, 40), (5244, 992, 41.5), (5344, 992, 46), (5344, 992, 91), (5350, 975, 98.6), (5369.6, 975, 99.4)], 9, 8)]), what='cables of the lamps', held='clips', grp='electrical')
    add('nose_sign', 'label', N_, lambda: kit.data_plate(200, 120), at=[rd(4766, 994.8, 152, -1, 90), rd(6430 if H else 6500, 994.8+Wn(6500)-4*bool(H), 42 if H else 40, -1, -90)], what='signs: number of the nose, lifting weight, tightening order', held='glued' if H else 'rivets', grp='nacelle')
    add('way_sign', 'label_yellow', N_, lambda: kit._one(kit.cube(-120, 120, -60, 60, 0, 1.2)), at=[rd(6430 if H else 6500, 994.8+Wn(6500)-4*bool(H), 27.5 if H else 29, -1, -90)], what='sign at the way to the hub: only with both lock pins in, the key of the bar in the hand, and a blade pointing down or the arm of the star swung aside', held='glued' if H else 'rivets', grp='nacelle')
    # what people leave and what the rules ask for
    xs, xa = (4790. if H else 5480.), 187.; xr = Ni-78
    add('extinguisher', 'paint_red', N_, lambda: rev([(0, 0), (0, 30), (6, 46), (14, 54), (250, 54), (275, 48), (292, 30), (298, 14), (318, 14), (318, 0)]), at=[xc(xs, xr, xa)], what='powder extinguisher, 2 kg', held='wall bracket with two straps', grp='nacelle', fill=.2)     # 1.5 mm steel can full of powder: 4 kg, not 18
    add('extinguisher_valve', 'plastic_black', N_, lambda: C([box(318.1, 340, -11, 11, -11, 11), box(326, 332, 11.05, 15, -8, 8), box(340.05, 350, -9, 60, -8, 8), box(332, 338, 11.1, 58, -7, 7)]), at=[xc(xs, xr, xa)], what='valve and lever', grp='nacelle')
    add('extinguisher_hose', 'hose_black', N_, lambda: thin(path([((329, -11, 0), 0), ((329, -46, 10), 16), ((300, -62, 24), 40), ((120, -64, 26), 0)]), 14), at=[xc(xs, xr, xa)], what='hose with nozzle', grp='nacelle')
    add('extinguisher_strap', 'galvanised', N_, lambda: kit._one(ring(-12, 12, 54.05, 56.5, .4)+box(-12, 12, 55, 77, -20, 20)), at=[xc(xs+q, xr, xa) for q in (50, 220)], what='straps of the extinguisher', held='glued pad on the wall', grp='nacelle')
    add('extinguisher_label', 'label', N_, lambda: secr(90, 180, 54.02, 54.5, 140, 220, .1), at=[xc(xs, xr, xa)], what='label with the date of the last check', grp='nacelle')
    def jst():
        q = [(6880.05, 1040), (6883.3, 1040), (6883.3, 1121), (6889, 1156), (6909, 1176.4), (6968, 1176.4), (6968, 1179.8), (6907.4, 1179.8), (6886, 1158), (6880.05, 1121.4)]
        return kit._ext(kit._face(kit._poly([(s, r, -16) for s, r in q])), (0, 0, 32))-hx(6870, 6890, 6.6).moved(xc(0, 1062, 0))-hz(6.6, -9, 9).moved(rd(6948, 1178, 0))
    ja = (40, 140, 232, 308) if not H else (39, 141, 231, 309); fj = H and (H['cone']['face'], H['cone']['ri'])          # larger nose: the straps lie flat in the common bore
    add('joint_strap', 'copper', N_, jst if not H else lambda: secr(fj[0]-60, fj[0]+60, fj[1]-3.5, fj[1]-.05, -.7, .7, .3)-[hz(6.6, -9, 9).moved(rd(fj[0]+x, fj[1]-2, 0)) for x in (-35, 35)], at=[L((0, 0, 0), (a, 0, 0)) for a in ja], what='woven straps over the joint of nose and bedplate: lightning does not have to pass the bolts', held='one M12 at each end')
    add('joint_strap_bolt', 'stainless', N_, lambda: kit.bolt(12, 30), at=[ax(6883.4, 1062, a) for a in ja]+[rd(6948, 1176.3, a, -1) for a in ja] if not H else [rd(fj[0]+x, fj[1]-3.6, a, -1) for a in ja for x in (-35, 35)], what='bolts of the straps')
# ------------------------------------------------------------------ at the front edge of the nose: earthing brushes, catch pan, bottles
def front(add, rnd):
    R_, N_ = 'rotor', 'nacelle_shaft'; Rs = Ri-60; st = (dF+4330.)
    add('front_earth_track', 'copper', R_, lambda: ring(st-35, st+35, Rs-8, Rs-.05, 1), what='copper track in the bore of the sleeve for the earthing brushes', held='screws')
    an = EARTH
    def arm(): return kit._one(box(st-30, n0-10, (dN+1036), (dN+1046), -30, 30)+box(n0-18, n0-10, (dN+1010), (dN+1092), -30, 30)+box(st-30, st-20, (dN+1040), (dN+1230), -30, 30)+box(st-28, n0-14, (dN+1024), (dN+1040), -4, 4)-[hx(n0-30, n0, 6.6).moved(xc(0, (dN+1070), 0)*L((0, 0, z))) for z in (18, -18)])
    add('front_earth_arm', 'steel_painted', N_, arm, at=[L((0, 0, 0), (a, 0, 0)) for a in an], what='arms that reach from the nose to the track', held='two M12 on the front edge of the nose')
    add('front_earth_arm_foot', 'winding_epoxy', N_, lambda: box(n0-9.95, n0-.05, (dN+1010), (dN+1088), -30, 30)-[hx(n0-30, n0+9, 6.6).moved(xc(0, (dN+1070), 0)*L((0, 0, z))) for z in (18, -18)], at=[L((0, 0, 0), (a, 0, 0)) for a in an], what='pads under the arms', held='same bolts')
    add('front_earth_arm_bolt', 'zinc_flake', N_, lambda: kit.bolt(12, 50), at=[xc(n0-18, r, a)*L((0, 0, z), (0, -90, 0)) for a in an for r, z in (((dN+1070), 18), ((dN+1070), -18))], what='bolts of the arms')
    h = lambda f: (lambda: f().moved(L((st, (dN+1230), 0), (-90, 0, 0))))
    at = [L((0, 0, 0), (a, 0, 0)) for a in an]
    add('front_earth_holder', 'brass', N_, lambda: C([kit._one(kit.cube(-19.9, 34, -24, 24, -10, 80)-kit.cube(-12, 26, -16, 16, -4, 90))]).moved(L((st, (dN+1230), 0), (-90, 0, 0))), at=at, what='holders of the earthing brushes', held='bolted to the arm')
    add('front_earth_brush', 'carbon', N_, lambda: kit.cube(-11.8, 25.8, -15.8, 15.8, 40, 101.9).moved(L((st, (dN+1230), 0), (-90, 0, 0))), at=at, what='earthing brushes: keep shaft currents out of the bearings', held='spring in the holder')
    add('front_earth_spring', 'steel_bolt', N_, lambda: coil(20, 43, 6, 2.4).moved(L((7, 0, -3.8))).moved(L((st, (dN+1230), 0), (-90, 0, 0))), at=at, what='springs of the earthing brushes')
    def strap():
        q = [((dN+1322), 28), ((dN+1326), 40), ((dN+1290), 58), ((dN+1200), 64), ((dN+1110), 46), ((dN+1060), 34), ((dN+1047), 24)]      # (radius, s offset from the holder) woven strap from brush to arm
        o = [(st+26+(b-24), r) for r, b in q]; e = Edge.make_spline([Vector(*p, 0) for p in o])          # one thickness all along: the line widened to both sides, so that the two faces cannot cross
        from shapely.geometry import LineString as LS_
        w = list(LS_([(p.X, p.Y) for p in (e @ (i/40) for i in range(41))]).buffer(1.35, cap_style=2, join_style=2).exterior.coords)[:-1]; return kit._ext(kit._face(kit._poly([(x, y, -14) for x, y in w])), (0, 0, 28))
    add('front_earth_strap', 'copper', N_, strap, at=at, what='woven copper straps from the brushes to the arms', held='M8 at each end')
    # catch pan under the front lips
    pa = (232, 308)
    add('catch_pan', 'stainless', N_, lambda: sec([((dF+4440), (dN+1236)), ((dF+4442), (dN+1236)), ((dF+4442), (dN+1319)), ((dF+4546), (dN+1319)), ((dF+4546), (dN+1298)), ((dF+4548), (dN+1298)), ((dF+4548), (dN+1321)), ((dF+4440), (dN+1321))], *pa)-[hx((dF+4430), (dF+4450), 6.6).moved(xc(0, (dN+1275), a)*L((0, 0, z))) for a in (240, 300) for z in (-15, 15)], what='catch pan for the grease that leaves the front lips, 18 mm over the turning sleeve', held='two brackets on the front edge of the nose', acc='from the hub')
    add('catch_pan_end', 'stainless', N_, lambda: kit._one(sec([((dF+4442.05), (dN+1238)), ((dF+4545.9), (dN+1300)), ((dF+4545.9), (dN+1318.9)), ((dF+4442.05), (dN+1318.9))], pa[0], pa[0]+.1)), at=[L(), L((0, 0, 0), (pa[1]-pa[0]-.1, 0, 0))], what='ends of the pan', held='weld')
    add('catch_pan_grease', 'grease', N_, lambda: sec([((dF+4442.1), (dN+1318.9)), ((dF+4442.1), (dN+1296)), ((dF+4470), (dN+1303)), ((dF+4500), (dN+1290)), ((dF+4530), (dN+1296)), ((dF+4545.9), (dN+1304)), ((dF+4545.9), (dN+1318.9))], 250, 290), what='old grease in the pan')
    add('catch_pan_bracket', 'steel_painted', N_, lambda: kit._one(box((dF+4430), (dF+4439.9), (dN+1010), (dN+1300), -25, 25)+box((dF+4430), n0-.05, (dN+1010), (dN+1020), -25, 25)+box(n0-10, n0-.05, (dN+1010), (dN+1090), -25, 25)+box((dF+4432), n0-4, (dN+1018), (dN+1034), -4, 4)-[hx(n0-30, n0+9, 6.6).moved(xc(0, (dN+1060), 0)*L((0, 0, z))) for z in (-15, 15)]-[hx((dF+4420), (dF+4450), 6.6).moved(xc(0, (dN+1275), 0)*L((0, 0, z))) for z in (-15, 15)]), at=[L((0, 0, 0), (a, 0, 0)) for a in (240, 300)], what='brackets of the pan', held='two M12 each')
    add('catch_pan_bolt', 'zinc_flake', N_, lambda: kit.bolt(12, 40), at=[xc(n0-10, (dN+1060), a)*L((0, 0, z), (0, -90, 0)) for a in (240, 300) for z in (-15, 15)], what='bolts of the brackets', held='tapped into the front edge of the nose')
    add('catch_pan_screw', 'zinc_flake', N_, lambda: C([kit.bolt(12, 24), kit.nut(12).moved(L((0, 0, -21.8)))]), at=[xc((dF+4430), (dN+1275), a)*L((0, 0, z), (0, -90, 0)) for a in (240, 300) for z in (-15, 15)], what='screws with nuts, pan to bracket')
    bt = [((dF+4387), a) for a in (247, 253, 287, 293)]
    add('waste_bottle', 'glass', N_, lambda: kit.rev([(0, -170), (44, -170), (46, -166), (46, -40), (40, -22), (22, -12), (22, 0), (20, 0), (20, -13), (38, -24), (43.5, -41), (43.5, -165), (42, -167.5), (0, -167.5)]), at=[rd(s, (dN+1130), a, -1) for s, a in bt], what='bottles for old grease, weighed at each service', held='wire rack')
    add('waste_bottle_grease', 'grease', N_, lambda: kit.rev([(0, -167.4), (42, -167.4), (43.3, -164), (43.3, -90), (30, -84), (10, -92), (0, -90)]), at=[rd(s, (dN+1130), a, -1) for s, a in bt[1:3]], what='old grease in the bottles')
    add('waste_bottle_cap', 'plastic_red', N_, lambda: C([kit.tube(26, 22.1, 14, -12), kit.tube(26, 5.1, 4, 2.05), kit.cyl(5, 18, -4)]), at=[rd(s, (dN+1130), a, -1) for s, a in bt], what='caps with hose barb', held='thread')
    add('waste_bottle_rack', 'stainless', N_, lambda: C([kit.tube(49, 46.1, 12, z) for z in (-140, -60)]+[kit.cube(49.05, 52, -8, 8, -175, -46), kit.cube(38, 49, -8, 8, -175, -172.05)]), at=[rd(s, (dN+1130), a, -1)*L((0, 0, 0), (0, 0, 0)) for s, a in bt], what='racks of the bottles', held='riveted to the front wall of the pan')
    add('waste_hose', 'hose_black', N_, lambda: C([thin(path([(cp(s, (dN+1114), a), 0), (cp(s, (dN+1080), a), 35), (cp(s+46, (dN+1080), a+(1.6 if a > 270 else -1.6)), 35), (cp(s+64, (dN+1180), a+(2 if a > 270 else -2)), 60), (cp((dF+4470), (dN+1292), a+(2.2 if a > 270 else -2.2)), 0)]), 11) for s, a in bt]), what='suction hoses from the pan to the bottles', held='hose barbs')
# ------------------------------------------------------------------ grease station, frame nacelle
def station(add, rnd):
    A = 'nacelle'; g = dict(grp='grease'); x0, x1, y0, y1 = -4240., -3760., -3880., -2760.; z0 = FLOOR; B_ = kit.cube; xb = x0+62
    add('station_post', 'steel_painted', A, lambda: kit.box(1290, 50, 50, 4).moved(L((0, 0, 0), (0, -90, 0))), at=[L((x0+30, y, z0+10)) for y in (y0+30, -3121, y1-30)]+[L((x1-30, y, z0+10)) for y in (y0+30, y1-30)], what='posts of the grease station', held='foot plates on the floor', **g)
    add('station_foot', 'steel_painted', A, lambda: kit._one(kit.plate(120, 90, 10, 6)-[kit.cyl(7, 30, -5, x, 0) for x in (-46, 46)]), at=[L((x, y, z0), (0, 0, 90)) for x, y in [(x0+30, y1-48), (x1-30, y0+32.9), (x1-30, y1-48)]], what='foot plates', held='two M12 each', **g)
    add('station_foot_middle', 'steel_painted', A, lambda: kit._one(kit.cube(-60, 60, -37, 37, 0, 10)-[kit.cyl(7, 30, -5, x, 14.5) for x in (-46, 46)]), at=[L((x0+30, y, z0)) for y in (-3121, -3861.6)], what='foot plates of two posts, narrow: posts of the handrail stand beside them', held='two M12', **g)
    fb = [(x, y+d) for x, y in [(x0+30, y1-48), (x1-30, y0+32.9), (x1-30, y1-48)] for d in (-46, 46)]+[(x0+30+d, y) for y in (-3106.5, -3847.1) for d in (-46, 46)]; assert sorted(q for q in fb if q[0] < -4230) == sorted(P.station_bolts[1]) and len(fb) == 10
    at = [L((x, y, z0+10)) for x, y in fb if x > -4230]; at2 = [L((x, y, z0+10)) for x, y in P.station_bolts[1]]          # two stand over the front beam of the floor: through grating, support bar and the beam's flange
    add('station_foot_bolt', 'zinc_flake', A, lambda: kit.bolt(12, 66), at=at, what='floor bolts of the grease station, through the grating', held='nut with a plate under the floor', **g)
    add('station_foot_nut', 'zinc_flake', A, lambda: C([kit._one(B_(-15, 30, -30, 30, -46.2, -40.2)-kit.cyl(6.6, 20, -50)), kit.nut(12).moved(L((0, 0, -46.3), (180, 0, 0)))]), at=at, what='plate and nut under the grating', held='torque', **g)
    add('station_beam_bolt', 'zinc_flake', A, lambda: kit.bolt(12, 100), at=at2, what='floor bolts of the grease station that go through the grating and its support bar into the front beam', held='nut under the flange of the beam', **g)
    add('station_beam_nut', 'zinc_flake', A, lambda: kit.nut(12), at=[l*L((0, 0, -84.2), (180, 0, 0)) for l in at2], what='nut under the flange of the front beam', held='torque', **g)
    rail = lambda n, l, pts, r: add(n, 'steel_painted', A, lambda: kit.box(l, 50, 50, 4), at=[L(q, r) for q in pts], what='beams of the frame', held='welded', **g)
    rail('station_beam_long', y1-y0-110, [(x1-30, y0+55, z0+140)], (0, 0, 90))
    for n, a, b in (('front_long', y0+55, -3146), ('front_short', -3096, y1-55)): rail(f'station_beam_{n}', b-a, [(x0+30, a, z) for z in (z0+140, z0+1275)], (0, 0, 90))          # from post to post, not through the one in the middle
    rail('station_beam_short', x1-x0-110, [(x0+55, y, z) for y in (y0+30, y1-30) for z in (z0+140, z0+1275)], (0, 0, 0))
    add('station_back', 'steel_painted', A, lambda: kit._one(B_(x0+56, x0+59, y0+8, y1-8, z0+180, z0+1240)-[kit.rod((x0, y, z), (x0+90, y, z), 5) for y in (y0+30, -3121, y1-30) for z in (z0+220, z0+700, z0+1200)]-B_(x0+50, x0+70, -3392, -3188, z0+268, z0+312)), what='mounting plate', held='screwed to the posts', **g)
    add('station_back_screw', 'zinc_flake', A, lambda: kit.bolt(8, 20, 'button'), at=[L((x0+59, y, z), (0, 90, 0)) for y in (y0+30, -3121, y1-30) for z in (z0+220, z0+700, z0+1200)], what='screws of the plate', **g)
    add('drip_tray', 'stainless', A, lambda: kit._one(B_(x0+60, x1-60, y0+62, y1-62, z0+166, z0+216)-B_(x0+62, x1-62, y0+64, y1-64, z0+168, z0+230)), what='drip tray over the whole footprint', held='lies on the lower beams', **g)
    # two pumps with clear reservoirs
    px = x0+260.
    def pmotor(): q = kit.motor(130, 240).solids(); return apart(*[x for i, x in enumerate(q) if i != 2], q[2])
    add('pump_motor', 'paint_blue', A, pmotor, at=[L((px, y, z0+727.9), (0, 90, 0))*L((0, 0, 0), (t, 0, 0)) for y, t in ((-3700., 0), (-2930., 180))], what='motors of the two pumps, hang below', held='flange', **g)
    for k, (y, lvl) in enumerate(((-3700., 250.), (-2930., 120.))):
        zt = z0+900
        add(f'pump_bracket_{k}', 'steel_painted', A, lambda y=y: C([kit._one(B_(x0+59, px+90, y-90, y+90, zt-172, zt-162)-kit.cyl(20, 30, zt-180, px, y)), kit._one(kit.prism([(x0+59, 0), (px+60, 0), (x0+59, -120)], 8).moved(L((0, y-76, zt-172.1), (90, 0, 0))))]), what='bracket of the grease pump', held='bolted to the plate', **g)
        add(f'grease_pump_{k}', 'paint_blue', A, lambda y=y: C([kit._one(kit.rev([(0, zt-162), (100, zt-162), (100, zt-150), (92, zt-146), (92, zt-40), (100, zt-34), (112, zt-30), (152, zt-24), (152, zt), (0, zt)])+B_(40, 200, -82, -58, zt-70, zt-46)-kit.cyl(14.7, 66, zt-166))]).moved(L((px, y, 0))), what='grease pump, eight elements round an eccentric', held='three M10 on its bracket', **g)
        add(f'reservoir_{k}', 'glass', A, lambda y=y: kit.tube(150, 144, 330, zt+.05).moved(L((px, y, 0))), what='clear reservoir, 20 litres: the level is seen from the walkway', held='lid and tie rods', **g)
        add(f'reservoir_grease_{k}', 'grease', A, lambda y=y, lvl=lvl: kit.rev([(0, zt+.1), (143.8, zt+.1), (143.8, zt+lvl), (120, zt+lvl-6), (90, zt+lvl-2), (50, zt+lvl-14), (14, zt+lvl-12), (0, zt+lvl-12)]).moved(L((px, y, 0))), what='grease in the reservoir', **g)
        add(f'follower_{k}', 'stainless', A, lambda y=y, lvl=lvl: C([kit.rev([(15, zt+lvl+1), (140, zt+lvl+4), (143, zt+lvl+16), (139, zt+lvl+16), (137, zt+lvl+8), (15, zt+lvl+5)]), kit.cyl(5, 340-lvl, zt+lvl-10)]).moved(L((px, y, 0))), what='follower plate with rod: scrapes the wall and shows the level', **g)
        add(f'reservoir_lid_{k}', 'paint_blue', A, lambda y=y: kit.rev([(6, zt+330.1), (156, zt+330.1), (156, zt+344), (60, zt+356), (22, zt+358), (22, zt+380), (6, zt+380)]).moved(L((px, y, 0))), what='lid with vent', held='four tie rods', **g)
        add(f'reservoir_rod_{k}', 'zinc_flake', A, lambda: C([kit.cyl(5, 366, zt-4), kit.nut(10).moved(L((0, 0, zt+346)))]) if False else kit.rev([(0, zt+.1), (5, zt+.1), (5, zt+350), (9, zt+350), (9, zt+358), (5, zt+358), (5, zt+364), (0, zt+364)]), at=[L((px+161*math.cos(rad(q)), y+161*math.sin(rad(q)), 0)) for q in (45, 135, 225, 315)], what='tie rods of the reservoir', **g)
        el = [L((px, y, zt-95), (0, 0, q))*L((92, 0, 0), (0, 90, 0)) for q in (-54, -18, 18, 54)]
        add(f'pump_element_{k}', 'zinc_flake', A, lambda: C([kit._hexc(27, 14, 0), kit.cyl(10, 26, 14), kit._one(kit._hexc(17, 10, 40, True)-kit.cyl(6.05, 90, 0))]), at=el, what='pump elements with pressure relief', held='thread', **g)
        add(f'scale_{k}', 'label', A, lambda y=y: C([B_(px+150.1, px+150.8, y-14, y+14, zt+20, zt+310)]), what='level scale', held='glued to the reservoir', **g)
        add(f'pump_gauge_{k}', 'stainless', A, lambda: kit.gauge(), at=[L((px+185, y-70, zt-46), (0, 0, 90))], what='pressure gauge of the pump', held='thread', **g)
    # manifold with eight outlets for the main lines
    mz = z0+670.; my = [-3370+20*i for i in range(8)]
    add('station_manifold', 'zinc_flake', A, lambda: kit._one(B_(-4030, -3970, -3395, -3205, z0+600, mz-8)-[kit.cyl(4, 40, mz-30, -4000, y) for y in my]), what='outlet block: eight check valves, one to each main line', held='bolted to the frame', **g)
    # tubes from the pump elements to the block
    for k, y in enumerate((-3700., -2930.)):
        for j, q in enumerate((-54, -18, 18, 54)):
            c, s = math.cos(rad(q)), math.sin(rad(q)); n = j if k == 0 else 4+j; yi = my[n]; zi = z0+632; xl = -3880+(12+13*(3-j if k else j)); zz = z0+805
            p = [(px+140*c, y+140*s, zz), (px+170*c, y+170*s, zz), (xl, y+190*s+(20 if k == 0 else -20), zz-60), (xl, yi+(-30 if k == 0 else 30), zi), (xl, yi, zi), (-3947.4, yi, zi)]
            add(f'pump_tube_{n}', 'stainless', A, lambda p=p: thin(path([(v, 24) for v in p]), 10), what=f'tube from pump element to check valve {n+1}', held='fittings', **g)
    add('check_valve', 'zinc_flake', A, lambda: C([kit._hexc(17, 22, 0, True), kit._one(kit._hexc(17, 10, 23, True)-kit.cyl(5.05, 60, 0))]), at=[L((-3970, y, z0+632), (0, 90, 0)) for y in my], what='check valves', held='thread', **g)
    # controller
    cy, cz, cx = -3315., z0+1000., x0+59.
    add('grease_controller', 'cabinet', A, lambda: C([kit._one(B_(cx, cx+170, cy-150, cy+150, cz-200, cz+200)-B_(cx+2, cx+171, cy-147, cy+147, cz-197, cz+197))]), what='controller box: starts the pumps, watches the piston switches', held='four M8 on the plate', grp='grease')
    add('controller_door', 'cabinet', A, lambda: kit.door(294, 394), at=[L((cx+172, cy, cz), (0, 0, 90))*L((0, 0, 0), (90, 0, 0))], what='door of the controller box', held='two hinges', **g)
    face = L((cx+197, cy, cz), (0, 0, 90))*L((0, 0, 0), (90, 0, 0))   # door plane: local x to +y, y up
    add('controller_display', 'glass', A, lambda: kit.plate(110, 66, 3, 3), at=[face*L((0, 110, 0))], what='display', held='door', **g)
    add('controller_lamp', 'led_green', A, lambda: kit.rev([(0, 0), (11, 0), (11, 8), (8, 14), (0, 16)]), at=[face*L((-60, 40, 0))], what='run lamp', **g)
    add('controller_lamp_red', 'led_red', A, lambda: kit.rev([(0, 0), (11, 0), (11, 8), (8, 14), (0, 16)]), at=[face*L((-20, 40, 0))], what='fault lamp', **g)
    add('controller_button', 'plastic_black', A, lambda: kit.rev([(0, 0), (14, 0), (14, 6), (10, 7), (10, 13), (0, 13)]), at=[face*L((x, 40, 0)) for x in (20, 60)], what='start and reset buttons', **g)
    add('controller_latch', 'steel_bolt', A, lambda: kit.latch(), at=[face*L((118, -40, 0))], what='latch', **g)
    add('controller_hinge', 'steel_bolt', A, lambda: kit.hinge(60), at=[face*L((-147, y, -2)) for y in (-130, 130)], what='hinges', **g)
    add('controller_sign', 'label_yellow', A, lambda: kit.prism([(-28, -24), (28, -24), (0, 25)], .8), at=[face*L((60, -120, 0))], what='sign: electric shock', **g)
    add('controller_plate', 'label', A, lambda: kit.data_plate(90, 50), at=[face*L((-50, -120, 0))], what='data plate', **g)
    add('controller_gland', 'plastic_grey', A, lambda: kit.gland(12), at=[L((cx+60+(i % 2)*50, cy-110+36*i, cz-200), (180, 0, 0)) for i in range(7)], what='cable glands', held='thread', **g)
    gl_ = lambda i: (cx+60+(i % 2)*50, cy-110+36*i, cz-200)
    zg = z0+900-172.1-.42*240+18                              # glands of the motors
    def sc(i, *pts): x, y, z = gl_(i); return thin(path([((x, y, z+8), 0), ((x, y, z-55), 25), *[(q, 30) for q in pts[:-1]], (pts[-1], 0)]), 11.5)
    add('station_cable', 'cable_black', A, lambda: C([sc(0, (x0+72, -3440, cz-262), (x0+72, -3598, cz-262), (x0+72, -3598, zg), (px+78, -3598, zg), (px+78, -3672, zg)), sc(6, (x0+72, -3170, cz-262), (x0+72, -3034, cz-262), (x0+72, -3034, zg), (px-78, -3034, zg), (px-78, -2958, zg))]), what='motor cables of the pumps', held='clips on the plate', **g)
    add('controller_gland_plug', 'plastic_grey', A, lambda: C([kit._hexc(24, 4, 0), kit.cyl(5.9, 26, -26)]), at=[L((gl_(i)[0], gl_(i)[1], cz-222), (180, 0, 0)) for i in (1, 2, 4, 5)], what='blind plugs in spare glands', **g)
    add('back_grommet', 'rubber', A, lambda: kit._one(B_(x0+52, x0+63, -3394.9, -3185.1, z0+265.1, z0+314.9)-[kit.rod((x0+40, -3370+20*k, 1620), (x0+80, -3370+20*k, 1620), 6.1) for k in range(9)]-B_(x0+55.9, x0+59.1, -3400, -3180, z0+200, z0+400) if False else kit._one(B_(x0+59.1, x0+64, -3399, -3181, z0+262, z0+318)-[kit.rod((x0+40, -3370+20*k, 1620), (x0+80, -3370+20*k, 1620), 6.1) for k in range(9)])), what='rubber sheet where the lines pass the mounting plate', held='screwed strip', **g)
    # below: waste drum with extractor pump, pail, cartridges
    zs = z0+168.
    add('waste_drum', 'paint_dark', A, lambda: kit.rev([(0, zs), (180, zs), (184, zs+4), (184, zs+10), (178, zs+14), (178, zs+150), (183, zs+156), (178, zs+162), (178, zs+290), (184, zs+294), (184, zs+302), (176, zs+302), (176, zs+20), (0, zs+20)]).moved(L((px+30, -3690, 0))), what='drum for used grease, 40 litres', held='strap', **g)
    add('waste_grease', 'grease', A, lambda: kit.rev([(0, zs+21), (175.5, zs+21), (175.5, zs+210), (120, zs+230), (60, zs+212), (0, zs+240)]).moved(L((px+30, -3690, 0))), what='used grease in the drum', **g)
    add('drum_strap', 'webbing', A, lambda: C([kit.tube(182.5, 178.5, 30, zs+210).moved(L((px+30, -3690, 0)))]), what='strap round the drum', held='hooks in the frame', **g)
    add('grease_pail', 'paint_white', A, lambda: kit.rev([(0, zs), (128, zs), (142, zs+300), (147, zs+300), (147, zs+306), (139, zs+306), (125, zs+3), (0, zs+3)]).moved(L((px+30, -2930, 0))), what='pail of fresh grease', held='stands in the tray', **g)
    add('grease_pail_lid', 'paint_red', A, lambda: kit.rev([(0, zs+300), (138, zs+300), (138, zs+306.1), (150, zs+306.1), (150, zs+290), (152, zs+290), (152, zs+310), (120, zs+310), (116, zs+304), (0, zs+304)]).moved(L((px+30, -2930, 0))), what='lid of the pail', **g)
    add('grease_pail_label', 'label', A, lambda: kit.rev([(132.3, 0), (132.8, 0), (138.4, 120), (137.9, 120)]), at=[L((px+30, -2930, zs+90))], what='label of the pail', **g)
    rack = L((px-30, -2925, z0+350))
    add('cartridge_shelf', 'galvanised', A, lambda: kit._one(B_(x0+130, x1-60, -3440, -3180, z0+470, z0+473)-[kit.cyl(29, 20, z0+460, x0+170+62*i, -3406+64*j) for i in range(4) for j in range(4)]), at=[L(), L((0, 0, -120))], what='shelves with round holes for spare cartridges', held='screwed to the posts', **g)
    add('shelf_bracket', 'galvanised', A, lambda: kit._one(kit.prism([(x0+59.1, z0+469.9), (x1-70, z0+469.9), (x1-70, z0+455), (x0+59.1, z0+420)], 3).moved(L((0, 0, 0), (90, 0, 0)))), at=[L((0, y, z)) for y in (-3436, -3181) for z in (0, -120)], what='brackets of the shelves', held='screwed to the plate', **g)
    add('grease_cartridge', 'paint_white', A, lambda: kit.rev([(0, 0), (26.5, 0), (26.5, 232), (24, 236), (8, 238), (8, 246), (0, 246)]), at=[L((x0+170+62*i, -3406+64*j, z0+322)) for i in range(4) for j in range(4) if (i, j) not in ((3, 1), (2, 3), (3, 3))], what='spare grease cartridges, 400 g', held='stand in the shelf', **g)
    add('cartridge_cap', 'paint_red', A, lambda: kit.tube(27.6, 26.55, 14, 0), at=[L((x0+170+62*i, -3406+64*j, z0+322+219)) for i in range(4) for j in range(4) if (i, j) not in ((3, 1), (2, 3), (3, 3))], what='caps', **g)
    add('station_sign', 'label', A, lambda: kit.data_plate(260, 90), at=[L((x0+59, -3560, z0+1190), (0, 0, 90))*L((0, 0, 0), (90, 0, 0))], what='sign: main bearing grease, sort and interval', held='rivets', **g)
