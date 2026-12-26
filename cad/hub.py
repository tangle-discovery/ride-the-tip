"""Hub casting, spinner, pitch bearings and drives. Frame 'rotor': origin at the hub centre, X downwind along the shaft."""
import math
from build123d import *
from lib import *

def parts(P, nodes):
    out = []; k = P.k; add = lambda *a, **q: out.append(Part(*a, **q))
    H = P.pb_h; zr = P.hub_r-H                                   # hub side face of the pitch bearing, from the rotor axis
    ro, rb = P.pb_pcd/2+240*k, P.root_od/2-P.root_wall/2          # bearing outer radius, blade stud circle
    R = 4400*k; t = P.hub_wall; sf = P.hub_r-(P.shaft_flange_t-200)*P.g                     # sphere, wall, shaft face
    arms = [Location((0, 0, 0), (120*i, 0, 0))*Location((0, 0, 0), (0, -P.cone, 0)) for i in range(3)]
    def hub():
        """outside body minus inside body, then the openings. Boss cylinders start where they cannot meet each other: only sphere-cylinder cuts remain"""
        rf = math.sqrt(R*R-sf*sf); zg = sf-950*P.g; rg = math.sqrt(R*R-zg*zg); ri = R-t
        def ball(r): return revolve(make_face(CenterArc((0, 0, 0), r, 0, 180)+Line((-r, 0, 0), (r, 0, 0))), Axis.X).moved(Location((0, 0, 0), (30, 0, 0)))    # seam midway between bosses
        o = ball(R)
        for a in arms: o += cyl(2100*k, zr, ro, 'Z').moved(a)
        o += rev([(sf-1200*P.g, 0), (sf, 0), (sf, 2180*P.g), (zg, rg+2), (sf-1200*P.g, 1500*P.g)])
        o -= box(sf, sf+3000*k, -R*2, R*2, -R*2, R*2)
        i = ball(ri) & box(-R*2, sf-190*P.g, -R*2, R*2, -R*2, R*2)
        s = o-i
        s -= cyl(sf-600*P.g, sf+100, 1330*P.g, 'X')              # bore of the shaft flange
        for a in arms:
            s -= cyl(2600*k, zr+2500*k, ro-250*k, 'Z').moved(a)  # opening, and the sphere cap above it; the boss keeps 250 mm of radial thickness
        s -= cyl(-R-100, -2500*k, 1150*k, 'X')                   # crawl-through at the nose
        return s
    add('hub_casting', 'cast_iron_painted', 'rotor', hub, group='hub', ref_mass='Hub_System', tol=25, what='spheroidal graphite iron hub, spherical body with three pitch bosses', process='cast EN-GJS-400-18-LT, bosses milled in one setting',
        located_by='spigot on main shaft flange', held_by='72 M64 studs to the main shaft', access='man-hole at the nose and through the hollow shaft')
    out[-1].holes = [(drill(P.stud_d+4, zr-310*k, zr+5, 'Z'), [a*l for a in arms for l in around(120, ro-90*k, 'Z')]), (drill(68*P.g, sf-200*P.g, sf+5), around(72, 1640*P.g))]
    # spinner
    def spinner():
        a0, a1, Rs = -5600*k, P.hub_r-330*P.g, 5190*k
        n = 14; pts = []
        for i in range(n+1):
            u = i/n*math.pi/2; pts.append((-1500*k+(a0+1500*k)*math.cos(u), Rs*math.sin(u)))
        prof = pts+[(a1, Rs*.985)]
        f = make_face(Spline(*[(x, r, 0) for x, r in pts], tangents=((0, 1), (1, 0)))+Polyline((-1500*k, Rs, 0), (a1, Rs, 0), (a1, Rs-40, 0), (-1500*k, Rs-40, 0))+Spline(*[(x+(40 if i < n else 0)*math.cos(i/n*math.pi/2), max(r-40*math.sin(i/n*math.pi/2), 0), 0) for i, (x, r) in reversed(list(enumerate(pts)))], tangents=((-1, 0), (0, -1)))+Line((a0+40, 0, 0), (a0, 0, 0)))
        s = revolve(f, Axis.X)
        for a in arms: s -= cyl(1000*k, 9000*k, P.root_od/2+45, 'Z').moved(a)
        return s
    add('spinner', 'grp_cover', 'rotor', spinner, group='hub', ref_mass='Hub_System', tol=25, fill=.35, what='glass-fibre spinner, three openings with brush seals at the blade roots', process='infused in segments, bolted', located_by='brackets on the hub', held_by='5 front and 5 rear brackets, rubber mounts', access='hatch in the nose')
    # pitch bearing, in the frame of the blade before pitching (fixed ring) and after (moving ring)
    rp = P.pb_pcd/2; d = P.pb_ball; g = 5*k; z0 = -H
    fix = lambda: rev([(z0, rp+g), (z0, ro), (-60*k, ro), (-60*k, rp+g)], 'Z')
    rb_i = rb-150*k
    rows = (-H*.28, -H*.68)
    def groove(s): 
        for z in rows: s -= Torus(rp, d*.515).moved(Location((0, 0, z)))
        return s
    add('pitch_ring_fixed', 'steel_ground', 'blade_axis', lambda: groove(fix()), group='hub', ref_mass='Hub_System', tol=14, what='outer ring, bolted to the hub', process='42CrMo4 ring forging, turned, raceways induction hardened and ground', located_by='spigot in the hub boss', held_by='120 M42 studs, nuts on the ring', access='from inside the spinner', holes=[(drill(P.stud_d+4, z0-5, -60*k+5, 'Z'), around(120, ro-90*k, 'Z'))])
    add('pitch_ring_moving', 'steel_ground', 'pitch', lambda: groove(rev([(z0+40*k, rb_i), (z0+40*k, rp-g), (0, rp-g), (0, rb_i)], 'Z')), group='hub', ref_mass='Hub_System', tol=14, what='inner ring with internal gear, carries the blade', process='42CrMo4 ring forging, raceways and teeth induction hardened', located_by='blade root spigot', held_by=f'{P.stud_n} M{P.stud_d:.0f} blade studs', access='from inside the hub')
    out[-1].holes = [(drill(P.stud_d+4, z0, 5, 'Z'), around(P.stud_n, rb, 'Z'))]
    m = 20*k; nt = int((rb_i)*2/m)                                # gear shown as teeth on a ring; involute not modelled
    def gear():
        h = 150*k; tooth = box(-2.25*m, 6, -m*.72, m*.72, z0+45*k, z0+45*k+h)
        return [tooth]
    add('pitch_gear_tooth', 'steel_ground', 'pitch', lambda: extrude(make_face(Polyline((8, -m*1.0, 0), (8, m*1.0, 0), (-2.25*m, m*.42, 0), (-2.25*m, -m*.42, 0), close=True)), 150*k).moved(Location((0, 0, z0+45*k))), at=around(nt, rb_i-4, 'Z'), group='hub', ref_mass='Hub_System', tol=30, step=False, what='internal pitch gear, module 20 (drawn as straight flanks)', process='gear milled in the ring', located_by='integral', held_by='integral', access='from inside the hub; the flank at 0 degrees wears first')
    balls = [Location((0, 0, z))*l for z in rows for l in around(P.pb_balls, rp, 'Z')]
    add('pitch_ball', 'bearing_steel', 'blade_axis', lambda: Sphere(d/2), at=balls, group='hub', ref_mass='Hub_System', tol=10, what='100 mm balls, two rows, four-point contact', process='100Cr6, ground and lapped', located_by='raceways and cage', held_by='rings', access='filler plug')
    n2, c = 120, ro-90*k
    add('pitch_hub_bolt', 'steel_bolt', 'blade_axis', lambda: bolt(P.stud_d, z0-300*k, -60*k, nut1=True, axis='Z'), at=around(n2, c, 'Z'), group='hub', ref_mass='Hub_System', tol=30, what='studs, bearing outer ring to hub: threaded in the last 120 mm of the hole, so that 440 mm stay free to stretch', process='10.9, hot-dip or zinc flake', located_by='tapped boss', held_by='tensioned nuts on the ring', access='from inside the spinner')
    # pitch drives: two electric gearmotors per blade
    pin = 15*m/2; rc = rb_i-2.25*m-pin+m*1.0-m*.75
    zp = z0-(P.sleeve_len+250*k)      # top of the drive plate: under the ring there is room for sleeve, 46 mm of nut and thread, a 230 mm tensioner and 14 mm to spare
    def drive():
        s = cyl(z0+50*k, z0+190*k, pin*.98, 'Z')+cyl(zp, z0+50*k, 95*k, 'Z')+cyl(zp, zp+50*k, 280*k, 'Z')
        q = [(0, 210), (-260, 210), (-260, 232), (-300, 232), (-300, 196), (-560, 196), (-560, 222), (-596, 222), (-596, 176), (-802, 176), (-802, 205), (-840, 205)]
        s += rev([(zp, 0)]+[(zp+a*k, b*k) for a, b in q]+[(zp-840*k, 0)], 'Z')
        return s
    add('pitch_drive', 'cabinet', 'blade_axis', drive, at=[Location((0, 0, 0), (0, 0, a))*Location((rc, 0, 0)) for a in (150, 210)], group='hub', ref_mass='Hub_System', tol=14, fill=.8, what='pitch gearbox, planetary, two per blade; motors apart', process='bought in', located_by='eccentric flange sets the backlash', held_by='flange bolts to the hub web plate', access='from inside the hub; 900 kg, needs the hub hoist')
    P.pitch_marks = (tuple(Location((0, 0, 0), (0, 0, a))*Location((rc, 0, 0)) for a in (150, 210)), zp-840*k)
    def plate():
        za = zp-30*k; ring = tube(za, zp, 700*k, math.sqrt((R-t)**2-(zr+(zp-z0))**2)-25*k, 'Z')      # reaches the inside of the sphere
        for a in (150, 210): ring -= cyl(za-5, zp+5, 215*k, 'Z').moved(Location((0, 0, 0), (0, 0, a))*Location((rc, 0, 0)))
        return ring
    add('pitch_web_plate', 'steel_painted', 'blade_axis', plate, group='hub', ref_mass='Hub_System', tol=14, what='stiffening and drive-mounting plate across the boss, man-hole in the middle', process='flame-cut, machined', located_by='lugs in the hub', held_by='bolted to cast lugs (lugs not drawn)', access='man-hole 1.4 m')
    return out
