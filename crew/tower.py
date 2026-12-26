"""The tower, inside and out. Frame 'world': z = 0 at sea level, tower axis, x downwind; millimetres.
Published (IEA 15 MW reference): diameters and wall thicknesses at the stations of layout.P. Everything else is our own design: assumed.
Plan of the inside, angles from +x towards +y: door 0, cabinets 304..350, ladder 290 along the wall, lift about x -500, y -2120 (hangs plumb), auxiliary cables 232, export cables 205, twist loop on the axis.
Opened machine: three windows on the side y > CUT (the lowest begins above the foot flange, which stays whole with its nuts); what is fixed to the wall there sits in parts named ..._front, which the opened machine leaves out."""
import math, random
from layout import P
from build123d import *
import kit as K
import fitted
from lib import Part                          # after build123d, which has a Part of its own
from shapely.geometry import Polygon, Point, box as sbox, LineString
from shapely.ops import unary_union
import support, params
from letters import lettering, NUMBER
REPLACES = ['tower_section_1', 'tower_section_2', 'tower_section_3', 'tower_section_4', 'tower_bolt_0', 'tower_bolt_1', 'tower_bolt_2', 'tower_bolt_3', 'tower_platform_0', 'tower_platform_1', 'tower_platform_2', 'tower_platform_3', 'tower_ladder', 'power_cable', 'tower_door', 'yaw_deck']
OPEN, COAT = {}, {}
# holes for the bolts, slots where a piece goes through, welded pieces made one body (crew/fitted.py)
TREAD = ('tower_tread_plate', 'tower_tread_plate_top')
DRILL = [('tower_beam_end_plate', 'tower_beam_joint_bolt', 22), (('air_duct_strut', 'air_duct_band'), 'air_duct_bolt', 9), (('air_duct_hanger', 'air_duct_hanger_band'), 'air_duct_hanger_bolt', 9), (('aviation_bracket', 'aviation_saddle'), 'aviation_bolt', 12.4), ('aviation_saddle_bar', 'aviation_bolt', 13), ('aviation_band_lock', 'aviation_band_bolt', 11), ('bonding_bar', 'bonding_bar_bolt', 10.4), ('tower_shell*', 'wall_pass', 17, -90., 20.),
    (('cable_rack_rail', 'cable_rack_splice'), 'cable_rack_splice_bolt', 11), (('cable_rack_rail', 'cable_rack_hanger'), 'cable_rack_hanger_bolt', 13), (('aux_tray', 'aux_tray_hanger'), 'aux_tray_bolt', 9), (('cable_bridge', 'cable_bridge_post'), 'cable_bridge_bolt', 13), (('cable_bridge_post', 'tower_floor_beam')+TREAD[:1], 'cable_bridge_foot_bolt', 17), ('door_hinge', 'door_hinge_bolt', 13), ('door_leaf', 'door_hinge_bolt', 13),
    ('gate_post', 'gate_post_bolt', 11), (TREAD, 'gate_post_bolt', 11), ('tower_floor_beam', 'gate_post_bolt', 11), ('lift_wire_anchor', 'lift_anchor_bolt', 11), ('tower_tread_plate', 'lift_anchor_bolt', 11), (('lift_shoe', 'lift_frame_*'), 'lift_shoe_bolt', 11), (('lift_head_beam', 'lift_head_yoke'), 'lift_head_bolt', 13), (('lift_head_yoke', 'lift_head_post'), 'lift_yoke_bolt', 13), (('lift_head_post', 'tower_floor_beam')+TREAD[:1], 'lift_post_bolt', 13), (('lift_guide_arm', 'tower_opening_frame'), 'lift_guide_arm_bolt', 11),
    ('loop_spreader_?', 'loop_spreader_bolt', 11), ('loop_spreader_last_?', 'loop_spreader_bolt', 11), ('loop_saddle', 'loop_saddle_bolt', 10.4), ('loop_saddle_bar', 'loop_saddle_bolt', 11), ('loop_saddle_beam_?', 'loop_saddle_beam_bolt', 13.4, -95., 5.), ('tower_floor_beam', 'loop_saddle_beam_bolt', 13.4, -95., 5.), ('loop_spreader_plate', 'loop_spreader_bolt', 11), (TREAD, 'loop_guide_end', 17, -70., 70.),
    ('stair_stringer', 'stair_bolt', 13), ('stair_tread', 'stair_bolt', 13), (('weather_hood_frame', 'stair_landing_frame'), 'weather_hood_bolt', 13), ('weather_hood_frame', 'camera_arm_bolt', 8), ('camera_arm', 'camera_arm_bolt', 9), ('door_leaf', 'camera_cable_plug', 9.4, -150., 14.), ('tower_band_outside_?', 'tower_band_bolt_?', 17), ('tower_flange_?_*', 'tower_band_bolt_?', 16), ('tower_bond_strap_?', 'tower_bond_bolt_?', 13), ('tower_flange_?_*', 'tower_bond_bolt_?', 12),
    ('tower_flange_?_*', 'floor_flange_bolt', 20), ('tower_top_flange', 'floor_flange_bolt', 20), (('floor_post', 'floor_hanger', 'floor_rod_eye'), 'floor_flange_bolt', 22), (('floor_post', 'floor_hanger', 'floor_rod_eye', 'tower_floor_beam'), 'floor_carrier_bolt*', 17), (('tower_floor_beam', 'tower_cross_beam'), 'tower_cross_bolt*', 17), (('tower_floor_beam', 'floor_buffer_arm'), 'floor_buffer_bolt*', 17),
    ('tower_flange_?_*', 'flange_bore_bolt', 16), (('tower_ladder_hanger', 'cable_rack_hanger', 'aux_tray_hanger', 'air_duct_hanger'), 'flange_bore_bolt', 17), ('tower_top_flange', 'flange_lip_bolt', 16), ('tower_ladder_hanger', 'flange_lip_bolt', 17), ('tower_top_flange', 'yaw_strap_bolt', 12), ('yaw_strap_boss', 'yaw_strap_bolt', 13), ('yaw_strap_boss', 'yaw_braid_bolt', 15.4),
    ('tower_floor_beam', 'tower_floor_screw', 9.4), (TREAD, 'tower_floor_screw', 10.8), ('tower_floor_beam', 'tower_rail_post_bolt', 11), (TREAD, 'tower_rail_post_bolt', 11), ('tower_rail_post', 'tower_rail_post_bolt', 11), (('tower_kick_plate',)+TREAD, 'tower_kick_bolt', 9), ('tower_kick_plate', 'kick_hold_bolt_*', 9), ('gear_board', 'kick_hold_bolt_board', 9), ('lamp_rail', 'kick_hold_bolt_rail', 9), (('lamp_rail', 'lamp_bracket'), 'lamp_bracket_bolt', 9), (('lamp_rail', 'lamp_rail_splice'), 'lamp_rail_splice_bolt', 7),
    ('tower_ladder_foot', 'tower_ladder_strut_bolt', 13), ('tower_ladder_strut', ('tower_ladder_strut_bolt', 'tower_ladder_strut_bolt_upper'), 13), ('tower_ladder_stringer*', 'tower_ladder_strut_bolt_upper', 13), (('tower_ladder_stringer*', 'tower_ladder_hanger'), 'tower_ladder_hanger_bolt', 13), ('tower_ladder_stringer*', 'tower_ladder_splice_bolt', 11), ('tower_ladder_splice', 'tower_ladder_splice_bolt', 11),
    (('foot_ring_tray_bracket', 'floor_post'), 'foot_ring_tray_bolt', 8.4), (('foot_ring_tray_hanger', 'tower_floor_beam'), 'foot_ring_tray_hanger_bolt', 11), (('yaw_ladder_hook', 'yaw_ladder_clamp'), 'yaw_ladder_hook_bolt', 13), ('yaw_ladder_hook', 'yaw_ladder_rail_bolt', 11)]
COPE = [('stair_landing', 'stair_rail')]
FUSE = ['air_duct_strut', 'dehumidifier_fan', 'door_dog', 'door_hinge', 'hatch_spring_foot', 'loop_basket_?', 'stair_leg', 'stair_rail', 'tensioner_frame', 'tower_rail_hand', 'tower_rail_knee', 'lift_hoist_gear', 'lift_hoist_motor', 'lamp_bracket']
CUT = 700.
TZ, TD, TT = P.tower_z, P.tower_od, P.tower_t
TOP = TZ[-1]; DZ = TOP-144386.              # what belongs to the top is measured from the top: another hub height moves it
WIN = ((TZ[0]+300, 23600), (TZ[7]-6500, TZ[7]+5900), (max(117700+DZ, TZ[7]+6000), TOP+14))
JOINTS = [0, 2, 4, 7]                       # stations with a bolted ring flange
A_LAD, A_CAB, A_AUX, A_LAMP, A_DUCT = 290., 205., 232., 318., 174.5
A_CA = (346.2, 332.6, 317.5, 302.4)         # cabinets on the entry floor: the posts of the floor above stand between them
LX, LY = -500., -2120.                      # lift axis
FLOOR0 = 16400.                             # entry floor
rad, cos, sin = math.radians, math.cos, math.sin
def _i(z): return next((i for i in range(len(TZ)-1) if z < TZ[i+1]), len(TZ)-2)
def rout(z): i = _i(z); f = (z-TZ[i])/(TZ[i+1]-TZ[i]); return (TD[i]+(TD[i+1]-TD[i])*f)/2
DOOR = [params.DOOR_T[0]*1000, params.DOOR_T[1]]      # the can round the entrance door, one piece from the foot flange: its top, its wall (analysis/CHANGES.md, table 1)
def wall(z): return DOOR[1] if z < DOOR[0] else TT[_i(z)]
def rin(z): return rout(z)-wall(z)
VZ = Location((0, 0, 0), (0, -90, 0))       # a kit part drawn along x, looking up z: now it runs up the tower and looks inwards
A_BOND = (22, 82, 142, 196, 262, 337)       # copper straps over the flange joints
RZ90 = Location((0, 0, 0), (0, 0, 90)); DN = Location((0, 0, 0), (180, 0, 0))
FX = Location((0, 0, 0), (0, 90, 0))*RZ90    # a plate drawn in xy looking up z: now it looks along +x, its height (y) stands up
FY = Location((0, 0, 0), (-90, 0, 0))*Location((0, 0, 0), (0, 0, 180))         # the same, looking along +y
def L_(x=0, y=0, z=0, a=0, b=0, c=0): return Location((x, y, z), (a, b, c))
def lv(a, r, z): """level frame at radius r: x outwards, y round, z up"""; return Location((r*cos(rad(a)), r*sin(rad(a)), z), (0, 0, a))
def seg(a, z0, z1, off=0., R=None):
    """frame on the wall at z0, z axis along the wall to z1, x outwards; off = distance inwards from the wall"""
    R = R or rin; A = rad(a); c = Vector(cos(A), sin(A), 0); p, q = c*(R(z0)-off)+Vector(0, 0, z0), c*(R(z1-1e-3)-off)+Vector(0, 0, z1); t = (q-p).normalized()
    return Plane(origin=p, x_dir=Vector(-sin(A), cos(A), 0).cross(t), z_dir=t).location
def wl(a, z, off=0.): return seg(a, z-60, z+60, off)*L_(0, 0, 60)
def wn(a, z, off=0.): """stands on the wall: x up, y round, z inwards"""; return wl(a, z, off)*VZ
def wo(a, z, off=0.): """stands on the outside: x up, y round the other way, z outwards"""; return seg(a, z-60, z+60, -off, rout)*L_(0, 0, 60)*Location((0, 0, 0), (0, 90, 0))*Location((0, 0, 0), (0, 0, 180))
def cube(x0, x1, y0, y1, z0, z1): return Solid.make_box(x1-x0, y1-y0, z1-z0, Plane(origin=(x0, y0, z0)))
def oct_ring(R, r, z=0., n=8):
    """ring of wire: an eight-sided section is enough at this size"""
    return K.rev([(R+r*1.04*cos(2*math.pi*(i+.5)/n), z+r*1.04*sin(2*math.pi*(i+.5)/n)) for i in range(n)])
def fit(l, z0, z1):
    """cut pieces to the curve of the wall: they reach 2 mm into it, as a weld does"""
    w = K.rev([(rin(z0)+2, z0), (rin(z0)+400, z0), (rin(z0)+400, z1), (rin(z1-1e-3)+2, z1)]); return [one(s-w) for s in l]
def hole(d, x, y, n=12):
    """bolt hole as a twelve-sided wire, its flats at the true radius: the washer covers it, and it needs a fifth of the triangles"""
    R = d/2/cos(math.pi/n); return K._poly([(x+R*cos(2*math.pi*k/n), y+R*sin(2*math.pi*k/n), 0) for k in range(n)])
def rout_at(T, z):
    """distance from the tower axis of a line that runs along the z axis of frame T, at height z"""
    p, q = (T*L_()).position, (T*L_(z=1000)).position; f = (z-p.Z)/(q.Z-p.Z); return math.hypot(p.X+(q.X-p.X)*f, p.Y+(q.Y-p.Y)*f)
def comp(l):
    o = []
    for s in l: o += list(s.solids())
    return Compound(children=o) if len(o) != 1 else o[0]
def one(s): return K._one(s)
def prismx(pts, x0, x1):
    """outline in y, z pushed along x"""
    return K._ext(K._face(K._poly([(x0, y, z) for y, z in pts])), (x1-x0, 0, 0))
def prismy(pts, y0, y1):
    """outline in x, z pushed along y"""
    return K._ext(K._face(K._poly([(x, y0, z) for x, z in pts])), (0, y1-y0, 0))
def poly(pg, h, z=0.):
    """shapely outline(s) pushed up by h"""
    o = []
    for g in (pg.geoms if hasattr(pg, 'geoms') else [pg]):
        if g.area < 4000 or not hasattr(g, 'exterior'): continue
        g = g.simplify(.5); f = K._face(K._poly([(x, y, z) for x, y in g.exterior.coords[:-1]]), *[K._poly([(x, y, z) for x, y in i.coords[:-1]]) for i in g.interiors]); o.append(K._ext(f, (0, 0, h)))
    return o
def rect(cx, cy, w, h, a=0.): return Polygon([(cx+x*cos(rad(a))-y*sin(rad(a)), cy+x*sin(rad(a))+y*cos(rad(a))) for x, y in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))])
def arcsec(rz, a0, a1):
    """outline (radius, z) turned from a0 to a1"""
    f = make_face(Polyline(*[(r*cos(rad(a0)), r*sin(rad(a0)), z) for r, z in rz], close=True)); return revolve(f, Axis.Z, a1-a0).solids()[0]
def ringsec(r0, r1, z0, z1, a0, a1): return arcsec([(r0, z0), (r1, z0), (r1, z1), (r0, z1)], a0, a1)
def band(pts, w, t):
    """flat strip w wide, t thick along a path in x, z"""
    p = [Vector(x, 0, z) for x, z in pts]; n = []
    for i in range(len(p)): d = (p[min(i+1, len(p)-1)]-p[max(i-1, 0)]).normalized(); n.append(Vector(-d.Z, 0, d.X))
    return prismy([(v.X, v.Z) for v in p]+[((v+m*t).X, (v+m*t).Z) for v, m in reversed(list(zip(p, n)))], -w/2, w/2)
def mesh_panel(w, h, p=70, bar=5, t=5, rim=15):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    nx, ny = max(1, round((w-2*rim)/p)), max(1, round((h-2*rim)/p)); px, py = (w-2*rim+bar)/nx, (h-2*rim+bar)/ny; x0, y0 = -w/2+rim, -h/2+rim
    f = [K._poly([(x0+i*px, y0+j*py, 0), (x0+i*px, y0+(j+1)*py-bar, 0), (x0+(i+1)*px-bar, y0+(j+1)*py-bar, 0), (x0+(i+1)*px-bar, y0+j*py, 0)]) for i in range(nx) for j in range(ny)]
    m = BRepBuilderAPI_MakeFace(K._poly([(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)]), True); [m.Add(q) for q in f]; return K._ext(m.Face(), (0, 0, t))
def tstud(d, L, tl):
    """stud with turned grooves for the thread at both ends"""
    p, g = d*.09, d*.045; q = [(d/2-g, 0)]; z = p*.6
    while z < tl: q += [(d/2, z), (d/2-g, z+p*.5)]; z += p
    q += [(d/2-g*.6, z)]; return K.rev([(0, 0)]+q+[(r, L-zz) for r, zz in q[::-1]]+[(0, L)])
def offseam(a, z0, z1, w):
    """angle nearest to a where no long seam of the wall runs within w mm, between z0 and z1"""
    q = [(23+137*i) % 360 for i, (c, d, t) in enumerate(CANS) if c < z1 and d > z0]; w = math.degrees(w/rout(z0))
    return next(a+x for k in range(400) for x in (k*.1, -k*.1) if all(abs((a+x-b+180) % 360-180) > w for b in q))
def offring(z, w): return next(z+x for k in range(400) for x in (k*5, -k*5) if all(abs(z+x-q) > w for q, _ in SEAMS))
def inwin(p): return p.Y > CUT and any(a-50 < p.Z < b+50 for a, b in WIN)
def wbox(w): return ('box', -9000, 9000, CUT, 9000, WIN[w][0], WIN[w][1])

class Build:
    def __init__(s): s.out = []; s.mag = []; s.wires = []; s.tap = []; s.lipped = []; s.busy = []; s.post_bolts = []; s.kicked = []; OPEN.clear(); COAT.clear()
    def raw(s, n, mat, sh, at=None, what='', held='', cut=None, col=None, fill=1.):
        s.out.append(Part(n, mat, 'world', sh, at=at or [Location()], group='tower', what=what, held_by=held or 'bolts', located_by='brackets', fill=fill))
        if cut is not None: OPEN[n] = wbox(cut)
        if col: COAT[n] = col
    def add(s, n, mat, sh, at=None, what='', held='', col=None, ref=0., fill=1.):
        """a part placed many times; places on the opened side go to n_front. ref: how far out along x the part itself lies, when its frame stands on the axis"""
        at = at or [Location()]; f = [l for l in at if inwin((l*L_(ref)).position)]; k = [l for l in at if not inwin((l*L_(ref)).position)]
        if k: s.raw(n, mat, sh, k, what, held, col=col, fill=fill)
        if f: s.raw(n+'_front', mat, sh, f, what, held, col=col, fill=fill); OPEN[n+'_front'] = 'drop'
    def world(s, n, mat, sols, what='', held='', col=None, cut=None):
        """solids drawn in place, each only once; cut = window number: sawn there"""
        o = []
        for q in sols: o += list(q.solids())
        if cut is not None: return s.raw(n, mat, comp(o), None, what, held, cut, col)
        c = [(q, inwin(q.bounding_box().center())) for q in o]; f = [q for q, i in c if i]; k = [q for q, i in c if not i]
        if k: s.raw(n, mat, comp(k), None, what, held, col=col)
        if f: s.raw(n+'_front', mat, comp(f), None, what, held, col=col); OPEN[n+'_front'] = 'drop'
    def magnet(s, at): """pot magnets on the wall, 10 mm high: at = frames that stand on the wall"""; s.mag += list(at)
    def wire(s, z, a0, a1, off=24.): """thin steel wire along the wall from a box on magnets to the lamp rail, which is bolted to the floors: the second hold"""; r = rin(z)-off; s.wires.append(ringsec(r-1.5, r+1.5, z-1.5, z+1.5, min(a0, a1), max(a0, a1)))
    def onwall(s, a, z, h, w, dz=0.):
        """a box h high and w wide on two magnets at angle a, tied by a wire to the lamp rail: gives its frame"""
        s.magnet([wn(a, z)*L_(x) for x in (-h/2+24, h/2-24)]); e = 1 if a > A_LAMP else -1; r = rin(z); s.wire(z+dz, A_LAMP+e*math.degrees(18.3/r), a-e*math.degrees((w/2+.4)/r)); return wn(a, z, 10.1)
    def kick(s, a, z, off):
        """M8 from the upright of the kick plate at angle a, height z, to a rail or a board whose face stands off mm from the wall, with a distance tube"""
        s.kicked.append((lv(a, rin(z), z)*L_(-53.1, 0, 0, 0, -90, 0), off))
    def bore(s, j, a, w, up=True, m=0.):
        """foot on the bore of the flange pair at station j: a plate bent to the bore, 12 mm thick, reaching w to both sides, and its two M16 tapped into the forging"""
        f = FD[JOINTS.index(j)]; r, h, z = f['ri'], f['h'], TZ[j]; e = 1 if up else -1; z0, z1 = sorted((z+e*24, z+e*(h-20))); d = math.degrees; am = d(m/r)
        s.tap += [L_(0, 0, (z0+z1)/2, 0, 0, a+q)*L_(r-12, 0, 0, 0, -90, 0) for q in (d((w-24)/r), -d((w-24)/r)) if abs(q) > am]; return ringsec(r-12, r-.1, z0, z1, a-d(w/r), a+d(w/r))
    def bolts(s, n, d, L, at, what='', mat='zinc_flake', held='torque, assumed', nut=None, head='hex'):
        """bolt heads at places (z out of the surface), each turned a little differently; nut = distance to the nut's face below"""
        at = [l*L_(c=(i*47) % 60) for i, l in enumerate(at)]; s.add(n, mat, lambda: K.bolt(d, L, head), at, 'bolt: '+what, held)
        if nut is not None: s.add(n+'_nut', mat, lambda: K.nut(d), [l*L_(0, 0, -nut, 180, 0, 17) for l in at], 'nut: '+what, held)

PLAT = [('entry', FLOOR0), ('equipment', 20600.), ('joint_1', TZ[2]-1210), ('rest_1', TZ[4]-7000), ('joint_2', TZ[4]-1210), ('rest_2', TZ[7]-17000), ('joint_3', TZ[7]-1210), ('lift_top', 125000.+DZ), ('yaw', TOP-2260)]
POST, ROD = ('entry', 'equipment'), {'rest_1': 4, 'rest_2': 7, 'lift_top': 10}      # floors on posts from the foot flange; floors on long rods and the station of the flange they hang from; the others hang close under a flange
def openings(k, z):
    r = rin(z); o = {}
    if k != 'entry' and z < 126000+DZ: o['lift'] = rect(LX, LY, 1290, 1010)
    rl = r-690; o['ladder'] = rect(rl*cos(rad(A_LAD)), rl*sin(rad(A_LAD)), 1060, 760, A_LAD)
    if k in ('entry', 'equipment'): o['cable'] = rect(-1400, 0, 300, 800)
    if 24000 < z < 120000+DZ: rr = r-470; o['cable'] = rect(rr*cos(rad(A_CAB)), rr*sin(rad(A_CAB)), 330, 640, A_CAB)
    if k != 'entry' and z < 120000+DZ: rr = r-330; o['aux'] = rect(rr*cos(rad(A_AUX)), rr*sin(rad(A_AUX)), 220, 420, A_AUX)
    if z > 120000+DZ: o['loop'] = Point(0, 0).buffer(520, 16)
    if 17000 < z < 126000+DZ: rr = r-500; o['duct'] = Point(rr*cos(rad(A_DUCT)), rr*sin(rad(A_DUCT))).buffer(122, 12)
    return o

def parts(P, N):
    b = Build()
    for f in ('shell', 'joints', 'outside', 'platforms', 'ladder', 'lift', 'cables', 'lights', 'foot', 'rails', 'extras', 'holds'): globals()[f](b)
    return fitted.fit(b.out, DRILL, COPE, FUSE)

# ================================================================ shell
def wins(z0, z1): return next((i for i, (a, b) in enumerate(WIN) if z0 < b-1 and z1 > a+1), None)
FD = [support.flange_dims(P, TD[j], TT[j], TZ[j]) for j in JOINTS]; NECK = 70.
CANS, SEAMS = [], []                        # cans (z0, z1, wall), ring welds (z, wall)
for i in range(len(TZ)-1):
    a, b = TZ[i], TZ[i+1]; e = [a+(b-a)*k/5 for k in range(6)] if i else [a]+[DOOR[0]+(b-DOOR[0])*k/3 for k in range(4)]
    for k in range(len(e)-1):
        z0, z1 = e[k], e[k+1]
        if i in JOINTS and k == 0: z0 += FD[JOINTS.index(i)]['h']+NECK
        if i+1 in JOINTS and k == 4: z1 -= FD[JOINTS.index(i+1)]['h']+NECK
        if i == len(TZ)-2 and k == 4: z1 -= 240
        CANS.append((z0, z1, wall(z0+1))); SEAMS += [(z, TT[i]) for z in (z0, z1) if not SEAMS or abs(SEAMS[-1][0]-z) > 1]
ZDOOR = 17600.
def slot(h, w, x0, x1, z=ZDOOR): return extrude(Plane(origin=(x0, 0, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0))*SlotOverall(h, w, rotation=90), x1-x0).solids()[0]
def shell(b):
    def can(z0, z1, t):
        r0, r1 = rout(z0), rout(z1-1e-3); g = t-TT[_i(z0+1)]
        if not z0 < ZDOOR < z1: return K.rev([(r0-t, z0), (r0, z0), (r1, z1), (r1-t, z1)])
        return one(K.rev([(r0-t, z0), (r0, z0), (r1, z1), (r1-t+g, z1), (rout(z1-4*g)-t, z1-4*g)])-slot(2704, 1404, 4000, 5200))      # the can of the door: thicker inwards, its upper edge runs out 1 to 4
    for w in (None, 0, 1, 2):
        L = [c for c in CANS if wins(c[0], c[1]) == w]; nm = 'tower_shell' if w is None else f'tower_shell_window_{w}'
        b.raw(nm, 'steel_painted', lambda L=L: comp([can(*c) for c in L]), None, f'{len(L)} rolled cans of the tower wall, {min(c[2] for c in L):.0f} to {max(c[2] for c in L):.0f} mm plate, about 2.6 m wide, the lowest one 5 m; the outside is published, the walls are computed', 'submerged-arc welds', w)
    prof = lambda r, z, s, h=14., t=5.5: [(r-s*3, z-h), (r+s*t, z), (r-s*3, z+h)]
    for side, nm in ((1, 'tower_weld_outside'), (-1, 'tower_weld_inside')):
        for w in (None, 0, 1, 2):
            Z = [(z, t) for z, t in SEAMS if wins(z-2, z+2) == w]
            b.raw(nm+('' if w is None else f'_window_{w}'), 'steel_painted', lambda Z=Z, side=side: comp([K.rev(prof(rout(z-1e-3)-(0 if side > 0 else t), z, side, 14., .4)) for z, t in Z]), None, 'ring weld between two cans, ground flush with the plate, painted over', 'part of the wall', w)
    sm = lambda L: K._ext(K._face(K._poly([(-3, -11, 0), (2.4, -8, 0), (4.6, -1, 0), (4.0, 5, 0), (-3, 11, 0)])), (0, 0, L))
    A = [(23+137*i, z0, z1) for i, (z0, z1, t) in enumerate(CANS)]
    full = [q for q in A if 2470 < q[2]-q[1] < 4000]; short = [q for q in A if q[2]-q[1] <= 2470]
    for L, S, x in ((2460, full, ''), (2060, short, '_short'), (4860, A[:1], '_door')):
        b.add('tower_weld_long_outside'+x, 'steel_painted', lambda L=L: sm(L), [seg(a, (z0+z1)/2-L/2, (z0+z1)/2+L/2, 0, rout) for a, z0, z1 in S], 'long seam of the can, turned from can to can so that two seams never meet', 'part of the wall')
        b.add('tower_weld_long_inside'+x, 'steel_painted', lambda L=L: sm(L), [seg(a, (z0+z1)/2-L/2-(35 if L > 4000 else 0), (z0+z1)/2+L/2-(35 if L > 4000 else 0))*L_(c=180) for a, z0, z1 in S], 'long seam, inside', 'part of the wall')

# ================================================================ flanged joints
def joints(b):
    for q, (j, f) in enumerate(zip(JOINTS, FD)): joint(b, q, j, f)
    def top():
        o = [hole(52, 3150*cos(2*math.pi*i/144), 3150*sin(2*math.pi*i/144)) for i in range(144)]; r = rout(TOP); rf = min(3216., rin(TOP-1)-3)      # flat below as far as the socket of the wrench needs it: it reaches r 3202
        g = K._ext(K._face(K._circ(3205, 0), K._circ(r-420, 0), *o), (0, 0, 170)).moved(L_(z=TOP-170)); return one(g.fuse(K.rev([(3205, TOP-170), (rf, TOP-170), (rin(TOP-182), TOP-182), (rin(TOP-240), TOP-240), (rout(TOP-240), TOP-240), (rout(TOP-190), TOP-190), (r+45, TOP-145), (r+45, TOP), (3205, TOP)]), glue=True))
    b.raw('tower_top_flange', 'steel_painted', top, None, 'forged top flange: carries the yaw bearing; 144 plain holes of 52 mm, its bolts M48 are turned in from below', 'weld neck', 2)
def joint(b, q, j, f):
    z, d, h, n, rb, ro, ri = TZ[j], f['d'], f['h'], f['n'], f['rb'], f['ro'], f['ri']; w = wins(z-10, z+10)
    for s in ((1,) if j == 0 else (1, -1)):
        t = wall(z+400) if s > 0 else TT[j-1]
        def fl(s=s, t=t):
            o = [hole(d+5, rb*cos(2*math.pi*i/n), rb*sin(2*math.pi*i/n)) for i in range(n)]; disk = K._ext(K._face(K._circ(ro-16, 0), K._circ(ri+40, 0), *o), (0, 0, h)).moved(L_(z=z if s > 0 else z-h)); rg = lambda r0, r1, z0: K.rev([(r0, z+s*z0), (r1, z+s*z0), (r1, z+s*h), (r0, z+s*h)])
            r1 = rout(z+s*(h+NECK)-1e-3); a, c = z+s*h, z+s*(h+NECK); neck = K.rev([(ro-t-14, a), (ro, a), (r1, c), (r1-t, c), (r1-t-1, a+s*18)])
            return one(disk.fuse(rg(ro-16, ro, 5), rg(ri, ri+40, 1.5), glue=True).fuse(neck, glue=True))          # faces that meet: a quick union
        b.raw(f'tower_flange_{q}_'+('upper' if s > 0 else 'lower'), 'steel_painted', fl, None, f'forged ring flange with weld neck, {n} holes for M{d}', 'weld neck', w)
    e = .17*d+.8*d+.42*d; at = [L_(0, 0, z, 0, 0, 360*i/n)*L_(rb) for i in range(n)]
    b.add(f'tower_stud_{q}', 'zinc_flake', lambda: tstud(d, 2*h+2*e, .5*d).moved(L_(0, 0, -h-e)), at, f'stud M{d}, grade 10.9, tensioned', 'two nuts; tension checked after a few hundred hours, assumed')
    for s, sn in ((1, 'top'), (-1, 'low')):
        T = Location() if s > 0 else DN
        b.add(f'tower_washer_{q}_{sn}', 'zinc_flake', lambda: K.washer(d), [l*T*L_(z=h) for l in at], f'washer M{d}', 'nut')
        b.add(f'tower_nut_{q}_{sn}', 'zinc_flake', lambda: K.nut(d), [l*T*L_(0, 0, h+.17*d, 0, 0, (i*37) % 60) for i, l in enumerate(at)], f'nut M{d}', 'tension of the stud')
        m = [(-.35*d, h+e), (.46*d, h+e), (.5*d, h+e-3), (.51*d, h+.97*d+1), (.69*d, h+.97*d), (.77*d, h+.93*d), (.8*d, h+.2*d), (.97*d, h+.172*d), (1.02*d, h), (1.35*d, h)]
        b.add(f'tower_torque_mark_{q}_{sn}', ('paint_red', 'label_yellow', 'paint_red', 'paint_white')[q], lambda m=m: band(m, 5, 1.1), [l*T*L_(c=(i*53) % 34-17+(180 if s > 0 else 0)) for i, l in enumerate(at)], 'paint line over stud, nut, washer and flange: shows a nut that has turned', 'paint')
    b.add(f'tower_bolt_number_{q}', 'label', lambda: K.label(34, 16), [L_(0, 0, z+h, 0, 0, 360*(i+.5)/n)*L_(rb-1.15*d, 0, 0, 0, 0, 90) for i in range(0, n, 10)], 'number of every tenth stud', 'glue')
    b.raw(f'tower_flange_sealant_{q}', 'rubber', lambda: K.rev([(ro-16, z-5), (ro-9, z-5), (ro-6, z-2.5), (ro-5.5, z), (ro-6, z+2.5), (ro-9, z+5), (ro-16, z+5)]), None, 'sealant in the 10 mm groove round the joint: keeps salt water out', 'sticks', w)
    for s, sn in ((1, 'above'), (-1, 'below')):
        if j == 0 and s < 0: continue
        b.raw(f'tower_joint_coat_{q}_{sn}', 'steel_painted', lambda s=s: K.rev([(ro-1, z+s*5.2), (ro+1.4, z+s*6), (rout(z+s*150)+1.4, z+s*150), (rout(z+s*153)-1, z+s*153)]), None, 'band of touch-up paint put on after the joint was closed', 'paint', w, col=(.74, .76, .74))
    b.add(f'tower_flange_shim_{q}', 'stainless', lambda: cube(-20, 38, -45, 45, -1.4, 1.4), [L_(0, 0, z, 0, 0, a)*L_(ri) for a in (12, 41, 77, 131, 169, 188, 214, 243, 262, 301, 326, 349)], 'shim in the gap at the inner lip of the flange pair', 'clamped by the studs')
    if j == 0: return
    H = h-34; sa = [L_(0, 0, z, 0, 0, a)*L_(ri) for a in A_BOND]
    b.add(f'tower_bond_strap_{q}', 'copper', lambda: band([(-3.8, H+24), (-3.8, H-24), (-12, H-40), (-28, 30), (-31, 0), (-28, -30), (-12, -H+40), (-3.8, -H+24), (-3.8, -H-24)], 40, 3.5), sa, 'braided copper strap: carries lightning current across the bolted joint', 'M12 at both ends, tapped into the bore of the flanges')
    b.bolts(f'tower_bond_bolt_{q}', 12, 28, [l*L_(-3.8, 0, s*H, 0, -90, 0) for l in sa for s in (1, -1)], 'bonding strap, tapped into the flange', 'stainless')
    H = h-38; so = [L_(0, 0, z, 0, 0, a)*L_(ro) for a in (33, 93, 153, 213, 273, 333)]
    b.add(f'tower_band_outside_{q}', 'copper', lambda: band([(11.2, -H-26), (11.2, -H+24), (14, -H+44), (15, 0), (14, H-44), (11.2, H-24), (11.2, H+26)], 60, 3), so, 'conductor band over the joint outside', 'one M16 at each end', col=(.30, .33, .27))
    b.add(f'tower_band_boss_{q}', 'stainless', lambda: K.tube(28, 8.6, 7.9, .1).moved(L_(0, 0, 0, 0, 90, 0)), [l*L_(0, 0, s*H) for l in so for s in (1, -1)], 'distance ring under the conductor band', 'the bolt'); b.bolts(f'tower_band_bolt_{q}', 16, 40, [l*L_(11.3, 0, s*H, 0, 90, 0) for l in so for s in (1, -1)], 'conductor band, tapped into the rim of the flange', 'stainless')

# ================================================================ outside
def blot(rnd, L, w, n=9):
    """irregular streak outline, along x"""
    a = [(L*i/n, w*(.5-.32*i/n)*(1+rnd.uniform(-.35, .35))) for i in range(n+1)]; c = [(x, -y*(1+rnd.uniform(-.4, .4))) for x, y in a]; return a[:-1]+[(L*1.03, rnd.uniform(-3, 3))]+c[:-1][::-1]
def tail(rnd, L, w, n=16):
    """what runs down a wall: wide at the top, soon thin, wavering"""
    m = 0.; l, r = [], []
    for i in range(n): f = i/n; m += rnd.uniform(-.09, .09)*w; h = w*(.5*(1-f)**2.2+.07)*(1+rnd.uniform(-.3, .3)); l.append((L*f, m+h)); r.append((L*f, m-h*(1+rnd.uniform(-.25, .25))))
    return l+[(L, m)]+r[::-1]
def soft(p, n=2):
    """corners of an outline cut off, twice: rubbed paint has no corners"""
    for _ in range(n): p = [(a[0]*f+c[0]*(1-f), a[1]*f+c[1]*(1-f)) for a, c in zip(p, p[1:]+p[:1]) for f in (.75, .25)]
    return p
def outside(b):
    rnd = random.Random(5)
    for v in range(8):
        L, w = (520, 1300, 2300, 800, 3100, 1700, 950, 400)[v], (70, 46, 60, 38, 44, 34, 90, 55)[v]; g = tail(rnd, L, w)
        b.add(f'grease_streak_{v}', 'grease', lambda g=g: K.prism(g, 1.6, -1.0), [wo(a, TOP-160-rnd.uniform(0, 60 if i % 3 else 700))*L_(c=180) for i, a in enumerate([rnd.gauss(rnd.choice((35, 160, 250)), 28) for _ in range(6)])], 'streak of yaw grease and dust that ran down from the yaw ring', 'sticks', col=((.20, .155, .11), (.36, .31, .25), (.27, .22, .165))[v % 3])
    for v in range(4):
        L, w = (420, 700, 260, 900)[v], (120, 60, 90, 45)[v]; g = soft(blot(rnd, 1.4*L, w, 7))
        def scuff(g=g, c=rnd.uniform(-60, 60)): return one(K.prism(g, 260, -200).moved(wo(0, 16000)*L_(c=c)) & K.tube(5000.6, 4999, 2400, 14800)).moved(wo(0, 16000).inverse())
        clear = lambda a: a if abs((a+180) % 360-180) > 11 else a+24      # not in the door
        b.add(f'base_scuff_{v}', 'primer_grey', scuff, [wo(clear(rnd.choice((rnd.uniform(-28, 28), rnd.uniform(0, 360)))), rnd.uniform(15300, 18200)) for _ in range(5)], 'scuff: paint rubbed to the primer by boots, hoses and ropes', 'worn')
        r = blot(rnd, L*1.3, 14, 8); b.add(f'rust_run_{v}', 'steel_bare', lambda r=r: K.prism(r, 1.5, -1.0), [wo(a, z-rnd.uniform(30, 60))*L_(c=180) for z in (TZ[2], TZ[4], TZ[7], 27000-900) for a in [rnd.uniform(0, 360) for _ in range(3)]], 'rust run from the joint', 'sticks', col=(.36, .16, .06))
    # raised panel in yellow with the invented number
    n = 0; zp = [(a, 27000.) for a in (15, 105, 192, 285)]
    for c, g in zip(NUMBER, lettering(NUMBER, None, 1100.)):
        def sign(g=g): return one(K._ext(K._face(*[K._poly([(4900, y, z) for y, z in q]) for q in g]), (200, 0, 0)) & K.tube(5009, 5001.6, 1300, -650))      # on the 1.2 mm panel, 7 mm proud where the chord of the facets is deepest
        b.add('id_letter_'+c, 'paint_dark', sign, [L_(0, 0, z, 0, 0, a) for a, z in zp], f'character {c} of the number of the machine, 1.1 m high, cut from sheet', 'glue')
    b.add('id_panel', 'label_yellow', lambda: ringsec(5000.3, 5001.5, -850, 850, -26, 26), [L_(0, 0, z, 0, 0, a) for a, z in zp], f'yellow panel with the number of the machine, {NUMBER}, which is invented', 'glue')
    # four aviation lights at half height on one stainless band round the tower, tight on rubber: nothing is welded on. The ring cable lies in a groove of the rubber; one hole of 17 mm through the wall, far from every weld
    AZ = TZ[5]-600; aa = tuple(offseam(a, AZ-150, AZ+150, 190) for a in (41, 131, 227, 311)); A = [wo(a, AZ) for a in aa]; ah = offseam(337., AZ-150, AZ+150, 190); tk = rout(AZ)-rin(AZ); ro_ = lambda o, z: rout(AZ+z)+o; XG = -40.      # the groove sits 40 below the middle of the band
    seam = sorted(((23+137*i) % 360) for i, (z0, z1, t) in enumerate(CANS) if z0 < AZ+60 and z1 > AZ-60); gap = math.degrees(18/rout(AZ)); cuts = seam+[seam[-1]+180]; prof = lambda p: [(ro_(o, z), AZ+z) for o, z in p]
    b.world('aviation_band_rubber', 'rubber', [arcsec(prof([(.3, -56), (16, -56), (16, XG-6.2), (4.5, XG-6.2), (4.5, XG+6.2), (16, XG+6.2), (16, 40), (.3, 40)]), p+gap, q-gap) for p, q in zip(cuts, cuts[1:]+[cuts[0]+360])], 'rubber under the steel band, with a groove for the ring cable; open where the long seam of the wall runs', 'pressed on by the band')
    b.raw('aviation_ring_cable', 'cable_black', lambda: K.rev(prof([(10+5*cos(rad(q)), XG+5*sin(rad(q))) for q in range(0, 360, 45)])), None, 'cable from light to light, in the groove of the rubber', 'under the saddles of the lights')
    b.raw('aviation_band', 'stainless', lambda: one(K.rev(prof([(20.2, -25), (22.2, -25), (22.2, 25), (20.2, 25)]))-[cube(rout(AZ)-50, rout(AZ)+90, -3, 3, AZ-60, AZ+60).moved(L_(c=c)) for c in (0, 180)]), None, 'steel band round the tower, two halves, tight: the cone widens downwards, so it cannot slide off', 'two locks')
    b.add('aviation_band_lock', 'stainless', lambda: comp([cube(22.4, 28, s*22-18, s*22+18, -24, 24) for s in (1, -1)]+[cube(28, 54, *sorted((s*14, s*24)), -22, 22) for s in (1, -1)]), [lv(c, rout(AZ), AZ) for c in (0, 180)], 'lock of the band: two ears, riveted on its ends', 'rivets')
    b.bolts('aviation_band_bolt', 10, 62, [lv(c, rout(AZ), AZ)*L_(42, 24.2, z, -90, 0, 0) for c in (0, 180) for z in (-11, 11)], 'pulls the band tight', 'stainless', nut=48.4)
    b.add('aviation_saddle', 'stainless', lambda: one(K.plate(220, 180, 3.9, 12).moved(L_(z=16.2))-K.cyl(6.5, 60, -20, XG)), A, 'plate under the band: the light is bolted to it across the band', 'the band presses it on the rubber')
    b.add('aviation_saddle_bar', 'rubber', lambda: comp([cube(x0, x1, -88, 88, 5.2, 16.1) for x0, x1 in ((-108, -62), (46, 108))]), A, 'rubber block above and below the band, behind the plate', 'glued to the plate')
    b.bolts('aviation_bolt', 12, 24, [l*L_(x, y, 30.5) for l in A for x in (-85, 85) for y in (-60, 60)], 'bracket of the aviation light to the plate under the band', 'stainless')
    b.add('aviation_bracket', 'galvanised', lambda: one(one(cube(-110, 110, -80, 80, 22.4, 30.4)+cube(-60, -52, -60, 60, 29, 282)+prismy([(-59, 29), (-59, 242), (-105, 29)], -4, 4))-K.cyl(6.5, 60, 0, XG)), A, 'bracket of the aviation light at half height', 'four M12 across the band')
    b.add('aviation_base', 'plastic_grey', lambda: K.cyl(75, 70, 0).moved(L_(-52, 0, 192, 0, 90, 0)), A, 'housing of the aviation light', 'three screws')
    b.add('aviation_lens', 'led_red', lambda: K.rev([(0, 0), (62, 0)]+[(62-(6 if i % 2 else 0), 8+i*12) for i in range(9)]+[(40, 130), (0, 138)]).moved(L_(18, 0, 192, 0, 90, 0)), A, 'red lens, low intensity', 'clamp ring')
    b.add('aviation_cable', 'cable_black', lambda: K.rod((XG, 0, 15.4), (XG, 0, 116.6), 5), A, 'cable of the aviation light, up from the ring cable into the housing', 'joint in the groove, sealed')
    hw_ = wo(ah, AZ); b.add('wall_pass', 'rubber', lambda: K.tube(8.45, 5.05, tk+4.5, -tk-5), [hw_*L_(XG)], 'plug that seals the cable of the aviation lights where it goes through the tower wall: the only hole in the upper wall', 'pressed into the hole')
    b.add('wall_pass_cable', 'cable_black', lambda: K.rod((XG, 0, -tk-34), (XG, 0, 4.6), 5), [hw_], 'cable through the wall to the ring cable', 'plug in the wall')
    r = rin(AZ)-34; AL = A_LAMP+10.4-math.degrees(24/r); AL = A_LAMP+10.4+math.degrees((62+24)/r); bx = wn(ah, AZ, 10); b.magnet([wn(ah, AZ)*L_(XG, y) for y in (-45, 45)]); b.wire(AZ-120, A_LAMP, ah, 60.)
    b.add('wall_pass_box', 'plastic_grey', lambda: one(K.plate(150, 150, 60, 10).moved(L_(XG))-K.cyl(9, 40, -5, XG)), [bx], 'box inside the wall, over the hole: joint of the cable to the lights', 'two magnets, steel wire to the lamp rail'); dg = math.degrees(77/r); z = AZ+XG
    b.world('wall_ring_cable', 'cable_grey', [arcsec([(r+5*cos(rad(q)), z+5*sin(rad(q))) for q in range(0, 360, 45)], AL, ah-dg)], 'cable inside, from the lamp conduit to the box behind the lights', 'magnet clips')
    b.add('wall_ring_clip', 'plastic_black', lambda: comp([K.cyl(19, 21.9)]+list(K.saddle(10, 1).moved(L_(0, 0, 34, 0, 0, 90)).solids())), [wn(AL+(ah-dg-AL)*f, z) for f in (.12, .3)], 'clip with a magnet foot: holds the cable without a weld', 'magnet; the cable hangs between its two ends if one lets go')
    for q, z in enumerate((TZ[2]+300, TZ[4]+300, TZ[7]+300)):
        R = rin(z); b.raw(f'condensation_gutter_{q}', 'stainless', lambda R=R, z=z: comp(list((K.rev([(R+1, z), (R-38, z), (R-38, z+34), (R-36, z+34), (R-36, z+2), (R+1, z+2)])-[cube(R-60, R+30, -.6, .6, z-9, z+60).moved(L_(c=c)) for c in (35, 155, 275)]).solids())), None, 'gutter inside in three lengths, joints sealed: catches water that runs down the wall before it reaches the bolts', 'glue', 1 if q == 2 else None)
    b.add('earth_boss', 'stainless', lambda: comp([one(K.cyl(30, 37)-K.cyl(7.6, 40, 10)), K.bolt(16, 30).moved(L_(z=42))]), [L_(0, 0, TZ[0]+100, 0, 0, a)*L_(rout(TZ[0]))*FX for a in (24, 140, 200, 326)], 'earthing point on the rim of the foot flange', 'thread M20 in the flange')

# ================================================================ platforms
BY = [650, -650, -1560, -2690, -3560, -4350]+[1530, 2400, 3270, 4140]          # floor beams, y
BYH = {'rest_1': [650, -650, -1560, -2690, -3560, -4050, 1530, 2400, 3270, 3850], 'rest_2': [650, -650, -1560, -2690, -3200, 1530, 2400, 3000], 'lift_top': [650, -650, -1560, -2690, 1530, 2400]}       # floors on rods: the outer beams stand where the rods take them
XBE = {'rest_1': 1990., 'rest_2': 1720., 'lift_top': 1560.}; XBW = -1355.      # the two bearers under a floor on rods, x
LIP = 38.                                                                    # tapped holes for all that hangs: this far outside the bore of the flange, inside the nuts
HANGJ = {'entry': 0, 'equipment': 0, 'joint_1': 2, 'joint_2': 4, 'joint_3': 7, 'yaw': 10}       # floor: station of the flange that carries it
def lip(j, up=False):
    """circle and height of the tapped holes in the inner lip of the flange at station j, lower or upper face"""
    if j == len(TZ)-1: return rout(TOP)-360, TOP-170
    f = FD[JOINTS.index(j)]; return f['ri']+LIP, TZ[j]+(f['h'] if up else -f['h'])
def beams_of(k, z):
    """the floor: beam pieces (y, x0, x1), depth of the beams, places of hangers or posts, long rods, cross beams under them"""
    R = rin(z)-45; ops = openings(k, z); keep = unary_union([g.buffer(52, join_style=2) for g in ops.values()]); ys = sorted(BYH[k]) if k in BYH else sorted(y for y in BY if abs(y) < R-350); P_ = []
    for y in ys:
        xm = math.sqrt((R-30)**2-(abs(y)+45)**2); ln = LineString([(-xm, y), (xm, y)]).difference(keep.buffer(20)); P_ += [(y, g.bounds[0], g.bounds[2], xm) for g in (ln.geoms if hasattr(ln, 'geoms') else [ln]) if g.bounds[2]-g.bounds[0] >= 260]
    D = 220 if max(b-a for y, a, b, _ in P_) > 7500 or k.startswith('joint') and k != 'joint_3' else 160; free = unary_union([g.buffer(30, join_style=2) for g in ops.values()]); hang, rods, cross = [], [], []
    on = lambda x, y, m=70: any(q == y and a+m < x < b-m for q, a, b, _ in P_)
    if k in ROD:
        j = ROD[k]; rh, zf = lip(j); yn, ys_ = ys[-1], ys[0]; xb = rin(z)-250; xs = (-1500., 300.); xt = lambda x, yy: math.copysign(math.sqrt(rh*rh-x*x), yy)
        for x in (xb, -xb): rods += [((x, 650*e, x), (math.copysign(math.sqrt(rh*rh-1100.**2), x), -1100*e), e) for e in (1, -1)]      # above beside the hangers of the floor there
        rods += [((1000*e, yn, 0), (-1000*e, xt(1000, yn)), e) for e in (1, -1)]; rods += [((x, -1560., 0), (x*.9, xt(x*.9, ys_)), 0) for x in (-2000., 2000.)] if k == 'lift_top' else [((xs[0], ys_, 0), (xs[1], xt(xs[1], ys_)), 0), ((xs[1], ys_, 0), (xs[0], xt(xs[0], ys_)), 0)]      # at 125 m the head of the lift stands where they would cross
        for x in (XBW, XBE[k]): cross.append((x, [y for y in ys if on(x, y, 45)]))
        for y, a, b, xm in P_:                 # a short piece between two openings that no bearer meets: a cross beam under it, to the beams beside it
            if any(a+45 < o < b-45 for o, w in cross if y in w): continue
            i = ys.index(y); T_ = [(-len(q), abs(c-(a+b)/2), c, q) for c in [a+48+5*n_ for n_ in range(int((b-a-95)/5)+1)] for q in [[ys[n] for n in (i-2, i-1, i, i+1, i+2) if 0 <= n < len(ys) and on(c, ys[n], 47)]] if len(q) > 1 and y in q and LineString([(c, min(q)-90), (c, max(q)+90)]).buffer(45).disjoint(free) and not (k == 'lift_top' and 290 < c < 340)]
            if T_: cross.append((float(min(T_)[2]), min(T_)[3]))
            else: print('BAD beam piece carried by nothing', k, y, a, b)
    else:
        rh = lip(HANGJ[k])[0]
        for y in ys:
            for e in (1, -1):
                x = e*math.sqrt(rh*rh-y*y)
                if on(x, y): hang.append((x, y))
        for y, a, b, xm in P_:                 # an end cut off by an opening, with nothing near to carry it: a cross beam under it, to the beams on both sides
            for x, e in ((a, 1), (b, -1)):
                if abs(abs(x)-xm) < 2 or any(q == y and abs(h-x) < 650 for h, q in hang): continue
                for t in range(90, 1500, 20):
                    c = x+e*t; i = ys.index(y); q = [ys[n] for n in (i-1, i, i+1) if 0 <= n < len(ys) and on(c, ys[n], 50)]
                    if len(q) > 1 and y in q and LineString([(c, min(q)-90), (c, max(q)+90)]).buffer(45).disjoint(free): break
                else: continue
                m = next((i for i, (o, w) in enumerate(cross) if abs(c-o) < 260 and set(q) & set(w)), None)
                if m is None: cross.append((c, q)); continue
                o, w = cross[m]; u = sorted(set(q) | set(w))
                if u != w:                     # two that lie close together become one long one
                    c2 = next((o_ for o_ in (o, c) if all(on(o_, v, 47) for v in u) and LineString([(o_, u[0]-90), (o_, u[-1]+90)]).buffer(45).disjoint(free)), None)
                    if c2 is None: print('BAD two cross beams too close', k, o, w, c, q)
                    else: cross[m] = (c2, u)
    return P_, D, hang, rods, cross, ys
def platforms(b):
    TF, TW = {160: 7.4, 220: 9.2}, {160: 41, 220: 55}
    kick, kick_b, scr, webs, beams, coam = [], [], [], [], [], []; panels = []; webs_big, joins = [], []; HG, HB, HT, XB, RF, RP, RB, RT, AR, ARB = [], [], [], [], [], [], [], [], [], []; b.posts = {}
    RW_ = []                                                      # the rods as lines: they go through the floors between
    for k, z in PLAT:
        if k in ROD:
            for (x, y, _), (xt, yt), e in beams_of(k, z)[3]:
                n0 = Vector(xt-x, yt-y, 0); nn = Vector(-n0.Y, n0.X, 0).normalized()*(1 if e else 0); RW_.append((Vector(x, y, z-8)+nn*22+Vector(0, 0, 70), Vector(xt, yt, lip(ROD[k])[1])+nn*14-Vector(0, 0, 70)))
    for k, z in PLAT:
        R = rin(z)-45; ops = openings(k, z); free = unary_union([g.buffer(12, join_style=2) for g in ops.values()]); disc = Point(0, 0).buffer(R, 24); door = k == 'entry'; P_, D, hang, rods, cross, ys = beams_of(k, z); big = D == 220; tf, wf = TF[D], TW[D]; zu = z-8-D
        if door: disc = disc.difference(sbox(rout(ZDOOR)-190, -720, R+99, 720))
        feet = [(x, y) for x, y in hang]+[(x, y) for (x, y, _), _, _ in rods] if k != 'equipment' else []       # the posts of the equipment floor stand on the beams of the entry floor
        cuts = [rect(x, y, 176, 2*wf+16) for x, y in feet]+[Point(p.X+(q.X-p.X)*(z-4-p.Z)/(q.Z-p.Z), p.Y+(q.Y-p.Y)*(z-4-p.Z)/(q.Z-p.Z)).buffer(32, 8) for p, q in RW_ if p.Z+300 < z < q.Z]; busy = hang+feet+[(x, y) for x, q in cross for y in q]
        for y, x0, x1, xm in P_:
            xj = x0+.31*(x1-x0) if (k.startswith('joint') or k == 'equipment') and x1-x0 > 2*rin(z)-900 else None
            while xj and any(abs(xj-x) < 190 for x, q in busy if q == y): xj += 60      # longer than the flange above is wide: comes in two lengths
            if xj: joins.append((xj, y, z)); beams += [K.ibeam(b_-a_, D, 2*wf, 5.9 if big else 5, tf).moved(L_(a_, y, z-8-D/2)) for a_, b_ in ((x0, xj-20.2), (xj+20.2, x1))]
            else: beams.append(K.ibeam(x1-x0, D, 2*wf, 5.9 if big else 5, tf).moved(L_(x0, y, z-8-D/2)))
            m = int((x1-x0)/900); wx = [x for x in (x0+(x1-x0)*(i+1)/(m+1) for i in range(m)) if (not xj or abs(x-xj) > 110) and all(q != y or abs(x-u) > 95 for u, q in busy) and not (k == 'lift_top' and abs(x+2364) < 75)]; (webs_big if big else webs).extend([L_(x, y, z-8-D/2) for x in wx])
            n = max(2, round((x1-x0)/420))
            for i in range(n):
                x = x0+(x1-x0)*(i+.5)/n+((i*29) % 23-11); x = next((x+d for d in (0, 24, -24, 40, -40) if all(abs(x+d-w) > 14 for w in wx)), None)
                if x is not None and (not xj or abs(x-xj) > 75) and all(q != y or abs(x-u) > 112 for u, q in busy): scr.append(L_(x, y+(20 if i % 2 else -20), z))
        # what carries the floor
        for x, y in hang:
            a = math.degrees(math.atan2(y, x)); rh = math.hypot(x, y); q = [(u, y+v) for u in (x-54, x+54) for v in ((-30, 30) if big else (-24, 24))]
            za, zb_ = (FLOOR0-8, zu) if k == 'equipment' else (lip(0, True)[1], zu) if k == 'entry' else (z-8, lip(HANGJ[k])[1])
            T_ = lv(a, rh, 0); s = K.box(zb_-za-30, 60, 60, 5).moved(L_(x, y, za+15, 0, 0, a)*VZ); foot = cube(x-80, x+80, y-wf+.5, y+wf-.5, za+.1, za+16); head = cube(x-80, x+80, y-wf+.5, y+wf-.5, zb_-16, zb_-.1); rim = lambda z0, z1: cube(-34, 28, -105, 105, z0, z1).moved(T_)
            hb = [T_*L_(-3, v) for v in (-78, 78)]
            if k == 'entry': s = s+rim(za+.1, za+16)+head; HT += [l*L_(z=za+16) for l in hb]; HB += [(u, v, zu+tf, zu-16, 1) for u, v in q]
            elif k == 'equipment': s = s+foot+head; HB += [(u, v, za+16, za-tf, 1) for u, v in q]+[(u, v, zu+tf, zu-16, 1) for u, v in q]
            else: s = s+foot+rim(zb_-16, zb_-.1); HT += [l*L_(z=zb_-16)*DN for l in hb]; HB += [(u, v, za+16, za-tf, 1) for u, v in q]
            HG.append((k, one(s))); b.posts.setdefault(k, []).append((x, y, a))
        for x, q in cross:                                   # I 160 under the floor beams, two M16 at every crossing
            y0, y1 = min(q)-90, max(q)+90; XB.append(K.ibeam(y1-y0, 160, 82, 5, 7.4).moved(L_(x, y0, zu-80.1, 0, 0, 90))); HB += [(x+e*24, y+e*(30 if big else 24), zu+tf, zu-7.6, 0) for y in q for e in (1, -1)]
        for (x, y, _), (xt, yt), e in rods:
            zt = lip(ROD[k])[1]; n0 = Vector(xt-x, yt-y, 0); hd = math.degrees(math.atan2(n0.Y, n0.X)); nn = Vector(-n0.Y, n0.X, 0).normalized()*(1 if e else 0)      # the two rods of a pair pass each other: one stands 22 mm this side, one 22 mm that side
            p = Vector(x, y, z-8)+nn*22+Vector(0, 0, 70); q = Vector(xt, yt, zt)+nn*14-Vector(0, 0, 70); d = (q-p).normalized(); RL = (q-p).length; xd = Vector(-n0.Y, n0.X, 0).normalized(); F_ = Plane(origin=p, x_dir=xd, z_dir=d).location; G_ = Plane(origin=q, x_dir=xd, z_dir=d*-1).location
            eye = lambda: one(prismx([(-34, 0), (34, 0), (34, 62), (20, 98), (-20, 98), (-34, 62)], -10, 10)-K.rod((-30, 0, 70), (30, 0, 70), 15.2))
            RF.append(one(cube(x-80, x+80, y-wf+.5, y+wf-.5, z-7.9, z+8)+eye().moved(L_(p.X, p.Y, z-8, 0, 0, hd-90)))); HB += [(u, v, z+8, z-8-tf, 1) for u in (x-54, x+54) for v in (y-wf+17, y+wf-17)]
            at = math.degrees(math.atan2(yt, xt)); T_ = lv(at, math.hypot(xt, yt), zt); RF.append(one(cube(-36, 36, -125, 125, -16, -.1).moved(T_)+eye().moved(L_(q.X, q.Y, zt, 180, 0, 0)*L_(c=90-hd)))); HT += [T_*L_(-3, v, -16, 180) for v in (-98, 98)]
            RP += [F_, G_]
            n = math.ceil((RL-300)/5600); c = [150+(RL-300)*i/n+(0 if i in (0, n) else 250 if e > 0 else -250) for i in range(n+1)]; RB += [K.rod(tuple((F_*L_(z=u+(1.5 if i else 0))).position), tuple((F_*L_(z=v-(1.5 if i+1 < n else 0))).position), 15) for i, (u, v) in enumerate(zip(c, c[1:]))]; RT += [F_*L_(z=u) for u in c[1:-1]]
        # rubber blocks: they press on the wall and keep the floor from swinging
        E_ = [(s*(math.sqrt((R-30)**2-695**2)-230), y) for s in (1, -1) for y in (650, -650)]
        if k in ROD: yb = {'rest_1': 3270, 'rest_2': 2400, 'lift_top': 2400}[k]; ys_ = ys[0]; xe = lambda y: math.sqrt((R-30)**2-(abs(y)+45)**2)-230; E_ += [(s*xe(yb), yb) for s in (1, -1)]+[(-xe(ys_), ys_), (xe(1530), 1530) if k == 'lift_top' else (xe(1560), -1560)]
        if k in ('entry', 'equipment'):           # posts stand under the ends of these beams: the arms sit farther in and pass between the posts
            E_ = []; stand = unary_union([Point(x, y).buffer(95) for x, y in hang]+[LineString([(c, min(q)-90), (c, max(q)+90)]).buffer(55) for c, q in cross]+[free])
            for sx in (1, -1):
                for yy in ((3270, 2400), (-3560, -2690)):
                    for y, x in ((y, sx*x) for y in yy for x in range(3400, 700, -20)):
                        r = math.hypot(x, y)
                        if r < rin(z)-200 and any(q == y and a+100 < x < b_-100 for q, a, b_, _ in P_) and all(q != y or abs(u-x) > 190 for u, q in busy) and LineString([(x*(r-90)/r, y*(r-90)/r), (x*(rin(z)-20)/r, y*(rin(z)-20)/r)]).buffer(100).disjoint(stand): E_.append((x, y)); break
                    else: print('BAD no place for a rubber block', k, sx, yy)
        for x, y in E_:
            zs = zu-37; a = offseam(math.degrees(math.atan2(y, x)), zs-120, zs+120, 130); ra = math.hypot(x, y); u = Vector(cos(rad(a)), sin(rad(a)), 0); o = Vector(x, y, 0)-u*ra      # the arm runs square to the wall
            AR.append((L_(o.X, o.Y, zs, 0, 0, a), ra, rin(zs)-125, rin(zs), a, zs)); ARB += [(x+e*28, y-math.copysign(28, x*y)*e, zu+tf, zu-7, 1) for e in (1, -1)]      # across the arm, so that they stand beside the spindle
        # plates, frames of the openings, kick plate
        cutu = unary_union(cuts) if cuts else Polygon(); ed = [-R-10]+ys+[R+10]
        for i, (y0, y1) in enumerate(zip(ed, ed[1:])):
            n = 4 if R > 4000 else 3; off = (i % 2)*420-210; xs = [-R-10]+[2*R*(q+1)/n-R+off for q in range(n-1)]+[R+10]
            for x0, x1 in zip(xs, xs[1:]): panels += [(k, s) for s in poly((disc.intersection(sbox(x0+2, y0+2, x1-2, y1-2))).difference(free).difference(cutu), 8, z-8)]
        for nm, g in ops.items():
            if nm in ('loop', 'duct'): R0 = 520 if nm == 'loop' else 122; c0 = g.centroid; coam += [ringsec(R0-(20 if nm == 'loop' else 0), R0+10, z-30, z+80, e+.6, e+179.4).moved(L_(c0.x, c0.y)) for e in (0, 180)]; continue
            c = list(g.buffer(6, join_style=2).exterior.coords)[:-1]
            for i, (p, q) in enumerate(zip(c, c[1:]+c[:1])): L = math.dist(p, q); coam.append(cube(0 if i % 2 else 6, L if i % 2 else L-6, 0, 6, -100, 100 if nm != 'ladder' else 8).moved(L_(*p, z, 0, 0, math.degrees(math.atan2(q[1]-p[1], q[0]-p[0])))))
        n = 16 if R > 4000 else 12
        for i in range(n):
            a = 360*(i+.5)/n; s = LineString([(R*cos(rad(a+q*180/n)), R*sin(rad(a+q*180/n))) for q in (-1, -.5, 0, .5, 1)]).buffer(20)
            if s.intersects(free): continue
            a0, a1 = max(a-180/n+.25, 8.9 if door and i == 0 else -1), min(a+180/n-.25, 351.1 if door and i == n-1 else 999); kick.append(arcsec([(R-50, z+.3), (R-2, z+.3), (R-2, z+110), (R-8, z+110), (R-8, z+6.3), (R-50, z+6.3)], a0, a1))      # an angle: its foot is bolted through the floor plate
            for q in (.12, .5, .88):
                c = a0+(a1-a0)*q; ok = lambda c: all(abs((R-30)*sin(rad(c))-y) > wf+16 for y in ys) and all(abs((R-30)*cos(rad(c))-x) > 60 for x, _ in cross); c = next((c+d for d in [e*.4*m for m in range(12) for e in (1, -1)] if a0+.5 < c+d < a1-.5 and ok(c+d)), None)
                if c is not None: kick_b.append(L_(0, 0, z+6.3, 0, 0, c)*L_(R-30))
    b.add('tower_beam_end_plate', 'galvanised', lambda: cube(.1, 20.1, -65, 65, -110, 109.5), [L_(x, y, z-118, 0, 0, c) for x, y, z in joins for c in (0, 180)], 'end plate that joins two lengths of a floor beam: the whole beam would not pass the flange', 'welded to the beam')
    b.bolts('tower_beam_joint_bolt', 20, 65, [L_(x, y, z-118)*L_(20.2, v, h, 0, 90, 0) for x, y, z in joins for v in (-40, 40) for h in (-72, 0, 72)], 'joint of a floor beam', nut=40.4)
    b.world('tower_floor_beam', 'galvanised', beams, 'floor beam I 160 or I 220 across the tower; touches no wall', 'posts, hangers or long rods from the flanges')
    b.world('tower_cross_beam', 'galvanised', XB, 'beam I 160 under the floor beams: carries the ends that an opening cuts off, and gathers a floor that hangs on long rods', 'two M16 at every crossing')
    b.world('floor_post', 'galvanised', [s for k, s in HG if k in POST], 'post 60 x 5 from the foot flange to the floors at the door and above it: nothing is welded to the wall', 'M20 tapped into the inner lip of the flange; four M16 at the beam')
    b.world('floor_hanger', 'galvanised', [s for k, s in HG if k not in POST], 'hanger 60 x 5: the floor hangs from the ring flange above it, nothing is welded to the wall', 'M20 tapped into the inner lip of the flange; four M16 at the beam')
    b.world('floor_rod_eye', 'galvanised', RF, 'eye plate for a long rod: below on a floor beam, above under the flange', 'M16 through the beam, M20 tapped into the flange')
    b.world('floor_rod', 'galvanised', RB, 'rod of 30 mm: eight of them, most in crossed pairs, carry a floor that has no flange near, and keep it from turning', 'threads M30 in forks and couplers')
    b.add('floor_rod_fork', 'galvanised', lambda: one(K.rev([(15.1, 88), (30, 88), (30, 210), (15.1, 210)])+cube(-28, 28, -28, 28, 60, 110)+[cube(*sorted((e*13, e*28)), -28, 28, -28, 62) for e in (1, -1)]-K.cyl(15.1, 200, 50)-K.rod((-50, 0, 0), (50, 0, 0), 15.1)), RP, 'fork at the end of a rod, left and right hand thread: turning the rod sets its length', 'pin and lock nut')
    b.add('floor_rod_pin', 'stainless', lambda: comp([K.rod((-36, 0, 0), (36, 0, 0), 14.9)]+[K.tube(24, 15, 4).moved(FX).moved(L_(x)) for x in (28.4, -32.4)]), RP, 'pin of the fork with its two rings', 'split pins')
    b.add('floor_rod_nut', 'zinc_flake', lambda: K.nut(30), [l*L_(z=210.2) for l in RP], 'lock nut of the fork', 'torque, assumed')
    b.add('floor_rod_coupler', 'galvanised', lambda: K.tube(25, 15.1, 150, -75), RT, 'sleeve with thread that joins two lengths of a rod', 'thread, two set screws')
    # M16 of the floors, by length; M20 into the flanges
    for i, (nm, B_) in enumerate((('floor_carrier_bolt', [q for q in HB if q[4]]), ('tower_cross_bolt', [q for q in HB if not q[4]]), ('floor_buffer_bolt', ARB))):
        for m, g in enumerate(sorted({round(q[2]-q[3], 1) for q in B_})): b.bolts(nm+('' if m == 0 else f'_{m+1}'), 16, g+20, [L_(*q[:3]) for q in B_ if round(q[2]-q[3], 1) == g], ('floor beam to its post, hanger or rod', 'floor beam to the beam under it', 'arm of the rubber block to the floor beam')[i], nut=g+.1)
    b.bolts('floor_flange_bolt', 20, 46, HT, 'holds a post, a hanger or a rod on the flange: tapped 30 mm deep into its inner lip')
    # arms, spindles, blocks
    arms, Q = [], []                                             # the end of an arm is open below: spindle, plate and block come up from below as one piece
    for T_, ra, r1, rw, a, zs in AR:
        arms.append(one(cube(ra-75, r1, -62, 62, 30, 37)+[cube(ra-75, r1, *sorted((e*55, e*62)), -36, 31) for e in (1, -1)]+cube(r1-20, r1, -62, 62, -36, 31)-K.rod((r1-60, 0, 0), (r1+20, 0, 0), 15.1)-cube(r1-21, r1+1, -15.1, 15.1, -60, 0)).moved(T_)); Q.append(T_*L_(r1, 0, 0, 0, 90, 0))
    b.world('floor_buffer_arm', 'galvanised', arms, 'arm under a floor beam that holds a rubber block against the wall', 'two M16')
    b.add('floor_buffer_screw', 'zinc_flake', lambda: K.rev([(0, -110), (13.5, -110), (15, -107), (15, 58), (0, 58)]), Q, 'spindle M30: screwed out until the block presses on the wall', 'two nuts in the slot of the arm'); b.add('floor_buffer_nut', 'zinc_flake', lambda: K.nut(30), [l*L_(z=.1) for l in Q]+[l*L_(z=-20.1, a=180) for l in Q], 'nut of the spindle, one on each side of the end of the arm: they set how hard the block presses', 'torque, assumed')
    b.add('floor_buffer_plate', 'galvanised', lambda: one(K.plate(180, 180, 10, 12).moved(L_(z=64))+K.tube(27, 15.1, 32, 34)), Q, 'steel plate of the rubber block, turns on the spindle', 'socket on the spindle, split ring')
    b.world('floor_buffer_pad', 'rubber', [ringsec(rw-50.8, rw-.5, zs-85, zs+85, a-math.degrees(85/rw), a+math.degrees(85/rw)) for T_, ra, r1, rw, a, zs in AR], 'rubber block on the wall: keeps the floor from swinging, no weld and no hole', 'vulcanised on its plate')
    b.add('floor_buffer_wire', 'stainless', lambda: K.pipe([(-34, 45, -4), (-34, 45, 0), (-34, 75, 30), (-34, 75, 60), (-34, 75, 63.8)], 4, 8), Q, 'wire from the plate to the arm: the second hold of the block', 'eyes at both ends')
    b.world('tower_tread_plate', 'galvanised', [s for k, s in panels if k != 'yaw'], 'floor panel of 8 mm tread plate, 4 mm gaps', 'countersunk screws into the beams')
    b.world('tower_tread_plate_top', 'aluminium', [s for k, s in panels if k == 'yaw'], 'aluminium tread plate of the yaw deck', 'countersunk screws into the beams')
    b.world('tower_opening_frame', 'steel_yellow', coam, 'upstand round a floor opening, keeps tools from falling through; round the duct and the hanging cables in two halves', 'welded to the floor plate')
    b.world('tower_kick_plate', 'galvanised', kick, 'kick plate along the wall, an angle', 'M8 through the floor plate'); b.bolts('tower_kick_bolt', 8, 24, kick_b, 'kick plate', nut=14.5)
    b.add('tower_floor_screw', 'stainless', lambda: K.bolt(10, 24, 'button'), scr, 'holds the floor plate on its beam', 'thread in the flange of the beam')
    b.add('tower_beam_stiffener', 'galvanised', lambda: comp([cube(-4, 4, 3, 40, -72, 72), cube(-4, 4, -40, -3, -72, 72)]), webs, 'web stiffener where a load stands', 'weld'); b.add('tower_beam_stiffener_big', 'galvanised', lambda: comp([cube(-4, 4, 3.4, 54, -100.4, 100.4), cube(-4, 4, -54, -3.4, -100.4, 100.4)]), webs_big, 'web stiffener where a load stands', 'weld')

# ================================================================ ladder: lengths of 5.6 m on struts to the wall
def ladder(b):
    LOFF = 480; ZL0, ZL1 = FLOOR0+20, TOP-1160; LL = 19*280.; ls = []; z = ZL0
    while z < ZL1-10: e = min(z+LL, ZL1); ls.append((z, e)); z = e
    for S, x in (([s for s in ls if s[1]-s[0] > LL-1], ''), ([s for s in ls if s[1]-s[0] <= LL-1], '_end')):
        if not S: continue
        L = S[0][1]-S[0][0]; at = [seg(A_LAD, p, q, LOFF)*VZ for p, q in S]; nr = int((L+110)//280)
        b.add('tower_ladder_stringer'+x, 'aluminium', lambda L=L: K.box(L-6, 25, 66, 3), [l*L_(3, s*225) for l in at for s in (1, -1)], 'side rail of the ladder, 5.3 m lengths', 'hangs from the ring flanges; magnets on the wall only keep it straight')
        rung = [(-15, -13), (13, -13), (13, 13), (9, 13), (7, 11), (5, 13), (2, 13), (0, 11), (-2, 13), (-5, 13), (-7, 11), (-9, 13), (-15, 13)]
        b.add('tower_ladder_rung'+x, 'aluminium', lambda: prismy(rung, -212.4, 212.4), [l*L_(140+280*i, 0, 0, 0, 90, 0) for l in at for i in range(nr)], 'ribbed rung, every 280 mm', 'pressed and welded in the side rails')
        b.add('tower_fall_rail'+x, 'stainless', lambda L=L: K._prof([(-22, 0), (22, 0), (22, 14), (12, 14), (12, 11), (18, 11), (18, 3), (-18, 3), (-18, 11), (-12, 11), (-12, 14), (-22, 14)], L-8), [l*L_(4, 0, 26) for l in at], 'rail of the fall-arrest system: the slider on the climber\'s harness runs in it', 'clamps on the rungs')
        b.add('tower_fall_rail_clamp'+x, 'stainless', lambda: comp([one(cube(-24, 24, -34, 34, 15.2, 25.8)-[K.cyl(3.9, 30, 5, 14, 29), K.cyl(3.9, 30, 5, -14, -29)]), K.bolt(8, 8).moved(L_(14, 29, 25.8)), K.bolt(8, 8).moved(L_(-14, -29, 25.8))]), [l*L_(140+280*i) for l in at for i in range(2, nr, 5)], 'clamp of the fall-arrest rail', 'two M8')
    J = [seg(A_LAD, a-300, a+300, LOFF)*VZ*L_(300) for a, _ in ls[1:]]
    b.add('tower_ladder_splice', 'aluminium', lambda: cube(-150, 150, -2, 2, -28, 28), [l*L_(0, s*(225+14.7)) for l in J for s in (1, -1)], 'splice plate where two ladder lengths meet', 'four M10')
    b.bolts('tower_ladder_splice_bolt', 10, 42, [l*L_(x, s*241.8, 0, -90*s, 0, 0) for l in J for s in (1, -1) for x in (-115, -45, 45, 115)], 'ladder splice', 'stainless')
    # rest steps: from floor to floor never more than 6 m without one (assumed, from memory: the standards were not opened)
    fl = [z for _, z in PLAT]; zr = []
    for p, q in zip(fl, fl[1:]):
        n = math.ceil((q-p)/5900)-1; ok = lambda z: all(abs(z-TZ[j]) > 480 for j in JOINTS) and all(abs(z-a) > 230 for a, _ in ls) and all(abs(z-w) > 700 for w in fl)
        zr += [next(z+d for k in range(60) for d in (k*20, -k*20) if ok(z+d)) for z in (p+(q-p)*(i+1)/(n+1) for i in range(n))]
    assert max(q-p for p, q in zip(sorted(zr+fl), sorted(zr+fl)[1:])) <= 6000, 'rest steps too far apart'
    RS = [wl(A_LAD, z, LOFF) for z in zr]; zb = []; z = ZL0+400
    while z < ZL1-100:
        if all(abs(z-TZ[j]) > 420 for j in JOINTS) and all(not -330 < z-q < 165 for _, q in PLAT) and all(abs(z-a) > 175 for a, _ in ls[1:]) and all(not -300 < z-q < 80 for q in zr) and 50 < (z-ZL0-140) % 280 < 230 and offseam(A_LAD, z-60, z+60, 95) == A_LAD: zb.append(z); z += 1800
        else: z += 20
    B = [wn(A_LAD, z) for z in zb]; b.magnet([l*L_(x, s*64) for l in B for s in (1, -1) for x in (-22, 22)])
    b.add('tower_ladder_foot', 'galvanised', lambda: one(cube(-44, 44, -90, 90, 10.1, 18)+cube(-30, 30, -60, 60, 17, 21)+cube(-30, 30, -267, 267, 20, 28)+[cube(-44, 44, *sorted((s*257, s*267)), 20, 84) for s in (1, -1)]), B, 'foot on four pot magnets: keeps the ladder off the wall, carries nothing', 'four magnets; the ladder itself hangs from the flanges')
    b.add('tower_ladder_strut', 'galvanised', lambda: K.angle(470, 50, 5).moved(L_(0, 0, 0, 0, -90, 0)), [l*L_(25, 267.2, 28.2) for l in B]+[l*L_(-25, -267.2, 28.2, 0, 0, 180) for l in B], 'strut from the magnet foot to the ladder', 'M12 at both ends')
    b.bolts('tower_ladder_strut_bolt', 12, 28, [l*L_(0, s*272.4, 52, -90*s, 0, 0) for l in B for s in (1, -1)], 'ladder strut to its magnet foot', nut=15.5)
    b.bolts('tower_ladder_strut_bolt_upper', 12, 74, [l*L_(0, s*272.4, 480, -90*s, 0, 0) for l in B for s in (1, -1)], 'ladder strut through the side rail', nut=60.2)
    b.add('tower_ladder_spacer', 'aluminium', lambda: comp([K.tube(12, 6.6, 29.2).moved(L_(0, s*237.7, 480, -90*s, 0, 0)) for s in (1, -1)]), B, 'distance tube between strut and side rail', 'the strut bolt')
    b.add('tower_ladder_cross', 'galvanised', lambda: cube(-20, 20, -266.7, 266.7, 436, 443), B, 'flat bar behind the ladder at each pair of struts', 'the strut bolts')
    b.add('tower_rest_step', 'aluminium', lambda: comp([cube(-440, -40, *sorted((242*s, 432*s)), -4, 0) for s in (1, -1)]+[cube(-440, 20, *sorted((s*238, s*242)), -4, 40) for s in (1, -1)]+[cube(-46, -40, *sorted((s*262, s*432)), -60, -4) for s in (1, -1)]), RS, 'folding rest step on both sides of the ladder; with the floors never more than 6 m apart, assumed', 'hinge on the side rail')
    b.add('tower_rest_step_brace', 'galvanised', lambda: comp([K.rod((-33, s*300, -240), (-380, s*300, -12), 8) for s in (1, -1)]), RS, 'brace of the rest step', 'hinge pins')
    # what carries it: at every ring flange two brackets on the bore, at the top two flat bars down from the yaw flange
    hg, hb = [], []
    for j in JOINTS[1:]:
        z = TZ[j]; r = FD[JOINTS.index(j)]['ri']; o = [q for q in ls if q[0] <= z < q[1]][0]; T = seg(A_LAD, o[0], o[1], LOFF); zz = [z+48, z+108]; W_ = lv(A_LAD, 0, 0)
        for s_ in (1, -1):
            am = math.degrees(math.asin(284/r))*s_; ft = b.bore(j, A_LAD+am, 44); rx = rout_at(T, z+80)
            hg.append(one(ft+cube(rx-26, r-9, *sorted((s_*237.7, s_*245.7)), z+24, z+FD[JOINTS.index(j)]['h']-20).moved(W_))); hb += [W_*L_(rx, s_*245.8, q, -90*s_, 0, 0) for q in zz]
    o = ls[-1]; T = seg(A_LAD, *o, LOFF); W_ = lv(A_LAD, 0, 0); rh, zt = lip(10); rx = rout_at(T, o[1]-110)
    for s_ in (1, -1):
        y = sorted((s_*237.7, s_*245.7)); hg.append(one(prismy([(rx-26, o[1]-190), (rx+26, o[1]-190), (rx+26, zt-500), (rh+30, zt-160), (rh+30, zt-.1), (rh-40, zt-.1), (rh-40, zt-160), (rx-26, zt-460)], *y).moved(W_)+cube(rh-40, rh+30, *sorted((s_*237.7, s_*330)), zt-14, zt-.1).moved(W_)))
        hb += [W_*L_(rx, s_*245.8, q, -90*s_, 0, 0) for q in (o[1]-145, o[1]-75)]; b.lipped += [W_*L_(rh+x, s_*(290 if x < 0 else 306), zt-14, 180) for x in (-18, 12)]
    b.world('tower_ladder_hanger', 'galvanised', hg, 'bracket that carries the ladder: on the bore of every ring flange and under the yaw flange', 'M16 tapped into the flange'); b.bolts('tower_ladder_hanger_bolt', 12, 48, hb, 'ladder in its bracket', nut=33.3)
    b.add('fall_arrest_slider', 'label_yellow', lambda: comp([K.plate(120, 46, 26, 8).moved(L_(0, 0, 42)), K.pipe([(-20, 0, 68), (-20, 0, 105), (30, 0, 105), (30, 0, 68)], 10, 16)]), [next(seg(A_LAD, p, q, LOFF)*VZ*L_(TZ[7]+430-p) for p, q in ls if p < TZ[7]+430 < q)], 'slider of the fall-arrest system, left on the rail', 'rail')

# ================================================================ guard rails and hatches
def rails(b):
    post, knee, hand, hl = [], [], [], []
    for k, z in PLAT:
        o = openings(k, z); lines = []
        if 'lift' in o: lines += [((LX-720, LY+440), (LX-720, LY-582)), ((LX+720, LY+440), (LX+720, LY-582)), ((LX-720, LY-582), (LX+720, LY-582))]
        if k in ('entry', 'equipment'): lines += [((-1170, -470), (-1170, 470))]
        r = rin(z)-690; A = rad(A_LAD); q = lambda x, y: (r*cos(A)+x*cos(A)-y*sin(A), r*sin(A)+x*sin(A)+y*cos(A)); ou = 200 if k[:5] == 'joint' else 300; lines += [(q(ou, 454), q(-600, 454)), (q(ou, -454), q(-340 if 'lift' in o and r < 3300 else -600, -454))]
        for p, e in lines:
            if max(math.hypot(*p), math.hypot(*e)) > rin(z)-60: continue
            L = math.dist(p, e); an = math.degrees(math.atan2(e[1]-p[1], e[0]-p[0])); n = max(2, math.ceil(L/900)+1); side = e[1] == LY-582 and p[1] != e[1]; back = e[1] == p[1] == LY-582; post += [L_(p[0]+(e[0]-p[0])*i/(n-1), p[1]+(e[1]-p[1])*i/(n-1), z, 0, 0, an) for i in range(n-side)]      # the corner post belongs to the back
            hand.append(K.pipe([(-60 if not back else -20, 0, 0), (L+(0 if side else 20 if back else 60), 0, 0)], 42).moved(L_(*p, z+1100, 0, 0, an))); knee.append(K.pipe([(-30, 0, 0), (L+(-21.6 if side else 30), 0, 0)], 34).moved(L_(*p, z+560, 0, 0, an)))
        hl.append(L_(*q(0, 0), z, 0, 0, A_LAD))
    add = b.add; Y = 'steel_yellow'
    for q in b.out:      # the bolts of a post hold the floor there: no screw under its foot
        if q.name.startswith('tower_floor_screw'): q.at = [l for l in q.at if all(abs(l.position.Z-w.position.Z) > 30 or math.hypot(l.position.X-w.position.X, l.position.Y-w.position.Y) > 80 for w in post)]
    add('tower_rail_post', Y, lambda: comp([K.plate(110, 110, 10, 10), one(K.cyl(21, 1070, 10)-K.rod((-60, 0, 560), (60, 0, 560), 17.2))]), post, 'post of the guard rail', 'four M10'); b.bolts('tower_rail_post_bolt', 10, 22, [l*L_(x, y, 10) for l in post for x in (-40, 40) for y in (-40, 40)], 'post of the guard rail')
    b.world('tower_rail_hand', Y, hand, 'handrail', 'welded to the posts'); b.world('tower_rail_knee', Y, knee, 'knee rail', 'through the posts')
    S = [i % 3 == 1 for i in range(len(hl))]; T = [l*L_(-545, 0, 14, 0, 0 if s else -100, 0) for l, s in zip(hl, S)]
    add('hatch_lid', 'aluminium', lambda: comp([cube(0, 640, -372, 372, 0, 5)]+[cube(20, 620, y-3, y+3, -5, 0) for y in (-330, -110, 110, 330)]), T, 'hatch lid of tread plate with ribs', 'two hinges'); add('hatch_handle', 'stainless', lambda: K.handle(160).moved(L_(560, 0, 5, 0, 0, 90)), T, 'handle of the hatch', 'two screws')
    add('hatch_hinge', 'stainless', lambda: comp([K.rod((-5.2, -60, 0), (-5.2, 60, 0), 5), cube(-4, 60, -50, 50, 5, 9)]), [t*L_(0, y) for t in T for y in (-250, 250)], 'hinge of the hatch', 'rivets')
    # gas spring beside each lid: 326 mm long when shut, 574 mm when open
    A_, tip = Vector(200, 395, 25), Vector(520, 395, 20); t0 = [l*L_(-545, 0, 14) for l in hl]; add('hatch_spring_foot', 'galvanised', lambda: comp([cube(182, 218, 404, 409, -13.8, 38), cube(182, 218, 409, 433, -13.8, -10), K.rod((200, 387, 25), (200, 413, 25), 4)]), t0, 'foot of the gas spring', 'two screws')
    add('hatch_spring_pin', 'stainless', lambda: comp([cube(500, 540, 345, 371, 5.1, 9), cube(500, 540, 366, 371, 9, 34), K.rod((520, 371.1, 20), (520, 403, 20), 4)]), T, 'pin of the gas spring on the lid', 'rivets')
    for nm, op in (('hatch_spring', False), ('hatch_spring_shut', True)):
        E_ = tip if op else (L_(b=-100)*Location(tip)).position; E_ = Vector(E_.X, E_.Y, E_.Z); Lg = (E_-A_).length; at = [l*Plane(origin=A_, x_dir=(0, 1, 0), z_dir=E_-A_).location for l, q in zip(t0, S) if q == op]
        if at: add(nm, 'paint_dark', lambda: one(K.rev([(4.1, -7), (8, -5), (8, 5), (5, 10), (11, 14), (11, 268), (9, 272), (0, 272), (0, 14), (4.1, 10)])-K.rod((-20, 0, 0), (20, 0, 0), 4.2)), at, 'gas spring: holds the lid open', 'ball ends'); add(nm+'_rod', 'steel_ground', lambda Lg=Lg: K.rev([(0, 272.1), (5, 272.1), (5, Lg-9), (8, Lg-6), (8, Lg-4.2), (0, Lg-4.2)]), at, 'rod of the gas spring', 'ball end')

# ================================================================ service lift
ZROPE = 128300.+DZ
def lift(b):
    zc = TZ[7]-1210+6; C = [L_(LX, LY, zc)]; W, D, H = 1000, 760, 2250; hw, hd = W/2, D/2; pd = 'paint_dark'            # parked at the platform under the flange at 106 m
    c = lambda x=0, y=0, z=0, *a: C[0]*L_(x, y, z, *a); add = b.add
    add('lift_post', pd, lambda: K.box(H, 45, 45, 3).moved(VZ), [c(sx*(hw-24), sy*(hd-24)) for sx in (1, -1) for sy in (1, -1)], 'corner post of the cabin', 'welded frame')
    add('lift_frame_long', pd, lambda: K.box(W-94, 45, 45, 3), [c(-hw+47, -(hd-24), z) for z in (24, 1050, H-24)]+[c(-hw+47, hd-24, z) for z in (24, H-24)], 'long frame bar of the cabin', 'welded frame')
    add('lift_frame_short', pd, lambda: K.box(D-94, 45, 45, 3).moved(RZ90), [c(sx*(hw-24), -hd+47, z) for sx in (1, -1) for z in (24, 1050, H-24)], 'short frame bar of the cabin', 'welded frame')
    ro = lambda q: one(q-[K.cyl(9, 3000, -100, x, y) for x, y in ((-40, 0), (-200, 50))]); add('lift_floor', 'aluminium', lambda: ro(cube(-hw+3, hw-3, -hd+3, hd-3, 47, 53)), C, 'cabin floor', 'screws'); add('lift_roof', 'aluminium', lambda: ro(cube(-hw, hw, -hd, hd, H, H+4)), C, 'cabin roof', 'screws')
    add('lift_side_panel', 'galvanised', lambda: mesh_panel(D-96, 960, 34, 9, 2).moved(RZ90*L_(a=90)), [c(sx*(hw-10)-1, 0, z) for sx in (1, -1) for z in (540, 1640)], 'perforated side panel', 'rivets')
    add('lift_back_panel', 'galvanised', lambda: mesh_panel(W-96, 960, 34, 9, 2).moved(L_(0, 0, 0, 90, 0, 0)), [c(0, -hd+10, z) for z in (540, 1640)], 'perforated back panel', 'rivets')
    add('lift_door_frame', pd, lambda: one(cube(-218, 218, -14, 14, 0, 2070)-cube(-188, 188, -20, 20, 30, 1000)-cube(-188, 188, -20, 20, 1040, 2040)), [c(sx*221, hd+16, 70) for sx in (1, -1)], 'door leaf, sliding', 'rollers on the top rail')
    add('lift_door_mesh', 'galvanised', lambda: mesh_panel(376, 968, 26, 8, 2).moved(L_(0, 1, 0, 90, 0, 0)), [c(sx*221, hd+16, 585) for sx in (1, -1)], 'perforated lower half of the door leaf', 'rivets')
    add('lift_door_window', 'glass', lambda: cube(-188, 188, -3, 3, 0, 998), [c(sx*221, hd+16, 1111) for sx in (1, -1)], 'window of the door leaf', 'rubber profile')
    add('lift_door_handle', 'stainless', lambda: K.handle(220).moved(FY*RZ90), [c(sx*20.5, hd+30, 1150) for sx in (1, -1)], 'door handle', 'two screws')
    add('lift_door_rail', 'aluminium', lambda: K.channel(1010, 60, 34, 4).moved(L_(-505, 0, 0, 90, 0, 0)), [c(0, hd+20, H-76)], 'top rail of the sliding door', 'screws')
    add('lift_door_roller', 'plastic_black', lambda: K.rev([(0, -8), (18, -8), (15, 0), (18, 8), (0, 8)]).moved(L_(0, 0, 0, 90, 0, 0)), [c(sx*221+x, hd+16, H-92) for sx in (1, -1) for x in (-150, 150)], 'roller of the door leaf', 'axle')
    add('lift_safety_edge', 'plastic_red', lambda: one(cube(-hw-6, hw+6, -hd-6, hd+6, -30, 0)-cube(-hw+34, hw-34, -hd+34, hd-34, -40, 10)), C+[c(0, 0, H+34)], 'red pressure edge: stops the lift when it touches something', 'rail on the frame')
    ci = lambda y, z: c(-hw+12, y, z, 0, 90, 0)
    add('lift_control_box', 'cabinet', lambda: K.junction_box(300, 220, 120), [ci(60, 1350)], 'control box inside the cabin', 'four screws')
    add('lift_button', 'plastic_black', lambda: K.rev([(0, 0), (15, 0), (15, 6), (11, 7), (11, 14), (0, 15)]), [ci(60+y, 1350+z)*L_(z=121) for y in (-50, 0) for z in (-60, 0)], 'push buttons: up, down, automatic, lamp', 'nut behind the panel')
    add('lift_stop', 'plastic_red', K.stop_button, [ci(260, 1380)], 'emergency stop', 'two screws')
    add('lift_hoist_gear', 'paint_blue', lambda: K.gearbox(230, 260), [c(-34, 0, H+190)], 'traction hoist: the rope runs over the wheel in its end', 'four bolts to the roof frame'); add('lift_hoist_motor', 'paint_blue', lambda: comp(K.motor(210, 330).solids()[1:]), [c(227, 0, H+190)], 'hoist motor with brake', 'flange')
    add('lift_hoist_frame', 'steel_painted', lambda: comp([cube(-320, 440, *sorted((s*150, s*156)), H+4, H+76) for s in (1, -1)]+[one(cube(-70, 60, -149, 149, H+4, H+74.8)-K.cyl(9, 3000, 0, -40, 0)), cube(260, 440, -149, 149, H+4, H+70)]), C, 'frame of the hoist on the cabin roof', 'M12 to the corner posts')
    add('lift_catch', 'steel_yellow', lambda: comp([one(K.plate(190, 150, 90, 14).moved(L_(0, 45, 0, 90, 0, 0))-K.cyl(9, 300, -150)), K.cyl(26, 40, 0).moved(L_(40, -45, 20, 90, 0, 0)), one(cube(-60, 60, -30, 30, -146, -76)-K.cyl(9, 300, -200))]), [c(-200, 50, H+150)], 'fall arrester on the safety rope', 'bracket on the hoist frame')
    add('lift_beacon', 'led_red', lambda: K.rev([(0, 0), (38, 0), (38, 60), (30, 82), (0, 88)]), [c(-hw+90, hd-100, H+30)], 'flashing beacon: the lift is moving', 'socket', col=(1, .35, .02)); add('lift_beacon_base', 'plastic_black', lambda: K.cyl(42, 26, 4), [c(-hw+90, hd-100, H)], 'socket of the beacon', 'two screws')
    add('lift_lamp', 'cabinet', lambda: K.lamp(600), [c(0, 230, H)], 'cabin lamp', 'two screws'); add('lift_lamp_lens', 'led', lambda: K.lamp_lens(600), [c(0, 230, H)], 'lens of the cabin lamp: a light source', 'clips')
    sh = [c(sx*hw, 0, z, 0, 0, 0 if sx > 0 else 180) for sx in (1, -1) for z in (64, H-64)]
    add('lift_shoe', 'plastic_black', lambda: one(cube(-1.4, 14, -44, 44, -60, 60)+cube(13, 76, -16, 16, -60, 60)-K.cyl(10, 200, -100, 60, 0)-cube(60, 90, -4.5, 4.5, -70, 70)), sh, 'guide shoe on the guide wire, open at the outer side: it passes the holders of the wire', 'M10 through the frame of the cabin'); b.bolts('lift_shoe_bolt', 10, 76, [l*L_(14, y, -40 if i % 2 == 0 else 40, 0, 90, 0) for i, l in enumerate(sh) for y in (-30, 30)], 'guide shoe on the frame of the cabin', nut=60.8)
    add('lift_load_plate', 'label_yellow', lambda: K.data_plate(260, 180).moved(FY), [c(-221, hd+19, 800)], 'plate: two persons, 240 kg, assumed', 'rivets'); add('lift_sign', 'label', lambda: K.label(170, 220).moved(FY), [c(221, hd+19, 840)], 'rules for using the lift', 'glue')
    add('lift_supply_box', 'cabinet', lambda: K.junction_box(180, 140, 90).moved(L_(0, 0, 0, 90, 0, 0)), [c(250, -hd+1, 1050)], 'socket of the supply cable', 'four screws'); add('lift_supply_cable', 'cable_black', lambda: K.cable([(250, -hd-50, 979), (250, -hd-50, 500), (330, -hd-58, -900), (390, -hd-50, -9000), (400, -hd-54, -20500)], 24), C, 'supply cable of the lift: hangs from the cabin into its bucket at the foot', 'strain relief')
    z0 = FLOOR0; rp = [(LX-40, LY), (LX-200, LY+50)]; gw = [(LX+s*(hw+60), LY) for s in (1, -1)]
    add('lift_rope', 'stainless', lambda: K.cyl(5, ZROPE-z0-150, 0), [L_(x, y, z0+150) for x, y in rp], 'lifting rope and safety rope D10', 'eye on the head beam'); add('lift_guide_wire', 'stainless', lambda: K.cyl(6, ZROPE-z0-200, 0), [L_(x, y, z0+200) for x, y in gw], 'guide wire D12', 'tensioned at the foot by a spring')
    add('lift_rope_weight', 'cast_iron_painted', lambda: comp([K.rev([(5.2, 40), (70, 40), (78, 54), (78, 240), (66, 260), (5.2, 260)]), K.rev([(5.2, 261), (12, 261), (12, 310), (5.2, 310)])]), [L_(x, y, z0) for x, y in rp], 'weight that keeps the rope straight', 'rope clamp')
    add('lift_wire_anchor', 'galvanised', lambda: comp([K.plate(200, 160, 12, 10), cube(-6, 6, -40, 40, 12, 90), K.rev([(0, 90), (10, 90), (10, 112), (26, 112), (26, 116), (0, 116)])]), [L_(x, y, z0) for x, y in gw], 'foot plate of the guide wire', 'four M10 into the floor beam'); add('lift_wire_spring', 'steel_bolt', lambda: comp([oct_ring(20, 2, 2.2+i*4.2, 6) for i in range(19)]), [L_(x, y, z0+116) for x, y in gw], 'spring that keeps the guide wire tight', 'nut'); add('lift_wire_end', 'galvanised', lambda: K.rev([(6.1, 196), (26, 196), (26, 201), (14, 201), (14, 260), (6.1, 270)]), [L_(x, y, z0) for x, y in gw], 'crimped end of the guide wire', 'spring')
    b.bolts('lift_anchor_bolt', 10, 25, [L_(x+p, y+q, z0+12) for x, y in gw for p in (-75, 75) for q in (-58, 58)], 'foot plate of the guide wire')
    zz = ZROPE; zf = 125000.+DZ; PX = (LX-855, LX+855); PY = (-2645., -1560.); FY_ = {-2645.: -2690., -1560.: -1560.}      # four posts on the floor at 125 m, which hangs from the yaw flange; the rear ones stand beside the axis of their beam, clear of a floor rod
    b.world('lift_head_beam', 'steel_yellow', [K.ibeam(1910, 180, 91, 5.3, 8).moved(L_(LX-955, LY+s*120, zz+100)) for s in (1, -1)], 'head beam: carries both ropes', 'M12 on the two cross beams')
    b.world('lift_head_yoke', 'steel_yellow', [K.ibeam(1250, 160, 82, 5, 7.4).moved(L_(x, -2730, zz-70.1, 0, 0, 90)) for x in PX], 'cross beam under the head beams', 'M12 on two posts')
    b.world('lift_head_post', 'steel_yellow', [one(K.box(3130, 60, 60, 5).moved(L_(x, y, zf+10)*VZ)+cube(x-75, x+75, *((y-84, y+34) if y < -2000 else (y-40, y+40)), zf+.1, zf+14)+cube(x-40, x+40, y-60, y+60, zz-162, zz-150.2)) for x in PX for y in PY], 'post of the head beam on the floor at 125 m: nothing hangs on the wall', 'four M12 to the floor beam')
    b.bolts('lift_head_bolt', 12, 35, [L_(x+e*25, LY+s*120+e*25, zz+18) for x in PX for s in (1, -1) for e in (1, -1)], 'head beam on its cross beam', nut=15.6)
    b.bolts('lift_yoke_bolt', 12, 35, [L_(x+e*24, y+e*46, zz-142.7) for x in PX for y in PY for e in (1, -1)], 'cross beam on its post', nut=19.4)
    b.bolts('lift_post_bolt', 12, 45, [L_(x+e*53, FY_[y]+q, zf+14) for x in PX for y in PY for e in (1, -1) for q in (-24, 24)], 'post of the head beam through the floor beam', nut=29.5); b.busy += [(x, FY_[y], zf, 105) for x in PX for y in PY]
    b.add('lift_head_step', 'aluminium', lambda: comp([one(cube(-300, 300, -260+i*260, -10+i*260, 380+i*380, 420+i*380)+[cube(*sorted((s*300, s*330)), -260+i*260, -10+i*260, 0, 420+i*380) for s in (1, -1)]) for i in range(3)]), [L_(700, 1080, zf)], 'step 1.2 m high, moved under the head beam to reach the eyes of the ropes', 'stands on the floor')
    ey = [L_(x, y, zz) for x, y in rp+gw]
    add('lift_rope_eye', 'galvanised', lambda: comp([cube(-60, 60, -165, 165, 190.2, 206), one(K.rev([(5.1, -90), (15, -90), (18, -10), (18, 0), (11, 4), (11, 190), (5.1, 190)])), K.nut(22).moved(L_(z=206)), K.cyl(10.9, 40, 206)]), ey, 'rope end with threaded eye on the head beam', 'nut M22 with split pin')
    # the guide wires are held at every floor, on the upstand of the opening
    arms, cl = [], []
    for z in [q for k, q in PLAT if k != 'entry' and q < 126000+DZ]:
        for (x, y), e in zip(gw, (0, 180)): cl.append(L_(x, y, z+50, 0, 0, e))
    add('lift_guide_arm', 'galvanised', lambda: one(K.tube(8.4, 6.05, 40, -20)+cube(7.5, 78, -2.5, 2.5, -16, 16)+cube(77, 84.9, -50, 50, -27, 27)), cl, 'holder of the guide wire on the upstand of the floor opening: thin enough for the slot of the guide shoe', 'two M10')
    b.bolts('lift_guide_arm_bolt', 10, 30, [l*L_(77, y, 0, 0, -90, 0) for l in cl for y in (-34, 34)], 'holder of the guide wire on the upstand', nut=14.1)
    # landing gates: on the side that looks to the axis
    G = [L_(LX, LY+505+45, z) for k, z in PLAT if z < 126000+DZ]; Y = 'steel_yellow'
    add('gate_post', Y, lambda: comp([K.box(2100, 60, 60, 4).moved(L_(z=12)*VZ), K.plate(120, 84, 12, 8).moved(L_(0, 11))]), [g*L_(s*640) for g in G for s in (1, -1)], 'post of the landing gate', 'four M10 to the floor beam'); b.bolts('gate_post_bolt', 10, 25, [g*L_(s*640+x, y, 12) for g in G for s in (1, -1) for x in (-46, 46) for y in (-17, 39)], 'post of the landing gate')
    add('gate_header', Y, lambda: K.box(1220, 60, 60, 4), [g*L_(-610, 0, 2080) for g in G], 'head bar of the landing gate', 'welded')
    add('gate_leaf', Y, lambda: comp([K.box(1000, 40, 40, 3).moved(L_(-500, 0, z)) for z in (20, 950, 1880)]+[K.box(1900, 40, 40, 3).moved(L_(x, 0, 0)*VZ) for x in (-521, 521)]), [g*L_(0, 0, 60) for g in G], 'frame of the gate leaf', 'two hinges')
    add('gate_mesh', 'galvanised', lambda: mesh_panel(1000, 884, 62, 5, 4).moved(L_(0, 2, 0, 90, 0, 0)), [g*L_(0, 0, 60+z) for g in G for z in (485, 1415)], 'mesh of the gate', 'clips')
    add('gate_hinge', 'galvanised', lambda: comp([K.hinge(90), cube(21.6, 40, -45, 45, -.5, 2.8), cube(-40, -21.6, -45, 45, -10.7, 2.8)]).moved(FY), [g*L_(-576, 31, z) for g in G for z in (350, 1650)], 'hinge of the gate', 'screws')
    add('gate_interlock', 'plastic_black', lambda: comp([K.plate(60, 150, 45, 8), K.plate(40, 60, 41, 6).moved(L_(55, 20, -10.7))]).moved(FY), [g*L_(585, 31, 1150) for g in G], 'interlock: the gate opens only when the cabin stands behind it', 'two screws on the post')
    add('gate_call_box', 'label_yellow', lambda: K.junction_box(110, 150, 80).moved(FY), [g*L_(640, 31, 1420) for g in G], 'call box with buttons', 'two screws on the post')
    add('gate_call_stop', 'plastic_red', lambda: K.rev([(0, 0), (9, 0), (9, 10), (18, 13), (18, 22), (0, 27)]).moved(FY), [g*L_(640, 111, 1455) for g in G], 'stop button of the landing', 'nut'); add('gate_call_button', 'plastic_black', lambda: K.rev([(0, 0), (11, 0), (11, 7), (0, 8)]).moved(FY), [g*L_(640+x, 111, 1395) for g in G for x in (-20, 20)], 'call buttons', 'nut')
    add('gate_sign', 'label_yellow', lambda: K.label(200, 200).moved(FY), [g*L_(-200, 3, 1480) for g in G], 'warning: suspended load', 'cable ties'); add('gate_conduit', 'plastic_black', lambda: K.pipe([(640, 45, 1340), (640, 45, 14)], 20), G, 'conduit of the call box', 'clips on the post')

# ================================================================ cables
CD = 62.; OFC = 409+K.clip_height(CD); XR = -1430.      # the 66 kV cable, one phase each: thickness, distance of its middle from the wall, place in the riser
ZW = 119150.+DZ; PHASE = (0, 120, 240); AUX = (0, 20, 40, 60)
def tw(z): zt = TOP-2300; return -95.*max(0, min(1, (zt-300-z)/(zt-300-123500-DZ)))    # untwisted but for a quarter turn between nacelle and slack loop: so the cables come down in the order in which they lie on the saddle
# the slack loop under the floor at 125 m, in a frame turned to the cable ladder (x outwards, y round): down from the bundle, round, up again and over a saddle to the wall. The nacelle may turn 2.75 turns each way (2.5 and a reserve, assumed):
# over the 21.8 m from the grips in the nacelle that draws the thin cables (r 420 here, r 395 at the guide under the bedplate) up by 1.4 m and the 66 kV cables (r 250) by 0.5 m; the bottom of the loop rises by half of it
RS, ZS, DROP = 670., 121300.+DZ, 1300.          # radius of the saddle under the cables, height of its axis, how far the loop hangs below it before its bend
def slack():
    """for each cable: kind, thickness, r and angle in the bundle, y on the saddle, y in the frame at the wall"""
    p = K.saddle_pitch(CD); return [('power', CD, 250., a, y, y) for a, y in ((0, p), (120, 0.), (240, -p))]+[('aux', 45., 420., a, 185.+62*i, (i-1.5)*62) for i, a in enumerate(AUX)]
def loop_wire(kind, d, r, a, y, yw):
    zt = TOP-2300; Z = [zt-i*1250 for i in range(16)]; ca, sa = cos(rad(A_CAB)), sin(rad(A_CAB)); g = lambda x, y_, z: Vector(x*ca-y_*sa, x*sa+y_*ca, z); q = [Vector(r*cos(rad(a+tw(z))), r*sin(rad(a+tw(z))), z) for z in Z]
    m = q[-1]; x0 = m.X*ca+m.Y*sa; y0 = m.Y*ca-m.X*sa; Rc = RS+d/2; xc = rin(ZS)-OFC-(RS+CD/2); xu = xc-Rc; zb = ZS-DROP; R = min(700., (xu-x0)/2-.5); h = .5**.5
    e = list(K._path([tuple(v) for v in [q[0], q[0]-Vector(0, 0, 500)]+q[1:]+[g(x0, y0, 122700.+DZ), g(x0, y, 121100.+DZ), g(x0, y, zb)]], 1600).order_edges()); arc3 = lambda *p: Edge.make_three_point_arc(*[g(x, y, z) for x, z in p])
    e += [arc3((x0, zb), (x0+R*(1-h), zb-R*h), (x0+R, zb-R)), Edge.make_line(g(x0+R, y, zb-R), g(xu-R, y, zb-R)), arc3((xu-R, zb-R), (xu-R*(1-h), zb-R*h), (xu, zb)), Edge.make_line(g(xu, y, zb), g(xu, y, ZS)), arc3((xu, ZS), (xc, ZS+Rc), (xc+Rc, ZS))]
    end, ze, off, lead, bd = (A_CAB, ZW, OFC, 600, 1600) if kind == 'power' else (A_AUX, 117100.+DZ, 352, 1100, 700); E = wallpt(end, ze, off, yw); u = (wallpt(end, ze-500, off, yw)-E).normalized()
    return Wire(e+list(K._path([tuple(v) for v in (g(xc+Rc, y, ZS), g(xc+Rc, y, ZS-350), E-u*lead, E)], bd).order_edges()))
def wallpt(a, z, off, y=0.): p = (wl(a, z, off)*L_(y=y)).position; return Vector(p.X, p.Y, p.Z)
def over_floor(q):
    """starts of the lengths of a rack or duct: where a length bridges a joint of the tower and would start below the floor under that joint, it starts 210 above the floor"""
    o = list(q)
    for j in JOINTS[1:]:
        if TZ[j] >= q[-1]: continue
        i = max(k for k, a in enumerate(o) if a <= TZ[j]); f = max(z for _, z in PLAT if z < TZ[j])
        if o[i] < f+60: o[i] = f+210.
    return o
def cables(b):
    zt = TOP-2300; pitch = K.saddle_pitch(CD); add = b.add; SL = slack(); ys = {a: yw for k, d, r, a, y, yw in SL if k == 'power'}
    b.world('export_cable_loop', 'cable_black', [K._sweep(loop_wire(*q), q[1]) for q in SL if q[0] == 'power'], '66 kV cable, one a phase, flexible, rubber insulated: hangs free from the nacelle and twists as it yaws, then a slack loop that gives when the twist draws it up', 'grips in the nacelle, saddle under the floor at 125 m')
    b.world('aux_cable_loop', 'cable_grey', [K._sweep(loop_wire(*q), q[1]) for q in SL if q[0] == 'aux'], 'control, fibre and 400 V cables beside the thick ones, with a slack loop of their own', 'grips in the nacelle, saddle under the floor at 125 m')
    zs = [ZW]+[TZ[j] for j in (7, 6, 5, 4, 3, 2)]+[27600.]; run = []
    for a in PHASE:
        yy = -ys[a]*243./pitch; x = XR; run.append(K._sweep(K._path([tuple(wallpt(A_CAB, z, OFC, ys[a])) for z in zs]+[(x, yy, 22300.), (x, yy, 15000.)], 1400), CD))
    b.world('export_cable', 'cable_black', run, '66 kV cable along the wall, XLPE insulated, three single cores', 'clamps every 1.5 m')
    zc = []; z = 28400.
    while z < ZW-300:
        ok = all(abs(z-TZ[j]) > 330 for j in JOINTS); zc += [z] if ok else []; z += 1500 if ok else 350
    CL = [wn(A_CAB, z, 409) for z in zc]; CC = [l*L_(z=OFC-409+.1) for l in CL]
    add('export_clamp', 'plastic_black', lambda: comp(K.saddle(CD, 3).solids()[:2]), CC, 'three-way cable clamp, two halves', 'two M12'); add('export_clamp_strap', 'stainless', lambda: comp(K.saddle(CD, 3).solids()[2:]), CC, 'pressure plate and bolts of the cable clamp', 'thread in the rack')
    rk = []; z = 27700.
    while z < ZW-200: rk.append(z); z += 2950
    rk = over_floor(rk); LR = {a: e-a-10 for a, e in zip(rk, rk[1:]+[z])}; RK = {a: seg(A_CAB, a, a+LR[a], 409)*VZ for a in rk}
    add('cable_rack_rung', 'galvanised', lambda: K.box(443.8, 40, 22, 2.5).moved(L_(0, -221.9, 0, 0, 0, 90)), [l*L_(0, 0, -11.2) for l in CL]+[wn(A_CAB, z+750, 409)*L_(0, 0, -11.2) for z in zc if z+750 < ZW and all(abs(z+750-q) > 200 for _, q in PLAT) and all(abs(z+750-TZ[j]) > 330 for j in JOINTS)], 'rung of the cable ladder', 'welded')
    bk = [(z, dz) for z in rk for d0 in (250, LR[z]-640) for dz in [next((x for x in (d0, d0+(350 if d0 < 999 else -350)) if all(not -160 < z+x-q < 170 for _, q in PLAT) and all(abs(z+x-q) > 80 for q in TZ)), None)] if dz and all(abs(z+dz-TZ[j]) > 420 for j in JOINTS)]; BR = [wn(A_CAB, z+dz) for z, dz in bk]
    b.world('cable_rack_rail', 'galvanised', [one(K.channel(LR[a]-10, 60, 40, 4)-[K.rod((x+e*15, -5, 0), (x+e*15, 9, 0), 6.5) for q, x_ in bk if q == a for x in (x_,) for e in (1, -1)]).moved(RK[a]*L_(0, s*262, -30, 180 if s > 0 else 0, 0, 0)) for a in rk for s in (1, -1)], 'side rail of the cable ladder; its joints lie just above a floor, so that the length over a flange joint of the tower can come in last', 'hangs from the ring flanges')
    rb = [RK[z]*L_(dz, e*270.1, -30, -90*e, 0, 0) for z, dz in bk for e in (1, -1)]; rack_foot = one(cube(-50, 50, -90, 90, 10.1, 18)+cube(-40, 40, -60, 60, 17, 21)+cube(-50, 50, -270, 270, 20, 28)+[cube(-45, 45, *sorted((s*262.5, s*270)), 20, 404) for s in (1, -1)]); b.world('cable_rack_bracket', 'galvanised', [one(rack_foot.moved(l)-[K.rod(tuple((q*L_(x, 0, 6)).position), tuple((q*L_(x, 0, -14)).position), 6.5) for q in rb[2*i:2*i+2] for x in (-15, 15)]) for i, l in enumerate(BR)], 'bracket that keeps the cable ladder off the wall; its holes are drilled to the ladder', 'four magnets; the ladder itself hangs from the flanges'); b.magnet([l*L_(x, y) for l in BR for x in (-26, 26) for y in (-64, 64)])
    sj = [seg(A_CAB, a-300, a+300, 409)*VZ*L_(300-5) for a in rk[1:]]; add('cable_rack_splice', 'galvanised', lambda: comp([cube(-110, 110, *sorted((s*262.1, s*267.1)), -48, -12) for s in (1, -1)]), sj, 'plate that joins two lengths of the cable ladder', 'M10'); b.bolts('cable_rack_splice_bolt', 10, 25, [l*L_(x, s*267.2, -30, -90*s, 0, 0) for l in sj for s in (1, -1) for x in (-80, -35, 35, 80)], 'splice of the cable ladder', nut=9.3)
    rh_, rb_ = [], []; W_ = lv(A_CAB, 0, 0)
    for j in JOINTS[1:]:
        z = TZ[j]; f = FD[JOINTS.index(j)]; o = next(a for a in rk if a <= z < a+LR[a]); rx = rout_at(seg(A_CAB, o, o+LR[o], 409), z+80)
        for s_ in (1, -1):
            am = math.degrees(math.asin(312/f['ri']))*s_; rh_.append(one(b.bore(j, A_CAB+am, 47)+cube(rx-2, f['ri']-9, *sorted((s_*262.2, s_*270.2)), z+24, z+f['h']-20).moved(W_))); rb_ += [W_*L_(rx+30, s_*270.3, q, -90*s_, 0, 0) for q in (z+52, z+104)]
    b.world('cable_rack_hanger', 'galvanised', rh_, 'bracket on the bore of the ring flange that carries the cable ladder', 'M16 tapped into the flange'); b.bolts('cable_rack_hanger_bolt', 12, 30, rb_, 'cable ladder in its hanger', nut=12.4)
    b.bolts('cable_rack_bolt', 12, 25, [l*L_(x) for l in rb for x in (-15, 15)], 'cable ladder on its bracket', nut=12.3)
    # auxiliary tray, 300 mm, cables on the side that looks inwards
    tz = []; z = 21100.
    while z < 115700.+DZ: tz.append(z); z += 3000
    ZA = z                       # the loop meets the cables of the tray where the tray ends
    AT = [seg(A_AUX, a, a+3000, 380)*VZ for a in tz]
    add('aux_tray', 'galvanised', lambda: K.tray(2990, 300), [l*L_(0, 0, -15) for l in AT], 'cable tray for control, fibre and low voltage', 'brackets every 1.8 m')
    def auxset(v): return comp([K.cable([(0, y, 24), (700, y+7*sin(v+i), 29), (1500, y-6*cos(2*v+i), 24), (2300, y+6*sin(3*v+i), 29), (3000, y, 24)], d) for i, (y, d) in enumerate([(-93, 45), (-31, 45), (31, 45), (93, 45)])])
    AC = [l*L_(z=4) for l in AT]
    for v in range(3): add(f'aux_cable_{v}', 'cable_grey', lambda v=v: auxset(v), AC[v::3], 'four auxiliary cables on the tray', 'cable ties')
    add('fibre_cable', 'plastic_red', lambda: K.cable([(0, -127, 8), (800, -123, 10), (1500, -129, 8), (2200, -122, 10), (3000, -127, 8)], 14), AC, 'fibre cable', 'cable ties', col=(.9, .35, .02)); add('earth_cable', 'cable_yellow_green', lambda: K.cable([(0, 131, 12), (900, 128, 12), (1600, 132, 12), (2300, 128, 12), (3000, 131, 12)], 22), AC, 'earth cable 95 mm2', 'cable ties')
    add('cable_tie', 'plastic_black', lambda: comp([K._ext(K._face(K._poly([(0, -146, -1), (0, 146, -1), (0, 146, 55), (0, -146, 55)]), K._poly([(0, -144, .5), (0, 144, .5), (0, 144, 53.5), (0, -144, 53.5)])), (7, 0, 0)), cube(-2, 9, -66, -52, 55, 62), cube(1, 6, -52, -20, 56, 58)]), [l*L_(x) for l in AC for x in (330, 880, 1420, 2010, 2570)], 'cable tie, tail left long', 'itself')
    AB = [wn(A_AUX, z+x) for z in tz for x in (500, 2300) if all(abs(z+x-TZ[j]) > 420 for j in JOINTS)]
    add('aux_tray_bracket', 'galvanised', lambda: one(cube(-20, 20, -170, 170, 359, 364)+[cube(-20, 20, *sorted((s*145, s*150)), 17, 360) for s in (1, -1)]+cube(-23, 23, -90, 90, 10.1, 17)+cube(-20, 20, -150, 150, 16, 21)), AB, 'bracket that keeps the cable tray off the wall', 'two magnets; the tray itself hangs from the flanges'); b.magnet([l*L_(0, s*64) for l in AB for s in (1, -1)])
    th, tb_ = [], []; W_ = lv(A_AUX, 0, 0)
    for j in JOINTS[1:]:
        z = TZ[j]; f = FD[JOINTS.index(j)]; o = next(a for a in tz if a <= z < a+3000); rx = rout_at(seg(A_AUX, o, o+3000, 380), z+80)      # the inner side of the wall of the tray stands at rx-45 .. rx+15
        for s_ in (1, -1):
            am = math.degrees(math.asin(204/f['ri']))*s_; th.append(one(b.bore(j, A_AUX+am, 47)+cube(rx-44, f['ri']-9, *sorted((s_*151.7, s_*159.7)), z+24, z+f['h']-20).moved(W_))); tb_ += [W_*L_(rx-20, s_*150, q, 90*s_, 0, 0) for q in (z+52, z+104)]
    b.world('aux_tray_hanger', 'galvanised', th, 'bracket on the bore of the ring flange that carries the cable tray', 'M16 tapped into the flange'); b.add('aux_tray_bolt', 'zinc_flake', lambda: K.bolt(8, 22, 'button'), tb_, 'bolt: cable tray in its hanger', 'torque, assumed'); b.add('aux_tray_bolt_nut', 'zinc_flake', lambda: K.nut(8), [l*L_(0, 0, -9.8, 180) for l in tb_], 'nut: cable tray in its hanger', 'torque, assumed')
    # the loop: spreaders, baskets, saddle. No stocking at the yaw deck: that deck stands still, and a hold there would put the whole twist into the three metres above it
    SP = [zt-900-1700*i for i in range(11)]; ZL = 123250.+DZ; SPX = SP+[ZL]
    ho = unary_union([Point(0, 0).buffer(110, 8)]+[Point(250*cos(rad(a)), 250*sin(rad(a))).buffer(CD/2+1, 8) for a in PHASE]+[Point(420*cos(rad(a)), 420*sin(rad(a))).buffer(29, 6) for a in AUX]); disc = Point(0, 0).buffer(490, 12).difference(ho)
    for h in (0, 1): add(f'loop_spreader_{h}', 'plastic_grey', lambda h=h: comp(poly(disc.intersection(sbox(-600, .6, 600, 600) if h else sbox(-600, -600, 600, -.6)), 24, -12)), [L_(0, 0, z, 0, 0, tw(z)) for z in SP], 'half of a spreader: keeps the cables of the loop apart', 'joint plates and lashings')
    add('loop_spreader_plate', 'stainless', lambda: K.plate(80, 70, 6, 8), [L_(0, 0, z, 0, 0, tw(z))*L_(x, 0, h) for z in SPX for x in (-400, 152) for h in (12, -18)], 'plate that joins the halves of the spreader', 'M10')
    b.bolts('loop_spreader_bolt', 10, 46, [L_(0, 0, z, 0, 0, tw(z))*L_(q+x, y, 18) for z in SPX for q in (-400, 152) for x in (-26, 26) for y in (-20, 20)], 'spreader', 'stainless', nut=36)
    GA_ = [45+90*k for k in range(4)]; ear = unary_union([disc]+[rect(508*cos(rad(a)), 508*sin(rad(a)), 80, 64, a) for a in GA_]).difference(unary_union([Point(515*cos(rad(a)), 515*sin(rad(a))).buffer(22.4, 12) for a in GA_]))
    for h in (0, 1): add(f'loop_spreader_last_{h}', 'plastic_grey', lambda h=h: comp(poly(ear.intersection(sbox(-600, .6, 600, 600) if h else sbox(-600, -600, 600, -.6)), 24, -12)), [L_(0, 0, ZL, 0, 0, tw(ZL))], 'half of the last spreader: slides up and down on four tubes and cannot turn, so the twist ends here', 'joint plates; four tubes through its ears')
    add('loop_guide', 'steel_yellow', lambda: comp([K.tube(21.2, 18.2, 2569.9, 122400.+DZ).moved(L_(515*cos(rad(a+tw(0))), 515*sin(rad(a+tw(0))))) for a in GA_]+[K.tube(545, 536.3, 40, 122400.+DZ)]), None, 'four tubes and a ring under the floor at 125 m: guide of the last spreader', 'welded to the frame of the opening')
    SF = L_(0, 0, ZS, 0, 0, A_CAB)*L_(rin(ZS)-OFC-(RS+CD/2)); arc_ = lambda r, k: (r*cos(math.pi*k/60), r*sin(math.pi*k/60)); half = lambda r0, r1, y0, y1: prismy([arc_(r1, k) for k in range(61)]+[arc_(r0, k) for k in range(60, -1, -1)], y0, y1); RP = [(340, 429), (340, -147), (-300, 429), (-300, -147)]
    def saddle():
        q = half(RS-15, RS-.2, -120, 402)+half(560, 732, -126, -114)+half(560, 732, 396, 408)
        for x, y in RP: q = q+(cube(x-32, x+32, *((-171, -120) if y < 0 else (402, 453)), 500, 512)-K.cyl(8.6, 40, 490, x, y))
        return one(q)
    add('loop_saddle', 'galvanised', saddle, [SF], 'saddle: here the slack loop comes up and goes over to the wall, never tighter than 640 mm', 'four rods from the floor beams')
    BA = [SF*L_(0, 0, 0, 0, -t, 0) for t in (45, 90, 135)]                 # x runs outwards from the axis of the saddle
    add('loop_saddle_bar', 'galvanised', lambda: one(cube(732.1, 742, -136, 418, -25, 25)+cube(690, 742, -136, -126.1, -25, 25)+cube(690, 742, 408.1, 418, -25, 25)), BA, 'bar that holds the cables down on the saddle', 'one M10 at each end')
    add('loop_saddle_pad', 'rubber', lambda: cube(715.1, 732, 155, 395, -25, 25), BA, 'rubber between the bar and the thin cables', 'pressed by the bar')
    b.bolts('loop_saddle_bolt', 10, 21, [l*L_(706, -136, 0, 90, 0, 0) for l in BA]+[l*L_(706, 418, 0, -90, 0, 0) for l in BA], 'bar on the saddle, thread in its side plate')
    pr = [(SF*L_(x, y)).position for x, y in RP]; aside = [13. if any(abs(p.Y-y) < 30 for y in (-1536, -667)) else 0. for p in pr]; ZF = 124839.5+DZ; LR = ZF+60+36-(ZS+466)
    add('loop_saddle_rod', 'galvanised', lambda: K.stud(16, LR), [L_(p.X, p.Y, ZS+466) for p in pr], 'rod M16 that carries the saddle', 'nuts at both ends')
    add('loop_saddle_nut', 'zinc_flake', lambda: K.nut(16), [L_(p.X, p.Y, z, t) for p in pr for z, t in ((ZS+499.9, 180), (ZS+512.1, 0), (ZF+60.1, 0), (ZF+73.2, 0))], 'nuts of the rod', 'lock nut')
    for i, p in enumerate(pr): add(f'loop_saddle_beam_{i}', 'galvanised', lambda p=p, u=aside[i]: one(K.box(904.6, 60, 60, 5).moved(L_(u, -1557.3, 30, 0, 0, 90))-K.cyl(8.8, 90, -10, 0, p.Y)), [L_(p.X, 0, ZF)], 'short beam that lies on the lower flanges of two floor beams and carries one rod of the saddle', 'one M12 at each end')
    b.bolts('loop_saddle_beam_bolt', 12, 84, [L_(p.X+u*(2 if abs(p.Y-y) < 30 else 1), y, ZF+60.1) for p, u in zip(pr, aside) for y in (-1536, -667)], 'short beam on the floor beam', nut=67.8)
    for q, (zz, H, st_) in enumerate(((TOP-2260, 900, 18), (125000.+DZ, 1100, 15))):
        add(f'loop_basket_{q}', 'steel_yellow', lambda H=H, st_=st_: comp([oct_ring(548, 15, z, 10) for z in (100, H*.5, H)]+[K.rod((533, 0, 60), (533, 0, H), 8).moved(L_(c=a)) for a in range(0, 360, st_)]), [L_(z=zz)], 'guide basket round the cable loop: no hand gets near the moving cables', 'welded to the frame of the opening')
    # light guide ring half way between the two floors: without it the bundle swings in the beat of the blades (0.27 Hz, by hand)
    ZG = 133500.+DZ; zu_, zl_ = TOP-2260., 125000.+DZ; WA = [L_(590*cos(rad(a)), 590*sin(rad(a))) for a in GA_]
    add('loop_guide_ring', 'steel_yellow', lambda: one(comp([oct_ring(554, 12, 0, 12)]).solids()[0]+[cube(556, 604, -14, 14, -10, 10).moved(L_(c=a)) for a in GA_]-[K.cyl(4.05, 60, -30, 590*cos(rad(a)), 590*sin(rad(a))) for a in GA_]), [L_(z=ZG)], 'light guide ring round the hanging cables, half way between two floors', 'four tensioned wires')
    add('loop_guide_wire', 'stainless', lambda: K.cyl(4, zu_-zl_, zl_), WA, 'tensioned wire from the floor at 125 m to the yaw deck', 'pressed into a threaded end above and below'); add('loop_guide_stop', 'stainless', lambda: K.tube(9, 4.05, 14), [l*L_(z=ZG+h) for l in WA for h in (10.2, -24.2)], 'sleeve pressed on the wire above and below the ring', 'pressed on')
    add('loop_guide_end', 'stainless', lambda: K.tube(8, 4.05, 130, -65), [l*L_(z=z) for l in WA for z in (zu_-4, zl_-4)], 'threaded end of the guide wire', 'two nuts on the floor plate'); add('loop_guide_nut', 'stainless', lambda: K.nut(16), [l*L_(0, 0, z, t) for l in WA for q in (zu_, zl_) for z, t in ((q+.1, 0), (q-8.1, 180))], 'nut of the guide wire: sets its tension', 'lock paint')
    # the bridge from the wall to the riser at the foot
    p = wallpt(A_CAB, 27500., 396); q = Vector(-1484, 0, 22600.); d = q-p; L = d.length; u = d.normalized(); v = Vector(cos(rad(25)), sin(rad(25)), .55); v = v-u*v.dot(u); T = Plane(origin=p, x_dir=u, z_dir=v).location
    b.raw('cable_bridge', 'galvanised', lambda: comp([K.channel(L, 100, 50, 6).moved(T*L_(0, s*360, -73, 0 if s < 0 else 180, 0, 0)) for s in (1, -1)]+[K.box(708, 40, 30, 3).moved(T*L_(x, -354, -43, 0, 0, 90)) for x in [200+i*600 for i in range(int((L-300)//600)+1)]]), None, 'inclined cable ladder from the wall to the riser', 'struts')
    # two posts on the floor above the door carry the bridge; its upper end only leans towards the wall
    up_, ub_ = [], []; A0 = p
    for yb in (-650., -1560.):
        f = (A0.Y-yb)/(A0.Y-q.Y); Q_ = T*L_(L*f, 0, -153.2); c = Q_.position; hd_ = one(cube(-30, 30, -400, 400, -36, 24)+[cube(-30, 30, *sorted((e*300, e*400)), 23, 30) for e in (1, -1)]).moved(Q_); big = cube(-3000, 3000, -3000, 3000, -31, 3000).moved(Q_)
        up_.append(one(one(K.box(c.Z-20600-8+200, 80, 80, 5).moved(L_(c.X, yb, 20608)*VZ)-big)+one(hd_-cube(-25, 25, -500, 500, -31, 19).moved(Q_))+cube(c.X-90, c.X+90, yb-54, yb+54, 20600.1, 20614))); ub_ += [T*L_(L*f, s_*335, -116.9) for s_ in (1, -1)]
        b.post_bolts += [L_(c.X+e*66, yb+v, 20614) for e in (1, -1) for v in (-30, 30)]; b.busy.append((c.X, yb, 20600., 115))
    b.world('cable_bridge_post', 'galvanised', up_, 'post under the cable bridge, on the floor above the door', 'four M16 to the floor beam'); b.bolts('cable_bridge_bolt', 12, 90, ub_, 'cable bridge on its post', nut=72.5); b.bolts('cable_bridge_foot_bolt', 16, 50, b.post_bolts, 'post of the cable bridge through the floor beam', nut=31.4)
    add('cable_riser_post', 'galvanised', lambda: comp([K.box(4000, 80, 80, 5).moved(L_(z=12)*VZ), K.plate(180, 180, 12, 10)]), [L_(XR-K.clip_height(CD)-100.3, s*515, FLOOR0) for s in (1, -1)], 'post of the cable riser', 'four M12 to the floor beams')
    add('cable_riser_post_upper', 'galvanised', lambda: comp([K.box(1900, 80, 80, 5).moved(L_(z=12)*VZ), K.plate(180, 180, 12, 10)]), [L_(-1600, s*515, 20600.) for s in (1, -1)], 'post of the cable riser, upper floor', 'four M12 to the floor beams')
    RZ = [FLOOR0+500+700*i for i in range(6)]
    add('cable_riser_bar', 'galvanised', lambda: K.box(1100, 60, 50, 4).moved(L_(0, -550, 0, 0, 0, 90)), [L_(XR-K.clip_height(CD)-30.1, 0, z) for z in RZ], 'cross bar of the cable riser', 'M10'); add('cable_riser_clamp', 'plastic_black', lambda: comp(K.saddle(CD, 1).solids()[:2]).moved(L_(0, 0, 0, 0, 90, 0)), [L_(XR, y, z) for z in RZ for y in (-243, 0, 243)], 'cable clamp on the riser', 'two M10')
    add('cable_riser_strap', 'stainless', lambda: comp(K.saddle(CD, 1).solids()[2:]).moved(L_(0, 0, 0, 0, 90, 0)), [L_(XR, y, z) for z in RZ for y in (-243, 0, 243)], 'pressure plate and bolts of the riser clamp', 'thread in the bar')
    seal = rect(-1400, 0, 296, 796).difference(unary_union([Point(XR, y).buffer(CD/2+.5, 12) for y in (-243, 0, 243)]))
    for h in (0, 1): add(f'cable_fire_seal_{h}', 'rubber', lambda h=h: comp(poly(seal.intersection(sbox(XR+.5, -900, 0, 900) if h else sbox(-3000, -900, XR-.5, 900)), 60, -50)), [L_(z=z) for z in (FLOOR0, 20600.)], 'fire seal round the cables in the floor, two halves', 'frame', col=(.45, .10, .05))

# ================================================================ lamps, sockets, signs
def wall_pipe(b, nm, mat, ang, y, d, z0, z1, what):
    """pipe on clips with magnets up the wall; at every ring flange it steps inwards and is clamped to the bore: there it hangs"""
    Hc = K.clip_height(d); H = Hc+10.1; LP = 3000.; g = 390.; ge = 85.; hops = [(TZ[j], f) for j, f in zip(JOINTS, FD) if z0 < TZ[j] < z1]; full, rest, hop, clips = [], [], [], []; z = z0
    for zf, f in hops+[(None, None)]:
        e = zf-g if zf else z1
        for k in [q for q in [DOOR[0]-58, DOOR[0]+2]+TZ if z+60 < q < e-60 and abs(q-z) > 60]+[e]:          # and where the wall changes its slope
            while z+LP <= k: full.append((z, z+LP)); z += LP
            if k-z > 60: rest.append((z, k))
            z = k
        if zf: hop.append((zf, f)); z = zf+g
    T = lambda a, e, y=0: seg(ang, a, e, H)*VZ*L_(y=y)
    b.add(nm, mat, lambda: K.pipe([(0, 0, 0), (900, 4, 2), (1500, -3, 0), (2300, 3, 2), (LP, 0, 0)], d), [T(*q, w) for q in full for w in y], what, 'clips every 750 mm')
    for i, (a, e) in enumerate(rest): b.add(f'{nm}_piece_{i}', mat, lambda a=a, e=e: K.pipe([(0, 0, 0), (e-a, 0, 0)], d), [T(a, e, w) for w in y], what+', short length', 'clips')
    BO = lambda zf, f, z, w: lv(ang, f['ri'], z)*VZ*L_(0, w, Hc+math.hypot(f['ri'], w)-f['ri'])
    def step(zf, f):
        I = T(zf-g, zf+g).inverse(); A, B = [(I*BO(zf, f, zf+e*(g-ge), 0)).position for e in (-1, 1)]; return K.pipe([(0, 0, 0), (ge, 0, 0), tuple(A), tuple(B), (2*g-ge, 0, 0), (2*g, 0, 0)], d, min(2.2*d, 48.))
    for i, (zf, f) in enumerate(hop): b.add(f'{nm}_step_{i}', mat, lambda zf=zf, f=f: step(zf, f), [T(zf-g, zf+g, w) for w in y], what+': step over the ring flange', 'clamped to the bore of the flange')
    cl = [T(a, e)*L_(x) for a, e in full for x in (370, 1120, 1870, 2620)]+[T(a, e)*L_((e-a)*q) for a, e in rest for q in ((.25, .75) if e-a > 700 else (.5,))]
    b.add(nm+'_clip', 'galvanised', lambda: K.p_clip(d), [l*L_(y=w, c=180 if w == 0 else 0) for l in cl for w in y]+[BO(zf, f, zf+e*90, w)*L_(c=180 if w == 0 else 0) for zf, f in hop for e in (1, -1) for w in y], 'pipe clip; its bolt goes into a magnet on the wall, at the flanges into the bore', 'one bolt')
    B_ = K._bs(d); yb_ = d/2+.05+max(1.6, .035*d)+1.4*B_; b.add(nm+'_magnet', 'steel_painted', lambda: one(K.cyl(13, 9.8, .2)-K.cyl(B_/2+.1, 20, -5)), [l*L_(0, w+(-1 if w == 0 else 1)*yb_, -H) for l in cl for w in y], 'pot magnet under a pipe clip', 'its own pull; the pipe hangs from the flanges if one lets go')
    b.add(nm+'_sleeve', mat, lambda: K.tube(d/2+3, d/2+.1, 60).moved(K.X).moved(L_(-30)), [T(a, e, w) for a, e in full[1:] if all(abs(a-zf-g) > 1 for zf, f in hop) for w in y], 'sleeve of the pipe joint', 'glue')
    half = lambda: comp([one(K.tube(d/2+4, d/2+.6, 70).moved(K.X).moved(L_(-35))-cube(-50, 50, -60, 60, *sorted((-s*.4, -s*60)))) for s in (1, -1)]); b.add(nm+'_split_sleeve', mat, half, [T(zf-g, zf+g, w)*L_(x) for zf, f in hop for w in y for x in (0, 2*g)], 'sleeve in two halves: closes the joint after the tower sections stand on each other', 'two clips')
def lights(b):
    add = b.add; L = []; z = 19150.; near = lambda z: [z-q for _, q in PLAT]
    while z < TOP-3500:
        if all(abs(z-TZ[j]) > 1000 and abs(z-1100-TZ[j]) > 460 for j in JOINTS) and all(abs(z-q) > 500 for q in TZ) and all(abs(abs(z-q)-350) > 72 for q, _ in SEAMS) and all(not -900 < x < 1350 and not 1640 < x < 2050 and not 2060 < x < 2440 for x in near(z)): L.append(z); z += 6000
        else: z += 300
    T = [wn(A_LAMP, z) for z in L]
    # the rail that carries the lamps: lies on magnets, is bolted to the kick plate of every floor and stops short of the ring flanges; boxes beside it are tied to it with a thin wire
    rail = lambda L: K._ext(K._face(K._poly([(0, y, z) for y, z in [(-18, 10.2), (-15, 10.2), (-15, 27), (15, 27), (15, 10.2), (18, 10.2), (18, 30), (-18, 30)]])), (L, 0, 0)); RS_, SP_, rb = [], [], []
    ed = [(16900., TZ[2]-420)]+[(TZ[j]+320, TZ[k]-420) for j, k in ((2, 4), (4, 7))]+[(TZ[7]+320, TOP-900)]
    for a, e in ed:
        k = [a]+[q for q in [DOOR[0]]+TZ if a+80 < q < e-80]+[e]
        for p, q in zip(k, k[1:]):
            n = math.ceil((q-p)/4400); RS_ += [(p+(q-p)*i/n, p+(q-p)*(i+1)/n) for i in range(n)]
    lamps = [z+x for z in L for x in (-350, 350)]
    for i, ((p, u), (u_, q)) in enumerate(zip(RS_, RS_[1:])):      # no joint of the rail behind the foot of a lamp
        if abs(u-u_) < 1 and any(abs(u-w) < 125 for w in lamps): v = next(u+d for n in range(1, 30) for d in (20*n, -20*n) if all(abs(u+d-w) > 125 for w in lamps)); RS_[i] = (RS_[i][0], v); RS_[i+1] = (v, q)
    fz = [q+60 for _, q in PLAT]
    b.world('lamp_rail', 'galvanised', [rail(math.dist((rin(p), p), (rin(q-1e-3), q))-3).moved(seg(A_LAMP, p, q)*VZ*L_(1.5)) for p, q in RS_], 'rail 36 x 20 up the wall: carries lamps, boxes and sockets', 'M8 to the kick plate of every floor; magnets keep it on the wall')
    SPL = [wn(A_LAMP, p) for (p, q), (u, v) in zip(RS_, RS_[1:]) if abs(q-u) < 1 for p in (u,)]; add('lamp_rail_splice', 'galvanised', lambda: cube(-90, 90, -12, 12, 30.3, 34.3), SPL, 'plate that joins two lengths of the rail', 'four M6'); b.bolts('lamp_rail_splice_bolt', 6, 18, [l*L_(x, 0, 34.3) for l in SPL for x in (-70, -35, 35, 70)], 'splice of the lamp rail', nut=7.5)
    mz = [z for p, q in RS_ for z in ([p+300+(q-p-600)*i/2 for i in range(3)] if q-p > 1500 else [(p+q)/2])]; b.magnet([wn(A_LAMP, next(z+d for d in (0, 90, -90, 160, -160) if all(abs(z+d-w) > 45 for w in lamps+fz+[p for p, _ in RS_]))) for z in mz])
    for k, q in PLAT: b.kick(A_LAMP, q+60, 30.)
    b.bolts('lamp_bracket_bolt', 8, 18, [l*L_(x, 0, 35.3) for l in T for x in (-350, 350)], 'bracket of the lamp on the rail', nut=8.5)
    add('lamp_bracket', 'galvanised', lambda: comp([cube(-25, 25, -60, 60, 30.2, 35.2), cube(-25, 25, 14, 22, 35, 150), cube(-25, 25, -50, 50, 150, 155)]), [l*L_(x) for l in T for x in (-350, 350)], 'bracket of the lamp', 'M8 in the rail')
    add('tower_lamp', 'cabinet', lambda: K.lamp(1200), [l*L_(0, 0, 155, 180, 0, 0) for l in T], 'lamp, one every 6 m', 'two brackets'); add('tower_lamp_lens', 'led', lambda: K.lamp_lens(1200), [l*L_(0, 0, 155, 180, 0, 0) for l in T], 'lens of the lamp: a light source', 'clips')
    E = [b.onwall(A_LAMP-7, offring(z+900, 170), 260, 130) for z in L[::2]]
    add('emergency_light', 'plastic_grey', lambda: K.junction_box(260, 130, 60), E, 'emergency light with its own battery', 'two magnets, wire to the lamp rail'); add('emergency_light_lens', 'led_green', lambda: K.plate(200, 80, 14, 10).moved(L_(z=60.5)), E, 'green lens of the emergency light', 'clips')
    jb = [b.onwall(A_LAMP+5, z-1100, 160, 160, 60) for z in L]
    add('lamp_junction_box', 'plastic_grey', lambda: K.junction_box(160, 160, 80), jb, 'junction box of the lighting', 'two magnets, wire to the lamp rail')
    add('lamp_gland', 'plastic_black', lambda: K.gland(20).moved(L_(0, 0, 0, 0, 90, 0)), [l*L_(80, y, 40) for l in jb for y in (-40, 0, 40)]+[l*L_(-80, 0, 40, 0, 0, 180) for l in jb], 'cable gland', 'thread')
    add('lamp_lead', 'cable_black', lambda: K.cable([(105, -40, 40), (260, -40, 44), (330, -150, 90), (400, -250, 120), (500, -270, 127)], 14), jb, 'lead from the junction box to the lamp', 'glands')
    wall_pipe(b, 'lamp_conduit', 'cabinet', A_LAMP+10.4, (0, 62), 25, FLOOR0+200, TOP-3300, 'conduits of the lamps and of the sockets')
    wall_pipe(b, 'smoke_pipe', 'plastic_red', 342.8, (0,), 25, DOOR[0]+10, TOP-2500, 'suction pipe of the smoke detection, a hole every few metres'); wall_pipe(b, 'antenna_cable', 'cable_blue', 304.6, (0,), 22, DOOR[0]+10, TOP-2500, 'slotted antenna cable for the radios')
    S = [b.onwall(A_LAMP+3, q+(620 if k[:5] == 'joint' else 1150 if k != 'yaw' else 700), 180, 110) for k, q in PLAT]
    add('socket_box', 'plastic_grey', lambda: K.junction_box(180, 110, 85), S, 'socket box on every platform', 'two magnets, wire to the lamp rail')
    add('socket_blue', 'paint_blue', lambda: K.rev([(0, 0), (31, 0), (34, 6), (34, 40), (31, 44), (0, 44)]).moved(L_(z=85.2)), [l*L_(-45) for l in S], 'socket 230 V with lid', 'four screws'); add('socket_red', 'plastic_red', lambda: K.rev([(0, 0), (35, 0), (38, 6), (38, 52), (35, 56), (0, 56)]).moved(L_(z=85.2)), [l*L_(40) for l in S], 'socket 400 V with lid', 'four screws')
    add('phone_box', 'label_yellow', lambda: K.junction_box(220, 160, 110), [b.onwall(A_LAMP-9, q+(1700 if k[:5] == 'joint' else 1450 if k != 'yaw' else 800), 220, 160) for k, q in PLAT], 'telephone of the platform', 'two magnets, wire to the lamp rail')
    add('platform_sign', 'label', lambda: K.label(300, 220), [wn(a, q+(1700 if k != 'yaw' else 1200), 2) for k, q in PLAT for a in (A_LAMP-15, 172)], 'sign with the height of the platform', 'glue')
# ================================================================ boards for heavy gear, magnets, second holds
BOARDS = [('entry', 178.2, 200.4, 2020), ('entry', 204, 212, 720), ('entry', 220, 228, 1900), ('equipment', 297.6, 302.4, 1160), ('joint_2', 259.4, 264.6, 900), ('joint_3', 249, 255, 900), ('joint_3', 273, 284.6, 860), ('joint_3', 297, 303, 960)]
BO_ = 15.4                                  # the face of a board stands this far from the wall
def holds(b):
    bd = []
    for k, a0, a1, h in BOARDS:
        z = dict(PLAT)[k]; r = rin(z); m = math.degrees(60/r); n = 3 if a1-a0 > 15 else 2; bd.append(arcsec([(rin(z+30)-BO_, z+30), (rin(z+30)-BO_+5, z+30), (rin(z+h)-BO_+5, z+h), (rin(z+h)-BO_, z+h)], a0, a1))
        A = [a0+m+(a1-a0-2*m)*i/(n-1) for i in range(n)]; [b.kick(a, z+60, BO_) for a in A]; b.magnet([wn(a, z+q) for a in A for q in (h*.55, h-60)])
    b.world('gear_board', 'galvanised', bd, 'board of 5 mm sheet, bent to the wall, for gear that used to be bolted to the wall', 'M8 to the kick plate of the floor; magnets only steady it')
    for nm, off in (('rail', 30.), ('board', BO_)):
        at = [l for l, o in b.kicked if o == off]; g = 53.1-off+(3 if nm == 'rail' else 5); b.bolts('kick_hold_bolt_'+nm, 8, round(g+7), at, 'lamp rail on the kick plate' if nm == 'rail' else 'board on the kick plate', nut=g+.1); b.add('kick_hold_tube_'+nm, 'galvanised', lambda off=off: K.tube(9, 4.5, 46.8-off-.1, -(53.1-off)+.1), at, 'distance tube behind the kick plate', 'the bolt')
    b.add('wall_magnet', 'steel_painted', lambda: one(K.cyl(20, 9.8, .2)-K.cyl(3, 7, 4)), b.mag, 'pot magnet on the wall: holds without weld or hole, and is never the only hold of a heavy thing', 'its own pull')
    b.world('wall_magnet_wire', 'stainless', b.wires, 'thin steel wire from a box on magnets to the lamp rail: the box cannot fall if a magnet lets go', 'eye at both ends')
    b.bolts('flange_bore_bolt', 16, 34, b.tap, 'bracket on the bore of a ring flange, tapped 22 mm deep into the forging'); b.bolts('flange_lip_bolt', 16, 38, b.lipped, 'bracket under the yaw flange, tapped 24 mm deep')
    for q in b.out:      # no floor screw under a foot
        if q.name.startswith(('tower_floor_screw', 'tower_beam_stiffener')): q.at = [l for l in q.at if all(abs(l.position.Z-z) > 260 or abs(l.position.X-x) > w or abs(l.position.Y-y) > 75 for x, y, z, w in b.busy)]


# ================================================================ the foot
def foot(b):
    r = rout(ZDOOR); z0 = FLOOR0; zd = ZDOOR; add, raw = b.add, b.raw
    raw('door_frame', 'steel_painted', lambda: one(slot(2560, 1260, r-130, r+70)-slot(2304, 1004, r-400, r+400)), None, 'forged oval door frame: replaces the strength of the plate cut out', 'full weld in the wall')
    raw('door_seal', 'rubber', lambda: one(slot(2350, 1050, r+70, r+82)-slot(2316, 1016, r-400, r+400)), None, 'door seal', 'groove')
    raw('door_leaf', 'steel_painted', lambda: one(slot(2420, 1120, r+82, r+92)+slot(2280, 980, r+52, r+83)-slot(2200, 900, r+20, r+76)), None, 'door leaf with pressed edge', 'three hinges')
    raw('door_weld', 'steel_painted', lambda: one(one(slot(2580, 1280, r-200, r+9)-slot(2550, 1250, r-400, r+400)) & K.tube(r+8, r-3, 4000, zd-2000)), None, 'weld of the door frame', 'part of the wall')
    H = [L_(r+92, 520, zd+z) for z in (-600, 0, 600)]
    add('door_hinge', 'stainless', lambda: comp([K.rod((10, 60, -70), (10, 60, 70), 18), cube(0, 10, -90, 45, -45, 45), cube(-22, 0, 75, 100, -45, 45), cube(-10, 14, 75, 82, -45, 45)]), H, 'door hinge with greased pin', 'bolts'); b.bolts('door_hinge_bolt', 12, 20, [l*L_(10, y, z, 0, 90, 0) for l in H for y in (-70, -25) for z in (-25, 25)], 'door hinge', 'stainless')
    add('door_dog', 'stainless', lambda: comp([K.rod((-9.8, 0, 0), (40, 0, 0), 12), prismx([(-14, -90), (14, -90), (14, 14), (-14, 14)], 13, 25), K.nut(24).moved(L_(25, 0, 0, 0, 90, 0))]), [L_(r+80, -592, zd+z, a, 0, 0) for z, a in ((-500, 60), (100, 52), (700, 65))], 'clamp that presses the door on its seal', 'threaded boss')
    raw('door_handle', 'stainless', lambda: K.handle(260).moved(L_(r+92, -400, zd-100)*FX), None, 'door handle', 'two screws'); raw('door_lock', 'brass', lambda: comp([K.plate(70, 140, 14, 14).moved(L_(r+92, -430, zd+160)*FX), K.cyl(16, 12, 14.1).moved(L_(r+92, -430, zd+160)*FX)]), None, 'lock', 'screws')
    raw('door_sign', 'label_yellow', lambda: comp([K.label(260, 260).moved(L_(r+92, 0, zd+520)*FX), K.label(300, 180).moved(L_(r+92, 0, zd+220)*FX)]), None, 'warning signs on the door', 'rivets'); raw('door_louvre', 'galvanised', lambda: K.louvre(520, 420, 9).moved(L_(r+92, 0, zd-560)*FX), None, 'air inlet of the door, with filter behind', 'eight screws')
    hood = [(-800, zd+1180), (-560, zd+1480), (0, zd+1600), (560, zd+1480), (800, zd+1180), (792, zd+1172), (554, zd+1470), (0, zd+1590), (-554, zd+1470), (-792, zd+1172)]
    raw('weather_hood', 'steel_painted', lambda: comp([one(q-K.cyl(r+5, 4000, zd-2000)) for q in [prismx(hood, r-66, r+560)]+[prismy([(r-60, zd+1470), (r+420, zd+1470), (r-60, zd+1120)], y-4, y+4) for y in (-540, 540)]]), None, 'hood over the door, 5 mm clear of the tower', 'welded on two posts from the landing')
    xg = r+75; ys_ = lambda s_, a, c: sorted((s_*a, s_*c)); hx = xg+25
    raw('weather_hood_frame', 'steel_yellow', lambda: comp([one(cube(hx, hx+60, *ys_(s_, 700, 760), z0-200, zd+1160)+cube(hx, hx+60, *ys_(s_, 568, 705), z0-200, z0-140)+cube(hx, hx+60, *ys_(s_, 555.2, 568), z0-190, z0-32)+cube(hx, r+520, *ys_(s_, 700, 760), zd+1100, zd+1160)+[prismx([(s_*702, zd+1159), (s_*758, zd+1159), (s_*758, zd+1213), (s_*702, zd+1283.5)][::s_], x, x+10) for x in (hx+25, r+480)]) for s_ in (1, -1)]), None, 'two posts from the frame of the landing: carry hood, lamp and camera, so nothing is welded to the wall', 'two M12 at each foot')
    HB_ = [L_(hx+30, s_*568, zz, -90*s_, 0, 0) for s_ in (1, -1) for zz in (z0-60, z0-115)]; b.bolts('weather_hood_bolt', 12, 35, HB_, 'post of the hood on the frame of the landing', nut=20.1)
    # camera on the frame; its cable goes through the door leaf, with a loop at the hinge: no hole in the wall and none in the door frame
    cm = L_(r+480, -730, zd+1099.9, 180, 0, 0); add('camera_arm', 'galvanised', lambda: comp([K.plate(120, 56, 6, 6), K.cyl(14, 60, 6)]), [cm], 'arm of the camera under the frame of the hood', 'two M8'); b.bolts('camera_arm_bolt', 8, 20, [cm*L_(x, 0, 6) for x in (-45, 30)], 'arm of the camera, thread in the frame')
    add('camera', 'paint_white', lambda: comp([K.plate(260, 100, 90, 14).moved(L_(0, 0, 66.1)), K.cyl(34, 30, 0).moved(L_(130, 0, 111, 0, 90, 0))]), [cm], 'camera on door and boat landing', 'ball joint')
    yh = 640; zc_ = zd+820; raw('camera_cable', 'cable_black', lambda: K.cable([(r+350, -730, zd+1092), (hx+90, -700, zd+1092), (hx+90, 690, zd+1092), (hx+95, yh+45, zd+1060), (hx+95, yh+45, zc_+60), (r+112, yh-40, zc_-120), (r+112, 440, zc_), (r+112, 380, zc_), (r-40, 380, zc_)], 9), None, 'cable of the camera: down the post of the hood, a loop at the hinge, then through the door leaf', 'clips; plug in the door leaf')
    raw('camera_cable_plug', 'rubber', lambda: K.tube(11, 4.55, 12), [L_(r+92.1, 380, zc_, 0, 90, 0)], 'plug where the cable of the camera goes through the door leaf', 'pressed in')
    # stairs outside, from the platform of the transition piece at 14400 up to the sill
    zl, xg = z0-30, r+75; Y = 'steel_yellow'
    raw('stair_landing', 'galvanised', lambda: K.grating(1200, 1100).moved(L_(xg+600, 0, zl)), None, 'landing in front of the door, open grating', 'clips on the frame')
    raw('stair_landing_frame', Y, lambda: comp([K.channel(1200, 160, 60, 7).moved(L_(xg, -s*555, zl-81, 0 if s > 0 else 180, 0, 0)) for s in (1, -1)]+[K.channel(980, 160, 60, 7).moved(L_(x, -490, zl-81, 0, 0, 90)) for x in (xg+60, xg+1190)]), None, 'frame of the landing', 'legs and wall lugs')
    raw('stair_leg', Y, lambda: comp([K.box(zl-164-14400-14, 90, 90, 6).moved(L_(x, y, 14414)*VZ) for x in (xg+140, xg+1100) for y in (-500, 500)]+[K.plate(200, 200, 14, 12).moved(L_(x, y, 14400)) for x in (xg+140, xg+1100) for y in (-500, 500)]+[K.rod((xg+160, s*500, 14600), (xg+1080, s*500, zl-260), 16) for s in (1, -1)]), None, 'leg of the landing with cross ties', 'four M16 to the platform')
    n = 10; run, rise = 215, (zl-14400)/n
    add('stair_tread', 'galvanised', lambda: K.grating(780, 240), [L_(xg+775, -600-run*(i+.5), zl-rise*(i+1)) for i in range(n-1)], 'stair tread of grating', 'two M12 at each end')
    raw('stair_stringer', Y, lambda: comp([K._ext(K._face(K._poly([(x, -585, zl+28), (x, -585, zl-230), (x, -2400, 14400), (x, -600-run*n-140, 14400), (x, -600-run*n-140, 14440)])), (10, 0, 0)) for x in (xg+374, xg+1166)]), None, 'side plate of the stair', 'bolts at top and foot')
    b.bolts('stair_bolt', 12, 25, [L_(xg+(374 if s < 0 else 1176), -600-run*(i+.5)+y, zl-rise*(i+1)+15, 0, 90*s, 0) for i in range(n-1) for s in (1, -1) for y in (-70, 70)], 'stair tread')
    rl = []
    for h in (560, 1100): rl += [K.pipe([(xg+110, 555, zl+30+h), (xg+1150, 555, zl+30+h), (xg+1150, -565, zl+30+h), (xg+1195, -700, zl-63+h), (xg+1195, -600-run*n, 14400+h)], 42, 90), K.pipe([(xg+110, -555, zl+30+h), (xg+355, -575, zl+30+h), (xg+355, -600-run*n, 14400+h)], 42, 60)]
    rl += [K.cyl(22, 1130, zl, x, y) for x, y in [(xg+110, 555), (xg+600, 555), (xg+1150, 555), (xg+1150, 0), (xg+1150, -555), (xg+110, -555)]]+[K.cyl(18, 1150, zl-rise*i-60, x, -600-run*i) for x in (xg+355, xg+1195) for i in (3, 6, 9)]
    raw('stair_rail', Y, lambda: comp(rl), None, 'handrail and knee rail of stair and landing', 'welded posts')
    raw('door_lamp', 'cabinet', lambda: K.lamp(500).moved(L_(r+260, 0, zd+1535, 0, 0, 90)), None, 'lamp over the door', 'hood'); raw('door_lamp_lens', 'led', lambda: K.lamp_lens(500).moved(L_(r+260, 0, zd+1535, 0, 0, 90)), None, 'lens of the door lamp: a light source', 'clips')
    # cabinets along the wall, front to the axis
    CA = [lv(a, rin(z0)-620, z0)*L_(c=180) for a in A_CA]; W, D, H_ = 780, 500, 2000; DA = CA[:2]+[CA[2]*L_(D/2-26, W/2-2, 0, 0, 0, 104)*L_(26-D/2, 2-W/2)]+CA[3:]; f = lambda y, z, x=D/2: L_(x, y, z)*FX
    add('cabinet_body', 'cabinet', lambda: one(cube(-D/2, D/2-26, -W/2, W/2, 100, H_)-cube(-D/2+4, D/2, -W/2+4, W/2-4, 104, H_-4)), CA, 'cabinet body, sheet on a frame', 'plinth')
    add('cabinet_plinth', 'paint_dark', lambda: one(cube(-D/2+10, D/2-40, -W/2+10, W/2-10, 0, 100)-cube(-D/2+14, D/2-44, -W/2+14, W/2-14, -10, 110)), CA, 'plinth with cable space', 'four M12')
    add('cabinet_door', 'cabinet', lambda: K.door(W-6, H_-106).moved(f(0, (H_+100)/2, D/2-26)), DA, 'cabinet door, 3 mm gap', 'three hinges and a latch')
    add('cabinet_hinge', 'plastic_black', lambda: K.hinge(100).moved(FX), [l*L_(D/2, W/2-30, z) for l in DA for z in (350, 1050, 1750)], 'hinge', 'screws'); add('cabinet_latch', 'plastic_black', lambda: K.latch().moved(FX), [l*L_(D/2, -W/2+45, 1050) for l in DA], 'swing handle', 'nut behind the door')
    add('cabinet_louvre', 'galvanised', lambda: K.louvre(320, 260, 7).moved(FX), [l*L_(D/2, 0, z) for l in DA[:3] for z in (380, 1800)], 'air slots with filter', 'four screws')
    add('cabinet_lamp', 'led_green', lambda: K.rev([(0, 0), (14, 0), (14, 6), (11, 12), (0, 15)]).moved(FX), [l*L_(D/2, y, 1560) for l in DA for y in (-120, -60, 0)], 'signal lamp', 'nut behind the door'); add('cabinet_switch', 'plastic_red', lambda: comp([K.plate(66, 66, 8, 6), K.cyl(22, 18, 8), cube(-5, 5, -26, 26, 26, 40)]).moved(FX), [l*L_(D/2, 140, 1540) for l in DA], 'main switch', 'four screws')
    add('cabinet_screen', 'glass', lambda: K.plate(260, 170, 8, 8).moved(FX), [CA[0]*L_(D/2, 0, 1330), CA[3]*L_(D/2, 0, 1330)], 'operator screen', 'clamps', col=(.02, .05, .08))
    add('cabinet_sign', 'label_yellow', lambda: comp([K.label(110, 110).moved(FX), K.label(160, 60).moved(L_(0, 170, 20)*FX)]), [l*L_(D/2, -90, 1140-(i % 3)*37) for i, l in enumerate(DA)], 'warning label', 'glue'); add('cabinet_plate', 'label', lambda: K.data_plate(180, 120).moved(FX), [l*L_(D/2, 220, 1730) for l in DA], 'identification plate', 'rivets')
    add('cabinet_eye', 'galvanised', lambda: K.eyebolt(12), [l*L_(x, y, H_) for l in CA for x in (-190, 170) for y in (-330, 330)], 'lifting eye', 'thread'); add('cabinet_gland_plate', 'galvanised', lambda: cube(-110, 110, -250, 250, 0, 4), [l*L_(-50, 0, H_) for l in CA], 'gland plate', 'six screws')
    G = [l*L_(-50+x, y, H_+4) for l in CA for x in (-55, 45) for y in (-190, -110, -30, 50, 130, 210)]
    add('cabinet_gland', 'plastic_black', lambda: K.gland(24), G, 'cable gland', 'lock nut')
    add('cabinet_cable', 'cable_black', lambda: K.pipe([(0, 0, 0), (0, 0, 900), (-190, 0, 1130), (-190, 0, 1560)], 24, 160), [g for i, g in enumerate(G) if i % 12 < 6 and i % 4 != 3], 'cable from the cabinet up to the wall tray', 'gland and clips')
    Ri = rin(z0)-190; zt = z0+3450; a0 = 247; ends = [A_CA[0]+4, A_CA[1]+4, A_CA[2]+4, A_CA[3]+4]
    raw('foot_ring_tray', 'galvanised', lambda: ringsec(Ri-420, Ri-120, zt, zt+3, a0, 352), None, 'cable tray in a ring over the cabinets, inside the posts of the floor above', 'brackets on the posts, hangers from the floor above'); b.world('foot_ring_tray_side', 'galvanised', [ringsec(Ri-x-2, Ri-x, zt+3, zt+60, a0, 352) for x in (120, 418)], 'side of the ring tray', 'folded')
    b.world('foot_ring_cable', 'cable_black', [arcsec([(Ri-q+11*cos(rad(p)), zt+15+dz+11*sin(rad(p))) for p in range(0, 360, 45)], a0, e) for q, dz, e in ((390, 0, 349), (360, 0, ends[1]), (328, 0, 349), (300, 0, ends[2]), (272, 0, 349), (240, 0, ends[3]), (210, 0, 349), (375, 17, 349), (314, 18, 330))], 'cables in the ring tray', 'cable ties')
    pa = [(math.hypot(x, y), a % 360) for x, y, a in b.posts['equipment'] if 248 < a % 360 < 353]; br = []
    for rp, a in pa: br.append(one(cube(Ri-425, rp-30.2, -20, 20, zt-6, zt-.1)+cube(rp-38.2, rp-30.2, -28, 28, zt-120, zt-.1)+prismy([(rp-37, zt-5), (rp-37, zt-110), (Ri-380, zt-5)], -4, 4)).moved(lv(a, 0, 0)))
    b.world('foot_ring_tray_bracket', 'galvanised', br, 'bracket of the ring tray on a post of the floor above', 'two M8 into the post'); b.bolts('foot_ring_tray_bolt', 8, 22, [lv(a, rp-38.2, zt-q)*L_(y=y, b=-90) for rp, a in pa for q, y in ((30, 16), (100, 16), (30, -16), (100, -16))], 'bracket of the ring tray, thread in the wall of the post')
    hz = 20600-228.; ht, hb = [], []
    for x in (-900, -200, 500):
        yb = -4350; rr = math.hypot(x, yb); yw = -math.sqrt((Ri-428)**2-(abs(x)+20)**2)+4; s1 = one(cube(x-20, x+20, yb-50, yw+8, hz-8, hz-.1)+cube(x-20, x+20, yw, yw+8, zt-8, hz-7)+cube(x-20, x+20, yw-250, yw+8, zt-8, zt-.1)); ht.append(s1); hb += [L_(x, yb+e*32, hz+9.2) for e in (1, -1)]
    b.world('foot_ring_tray_hanger', 'galvanised', [q for q in ht], 'hanger of the ring tray from a beam of the floor above', 'two M10'); b.bolts('foot_ring_tray_hanger_bolt', 10, 30, hb, 'hanger of the ring tray', nut=17.4)
    # dehumidifier, extinguishers, rescue gear on the free wall
    dl = lv(A_DUCT, rin(z0)-575, z0)*L_(c=180)
    add('dehumidifier', 'cabinet', lambda: comp([cube(-250, 250, -330, 330, 120, 1150), cube(-230, 230, -300, 300, 90, 120)]+[cube(x-25, x+25, y-25, y+25, 0, 90) for x in (-190, 190) for y in (-270, 270)]), [dl], 'dehumidifier: keeps the inside dry against salt corrosion', 'four rubber feet', fill=.11); add('dehumidifier_panel', 'paint_blue', lambda: K.plate(620, 60, 3, 5).moved(L_(250, 0, 1090)*FX), [dl], 'control strip', 'screws')
    add('dehumidifier_louvre', 'galvanised', lambda: K.louvre(500, 330, 8).moved(L_(250, 0, 420)*FX), [dl], 'air inlet', 'screws'); add('dehumidifier_fan', 'plastic_black', lambda: comp([K.rev([(150, 0), (176, 0), (176, 6), (150, 60)]), K.rev([(0, 0), (12, 0), (12, 20), (40, 20), (40, 40), (12, 44), (12, 67), (0, 68)])]+[oct_ring(q, 2, 66, 6) for q in (45, 80, 115, 150)]+[K.rod((0, 0, 70), (160*cos(rad(a)), 160*sin(rad(a)), 60), 2.5) for a in range(0, 360, 60)]+[one(K.prism([(30, -14), (140, -34), (146, 12), (30, 16)], 3).moved(L_(0, 0, 26, 0, 0, a)*L_(a=24))) for a in range(0, 360, 60)]).moved(L_(250, 0, 830)*FX), [dl], 'fan', 'four screws')
    add('dehumidifier_duct', 'hose_black', lambda: K.tube(100, 96, 2150, 1150).moved(L_(-75)), [dl], 'dry-air duct up the tower', 'clamps'); add('dehumidifier_duct_ring', 'galvanised', lambda: K.tube(107, 100.2, 24, 0), [dl*L_(-75, 0, z) for z in (1165, 1900, 2550, 3200)], 'band clamp', 'screw')
    ex = [wl(a, z, BO_+2.1) for a, z in ((180.6, z0+900), (183.4, z0+900), (300, 20600+900), (300, TZ[7]-1210+520))]
    add('extinguisher', 'paint_red', lambda: K.rev([(0, -380), (70, -380), (76, -365), (76, 60), (60, 105), (24, 125), (24, 150), (0, 150)]).moved(L_(-96)), ex, 'fire extinguisher 6 kg', 'wall hook'); add('extinguisher_valve', 'plastic_black', lambda: comp([K.cyl(18, 50, 150).moved(L_(-96)), cube(-150, -80, -9, 9, 200, 214), cube(-165, -115, -8, 8, 176, 186), K.pipe([(-96, 20, 170), (-96, 105, 150), (-96, 105, -100), (-96, 92, -260)], 18, 60)]), ex, 'valve, lever and hose', 'thread')
    add('extinguisher_hook', 'galvanised', lambda: comp([cube(-4, 2, -40, 40, -420, 180), cube(-19.5, -4, -30, 30, -20, 10), cube(-180, -4, -70, 70, -395, -381)]), ex, 'holder', 'two bolts'); add('extinguisher_sign', 'plastic_red', lambda: K.label(200, 200), [l*L_(-2, 0, 320)*VZ for l in ex], 'sign', 'glue')
    rk = [wl(193, z0+1100, BO_-2.8), wl(281.8, TZ[7]-1210+560, BO_-2.8)]
    add('rescue_bag', 'webbing', lambda: comp([K.plate(420, 300, 220, 60).moved(L_(-20, 0, -212, 0, -90, 0)), K.plate(200, 300, 60, 30).moved(L_(-240, 0, -242, 0, -90, 0))]), rk, 'bag with rescue and evacuation gear', 'two hooks'); add('rescue_hook', 'stainless', lambda: comp([cube(-9, -3, -160, 160, 40, 90)]+[K.pipe([(-9, y, 60), (-60, y, 60), (-60, y, 20), (-60, y, 0)], 10) for y in (-100, 100)]), rk, 'hooks for the rescue bag', 'bolts')
    st = [wl(197.6, z0+1150, BO_-2.3)]
    add('stretcher', 'label_yellow', lambda: comp([K.pipe([(0, 0, -900), (0, 0, 900)], 34).moved(L_(-70, y)) for y in (-210, 210)]+[K.plate(1650, 385, 14, 40).moved(L_(-62, 0, 0, 0, -90, 0))]), st, 'folding stretcher', 'two straps'); add('stretcher_strap', 'webbing', lambda: comp([one(cube(-92, -2.5, -232, 232, z-20, z+20)-cube(-88, 5, -228, 228, z-30, z+30)) for z in (-500, 500)]), st, 'strap of the stretcher', 'buckle')
    add('first_aid', 'paint_green', lambda: K.plate(320, 260, 120, 16), [wn(182, z0+1720, BO_+.1), wn(276, TZ[7]-1210+520, BO_+.1)], 'first-aid box', 'two screws in its board')
    bb = [wn(a, z0+400, BO_-4.4) for a in (208, 224)]
    add('bonding_bar', 'copper', lambda: cube(-30, 30, -300, 300, 60, 70), bb, 'earth bar', 'insulators'); add('bonding_bar_insulator', 'plastic_red', lambda: K.rev([(0, 10.4), (18, 10.4), (24, 20), (18, 30), (24, 40), (18, 60), (0, 60)]), [l*L_(0, y) for l in bb for y in (-240, 240)], 'insulator of the earth bar', 'M8')
    b.bolts('bonding_bar_bolt', 10, 20, [l*L_(0, -210+60*i, 74) for l in bb for i in range(8) if i != 3], 'cable lug on the earth bar', 'stainless')
    add('bonding_lead', 'cable_yellow_green', lambda: comp([K.pipe([(-24, 0, 78), (-130, 20, 66), (-215, 20, 24), (-340, 30, 20)], 16, 25), cube(-28, 14, -11, 11, 70, 74)]), [l*L_(0, -210+60*i) for l in bb for i in range(8) if i != 3], 'earth lead with its lug, down to the shell and to the piece below', 'lug M10')

# ================================================================ what fills the walls and what people leave
def extras(b):
    add = b.add; z0 = FLOOR0
    # dry-air duct on struts, in lengths of 3 m
    dz = []; z = z0+3300
    while z < 124500+DZ: dz.append(z); z += 3000
    zend = z; dz = over_floor(dz); LD = {a: e-a for a, e in zip(dz, dz[1:]+[zend])}; DT = [seg(A_DUCT, a, a+LD[a], 500)*VZ for a in dz]; over = [any(a <= TZ[j] < a+LD[a] for j in JOINTS[1:]) for a in dz]
    tube_ = lambda L: K.rev([(98, 0), (100, 0)]+[q for x in range(150, round(L)-100, 150) for q in ((100, x-4), (103, x-1.5), (103, x+1.5), (100, x+4))]+[(100, L-4), (98, L-4)]).moved(K.X); w_ = 'spiral-seam duct: dry air from the foot to the top'
    add('air_duct', 'galvanised', lambda: tube_(3000.), [l for a, l in zip(dz, DT) if abs(LD[a]-3000) < 1], w_, 'clamps every 1.5 m')          # one shape, many places: drawn singly they cost 400,000 triangles
    for i_, L in enumerate(sorted({LD[a] for a in dz if abs(LD[a]-3000) >= 1})): add(f'air_duct_length_{i_+1}', 'galvanised', lambda L=L: tube_(L), [l for a, l in zip(dz, DT) if LD[a] == L], w_+(', long length below a joint of the tower' if L > 3000 else ', short length over a joint of the tower: comes in last'), 'clamps, hanger on the flange')
    add('air_duct_collar', 'galvanised', lambda: K.tube(108, 100.3, 90).moved(K.X).moved(L_(-45)), [l for i, l in enumerate(DT) if i and not over[i] and not over[i-1]], 'collar of the duct joint', 'screws'); add('air_duct_split_collar', 'galvanised', lambda: comp([one(K.tube(108, 100.3, 90).moved(K.X).moved(L_(-45))-cube(-60, 60, -150, 150, *sorted((-e*.4, -e*150)))) for e in (1, -1)]), [l for i, l in enumerate(DT) if i and (over[i] or over[i-1])], 'collar in two halves: closes the duct after its last length has come in sideways', 'screws')
    DB = [wn(A_DUCT, z+x) for z in dz for x in ((700, 2200) if LD[z] < 3500 else (700, 2200, 3500)) if x < LD[z]-300 and all(abs(z+x-TZ[j]) > 430 for j in JOINTS) and all(not -250 < z+x-q < 150 for _, q in PLAT)]
    add('air_duct_strut', 'galvanised', lambda: comp([cube(-50, 50, -90, 90, 10.1, 18), K.box(367, 40, 40, 3).moved(L_(0, 0, 17.5, 0, -90, 0)), cube(-20, 20, -112, 112, 384, 390), one(K.tube(105, 100.2, 36, -18).moved(K.X).moved(L_(z=500))-cube(-30, 30, -.3, 200, 300, 700)), cube(-18, 18, -9, -5, 598, 630), cube(-18, 18, 104, 112, 384, 500), cube(-18, 18, -112, -104, 384, 500)]), DB, 'strut and open clamp of the duct', 'two magnets keep it on the wall; the duct hangs from the ring flanges'); b.magnet([l*L_(0, y) for l in DB for y in (-64, 64)])
    half_band = lambda z_, r1, y0, z1, lo: one(one(K.tube(r1, 100.2 if lo else 100.4, 36, -18).moved(K.X).moved(L_(z=z_))-cube(-30, 30, -200, .3, z_-300, z_+300)-cube(-30, 30, -1, 4, z_+80, z_+120))+cube(-18, 18, y0, y0+4, z1-32, z1))
    add('air_duct_band', 'galvanised', lambda: half_band(500, 103.9, 5, 630, True), DB, 'loose half of the open clamp of the duct', 'hooked behind the strut, one M8'); dh, da, dm = [], [], []; W_ = lv(A_DUCT, 0, 0)
    for j in JOINTS[1:]:
        z = TZ[j]; f = FD[JOINTS.index(j)]; o = next(a for a in dz if a <= z < a+LD[a]); D_ = DT[dz.index(o)]; rx = rout_at(seg(A_DUCT, o, o+LD[o], 500), z+84); u = (D_.inverse()*L_(rx*cos(rad(A_DUCT)), rx*sin(rad(A_DUCT)), z+84)).position; M_ = D_*L_(u.X)      # x up the duct, z inwards
        cl = one(K.tube(106, 100.4, 36, -18).moved(K.X)-cube(-30, 30, -.3, 200, -200, 200)+cube(-18, 18, -8, -4, 98, 130)); dm.append(half_band(0, 106, 4, 130, False).moved(M_)); dh.append(one(one(b.bore(j, A_DUCT, 112, m=60)+cube(rx+95, f['ri']-9, -45, 45, z+66, z+102).moved(W_)-K.cyl(100.4, 400, -200).moved(K.X).moved(M_)-one(K.cyl(106.3, 400, -200).moved(K.X)-cube(-300, 300, -200, -.3, -200, 200)).moved(M_))+cl.moved(M_))); da.append(M_*L_(0, 8, 117, -90, 0, 0))
    b.world('air_duct_hanger_band', 'galvanised', dm, 'loose half of the clamp of the duct at a flange', 'one M8'); b.world('air_duct_hanger', 'galvanised', dh, 'clamp on the bore of the ring flange that carries the duct', 'M16 tapped into the flange'); b.bolts('air_duct_bolt', 8, 26, [l*L_(0, 9, 617, -90, 0, 0) for l in DB], 'band of the duct', nut=18.2); b.bolts('air_duct_hanger_bolt', 8, 26, da, 'clamp of the duct on the flange', nut=16.2)
    add('air_duct_grille', 'aluminium', lambda: K.louvre(260, 120, 5), [l*L_(1500, 0, 102.6, 0, 0, 90) for l in DT[2::3]], 'outlet of the duct', 'four screws')
    # load washers and strain gauges at the flanges
    for q, (j, f) in enumerate(zip(JOINTS, FD)):
        if j == 0: continue
        n = f['n']; z = TZ[j]; k = [round(n*a/360) for a in (208, 264, 311, 347)]; bx = [wn(a, z+520, 10.1) for a in (212, 268, 306, 344)]; b.magnet([wn(a, z+520)*L_(x) for a in (212, 268, 306, 344) for x in (-51, 51)])
        add(f'flange_sensor_box_{q}', 'plastic_grey', lambda: K.junction_box(150, 110, 60), bx, 'box of the bolt-load sensors', 'two magnets, wire to the end of a stud'); add(f'flange_sensor_gland_{q}', 'plastic_black', lambda: comp([K.gland(10).moved(L_(-75, y, 30, 0, -90, 0)) for y in (-30, 0, 30)]), bx, 'cable glands', 'thread')
        x0 = rin(z+520)-f['rb']-10.1; d = f['d']; ws = []
        for l in bx:      # second hold: thin wire from the box down to a ring that lies on a nut round the end of its stud
            i = min(range(n), key=lambda i: abs((l.inverse()*(L_(0, 0, z, 0, 0, 360*i/n)*L_(f['rb']))).position.Y+90)+1e6*((l.inverse()*(L_(0, 0, z, 0, 0, 360*i/n)*L_(f['rb']))).position.Z > 2000)); S_ = L_(0, 0, z, 0, 0, 360*i/n)*L_(f['rb']); t = f['h']+.97*d+1.3; e = (S_.inverse()*(l*L_(-75.1, -44, 20))).position; h_ = math.hypot(e.X, e.Y); u = (e.X/h_, e.Y/h_); R_ = d/2+6.5
            ws.append(one(K.tube(R_+3, d/2+3, 6, t).fuse(K.rod((u[0]*R_, u[1]*R_, t+3), (e.X, e.Y, e.Z), 1.5))).moved(S_))
        b.world(f'flange_sensor_wire_{q}', 'stainless', ws, 'thin steel wire from the box to a ring round the end of a stud: the box cannot fall if its magnets let go', 'the ring lies on the nut')
        add(f'flange_sensor_lead_{q}', 'cable_blue', lambda x0=x0, f=f: K.cable([(-95, 0, 30), (-150, 0, 34), (-230, 40, x0*.5), (-520+f['h']+f['d']*1.6, 60, x0)], 7), bx, 'lead to the load washer on the stud', 'cable ties')
    # a tag on every can
    add('can_tag', 'label', lambda: K.label(60, 140), [wn(262+(i*7) % 23, (a+e)/2) for i, (a, e, t) in enumerate(CANS)], 'number of the can, plate and heat', 'glue')
    # detectors, speakers, cameras on every platform
    S = PLAT[1:]
    add('smoke_detector', 'paint_white', lambda: comp([K.rev([(0, 0), (52, 0), (52, 14), (40, 34), (26, 46), (0, 48)]), K.cyl(3, 3, 48, 14, 0)]), [L_(x, y, q-8.1-beams_of(k, q)[1], 180, 0, 0) for k, q in S for x, y in ((700, -650), ({'lift_top': -2400, 'joint_3': -1440}.get(k, -1500), -1560))], 'smoke detector under the floor beam', 'socket')
    add('speaker', 'paint_white', lambda: comp([K.plate(180, 120, 90, 12), K.rev([(20, 90.2), (48, 90.2), (48, 94), (20, 94)])]), [b.onwall(325, q+2350, 180, 120) for _, q in PLAT[:-1]], 'loudspeaker', 'two magnets, wire to the lamp rail', fill=.2)
    # left behind: rope coil on a hook, tool bag, bucket, drip tray, folder
    hk = [wl(252, TZ[7]-1210+800, BO_-.4), wl(224, z0+1750, BO_-.4), wl(262, TZ[4]-1210+800, BO_-.4)]
    add('rope_hook', 'galvanised', lambda: comp([cube(-7, -.5, -30, 30, -60, 60), K.pipe([(-7, 0, 20), (-130, 0, 20), (-130, 0, 70)], 14, 30)]), hk, 'hook', 'weld')
    def coil():
        o = []
        for i in range(7): R = 150+7*(i % 3); o.append(oct_ring(R, 7).moved(Plane(origin=(-22-i*15, 6*math.sin(i*2.1), -R+8), z_dir=(1, .005*math.sin(i*3.), .004*math.cos(i*1.7))).location))
        return comp(o)
    add('rope_coil', 'rope', coil, hk, 'coil of rope', 'hook'); add('tool_bag', 'webbing', lambda: comp([K.plate(480, 240, 230, 40), K.pipe([(-120, 0, 228), (-120, 0, 330), (120, 0, 330), (120, 0, 228)], 18, 40), K.plate(300, 40, 120, 10).moved(L_(0, 141, 30))]), [L_(1500, 300, TZ[7]-1210, 0, 0, 20), L_(1900, -1500, z0, 0, 0, -35)], 'tool bag', 'stands on the floor', col=(.04, .05, .07))
    add('lift_cable_bucket', 'plastic_black', lambda: K.rev([(0, 0), (240, 0), (300, 620), (308, 620), (308, 640), (292, 640), (232, 10), (0, 10)]), [L_(LX+400, LY-420+0, z0)], 'bucket that takes the supply cable of the lift', 'two screws'); add('lift_cable_coil', 'cable_black', lambda: comp([oct_ring(200-6*(i % 3), 12).moved(Plane(origin=(0, 0, 24+i*25.6), z_dir=(.004*math.sin(i), .004*math.cos(i*2), 1)).location) for i in range(14)]), [L_(LX+400, LY-420, z0)], 'coiled supply cable in its bucket', 'own weight')
    # wrench pump of the bolt tensioner, parked at the joint
    pm = [L_(1350, -950, TZ[7]-1210, 0, 0, 200)]
    add('tensioner_pump', 'steel_yellow', lambda: comp([K.plate(420, 280, 200, 30), K.plate(300, 220, 90, 20).moved(L_(-30, 0, 200))]), pm, 'pump of the bolt tensioner', 'stands on the floor'); add('tensioner_frame', 'paint_dark', lambda: comp([K.pipe([(x, -160, 10), (x, -160, 380), (x, 160, 380), (x, 160, 10), (x, -150, 10)], 22, 45) for x in (-230, 230)]+[K.rod((-230, y, 380), (230, y, 380), 11) for y in (-100, 100)]), pm, 'carrying frame', 'welded'); add('tensioner_gauge', 'stainless', lambda: K.gauge().moved(L_(170, -60, 200)), pm, 'pressure gauge', 'thread'); add('tensioner_hose', 'hose_black', lambda: K.pipe([(210, 60, 150), (420, 120, 60), (640, 330, 14), (480, 520, 14), (760, 640, 14), (960, 480, 14), (860, 300, 14)], 18, 90), pm, 'high-pressure hose', 'couplings')
    # joints of the 66 kV cables, where the flexible loop meets the wall run
    add('cable_joint', 'rubber', lambda: K.rev([(31.2, -300), (35, -285), (37.5, -240), (37.5, 240), (35, 285), (31.2, 300)]).moved(K.X), [wn(A_CAB, ZW-20, OFC)*L_(0, (i-1)*K.saddle_pitch(CD)) for i in range(3)], 'straight joint between the flexible cable of the loop and the cable on the wall', 'clamps above and below', col=(.05, .05, .06)); add('cable_joint_band', 'stainless', lambda: K.tube(39, 37.55, 14).moved(K.X), [wn(A_CAB, ZW-20, OFC)*L_(x, (i-1)*K.saddle_pitch(CD)) for i in range(3) for x in (-210, -77, 63, 196)], 'band of the joint', 'clip')
    # ladder into the bedplate: hangs from the inner deck of the nacelle and turns with it, so it ends 40 mm above the yaw deck
    zb = TOP-2260+40; H = 655+1000+2220; yl = L_(-1460, 0, zb); ZD = 2220+655
    add('yaw_ladder_rail', 'aluminium', lambda: K.box(H, 25, 66, 3).moved(VZ), [yl*L_(0, s*225) for s in (1, -1)], 'side rail of the ladder into the bedplate', 'hooks on the inner deck'); add('yaw_ladder_rung', 'aluminium', lambda: K.box(424, 28, 28, 3).moved(L_(0, -212, 0, 0, 0, 90)), [yl*L_(0, 0, 220+280*i) for i in range(10)], 'rung', 'pressed'); add('yaw_ladder_cap', 'plastic_black', lambda: cube(-34, 34, -14, 14, 0, 8), [yl*L_(0, s*225, z) for s in (1, -1) for z in (-8, H)], 'cap in the end of the rail', 'pressed in')
    yh = [yl*L_(-34, s*225, ZD) for s in (1, -1)]; add('yaw_ladder_hook', 'galvanised', lambda: comp([cube(-170, 0, -30, 30, .3, 8), cube(-7, 0, -30, 30, -160, .2)]), yh, 'hook that carries the ladder on the edge of the inner deck', 'two M12 and a clamp plate round the trimmer'); b.bolts('yaw_ladder_hook_bolt', 12, 110, [l*L_(x, 0, 8) for l in yh for x in (-131, -62)], 'hook of the ladder: one beside the trimmer through the grating, one through the opening, into the clamp plate', nut=87.2); add('yaw_ladder_clamp', 'galvanised', lambda: cube(-151, -42, -30, 30, -79.1, -71.1), yh, 'plate under the trimmer of the inner deck; nothing is drilled in the deck', 'two M12'); b.bolts('yaw_ladder_rail_bolt', 10, 14, [l*L_(-7, 0, z, 0, -90, 0) for l in yh for z in (-130, -50)], 'rail of the ladder to its hook')
    # lightning current from the yaw brushes: a copper block on the bore of the yaw flange; the forging and the wall carry it on
    lb = [lv(270, rout(TOP)-420, TOP)]
    add('yaw_strap_boss', 'copper', lambda: cube(-23.8, -.1, -30, 30, -155, -37), lb, 'copper block for the braid from the yaw brushes', 'two M12 tapped into the bore of the yaw flange'); b.bolts('yaw_strap_bolt', 12, 48, [l*L_(-23.8, y, -120, 0, -90, 0) for l in lb for y in (-16, 16)], 'copper block on the yaw flange', 'stainless'); b.bolts('yaw_braid_bolt', 16, 25, [l*L_(-26.1, 0, -62, 0, -90, 0) for l in lb], 'lug of the braid from the yaw brushes', 'stainless')
    # plate that is laid over the ladder opening of the yaw deck while the wrench for the yaw bolts is rolled round
    add('yaw_opening_cover', 'aluminium', lambda: comp([one(cube(-590, 590, -440, 440, 0, 10)+[cube(-560, 560, y-5, y+5, 9, 50) for y in (-300, -100, 100, 300)])]), [L_(-350, 1750, TOP-2260+.1)], 'ribbed plate that closes the ladder opening for the bolt wrench, parked beside it', 'lies on the floor; two pins hold it over the opening')
    # low-voltage cabinet with the door open: what is inside
    lvc = lv(A_CA[2], rin(z0)-620, z0)*L_(c=180); xb = -250+4
    add('lv_plate', 'galvanised', lambda: one(cube(xb+14, xb+17, -350, 350, 180, 1900)+[K.rod((xb+.2, y, z), (xb+15, y, z), 6) for y in (-320, 320) for z in (220, 1040, 1860)]), [lvc], 'mounting plate', 'studs'); R = [420, 640, 860, 1080, 1300, 1520]
    add('lv_rail', 'galvanised', lambda: cube(xb+17, xb+32, -330, 330, -17, 17), [lvc*L_(z=z) for z in R], 'DIN rail', 'screws'); add('lv_duct', 'plastic_grey', lambda: one(cube(xb+17, xb+77, -345, 345, -28, 28)-[cube(xb+40, xb+90, y-4, y+4, -40, 40) for y in range(-330, 331, 33)]), [lvc*L_(z=z+110) for z in R]+[lvc*L_(z=305)], 'slotted wiring duct', 'screws')
    br = [lvc*L_(xb+32, -318+18*i, z) for z, n in ((1520, 34), (1300, 30), (1080, 22)) for i in range(n) if (i+int(z/100)) % 9]
    add('lv_breaker', 'paint_white', lambda: comp([prismy([(0, -42), (44, -42), (44, -24), (62, -22), (62, 22), (44, 24), (44, 42), (0, 42)], -8.6, 8.6)]), br, 'circuit breaker', 'clipped on the rail'); add('lv_breaker_lever', 'plastic_black', lambda: prismy([(62, -4), (74, 2), (74, 8), (62, 6)], -5, 5), br, 'lever of the breaker', 'in the breaker')
    ct = [lvc*L_(xb+32, -290+58*i, 860) for i in range(10) if i != 6]
    add('lv_contactor', 'plastic_grey', lambda: comp([cube(0, 84, -22, 22, -40, 40), cube(84, 92, -16, 16, -18, 18)]+[K.cyl(4, 3, 0).moved(L_(84, y, z, 0, 90, 0)) for y in (-14, 0, 14) for z in (-32, 32)]), ct, 'contactor', 'clipped on the rail'); add('lv_module', 'paint_green', lambda: comp([cube(0, 70, -17, 17, -50, 50), cube(70, 74, -14, 14, -44, 20)]), [lvc*L_(xb+32, -300+36*i, 640) for i in range(12)], 'input and output module of the controller', 'clipped on the rail', col=(.30, .36, .36))
    add('lv_terminal', 'plastic_grey', lambda: comp([prismy([(0, -26), (28, -26), (42, -12), (42, 12), (28, 26), (0, 26)], -2.6, 2.6)]), [lvc*L_(xb+32, -320+6*i, 420) for i in range(104) if i % 17], 'terminal', 'clipped on the rail', col=(.45, .47, .45))
    add('lv_wire', 'cable_black', lambda: comp([band([(xb+50, -52), (xb+72, -48), (xb+79.6+.5*(i % 3), -34), (xb+79.6+.5*(i % 3), 0), (xb+79.6+.5*(i % 3), 44), (xb+70, 58), (xb+50, 62)], 3, 3).moved(L_(y=y)) for i, y in enumerate(range(-312, 313, 24))]), [lvc*L_(z=z+105) for z in R[:5]], 'wires from rail to rail', 'terminals')
    # battery supply for lights, lift control and sensors, on the equipment floor; vibration sensors; coat of the splash zone
    ub = [lv(337, rin(20600)-330, 20600.)*L_(c=180)]; w_ = ub[0].inverse()
    for q in b.out:      # no screw of the floor under the cabinet
        if q.name.startswith('tower_floor_screw'): q.at = [l for l in q.at if not (lambda v: abs(v.X) < 275 and abs(v.Y) < 345 and abs(v.Z) < 60)((w_*l).position)]
    add('ups_body', 'cabinet', lambda: comp([cube(-230, 226, -300, 300, 60, 1300), cube(-210, 200, -280, 280, 0, 59.9)]), ub, 'battery supply: keeps lights, lift control and aviation light going without the grid', 'four M12 into the floor beam', fill=.32)
    add('ups_door', 'cabinet', lambda: comp([cube(226.2, 246, y0, y1, 70, 1290) for y0, y1 in ((-298, -2), (2, 298))]), ub, 'door of the battery supply', 'hinges'); add('ups_louvre', 'galvanised', lambda: K.louvre(220, 200, 6).moved(FX), [l*L_(246, y, z) for l in ub for y in (-150, 150) for z in (210, 1130)], 'air slots of the battery supply', 'screws')
    add('ups_display', 'screen', lambda: K.plate(150, 90, 5, 6).moved(FX), [l*L_(246, -150, 900) for l in ub], 'display: charge and load', 'clips'); add('ups_handle', 'plastic_black', lambda: K.handle(120).moved(L_(c=90)).moved(FX), [l*L_(246, y, 700) for l in ub for y in (-34, 34)], 'door handle', 'two screws')
    add('ups_sign', 'label_yellow', lambda: K.label(110, 110).moved(FX), [l*L_(246, 150, 900) for l in ub], 'warning: batteries', 'glue'); add('ups_cable', 'cable_black', lambda: comp([K.pipe([(-120, y, 1300), (-120, y, 1700), (-300, y, 1900), (-300, y, 2500)], 26, 90) for y in (30, 75, 120, 165)]), ub, 'cables of the battery supply', 'clips on the wall')
    r4 = FD[JOINTS.index(4)]; vs = [L_(0, 0, TZ[4]+r4['h'], 0, 0, a)*L_(r4['ri']+58) for a in (150, 240)]+[L_(0, 0, TOP-170, 0, 0, a)*L_(rout(TOP)-362)*DN for a in (136, 240)]; add('vibration_sensor', 'aluminium_cast', lambda: comp([K.plate(110, 90, 8, 8), K.plate(80, 60, 46, 8).moved(L_(z=8.1)), K.cyl(9, 24, 0).moved(L_(-40, 0, 32, 0, -90, 0))]), vs, 'sensor for the sway of the tower, on a ring flange', 'two M8 tapped into the flange')
    b.raw('splash_coat', 'steel_painted', lambda: K.rev([(4999.5, 15260), (5000.8, 15262), (5000.8, 15618), (4999.5, 15622)]), None, 'edge of the thick coat of the splash zone', 'paint', 0, col=(.62, .60, .52))
