"""Bedplate, yaw system, nacelle cover, cooling, converter, transformer. Frame 'nacelle': origin on the yaw axis at the tower top, X downwind, Z up."""
import math
import numpy as np
from build123d import *
from lib import *
from drivetrain import stations

def shaft_loc(P): return Location((-P.overhang, 0, P.tt_hub), (0, P.tilt, 0))

def parts(P, nodes):
    out = []; g = P.g; S = stations(P); add = lambda *a, **q: out.append(Part(*a, **q)); r_t = P.tower_od[-1]/2
    p0 = (shaft_loc(P)*Location((S['nflange1'], 0, 0))).position; ti = math.radians(P.tilt)
    # yaw bearing between z=0 (tower flange) and z=yb
    yb = 330*g; rmid = r_t-190
    zb = yb+130                                                  # top of bedplate foot flange
    R0, R1 = 1300*g, r_t-60                                      # bedplate outer radii at the nose and at the foot
    t = 62*g
    def rings(dr, n=7):
        out_ = []
        for i in range(n):
            u = i/(n-1)*math.pi/2                                # quarter ellipse from the nose to the yaw axis
            x = p0.X*(1-math.sin(u)); z = zb+(p0.Z-zb)*math.cos(u)
            tx, tz = -p0.X*math.cos(u), -(p0.Z-zb)*math.sin(u); a = math.degrees(math.atan2(-tz, tx))
            a = a+P.tilt*(1-i/(n-1))
            w = (i/(n-1))**1.15; r = R0+(R1-R0)*w-dr
            out_.append(Plane(Location((x, 0, z), (0, 90+a, 0)))*Circle(r))
        return out_
    def bed():
        s = loft([f.face() for f in rings(0)])-loft([f.face() for f in rings(t)])
        sl = shaft_loc(P)
        s += tube(S['nflange1'], S['nflange1']+110*g, 1180*g, 1520*g).moved(sl)
        s += tube(yb, zb+60, R1-330*g, R1+160*g, 'Z')
        s -= box(-900*g, 900*g, -5000*g, 5000*g, 1500*g, 2900*g)-box(-900*g, 900*g, -900*g, 900*g, 0, 6000)   # side doors
        s -= tube(yb-3000, yb, 0.001, 6000, 'Z') if False else box(-6000, 6000, -6000, 6000, -3000, yb)
        return s
    add('bedplate', 'cast_iron_painted', 'nacelle', bed, group='nacelle', ref_mass='bedplate', tol=22, kind='published', what='curved tubular bedplate from the nose flange down to the yaw bearing (centre-line and end diameters follow the reference; wall chosen by us)', process='EN-GJS-400-18-LT casting, both faces milled in one setting', located_by='spigot on yaw bearing', held_by='132 M48 to yaw bearing inner ring', access='walk-in, side doors')
    out[-1].holes = [(drill(60*g, S['nflange1']-5, S['nflange1']+115*g), [shaft_loc(P)*l for l in around(84, 1430*g)])]
    # yaw bearing: outer ring with teeth fixed to the tower, inner ring turns with the nacelle
    m = 28*g; r_o = r_t+70; nt = int(2*(r_o+m)/m); ry = r_t-150; bd = 90*g
    rows = (yb*.36, yb*.72)
    def grv(s):
        for z in rows: s -= Torus(ry, bd*.515).moved(Location((0, 0, z)))
        return s
    disc_t = 40*g
    add('yaw_brake_disc', 'steel_machined', 'tower_top', lambda: tube(0, disc_t, r_t-880*g, r_t+40, 'Z'), group='yaw', ref_mass='yaw', tol=16, what='yaw brake disc, clamped under the outer ring', process='S355 ground', located_by='tower flange', held_by='yaw bearing bolts', access='yaw deck')
    add('yaw_ring_fixed', 'steel_ground', 'tower_top', lambda: grv(rev([(disc_t, ry+4), (disc_t, r_o), (yb-40*g, r_o), (yb-40*g, ry+4)], 'Z')), group='yaw', ref_mass='yaw', tol=14, what='yaw bearing outer ring with external gear, bolted to the tower', process='42CrMo4 forging', located_by='tower flange spigot', held_by='144 M48', access='yaw deck')
    add('yaw_gear_tooth', 'steel_ground', 'tower_top', lambda: extrude(make_face(Polyline((-8, -m*1.0, 0), (-8, m*1.0, 0), (2.25*m, m*.42, 0), (2.25*m, -m*.42, 0), close=True)), 200*g).moved(Location((0, 0, disc_t+30*g))), at=around(nt, r_o, 'Z'), group='yaw', ref_mass='yaw', tol=30, step=False, what=f'external yaw gear, module 28, {nt} teeth (straight flanks drawn)', process='milled in the ring', located_by='integral', held_by='integral', access='yaw deck')
    ri_ = r_t-420*g
    add('yaw_ring_moving', 'steel_ground', 'nacelle', lambda: grv(rev([(disc_t+60*g, ri_), (disc_t+60*g, ry-4), (yb, ry-4), (yb, ri_)], 'Z')), group='yaw', ref_mass='yaw', tol=14, what='yaw bearing inner ring, turns with the nacelle', process='42CrMo4 forging', located_by='bedplate spigot', held_by='132 M48', access='from inside the bedplate')
    add('yaw_ball', 'bearing_steel', 'nacelle', lambda: Sphere(bd/2), at=[Location((0, 0, z))*l for z in rows for l in around(int(2*math.pi*ry/(bd*1.35)), ry, 'Z')], group='yaw', ref_mass='yaw', tol=11, what='yaw bearing balls', process='100Cr6', located_by='cage', held_by='rings', access='filler plug')
    pin = 14*m/2; rc = r_o+pin+m*1.05
    nd = 10
    def ydrive():
        q = [(0, 230), (60, 230), (60, 196), (330, 196), (330, 222), (372, 222), (372, 186), (620, 186), (620, 214), (656, 214), (656, 172), (862, 172), (862, 205), (900, 205), (900, 0)]
        s = [rev([(disc_t+30*g, 0), (disc_t+30*g, pin*.98), (disc_t+230*g, pin*.98), (disc_t+230*g, 110*g), (yb, 110*g)]+[(yb+a*g, b*g) for a, b in q], 'Z')]
        for z, r, n in ((60, 213, 16), (372, 204, 20), (656, 193, 20)): s += [cyl(yb+z*g, yb+(z+13)*g, 11*g, 'Z').moved(l) for l in around(n, r*g, 'Z')]
        return s
    ydl = [Location((0, 0, 0), (0, 0, a))*Location((rc, 0, 0)) for a in np.linspace(35, 145, nd//2).tolist()+np.linspace(215, 325, nd//2).tolist()]
    add('yaw_drive', 'steel_yellow', 'nacelle', ydrive, at=ydl, group='yaw', ref_mass='yaw', tol=14, fill=.8, what='yaw gearboxes, planetary, with the pinion below; motors apart', process='bought in', located_by='eccentric bore sets backlash', held_by='flange bolts', access='nacelle deck, lifted by the service crane')
    P.yaw_marks = (tuple(ydl), yb+900*g)                         # where the motors sit, for fittings.py
    next(p for p in out if p.name == 'bedplate').holes.append((cyl(yb-5, yb+260*g, 240*g, 'Z'), ydl))      # shallow scallops in the edge of the foot flange, room for the drives
    def yplate():
        s = tube(yb, yb+80*g, R1+161*g, rc+330*g, 'Z')
        for l in ydl: s -= cyl(yb-5, yb+100*g, 235*g, 'Z').moved(l)
        return s
    add('yaw_drive_ring', 'steel_painted', 'nacelle', yplate, group='nacelle', ref_mass='bedplate', tol=20, what='ring plate that carries the yaw drives', process='flame-cut, machined', located_by='bedplate foot', held_by='welded or bolted to bedplate foot', access='deck')
    def ycal():
        c = r_t-650*g
        return box(c-170*g, c+130*g, -230*g, 230*g, -130*g, disc_t+150*g)-box(c-220*g, c+100*g+500, -300*g, 300*g, -2*g, disc_t+2*g) + box(c-170*g, c-140*g, -230*g, 230*g, -130*g, disc_t+150*g) if False else box(c-90*g, c+130*g, -230*g, 230*g, disc_t+2*g, yb)
    add('yaw_brake_caliper', 'steel_yellow', 'nacelle', ycal, at=[Location((0, 0, 0), (0, 0, 360/18*i+10)) for i in range(18)], group='yaw', ref_mass='yaw', tol=20, fill=.85, what='yaw brake calipers: hold the nacelle, slip on purpose while yawing', process='bought in', located_by='inner ring bore', held_by='bolted under the bedplate foot', access='yaw deck')
    # ---- main frame, floors
    xf, xr, hw = p0.X+140*g, 6200*g, 6300*g; fl = yb+900*g*0+1000*g
    def side(x, z, gap=70*g):
        """half-width free inside the lower cover at height z"""
        q = P.cover_half(False, 45*g+gap); n = len(q[0])//2; X = []; Y = []
        for c in q[:-1]: o = np.argsort(c[:n, 2]); X.append(np.interp(z, c[o, 2], c[o, 0])); Y.append(np.interp(z, c[o, 2], c[o, 1]))
        return float(np.interp(x, X, Y))
    def frame():
        s = None
        for y in (-3950*g, 3950*g):
            b = box(-3300*g, xr, y-200*g, y+200*g, 420*g, fl-60)-box(-3300*g, xr, y-170*g, y+170*g, 470*g, fl-110); s = b if s is None else s+b
        for x in (4500*g, 5900*g):
            w_ = min(side(x-150*g, 480*g), side(x+150*g, 480*g)); s += box(x-150*g, x+150*g, -w_, w_, 480*g, fl-60)-box(x-120*g, x+120*g, -w_-1, w_+1, 520*g, fl-100)
        for x in (-2700*g, 2900*g):
            for sg in (1, -1): 
                a, b_ = sorted((sg*4150*g, sg*min(side(x-150*g, 480*g), side(x+150*g, 480*g)))); s += box(x-150*g, x+150*g, a, b_, 480*g, fl-60)-box(x-120*g, x+120*g, a-1, b_+1, 520*g, fl-100)
        return s-cyl(0, 3000, rc+331*g, 'Z')
    add('rear_frame', 'steel_painted', 'nacelle', frame, group='nacelle', ref_mass='platform', tol=20, what='welded girder frame behind and beside the bedplate; carries transformer, converter and crane', process='S355 box girders, welded, painted', located_by='yaw drive ring', held_by='bolted brackets to the bedplate foot', access='under-floor crawl space')
    def floor():
        xs = np.linspace(-4300*g, xr, 24); ws = [side(x, fl-60) for x in xs]
        s = extrude(make_face(Polyline(*[(x, w, fl-60) for x, w in zip(xs, ws)], *[(x, -w, fl-60) for x, w in zip(xs[::-1], ws[::-1])], close=True)), 60, dir=(0, 0, 1))
        s -= cyl(0, 3000, R1+500*g, 'Z'); s -= box(-6000*g, 0, -2300*g, 2300*g, 0, 3000)
        for l in ydl: s -= cyl(0, 3000, 260*g, 'Z').moved(l)
        s -= box(4200*g, 5600*g, -900*g, 900*g, 0, 3000)          # crane hatch
        return s
    add('floor', 'grating', 'nacelle', floor, group='nacelle', ref_mass='platform', tol=25, fill=.12, what='service floor, open grating, with crane hatch to the sea', process='galvanised grating', located_by='frame', held_by='clips', access='main walkway')
    # ---- electrics where the reference puts them: transformer at y=-5.06 m, converter at y=+5.06 m
    ye = 5060*g; z0 = fl
    def trafo_core():
        s = None
        for x in (-1050, 0, 1050):
            b = cyl(300, 2300, 330, 'Z').moved(Location((x, 0, 0))); s = b if s is None else s+b
        return scale((s+box(-1400, 1400, -300, 300, 0, 320)+box(-1400, 1400, -300, 300, 2280, 2600)), g)
    tl = Location((400*g, -ye, z0+100*g))
    add('transformer_core', 'lamination', 'nacelle', trafo_core, at=[tl], group='electrical', ref_mass='transformer', tol=18, what='three-limb transformer core', process='step-lap laminated', located_by='tank base', held_by='clamps', access='factory')
    add('transformer_coil', 'winding_epoxy', 'nacelle', lambda: tube(360*g, 2240*g, 340*g, 505*g, 'Z'), at=[tl*Location((x*g, 0, 0)) for x in (-1050, 0, 1050)], group='electrical', ref_mass='transformer', tol=18, fill=.9, what='LV and 66 kV windings, one leg each', process='wound, ester-filled', located_by='limbs', held_by='pressure blocks', access='factory')
    def tank():
        s = box(-1750, 1750, -780, 780, -90, 2850)-box(-1725, 1725, -755, 755, -65, 2825)
        for i in range(24): s += box(-1700+i*146, -1690+i*146, 780, 960, 300, 2500)
        return scale(s, g)
    add('transformer_tank', 'cabinet', 'nacelle', tank, at=[tl], group='electrical', ref_mass='transformer', tol=25, what='sealed tank with cooling fins', process='welded', located_by='frame', held_by='vibration mounts', access='starboard walkway')
    # ---- cooling
    zc1 = 10900*g
    py = (-6000, -3000, 0, 3000, 6000); pz = 8600*g
    add('radiator_post', 'steel_painted', 'nacelle', lambda: box(-90*g, 90*g, -60*g, 60*g, 0, 12550*g-pz), at=[Location((5300*g, y*g, pz)) for y in py], group='cooling', ref_mass='hvac', tol=25, fill=.25, what='cooler posts, through sealed openings in the roof down to the cooler beam', process='S355 hollow section', located_by='cooler beam', held_by='welded', access='roof')
    add('radiator_beam', 'steel_painted', 'nacelle', lambda: box(5210*g, 5390*g, -6070*g, 6070*g, pz-220*g, pz)+box(5210*g, 5390*g, -4040*g, -3860*g, fl, pz-220*g)+box(5210*g, 5390*g, 3860*g, 4040*g, fl, pz-220*g), group='cooling', ref_mass='hvac', tol=25, fill=.2, what='portal under the coolers: takes their storm load past the cover to the frame', process='S355 hollow section, welded', located_by='frame girders', held_by='bolted feet', access='walkway')
    def pipe(y, r=75): return sweep(Plane(origin=(3700*g, y, 2700*g), z_dir=(0, 0, 1))*Circle(r*g), FilletPolyline((3700*g, y, 2700*g), (3700*g, y, 9000*g), (5150*g, y, 9900*g), radius=400*g))
    for i, y in enumerate((4600*g, -4600*g)): add(f'coolant_pipe_{i}', 'aluminium', 'nacelle', (lambda y=y: pipe(y)), group='cooling', ref_mass='hvac', tol=12, fill=.12, what='coolant riser', process='stainless tube', located_by='clamps', held_by='clamps', access='walkway')
    # ---- crane and cover
    # superellipse sections; the first is square to the shaft and hugs the generator seal, the others lean back to vertical
    x0 = p0.X+45*g; zc0 = 4950*g; ax_ = shaft_loc(P)*Location((S['nflange1']+80*g, 0, 0))
    secs = [(ax_.position.X, 5600*g, ax_.position.Z, 5600*g, 2.0, P.tilt), (x0+560*g, 5680*g, 4860*g, 5560*g, 2.35, P.tilt*.7), (x0+1300*g, 5990*g, 4760*g, 5480*g, 3.0, P.tilt*.35), (x0+2600*g, 6450*g, 4690*g, 5420*g, 4.4, 0),
            (x0+4500*g, 6640*g, 4600*g, 5330*g, 5.4, 0), (4300*g, 6650*g, 4500*g, 5180*g, 5.8, 0), (6100*g, 6520*g, 4480*g, 5000*g, 5.4, 0), (6750*g, 6200*g, 4500*g, 4650*g, 4.8, 0), (7000*g, 5650*g, 4520*g, 4100*g, 4.2, 0)]
    def half(top, d, n=33):
        out_ = []
        for x, hy, zc, hz, e, tl in secs:
            r = []
            for i in range(n):
                a = math.pi*i/(n-1); c, s_ = math.cos(a), math.sin(a); w = 1 if top else -1
                y, z = (hy-d)*math.copysign(abs(c)**(2/e), c), w*(hz-d)*abs(s_)**(2/e)
                r.append((x-z*math.sin(math.radians(tl))*-1*1.0, y, zc+z*math.cos(math.radians(tl))))
            out_.append(r)
        # even spacing along the arc keeps the spline quiet in the corners
        res = []
        for r in out_:
            r = np.array(r); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))]; t = np.linspace(0, l[-1], n); res.append(np.stack([np.interp(t, l, r[:, k]) for k in range(3)], 1))
        return np.array(res)
    P.cover_half = half
    def cover(top):
        from blade import loft_grids
        O, I = half(top, 0), half(top, 45*g); s = loft_grids(O, I)
        x9, hy, zc, hz, e, tl = secs[-1]
        end = make_face(Polyline(*[tuple(p) for p in O[-1]], close=True)); s += extrude(end, 45*g, dir=(1, 0, 0))
        if not top: s -= cyl(-3000, 200*g, r_t+900*g, 'Z'); s -= box(4200*g, 5600*g, -900*g, 900*g, -3000, 300*g)
        else:
            for y in (-3400, 3400): s -= box(1200*g, 2400*g, (y-500)*g, (y+500)*g, 8000*g, 12000*g)     # roof hatches
        return s
    for nm, tp in (('upper', True), ('lower', False)):
        add(f'nacelle_cover_{nm}', 'grp_cover', 'nacelle', (lambda tp=tp: cover(tp)), group='nacelle', ref_mass='cover', tol=30, fill=.42, what=f'nacelle cover, {nm} half, foam-cored glass fibre', process='infused panels, bolted flanges', located_by='rear frame', held_by='rubber mounts', access='roof hatches; upper half lifts off for transformer exchange')
    next(p for p in out if p.name == 'nacelle_cover_upper').holes += [(pipe(4600*g, 90), [Location(), Location((0, -9200*g, 0))]), (box(-95*g, 95*g, -65*g, 65*g, 0, 3000*g), [Location((5300*g, y*g, pz)) for y in py])]
    return out
