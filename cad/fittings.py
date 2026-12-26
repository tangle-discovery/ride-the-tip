"""What a person standing in the nacelle would see besides the big machinery: cabinets with doors, coolers with tubes, pump skids, cables on trays, hoist, rails, ladder, lamps.
Shapes and places are ours (assumed); no maker's part is copied. Frame 'nacelle' unless said otherwise: origin on the yaw axis at the tower top, X downwind, Z up. Millimetres at the reference size, times P.g."""
import math
import numpy as np
from build123d import *
from lib import *
from drivetrain import stations
from nacelle import shaft_loc

def parts(P, nodes):
    out = []; g = P.g; S = stations(P); add = lambda *a, **q: out.append(Part(*a, **q)); V = lambda *p: Vector(*(float(c)*g for c in p))
    def bx(x0, x1, y0, y1, z0, z1): return Solid.make_box((x1-x0)*g, (y1-y0)*g, (z1-z0)*g).moved(Location(V(x0, y0, z0)))
    def rod(p, q, r):
        p, q = V(*p), V(*q); return Solid.make_cylinder(r*g, (q-p).length, Plane(origin=p, z_dir=(q-p)))
    def ring(c, d, R, r): return Solid.make_torus(R*g, r*g, Plane(origin=V(*c), z_dir=d))
    def one(s): return s.solids()[0]
    def bent(pts, r, rad):
        q = [V(*p) for p in pts]; return one(sweep(Plane(origin=q[0], z_dir=q[1]-q[0])*Circle(r*g), FilletPolyline(*q, radius=rad*g)))
    def curve(p, q, a, b, r): p, q = V(*p), V(*q); return one(sweep(Plane(origin=p, z_dir=a)*Circle(r*g), Spline(p, q, tangents=[a, b])))
    def slats(x0, x1, y0, y1, z0, z1, pitch=28., t=3.):
        """louvre: inclined plates between y0 and y1"""
        o = []; h = pitch*.8
        for i in range(int((z1-z0-h)/pitch)):
            z = z0+i*pitch; f = make_face(Polyline(V(x0, y0, z), V(x0, y1, z+h-t), V(x0, y1, z+h), V(x0, y0, z+t), close=True)); o.append(one(extrude(f, (x1-x0)*g, dir=(1, 0, 0))))
        return o
    C = lambda o: Compound(children=o)
    fl = 1330.; ye = 5060.; X = [-1900+i*880 for i in range(6)]; top = fl+2200           # floor, cabinet row, cabinet tops
    box_mesh = lambda *b: (lambda: __import__('gltf_out').tessellate(bx(*b), 25, .9))      # the page keeps plain boxes
    # ---- converter: six cabinets, doors inboard, removable panels outboard
    def cabinet():
        o = [bx(-400, 400, -430, 430, 0, 100), bx(-430, 430, -470, 470, 100, 2200)]
        for x0, x1 in ((-426, -3), (3, 426)):
            d = bx(x0, x1, -494, -470, 110, 2190); a, b = x0+55, x1-55
            for z0, z1 in ((240, 640), (1690, 2070)): d = d-bx(a, b, -495, -469, z0, z1); o += slats(a, b, -493, -471, z0+4, z1)
            o.append(one(d))
        for z0, z1, lv in ((110, 795, False), (805, 1495, False), (1505, 2190, True)):
            d = bx(-422, 422, 470, 488, z0, z1)
            if lv: d = d-bx(-330, 330, 469, 489, z0+120, z1-120); o += slats(-330, 330, 487, 471, z0+124, z1-120)
            o.append(one(d))
        return C(o)
    def hardware():
        o = []
        for s in (1, -1):
            o += [bx(s*38-17, s*38+17, -500, -494, 1080, 1260), rod((s*38, -500, 1190), (s*38, -528, 1190), 11), bx(s*38-11, s*38+11, -542, -528, 1070, 1205)]
            for z in (330, 1150, 1960): o.append(rod((s*418, -503, z-45), (s*418, -503, z+45), 9))
            for y in (-400, 400): o += [rod((s*370, y, 2200), (s*370, y, 2214), 16), ring((s*370, y, 2249), (1, 0, 0), 28, 7)]
            for z in (150, 755, 845, 1455, 1545, 2150):
                for x in (395, 140): o.append(rod((s*x, 488, z), (s*x, 493, z), 9))
        return C(o)
    cab = [Location(V(x, ye, fl)) for x in X]; E = dict(group='electrical', ref_mass='converter')
    add('converter_cabinet', 'cabinet', 'nacelle', cabinet, at=cab, mesh=box_mesh(-430, 430, -500, 500, 0, 2200), tol=25, fill=.135, what='full-power converter, six parallel cabinets: two doors with louvres inboard, removable panels outboard', process='bought in; drawn as closed bodies, contents not drawn', located_by='plinth', held_by='bolts', access='port walkway, doors inboard', **E)
    add('converter_hardware', 'steel_machined', 'nacelle', hardware, at=cab, mesh='skip', tol=20, what='door levers, hinges, lifting eyes, panel screws', process='bought in', located_by='cabinets', held_by='screws', access='walkway', **E)
    def sign(): return C([one(extrude(make_face(Polyline(V(x-80, -494, 1480), V(x+80, -494, 1480), V(x, -494, 1618), close=True)), 2*g, dir=(0, -1, 0))) for x in (-215, 215)])
    add('warning_sign', 'steel_yellow', 'nacelle', sign, at=cab, mesh='skip', tol=20, what='warning plates on the doors, left blank', process='printed plate', located_by='door', held_by='rivets', access='walkway', **E)
    def duct():
        o = [bx(-2330, 2940, ye+60, ye+340, top+160, top+400)]+[bx(x-140, x+140, ye+70, ye+330, top, top+160) for x in X]
        for x in [x-440 for x in X[1:]]: o += [bx(x-14, x+14, ye+30, ye+60, top+160, top+430), bx(x-14, x+14, ye+340, ye+370, top+160, top+430), bx(x-14, x+14, ye+60, ye+340, top+400, top+430)]
        return C(o)
    add('busbar_duct', 'aluminium', 'nacelle', duct, tol=25, fill=.12, what='busbar duct joining the six cabinets', process='folded sheet, bolted flanges', located_by='cabinet tops', held_by='bolts', access='ladder', **E)
    # ---- cables: generator terminal box -> tray over the cabinets -> one cable into each; three more across to the transformer
    sd1 = S['nflange0']/g; tb = Location((0, 0, 0), (-13, 0, 0))
    def tbox():
        o = [bx(sd1, sd1+200, 3990, 4400, -420, 420), bx(sd1+200, sd1+214, 3975, 4415, -435, 435)]
        o += [rod((sd1+214, y, z), (sd1+222, y, z), 10) for y in (4000, 4390) for z in (-400, -200, 0, 200, 400)]+[rod((sd1+214, 4195, -350+140*i), (sd1+262, 4195, -350+140*i), 46) for i in range(6)]
        return C([q.moved(tb) for q in o])
    add('generator_terminal_box', 'cabinet', 'stator', tbox, tol=25, fill=.3, group='electrical', what='terminal box on the stator disc, six cable glands', process='welded sheet', located_by='stator disc', held_by='bolts', access='nacelle floor')
    T0 = shaft_loc(P)*tb; ax = (shaft_loc(P)*Location((1, 0, 0))).position-shaft_loc(P).position; zt = top+600; lane = [ye-420+80*i for i in range(6)]
    def gcab():
        o = []
        for i in range(6):
            p = (T0*Location(V(sd1+262, 4195, -350+140*i))).position*(1/g); m = (-4100, lane[i], zt)
            o += [curve(tuple(p), m, ax, (1, 0, 0), 32), bent([m, (X[i], lane[i], zt), (X[i], lane[i], top)], 32, 250)]
        return C(o)
    add('generator_cable', 'rubber', 'nacelle', gcab, tol=14, fill=.7, mesh='skip', group='electrical', what='generator cables, one to each converter cabinet', process='flexible copper cable', located_by='tray', held_by='cleats', access='tray over the cabinets')
    def tray():
        a, b = -4150, 2900; z0, z1 = zt-60, zt+40; o = [bx(a, b, ye-478, ye-470, z0, z1), bx(a, b, ye+30, ye+38, z0, z1)]
        o += [bx(x-14, x+14, ye-470, ye+30, z0, z0+22) for x in np.arange(X[0]+80-880/3*7, b-20, 880/3)]
        for x in [q-380 for q in X]: o += [bx(x-20, x+20, y-20, y+20, top, z0) for y in (ye-450, ye+10)]
        for x in (-4000, -3000): o += [bx(x-25, x+25, y-25, y+25, fl, z0) for y in (ye-450, ye+10)]
        o += [bx(3000, 3008, -4700, 4600, z0, z1), bx(3392, 3400, -5250, 4980, z0, z1)]+[bx(3008, 3392, y-14, y+14, z0, z0+22) for y in np.arange(-4650, 4601, 300)]
        o += [bx(x-25, x+25, y-25, y+25, fl, z0) for x in (3030, 3370) for y in (-2550, 2550)]
        return C(o)
    add('cable_tray', 'aluminium', 'nacelle', tray, tol=25, mesh='skip', group='electrical', what='ladder trays: over the converter, and across to the transformer', process='bolted profiles', located_by='cabinet tops and floor', held_by='bolts', access='ladder')
    def tcab():
        o = []
        for j in range(3): y0, x1, y1 = ye-310+90*j, 3100+100*j, -5020-90*j; o.append(bent([(2690, y0, top), (2690, y0, zt), (x1, y0, zt), (x1, y1, zt), (2350, y1, zt), (2350, y1, fl+100+2400)], 34, 180))
        return C(o)
    add('transformer_lv_cable', 'rubber', 'nacelle', tcab, tol=14, fill=.7, mesh='skip', group='electrical', what='converter to transformer, three phases', process='flexible copper cable', located_by='tray', held_by='cleats', access='tray')
    # ---- transformer: bushings, cable box, lid bolts, high-voltage cables down into the floor. Local frame of the tank
    tl = Location(V(400, -ye, fl+100)); TR = dict(group='electrical', ref_mass='transformer')
    def bush():
        o = []
        for x in (-900, 0, 900):
            q = [(2850, 0), (2850, 120), (2880, 120), (2880, 60)]
            for i in range(9): z = 2900+i*58; q += [(z, 60), (z+22, 118-i*3), (z+30, 118-i*3), (z+34, 58)]
            q += [(3425, 56), (3425, 0)]; o.append(one(rev([(a*g, b*g) for a, b in q], 'Z')).moved(Location(V(x, -380, 0))))
        return C(o)
    add('transformer_bushing', 'winding_epoxy', 'nacelle', bush, at=[tl], mesh='skip', tol=20, what='66 kV bushings on the lid', process='cast resin', located_by='lid', held_by='flange bolts', access='starboard walkway, earthed first', **TR)
    def tbx():
        o = [bx(1750, 2150, -330, 330, 900, 2400), bx(2150, 2162, -345, 345, 885, 2415)]+[rod((2162, y, z), (2170, y, z), 11) for y in (-320, 320) for z in np.linspace(910, 2390, 7)]
        o += [rod((q, -735, 2850), (q, -735, 2868), 14) for q in np.linspace(-1680, 1680, 17)]+[rod((x, -380, 3425), (x, -380, 3490), 26) for x in (-900, 0, 900)]
        return C(o)
    add('transformer_cable_box', 'cabinet', 'nacelle', tbx, at=[tl], tol=25, fill=.3, mesh='skip', what='low-voltage cable box on the end wall; lid bolts and bushing terminals', process='welded sheet', located_by='tank', held_by='bolts', access='walkway', **TR)
    def hv(): return C([bent([(400+x, -ye-380, fl+100+3490), (400+x, -ye-380, fl+100+3800), (400+x, -ye-930, fl+100+3800), (400+x, -ye-930, fl)], 38, 240) for x in (-900, 0, 900)])
    add('transformer_hv_cable', 'rubber', 'nacelle', hv, tol=14, fill=.6, mesh='skip', group='electrical', what='66 kV cables, down through the floor to the tower', process='XLPE cable', located_by='cleats on the cover ribs', held_by='cleats', access='starboard walkway')
    # ---- coolers on the roof
    def rad():
        o = [bx(-75, 75, -1435, 1435, 0, 170), bx(-75, 75, -1435, 1435, 2130, 2300), bx(-75, 75, -1435, -1375, 170, 2130), bx(-75, 75, 1375, 1435, 170, 2130)]
        o += [bx(-45, 45, y-7, y+7, 170, 2130) for y in np.arange(-1330, 1331, 38)]                      # flat tubes
        for s in (1, -1): o += [bx(*sorted((s*45, s*52)), -1375, 1375, z-3, z+3) for z in np.arange(230, 2100, 60)]      # guard bars across them, both faces
        return C(o)
    H = dict(group='cooling', ref_mass='hvac')
    add('radiator', 'aluminium', 'nacelle', rad, at=[Location(V(5300, y, 10250)) for y in (-4500, -1500, 1500, 4500)], mesh=box_mesh(-75, 75, -1435, 1435, 0, 2300), tol=25, fill=.5, what='free-flow cooler panels on the roof: the storm that loads the machine also cools it. Flat tubes between two headers', process='brazed aluminium', located_by='roof posts', held_by='bolted frame', access='roof hatch, harness', **H)
    def mani():
        o = []
        for s in (1, -1):
            a, b = sorted((s*700, s*5600)); o.append(rod((5055, a, 10010), (5055, b, 10010), 62)); o += [bent([(5055, s*y, 10072), (5055, s*y, 10335), (5225, s*y, 10335)], 38, 90) for y in (900, 5300)]
        return C(o)
    add('radiator_manifold', 'aluminium', 'nacelle', mani, tol=16, fill=.15, mesh='skip', what='header pipes that feed the cooler panels', process='stainless tube', located_by='clamps on the cooler posts', held_by='clamps', access='roof', **H)
    # ---- pump skids under the risers
    sk = [Location(V(3700, 4900, fl)), Location(V(3700, -4900, fl), (0, 0, 180))]
    def skid():
        o = [bx(-700, 700, y0, y0+80, 0, 120) for y0 in (-500, 420)]+[bx(x, x+80, -420, 420, 0, 120) for x in (-700, -40, 620)]+[bx(-690, 690, -490, 490, 120, 128)]
        o += [bx(-560, -170, -330, 330, 128, 190), bx(-600, -560, -300, 300, 128, 1050), bx(-170, -130, -300, 300, 128, 1050)]
        o += [rod((-130, y, z), (-95, y, z), 16) for y in (-260, 260) for z in (250, 450, 650, 850, 1000)]+[rod((330, 300, 128), (330, 300, 260), 60), rod((330, 300, 260), (330, 300, 1500), 150)]
        return C(o)
    add('cooling_skid', 'steel_painted', 'nacelle', skid, at=sk, mesh=box_mesh(-700, 700, -500, 500, 0, 1100), tol=20, fill=.5, what='skid with the end plates of the heat exchanger and the expansion tank, generator air and converter water to glycol', process='welded frame', located_by='frame', held_by='bolts', access='walkway', **H)
    add('exchanger_plates', 'steel_machined', 'nacelle', lambda: C([bx(-554+i*16, -546+i*16, -280, 280, 192, 1020) for i in range(24)]), at=sk, mesh='skip', tol=20, fill=.3, what='plate pack of the heat exchanger', process='pressed stainless plates', located_by='tie bolts', held_by='end plates', access='walkway', **H)
    def pump():
        z = 420; o = [rod((60, -200, z), (170, -200, z), 165), rod((170, -200, z), (230, -200, z), 95), bx(230, 250, -340, -60, z-150, z+150), bx(60, 170, -290, -110, 128, z-164), bx(300, 520, -290, -110, 128, z-137)]
        f = [V(250, -200+r*math.cos(a), z+r*math.sin(a)) for i in range(28) for r, a in ((112, 2*math.pi*(i-.28)/28), (138, 2*math.pi*(i-.2)/28), (138, 2*math.pi*(i+.2)/28), (112, 2*math.pi*(i+.28)/28))]
        o += [one(extrude(make_face(Polyline(*f, close=True)), 330*g, dir=(1, 0, 0))), rod((580, -200, z), (650, -200, z), 130), bx(340, 470, -270, -130, z+139, z+230)]
        return C(o)
    add('cooling_pump', 'cast_iron_painted', 'nacelle', pump, at=sk, mesh='skip', tol=20, fill=.6, what='circulating pump with its finned motor and terminal box', process='bought in', located_by='skid', held_by='bolts', access='walkway', **H)
    def pipes(): return C([bent([(115, -200, 587), (115, -200, 1000), (115, -300, 1000), (0, -300, 1000), (0, -300, 1370)], 42, 45), ring((0, -300, 1230), (0, 0, 1), 90, 10), bent([(-130, 200, 900), (40, 200, 900), (40, 300, 900), (180, 300, 900)], 36, 45)])
    add('skid_pipe', 'aluminium', 'nacelle', pipes, at=sk, mesh='skip', tol=16, fill=.3, what='pump to riser with a stop valve, exchanger to expansion tank', process='stainless tube', located_by='flanges', held_by='clamps', access='walkway', **H)
    # ---- hoist
    def rail():
        I = make_face(Polyline(*[V(-3400, y, z) for y, z in ((-110, 9000), (110, 9000), (110, 9025), (8, 9025), (8, 9325), (110, 9325), (110, 9350), (-110, 9350), (-110, 9325), (-8, 9325), (-8, 9025), (-110, 9025))], close=True))
        o = [one(extrude(I, 8550*g, dir=(1, 0, 0)))]
        for s in (1, -1): o += [bx(4450, 4950, *sorted((s*122, s*136)), 8840, 9170)]+[rod((x, s*30, 9091), (x, s*122, 9091), 65) for x in (4560, 4840)]
        o += [bx(4450, 4950, -122, 122, 8840, 8860), rod((4400, 0, 8680), (5000, 0, 8680), 160), rod((5000, 0, 8680), (5140, 0, 8680), 120), bx(4250, 4400, -170, 170, 8520, 8840)]
        return C(o)
    add('service_crane', 'steel_yellow', 'nacelle', rail, mesh=lambda: __import__('gltf_out').tessellate(C([bx(-3400, 5150, -110, 110, 9000, 9350), bx(4400, 5000, -350, 350, 8500, 9000)]), 25, .9), group='nacelle', tol=20, what='rail hoist over the hatch: I-beam, trolley on four wheels, drum and motor', process='bought in', located_by='roof beams', held_by='bolts', access='floor')
    def hook():
        z = 6900; o = [rod((x, s*100, z+140), (x, s*100, 8560), 9) for x in (4650, 4750) for s in (1, -1)]+[bx(4600, 4800, -135, -115, z-40, z+140), bx(4600, 4800, 115, 135, z-40, z+140), rod((4700, -115, z+50), (4700, 115, z+50), 88)]
        o += [bx(4640, 4760, -115, 115, z-90, z-40), rod((4700, 0, z-90), (4700, 0, z-180), 27)]
        c = V(4700, 0, z-270); a = [c+Vector(0, 90*g*math.sin(t), 90*g*math.cos(t)) for t in np.radians(np.linspace(0, 265, 9))]; e = math.radians(265)
        o.append(one(sweep(Plane(origin=a[0], z_dir=(0, 1, 0))*Circle(24*g), Spline(*a, tangents=[(0, 1, 0), (0, math.cos(e), -math.sin(e))]))))
        return C(o)
    add('crane_hook', 'steel_machined', 'nacelle', hook, mesh='skip', group='nacelle', tol=16, what='hook block on four falls', process='forged hook', located_by='ropes', held_by='ropes', access='floor')
    # ---- rails, ladder, lamps
    def hand():
        o = []
        def run(pts):
            for a, b in zip(pts[:-1], pts[1:]):
                a, b = np.array(a, float), np.array(b, float); d = (b-a)/np.linalg.norm(b-a); p, q, m = a+d*24, b-d*24, np.array([-d[1], d[0]])*3
                o.extend(rod((*p, fl+z), (*q, fl+z), 19) for z in (560, 1078)); o.append(one(extrude(make_face(Polyline(*[V(*t, fl+5) for t in (p+m, q+m, q-m, p-m)], close=True)), 110*g, dir=(0, 0, 1))))
            o.extend(rod((*p, fl), (*p, fl+1100), 23) for p in pts)
        run([(5640, -960), (4900, -960), (4150, -960), (4150, 0), (4150, 960), (4900, 960), (5640, 960)])
        A = np.radians(np.linspace(-32, -14, 3)); run([(4090*math.cos(a), 4090*math.sin(a)) for a in A]); run([(4090*math.cos(a), 4090*math.sin(a)) for a in -A])
        for s in (1, -1): run([(-4180, s*2380), (-3480, s*2380)])
        return C(o)
    add('handrail', 'steel_yellow', 'nacelle', hand, mesh='skip', group='nacelle', ref_mass='platform', tol=20, fill=.3, what='handrails with knee rail and kick plate round the hatch and the bedplate opening', process='tube, welded', located_by='floor', held_by='bolts', access='floor')
    add('roof_ladder', 'aluminium', 'nacelle', lambda: C([bx(2320, 2380, y-10, y+10, fl, 9550) for y in (-3625, -3175)]+[rod((2350, -3615, z), (2350, -3185, z), 14) for z in np.arange(fl+280, 9500, 280)]), mesh='skip', group='nacelle', ref_mass='platform', tol=20, what='ladder from the floor to the roof hatch', process='welded', located_by='floor', held_by='bolted feet and hatch frame', access='floor')
    def roof(x, y, d=45.):                                       # height of the inside of the roof
        q = P.cover_half(True, d*g); zz = []
        for c in q[:-1]: o = np.argsort(c[:, 1]); zz.append(float(np.interp(y*g, c[o, 1], c[o, 2])))
        return float(np.interp(x*g, [c[len(c)//2, 0] for c in q[:-1]], zz))/g
    L = lambda: [(x, -1900, min(roof(x-600, -1900), roof(x+600, -1900))-160) for x in (-2300, 300, 2900)]
    def lamp(): return C([s for x, y, z in L() for s in (bx(x-620, x+620, y-70, y+70, z, z+45), bx(x-625, x-605, y-75, y+75, z-30, z), bx(x+605, x+625, y-75, y+75, z-30, z), *[rod((x+d, y, z+45), (x+d, y, roof(x+d, y)-6), 9) for d in (-450, 450)])])
    add('work_lamp', 'aluminium', 'nacelle', lamp, mesh='skip', group='nacelle', tol=20, what='lamp bodies under the roof', process='bought in', located_by='roof', held_by='hangers', access='ladder')
    add('work_lamp_lens', 'glass_laminate', 'nacelle', lambda: C([bx(x-604, x+604, y-60, y+60, z-28, z) for x, y, z in L()]), mesh='skip', group='nacelle', tol=20, what='lamp lenses: the light source', process='polycarbonate', located_by='lamp body', held_by='clips', access='ladder')
    # ---- inside the bedplate: a lamp, and the deck one steps onto from the side doors
    zl = 4650; zr = 5164                                         # rod tops 8 mm under the casting, read off its surface at the reference size
    add('bedplate_lamp', 'aluminium', 'nacelle', lambda: C([bx(-370, -230, -620, 620, zl, zl+45), bx(-375, -225, -625, -605, zl-30, zl), bx(-375, -225, 605, 625, zl-30, zl)]+[rod((-300, y, zl+45), (-300, y, zr), 9) for y in (-450, 450)]), mesh='skip', group='nacelle', tol=20, what='lamp inside the bedplate', process='bought in', located_by='bedplate', held_by='hangers', access='ladder from the yaw deck')
    add('bedplate_lamp_lens', 'glass_laminate', 'nacelle', lambda: bx(-360, -240, -604, 604, zl-28, zl), mesh='skip', group='nacelle', tol=20, what='lamp lens: a light source', process='polycarbonate', located_by='lamp body', held_by='clips', access='ladder from the yaw deck')
    rt = P.tower_od[-1]/2/g
    add('yaw_deck', 'grating', 'tower_top', lambda: one(tube(-2300*g, -2260*g, 520*g, (rt-70)*g, 'Z')-bx(-2150, -1250, -450, 450, -2400, -2200)), mesh='skip', group='tower', ref_mass='Tower', tol=20, fill=.12, what='yaw deck in the top of the tower: open grating with a hatch over the ladder and a hole for the cable loop', process='galvanised grating', located_by='brackets on the tower wall', held_by='bolts', access='tower ladder')
    # ---- pitch cabinets in the hub, one a blade; the door looks at the shaft axis
    def pcab(): return C([bx(-500, 500, -300, 300, 26, 880), bx(-490, -4, -290, 290, 4, 26), bx(4, 490, -290, 290, 4, 26)]+[bx(sx-40, sx+40, sy-30, sy+30, 880, 900) for sx in (-400, 400) for sy in (-230, 230)])
    def phw():
        o = []
        for s in (1, -1): o += [bx(s*45-14, s*45+14, -70, 70, -2, 4), rod((s*45, 0, -2), (s*45, 0, -24), 9), bx(s*45-9, s*45+9, -15, 85, -34, -24)]+[rod((s*484, y-35, -4), (s*484, y+35, -4), 8) for y in (-200, 200)]
        return C(o+[rod((x, 300, 700), (x, 345, 700), 26) for x in (-300, -180, -60, 60, 180, 300)])
    pc = [Location((0, 0, 0), (60+120*i, 0, 0))*Location((-300*P.k, 0, 2000*P.k)) for i in range(3)]; hs = lambda f: (lambda: f() if P.k == g else scale(f(), P.k/g))
    add('pitch_cabinet', 'cabinet', 'rotor', hs(pcab), at=pc, mesh=box_mesh(-500, 500, -300, 300, 0, 900), group='hub', ref_mass='Hub_System', tol=20, fill=.12, what='pitch controller and backup energy, one per blade', process='bought in; contents not drawn', located_by='bracket', held_by='rubber mounts', access='from inside the hub')
    add('pitch_cabinet_hardware', 'steel_machined', 'rotor', hs(phw), at=pc, mesh='skip', group='hub', ref_mass='Hub_System', tol=20, what='door levers, hinges, cable glands', process='bought in', located_by='cabinet', held_by='screws', access='from inside the hub')
    # ---- motors on the yaw and pitch gearboxes: from z = 0 up, terminal box on the +x side
    def motor():
        f = [V(r*math.cos(a), r*math.sin(a), 25) for i in range(30) for r, a in ((139, 2*math.pi*(i-.26)/30), (167, 2*math.pi*(i-.17)/30), (167, 2*math.pi*(i+.17)/30), (139, 2*math.pi*(i+.26)/30))]
        o = [rod((0, 0, 0), (0, 0, 25), 200), one(extrude(make_face(Polyline(*f, close=True)), 295*g, dir=(0, 0, 1)))]
        o.append(one(rev([(a*g, b*g) for a, b in ((320, 0), (320, 164), (344, 164), (344, 128), (428, 128), (428, 166), (482, 166), (500, 146), (500, 0))], 'Z')))
        o += [bx(167, 262, -78, 78, 110, 270), bx(262, 270, -84, 84, 104, 276), rod((243, 0, 104), (243, 0, 84), 20)]+[rod((200*.9*math.cos(a), 200*.9*math.sin(a), 25), (200*.9*math.cos(a), 200*.9*math.sin(a), 38), 9) for a in np.linspace(.2, 2*math.pi+.2, 13)[:-1]]
        return C(o)
    ya, yz = P.yaw_marks; pa, pz = P.pitch_marks; M = dict(process='bought in', located_by='gearbox spigot', held_by='flange bolts', tol=20, fill=.8)
    add('yaw_motor', 'cast_iron_painted', 'nacelle', motor, at=[l*Location((0, 0, yz)) for l in ya], mesh='skip', group='yaw', ref_mass='yaw', what='yaw motor with fins, friction brake and terminal box', access='nacelle floor, lifted by the service crane', **M)
    add('yaw_motor_cable', 'rubber', 'nacelle', lambda: rod((243, 0, -480), (243, 0, 84), 12), at=[l*Location((0, 0, yz)) for l in ya], mesh='skip', group='yaw', tol=20, what='motor cable, down through the floor', process='flexible cable', located_by='gland', held_by='clips', access='floor')
    add('pitch_motor', 'cast_iron_painted', 'blade_axis', hs(motor), at=[l*Location((0, 0, pz), (180, 0, 0)) for l in pa], mesh='skip', group='hub', ref_mass='Hub_System', what='pitch motor with fins, brake and terminal box', access='from inside the hub', **M)
    # ---- caliper cylinders, bolts and their hydraulic line on the stator disc
    x1 = (S['brake1']/g+110) if 'brake1' in S else 6940.; rl = 4440.
    def cylinders():
        o = [rod((x1, r, z), (x1+34, r, z), 62) for r, z in ((4800, -145), (4800, 0), (4800, 145))]+[rod((x1, r, z), (x1+16, r, z), 15) for r in (4695, 4945) for z in (-210, -70, 70, 210)]
        return C(o+[bx(sd1+18, sd1+44, rl-30, rl+30, -45, 45), bx(sd1, sd1+18, rl-12, rl+12, -30, 30)])
    B = dict(group='brake', process='bought in', located_by='caliper body', held_by='bolts', access='nacelle', tol=20)
    ca = [Location((0, 0, 0), (9+36*i, 0, 0)) for i in range(10)]
    add('brake_cylinder', 'steel_machined', 'stator', cylinders, at=ca, mesh='skip', what='caliper piston covers and bolts, tee piece of the hydraulic line', **B)
    add('brake_hose', 'rubber', 'stator', lambda: C([curve((sd1+44, rl, 0), (x1+34, 4800, 0), (1, .25, 0), (-1, .3, 0), 11)]), at=ca, mesh='skip', what='hydraulic hose to each caliper', **B)
    # ---- wind sensors on the roof: two of everything
    mt = [Location(V(6100, y, 9476)) for y in (-3000, 3000)]; W = dict(group='nacelle', tol=20, process='bought in', located_by='roof', held_by='bolts', access='roof, harness')
    add('met_mast', 'steel_painted', 'nacelle', lambda: C([rod((0, 0, 0), (0, 0, 20), 130), rod((0, 0, 20), (0, 0, 2200), 45), bx(-30, 30, -700, 700, 2200, 2260), rod((0, 0, 2260), (0, 0, 3300), 9)]+[rod((0, y, 2260), (0, y, 2480), 17) for y in (-650, 650)]), at=mt, mesh=lambda: __import__('gltf_out').tessellate(C([rod((0, 0, 0), (0, 0, 2600), 45), bx(-30, 30, -700, 700, 2200, 2260)]), 20, .9), what='mast with crossbar and lightning rod', **W)
    def sensors():
        z = 2480; o = [rod((0, -650, z), (0, -650, z+130), 30), rod((0, -650, z+130), (0, -650, z+170), 16)]
        for a in (90, 210, 330):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); o.append(rod((16*c, -650+16*s, z+150), (118*c, -650+118*s, z+150), 6))
            o.append(one(Solid.make_cone(4*g, 48*g, 70*g, Plane(origin=V(150*c+35*s, -650+150*s-35*c, z+150), z_dir=(-s, c, 0)))))
        o += [rod((0, 650, z), (0, 650, z+130), 30), rod((-260, 650, z+148), (200, 650, z+148), 11), bx(200, 430, 646, 654, z+60, z+260), rod((-300, 650, z+148), (-260, 650, z+148), 24)]
        return C(o)
    add('wind_sensor', 'cabinet', 'nacelle', sensors, at=mt, mesh='skip', what='cup anemometer and wind vane', **W)
    add('aviation_light', 'winding_epoxy', 'nacelle', lambda: C([rod((0, 300, 2260), (0, 300, 2290), 60), rod((0, 300, 2290), (0, 300, 2520), 88)]), at=mt, mesh='skip', what='red obstruction light', **W)
    return out
