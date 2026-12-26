"""Tower cans and flanges, transition piece, monopile. Frame 'world': origin at mean sea level on the tower axis, Z up."""
import math
from build123d import *
from lib import *
from params import FLANGES, TOWER_OD

def sections(P):
    """bolted tower sections: indices into the published breakpoints"""
    cuts = [0, 2, 4, 7, 10]; z = P.tower_z
    return [(a, b) for a, b in zip(cuts, cuts[1:])]
def flange_spec(P, z):
    """(bolt diameter, count) chosen by tolerances/stack.py"""
    f = (z-P.tower_z[0])/(P.tower_z[-1]-P.tower_z[0])
    return next(v for lim, v in ((.05, (72, 200)), (.25, (72, 180)), (.5, (64, 168)), (.8, (64, 144)), (2, (48, 144))) if f <= lim) if z >= P.tower_z[0]-1 else (72, 208)

def flange_dims(P, od, t, z):
    d, n = flange_spec(P, z); w = 5.1*d; h = 2.35*d; ri, rb = od/2-w, od/2-t-2.05*d
    if z < P.tower_z[-1]-1:                                      # stud circle and bore: set by the strength sums, scaled with the diameter for another machine
        m = 5 if z < P.tower_z[0]-1 else min((abs(z-P.tower_z[i]), k) for i, k in ((0, 15), (2, 41), (4, 67), (7, 106)))[1]; q = FLANGES[m]; f = od/{5: TOWER_OD[0], 15: TOWER_OD[0], 41: TOWER_OD[2], 67: TOWER_OD[4], 106: TOWER_OD[7]}[m]; rb, ri = q[2]*f, q[3]*f
    return dict(d=d, n=n, ro=od/2, ri=ri, h=h, rb=rb, neck=t)

def parts(P, nodes):
    out = []; add = lambda *a, **q: out.append(Part(*a, **q)); z, od, t = P.tower_z, P.tower_od, P.tower_t; secs = sections(P)
    def wall(prof):                                              # prof: list of (z0, z1, od0, od1, t)
        s = None; 
        o = []; i = []
        for a, b, d0, d1, th in prof: o += [(a, d0/2), (b, d1/2)]; i += [(a, d0/2-th), (b, d1/2-th)]
        pts = o+i[::-1]; pts = [p for k, p in enumerate(pts) if k == 0 or p != pts[k-1]]
        return rev(pts, 'Z')
    def lflange(zf, up, odz, th):                                # up: flange sits above the joint plane
        f = flange_dims(P, odz, th, zf); a, b = (zf, zf+f['h']) if up else (zf-f['h'], zf)
        return tube(a, b, f['ri'], f['ro'], 'Z'), f
    joints = []
    for j, (a, b) in enumerate(secs):
        def sec(a=a, b=b, j=j):
            s = wall([(z[i], z[i+1], od[i], od[i+1], t[i]) for i in range(a, b)])
            s += lflange(z[a], True, od[a], t[a])[0]
            if b < len(z)-1: s += lflange(z[b], False, od[b], t[b-1])[0]
            else: s += tube(z[b]-170*P.k, z[b], od[b]/2-420*P.k, od[b]/2+45, 'Z')
            return s
        h = []; f = flange_dims(P, od[a], t[a], z[a]); joints.append((z[a], f))
        h.append((drill(f['d']+6, z[a]-5, z[a]+f['h']+5, 'Z'), around(f['n'], f['rb'], 'Z')))
        if j == 0: h.append((extrude(Plane(origin=(0, 0, z[0]+2600), x_dir=(0, 1, 0), z_dir=(1, 0, 0))*SlotOverall(2304, 1004, rotation=90), 600).moved(Location((P.tower_od[0]/2-400, 0, 0))), [Location()]))      # door opening
        if b < len(z)-1: f2 = flange_dims(P, od[b], t[b-1], z[b]); h.append((drill(f2['d']+6, z[b]-f2['h']-5, z[b]+5, 'Z'), around(f2['n'], f2['rb'], 'Z')))
        add(f'tower_section_{j+1}', 'steel_painted', 'world', sec, holes=h, group='tower', ref_mass='Tower', tol=18, kind='published', what=f'tower section {j+1}, z {z[a]/1000:.0f} to {z[b]/1000:.0f} m, plate {max(t[a:b]):.1f} to {min(t[a:b]):.1f} mm', process='S355 cans rolled 2.6 m wide, submerged-arc welded, flanges forged', located_by='flange pins', held_by='bolted ring flange', access='internal lift and ladder')
    def joint(nm, zf, f, up_h=None):
        add(nm, 'steel_bolt', 'world', lambda: bolt(f['d'], zf-f['h'], zf+f['h'], nut0=True, nut1=True, axis='Z'), at=around(f['n'], f['rb'], 'Z'), group='tower', ref_mass='Tower', tol=30, what=f'M{f["d"]} x {f["n"]} grade 10.9 at z = {zf/1000:.0f} m', process='10.9, zinc flake', located_by='clearance holes', held_by='tensioned nuts; re-tensioned after a few hundred hours', access='platform 1.2 m below the flange')
    for i, (zf, f) in enumerate(joints): joint(f'tower_bolt_{i}', zf, f)
    # platforms inside
    for i, (zf, f) in enumerate(joints):
        rp = P.tower_od[secs[i][0]]/2-80
        add(f'tower_platform_{i}', 'grating', 'world', lambda zf=zf, rp=rp: tube(zf-1250, zf-1210, 700, rp-20, 'Z')-box(-3200, -1200, -800, 800, zf-2000, zf)-box(1110, 1290, -390, 390, zf-2000, zf), group='tower', tol=30, fill=.2, what='bolting platform under each flange', process='galvanised', located_by='brackets', held_by='magnet or welded brackets', access='ladder')
    zt = z[-1]; zb = z[0]
    add('tower_ladder', 'aluminium', 'world', lambda: box(-30, 30, -300, -250, zb, zt-3000).moved(Location((-1500, 0, 0)))+box(-30, 30, 250, 300, zb, zt-3000).moved(Location((-1500, 0, 0))), group='tower', tol=40, what='ladder and lift guide', process='extruded', located_by='brackets', held_by='clamps', access='itself')
    add('power_cable', 'rubber', 'world', lambda: cyl(zb-3000, zt-2500, 60, 'Z'), at=[Location((1200, y, 0)) for y in (-300, 0, 300)], group='electrical', tol=20, what='66 kV cables, one per phase; hang in a free loop at the top and twist as the nacelle yaws', process='EPR insulated, copper', located_by='cable stocking', held_by='clamps', access='ladder')
    # ---- transition piece and pile
    zf = P.mp_flange_z; R = P.pile_od/2
    up = [q for q in P.pile_t if q[0] >= zf-1]; lo = [q for q in P.pile_t if q[1] <= zf+1]
    ff = flange_dims(P, P.pile_od, up[0][2], P.tower_z[0]-2000); f_top = flange_dims(P, P.pile_od, up[-1][2], P.tower_z[0])
    def tp():
        s = wall([(a, b, P.pile_od, P.pile_od, th) for a, b, th in up]); s += tube(zf, zf+ff['h'], ff['ri'], ff['ro'], 'Z')+tube(zb-f_top['h'], zb, f_top['ri'], f_top['ro'], 'Z')
        return s
    add('transition_piece', 'steel_yellow', 'world', tp, holes=[(drill(ff['d']+6, zf-5, zf+ff['h']+5, 'Z'), around(ff['n'], ff['rb'], 'Z')), (drill(f_top['d']+6, zb-f_top['h']-5, zb+5, 'Z'), around(f_top['n'], f_top['rb'], 'Z'))], group='foundation', ref_mass='Monopile', tol=18, kind='published', what='transition piece, z +5 to +15 m (wall as the published pile there; the bolted split is ours)', process='S355 welded', located_by='guide pins', held_by='bolted flange, seal', access='internal platform')
    def pile():
        s = wall([(a, b, P.pile_od, P.pile_od, th) for a, b, th in lo]); return s+tube(zf-ff['h'], zf, ff['ri'], ff['ro'], 'Z')
    add('monopile', 'steel_bare', 'world', pile, holes=[(drill(ff['d']+6, zf-ff['h']-5, zf+5, 'Z'), around(ff['n'], ff['rb'], 'Z'))], group='foundation', ref_mass='Monopile', tol=18, kind='published', what='monopile, toe at -75 m, sea bed at -30 m', process='S355ML cans, SAW, driven', located_by='pile gripper on the vessel', held_by='45 m of soil', access='none below the flange once driven')
    joint('tp_bolt', zf, ff)
    zp = zb-600
    add('external_platform', 'steel_yellow', 'world', lambda: tube(zp-250, zp, R+1, R+2600, 'Z')-tube(zp-251, zp-40, R+30, R+2570, 'Z')+sum([box(R, R+2600, -60, 60, zp-250, zp-40).moved(Location((0, 0, 0), (0, 0, 15*i))) for i in range(1, 24)], box(R+1, R+2600, -60, 60, zp-250, zp-40)), group='foundation', ref_mass='Transition piece', tol=25, what='working platform', process='welded, coated', located_by='TP brackets', held_by='bolted', access='boat landing ladder')
    def rail():
        s = None
        for h in (550, 1100): 
            r_ = Torus(R+2501, 24).moved(Location((0, 0, zp+h))); s = r_ if s is None else s+r_
        return s
    add('platform_rail', 'steel_yellow', 'world', rail, group='foundation', tol=20, what='guard rail', process='galvanised tube', located_by='inner side of the stanchions', held_by='clamps', access='platform')
    add('platform_stanchion', 'steel_yellow', 'world', lambda: cyl(zp, zp+1100, 24, 'Z'), at=around(36, R+2550, 'Z'), group='foundation', tol=30, what='rail posts', process='galvanised tube', located_by='platform', held_by='bolts', access='platform')
    def boat():
        s = None
        for y in (-900, 900):
            b = cyl(-4000, 9500, 230, 'Z').moved(Location((R+1250, y, 0))); s = b if s is None else s+b
            for zz in (-3000, 1500, 6000, 9000): s += Cylinder(150, 1250).moved(Location((R+625, y, zz), (0, 90, 0)))
        for i in range(33): s += Cylinder(17, 500).moved(Location((R+700, 0, -3600+i*550), (90, 0, 0)))
        for y in (-250, 250): s += cyl(-4000, zp-260, 35, 'Z').moved(Location((R+700, y, 0)))
        return s-cyl(-6000, zb, R+1, 'Z')
    add('boat_landing', 'steel_yellow', 'world', boat, group='foundation', ref_mass='Transition piece', tol=20, fill=.25, what='two fender tubes and the ladder: a crew boat pushes its bow against these', process='welded tube', located_by='TP and pile stubs', held_by='bolted clamps, replaceable', access='boat')
    add('tower_door', 'steel_painted', 'world', lambda: extrude(Plane(origin=(0, 0, zb+2600), x_dir=(0, 1, 0), z_dir=(1, 0, 0))*SlotOverall(2300, 1000, rotation=90), 60).moved(Location((R-25, 0, 0))), group='tower', tol=15, what='door with reinforced frame', process='forged frame', located_by='can cut-out', held_by='weld', access='platform')
    return out
