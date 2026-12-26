"""Generator stator: 24 segments with their windings, end connections, ring buses, water cooling, frame, rotor brakes, rotor lock and seal. Millimetres.
Drawn as if at the top: x along the shaft (aft), y round the machine (towards port), z = radius from the axis; at(phi, s, r) carries it to its angle, phi degrees from up towards port.
The published stamping is kept (240 slots, 240 teeth, all radii, slot width, length). It is turned by half a slot against cad/ so that the 24 segments part in the middle of a slot, on every full 15 degrees.
Everything not from the reference design is assumed: 25 packets with 24 ducts of 8 mm, 20 turns in two strips a coil, one water circuit a segment, eight ring buses (two systems of three phases, two star rings), ten calipers, two locks."""
import math, random, functools
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections as TS
from layout import P, S

from build123d import *
from lib import Part
import kit
from kit import _poly, _face, _ext, _all, _one, _so, bolt, nut, washer, stud
from OCP.BRepPrimAPI import BRepPrimAPI_MakeRevol
from OCP.gp import gp_Ax1, gp_Pnt, gp_Dir

REPLACES = ['stator_segment', 'coil_u', 'coil_v', 'coil_w', 'slot_wedge', 'stator_frame', 'stator_bolt', 'gen_seal', 'brake_caliper', 'brake_cylinder', 'brake_hose', 'rotor_lock', 'generator_terminal_box']
CUT = (-.75, 75.)                                               # the opening: 0.75 degrees earlier than the frame rule, so that the plane runs down the middle of a tooth and through the end turns
OPEN = {}; COAT = {}
A0, A1 = S['act0'], S['act1']; LEN = A1-A0; YI, SI, SO, RS = P.r_yoke_i, P.r_slot_i, P.r_slot_o, P.r_stator_o; NS = P.slots; SP = 360/NS; SW = SP*P.slot_arc
D0, D1 = S['sdisc0'], S['sdisc1']; B0, B1 = S['brake0'], S['brake1']; NP, DU = 25, 8.; PK = (LEN-(NP-1)*DU)/NP
AFT, FWD, INW = Location((0, 0, 0), (0, 90, 0)), Location((0, 0, 0), (0, -90, 0)), Location((0, 0, 0), (180, 0, 0))
rad = math.radians
def at(phi, s=0., r=0., y=0.): return Location((0, 0, 0), (-phi, 0, 0))*Location((s, y, r))
def ring(n, phase=0., s=0., r=0., y=0., skip=lambda a: False):
    """copies round the machine; the one nearest to the cut comes first, it is the one that is sawn"""
    a = [phase+360*i/n for i in range(n)]; a = [q for q in a if not skip(q % 360)]; a.sort(key=lambda q: abs(((q+.75+180) % 360)-180)); return [at(q, s, r, y) for q in a]
def ang(q): return (q+180) % 360-180
TBOX = 103.                                                     # terminal box, degrees; the ring buses are open there
inbox = lambda a: abs(ang(a-TBOX)) < 6.6
def sr(pts, w, y=0.): return _ext(_face(_poly([(s, y-w/2, r) for s, r in pts])), (0, w, 0))                     # outline in the plane shaft-radius, w thick round the machine
def yr(pts, s0, s1): return _ext(_face(_poly([(s0, y, r) for y, r in pts])), (s1-s0, 0, 0))                    # outline across the shaft, pushed along it
def pr(pts, s0, s1): return yr([(r*math.sin(rad(a)), r*math.cos(rad(a))) for a, r in pts], s0, s1)              # the same in (degrees, radius)
def sec(prof, a0=0., a1=360., hole=None):
    """outline (s, r) swept round the shaft from a0 to a1 degrees"""
    q = lambda p: _poly([(s, 0, r) for s, r in p]); f = _face(q(prof), q(hole)) if hole else _face(q(prof)); x = gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(-1, 0, 0))
    m = BRepPrimAPI_MakeRevol(f, x) if a1-a0 >= 359.99 else BRepPrimAPI_MakeRevol(f, x, rad(a1-a0)); s = Solid(_so(m.Shape())); s = s if s.volume > 0 else Solid(_so(s.wrapped.Reversed())); return s.moved(at(a0)) if a0 else s
def rect(s0, s1, r0, r1): return [(s0, r0), (s1, r0), (s1, r1), (s0, r1)]
def tor(s, r, d, a0=0., a1=360., wall=None):
    c = lambda q: Wire([Edge.make_circle(q, Plane(origin=(s, 0, r), z_dir=(0, 1, 0)))]).wrapped if d > 190 else ngon(Vector(s, 0, r), q*1.01, 18 if d > 61 else 14 if d > 40 else 10 if d > 19 else 8, Vector(1, 0, 0), Vector(0, 0, 1)); f = _face(c(d/2), ngon(Vector(s, 0, r), (d/2-wall)*1.01, 14 if d > 40 else 8, Vector(1, 0, 0), Vector(0, 0, 1))) if wall else _face(c(d/2)); x = gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(-1, 0, 0))
    m = BRepPrimAPI_MakeRevol(f, x) if a1-a0 >= 359.99 else BRepPrimAPI_MakeRevol(f, x, rad(a1-a0)); s = Solid(_so(m.Shape())); s = s if s.volume > 0 else Solid(_so(s.wrapped.Reversed())); return s.moved(at(a0)) if a0 else s
def cube(x0, x1, y0, y1, z0, z1): return kit.cube(x0, x1, y0, y1, z0, z1)
def round_path(p, R, n=4):
    o = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u = (a[0]-b[0], a[1]-b[1]); v = (c[0]-b[0], c[1]-b[1]); lu, lv = math.hypot(*u), math.hypot(*v); u = (u[0]/lu, u[1]/lu); v = (v[0]/lv, v[1]/lv); t = min(R, .45*lu, .45*lv)
        o += [((1-k)**2*(b[0]+u[0]*t)+2*k*(1-k)*b[0]+k*k*(b[0]+v[0]*t), (1-k)**2*(b[1]+u[1]*t)+2*k*(1-k)*b[1]+k*k*(b[1]+v[1]*t)) for k in [i/n for i in range(n+1)]]
    return o+[p[-1]]
def strap(path, t, w, y=0., R=14):
    """flat bar bent in the plane shaft-radius, t thick, w wide"""
    p = round_path(path, R) if len(path) > 2 else path; l, r = [], []
    for i, q in enumerate(p):
        a = p[max(0, i-1)]; b = p[min(len(p)-1, i+1)]; d = math.hypot(b[0]-a[0], b[1]-a[1]); n = (-(b[1]-a[1])/d*t/2, (b[0]-a[0])/d*t/2); l.append((q[0]+n[0], q[1]+n[1])); r.append((q[0]-n[0], q[1]-n[1]))
    return sr(l+r[::-1], w, y)
def track(R, L, z=0.):
    """closed race track in xy: straight sides 2 L long along x at y = +-R, half circles at the ends"""
    e = [Edge.make_line((-L, -R, z), (L, -R, z)), Edge.make_three_point_arc(Vector(L, -R, z), Vector(L+R, 0, z), Vector(L, R, z)), Edge.make_line((L, R, z), (-L, R, z)), Edge.make_three_point_arc(Vector(-L, R, z), Vector(-L-R, 0, z), Vector(-L, -R, z))]; return Wire(e).wrapped
def ptrack(R, L, z, inner):
    """the same race track with four straight bits to each half circle"""
    q = R/math.cos(rad(22.5)) if inner else R; e = [(L+q*math.sin(rad(a)), -q*math.cos(rad(a)), z) for a in range(0, 181, 45)]; e[0], e[-1] = (L, -R, z), (L, R, z); return _poly(e+[(-x, -y, w) for x, y, w in e])
def ploop(R0, R1, L, z0, z1): return _ext(_face(ptrack(R1, L, z0, False), ptrack(R0, L, z0, True)), (0, 0, z1-z0))
def loop(R0, R1, L, z0, z1): return _ext(_face(track(R1, L, z0), track(R0, L, z0)), (0, 0, z1-z0))
def ngon(c, r, n, x, y): return _poly([tuple(c+x*(r*math.cos(2*math.pi*(i+.5)/n))+y*(r*math.sin(2*math.pi*(i+.5)/n))) for i in range(n)])
def flat(w, d, n=0, step=26.):
    """tube with flat sides, one straight piece for each 26 degrees of a bend: a tenth of the triangles. The sides are turned along without twist"""
    n = n or (8 if d < 11 else 10); P, T = [], []
    for e in w.edges() if len(w.edges()) > 1 else [w]:
        k = 1 if e.geom_type == GeomType.LINE else 9 if e.geom_type != GeomType.CIRCLE else max(1, math.ceil(math.degrees(e.length/e.radius)/step-1e-6))
        for i in range(k+1):
            q, t = e.position_at(i/k), e.tangent_at(i/k)
            if not P or (q-P[-1]).length > .02: P.append(q); T.append(t)
    u = T[0].cross(Vector(0, 0, 1)); u = (u if u.length > .1 else T[0].cross(Vector(1, 0, 0))).normalized(); m = TS(True, True); R = d/2
    for q, t in zip(P, T):
        u = (u-t*u.dot(t)).normalized(); v = t.cross(u); m.AddWire(_poly([tuple(q+u*(R*math.cos(2*math.pi*(i+.5)/n))+v*(R*math.sin(2*math.pi*(i+.5)/n))) for i in range(n)]))
    m.CheckCompatibility(False); m.Build(); s = Solid(_so(m.Shape())); return s if s.volume > 0 else Solid(_so(s.wrapped.Reversed()))
def cable(points, d): return flat(kit._path(points, 5*d), d)
def ptube(points, d, bend=None, wall=None, n=12):
    """thin pipe with an n-sided section: for small ones and those that hide, a tenth of the triangles"""
    w = kit._path(points, bend or 1.5*d)
    if not wall: return flat(w, d*1.015, 8 if d < 11 else 10)
    o = w.position_at(0); z = w.tangent_at(0); pl = Plane(origin=o, z_dir=z); k = 1/math.cos(math.pi/n)**.5
    f = _face(ngon(o, d/2*k, n, pl.x_dir, pl.y_dir), ngon(o, (d/2-wall)*k, max(8, n-4), pl.x_dir, pl.y_dir)) if wall else _face(ngon(o, d/2*k, n, pl.x_dir, pl.y_dir)); s = Solid(_so(kit.BRepOffsetAPI_MakePipe(w.wrapped, f).Shape())); return s if s.volume > 0 else Solid(_so(s.wrapped.Reversed()))
def rtube(pts, d, n=6):
    """cord or wire as a chain of straight n-sided bits with mitred corners; pts lie in one plane"""
    p = [Vector(*q) for q in pts]; e = [(b-a).normalized() for a, b in zip(p, p[1:])]; k = d/2/math.cos(math.pi/n)**.5
    nz = next((a.cross(b).normalized() for a, b in zip(e, e[1:]) if a.cross(b).length > 1e-3), None) or e[0].cross(Vector(0, 0, 1) if abs(e[0].Z) < .9 else Vector(1, 0, 0)).normalized(); o = kit.BRepOffsetAPI_ThruSections(True, True) if hasattr(kit, 'BRepOffsetAPI_ThruSections') else TS(True, True)
    for i, c in enumerate(p):
        a, b = e[max(0, i-1)], e[min(i, len(e)-1)]; m = (a+b).normalized(); x = nz.cross(m).normalized(); w = 1/max(.4, m.dot(a)); o.AddWire(_poly([tuple(c+x*(k*w*math.cos(2*math.pi*(j+.5)/n))+nz*(k*math.sin(2*math.pi*(j+.5)/n))) for j in range(n)]))
    o.CheckCompatibility(False); o.Build(); s = Solid(_so(o.Shape())); return s if s.volume > 0 else Solid(_so(s.wrapped.Reversed()))
@functools.lru_cache(None)
def lbolt(d, L, w=True):
    """bolt for places where hundreds sit in one part: hexagon, washer face, eight-sided shank"""
    a = kit.AF(d)/2; c = [(q*math.cos(rad(60*i)), q*math.sin(rad(60*i))) for q in (a*1.1547,) for i in range(6)]; h = kit.prism(c, .6*d, .06*d); s = kit.prism([(d/2*math.cos(rad(45*i+22.5)), d/2*math.sin(rad(45*i+22.5))) for i in range(8)], L+.07*d, -L); g = kit.prism([(a*.96*math.cos(rad(30*i)), a*.96*math.sin(rad(30*i))) for i in range(12)], .07*d, 0) if w else None
    return _one(h+s+g) if g else _one(h+s)
def lhole(p, x, y, r, n=8): return [(x+r*math.cos(2*math.pi*(i+.5)/n), y+r*math.sin(2*math.pi*(i+.5)/n)) for i in range(n)]
def tubehose(points, d, bend=None):
    """rubber hose: soft bends between the points, bare; the ends are hose_end(), and as long as those are it runs straight"""
    p = [Vector(*q) for q in points]; e = []; a = p[0]; m = len(p); bend = bend or 4*d; lead = .9*d
    for i in range(1, m-1):
        l0, l1 = (p[i]-p[i-1]).length, (p[i+1]-p[i]).length; u, v = (p[i]-p[i-1])/l0, (p[i+1]-p[i])/l1; th = math.acos(max(-1, min(1, u.dot(v))))
        if th < 1e-3: continue
        t = min(bend*math.tan(th/2), .97*(l0-lead) if i == 1 else .49*l0, .97*(l1-lead) if i == m-2 else .49*l1); R = t/math.tan(th/2); s, f = p[i]-u*t, p[i]+v*t; w = (v-u).normalized()
        if (s-a).length > 1e-6: e.append(Edge.make_line(a, s))
        e.append(Edge.make_three_point_arc(s, p[i]+w*(R/math.cos(th/2)-R), f)); a = f
    e.append(Edge.make_line(a, p[-1])); return flat(Wire(e), d, 12 if d > 30 else 0)
def tap(d, z0, z1, n=8, k=.43):
    """cutter of a tapped hole: core of an M-d thread, eight flat sides; k = .55 makes a clearance hole. Axis z"""
    R = k*d/math.cos(math.pi/n); return kit.prism([(R*math.cos(2*math.pi*(i+.5)/n), R*math.sin(2*math.pi*(i+.5)/n)) for i in range(n)], z1-z0, z0)
def apart(first, *rest):
    """pieces of one part that would share space: the later ones get the shape of the earlier ones cut out (screws first, then the plate they go through)"""
    out = []; meet = lambda a, b: all(getattr(a.min, k) < getattr(b.max, k) and getattr(b.min, k) < getattr(a.max, k) for k in 'XYZ')
    for q in [z for x in (first, *rest) for y in (x if isinstance(x, (list, tuple)) else [x]) for z in y.solids()]:
        b = q.bounding_box(); k = [x for x, c in out if meet(b, c)]; s = q-k if k else q; out += [(z, z.bounding_box()) for z in s.solids()]
    return group([x for x, _ in out])
def hose_end(p, q, d):
    """pressed sleeve with two rings, hexagon nut and nipple; sits at p, the hose leaves towards q"""
    p, q = Vector(*p), Vector(*q); r = d/2
    sl = kit.rev([(r+.05, .62*d), (r*1.32, .62*d), (r*1.32, .95*d), (r*1.2, 1.0*d), (r*1.2, 1.2*d), (r*1.32, 1.25*d), (r*1.32, 1.5*d), (r+.05, 1.5*d)])
    ni = kit.rev([(0, 0), (r*.72, 0), (r*.72, .62*d), (0, .62*d)]); hx = _one(kit._hexc(1.55*d, .5*d, .05*d, True)-kit.cyl(r*.73, 3*d, -d)); l = Plane(origin=p, z_dir=(q-p).normalized()).location; return [x.moved(l) for x in (sl, ni, hx)]
def ends(paths, bases):
    '''places of the pressed ends of hoses: one part, placed many times'''
    o = []
    for b in bases:
        for p in paths:
            for u, v in ((p[0], p[1]), (p[-1], p[-2])): o.append(b*Plane(origin=Vector(*u), z_dir=(Vector(*v)-Vector(*u)).normalized()).location)
    return o
HE = lambda d: (lambda: group(hose_end((0, 0, 0), (0, 0, 9), d)))
def inset(points, d):
    """the rubber starts inside the sleeve"""
    a, b = Vector(*points[0]), Vector(*points[1]); y, z = Vector(*points[-2]), Vector(*points[-1]); return [tuple(a+(b-a).normalized()*.63*d), *points[1:-1], tuple(z+(y-z).normalized()*.63*d)]
def drill(s, d, places, l=400.):
    c = kit.cyl(d/2, l, -l/2); return _one(s-[c.moved(p) for p in places])
def group(items): return _all(*items)
def turned(p, n=14):
    """turned piece with n flat sides: outline (radius, height) from the bottom up, full to the axis"""
    t = TS(True, True)
    for q, z in p: t.AddWire(_poly([(q*math.cos(2*math.pi*(i+.5)/n), q*math.sin(2*math.pi*(i+.5)/n), z) for i in range(n)]))
    t.CheckCompatibility(False); t.Build(); s = Solid(_so(t.Shape())); return s if s.volume > 0 else Solid(_so(s.wrapped.Reversed()))

# ring buses: a staircase, so that all eight are seen from behind
BUS_R = [4345-48*i for i in range(8)]; BUS_S = [6815+24*i for i in range(8)]; BGAP = 5.9
CAL = [9+36*k for k in range(10)]; LOCK = (0, 90, 180, 270); TUBE = 3.; ARM = [{91.5: 94.5, 271.5: 274.5, 178.5: 184.5, 358.5: 4.5}.get(a, a) for k in range(10) for a in (19.5+36*k, 34.5+36*k)]
BRK = [4420, 4445, 4470, 4495]; BRS = 6985.; LOOMR = 4394.; MNT = (15, 195, 75, 255); ARMT = [19.5, 34.5, 55.5, 70.5, 199.5, 214.5, 235.5, 250.5]; SPR = 5311.; SPY = (-78, -138); RLK = 5044.                      # four hard lines round the back
LW = ((-379., -321.), (90., 149.)); LS = (3965., 4512.); HD = getattr(P, 'head', None)      # the larger shaft and nose of crew/layout.py, or None: as drawn today
TI, TO, TAPR = (1995., 2060., 2015.) if HD else (1650., 1690., 1670.)      # inner tube of the spider: inside, outside, circle of the tapped holes in its front edge. The larger shaft (outside r 1945) runs inside it, so its foot on the nose lies further back: a disc of its own, from HD['disc']
LUG = 2360 if HD else 1790      # lifting lugs on the rear face
PX_ = 6955.; LD = 30.; LX = 6806.          # side plates of the rotor lock, between the straps of the coils; their slot in the disc; middle of the hand pump on one of them; how much thicker they are behind the straps, from LX on
AGS = (1, 4.2, 7.5, 10.8, 14)                                   # degrees of the screws of an air guide
RC, RW, SM = 3808., 3630., 6880.                                 # cold and warm ring main
ncal = lambda a, w: min(abs(ang(a-c)) for c in CAL) > w

WXS = [A0+PK*(2*i+1.5)+DU*2*i for i in range(12)][1::2]         # windows of the drum, on every fourth duct
STEP = 5530.                                                    # the segment from 0 to 15 degrees keeps its front half in the opened machine: there one sees teeth, slots and bars across
STEPPED = ('stator_drum', 'lam_packet', 'duct_spacer', 'coil_tape', 'coil_copper', 'slot_liner', 'slot_filler', 'slot_wedge', 'key_bar', 'key_bolt', 'tie_rod', 'water_hairpin', 'segment_shim', 'air_deflector')
STEP_FRONT = ('pressure_plate_front', 'air_guide', 'air_guide_screw'); STEP_ENDS = ('pressure_finger', 'end_block', 'end_spreader', 'end_lashing', 'tie_rod_nut')
def stepcut(out):
    """the copies of one segment become parts of their own, so that they can be sawn at STEP instead of being left out"""
    OPEN['drum_hoop'] = [(15., 75.), ('box', STEP, 9000, -58.8, 9000, 1165, 9000)]
    def phi(l):
        b = l.position; a = (l*Location((0, 0, 1000))).position; return math.degrees(math.atan2(b.Y, b.Z) if math.hypot(b.Y, b.Z) > 100 else math.atan2(a.Y-b.Y, a.Z-b.Z))
    flip = lambda l: (l*Location((1, 0, 0))).position.X-l.position.X < 0
    for p in list(out):
        if p.name not in STEPPED+STEP_FRONT+STEP_ENDS: continue
        k = [i for i, l in enumerate(p.at) if -.01 < phi(l) < 14.99 and (p.name not in STEP_ENDS or flip(l))]; mine = [p.at[i] for i in k]
        if not mine: continue
        p.at = [l for i, l in enumerate(p.at) if i not in k]
        same = p.name not in STEPPED               # not sawn: copies instead of one large mesh
        out.append(Part(p.name+'_step', p.material, p.node, p.full if same else (lambda p=p, mine=mine: (lambda s_: Compound([q.moved(l) for l in mine for q in s_.solids()]))(p.full())), at=mine if same else [Location()], group=p.group, what=p.what, fill=p.fill)); OPEN[p.name+'_step'] = ('box', STEP, 9000, -9000, 9000, -9000, 9000) if p.name in STEPPED else 'whole'
        if p.name in COAT: COAT[p.name+'_step'] = COAT[p.name]
def parts(P_, N):
    out = []; rnd = random.Random(7)
    def add(name, mat, shape, where=None, what='', rule=None, coat=None, node='stator', **q):
        out.append(Part(name, mat, node, shape, at=where or [Location()], group='generator', what=what, **q))
        if rule: OPEN[name] = CUT if rule == 'cut' else rule
        if coat: COAT[name] = coat
    SEG = ring(24, 0.)[:]; SEG = [at(15*k) for k in [-1]+list(range(0, 23))]; TOOTH = [at(-.75)]+[at(.75+1.5*k) for k in range(NS-1)]; SLOT = [at(1.5*k) for k in range(NS)]; mid = (A0+A1)/2
    pos = [A0+i*(PK+DU) for i in range(NP)]; tooth = [.75+1.5*j for j in range(10)]
    # ---------------------------------------------------------------- laminations
    def stamping():
        h = SW/2; p = [(15*i/6, YI) for i in range(7)]; p = [q for a in p[:-1] for q in [a]]+[(15, YI)]; o = []
        dv = [(a, YI) for a in ()]
        def notch(c, s): return [(c+s*h, SI), (c+s*h, SO+.4), (c+s*(h+.035), SO+2.2), (c+s*(h+.035), SO+4.2), (c+s*h, SO+6.4), (c+s*h, RS)]
        for j in range(11):
            c = 1.5*j
            if j > 0: q = notch(c, -1)[::-1]; o += q
            else: o += []
            if j == 0: o += [(0, SI)]+notch(c, 1)
            elif j < 10: o += notch(c, 1)
            else: o += [(15, SI)]
        k = []                                                   # two dovetail grooves for the key bars
        for c in (11.25, 3.75): k += [(c+.16, YI), (c+.27, YI+16), (c-.27, YI+16), (c-.16, YI)]
        return o+[(15, YI), (12.6, YI)]+k[:4]+[(7.5, YI)]+k[4:]+[(2.4, YI), (0, YI)]
    def packets():
        q = [(r*math.sin(rad(a)), r*math.cos(rad(a))) for a, r in stamping()]; hs_ = [lhole(None, 4560*math.sin(rad(a)), 4560*math.cos(rad(a)), 9.8, 10) for a in tooth]+[lhole(None, 4562*math.sin(rad(1.5+3*j)), 4562*math.cos(rad(1.5+3*j)), 10.9, 10) for j in range(5)]
        s = _ext(_face(_poly([(0, y, z) for y, z in q]), *[_poly([(0, y, z) for y, z in h]) for h in hs_]), (PK, 0, 0)); s = s if s.volume > 0 else Solid(_so(s.wrapped.Reversed())); return s.moved(Location((A0, 0, 0)))
    add('lam_packet', 'lamination', packets, [l*Location((x-A0, 0, 0)) for l in SEG for x in pos], 'stacks of 0.5 mm electrical steel, 25 a segment, 8 mm apart so that air passes between them', 'cut', fill=.96)                     # 4 % of a stack is varnish and air between the sheets, assumed
    def spacers():
        o = []
        for x in pos[:1]:
            ib = lambda r0, r1: _ext(_face(_poly([(x+PK+q, y, r0) for q, y in ((0, -5), (0, 5), (1.8, 5), (1.8, 1.2), (DU-1.8, 1.2), (DU-1.8, 5), (DU, 5), (DU, -5), (DU-1.8, -5), (DU-1.8, -1.2), (1.8, -1.2), (1.8, -5))])), (0, 0, r1-r0)); tb_, yb = ib(SI-55, RS-9), ib(YI+4, SI-68)
            for a in tooth: o += [tb_.moved(at(a+s*.2)) for s in (-1, 1)]
            o += [yb.moved(at(a)) for a in (2.4, 5.4, 9.6, 12.6)]
        return group(o)
    add('duct_spacer', 'stainless', spacers, [l*Location((x-A0, 0, 0)) for l in SEG for x in pos[:-1]], 'thin upright strips that hold the packets 8 mm apart and guide the air', 'cut')
    add('pressure_plate', 'steel_machined', lambda: _one(sec([(0, YI+3), (30, YI+3), (30, 4594), (26, 4598), (0, 4598)], .06, 14.94)-[kit.cyl(10.8, 90, -20).moved(at(1.5+3*j, 0, 4562)*AFT) for j in range(5)]-[kit.cyl(10.5, 90, -20).moved(at(a, 0, 4560)*AFT) for a in tooth]),
        [l*q for q in (Location((A1, 0, 0)),) for l in SEG], 'plate behind the yoke of each segment, pulled together by the tie rods', 'cut')
    add('pressure_plate_front', 'steel_machined', lambda: _one(sec([(0, YI+3), (0, 4598), (-26, 4598), (-30, 4594), (-30, YI+3)], .06, 14.94)-[kit.cyl(10.8, 90, -50).moved(at(1.5+3*j, 0, 4562)*AFT) for j in range(5)]-[kit.cyl(10.5, 90, -50).moved(at(a, 0, 4560)*AFT) for a in tooth]),
        [l*Location((A0, 0, 0)) for l in SEG], 'the same at the front end', 'cut')
    fing = lambda: sr([(0, 4600), (11, 4600), (11, 4980), (6, 5052), (0, 5052)], 30)
    add('pressure_finger', 'stainless', fing, [l*Location((A1, 0, 0)) for l in TOOTH]+[l*Location((A0, 0, 0), (0, 0, 180)) for l in TOOTH], 'non-magnetic finger that keeps the tooth tight', 'cut')
    TR = [at(15*k+1.5+3*j) for k in range(24) for j in range(5)]
    add('tie_rod', 'steel_bolt', lambda: stud(20, LEN+104).moved(Location((A0-52, 0, 4562))*AFT), TR, 'M20 rod through the yoke, holds the packets of a segment together')
    add('tie_rod_nut', 'zinc_flake', lambda: _all(washer(20), nut(20).moved(Location((0, 0, 3.6)))).moved(Location((0, 0, 0))*AFT), [l*Location((A1+30, 0, 4562), (rnd.uniform(0, 60), 0, 0)) for l in TR]+[l*Location((A0-30, 0, 4562), (0, 0, 180))*Location((0, 0, 0), (rnd.uniform(0, 60), 0, 0)) for l in TR], 'nuts and washers of the tie rods')
    KEYS = [at(15*k+a) for k in range(24) for a in (3.75, 11.25)]
    def keybar():
        b = [(-9, 4518.6), (9, 4518.6), (12, YI), (20, YI+15), (-20, YI+15), (-12, YI)]; s = yr(b, A0+4, A1-4); return _one(s-[kit.cyl(6.9, 14, 4517.5, x, 0) for x in KX])
    KX = [A0+90+i*(LEN-180)/12 for i in range(13)]
    add('key_bar', 'steel_machined', keybar, KEYS, 'dovetail bar in the back of the segment; the bolts from inside the drum pull on it')
    add('key_bolt', 'zinc_flake', lambda: group([lbolt(16, 60).moved(Location((x, 0, 4475))*INW) for x in KX]), KEYS, 'M16 bolts through the drum into the key bars')
    # ---------------------------------------------------------------- coils
    L = LEN/2+10; R0, WL, CU = 38.2, 2.6, 16.5; H0, H1 = 4617., 5056.5; NT = 40; hs = (H1-H0-2*WL)/NT
    def tape():
        s = loop(R0, R0+CU+2*WL, L, H0, H1)
        return _one(s-loop(R0+WL-.15, R0+WL+CU+.15, L, H0+WL-.15, H1-WL+.15)).moved(Location((mid, 0, 0)))
    add('coil_tape', 'coil_tape_mica', tape, TOOTH, 'tooth coil, mica tape and resin round forty copper strips', 'cut', coat=(.075, .034, .022))
    add('coil_copper', 'copper', lambda: group([ploop(R0+WL, R0+WL+CU, L, H0+WL+i*hs+.7, H0+WL+(i+1)*hs-.7).moved(Location((mid, 0, 0))) for i in range(NT)]), TOOTH, 'the copper of a coil: twenty turns, each of two strips 16.5 x 10 mm', 'cut', coat=(.46, .21, .115))
    def block(): 
        a = [(0, -37.6), (12.2, -37.6), (12.2, 37.6), (0, 37.6)]; f = [(A1+11.5+0, -37)]+[(A1+11.5, 37)]+[(A1+10+37.5*math.cos(t), 37.5*math.sin(t)) for t in [math.pi/2-.05-i*(math.pi-.1)/12 for i in range(13)]]
        s = kit.prism(f, 436, 4619); return _one(s-kit.rod((A1+0, 0, 4720), (A1+90, 0, 4720), 9)-kit.rod((A1+0, 0, 4950), (A1+90, 0, 4950), 9))
    add('end_block', 'winding_epoxy', block, TOOTH+[l*Location((A0+A1, 0, 0), (0, 0, 180)) for l in TOOTH], 'glass-epoxy core inside the end turn: the coil is bent round it', 'cut', coat=(.30, .24, .11))
    add('slot_liner', 'insulation', lambda: pr([(-SW/2+.004, SO-.2), (-SW/2+.004, SI+.4), (SW/2-.004, SI+.4), (SW/2-.004, SO-.2), (SW/2-.018, SO-.2), (SW/2-.018, SI+1.6), (-SW/2+.018, SI+1.6), (-SW/2+.018, SO-.2)], A0-9, A1+9), SLOT, 'aramid liner between coil and iron', (-.75, 75.8), coat=(.30, .25, .16))
    add('slot_filler', 'winding_epoxy', lambda: yr([(-.35, 4618), (.35, 4618), (5.9, 5056), (-5.9, 5056)], A0-6, A1+6), SLOT, 'tapered strip between the two coil sides of a slot', (-.75, 75.8), coat=(.13, .10, .06))
    def wedges():
        n = 10; l = LEN/n; h = SW/2; o = []
        for i in range(n): c = [(-h+.004, SO+.6), (-h-.03, SO+2.4), (-h-.03, SO+4.1), (-h+.004, SO+6.2), (-h+.03, RS-.5), (h-.03, RS-.5), (h-.004, SO+6.2), (h+.03, SO+4.1), (h+.03, SO+2.4), (h-.004, SO+.6)]; o.append(pr(c, A0+i*l+.6, A0+(i+1)*l-.6))
        return group(o)
    add('slot_wedge', 'winding_epoxy', wedges, SLOT, 'ten semi-magnetic wedges close each slot', (-.75, 75.8), coat=(.10, .085, .07))
    # ---------------------------------------------------------------- end turns: blocks and cords
    ENDS = lambda ls: ls+[l*Location((A0+A1, 0, 0), (0, 0, 180)) for l in ls]
    def endblk():
        # wedge-shaped spreader between two neighbouring end turns; half the slot pitch grows with the radius
        o = []; x = A1+10
        for r in (4672, 4836, 5000):
            p = r*math.tan(rad(.75)); f = []
            for t in (18, 32, 46, 60): c = 59.9*math.cos(rad(t)); f.append((x+59.9*math.sin(rad(t)), max(.8, p-c-.6)))
            q = f+[(a, -b) for a, b in f[::-1]]; o.append(kit.prism(q, 36, r-18))
        return group(o)
    add('end_spreader', 'winding_epoxy', endblk, ENDS(SLOT), 'spreader blocks between neighbouring end turns, against the forces of a short circuit', None, coat=(.34, .27, .12))
    def lash():
        # a band of cord over the noses of two neighbouring coils and round the spreader
        o = []
        for r in (4672, 4836, 5000):
            for k, dz in enumerate((-12, -4, 4, 12)):
                p = r*math.tan(rad(.75)); c = lambda t, R: (A1+10+R*math.sin(rad(t)), p-R*math.cos(rad(t)))
                a = [c(t, 62.8) for t in (88, 76, 64)]; b = [(A1+10+62.8*math.sin(rad(56))+4, 0)]; q = a+[(b[0][0], a[-1][1]*.25)]; q = q+[(u, -v) for u, v in q[::-1]]
                o.append(rtube([(u, v, r+dz+(k-1.5)*.4) for u, v in q], 5.4))
        return group(o)
    add('end_lashing', 'rope', lash, ENDS(SLOT), 'glass cord over the noses of neighbouring coils and round the spreader, soaked in resin', coat=(.34, .27, .18))
    # ---------------------------------------------------------------- coil connections
    PAIR = [at(1.5+3*p) for p in range(NS//2)]; xe = A1+70
    add('pair_jumper', 'copper', lambda: apart([lbolt(8, 5).moved(at(s*.75+t, xe+6.3, 4915)*AFT) for s in (1, -1) for t in (-.1, .1)], [_one(sec(rect(xe+.3, xe+6.3, 4900, 4930), -.95, .95))]), PAIR, 'copper strap from one coil of a pair to the next, soldered and screwed')
    for k in range(8):
        r_, s_ = BUS_R[k], BUS_S[k]; w = []
        for p in range(NS//2):
            sysm = (p//3) % 2; a = .75+3*p if k < 6 else 2.25+3*p
            if (k < 6 and p % 3+3*sysm == k or k >= 6 and sysm == k-6) and abs(ang(a-TBOX)) > 5.9: w.append(a)
        w.sort(key=lambda a: abs(ang(a+.75)))
        path = [(A1+28, 4613.2), (A1+66, 4613.2), (A1+86, 4583), (6792, 4583), (6792, r_), (s_-14.5, r_)]
        nm = ['U1', 'V1', 'W1', 'U2', 'V2', 'W2', 'star 1', 'star 2'][k]
        add(f'coil_lead_{k}', 'copper_insulated', (lambda path=path, k=k: strap(path, 7, 28) if k else _one(strap(path[:-1], 7, 28)+cube(path[-2][0]-3.5, path[-1][0], -14, 14, path[-1][1]-3.5, path[-1][1]+3.5))), [at(a) for a in w], f'taped copper strap from the coil to the ring bus {nm}', 'cut', coat=(.085, .036, .024))
        add(f'lead_lug_{k}', 'copper', (lambda r_=r_, s_=s_: group([_one(cube(s_-14.4, s_-5.1, -34, 34, r_-19, r_+19)-[kit.rod((s_-20, z, r_), (s_, z, r_), 6.4) for z in (-23, 23)])]+[lbolt(12, 34).moved(Location((s_-14.4, z, r_), (0, -90, 0))) for z in (-23, 23)]+[_all(washer(12), nut(12).moved(Location((0, 0, 2.1)))).moved(Location((s_+5.1, z, r_), (0, 90, 0))) for z in (-23, 23)])), [at(a) for a in w], 'lug and two M12 bolts between strap and ring bus')
        def bus(r_=r_, s_=s_, w=w, k=k):
            o = []; a0, a1 = TBOX+BGAP+.7*(k >= 6), TBOX+360-BGAP-.7*(k >= 6)
            b = sec(rect(s_-5, s_+5, r_-20, r_+20), a0-1.2*(k < 6), a1+1.2*(k < 6)); b = b-[_ext(_face(_poly([(s_-20, y, x) for x, y in lhole(None, r_, z, 6.7)])), (40, 0, 0)).moved(at(a)) for a in w for z in (-23, 23)]
            if k < 6: e = r_*math.tan(rad(4.66)); b = b-[tap(10, -20, 20, 8, .505).moved(at(TBOX, s_, r_, q*(e+25))*AFT) for q in (-1, 1)]          # bolts of the bars in the terminal box
            return b
        def sleeve(r_=r_, s_=s_, w=w, k_=k):
            t = sec(rect(s_-8, s_+8, r_-23, r_+23), TBOX+BGAP+.75*(k_ >= 6), TBOX+360-BGAP-.75*(k_ >= 6), hole=rect(s_-5.1, s_+5.1, r_-20.1, r_+20.1)[::1]); return t-[cube(s_-30, s_+30, -36, 36, r_-19.9, r_+19.9).moved(at(a)) for a in w]
        add(f'ring_bus_{k}', 'copper', bus, None, f'ring bus {nm}, bare copper 40 x 10 mm; open at the terminal box', 'cut')
        add(f'ring_bus_tape_{k}', 'coil_tape_mica', sleeve, None, f'tape on ring bus {nm}', 'cut', coat=[(.16, .022, .016), (.20, .11, .012), (.02, .045, .10)][k % 3] if k < 6 else (.05, .055, .06))
    # combs that carry the eight rings
    SUP = [q for q in [7.5*k for k in range(48)] if not inbox(q)]; SUPL = [at(a) for a in SUP]
    def comb():
        # behind each bar the comb steps back 6.6 mm for the ear of its keeper, so that the screws stand beside the bar in the body of the comb and never go through copper
        p = [(D1+14, 4380), (BUS_S[0]+14, 4380), (BUS_S[0]+9, BUS_R[0]+23.3), (BUS_S[0]-8.3, BUS_R[0]+23.3)]
        for k, (r_, s_) in enumerate(zip(BUS_R, BUS_S)): p += ([(s_-15, r_+1.8), (s_-8.3, r_+1.8)] if k else [])+[(s_-8.3, r_-23.3), (s_+9, r_-23.3)]
        p += [(BUS_S[-1]+9, 3962), (D1+14, 3962)]; q = []
        for a in p:
            if not q or math.dist(a, q[-1]) > .3: q.append(a)
        return _one(sr(q, 34)-[tap(6, -30, 9, 8, .505).moved(l) for l in KS])
    KS = [Location((s_+9, y, r_-34.5), (0, 90, 0)) for r_, s_ in zip(BUS_R, BUS_S) for y in (-9.5, 9.5)]
    csk = lambda g=0., L=24: turned([(3+g, -L), (3+g, -3-g), (6+g, 0), (6+g, .01+g)])                  # M6 with a sunk head; g: play of its hole in the keeper
    add('bus_comb', 'winding_epoxy', comb, SUPL, 'stepped comb of glass-epoxy that carries the eight ring buses', 'cut', coat=(.62, .5, .2))
    keeper = lambda: _one(sr([(9.1, 23), (22, 23), (22, -23.2), (15.6, -23.2), (15.6, -46), (9.1, -46)], 34)-[csk(.2).moved(Location((15.55, y, -34.5), (0, 90, 0))) for y in (-9.5, 9.5)])
    KP = [l*Location((s_, 0, r_)) for l in SUPL for r_, s_ in zip(BUS_R, BUS_S)]
    add('bus_comb_keeper', 'winding_epoxy', keeper, KP, 'keeper over a bar in the comb; its ear is screwed to the comb beside the bar, under the next one', coat=(.50, .16, .08))
    add('bus_keeper_screw', 'stainless', lambda: _one(csk()-kit._hex(4, 2.6, -2.2)), [l*Location((15.55, y, -34.5), (0, 90, 0)) for l in KP for y in (-9.5, 9.5)], 'M6 screws with sunk heads that hold a keeper, two each')
    add('bus_foot', 'steel_painted', lambda: _one(cube(D1, D1+14, -60, 60, 3940, 4402)-[kit.rod((D1-9, y, r), (D1+40, y, r), 7) for y in (-45, 45) for r in (3975, 4100, 4240, 4370)]), SUPL, 'steel foot of a comb on the stator disc', 'cut')
    add('bus_foot_bolt', 'zinc_flake', lambda: lbolt(12, 26), [l*Location((D1+14, y, r))*AFT for l in SUPL for y in (-45, 45) for r in (3975, 4100, 4240, 4370)], 'M12 bolts of the feet')
    CB = [tap(8, 4530, 4610, 8, .505).moved(Location((x, y, 0))) for x in (6714, 6738) for y in (-25, 25)]
    CL = [a for a in [.75+1.5*k for k in range(NS)] if min(abs(a % 15-q) for q in (2.25, 3.75)) > .1]
    add('lead_cleat', 'winding_epoxy', lambda: group([_one(_one(cube(6700, 6752, -34, 34, 4540.3, 4579)-cube(6699, 6753, -14.6, 14.6, 4578, 4580))-CB), _one(cube(6700, 6752, -34, 34, 4587.2, 4594)-CB)]+[lbolt(8, 40).moved(Location((x, y, 4594))) for x in (6714, 6738) for y in (-25, 25)]), [at(a) for a in CL], 'cleat on the rim of the disc that holds each strap', 'cut', coat=(.62, .5, .2))
    # ---------------------------------------------------------------- water: hairpins in the yoke, headers, hoses, ring mains
    TB = 4560.
    def hairpin():
        c = lambda a, s, r=TB: (s, r*math.sin(rad(a)), r*math.cos(rad(a)))
        return ptube([c(.75, A1+64, 4545), c(.75, A1+50), c(.75, A0-62), c(2.25, A0-62), c(2.25, A1+48), c(2.25, A1+64, 4584)], 18, 26, 1.5, 12)
    HP = [at(15*k+3*j) for k in range(24) for j in range(5)]; HP = [at(-3)]+[l for i, l in enumerate(HP) if i != 23*5+4]
    add('water_hairpin', 'stainless', hairpin, HP, 'cooling tube 18 x 1.5, there and back through the yoke, expanded into the packets', 'cut')
    def header(r):
        d = 24; return group([tor(A1+66, r, d, .4, 14.6, 2.)]+[kit.cyl(d/2+.8, 5, -2.5).moved(at(a, A1+66, r)*Location((0, 0, 0), (90, 0, 0))) for a in (.35, 14.65)])
    add('water_header_cold', 'stainless', lambda: header(4541), SEG, 'cold header of a segment, five tubes in parallel', 'cut')
    add('water_header_warm', 'stainless', lambda: header(4589), SEG, 'warm header', 'cut') 
    CP = [at(15*k+TUBE) for k in range(24)]
    def tails():
        o = []
        for y, r in ((-32, 4541), (32, 4589)): o += [kit.pipe([(A1+76, y, r), (A1+92, y, r), (A1+112, y, 4557), (6800, y, 4557), (6860, y, 4525), (6996, y, 4525)], 18, 30, 1.5)]+[kit._one(kit._hexc(34, 22, 0, True)-kit.cyl(9.05, 60, -9)).moved(Location((6970, y, 4525))*AFT), kit._one(kit._hexc(30, 14, 0, True)-kit.cyl(9.05, 60, -9)).moved(Location((6948, y, 4525))*AFT)]
        return group(o)
    add('water_tail', 'stainless', tails, CP, 'pipes from the headers past the rim of the disc, with their unions')
    WE = []; BE = []
    def hpath(v):
        q = random.Random(v); j = lambda a=9: q.uniform(-a, a); o = []
        for y, rm in ((-32, RC), (32, RW)):
            d = .7071; e = (SM+190*d, rm+190*d); y2 = y*1.35; o.append([(6998, y, 4525), (7114, y+j(4), 4524), (7112+j(5), y2+j(14), 4330+j(30)), (7106+j(6), y2+j(20), (e[1]+4200)/2+j(40)), (e[0]+100*d, y2, e[1]+100*d), (e[0], y2, e[1])])
        return o
    for v in range(3):
        w = [l for i, l in enumerate(CP) if (i*7+i//5) % 3 == v and i != 7]; add(f'water_hose_{v}', 'hose_black', (lambda v=v: group([tubehose(inset(p, 30), 30, 85) for p in hpath(v)])), w, 'two hoses to a segment, cold and warm'); WE += ends(hpath(v), w)
    def hside():                                                # beside the terminal box the two hoses make room for the lowest generator cable
        o = []
        for y, rm in ((-32, RC), (32, RW)): d = .7071; e = (SM+190*d, rm+190*d); y2 = y*1.35; o.append([(6998, y, 4525), (7114, y, 4524), (7112, y+128, 4400), (7100, y+134, 4120), (e[0]+100*d, y2, e[1]+100*d), (e[0], y2, e[1])])
        return o
    add('water_hose_side', 'hose_black', lambda: group([tubehose(inset(p, 30), 30, 85) for p in hside()]), [CP[7]], 'two hoses led round the generator cables'); add('water_hose_end', 'stainless', HE(30), WE+ends(hside(), [CP[7]]), 'pressed sleeves and nuts of the water hoses')
    def main(r):
        b = 8 if r == RC else 38; e = math.degrees(57.2/r); return group([tor(SM, r, 114.3, a+e, a+60-e, 3.) for a in range(b, b+360, 60)])
    add('water_main_cold', 'stainless', lambda: main(RC), None, 'cold ring main DN100, six arcs', 'cut'); add('water_main_warm', 'stainless', lambda: main(RW), None, 'warm ring main DN100', 'cut')
    def fl():
        s, pl, b = kit.flange(114.3); return group([s.moved(Location((0, -1.2, 0), (90, 0, 0))), s.moved(Location((0, 1.2, 0), (-90, 0, 0))), kit.tube(73, 57, 2.2, -1.1).moved(Location((0, 0, 0), (90, 0, 0)))]+[bolt(b, 62).moved(Location((0, 1.2, 0), (-90, 0, 0))*l) for l in pl]+[nut(b).moved(Location((0, -1.2, 0), (90, 0, 0))*Location((l.position.X, l.position.Y, l.position.Z))) for l in pl])
    add('water_main_joint', 'stainless', fl, [at(a, SM, RC) for a in range(8, 368, 60)]+[at(a, SM, RW) for a in range(38, 398, 60)], 'flanged joint in the ring mains, eight bolts')
    def nozzle(rm, y):
        d = 26.9; k = Location((SM, y*1.35, rm), (0, 45, 0)); v = kit.valve(27); L = kit.valve_length(27); return group([_one(kit.cyl(d/2, 48, 50)-kit.cyl(d/2-2.3, 90, 20)).moved(k), *[x.moved(k*Location((0, 0, 98+L/2), (0, 90, 0))) for x in v.solids()]])
    add('segment_valve_cold', 'brass', lambda: nozzle(RC, -32), CP, 'branch and ball valve of a segment, cold side', coat=(.62, .60, .55)); add('segment_valve_warm', 'brass', lambda: nozzle(RW, 32), CP, 'branch and ball valve, warm side', coat=(.62, .60, .55))
    MS = [15*k+10.5 for k in range(24)]
    def msad():
        o = []
        for r in (RC, RW): o += [_one(cube(D1, SM-1, -22, 22, r-76, r+76)-kit.rod((SM, -50, r), (SM, 50, r), 57.4)-[tap(12, SM-28, SM+9).moved(Location((0, 0, r+z))*AFT) for z in (-66, 66)]), _one(cube(SM+1, SM+72, -22, 22, r-76, r+76)-kit.rod((SM, -50, r), (SM, 50, r), 57.4)-[tap(12, SM-9, SM+90, 8, .55).moved(Location((0, 0, r+z))*AFT) for z in (-66, 66)])]+[bolt(12, 96).moved(Location((SM+72, 0, r+z), (0, 90, 0))) for z in (-66, 66)]
        return group(o)
    add('water_main_clamp', 'plastic_black', msad, [at(a) for a in MS], 'two-part block clamps of the ring mains', 'cut')
    PR, PA = math.hypot(1900, 3300), math.degrees(math.atan2(1900, 3300))
    def port(warm):
        r, a = PR, 0.; s, pl, b = kit.flange(114.3); t = 7110-kit._flange_dims(114.3)[4]-.22*114.3-8; ro = 57.15; pi = lambda s0, s1, q: _one(kit.rod((s0, 0, q), (s1, 0, q), ro)-kit.rod((s0-9, 0, q), (s1+9, 0, q), ro-3))
        o = [s.moved(at(a, 7110, r)*FWD)]
        if not warm: o += [pi(SM+58, t, r).moved(at(a))]
        else: o += [kit.rev([(0, 3535), (30, 3538), (50, 3550), (ro, 3570), (ro, 3870), (50, 3890), (30, 3902), (0, 3905)]).moved(at(a, SM+58+ro+4)), pi(SM+58, SM+66, RW).moved(at(a)), pi(SM+58+2*ro+2, t, r).moved(at(a))]
        return group(o)
    add('water_port', 'stainless', lambda: port(0), [at(180-PA), at(180+PA)], 'two ports DN100 below, cold water from the cooling system', 'cut')
    add('water_port_warm', 'stainless', lambda: port(1), [at(PA), at(-PA)], 'two ports DN100 above, warm water to the cooling system', 'cut')
    # ---------------------------------------------------------------- frame
    No = TO if HD else P.nose_od/2; fr = YI-45
    MH = [30*k for k in range(12)]; RIB = [15+30*k for k in range(12)]
    FEED = ((-17.5, 3440), (-42.5, 3360))
    def disc():
        ci = lambda q: Wire([Edge.make_circle(q, Plane(origin=(D0, 0, 0), z_dir=(1, 0, 0)))]).wrapped
        ho = lambda q, a, r, n: _poly([(D0, r*math.sin(rad(a))+q/math.cos(math.pi/n)*math.cos(2*math.pi*(i+.5)/n), r*math.cos(rad(a))+q/math.cos(math.pi/n)*math.sin(2*math.pi*(i+.5)/n)) for i in range(n)])
        hs = [(520, a, 2900, 48) for a in MH]+[(31, a, r, 16) for a, r in FEED]+([] if HD else [(31, 5*i, 1290, 14) for i in range(72)]+[(10.4, 30*i+7.5, 1430, 12) for i in range(12)])
        ls = lambda x: [_poly([(x, y*math.cos(rad(a))+r*math.sin(rad(a)), r*math.cos(rad(a))-y*math.sin(rad(a))) for y, r in ((y0-.2, LS[0]), (y1+.2, LS[0]), (y1+.2, LS[1]), (y0-.2, LS[1]))]) for a in LOCK for y0, y1 in LW]          # slots for the ribs of the rotor lock
        s = _ext(_face(ci(YI+20), ci(No), *[ho(*h) for h in hs], *ls(D0)), (D1-D0, 0, 0)); o = [f for f in s.faces() if abs(f.center().X-D1) > .01 or abs(f.normal_at(f.center()).X) < .5]
        # seven hundred blind holes: cutting them one by one takes minutes, so the rear face is drawn with them and their walls and bottoms are sewn on
        P8 = []
        for c in taps(): b = c.bounding_box().min.X; v = [q.center() for q in c.vertices() if abs(q.center().X-b) < .01]; y, z = sum(q.Y for q in v)/len(v), sum(q.Z for q in v)/len(v); P8.append((b, sorted([(q.Y, q.Z) for q in v], key=lambda w: math.atan2(w[1]-z, w[0]-y))))
        mv = Location((D1-D0, 0, 0)); w = lambda q: Wire(q).moved(mv).wrapped; pl = lambda x, q: _poly([(x, *a) for a in q])
        from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid; from OCP.TopoDS import TopoDS; sew = BRepBuilderAPI_Sewing(.01)
        for f in [f.wrapped for f in o]+[_face(w(ci(YI+20)), w(ci(No)), *[w(ho(*h)) for h in hs], *ls(D1), *[pl(D1, q) for _, q in P8])]+[_face(pl(b, q)) for b, q in P8]+[_face(_poly([(b, *u), (b, *v), (D1, *v), (D1, *u)])) for b, q in P8 for u, v in zip(q, q[1:]+q[:1])]: sew.Add(f)
        sew.Perform(); s = Solid(BRepBuilderAPI_MakeSolid(getattr(TopoDS, 'Shell_s', getattr(TopoDS, 'Shell', None))(sew.SewedShape())).Solid()); return s if s.volume > 0 else Solid(_so(s.wrapped.Reversed()))
    def taps():
        """tapped holes in the rear face of the disc for everything that is bolted to it"""
        o = [tap(24, -50, 3).moved(face(a, LUG)*Location((x, y, 0))) for a in (45, 135, 225, 315) for x in (-105, 105) for y in (-38, 38)]; put = lambda d, deep, A, Y, R: o.extend([tap(d, -deep, 3).moved(at(a, D1, r, y)*AFT) for a in A for y in Y for r in R])
        put(20, 50, CAL, (-153, 153), (4425, 4500)); put(12, 17, (133.5,), (-82, 82), (4462, 4510)); put(12, 19, ARM, (-60, 60), (4462, 4508)); put(10, 17, BCF, (-45, 45), (4430, 4485)); put(12, 15, SUP, (-45, 45), (3975, 4100, 4240, 4370)); put(8, 14, [12*k+4 for k in range(30)], (0,), (2122, 2252)); return o
    add('stator_disc', 'steel_painted', disc, None, 'the 80 mm disc of the stator spider with twelve man-holes', 'cut')
    def drum():
        s = sec(rect(A0-20, D0, fr, YI-2), 0, 15)
        return _one(s-[cube(x-60, x+60, -90, 90, 4400, 4600).moved(at(7.5)) for x in WXS]-[kit.cyl(8.8, 100, 4450, x, 0).moved(at(a)) for a in (3.75, 11.25) for x in KX]-[tap(8, 4460, 4500).moved(at(7.5, x-50, 0, y)) for x in WXS for y in (-80, 80)])
    add('stator_drum', 'steel_painted', drum, SEG, 'drum that carries the segments, welded from 24 plates and turned, with windows for the air', 'cut')
    add('stator_hub_tube', 'steel_painted', lambda: sec(rect(S['mb2'], HD['disc'][0] if HD else D0, TI, TO))-[tap(12, -5, 33).moved(Location((0, 0, 0), (a, 0, 0))*Location((S['mb2'], TAPR, z))*AFT) for a in (120, 150, 210, 240, 300, 330) for z in (-20, 20)], None, 'inner tube of the spider; tapped holes in its front edge hold the brackets of the earthing brushes', 'cut')
    add('stator_rib', 'steel_painted', lambda: group([sr([(S['mb2'], TO), (D0-15, TO), (D0, TO+15), (D0, fr-15), (D0-15, fr), (A0+500, fr), (A0+500, fr-90), (S['mb2']-260, fr-520), (S['mb2'], fr-900)], 30)]), [at(a) for a in RIB[-1:]+RIB[:-1]], 'twelve ribs, with a gusset forward along the drum; corners cut free for the ring welds')
    def ribfl(): 
        p = [(A0+500, fr-90), (S['mb2']-260, fr-520), (S['mb2'], fr-900), (S['mb2'], TO)]; q = [(A0+500, fr-90-22), (S['mb2']-260-14, fr-520-17), (S['mb2']-20, fr-900-4), (S['mb2']-20, TO)]; return _one(sr(p+q[::-1], 160)-tap(6, -40, 40).moved(Location((S['mb2']-10, 0, 3530.5))*AFT))
    add('stator_rib_flange', 'steel_painted', ribfl, [at(a) for a in RIB[-1:]+RIB[:-1]], 'flange on the free edge of each rib')
    add('drum_hoop', 'steel_painted', lambda: group([sec([(x, fr), (x+16, fr), (x+16, fr-90), (x+50, fr-90), (x+50, fr-106), (x-34, fr-106), (x-34, fr-90), (x, fr-90)])-[tap(8, -3, 18).moved(at(15*k+a, x-34, 4376.8)*AFT) for k in range(24) for a in AGS] for x in (A0-16,)]+[sec([(x, fr), (x+16, fr), (x+16, fr-90), (x+50, fr-90), (x+50, fr-106), (x-34, fr-106), (x-34, fr-90), (x, fr-90)], a+.24, a+29.76) for x in (A0+445, A0+865) for a in RIB]), None, 'three hoops inside the drum keep it round', 'cut')
    add('frame_weld', 'steel_painted', lambda: group([sec([(D0, r), (D0-13, r), (D0, r+d*13)]) for r, d in ((TO, 1), *(() if HD else ((TI, -1),)), (fr, -1), (YI-2, 1))]+([sec([(D1, TO), (D1+13, TO), (D1, TO+13)]), sec([(HD['disc'][0], TI), (HD['disc'][0]-13, TI), (HD['disc'][0], TI-13)])] if HD else [])+[sec([(D1, YI+20-0), (D1, YI+8), (D1+1, YI+19)])]), None, 'fillet welds between drum, tube and disc', 'cut', coat=(.62, .64, .63))
    if HD:                                                      # the foot of the spider on the ring of the nose: a disc behind the tube, bolts from the front with nuts behind the ring
        E0, E1, EB, (en, ed, er) = HD['disc']; R1 = HD['cone']['seat'][1]
        add('stator_foot', 'steel_machined', lambda: _one(sec(rect(E0+.05, E1, EB, TO+20))-[kit.rod((E0-9, er*math.sin(rad(a)), er*math.cos(rad(a))), (E1+9, er*math.sin(rad(a)), er*math.cos(rad(a))), ed/2+.05) for a in [360/en*i for i in range(en)]]-[kit.rod((E0-9, 1630*math.sin(rad(a)), 1630*math.cos(rad(a))), (E1+9, 1630*math.sin(rad(a)), 1630*math.cos(rad(a))), 10.4) for a in [30*i+7.5 for i in range(12)]]), None, 'ring behind the inner tube, 80 mm: with it the stator stands on the nose', 'cut')
        add('flange_bolt', 'steel_bolt', lambda: group([bolt(ed, round(R1-E0+72)).moved(Location((-.17*ed, 0, 0))*FWD), washer(ed).moved(FWD)]), [at(360/en*i, E0, er) for i in range(en)], f'fitted M{ed} bolts, stator to the ring of the nose')
        add('flange_nut', 'steel_bolt', lambda: group([washer(ed).moved(AFT), nut(ed).moved(Location((.17*ed+.1, 0, 0))*AFT)]), [at(360/en*i, R1, er) for i in range(en)], 'their nuts behind the ring of the nose')
        add('jacking_screw', 'steel_bolt', lambda: group([bolt(24, 98).moved(Location((-19.3, 0, 0))*FWD), nut(24).moved(FWD)]), [at(30*i+7.5, E0, 1630) for i in range(12)], 'screws in tapped holes of the ring that push it off its seat on the nose, with lock nut')
    else:
        add('flange_bolt', 'steel_bolt', lambda: group([bolt(56, 190).moved(Location((-9.2, 0, 0))*FWD), washer(56).moved(FWD)]), [at(5*i, D0, 1290) for i in range(72)], 'M56 bolts, stator disc to nose flange')
        add('jacking_screw', 'steel_bolt', lambda: group([bolt(24, 100).moved(Location((-19.3, 0, 0))*FWD), nut(24).moved(FWD)]), [at(30*i+7.5, D0, 1430) for i in range(12)], 'screws in tapped holes of the disc that push it off its seat on the nose, with lock nut')
    LID = [a for a in MH if a not in (0, 90, 210)]
    add('manhole_ring', 'steel_painted', lambda: _one(kit.tube(575, 521, 14)-[tap(16, -20, 40).moved(l) for l in kit.bolt_circle(550, 24)]), [at(a, D1, 2900)*AFT for a in MH], 'welded ring round each man-hole', 'cut')
    def lid():
        c = lambda q, z: Wire([Edge.make_circle(q, Plane(origin=(0, 0, z)))]).wrapped; sl = [_poly([(x+a, y+b, 14.2) for a, b in ((-70, -9), (70, -9), (77, 0), (70, 9), (-70, 9), (-77, 0))]) for x in (-190, 0, 190) for y in (-260, -220, -180, 180, 220, 260)]
        p = _ext(_face(c(572, 14.2), *sl, *[_poly([(x, y, 14.2) for x, y in lhole(None, l.position.X, l.position.Y, 9, 10)]) for l in kit.bolt_circle(550, 24)]), (0, 0, 6)); return group([p, kit.tube(498, 488, 12, 20.3), *[cube(-468, 468, y-5, y+5, 20.3, 32) for y in (-130, 130)]])
    add('manhole_lid', 'steel_painted', lid, [at(a, D1, 2900)*AFT for a in LID], 'lid with air slots, stiffened by a ring and two flats', 'cut')
    add('manhole_bolt', 'zinc_flake', lambda: lbolt(16, 19.5), [at(a, D1, 2900)*AFT*l*Location((0, 0, 20), (0, 0, rnd.uniform(0, 60))) for a in LID for l in kit.bolt_circle(550, 24)], 'M16 bolts of the lids, in the tapped ring')
    add('manhole_handle', 'galvanised', lambda: kit.handle(220), [at(a, D1, 2900)*AFT*Location((0, y, 20.3)) for a in LID for y in (-380, 380)], 'two handles on every lid', 'cut')
    # ---------------------------------------------------------------- brakes
    CA = [at(a) for a in CAL]; bm = (B0+B1)/2
    COV = [(y, z) for y in (-146, -50, 50, 146) for z in (4764, 4856)]
    def body():
        s = sr([(6666, 4600), (B1+128, 4600), (B1+128, 4905), (B1+116, 4940), (B1+24, 4940), (B1+24, 4626), (B0-24, 4626), (B0-24, 4950), (6674, 4950), (6666, 4930)], 320); c = []
        for y in (-100, 0, 100): c += [kit.rod((B1+20, y, 4810), (B1+140, y, 4810), 44)]
        return _one(s-c-[tap(8, 110, 135).moved(Location((B1, y, z))*AFT) for y, z in COV]-[tap(10, 146, 170).moved(Location((x, 0, r), (-90*e, 0, 0))) for e in (-1, 1) for x in (B1+46, 6688) for r in (4720, 4870)])
    add('caliper_body', 'steel_yellow', body, CA, 'caliper in one casting that reaches over the inner edge of the brake disc')
    add('caliper_cheek', 'steel_yellow', lambda: group([_one(sr([(D1, 4404.5), (D1+30, 4404.5), (B1+128, 4560), (B1+128, 4599.8), (D1+6, 4599.8), (D1+6, 4541), (D1, 4539)], 26, y)) for y in (-120, 120)]+[_one(cube(D1, D1+10, y-52 if y < 0 else y+13, y-13 if y < 0 else y+52, 4404.5, 4536)-[kit.rod((D1-9, y+(-33 if y < 0 else 33), z), (D1+99, y+(-33 if y < 0 else 33), z), 10.8) for z in (4425, 4500)]) for y in (-120, 120)]), CA, 'two cheeks weld the caliper to its foot; the coil straps pass between them')
    add('caliper_foot_bolt', 'steel_bolt', lambda: group([_all(bolt(20, 60).moved(Location((0, 0, 3.4))), washer(20)).moved(Location((D1+10, y, z))*AFT) for y in (-153, 153) for z in (4425, 4500)]), CA, 'M20 bolts of the caliper feet')
    add('caliper_piston', 'steel_ground', lambda: group([kit.rev([(0, 0), (40, 0), (43.6, 4), (43.6, 60), (30, 60), (30, 14), (0, 14)]).moved(Location((B1+23.2, y, 4810))*AFT) for y in (-100, 0, 100)]), CA, 'three pistons a caliper')
    add('caliper_cover', 'steel_machined', lambda: group([_one(cube(B1+128.05, B1+146, -158, 158, 4752, 4868)-[tap(8, 120, 150, 8, .55).moved(Location((B1, y, z))*AFT) for y, z in COV])]+[lbolt(8, 30).moved(Location((B1+146, y, z))*AFT) for y, z in COV]), CA, 'one cover over the three cylinders with its screws')
    def pad(f): x = B0-2 if f < 0 else B1+2; return x
    add('brake_pad', 'paint_dark', lambda: group([_one(cube(B0-15, B0-2, -145, 145, 4660, 4930)-cube(B0-10, B0, -2, 2, 4600, 4999)), _one(cube(B1+2, B1+14.5, -145, 145, 4660, 4930)-cube(B1, B1+10, -2, 2, 4600, 4999))]), CA, 'brake lining, front and rear', coat=(.12, .09, .07))
    add('brake_pad_plate', 'steel_bare', lambda: group([cube(B0-23, B0-15.1, -150, 150, 4650, 4940), cube(B1+14.6, B1+23, -150, 150, 4650, 4940)]), CA, 'steel backs of the linings')
    add('pad_keeper', 'steel_machined', lambda: group([_one(cube(x0, x1, *sorted((e*160.2, e*166)), 4690, 4900)-[tap(10, 150, 180, 8, .55).moved(Location((x, 0, r), (-90*e, 0, 0))) for r in (4720, 4870)]) for e in (-1, 1) for x0, x1, x in ((B1+15, B1+66, B1+46), (6672, B0-15.2, 6688))]+[bolt(10, 18).moved(Location((x, e*166, r), (-90*e, 0, 0))) for e in (-1, 1) for x in (B1+46, 6688) for r in (4720, 4870)]), CA, 'keeper plates that stop the linings from walking out')
    add('wear_sensor', 'plastic_black', lambda: group([kit.cyl(8, 40).moved(Location((B1+60, 120, 4941))), _one(kit._hexc(24, 9)-kit.cyl(8.03, 30, -9)).moved(Location((B1+60, 120, 4950))), cable([(B1+60, 120, 4981.1), (B1+60, 120, 5000), (B1+110, 128, 5004), (B1+172, 134, 4900), (B1+190, 138, 4620), (BRS+28, 139, 4470), (BRS+8, 139, LOOMR)], 6)]), CA, 'wear sensor of the lining with its cable')
    def cpath(v):
        q = random.Random(v); j = lambda a=8: q.uniform(-a, a); x = B1+146
        return [[(BRS+10, 72, 4495), (BRS+66, 74+j(), 4500), (BRS+96+j(), 80+j(9), 4640+j(20)), (BRS+92+j(), 54+j(), 4888), (B1+128.1, 50, 4888)], [(BRS+10, -72, 4470), (BRS+60, -74+j(), 4478), (BRS+84+j(), -78+j(9), 4620+j(20)), (BRS+84+j(), -52+j(), 4888), (B1+128.1, -50, 4888)]]
    for v in range(3):
        w = [l for i, l in enumerate(CA) if i % 3 == v]; add(f'caliper_hose_{v}', 'hose_black', (lambda v=v: group([tubehose(inset(p, 16), 16, 50) for p in cpath(v)])), w, 'pressure and return hose of a caliper')
        BE += ends(cpath(v), w)
    add('brake_hose_end', 'stainless', HE(16), BE, 'pressed ends of the brake hoses')
    add('bleed_screw', 'brass', lambda: kit.grease_nipple(), [l*Location((B1+70+40*i, y, 4940)) for l in CA for i, y in ((0, -60), (1, 60))], 'bleed screws on top of each caliper')
    add('brake_line', 'stainless', lambda: group([tor(BRS, r, 16, 134, 134+358.6, 2.) for r in BRK]), None, 'four hydraulic lines round the back: pressure and return for brakes and lock', 'cut')
    BC = [a for a in [4.5+7.5*k for k in range(48)] if ncal(a, 2.2) and abs(ang(a-133.5)) > 2 and min(abs(ang(a-q)) for q in ARM) > 1.2 and abs(ang(a-TBOX)) > 6.9]+[96.4, 111]          # none in front of the terminal box, one on each side of it
    for q in ARM: BC = [a if abs(ang(a-q)) >= 1.9 else q+math.copysign(3, ang(a-q)) for a in BC]          # the feet of posts and arms stand side by side
    PAD = [15, 195, 75, 255, *[a-1.4 for a in LOCK]]                          # here a clamp stands on the thick foot of a mount or of a lock housing, on a flat pad instead of a post
    for q in PAD: i = min(range(len(BC)), key=lambda i: abs(ang(BC[i]-q))); BC[i] = q
    BCF = [a for a in BC if a not in PAD]
    def bclamp():
        lo = cube(BRS-22, BRS-.5, -15, 15, 4378, 4511); hi = cube(BRS+.5, BRS+16, -15, 15, 4378, 4511); h = [kit.rod((BRS, -50, r), (BRS, 50, r), 8.1) for r in BRK+[LOOMR]]
        q = lambda k: [tap(6, -40, 40, 8, k).moved(Location((BRS, 0, r))*AFT) for r in (4407.5, 4482.5)]; return group([_one(lo-h-q(.43)), _one(hi-h-q(.55)), _one(cube(BRS+16.1, BRS+19, -15, 15, 4378, 4511)-q(.55))]+[lbolt(6, 38).moved(Location((BRS+19, 0, r))*AFT) for r in (4407.5, 4482.5)])
    add('line_clamp', 'plastic_grey', bclamp, [at(a) for a in BC], 'stacked block clamps of the hydraulic lines', 'cut')
    add('line_post', 'galvanised', lambda: group([kit.channel(BRS-22-D1-6, 80, 40, 5).moved(Location((D1+6, -20, 4457), (0, 0, 0))), _one(cube(D1, D1+6, -60, 60, 4410, 4505)-[tap(10, -9, 15, 8, .55).moved(Location((D1, y, z))*AFT) for y in (-45, 45) for z in (4430, 4485)])]+[lbolt(10, 20).moved(Location((D1+6, y, z))*AFT) for y in (-45, 45) for z in (4430, 4485)]), [at(a) for a in BCF], 'posts that carry the clamps')
    HF = 190.                                                       # height of the thick feet over the rear face of the stator disc
    PB = [(y, r) for y in (-24, 24) for r in (4432.5, 4482.5)]; padtap = lambda a: [tap(8, -16, 3).moved(at(a, D1+HF, r, y)*AFT) for y, r in PB]
    add('line_pad', 'galvanised', lambda: group([_one(cube(D1+HF+.1, BRS-22.1, -36, 36, 4412, 4505)-[tap(8, -9, 30, 8, .55).moved(Location((D1+HF, y, r))*AFT) for y, r in PB])]+[bolt(8, 20, 'button').moved(Location((BRS-22.1, y, r))*AFT) for y, r in PB]), [at(a) for a in PAD], 'flat pad that carries a clamp on a thick foot', 'cut', held_by='four M8 into the foot')
    # ---------------------------------------------------------------- rotor lock
    # the straps of the coils run down between rotor and disc every 1.5 degrees, through the thick feet too: there each has a slot with a sleeve
    slots = lambda A: [cube(6780.5, 6803.5, -22, 22, 4395, 4560).moved(at(a)) for a in A]; SLL, SLM = (.75, 2.25, -.75, -2.25, -3.75, -5.25), (.75, 2.25, -.75, -2.25)
    add('lead_sleeve', 'winding_epoxy', lambda: _one(cube(6780.7, 6803.3, -21.8, 21.8, 4405.5, 4527.5)-cube(6788.3, 6795.7, -14.2, 14.2, 4400, 4530)), [at(m+a) for m in LOCK for a in SLL]+[at(m+a) for m in MNT for a in SLM], 'sleeve of glass and epoxy round a taped strap where it passes through a steel foot', held_by='glued in', coat=(.62, .5, .2))
    LA = [at(a) for a in LOCK]; RL = RLK; LBO = [(y, z) for y in (-134, -104, 104, 134) for z in (-55, 55)]
    add('sensor_ring_aft', 'plastic_black', lambda: tor(BRS, LOOMR, 16, 112, 454), None, 'conduit of the brake and speed sensors, in the same clamps', 'cut', coat=(.02, .02, .022))
    add('lock_pin', 'steel_ground', lambda: kit.rev([(0, 0), (64, 0), (80, 26), (80, 354), (0, 354)]).moved(Location((B1+14, 0, RL))*AFT), LA, 'pin 160 mm of nickel steel 30CrNiMo8 that goes into a bushed bore of the brake disc before anyone enters the hub')
    # both pins shall carry the same: what counts is that the two bores stand as exactly opposite as two holes of the disc. So each bushing sits in a sleeve, both 1 mm out of centre: turned against each other they bring the bore to the pin when both pins stand in the disc, then dowels, drilled half into the one and half into the other, keep them from turning (no welding: hardened steel cracks)
    ecc = lambda r, x0, x1: kit.rod((B1+x0, 1, RL), (B1+x1, 1, RL), r)
    dow = lambda r: [kit.rod((B1+206, y, RL), (B1+237.9, y, RL), r) for y in (89, -96.1)]
    add('lock_bushing', 'steel_ground', lambda: _one(ecc(88, 20, 238)-kit.rod((B1, 0, RL), (B1+300, 0, RL), 80.3)-_one(kit.rev([(0, -1), (80.8, -1), (80.3, 30), (0, 30)]).moved(Location((B1+20, 0, RL))*AFT))-dow(4.05)), LA, 'hardened bushing of the pin, 218 mm long, its mouth 0.5 mm wider so that the edge does not cut, turned to the pin when it is fitted', held_by='a dowel after setting; the flange of the lock cylinder keeps it from sliding')
    add('lock_sleeve', 'steel_machined', lambda: _one(kit.rod((B1+20, 0, RL), (B1+238, 0, RL), 96)-ecc(88.1, 0, 300)-dow(4.05)), LA, 'sleeve round the bushing, bored 1 mm out of centre: with it the four pins are set to carry alike', held_by='a dowel after setting; the flange of the lock cylinder keeps it from sliding')
    add('lock_dowel', 'steel_bolt', lambda: group(dow(4)), LA, 'two dowels that keep bushing and sleeve from turning once they are set', held_by='shut in under the flange of the lock cylinder')
    # the side plates of the housing go on through two slots of the stator disc and stand on in front of it as ribs, welded to disc and drum: what twisted the foot alone is now a pair of forces along the radius in two plates 470 mm apart
    PUMPB = [Location((PX_+y, LW[0][0], z), (90, 0, 0)) for y in (-70, 70) for z in (4600, 4900)]
    def lockbody():
        """two pins alone hold the rotor with one or two blades mounted (turning tool changes its grip): up to 3.8 MN on one of them at r 5044, carried down to the free strip of the disc between r 4405 and 4528 and by the side plates through the disc (lock_rib)"""
        q = B1+20; e = B1+238; h0 = LW[0][0]; i0, i1 = LW[0][1]+LD+.2, LW[1][0]-LD-.2; y2 = LW[1][1]; tops = (5126, 4899.8); taps = [tap(16, 200, 245).moved(Location((B1, v, RL+z))*AFT) for v, z in LBO]
        # one bored block from the left plate to 91 mm beyond the right one: the bore is open at the top, because the carrier of the seal begins at r 5144, so the wall beside it has to stand by itself
        block = _one((cube(q, e, i0, 240, 4900, 5126)+cube(q, e, y2+.2, 240, 4700, 4900)+(kit.rod((q, 0, RL), (e, 0, RL), 108)-cube(6700, 7300, -200, 200, 5139.5, 5300)))-kit.rod((B1, 0, RL), (B1+300, 0, RL), 96.2)-dow(4.05)-taps)
        foot = _one(cube(D1, D1+60, -510, 250, 4405, 4528)+cube(D1+50, D1+HF, h0, 160, 4405, 4528)-padtap(-1.4)-slots(SLL)-cube(D1-1, 6787, -9.6, 9.6, 4390, 4545).moved(at(-6))-[cube(D1-1, D1+HF+1, y0-.2, y1+.2, 4380, 4530) for y0, y1 in LW]-cube(LX, D1+HF+1, LW[0][1], i0, 4380, 4530)-cube(LX, D1+HF+1, i1, LW[1][0], 4380, 4530))      # the tunnel is for the sensor leads at 84 and 264 degrees
        up = lambda y0, y1, x0, t: sr([(x0, 4385), (x0, 4528), (6812, 4528), (6812, 4620), (6840, 4620), (q, 4680), (q, t), (e, t), (e, 4528), (D1+HF, 4528), (D1+HF, 4385)], y1-y0, (y0+y1)/2)
        w = [_one(up(y0, y1, D1+.2, t)+up(*((y1, y1+LD) if y0 < 0 else (y0-LD, y0)), LX, t)-([] if y0 > 0 else [tap(10, -16, 3).moved(l) for l in PUMPB])) for (y0, y1), t in zip(LW, tops)]
        return group([block, foot, *w, cube(q, q+70, i0, i1, 4528.2, 4899.8), cube(6925, D1+HF, i0, i1, 4528.2, 4899.8), cube(e-40, e, i0, i1, 4528.2, 4899.8)])
    add('lock_housing', 'steel_yellow', lockbody, LA, 'housing and bracket of the rotor lock, welded to the stator disc and to its two ribs')
    add('lock_rib', 'steel_painted', lambda: group([_one(sr([(6400, fr-.2), (6400, 4300), (6560, 3800), (D0-.2, 3800), (D0-.2, LS[0]+.2), (D1+15, LS[0]+.2), (D1+15, 4384.8), (D1, 4384.8), (D1, LS[1]-.2), (D0-.2, LS[1]-.2), (D0-.2, fr-.2)], y1-y0, (y0+y1)/2)-sec([(6390, fr-.3), (6390, fr+80), (D0-.1, fr+80), (D0-.1, fr-14), (D0-14, fr-.3)], -12, 12)) for y0, y1 in LW]), LA, 'two ribs in front of the stator disc that reach through it: they carry on the side plates of the lock housing', 'cut', held_by='welded to disc, drum and side plate')
    add('lock_cylinder', 'steel_painted', lambda: group([_one(cube(B1+238.2, B1+256, -158, 158, RL-92, RL+92)-kit.rod((B1, 0, RL), (B1+400, 0, RL), 80.2)-[tap(16, 230, 262, 8, .55).moved(Location((B1, y, RL+z))*AFT) for y, z in LBO]), kit.rev([(80.6, 0), (97, 0), (97, 122), (90, 128), (0, 128), (0, 116), (80.6, 116)]).moved(Location((B1+256.1, 0, RL))*AFT)]+[bolt(16, 34).moved(Location((B1+256, y, RL+z))*AFT) for y, z in LBO]), LA, 'hydraulic cylinder of the lock with its bolted flange', coat=(.05, .06, .07))
    # ---------------------------------------------------------------- mounting points of the turning tool (crew/turner.py): they stay, the tool leaves after the last blade
    def mount():
        WA = [(170, 4610), (118, 4620), (113, 4650), (119, 4680), (126, 4710), (133, 4745)]      # waist: 8 mm and more from the barrel of the cylinder, which leans 7 to 13 degrees over it at a stroke
        a = 6948.; cheek = lambda x0, x1, r0: _ext(_face(_poly([(x0, y, r) for y, r in [(-170, r0), (170, r0), *WA, *[(138*math.cos(rad(k)), 4780+138*math.sin(rad(k))) for k in range(0, 181, 15)], *[(-y, r) for y, r in WA[::-1]]]])), (x1-x0, 0, 0))
        s = cube(D1, D1+HF, -265, 265, 4405, 4528)+cube(6812, 7046, -170, 170, 4520, 4610)+cube(6850, 7046, -108, 108, 4600, 4640)      # in front of s 6850 the brake disc turns, from r 4640 out
        for x0, x1 in ((6850, 6900), (6996, 7046)): c = cheek(x0, x1, 4520); s = s+(c if c.volume > 0 else Solid(_so(c.wrapped.Reversed())))
        return _one(s-kit.rod((6700, 0, 4780), (7200, 0, 4780), 55.5)-padtap(0)-slots(SLM)-[tap(12, -28, 3).moved(Location((7046, y, 4780+z))*AFT) for y, z in ((66, 45), (-66, -45))])
    add('turner_mount', 'steel_yellow', mount, [at(a) for a in MNT], 'mounting point for a cylinder of the turning tool; it stays when the tool has left', 'cut', held_by='welded to the stator disc')
    # ---------------------------------------------------------------- seal between rotor and nacelle
    R_ = P.r_rotor_o; sb = B1
    def carrier():
        p = _one(sec([(sb+60, R_-120), (sb+75, R_-120), (sb+75, 5548), (sb+135, 5548), (sb+135, 5550), (sb+60, 5550)], .05, 29.95)-[tap(8, 50, 90, 8, .55).moved(at(2.5*i+1.25, sb, q)*AFT) for i in range(12) for q in (R_-105, R_-14)]); o = []
        for a in range(0, 360, 30): k = [tap(12, 50, 90).moved(at(b-a, sb, 5168, y)*AFT) for b in ARM if a < b % 360 < a+30 for y in (-18, 18)]; o.append((_one(p-k) if k else p).moved(at(a)))
        o[11] = _one(o[11]-[kit.rod((6700, y, SPR), (7000, y, SPR), 14.2).moved(at(343.5)) for y in SPY]); return group(o+[sec(rect(6746, sb+59.9, q, q+4), a+.05, a+29.95) for q in (5380, 5465) for a in range(0, 360, 30)])
    add('seal_carrier', 'steel_painted', carrier, None, 'carrier plate in twelve parts between generator and cover', 'cut')
    arm = lambda: group([kit.channel(5180-4440, 90, 45, 6).moved(Location((sb+75.2, 0, 4440), (0, -90, 0))*Location((0, 0, 0), (0, 0, 0))) if False else _one(cube(sb+76, sb+84, -40, 40, 4440, 5185)-[tap(12, 70, 90, 8, .55).moved(Location((sb, y, 5168))*AFT) for y in (-18, 18)]), cube(sb+84, sb+130, -40, -34, 4440, 5185), cube(sb+84, sb+130, 34, 40, 4440, 5185), cube(D1, sb+76, -40, -32, 4440, 4530), cube(D1, sb+76, 32, 40, 4440, 4530), *[_one(cube(D1, D1+10, *y, 4440, 4530)-[tap(12, -9, 19, 8, .55).moved(Location((D1, sum(y)/2, r))*AFT) for r in (4462, 4508)]) for y in ((-80, -40), (40, 80))]]); ARMS = [a for a in ARM if a not in ARMT]; assert len(ARMT) == 8, ARMT
    add('seal_arm', 'galvanised', arm, [at(a) for a in ARMS], 'arms that hold the carrier from the stator disc'); 
    # in the places of the turning tool the arm is in two parts: the foot goes on before the coil leads and stays below the tool, the arm goes straight aft, outside the brake lines (r 4495)
    JB = [(y, r) for y in (-18, 18) for r in (4540, 4573)]
    foot2 = lambda: group([_one(cube(sb+61, sb+75.9, -40, 40, 4440, 4590)-[tap(12, 58, 78).moved(Location((sb, y, r))*AFT) for y, r in JB]), cube(D1, sb+61, -40, -32, 4440, 4530), cube(D1, sb+61, 32, 40, 4440, 4530), *[_one(cube(D1, D1+10, *y, 4440, 4530)-[tap(12, -9, 19, 8, .55).moved(Location((D1, sum(y)/2, r))*AFT) for r in (4462, 4508)]) for y in ((-80, -40), (40, 80))]])
    add('seal_arm_foot', 'galvanised', foot2, [at(a) for a in ARMT], 'feet of the eight arms that go on last: they are there before the leads of the coils')
    add('seal_arm_foot_bolt', 'zinc_flake', lambda: group([lbolt(12, 28).moved(Location((D1+10, y, r))*AFT) for y in (-60, 60) for r in (4462, 4508)]), [at(a) for a in ARMT], 'M12 bolts of these feet, four each')
    arm2 = lambda: group([_one(cube(sb+76, sb+84, -40, 40, 4522, 5185)-[tap(12, 70, 90, 8, .55).moved(Location((sb, y, r))*AFT) for y, r in [(-18, 5168), (18, 5168)]+JB]), cube(sb+84, sb+130, -40, -34, 4522, 5185), cube(sb+84, sb+130, 34, 40, 4522, 5185)])
    add('seal_arm_mount', 'galvanised', arm2, [at(a) for a in ARMT], 'the same arms in the four places of the turning tool: they go on their feet when it has left')
    armb = lambda: group([lbolt(12, 23.5).moved(Location((sb+84, y, 5168))*AFT) for y in (-18, 18)]+[lbolt(12, 28).moved(Location((D1+10, y, r))*AFT) for y in (-60, 60) for r in (4462, 4508)])
    add('seal_arm_bolt', 'zinc_flake', armb, [at(a) for a in ARMS], 'M12 bolts of the arms'); add('seal_arm_mount_bolt', 'zinc_flake', lambda: group([lbolt(12, 23.5).moved(Location((sb+84, y, r))*AFT) for y, r in [(-18, 5168), (18, 5168)]+JB]), [at(a) for a in ARMT], 'M12 bolts of the eight arms that go on last, six each')
    def brush(r): p = _one(sec([(sb+60, r-14), (sb+28, r-14), (sb+28, r-5), (sb+52, r-5), (sb+52, r+5), (sb+28, r+5), (sb+28, r+14), (sb+60, r+14)], .1, 9.9)-[tap(8, 45, 70).moved(at(2.5*i+1.25, sb, r)*AFT) for i in range(4)]); return p
    for nm, r in (('', R_-14), ('_inner', R_-105)): add('seal_brush_holder'+nm, 'aluminium', lambda r=r: brush(r), ring(36), 'channels that hold the brushes, ten degrees each')
    add('seal_brush', 'plastic_black', lambda: group([sec(rect(sb+3, sb+51.5, r-4.8, r+4.8), a+.1, a+9.9) for r in (R_-105, R_-14) for a in range(0, 360, 10)]), None, 'brush strips that run against the brake disc', 'cut')
    add('seal_screw', 'stainless', lambda: bolt(8, 20, 'button').moved(AFT), [at(2.5*i+1.25, sb+75, r) for i in range(144) for r in (R_-105, R_-14)], 'M8 screws of the brush holders')
    add('cover_strip', 'rubber', lambda: group([sec(rect(sb+135.1, sb+143.9, 5528, 5550), a+.05, a+29.95) for a in range(0, 360, 30)]), None, 'rubber strip between the carrier and the front ring of the nacelle cover', 'cut')
    # ---------------------------------------------------------------- terminal box
    TL = [at(TBOX)]; ty, r0, r1 = 4195*math.tan(rad(5.7)), 3990, 4400
    def tbox():
        o = [cube(D1, D1+6, -460, 460, r0, r1)]
        for y in (-460, 454): o.append(_one(cube(D1+6, D1+196, y, y+6, r0, r1)-[cube(BUS_S[k]-30, BUS_S[k]+(24 if k == 2 else 14), -500, 500, BUS_R[k]-(50 if k == 2 else 26), BUS_R[k]+26) for k in range(6)]))
        o += [cube(D1+6, D1+196, -454, 454, r0, r0+6), _one(cube(D1+6, D1+196, -454, 454, r1-6, r1)-[cube(6782, 6802, r1*math.tan(rad(a-TBOX))-22, r1*math.tan(rad(a-TBOX))+22, r1-9, r1+9) for a in LB])]
        return group(o)
    LB = [.75+1.5*k for k in range(NS) if abs(ang(.75+1.5*k-TBOX)) <= 5.9]
    add('terminal_box', 'cabinet', tbox, TL, 'terminal box, open sheet-metal body; the ring buses come in through both sides')
    add('terminal_box_cover', 'cabinet', lambda: group([_one(cube(D1+200, D1+214, -462, 462, r0-15, r1+15)-[tap(10, 195, 220, 8, .55).moved(Location((D1, y, r))*AFT) for y in (-440, -210, 0, 210, 440) for r in (r0+14, r1-14)]-[kit.rod((D1+190, -350+140*i, 4195), (D1+290, -350+140*i, 4195), 46.5) for i in range(6)])]), TL, 'cover and gland plate, six holes 93 mm', 'drop')
    add('terminal_cover_screw', 'stainless', lambda: group([lbolt(10, 24).moved(Location((D1+214, y, r))*AFT) for y in (-440, -210, 0, 210, 440) for r in (r0+14, r1-14)]), TL, 'cover screws', 'drop')
    add('lead_to_box', 'copper_insulated', lambda: strap([(A1+28, 4613.2), (A1+66, 4613.2), (A1+86, 4583), (6792, 4583), (6792, 4380)], 7, 28), [at(a) for a in LB], 'straps of the coils beside the terminal box go straight in')
    more(add, rnd); stepcut(out)
    return out

# ==================================================================== second layer: air, sensors, terminals, access
sb_ = B1; RIBS = [15+30*k for k in range(12)]; mid_ = (A0+A1)/2
def conduit(points, d, n=None):
    """smooth hose without fittings, for ribbed conduit runs"""
    p = [Vector(*q) for q in points]; return kit._sweep(Wire([Edge.make_spline(p)]), d)
def on(s, r, phi, y=0.): return at(phi, s, r, y)
def face(phi, r, y=0., s=None, turn=0.):
    """a place on the rear face of the disc: local z looks aft, local x points outwards"""
    return at(phi, D1 if s is None else s, r, y)*Location((0, 0, 0), (0, 90, 0))*Location((0, 0, 0), (0, 0, 180+turn))
def clear(a, w, skip): return min(abs(ang(a-q)) for q in skip) > w
def more(add, rnd):
    CO = [at(30*k) for k in range(12)]; xs0, xs1, ry0, ry1, W = 5560, 6060, 3985, 4330, 600
    # ---- twelve air coolers with fans between the ribs: warm air comes through the drum's windows, goes through the fins, the fans blow it back to the front
    add('air_cooler_case', 'galvanised', lambda: group([cube(xs0, xs1, s*W-1.5, s*W+1.5, ry0, ry1) for s in (1, -1)]+[_ext(_face(_poly([(x-1.5, y, r) for y, r in ((-W+1.6, ry0), (W-1.6, ry0), (W-1.6, ry1), (-W+1.6, ry1))])), (3, 0, 0)) for x in (xs0+60, xs1-60)]+[cube(xs0, xs1, s*(W+20)-18, s*(W+20)+18, ry1, ry1+3) for s in (1, -1)]+[_one(cube(xs0+58, xs1-58, -W, W, ry0-3, ry0)-[kit.cyl(232, 90, ry0-40, (xs0+xs1)/2, y) for y in (-300, 300)])]), CO, 'sheet case of an air cooler', 'cut')
    def fins(): f = _face(_poly([(0, y, r) for y, r in ((-W+1.6, ry0+22), (W-1.6, ry0+22), (W-1.6, ry1-30), (-W+1.6, ry1-30))])); return group([_ext(f, (1.2, 0, 0)).moved(Location((xs0+66+i*9.6, 0, 0))) for i in range(39)])
    add('air_cooler_fin', 'aluminium', fins, CO, 'plate-and-fin core of the cooler, brazed between the side sheets: sheets of 1.2 mm; the flat water passages between them are not drawn', 'cut')
    add('air_cooler_header', 'steel_painted', lambda: apart([lbolt(10, 14).moved(Location((x, y, r), (0, d, 0))) for x, d in ((xs0+12, -90), (xs1-12, 90)) for y in [-W+30+i*(2*W-60)/8 for i in range(9)] for r in (ry0+32, ry1-36)], [_one(cube(x0, x1, -W+10, W-10, ry0+18, ry1-22)) for x0, x1 in ((xs0+12, xs0+58), (xs1-58, xs1-12))]), CO, 'water boxes at both ends of the cooler', 'cut', coat=(.05, .16, .30), fill=.4)          # 6 mm walls and the water in them, not solid steel
    def fan(y):
        x = (xs0+xs1)/2; z = ry0-3; o = [kit.rev([(222, 0), (228, 0), (228, 94.95), (222, 94.95)]), kit.rev([(228.1, 0), (262, 0), (262, 4), (228.1, 4)]), kit.rev([(0, 20), (62, 20), (62, 70), (40, 86), (9, 86), (9, 98.4), (0, 98.4)])]
        o += [kit.prism([(60, -34), (212, -48), (216, 10), (204, 58), (60, 34)], 3).moved(Location((0, 0, 46), (0, 0, 360/7*i))*Location((0, 0, 0), (26, 0, 0))) for i in range(7)]+[kit.rev([(q, 92), (q+3, 92), (q+3, 95), (q, 95)]) for q in (70, 108, 146, 184)]+[kit.cube(68, 228, -2, 2, 95, 98).moved(Location((0, 0, 0), (0, 0, 60*i))) for i in range(6)]+[lbolt(8, 12).moved(Location((246*math.cos(q), 246*math.sin(q), 4))) for q in [math.pi/4*(i+.5) for i in range(8)]]
        return [q.moved(Location((x, y, z), (180, 0, 0))) for q in o]
    add('air_fan', 'steel_painted', lambda: group(fan(0)), [l*Location((0, y, 0)) for l in CO for y in (-300, 300)], 'two fans under each cooler', 'cut', coat=(.06, .07, .08))
    def fmotor(y):
        n = 20; fi = [(q*math.cos(a), q*math.sin(a)) for i in range(n) for q, a in ((54, 2*math.pi*(i-.27)/n), (64, 2*math.pi*(i-.15)/n), (64, 2*math.pi*(i+.15)/n), (54, 2*math.pi*(i+.27)/n))]
        o = [kit.prism(fi, 120, 112), kit.rev([(0, 98.5), (68, 98.5), (68, 111.9), (0, 111.9)]), kit.rev([(0, 232.1), (62, 232.1), (62, 262), (50, 272), (0, 272)]), kit.cube(64.1, 100, -30, 30, 140, 210), kit.rev([(0, 0), (9, 0), (9, 22), (0, 22)]).moved(Location((78, 0, 210)))]
        return [q.moved(Location(((xs0+xs1)/2, y, ry0-3), (180, 0, 0))) for q in o]
    add('air_fan_motor', 'cast_iron_painted', lambda: group(fmotor(-300)+fmotor(300)), CO, 'fan motors with their terminal boxes', 'cut', coat=(.05, .16, .30))
    add('air_cooler_hanger', 'galvanised', lambda: group([kit.angle(ry1+20-ry0, 50, 5).moved(Location((x, s*(W+2), ry0), (0, -90, 0))*Location((0, 0, 0), (0 if s > 0 else 90, 0, 0))) if False else cube(x-25, x+25, s*(W+4)-3, s*(W+4)+3, ry1+3, math.sqrt((YI-45)**2-(W+7)**2)-.4) for x in (xs0+70, xs1-70) for s in (1, -1)]+[cube(x-25, x+25, s*(W+4)-60, s*(W+4)+60, YI-53.6, YI-47.6) for x in () for s in (1, -1)]), CO, 'straps that hang the cooler from the drum')
    # cooler water: two rings on the ribs, hoses to each cooler
    RA, RB, SA = 3440, 3360, 6095
    add('cooler_ring_main', 'stainless', lambda: group([tor(SA, r, 60.3, a, a+89.9, 2.5) for r in (RA, RB) for a in (5, 95, 185, 275)]), None, 'ring mains of the air coolers, on the edges of the ribs', 'cut')
    add('cooler_ring_clamp', 'zinc_flake', lambda: group([*kit.saddle(60.3).moved(Location((SA, 0, r), (0, 0, 90))*Location((0, 0, 0), (0, 0, 0))).solids()] if False else [q for r in (RA, RB) for q in kit.p_clip(60.3).moved(Location((SA, 0, r), (0, 90, 0))*Location((0, 0, 0), (0, 0, 90))).solids()] if False else [_one(cube(x0, x1, -25, 25, RB-44, RA+44)-[kit.rod((SA, -90, r), (SA, 90, r), 30.4) for r in (RA, RB)]-[tap(8, -99, 99, 8, k).moved(Location((SA, 0, r))*AFT) for r in RBO]) for x0, x1, k in ((SA+2, S['mb2']-20, .43), (SA-34, SA-2, .55))]+[bolt(8, 80).moved(Location((SA-34, 0, r), (0, -90, 0))) for r in RBO]), [at(a) for a in RIBS], 'clamps of the rings on the rib flanges')
    RBO = (RB-37, (RA+RB)/2, RA+37)
    CE = []
    def chose(v):
        q = random.Random(v+40); j = lambda a=14: q.uniform(-a, a)
        return [[(SA+30.5, s*380, r), (SA+140, s*380, r+2), (SA+138+j(8), s*430+j(30), r+230), (SA+140+j(8), s*480+j(20), ry0-90), (xs1+176, s*500, ry0+150), (xs1-11.9, s*500, ry0+150)] for s, r in ((-1, RA), (1, RB))]
    for v in range(2):
        add(f'cooler_hose_{v}', 'hose_black', (lambda v=v: group([tubehose(inset(p, 34), 34, 90) for p in chose(v)])), CO[v::2], 'water hoses of an air cooler', 'cut')
        CE += ends(chose(v), CO[v::2])
    add('cooler_hose_end', 'stainless', HE(34), CE, 'pressed ends of the cooler hoses')
    # front: air guide sheets behind the end turns
    add('air_guide', 'galvanised', lambda: _one(sec([(4354.7, 4368), (4351.7, 4368), (4351.7, 4388), (4335, 4430), (4335, 4506), (4338, 4506), (4338, 4430.6), (4354.7, 4388.6)], .08, 14.92)-[tap(8, -9, 9, 8, .55).moved(at(a, 4353, 4376.8)*AFT) for a in AGS]), [at(15*k) for k in [-1]+list(range(23))], 'bent sheet that turns the cool air into the front end turns, screwed to the edge of the front hoop', 'cut')
    add('air_guide_screw', 'stainless', lambda: group([bolt(8, 16, 'button').moved(at(a, 4351.7, 4376.8)*FWD) for a in AGS]), [at(15*k) for k in range(24)], 'M8 screws of the air guide, into the edge of the front hoop')
    # ---- temperature sensors: from the end turns past the rim into conduits and boxes
    SEN = [15*k+9 for k in range(24) if not inbox(15*k+9)]
    def sensor():
        o = []
        for y, r in ((-14, 4700), (14, 4860)):
            a = rad(.75); o.append(kit.cyl(4, 34).moved(Location((A1+60, y*.4, r))*Location((0, 0, 0), (0, 90, 0)))) if False else None
            o.append(ptube([(A1+68, y*.5, r), (A1+74, y*.5, r-12), (A1+75, y*.5, 4640), (A1+84, y*.4, 4571), (6776, y*.4, 4571), (6776, y*.4, 4400), (6776, y*.4, 3926)], 6, 14, None, 8))
        return group([q for q in o if q])
    add('sensor_lead', 'cable_grey', sensor, [at(a) for a in SEN], 'leads of two temperature sensors in the end turns of a segment')
    add('sensor_tie', 'plastic_black', lambda: group([kit._one(kit.tube(8.6, 7.4, 4).moved(Location((6776, 0, r)))) for r in (4545, 4390, 4300, 4180, 4060, 3950)]), [at(a) for a in SEN], 'cable ties')
    # ---- air gap: eight sensors on the glass blocks inside the end turns, four in front, four behind, 90 degrees apart. They look outwards at the end stops of the poles; nothing of them stands in the gap
    GR = [39, 129, 219, 309]; GF = [42.75, 132.75, 222.75, 312.75]; mir = Location((A0+A1, 0, 0), (0, 0, 180)); GP = [at(a+.75) for a in GR]+[at(a)*mir for a in GF]
    add('gap_sensor', 'stainless', lambda: _one(kit.plate(24, 44, 9, 4).moved(Location((A1+26, 0, 5055.1)))-kit.cyl(9.05, 4, 5061.1, A1+26, 0)), GP, 'air gap sensor: measures the distance to the passing pole ends without touching, 0.1 mm of change is seen', held_by='glued to the glass block inside the end turn', coat=(.62, .64, .66))
    add('gap_sensor_face', 'plastic_white', lambda: kit.cyl(9, 3.4, 5061.15, A1+26, 0), GP, 'measuring face of the air gap sensor', held_by='potted in the sensor')
    add('gap_lead_rear', 'cable_black', lambda: ptube([(A1+38.1, 66.2, 5059.4), (6654, 66.2, 5059.4), (6654, 15, 5030), (6654, 15, 4850), (6650, 15, 4640), (6659, 15, 4571), (6776, 15, 4571), (6776, 15, 4400), (6776, 15, 3926)], 4, 9, None, 8), [at(a) for a in GR], 'leads of the rear air gap sensors, beside those of the temperature sensors into the ring conduit', held_by='cable ties')
    add('gap_lead_front', 'stainless', lambda: ptube([(A0-38.1, 0, 5060), (4326.2, 0, 5060), (4326.2, 0, 4353), (6136, 0, 4353), (6136, 0, 3557.5)], 5, 12, None, 8), [at(a) for a in GF], 'leads of the front air gap sensors in a stiff steel tube: under the hoops of the drum to the conduits on the ribs', held_by='clips under the hoops')
    add('gap_lead_clip', 'plastic_black', lambda: group([_one(cube(x-6, x+6, -8, 8, 4349, 4368.9)-kit.rod((x-9, 0, 4353), (x+9, 0, 4353), 2.6)) for x in (A0-2, A0+461, A0+881)]), [at(a) for a in GF], 'clips of these leads under the hoops', held_by='glued')
    RL_ = [(3916, 18), (3895, 14)]
    add('sensor_ring_conduit', 'plastic_black', lambda: group([tor(6767+d/2, r, d, 112, 454) for r, d in RL_]), None, 'ring conduits that collect the sensor leads', 'cut', coat=(.02, .02, .022))
    add('conduit_clip', 'zinc_flake', lambda: group([_one(cube(D1, D1+2.5, -8, 8, 3884, 3936)), cube(6785, 6787.5, -8, 8, 3886, 3936)]+[bolt(6, 26).moved(Location((6787.5, 0, 3905.5), (0, 90, 0)))]), [at(a) for a in [12*k+1.5 for k in range(30)] if not inbox(a)], 'clips of the conduits')
    JB = [45, 135, 225, 315]
    add('sensor_box', 'cabinet', lambda: kit.junction_box(420, 240, 140), [face(a, 2950) for a in JB], 'junction box of the temperature sensors', None, fill=.15)
    add('sensor_box_gland', 'plastic_black', lambda: kit.gland(16), [face(a, 2950)*Location((210, -100+i*40, 55), (0, 90, 0)) for a in JB for i in range(6)], 'glands of the boxes, one a sensor cable')
    add('sensor_box_gland_large', 'plastic_black', lambda: kit.gland(25), [face(a, 2950)*Location((-210, -60+i*60, 55), (0, -90, 0)) for a in JB for i in range(3)], 'glands of the boxes for the looms')
    def boxcab():
        o = []
        for i in range(6): y = -100+i*40; o.append(ptube([(D1+55, -y, 3160.2), (D1+55, -y, 3240+9*i), (D1+30, -y*.5, 3480), (D1+10, -y*.45, 3560), (D1+10, -y*.45, 3880)], 12, 40))
        return group(o)
    add('sensor_box_conduit', 'plastic_black', boxcab, [at(a) for a in JB], 'conduits from the ring to a box', coat=(.02, .02, .022))
    # ---- omega links where the ring buses may grow
    LINK = []
    for k in range(8):
        taps = [(.75+3*p if k < 6 else 2.25+3*p) for p in range(120) if (k < 6 and p % 3+3*((p//3) % 2) == k or k >= 6 and (p//3) % 2 == k-6)]
        for j in range(5):
            c = [q for q in [TBOX+14+(5+2*k)+66*j+.25*i for i in range(100)] if clear(q, 2.2, taps) and clear(q, 2.1, [7.5*i for i in range(48)]) and clear(q, 1.8, SEN)]; LINK.append((k, c[0] if c else TBOX+40+66*j))
    def link(k):
        r_, s_ = BUS_R[k], BUS_S[k]; o = []
        for m in range(5):
            t = 1.5; z = s_+8.3+m*1.7; w = 62; h = 24+m*1.6; p = round_path([(-w-20, z), (-26-m*.8, z), (-20-m*.8, z+h), (20+m*.8, z+h), (26+m*.8, z), (w+20, z)], 9, 3); q = [(a, b+t) for a, b in p][::-1]; o.append(_ext(_face(_poly([(b, a, r_-17) for a, b in p+q])), (0, 0, 34)))
        o += [cube(s_+17, s_+21, s*46-16 if s > 0 else -82, s*46+36 if s > 0 else -30, r_-17, r_+17) for s in (1, -1)]+[lbolt(10, 12).moved(Location((s_+21, s*y, r_), (0, 90, 0))) for s in (1, -1) for y in (42, 70)]
        h = [tap(10, -40, 9, 8, .505).moved(Location((s_+21, s*y, r_))*AFT) for s in (1, -1) for y in (42, 70)]; return group([_one(q-h) for q in o[:7]]+o[7:])
    for k in range(8): add(f'bus_link_{k}', 'copper', (lambda k=k: link(k)), [at(a) for i, a in LINK if i == k], 'laminated omega link: lets the ring bus grow when it is warm')
    # ---- inside the terminal box
    def flags():
        o = []
        for i in range(6):
            y = -350+140*i; side = -1 if i < 3 else 1; k = i if i < 3 else i-3; r_, s_ = BUS_R[k], BUS_S[k]
            o += [cube(s_-5, s_+5, *(sorted((side*413, y+20*side))), r_-20, r_+20) if False else cube(6926, 6934, y-25, y+25, 4130, 4300)]
        return group(o)
    # each ring ends in the box left and right: three terminals take system 1 on the left, three system 2 on the right
    def bars():
        o = []; Y = [-350+140*i for i in range(6)]
        for k in range(6):
            r_, s_ = BUS_R[k], BUS_S[k]; e = r_*math.tan(rad(4.66)); o.append(cube(s_-5, s_+5, -e, e, r_-20, r_+20)); o += [cube(s_+5.1, s_+11, *sorted((q*(e-60), q*(e+50))), r_-18, r_+18) for q in (-1, 1)]+[lbolt(10, 12).moved(Location((s_+11, q*(e+d), r_), (0, 90, 0))) for q in (-1, 1) for d in (-35, 25)]; o.append(cube(s_+5.2, 6948, Y[k]-20, Y[k]+20, r_-20, r_-12) if s_ < 6925 else cube(s_+5.2, 6948, Y[k]-20, Y[k]+20, r_-20, r_-12)); a, b = sorted((r_-20, 4195)); q_ = cube(6948.2, 6956, Y[k]-25, Y[k]+25, a-28, b+28); o.append(_one(q_-tap(23, 6940, 6970, 8, .5).moved(Location((0, e+25, r_))*AFT)) if k == 5 else q_)          # room for the head of the last bolt
        z = [q for q in o if len(q.faces()) > 20]; h = [tap(10, -13, 9, 8, .505).moved(Location((BUS_S[k]+11, q*(BUS_R[k]*math.tan(rad(4.66))+d), BUS_R[k]))*AFT) for k in range(6) for q in (-1, 1) for d in (-35, 25)]; m = [c.bounding_box() for c in h]
        def punch(q): b = q.bounding_box(); k = [c for c, w in zip(h, m) if all(getattr(w.min, x) < getattr(b.max, x) and getattr(b.min, x) < getattr(w.max, x) for x in 'XYZ')]; return _one(q-k) if k else q
        return group([apart([punch(q) for q in o if len(q.faces()) <= 20])]+z)
    add('terminal_bar', 'copper', bars, [at(TBOX)], 'bars in the terminal box: six rings, six terminals')
    add('terminal_post', 'porcelain', lambda: group([turned([(26, 0), (26, 8)]+[q for i in range(min(3, max(1, int((BUS_S[k]-5.2-D1-16)//30)))) for q in ((18, 12+30*i), (27, 19+30*i), (27, 23+30*i), (18, 30+30*i))]+[(16, BUS_S[k]-5.2-D1-6)]).moved(Location((D1+6, y, BUS_R[k]))*AFT) for k in range(6) for y in ((-300+20*k), (300-20*k))]), [at(TBOX)], 'insulators under the bars', coat=(.45, .10, .05))
    add('surge_arrester', 'paint_dark', lambda: group([kit.plate(76, 96, 34, 10).moved(Location((D1+6, -260+130*i, 4036))*AFT) for i in range(5)]), [at(TBOX)], 'surge arresters at the foot of the box', held_by='four screws in the frame')
    # ---- distributor of the hydraulic lines, at the port of the pressure unit
    # the block stands level: its unions are the four points agreed with the hydraulic unit, y 3540 to 3660, z -3400, s 6990
    PB = 133.5; BL = Location((0, 3600, -3400)); UY = (-60, -20, 20, 60); HBO = [(y, z) for y in (-76, 76) for z in (-48, 48)]
    add('hydraulic_arm', 'galvanised', lambda: group([_one(cube(6868, 6876, -76, 76, 4440, 5070)-[tap(10, 0, 40).moved(at(PB).inverse()*BL*Location((6850, y, z))*AFT) for y, z in HBO]), cube(D1, 6868, -36, -28, 4440, 4532), cube(D1, 6868, 28, 36, 4440, 4532), *[_one(cube(D1, D1+10, *y, 4440, 4532)-[tap(12, -9, 19, 8, .55).moved(Location((D1, math.copysign(82, y[0]), z))*AFT) for z in (4462, 4510)]) for y in ((-100, -36), (36, 100))]]+[bolt(12, 24).moved(Location((D1+10, y, z))*AFT) for y in (-82, 82) for z in (4462, 4510)]), [at(PB)], 'arm that carries the distributor')
    add('hydraulic_block', 'aluminium', lambda: group([_one(cube(6876.1, 6950, -88, 88, -60, 60)-[kit.rod((6895, y, 0), (6990, y, 0), 8.05) for y in UY]-[tap(10, -9, 99, 8, .55).moved(Location((6870, y, z))*AFT) for y, z in HBO])]+[bolt(10, 90, 'socket').moved(Location((6950, y, z), (0, 90, 0))) for y, z in HBO]), [BL], 'distributor block', coat=(.62, .60, .55))
    add('hydraulic_port', 'stainless', lambda: group([_all(_one(kit._hexc(30, 16, 0, True)-kit.cyl(8.05, 60, -9)).moved(Location((6950, y, 0))*AFT), _one(kit._hexc(27, 14, 18, True)-kit.cyl(8.05, 90, -9)).moved(Location((6950, y, 0))*AFT), _one(kit.cyl(8, 88, 0)-kit.cyl(6, 200, -50)).moved(Location((6902, y, 0))*AFT)) for y in UY]), [BL], 'four unions 16 mm: the lines of the hydraulic unit end here')
    def drops():
        o = []
        for i, r in enumerate(BRK):
            a = rad(134.3+.9*i); y, z = r*math.sin(a), r*math.cos(a); zk = -3400+45-30*i; o.append(ptube([(6912, 3512, zk), (6912, 3470, zk), (7016, 3440, zk+20), (7016, y+30, z-30), (7016, y, z), (BRS+8, y, z)], 12, 26)); o.append(_one(kit._hexc(24, 14, 0, True)-kit.cyl(6.05, 60, -9)).moved(Location((6912, 3512, zk), (90, 0, 0)))); o.append(_one(kit.cyl(12, 22)-kit.cyl(6.05, 60, -9)).moved(Location((BRS+8.2, y, z))*AFT))
        return group(o)
    add('hydraulic_drop', 'stainless', drops, None, 'four pipes from the distributor to the lines round the frame', 'whole')
    add('hydraulic_valve', 'zinc_flake', lambda: group([_all(cube(6880, 6930, y-24, y+24, 60.1, 100), kit.cyl(20, 62).moved(Location((6905, y, 100))), kit.plate(34, 34, 28, 5).moved(Location((6905, y, 162)))) for y in (-55, 0, 55)]), [BL], 'solenoid valves on the block', coat=(.05, .055, .06))
    add('hydraulic_gauge', 'steel_machined', lambda: kit.gauge().moved(Plane(origin=(6912, 88, -10), x_dir=(0, 0, -1), z_dir=(0, 1, 0)).location), [BL], 'gauge of the brake pressure')
    # ---- hand pumps for the locks, when the hydraulic unit stands still
    HPM = [at(a)*Location((PX_, LW[0][0]-.2+6880, 0), (0, 0, -90)) for a in LOCK]          # it stands on the outside of the side plate
    add('hand_pump_bracket', 'galvanised', lambda: _one(cube(6880, 6888, -85, 85, 4560, 4960)-[tap(10, -20, 20, 8, .55).moved(Location((6888, y, z), (0, 90, 0))) for y in (-70, 70) for z in (4600, 4900)]), HPM, 'plate of a hand pump on the side of the lock housing')
    add('hand_pump', 'paint_red', lambda: group([kit.rev([(0, 0), (50, 0), (52, 4), (52, 236), (50, 240), (0, 240)]).moved(Location((6942, 0, 4650))), _one(cube(6888.2, 6972, -45, 45, 4585, 4649.8)-kit.rod((6950, -90, 4610), (6950, 90, 4610), 9)), kit.rod((6950, -60, 4610), (6950, 60, 4610), 8.8), kit.rev([(0, 0), (16, 0), (16, 14), (0, 18)]).moved(Location((6942, 0, 4890)))]+[bolt(10, 20).moved(Location((6888, y, z), (0, 90, 0))) for y in (-70, 70) for z in (4600, 4900)]), HPM, 'hand pump of the rotor lock: tank, block and shaft')
    add('hand_pump_lever', 'steel_machined', lambda: group([_one(cube(6938, 6962, 60.2, 70, 4595, 4800)-kit.rod((6950, 0, 4610), (6950, 99, 4610), 9)), kit.rod((6950, 65, 4800), (6950, 65, 5050), 9), kit.rod((6950, 65, 5050), (6950, 65, 5130), 13)]), HPM, 'its lever')
    add('hand_pump_pipe', 'stainless', lambda: group([kit.pipe([(6930, -20, 4585), (6930, -20, 4552), (6930, 57, 4540), (6930, 57, 4399), (6930, BRS+8-PX_, 4399)], 10, 16), _one(kit._hexc(20, 12, 0, True)-kit.cyl(5.05, 60, -9)).moved(Location((6930, -20, 4585), (180, 0, 0)))]), HPM, 'pipe to the lock line')
    # ---- rotor lock: switches, handle, hoses
    LK = [at(a) for a in LOCK]; RL = RLK; LKK = [at(a) for a in (90, 270)]; lx = B1+292
    add('lock_switch', 'plastic_red', lambda: group([cube(B1+298.6, B1+302.6, 84, 104, RL-149, RL-109), kit.plate(60, 30, 26, 4).moved(Location((B1+268.4, 92, RL-135)))]), LK, 'position switch of the lock pin', coat=(.7, .55, .03))
    add('lock_key', 'brass', lambda: group([cube(B1+238.2, B1+268.3, -112, -72, RL-135, RL-109)]+[q for y in (-102, -82) for q in (kit.cyl(7, 8, 0).moved(Location((B1+268.4, y, RL-122))*AFT), cube(B1+276.5, B1+300, y-1.2, y+1.2, RL-129, RL-115))]), LKK, 'key lock of the rotor lock: gives its two keys free only when the pin is home. One opens the bar in the nose on the way to the hub, the other begins the key chain of the converter', held_by='two M6 on the housing', coat=(.72, .58, .25))
    add('lock_handle', 'plastic_red', lambda: kit.pipe([(lx+92.2, -30, RL), (lx+114, -30, RL), (lx+114, 30, RL), (lx+92.2, 30, RL)], 12, 16), LK, 'red handle for the check by hand')
    LH = [[(BRS+10, -30, 4420), (7090, -34, 4424), (7112, -96, 4560), (7142, -184, 4760), (7142, -184, RL), (7142, -98, RL)], [(BRS+10, 30, 4445), (7088, 34, 4450), (7108, 110, 4580), (7118, 184, 4770), (7118, 184, RL), (7118, 98, RL)]]
    add('lock_hose', 'hose_black', lambda: group([tubehose(inset(p, 16), 16, 45) for p in LH]), LK, 'hoses of the lock cylinder')
    add('lock_hose_end', 'stainless', HE(16), ends(LH, LK), 'their pressed ends')
    add('lock_label', 'label_yellow', lambda: kit.plate(120, 60, 1, 6).moved(Location((B1+238.2, 0, 4850), (0, 90, 0))*Location((0, 0, 0), (0, 0, 90))), LK, 'warning label on the lock')
    # ---- speed sensors, bridge bolts, plates
    SPA = [at(343.5)]
    add('speed_sensor', 'stainless', lambda: group([q for y in SPY for q in (kit.cyl(9, 90).moved(Location((6745, y, SPR))*AFT), _one(kit.cyl(14, 104)-kit.cyl(9.05, 30, -9)).moved(Location((6826, y, SPR))*AFT) if False else kit.rev([(9.1, 0), (14, 0), (14, 112), (0, 112), (0, 12), (9.1, 12)]).moved(Location((6823, y, SPR))*AFT), _one(kit._hexc(42, 9, 0, True)-kit.cyl(14.05, 60, -9)).moved(Location((sb_+75.1, y, SPR))*AFT), _one(kit._hexc(42, 9, 0, True)-kit.cyl(14.05, 60, -9)).moved(Location((sb_+50.8, y, SPR))*AFT))]), SPA, 'two proximity switches that read the toothed ring of the rotor')
    add('speed_sensor_cable', 'cable_black', lambda: group([cable([(6935.2, y, SPR), (6950, y, SPR), (6954, y, 5220), (6940+8*i, -46-9*i, 5090)]+([(6940, -46, 4560), (BRS+30, -48, 4470), (BRS+8, -48, LOOMR)] if i == 0 else [(6948, -55, 4790), (6942, -88, 4745), (6942, -88, 4690), (6969.8, -88, 4690)]), 7) for i, y in enumerate(SPY)]), SPA, 'their cables, tied to the arm: one to the controller, one to the plug of the safety chain')
    add('speed_safety_connector', 'plastic_black', lambda: kit.rev([(3.6, 0), (15, 0), (15, 12), (12, 14), (12, 40), (3.6, 44)]).moved(Location((7014, -88, 4690), (0, -90, 0))), SPA, 'plug of the second speed switch: the safety chain has its own cable from here', held_by='clip on the arm')
    add('speed_safety_clip', 'galvanised', lambda: _one(cube(6946, 6988, -43, -40.1, 4674, 4706)+cube(6976, 6988, -106, -40.1, 4674, 4706)-kit.rod((6900, -88, 4690), (7100, -88, 4690), 12.1)), SPA, 'clip that holds the plug on the arm')
    add('speed_cable_tie', 'plastic_black', lambda: group([_one(cube(6936, 6956, -61, -40.1, r_, r_+5)-cube(6937.5, 6954.5, -59.5, -40, r_-1, r_+6)) for r_ in (4620, 4780, 4920, 5060)]), SPA, 'ties')
    PX = [156, 291, 171, 336, 276, 351]                                # not in the four places of the turning tool
    add('disc_sensor', 'stainless', lambda: group([_one(cube(D1, D1+8, -30, 30, 4420, 4530)), cube(D1+8, 6890, -30, -24, 4440, 4530), _one(cube(6882, 6890, -24, 30, 4440, 4720)-kit.rod((6870, 0, 4690), (6900, 0, 4690), 9.1)), kit.cyl(9, 70).moved(Location((B1+4, 0, 4690))*AFT), kit._one(kit._hexc(24, 6, 0, True)-kit.cyl(9.1, 60, -9)).moved(Location((6890, 0, 4690))*AFT), kit._one(kit._hexc(24, 6, 0, True)-kit.cyl(9.1, 60, -9)).moved(Location((6876, 0, 4690))*AFT)]), [at(a) for a in PX], 'infrared sensor: temperature of the brake disc')
    add('disc_sensor_cable', 'cable_black', lambda: cable([(B1+74, 0, 4690), (BRS+30, 0, 4690), (BRS+36, 8, 4560), (BRS+30, 0, 4425), (BRS+8, 0, LOOMR)], 7), [at(a) for a in PX], 'its cable')
    CA = [at(a) for a in CAL]
    add('caliper_plate', 'label', lambda: kit.data_plate(90, 50).moved(Location((B1+128.1, 0, 4660))*AFT*Location((0, 0, 0), (0, 0, 90))), CA, 'type plate of the caliper')
    # ---- rear face: cable ring near the hub, lamps, ladder, handholds, signs, earth
    add('rear_loom', 'plastic_black', lambda: group([tor(D1+(19.2 if d > 25 else 16.2), r, d, a, a+359.2) for r, d, a in ((2150, 28, 176), (2190, 28, 176), (2228, 22, 176))]), None, 'ring of ribbed conduits: lamps, heaters, sensors', 'cut', coat=(.02, .02, .022))
    add('rear_loom_clip', 'galvanised', lambda: group([_one(cube(D1, D1+3, -14, 14, 2110, 2262)-[tap(8, -9, 9, 8, .55).moved(Location((D1, 0, r))*AFT) for r in (2122, 2252)]), *[q for r, d in ((2150, 28), (2190, 28), (2228, 22)) for q in [_one(kit.tube(d/2+2.2, d/2+.1, 16).moved(Location((D1+(19.2 if d > 25 else 16.2), -8, r), (-90, 0, 0)))-cube(D1, D1+3.1, -20, 20, r-9, r+9))]]]+[lbolt(8, 14).moved(Location((D1+3, 0, r))*AFT) for r in (2122, 2252)]), [at(12*k+4) for k in range(30)], 'clips of the ring')
    LP = [15, 75, 195, 255, 285, 345]
    add('frame_lamp', 'plastic_grey', lambda: kit.lamp(600), [at(a, D1, 2815)*Location((0, 0, 0), (0, -90, 0)) for a in LP], 'lamp on the disc')
    add('frame_lamp_lens', 'led', lambda: kit.lamp_lens(600), [at(a, D1, 2815)*Location((0, 0, 0), (0, -90, 0)) for a in LP], 'its lens')
    add('rung', 'galvanised', lambda: kit.pipe([(D1-1, -145, 0), (D1+170, -145, 0), (D1+170, 145, 0), (D1-1, 145, 0)], 26, 40), [at(165, 0, r) for r in range(1750, 3560, 280) if not 2050 < r < 2280 and r > (2280 if HD else 0)], 'ladder rungs on the rear face')
    add('handhold', 'galvanised', lambda: kit.handle(380), [at(a+b, D1, 2900)*AFT for a in (0, 90, 210) for b in (-12.1, 12.1)], 'handholds beside the open man-holes')
    add('manhole_chain', 'stainless', lambda: Solid.make_torus(11, 2.6), [at(a)*l for a in (0, 90, 210) for l in links()], 'chain across an open man-hole')
    add('manhole_chain_hook', 'stainless', lambda: kit.rev([(0, 0), (6.8, 0), (6.8, 14), (5, 14.5), (5, 36), (8, 36.5), (8, 40), (0, 42)]), [at(a, D1, 2900, y)*AFT for a in (0, 90, 210) for y in (-550, 550)], 'pins in the ring of the man-hole that hold the chain')
    def tri(): o = _ext(_face(_poly([(-90, -52, 0), (90, -52, 0), (0, 104, 0)])), (0, 0, 1.2)); return o
    add('warning_triangle', 'label_yellow', tri, [face(a, 2870, y, D1+20.4, 90+t) for a in LIDS for y, t in ((0, 4),)]+[face(a, 3080, 10, D1+20.4, 87) for a in LIDS[::3]], 'voltage warning on the lids')
    add('segment_number', 'label', lambda: kit.label(130, 52), [face(15*k+(9 if k % 2 else 7), 3500, 0, D1+.1, 90+rnd.uniform(-3, 3)) for k in range(24)], 'number of the segment')
    add('data_plate', 'aluminium', lambda: kit.data_plate(320, 200), [face(75, 2420, 0, None, 90) if HD else face(82, 2060-240, 0, None, 90)], 'data plate of the generator')
    EA = [a for a in [15*k+14 for k in range(24)] if ncal_(a)]
    add('earth_strap', 'copper', lambda: group([strap([(D1+4, 4466), (D1+60, 4470), (D1+112, 4500), (D1+122, 4520), (D1+122, 4620)], 3, 32, 0, 20) if False else kit.pipe([(D1+3, 0, 3490), (D1+34, 0, 3500), (D1+46, 0, 3560), (D1+6, 0, 3600)], 9, 26)]), [at(a) for a in EA], 'earthing loops', coat=(.35, .55, .03))
    # ---- water fittings: bleeds on top, drains below, thermometers and gauges
    def bleed(): v = kit.valve(18); return group([kit.cyl(9, 40, 55), *v.moved(Location((0, 0, 95+kit.valve_length(18)/2), (0, 90, 0))).solids()])
    add('bleed_valve', 'brass', bleed, [at(a, SM, r) for a, r in ((5.7, RC), (-6.5, RC), (180.5, RC), (170, RC))], 'bleed on top of the ring mains, drain at the bottom', coat=(.62, .60, .55))
    add('main_gauge', 'steel_machined', lambda: kit.gauge().moved(Location((57, 0, 0), (0, 90, 0))*Location((0, 0, 0), (0, 0, 90))), [at(a, SM, r) for a, r in ((36, RC), (51, RW), (142, RC), (231, RW), (321, RC))], 'gauges on the ring mains')
    add('flow_label', 'label', lambda: _one(sec(rect(SM+0, SM+1, 0, 1), 0, 1)) if False else group([_ext(_face(_poly([(0, -80, -20), (0, 50, -20), (0, 50, -34), (0, 90, 0), (0, 50, 34), (0, 50, 20), (0, -80, 20)])), (.8, 0, 0))]), [at(a, SM+57.4, r) for a in (21.5, 51.5, 81.5, 126.5, 156.5, 201.5, 231.5, 291.5, 321.5, 351.5) for r in (RC, RW)], 'flow arrows on the mains', coat=(.02, .25, .5))
    # ---- inside: gratings to stand on below the shaft, rails, lamps
    zg = -3640
    add('inner_grating', 'galvanised', lambda: kit.grating(780, 990), [Location((4850, y, zg)) for y in (-1500, -500, 500, 1500)], 'gratings to stand on inside the stator')
    add('inner_grating_rear', 'galvanised', lambda: kit.grating(780, 870), [Location((5640, y, zg)) for y in (-440, 440)], 'narrower gratings between the ribs')
    add('inner_beam', 'galvanised', lambda: kit.channel(4180, 120, 55, 7).moved(Location((0, -2090, -60), (0, 0, 90))), [Location((x, 0, zg)) for x in (4515, 5250)], 'beams under the gratings')
    add('inner_beam_short', 'galvanised', lambda: _one(kit.channel(1787.8, 120, 55, 7).moved(Location((0, -893.9, -60), (0, 0, 90)))-cube(-70, 5, -437, -397, -42, 1)), [Location((6030, 0, zg))], 'rear beam, welded in between the flanges of two ribs')
    add('inner_beam_foot', 'steel_painted', lambda: group([_ext(_face(_poly([(-70, e*(2095), -130), (-70, e*2095, 0), (-70, e*(math.sqrt(4474**2-3640**2)-1), 0), (-70, e*(math.sqrt(4474**2-3770**2)-1), -130)])), (14, 0, 0)) for e in (-1, 1)]), [Location((x, 0, zg)) for x in (4515+16, 5250+16)], 'brackets welded into the drum')
    add('cooler_feed', 'stainless', lambda: group([kit.pipe([(SA+31, 0, 3440), (6880, 0, 3440), (6880, 0, 3574)], 60.3, 75, 2.5).moved(at(-17.5)), kit.pipe([(SA+31, 0, 3360), (6794, 0, 3360), (6794, 0, 3725), (6841, 0, 3769)], 60.3, 40, 2.5).moved(at(-42.5))]), None, 'pipes that feed the air coolers from the ring mains, through the disc', 'whole')
    add('inner_rail', 'steel_yellow', lambda: group([kit.pipe([(4480, y, zg+h), (6040, y, zg+h)], 33.7) for y in () for h in (550, 1100)]+[kit.pipe([(4440, -1960, zg+h), (4440, 1960, zg+h)], 33.7) for h in (550, 1100)]+[kit.pipe([(4440, y, zg), (4440, y, zg+1100)], 33.7) for y in ()]), [Location()], 'rail towards the turning part')
    add('inner_post', 'steel_yellow', lambda: group([_one(kit.box(1132, 40, 40, 4).moved(Location((4440, y, zg-10), (0, -90, 0)))-[kit.rod((4440, y-90, zg+h), (4440, y+90, zg+h), 17) for h in (550, 1100)]) for y in (-1950, -975, 0, 975, 1950)]), [Location()], 'posts of the rail')
    add('inner_lamp', 'plastic_grey', lambda: kit.lamp(1200), [at(a, 4960, YI-151.1) for a in (30, 90, 120, 240, 270, 330)], 'lamps inside the drum')
    add('inner_lamp_lens', 'led', lambda: kit.lamp_lens(1200), [at(a, 4960, YI-151.1) for a in (30, 90, 120, 240, 270, 330)], 'their lenses')
    # ==== third layer: inside the drum
    add('air_deflector', 'galvanised', lambda: apart([lbolt(8, 14).moved(Location((x-50, y, 4470.4), (180, 0, 0))) for x in WXS for y in (-80, 80)], [_ext(_face(_poly([(x-66, -110, 4473.5), (x-66, -110, 4470.5), (x-30, -110, 4470.5), (x+48, -110, 4402), (x+50, -110, 4404), (x-28, -110, 4473.5)])), (0, 220, 0)) for x in WXS]), [at(15*k+7.5) for k in range(24)], 'bent sheets behind the windows of the drum: turn the warm air towards the coolers')
    add('segment_shim', 'stainless', lambda: group([sec(rect(x-55, x+55, 4518.2, 4520), a-.35, a+.35) for x in (A0+300, mid_, A1-300) for a in (1.4, 6.2, 8.8, 13.6)]), [at(15*k) for k in range(24)], 'shims that set the air gap of each segment')
    add('inner_loom', 'plastic_black', lambda: group([tor(6136, r, d, 172, 172+358.8) for r, d in ((3512, 28), (3545, 22))]), None, 'conduits of the fans, lamps and heaters, on the ribs', 'cut', coat=(.02, .02, .022))
    add('inner_loom_clip', 'zinc_flake', lambda: group([_one(cube(6122, 6150, -10, 10, 3490, 3566)-kit.rod((6136, -40, 3512), (6136, 40, 3512), 14.1)-kit.rod((6136, -40, 3545), (6136, 40, 3545), 11.1)-tap(6, -40, 40, 8, .55).moved(Location((6136, 0, 3530.5))*AFT))]+[lbolt(6, 38).moved(Location((6122, 0, 3530.5))*FWD)]), [at(a) for a in RIBS], 'clamps of these conduits')
    def fcab(v):
        q = random.Random(v+90); j = lambda a: q.uniform(-a, a); return group([cable([(5842, y+68, 3800), (5842, y+100, 3790), (5900+j(20), y+110+j(15), 3680+j(25)), (6060, y+100+j(30), 3640+j(15)), (6136, y+100, 3610), (6136, y+100, math.sqrt(3556.4**2-(y+100)**2))], 11) for y in (-300, 300)])
    for v in range(2): add(f'fan_cable_{v}', 'cable_black', (lambda v=v: fcab(v)), CO[v::2], 'cables of the fans', 'cut')
    HTR = [135, 165, 195, 225]
    add('space_heater', 'steel_bare', lambda: group([tap(18, 4650, 5350, 10, .49).moved(Location((0, y, 4330))*AFT) for y in (-60, 60)]+[_ext(_face(_poly([(4700+i*24, y, z) for y, z in ((-95, 4296), (95, 4296), (95, 4364), (-95, 4364))]), *[_poly([(4700+i*24, y, z) for y, z in lhole(None, c, 4330, 9.35, 10)]) for c in (-60, 60)]), (2, 0, 0)) for i in range(26)]), [at(a+7) for a in HTR], 'heaters against damp when the machine stands still')
    add('space_heater_foot', 'galvanised', lambda: group([_one(cube(x, x+4, -80, 80, 4310, 4474.8)-[kit.rod((4600, y, 4330), (5400, y, 4330), 9.05) for y in (-60, 60)]) for x in (4782, 5318)]), [at(a+7) for a in HTR], 'feet of the heaters')
    fr_ = YI-45
    w0 = TO+20 if HD else 1645
    add('disc_weld', 'steel_painted', lambda: group([sec([(D1+.05, 1618), (D1+4, 1623), (D1+4, 1633), (D1+.05, 1638)], a+.02, a+29.98) for a in range(0, 360, 30) if not HD]+[_ext(_face(_poly([(D1+.05, -11, w0), (D1+4, -6, w0), (D1+4, 6, w0), (D1+.05, 11, w0)])), (0, 0, 2120-w0)).moved(at(a)) for a in (15, 75, 105, 255, 285, 345)]+[_ext(_face(_poly([(D1+.05, -11, 2262), (D1+4, -6, 2262), (D1+4, 6, 2262), (D1+.05, 11, 2262)])), (0, 0, 240)).moved(at(a)) for a in (15, 75, 105, 255, 285, 345)]), None, 'ground weld seams: the disc is made of six plates and a hub ring', 'cut', coat=(.66, .68, .67))
    add('rib_weld', 'steel_painted', lambda: group([kit.prism([(6666, y), (6679.8, y), (6679.8, y+e*12)][::e], 4440-TO-50, TO+50) for e, y in ((1, 15), (-1, -15))]+[_ext(_face(_poly([(4920, y, fr_), (4920, y+e*12, fr_), (4920, y, fr_-12)])), (1740, 0, 0)) for e, y in ((1, 15), (-1, -15))]), [at(a) for a in RIBS[-1:]+RIBS[:-1]], 'fillet welds along the ribs', coat=(.62, .64, .63))
    add('lifting_lug', 'steel_yellow', lambda: group([kit.lifting_lug(170).moved(Location((0, 0, 14), (0, 0, 90))), _one(kit.plate(260, 120, 14, 12)-[tap(24, -9, 30, 8, .55).moved(Location((x, y, 0))) for x in (-105, 105) for y in (-38, 38)])]+[bolt(24, 60).moved(Location((x, y, 14))) for x in (-105, 105) for y in (-38, 38)]), [face(a, LUG) for a in (45, 135, 225, 315)], 'lugs to lift the frame')
    add('valve_tag', 'brass', lambda: kit.plate(46, 24, 1, 4), [at(15*k+TUBE+s*1.35, SM+57.3, r)*AFT*Location((0, 0, 0), (0, 0, 90+q)) for k in range(24) for s, r, q in ((-1, RC, 3), (1, RW, -2))], 'number plate of a segment valve')
    add('port_label', 'label', lambda: kit.label(150, 60), [face(a+7.6, 3500, 0, D1+.1, 90) for a in (22, 142, 202, 322)], 'names of the water ports')
LIDS = [30*k for k in range(12) if 30*k not in (0, 90, 210)]
def ncal_(a): return True
def links(c=546.7, n=69):
    """places of the links of a chain that hangs between two pins, each in the next: 16.4 mm apart, turned by a quarter from one to the next"""
    f = lambda y: Vector(D1+30+28*math.cos(math.pi*y/2/c), y, 2900-95*math.cos(math.pi*y/2/c)); Y = [-c+2*c*i/2000 for i in range(2001)]; l = [0.]
    for a, b in zip(Y, Y[1:]): l.append(l[-1]+(f(b)-f(a)).length)
    o = []; j = 0
    for i in range(n):
        while j < 1999 and l[j+1] < l[-1]*i/(n-1)-1e-9: j += 1
        y = Y[j]+(l[-1]*i/(n-1)-l[j])/(l[j+1]-l[j])*(Y[j+1]-Y[j]); t = (f(y+.5)-f(y-.5)).normalized(); u = Vector(1, 0, 0); u = (u-t*u.dot(t)).normalized(); o.append(Plane(origin=f(y), x_dir=t, z_dir=u if i % 2 == 0 else t.cross(u)).location)
    return o
