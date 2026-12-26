"""Main shaft, main bearings, fixed nose, generator, brake. X axis = shaft axis, s measured downwind from the hub centre.
The shaft turns outside the fixed nose: outer rings turn, inner rings stand still."""
import math
from build123d import *
from lib import *
from params import bearing_geom

def stations(P):
    g = P.g; S = {}
    f = P.hub_r; S['flange1'] = f+200*g; S['flange0'] = S['flange1']-P.shaft_flange_t*g
    S['mb1'] = f+P.hub_mb; S['mb2'] = S['mb1']+P.mb_mb
    B = bearing_geom(P); S['w1'], S['w2'] = B['w1'], B['w2']
    S['shaft_end'] = S['mb2']+S['w2']/2+15*g
    S['disc0'] = S['flange1']; S['disc1'] = S['disc0']+P.drum_disc_in_t*g; S['drum0'] = S['disc1']-P.rotor_disc_t-P.drum_box*g
    S['act0'] = P.gen_centre_s-P.gen_length/2; S['act1'] = S['act0']+P.gen_length
    S['ew'] = 80*g                                               # end winding overhang
    S['sdisc0'] = S['act1']+S['ew']+25*g; S['sdisc1'] = S['sdisc0']+P.stator_disc_t
    S['brake0'] = S['act1']+S['ew']+75*g; S['brake1'] = S['brake0']+P.brake_t*g
    S['nose0'] = S['mb1']-S['w1']/2-95*g; S['nflange0'] = S['sdisc1']; S['nflange1'] = S['nflange0']+120*g
    return S


def parts(P, nodes):
    out = []; g = P.g; S = stations(P); B = bearing_geom(P); add = lambda *a, **q: out.append(Part(*a, **q))
    No, Ni = P.nose_od/2, P.nose_od/2-P.nose_wall; Ro, Ri = P.shaft_od/2, P.shaft_od/2-P.shaft_wall; s0 = S['mb1']-S['w1']/2; e = S['shaft_end']
    BE = dict(process='100CrMnSi6-4 bainitic, ground raceways', kind='assumed')
    f0, f1 = S['flange0'], S['flange1']
    # ---- main shaft
    rf_, fi = P.shaft_flange_r*g, P.shaft_fillet*g; c45 = fi*(1-math.sqrt(.5))
    def shaft():
        q = [(f1, Ro+fi), (f1+c45, Ro+c45), (f1+fi, Ro)]
        w = [Polyline((f1+fi, Ro, 0), (e, Ro, 0), (e, Ri, 0), (f0, Ri, 0), (f0, rf_, 0), (f1, rf_, 0), (f1, Ro+fi, 0)), ThreePointArc(*[(x, y, 0) for x, y in q])]
        return revolve(make_face(Wire([*w[0].edges(), *w[1].edges()])), Axis.X)
    add('main_shaft', 'steel_machined', 'rotor', shaft, group='shaft', ref_mass='lss', tol=10, kind='computed',
        what='hollow main shaft, 3.2 m outside, plain bore, turning on two bearings around the fixed nose', process='42CrMo4 or 34CrNiMo6 open-die forged ring, turned, bore ground', located_by='two outer-ring seats in the bore', held_by='bearing outer rings, front sleeve, end cover', access='through the nose; bearing change needs the rotor off')
    nh, rh = 72, 1640*g; nd, rd = 96, 1900*g
    out[-1].holes = [(drill(66*g, f0-5, f0+150*g), around(nh, rh)), (drill(48*g, f1-120*g, f1+5), around(nd, rd)), (drill(24*g, e-60*g, e+5), around(72, Ri+70*g))]     # the last row is in the end face, beyond the last bearing, where the rotor bending has gone
    add('front_sleeve', 'steel_machined', 'rotor', lambda: tube(f0, s0, Ri-60*g, Ri), group='shaft', tol=14, what='loose sleeve between hub face and front outer ring: replaces the shoulder that would have cracked the shaft', process='turned, ends parallel 0.03', located_by='shaft bore', held_by='clamped: hub face, both outer rings, spacer and end cover form one stack', access='rotor off')
    add('disc_stud', 'steel_bolt', 'rotor', lambda: bolt(48*g, f1-115*g, S['disc1'], nut1=True), at=around(nd, rd), group='generator', tol=30, what='M48 studs, generator rotor to main shaft. Joint faces blasted or with a friction shim: torque goes through friction', process='10.9', located_by='tapped shaft flange', held_by='nuts, hydraulic tensioner', access='generator air space, through the holes in the disc')
    add('hub_stud', 'steel_bolt', 'rotor', lambda: bolt(64*g, f0-190*g, f0+145*g, nut0=True), at=around(nh, rh), group='shaft', tol=30, what='M64 studs, hub to main shaft', process='10.9, rolled thread', located_by='tapped shaft flange', held_by='nut, hydraulic tensioner', access='from inside the hub, standing')
    # the cover presses on the rear ring, not on the shaft: rings, spacer and front sleeve are one stack under load. 72 M24 at 247 kN make 17.8 MN; the stack gives about 0.5 mm, so the 1 mm gap to the shaft face stays open
    nc, rk, tc, gp = 72, Ri+70*g, 130*g, 1.*g
    add('shaft_end_cover', 'steel_machined', 'rotor', lambda: rev([(e+gp, B['bore']+95*g), (e+gp, Ri-55*g), (e-15*g, Ri-55*g), (e-15*g, Ri-1), (e+gp, Ri-1), (e+gp, Ro), (e+gp+tc, Ro), (e+gp+tc, B['bore']+95*g)])+[box(e-44.5*g, e+5, Ri-95*g, Ri-60*g, -17.5*g, 17.5*g).moved(l) for l in around(2, 0, phase=90)], group='shaft', tol=14, what='end cover: its lip clamps the bearing stack, two keys stop the rear ring from walking; labyrinth and V-ring', process='42CrMo4 ring, turned', located_by='lip in the shaft bore', held_by='72 M24, 1 mm gap to the shaft face before tightening', access='from the generator air space; two windows, 180 degrees apart, show the creep marks')
    out[-1].holes = [(drill(26*g, e-5, e+tc+5), around(nc, rk)), (drill(50*g, e-20*g, e+tc+5), around(2, B['od'], phase=2.5))]
    add('end_cover_bolt', 'steel_bolt', 'rotor', lambda: cyl(e-55*g, e+gp+tc, 12*g)+cyl(e+gp+tc, e+gp+tc+15*g, 18*g), at=around(nc, rk), group='shaft', tol=30, what='M24 bolts, end cover to shaft end face, 247 kN each', process='10.9', located_by='tapped end face', held_by='tensioned', access='generator air space')
    # cables and hoses: clamps only, no hole in the shaft or the nose between their flanges
    def band(a, b, r0, r1, lug):                                 # split ring with two bolted lugs
        t = tube(a, b, r0, r1); lo, hi = (r1-5*g, r1+45*g) if lug > 0 else (r0-45*g, r0+5*g)
        for q in (0, 180): t += box(a, b, lo, hi, -30*g, 30*g).moved(Location((0, 0, 0), (q, 0, 0)))
        for q in (0, 180): t -= box(a-5, b+5, r0-60*g, r1+60*g, -2*g, 2*g).moved(Location((0, 0, 0), (q, 0, 0)))
        return t
    sb0 = f1+260*g
    add('shaft_clamp_liner', 'rubber', 'rotor', lambda: tube(sb0, sb0+80*g, Ro, Ro+5*g), group='shaft', tol=14, what='liner under the clamp band: keeps the band from fretting the shaft', process='moulded strip', located_by='shaft', held_by='band', access='generator air space')
    add('shaft_clamp_band', 'steel_painted', 'rotor', lambda: band(sb0, sb0+80*g, Ro+5*g, Ro+25*g, 1), group='shaft', tol=14, what='split clamp band: the only place on the turning shaft for cable ties, sensors and the speed ring', process='rolled strip, split', located_by='shaft diameter, by friction', held_by='two bolts across the split', access='generator air space')
    nb = [S['nose0']+60*g, S['mb1']+500*g, S['nflange0']-160*g]
    for i, a_ in enumerate(nb): add(f'nose_cable_band_{i}', 'steel_painted', 'nacelle_shaft', (lambda a_=a_: band(a_, a_+60*g, Ni-20*g, Ni, -1)), group='shaft', tol=14, what='expanding band inside the nose that carries the hub cables', process='rolled strip, turnbuckles', located_by='nose bore, by friction', held_by='turnbuckles in the split', access='walking through the nose')
    cr = Ni-20*g-46*g
    add('hub_cable', 'rubber', 'nacelle_shaft', lambda: cyl(nb[0]-250*g, nb[2]+200*g, 45*g), at=[Location((0, 0, 0), (q, 0, 0))*Location((0, cr, 0)) for q in (-112, -104, -96)], group='electrical', tol=16, what='power, data and pitch-grease lines to the hub, tied to the bands', process='bought in', located_by='bands', held_by='cable cleats on the bands', access='walking through the nose')
    def slip():
        x0 = nb[0]+5*g; t = cyl(x0-560*g, x0+60*g, 230*g)
        for q in (30, 150, 270): t += box(x0, x0+50*g, 200*g, Ni-22*g, -35*g, 35*g).moved(Location((0, 0, 0), (q, 0, 0)))
        return t
    add('slip_ring', 'cabinet', 'nacelle_shaft', slip, group='electrical', tol=14, fill=.3, what='slip-ring unit on three arms from the first band; its turning side is driven from the hub', process='bought in', located_by='first cable band', held_by='bolted to the band', access='nose; a person passes between the arms')
    add('outer_spacer', 'steel_machined', 'rotor', lambda: tube(S['mb1']+S['w1']/2, S['mb2']-S['w2']/2, Ri-45*g, Ri), group='shaft', tol=14, what='spacer sleeve between outer rings', process='turned', located_by='shaft bore', held_by='clamped by the end cover', access='rotor off')
    # ---- nose
    n0, n1, n2 = S['nose0'], S['nflange0'], S['nflange1']; No, Ni = P.nose_od/2, P.nose_od/2-P.nose_wall
    add('nose', 'cast_iron', 'nacelle_shaft', lambda: rev([(n0, Ni), (n0, No), (n1, No), (n1, 1520*g), (n2, 1520*g), (n2, Ni)]), group='shaft', ref_mass='nose', tol=10, kind='published', what='fixed hollow nose (turret) that carries both bearings; people walk through it to the hub', process='EN-GJS-400-18-LT casting, seats ground', located_by='spigot in bedplate', held_by='84 M56 to bedplate', access='inside: 2.0 m clear')
    add('nose_bolt', 'steel_bolt', 'nacelle_shaft', lambda: bolt(56*g, n1+10*g, n2+150*g, nut1=True), at=around(84, 1430*g), group='shaft', tol=30, what='M56 studs, nose to bedplate: tapped blind into the nose flange, because the stator disc lies flat on its front', process='10.9', located_by='tapped nose flange', held_by='tensioned nuts', access='bedplate interior')
    out[-2].holes = [(drill(56*g, n1+8*g, n2+5), around(84, 1430*g)), (drill(45*g, n1-5, n1+100*g), around(72, 1290*g))]
    add('inner_locknut', 'steel_machined', 'nacelle_shaft', lambda: tube(s0-80*g, s0, No, No+85*g), group='shaft', tol=14, what='split retaining ring for the CARB inner ring', process='turned', located_by='groove in nose', held_by='screws', access='from the hub')
    add('inner_spacer', 'steel_machined', 'nacelle_shaft', lambda: tube(S['mb1']+S['w1']/2, S['mb2']-S['w2']/2, No, No+65*g), group='shaft', tol=14, what='spacer sleeve between inner rings', process='turned', located_by='nose seat', held_by='clamped', access='rotor off')
    add('inner_backing', 'steel_machined', 'nacelle_shaft', lambda: tube(S['mb2']+S['w2']/2, S['sdisc0'], No, No+80*g), group='shaft', tol=14, what='backing ring, spherical roller inner ring to stator disc', process='turned', located_by='nose seat', held_by='clamped', access='rotor off')
    # ---- bearings. CARB: one row of long toroidal rollers. Spherical roller: two rows inclined 10 degrees; roller sets agree with analysis/bearings/bearings.py
    pr, gap = B['pr'], .15*g
    def arcpts(cx, cr, R, z0, z1, n=9): return [(z0+(z1-z0)*i/(n-1), cr+math.sqrt(R*R-(z0+(z1-z0)*i/(n-1)-cx)**2)) for i in range(n)]
    c1, w1, d1, l1 = S['mb1'], S['w1'], B['d1'], B['l1']; Rc = 9000*g   # raceway profile radius
    crown = lambda z, r: r-(Rc-math.sqrt(Rc*Rc-z*z))
    zs = lambda w, n=13: [-w/2+w*i/(n-1) for i in range(n)]
    add('carb_outer', 'bearing_steel', 'rotor', lambda: rev([(c1-w1/2, B['od']), *[(c1+z, crown(z, pr+d1/2+gap)) for z in zs(w1)], (c1+w1/2, B['od'])]), group='bearings', ref_mass='mb1', tol=8, what='CARB outer ring, turns with the shaft', located_by='bore of shaft, interference', held_by='shoulder and spacer', access='rotor off', **BE)
    add('carb_inner', 'bearing_steel', 'nacelle_shaft', lambda: rev([(c1-w1/2, B['bore']), *[(c1+z, 2*pr-crown(z, pr+d1/2+gap)) for z in zs(w1)], (c1+w1/2, B['bore'])]), group='bearings', ref_mass='mb1', tol=8, what='CARB inner ring, stands still: its load zone is always the same arc', located_by='nose seat', held_by='spacers and split ring', access='rotor off', **BE)
    n1_ = B['n1']; lr = lambda l, r: [(-l/2+l*i/8, r-(Rc-math.sqrt(Rc*Rc-(-l/2+l*i/8)**2))) for i in range(9)]
    add('carb_roller', 'bearing_steel', 'cage_1', lambda: rev([(-l1/2, 0), *lr(l1, d1/2), (l1/2, 0)]), at=around(n1_, pr, s=c1), group='bearings', ref_mass='mb1', tol=4, what='CARB toroidal roller: lets the shaft grow and tilt', located_by='cage', held_by='rings', access='rotor off', **BE)
    ncut = lambda n, w, d, l, c: (cyl(-l/2-3, l/2+3, d*.5+2*g), [Location((c, 0, 0))*q for q in around(n, pr)])
    add('carb_cage', 'brass', 'cage_1', lambda: tube(c1-l1/2-28*g, c1+l1/2+28*g, pr-22*g, pr+22*g), holes=[ncut(n1_, w1, d1, l1, c1)], group='bearings', ref_mass='mb1', tol=8, fill=1., what='CARB cage', process='machined brass', located_by='rollers', held_by='rollers', access='rotor off')
    c2, w2, d2, l2, be = S['mb2'], S['w2'], B['d2'], B['l2'], math.radians(B['beta'])
    x2 = w2/2*.50                                                # row centre
    # outer raceway is a sphere centred on the axis
    prr = pr-6*g; Rs = (prr/math.cos(be)*1.0)
    row = lambda i: Location((c2+i*x2, prr, 0), (0, 0, -i*B['beta']))
    ro_ = math.hypot(x2, prr); 
    Rsph = prr*math.cos(be)+x2*math.sin(be)+d2/2+gap             # normal distance to raceway, measured from the axis point where roller normals cross
    def sph(z): return math.sqrt(Rsp**2-z*z)
    Rsp = math.hypot(x2+d2/2*math.sin(be), prr+d2/2*math.cos(be))+gap
    def in_r(z, i=1):                                            # inner raceway: line offset below the roller axis
        zz = abs(z)-x2; return prr-zz*math.tan(be)-(d2/2+gap)/math.cos(be)
    add('srb_outer', 'bearing_steel', 'rotor', lambda: rev([(c2-w2/2, B['od']), *[(c2+z, sph(z)+1.5*g) for z in zs(w2)], (c2+w2/2, B['od'])]), group='bearings', ref_mass='mb2', tol=8, what='spherical roller bearing outer ring', holes=[(box(e-45*g, e+5, Ri-95.5*g, Ri-59.5*g, -18*g, 18*g), around(2, 0, phase=90))], located_by='bore of shaft, interference', held_by='spacer and end cover', access='rotor off', **BE)
    add('srb_inner', 'bearing_steel', 'nacelle_shaft', lambda: rev([(c2-w2/2, B['bore']), (c2-w2/2, in_r(w2/2)-1.5*g), (c2-20*g, in_r(20*g)-1.5*g), (c2+20*g, in_r(20*g)-1.5*g), (c2+w2/2, in_r(w2/2)-1.5*g), (c2+w2/2, B['bore'])]), group='bearings', ref_mass='mb2', tol=8, what='spherical roller inner ring; takes all the thrust', located_by='nose seat', held_by='spacers', access='rotor off', **BE)
    barrel = lambda l, d: [(-l/2+l*i/8, d/2-(math.sqrt(Rsp**2)-math.sqrt(Rsp**2-(-l/2+l*i/8)**2))) for i in range(9)]
    phase = [Location((0, 0, 0), (360*j/B['n2']+(180/B['n2'] if i > 0 else 0), 0, 0))*row(i) for i in (-1, 1) for j in range(B['n2'])]
    add('srb_roller', 'bearing_steel', 'cage_2', lambda: rev([(-l2/2, 0), *barrel(l2, d2), (l2/2, 0)]), at=phase, group='bearings', ref_mass='mb2', tol=4, what='barrel rollers in two rows; under thrust the downwind row carries nearly everything', located_by='cage', held_by='rings', access='rotor off', **BE)
    zc = lambda i: rev([(c2+i*(x2-l2*.5-8*g), prr+x2*0+l2*.5*math.sin(be)+16*g), (c2+i*(x2+l2*.5+16*g), prr-l2*.5*math.sin(be)+13*g), (c2+i*(x2+l2*.5+16*g), prr-l2*.5*math.sin(be)-13*g), (c2+i*(x2-l2*.5-8*g), prr+l2*.5*math.sin(be)-16*g)])
    add('srb_cage', 'brass', 'cage_2', lambda: zc(1)+zc(-1), holes=[(cyl(-l2/2-3, l2/2+3, d2/2+2*g), phase)], group='bearings', ref_mass='mb2', tol=10, what='spherical roller cage, two combs', process='machined brass', located_by='rollers', held_by='rollers', access='rotor off')
    # ---- generator rotor
    d0, d1_, a0, a1 = S['disc0'], S['disc1'], S['act0'], S['act1']; R = P.r_rotor_o; ri = P.r_rotor_i; b0, b1 = S['brake0'], S['brake1']
    nl = 16
    rb, m0, sk, dt = P.drum_box_ri*g, S['drum0'], P.drum_skin_t*g, P.rotor_disc_t; rm = (R+ri)/2; holes16 = around(nl, 3550*g); GR = dict(group='generator', ref_mass='generator_rotor', kind='computed')
    def bored(s, a, b):
        for l in holes16: s -= cyl(a-5, b+5, 430*g).moved(l)
        return s
    add('gen_rotor_disc', 'steel_painted', 'rotor', lambda: bored(rev([(d0, Ro+fi+10*g), (d1_, Ro+fi+10*g), (d1_, R), (d1_-dt, R), (d1_-dt, rb), (d0, rb)]), d0, d1_), holes=[(drill(54*g, d0-5, d1_+5), around(nd, rd))], tol=16, what='outer-rotor end disc: 100 mm inside, 40 mm outside; first plate of the box that keeps the magnets off the stator', process='rolled plates, welded, machined', located_by='spigot on main shaft', held_by='96 M48 to shaft flange', access='from the hub side', **GR)
    add('gen_rotor_skin', 'steel_painted', 'rotor', lambda: bored(tube(m0-sk, m0, rb, rm+15*g), m0-sk, m0), tol=16, what='second skin of the box, 500 mm towards the hub', process='rolled plate, flame-cut, welded', located_by='webs', held_by='weld', access='from the spinner', **GR)
    add('gen_rotor_web', 'steel_painted', 'rotor', lambda: box(m0, d1_-dt, rb+22*g, rm-15*g, -7.5*g, 7.5*g), at=around(nl, 0, phase=180/nl), tol=25, what='flat radial webs between the two skins, midway between the holes', process='flame-cut, welded', located_by='tabs in both skins', held_by='weld', access='through the holes', **GR)
    add('gen_rotor_box_ring', 'steel_painted', 'rotor', lambda: tube(m0, d1_-dt, rb, rb+22*g)+tube(m0, d1_-dt, rm-15*g, rm+15*g), tol=16, what='inner and outer closing cylinders of the box', process='rolled, welded', located_by='skins', held_by='weld', access='from the spinner', **GR)
    add('gen_rotor_rim', 'steel_painted', 'rotor', lambda: rev([(d1_, ri), (b0, ri), (b0, P.rim_flange_r*g), (b0-P.rim_flange_t*g, P.rim_flange_r*g), (b0-P.rim_flange_t*g, R), (d1_, R)]), group='generator', ref_mass='generator_rotor', tol=16, kind='published', what='rotor rim: back iron for the magnets, and the outside skin of the machine; the outward flange on the open edge is ours and keeps it round', process='S355 rolled ring, welded, bored in one setting', located_by='disc', held_by='weld and bolts to disc', access='outside: cooled by the wind')
    pp = 360/P.poles; mw = pp*P.magnet_arc
    def magnet():
        f = make_face(Polyline(*[(0, r*math.cos(math.radians(a)), r*math.sin(math.radians(a))) for r, a in ((P.r_magnet_i, -mw/2), (P.r_magnet_i, 0), (P.r_magnet_i, mw/2), (ri-.5, mw/2), (ri-.5, 0), (ri-.5, -mw/2))], close=True)); return extrude(f, P.gen_length, dir=(1, 0, 0)).moved(Location((a0, 0, 0)))
    mg = [Location((0, 0, 0), (pp*(i+.5), 0, 0)) for i in range(P.poles)]
    for j, nm in enumerate('ns'):
        add(f'magnet_{nm}', 'magnet', 'rotor', magnet, at=mg[j::2], group='generator', ref_mass='generator_rotor', tol=20, kind='published', what=f'NdFeB magnet poles, {"north" if nm=="n" else "south"} facing the gap; each is a row of smaller blocks', process='sintered, coated, inserted magnetised', located_by='rim slots', held_by='stainless cover and keeper', access='axial, with a pusher tool, after a stator segment is out')
    # ---- generator stator
    sp = 360/P.slots; y0, r0, r1, rs = P.r_yoke_i, P.r_slot_i, P.r_slot_o, P.r_stator_o; sw = sp*P.slot_arc; op = sp*P.slot_open_arc
    pol = lambda r, a: (0, r*math.cos(math.radians(a)), r*math.sin(math.radians(a)))
    nseg = math.gcd(P.slots, 24) if P.slots % 24 else 24; ps = P.slots//nseg
    def lam_profile():
        """one stamped segment, slot openings already closed by magnetic wedges in the published geometry: we stamp open slots"""
        A = sp*ps; pts = [pol(y0, sp*ps*i/8-.0) for i in range(9)][::-1]
        for i in range(ps):
            c = (i+.5)*sp                                        # slot centre
            pts += [pol(rs, i*sp) if i == 0 else None, pol(rs, c-sw/2), pol(r0, c-sw/2), pol(r0, c+sw/2), pol(rs, c+sw/2)]
        pts.append(pol(rs, A)); pts = [p for p in pts if p]
        return make_face(Polyline(*pts, close=True))
    P.lam_profile = lam_profile; P.lam_n = nseg; P.lam_slots = ps
    add('stator_segment', 'lamination', 'stator', lambda: extrude(lam_profile(), P.gen_length, dir=(1, 0, 0)).moved(Location((a0, 0, 0))), at=[Location((0, 0, 0), (360/nseg*i, 0, 0)) for i in range(nseg)], group='generator', ref_mass='generator_stator', tol=10, fill=.965, kind='published', what=f'laminated core segment, {ps} slots, 0.5 mm electrical steel', process='stamped, stacked, welded or bonded', located_by='dovetail keys on the stator frame', held_by='key bars and end plates', access='segment can be lifted out radially inward')
    def coil():
        """one tooth coil: two sides and two end turns"""
        h0, h1 = r0+4*g, r1-3*g; a_in, a_out = sp/2-sw/2, sp/2-1.2/r0*57.3*g; ew = S['ew']
        def side(q): return make_face(Polyline(*[pol(r, q*a) for r, a in ((h0, a_in+.03), (h1, a_in+.03), (h1, a_out), (h0, a_out))], close=True))
        s = extrude(side(1), P.gen_length+2*ew*.6, dir=(1, 0, 0)).moved(Location((a0-ew*.6, 0, 0)))+extrude(side(-1), P.gen_length+2*ew*.6, dir=(1, 0, 0)).moved(Location((a0-ew*.6, 0, 0)))
        full = make_face(Polyline(*[pol(r, a) for r, a in ((h0, -a_out), (h1, -a_out), (h1, a_out), (h0, a_out))], close=True))
        e_ = extrude(full, ew*.7, dir=(1, 0, 0))
        return s+e_.moved(Location((a0-ew, 0, 0)))+e_.moved(Location((a1+ew*.3, 0, 0)))
    for j, nm in enumerate('uvw'):                               # 12 slots / 10 poles: u -u -v v w -w ..., pairs of neighbours share a phase
        idx = [i for i in range(P.slots) if (i//2) % 3 == j]
        add(f'coil_{nm}', 'copper_insulated', 'stator', coil, at=[Location((0, 0, 0), (sp*i, 0, 0)) for i in idx], group='generator', ref_mass='generator_stator', tol=12, fill=.65, kind='published', what=f'tooth coils, phase {nm.upper()}; two turns-in-hand form coils, vacuum impregnated', process='form-wound copper strip, mica tape, resin rich', located_by='slot', held_by='slot wedge', access='after the segment is out')
    add('slot_wedge', 'winding_epoxy', 'stator', lambda: extrude(make_face(Polyline(*[pol(r, sp/2+a) for r, a in ((r1, -sw/2+.004), (rs-.5, -sw/2+.004), (rs-.5, sw/2-.004), (r1, sw/2-.004))], close=True)), P.gen_length, dir=(1, 0, 0)).moved(Location((a0, 0, 0))), at=[Location((0, 0, 0), (sp*i, 0, 0)) for i in range(P.slots)], group='generator', ref_mass='generator_stator', tol=14, what='semi-magnetic slot wedge. The reference tooth tips leave a 20 mm slot mouth that a 27 mm form coil cannot pass; open slots with these wedges keep the same field', process='pultruded glass with iron powder', located_by='notches in tooth sides', held_by='driven axially', access='axial; loosens with age')
    fr = y0-45*g; sd0, sd1 = S['sdisc0'], S['sdisc1']
    def frame():
        s = tube(sd0, sd1, No, y0+20*g)+tube(a0-20*g, sd0, fr, y0-2.*g)
        for l in around(12, 2900*g): s -= cyl(sd0-5, sd1+5, 520*g).moved(l)
        rib = box(S['mb2'], sd0, 1650*g, fr+10*g, -15*g, 15*g)
        for l in around(12, 0, phase=15): s += rib.moved(l)
        s += tube(S['mb2']-0, sd0, 1650*g, 1690*g)
        return s
    add('stator_frame', 'steel_painted', 'stator', frame, holes=[(drill(48*g, sd0-5, sd1+5), around(72, 1290*g))], group='generator', ref_mass='generator_stator', tol=16, kind='published', what='stator spider: 80 mm disc, drum, twelve ribs (drum and ribs are ours)', process='S355 welded, stress relieved, drum turned', located_by='nose diameter 2200', held_by='72 M42 to nose flange', access='man-holes in the disc, 1.0 m')
    add('stator_bolt', 'steel_bolt', 'nacelle_shaft', lambda: bolt(42*g, sd0, n1+90*g, nut0=True), at=around(72, 1290*g), group='generator', tol=30, what='M42 bolts, stator disc to nose flange', process='10.9', located_by='tapped nose flange', held_by='tensioned', access='generator air space, through the man-holes')
    add('gen_seal', 'rubber', 'stator', lambda: tube(b1+30*g, b1+60*g, R-120*g, R+2*g)+tube(b1+60*g, b1+75*g, R-120*g, 5550*g)+tube(b1+60*g, S['nflange1']+85*g, 5530*g, 5550*g), group='generator', tol=16, what='rotor-to-nacelle seal carrier, labyrinth plus brush', process='moulded segments', located_by='nacelle front frame', held_by='clamps', access='nacelle')
    # ---- brake
    add('brake_disc', 'steel_machined', 'rotor', lambda: tube(b0, b1, 4640*g, R), group='brake', ref_mass='brake', tol=12, what='brake disc, a flat ring on the open end of the generator rotor', process='S355 segments, ground', located_by='rim spigot', held_by='100 M36 to rim', access='from the nacelle')
    out[-1].holes = [(drill(38*g, b0-5, b1+5), around(100, (R+ri)/2))]
    def cal():
        c = 4840*g; bm = (b0+b1)/2
        s = box(b0-62*g, b1+110*g, c-170*g, c+130*g, -240*g, 240*g)-box(b0-2*g, b1+2*g, c-201*g, c+140*g, -300*g, 300*g)
        s = s+box(b0-62*g, b1+110*g, y0+25*g, c-165*g, -240*g, 240*g)-box(b0-2*g, b1+2*g, 4635*g-15*g, c+140*g, -300*g, 300*g)
        s = s-box(b0-100*g, S['act1']+S['ew']+3*g, 4500*g, 5100*g, -300*g, 300*g)
        return s
    add('brake_caliper', 'steel_yellow', 'stator', cal, at=around(10, 0, phase=9), group='brake', ref_mass='brake', tol=14, what='hydraulic calipers; hold the rotor for service, do not stop it from speed', process='bought in', located_by='stator disc edge', held_by='bolted brackets', access='nacelle, pads change by hand')
    add('rotor_lock', 'steel_yellow', 'stator', lambda: cyl(sd1, sd1+420*g, 130*g), at=[Location((0, 0, 0), (a, 0, 0))*Location((0, 4250*g, 0)) for a in (0, 180)], group='brake', tol=14, what='rotor lock pin actuator: engages the disc before anyone enters the hub', process='34CrNiMo6 pin', located_by='stator disc bore', held_by='bolts', access='nacelle')
    return out
