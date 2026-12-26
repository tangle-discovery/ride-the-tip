"""Turning tool: turns the rotor by one lock hole (10 degrees) at a stroke while one or two blades are still missing. A TOOL: it leaves after the third blade, so it is not one of the machine's modules.
Drawn into its own folder, never into mod/ of the machine:   CREW_DIR=~/scratch/crew/tools python crew/turner_test.py   (draws, then tests it against the machine)
Four cylinders stand behind the brake disc, each hung on a stator.turner_mount (welded to the stator disc, stays). Units 0, 1, 2, 3 at the mounts 15, 195, 75, 255 degrees (0 up, + to port).
Units 0 and 1 push while 2 and 3 pull, and the other way round. Each grips two neighbouring lock holes (r 5044, every 10 degrees) with a shoe. Drawn at one end of the stroke: 0 and 1 are out, 2 and 3 are in.
Kinds with _a belong to units 0 and 1, with _b to 2 and 3. While the shoes go back by a hole the machine's own two lock pins (90 and 270 degrees) hold the rotor.
Where the tool is left while people are in the hub: the missing or heavy side must push the DRAWN-OUT pair in, then the oil shut in stands at 630 to 650 bar in the worst case; the other way round it reaches 748 of 700 (analysis/strength/turner_hold.py).
  End A (as drawn, stroke 0: units 0 and 1 out): when the blades that are on pull the starboard side down.   End B (stroke 10: units 2 and 3 out): when they pull the port side down.
  With blades 1, 2, 3 brought in level on starboard at turn 90, 330, 210: blade 1 on, 21.5 MN m to starboard, A. At 330 blade 1 alone pulls 10.8 to port, blades 1 and 2 together 10.8 to starboard; either end does (about 450 bar the wrong way round), A is the one to use.
  At 210 blades 1 and 2 pull 21.5 to port until blade 3 is bolted, B. Taking a blade out on starboard leaves the other two pulling to port, B.
Sizes: analysis in LOADS below, everything else assumed. Millimetres; frame as in stator.py: x along the shaft (aft), y to port, z = radius, at(phi) carries it round."""
import math, os
from build123d import *
from lib import Part
import kit
from kit import _poly, _face, _ext, _all, _one, _so, bolt
from stator import at, cube, tap, tubehose, AFT
REPLACES = []; OPEN = {}; COAT = {}
ALONG_STROKE = float(os.environ.get('TURNER_STROKE', 0))                  # only for the test: degrees the rotor has been turned on (10 = whole stroke, the lock holes agree again)
PITCH, OFF = 10., 1.                                                       # degrees between lock holes; eye so far outside the near hole
UNITS = ((15, 1, 26.-ALONG_STROKE), (195, 1, 26.-ALONG_STROKE), (75, -1, 16.+ALONG_STROKE), (255, -1, 16.+ALONG_STROKE))      # mount, way round, angle from mount to eye as drawn (16 drawn in, 26 out)
S0, RF, RC, RL = 6948., 4780., 4800., 5044.                               # plane of the cylinders; radii of the two eyes and of the lock holes
BORE, OD, ROD, PIN = 180., 230., 110., 110.; P0 = 1060.                   # eye of the rod to the front of the piston
BM0, BM1 = 6920., 7080.                                                 # the shoe's beam, along the shaft
LOADS = dict(blade=72809, arm=30.17, wind=14.4, chord2=24967.8)           # kg; m from the axis; m/s in a gust (12 mean, factor 1.2); integral of chord x radius of the blade, m3 (cad/data/blade_structure.json)
def chord(t): return math.sqrt((RC*math.sin(t))**2+(RC*math.cos(t)-RF)**2)
def loads(p=70.):
    """moments in MN m and forces in MN"""
    w = LOADS['blade']*9.81*LOADS['arm']/1e6; v = .5*1.225*LOADS['wind']**2*LOADS['chord2']/1e6; push = p*math.pi/4*BORE**2/1e6; pull = p*math.pi/4*(BORE**2-ROD**2)/1e6; o = []
    for d in (0, 3, 7, 10):                                                # both pairs along the stroke: one goes from 16 to 26 degrees while the other goes from 26 to 16
        m = 0
        for t, f in ((math.radians(16+d), push), (math.radians(26-d), pull)): m += 2*f*RF*RC*math.sin(t)/chord(t)/1e3
        o.append(m)
    return dict(weight=w, wind=v, need=w+v, push=push, pull=pull, turns=o)
def hull(P):
    P = sorted(set((round(a, 3), round(b, 3)) for a, b in P)); h = []
    for Q in (P, P[::-1]):
        k = []
        for p in Q:
            while len(k) > 1 and (k[-1][0]-k[-2][0])*(p[1]-k[-2][1])-(k[-1][1]-k[-2][1])*(p[0]-k[-2][0]) <= 0: k.pop()
            k.append(p)
        h += k[:-1]
    return h
def circ(y, r, R, n=36): return [(y+R*math.cos(2*math.pi*i/n), r+R*math.sin(2*math.pi*i/n)) for i in range(n)]
def slab(x0, x1, P): s = _ext(_face(_poly([(x0, y, r) for y, r in P])), (x1-x0, 0, 0)); return s if s.volume > 0 else Solid(_so(s.wrapped.Reversed()))
def turn(P, a): a = math.radians(a); return [(y*math.cos(a)+r*math.sin(a), r*math.cos(a)-y*math.sin(a)) for y, r in P]
def rx(y, r, x0, x1, R): return kit.rod((x0, y, r), (x1, y, r), R)
ALONG = Location((0, 0, 0), (-90, 0, 0))                                  # z of a turned part to y
def parts(P_, N):
    out = []
    def add(name, mat, shape, where, what, held='', node='stator', coat=None):
        out.append(Part(name, mat, node, shape, at=where, what=what, held_by=held, group='turner'))
        if coat: COAT[name] = coat
    rot = dict(node='rotor')
    # ---- where: mounts, eyes, axes
    CY, EY, ROD_, HO = [], [], [], []
    for m, d, t in UNITS:
        e = m+d*t; h = e-OFF*d; a, b = math.radians(m), math.radians(e); y0, z0, y1, z1 = RF*math.sin(a), RF*math.cos(a), RC*math.sin(b), RC*math.cos(b); al = math.degrees(math.atan2(z1-z0, y1-y0))
        flip = Location() if d > 0 else Location((0, 0, 0), (0, 180, 0))*Location((0, 0, 0), (0, 0, 180)); CY.append(Location((S0, y0, z0), (al, 0, 0))); ROD_.append(Location((S0, y1, z1), (al, 0, 0))); EY.append(at(e, 0, 0)); HO.append(h)
    # ---- cylinder: local y from the eye at the mount to the rod
    def body():
        s = _one(kit.rev([(0, 150), (105, 150), (115, 160), (115, 1172), (0, 1172)]).moved(ALONG)-kit.cyl(BORE/2, 1082, 190).moved(ALONG))
        s = _one(s+slab(-45, 45, [(95*math.cos(math.radians(k)), 95*math.sin(math.radians(k))) for k in range(90, 271, 15)]+[(151, -95), (151, 95)])-rx(0, 0, -60, 60, 55.4))
        for y in (206, 1122): s = _one(s+cube(95, 128, y-40, y+40, -32, 32)-kit.rod((80, y, 0), (140, y, 0), 7)-[tap(10, -16, 3).moved(Location((128, y+a, b))*AFT) for a in (-26, 26) for b in (-20, 20)])
        return s
    add('turner_cylinder', 'steel_yellow', body, CY, 'hydraulic cylinder of the turning tool, bore 180 mm, 700 bar')
    VB = [(y+a, b) for y in (206, 1122) for a in (-26, 26) for b in (-20, 20)]
    def check(): return group_([_one(cube(128.1, 168.1, y-40, y+40, -32, 32)-kit.rod((120, y, 0), (180, y, 0), 7)-[kit.rod((120, y+a, b), (180, y+a, b), 5.5) for a in (-26, 26) for b in (-20, 20)]) for y in (206, 1122)])
    add('turner_check', 'steel_machined', check, CY, 'check valve on each port of the cylinder: no oil leaves until the pump asks for it, so the cylinder holds the rotor even with its hoses cut', 'four M10 each')
    add('turner_check_bolt', 'zinc_flake', lambda: group_([bolt(10, 55, 'socket').moved(Location((168.1, y, z))*AFT) for y, z in VB]), CY, 'M10 screws of the check valves', 'thread in the port block')
    add('turner_gland', 'steel_machined', lambda: _one(kit.rev([(55.6, 1128), (89.8, 1128), (89.8, 1172.1), (112, 1172.1), (112, 1190), (55.6, 1190)]).moved(ALONG)), CY, 'gland with the seals of the rod', 'screwed into the cylinder')
    def rod():
        s = kit.rev([(0, -P0-80), (89.7, -P0-80), (89.7, -P0), (55, -P0), (55, -118), (0, -118)]).moved(ALONG); return _one(s+slab(-45, 45, hull(circ(0, 0, 98)+[(-119, -55), (-119, 55)]))-rx(0, 0, -60, 60, 55.4))
    add('turner_rod', 'steel_ground', rod, ROD_, 'rod 110 mm with its piston and eye, one forging of 42CrMo4')
    def eyepin(): return kit.rev([(0, 0), (52, 0), (55, 5), (55, 200), (95, 200), (95, 213), (93, 215), (0, 215)]).moved(Location((6846.1, 0, 0))*AFT)
    EB = [(66, 45), (-66, -45)]
    ep = lambda: _one(eyepin()-[tap(12, 190, 225, 8, .55).moved(Location((6846.1, y, z))*AFT) for y, z in EB]-tap(16, 180, 225).moved(Location((6846.1, 0, 0))*AFT))
    PM = [at(m, 0, RF) for m, d, t in UNITS]; PE = [at(m+d*t, 0, RC) for m, d, t in UNITS]
    eb = lambda: group_([bolt(12, 30).moved(Location((7061.1, y, z))*AFT) for y, z in EB])
    add('turner_eye_pin', 'steel_ground', ep, PM, 'pin 110 mm through the eye of the cylinder and its mount', 'two M12'); add('turner_eye_bolt', 'zinc_flake', eb, PM, 'M12 bolts that keep the pin at the mount, two each')
    add('turner_rod_pin', 'steel_ground', ep, PE, 'pin 110 mm through the eye of the rod and the shoe', 'two M12', **rot); add('turner_rod_bolt', 'zinc_flake', eb, PE, 'M12 bolts that keep the pin at the shoe, two each', **rot)
    DB = [(y, z) for y in (-95, 95) for z in (-72, 72)]+[(-115, 0), (115, 0)]        # six M16: a socket of 33 mm goes between head and cylinder
    # ---- shoe: hole 1 at 0 degrees, hole 2 at -PITCH d, eye at +OFF d
    LE = [(OFF, 60, 5200), (-PITCH, -95, 5160)]                             # seats of the two eye bolts: clear of the narrow section over each pin
    def shoe(d):
        H = [turn([(0, RL)], 0)[0], turn([(0, RL)], -PITCH*d)[0]]; E = lambda Q: turn([(y*d, r) for y, r in Q], OFF*d); s = slab(6838, 6898, hull(circ(*H[0], 92)+circ(*H[1], 92)))+slab(6838, 6898, hull(E(circ(0, RC, 105)+[(-110, RC), (-110, 5060), (105, 5060)])))+slab(6838, 6898, hull(circ(*H[0], 92)+E([(-105, 4915), (-105, 5060)])))
        s = s+slab(6890, 7046, hull(E([(-105, 4915), (-105, 5060), (105, 5060), (105, 4915)])))+slab(6996, 7046, hull(E(circ(0, RC, 105)+[(-105, 5060), (105, 5060)])))
        for k in (0, -PITCH*d): s = s+cube(6890, 6948, -132, 132, 4953, 5136).moved(at(k))
        # the beam behind the plate carries the moment between the pins: over the cylinder drawn in (r 4880) and behind the seal's carrier (s 6914), so it may be higher than the plate
        top = [turn([(y*d, r)], a*d)[0] for a, Q in ((0, [(-132, 4890), (-60, 5230), (60, 5230)]), (-PITCH, [(-140, 4925), (-140, 5165), (100, 4905), (0, 5190)]), (OFF, [(-100, 4912), (105, 4912), (105, 5200)])) for y, r in Q]
        s = _one(s+slab(BM0, BM1, hull(top)))-slab(BM0+40, BM1-40, hull([turn([(y*d, r)], a*d)[0] for a, y, r in ((0, -140, 4935), (0, -140, 5180), (-PITCH, 140, 4945), (-PITCH, 140, 5150))]))
        s = s-[rx(*h, 6800, 7200, 80.4) for h in H]-rx(*E([(0, RC)])[0], 6800, 7100, 55.5)-[tap(16, -45, 3).moved(at(k, BM1, RL+z, y)*AFT) for k in (0, -PITCH*d) for y, z in DB]-[tap(12, -28, 3).moved(at(OFF*d, 7046, RC+z, y)*AFT) for y, z in EB]-[c for a, y, r in LE for c in (cube(6972, 7028, y*d-28, y*d+28, r, r+100).moved(at(a*d)), tap(20, -40, 3).moved(at(a*d, 7000, r, y*d)))]
        return _one(s)
    A, B = [at(h) for h in HO[:2]], [at(h) for h in HO[2:]]
    for n, d, w in (('a', 1, A), ('b', -1, B)): add(f'turner_shoe_{n}', 'steel_yellow', lambda d=d: shoe(d), w, 'shoe that grips two lock holes of the brake disc', **rot)
    HH = [at(h-k*d) for h, (m, d, t) in zip(HO, UNITS) for k in (0, PITCH)]
    add('turner_shoe_eye', 'galvanised', lambda: kit.eyebolt(20), [at(h+a*d, 7000, r, y*d) for h, (m, d, _) in zip(HO, UNITS) for a, y, r in LE], 'eye bolts M20 to lift the shoe, two each', **rot)
    add('turner_pad', 'bronze', lambda: kit.rev([(83, 0), (91.5, 0), (91.5, 6.6), (83, 6.6)]).moved(Location((6831.3, 0, RL))*AFT), HH, 'ring on which the shoe rests on the disc', 'sunk screws from behind', **rot)
    add('turner_pin', 'steel_ground', lambda: _one(kit.rev([(0, -32), (40, -32), (40, -28), (52, -28), (52, 0), (74, 0), (80, 8), (80, 272), (0, 272)])).moved(Location((6728, 0, RL))*AFT), HH, 'pin 160 mm in a lock hole of the brake disc', **rot)
    def jaws(): r = kit.rev([(52.3, 0), (90, 0), (90, 21), (88, 23), (52.3, 23)]); return group_([ring(r, a) for a in (0, 120, 240)]).moved(Location((6704.6, 0, RL))*AFT)
    def ring(r, a): w = _ext(_face(_poly([(0, 0, -5), *[(150*math.cos(math.radians(a+k)), 150*math.sin(math.radians(a+k)), -5) for k in (4, 40, 80, 116)]])), (0, 0, 40)); w = w if w.volume > 0 else Solid(_so(w.wrapped.Reversed())); return _one(r & w)
    add('turner_jaw', 'steel_machined', jaws, HH, 'three jaws that open behind the disc, so that the pin cannot slip out', 'cone in the pin', **rot)
    add('turner_pin_drive', 'steel_painted', lambda: _one(_one(cube(BM1+.2, BM1+24, -132, 132, RL-91, RL+91)+rx(0, RL, BM1+22, 7165, 96))-rx(0, RL, BM1-9, 7146, 80.5)-[tap(16, -5, 30, 8, .55).moved(Location((BM1, y, RL+z))*AFT) for y, z in DB]), HH, 'cylinder that pushes the pin in and draws it out', 'six M16', coat=(.05, .06, .07), **rot)
    add('turner_pin_bolt', 'zinc_flake', lambda: group_([bolt(16, 58).moved(Location((BM1+24, y, RL+z))*AFT) for y, z in DB]), HH, 'M16 bolts of the pin cylinder, six each', **rot)
    # ---- pump on the upper walkway, port side, and its hoses: two a cylinder, along the rear of the generator to 66 degrees, over the rail
    c6, s6 = math.cos(math.radians(6)), math.sin(math.radians(6)); lev = lambda x, y, z: (x*c6-z*s6, y, x*s6+z*c6); LV = Location(lev(8920, 4430, -154))*Location((0, 0, 0), (0, -6, 0)); ZC = 560.
    add('turner_pump', 'paint_red', lambda: group_([_one(cube(0, 620, -250, 250, 60, 380)-[kit.cyl(8.1, 40, 345, x, y) for x in (30, 590) for y in (-220, 220)]), *[cube(x, x+60, -250, 250, 0.2, 59.8) for x in (20, 540)], kit.cyl(90, 260, 380.2, 480, 120), kit.cyl(60, 90, 640.4, 480, 120), cube(296, 386, -200, 200, 380.2, 470)]+[kit.eyebolt(16).moved(Location((x, y, 380.2))) for x in (30, 590) for y in (-220, 220)]), [LV], 'electric pump of the turning tool with its tank, 700 bar')
    add('turner_valve', 'steel_machined', lambda: _one(cube(40, 110, -240, 240, 380.2, ZC-28)), [LV], 'valve block: which pair pushes and which pulls; each cylinder is held by its own check valves', 'on the tank')
    add('turner_gauge', 'steel_machined', lambda: kit.gauge().moved(Location((200, -160, 380.2))), [LV], 'gauge of the pressure')
    def port(u, y): (m, d, q), l = UNITS[u], CY[u]*Location((168.2, y, 0)); p = l.position; return (p.X, p.Y, p.Z)
    pol = lambda s, a, r: (s, r*math.sin(math.radians(a)), r*math.cos(math.radians(a)))
    def way(u, n):
        """hose n (0 near the mount) of unit u: from its port aft, round, over the rail and down into the valve block"""
        p = port(u, (206, 1122)[n]); a = math.degrees(math.atan2(p[1], p[2])) % 360; s = 7210.; q = [p]
        if u == 2: slot = (7, 2)[n]; q += [(s+40, p[1], p[2])]
        else:
            r = 4640.+28*(n if u != 1 else 1-n); s += 28*(u == 1); end = 60. if u == 0 else 66.+2*(u == 1); slot = {0: n, 3: 3+n, 1: 6-n}[u]; w = 1 if end > a else -1; k = end-9*w*math.floor(abs(end-a-4*w)/9); q += [(s, p[1], p[2]), pol(s, k, r-45*(u == 3))]; low = lambda k: r-45*(u == 3 and k > 190)      # below the ports of unit 1; both hoses of a unit bend at the same angles, or their chords would cross
            while abs(end-k) > 9.1: k += 9*w; q.append(pol(s, k, low(k)))
            q += [pol(s, end, r)]
        y = 4220+60*slot; q += [lev(8620, y, 1050), lev(8995, y, 1050), lev(8995, y, ZC-154-27.8)]; return q
    for u in range(4): add(f'turner_hose_{u}', 'hose_black', lambda u=u: group_([tubehose(way(u, n), 22, 110) for n in (0, 1)]), [Location()], f'high pressure hoses of cylinder {u+1}, out and back')
    add('turner_hose_strap', 'galvanised', lambda: _one(cube(7194, 7256, -8, 8, 4624, 4684)-cube(7197, 7253, -9, 9, 4627, 4681)+cube(6960, 7196, -40, -34, 4624, 4650)+cube(7194, 7197, -40, 8, 4624, 4650)), [at(a) for a in (94.5, 106.5, 127.5, 142.5, 163.5, 184.5)], 'brackets that carry the hoses on the arms of the seal', 'hooked on the arm')
    return out
def group_(q): return _all(*q)
SPAN = 2*RL*math.sin(math.radians(PITCH/2))                              # between the two pins of a shoe, 879 mm
def strength(fy=690.):
    """What the lock pins, their housings, the mounts and the shoes see, with 1.1 on the moment. fy: mounts and lock housings are S690. Elastic sections; forces N, mm"""
    L = loads(); need = L['need']*1.1; pi = math.pi; r = {}
    F = need*1e9/2/RL; d, gap, l = 160., 20., 218.; e = 50+gap+l/2; M = F*e; k = (4*M+math.sqrt(16*M*M+4*l*l*F*F))/(2*l*l); W = pi*d**3/32
    r['lock pin, force MN'] = (F/1e6, None); r['lock pin, shear'] = (F/(pi*d*d/4), .6*900/1.25); r['lock pin, bending'] = (F*(50+gap+F/k/2)/W, 1.5*700); r['lock bore of the disc, pressure'] = (F/d/100, 1.5*355); r['lock housing, pressure behind the bushing'] = (k/176, 1.5*690.)
    sec = lambda n: 2*138*50*190**2+2*50**3*138/12+n*40*330**3/12
    r['lock housing, bending over the foot (r 4528)'] = (F*(RL-4528)*215/sec(2), 690.); a = 2*204*50*190**2+2*40*330**3/12; r['lock housing, bending at r 4700'] = (F*(RL-4700)*215/a, 690.)
    ring = lambda b, h, t: t*(2*b*(h/2)**2+2*b**3/12+2*h*(b/2)**2+2*h**3/12)
    b, h, t = 760., 123., 45.; tau = F*(RL-4466.5)*math.hypot(b, h)/2/ring(b, h, t)+F/(2*(b+h)*t); r['lock housing, weld on the disc'] = (tau*math.sqrt(3), 355.)
    left = 1-44/117.; J = left*b*h*(b*b+h*h)/12; r['lock housing, foot between the slots of the straps'] = ((F*(RL-4466.5)*math.hypot(b, h)/2/J+F/(left*b*h))*math.sqrt(3), 690.)
    P = L['push']*1e6; b, h, t = 530., 123., 35.; tau = P*(RF-4466.5)*math.hypot(b, h)/2/ring(b, h, t)+P/(2*(b+h)*t); I = t*(2*b**3/12+2*h*(b/2)**2); s = P*(S0-6759.8)*b/2/I+.21*P*(S0-6759.8)/(b*h*h/6); r['mount, weld on the disc, 700 bar'] = (math.hypot(s, tau*math.sqrt(3)), 355.)
    J = left*b*h*(b*b+h*h)/12; r['mount, foot between the slots of the straps'] = (math.hypot((P*(RF-4466.5)*math.hypot(b, h)/2/J+P/(left*b*h))*math.sqrt(3), P*(S0-6792)*6/(left*h*b*b)), fy)
    r['mount, cheek over the block'] = (P/2*(RF-4650)*100/(50*200**3/12), fy); r['pin of the cylinder, shear'] = (P/2/(pi*PIN**2/4), .6*900/1.25); r['pin of the cylinder, bending'] = (P/8*(90+4*3+2*50)/(pi*PIN**3/32), 1.5*650)
    V = P*(RL-RC)+0*P; q = V/SPAN; Q = math.hypot(P/2, q+.1*P); r['shoe pin, force MN'] = (Q/1e6, None); r['shoe pin, bending'] = (Q*(50+8+15)/W, 1.5*650); r['shoe pin, pull along the pin MN'] = (P*(S0-6779.8)/SPAN/1e6, None)
    r['bolts of a pin cylinder, pull, M16 10.9'] = (P*(S0-6779.8)/SPAN/6/157, .9*1000/1.25)
    r['cylinder wall'] = (math.sqrt(3)*70*(OD/2)**2/((OD/2)**2-(BORE/2)**2), 690.)
    n = 400; x = [i*chord(math.radians(26))/n for i in range(n+1)]                          # rod drawn out: buckling, pinned at both eyes, by power iteration
    I = [pi/64*(OD**4-BORE**4) if u < 1192 else pi/64*ROD**4 for u in x]; w = [math.sin(pi*i/n) for i in range(n+1)]; H = x[1]
    for _ in range(40):
        c = [a/(210e3*i) for a, i in zip(w, I)]; v = [0.]*(n+1); s = 0.
        g = [0.]*(n+1)
        for i in range(1, n+1): g[i] = g[i-1]+(c[i-1]+c[i])/2*H
        for i in range(1, n+1): v[i] = v[i-1]+(g[i-1]+g[i])/2*H
        v = [v[n]*i/n-a for i, a in enumerate(v)]; m = max(v); w = [a/m for a in v]
    r['rod drawn out, buckling, push against critical MN'] = (P/1e6, 1/m/1e6)
    # do both lock pins carry alike? the play is the same at both, so only the error of place counts: 0.2 mm between two holes of the disc and 0.1 mm in setting the bushings (assumed)
    E, G = 210e3, 81e3; a = 101.; Ip = pi*d**4/64; give = F*a**3/3/E/Ip+F*a*4/3/G/(pi*d*d/4)+F*516**3/3/E/(2*204*50*190**2+2*40*330**3/12)+F*516*1.2/G/(2*40*330); more = F/give*.3/2; r['one pin carries more than the other half, part'] = (more/F, None); r['the same with 4 mm (play not set, old way), part'] = (min(1, F/give*4/2/F), None)
    return L, need, r
if __name__ == '__main__':
    L, need, r = strength(); print(f"blade level {L['weight']:.1f} MN m, wind {L['wind']:.1f} ({L['wind']/L['weight']:.0%}: 12 m/s mean, gust factor 1.2, lift coefficient 1 along the whole blade), needed {L['need']:.1f}; the four cylinders at 700 bar turn {min(L['turns']):.1f}; strength with 1.1: {need:.1f}")
    for k, (a, b) in r.items(): print(f'{k:55s} {a:8.2f}'+(f' of {b:7.1f}  {a/b:.0%}' if b else ''))
