"""Generator rotor: rim in eight segments with ribs, fins and stiffening rings, poles as blocks under stainless covers, box-shaped closed end, brake disc.
Frame rotor, millimetres. a = degrees round the shaft from +y (port) towards +z (up); in the opened machine the rotor is turned by 83 degrees and the quarter
between a = -83 and a = 7 is taken out. Copies that lie across one of those two planes go into an extra part NAME_x, so that they can be cut in one piece with the rest.
Kept from cad/drivetrain.py (published or calculated there): r_rotor_o, r_rotor_i, r_magnet_i, gen_length, 200 poles, stations, disc and skin thicknesses, 96 M48 at r 1900, M36 at r 5201.
Ours: rim 70 mm between thick ends and an end flange out to r 5720 (crew/checks/drum_variants.py), five M16 on every magnet module, brake disc in twelve pieces on fitted dowels (crew/checks/rotor_screws.py); assumed: everything else. The pole's 8 mm base plate lies in a groove of the rim, so the magnets keep their full height.
For the stator's builder: rotor lock holes are in the brake disc, r 5044, bore 161, thirty-six of them, one every ten degrees, one at a = 0."""
import math, random, types, os, sys, json, hashlib, pathlib, functools
import numpy as np
from build123d import *
from layout import P, S
from lib import Part, rev, tube, cyl, box, around
import kit as K
REPLACES = ['gen_rotor_disc', 'gen_rotor_skin', 'gen_rotor_web', 'gen_rotor_box_ring', 'gen_rotor_rim', 'magnet_n', 'magnet_s', 'brake_disc', 'disc_stud']
OPEN = {}; COAT = {}
R, RI, RM = P.r_rotor_o, P.r_rotor_i, P.r_magnet_i; D0, D1, A0, A1, B0, B1 = (S[k] for k in ('disc0', 'disc1', 'act0', 'act1', 'brake0', 'brake1')); M0 = S['drum0']; SK = P.drum_skin_t; DT = P.rotor_disc_t; RB = P.drum_box_ri; RQ = (R+RI)/2; HD = getattr(P, 'head', None)      # HD: the larger shaft of crew/layout.py, or None: as drawn today
DB, DR, DW, DJ, JT, JA = (HD['disc_bore'], HD['disc_studs'][1], HD['disc_studs'][1], HD['jack'], 2485., 13.125) if HD else (1760, 1900, 2010, 1990, 2470, 11.25); DM, DP = (HD['disc_stud'], 82) if HD else (48, 68)      # end disc: thread of the studs, how far they stand out; bore; circles of studs, dowels, jacking screws, jacking threads; angle of the first of these
RO0, RO1 = RQ-15, RQ+15                                        # outer closing ring of the box
CUTS = (7., 277.); J0 = 15.3; G0 = 2.8; H0 = 4.                # the two cut planes; first rim joint; first rib; first man-hole
rnd = random.Random(15)
AFT = Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)).location; FWD = Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(-1, 0, 0)).location
OUT = Location((0, 0, 0), (-90, 0, 0)); INW = Location((0, 0, 0), (90, 0, 0)); TAN = Location(); NAT = Location((0, 0, 0), (180, 0, 0))
def T(s, r, a, how=TAN, spin=None):
    """a place: x along the shaft, y outwards, z round the shaft; how turns the part's z: aft, forward, outwards, inwards, round"""
    return Location((s, 0, 0), (a, 0, 0))*Location((0, r, 0))*how*Location((0, 0, 0), (0, 0, rnd.uniform(0, 60) if spin is None else spin))
def Tz(s, r, a, z, spin=None): return Location((s, 0, 0), (a, 0, 0))*Location((0, r, z))*Location((0, 0, 0), (0, 0, rnd.uniform(0, 60) if spin is None else spin))
pol = lambda r, a: (r*math.cos(math.radians(a)), r*math.sin(math.radians(a)))
def pos(s): return s if s.volume > 0 else Solid(K._so(s.wrapped.Reversed()))
def ext(outer, inner, h): return pos(K._ext(K._face(outer.wrapped if hasattr(outer, 'wrapped') else outer, *inner), h))
def sector(r0, r1, a0, a1, s0, s1, holes=()):
    """flat ring piece with true arcs and round holes [(r, a, radius)], from s0 to s1"""
    p = lambda r, a: Vector(*pol(r, a), 0); m = (a0+a1)/2
    w = Wire([Edge.make_three_point_arc(p(r0, a0), p(r0, m), p(r0, a1)), Edge.make_line(p(r0, a1), p(r1, a1)), Edge.make_three_point_arc(p(r1, a1), p(r1, m), p(r1, a0)), Edge.make_line(p(r1, a0), p(r0, a0))])
    return ext(w, [hole(q, *pol(r, a)) for r, a, q in holes], (0, 0, s1-s0)).moved(Location((s0, 0, 0))*AFT)
def disc(r0, r1, s0, s1, holes=()): return ext(K._circ(r1), [K._circ(r0)]+[hole(q, *pol(r, a)) for r, a, q in holes], (0, 0, s1-s0)).moved(Location((s0, 0, 0))*AFT)
def ngon(r, n, z=0., x=0., y=0., t=.5): return K._poly([(x+r*math.cos(2*math.pi*(i+t)/n), y+r*math.sin(2*math.pi*(i+t)/n), z) for i in range(n)])
def hole(q, x, y, z=0.):
    """round holes are many-sided when small: there are thousands"""
    return K._circ(q, z, x, y) if q > 45 else ngon(q/math.cos(math.pi/(12 if q < 15 else 16)), 12 if q < 15 else 16, z, x, y)
def cutter(r, z0=-30., z1=30.): return ext(ngon(r, 10, z0), [], (0, 0, z1-z0))
def loft(n, *rz): return pos(Solid.make_loft([Wire(ngon(r, n, z)) for r, z in rz], True))
def hexs(d, L): """light hexagon screw, head on z = 0"""; q = K.AF(d)/3**.5; return loft(6, (d/2, -L), (d/2, -.01), (q, 0), (q, .5*d), (.87*q, .63*d))
def pan(d, L): """light button screw"""; return loft(12, (d/2, -L), (d/2, -.01), (.95*d, 0), (.95*d, .16*d), (.78*d, .4*d), (.4*d, .52*d))
def cap(d, L): """light socket head screw"""; return K._one(loft(12, (d/2, -L), (d/2, -.01), (.76*d, 0), (.76*d, .92*d), (.68*d, d))-ext(ngon(.47*d, 6, .45*d), [], (0, 0, d)))
def wash(d): return ext(ngon(d, 14), [ngon(.55*d, 14)], (0, 0, .17*d))
SEG = dict(zip('0123456789', ('abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abgfcd')))
def digit(c, h):
    """stencilled figure, h high, as thin paint: strokes with the gaps a stencil needs"""
    w, t, g = .56*h, .15*h, .03*h; b = dict(a=(-w/2+g, w/2-g, h/2-t, h/2), g=(-w/2+t+g, w/2-t-g, -t/2, t/2), d=(-w/2+g, w/2-g, -h/2, -h/2+t), b=(w/2-t, w/2, g, h/2-t-g), c=(w/2-t, w/2, -h/2+t+g, -g), f=(-w/2, -w/2+t, g, h/2-t-g), e=(-w/2, -w/2+t, -h/2+t+g, -g))
    return cp([K.cube(*b[k], 0, .4) for k in SEG[c]])
def revsec(pts, a0, a1): return rev(pts, 'X', a1-a0).moved(Location((0, 0, 0), (a0, 0, 0)))
def bar(yz, s0, s1): """straight bar along the shaft, outline in (outwards, round)"""; return ext(K._poly([(s0, y, z) for y, z in yz]), [], (s1-s0, 0, 0))
def side(xy, z0, z1, holes=()): """plate in the plane through the shaft, outline in (along the shaft, outwards)"""; return ext(K._poly([(x, y, z0) for x, y in xy]), [hole(q, x, y, z0) for x, y, q in holes], (0, 0, z1-z0))
def cp(*s): return Compound(children=[q for x in s for q in (x.solids() if hasattr(x, 'solids') else [z for y in x for z in y.solids()])])
def mat(l): t = l.wrapped.Transformation(); return np.array([[t.Value(r, c) for c in range(1, 5)] for r in range(1, 4)])
def frozen(f):
    """a function with its present values: loops go on, the solid is drawn later"""
    return types.FunctionType(f.__code__, f.__globals__, f.__name__, f.__defaults__, tuple(types.CellType(c.cell_contents) for c in f.__closure__ or ())) if isinstance(f, types.FunctionType) else f
BF = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew')))/'genrotor_bounds.json'; BD = {}
SIZES = repr(sorted(getattr(P, 'overrides', {}).items()))+''.join((pathlib.Path(__file__).resolve().parent/f).read_text() for f in ('../cad/params.py', 'kit.py', 'layout.py'))
def bounds(name, f):
    """box of a shape, remembered as long as its drawing stays the same"""
    fp = getattr(sys.modules['__main__'], 'fingerprint', None)
    if not BD and BF.exists(): BD.update(json.loads(BF.read_text()))
    try: k = name+hashlib.sha1((SIZES+fp(f)).encode()).hexdigest()
    except Exception: k = None
    if k not in BD:
        b = f().bounding_box(); v = [b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z]
        if k is None: return v
        BD[k] = v; BF.parent.mkdir(parents=True, exist_ok=True); BF.write_text(json.dumps(BD))
    return BD[k]
def wire_ring(r, q): return K.rev([(r+q*math.cos(t), q*math.sin(t)) for t in [math.pi*(2*i+1)/6 for i in range(6)]])
def pol3(r, a): return (*pol(r, a), 0)

def parts(P, N):
    out = []; rnd.seed(15)
    def add(name, mt, shape, at=None, what='', held='', cut=True, coat=None, rule=None):
        q = dict(group='generator', what=what, held_by=held); shape = functools.lru_cache(None)(frozen(shape))
        if coat: COAT[name] = COAT[name+'_x'] = coat
        if at is None:
            if rule: OPEN[name] = rule
            out.append(Part(name, mt, 'rotor', shape, **q)); return
        b = bounds(name, shape)
        if cut or b[5]-b[4] > 60 or b[3]-b[2] > 200:                # small things on the plane may stay whole, wide groups not
            C = np.array([(x, y, z, 1) for x in b[:2] for y in b[2:4] for z in b[4:6]]); hit = []; rest = []
            for l in at:
                p = C@mat(l).T; g = np.degrees(np.arctan2(p[:, 2], p[:, 1])); d = [(g-c+180) % 360-180 for c in CUTS]
                (hit if any(x.min() < -.002 and x.max() > .002 and np.ptp(x) < 120 for x in d) else rest).append(l)
            if hit: OPEN[name+'_x'] = 'turn'; out.append(Part(name+'_x', mt, 'rotor', lambda: cp([shape().moved(l) for l in hit]), **q))
            at = rest
        if len(at) == 1: OPEN[name] = 'turn'                        # a single one is not left out by itself
        if at: out.append(Part(name, mt, 'rotor', shape, at=at, **q))
    rot = lambda n, a0=0.: [Location((0, 0, 0), (a0+360*k/n, 0, 0)) for k in range(n)]
    inner = (.60, .63, .60); primer = (.44, .49, .46); white = (.82, .83, .82)
    # ---- rim -------------------------------------------------------------------------------------------------------------
    def rim_seg():
        gp = math.degrees(.4/RI); a0, a1 = J0+gp, J0+45-gp; pts = []
        for i in range(25):
            c = math.radians(J0+.9+1.8*i)
            for y, z in ((RI-.15, -66), (RI+8, -66), (RI+8, 66), (RI-.15, 66)): pts.append(Vector(y*math.cos(c)-z*math.sin(c), y*math.sin(c)+z*math.cos(c), 0))
        p = lambda r, a: Vector(*pol(r, a), 0); pts = [p(RI, a0)]+pts+[p(RI, a1)]
        w = Wire([Edge.make_line(u, v) for u, v in zip(pts[:-1], pts[1:])]+[Edge.make_line(pts[-1], p(R, a1)), Edge.make_three_point_arc(p(R, a1), p(R, (a0+a1)/2), p(R, a0)), Edge.make_line(p(R, a0), pts[0])])
        return ext(w, [], (0, 0, B0-D1)).moved(Location((D1, 0, 0))*AFT)
    jl = [J0+45*k for k in range(8)]; ribs = [G0+10*k for k in range(36)]
    # between its thick ends the rim is 70 mm: RT is its outside there. The iron needs about 37 mm for the field, the rest is stiffness, and the wide end flange gives that with less steel
    RT = RI+70; S1, S2, S3, S4 = 4395., 4455., 6335., 6395.; SR = (5028., 5725., 6408.); ml = P.gen_length/2
    foot = lambda x0, x1, top, z: [(x0, R+z), (S1, R+z), (S2, RT+z), (S3, RT+z), (S4, R+z), (x1, R+z), (x1, top), (x0, top)]
    fa = [(a+1.25*j, j) for a in ribs for j in range(1, 8) if min(abs((a+1.25*j-q+180) % 360-180) for q in jl) > .7]
    # five M16 from outside into the base plate of every one of the 400 magnet modules: each stands where a straight socket of 33 mm passes ribs, fins and joint flanges
    PX = (100., 320., 537., 754.5, 980.); far = lambda a, L, rr: min(abs((a-q+180) % 360-180) for q in L)*math.pi/180*rr
    def by(p, k, fins):
        for y in sorted((0, -10, 10, -20, 20, -30, 30, -40, 40, -50, 50), key=lambda y: (abs(y), (y > 0) == (k % 2 == 0))):
            a = p+math.degrees(math.atan2(y, RT))
            if far(a, ribs, RC) >= 47.5 and far(a, jl, RT) >= 77.5 and not (fins and far(a, [q for q, _ in fa], RT) < 28.9): return y
        raise ValueError(f'no place for a pole bolt at {p}')
    RC = 5386.; pm = [(1.8*j, m, tuple(by(1.8*j, k, m or k > 2) for k in range(5))) for j in range(200) for m in (0, 1)]
    pbolt = [(A0+m*ml+x, p, y) for p, m, ys in pm for x, y in zip(PX, ys)]
    dowels = [30*k+a for k in range(12) for a in (8+1/3, 11+2/3, 28+1/3, 31+2/3)]; b36 = [10*i/3 for i in range(108)]
    def rim(k):
        """segment k with all its holes: pole bolts, keeper bars, end stops, both end faces"""
        s = rim_seg().moved(Location((0, 0, 0), (45*k, 0, 0)))-revsec([(S1, R+3), (S1, R), (S2, RT), (S3, RT), (S4, R), (S4, R+3)], J0+45*k-.5, J0+45*k+45.5)
        a0 = J0+45*k; on = lambda a, m=0.: -m < (a-a0) % 360 < 45+m or (a-a0) % 360 > 360-m
        c = [cutter(8.9, -(R-RI)-5, 5).moved(T(x, 0, a, spin=0)*Location((0, R, y))*OUT) for x, a, y in pbolt if on(a)]
        c += [cutter(5.3, -4, 21).moved(T(A0+.5+m*ml+(ml-1)*0+ml*(i+.5)/5, RI, 1.8*j+.9, OUT, 0)) for j in range(200) if on(1.8*j+.9, .1) for m in (0, 1) for i in range(5)]
        c += [cutter(6.3, 0, 26).moved(T(x, 0, 1.8*j, spin=0)*Location((0, RI, z))*OUT) for j in range(200) if on(1.8*j) for x in (A0-34.6, A1+34.6) for z in (-34, 34)]
        c += [cyl(B0-75, B0+5, 18).moved(T(0, RQ, a, spin=0)) for a in b36 if on(a, .3)]+[cyl(B0-101, B0+5, 35.05).moved(T(0, RQ, a, spin=0)) for a in dowels if on(a, .5)]
        c += [cyl(D1-5, D1+80, 12).moved(T(0, 5241, 1.5+3*i, spin=0)) for i in range(120) if on(1.5+3*i, .2)]+[cutter(2.15, -2, 12).moved(T(4293.7, RI, 5*i+.2, OUT, 0)) for i in range(72) if on(5*i+.2)]
        return K._one(s-c)
    for k, nm in ((0, 'rim_segment'), (1, 'rim_segment_b')):
        add(nm, 'steel_painted', lambda: rim(k), at=rot(4), what='back iron of the magnets and outside skin of the machine, rolled and bored, eight segments, 70 mm thick between ends of 127; 25 grooves each take the pole base plates', held='joint flanges with 14 M30 a joint, disc screws', coat=white)
    FR = P.rim_flange_r+150; F0 = B0-P.rim_flange_t; FQ = 5500.
    add('rim_end_flange', 'steel_painted', lambda: cp([sector(R, FR, a+.012, a+44.988, F0, B0, [(FQ, J0+1.25+2.5*i+a-J0, 11) for i in range(18)]+[(5288, g, 13) for g in [r+5 for r in ribs]+[r+360+5 for r in ribs] if a+.5 < g < a+44.5]) for a in jl]), rule='turn', what='outward flange on the open edge, 455 mm wide, keeps the rim round; carries the seal ring; drain holes at its foot', held='weld')
    # flanged joint between box and rim, bolt circle in front
    N1 = 144; f1a = lambda i: G0+1.25+2.5*i
    fh = [(5345, f1a(i), 16.5) for i in range(N1)]+[(5284, r+5, 12) for r in ribs]
    add('front_flange_rim', 'steel_painted', lambda: disc(R, 5400, D1+.3, D1+36, fh), rule='turn', what='flange on the hub side of the rim', held='weld', coat=white)
    add('front_flange_box', 'steel_painted', lambda: disc(R+.2, 5400, D1-36, D1-.3, fh), rule='turn', what='flange round the end disc, bolted to the flange of the rim', held='weld', coat=white)
    add('front_flange_bolt', 'steel_painted', lambda: K.bolt(30, 105), at=[T(D1-41.1, 5345, f1a(i), FWD) for i in range(N1)], what='M30 x 110 round the front of the drum', held='tightened to 1 350 Nm, assumed')
    add('front_flange_washer', 'steel_painted', lambda: K.washer(30), at=[T(D1-36, 5345, f1a(i), FWD, 0) for i in range(N1)]+[T(D1+36, 5345, f1a(i), AFT, 0) for i in range(N1)], what='hardened washer')
    add('front_flange_nut', 'steel_painted', lambda: K.nut(30), at=[T(D1+41.1, 5345, f1a(i), AFT) for i in range(N1)], what='M30 nut')
    # joint flanges along the segments
    F1 = D1+37; jp = lambda z0, z1: side(foot(F1, F0-1, R+118, -.2), z0, z1, [(F1+68+174*i, R+64, 16.5) for i in range(14)])
    add('rim_joint_flange', 'steel_painted', lambda: cp(jp(.4, 30.4), jp(-30.4, -.4)), at=[T(0, 0, a, spin=0) for a in jl], what='pair of flanges along each joint of the rim', held='weld, bolted to each other', coat=white)
    jb = [(s, a) for a in jl for s in [F1+68+174*i for i in range(14)]]
    add('rim_joint_bolt', 'steel_painted', lambda: K.bolt(30, 100), at=[Tz(s, R+64, a, 35.5) for s, a in jb], what='M30 x 100, closes the rim joint', held='tightened to 1 350 Nm, assumed')
    add('rim_joint_washer', 'steel_painted', lambda: K.washer(30), at=[Tz(s, R+64, a, z, 0) for s, a in jb for z in (30.4, -35.5)], what='hardened washer')
    add('rim_joint_nut', 'steel_painted', lambda: K.nut(30), at=[Tz(s, R+64, a, -35.5)*NAT for s, a in jb], what='M30 nut')
    # the belt: ribs every ten degrees with a cap, rings between them, so two rows of pockets; behind it plain panels over the fins, the wind passes under them
    RP = 5400.; rf = lambda t, h: [(-.3, -t-11), (-.3, t+11), (4, t+4), (14, t), (h, t), (h, -t), (14, -t), (4, -t-4)]
    rib = lambda: K._one(bar(rf(10, RC-R), F1, S1).moved(Location((0, R, 0)))+bar(rf(10, RC-RT), S2, S3).moved(Location((0, RT, 0)))+bar(rf(10, RC-R), S4, F0).moved(Location((0, R, 0)))+side(foot(F1, F0, RC, -.3), -10, 10)+side([(F0-230, RC-1), (F0, RC-1), (F0, FR-12), (F0-16, FR-12)], -10, 10))
    add('drum_rib', 'steel_painted', rib, at=[T(0, 0, a, spin=0) for a in ribs], what='rib along the drum, every ten degrees, drawn up to the end flange; welded both sides', held='weld', coat=white)
    PT = 5.; gp_ = math.degrees(5/RP); half = 10-gp_; pans = [(SR[0]+15, SR[1]-15), (SR[1]+15, SR[2]+45)]
    def pscrews(L):
        e = 22; ae = half-math.degrees(12/RP); nx, na = 4, 9; q = [T(e+30+(L-2*e-60)*i/(nx-1), RP+PT, z*ae, OUT, 0) for i in range(nx) for z in (1, -1)]          # along the joints, 17 mm beside the middle of a rib
        return q+[T(x, RP+PT, 2.*i-10, OUT, 0) for i in range(1, na+1) for x in (15, L-15)]
    # threads for them: a panel row ends on every second rib and has its middle on the ones between. ribs[0], ribs[2] ... carry the joints of the first row and the middles of the second
    def cap_holes(m):
        o = []
        for k, (x0, x1) in enumerate(pans):
            for x in ([x0+22+30+(x1-x0-104)*i/3 for i in range(4)] if k == m else (x0+15, x1-15)):
                for z in ((-1, 1) if k == m else (0,)): a = z*(10-half+math.degrees(12/RP)); o.append(cutter(5.2, -17, 9).moved(T(x, RP, a, OUT, 0)))
        return o
    strip = lambda x0, x1: bar([(RC, -30), (RC, 30), (RP-3, 30), (RP, 27), (RP, -27), (RP-3, -30)], x0, x1)
    for m, nm in ((0, ''), (1, '_b')): add('drum_rib_cap'+nm, 'steel_painted', lambda: K._one(strip(F1, SR[2]+41)-cap_holes(m)), at=[T(0, 0, a, spin=0) for a in ribs[m::2]], what='cap strip of a rib, tapped for the screws of the panels', held='weld', coat=white)
    add('belt_front_rib', 'steel_painted', lambda: bar(rf(10, RC-RO1), M0+12, D1-37).moved(Location((0, RO1, 0))), at=[T(0, 0, a, spin=0) for a in ribs], what='rib on the closed end, in line with those of the rim', held='weld', coat=white)
    add('belt_front_rib_cap', 'steel_painted', lambda: strip(M0+12, D1-37), at=[T(0, 0, a, spin=0) for a in ribs], what='cap strip of a rib on the closed end', held='weld', coat=white)
    add('belt_front_ring', 'steel_painted', lambda: disc(RO1, RP, M0-6, M0+11.5, [(RO1+18, r+5, 13) for r in ribs]), rule='turn', what='front ring of the belt, drain hole in every pocket', held='weld', coat=white)
    gr = math.degrees(11/R); gc = math.degrees(30.6/R); gj = math.degrees(31.5/R); jr = [q for q in ribs if any(abs((j-q+180) % 360-180-5) < 4.9 for j in jl)]
    kinds = [('', [q for q in ribs if q not in jr], (0, 10, gr, gr, gc, gc))]
    for u, off in (('a', 2.5), ('b', 7.5)):
        w_ = [q for q in jr if any(abs((j-q+180) % 360-180-off) < .01 for j in jl)]; kinds += [(f'_{u}1', w_, (0, off, gr, gj, gc, gj)), (f'_{u}2', w_, (off, 10, gj, gr, gj, gc))]
    for u, w_, (a_, b_, p_, q_, c_, d_) in kinds:
        mid = (a_+b_)/2+.62
        for v, r_, sr in (('', RT, SR[:2]), ('_r', R, SR[2:])):
            add('rim_ring_web'+u+v, 'steel_painted', lambda: sector(r_, RC, a_+p_, b_-q_, -8, 8, [(r_+20, mid, 12)] if b_-a_ > 4 else []), at=[T(x, 0, a, spin=0) for x in sr for a in w_], what='stiffening ring round the rim, web, fitted between the ribs; drain holes at the foot', held='weld', coat=white)
        for v, xs, hx in (('', SR[1:2], (-30, 30)), ('_end', SR[::2], (30,))): add('rim_ring_cap'+v+u, 'steel_painted', lambda: K._one(sector(RC, RP, a_+c_, b_-d_, -44, 44)-([K.cyl(5.3, 40, -20).moved(T(0, RC, 5, OUT, 0))] if a_ < 4 and b_ > 6 else [])-[cutter(5.2, -17, 9).moved(T(x, RP, q, OUT, 0)) for q in (2, 4, 6, 8) if a_+c_+.1 < q < b_-d_-.1 for x in hx]), at=[T(x, 0, a, spin=0) for x in xs for a in w_], what='cap strip of a stiffening ring, tapped for the screws of the panels', held='weld to the web', coat=white)
    bays = [(SR[0]+12, SR[1]-12), (SR[1]+12, S3-3), (SR[2]+12, F0-4)]
    fin = lambda L, h: bar([(-.3, -12), (-.3, 12), (3.5, 7), (10, 4), (h, 4), (h, -4), (10, -4), (3.5, -7)], 0, L)-side([(-1, h-27), (-1, h+1), (28, h+1)], -9, 9)-side([(L+1, h-27), (L+1, h+1), (L-28, h+1)], -9, 9)
    for k, (x0, x1) in enumerate(bays):
        add(f'rim_fin_{k+1}', 'steel_painted', lambda: fin(x1-x0, R+104-RT if k < 2 else 80), at=[T(x0, RT if k < 2 else R, a, spin=0) for a, j in fa if k < 2 or j != 4], what='cooling fin along the wind, welded both sides: carries the heat of magnets and iron to the air' + (' under the panels' if k < 2 else ''), held='weld', coat=white)
    x0, x1 = bays[2]; L3 = x1-x0
    add('rim_flange_gusset', 'steel_painted', lambda: side([(0, -.3), (L3+4, -.3), (L3+4, 270), (L3-14, 270), (L3-150, 80), (28, 80), (0, 53)], -7, 7), at=[T(x0, R, a, spin=0) for a, j in fa if j == 4], what='gusset between rim and end flange', held='weld', coat=white)
    # panels behind the belt: 20 degrees wide, joints 10 mm, the second row half a panel on
    def panel(L):
        w = 2*RP*math.sin(math.radians(half)); e = 24; hs = pscrews(L)
        k = K._one(K.plate(L, w, 400, 45).moved(T(L/2, RP-200, 0, OUT, 0)) & revsec([(0, RP), (L, RP), (L, RP+PT), (0, RP+PT)], -half, half))
        return k-[cutter(7).moved(l) for l in hs]
    for k, (x0, x1) in enumerate(pans):
        L = x1-x0; pa = [a+10*(k+1) for a in ribs[::2]]
        add(f'drum_panel_{k+1}', 'aluminium', lambda: panel(L), at=[T(x0, 0, a, spin=0) for a in pa], what='panel over the fins, 5 mm: the cooling air stays on the iron; joints 10 mm wide with a rubber strip', held='26 M12 to the caps of ribs and rings', coat=(.80, .81, .80))
        add(f'drum_panel_screw_{k+1}', 'stainless', lambda: cp([pan(12, 18).moved(l) for l in pscrews(L)]), at=[T(x0, 0, a, spin=0) for a in pa], what='M12 x 18 button screws of a panel, in threads of the cap strips', cut=False)
        add(f'drum_joint_strip_{k+1}', 'rubber', lambda: bar([(RP, -4), (RP, 4), (RP+2, 4), (RP+2, -4)], x0+8, x1-8), at=[T(0, 0, a+10, spin=0) for a in pa], what='rubber strip in the joint between two panels', held='glued')
    add('drum_joint_ring', 'rubber', lambda: cp([tube(SR[1]-11, SR[1]+11, RP, RP+2)]), rule='turn', what='rubber strip in the ring joint between the two rows of panels', held='glued')
    # pockets: rows of bolts. On the rim they hold the poles, on the closed end a cover over a hand-hole
    near = lambda a, L, g: min(abs((a-q+180) % 360-180) for q in L) < g
    tip = RI+1.2; wt = .17*16
    for nm, r_, q in (('pole_bolt', RT, [z for z in pbolt if z[0] < S4]), ('pole_bolt_long', R, [z for z in pbolt if z[0] > S4])):
        add(nm, 'steel_painted', lambda: hexs(16, r_+wt-tip), at=[T(s, 0, a, spin=0)*Location((0, r_+wt, y))*OUT for s, a, y in q], what='M16 from outside through the rim into the base plate of a magnet module, five to a module: these bolts hold the magnets', held='thread lock')
    add('pole_bolt_washer', 'steel_painted', lambda: wash(16), at=[T(s, 0, a, spin=0)*Location((0, RT if s < S4 else R, y))*OUT for s, a, y in pbolt], what='washer')
    bal = [19, 20, 21, 5]; hh = [i for i in range(36) if i not in bal]; pk = lambda i: ribs[i]+5
    def hcover(): return K._one(K.plate(350, 620, 400, 40).moved(T(0, RO1-200, 0, OUT, 0)) & revsec([(-300, RO1+3), (300, RO1+3), (300, RO1+15), (-300, RO1+15)], -5, 5))-[cutter(9).moved(l) for l in hbolts()]
    def hbolts(): return [T(x, RO1+15, z, OUT, 0) for x, z in [(x, z) for x in (-145, -48, 48, 145) for z in (-3.1, 3.1)]+[(x, z) for x in (-145, 145) for z in (-1.9, -.64, .64, 1.9)]]
    add('hand_hole_cover', 'steel_painted', hcover, at=[T(3984, 0, pk(i), spin=0) for i in hh], what='curved cover over a hand-hole into the box: weld inspection', held='16 M16', coat=white)
    add('hand_hole_gasket', 'rubber', lambda: K._one(K.plate(346, 616, 400, 38).moved(T(0, RO1-200, 0, OUT, 0)) & revsec([(-300, RO1+.05), (300, RO1+.05), (300, RO1+2.95), (-300, RO1+2.95)], -5, 5)), at=[T(3984, 0, pk(i), spin=0) for i in hh], what='gasket of the hand-hole cover')
    add('hand_hole_bolt', 'steel_painted', lambda: cp([hexs(16, 14).moved(l*Location((0, 0, 2.8), (0, 0, 17*i))) for i, l in enumerate(hbolts())]+[wash(16).moved(l) for l in hbolts()]), at=[T(3984, 0, pk(i), spin=0) for i in hh], what='M16 bolts with washers', cut=False)
    add('hand_hole_handle', 'steel_painted', lambda: K.handle(150), at=[T(3984, RO1+15, pk(i)+z, OUT, 0) for i in hh for z in (-1.1, 1.1)], what='handle on the cover')
    # balance weights on rails in four pockets
    add('balance_rail', 'galvanised', lambda: cp([sector(RO1+.1, RO1+10, -4.4, 4.4, x-22, x+22) for x in (3860, 4110)]+[sector(RO1+10, RO1+46, -4.4, 4.4, x-5, x+5) for x in (3860, 4110)]), at=[T(0, 0, pk(i), spin=0) for i in bal], what='pair of rails for balance weights, only where the drum needs them', held='weld')
    bw = [(i, z) for i, n in ((19, 4), (20, 7), (21, 3), (5, 2)) for z in [(-3+1.05*k) for k in range(n)]]
    add('balance_weight', 'steel_bare', lambda: K._one(K.plate(236, 88, 34, 4)-[K.cyl(9, 90, -20, x) for x in (-85, 85)]), at=[T(3985, RO1+12, pk(i)+z, OUT, 0) for i, z in bw]+[T(3985, RO1+46.2, pk(20)-3+1.05*k, OUT, 0) for k in range(3)], what='balance weight, 6 kg each', held='clamp and two M16')
    add('balance_clamp', 'zinc_flake', lambda: K._one(K.plate(290, 46, 12, 4)-[K.cyl(8.8, 40, -10, x) for x in (-85, 85)]), at=[T(3985, RO1+(47 if not (i == 20 and k_ < 3) else 81), pk(i)+z, OUT, 0) for i in (19, 20, 21, 5) for k_, z in enumerate([q for p_, q in bw if p_ == i])], what='clamp bar across the rails')
    add('balance_bolt', 'zinc_flake', lambda: cp([hexs(16, 14).moved(Location((x, 0, 12))) for x in (-85, 85)]), at=[T(3985, RO1+(47 if not (i == 20 and k_ < 3) else 81), pk(i)+z, OUT, 0) for i in (19, 20, 21, 5) for k_, z in enumerate([q for p_, q in bw if p_ == i])], what='M16 bolts of the clamp', cut=False)
    # lifting points, plates, arrows in the rim's pockets
    lug = lambda: cp(K.plate(250, 130, 16, 14).moved(Location((0, 0, 0), (0, 0, 90))), K.lifting_lug(112).moved(Location((0, 0, 16))))
    la = [pk(i) for i in range(36)]
    add('rim_lifting_lug', 'steel_yellow', lug, at=[T(4615, RT+.2, pk(i)+(1.35 if near(pk(i)-1.25, jl, 1.8) else -1.25), OUT, 0) for i in range(1, 36, 3)], what='lifting lug on its pad: the rotor hangs on four of them, a segment on two', held='weld')
    add('rim_segment_plate', 'aluminium', lambda: K.data_plate(120, 70), at=[T(4615, RT+.4, a, OUT, 90) for a in la[::3]], what='number and weight of the rim segment', held='4 drive screws')
    arrow = lambda: K.prism([(-160, -22), (40, -22), (40, -55), (160, 0), (40, 55), (40, 22), (-160, 22)], 1)
    add('turn_arrow', 'paint_red', arrow, at=[T(5385, RP+PT+.1, a, OUT, -90) for a in la[2::9]], what='arrow: sense of rotation', held='paint')
    # gap to the spinner
    add('drain_plug', 'brass', lambda: cp(K.washer(24), K.bolt(24, 12).moved(Location((0, 0, 4.2)))), at=[T(3772, RO1, r+5+3.9, OUT) for r in ribs], what='drain plug at the front edge of the box: one of them is always lowest')
    add('panel_eye', 'stainless', lambda: K._one(K.eyebolt(12)-K.cyl(20, 60, -73.8)), at=[T(SR[1], RP, a+5, OUT) for a in ribs[::4]], what='eye for a rope, between the panels', held='M12 tapped into the cap of the ring')
    add('spinner_seal', 'rubber', lambda: K._one(tube(3681, 3705, 5188, 5212)-tube(3686, 3700, 5193, 5207)), rule='turn', what='hollow rubber lip that closes most of the gap to the spinner', held='clamp strip')
    add('spinner_seal_strip', 'stainless', lambda: disc(5150, 5187, 3702, 3704.9, [(5168, 2.5*i+.6, 4.5) for i in range(144)]), rule='turn', what='clamp strip of the rubber lip', held='144 M8')
    add('spinner_seal_screw', 'stainless', lambda: pan(8, 18), at=[T(3702, 5168, 2.5*i+.6, FWD) for i in range(144)], what='M8 screws of the clamp strip')
    # ---- poles ------------------------------------------------------------------------------------------------------------
    pc = [1.8*i for i in range(200)]; mod = [(A0+.5, ml-1), (A0+ml+.5, ml-1)]; row = (ml-1)/5; h0, h1 = RI-.25, RM+1.75
    def blocks():
        o = []; c = 1.6
        for i in range(5):
            for z0, z1 in ((-64.3, -.25), (.25, 64.3)): o.append(bar([(h1+c, z0), (h1, z0+c), (h1, z1-c), (h1+c, z1), (h0-c, z1), (h0, z1-c), (h0, z0+c), (h0-c, z0)], i*row+.7, (i+1)*row-.7))
        return cp(o)
    poles = lambda L=pc, da=0: [T(s, 0, a+da, spin=0) for a in L for s, _ in mod]
    for j, nm, w in ((0, 'n', 'north'), (1, 's', 'south')):
        add(f'magnet_block_{nm}', 'magnet', blocks, at=poles(pc[j::2]), what=f'NdFeB blocks, {w} pole to the gap: five rows of two on each pole module, ten rows a pole', held='glued to the base plate, cover over them')
    hx_ = sorted({ys for _, _, ys in pm}, key=lambda q: (sum(map(abs, q)), q))
    for n, ys in enumerate(hx_):
        add('pole_base_plate'+(f'_{n}' if n else ''), 'steel_machined', lambda: bar([(RI+.1, -65.5), (RI+.1, 65.5), (RI+7.9, 65.5), (RI+7.9, -65.5)], .2, ml-1.2)-[cutter(8.5, -2, 12).moved(Location((x-.5, RI, y))*OUT) for x, y in zip(PX, ys)], at=[T(mod[m][0], 0, p, spin=0) for p, m, q in pm if q == ys], what='base plate of a magnet module, magnetic steel, slides in the groove of the rim; five threads', held='five M16 through the rim')
    y0, y1, t = RM+.15, RI-.4, 1.2; za, zb = 64.6, 65.8
    add('pole_cover', 'stainless', lambda: bar([(y0, -zb+2), (y0, zb-2), (y0+2, zb), (y1-t, zb), (y1-t, 78.5), (y1, 78.5), (y1, za), (y0+t+1, za), (y0+t, za-1), (y0+t, -za+1), (y0+t+1, -za), (y1, -za), (y1, -78.5), (y1-t, -78.5), (y1-t, -zb), (y0+2, -zb)], .3, ml-1.3), at=poles(), what='stainless cover, 1.2 mm: keeps the blocks if one breaks, and keeps salt off them', held='its feet lie under the keeper bars')
    add('pole_cover_weld', 'steel_ground', lambda: cp([bar([(y0-.12, -61), (y0-.12, 61), (y0+.02, 61), (y0+.02, -61)], i*row-1.5, i*row+1.5) for i in range(1, 5)]), at=poles(), what='laser weld seam of the cover between two block rows', cut=False, coat=(.36, .30, .24))
    add('keeper_bar', 'bronze', lambda: bar([(y1-t-.3, -13.4), (y1-t-.3, 13.4), (y1-14, 11.5), (y1-22, 9), (y1-22, -9), (y1-14, -11.5)], .6, ml-1.6)-[cutter(5.3).moved(Location((ml*(i+.5)/5, y1-22, 0))*INW) for i in range(5)], at=poles(da=.9), what='wedge bar of aluminium bronze between two poles, presses the feet of the covers down; not magnetic', held='5 M10 into the rim')
    add('keeper_screw', 'steel_bolt', lambda: cp([cap(10, 40).moved(Location((ml*(i+.5)/5, y1-22, 0))*INW) for i in range(5)]), at=poles(da=.9), what='M10 x 40 socket screws of the keeper bar, into the rim; where a bar lies over a joint the thread is cut with both segments bolted together, half in each', held='thread lock', cut=False)
    for d, s, nm in ((-1, A0-.6, 'front'), (1, A1+.6, 'rear')):
        add(f'pole_end_stop_{nm}', 'stainless', lambda: side([(0, RI+7.8), (0, RM+8), (d*3, RM+5), (d*11, RM+5), (d*14, RM+8), (d*14, RI-9), (d*52, RI-9), (d*52, RI+7.8)], -56, 56)-[cutter(6.8, -12, 12).moved(Location((d*34, RI, z))*OUT) for z in (-34, 34)], at=[T(s, 0, a, spin=0) for a in pc], what=f'end stop, {nm} end: the poles cannot creep out', held='2 M12 into the rim')
        add(f'end_stop_screw_{nm}', 'steel_bolt', lambda: cp([hexs(12, 35).moved(Location((d*34, RI-11.1, z))*INW) for z in (-34, 34)]+[wash(12).moved(Location((d*34, RI-9, z))*INW) for z in (-34, 34)]), at=[T(s, 0, a, spin=0) for a in pc], what='M12 screws with washers', cut=False)
        for j, pn, col in ((0, 'n', 'paint_red'), (1, 's', 'paint_blue')):
            add(f'polarity_mark_{pn}_{nm}', col, lambda: K.cyl(13, .5), at=[T(s+d*14.02, RM+27, a, AFT if d > 0 else FWD, 0) for a in pc[j::2]], what=f'dot of paint: {"north" if pn == "n" else "south"} pole', cut=False)
    add('pole_number_plate', 'aluminium', lambda: K.data_plate(64, 34), at=[T(6675, RI-.1, a+.9, INW, 90) for a in pc[::5]], what='number of the pole, every fifth', held='drive screws')
    # ---- closed end: disc, skin, webs --------------------------------------------------------------------------------------
    hr, hR = 3550., 430.; ha = [H0+22.5*i for i in range(16)]; wa = [h+11.25 for h in ha]; sg = [ha[k]+3.6 for k in (1, 6, 10, 14)]
    add('disc_ring', 'steel_machined', lambda: disc(DB, RB, D0, D1, [(DR, 3.75*i, 31 if DM == 56 else 27) for i in range(96)]+[(JT, JA+22.5*i, 33) for i in range(16)]+[(DJ, 16.875+45*i, 13.3) for i in range(8)]+[(DW, 1.875+45*i, 20.05) for i in range(8) if HD]), rule='turn', what='forged middle ring of the end disc, 100 mm: machined faces for the shaft joint, eight tapped holes for the jacking screws', held=f'96 M{DM} to the shaft flange')
    pl = lambda s0, s1, r1: cp([sector(RB, r1, w+.01, w+44.99, s0, s1, [(hr, w+11.25+22.5*i, hR) for i in (0, 1)]) for w in wa[::2]])
    add('disc_plate', 'steel_painted', lambda: pl(D1-DT, D1, R)-[cyl(D1-DT-5, D1+5, 12.5).moved(l) for l in around(120, 5241, phase=1.5)]-[cyl(D1-DT-5, D1+5, 6.6).moved(T(0, 4276, a, spin=0)*Location((0, 0, 62))) for a in sg]-[cutter(2.7, -12, 2).moved(T(0, 0, a, spin=0)*Location((D1, q, 77.05))*AFT) for a in sg for q in range(4420, 5100, 160)]-[cutter(5.3, -20, 2).moved(T(D1, 0, a+dz, spin=0)*Location((0, r, 18))*AFT) for a in ha for dz in (-7.5, -2.5, 2.5, 7.5) for r in range(4100, 5001, 180)], rule='turn', what='end disc, 40 mm, eight pieces welded under the webs, sixteen man-holes', held='weld to the middle ring, 120 M24 to the rim', coat=inner)
    add('box_skin', 'steel_painted', lambda: pl(M0-SK, M0, RO1)-[cutter(4.3, -17, 2).moved(T(M0-SK, 5168, 2.5*i+.6, FWD, 0)) for i in range(144)], rule='turn', what='second skin of the box, 500 mm towards the hub, 25 mm', held='weld to webs and closing rings', coat=(.72, .74, .72))
    for nm, r0, r1 in (('inner', RB, RB+22), ('outer', RO0, RO1)):
        hhc = lambda: [box(3984-105, 3984+105, 5150, 5250, -190, 190).moved(T(0, 0, pk(i), spin=0)) for i in hh]
        add(f'box_ring_{nm}', 'steel_painted', lambda: cp([sector(r0, r1, w+.02, w+44.98, M0, D1-DT) for w in wa[1::2]])-hhc()-[K.cyl(10.8, 60, -50).moved(T(3772, RO1, a+8.9, OUT, 0)) for a in ribs] if nm == 'outer' else cp([sector(r0, r1, w+.02, w+44.98, M0, D1-DT) for w in wa[1::2]]), rule='turn', what=f'{nm} closing ring of the box, rolled', held='weld', coat=inner if nm == 'inner' else white)
    m0, m1, w0, w1 = M0, D1-DT, RB+22, RO0; wh = [(2840, 95), (3300, 130), (3800, 130), (4290, 130), (4740, 115)]; mm = (m0+m1)/2
    web = lambda: side([(m0+30, w0), (m1-30, w0), (m1-9, w0+9), (m1, w0+30), (m1, w1-30), (m1-9, w1-9), (m1-30, w1), (m0+30, w1), (m0+9, w1-9), (m0, w1-30), (m0, w0+30), (m0+9, w0+9)], -7.5, 7.5, [(mm, r, q) for r, q in wh])
    add('box_web', 'steel_painted', web, at=[T(0, 0, a, spin=0) for a in wa], what='radial web between the two skins, with lightening holes and corners cut free for the weld', held='weld all round', coat=primer)
    add('web_hole_ring', 'steel_painted', lambda: cp([K.tube(q-.1, q-10, 60, -30).moved(Location((mm, r, 0))) for r, q in wh]), at=[T(0, 0, a, spin=0) for a in wa], what='rolled rings welded into the lightening holes: no sharp edge, no buckling', held='weld', coat=primer)
    def web_weld():
        o = []
        for z in (1, -1):
            for x, d in ((m0, 1), (m1, -1)): o.append(ext(K._poly([(x, w0+32, z*7.5), (x+d*11, w0+32, z*7.5), (x+d*4.4, w0+32, z*11.9), (x, w0+32, z*18.5)]), [], (0, w1-w0-64, 0)))
            for y, d in ((w0, 1), (w1, -1)): o.append(bar([(y, z*7.5), (y+d*11, z*7.5), (y+d*4.4, z*11.9), (y, z*18.5)], m0+32, m1-32))
        return cp(o)
    add('web_weld', 'steel_painted', web_weld, at=[T(0, 0, a, spin=0) for a in wa], what='fillet welds of a web to skins and closing rings', coat=(.52, .56, .53))
    beads = [(m0, w0, 1, 1), (m1, w0, -1, 1), (m0, w1, 1, -1), (m1, w1, -1, -1), (m1, RO1, -1, 1)]
    add('box_ring_weld', 'steel_painted', lambda: cp([rev([(x, y), (x+dx*12, y), (x+dx*5, y+dy*5), (x, y+dy*12)]) for x, y, dx, dy in beads]), rule='turn', what='fillet welds of the closing rings', coat=(.52, .56, .53))
    sti = lambda r, z0, z1: sector(r-6, r+6, -11.25+math.degrees(8.2/r), 11.25-math.degrees(8.2/r), z0, z1)
    for nm, z0, z1 in (('disc', m1-110, m1), ('skin', m0, m0+110)):
        add(f'{nm}_stiffener', 'steel_painted', lambda: cp([sti(r, z0, z1) for r in (2790, 4130, 4480, 4840)]), at=[T(0, 0, a, spin=0) for a in ha], what=f'curved stiffeners on the inner face of the {nm}, from web to web', held='weld', coat=primer)
    # man-hole tubes and what is in them
    ho = [T(0, hr, a, AFT, 0) for a in ha]; hu = lambda s: [Location((s, 0, 0))*l for l in ho]; pick = lambda L, idx: [L[i] for i in idx]
    add('manhole_tube', 'steel_painted', lambda: K.tube(hR-.1, hR-13, D1-M0+SK-6, 3), at=hu(M0-SK), what='tube from skin to disc: air and people pass, the box stays closed and dry', held='weld at both ends', coat=(.72, .74, .72))
    fi = [i for i in range(16) if i not in (3, 11) and i % 4 != 2]; cv = [i for i in range(16) if i % 4 == 2]; ri = hR-13.2
    add('filter_frame', 'galvanised', lambda: K.rev([(ri, 0), (ri, 70), (ri-3, 70), (ri-3, 3), (ri-32, 3), (ri-32, 0)]), at=pick(hu(M0-SK+40), fi), what='frame of the air filter', held='8 clamps')
    def pleat():
        n = 26; w = 2*(ri-3.5)/n; z = [(-ri+3.5+w*i/2, 8 if i % 2 else 58) for i in range(2*n+1)]
        return K._one(ext(K._poly([(x, -ri, y) for x, y in z+[(x, y+3.5) for x, y in z[::-1]]]), [], (0, 2*ri, 0)) & K.cyl(ri-3.3, 80))
    add('filter_pleats', 'label', pleat, at=pick(hu(M0-SK+40), fi), what='pleated salt and dust filter', held='frame', coat=(.74, .73, .66))
    add('filter_guard', 'galvanised', lambda: cp([wire_ring(r, 2.5) for r in (70, 160, 250, 340, ri-3)]+[K.rod(pol3(20, a), pol3(ri-3, a), 2.5).moved(Location((0, 0, 5.05))) for a in range(0, 360, 45)]), at=pick(hu(M0-SK+34), fi)+hu(D1-12), what='wire guard over the opening', held='clamps')
    add('manhole_cover', 'aluminium', lambda: cp(K._one(K.rev([(0, 0), (hR+48, 0), (hR+48, 7), (hR+40, 8), (hR-30, 8), (hR-45, 13), (0, 13)])-[cutter(6.5).moved(l) for l in K.bolt_circle(hR+26, 16)]), *[K.handle(180).moved(Location((0, y, 12))) for y in (-230, 230)]), at=[T(M0-SK-3, hr, ha[i], FWD, 0) for i in cv], what='cover on a man-hole that is not in use, with two handles', held='16 M12')
    add('manhole_gasket', 'rubber', lambda: K.tube(hR+46, hR+4, 3, 0), at=[T(M0-SK, hr, ha[i], FWD, 0) for i in cv], what='flat gasket')
    add('manhole_cover_bolt', 'stainless', lambda: hexs(12, 10), at=[T(M0-SK-11, hr, ha[i], FWD, 0)*l*Location((0, 0, 0), (0, 0, rnd.uniform(0, 60))) for i in cv for l in K.bolt_circle(hR+26, 16)], what='M12 x 35')
    # disc studs
    sa = [3.75*i for i in range(96)]
    hw = .17*DM+.04
    add('disc_stud', 'steel_bolt', lambda: K.stud(DM, DP+224), at=[T(D1-224, DR, a, AFT) for a in sa], what=f'M{DM} studs, generator rotor to main shaft; torque goes through friction', held='nuts, hydraulic tensioner')
    add('disc_stud_washer', 'zinc_flake', lambda: K.washer(DM), at=[T(D1, DR, a, AFT) for a in sa], what='hardened washer')
    add('disc_stud_nut', 'steel_bolt', lambda: K.nut(DM), at=[T(D1+hw, DR, a, AFT) for a in sa], what=f'M{DM} nut')
    hn = .8*DM+hw; e_, n_, w_ = DP+.1, .75*DM, DM+0.      # end of the stud, side of the nut, rim of the washer
    mk = lambda: side([(e_, -14), (e_+.6, -14), (e_+.6, DM/2+.6), (hn+.6, DM/2+.6), (hn+.6, n_+1), (hw+.6, n_+1), (hw+.6, w_+5), (.6, w_+5), (.6, w_+34), (0, w_+34), (0, w_+4.4), (hw, w_+4.4), (hw, n_+.4), (hn, n_+.4), (hn, DM/2+.1), (e_, DM/2+.1)], -2.5, 2.5)
    add('stud_mark', 'paint_red', mk, at=[Location((D1, 0, 0), (a, 0, 0))*Location((0, DR, 0))*Location((0, 0, 0), (rnd.gauss(0, 14), 0, 0)) for a in sa], what='line of paint over stud, nut, washer and disc: shows if a nut has turned', cut=False)
    add('disc_rim_screw', 'steel_bolt', lambda: K.bolt(24, 110, 'socket'), at=[T(D1-DT, 5241, 1.5+3*i, FWD) for i in range(120)], what='M24 x 120 socket screws, disc to rim', held='tapped holes in the rim')
    va = [a+dz for a in ha for dz in (-7.5, -2.5, 2.5, 7.5)]
    add('fan_vane', 'aluminium', lambda: cp(side([(0, 4060), (34, 4090), (34, 4960), (22, 5010), (0, 5010)], -3, 3), bar([(4060, 3), (5010, 3), (5010, 33), (4060, 33)], 0, 4)-[cutter(5.6).moved(Location((2, r, 18))*AFT) for r in range(4100, 5001, 180)]), at=[T(D1, 0, a, spin=0) for a in va], what='low vanes on the disc: throw the air outwards over the end windings', held='6 M10 each')
    add('fan_vane_screw', 'zinc_flake', lambda: cp([hexs(10, 22).moved(Location((4, r, 18))*AFT) for r in range(4100, 5001, 180)]), at=[T(D1, 0, a, spin=0) for a in va], what='M10 screws of a vane', cut=False)
    # flanges on the stiffeners, sensor cables through the webs, seams, plugs, labels
    for nm, z0, z1 in (('disc', m1-120, m1-110), ('skin', m0+110, m0+120)):
        add(f'{nm}_stiffener_flange', 'steel_painted', lambda: cp([sector(r-35, r+35, -11.25+math.degrees(9/r), 11.25-math.degrees(9/r), z0, z1) for r in (2790, 4130, 4480, 4840)]), at=[T(0, 0, a, spin=0) for a in ha], what=f'flange strip of the stiffeners on the {nm}', held='weld', coat=primer)
    ring_ = lambda r, x, d: rev([(x+d/2*math.cos(t), r+d/2*math.sin(t)) for t in [math.pi*(2*i+1)/10 for i in range(10)]])
    for nm, mt, r, x, d in (('a', 'cable_black', 4262, 3945, 26), ('b', 'cable_black', 4262, 3983, 26), ('c', 'cable_blue', 4262, 4017, 18)):
        add(f'box_cable_{nm}', mt, lambda: ring_(r, x, d), rule='turn', what='sensor cable round the box, through the lightening holes of the webs', held='saddles in the webs and on brackets')
    add('box_cable_saddle', 'plastic_black', lambda: cp(K._one(box(3925, 4037, 4238, 4247, -22, 22)-[cutter(3.5, -60, 5).moved(T(x, 4287, 0, OUT, 11)) for x in (3964, 4002)]), K._one(box(3925, 4037, 4278, 4287, -22, 22)-[cutter(4.4).moved(T(x, 4287, 0, OUT, 11)) for x in (3964, 4002)]), [hexs(8, 45).moved(T(x, 4287, 0, OUT, 11)) for x in (3964, 4002)]), at=[T(0, 0, a+d, spin=0) for a in ha for d in (-7.5, 0, 7.5)], what='clamp round the three sensor cables', held='two M8')
    add('box_cable_bracket', 'galvanised', lambda: K._one(box(3927, 4037, 4228, 4237.8, -20, 20)+box(3932, 3942, 4138, 4229, -20, 20)+box(3932, 4110, 4136.2, 4146, -20, 20)), at=[T(0, 0, a+d, spin=0) for a in ha for d in (-7.5, 0, 7.5)], what='bracket of the cable clamp on the curved stiffener', held='weld')
    bead = lambda x, d, r0, r1: ext(K._poly([(x-d*.45, r0, -d*1.5), (x-d*.45, r0, d*1.5), (x, r0, d*1.5), (x+d*.33, r0, d*.8), (x+d*.42, r0, 0), (x+d*.33, r0, -d*.8), (x, r0, -d*1.5)]), [], (0, r1-r0, 0))
    add('disc_seam_weld', 'steel_painted', lambda: bead(D1, 9, RB+12, RI-4), at=[T(0, 0, a, spin=0) for a in wa[::2]], what='butt weld between two pieces of the end disc', cut=False, coat=(.55, .58, .55))
    add('skin_seam_weld', 'steel_painted', lambda: bead(M0-SK, -9, RB+4, 5135), at=[T(0, 0, a, spin=0) for a in wa[::2]], what='butt weld between two pieces of the skin', cut=False, coat=(.66, .68, .66))
    fil = lambda x, y, dx, dy, q: rev([(x, y), (x+dx*q, y), (x+dx*q*.45, y+dy*q*.45), (x, y+dy*q)])
    add('disc_ring_weld', 'steel_painted', lambda: cp(rev([(D1-.2, RB-14), (D1+4, RB-7), (D1+4, RB+7), (D1-.2, RB+14)]), fil(D1, RI, 1, -1, 13)), rule='turn', what='weld between middle ring and disc, and fillet between disc and rim', coat=(.55, .58, .55))
    add('disc_dowel', 'steel_ground', lambda: K.rev([(0, -155), (18, -155), (20, -152), (20, -5), (18, -3), (9, -3), (9, -45), (0, -45)]) if HD else K.rev([(9, 0), (20, 0), (20, 3), (18, 5), (9, 5)]), at=[T(D1, DW, 1.875+45*i, AFT) for i in range(8)], what=('fitted pin 40 mm between disc and shaft flange, sunk so that the tensioner can stand over it, thread for pulling it' if HD else 'end of a fitted pin between disc and shaft flange, thread for pulling it'), held='pressed in')
    add('jack_plug', 'plastic_red', lambda: K.rev([(0, -20), (32.5, -20), (32.5, 0), (40, 0), (40, 5), (36, 8), (0, 8)]), at=[T(D1, JT, JA+22.5*i, AFT) for i in range(16) if i % 4 != 1]+[T(D0, JT, JA+22.5*i, FWD) for i in range(16) if i % 5 != 2 and not HD], what='plug in a jacking thread')
    add('lifting_eye', 'steel_yellow', lambda: K.eyebolt(48), at=[T(D1, JT, JA+22.5*i, AFT, 90) for i in (1, 9)], what='M48 eye left in a jacking thread')
    add('rotor_data_plate', 'stainless', lambda: K.data_plate(300, 200), at=[T(D1+.2, 2425, a, AFT, 90) for a in (101., 281.5)], what='data plate of the rotor', held='drive screws')
    tr = lambda h: [(-h*.577, -h/3), (h*.577, -h/3), (0, h*2/3)]
    wp = [(D1+.1, 4030, a+z, AFT, 90) for a, z in zip(ha[::2], (6.2, 5.9, 6.3, 6.1, 6, 6.2, 5.8, 6.1))]+[(M0-SK-.1, 4040, a+z, FWD, 90) for a, z in zip(ha[1::2], (6.2, 5.9, 6.3, 6.1, 6, 6.2, 5.8, 6.1))]
    add('magnet_warning', 'label_yellow', lambda: K.prism(tr(150), .6), at=[T(*q) for q in wp], what='sign: strong magnets, keep off with a pacemaker', cut=False)
    add('magnet_warning_sign', 'plastic_black', lambda: K.prism([(-24, -26), (24, -26), (24, 34), (10, 34), (10, -8), (-10, -8), (-10, 34), (-24, 34)], .4, .6), at=[T(*q) for q in wp], what='the magnet drawn on the sign', cut=False)
    add('manhole_number', 'label', lambda: K.label(110, 70), at=[T(M0-SK, 4085, a-2.2, FWD, 90) for a in ha]+[T(D1, 4085, a-2.2, AFT, 90) for a in ha], what='number of the man-hole', cut=False)
    add('manhole_grip', 'steel_yellow', lambda: K.handle(260), at=[T(3990, hr, a, spin=0)*Location((0, 0, 0), (q, 0, 0))*Location((0, 0, -(hR-13.2))) for i, a in enumerate(ha) if i not in cv for q in (90, 270)], what='grip inside the tube of a man-hole', held='2 M10')
    # wireless temperature boxes on the bore, their probes, the cable round the bore
    tb = [6.3+22.5*i+.9*(i % 2) for i in range(16)]                  # with 5.4 more always a gap between two poles
    add('sensor_box', 'plastic_grey', lambda: K.junction_box(62, 84, 34), at=[T(4316, RI-9.05, a+5.4, INW, 0) for a in tb], what='temperature sender, wireless: two probes in the magnets', held='stands on the tails of two end stops, 2 M6')
    add('sensor_aerial', 'cable_black', lambda: cp(K.cyl(4, 9), K.cyl(2.6, 22, 9)), at=[Tz(4305, RI-43.2, a+5.4, 28, 0)*INW for a in tb], what='aerial of the sender')
    add('sensor_lead', 'cable_black', lambda: K.cable([(4347.2, RI-26, 4), (4385, RI-26.6, 2), (A0+62, RI-25.4, 0)], 5), at=[T(0, 0, a+5.4, spin=0) for a in tb], what='probe lead from sender to the gap between two poles, along the keeper bar', held='resin')
    add('bore_cable', 'cable_grey', lambda: ring_(RI-9, 4279, 9), rule='turn', what='search-coil cable round the bore', held='clips every 5 degrees')
    add('bore_cable_clip', 'stainless', lambda: K.p_clip(9), at=[T(4279, RI-K.clip_height(9), 5*i+.2, INW, -90) for i in range(72)], what='clip of the search-coil cable')
    # copper straps over the joints of the segments
    def strap():
        o = [(R+118+h, z) for h, z in ((-66, 36), (-30, 37), (6, 34), (14, 24), (17, 0), (14, -24), (6, -34), (-30, -37), (-66, -36))]; i_ = [(R+118+h, z) for h, z in ((-66, 32.8), (-30, 33.8), (5, 30.8), (11, 22.5), (13.8, 0), (11, -22.5), (5, -30.8), (-30, -33.8), (-66, -32.8))]
        return bar(o+i_[::-1], -18, 18)
    add('bond_strap', 'copper', strap, at=[T(s, 0, a, spin=0) for a in jl for s in (F1+154, F1+502)], what='copper strap over a segment joint, for lightning current', held='bolts of the joint flange', cut=False)
    # figures: segments in the belt, man-holes, lock bores
    fig = {}
    def number(n, h, place, spin):
        t_ = str(n)
        for i, c in enumerate(t_): fig.setdefault((c, h), []).append(place*Location((0, 0, 0), (0, 0, spin))*Location((.72*h*(i-(len(t_)-1)/2), 0, 0)))
    for k in range(8): number(k+1, 150, T(4615, RT+.1, J0+45*k+17.5, OUT, 0), 90)
    for k, a in enumerate(ha): number(k+1, 50, T(M0-SK-.6, 4085, a-2.2, FWD, 0), -90); number(k+1, 50, T(D1+.6, 4085, a-2.2, AFT, 0), -90)
    for k in range(36): number(k+1, 17, T(B1+.6, 5000, 10.*k+1.5, AFT, 0), -90)
    for k in range(36): number(k+1, 60, T(pans[k % 2][0]+90, RP+PT+.1, ribs[k]+17.6, OUT, 0), 90)
    for k in range(0, 96, 4): number(k+1, 26, T(D1+.6, DR+(118 if HD else 132), sa[k]+1.2, AFT, 0)*Location((0, 0, 0), (0, 0, rnd.gauss(0, 6))), -90)
    for (c, h), l in sorted(fig.items()): add(f'figure_{c}_{h}', 'paint_dark', lambda: digit(c, h), at=l, what='painted number: segment, man-hole, panel, stud or lock bore', cut=False)
    # signal boxes over the cables in the box, a feed out to the bore
    add('signal_box', 'cabinet', lambda: K._one(box(3922, 4036, 4236, 4300, -110, 110)-box(3926, 4032, 4240, 4297, -106, 106)-[K.rod((x, 4260.6, -120), (x, 4260.6, 120), q) for x, q in ((3945, 13.7), (3983, 13.7), (4017, 9.7))]), at=[T(0, 0, a, spin=0) for a in sg], what='box where the sensor cables are joined, on the curved stiffener', held='4 M8')
    add('signal_box_lid', 'cabinet', lambda: cp(K.plate(114, 224, 5, 6).moved(T(3979, 4300.1, 0, OUT, 0)), [pan(6, 4).moved(T(3979+x, 4305.1, 0, OUT, 0)*Location((0, y, 0))) for x in (-48, 48) for y in (-100, 0, 100)]), at=[T(0, 0, a, spin=0) for a in sg], what='lid with six screws')
    add('signal_box_gland', 'brass', lambda: cp([K.rev([(d/2+.2, 0), (d/2+4.5, 0), (d/2+4.5, 12), (d/2+2.5, 16), (d/2+.2, 16)]).moved(T(x, 4262, z*math.degrees(math.atan(110.6/4262)), spin=0)*Location((0, 0, 0), (0 if z > 0 else 180, 0, 0))) for d, x in ((26, 3945), (26, 3983), (18, 4017)) for z in (1, -1)]), at=[T(0, 0, a, spin=0) for a in sg], what='round cable glands, slim: the cables lie close')
    add('feed_cable', 'cable_black', lambda: K.cable([(4036.1, 4275, 60), (4150, 4276, 62), (D1+12, 4276, 62), (D1+12, 4330, 62), (D1+12, 5070, 60), (D1+12, RI-20, 60), (D1+12, RI-20, 120)], 12), at=[T(0, 0, a, spin=0) for a in sg], what='feed from the signal box through the disc to the cable round the bore', held='gland in the disc, clips')
    add('feed_gland', 'brass', lambda: cp(K.gland(12).moved(Location((D1, 4276, 62))*AFT), K.gland(12).moved(Location((4036.1, 4275, 60))*AFT)), at=[T(0, 0, a, spin=0) for a in sg], what='gland of the feed cable')
    add('feed_clip', 'stainless', lambda: cp([K.p_clip(12).moved(Location((D1+K.clip_height(12), r, 61))*AFT) for r in range(4420, 5100, 160)]), at=[T(0, 0, a, spin=0) for a in sg], what='clips of the feed cable')
    # plug welds that hold the plates to the webs, yellow edge round the open man-holes
    plug = lambda: K._ext(K._face(K._poly([(x, y, 0) for x, y in K._rr(128, 26, 12.5, 3)])), (0, 0, 1.8))
    pr = [2650+226*k for k in range(12)]
    add('web_plug_weld', 'steel_painted', plug, at=[T(D1, r, a, AFT, 0) for a in wa[1::2] for r in pr if r < RI-70]+[T(M0-SK, r, a, FWD, 0) for a in wa[1::2] for r in pr if r < 5080], what='slot weld through disc or skin into the edge of a web', cut=False, coat=(.62, .65, .62))
    add('manhole_edge', 'label_yellow', lambda: K.tube(hR+26, hR+4, .5, 0), at=[T(D1, hr, a, AFT, 0) for a in ha]+[T(M0-SK, hr, a, FWD, 0) for i, a in enumerate(ha) if i not in cv], what='yellow paint round a man-hole')
    # one stroke of the paint pen over every big bolt
    def stroke(hh, rh, hw, rw, L):
        o = [(rh*.35, hh), (rh, hh), (rh, hw), (rw, hw), (rw, 0), (rw+L, 0)]; q = [(rh*.35, hh+.6), (rh+.6, hh+.6), (rh+.6, hw+.6), (rw+.6, hw+.6), (rw+.6, .6), (rw+L, .6)]
        return ext(K._poly([(x, -2, z) for x, z in o+q[::-1]]), [], (0, 4, 0))
    pen = lambda: rnd.gauss(35, 25)
    add('flange_bolt_mark', 'paint_red', lambda: stroke(24.8, 22.6, 5.1, 30, 16), at=[T(D1-36, 5345, f1a(i), FWD, pen()) for i in range(N1)], what='stroke of paint over bolt, washer and flange: shows if a bolt has turned', cut=False)
    add('joint_bolt_mark', 'paint_red', lambda: stroke(24.8, 22.6, 5.1, 30, 14), at=[Tz(x, R+64, a, 30.4, pen()) for x, a in jb], what='stroke of paint over a bolt of the segment joint', cut=False)
    add('end_bolt_mark', 'label_yellow', lambda: stroke(16.5, 15, 3.4, 20, 12), at=[T(F0, FQ, a, FWD, pen()) for a in [J0+1.25+2.5*i for i in range(144)]], what='stroke of paint over a bolt of the end flange', cut=False)
    # ---- brake disc ---------------------------------------------------------------------------------------------------------
    # twelve pieces. A lock pin pushes on one piece with up to 3.7 MN: four fitted dowels carry that alone, the M36 only clamp. A piece comes off to the rear while the other lock pin holds the rotor, three blades on
    BI = 4640.; bj = 5.; RL = 5044.; bxy = [(x, y) for x in (-32, 32) for y in (-85, 85)]; HB = 100.5
    gapd = lambda r1, a1, r2, a2: math.hypot(r1-r2, 2*math.sqrt(r1*r2)*math.sin(math.radians(a1-a2)/2))
    dh = [(r, 1.5+3*i+(.75 if k % 2 else -.75), 17) for k, r in enumerate((4720, 4790, 4860, 4930)) for i in range(10)]
    dh = [h for h in dh if .5 < h[1] < 29.5 and min(gapd(h[0], h[1]+bj, RL, 10*i) for i in (1, 2, 3)) > HB+17+20]
    def bs():
        s = sector(BI, R, bj+.004, bj+29.996, B0, B1, [(RQ, a, 19.5) for a in b36 if bj < a < bj+30]+[(RL, 10.*i, HB+.1) for i in (1, 2, 3)]+[(r, a+bj, q) for r, a, q in dh])
        c = [cyl(B1-54, B1+5, 29).moved(T(0, RQ, a, spin=0)) for a in b36 if bj < a < bj+30]
        for a in dowels[:4]: c += [cyl(B0-5, B1+5, 35.05).moved(T(0, RQ, a, spin=0)), cyl(B1-15, B1-11, 37).moved(T(0, RQ, a, spin=0))]
        for a in (bj, bj+30): c += [q.moved(T(B1, 5042, a, AFT, 0)*Location((x, y, 0))) for x, y in bxy for q in (K.cyl(13, 110, -105), K.cyl(21, 32, -26))]
        return K._one(s-c)
    add('brake_disc_segment', 'steel_machined', bs, at=rot(12), what='brake disc, twelve pieces, 100 mm, ground on both faces, drilled against dust and heat cracks; three lock holes each', held='four fitted dowels and nine M36 to the rim', coat=(.50, .49, .47))
    add('brake_disc_bolt', 'steel_bolt', lambda: K.bolt(36, 110, 'socket'), at=[T(B1-46, RQ, a, AFT) for a in b36], what='M36 x 110 socket screws, sunk: they press the brake disc on the rim', held='tapped holes in the rim')
    add('brake_disc_washer', 'zinc_flake', lambda: K.tube(28.7, 18.5, 8, 0), at=[T(B1-54, RQ, a, AFT, 0) for a in b36], what='hardened washer in the counterbore')
    add('brake_dowel', 'steel_ground', lambda: K.rev([(3, 0), (33, 0), (35, 3), (35, 183), (33, 185), (10, 185), (10, 145), (3, 145)]), at=[T(B0-100, RQ, a, AFT, 0) for a in dowels], what='fitted dowel 70 mm, half in the brake disc and half in the rim: takes the push of the lock pin and of the brake; threaded M20 to pull it out, bored through so that no air is shut in', held='sliding fit in holes reamed through both together, and a ring in front of it')
    add('brake_dowel_ring', 'steel_bolt', lambda: K._one(K.tube(36.9, 29, 3.8, .1)-K.cube(0, 60, -4, 4, -1, 5)), at=[T(B1-15, RQ, a, AFT, 0) for a in dowels], what='spring ring in a groove: the dowel cannot come out', held='its own spring')
    add('lock_bushing', 'bearing_steel', lambda: K.rev([(80.5, 4), (84.5, 0), (HB, 0), (HB, 100), (84.8, 100), (80.8, 96), (80.5, 70)]), at=[T(B0, RL, 10.*i, AFT, 0) for i in range(36)], what='hardened bushing for the rotor lock pin, 161 mm bore, thirty-six round the disc; the bore opens by 0.3 mm towards the pin housing, so that its edge does not cut', held='shrunk in')
    add('lock_hole_number', 'label_yellow', lambda: K.label(60, 26), at=[T(B1, RL-60, 10.*i+1.5, AFT, 90) for i in range(36)], what='number of the lock hole', cut=False)
    add('brake_joint_plate', 'steel_machined', lambda: K._one(K.plate(130, 260, 36, 10)-[K.cyl(12, 90, -9, x, y) for x, y in bxy]), at=[T(B0, 5042, bj+30*i, FWD, 0) for i in range(12)], what='plate across a joint of the brake disc, on the side of the stator, with four threads', held='4 M24 from behind')
    add('brake_joint_bolt', 'steel_bolt', lambda: K.bolt(24, 109, 'socket'), at=[T(B1-26, 5042, bj+30*i, AFT, 0)*Location((x, y, 0)) for i in range(12) for x, y in bxy], what='M24 x 110 screws of the joint plate, sunk, turned from behind: no hand reaches the front of the disc')
    wear = lambda: sector(4682, 4938, .1, 29.9, 0, .4, dh)
    for nm, s in (('rear', B1), ('front', B0-.4)):
        add(f'brake_wear_track_{nm}', 'steel_ground', wear, at=[Location((s, 0, 0), (bj+30*i, 0, 0)) for i in range(12)], what='bright track where the pads run', coat=(.68, .67, .65))
    add('brake_heat_ring', 'steel_machined', lambda: cp([tube(s, s+.4, r0, r1) for s in (B1, B0-.4) for r0, r1 in ((4664, 4681.5), (4938.3, 4940.4))]), rule='turn', what='straw and brown heat colour beside the track', coat=(.42, .27, .13))
    add('brake_heat_ring_blue', 'steel_machined', lambda: cp([tube(s, s+.4, r0, r1) for s in (B1, B0-.4) for r0, r1 in ((4652, 4663.5), (4940.6, 4942.8))]), rule='turn', what='blue heat colour, further out', coat=(.13, .17, .30))
    # ---- rear face of the end flange: seal ring, toothed ring --------------------------------------------------------------
    def lab():
        q = [(B0, 5330), (B0+10, 5330)]
        for r in (5345, 5420, 5526): q += [(B0+10, r), (B0+92, r), (B0+94, r+3), (B0+94, r+6), (B0+10, r+6)]
        return revsec(q+[(B0+10, 5550), (B0, 5550)], .02, 14.98)-[cutter(11.5).moved(T(B0, FQ, 1.25+2.5*i, AFT, 0)) for i in range(6)]
    add('seal_labyrinth', 'aluminium', lab, at=rot(24, J0), what='labyrinth ring on the turning side, three lips towards the seal on the nacelle', held='144 M20 through the end flange', coat=(.66, .67, .68))
    ea = [J0+1.25+2.5*i for i in range(144)]
    add('end_flange_bolt', 'zinc_flake', lambda: K.bolt(20, 95), at=[T(F0-3.6, FQ, a, FWD) for a in ea], what='M20 x 100 round the rear of the drum, clamps the labyrinth ring')
    add('end_flange_washer', 'zinc_flake', lambda: wash(20), at=[T(F0, FQ, a, FWD, 0) for a in ea]+[T(B0+10, FQ, a, AFT, 0) for a in ea], what='washer')
    add('end_flange_nut', 'zinc_flake', lambda: K.nut(20), at=[T(B0+13.5, FQ, a, AFT) for a in ea], what='M20 nut')
    def teeth():
        n = 45; q = []; p = lambda r, a: Vector(*pol(r, a), 0)
        for i in range(n):
            for r, k in ((5302, 0), (5302, .28), (5318, .34), (5318, .72), (5302, .78)): q.append(p(r, .02+44.96*(i+k)/n))
        q.append(p(5302, 44.98))
        w = Wire([Edge.make_line(u, v) for u, v in zip(q[:-1], q[1:])]+[Edge.make_line(q[-1], p(5272, 44.98)), Edge.make_three_point_arc(p(5272, 44.98), p(5272, 22.5), p(5272, .02)), Edge.make_line(p(5272, .02), q[0])])
        return ext(w, [], (0, 0, 12)).moved(Location((B0, 0, 0))*AFT)
    add('speed_ring', 'steel_machined', teeth, at=rot(8, J0), what='toothed ring for the speed pick-ups, 360 teeth', held='screws', coat=(.55, .55, .5))
    add('speed_ring_screw', 'stainless', lambda: cap(8, 9), at=[T(B0+12, 5286, J0+3.75/2+3.75*i, AFT) for i in range(96)], what='M8 screws')
    return out
