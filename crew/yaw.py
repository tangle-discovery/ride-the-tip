"""Bedplate with everything on it and in it, main frame, yaw bearing with gear, drives, brakes, encoder, grease, lightning brushes, hydraulic power unit.
Main dimensions as cad/nacelle.py; every detail drawn here is assumed. Frame nacelle: z = 0 is the tower's top flange, x downwind, y to port.
The yaw deck is opened from the starboard-aft drive (325 deg) round to about 15 deg: that drive, both rings, the brake disc and one caliper are cut on the plane through the drive's axis; look from azimuth 55."""
import math, functools, sys, os
import numpy as np
from layout import P, S, FLOOR, MEZZ

from build123d import *
from lib import Part
import kit
from crew_holes import drilled, fused, less, weld_up, with_bolts
from kit import rev, cyl, rod, tube, cube, prism, put, _all, _one, _sweep, _ext, _face, _poly, _rr
from OCP.BRep import BRep_Tool
from OCP.gp import gp_Pnt, gp_Vec
Loc = Location
REPLACES = ['bedplate', 'rear_frame', 'yaw_brake_disc', 'yaw_ring_fixed', 'yaw_gear_tooth', 'yaw_ring_moving', 'yaw_ball', 'yaw_drive', 'yaw_drive_ring', 'yaw_brake_caliper', 'yaw_motor', 'yaw_motor_cable', 'bedplate_lamp', 'bedplate_lamp_lens']
OPEN, COAT, BARE = {}, {}, {}
# ---- main dimensions
RT = P.tower_od[-1]/2; YB = 330.; ZB = 460.; R0, R1, WALL = 1300., RT-60, 62.; M = 28.; RO = RT+70; NT = 239; RY = RT-150; BD = 90.; RC = RO+7*M+M*1.05; RI = RT-420; DISC = 40.
CUTA = 325.; SPAN = 50.                                          # the opened sector of the yaw deck
# the calculated bedplate, one table (analysis/strength/fe_castings.py, proposal, writes the same numbers as a job line). Switched on by P.bedplate_new or CREW_BED=new until the neighbours move with it. All in mm:
# face, joint to the nose, along the shaft. ri, re, tb: ring there. bi, bo: tube behind it, straight up to `hold` behind the face, widening to r0 over `run`. co, coo: its corners inside and outside. t, tn: wall at the foot and at the nose. webs: places of the two cross walls, share of the way from the nose; wt their thickness
# ft: foot flange. studs: (circle, number, turned by), size ds. brim: ring round the bore of the upper cross wall, outside radius and length, square to that wall. long: the inside corner behind the joint is a quarter ellipse, co high and so long. sleeve: under every nut. NOT RELEASED: two versions are being calculated, walls 110 to 150 and 125 to 170 (CREW_WALL=thick draws the second)
BED = dict(face=7900., ri=1310., re=1990., tb=220., bi=1560., bo=1760., hold=630., run=5300., co=80., long=280., coo=25., r0=2200., t=200., tn=250., webs=(.63, .30), wt=(150., 160.), brim=(780., 320.), ft=190., ds=64, sleeve=250., studs=((1420., 60, 0.), (1865., 60, 0.)))
NEW = bool(getattr(P, 'bedplate_new', False)) or os.environ.get('CREW_BED') == 'new'
JOINT = True          # the yaw joint RELEASED in analysis/CHANGES.md (table 2): two rows of 160 balls of 100 on r 3,030, 144 M48 from below on r 3,150, 144 studs M48 in the foot on r 2,880; drawn under either bedplate
if NEW: R0 = BED['r0']; WALL = BED['t']
if JOINT: RY = 3030.; BD = 100.; RI = RT-460
RFI = R1-(400 if JOINT else 330)          # inner edge of the foot flange; the ring that carries the brakes sits in it
FACE = BED['face'] if NEW else S['nflange1']
SH = Loc((-P.overhang, 0, P.tt_hub), (0, P.tilt, 0)); p0 = (SH*Loc((FACE, 0, 0))).position; _arc = math.pi/2*(abs(p0.X)+abs(p0.Z-ZB))/2          # about the way from the nose to the foot
def _wide(w): k = min(1., max(0., w-BED['hold']/_arc)/(BED['run']/_arc)); return k*k*(3-2*k)
def outer_at(w):
    """outer radius of the casting at the share w of the way from the nose to the foot"""
    r = R0+(R1-R0)*w**1.15; return BED['bo']+(r-BED['bo'])*_wide(w) if NEW else r
def lift_at(w):
    """so much is the middle of the tube raised above the plain bend (it starts level) to follow the shaft's axis behind the joint, under 25 mm; gone after 1,320"""
    if not NEW: return 0.
    u = w*math.pi/2; k = min(1., max(0., w*_arc-BED['tb']-BED['long']-60)/800); return (1-k*k*(3-2*k))*((p0.Z-ZB)*(1-math.cos(u))+p0.X*math.sin(u)*math.tan(math.radians(P.tilt)))
def wall_at(w): return max(WALL+(BED['tn']-WALL)*max(0., 1-2*w), (BED['bo']-BED['bi'])*(1-_wide(w))) if NEW else WALL
DRV = [325., 215., 242.5, 270., 297.5, 35., 62.5, 90., 117.5, 145.]
def deg(a): return math.radians(a)
MIDS = [a for a in range(4, 364, 9) if min(abs((a-d+180) % 360-180) for d in DRV) > 5.6 and min(abs(a-d) for d in (76, 104, 256, 284)) > 2.5]          # angles of the floor's posts on the drive ring
GUS = [a for a in MIDS if a not in (175, 184, 337, 346)]          # its gussets: none where the yaw locks stand and the pipes of the casting pass
MIDS = [a for a in MIDS if a != 337]
def polar(r, a, z=0, turn=0): return Loc((r*math.cos(deg(a)), r*math.sin(deg(a)), z), (0, 0, a+turn))
# ---- the casting's outer skin: rings of circles as in cad/nacelle.py; dr > 0 inwards
NST = 25 if NEW else 7
def body(dr, n=NST):
    """the bent tube, a fresh copy each time: a cut may change the edges of what it cuts, and then the next cut depends on which part was drawn before"""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    return Solid(BRepBuilderAPI_Copy(_body(dr, n).wrapped).Shape())
@functools.lru_cache(None)
def _body(dr, n=NST):
    """dr inwards from the skin; 'in' is the inside of the wall, ('in', q) lies q deeper"""
    o = []
    for i in range(n):
        u = i/(n-1)*math.pi/2; x = p0.X*(1-math.sin(u)); z = ZB+(p0.Z-ZB)*math.cos(u); tx, tz = -p0.X*math.cos(u), -(p0.Z-ZB)*math.sin(u); a = math.degrees(math.atan2(-tz, tx))+P.tilt*(1-i/(n-1)); w = i/(n-1)
        o.append((Plane(Loc((x, 0, z+lift_at(w)), (0, 90+a, 0)))*Circle(outer_at(w)-(dr if not isinstance(dr, (str, tuple)) else wall_at(i/(n-1))+(0 if dr == 'in' else dr[1])))).face())
    return loft(o)
@functools.lru_cache(None)
def _surf(dr=0.): f = [f for f in body(dr).faces() if f.geom_type != GeomType.PLANE][0]; return BRep_Tool.Surface_s(f.wrapped)
def at(u, v, h=0., spin=0., inner=False):
    """place on the skin: u 0 belly, .25 port, .5 crown, .75 starboard; v 0 nose, 1 foot. z looks out (inner: in), x runs down towards the foot"""
    s = _surf('in' if inner else 0.); p, a, b = gp_Pnt(), gp_Vec(), gp_Vec(); s.D1(u % 1, v, p, a, b); A, B = Vector(a.X(), a.Y(), a.Z()), Vector(b.X(), b.Y(), b.Z()); n = A.cross(B).normalized(); q = Vector(p.X(), p.Y(), p.Z())
    c = Vector(p0.X*(1-math.sin(v*math.pi/2)), 0, ZB+(p0.Z-ZB)*math.cos(v*math.pi/2)); n = n if n.dot(q-c) > 0 else n*-1; n = n*-1 if inner else n
    l = Plane(origin=q+n*h, x_dir=B.normalized(), z_dir=n).location; return l*Loc((0, 0, 0), (0, 0, spin)) if spin else l
@functools.lru_cache(None)
def _grid(n=121, m=101):
    s = _surf(0.); g = np.empty((m, n, 3)); q = gp_Pnt()
    for j in range(m):
        for i in range(n): s.D0(i/(n-1), j/(m-1), q); g[j, i] = q.X(), q.Y(), q.Z()
    return g
def uy(y, v):
    """u on the upper side where the skin has this y"""
    g = _grid(); m, n = g.shape[:2]; k = min(m-2, max(0, int(v*(m-1)))); t = v*(m-1)-k; i = np.arange((n-1)//4, 3*(n-1)//4+1); r = g[k, i, 1]*(1-t)+g[k+1, i, 1]*t
    return float(np.interp(-y, -r, i/(n-1)))
def vx(y, v):
    q = gp_Pnt(); _surf(0.).D0(uy(y, v), v, q); return q.X()
def crown(y, v, h=0., spin=0.): return at(uy(y, v), v, h, spin)
def along(y, v):
    """crown, but with x along a line of equal y: for clamps on pipes that run so"""
    l = crown(y, v); z = (l*Loc((0, 0, 1))).position-l.position; d = crown(y, v+.003).position-crown(y, v-.003).position; return Plane(origin=l.position, x_dir=(d-z*d.dot(z)).normalized(), z_dir=z).location
@functools.lru_cache(None)
def uvxz(x, z, sg=1):
    """where a line along y through (x, z) meets the port (sg 1) or starboard side"""
    g = _grid(); m, n = g.shape[:2]; h = g[:, :(n-1)//2+1]; j, i = np.unravel_index(np.argmin((h[..., 0]-x)**2+(h[..., 2]-z)**2+(h[..., 1] < 300)*1e9), h.shape[:2]); u, v = i/(n-1), j/(m-1); f = _surf(0.)
    for _ in range(4):
        p, a, b = gp_Pnt(), gp_Vec(), gp_Vec(); f.D1(u, v, p, a, b); du, dv = np.linalg.solve([[a.X(), b.X()], [a.Z(), b.Z()]], [x-p.X(), z-p.Z()]); u, v = u+max(-.03, min(.03, du)), min(1, max(0, v+max(-.03, min(.03, dv))))
    return (u if sg > 0 else 1-u), v
def side(x, z, h=0., sg=1, spin=0.): return at(*uvxz(x, z, sg), h, spin)
@functools.lru_cache(None)
def skin(h0, h1): return body(-h1)-body(-h0)
def spipe(pts, d, wall=None): return _sweep(kit._path([tuple(p) for p in pts], 1e5), d, wall)          # arcs from point to point: a tenth of the time of a spline
def steps(a, b, c): return [float(q) for q in np.arange(a, b, c)]          # plain numbers: the kernel takes numpy whole numbers for nothing
def xyz(l): return tuple(l.position) if hasattr(l, 'position') else tuple(l)
def bx(*a): return cube(*a)
def level(l, up=False):
    """a place on the skin turned about its normal until its own x lies level (up: stands as steep as it can)"""
    a, b = [((l*Loc(q)).position-l.position).Z for q in ((1, 0, 0), (0, 1, 0))]; return l*Loc((0, 0, 0), (0, 0, math.degrees(math.atan2(b, a) if up else math.atan2(-a, b))))
def seated(s, places, wall=False):
    """a piece cut to the skin of the casting where it stands (wall: to the whole wall, for pieces inside)"""
    c = body(0)-body('in') if wall else body(0); return less(s, *[c.moved(l.inverse()) for l in places])
def yz(p): return Loc(p, (0, 0, 90))*Loc((0, 0, 0), (90, 0, 0))          # own x to y, own y up, own z to x
def bend_hose(points, d):
    """kit's hose with its two pressed ends, bent in arcs instead of a spline: a tenth of the triangles"""
    a, b = kit._dir(points[0], points[1]), kit._dir(points[-2], points[-1]); L = 1.9*d; p, q = Vector(*points[0]), Vector(*points[-1]); m = [tuple(p+a*(L+.1)), tuple(p+a*L*1.6), *[x for x in points[1:-1] if min((Vector(*x)-p).length, (Vector(*x)-q).length) > 2.2*L], tuple(q-b*L*1.6), tuple(q-b*(L+.1))]
    e = kit.rev([(0, 0), (.42*d, 0), (.42*d, .5*d), (.66*d, .5*d), (.7*d, .62*d), (.7*d, 1.72*d), (.62*d, L), (0, L)]); h = _one(kit._hexc(1.45*d, .42*d, .04*d, True)-cyl(.421*d, d))
    return _all(spipe(m, d), *[x.moved(Plane(origin=o, z_dir=z).location) for o, z in ((p, a), (q, b*-1)) for x in (e, h)])
def groups(f):
    """the pieces of a shape sorted by likeness: [(first piece, brought to the origin, [places])]"""
    from OCP.TopLoc import TopLoc_Location
    o = []
    for q in f().solids():
        w = q.wrapped; g = next((g for g in o if g[0].IsPartner(w) and g[0].Orientation() == w.Orientation()), None); l = Loc(w.Location())
        if g is None: o.append((w, [l]))
        else: g[1].append(l)
    return [(Solid(w.Located(TopLoc_Location())), l) for w, l in o]
def piece(f, k): return groups(f)[k][0]
MANY = ('bolt', 'washer', 'screw', 'roller', 'plug', 'nut', 'guard')
def split_up(ps):
    """sets of equal bolts drawn as one shape become one bolt at many places: the same pieces, a fortieth of the triangles"""
    names = {p.name for p in ps}; out = []
    for p in ps:
        if not any(k in p.name for k in MANY) or not callable(p.shape) or hasattr(p.shape, 'wrapped') or p.holes: out.append(p); continue
        try: G = groups(p.shape)
        except Exception as e: print('yaw: not split', p.name, repr(e)[:90]); out.append(p); continue
        if not any(len(l) > 1 for _, l in G) or len(G) > 6: out.append(p); continue
        rule = OPEN.pop(p.name, None); coat = COAT.get(p.name); bare = BARE.get(p.name)
        def put(nm, k, places, rl):
            if not places: return
            assert nm not in names or nm == p.name, nm
            names.add(nm); out.append(Part(nm, p.material, p.node, functools.partial(piece, p.shape, k), at=places, group='yaw', what=p.what, held_by=p.held_by, fill=p.fill))
            if rl: OPEN[nm] = rl
            if coat: COAT[nm] = coat
            if bare: BARE[nm] = bare
        for k, (_, L) in enumerate(G):
            nm = p.name+('' if k == 0 else f'_{k+1}')
            if isinstance(rule, tuple) and rule[0] == 'box':
                x0, x1, y0, y1, z0, z1 = rule[1:]; inn = lambda l: (lambda v: x0 < v.X < x1 and y0+1 < v.Y < y1 and z0 < v.Z < z1)(l.position)
                put(nm, k, [p.at[0]*l for l in L if not inn(l)]+[a*l for a in p.at[1:] for l in L], 'whole'); put(nm+'_cut_off', k, [p.at[0]*l for l in L if inn(l)], 'drop')
            else: put(nm, k, [a*l for a in p.at for l in L], rule)
    return out
def slot_yz(w, h, r): return _rr(w, h, r)
# with the new casting: ribs, rims, gussets and windows of the old one are not in the calculated shape; the side doors become one opening, the ladder and the walkway inside give way to a ladder through the lower manhole and steps to the upper
GONE = ('back_tray_transit', 'back_pipe_bend_', 'back_pipe_nozzle_', 'bedplate_rib_', 'bedplate_door_rim', 'window_', 'nose_', 'foot_gusset', 'flank_rib', 'belly_rib', 'door_', 'inner_step_')

def parts(P, N):
    out = []
    def add(name, mat, shape, at=None, what='', held='', node='nacelle', opened=None, coat=None, **q):
        if at is not None and not at: return
        out.append(Part(name, mat, node, shape, at=at or [Loc()], group='yaw', what=what, held_by=held, **q))
        if opened: OPEN[name] = opened
        if coat: COAT[name] = coat
    HALF = ('box', -1e4, 1e4, 0, 1e4, -1e4, 1e4); SECT = ('box', 1500, 5200, 0, 2600, -400, 1000); T0 = Loc((0, 0, 0), (0, 0, CUTA))
    def ringed(name, mat, shape, n, r, z=0, phase=0., node='nacelle', what='', held='', shift=0., cut=True, skip=(), **q):
        """n copies round the yaw axis, the first on the cutting plane and cut with it; those in the opened sector are lifted out in the opened machine. Own x looks outwards."""
        P_ = [(phase+360*i/n+shift) % 360 for i in range(n) if i not in skip]; L = lambda a: polar(r, CUTA+a, z); ins = [a for a in P_ if .01 < a < SPAN]; rest = [a for a in P_ if not .01 < a < SPAN]
        rest.sort(key=lambda a: min(a, 360-a)); first = rest and min(rest[0], 360-rest[0]) < .01
        add(name, mat, shape, [L(a) for a in rest], what, held, node, opened=HALF if first and cut else 'whole', **q)
        if ins: add(name+'_lifted', mat, shape, [L(a) for a in ins], what, held, node, opened='drop', **q)
    OCC.clear()
    if NEW: reserve([xyz(at(OPENING[0], OPENING[1]+t)) for t in (-.05, 0, .05)], 640); [reserve([xyz(side(x, z, 0, sg))], 500 if d == 90 else d/2+130) for x, z, sg, d, _ in HOLES_IN]
    reserve([xyz(at(u, v)) for u, v, _, _ in WINS], 265); reserve([xyz(crown(y, v)) for v in np.linspace(.09, .36, 7) for y in (560, 700)], 125); reserve([(-3256, 1180, 5686), (-3256, 1500, 5217), (-2850, 1180, 5666), (-2850, 1500, 5251), (-1836, 1180, 5501), (-1836, 1500, 5174)], 80); reserve([xyz(side(x, 3190, 0, sg)) for x in (-430, -130, 170) for sg in (1, -1)], 95)
    for f in (lambda: casting(add, ringed), lambda: castmore(add), lambda: yawdeck(add, ringed, HALF, SECT, T0), lambda: drives(add, HALF), lambda: frame(add), lambda: inside(add), lambda: hydraulics(add), lambda: fittings(add), lambda: deckextras(add, ringed)):
        try: f()
        except Exception: import traceback; print('yaw: a section broke off', traceback.format_exc()[-900:], flush=True)
    if NEW:
        out = [p for p in out if not p.name.startswith(GONE)]
        try: newcast(add)
        except Exception: import traceback; print('yaw: a section broke off', traceback.format_exc()[-900:], flush=True)
    for nm, d, L, l in guests(): out.append(Part(nm, 'zinc_flake', 'nacelle', functools.partial(kit.bolt, d, L), at=l))
    return split_up([p for p in drilled(out, HOLES, sys.modules[__name__]) if not p.name.startswith('guest_')])

# ====================================================================== the casting
DOOR = (1800., 1400., 220.); DZ = 2200.
def door_prism(grow, y0=900, y1=5000):
    w, h, r = DOOR; return [_ext(_face(_poly([(x, s*y0, DZ+z) for x, z in _rr(w+2*grow, h+2*grow, r+grow, 8)])), (0, s*(y1-y0), 0)) for s in (1, -1)]
NB = 84; RNB = 1430.; FB = 144 if JOINT else 132; RFB = 2880. if JOINT else 2950.; PLUG_BOLT = 50 if JOINT else 46          # the foot bolt that keeps the plug of the upper row of balls, over port
WINS = [] if NEW else [(.32, .305, 400, 270), (.335, .585, 420, 290), (.655, .36, 400, 270), (.685, .20, 340, 240)]          # oval windows that let core sand out and light and hands in
def oval(L, w, n=9): r = w/2; return [(L/2-r+r*math.cos(a), r*math.sin(a)) for a in np.linspace(-math.pi/2, math.pi/2, n)]+[(-L/2+r+r*math.cos(a), r*math.sin(a)) for a in np.linspace(math.pi/2, 3*math.pi/2, n)]
def ring_of(p, q, z0, z1): return _ext(_face(_poly([(*a, z0) for a in p]), _poly([(*a, z0) for a in q])), (0, 0, z1-z0))
TU = .137          # the two trunnions at the foot stand between two drives, at about 131 degrees: free of the drives' way up and of the lugs of the floor's brackets
OPENING = (.75, .77, 1200., 900., 220. if NEW else 100.)          # u, v, along the tube, across it, how far the rim stands out
HOLES_IN = [(650, 2050, -1, 170, 80), (420, 2420, 1, 130, 40), (-800, 2250, 1, 150, 80), (-680, 1562, 1, 90, 30), (900, 1900, 1, 80, 30), (-1350, 1900, -1, 110, 80)]          # x, z, side, diameter, rim: export, auxiliary, hub cables, brake hoses, safety chain, grease lines
def station(v):
    """section of the tube at the share v from the nose: its place (own z runs down the tube, own y to port), outer radius, wall"""
    q = v*math.pi/2; x = p0.X*(1-math.sin(q)); z = ZB+(p0.Z-ZB)*math.cos(q); tx, tz = -p0.X*math.cos(q), -(p0.Z-ZB)*math.sin(q); return Loc((x, 0, z+lift_at(v)), (0, 90+math.degrees(math.atan2(-tz, tx))+P.tilt*(1-v), 0)), outer_at(v), wall_at(v)
WEBS = BED['webs']          # the two cross walls: the upper has its manhole in line with the bore of the shaft, so that a load goes straight on
def tube_new(inner, ns=16):
    """the bent tube from the end of the turned ring on: its first section is the very circle on which the ring ends, square to the shaft, so the two share one flat face and no skin lies nearly in another"""
    z0 = BED['tb']+BED['long']+60; w0 = z0/_arc; r0 = BED['bi'] if inner else BED['bo']; ends = lambda z: (Plane(NOSE*Loc((0, 0, z)))*Circle(r0)).face()
    o = [ends(z0-40 if inner else z0)]          # the inside runs past both ends of the outside: with common end faces nothing was cut out. No two sections stand close together: a pair 30 apart made the skin swing, the wall over the foot came out 58 too thick
    for w in np.linspace(w0, 1, ns+1)[1:]: l, r, t = station(float(w)); o.append((Plane(l)*Circle(r-t if inner else r)).face())
    if inner: o.append((Plane(l*Loc((0, 0, 300)))*Circle(r-t)).face())
    return loft(o)
def nose_end(which):
    """face of revolution, radius along x, way from the joint face along z: 0 the outside of ring and first piece of tube, 1 the bore. The inner corner is one true quarter ellipse, `co` in the radius and `long` along the shaft, tangent to the back of the ring at r bi-co and to the tube; the outer corner a true quarter circle. No straight pieces: a polygon there cost most of the life on the finest mesh"""
    from build123d import Edge, Wire, EllipticalCenterArc, Location
    b = BED; tb = b['tb']; c, d, g = b['co'], b['coo'], b['long']; z1 = tb+g+60; V = lambda r, z: Vector(r, 0, z); L_ = lambda *q: [Edge.make_line(V(*a), V(*e)) for a, e in zip(q[:-1], q[1:])]
    P_ = lambda r, z: Plane(origin=(r, 0, z), x_dir=(1, 0, 0), z_dir=(0, -1, 0))          # own x along the radius, own y along the shaft
    if which == 0: e = L_((b['bo'], z1), (0, z1), (0, 0), (b['re'], 0), (b['re'], tb), (b['bo']+d, tb))+[Edge.make_circle(d, P_(b['bo']+d, tb+d), 180, 270), Edge.make_line(V(b['bo'], tb+d), V(b['bo'], z1))]
    else: e = L_((b['bi'], z1), (0, z1), (0, -50), (b['ri'], -50), (b['ri'], tb), (b['bi']-c, tb))+[Edge.make_ellipse(c, g, P_(b['bi']-c, tb+g), 270, 360) if c > g else Edge.make_ellipse(g, c, Plane(origin=(b['bi']-c, 0, tb+g), x_dir=(0, 0, -1), z_dir=(0, -1, 0)), 0, 90), Edge.make_line(V(b['bi'], tb+g), V(b['bi'], z1))]
    w = Wire(e); assert w.is_closed, 'the outline at the joint is open'; return make_face(w)
def tube_and_ring():
    """ring and tube as one body: first the two outer bodies are joined, then the two bores, then one is cut out of the other. Sixteen sections, because with ten or fewer the wall over the foot is up to 22 off. Where the seams lie decides whether the kernel joins them; it gives no error, so the volume tells"""
    from build123d import revolve, Axis
    big = lambda a: max(a.solids(), key=lambda b: b.volume) if a.solids() else None; o, n = nose_end(0), nose_end(1); turn = lambda f, a: revolve(f, Axis.Z, 360).solid().moved(NOSE*Loc((0, 0, 0), (0, 0, a)))
    for ns, g in ((16, 0), (16, 180), (16, 75), (18, 0), (14, 0), (14, 180)):
        try:
            out, inn, a, b = tube_new(False, ns), tube_new(True, ns), turn(o, g), turn(n, g); w = big(a+out); v = big(b+inn)
            if any(q is None or not q.is_valid for q in (w, v)) or abs(w.volume/(a.volume+out.volume)-1) > .002 or not .99 < v.volume/(b.volume+inn.volume) < 1: continue
            q = big(w-v)
        except ValueError: continue
        if q is not None and q.is_valid and .15 < q.volume/w.volume < .5 and len(q.faces()) > 6: return q
    raise RuntimeError('ring and tube of the bedplate did not join')
ROUNDED = []          # what became of every rounding of the casting: place, radius asked, radius drawn (0: the kernel refused it, then it is a written rule), number of edges
def turned(pts):
    """body of revolution from an outline (radius, height); ('r', x, z) after a point: a true quarter round to there, bulging towards the hole's axis"""
    from build123d import Edge, Wire, revolve, Axis
    e = []; a = pts[0]
    for p in [*pts[1:], pts[0]]:
        if p[0] == 'g': b = p[1:]; e.append(Edge.make_three_point_arc(Vector(a[0], 0, a[1]), Vector(a[0]+(b[0]-a[0])*math.sqrt(.5), 0, b[1]-(b[1]-a[1])*math.sqrt(.5)), Vector(b[0], 0, b[1])))
        elif p[0] == 'r': b = p[1:]; x, z = max(a[0], b[0]), (b[1] if a[0] > b[0] else a[1]); m = (x-abs(a[0]-b[0])*math.sqrt(.5), z+(abs(a[1]-b[1])*math.sqrt(.5))*(1 if (a[1]+b[1])/2 > z else -1)); e.append(Edge.make_three_point_arc(Vector(a[0], 0, a[1]), Vector(m[0], 0, m[1]), Vector(b[0], 0, b[1])))
        else: b = p; e.append(Edge.make_line(Vector(a[0], 0, a[1]), Vector(b[0], 0, b[1])))
        a = b
    return revolve(make_face(Wire(e)), Axis.Z, 360).solid()
def soft(s, place, R, pick):
    """round the edges of `s` that `pick` chooses; half the radius if the kernel refuses; each trial has to stay one valid body of nearly the same weight"""
    E = [e for e in s.edges() if pick(e)]; got = 0
    for r in (R, R/2) if E else ():
        try: q = max(s.fillet(r, E).solids(), key=lambda b: b.volume)
        except Exception: continue
        if q.is_valid and abs(q.volume/s.volume-1) < .03: s, got = q, r; break
    ROUNDED.append((place, R, got, len(E))); print('yaw: bedplate, rounding', *ROUNDED[-1], round(s.volume/1e9, 3), flush=True); return s
def on_edge(e, f): return [f(e.position_at(t)) for t in (.02, .2, .4, .6, .8, .98)]
def bed_new():
    from shapely.geometry import Polygon, Point
    big = lambda a: max(a.solids(), key=lambda b: b.volume); s = tube_and_ring(); ROUNDED.clear(); loc = lambda l: (lambda p, inv=l.inverse(): (inv*Loc((p.X, p.Y, p.Z))).position)
    for v, wt in zip(WEBS, BED['wt']):
        l, r, w = station(v); up = v < .5; h = wt/2; at_ = loc(l); face = lambda e: all(abs(abs(p.Z)-h) < 1 for p in on_edge(e, at_)); rad = lambda e: [math.hypot(p.X, p.Y) for p in on_edge(e, at_)]
        web = _ext(_face(kit._circ(r-w/2, -h)), (0, 0, 2*h)).moved(l); d_ = Vector(math.cos(deg(P.tilt)), 0, -math.sin(deg(P.tilt)))
        s = soft(big(s+web), f'cross wall {wt:.0f} to the tube', 80, lambda e: face(e) and min(rad(e)) > r-w-60)
        if up:          # the ring round the bore, its middle where the axis of the shaft meets the wall
            n_ = Plane(l).z_dir; o_ = p0+d_*((l.position-p0).dot(n_)/d_.dot(n_)); br, bl = BED['brim']; s = big(s+Solid.make_cylinder(br, bl, Plane(origin=o_-d_*(bl/2), z_dir=d_)))          # along the shaft, like the bore
            s = soft(s, 'ring round the bore to the upper cross wall', 60, lambda e: face(e) and max(rad(e)) < br+60); bore = Solid.make_cylinder(550, 1500, Plane(origin=o_-d_*750, z_dir=d_)); a_ = loc(Plane(origin=o_, z_dir=d_).location)
        else: bore = cyl(550, 1500, -750).moved(l); a_ = at_
        s = big(s-bore); s = soft(s, f'edges of the bore in the cross wall {wt:.0f}', 15, lambda e: all(abs(math.hypot(p.X, p.Y)-550) < .5 and abs(p.Z) < 400 for p in on_edge(e, a_)) and e.length > 900)
        s = big(s-[_ext(_face(o), (0, 0, 2*h+40)).moved(l) for o in (kit._circ(75, -h-20, 0, r-w-255), kit._circ(55, -h-20, 0, -(r-w-255)))])          # hub cables to port, the grease lines, three by three, to starboard
        s = soft(s, f'edges of the hole 110 in the cross wall {wt:.0f}', 15, lambda e: all(abs(math.hypot(p.X, p.Y+r-w-255)-55) < .5 and abs(abs(p.Z)-h) < .5 for p in on_edge(e, at_)) and e.length > 100)
    cuts = []; q = 15.
    for x, z, sg, d, rim in HOLES_IN:
        l = side(x, z, 0, sg); w = wall_at(uvxz(x, z, sg)[1]); e_ = max(60., .4*d); r = min(24., rim*.6); at_ = loc(l); s = big(s+rev([(0, -w*.6), (d/2+e_, -w*.6), (d/2+e_, rim-r), (d/2+e_-r, rim), (0, rim)]).moved(l))
        s = soft(s, f'raised edge of the round hole {d} to the tube', 40 if rim >= 80 else rim*.5, lambda e: all(abs(math.hypot(p.X, p.Y)-d/2-e_) < 1 and abs(p.Z) < rim+60 for p in on_edge(e, at_)) and min(p.Z for p in on_edge(e, at_)) < rim-r-2 and max(p.Z for p in on_edge(e, at_)) < rim-r+.5 and e.length > 60)
        cuts.append(turned([(0, -400), (d/2+q, -400), (d/2+q, -w), ('r', d/2, -w+q), (d/2, rim-q), ('r', d/2+q, rim), (d/2+q, 400), (0, 400)]).moved(l))          # both edges round
    u, v, L, W, rim = OPENING; l = at(u, v); w = wall_at(v); at_ = loc(l); ov = lambda a, b: Polygon(oval(a, b)).exterior; O_ = ov(L+360, W+360); I_ = ov(L, W); on = lambda e, o: all(o.distance(Point(p.X, p.Y)) < 1.5 for p in on_edge(e, at_))
    s = big(s+prism(oval(L+360, W+360), w*.6+rim, -w*.6).moved(l)); s = soft(s, 'raised edge of the opening to the tube', 40, lambda e: on(e, O_) and max(p.Z for p in on_edge(e, at_)) < rim-3 and max(p.Z for p in on_edge(e, at_))-min(p.Z for p in on_edge(e, at_)) < 150 and e.length > 20)
    s = big(s-prism(oval(L, W), 700, -500).moved(l)); s = soft(s, 'edges of the opening', 15, lambda e: on(e, I_) and (all(abs(p.Z-rim) < 1 for p in on_edge(e, at_)) or all(p.Z < -w*.7 for p in on_edge(e, at_))))
    for c in cuts: s = big(s-c)
    s = big(s-bx(-6000, 6000, -6000, 6000, -3000, YB)); zf = YB+BED['ft']; flat = lambda e, a, b: all(abs(p.Z-zf) < 1 and a < math.hypot(p.X, p.Y) < b for p in on_edge(e, lambda p: p)) and e.length > 300
    s = big(s+_ext(_face(kit._circ(R1+160, YB), kit._circ(RFI, YB)), (0, 0, BED['ft'])))
    s = soft(s, 'tube to foot flange, inside: 50, more would lie under the washers on r 2,880', 50, lambda e: flat(e, RFI+100, 3040)); s = soft(s, 'tube to foot flange, outside: 50, more would run into the pockets of the drives', 50, lambda e: flat(e, 3120, R1+60))
    pocket = lambda a: (cyl(236, 90, YB-5), turned([(0, YB+80), (281, YB+80), ('g', 306, YB+105), (306, YB+280), (0, YB+280)]))          # the flange of the drive, r 280, stands inside the rounding of the ground
    s = big(s-[cyl(26, 300, YB-20).moved(polar(RFB, CUTA+360*i/FB)) for i in range(FB)]-nose_cuts()-[q_.moved(polar(RC, a)) for a in DRV for q_ in pocket(a)]); q = s.moved(Loc((0, 0, 0), (0, 0, -CUTA)))
    assert q.is_valid and 22e9 < q.volume < 29e9, f'the new bedplate came out wrong: {len(q.faces())} faces, {q.volume/1e9:.2f} m3, valid {q.is_valid}'; return q
NOSE = SH*Loc((FACE, 0, 0), (0, 90, 0))          # own z runs down the shaft from the joint face, own x points down
def nose_places(k): r, n, a = BED['studs'][k]; return [NOSE*Loc((0, 0, BED['tb']), (0, 0, 360*(i+a)/n))*Loc((r, 0, 0)) for i in range(n)]
def nose_cuts():
    """stud holes in the ring at the joint face, 6 wider than the stud. Nothing else is cut there: the back of the ring is milled flat out to where the corner begins, and nothing may cut into the corner"""
    b = BED; return [Solid.make_cylinder(b['ds']/2+3, b['tb']+20, Plane(origin=(r*math.cos(2*math.pi*(i+a)/n), r*math.sin(2*math.pi*(i+a)/n), -10))).moved(NOSE) for r, n, a in b['studs'] for i in range(n)]
def casting(add, ringed):
    paint = 'cast_iron_painted'
    def bed():
        T = Loc((0, 0, 0), (0, 0, -CUTA)); HL = SH*Loc((FACE, 0, 0), (0, 90, 0))
        nose = _ext(_face(kit._circ(1520), kit._circ(1180), *[kit._circ(30, 0, RNB*math.cos(2*math.pi*i/NB), RNB*math.sin(2*math.pi*i/NB)) for i in range(NB)]), (0, 0, 110)).moved(HL)
        foot = _ext(_face(kit._circ(R1+160, YB), kit._circ(RFI, YB), *[kit._circ(26, YB, RFB*math.cos(deg(CUTA+360*i/FB)), RFB*math.sin(deg(CUTA+360*i/FB))) for i in range(FB)]), (0, 0, 190))-[q.moved(polar(RC, a)) for a in DRV for q in (cyl(236, 90, YB-5), cyl(290, 200, 410))]
        s = body(0)-[body('in'), *door_prism(0), *[prism(oval(L, w), 400, -250).moved(at(u, v)) for u, v, L, w in WINS], bx(-6000, 6000, -6000, 6000, -3000, YB), *[cyl(290, 200, 410).moved(polar(RC, a)) for a in DRV]]
        q = _one((s+nose+foot).moved(T)); assert len(q.faces()) > (200 if NB else 150) and 7e9 < q.volume < 12e9, f'the bedplate came out wrong: {len(q.faces())} faces, {q.volume/1e9:.2f} m3'; return q
    add('bedplate', paint, bed_new if NEW else bed, [Loc((0, 0, 0), (0, 0, CUTA))], 'curved tubular bedplate from the nose joint down to the yaw bearing', '144 M48 to the yaw bearing inner ring', opened=('box', 1500, 5200, 0, 2600, -400, 900))
    # ribs along the back, collar behind the nose flange, gussets, rims round the doors
    def rib(y, t=20, h=85, a=.03, b=.955, n=46):
        vv = np.linspace(a, b, n); w = np.clip(np.minimum((vv-a)/.03, (b-vv)/.03), 0, 1); T_ = [xyz(crown(y, v, 6+(h-6)*q)) for v, q in zip(vv, w)]; B_ = [xyz(crown(y, v, -10)) for v in vv]
        return _ext(_face(_poly([(p[0], y-t, p[2]) for p in T_+B_[::-1]])), (0, 2*t, 0))
    for i, y in enumerate((-430, 430, -1180)): add(f'bedplate_rib_{i}', paint, (lambda y=y: rib(y)), what='cast rib along the back, stiffens the elbow against ovalling')
    add('bedplate_door_rim', paint, lambda: Compound(children=[_one((skin(-2, 48) & o)-i) for o, i in zip(door_prism(130), door_prism(0))]), what='thickened rim round the side doors, takes the stress past the opening')
    add('window_rim', paint, lambda: Compound(children=[_one(_all(ring_of(oval(L+110, w+110), oval(L, w), -22, 34)).solids()[0]) .moved(at(u, v)) for u, v, L, w in WINS]), what='thick rim round an oval window of the casting: 95 mm of metal where the wall is weakened')
    add('window_edge_rubber', 'rubber', lambda: Compound(children=[ring_of(oval(L-1, w-1), oval(L-28, w-28), 26, 48).moved(at(u, v)) for u, v, L, w in WINS]), what='rubber edge in a window, cables and sleeves pass here')
    def edge(sg):
        w, h, r = DOOR; q = _rr(w-26, h-26, r-13, 5); q = [(q[i][0]*(1-t)+q[(i+1) % len(q)][0]*t, q[i][1]*(1-t)+q[(i+1) % len(q)][1]*t) for i in range(len(q)) for t in ((0,) if math.dist(q[i], q[(i+1) % len(q)]) < 200 else (0, .33, .66))]
        pts = [xyz(side(x, DZ+z, 44, sg)) for x, z in q]; m0 = tuple((p+q_)/2 for p, q_ in zip(pts[0], pts[-1])); k = len(pts)//2; return _all(spipe([m0, *pts[:k]], 34), spipe([*pts[k-1:], m0], 34))
    add('door_edge_rubber', 'rubber', lambda: Compound(children=[edge(1), edge(-1)]), what='rubber edge on the door rim, against knocked shins and cut hoses', held='pressed on')
    F = SH*Loc((FACE, 0, 0), (0, 90, 0))
    add('nose_flange_gusset', paint, lambda: prism([(0, 0), (62, 0), (20, 260), (0, 260)], 34).moved(Loc((1305, 17, 110), (90, 0, 0))), [F*Loc((0, 0, 0), (0, 0, 360/28*(i+.5))) for i in range(28)], 'gusset between nose flange and tube, one between every three bolts')
    add('foot_gusset', paint, lambda: prism([(0, 0), (-150, 0), (-60, 330), (-36, 330)], 36).moved(Loc((3128, 18, 520), (90, 0, 0))), [polar(0, CUTA+360/44*(i+.5)) for i in range(44) if not 0 < 360/44*(i+.5) < SPAN], 'gusset inside, between foot flange and tube')
    # nose bolts
    B = [F*Loc((0, 0, 110), (0, 0, 360*i/NB))*Loc((RNB, 0, 0)) for i in range(NB)]; rnd = np.random.default_rng(5); TW = [l*Loc((0, 0, 0), (0, 0, float(rnd.uniform(0, 60)))) for l in B]
    add('nose_nut_cap', 'plastic_grey', lambda: rev([(28.6, 55.2), (35, 55.2), (35, 92), (31, 97), (0, 97), (0, 93), (28.6, 91)]), [l for i, l in enumerate(TW) if not 14 < i < 40 and i % 13 != 5], 'grease-filled cap over the stud end')
    # foot bolts, from inside the bedplate down into the inner ring
    rz = lambda: Loc((0, 0, 0), (0, 0, 17))
    if JOINT:
        ringed('foot_bolt', 'zinc_flake', lambda: cyl(24, 400, -340), FB, RFB, 520, what='stud M48 x 400 between the bedplate foot and the yaw ring', held='screwed into the ring; its nut tightened by torque and angle', skip=(PLUG_BOLT,)); ringed('foot_nut', 'zinc_flake', lambda: kit.nut(48).moved(Loc((0, 0, 8.3))), FB, RFB, 520, what='nut M48 of a foot stud, tightened from inside the bedplate', held='torque and angle')
        add('foot_bolt_plug', 'zinc_flake', lambda: less(cyl(24, 400, -340), tube(40, 20.5, 118, -341)), [polar(RFB, CUTA+360/FB*PLUG_BOLT, 520)], 'stud whose lower end is turned down to 41 mm: it keeps the plug of the upper row of balls; with 33 mm of thread it is tightened less than the others', 'screwed into the ring')
    else:
     ringed('foot_bolt', 'zinc_flake', lambda: kit.bolt(48, 350).moved(Loc((0, 0, 8.2))), FB, RFB, 520, what='M48 x 350 from the bedplate foot into the yaw ring', held='tensioned, assumed 1,000 kN', skip=(PLUG_BOLT,))
     add('foot_bolt_plug', 'zinc_flake', lambda: less(kit.bolt(48, 350).moved(Loc((0, 0, 8.2))), tube(40, 20.5, 103, -345)), [polar(RFB, CUTA+360/FB*PLUG_BOLT, 520)], 'M48 x 350 whose lower end is turned down to 41 mm: it holds with 50 mm of thread and keeps the plug of the upper row of balls', 'tensioned, assumed 1,000 kN')
    ringed('foot_washer', 'steel_machined', lambda: kit.washer(48), FB, RFB, 520, what='hardened washer'); ringed('foot_bolt_mark', 'paint_red', lambda: bx(-3, 3, 26 if JOINT else 8, 34, 46.8 if JOINT else 39.6, 48 if JOINT else 40.8), FB, RFB, 520, what='torque mark', cut=False)
    # dowels
    ringed('foot_dowel', 'steel_ground', lambda: rev([(0, -(d := 228 if JOINT else 200)), (26, -d), (30, 6-d), (30, 9.5), (29.5, 10), (0, 10)]), 6, 2950 if JOINT else 3060, 520, phase=1.25 if JOINT else 0., what='taper dowel, takes the shear', cut=False)
    # trunnions
    add('lifting_trunnion', paint, lambda: rev([(0, -30), (215, -30), (215, 20), (165, 42), (130, 60), (130, 185), (172, 190), (172, 225), (160, 232), (0, 232)]), [at(u, v) for u, v in ((.22, .15), (.78, .15), (TU, .935), (1-TU, .935))], 'trunnion: the casting hangs from these when it is turned and lifted')
    add('trunnion_ring_mark', 'steel_yellow', lambda: tube(173.5, 172.1, 24, 196), [at(u, v) for u, v in ((.22, .15), (.78, .15), (TU, .935), (1-TU, .935))], 'yellow: lifting point')
    # raised letters
    ST = {'G': [(4, 5, 3, 6, 1, 6, 0, 5, 0, 1, 1, 0, 3, 0, 4, 1, 4, 3, 2, 3)], 'J': [(1, 6, 4, 6), (3, 6, 3, 1, 2, 0, 1, 0, 0, 1)], 'S': [(4, 5, 3, 6, 1, 6, 0, 5, 0, 4, 1, 3, 3, 3, 4, 2, 4, 1, 3, 0, 1, 0, 0, 1)], '-': [(1, 3, 3, 3)], '4': [(3, 0, 3, 6, 0, 2, 4, 2)], '0': [(1, 0, 0, 1, 0, 5, 1, 6, 3, 6, 4, 5, 4, 1, 3, 0, 1, 0)], '1': [(1, 5, 2, 6, 2, 0)], '7': [(0, 6, 4, 6, 1, 0)], '2': [(0, 5, 1, 6, 3, 6, 4, 5, 4, 4, 0, 0, 4, 0)],
          '8': [(1, 3, 0, 4, 0, 5, 1, 6, 3, 6, 4, 5, 4, 4, 3, 3, 1, 3, 0, 2, 0, 1, 1, 0, 3, 0, 4, 1, 4, 2, 3, 3)], 'L': [(0, 6, 0, 0, 4, 0)], 'T': [(0, 6, 4, 6), (2, 6, 2, 0)], 'B': [(0, 3, 3, 3, 4, 4, 4, 5, 3, 6, 0, 6, 0, 0, 3, 0, 4, 1, 4, 2, 3, 3)], 'P': [(0, 0, 0, 6, 3, 6, 4, 5, 4, 4, 3, 3, 0, 3)], 'H': [(0, 0, 0, 6), (4, 0, 4, 6), (0, 3, 4, 3)], 'E': [(4, 6, 0, 6, 0, 0, 4, 0), (0, 3, 3, 3)], 'A': [(0, 0, 2, 6, 4, 0), (1, 2, 3, 2)]}
    def word(t, h, u, v):
        """raised letters of plain strokes, each set flat on the skin"""
        o = []; K = lambda q: o.append(weld_up(*q)); e = (at(u+.01, v).position-at(u-.01, v).position).length/.02; k = h/6; w = .17*h/2
        for i, c in enumerate(t):
            if c == ' ': continue
            l = at(u+(i-(len(t)-1)/2)*h*.82/e, v, 0, 90)
            w_ = []
            for q in ST[c]:
                q = [((q[j]-2)*k*.92, (q[j+1]-3)*k) for j in range(0, len(q), 2)]
                for (x0, y0), (x1, y1) in zip(q[:-1], q[1:]):
                    d = math.dist((x0, y0), (x1, y1)); a, b = (x1-x0)/d*w*.75, (y1-y0)/d*w*.75; nx, ny = -b/.75, a/.75; w_.append(prism([(x0-a+nx, y0-b+ny), (x0-a-nx, y0-b-ny), (x1+a-nx, y1+b-ny), (x1+a+nx, y1+b+ny)], 10, -3).moved(l))
            K(w_)
        return Compound(children=[z for x in o for z in x.solids()])
    add('casting_number', paint, lambda: Compound(children=word('GJS-400-18-LT', 95, *LT[0]).solids()+word('BP 07 2207', 95, LT[0][0], LT[0][1]+.05).solids()), what='material and casting number, cast in relief')
    add('heat_number', paint, lambda: Compound(children=word('HEAT 4471', 60, LT[0][0], LT[0][1]+.09).solids()+word('GJS-400-18-LT', 95, *LT[1]).solids()), what='heat number, cast in relief')

OCC = []; LT = [(.305, .405), (.663, .46)]
def blocked(p, r, stairs=True):
    x, y, z = p; a = abs(y); up_ = z > 1300 and a < 1850
    if not NEW and a > 1400 and abs(x) < 1032+r and 1368-r < z < 3032+r: return True                                    # side doors
    if up_ and x > -4900 and (a < 455+r or -1225-r < y < -590+r): return True                               # cable ladder, pipes
    if stairs and up_ and 950-r < y < 1660+r and x > -3400: return True                                     # stair
    if y > 1400 and 190-r < x < 650+r and 2850 < z < 4750: return True                                      # ladder of the auxiliary cables (electrical)
    if y > 1400 and -740-r < x < -380+r and 2900 < z < 4950: return True                                     # ladder of the hub cables (electrical)
    if y < -1400 and -870-r < x < -420+r and 2850 < z < 4100: return True                                   # drop ladder of the export cables (electrical)
    return any((x-q[0])**2+(y-q[1])**2+(z-q[2])**2 < (r+q[3])**2 for q in OCC)
def place(u, v, r, small=False, tries=170):
    """the nearest free spot on the skin for something of radius r; keeps it"""
    c = at(u, v).position; ku = .01/max(1., (at(u+.01, v).position-c).length); kv = .01/max(1., (at(u, v+.01).position-c).length)
    for k in range(tries):
        q = 26*math.sqrt(k)*(1+r/160); a = k*2.4; u1, v1 = u+q*math.cos(a)*ku, v+q*math.sin(a)*kv
        if not .075 < v1 < .945: continue
        p = xyz(at(u1, v1))
        if not blocked(p, r, not small): OCC.append((*p, r)); return u1, v1
    return None
def spots(L, r, small=False): return [(*q, *x[2:]) for x in L for q in (place(x[0], x[1], r, small),) if q]
def reserve(pts, r):
    for p in pts: OCC.append((*p, r))
def machined(f):
    """flat faces square to the shaft or to the tower axis: milled, not painted"""
    if f.geom_type != GeomType.PLANE: return False
    n = f.normal_at(f.center()); d = (Loc((0, 0, 0), (0, 0, -CUTA))*SH*Loc((1, 0, 0))).position-(Loc((0, 0, 0), (0, 0, -CUTA))*SH).position; return abs(n.Z) > .98 and f.center().Z < 700 or abs(n.dot(d)) > .98
BARE['bedplate'] = machined
def top_only(z): return lambda f: f.geom_type == GeomType.PLANE and abs(f.center().Z-z) < .5
def run_uv(pts, h, n=9):
    """points over the skin along straight lines in (u, v)"""
    o = []
    for (u0, v0), (u1, v1) in zip(pts[:-1], pts[1:]): o += [(u0+(u1-u0)*t, v0+(v1-v0)*t) for t in np.linspace(0, 1, n)[(1 if o else 0):]]
    return o
def castmore(add):
    """what the foundry and the machine shop left on it, covers, pads with brackets, conduits in clips"""
    paint = 'cast_iron_painted'; g = 'on the bedplate: '; rng = np.random.default_rng(11)
    # conduits along the flanks and round the casting, each in clips
    CD = [([(.285, .10), (.285, .475)], 25), ([(.270, .10), (.270, .47)], 25), ([(.255, .13), (.255, .47)], 20), ([(.715, .10), (.715, .445)], 25), ([(.732, .10), (.732, .44)], 32), ([(.36, .155), (.42, .155)], 25), ([(.645, .15), (.60, .15), (.60, .16)], 20), ([(.212, .52), (.33, .52)], 20), ([(.67, .505), (.788, .505)], 20), ([(.378, .76), (.378, .945)], 32), ([(.365, .76), (.365, .945)], 25), ([(.633, .66), (.633, .945)], 32)]
    CD = [(p, d) for p, d in CD if len(p) == 2]; mt = ('hose_black', 'galvanised', 'cable_black', 'galvanised')
    for i, (p, d) in enumerate(CD):
        q = run_uv(p, 0, 11); reserve([xyz(at(u, v)) for u, v in run_uv(p, 0, 80)], 30); reserve([xyz(at(*p[0])), xyz(at(*p[1]))], 80); L = [at(u, v) for u, v in q]; round_ = abs(p[0][0]-p[1][0]) > .02; hh = kit.clip_height(d)
        add(f'flank_conduit_{i}', mt[i % 4], lambda q=q, d=d, hh=hh: spipe([xyz(at(u, v, hh+(3 if k % 2 else 0))) for k, (u, v) in enumerate(q)], d), what=g+'conduit with sensor and lamp cables')
        n = max(4, int(math.dist(xyz(L[0]), xyz(L[-1]))/330)); S_ = [at(p[0][0]+(p[1][0]-p[0][0])*t, p[0][1]+(p[1][1]-p[0][1])*t, hh, 90 if round_ else 0) for t in np.linspace(.03, .97, n)]
        dv = 58/max(1e-3, (at(p[0][0], p[0][1]+.005).position-at(p[0][0], p[0][1]).position).length/.005); du = 58/((at(p[0][0]+.005, p[0][1]).position-at(p[0][0], p[0][1]).position).length/.005); E_ = [(p[0][0]-(du if p[0][0] < p[1][0] else -du if round_ else 0), p[0][1]-(0 if round_ else dv)), (p[1][0]+(du if p[0][0] < p[1][0] else -du if round_ else 0), p[1][1]+(0 if round_ else dv))]
        add(f'flank_end_box_{i}', 'plastic_grey', lambda: kit.junction_box(110, 90, 62), [at(u, v, 0, 90 if round_ else 0) for u, v in E_], g+'small box at the end of a conduit')
        add(f'flank_clip_{i}', 'galvanised', lambda d=d: kit.p_clip(d), S_, g+'clip of the conduit, one screw'); b_ = kit._bs(d); t_ = max(1.6, .035*d); CLIPS[i] = (b_, 1.6*b_+t_, [l*Loc((0, d/2+.05+t_+1.4*b_, t_-hh)) for l in S_])
    add('parting_line', paint, lambda: _all(*[spipe([xyz(at(u, v, -1)) for v in np.linspace(.03, .97, 12)], 9) for u in (.235, .765)]), what=g+'seam where the two halves of the mould met, dressed down')
    TR_ = [(.22, .15), (.78, .15), (TU, .935), (1-TU, .935)]; reserve([xyz(at(*q)) for q in TR_], 215); reserve([xyz(at(u+k*.013, v+d)) for u, v in LT for k in range(-3, 4) for d in (0, .05, .09)], 95)
    RS = spots([(.40, .17), (.60, .24), (.37, .62), (.62, .74), (.30, .40)], 130); add('riser_scar', 'cast_iron', lambda: rev([(0, -4.5), (118, -4.5), (122, 3), (0, 4)]), [at(u, v) for u, v in RS], g+'ground stub of a riser, painted over later than the rest', coat=(.52, .55, .56))
    # hand holes with bolted covers
    HC = [(.345, .22), (.655, .20), (.32, .655), (.68, .66), (.385, .80), (.60, .86)]; HC = spots(HC, 220); H_ = [at(u, v) for u, v in HC]
    add('core_cover_seat', paint, lambda: rev([(0, -14), (209, -14), (205, 14), (198, 20), (0, 20)]), H_, g+'raised seat of a core hole'); BARE['core_cover_seat'] = top_only(20)
    add('core_cover_gasket', 'rubber', lambda: tube(186, 120, 2.8, 20.1), H_, g+'gasket'); add('core_cover', 'steel_painted', lambda: rev([(0, 23), (185, 23), (185, 35), (182, 38), (130, 38), (122, 46), (0, 46)]), H_, g+'cover over a core hole, taken off for inspection')
    add('core_cover_bolt', 'zinc_flake', lambda: _all(*[q.moved(Loc((160*math.cos(a), 160*math.sin(a), 38), (0, 0, 33*i))) for i, a in enumerate(np.arange(10)*math.pi/5) for q in (kit.washer(16), kit.bolt(16, 36).moved(Loc((0, 0, 2.75))))]), H_, g+'M16 of the cover'); add('core_cover_handle', 'galvanised', lambda: kit.handle(150).moved(Loc((0, 0, 46))), H_, g+'handle of the cover')
    # machined pads, half of them with a bracket on
    PD = [(.30, .13, 1), (.30, .29, 0), (.27, .40, 1), (.265, .30, 0), (.70, .13, 1), (.735, .30, 1), (.73, .42, 0), (.315, .50, 1), (.685, .52, 1), (.36, .72, 0), (.27, .93, 1), (.73, .93, 1), (.35, .92, 0), (.65, .92, 1), (.41, .35, 0), (.585, .42, 0), (.42, .90, 0)]
    PD = spots(PD, 165)
    def pad(): return _one(prism(_rr(260, 180, 24), 32, -8)-[cyl(8.6, 40, 2, x, y) for x in (-95, 95) for y in (-58, 58)])
    add('cast_pad', paint, pad, [at(u, v) for u, v, _ in PD], g+'raised pad, milled flat, with four tapped holes'); BARE['cast_pad'] = top_only(24)
    add('pad_plug', 'plastic_red', lambda: _all(*[rev([(0, 24.1), (13, 24.1), (13, 27), (0, 29)]).moved(Loc((x, y, 0))) for x in (-95, 95) for y in (-58, 58)]), [at(u, v) for u, v, b in PD if not b], g+'plugs in tapped holes not in use')
    BK = [at(u, v) for u, v, b in PD if b]
    add('pad_bracket', 'galvanised', lambda: _all(_one(prism(_rr(250, 170, 14), 12, 24.1)-[cyl(9, 60, 0, x, y) for x in (-95, 95) for y in (-58, 58)]), prism([(-60, 36.2), (60, 36.2), (34, 150), (-34, 150)], 10).moved(Loc((0, 5, 0), (90, 0, 0))), bx(-45, 45, -70, 70, 150.1, 160)), BK, g+'bolted bracket')
    add('pad_bolt', 'zinc_flake', lambda: _all(*[q.moved(Loc((x, y, 36.1), (0, 0, x+y))) for x in (-95, 95) for y in (-58, 58) for q in (kit.washer(16), kit.bolt(16, 36).moved(Loc((0, 0, 2.75))))]), BK, g+'M16 of a bracket')
    # rounded cast ribs along the flanks and round the belly
    add('flank_rib', paint, lambda: _all(*[spipe([xyz(at(u, v, 2)) for v in np.linspace(.035, b, 9)], 74) for u, b in ((.195, .60), (.805, .60), (.15, .90), (.85, .90), (.0, .93))]), what=g+'cast rib along the flank, rounded'); add('belly_rib', paint, lambda: _all(*[spipe([xyz(at(u, v, 2)) for u in np.linspace(-.145, .145, 9)], 66) for v in (.20, .42, .66)]), what=g+'cast rib across the belly')
    # tags, socket box, fire detector, telephone at the side doors
    TG = spots([(.33, .20), (.36, .47), (.30, .54), (.345, .70), (.355, .78), (.67, .28), (.66, .55), (.65, .72), (.28, .19), (.265, .47), (.725, .47), (.38, .88), (.62, .92)], 60, True); add('casting_tag', 'label_yellow', lambda: kit.data_plate(90, 52), [at(u, v, 0, 90+float(rng.uniform(-3, 3))) for u, v in TG], g+'number plate of a hand hole, sensor or pad')
    SX = [at(*q, 0, 90) for q in spots([(.30, .80), (.375, .74), (.70, .80)], 150)]; add('socket_box', 'plastic_grey', lambda: _all(kit.plate(180, 260, 84, 16), kit.plate(176, 256, 10, 14).moved(Loc((0, 0, 84.1))), *[rev([(0, 94.2), (38, 94.2), (38, 112), (34, 116), (0, 116)]).moved(Loc((0, y, 0))) for y in (-70, 55)], *[kit.gland(20).moved(Loc((x, -130, 40), (90, 0, 0))) for x in (-40, 40)]), SX, g+'socket box for hand lamps and tools'); add('socket_lid', 'cable_blue', lambda: _all(*[rev([(0, 116.1), (42, 116.1), (42, 124), (36, 130), (0, 130)]).moved(Loc((0, y, 0))) for y in (-70, 55)]), SX, g+'spring lids of the sockets')
    SM = [at(*q) for q in spots([(.655, .44), (.44, .97), (.30, .60)], 90, True)]; add('smoke_head', 'paint_white', lambda: rev([(0, 0), (58, 0), (58, 22), (50, 26), (50, 44), (34, 60), (0, 62)]), SM, g+'heat detector')
    # life line over the top
    LV = [.1125, .2025, .2925, .3375] if not NEW else [.13, .2, .27, .3375]; add('lifeline_post', 'stainless', lambda: weld_up(bx(-50, 50, -50, 50, .1, 10), rod((0, 0, 9), (0, 0, 231), 22), Solid.make_torus(17, 6, Plane(origin=(0, 0, 250), z_dir=(1, 0, 0)))), [crown(620, v) for v in LV], g+'post of the life line'); add('lifeline_bolt', 'stainless', lambda: _all(*[kit.bolt(12, 30).moved(Loc((x, y, 10))) for x in (-34, 34) for y in (-34, 34)]), [crown(620, v) for v in LV], g+'M12 of a life line post, tapped in the casting'); add('lifeline_wire', 'stainless', lambda: _all(*[spipe([xyz(crown(620, a, 243.3)), xyz(crown(620, (a+b)/2, 232)), xyz(crown(620, b, 243.3))], 8) for a, b in zip(LV[:-1], LV[1:])]), what=g+'life line: clip on before stepping onto the casting')
    # painted numbers and pointers of the machine shop, centre punch marks
    add('level_block', 'steel_ground', lambda: bx(-60, 60, -40, 40, .1, 26), [at(.44, .86), at(.56, .14)], g+'ground block for the spirit level when the nacelle is set')

# ====================================================================== yaw bearing, gear, brakes
def tooth(m, n, b):
    r = m*n/2; q = [];
    for h, w in ((-1.0*m, 1.98), (-.75*m, 1.8), (0, 1.571), (.5*m, 1.22), (.92*m, .84), (m, .76)): q.append((h+m, w*m/2))
    return prism(q+[(x, -y) for x, y in q[::-1]], b)
def yawdeck(add, ringed, HALF, SECT, T0):
    rows = (121.5, 238.5) if JOINT else (YB*.36, 225.); TOPO = YB-25 if JOINT else YB-40          # 118.8 and 225: both races whole in both rings, 13 mm of steel between them, 18 mm of lip above the upper one
    def groove():
        o = []
        for z in rows: o.append(rev([(RY+BD*.515*math.cos(t), z+BD*.515*math.sin(t)) for t in np.linspace(0, 2*math.pi, 20, endpoint=False)]))
        return o
    FILL = [(z, 360/FB*k) for z, k in zip(rows, (122 if JOINT else 112, PLUG_BOLT))]          # height and place of the holes for the balls
    holed = lambda R, r, z0, z1, n, rb, d, a0=0.: _ext(_face(kit._circ(R, z0), kit._circ(r, z0), *[kit._circ(d/2, z0, rb*math.cos(deg(a0+360*i/n)), rb*math.sin(deg(a0+360*i/n))) for i in range(n)]), (0, 0, z1-z0))
    NB1 = 144; RB1 = 3150. if JOINT else 3190.
    add('yaw_brake_disc', 'steel_machined', lambda: holed(3225. if JOINT else RT+40, RT-880, 0, DISC, NB1, RB1, 52), [T0], 'yaw brake disc, clamped under the outer ring', 'yaw bearing bolts', 'tower_top', opened=SECT)
    add('yaw_ring_fixed', 'steel_ground', lambda: _one((holed(RO, RY+4, DISC, 140, NB1, RB1, 48.2)+holed(RO, RY+4, 140, 270, 0, RB1, 52)+holed(3200., RY+4, 270, TOPO, 0, RB1, 52) if JOINT else holed(RO, RY+4, DISC, YB-40, NB1, RB1, 52))-groove()), [T0], 'yaw bearing outer ring with external gear, bolted to the tower', '144 M48', 'tower_top', opened=SECT)
    add('yaw_ring_moving', 'steel_ground', lambda: _one(holed(RY-4, RI, 55, YB, FB, RFB, 48.2)-groove()-[rod((RI-20, 0, z), (RY, 0, z), BD/2+.5).moved(polar(0, a)) for z, a in FILL]), [T0], 'yaw bearing inner ring, turns with the nacelle', '144 M48', opened=SECT)
    # the balls go in one by one through a hole from inside, one for each row, over port and starboard, where the wind loads the ring least; each hole lies on a place of a foot bolt, so that no wall between two bolts is weakened
    for j, (z, a) in enumerate(FILL):
        add(f'yaw_ring_plug_{j}', 'steel_ground', lambda z=z: less(rod((RI+.3, 0, z), (RY-4.5, 0, z), BD/2+.3), cyl((24.1, 20.8)[z > 150], 400, 0, RFB, 0), groove()), [T0*polar(0, a)], 'plug of the hole through which the balls of a row went in, its end ground as part of the race', ('pinned from below', 'the plain end of a foot bolt passes through it and keeps it')[j])
    add('yaw_ring_plug_pin', 'steel_machined', lambda: cyl(24, 114, 55.3, RFB, 0), [T0*polar(0, FILL[0][1])], 'pin that keeps the lower plug; it sits in the end of a bolt hole, below the bolt', 'driven in, its edge caulked')
    if JOINT: ringed('yaw_ring_bolt', 'zinc_flake', lambda: kit.bolt(48, 300).moved(Loc((0, 0, -178.2), (180, 0, 0))), NB1, RB1, 0, node='tower_top', what='M48 x 300 from below through tower flange and brake disc into the outer ring', held='screwed 82 mm into the ring; tightened by torque and angle')
    else: ringed('yaw_ring_bolt', 'zinc_flake', lambda: kit.bolt(48, 380).moved(Loc((0, 0, 8.2))), NB1, RB1, YB-40, node='tower_top', what='M48 through outer ring and brake disc into the tower flange', held='tensioned')
    ringed('yaw_ring_washer', 'steel_machined', lambda: _one(tube(46 if JOINT else 45, 25.9, 8.1)), NB1, RB1, -178.15 if JOINT else YB-40, node='tower_top', what='hardened washer')
    # teeth, a film of grease pushed to the ends
    n = NT; at0 = [360*i/n for i in range(n)]; ins = lambda a: 0 < (a-CUTA) % 360 < SPAN
    add('yaw_gear_tooth', 'steel_ground', lambda: tooth(M, NT, 200).moved(Loc((0, 0, 70))), [polar(RO, a) for a in at0 if not ins(a)], f'external yaw gear, module 28, {NT} teeth', 'milled in the ring', 'tower_top', opened='whole')
    add('yaw_gear_tooth_lifted', 'steel_ground', lambda: tooth(M, NT, 200).moved(Loc((0, 0, 70))), [polar(RO, a) for a in at0 if ins(a)], f'external yaw gear, module 28, {NT} teeth', 'milled in the ring', 'tower_top', opened='drop')
    def smear():
        return Compound(children=[rev([(0, 0), (8, 0), (9, 3), (6, 8), (0, 9)]).moved(Loc((x, y, 270.1 if up else 69.9), (0 if up else 180, 0, 0))) for x, y, up in ((10, 22, 1), (32, 18, 1), (20, -21, 1), (39, -13, 1), (25, 0, 1), (12, 21, 0), (29, -17, 0))])
    add('gear_grease', 'grease', smear, [polar(RO, a) for i, a in enumerate(at0) if not ins(a)], 'open-gear grease pressed out to the tooth ends', 'sticks', 'tower_top', opened='whole')
    nb = 160 if JOINT else int(2*math.pi*RY/(BD*1.35)); BS = (FILL[0][1]+180/nb) % (360/nb)-180/nb; assert abs((FILL[1][1]-BS+180/nb) % (360/nb)-180/nb) < .01, 'no ball before the upper filling hole'          # turned so that a ball stands exactly before each filling hole
    for j, z in enumerate(rows): ringed(f'yaw_ball_{j}', 'bearing_steel', lambda: Solid.make_sphere(BD/2), nb, RY, z, shift=BS, what='yaw bearing ball, 100Cr6')
    sp_ = [(r, RY*math.sin(math.pi/nb)-math.sqrt((BD/2)**2-max(0., r-RY*(1-math.cos(math.pi/nb)))**2)-.5) for r in (0., 6., 12., 18., 24., 30.)]          # hollow faces that follow the ball, 0.5 clear: the row needs about 22 of play for its last ball, 160 spacers leave more
    for j, z in enumerate(rows): ringed(f'yaw_ball_spacer_{j}', 'plastic_black', lambda: rev([(r, -h) for r, h in sp_]+[(r, h) for r, h in sp_[::-1]] if JOINT else [(0, -13), (30, -17), (30, 17), (0, 13)]).moved(Loc((0, 0, 0), (90, 0, 0))), nb, RY, z, shift=180/nb+BS, what='spacer between two balls')
    add('yaw_seal_top', 'rubber', lambda: rev([(RY-3.5, YB-39), (RY+3.5, YB-39), (RY+3.5, YB-33), (RY+22, YB-25), (RY+20, YB-21), (RY+2, YB-27), (RY-3.5, YB-19)]).moved(Loc((0, 0, TOPO-YB+40))), [T0], 'double lip seal of the yaw bearing', 'pressed in a groove', opened=SECT)
    add('yaw_seal_bottom', 'rubber', lambda: rev([(RY-3.8, 57), (RY-1, 60), (RY+1, 60), (RY+3.8, 57), (RY+3.8, 60), (RY+1.6, 63.5), (RY+3.8, 67), (RY+3.8, 70), (RY+1, 67), (RY-1, 67), (RY-3.8, 70), (RY-3.8, 67), (RY-1.6, 63.5), (RY-3.8, 60)]).moved(Loc((0, 0, -1.8 if JOINT else 0))), [T0], 'seal in the gap below the balls, with two lips on each ring', 'sprung between the two rings', 'tower_top', opened=SECT)
    # ring plate for the drives and its ribs
    def yplate():
        s = tube(RC+330, R1+161, 80, YB)
        if JOINT:          # no drive stands from 162 to 198 and from 342 to 18 degrees and beyond: there only a narrow rim is left, 225 wide
            for a in (180, 0): s = s-_ext(_face(_poly([(r*math.cos(deg(a+q)), r*math.sin(deg(a+q)), YB-10) for r, Q in ((3576, np.linspace(-24, 24, 13)), (4000, np.linspace(26, -26, 13))) for q in Q])), (0, 0, 100))
        return s-[cyl(236, 100, YB-5).moved(polar(RC, a)) for a in DRV]-[cyl(r_, 100, YB-5).moved(l) for r_, l in ((41, polar(RO+95, 175)), (41, polar(RO+95, 185)), (25.5, polar(RO+5*M+1, 171)), (25.5, polar(RO+5*M+1, 189)), (14.5, polar(RO+M+3*M+4, 152)), (10, polar(RO+M+2.6*M, 28)*Loc((40, 0, 0))))]
    add('yaw_drive_ring', 'steel_painted', lambda: _one(yplate()).moved(Loc((0, 0, 0), (0, 0, -CUTA))), [T0], 'ring plate that carries the yaw drives', 'welded to the bedplate foot', opened=SECT)
    gus = lambda: prism([(3372, 0), (3805, 0), (3805, 50), (3420, 180), (3372, 180)], 25).moved(Loc((0, 12.5, 410), (90, 0, 0)))
    add('drive_ring_gusset', 'steel_painted', gus, [polar(0, a) for a in GUS if not ins(a)], 'gusset on the ring plate'); add('drive_ring_gusset_lifted', 'steel_painted', gus, [polar(0, a) for a in GUS if ins(a)], 'gusset on the ring plate', opened='drop')
    # brake carrier ring inside the foot, calipers over the disc
    NC = 32; RK = 2560.
    CBX = (-165, -100, 33)          # rows of the screws that hang a caliper
    add('caliper_carrier', 'steel_painted', lambda: _one(rev([(2330, YB+4), (RFI-2, YB+4), (RFI-2, 500), (RFI-38, 500), (RFI-38, YB+54), (2330, YB+54)])-[q.moved(polar(0, 360/NC*i)) for i in range(NC) for q in [cyl(18, 80, YB, RK+x, y) for x in CBX for y in (-193, 193)]]), [T0], 'ring that holds the yaw brakes, bolted into the foot of the bedplate', '96 M36 through its rim', opened=SECT)
    ringed('carrier_bolt', 'zinc_flake', lambda: kit.bolt(36, 90).moved(Loc((0, 0, 0), (0, -90, 0))), 96, RFI-44.6, 448, phase=3.75, what='M36 10.9, rim of the caliper carrier to the foot flange', cut=False)
    ringed('carrier_bolt_washer', 'steel_machined', lambda: kit.washer(36).moved(Loc((0, 0, 0), (0, -90, 0))), 96, RFI-38, 448, phase=3.75, what='washer', cut=False)
    ringed('carrier_gusset', 'steel_painted', lambda: _all(*[prism([(0, 0), (0, 100), (-30, 100), (-330, 12), (-330, 0)], 20).moved(Loc((0, 0, 0), (0, 0, q))*Loc((RFI-38, 10, YB+54), (90, 0, 0))) for q in (0,)]), 32, 0, 0, phase=5.625, what='gusset of the carrier', cut=False)
    # caliper: upper and lower body with pistons, bridge, pads. Own x outwards, y along the ring, z from tower flange
    PXY = [(x, y) for x in (-30, 96) for y in (-128, 0, 128)]          # six pistons a side in two rows: 160 bar on 116 mm press 1,010 kN on the disc
    up = lambda: _one(prism([(-170, -215), (150, -215), (170, -195), (170, 195), (150, 215), (-170, 215), (-195, 190), (-195, -190)], 218, 116)-[cyl(59, 150, 60, x, y) for x, y in PXY])
    lo = lambda: _one(prism([(-170, -215), (150, -215), (170, -195), (170, 195), (150, 215), (-170, 215), (-195, 190), (-195, -190)], 86, -122)-[cyl(59, 70, -80, x, y) for x, y in PXY])
    add_c = lambda nm, mat, f, what, cut=True, **q: ringed('caliper_'+nm, mat, f, NC, RK, 0, what=what, cut=cut, phase=0, **q)
    add_c('upper', 'steel_yellow', up, 'upper half of the yaw brake caliper: holds the nacelle, slips on purpose while yawing'); add_c('lower', 'steel_yellow', lo, 'lower half of the caliper, under the disc')
    ringed('caliper_bridge', 'steel_yellow', lambda: cube(-262, -195.3, -188, 188, -122, 333), NC, RK, 0, what='bridge between the halves, inside the disc\'s edge')
    ringed('caliper_piston', 'steel_ground', lambda: _all(*[rev([(0, 72), (58, 72), (58, 200), (40, 200), (40, 96), (0, 96)]).moved(Loc((x, y, 0))) for x, y in PXY], *[rev([(0, -78), (58, -78), (58, -34), (0, -34)]).moved(Loc((x, y, 0))) for x, y in PXY]), NC, RK, 0, what='hydraulic pistons, six above and six below the disc')
    ringed('caliper_piston_seal', 'rubber', lambda: _all(*[rev([(58.1, z), (58.9, z), (58.9, z+8), (58.1, z+8)]).moved(Loc((x, y, 0))) for x, y in PXY for z in (125, 150, -60)]), NC, RK, 0, what='piston seals')
    ringed('caliper_pad', 'steel_bare', lambda: _all(cube(-95, 160, -200, 200, 58, 71.9), cube(-95, 160, -200, 200, -33.9, -20)), NC, RK, 0, what='backing plates of the brake pads'); ringed('caliper_lining', 'plastic_black', lambda: _all(*[cube(-90, 155, y, y+128, z, z+17.5) for y in (-195, -64, 67) for z in (40.3, -19.8)]), NC, RK, 0, what='brake linings, 17 mm new', coat=(.16, .13, .11))
    ringed('caliper_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(33, 200).moved(Loc((x, y, YB+54))) for x in CBX for y in (-193, 193)]), NC, RK, 0, what='M33 that hang the caliper from the carrier', cut=False)
    ringed('caliper_piston_cover', 'steel_machined', lambda: _all(*[rev([(0, 0), (60, 0), (60, -9), (52, -14), (0, -14)]).moved(Loc((x, y, -122))) for x, y in PXY], *[kit._hexc(13, 6).moved(Loc((x+44*math.cos(a), y+44*math.sin(a), -122-14), (180, 0, 0))) for x, y in PXY for a in np.arange(6)*math.pi/3]), NC, RK, 0, what='screwed covers over the lower pistons', cut=False)
    ringed('caliper_bridge_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(30, 100, 'socket').moved(Loc((-262, y, z), (0, -90, 0))) for y in (-140, -47, 47, 140) for z in (-76, 210, 285)]), NC, RK, 0, what='socket screws of the bridge', cut=False)
    ringed('caliper_dust_tray', 'galvanised', lambda: weld_up(_one(cube(-90, 150, 226, 258, -110, -52)-cube(-87, 147, 229, 255, -107, 0)), cube(-60, 120, 215.2, 227, -110, -100)), NC, RK, 0, what='tray that catches brake dust, emptied at every service', cut=False)
    ringed('caliper_dust_brush', 'plastic_black', lambda: _all(cube(-90, 150, 215.2, 225, -52, -14), cube(-90, 150, 215.2, 225, 54, 130)), NC, RK, 0, what='brushes that wipe the disc behind the pads', cut=False)
    # hydraulic ring main with a tee and two hoses at every caliper
    RM = 2240.; arc = lambda r, z, d, w=None, a0=0., a1=360.: (_sweep(Wire([Edge.make_circle(r, Plane(origin=(0, 0, z)))]), d, w) if a1-a0 >= 360 else _sweep(Wire([Edge.make_circle(r, Plane(origin=(0, 0, z)), a0, a1)]), d, w))
    # each ring is made of as many pieces as there are tees and ends in their middle: a tee is pushed whole over one piece, the next piece is laid in, and the tee slides back over the joint
    for nm, y0, z in (('', -60, 412), ('_return', 60, 440)):
        w = ('pressure', 'return')[z > 420]
        ringed('brake_ring_pipe'+nm, 'stainless', lambda y0=y0, z=z: arc(RM, z, 16, 2, math.degrees(y0/RM)-360/NC+.006, math.degrees(y0/RM)-.006).moved(Loc((-RM, 0, 0))), NC, RM, 0, what=f'piece of the {w} ring of the yaw brakes, from tee to tee', held='clamps on the carrier', cut=False)
        ringed('brake_ring_tee'+nm, 'zinc_flake', lambda y0=y0, z=z: _one(kit._hexc(30, 46, -23, True).moved(Loc((0, y0, z), (90, 0, 0)))-rod((0, y0-30, z), (0, y0+30, z), 8.05)), NC, RM, 0, what=f'tee in the {w} ring: joins two pieces of pipe and feeds a caliper', cut=False)
    half = lambda a, b: _one(cube(a, b, -14, 14, 398, 454)-[rod((0, -20, z), (0, 20, z), 8.05) for z in (412, 440)]-rod((-30, 0, 426), (30, 0, 426), 3.05))
    ringed('brake_ring_clamp', 'plastic_grey', lambda: _all(half(.1, 16), cube(-12, 96, -14, 14, 392, 397.9)), 32, RM, 0, phase=5.625, what='outer half of a clamp of the brake pipes, on a flat bar from the carrier', cut=False)
    ringed('brake_ring_clamp_half', 'plastic_grey', lambda: half(-16, -.1), 32, RM, 0, phase=5.625, what='inner half of a clamp of the brake pipes, put on when the pipes lie in the outer half', held='one M6', cut=False)
    ringed('brake_ring_clamp_screw', 'stainless', lambda: kit.bolt(6, 26).moved(Loc((-16.1, 0, 426), (0, -90, 0))), 32, RM, 0, phase=5.625, what='M6 that closes a pipe clamp, between the two pipes', cut=False)
    ringed('caliper_hose', 'hose_black', lambda: _all(bend_hose([(0, -60, 428), (0, -62, 470), (60, -80, 500), (130, -100, 470), (150, -100, 385)], 14), bend_hose([(0, 60, 456), (0, 62, 500), (70, 85, 520), (140, 100, 470), (150, 100, 385)], 14)), NC, RM, 0, what='hoses from the ring pipe to one caliper, slack for its movement', cut=False)

# ====================================================================== drives
def gear(r, n, m, b, bore): return _one(_ext(_face(_poly(_gp(r, n, m)), kit._circ(bore)), (0, 0, b)))
def _gp(r, n, m, s=1):
    q = []; g = 2*math.pi/n
    for i in range(n):
        for R, k in ((r-s*1.2*m, -.30), (r, -.245), (r+s*.6*m, -.17), (r+s*.9*m, -.12), (r+s*.9*m, .12), (r+s*.6*m, .17), (r, .245), (r-s*1.2*m, .30)): q.append((R*math.cos(g*(i+k)), R*math.sin(g*(i+k)), 0))
    return q
def mesh_turn(a, n=14):
    """turns the pinion so that a gap of it stands over a ring tooth"""
    p = 360/NT; d = (a/p-round(a/p))*-p; return 180/n-math.degrees(deg(d)*(RO+M)/(n/2*M))
def drives(add, HALF):
    D = [polar(RC, a) for a in DRV]; ph = lambda l, t: l*Loc((0, 0, 0), (0, 0, t)); w = 'yaw drive: '
    def one(name, mat, f, what, cut=True, **q): add(name, mat, f, D, w+what, opened=HALF if cut else 'whole', **q)
    pin = lambda t=0: gear(7*M, 14, M, 200, 60).moved(Loc((0, 0, 70), (0, 0, t)))
    add('yaw_pinion_0', 'steel_ground', lambda: pin(mesh_turn(DRV[0])), D[:1], w+'pinion, 14 teeth, module 28', opened=HALF); add('yaw_pinion', 'steel_ground', pin, [ph(l, mesh_turn(a)) for l, a in zip(D[1:], DRV[1:])], w+'pinion, 14 teeth, module 28', opened='whole')
    one('drive_output_shaft', 'steel_machined', lambda: rev([(0, 26), (47, 26), (50, 29), (50, 69), (59.9, 69), (59.9, 271), (112, 271), (112, 540), (100, 560), (100, 603.9), (0, 603.9)]), 'output shaft with the pinion on it')
    one('drive_pinion_nut', 'steel_machined', lambda: _one(kit._hexc(145, 28, 31.8, True)-cyl(50.05, 60, 20)), 'nut M100 under the pinion'); one('drive_pinion_washer', 'steel_machined', lambda: tube(85, 50.6, 8.9, 60), 'washer between pinion and nut: the pinion slides on from below up to the shoulder of the shaft')
    one('drive_eccentric_bush', 'bronze', lambda: _one(cyl(231, 78, 331)-cyl(206, 90, 325, 3, 0)), 'eccentric bush: turned to set the backlash')
    one('drive_nose', 'steel_yellow', lambda: rev([(140, 334), (205, 334), (205, 410), (280, 410), (280, 458), (274, 464), (232, 464), (226, 474), (226, 570), (252, 584), (252, 612), (200, 612), (200, 575), (166, 575), (166, 352), (140, 352)]), 'lower housing with the mounting flange')
    one('drive_flange_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(24, 95).moved(Loc((255*math.cos(a), 255*math.sin(a), 464), (0, 0, 37*i))) for i, a in enumerate(np.arange(28)*math.pi/14+.112)]), 'M24 10.9, 28 of them, flange to ring plate')
    one('drive_seal', 'rubber', lambda: rev([(112.5, 334), (139.5, 334), (139.5, 350), (128, 350), (112.5, 344)]), 'shaft seal')
    for nm, z in (('low', 356), ('high', 500)):
        one(f'drive_bearing_{nm}_race', 'bearing_steel', lambda z=z: _all(rev([(112.5, z), (124, z), (130, z+48), (112.5, z+48)]), rev([(150, z), (165.5, z), (165.5, z+48), (156, z+48)])), 'races of a tapered roller bearing of the output shaft')
        one(f'drive_bearing_{nm}_roller', 'bearing_steel', lambda z=z: _all(*[q_.moved(Loc((0, 0, 0), (0, 0, 360/20*i+9))*Loc((137.5, 0, z+4), (0, 8, 0))) for q_ in [rev([(0, 0), (11.5, 0), (12.5, 40), (0, 40)])] for i in range(20)]), 'tapered rollers', cut=False)
    # four planetary stages: ring 66 teeth, planets 27, sun 12, so 1+66/12 = 6.5 each and 6.5^4 = 1785 in all; with 239/14 at the ring 30,473 motor turns for one turn of the nacelle: 0.29 degrees a second at 1,450 rpm (calculated)
    Z = ((612, 130, 5.5, 252), (776, 95, 4.5, 220), (905, 75, 3.5, 186), (1014, 61, 3.5, 186)); H = (228, 196, 162, 162)
    for i, ((z, b, m, rf), ro) in enumerate(zip(Z, H)):
        k = i+1; ri = 33*m; rg = ri+4.6*m; zt = z+b+34
        one(f'drive_ring_gear_{k}', 'steel_ground', lambda ri=ri, m=m, b=b, z=z, rg=rg: _ext(_face(kit._circ(rg-.2), _poly(_gp6(ri, 66, m))), (0, 0, b)).moved(Loc((0, 0, z+2), (0, 0, 180/66))), f'ring gear of stage {k}, 66 teeth')
        one(f'drive_housing_{k}', 'steel_yellow', lambda z=z, rf=rf, ro=ro, rg=rg, zt=zt: rev([(rg, z+.4), (rf, z+.4), (rf, z+26), (ro+8, z+30), (ro, z+38), (ro, zt-38), (ro+8, zt-30), (rf-2, zt-26), (rf-2, zt-.2), (rg, zt-.2)]), f'housing of stage {k}')
        one(f'drive_housing_bolt_{k}', 'zinc_flake', lambda z=z, rf=rf, i=i: _all(*[kit.bolt(14 if i else 16, 46, 'socket').moved(Loc(((rf-13)*math.cos(a), (rf-13)*math.sin(a), z+26.4))) for a in np.arange(20)*math.pi/10+.157]), f'socket screws of the joint under stage {k}')
        rp, rs = 13.5*m, 6*m; rcc = 19.5*m; tz = z+8
        one(f'drive_planet_{k}', 'steel_ground', lambda rp=rp, m=m, b=b, rcc=rcc, tz=tz: _all(*[gear(rp, 27, m, b-22, 4.4*m).moved(Loc((0, 0, 0), (0, 0, 120*j))*Loc((rcc, 0, tz+14))) for j in range(3)]), f'three planet wheels of stage {k}, 27 teeth')
        one(f'drive_sun_{k}', 'steel_ground', lambda rs=rs, m=m, b=b, tz=tz: _all(_ext(_face(_poly(_gp(rs, 12, m))), (0, 0, b+5.9)).moved(Loc((0, 0, tz+12)))), f'sun wheel of stage {k}, 12 teeth')
        one(f'drive_carrier_{k}', 'cast_iron', lambda ri=ri, m=m, z=z, tz=tz, b=b, rcc=rcc: _all(rev([(0, z-16 if k == 9 else z-8), (ri-7*m, z-8), (ri-2*m, z-2), (ri-2*m, tz+10), (0, tz+10)]), *[rev([(0, tz+10.1), (2.2*m, tz+10.1), (2.2*m, tz+b), (0, tz+b)]).moved(Loc((0, 0, 0), (0, 0, 120*j))*Loc((rcc, 0, 0))) for j in range(3)]), f'planet carrier of stage {k} with its pins')
        one(f'drive_planet_bearing_{k}', 'bronze', lambda m=m, b=b, tz=tz, rcc=rcc: _all(*[tube(4.35*m, 2.25*m, b-22, tz+14).moved(Loc((0, 0, 0), (0, 0, 120*j))*Loc((rcc, 0, 0))) for j in range(3)]), f'planet bushes of stage {k}')
    one('drive_lantern', 'steel_yellow', lambda: rev([(60, 1109.3), (184, 1109.3), (184, 1132), (142, 1138), (138, 1150), (138, 1196), (198, 1206), (198, 1229.8), (120, 1229.8), (120, 1150), (60, 1140)]), 'lantern between gearbox and motor')
    one('drive_input_shaft', 'steel_machined', lambda: rev([(0, 1101), (32, 1101), (32, 1150), (44, 1150), (44, 1215), (0, 1215)]), 'input shaft with coupling half')
    one('drive_fill_plug', 'brass', lambda: _all(kit._hexc(30, 18).moved(Loc((0, 0, 0), (0, 0, 140))*Loc((162, 0, 961), (0, 90, 0))), kit._hexc(27, 16).moved(Loc((0, 0, 0), (0, 0, 118))*Loc((226, 0, 500), (0, 90, 0)))), 'filler plug above, drain plug below', cut=False)
    one('drive_oil_glass', 'glass', lambda: rev([(0, 6), (15, 6), (15, 12), (13, 14), (0, 14)]).moved(Loc((0, 0, 0), (0, 0, 200))*Loc((197, 0, 840), (0, 90, 0))), 'oil sight glass', cut=False); one('drive_oil_glass_ring', 'brass', lambda: _one(kit._hexc(46, 14)-cyl(15.1, 30, -5)).moved(Loc((0, 0, 0), (0, 0, 200))*Loc((196.5, 0, 840), (0, 90, 0))), 'frame of the sight glass', cut=False)
    one('drive_breather', 'plastic_red', lambda: rev([(0, 0), (9, 0), (9, 14), (20, 14), (20, 34), (15, 42), (0, 42)]).moved(Loc((0, 0, 0), (0, 0, 60))*Loc((168, 0, 1132))), 'breather', cut=False)
    one('drive_plate', 'aluminium', lambda: kit.data_plate(110, 70).moved(Loc((0, 0, 0), (0, 0, 172))*yz((229, 0, 690))), 'data plate of the gearbox', cut=False)
    # motor z 1230 .. 1730
    def fins(): q = [(r*math.cos(a), r*math.sin(a), 1255) for i in range(32) for r, a in ((139, 2*math.pi*(i-.26)/32), (167, 2*math.pi*(i-.15)/32), (167, 2*math.pi*(i+.15)/32), (139, 2*math.pi*(i+.26)/32))]; return _ext(_face(_poly(q), kit._circ(120, 1255)), (0, 0, 290))
    grey = 'paint_blue'
    one('motor_frame', grey, fins, 'finned motor frame'); one('motor_flange', grey, lambda: rev([(34, 1230), (200, 1230), (200, 1248), (150, 1254.9), (119.9, 1254.9), (119.9, 1244), (34, 1244)]), 'flange and drive-end shield')
    one('motor_flange_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(16, 50).moved(Loc((184*math.cos(a), 184*math.sin(a), 1248), (0, 0, 31*i))) for i, a in enumerate(np.arange(12)*math.pi/6+.2)]), 'M16, motor to lantern')
    one('motor_stator', 'lamination', lambda: tube(119.8, 78, 190, 1300), 'motor core'); one('motor_winding', 'winding_epoxy', lambda: _all(rev([(80, 1268), (112, 1262), (116, 1276), (110, 1299.9), (80, 1299.9)]), rev([(80, 1490.1), (110, 1490.1), (116, 1512), (110, 1526), (80, 1522)])), 'end windings')
    one('motor_rotor', 'lamination', lambda: rev([(27.1, 1296), (76.8, 1296), (76.8, 1494), (27.1, 1494)]), 'cage rotor'); one('motor_shaft', 'steel_ground', lambda: rev([(0, 1216), (27, 1216), (27, 1560), (22, 1560), (22, 1690), (0, 1690)]), 'motor shaft')
    one('motor_end_shield', grey, lambda: rev([(27.4, 1545.1), (166, 1545.1), (166, 1566), (128, 1572), (27.4, 1572)]), 'rear end shield'); one('motor_brake', 'steel_machined', lambda: _all(rev([(23, 1574), (118, 1574), (118, 1584), (23, 1584)]), rev([(24, 1585.5), (112, 1585.5), (112, 1594.5), (24, 1594.5)]), rev([(24, 1596), (120, 1596), (120, 1640), (24, 1640)])), 'spring-applied motor brake: disc, armature, coil body')
    one('motor_cowl', grey, lambda: rev([(168, 1566), (171, 1566), (171, 1700), (152, 1727), (118, 1730), (118, 1727), (150, 1724), (168, 1699)]), 'cowl over brake and fan'); one('motor_fan', 'plastic_black', lambda: _all(tube(40, 22.5, 26, 1650), *[prism([(39, -2), (150, -2), (150, 2), (39, 2)], 34, 1652).moved(Loc((0, 0, 0), (0, 0, 40*j))) for j in range(9)]), 'cooling fan', cut=False)
    one('motor_guard', 'galvanised', lambda: _all(*[Solid.make_torus(r, 2.2, Plane(origin=(0, 0, 1729))) for r in (20, 38, 56, 74, 92, 110)], *[rod((12, 0, 1733), (124, 0, 1733), 2).moved(Loc((0, 0, 0), (0, 0, 60*j))) for j in range(6)]), 'wire guard over the fan', cut=False)
    one('motor_terminal_box', grey, lambda: kit.junction_box(160, 150, 88).moved(yz((166, 0, 1420))), 'terminal box', cut=False); one('motor_gland', 'brass', lambda: _all(*[kit.gland(d).moved(Loc((210, y, 1345), (180, 0, 0))) for y, d in ((-34, 20), (4, 14), (38, 11))]), 'cable glands for power, brake and sensor', cut=False)
    one('motor_eyebolt', 'zinc_flake', lambda: kit.eyebolt(16).moved(Loc((0, 0, 0), (0, 0, 90))*Loc((166, 0, 1500), (0, 90, 0))), 'lifting eye', cut=False); one('motor_sticker', 'label_yellow', lambda: prism([(-34, -30), (34, -30), (0, 30)], .8).moved(yz((254.5, 30, 1420))), 'warning triangle: starts by itself', cut=False)
    one('motor_cable', 'cable_black', lambda: _all(kit.cable([(210, -34, 1344.8), (210, -34, 1180), (232, -60, 1040), (232, -62, 908)], 20), kit.cable([(210, 4, 1344.8), (212, 4, 1190), (238, 0, 1050), (240, 0, 908)], 14), kit.cable([(210, 38, 1344.8), (208, 40, 1170), (236, 50, 1020), (236, 54, 908)], 11)), 'motor, brake and sensor cables down to the tray under the floor', cut=False)
def _gp6(r, n, m):
    q = []; g = 2*math.pi/n
    for i in range(n):
        for R, k in ((r+1.2*m, -.29), (r-.9*m, -.12), (r-.9*m, .12), (r+1.2*m, .29)): q.append((R*math.cos(g*(i+k)), R*math.sin(g*(i+k)), 0))
    return q
def cspl(pts, d): return spipe(pts, d)
def grid_yz(x, ys, zs): return [(x, y, z) for y in ys for z in zs]
# ====================================================================== main frame
def halfwidth(x, z, gap=95.):
    q = P.cover_half(False, 45+gap); n = len(q[0])//2; X, Y = [], []
    for c in q[:-1]: o = np.argsort(c[:n, 2]); X.append(np.interp(z, c[o, 2], c[o, 0])); Y.append(np.interp(z, c[o, 2], c[o, 1]))
    return float(np.interp(x, X, Y))
OUTR = (-3000., -2600., -1000., 1000., 3065., 4345., 5900.)               # outriggers
def frame(add):
    paint = 'steel_painted'; X0, X1 = -3300., 6200.; ring = lambda: cyl(RC+331, 3000, 0); g = 'main frame: '
    def flg(z0, z1):
        r = RC+331; a0 = math.asin(3750/r); arc = [(r*math.cos(t), r*math.sin(t)) for t in np.linspace(a0, math.pi-a0, 15)]; o = []
        for s in (1, -1): o.append(_ext(_face(_poly([(x, s*y, z0) for x, y in [(X0, 3750), (X0, 4150), (X1, 4150), (X1, 3750)]+arc]), *[kit._circ(28, z0, float(x), s*3950) for x in steps(-2850, 6100, 1200)]), (0, 0, z1-z0)))
        return Compound(children=o)
    CL = [(x, s*y) for s in (1, -1) for x, l in ((5088, (3785, 3950, 4115)), (5465, (3785, 3950, 4115)), (5320, (3785, 4115))) for y in l]          # tapped M24, 42 deep, for the legs of the cooler portal
    tapped = lambda f: Compound(children=[_one(q-[cyl(12.1, 43, 1228, x, y) for x, y in CL if y*q.center().Y > 0]) for q in f.solids()])
    for nm, z0, z1 in (('top', 1220, 1270), ('bottom', 420, 470)): add(f'girder_{nm}_flange', paint, (lambda z0=z0, z1=z1: tapped(flg(z0, z1)) if z1 > 1000 else flg(z0, z1)), what=g+f'{nm} flange of the long girders with drain holes', held='welded')
    MH = [-1500., -300., 400., 2480., 3300., 4850., 5450.]          # man holes, clear of the outriggers, the splices and the diaphragms
    def web(yy, spans):
        o = []
        for s in (1, -1):
            for a, b in spans: o.append(_ext(_face(_poly([(a, -375, 0), (b, -375, 0), (b, 375, 0), (a, 375, 0)]), *[kit._circ(190, 0, float(x), 0) for x in MH if a+200 < x < b-200]), (0, 0, 25)).moved(Loc((0, s*yy+(25 if s > 0 else 0), 845), (90, 0, 0))))
        return Compound(children=o)
    add('girder_web_inner', paint, lambda: web(3785., ((X0, -850.), (850., X1))), what=g+'inner webs with man holes', held='welded'); add('girder_web_outer', paint, lambda: web(4090., ((X0, X1),)), what=g+'outer webs with man holes', held='welded')
    add('girder_hole_ring', paint, lambda: tube(205, 190, 70).moved(Loc((0, 0, 0), (90, 0, 0))), [Loc((x, s*yy+sh, 845)) for x in MH for s in (1, -1) for yy, sh in ((4115, 0 if s < 0 else 70),)], g+'stiffening ring round a man hole')
    add('girder_diaphragm', paint, lambda: _one(bx(-10, 10, -140, 139.9, 470.1, 1219.9)-rod((-20, 0, 845), (20, 0, 845), 100)), [Loc((x, s*3950+(-0. if s > 0 else 0), 0)) for x in steps(-3250, 6200, 1200) for s in (1, -1) if x < -900 or x > 900], g+'diaphragm inside the box')
    add('girder_stiffener', paint, lambda: prism([(0, 482), (12, 470.1), (32, 470.1), (32, 1190), (12, 1219.9), (0, 1208)], 14).moved(yz((0, 0, 0))), [Loc((x, s*4115, 0), (0, 0, 0 if s > 0 else 180)) for x in steps(-3000, 6200, 600) for s in (1, -1) if min(abs(x-q) for q in OUTR) > 200 and min(abs(x-q) for q in MH) > 215 and abs(x-1900) > 280], g+'web stiffener')
    add('girder_weld', paint, lambda: prism([(0, 0), (9, 0), (0, 9)], 1180).moved(yz((0, 0, 0))), [Loc((x if s > 0 else x+1180, s*4115.1, z), (0, 0, 0 if s > 0 else 180)) for x in steps(-3300, 5100, 1200) for s in (1, -1) for z in (470.1,)]+[Loc((x+1180 if s > 0 else x, s*4115.1, 1219.9), (180, 0, 180 if s > 0 else 0)) for x in steps(-3300, 5100, 1200) for s in (1, -1)], g+'fillet weld, web to flange')
    # bolted splices of the girders at x = 1900
    def splice(): return _one(bx(-260, 260, 0, 20, 500, 1120)-[rod((x, -30, z), (x, 60, z), 14) for x in (-220, -140, -60, 60, 140, 220) for z in range(540, 1100, 90)])
    SP = [Loc((1900, s*4115.2, 0), (0, 0, 0 if s > 0 else 180)) for s in (1, -1)]
    add('girder_splice_plate', paint, splice, SP, g+'splice plate: the frame travels in two pieces', '42 M24 a side'); add('girder_splice_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(24, 70).moved(Loc((x, 20.2, z), (-90, 0, 0))) for x in (-220, -140, -60, 60, 140, 220) for z in range(540, 1100, 90)]), SP, g+'M24 friction-grip bolts of the splice')
    SX_ = [q*x for q in (-1, 1) for x in (60, 130, 200, 270, 410, 480, 550, 620)]; SY_ = (-105, -40, 40, 105); SL = [Loc((1900, s*3950, 0)) for s in (1, -1)]
    add('girder_splice_plate_low', paint, lambda: _one(bx(-670, 670, -140, 140, 394, 419.8)-[cyl(14, 90, 380, x, y) for x in SX_ for y in SY_]), SL, g+'splice plate under the bottom flange, 32 M24 a side'); add('girder_splice_bolt_low', 'zinc_flake', lambda: _all(*[kit.bolt(24, 105).moved(Loc((x, y, 393.8), (180, 0, 0))) for x in SX_ for y in SY_]), SL, g+'M24 10.9 of the lower splice, tightened from below'); add('girder_splice_nut_low', 'zinc_flake', lambda: _all(*[kit.nut(24).moved(Loc((x, y, 470.2))) for x in SX_ for y in SY_]), SL, g+'nuts of the lower splice, inside the box')
    # cross beams and outriggers
    CB = (4045., 5900.); L = 2*3784.8
    add('cross_beam', paint, lambda: _one(kit.ibeam(L-60, 790, 280, 14, 26).moved(Loc((0, -L/2+30, 875), (0, 0, 90)))-[rod((-60, y, 875), (60, y, 875), 130) for y in (-2900, -2200, 2200, 2900)]-[bx(-200, 200, min(q, q*1.02), max(q, q*1.02), 1215, 1300) for q in (-3748., 3748.)]), [Loc((x, 0, 0)) for x in CB], g+'cross beam between the girders, with holes for cables', 'end plates, 16 M24')
    add('cross_beam_end_plate', paint, lambda: bx(-170, 170, -29.9, -.2, 480, 1200), [Loc((x, s*3784.8, 0), (0, 0, 0 if s > 0 else 180)) for x in CB for s in (1, -1)], g+'end plate'); add('cross_beam_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(24, 60).moved(Loc((x, -30.1, z), (90, 0, 0))) for x in (-130, 130) for z in range(540, 1190, 85)]), [Loc((x, s*3784.8, 0), (0, 0, 0 if s > 0 else 180)) for x in CB for s in (1, -1)], g+'M24 of the end plates')
    add('cross_beam_stiffener', paint, lambda: _all(*[bx(-5, 5, s*8 if s > 0 else -138, 138 if s > 0 else -8, 506.5, 1243.5) for s in (1, -1)]), [Loc((x, y, 0), (0, 0, 90)) for x in CB for y in (-3300, -2550, -1500, -500, 500, 1500, 2550, 3300)], g+'web stiffener of a cross beam')
    for i, x in enumerate(OUTR):
        w0, w1 = halfwidth(x, 1270, 75.), halfwidth(x, 620, 75.); f = lambda w0=w0, w1=w1: _one(_all(prism([(4133.9, 481.2), (w1, 600), (w0-20, 1150), (w0-20, 1249.9), (4152, 1249.9), (4152, 1219.5), (4133.9, 1219.5)], 14).moved(Loc((0, 7, 0), (90, 0, 0)))))
        pl = [Loc((x, 0, 0), (0, 0, 90)), Loc((x, 0, 0), (0, 0, -90))]
        add(f'outrigger_web_{i}', paint, f, pl, g+'outrigger: carries cabinets and cover mounts beside the girder'); add(f'outrigger_flange_{i}', paint, lambda w0=w0, w1=w1: _all(bx(4150.2, w0, -125, 125, 1250, 1269.9), _ext(_face(_poly([(4152, -110, 480+120*36/(w1-4116)), (w1, -110, 600), (w1-3, -110, 615.9), (4152, -110, 495.9+120*36/(w1-4116))])), (0, 220, 0)).moved(Loc((0, 0, -16)))), pl, g+'flanges of the outrigger')
        add(f'outrigger_bolt_{i}', 'zinc_flake', lambda i=i: _all(*[kit.bolt(24, 70).moved(Loc((4134, y, z), (0, 90, 0))) for y in (-60, 60) for z in range(560, 1200, 100) if i != 4 or abs(z-845) > 145]), pl, g+'M24, outrigger to girder'); add(f'outrigger_plate_{i}', paint, lambda i=i: bx(4115.2, 4133.8, -100, 100, 510, 1205) if i != 4 else less(bx(4115.2, 4133.8, -100, 100, 510, 1205), rod((4100, 235, 845), (4150, 235, 845), 207), rod((4100, -235, 845), (4150, -235, 845), 207)), pl, g+'end plate of the outrigger')
        add(f'cover_mount_seat_{i}', paint, lambda w0=w0: _all(*[bx(w0-190, w0-30, y-7, y+7, 1150, 1249.8) for y in (-60, 60)]), pl, g+'stiffeners under a cover mount')
    # corbels under the feet of the crane portals
    CO = [Loc((x, 0, 0), (0, 0, 0 if sg > 0 else 180)) for x in (-2900, 3300) for sg in (1, -1)]
    add('portal_corbel', paint, lambda: _all(bx(-230, 230, 3535, 3749.8, 1225, 1269.9), *[prism([(3545, 1224.9), (3749.5, 1224.9), (3749.5, 1219.5), (3784.8, 1219.5), (3784.8, 890), (3750, 890), (3545, 1130)], 16).moved(yz((x-8, 0, 0))) for x in (-180, 0, 180)]), CO, g+'corbel on the girder under a foot of the crane portal', 'welded')
    add('portal_corbel_weld', paint, lambda: _all(*[rod((x, 3782, 800), (x, 3782, 1215), 6) for x in (-190, -10, 170)]), CO, g+'weld of the corbel')
    # edge channel and joists under the floor
    xs = np.linspace(-4150, 6150, 15); hw = lambda x: float(np.interp(x, xs, [halfwidth(float(q), 1200)-18 for q in xs]))          # outer edge of the beams: 18 mm off the ribs of the cover, straight between the outriggers
    add('floor_edge_beam', 'galvanised', lambda: less(Compound(children=[q for s in (1, -1) for u, v in zip(xs[:-1], xs[1:]) for a, b in [(u, v) if s > 0 else (v, u)] for q in kit.channel(math.dist((a, hw(a)), (b, hw(b)))-1, 160, 60, 7).moved(Loc((a, s*(hw(a)-60), 1185), (0, 0, math.degrees(math.atan2(s*(hw(b)-hw(a)), b-a))))).solids()]), *[bx(x-126.5, x+126.5, -7000, 7000, 1000, 1400) for x in OUTR]), what=g+'edge channel under the rim of the floor, in lengths between the outriggers')
    JS = [x for x in steps(-3300, 6100, 600) if min(abs(x-q) for q in OUTR) > 170]
    add('floor_joist', 'galvanised', lambda: _all(*[kit.ibeam(min(hw(x-33), hw(x+33))-61.5-4155, 120, 64, 5, 7).moved(Loc((x, s*4155, 1208), (0, 0, 90*s))) for x in JS for s in (1, -1)]), what=g+'joists under the floor beside the girders')
    add('floor_joist_aft', 'galvanised', lambda: kit.ibeam(1540, 120, 64, 5, 7).moved(Loc((4200, 0, 1208))), [Loc((0, y, 0)) for y in (-3400, -2800, -2200, -1600, -1000, 1000, 1600, 2200, 2800, 3400)], g+'joist under the floor aft, the two inner ones frame the crane hatch')
    add('floor_joist_clip', 'galvanised', lambda: kit.bracket(60, 80, 60, 6), [Loc((4190, y+35, 1130)) for y in (-3400, -2800, -2200, -1600, -1000, 1000, 1600, 2200, 2800, 3400)]+[Loc((x+35, s*4118, 1130), (0, 0, 90*s)) for x in JS for s in (1, -1)], g+'bolted clip at the end of a joist')
    # posts on the drive ring carry the rim of the floor opening
    rc = lambda f: [polar(0, a) for a in MIDS if (0 < (a-CUTA) % 360 < SPAN) == f]
    add('rim_post', 'galvanised', lambda: _all(bx(3815, 3865, -25, 25, 410.1, 1160), bx(3790, 3814.9, -45, 45, 1040, 1160)), rc(False), g+'post on the drive ring, carries the rim of the floor opening'); add('rim_post_lifted', 'galvanised', lambda: _all(bx(3815, 3865, -25, 25, 410.1, 1160)), rc(True), g+'post on the drive ring', opened='drop')
    # the rim angle and the cable tray under it are rings in six pieces, joined between the drives: each piece goes in from the side when the drives stand
    JO = 52.; BOXO = ('box', 1500, 5200, 0, 2600, -400, 1300)
    def sixth(ring, a, c): return _one(ring() & prism([(0, 0)]+[(4600*math.cos(deg(t)), 4600*math.sin(deg(t))) for t in np.linspace(a+c, a+60-c, 7).tolist()], 400, 850))          # from joint to joint, c degrees short of each
    def sixths(name, mat, ring, what, held):
        for nm, k in ((name, 0), (name+'_a', 4), (name+'_b', 5)):          # a and b lie in the opened sector and are cut there
            add(nm, mat, lambda k=k: sixth(ring, JO+60*k-CUTA, .02), [Loc((0, 0, 0), (0, 0, CUTA+60*q)) for q in (range(4) if k == 0 else (0,))], what, held, opened='whole' if k == 0 else BOXO)
    JP = [polar(0, JO+60*q) for q in range(6)]; RS = [(a, z) for a in (-1.15, -.45, .45, 1.15) for z in (1188, 1216)]
    def holed(ring, spots, r0, r1, d): return lambda: _one(ring()-[rod((r0*math.cos(deg(t)), r0*math.sin(deg(t)), z), (r1*math.cos(deg(t)), r1*math.sin(deg(t)), z), d/2) for q in range(6) for a, z in spots for t in (JO+60*q-CUTA+a,)])
    sixths('floor_rim', 'galvanised', holed(lambda: _one(tube(3870, 3812, 108, 1161)-tube(3862, 3800, 90, 1152)), RS, 3855, 3880, 13), g+'rolled angle under the rim of the floor opening, in six pieces', '')
    def plate(r0, r1, z0, z1, half, spots, d, nuts):          # curved splice plate with its nuts welded on the inside
        t = _one(tube(r1, r0, z1-z0, z0) & prism([(0, 0)]+[(4600*math.cos(deg(t)), 4600*math.sin(deg(t))) for t in (-half, 0, half)], 400, 850)); u = kit.AF(d)
        return _one(weld_up(t, *[prism([(u/3**.5*math.cos(deg(60*j)), u/3**.5*math.sin(deg(60*j))) for j in range(6)], .8*d+1).moved(polar(0, a)*Loc((nuts, 0, z), (0, 90, 0))) for a, z in spots])-[rod(((r0-3*d)*math.cos(deg(a)), (r0-3*d)*math.sin(deg(a)), z), ((r1+9)*math.cos(deg(a)), (r1+9)*math.sin(deg(a)), z), d/2+.05) for a, z in spots])
    def radial(d, length, r, spots): return lambda: _all(*[kit.bolt(d, length).moved(polar(0, a)*Loc((r, 0, z), (0, 90, 0))) for a, z in spots])
    add('floor_rim_splice', 'galvanised', lambda: plate(3853.9, 3861.9, 1175, 1229, 1.5, RS, 12, 3844.3), JP, g+'splice plate behind a joint of the rim angle, its nuts welded on'); add('floor_rim_splice_bolt', 'zinc_flake', radial(12, 28, 3870.05, RS), JP, g+'M12 screws of a splice of the rim angle')
    # brackets from the drive ring to the girders and to the cross beam
    BA = (76, 104, 256, 284); BY = (-95, 95); BZ = (560, 680, 800, 920, 1040)          # four brackets, their screws
    def lug():
        # the inner edge follows the skin 4 mm deep, by points: a cut with the tube came back with faces turned inside out
        t = body(0); r = lambda z: min(max(q[0].X*math.cos(deg(a))+q[0].Y*math.sin(deg(a)) for q in t.find_intersection_points(Axis((y*-math.sin(deg(a)), y*math.cos(deg(a)), z), (math.cos(deg(a)), math.sin(deg(a)), 0)))) for a in BA for y in (-38, 0, 38))-4
        return weld_up(prism([(3336, 521), (3336, 1100)]+[(r(z), z) for z in np.linspace(1100, 521, 8).tolist()], 80, -40).moved(Loc((0, 0, 0), (90, 0, 0))), bx(3335, 3389.8, -150, 150, 521, 1110))
    add('bedplate_lug', 'cast_iron_painted', lug, [polar(0, a) for a in BA], g+'lug cast on the flank of the bedplate, its face milled: a frame bracket is screwed to it', 'cast with the bedplate')
    add('frame_bracket', paint, lambda: _one(weld_up(bx(3390, 3440, -150, 150, 500, 1110), _one(prism([(3439, 500), (3893, 500), (3893, 1130), (3439, 1100)], 60).moved(Loc((0, 30, 0), (90, 0, 0)))-rod((3700, -50, 690), (3700, 50, 690), 80)), bx(3439, 3880, -100, 100, 475, 500.5), _one(prism([(3439, 1099), (3880, 1128), (3880, 1153), (3439, 1124)], 200).moved(Loc((0, 100, 0), (90, 0, 0)))))-[rod((3380, y, z), (3450, y, z), 22.5) for y in BY for z in BZ]-[bx(3744, 3822, -120, 120, 850, 922)]), [polar(0, a) for a in BA], g+'bracket of 60 mm plate between two flanges: carries the girder on a lug of the bedplate', 'ten M42 in the lug, bolted to the girder')
    add('frame_bracket_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(42, 105).moved(Loc((3440, y, z), (0, 90, 0))) for y in BY for z in BZ]), [polar(0, a) for a in BA], g+'M42 10.9 of a bracket, tapped into the lug')
    add('frame_seat', paint, lambda: _all(bx(3876.2, 3904, -200, 200, 380, 700), *[bx(3780, 3876, y-12, y+12, 412, 640) for y in (-150, 0, 150)]), [], g+'seat of the aft cross beam')
    # front cantilevers under the generator end of the floor
    add('front_beam', 'galvanised', lambda: _all(*[_one(kit.channel(2350, 200, 75, 9).moved(Loc((-4215, 2360 if s > 0 else -4710, 1165), (0, 0, 90)))-[rod((-4240, s*y, z), (-4200, s*y, z), 9) for y in (2415, 3050, 4150) for z in (1110, 1220)]) for s in (1, -1)]), what=g+'channel under the front edge of the floor'); add('front_cantilever', paint, lambda: _one(prism([(-4214.8, 1075), (-3300.2, 700), (-3300.2, 1258), (-4214.8, 1258)], 16).moved(Loc((0, 8, 0), (90, 0, 0)))), [Loc((0, y, 0)) for y in (3785, 4115, -3785, -4115)], g+'cantilever in front of the girder')
    add('front_joist', 'galvanised', lambda: _all(*[kit.ibeam(1450, 120, 64, 5, 7).moved(Loc((x, y0, 1208), (0, 0, 90))) for x in (-3960, -3600) for y0 in (2330, -3777)]), what=g+'joists under the hydraulic unit and the grease station')
    # cable penetrations and trays under the floor
    add('penetration_frame', 'aluminium', lambda: _one(weld_up(bx(-160, 160, -9.8, 40, 780, 910), bx(-215, 215, -9.8, -2, 630, 1060))-bx(-140, 140, -15, 45, 800, 890)), [Loc((x, 3775*s, 0), (0, 0, 180 if s > 0 else 0)) for x in (-1500, 2480) for s in (1, -1)], g+'sealed frame for cables, on a plate that closes a man hole')
    add('penetration_block', 'rubber', lambda: _all(*[_one(bx(x-34, x+34, 4, 36, z-21, z+21)-rod((x, 0, z), (x, 50, z), 11)) for x in (-104, -35, 35, 104) for z in (822.5, 867.5)]), [Loc((x, 3775*s, 0), (0, 0, 180 if s > 0 else 0)) for x in (-1500, 2480) for s in (1, -1)], g+'rubber blocks round the cables')
    # motor cable tray round the ring
    arc = lambda r0, r1, h, z: tube(r1, r0, h, z)
    TS = [(a, 893) for a in (-1., -.35, .35, 1.)]
    sixths('motor_cable_tray', 'galvanised', holed(lambda: _one(rev([(3752, 860), (3812, 860), (3812, 910), (3810, 910), (3810, 862), (3754, 862), (3754, 910), (3752, 910)])), TS, 3748, 3760, 6.6), 'tray ring under the floor, in six pieces: collects the cables of the yaw motors', 'on the posts of the floor rim')
    add('motor_tray_splice', 'galvanised', lambda: plate(3748.9, 3751.9, 881, 905, 1.3, TS, 6, 3743.6), JP, 'splice plate at a joint of the tray ring, its nuts welded on'); add('motor_tray_splice_screw', 'stainless', lambda: _all(*[kit.bolt(6, 12, 'dome').moved(polar(0, a)*Loc((3754.05, 0, z), (0, 90, 0))) for a, z in TS]), JP, 'M6 dome screws of a splice of the tray, their heads towards the cables')
    add('motor_cable_ring', 'cable_black', lambda: _all(*[Solid.make_torus(r, 10, Plane(origin=(0, 0, z))) for r, z in ((3767, 872.2), (3790, 872.2), (3778, 892.5), (3800, 890))]), [Loc((0, 0, 0), (0, 0, CUTA))], 'yaw motor cables on their way to the control cabinet', opened=('box', 1500, 5200, 0, 2600, -400, 1300))
    add('motor_tray_bracket', 'galvanised', lambda: _all(bx(3750, 3814.9, -20, 20, 853, 859.9)), rc(False), 'bracket of the tray ring')

# ====================================================================== inside the casting
def inside(add):
    g = 'inside the bedplate: '; gal = 'galvanised'
    PL = [(1460, 0, 1080, 4000), (-1460, 0, 1080, 4000)]
    G_ = lambda x0, x1, y0, y1: kit.grating(y1-y0, x1-x0, 44).moved(Loc(((x0+x1)/2, (y0+y1)/2, 625), (0, 0, 90)))
    add('inner_deck_grating', 'grating', lambda: _all(G_(624, 1910, -1980, -2), G_(624, 1910, 2, 1980), G_(-618, 618, 624, 1980), G_(-618, 618, -1980, -624), G_(-1910, -624, 404, 1980), G_(-1910, -624, -1980, -404), G_(-1910, -1566, -398, 398)), what=g+'platform over the yaw bearing, open in the middle for the cables and at x -1500 for the ladder out of the tower', held='clips')
    add('inner_deck_trimmer', gal, lambda: _all(*[bx(x-20, x+20, -934, 934, 584, 624.5) for x in (-1590, -660)], *[bx(-1569, -681, y-20, y+20, 584, 624.5) for y in (-424, 424)]), what=g+'trimmers round the ladder opening'); add('inner_deck_strip', 'aluminium', lambda: bx(-700, -624, -400, 400, 625, 655), what=g+'step between ladder opening and cables')
    add('inner_deck_beam', gal, lambda: _all(*[kit.ibeam(2*math.sqrt(2831**2-(abs(y)+46)**2), 90, 90, 8, 12).moved(Loc((-math.sqrt(2831**2-(abs(y)+46)**2), y, 579.5))) for y in (-1965, -980, 980, 1965)]), what=g+'I 90 x 90 beams under the platform: five people may stand on it')
    add('inner_deck_foot', gal, lambda: bx(-20, 20, -45, 45, 520.1, 534.4), [polar(2812, a) for a in (20.4, 159.6, 200.4, 339.6, 44.3, 135.7, 224.3, 315.7)], g+'shoe of a channel on the foot flange')
    add('inner_deck_kick', gal, lambda: _all(_one(bx(-634, 634, -634, 634, 655, 755)-bx(-629, 629, -629, 629, 600, 800)), bx(-1560, -640, 404, 409, 655, 755), bx(-1560, -640, -409, -404, 655, 755)), what=g+'kick plate round the opening')
    seg = lambda: _one(_ext(_face(_poly([(2940*math.cos(deg(a)), 2940*math.sin(deg(a)), 625) for a in np.linspace(-43, 43, 24)])), (0, 0, 6))-bx(0, 1915, -4000, 4000, 600, 700)-[cyl(36, 40, 610).moved(polar(2950, CUTA+1.25+60*i)) for i in range(6)])          # open over the dowels of the foot, which are driven from above
    add('inner_deck_plate', 'aluminium', seg, [Loc((0, 0, 0), (0, 0, a)) for a in (0, 180)], g+'tread plate between platform and casting')
    def guard():
        o = []
        for p, q in (((-650, 650), (650, 650)), ((650, 650), (650, -650)), ((650, -650), (-650, -650)), ((-650, -650), (-650, 650)), ((-650, 430), (-1540, 430)), ((-650, -430), (-1540, -430))):
            o += [rod((*p, 1738), (*q, 1738), 17), rod((*p, 1200), (*q, 1200), 13)]; n = 1 if abs(p[0]-q[0])+abs(p[1]-q[1]) < 1000 else 2
            o += [rod((p[0]+(q[0]-p[0])*i/n, p[1]+(q[1]-p[1])*i/n, 655), (p[0]+(q[0]-p[0])*i/n, p[1]+(q[1]-p[1])*i/n, 1730), 15) for i in range(1, n+1)]
        return _all(*o)
    add('inner_handrail', 'steel_yellow', fused(guard), what=g+'handrail round the cables and the ladder opening') if not NEW else rails(add, g)
    add('inner_gate', 'steel_yellow', lambda: weld_up(rod((-1540, -412.5, 1500), (-1540, 409, 1500), 13), tube(24, 15.2, 60, 1470).moved(Loc((-1540, 430, 0)))), what=g+'bar that falls shut behind whoever climbs out') if not NEW else gate_split(add, g)
    # ladder up to the walkway of the nose
    zt = 4010.; xl = -2380.
    add('nose_ladder', 'aluminium', lambda: _all(*[bx(xl-10, xl+50, y-12, y+12, 631.2, zt+1000) for y in (-230, 230)], *[rod((xl+20, -219, z), (xl+20, 219, z), 14) for z in steps(900, zt+30, 280)]), what=g+'ladder from the platform to the nose')
    add('nose_ladder_bracket', gal, lambda: _all(*[bx(xx-200, xl-10.1, y-6, y+6, z-20, z+20)&body(('in', .3)) for z, xx in ((1400, -2790), (2000, -2905), (2600, -3260)) for y in (-230, 230)]), what=g+'stand-offs of the ladder on the wall of the casting')
    add('nose_walkway', 'grating', lambda: _all(kit.grating(1190, 760, 40).moved(Loc((-3010, 0, zt-30))), kit.grating(1190, 760, 40).moved(Loc((-4205, 0, zt-30)))), what=g+'walkway from the ladder into the nose')
    add('nose_walkway_beam', gal, lambda: _all(*[kit.channel(2440, 80, 45, 6).moved(Loc((-4810, y, zt-70.2))) for y in (-370, 325)], *[weld_up(bx(x, x+50, -371, 371, zt-116, zt-110.4), bx(x, x+5, -371, 371, zt-160, zt-115)) for x in (-4700, -3860, -3100, -2500)]), what=g+'channels of the walkway')
    add('nose_walkway_post', gal, lambda: _all(*[rod((x, y, zz-300), (x, y, zt-110.4), 24)&body(('in', .3)) for x, zz in ((-4500, 3340), (-3900, 3080), (-3350, 2700)) for y in (-347, 347)]), what=g+'posts of the walkway on the belly of the casting')
    add('nose_walkway_rail', 'steel_yellow', lambda: weld_up(*[q for y in (-395, 395) for q in (kit.pipe([(-2440, y, zt-60), (-2440, y, zt+950), (-4700, y, zt+950), (-4700, y, zt-60)], 34, 90), rod((-2440, y, zt+470), (-4700, y, zt+470), 13), *[rod((x, y, zt-60), (x, y, zt+940), 15) for x in (-3200, -3950)])]), what=g+'handrails of the walkway')
    # centre: clamp beam and rollers for the export cables
    add('cable_beam', 'steel_painted', lambda: _all(*[_one(bx(x-30, x+30, -975.8, 975.8, 560, 618)-bx(x-40, x+40, -990, -934.8, 612.3, 630)-bx(x-40, x+40, 934.8, 990, 612.3, 630)) for x in (-520, 520)]), what=g+'beams across the opening for the cable guide')
    add('cable_guide_ring', gal, lambda: _all(tube(512, 500, 58, 622), *[bx(min(s*513, s*560), max(s*513, s*560), -40, 40, 618.1, 634) for s in (1, -1)]), what=g+'ring that keeps the hanging cables in the middle')
    add('cable_guide_roller', 'plastic_black', lambda: rev([(8.2, -60), (34, -60), (26, -20), (26, 20), (34, 60), (8.2, 60)]).moved(Loc((0, 0, 0), (90, 0, 0))), [polar(462, a, 646) for a in range(15, 375, 30)], g+'roller of the cable guide'); add('cable_guide_pin', 'stainless', lambda: _all(rod((0, -75, 0), (0, 75, 0), 8), *[_one(bx(-14, 32.4, y-4, y+4, -16, 16)-rod((0, y-9, 0), (0, y+9, 0), 8.1)) for y in (-68, 68)]), [polar(462, a, 646) for a in range(15, 375, 30)], g+'pin and cheeks of a roller')
    HA = [polar(250, a, 0) for a in (0, 120, 240)]; HX = [(l.position.X, l.position.Y) for l in HA]
    TA = [polar(395, a, 0) for a in (0, 20, 40, 60)]; TX = [(l.position.X, l.position.Y) for l in TA]; HP = [(s*538, y) for s in (-1, 1) for y in (-250, 95, 380)]          # the four thin cables, inside the rollers; the posts
    add('export_hanger', 'steel_machined', lambda: _ext(_face(_poly([(x, y, 684) for x, y in ((-560, -332), (560, -332), (560, 426), (-560, 426))]), *[kit._circ(58, 684, x, y) for x, y in HX], *[kit._circ(25, 684, x, y) for x, y in TX]), (0, 0, 16)), what=g+'plate from which the three export cables and four thin cables hang, 840 kg down to the saddle in the tower')
    add('export_hanger_rib', 'steel_machined', lambda: _all(bx(-560, 560, -332, -320, 700, 770), bx(-560, 560, 414, 426, 700, 770)), what=g+'ribs along both long edges of the hanger plate, so that it does not sag', held='welded')
    add('export_hanger_post', gal, lambda: _all(*[bx(x-14, x+14, y-30, y+30, 618.1, 683.9) for x, y in HP]), what=g+'posts of the hanger plate')
    add('export_hanger_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(16, 40).moved(Loc((x, y, 700))) for x, y in HP]), what=g+'M16 of the hanger plate')
    add('aux_collar', 'aluminium', lambda: with_bolts(_all(*[_one(tube(52, 22.7, 30, 700.1)&bx(-60 if q < 0 else .6, -.6 if q < 0 else 60, -60, 60, 690, 740)) for q in (-1, 1)]), [kit.bolt(6, 36, 'socket').moved(Loc((-17, y, 715), (0, -90, 0))) for y in (-37, 37)], .1, 5), TA, g+'split collar under the grip of a thin cable')
    add('export_collar', 'aluminium', lambda: with_bolts(_all(*[_one(tube(76, 57.7, 34, 700.1)&bx(-90 if q < 0 else .6, -.6 if q < 0 else 90, -90, 90, 690, 740)) for q in (-1, 1)]), [kit.bolt(8, 46, 'socket').moved(Loc((-22, y, 717), (0, -90, 0))) for y in (-67, 67)], .1, 6.6), [l*Loc((0, 0, 0), (0, 0, 40*i)) for i, l in enumerate(HA)], g+'split collar under the grip of an export cable')
    # lamps
    LP = [(at(.44, .42, 0, 0, True), 0), (at(.56, .42, 0, 0, True), 0), (at(.47, .12, 0, 0, True), 0), (at(.5, .82, 0, 0, True), 0)]
    add('bedplate_lamp', 'aluminium', lambda: kit.lamp(900).moved(Loc((0, 0, 40), (180, 0, 0))), [l for l, _ in LP], g+'lamp', 'two bolted feet'); add('bedplate_lamp_lens', 'led', lambda: kit.lamp_lens(900).moved(Loc((0, 0, 40), (180, 0, 0))), [l for l, _ in LP], g+'lens of the lamp'); add('bedplate_lamp_foot', gal, lambda: _all(*[seated(bx(x-20, x+20, -45, 45, -25, 39.8), [l], True).moved(l) for l, _ in LP for x in (-300, 300)]), [Loc()], g+'feet of the lamp')
    # inner steps at the doors
    for s, n in ((1, 'port'), (-1, 'stbd')):
        add(f'inner_step_{n}', gal, lambda s=s: _all(*[kit.grating(770, 240, 40).moved(Loc((0, s*(2420-240*i), 655+250*(3-i)-30))) for i in range(3)], *[_ext(_face(_poly([(x, s*(2560), 655), (x, s*(1790), 655), (x, s*(1790), 700), (x, s*2310, 1440), (x, s*2560, 1440)])), (6, 0, 0)) for x in (-392, 386)]), what=g+'steps from the side door down to the platform')

def gate_split(add, g):
    """the bar turns on the post of the port section; its collar is in two halves, because the post is closed at the top by the bars"""
    c = Loc((-1520, 433, 0)); half = lambda q: _one(_one(weld_up(tube(24, 18.4, 60, 1470), bx(-42, 42, -9, 9, 1482, 1518)))-cyl(18.4, 100, 1450)-bx(-60, 60, min(q*.5, -q*60), max(q*.5, -q*60), 1400, 1600)-[rod((x, -30, 1500), (x, 30, 1500), 3.4) for x in (-33, 33)]).moved(c)
    add('inner_gate', 'steel_yellow', lambda: _one(weld_up(half(-1), rod((-1520, -412.5, 1500), (-1520, 411, 1500), 13))), what=g+'bar that falls shut behind whoever climbs out')
    add('inner_gate_collar', 'steel_yellow', lambda: half(1), what=g+'second half of the collar on which the bar turns', held='two M6')
    add('inner_gate_bolt', 'zinc_flake', lambda: kit.bolt(6, 25), [c*Loc((x, 9.1, 1500), (-90, 0, 0)) for x in (-33, 33)], g+'M6 of the collar', held='locking nut'); add('inner_gate_nut', 'zinc_flake', lambda: kit.nut(6), [c*Loc((x, -9.1, 1500), (90, 0, 0)) for x in (-33, 33)], g+'nut of the collar')
def rails(add, g):
    """handrail inside the new bedplate: three sides round the cables stand fast; the bars beside the ladder opening are three sections that lift out of their sockets, for the stretcher. To starboard and to the cables a whole section, to port a short one: there the ladder closes the gap. A person leaning with 1 kN beside one post, 1.083 m above the platform: 295 MPa in its tube 36 x 6 (S355), 32 kN in each M12 of the socket if the other post carries nothing (by hand)"""
    def bars(P_, posts): return _one(weld_up(*[rod((*p, z), (*q, z), r) for p, q in zip(P_, P_[1:]) for z, r in ((1738, 17), (1200, 13))], *[rod((*p, 655.2), (*p, 1730), 15) for p in posts]))
    add('inner_handrail', 'steel_yellow', lambda: bars([(-655, 650), (650, 650), (650, -650), (-655, -650)], [(-655, 650), (0, 650), (650, 650), (650, 0), (650, -650), (0, -650), (-655, -650)]), what=g+'handrail round the cables: the three sides that stand fast')
    W_ = 'lifts out of two sockets when a stretcher or a person with gear has to pass: the first thing to take out. A pin in each socket keeps it in, a wire keeps it from falling down the opening'; S_ = dict(cables=((-658, -300), (-658, 300), (-658, -620), (-658, 620)), port=((-1520, 433), (-1195, 433), (-1535, 433), (-1150, 433)), stbd=((-1520, -433), (-740, -433), (-1535, -433), (-690, -433)))
    def section(a, b, c, d):          # tubes: 36 x 6 the posts, 34 x 3 and 26 x 2.5 the bars; closed at their ends
        u = (Vector(*d, 0)-Vector(*c, 0)).normalized(); e = lambda p, t, z: tuple(Vector(*p, z)+u*t); return _one(weld_up(*[rod(e(c, 0, z), e(d, 0, z), r) for z, r in ((1738, 17), (1200, 13))], *[rod((*p, 655.2), (*p, 1738), 18) for p in (a, b)])-[rod((*p, 660), (*p, 1738), 12) for p in (a, b)]-[rod(e(c, 4, z), e(d, -4, z), r) for z, r in ((1738, 14), (1200, 10.5))]-[rod(e(p, -40, 715), e(p, 40, 715), 4.3) for p in (a, b)])
    for n, q in S_.items(): add(f'inner_rail_section_{n}', 'steel_yellow', lambda q=q: section(*q), what=g+'section of the handrail beside the ladder opening: '+W_, held='two sockets and pins')
    at_ = [Loc((*p, 0), (0, 0, 90 if n == 'cables' else 0)) for n, q in S_.items() for p in q[:2]]          # own x along the rail; the bolts go through the grating into the trimmer below
    add('inner_rail_socket', 'galvanised', lambda: _one(_one(bx(-54, 54, -20, 20, 655.1, 663.1)+cyl(23.4, 95, 655.1))-cyl(18.4, 200, 600)-rod((-40, 0, 715), (40, 0, 715), 4.3)-[cyl(6.6, 40, 640, x) for x in (-39, 39)]), at_, g+'socket of a rail section', held='two M12 through the grating into the trimmer')
    add('inner_rail_socket_bolt', 'zinc_flake', lambda: kit.bolt(12, 70), [l*Loc((x, 0, 663.2)) for l in at_ for x in (-39, 39)], g+'M12 of a rail socket', held='thread in the trimmer')
    add('inner_rail_pin', 'stainless', lambda: _one(weld_up(rod((-29, 0, 715), (27, 0, 715), 4), rod((23.6, 0, 715), (28, 0, 715), 9))), at_, g+'pin through a socket and the post in it: a person leaning on the bar cannot lift it out', held='spring ball at its end')
    def wire(p, q, r, along=False, sag=260):          # an eye round the post, an eye round what stands fast, slack wire between
        a, b = Vector(*p), Vector(*q); u = Vector(1, 0, 0) if along else Vector(b.X-a.X, b.Y-a.Y, 0).normalized(); a1, b1 = a+u*20, b-(Vector(0, 1, 0) if along else u)*(r+2)
        hang = lambda t: (a1.X+(b1.X-a1.X)*t, 418. if along else a1.Y+(b1.Y-a1.Y)*t, a1.Z+(b1.Z-a1.Z)*t-4*sag*t*(1-t)); return _one(weld_up(tube(22, 18.1, 12, -6).moved(Loc(p)), tube(r+4, r+.1, 12, -6).moved(Loc(q, (0, 90, 0) if along else (0, 0, 0))), spipe([tuple(a1), *[hang(t) for t in (.15, .35, .5, .65, .85)], tuple(b1)], 5)))
    for n, w in dict(cables=((-658, 300, 1100), (-655, 650, 1100), 15), port=((-1195, 433, 1100), (-1000, 470, 935), 14, True), stbd=((-740, -433, 1100), (-655, -650, 1100), 15)).items(): add(f'inner_rail_wire_{n}', 'stainless', lambda w=w: wire(*w), what=g+'wire that holds a rail section when it is lifted out: it cannot fall down the opening', held='eyes round a post of the section and round what stands fast')
def web_z(v, x, h=40.):
    """height of a cross wall's face at y 0 over this x: h 40 the upper face, -40 the lower one"""
    l = station(v)[0]; c = l.position; q = (l*Loc((0, 0, 1))).position-c; q = q if q.Z > 0 else q*-1; c = c+q*h; return c.Z-(x-c.X)*q.X/q.Z
def newcast(add):
    """what goes with the new casting from the upper cross wall down: the opening with its edge, steps, grips, gate and lamp; the ladder through the lower manhole, a landing on the lower wall, steps up to the upper manhole"""
    gal = 'galvanised'; g = 'inside the bedplate: '; u, v, L, W, rim = OPENING; o = at(u, v)
    ov = oval(L+40, W+40, 13); pts = [xyz(o*Loc((x, y, rim+11.2))) for x, y in ov]; m0 = tuple((p+q)/2 for p, q in zip(pts[0], pts[-1])); k = len(pts)//2
    add('opening_edge_rubber', 'rubber', lambda: _all(spipe([m0, *pts[:k]], 22), spipe([*pts[k-1:], m0], 22)), what='rubber edge round the opening, against knocked shins: on the face of the rim, so that it takes nothing from the clear 900 x 1,200', held='glued')
    low = o*Loc((L/2, 0, rim)); xs, ys, zs = xyz(low)          # the sill
    xm = -410.          # narrower than the opening: the motor of a yaw drive stands before its other half
    add('opening_step', gal, lambda: _all(kit.grating(460, 250, 40).moved(Loc((xm, ys-430, FLOOR+45))), *[bx(xm+q-4, xm+q+4, ys-560, ys-300, FLOOR+.1, FLOOR+45) for q in (-180, 180)]), what='step outside the opening, beside the motor of a yaw drive')
    GP = [level(at(u+q, v-.03, 0), True) for q in (-.062, .062)]
    add('opening_grab', 'steel_yellow', lambda: kit.handle(420).moved(Loc((0, 0, 20))), GP, 'grab handle beside the opening'); add('opening_grab_foot', gal, lambda: _all(*[seated(cyl(42, 59.8, -40, x), [l]) for l in GP[:1] for x in (-210, 210)]), GP[:1], 'feet of the grab handle, welded to the casting', held='welded'); add('opening_grab_foot_b', gal, lambda: _all(*[seated(cyl(42, 59.8, -40, x), [l]) for l in GP[1:] for x in (-210, 210)]), GP[1:], 'feet of the grab handle, welded to the casting', held='welded')
    a, b = o*Loc((-60, -W/2-60, rim)), o*Loc((-60, W/2+60, rim)); add('opening_gate', 'steel_yellow', lambda: weld_up(kit.rod(xyz(a*Loc((0, 0, 40))), xyz(b*Loc((0, 0, 40))), 17), *[kit.rod(xyz(q*Loc((0, 0, .2))), xyz(q*Loc((0, 0, 41))), 15) for q in (a, b)]), what='bar across the opening: lifted aside by whoever passes')
    la = level(at(u, v-.155, 0)); add('opening_lamp', 'aluminium', lambda: kit.lamp(600).moved(Loc((0, 0, 12), (180, 0, 0))), [la], 'lamp over the opening'); add('opening_lamp_lens', 'led', lambda: kit.lamp_lens(600).moved(Loc((0, 0, 12), (180, 0, 0))), [la], 'lens'); add('opening_lamp_foot', gal, lambda: seated(_all(*[bx(x-18, x+18, -40, 40, -40, 11.8) for x in (-200, 200)]), [la]), [la], 'feet of the lamp')
    add('opening_sign', 'label', lambda: _all(kit.plate(200, 130, 2, 6), bx(40, 80, -50, 50, 2, 2.4)), [level(at(u+.075, v+.02, .3))], 'notice at the opening')
    # steps from the sill down to the platform (z 655)
    yi = -(outer_at(v)-wall_at(v))
    add('opening_inner_step', gal, lambda: _all(*[kit.grating(770, 240, 40).moved(Loc((xs, -2560+240*i, 655+200*(3-i)-30))) for i in range(3)], *[_ext(_face(_poly([(xs+x, -2700, 655), (xs+x, -1930, 655), (xs+x, -1930, 700), (xs+x, -2450, 1225), (xs+x, -2700, 1225)])), (6, 0, 0)) for x in (-392, 386)]), what=g+'steps from the opening down to the platform')
    # hatch over the ladder opening of the platform, two leaves, folded shut: the ladder is climbed from it
    add('inner_hatch', 'aluminium', lambda: _all(*[weld_up(bx(-1600, -685, min(q*2, q*398), max(q*2, q*398), 655.2, 661.2), *[bx(-1560, -705, q*y-3, q*y+3, 615, 655.7) for y in (24, 200, 376)]) for q in (1, -1)]), what=g+'lid of two leaves over the ladder opening, shut behind whoever climbs out of the tower; each lies on the platform at both ends and is lifted off by hand (6 kg)', held='own weight')
    zt = web_z(WEBS[0], -900, -40)          # under side of the lower wall over the ladder
    slab = lambda: _ext(_face(kit._circ(2600, -(BED['wt'][0]/2+6)), kit._circ(550, -(BED['wt'][0]/2+6))), (0, 0, BED['wt'][0]+12)).moved(station(WEBS[0])[0])          # the wall, 6 mm larger on both sides: one rail of the ladder ends under it and goes on over it, the other passes the manhole
    add('web_ladder', 'aluminium', lambda: _one(_all(*[bx(x-12, x+12, 440, 500, 655.2, 3560) for x in (-1112, -688)], *[rod((-1099.9, 470, z), (-700.1, 470, z), 14) for z in steps(935, 3560, 280)]))-slab(), what=g+'ladder from the platform through the lower manhole; its rails stand a metre over the wall as a hold, one of them is broken off where it meets the wall', held='two shoes on the platform and two brackets under the wall')
def fittings(add):
    gal = 'galvanised'; g = 'on the bedplate: '
    # ---- stair over the back, port of the crown
    YI, YO = 1000., 1600.; V0, V1 = .955, .185 if NEW else .335          # larger head: the stair climbs on until its platform stands clear above the thicker shoulder
    vs = np.linspace(V0, V1, 200); C_ = [crown(YI, v, 0).position for v in vs]; X_ = np.array([p.X for p in C_]); Z_ = np.array([p.Z for p in C_]); dl = np.r_[0, np.cumsum(np.hypot(np.diff(X_), np.diff(Z_)))]
    tx, tz = np.gradient(X_, dl), np.gradient(Z_, dl); H = 190.; Px, Pz = X_+tz*H, Z_-tx*H; dl2 = np.r_[0, np.cumsum(np.hypot(np.diff(Px), np.diff(Pz)))]; LL = dl2[-1]; ok = Pz > FLOOR+42; Px, Pz, tx, tz, vs = Px[ok], Pz[ok], tx[ok], tz[ok], vs[ok]; dl2 = dl2[ok]-dl2[ok][0]; LL = dl2[-1]; F_ = lambda s: (float(np.interp(s, dl2, Px)), float(np.interp(s, dl2, Pz))); T_ = lambda s: (float(np.interp(s, dl2, tx)), float(np.interp(s, dl2, tz)))
    sm = [F_(s) for s in np.linspace(0, LL, 16)]
    full = lambda: _all(*[spipe([(x, y, z) for x, z in sm], 60) for y in (YI-30, YO+30)]); top_x = F_(LL)[0]+1
    add('stair_stringer', gal, lambda: less(_all(*[spipe([(x, y, z) for x, z in sm], 60, 5) for y in (YI-30, YO+30)]), bx(top_x-300, top_x, 900, 1700, 5000, 7000)), what=g+'stringers of the stair that climbs the back of the casting', held='brackets on machined bosses')
    add('stair_foot', gal, lambda: _all(*[weld_up(cyl(28, 12, FLOOR).moved(Loc((F_(0)[0], y, 0))), bx(F_(0)[0]-80, F_(0)[0]+4, y-28, y+28, FLOOR, FLOOR+12)) for y in (YI-5, YO+5)], *[rod((F_(0)[0], y, FLOOR+12.1), (F_(0)[0], y, F_(0)[1]-4), 26) for y in (YI-5, YO+5)]), what=g+'feet of the stair on the floor'); nt = int(LL/265); ST = [LL*(i+.5)/nt for i in range(nt)]
    add('stair_tread', 'grating', lambda: _one(kit.grating(538, 210, 42)), [Loc((F_(s)[0]+20, (YI+YO)/2, F_(s)[1]-8), (0, 0, 90)) for s in ST], g+'tread of the stair, open grating'); add('stair_tread_clip', gal, lambda: weld_up(bx(-30, 30, .3, 6.3, -32, 28), bx(-30, 30, 6, 60, -6.1, -.1)), [Loc((F_(s)[0]+(20 if y == YI else 20), y, F_(s)[1]-8), (0, 0, 0 if y == YI else 180)) for s in ST for y in (YI, YO)], g+'angle welded to the stringer, a tread lies on it')
    rails = []
    def stair_rail(y):
        o = []; h = lambda s, k: (F_(s)[0]+260*k*max(0, T_(s)[1])**2*.9, y, F_(s)[1]+1000*k); pr = np.linspace(LL*.04, LL*.985, 9)
        for k in (1, .52): o.append(spipe([h(s, k) for s in pr], 42 if k == 1 else 27))
        for s in pr: o.append(rod((F_(s)[0], y, F_(s)[1]+20), h(s, 1), 16))
        return o
    add('stair_rail', 'steel_yellow', lambda: less(_all(weld_up(*stair_rail(YI-30)), weld_up(*stair_rail(YO+30))), full()), what=g+'handrails of the stair')
    BR = [LL/nt*round(q*nt) for q in np.linspace(.05, .97, 8)]          # between two treads
    def bracket(s):
        x, z = F_(s); o = []; v = float(np.interp(s, dl2, vs)); 
        for y in (YI-30, YO+30): p = crown(y, v); a = (p*Loc((0, 0, 52))).position; o += [cyl(58, 8, 25.1).moved(p), cyl(21, 26, 30).moved(p), rod((a.X, a.Y, a.Z), (x, y, z-10), 21)]
        a, b = crown(YI+120, v).position, crown(YO+30, v).position; o.append(rod((x, YI-30, z-34), (x, YO+30, z-34), 17)); return o
    add('stair_bracket', gal, lambda: less(_all(*[weld_up(*bracket(s)) for s in BR]), full()), what=g+'legs with foot plates and cross bars of the stair'); add('stair_boss', 'cast_iron_painted', lambda: rev([(0, -4), (66, -4), (66, 20), (61, 25), (0, 25)]), [crown(y, float(np.interp(s, dl2, vs))) for s in BR for y in (YI-30, YO+30)], g+'cast boss under a stair leg')
    add('stair_boss_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(12, 28).moved(Loc((45*math.cos(a), 45*math.sin(a), 33.1))) for a in (.8, 2.37, 3.94, 5.5)]), [crown(y, float(np.interp(s, dl2, vs))) for s in BR for y in (YI-30, YO+30)], g+'M12 in the boss')
    # ---- platform at the top of the stair, over the port shoulder
    zp = F_(LL)[1]+60; xp1 = F_(LL)[0]+10; LP = 900 if NEW else 1500; xp0 = xp1-LP
    add('top_platform', 'grating', lambda: kit.grating(LP-10, 616, 40).moved(Loc(((xp0+xp1)/2, 1322, zp-30))), what=g+'service platform behind the generator: reach to nose bolts, sensors and brake'); add('top_platform_beam', gal, lambda: _all(*[kit.channel(535, 100, 50, 6).moved(Loc((x, 1125, zp-81), (0, 0, 90))) for x in (xp0+40, (xp0+xp1)/2-(0 if NEW else 255), xp1-10)]), what=g+'channels of the platform')
    def leg(x, y, y2):
        vv = np.linspace(.0, .6, 61); return crown(y2, float(np.interp(x, [vx(y2, float(q)) for q in vv], vv)))
    def lean(x, y, y2):
        """the place of a leg's foot, turned so that the leg leans between two of its bolts"""
        l = leg(x, y, y2); q = (l.inverse()*Loc((x, y, zp-131.1))).position; return l*Loc((0, 0, 0), (0, 0, math.degrees(math.atan2(q.Y, q.X))))
    LG = [(x, y, y2) for x in (xp0+65, *(() if NEW else ((xp0+xp1)/2-280,)), xp1+15-30) for y, y2 in ((1223, 1180), (1590, 1500))]
    add('top_platform_leg', gal, lambda: _all(*[weld_up(cyl(60, 8, 26.1).moved(leg(*q)), cyl(24, 32, 30).moved(leg(*q)), rod(xyz(leg(*q)*Loc((0, 0, 56))), (q[0], q[1], zp-131.1), 24)) for q in LG]), what=g+'legs of the platform on the shoulder of the casting'); add('top_platform_boss', 'cast_iron_painted', lambda: rev([(0, -4), (68, -4), (68, 20), (62, 26), (0, 26)]), [lean(*q) for q in LG], g+'cast boss under a platform leg'); add('top_platform_boss_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(12, 28).moved(Loc((48*math.cos(a), 48*math.sin(a), 34.1))) for a in np.arange(4)*math.pi/2+math.pi/4]), [lean(*q) for q in LG], g+'M12 of a platform leg')
    def prail():
        o = []; c = [(xp1-30, 1649), (xp0-17, 1649), (xp0-17, 1030)]
        for a, b in zip(c[:-1], c[1:]):
            for h, d in ((1100, 42), (560, 27)): o.append(rod((*a, zp+h), (*b, zp+h), d/2))
            n = 3
            for i in range(n+(b == c[-1])): t = i/n; o.append(rod((a[0]*(1-t)+b[0]*t, a[1]*(1-t)+b[1]*t, zp-30.9), (a[0]*(1-t)+b[0]*t, a[1]*(1-t)+b[1]*t, zp+1100), 17))
        o += [bx(xp0-17, xp1-30, 1631, 1636, zp+2, zp+110), bx(xp0-4, xp0+1, 1030, 1636, zp+2, zp+110)]; return o
    add('top_platform_rail', 'steel_yellow', lambda: weld_up(*prail()), what=g+'handrail and kick plate of the platform')
    # ---- cable ladder on the crown
    # larger head: it begins behind the joint, where the tensioner has gone past; the wall there has no hole, so cables and pipes go on forward outside, and that last stretch is not drawn
    E0, E1, E2 = (.105, .11, .125) if NEW else (.07, .08, .1); vt = np.linspace(.965, E0, 60); up = lambda y, h, n=16, a=.965, b=E0: [xyz(crown(y, v, h)) for v in np.linspace(a, b, n)]
    def railstrip(y):
        a, b = up(y, 96, 24), up(y, 156, 24); f = _face(_poly([(p[0], y-2, p[2]) for p in a+b[::-1]])); return _ext(f, (0, 4, 0))
    add('back_tray_rail', gal, lambda: _all(railstrip(-250), railstrip(250)), what=g+'side rails of the cable ladder over the back', held='stand-offs'); RV = np.linspace(.955, E1, 34)
    add('back_tray_rung', gal, lambda: bx(-12, 12, -247.9, 247.9, 104, 116), [crown(0, v) for v in RV], g+'rung of the cable ladder'); add('back_tray_foot', gal, lambda: _all(*[weld_up(bx(-25, 25, y-22, y+22, 6.1, 14), bx(-20, 20, y-4, y+4, 13, 103.9)) for y in (-215, 215)]), [crown(0, v) for v in np.linspace(.94, E2, 14)], g+'stand-off of the cable ladder')
    add('back_tray_pad', 'cast_iron_painted', lambda: kit.plate(110, 84, 36, 12).moved(Loc((0, 0, -30))), [crown(0, v)*Loc((0, y, 0)) for v in np.linspace(.94, E2, 14) for y in (-215, 215)], g+'cast pad, milled, under a stand-off'); BARE['back_tray_pad'] = top_only(6)
    add('back_tray_foot_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(10, 20).moved(Loc((x, y+12*(1 if y > 0 else -1), 14))) for y in (-215, 215) for x in (-15, 15)]), [crown(0, v) for v in np.linspace(.94, E2, 14)], g+'M10 of a stand-off')
    rng = np.random.default_rng(3); ys = [(-215, 38), (-172, 38), (-128, 38), (-85, 30), (-50, 30), (-16, 24), (14, 24), (42, 24), (72, 18), (95, 18), (118, 18), (140, 14), (158, 14), (176, 14), (195, 14), (212, 11)]
    def cab(y, d): return spipe([xyz(crown(0, v)*Loc((0, y+float(rng.uniform(-1.5, 1.5)), 117+d/2))) for v in (.965, *RV, .1 if NEW else .062)], d)
    for nm, mat, sel in (('black', 'cable_black', lambda i: i % 5 not in (3, 4)), ('grey', 'cable_grey', lambda i: i % 5 == 3), ('blue', 'cable_blue', lambda i: i % 5 == 4)): add(f'back_tray_cable_{nm}', mat, lambda sel=sel: _all(*[cab(y, d) for i, (y, d) in enumerate(ys) if sel(i)]), what=g+'cables from the generator, the brakes and the main bearing to the cabinets')
    TR = crown(0, .052); add('back_tray_transit', 'steel_painted', lambda: less(less(bx(-70, 40, -290, 290, -60, 215), bx(-60, 41, -262, 262, 104, 190)), body(0).moved(TR.inverse())), [TR], g+'frame where the cables pass into the casting'); add('back_tray_transit_block', 'rubber', lambda: _all(*[bx(-58, 38, -261+58.2*j, -261+58.2*j+57.4, 104.5+42.7*k, 104.5+42.7*k+42.3) for j in range(9) for k in range(2)]), [TR], g+'rubber blocks that seal round the cables'); add('back_tray_transit_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(12, 270).moved(Loc((x, y, 215.1))) for y in (-276, 276) for x in (-48, 18)]), [TR], g+'M12 x 270 through both cheeks of the frame into the casting', 'thread in the casting')
    def lead(sel):
        o = []
        for i, (y, d) in enumerate(ys):
            if not sel(i): continue
            a = (crown(0, .965)*Loc((0, y, 117+d/2))).position; b = (crown(0, .99)*Loc((0, y, 117+d/2))).position; sg = 1 if y > 0 else -1; k = len(ys)-1-i if y > 0 else i; r = 3447+sum(q[1]+5 for q in (ys[::-1] if y > 0 else ys)[:k])+d/2; z = 649.3+d/2; x9 = r-3447+3152          # the outermost turns first, so none crosses another
            o.append(kit.cable([xyz(a), xyz(b), (r, y, z), (r, sg*560, z)]+[(r*math.cos(deg(q)), sg*r*math.sin(deg(q)), z) for q in (13, 18)]+[(x9, sg*1500, z), (x9, sg*3440, z), (x9, sg*3730, 800), (x9, sg*4186.8, 800)], d))
        return _all(*o)
    add('under_floor_cable', 'cable_black', lambda: lead(lambda i: i % 5 not in (3, 4)), what='cables of the casting on their way under the floor to the cabinets on both sides'); add('under_floor_cable_grey', 'cable_grey', lambda: lead(lambda i: i % 5 in (3, 4)), what='cables under the floor')
    add('under_floor_tray', gal, lambda: kit.tray(2150, 300).moved(Loc((3292, 1560, 636), (0, 0, 90))), [Loc(), Loc((0, -5270, 0))], 'cable tray under the floor, through the man hole of the girder')
    add('casting_cable_box', 'cabinet', lambda: kit.junction_box(430, 430, 170), [Loc((3360, sg*4187, 845), (-90*sg, 0, 0)) for sg in (1, -1)], 'box over the man hole of the girder: here the cables of the casting are joined to those of the cabinets', fill=.09)          # drawn full: 2 mm sheet and terminals are 20 of 250 kg
    add('under_floor_arc_tray', gal, lambda: _one(_ext(_face(_poly([(r*math.cos(deg(q)), r*math.sin(deg(q)), 633) for r, w in ((3440, 1), (3710, -1)) for q in np.linspace(-24, 24, 25)[::w]])), (0, 0, 2))), what='sheet under the cables that come down from the casting'); add('under_floor_tray_leg', gal, lambda: weld_up(bx(3400, 3440, -20, 20, 410.1, 632.9), bx(3439, 3640, -15, 15, 620, 632.9)), [polar(0, a) for a in (-19, -7, 9, 18)], 'leg of the cable tray on the drive ring')
    add('back_tray_tie', 'plastic_black', lambda: _all(bx(-2.5, 2.5, -232, 228, 156.5, 158), bx(-2.5, 2.5, -233.5, -232, 100, 158), bx(-2.5, 2.5, 228, 229.5, 100, 158), bx(-6, 6, 60, 70, 158, 163), bx(-3, 3, 70, 98, 158.5, 160)), [crown(0, v, 0, float(rng.uniform(-5, 5))) for v in np.linspace(.94, .115 if NEW else .09, 26)], g+'cable tie over the bundle')
    # ---- pipes, starboard of the crown
    PV = np.linspace(.95, E2, 13)
    for i, (y, d, mat) in enumerate(((-640, 60.3, 'stainless'), (-740, 60.3, 'stainless'), (-845, 42.4, 'stainless'), (-920, 33.7, 'galvanised'), (-990, 33.7, 'galvanised'))):
        if i < 3: continue          # a cooled brake shroud and an oil drain that this machine does not have
        h = 44; U = ((.36, .7), (.42, .63))[i-3]; add(f'back_pipe_{i}', mat, lambda y=y, d=d, U=U: less(spipe([xyz(crown(y, v, 48)) for v in (.965, *np.linspace(.95, .115 if NEW else .1, 37), .1 if NEW else .085)], d, 3), *[bx(-1, 1, -60, 60, 0, 110).moved(along(y, v)) for v in U]), what=g+('compressed air for the tools in the hub' if i == 3 else 'grease from the store to the pumps at the main bearings'))
        add(f'back_pipe_clamp_{i}', 'plastic_grey', lambda d=d: with_bolts(_all(_one(bx(-15, 15, -d/2-16, d/2+16, 0, 47.3)-rod((-20, 0, 48), (20, 0, 48), d/2+.1)), _one(bx(-15, 15, -d/2-16, d/2+16, 48.6, 52+d/2)-rod((-20, 0, 48), (20, 0, 48), d/2+.1)), bx(-15, 15, -d/2-16, d/2+16, 52.1+d/2, 56+d/2)), [kit.bolt(8, 60, 'socket').moved(Loc((0, s*(d/2+9), 56.1+d/2))) for s in (1, -1)]), [along(y, v) for v in PV], g+'split pipe clamp')
        add(f'back_pipe_union_{i}', 'zinc_flake', lambda d=d: with_bolts(_all(*[_one(bx(-34, 34, -d/2-17, d/2+17, a, b)-rod((-60, 0, 48), (60, 0, 48), d/2+.1)) for a, b in ((48-d/2-9, 47.4), (48.6, 48+d/2+9))]), [kit.bolt(8, 46, 'socket').moved(Loc((x, s*(d/2+9), 48+d/2+9.1))) for s in (1, -1) for x in (-22, 22)]), [along(y, v) for v in U], g+'split coupling over the joint of two lengths of pipe, rubber lined', '4 M8')
        L0 = crown(y, .085, 48); n_, x_ = (L0*Loc((0, 0, 1))).position-L0.position, (L0*Loc((1, 0, 0))).position-L0.position
        add(f'back_pipe_bend_{i}', mat, lambda d=d: kit.elbow(d, 47, 88), [Plane(origin=L0.position, x_dir=n_*-1, z_dir=x_*-1).location], g+'bend of the pipe into the casting'); add(f'back_pipe_nozzle_{i}', 'steel_machined', lambda d=d: _all(tube(d/2+17, d/2+1, 12, 0)), [crown(y, .085)*Loc((-47, 0, 1))], g+'flange where the pipe goes through the wall')
        add(f'back_pipe_nozzle_bolt_{i}', 'zinc_flake', lambda d=d: _all(*[kit.bolt(6, 24).moved(Loc(((d/2+9.5)*math.cos(q), (d/2+9.5)*math.sin(q), 12))) for q in (.785, 2.356, 3.927, 5.498)]), [crown(y, .085)*Loc((-47, 0, 1))], g+'M6 of the flange, tapped in the casting')
        if NEW: add(f'back_pipe_cap_{i}', 'plastic_red', lambda d=d: _one(cyl(d/2+3, 26, -.1)-cyl(d/2+.1, 22, -.2)), [Plane(origin=crown(y, .1, 48).position, z_dir=(crown(y, .1, 48).position-crown(y, .105, 48).position)).location*Loc((0, 0, -20))], g+'cap on the end of the pipe: its last stretch over the joint to the generator is not drawn')
        def tail(y=y, d=d, i=i):
            a, b = crown(y, .965, 48).position, crown(y, .985, 48).position; j = 4-i; z = 470.2+d/2; return kit.pipe([xyz(a), xyz(b), (3380+68*j, y, z), (3380+68*j, -1180-30*j, z), (3205+68*j, -1630-30*j, z), (3205+68*j, -3784, z)], d, 110, 3)          # the innermost pipe turns last: none crosses another
        add(f'back_pipe_tail_{i}', mat, tail, what='pipe from the casting under the floor to starboard')
    add('under_floor_pipe_support', gal, lambda: weld_up(bx(3166, 3526, -20, 20, 462, 470), bx(3166, 3174, -20, 20, 465, 637.4), bx(3518, 3526, -20, 20, 465, 650), bx(3443.6, 3526, -20, 20, 642, 650)), [Loc((0, y, 0)) for y in (-2600, -3300)], 'stirrup that hangs from the cable tray and carries the pipes')
    # ---- boxes and sensors
    JB = [(.34, .30, 300, 200, 120), (.33, .42, 200, 150, 90), (.66, .30, 300, 200, 120), (.36, .17 if NEW else .10, 400, 300, 150), (.64, .17 if NEW else .10, 400, 300, 150), (.3, .72, 260, 160, 100), (.68, .62, 300, 200, 120)]
    reserve([(-275, -2134, 3878)], 130); JB = spots(JB, 215)          # an arm of the cable way stands there
    for i, (u, v, a, b, c) in enumerate(JB):
        l = at(u, v, 0, 90); add(f'casting_box_{i}', 'cabinet', lambda a=a, b=b, c=c: kit.junction_box(a, b, c), [l*Loc((0, 0, 26))], g+'terminal box for sensors, brakes and lamps', 'four M10 on cast pads', fill=.2); add(f'casting_box_pad_{i}', 'cast_iron_painted', lambda a=a, b=b: _all(*[kit.plate(56, 46, 34, 10).moved(Loc((x*(a/2-20), y*(b/2-20), -8.1))) for x in (1, -1) for y in (1, -1)]), [l], g+'cast pads under the box')
        ng = max(3, int(a/60)); gs = [(-a/2+a*(k+.5)/ng, 16 if k % 3 else 22) for k in range(ng)]
        add(f'casting_box_gland_{i}', 'plastic_black', lambda gs=gs, b=b, c=c: _all(*[kit.gland(d).moved(Loc((x, -b/2, .4*c), (90, 0, 0))) for x, d in gs]), [l*Loc((0, 0, 26))], g+'cable glands')
        def cabs(gs=gs, b=b, c=c, l=l, u=u, v=v):
            o = []; sp = (at(u, v+.01).position-at(u, v-.01).position).length/.02; sg = 1 if u < .5 else -1; N_ = [k for k in range(len(gs)) if k % 4 != 3]; toward = (at(u+.004*sg, v).position-at(u, v).position).dot((l*Loc((1, 0, 0))).position-l.position) > 0          # does own x look to the crown: then the last cable turns first
            for k, (x, d) in enumerate(gs):
                if k % 4 == 3: continue
                j = N_.index(k); j = len(N_)-1-j if toward else j; yc = 205-26*(len(N_)-1-j)
                v2 = min(.96, v+(b/2+150+30*j)/sp); ut = uy(sg*262, v2+.012); ys_ = [l*Loc((x, -b/2-3, 26+.4*c)), l*Loc((x, -b/2-70, 24+.4*c))]; H_ = (52, 92, 110, 134, 154)
                q = [xyz(z) for z in ys_]+[xyz(at(u+(ut-u)*t, v2, h+d/2)) for t, h in zip((.12, .35, .6, .82, .95), H_)]+[xyz(crown(sg*yc, v2+.012, 196)), xyz(crown(sg*yc, v2+.05, 188))]; o.append(spipe(q, d))
            return _all(*o)
        add(f'casting_box_cable_{i}', 'cable_black', cabs, None, g+'cables from the box onto the casting')
    # sensors
    VS = [at(*q) for q in spots([(.29, .2), (.71, .2), (.42, .55), (.26, .6)], 45, True)]; SQ = [at(*q) for q in spots([(.38, .48), (.62, .48), (.25, .55), (.75, .55), (.30, .24), (.70, .24)], 80)]
    add('vibration_sensor', 'stainless', lambda: _all(kit._hexc(24, 12, 14, True), cyl(11, 40, 26), cyl(8, 12, 66)), VS, g+'vibration sensor', 'M8 in a machined boss'); add('vibration_sensor_boss', 'cast_iron_painted', lambda: rev([(0, -3), (30, -3), (30, 11), (27, 14), (0, 14)]), VS, g+'boss under the sensor')
    add('strain_gauge_cover', 'aluminium', lambda: with_bolts(kit.plate(120, 80, 22, 10), [kit.bolt(5, 20, 'button').moved(Loc((x, y, 22))) for x in (-50, 50) for y in (-30, 30)]), SQ, g+'cover over strain gauges: count the load cycles of the casting')
    # ---- door: steps, grab handles, gate, lamp, signs
    for s, n in ((1, 'port'), (-1, 'stbd')):
        ysk = side(0, 1500, 0, s).position.Y; add(f'door_step_{n}', gal, lambda s=s, ysk=ysk: _all(kit.grating(1000, 260, 40).moved(Loc((0, ysk+s*200, FLOOR+130))), *[bx(x-4, x+4, min(ysk+s*70, ysk+s*330), max(ysk+s*70, ysk+s*330), FLOOR, FLOOR+158) for x in (-504.5, 504.5)]), what=g+'step at the side door')
        add(f'door_grab_{n}', 'steel_yellow', lambda: _all(kit.handle(420)), [level(side(x, 2200, 46.5, s), True) for x in (-1003, 1003)], g+'grab handle beside the door')
        add(f'door_gate_{n}', 'steel_yellow', lambda s=s: weld_up(*[kit.rod(xyz(side(-165, z, 70, s)), xyz(side(930, z, 87, s)), 17) for z in (2050, 2450)], *[kit.rod(xyz(side(-160, z0, 70, s)), xyz(side(-160, z1, 70, s)), 15) for z0, z1 in ((1512, 2050), (2050, 2466))]), what=g+'swing gate across the free half of the side door; cables and grease lines have the other half') if s < 0 else None
        add(f'door_lamp_{n}', 'aluminium', lambda: kit.lamp(600).moved(Loc((0, 0, 0), (180, 0, 0))), [level(side(-95*(s > 0), 3190, 12, s))], g+'lamp over the side door'); add(f'door_lamp_lens_{n}', 'led', lambda: kit.lamp_lens(600).moved(Loc((0, 0, 0), (180, 0, 0))), [level(side(-95*(s > 0), 3190, 12, s))], g+'lens'); add(f'door_lamp_foot_{n}', gal, lambda s=s: seated(_all(*[bx(x-18, x+18, -40, 40, -40, 11.8) for x in (-200, 200)]), [level(side(-95*(s > 0), 3190, 0, s))]), [level(side(-95*(s > 0), 3190, 0, s))], g+'feet of the lamp')
        SG = [side(-1190, 2500, .3, s), side(-1200, 2300, .3, s, 3), side(1190, 2560, .3, s, -2), side(1250, 2330, .3, s)]
        add(f'door_sign_yellow_{n}', 'label_yellow', lambda: prism([(-88, -76), (88, -76), (0, 76)], 2).moved(Loc((0, 0, 0), (0, 0, 90))), SG[:1]+SG[2:3], g+'warning sign: turning parts, crush point'); add(f'door_sign_{n}', 'label', lambda: _all(kit.plate(130, 200, 2, 6), bx(-50, 50, 40, 80, 2, 2.4), *[bx(-50, 40-10*(j % 2), -70+20*j, -62+20*j, 2, 2.4) for j in range(4)]), SG[1:2]+SG[3:], g+'notice at the side door')
    # ---- earth points
    EP = spots([(.28, .55), (.72, .55), (.33, .90), (.68, .90), (.41, .15 if NEW else .10), (.60, .15 if NEW else .10)], 70)
    add('earth_boss', 'cast_iron_painted', lambda: rev([(0, -3), (32, -3), (32, 14), (28, 18), (0, 18)]), [at(u, v) for u, v in EP], g+'earth boss'); add('earth_bolt', 'stainless', lambda: _all(kit.bolt(16, 30).moved(Loc((0, 0, 31))), tube(17, 8.7, 3, 27.9)), [at(u, v) for u, v in EP], g+'M16 of the earth point')
    def strap(l, dy):
        a = [l*Loc((0, 0, 23.6)), l*Loc((50, 4, 27)), l*Loc((120, dy, 60)), l*Loc((200, dy, 20)), l*Loc((280, dy, 6))]; w = Wire([Edge.make_spline([Vector(*xyz(q)) for q in a])]); y = (l*Loc((0, 1, 0))).position-l.position; pl = Plane(origin=w.position_at(0), x_dir=y, z_dir=w.tangent_at(0)); return Solid(_sw(w, pl, 34, 5))
    add('earth_strap', 'copper', lambda: _all(*[strap(at(u, v), 25*(-1)**i) for i, (u, v) in enumerate(EP)]), what=g+'braided copper earth strap', coat=(.42, .2, .1)); add('earth_strap_lug', 'zinc_flake', lambda: bx(-20, 34, -19, 19, 18.2, 20), [at(u, v) for u, v in EP], g+'lug of the earth strap')
    add('anti_slip_pad', 'plastic_black', lambda: kit.plate(230, 150, 1.6, 18), [crown(y, v, 1.2, float(rng.uniform(-4, 4))) for v in np.linspace(.09, .36, 7) for y in (560, 700)], g+'anti-slip pad, one a step', coat=(.05, .05, .05))
    add('casting_plate', 'aluminium', lambda: kit.data_plate(220, 140), [at(*q, .4, 90) for q in spots([(.31, .57), (.69, .57)], 140)], g+'name plate of the main frame')
def _sw(w, pl, a, b):
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
    f = (pl*Rectangle(a, b)).face(); return kit._so(BRepOffsetAPI_MakePipe(w.wrapped, f.wrapped).Shape())
# ====================================================================== hydraulic power unit, yaw grease, encoder, lock, brushes
HPU_BOLTS = [(-490, -595), (450, -595), (-490, 595), (680, 0)]          # local; deck.py knows them as guests
def hydraulics(add):
    g = 'hydraulic unit: '; gal = 'galvanised'; O = Loc((-3560, 3270, FLOOR)); at0 = lambda *p, **q: O*Loc(*p, **q)
    A = lambda n, mat, f, w, at_=None, **q: add('hpu_'+n, mat, f, [O*l for l in (at_ or [Loc()])], g+w, **q)
    # local: x -640..640, y -560..560 (aisle side is -y), z from the floor
    A('drip_tray', 'galvanised', lambda: _one(prism([(-650, -560), (650, -560), (650, 265), (445, 265), (445, 560), (-650, 560)], 60, 60)-prism([(-647, -557), (647, -557), (647, 262), (442, 262), (442, 557), (-647, 557)], 100, 63)), 'drip tray, holds the whole tank; one corner cut out for the post of the crane portal'); A('tray_foot', gal, lambda: weld_up(*[kit.channel(L, 60, 40, 6).moved(Loc((x, -550, 30), (0, 0, 90))) for x, L in ((-500, 1100), (460, 790))], *[bx(*q, 0, 9.9) for q in ((-540, -440, -630, -540), (400, 500, -630, -540), (-540, -440, 540, 630), (455, 740, -40, 40))]), 'feet of the tray, with four lugs for the floor screws'); A('anchor_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(16, 66).moved(Loc((x, y, 13.2))) for x, y in HPU_BOLTS]), 'M16 through the grating with plate and nut under it, one at each corner'); A('anchor_nut', 'zinc_flake', lambda: _all(*[q.moved(Loc((x, y, 0))) for x, y in HPU_BOLTS for q in (kit.washer(16).moved(Loc((0, 0, 9.95))), less(bx(-35, 35, -35, 35, -36.4, -30.3), cyl(8.4, 20, -40)), kit.nut(16).moved(Loc((0, 0, -36.5), (180, 0, 0))))]), 'washer above, plate and nut under the grating at each anchor bolt')
    A('tank', 'paint_dark', lambda: _one(weld_up(prism(_rr(880, 620, 40), 470, 150), prism(_rr(930, 670, 30), 10, 610)).moved(Loc((-120, 130, 0)))-prism(_rr(870, 610, 36), 480, 155).moved(Loc((-120, 130, 0)))-cyl(95, 40, 600, -300, 180)), 'oil tank, 240 litres'); A('oil', 'grease', lambda: less(prism(_rr(869, 609, 35), 330, 155.2).moved(Loc((-120, 130, 0))), pump_(), strainer_()), 'oil')
    A('tank_leg', 'paint_dark', lambda: _all(*[bx(x-30, x+30, y-30, y+30, 63.2, 149.8) for x in (-500, 260) for y in (-120, 380)]), 'legs of the tank'); A('tank_lid', 'paint_dark', lambda: prism(_rr(930, 670, 30), 14, 620.2).moved(Loc((-120, 130, 0))), 'lid of the tank, carries pump and valves'); A('tank_lid_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(10, 30).moved(Loc((x-120, y+130, 634.2))) for x in np.linspace(-445, 445, 8) for y in (-322, 322)], *[kit.bolt(10, 30).moved(Loc((x-120, y+130, 634.2))) for y in (-160, 0, 160) for x in (-452, 452)]), 'M10 round the lid')
    A('clean_out_cover', 'paint_dark', lambda: with_bolts(_all(rev([(0, 0), (150, 0), (150, 14), (0, 14)]).moved(Loc((-300, -180.2, 370), (90, 0, 0))), kit.handle(120).moved(Loc((-300, -194.2, 370), (90, 0, 0)))), [kit.bolt(10, 12).moved(Loc((-300+132*math.cos(a), -194.3, 370+132*math.sin(a)), (90, 0, 0))) for a in np.arange(10)*math.pi/5]), 'clean-out cover')
    A('level_glass', 'glass', lambda: bx(158, 182, -205, -196, 270, 530), 'level glass'); A('level_glass_frame', 'aluminium', lambda: _all(_one(bx(145, 195, -200, -180.2, 235, 565)-bx(158.1, 181.9, -300, -190, 260, 540)), rod((170, -209, 250), (170, -200, 250), 9), rod((170, -209, 552), (170, -200, 552), 9)), 'frame of the level glass with thermometer')
    A('oil_seen', 'label_yellow', lambda: bx(160, 180, -195.8, -190.2, 262, 470), 'oil standing in the glass', coat=(.55, .25, .02))
    # motor upright on the lid, pump hangs in the tank
    MX, MY = -300., 180.
    A('motor', 'paint_blue', lambda: weld_up(kit.motor(240, 400)).moved(Loc((MX, MY, 800), (0, -90, 0))), 'motor 11 kW, assumed', fill=.7); A('bell_housing', 'cast_iron_painted', lambda: rev([(60, 634.4), (150, 634.4), (150, 652), (118, 652.1), (105, 664), (105, 780), (140, 788), (140, 807.8), (60, 807.8)]).moved(Loc((MX, MY, 0))), 'bell housing between motor and pump'); A('bell_bolt', 'zinc_flake', lambda: _all(*[kit.bolt(12, 30).moved(Loc((MX+132*math.cos(a), MY+132*math.sin(a), 652))) for a in np.arange(8)*math.pi/4+.3]), 'M12 of the bell housing')
    A('coupling', 'rubber', lambda: tube(44, 26.2, 60, 690).moved(Loc((MX, MY, 0))), 'coupling'); pump_ = lambda: weld_up(rev([(0, 440), (55, 440), (62, 470), (62, 560), (85, 566), (85, 619.8), (0, 619.8)]).moved(Loc((MX, MY, 0))), kit.pipe([(MX+63, MY, 520), (MX+130, MY, 520), (MX+130, MY, 262)], 42, 60, 3)); strainer_ = lambda: _all(tube(48, 22, 90, 170), tube(50, 22, 8, 260.1)).moved(Loc((MX+130, MY, 0))); A('pump', 'cast_iron', pump_, 'axial piston pump, under oil')
    A('suction_strainer', 'stainless', strainer_, 'suction strainer')
    # manifold with solenoid valves
    VX = (-50, 30, 110, 190, 270)
    A('manifold', 'aluminium', lambda: _one(bx(-100, 340, 40, 200, 680, 820)-[rod((x, 20, 750), (x, 100, 750), 9) for x in VX[1:]]), 'drilled valve block'); A('manifold_foot', 'steel_machined', lambda: _all(*[bx(x-20, x+20, 50, 190, 634.4, 679.8) for x in (-60, 300)]), 'feet of the block')
    A('valve_body', 'paint_dark', lambda: _all(*[bx(x-24, x+24, 60, 180, 820.2, 868) for x in VX]), 'directional valves: rotor brake, yaw brake hold, yaw brake slip, rotor lock, spare'); A('solenoid', 'plastic_black', lambda: _all(*[q for x in VX for q in (bx(x-22, x+22, 6, 59.8, 822, 866), bx(x-22, x+22, 180.2, 234, 822, 866))]), 'solenoids'); A('solenoid_plug', 'plastic_grey', lambda: _all(*[q for x in VX for y in (14, 192) for q in (bx(x-14, x+14, y, y+32, 866.2, 892), rev([(0, 0), (7, 0), (7, 14), (0, 14)]).moved(Loc((x, y+16, 892))))]), 'connectors with a lamp'); A('solenoid_lamp', 'led_green', lambda: _all(*[bx(x-5, x+5, 20+j*178-(4 if j == 0 else -10), 23+j*178-(4 if j == 0 else -10), 892.1, 893) for x, j in ((-50, 0), (110, 1), (270, 0))]), 'lamps: valve open')
    A('solenoid_wire', 'cable_black', lambda: _all(*[kit.cable([(x, y, 906.2), (x, y, 955), ((x-133)/2, (y+yo)/2, 962), (-133, yo, 955), (-133, yo, 634.4)], 7) for y, y0, dy in ((30, 60, 10), (208, 150, -10)) for j, x in enumerate(VX) for yo in (y0+dy*j,)]), 'wires of the valves, down beside the block to the terminal box')
    A('relief_valve', 'brass', lambda: _all(*[weld_up(kit._hexc(32, 40, 0, True), rev([(0, 39), (12, 39), (12, h), (0, h)]), *c).moved(Loc((x, 200.2, 730), (-90, 0, 0))) for x, h, c in ((200, 81, [rev([(0, 80), (18, 80), (18, 96), (0, 96)])]), (290, 76, []))]), 'relief valve with sealed cap, and throttle')
    A('gauge', 'stainless', lambda: _all(*[kit.gauge().moved(Loc((x, -100, 700))) for x in (0, 100, 200)]), 'gauges: pump, rotor brake, yaw brake'); A('gauge_rail', gal, lambda: weld_up(bx(-40, 240, -118, -82, 690, 699.8), *[bx(x-10, x+10, -112, -88, 634.4, 691) for x in (-28, 228)]), 'shelf of the gauges'); A('gauge_line', 'copper', lambda: _all(*[kit.pipe([(x, -100, 689), (x, -100, 662), (x+20, -40, 662), (x+20, 39, 700)], 6, 20) for x in (0, 100, 200)]), 'gauge lines')
    # filters, accumulators
    A('pressure_filter', 'aluminium', lambda: kit.filter_bowl(110).moved(Loc((-140, -62, 900))), 'pressure filter'); A('filter_indicator', 'plastic_red', lambda: rev([(0, 0), (11, 0), (11, 12), (8, 26), (0, 26)]).moved(Loc((-140, -62, 900.2))), 'clogging indicator'); A('filter_bracket', gal, lambda: _all(bx(-200, -80, -142, -130.3, 634.4, 890)), 'bracket of the filter')
    A('return_filter', 'aluminium', lambda: with_bolts(rev([(0, 634.4), (86, 634.4), (86, 654), (62, 660), (62, 716), (74, 722), (74, 744), (0, 750)]).moved(Loc((-60, 352, 0))), [kit.bolt(8, 18).moved(Loc((-60+75*math.cos(a), 352+75*math.sin(a), 654.1))) for a in np.arange(4)*math.pi/2+.7], .1, 9), 'return filter on the lid'); A('breather', 'plastic_black', lambda: rev([(0, 634.4), (14, 634.4), (14, 660), (42, 664), (42, 740), (34, 752), (0, 752)]).moved(Loc((-480, -110, 0))), 'filler cap and breather with drying beads')
    AC = [(500, -330), (500, -90), (500, 150)]
    A('accumulator', 'paint_red', lambda: rev([(0, 330), (40, 330), (40, 350), (70, 366), (100, 400), (109, 440), (109, 1060), (100, 1100), (70, 1134), (30, 1148), (0, 1148), (0, 1130), (26, 1130), (60, 1118), (85, 1092), (92, 1058), (92, 442), (85, 408), (60, 384), (30, 368), (0, 368)]), 'bladder accumulator, 25 litres, hollow with a wall of 17 mm: brakes hold when the power fails', [Loc((x, y, 0)) for x, y in AC]); A('accumulator_valve', 'brass', lambda: _all(rev([(0, 1148.2), (18, 1148.2), (18, 1180), (12, 1184), (12, 1200), (0, 1200)])), 'gas valve under its cap', [Loc((x, y, 0)) for x, y in AC]); A('accumulator_block', 'steel_machined', lambda: _all(bx(-35, 35, -35, 35, 262, 329.8), kit._hexc(28, 24, 0, True).moved(Loc((-35.2, 0, 296), (0, -90, 0)))), 'safety block with drain', [Loc((x, y, 0)) for x, y in AC])
    A('accumulator_plate', 'aluminium', lambda: kit.data_plate(90, 60).moved(Loc((0, -109.4, 800), (90, 0, 0))), 'pressure vessel plate', [Loc((x, y, 0)) for x, y in AC])
    A('accumulator_strap', gal, lambda: _all(*[weld_up(tube(113, 109.2, 40, z), less(bx(60, 126.8, -60, 60, z, z+40), cyl(111, 60, z-10))) for z in (480, 1000)]), 'straps of an accumulator with the saddle that screws to the rack', [Loc((x, y, 0)) for x, y in AC])
    A('accumulator_rack', gal, lambda: weld_up(*[bx(627, 678.5, -480, 225, z, z+40) for z in (480, 1000)], *[bx(678, 728, y-25, y+25, 0, 1240) for y in (-440, 190)], *[bx(678, 760, y-40, y+40, 0, 12) for y in (-440, 190)]), 'rack behind the accumulators')
    A('accumulator_base', gal, lambda: _all(bx(440, 600, -400, 230, 250, 261.8), *[bx(x, x+6, -390, 220, 63.2, 249.8) for x in (445, 585)]), 'base under the accumulators')
    A('accumulator_pipe', 'stainless', lambda: weld_up(kit.pipe([(440, -330, 296), (400, -330, 296), (400, 150, 296), (440, 150, 296)], 22, 50), kit.pipe([(441, -90, 296), (400, -90, 296)], 18), kit.pipe([(400, -230, 300), (400, -230, 650)], 20), kit.pipe([(400, -300, 296), (400, -347, 296)], 20)), 'pressure line to the accumulators')
    A('hose_a', 'hose_black', lambda: _all(bend_hose([(-209, -62, 876), (-262, -62, 880), (-340, -45, 800), (-420, -20, 720), (-420, -20, 634.5)], 20), bend_hose([(-71, -62, 876), (-20, -62, 880), (-20, -50, 780), (-30, -30, 722), (-30, 39.8, 722)], 20), bend_hose([(400, -230, 650.1), (400, -230, 730), (375, -130, 790), (320, -30, 752), (320, 39.8, 752)], 19)), 'hoses of the unit')
    # terminal box, emergency stop, sign
    A('terminal_box', 'cabinet', lambda: kit.junction_box(300, 260, 140).moved(Loc((-330, -560.2+30, 900), (90, 0, 0))), 'terminal box', fill=.15); A('box_post', gal, lambda: _all(bx(-520, -480, -529.8, -490, 63.2, 1100), bx(-180, -140, -529.8, -490, 63.2, 1100), bx(-479.8, -180.2, -529.8, -520, 780, 1020)), 'posts of the terminal box')
    A('stop_button', 'plastic_red', lambda: kit.stop_button().moved(Loc((-160, -530.2, 1072), (90, 0, 0))), 'stop button'); A('box_sign', 'label_yellow', lambda: prism([(-60, -52), (60, -52), (0, 52)], 1.5).moved(Loc((-330, -670.4, 930), (90, 0, 0))), 'warning: high pressure, stored energy'); A('box_gland', 'plastic_black', lambda: _all(*[kit.gland(16).moved(Loc((x, -600, 769.5), (180, 0, 0))) for x in (-430, -380, -330, -280, -230)]), 'glands')
    A('box_cable', 'cable_black', lambda: _all(*[kit.cable([(x, -600, 772), (x, -600, 640-15*k), (x+30, -500, 400-20*k), (x+30, -440-10*k, 90), (-600, -440-10*k, 90) if k % 2 else (-150-20*k, -440-10*k, 90)], 14) for k, x in enumerate((-430, -380, -330, -280, -230))]), 'cables of the unit')
    # lines to the port brake_pressure: stator (6990, 3600, -3400) = nacelle (-5435, 3600, 1502)
    def lines():
        o = []
        for k in range(4):
            y = 3540+40*k; z = FLOOR+700+30*k; x0 = -3540+34*k; x = -4030-34*k
            o.append(kit.pipe([(x0, 3471, z), (x0, 3745, z), (x, 3745, z), (x, y, z), (-4470-34*k, y, z), (-4470-34*k, y, 1491.5), (-5335, y, 1491.5), (-5435, y, 1502)], 16, 55, 2))
        return _all(*o)
    add('brake_line', 'stainless', lines, what='four lines from the hydraulic unit to the port brake_pressure at the generator frame', held='clamps on a bar')
    add('brake_line_union', 'zinc_flake', lambda: _all(*[_one(kit._hexc(27, 24, 0, True).moved(Loc((-3540+34*k, 3470.2, FLOOR+700+30*k), (-90, 0, 0)))-rod((-3540+34*k, 3460, FLOOR+700+30*k), (-3540+34*k, 3510, FLOOR+700+30*k), 8.05)) for k in range(4)]), what='unions of the brake lines at the valve block')
    add('brake_line_clamp', 'plastic_grey', lambda: _all(_one(bx(-4214, -4186, 3515, 3685, FLOOR+680, FLOOR+810)-[rod((-4230, 3540+40*k, FLOOR+700+30*k), (-4170, 3540+40*k, FLOOR+700+30*k), 8.1) for k in range(4)]), *[_one(bx(x-14, x+14, 3515, 3685, 1474, 1509)-[rod((x-20, 3540+40*k, 1491.5), (x+20, 3540+40*k, 1491.5), 8.1) for k in range(4)]) for x in (-4720, -5180)]), what='clamp blocks of the brake lines')
    add('brake_line_post', 'galvanised', lambda: _all(bx(-4220, -4180, 3580, 3620, FLOOR+10, FLOOR+679.9), bx(-4230, -4140, 3550, 3650, FLOOR, FLOOR+9.9), bx(-5230, -4600, 3590, 3610, 1424, 1464), bx(-4640, -4600, 3585, 3615, 1250, 1423.9), bx(-4640, -4290.2, 3585, 3615, 1210, 1249.9), *[bx(x-14, x+14, 3560, 3640, 1464.1, 1473.9) for x in (-4720, -5180)]), what='post and arm that carry the brake lines from the floor to the generator frame', held='bolted to the floor and to the front channel')
    # feed of the yaw brakes: two hoses along the floor, through the port door, down to the ring pipes
    def feed():
        o = []
        if NEW:
            l = level(side(-680, 1562, 0, 1)); sx = 1 if ((l*Loc((1, 0, 0))).position-l.position).X > 0 else -1
            for k in range(2): X = -660-42*k; A, B = [xyz(l*Loc((sx*(21-42*k), 0, h))) for h in (150, -330)]; o.append(kit.pipe([*([(-3160, 2882, 1626), (-3160, 2680, 1626), (-3160, 2650, 1364), (-2000, 2560, 1364), (-1200, 3010, 1364)] if k == 0 else [(-3310, 3046, 1530), (-3310, 2640, 1530), (-3310, 2604, 1364), (-2000, 2514, 1364), (-1181, 2968, 1364)]), (X-20, 3260-50*k, 1420), A, B, (X, 2425, 1330), (X, 2425, 640), (X, 2300, 540), (X, math.sqrt(2240**2-X*X)+28, 412+28*k)], 27, 60))
            return _all(*o)
        for k in range(2):
            X = -660-42*k; o.append(kit.pipe(([(-3160, 2882, 1626), (-3160, 2680, 1626), (-3160, 2650, 1364), (-2000, 2560, 1364), (-1130, 2950, 1364), (X, 3060, 1390), (X, 3010, 1562)] if k == 0 else [(-3310, 3046, 1530), (-3310, 2640, 1530), (-3310, 2604, 1364), (-2000, 2514, 1364), (-1111, 2908, 1364), (X, 3006, 1390), (X, 2985, 1562)])+[(X, 2520, 1562), (X, 2425, 1440), (X, 2425, 640), (X, 2300, 540), (X, math.sqrt(2240**2-X*X)+28, 412+28*k)], 27, 90))
        return _all(*o)
    add('yaw_brake_feed', 'hose_black', feed, what='pressure and return hose from the hydraulic unit to the ring pipes of the yaw brakes'); add('yaw_brake_feed_end', 'zinc_flake', lambda: _all(*[less(rod((-660-42*k, yr+6, 412+28*k), (-660-42*k, yr+44, 412+28*k), 18), feed(), Solid.make_torus(2240, 8.05, Plane(origin=(0, 0, 412+28*k)))) for k in range(2) for yr in (math.sqrt(2240**2-(660+42*k)**2),)]), what='ends of the brake hoses, screwed onto the ring pipes'); add('yaw_brake_feed_nut', 'zinc_flake', lambda: _all(kit._hexc(41, 40, 0, True).moved(Loc((-3160, 2922.4, 1626), (90, 0, 0))), kit._hexc(41, 40, 0, True).moved(Loc((-3310, 3086.4, 1530), (90, 0, 0)))), what='nuts of the brake hoses at the hydraulic unit')
    add('yaw_brake_feed_clip', 'galvanised', lambda: _all(*[weld_up(less(bx(x-20, x+20, y-60, y+60, FLOOR, FLOOR+6), cyl(2.55, 20, FLOOR-5, x, y)), *[less(bx(x-10, x+10, c-19, c+19, FLOOR+5, 1363.9), rod((x-40, c+40*.0776, 1364), (x+40, c-40*.0776, 1364), 14)) for c in (y+26, y-26)]) for x, y in ((-2750, 2591.4), (-2250, 2553.6))]), what='saddles on the floor for the brake hoses')
    add('yaw_brake_feed_strap', 'galvanised', lambda: _all(*[less(bx(x-10, x+10, y-45, y+45, 1364.1, 1383), *[rod((x-40, c+40*.0776, 1364), (x+40, c-40*.0776, 1364), 14) for c in (y+26, y-26)], cyl(2.8, 60, 1340, x, y)) for x, y in ((-2750, 2591.4), (-2250, 2553.6))]), what='upper halves of the floor clips, laid over the hoses')
    add('yaw_brake_feed_strap_screw', 'zinc_flake', lambda: _all(*[kit.bolt(5, 52, 'button').moved(Loc((x, y, 1383.1))) for x, y in ((-2750, 2591.4), (-2250, 2553.6))]), what='M5 that closes a floor clip, between the two hoses')
    yawgrease(add)
def yawgrease(add):
    gal = 'galvanised'; g = 'yaw grease: '; O = Loc((-3480, -3300, FLOOR))
    A = lambda n, mat, f, w, at_=None, **q: add('ylube_'+n, mat, f, [O*l for l in (at_ or [Loc()])], g+w, **q)
    A('frame', gal, lambda: _all(*[bx(x-20, x+20, 180, 220, 0, 1150) for x in (-220, 220)], bx(-240, 240, 180.1-0+40, 226, 500, 1100), *[bx(x-60, x-20.1, 160, 240, 0, 10) for x in (-220, 220)]), 'stand of the grease pump'); A('hopper', 'glass', lambda: rev([(108, 700), (112, 700), (112, 980), (108, 980)]).moved(Loc((-90, 60, 0))), 'clear hopper'); A('grease', 'grease', lambda: rev([(0, 700.2), (107.8, 700.2), (107.8, 860), (60, 880), (30, 850), (0, 846)]).moved(Loc((-90, 60, 0))), 'grease'); A('hopper_lid', 'plastic_black', lambda: rev([(0, 980.2), (118, 980.2), (118, 1000), (110, 1006), (0, 1010)]).moved(Loc((-90, 60, 0))), 'lid with filler'); A('hopper_rod', 'stainless', lambda: rod((-90, 60, 846), (-90, 60, 979), 6), 'stirrer')
    A('pump_body', 'paint_dark', lambda: less(weld_up(rev([(0, 560), (122, 560), (122, 699.8), (0, 699.8)]).moved(Loc((-90, 60, 0))), bx(-190, 10, 100, 219.8, 590, 670)), cyl(14.8, 72, 555, -90, 60)), 'pump body'); A('pump_motor', 'paint_blue', lambda: weld_up(kit.motor(130, 230)).moved(Loc((-90, 60, 559.8), (0, 90, 0))), 'motor of the pump')
    A('pump_outlet', 'brass', lambda: _all(*[kit._hexc(17, 26, 0, True).moved(Loc((-90, 60, 630), (0, 0, a))*Loc((121.8, 0, 0), (0, 90, 0))) for a in (-80, -50, -20)]), 'pump elements'); A('pump_gauge', 'stainless', lambda: kit.gauge().moved(Loc((220, 200, 1150.2))), 'gauge')
    A('control', 'cabinet', lambda: kit.junction_box(200, 280, 120).moved(Loc((136, 179.8, 880), (90, 0, 0))), 'control box', fill=.15); A('sign', 'label_yellow', lambda: prism([(-40, -34), (40, -34), (0, 34)], 1).moved(Loc((136, 59.6, 900), (90, 0, 0))), 'warning sign'); A('hose', 'hose_black', lambda: _all(*[bend_hose([(-90+150*math.cos(deg(a)), 60+150*math.sin(deg(a)), 630), (-90+200*math.cos(deg(a)), 60+200*math.sin(deg(a)), 628), (40+30*k, -180+20*k, 480), (60+40*k, -150, 200), (60+40*k, -150, 10)], 14) for k, a in enumerate((-80, -50, -20))]), 'feed hoses down to the distributors under the floor')
    A('waste_drum', 'paint_blue', lambda: _one(rev([(0, 0), (180, 0), (184, 8), (180, 16), (180, 150), (186, 156), (180, 162), (180, 300), (186, 306), (180, 312), (180, 452), (184, 460), (176, 460), (176, 6), (0, 6)]).moved(Loc((-10, -330, 0)))), 'drum for old grease'); A('waste_drum_lid', 'paint_blue', lambda: rev([(0, 460.2), (188, 460.2), (188, 472), (0, 472)]).moved(Loc((-10, -330, 0))), 'its lid')
def deckextras(add, ringed):
    """what stands round the ring: grease blocks and lines, waste bottles, encoder, twist switch, lock, lightning brushes, bottom bolts"""
    gal = 'galvanised'; g = 'yaw deck: '
    # nipples and lines to the moving ring, from inside
    ringed('ring_grease_nipple', 'brass', lambda: _one(kit._hexc(14, 18, 0, True)).moved(Loc((0, 0, 0), (0, -90, 0))), 24, RI-.2, 180 if JOINT else 215, phase=6.5, what='grease inlet of the inner ring', cut=False)
    ringed('ring_grease_line', 'stainless', lambda: kit.pipe([(-18, 0, 0), (-52, 0, 0), (-52, 30, 40), (-52, 60, 108)], 8, 25), 24, RI, 180 if JOINT else 215, phase=6.5, what='grease line to one inlet', cut=False)
    BL = [22.5, 90, 146.25, 202.5, 270]          # over the middle of a caliper, between its screws
    add('grease_block', 'steel_machined', lambda: _all(bx(-70, 70, -30, 30, 0, 46), *[kit._hexc(14, 14).moved(Loc((x, s*30, 23), (-90*s, 0, 0))) for x in (-50, -25, 0, 25, 50) for s in (1, -1)], *[rev([(0, 46), (6, 46), (6, 62), (4, 66), (0, 66)]).moved(Loc((x, 0, 0))) for x in (-40, 0, 40)]), [polar(2451, a, YB+54.2, 90) for a in BL], g+'progressive grease distributor on the caliper carrier', opened='whole')
    add('grease_block_line', 'copper', lambda: _all(*[kit.pipe([(x, 44, 23), (x, 75+6*i, 23), (x+(x)*1.2, 120+10*i, 23), (x*3.2, 300-(70 if JOINT else 0), 60+8*i), (x*4, 361-(70 if JOINT else 0), 100)], 8, 22) for i, x in enumerate((-50, -25, 0, 25, 50))]), [polar(2451, a, YB+54.2, -90) for a in BL], g+'lines from the distributor to the ring', opened='whole')
    # lube pinion station for the open gear
    LA = [10, 170, 190, 160]
    add('lube_pinion', 'plastic_red', lambda: gear(4*M, 8, M, 150, 26).moved(Loc((0, 0, 95))), [polar(RO+5*M+1, a) for a in (171, 189)], g+'felt lubricating pinion: paints grease on the teeth', coat=(.35, .22, .08)); add('lube_pinion_axle', 'stainless', lambda: _all(rod((0, 0, 60), (0, 0, 420), 25), tube(48, 25.1, 12, 82), tube(48, 25.1, 12, 246), rev([(25.1, 411), (60, 411), (60, 432), (25.1, 432)])), [polar(RO+5*M+1, a) for a in (171, 189)], g+'axle of the lubricating pinion')
    # waste bottles below the seal, on the drive ring's rim, hanging
    ringed('waste_bottle', 'plastic_grey', lambda: rev([(0, -120), (38, -120), (42, -112), (42, -20), (30, -4), (18, 0), (18, 14), (0, 14)]), 16, RI-60, 290, phase=5.625, what='bottle for old grease pressed out of the bearing', cut=False, coat=(.7, .68, .55)); ringed('waste_bottle_clip', gal, lambda: _all(tube(45, 42.1, 14, -60), bx(45, 59.8, -10, 10, -60, -46)), 16, RI-60, 290, phase=5.625, what='clip that hangs the bottle on the ring', cut=False)
    # encoder with its own pinion
    ae = 160.
    add('yaw_encoder_pinion', 'plastic_red', lambda: gear(6*M/2+0, 6, M, 60, 14).moved(Loc((0, 0, 205), (0, 0, mesh_turn(152, 6)))), [polar(RO+M+3*M+4, 152)], g+'pinion of the position encoder', coat=(.8, .78, .7)); add('yaw_encoder', 'aluminium', lambda: _all(rod((0, 0, 190), (0, 0, 470), 13.8), bx(-45, 45, -45, 45, 470.1, 482), rev([(0, 482.2), (38, 482.2), (38, 560), (34, 566), (0, 566)]), rod((0, 38, 530), (0, 58, 530), 9)), [polar(RO+M+3*M+4, 152)], g+'position encoder: which way the nacelle looks'); add('yaw_encoder_bracket', gal, lambda: _all(_one(bx(-70, 70, -60, 60, 440, 446)-cyl(16, 40, 430)), *[bx(-70, 70, s*66-6 if s < 0 else 60.1, -60.1 if s < 0 else 72, 411, 480) for s in (1, -1)]), [polar(RO+M+3*M+4, 152)], g+'bracket of the encoder'); add('yaw_encoder_cable', 'cable_black', lambda: kit.cable([(0, 58, 530), (0, 100, 530), (60, 140, 620), (120, 200, 700), (190, 230, 858)], 9), [polar(RO+M+3*M+4, 152)], g+'cable of the encoder')
    # twist switch
    add('twist_switch', 'plastic_grey', lambda: _all(kit.plate(150, 110, 90, 14).moved(Loc((9, 0, 0))), kit.plate(150, 110, 14, 14).moved(Loc((9, 0, 90.2))), rod((40, 0, -206), (40, 0, 0), 9), *[kit.gland(12).moved(Loc((84, y, 45), (0, 90, 0))) for y in (-28, 28)]), [polar(RO+M+2.6*M, 28, 410.1)], g+'cam switch: counts the turns of the nacelle on the yaw gear; at 2.75 turns either way its own contact opens the safety chain, before the hanging cables are wound up'); add('twist_switch_pinion', 'plastic_red', lambda: gear(4*M, 8, M, 60, 9.1).moved(Loc((40, 0, 205), (0, 0, mesh_turn(28, 8)))), [polar(RO+M+2.6*M, 28)], g+'pinion of the cam switch: about 30 turns for one turn of the nacelle', coat=(.8, .78, .7))
    # yaw lock: a bolt that drops between two teeth
    add('yaw_lock_housing', 'steel_yellow', lambda: _one(bx(-44, 110, -90, 90, 410.2, 560)-cyl(41, 300, 400)), [polar(RO+95, a) for a in (0-175, 175)], g+'housing of the yaw lock'); add('yaw_lock_pin', 'steel_ground', lambda: rev([(0, 330), (26, 330), (40, 360), (40, 640), (0, 640)]), [polar(RO+95, a) for a in (-175, 175)], g+'yaw lock pin, drawn up; dropped into the gear for work in the hub'); add('yaw_lock_lever', 'paint_red', lambda: weld_up(rod((-10, 0, 655), (180, 0, 700), 11), rev([(0, 640.2), (30, 640.2), (30, 672), (0, 672)])), [polar(RO+95, a) for a in (-175, 175)], g+'lever of the lock')
    # lightning brushes over the joint
    LB = [(270+d) for d in (-14, 14)]+[90-14, 90+14]
    add('flange_bond', 'copper', lambda: weld_up(spipe([(0, -2772, -6), (0, -2782, -14), (0, -2794, -26), (0, -2801.5, -45)], 9), bx(-20, 20, -2790, -2745, -5, -.1), _one(bx(-20, 20, -2806.2, -2804, -85, -42)-rod((0, -2820, -62), (0, -2790, -62), 8.6))), what=g+'copper braid from the brake disc to the boss on the tower flange, where the tower strap begins', node='tower_top'); add('flange_bond_screw', 'zinc_flake', lambda: kit.bolt(12, 30).moved(Loc((0, -2757, -5.1), (180, 0, 0))), what=g+'M12 of the braid', node='tower_top')
    DR = 65 if JOINT else 0          # the brush holders reach further in to the smaller disc
    add('lightning_brush', 'carbon', lambda: _all(*[bx(-34-DR, 0-DR, y-16, y+16, 6, 34) for y in (-60, -20, 20, 60)]), [polar(RT+76, a, 0) for a in (258, 282, 78, 102)], g+'carbon brushes on the rim of the brake disc: carry lightning past the bearing to the tower'); add('lightning_brush_box', 'brass', lambda: _all(*[_one(bx(-24-DR, 40, y-19, y+19, 2, 38)-bx(-40-DR, 1-DR, y-16.1, y+16.1, 5.9, 34.1)) for y in (-60, -20, 20, 60)]), [polar(RT+76, a, 0) for a in (258, 282, 78, 102)], g+'brush holders')
    add('lightning_brush_arm', 'copper', lambda: _all(bx(40.2, 50, -82, 82, 0, 60), bx(50.2, 60, -30, 30, 20, 329.8)), [polar(RT+76, a, 0) for a in (258, 282, 78, 102)], g+'copper arm from the drive ring to the brushes')

# ---- which bolts make holes in what: (bolts, plates, play in radius, mm beyond the tip)
def guests():
    """screws of neighbours that end in our pieces: name, size, length, places (head side along own z)"""
    dz = lambda p, z: Plane(origin=p, z_dir=z).location
    return [(f'guest_clip_{i}', *c) for i, c in CLIPS.items()]+[('guest_strap', 12, 30, [SH*Loc((BED['face']+35 if NEW else 6948, 0, 0), (a, 0, 0))*Loc((0, BED['ri'] if NEW else 1176.3, 0), (90, 0, 0)) for a in ((39, 141, 231, 309) if NEW else (40, 140, 232, 308))]), ('guest_door', 10, 30, [dz((-976.6, -2693.7, 1645.4), (-.344, -.914, .215)), dz((-967.8, -2670.4, 1758.6), (-.344, -.914, .215))]),
            ('guest_station', 12, 100, [Loc((x, y, 1340)) for x, y in P.station_bolts[1]]), ('guest_foot', 16, 45, [Loc((x+a, s*(y+b), 1290)) for s in (1, -1) for x, y in DECK_COLUMNS for a in (-78, 78) for b in (-66, 66)]), ('guest_portal', 24, 70, [Loc((x+a, s*3750+b, 1304)) for s in (1, -1) for x in (-2900, 3300) for a in (-160, -80, 80, 160) for b in (-160, 160)]),
            ('guest_fork', 20, 65, [Loc((x+22.65, s*(ye(z+q)-d), z+q), (0, 90, 0)) for x in OUTR for w0, w1 in [(halfwidth(x, 1270, 75.), halfwidth(x, 620, 75.))] for ye in [lambda z, w0=w0, w1=w1: float(np.interp(z, [600, 1150], [w1, w0-20]))] for s in (1, -1) for z in (990, 740) for q in (-38, 38) for d in (32, 96)]),
            ('guest_mount', 12, 45, [Loc((x+a, s*(halfwidth(x, 1270, 75.)-105+b), 1278.1)) for x in (-1000, 1000, 5900) for s in (1, -1) for a in (-85, 85) for b in (-55, 55)])]
CLIPS = {}          # screws of the conduit clips: number of the conduit -> size, length, places; the casting is tapped for them
DECK_COLUMNS = [(-1100, 3895), (1100, 3895), (-2600, 5815), (3065, 6235.9), (4345, 6231.7)]          # feet of the columns of the upper decks (deck.py)
HOLES = [
    ('frame_bracket_bolt', 'bedplate_lug', .1, 4), ('hpu_anchor_bolt', 'hpu_tray_foot', 1, 2),
    *([('inner_rail_socket_bolt', 'inner_deck_grating inner_deck_strip', 1, 4), ('inner_rail_socket_bolt', 'inner_deck_trimmer', .1, 4)] if NEW else []),
    ('guest_strap', 'bedplate', .1, 2), ('guest_door', 'bedplate_door_rim', .1, 2), ('guest_foot guest_portal', 'girder_top_flange outrigger_flange_* floor_edge_beam portal_corbel', 1, 4), ('guest_station', 'front_beam', 1, 4), ('guest_fork', 'outrigger_web_*', 1, 4), ('guest_mount', 'outrigger_flange_*', 1, 4), ('drive_housing_bolt_*', 'drive_housing_[1-4]', None, 0),
    ('drive_flange_bolt', 'drive_nose', 1, 2), ('drive_flange_bolt', 'yaw_drive_ring bedplate', .1, 2), ('carrier_bolt carrier_bolt_lifted', 'caliper_carrier', 1.5, 2), ('carrier_bolt carrier_bolt_lifted foot_dowel foot_dowel_lifted lifeline_bolt back_pipe_nozzle_bolt_*', 'bedplate', .1, 2),
    ('foot_dowel foot_dowel_lifted', 'yaw_ring_moving', None, 0), ('bedplate_door_rim', 'door_edge_rubber', None, 0), ('guest_clip_*', 'bedplate', .1, 2),
    ('caliper_bolt caliper_bolt_lifted', 'caliper_upper caliper_upper_lifted', .1, 2), ('caliper_bridge_bolt caliper_bridge_bolt_lifted', 'caliper_bridge caliper_bridge_lifted', 1.5, 2), ('caliper_bridge_bolt caliper_bridge_bolt_lifted', 'caliper_upper caliper_upper_lifted caliper_lower caliper_lower_lifted', .1, 2),
    ('drive_housing_bolt_*', 'drive_nose drive_housing_[1-4]', .1, 2), ('motor_flange_bolt', 'motor_flange', 1, 2), ('motor_flange_bolt', 'drive_lantern', .1, 2), ('motor_eyebolt', 'motor_frame', .1, 2),
    ('core_cover_bolt', 'core_cover core_cover_gasket', 1, 2), ('core_cover_bolt', 'core_cover_seat', .1, 1.5), ('stair_boss_bolt', 'stair_bracket', 1, 2), ('stair_boss_bolt', 'stair_boss', .1, 2), ('top_platform_boss_bolt', 'top_platform_leg', 1, 2), ('top_platform_boss_bolt', 'top_platform_boss', .1, 2),
    ('lifeline_bolt', 'lifeline_post', 1, 2), ('back_pipe_nozzle_bolt_*', 'back_pipe_nozzle_[0-4]', .6, 2), ('back_tray_foot_bolt', 'back_tray_foot', .6, 2), ('back_tray_foot_bolt', 'back_tray_pad', .1, 2), ('back_tray_transit_bolt', 'back_tray_transit', .6, 2), ('back_tray_transit_bolt', 'bedplate', .1, 2), ('earth_bolt', 'earth_strap earth_strap_lug', .6, 2), ('earth_bolt', 'earth_boss', .1, 2),
    ('girder_splice_bolt', 'girder_web_outer girder_splice_plate', 1.5, 2), ('girder_splice_bolt_low', 'girder_bottom_flange girder_splice_plate_low', 1.5, 2), ('outrigger_bolt_*', 'girder_web_outer outrigger_plate_*', 1.5, 2), ('cross_beam_bolt', 'girder_web_inner cross_beam_end_plate', 1.5, 2),
    ('export_hanger_bolt', 'export_hanger', 1, 2), ('export_hanger_bolt', 'export_hanger_post', .1, 2), ('hpu_tank_lid_bolt hpu_bell_bolt', 'hpu_tank_lid hpu_tank', .3, 2), ('hpu_bell_bolt', 'hpu_bell_housing', .6, 2), ('flange_bond_screw', 'flange_bond', .6, 2), ('flange_bond_screw', 'yaw_brake_disc', .1, 2)]
