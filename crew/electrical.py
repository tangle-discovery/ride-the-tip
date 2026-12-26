"""Converter, transformer, 66 kV switchgear, control, cable trays. Frame nacelle, millimetres. Everything here is our own design: sizes assumed from common practice, no maker's part.
Fronts look to port (+y), where the opened machine shows them. Each cabinet has its own local frame: x across, front at y = 0, body towards -y, z up from its base."""
import json, math, pathlib, random
import numpy as np
from build123d import *
from layout import P, S, FLOOR, MEZZ
from lib import Part
import kit, bore
from fnmatch import fnmatch
from kit import cube, cyl, rod, tube, prism, rev, _ext, _face, _poly, _circ, _all, _one, put, line, grid, bolt_circle

REPLACES = ['converter_cabinet', 'converter_hardware', 'warning_sign', 'busbar_duct', 'generator_cable', 'cable_tray', 'transformer_lv_cable', 'transformer_bushing', 'transformer_cable_box', 'transformer_hv_cable', 'transformer_core', 'transformer_coil', 'transformer_tank']
OPEN = {}
COAT = {'pcb': (.02, .16, .07), 'bus_insulation': (.55, .05, .03), 'pressboard_cylinder': (.62, .45, .25), 'end_ring': (.62, .45, .25), 'disc_spacer': (.66, .50, .30), 'lead_support': (.58, .42, .24), 'hv_disc': (.50, .22, .09), 'lv_winding': (.55, .26, .10), 'silica_gel': (.85, .30, .02), 'battery': (.10, .12, .16),
        'tank': (.36, .42, .43), 'tank_cover': (.36, .42, .43), 'tank_fin': (.36, .42, .43), 'conservator': (.36, .42, .43), 'gis_vessel': (.62, .65, .66), 'gis_bus': (.62, .65, .66), 'epoxy_barrier': (.45, .13, .06), 'terminal_block': (.55, .56, .52), 'mimic_line': (.05, .05, .05), 'insulating_mat': (.10, .10, .11)}
L = Location
F = L((0, 0, 0), (-90, 0, 180))                                  # a panel drawn in xy looking up z: turned to look at +y, its y upwards
B = L((0, 0, 0), (90, 0, 0))                                     # the same looking at -y
def at(x=0, y=0, z=0, *r): return L((x, y, z), r) if r else L((x, y, z))
def mul(A, C): return [a*c for a in A for c in C]
def ey(pts, y0, y1): return _ext(_face(_poly([(x, y0, z) for x, z in pts])), (0, y1-y0, 0))      # outline in xz pushed along y
def ex(pts, x0, x1): return _ext(_face(_poly([(x0, y, z) for y, z in pts])), (x1-x0, 0, 0))
def frame(w0, h0, w1, h1, t): return _ext(_face(_poly([(-w0/2, -h0/2, 0), (w0/2, -h0/2, 0), (w0/2, h0/2, 0), (-w0/2, h0/2, 0)]), _poly([(-w1/2, -h1/2, 0), (w1/2, -h1/2, 0), (w1/2, h1/2, 0), (-w1/2, h1/2, 0)])), (0, 0, t))

def fuse(s): q = list(s.solids()); return _one(q[0]+q[1:]) if len(q) > 1 else q[0]
def studnut(d, t):
    """stud welded to the deck, through a foot t thick whose top is z = 0, with its nut: no hole in the deck"""
    return _all(kit.stud(d, t+1.3*d).moved(at(0, 0, -t)), kit.nut(d))
def weldring(d): return tube(d/2+2.5, d/2+.05, 3)                 # bead round the foot of a welded stud; lies in a countersink of the piece the stud holds
def arm(x, y0, z, h, ys, gap=.8):
    """square arm from y0 to a sloping wall, its end cut to the wall. ys: the wall at the corners (x-, z-), (x+, z-), (x-, z+), (x+, z+), measured on the casting"""
    cy = sum(ys)/4; s = 1 if cy > y0 else -1; a = (ys[1]-ys[0]+ys[3]-ys[2])/(4*h); b = (ys[2]-ys[0]+ys[3]-ys[1])/(4*h); n = Vector(-a, 1, -b).normalized()*s
    return _one(cube(x-h, x+h, *sorted((y0, cy+s*60)), z-h, z+h)-cube(-200, 200, -200, 200, 0, 300).moved(Plane(origin=Vector(x, cy-s*gap, z), z_dir=n).location))
# the wall of the casting where the ladder of the hub cables runs: x, z of the lower corner of an arm 36 wide, y of the wall at its corners (z, z+36 at x; z, z+36 at x+36). Measured on yaw.bedplate
WALL = [(-3727, 4068, 1420.6, 1432.6, 1434.2, 1444.9), (-3727, 4308, 1481.3, 1487.7, 1492.0, 1498.0), (-3464, 3931, 1476.7, 1487.8, 1491.3, 1502.3), (-3464, 4171, 1536.4, 1543.3, 1548.0, 1554.7), (-3052, 3737, 1592.9, 1601.2, 1608.5, 1616.3), (-3052, 3977, 1642.1, 1647.3, 1654.6, 1659.9),
        (-2502, 3487, 1782.9, 1788.2, 1799.1, 1803.9), (-2502, 3727, 1809.4, 1811.8, 1821.8, 1824.0), (-2003, 3237, 1973.5, 1974.6, 1988.1, 1989.1), (-2003, 3477, 1975.3, 1974.9, 1987.5, 1986.4), (-1553, 2987, 2153.2, 2151.1, 2166.4, 2163.3), (-1553, 3227, 2132.4, 2128.5, 2142.3, 2138.4), (-1193, 2787, 2292.5, 2286.9, 2302.1, 2296.6), (-1193, 3027, 2254.3, 2248.3, 2262.6, 2256.7)]
# solid share of what is drawn full and is not: frames folded from 2.5 mm sheet, plinths from 4 mm, boxes with some devices in them, posts of square tube, a capacitor is a film roll in a thin can (1100 kg/m3)
FILL = {'conv_frame': .23, 'ctrl_frame': .23, 'gis_frame': .23, 'dist_frame': .23, 'conv_base': .13, 'ctrl_base': .13, 'gis_base': .13, 'dist_base': .13, 'marshalling_box': .1, 'gis_drive': .35, 'isolator_drive': .35, 'header_frame': .25, 'battery_rack': .28, 'dc_capacitor': .41, 'gis_dome': .3}
# holes made by what goes through: (part, bolt, axes of the bolt in the bolt's own frame, radius, from, to along the axis). Radius of the thread = tapped
FX, BX = F, B
def drills(TH, tz, ZC):
    X9 = L((0, 0, 0), (90, 0, 0)); br = [at(0, 0, 0, 0, 0, a)*L((0, 0, 246), (0, 90, 0)) for a in range(0, 360, 24)]
    return [('core_packet_?', 'yoke_bolt', [X9], 11, -300, 300), ('core_yoke_?', 'yoke_bolt', [X9], 11, -300, 300), ('core_frame*', 'yoke_bolt', [X9], 11, -300, 300), ('core_frame*', 'tie_rod', [L()], 13, 0, 3000),
     ('tank_cover', 'cover_bolt*', [L()], 9, TH, TH+30), ('tank', 'cover_bolt*', [L()], 9, TH-30, TH+1), ('tank_cover', 'hv_socket', [L()], 40, -30, 2), ('tank_cover', 'lv_bushing', [L()], 43, -30, 2),
     ('tank_cover', 'bushing_ring', bolt_circle(100, 8), 6, -30, 14), ('tank_cover', 'pressure_relief', bolt_circle(120, 6, start=30), 6, TH, TH+50), ('conservator', 'conservator_bolt', [L()], 6.1, -60, 0), ('conservator_cover', 'conservator_bolt', [L()], 6.1, -60, 0),
     ('oil_cooler', 'cooler_bolt', [L()], 6.6, 300, 2200), ('cooler_head', 'cooler_bolt', [L()], 6.6, 300, 2200), ('tank', 'braid', [at(x, 0, -14)*FX for x in (-9, 9)], 3, -20, 0), ('tank_cover', 'braid', [at(x, 0, 19)*FX for x in (-9, 9)], 3, -20, 0),
     ('choke_core', 'choke_bolt', [at(0, 108, 0)*FX], 6.5, -240, 0), ('choke_clamp', 'choke_bolt', [at(0, 108, 0)*FX], 6.5, -240, 0), ('cold_plate', 'module_screw', [L()], 3, -46, 0), *[(f'{t}_{q}', f'{t}_door_screw', [L()], r_, -40, 1) for t in ('conv', 'gis', 'ctrl', 'dist') for q, r_ in (('door', 4.5), ('frame', 4))], ('tray_hanger', 'hanger_bolt', [at(x, y, 5190) for x in (-42, 42) for y in (4080, 4105)], 9, 5.5, 12), ('phase_bar', 'bar_bolt', [at(0, -385)*FX], 6.3, -50, 2), ('lv_plate', 'lv_plate_bolt', [FX], 6.3, -40, 0),
     ('gis_vessel', 'gis_flange_bolt', [L()], 8.8, -70, 5), ('gis_foot', 'gis_flange_bolt', [L()], 8.8, -70, 5), ('gis_dome', 'gis_flange_bolt', [L()], 8.8, -70, 5), ('cable_box', 'cable_box_bolt', [L()], 6, 970, 1017), ('cable_end', 'plug_ring', [at(56*math.cos(a), 56*math.sin(a), 918) for a in (.8, 2.36, 3.9, 5.5)], 5, 0, 31),
     ('gis_bus', 'bus_bolt', [L()], 6.3, -31, 0), ('bus_end', 'bus_bolt', [L()], 6.3, -31, 0), ('bus_bellows', 'bus_bolt', [L()], 6.3, -31, 0), ('bus_bellows', 'bus_braid', [at(20), at(400)], 4, -17, 5),
     ('aux_core*', 'aux_bolt', [at(0, 106)*FX], 8.5, -240, 0), ('aux_clamp*', 'aux_bolt', [at(0, 106)*FX], 8.5, -240, 0), ('tray_hanger', 'hanger_bolt', [at(x, y, 5190) for x in (-42, 42) for y in (4080, 4105)], 6.4, -5, 12), ('tray_hanger', 'tray_clamp', [at(0, y, CB) for y in (4010, 4390)], 4, -20, 6), ('deck_rail_ctrl', 'base_bolt_104', [L()], 8.8, -105, 1), ('deck_rail_aux', 'base_bolt_104', [L()], 8.8, -105, 1), ('main_tray*', 'tray_clamp', [at(0, y, CB) for y in (4010, 4390)], 4.4, -20, 6)]
def cut(o, z, r, a, b): return bore.hole(Plane(origin=Vector(*o), z_dir=Vector(*z)).location, r, a, b)
def finish(out, DRILL, CUT):
    d = {p.name: p for p in out}; cuts = {n: list(c) for n, c in CUT.items()}
    for n in cuts:
        if n not in d: print('electrical: hole for a part that is not there:', n)
    for a, b, ax, r, t0, t1 in DRILL:
        tools = [l*x for n, p in d.items() if fnmatch(n, b) for l in p.at for x in ax]
        for n in [n for n in d if fnmatch(n, a)]: cuts.setdefault(n, []).extend(bore.drill(d[n].shape, d[n].at, tools, r, t0, t1, f'{n} by {b}'))
    for n, c in cuts.items():
        if n in d: d[n].shape = bore.wrap(d[n].shape, c)
    for n, f in FILL.items():
        if n in d: d[n].fill = f
        else: print('electrical: no part', n)
    return out

def parts(P, N):
    out = []; rnd = random.Random(15); CUT = {}
    def add(name, mat, shape, places=None, what='', held='bolts', node='nacelle', **q): places = places or None; out.append(Part(name, mat, node, shape, at=list(places) if places is not None else [L()], group='electrical', what=what, held_by=held, kind='assumed', process=q.pop('process', 'bought in'), access=q.pop('access', 'walkway'), located_by=q.pop('located_by', 'frame'), **q))
    # ======================================================================== shared: a cabinet of width w, height h, depth d
    FEET16 = []
    def cabinet(tag, w, h, d, at_, doors, mat='cabinet', base=150, louv=True, rail=0, ey=36, bx=None, glands=None, roof=None):
        """doors: one entry a cabinet: (left angle, right angle); None = taken off"""
        t = 40
        zc = -base+rail; pk = (0, 45) if base-rail > 60 else (18, 18)
        # four M16 8.8 hold each cabinet in an emergency stop: a pocket in the plinth, open to the inside, for head and spanner
        bx = bx or max(w/4+100, 0); bX = {'conv': (-bx, 350), 'gis': (-bx, 215), 'ctrl': (-320, bx)}.get(tag, (-bx, bx))      # upstairs clear of the cross beams of the deck; converters: past the support bar under the floor at x 915..985
        wells = [q for x in bX for q in (cube(x-28, x+28, -60.1, 18-ey, zc+8, min(zc+58, -6)), cube(x-28, x+28, -d+ey-18, -d+60.1, zc+8, min(zc+58, -6)), cyl(8.8, 30, zc-10, x, -ey), cyl(8.8, 30, zc-10, x, -d+ey))]
        FEET16.extend((a*at(x, y, zc+8), 104 if tag in ('ctrl', 'dist') else 64) for a in at_ for x in bX for y in (-ey, -d+ey))
        add(f'{tag}_base', 'galvanised', lambda: _all(*[_one(cube(-w/2+2, w/2-2, y0, y0+60, zc, 0)-[cube(x-70, x+70, y0-1, y0+61, zc+pk[0], zc+pk[0]+pk[1]) for x in (-w/4, w/4-(66 if tag == 'gis' else 0))]-wells) for y0 in (-60, -d)], *[cube(x-25, x+25, -d+60, -60, -28.5 if rail else -60, -2) for x in (-w/2+40, w/2-40)]), at_, 'plinth frame with openings for the fork: cables pass under the cabinet', 'four M16 8.8 through the deck')
        add(f'{tag}_frame', mat, lambda: _all(*[cube(x-t/2, x+t/2, y-t/2, y+t/2, 0, h-2) for x in (-w/2+t/2+2, w/2-t/2-2) for y in (-t/2-4, -d+t/2+2)], *[cube(-w/2+t+2, w/2-t-2, y-t/2, y+t/2, z, z+t) for y in (-t/2-4, -d+t/2+2) for z in (0, h-t-2)], *[cube(x-t/2, x+t/2, -d+t+2, -t-4, z, z+t) for x in (-w/2+t/2+2, w/2-t/2-2) for z in (0, h-t-2)]), at_, 'cabinet frame of folded profiles', 'welded corners')
        add(f'{tag}_side', mat, lambda: _all(cube(-w/2, -w/2+2, -d+2, -4, 2, h-2), cube(w/2-2, w/2, -d+2, -4, 2, h-2)), at_, 'side sheets', 'screws')
        add(f'{tag}_roof', mat, lambda: _one(cube(-w/2, w/2, -d, 0, h-2, h)-[cyl(62, 9, h-5, x, -d+190) for x in np.linspace(-w/2+130, w/2-130, 3)]-[cyl(24, 9, h-5, x, y) for x, y in {'conv': [(q, -200) for q in ROOF_], 'ctrl': [(0, -200)], 'gis': [(110, -130)], 'dist': [(110, -110)]}[tag]]), at_, 'roof sheet with cable openings', 'screws')
        add(f'{tag}_roof_gland', 'plastic_black', lambda: _all(*[tube(76, 47, 14, h).moved(at(x, -d+190)) for x in np.linspace(-w/2+130, w/2-130, 3)], *[tube(61.8, 47, 6, h-6).moved(at(x, -d+190)) for x in np.linspace(-w/2+130, w/2-130, 3)]), at_, 'sealing grommets in the roof', 'pressed in')
        gl = glands or [(x, y, 24) for x in np.linspace(-w/2+140, w/2-140, 4) for y in ((-d+160, -d+280) if d > 400 else (-d+130,))]
        rf = roof or [0]*len(at_)                          # what goes through the three roof openings of each cabinet: radius of the cable, 0 = blind
        for r in sorted(set(rf)): add(f'{tag}_roof_seal_{r:g}'.replace('.', '_'), 'rubber', (lambda r=r: tube(46.9, r+.3, 4, h-4) if r else _all(cyl(46.9, 4, h-4), cyl(30, 3, h+.1))), [a*at(x, -d+190) for a, q in zip(at_, rf) if q == r for x in np.linspace(-w/2+130, w/2-130, 3)], 'seal round the cable' if r else 'blind plug in an unused opening', 'pressed into the grommet')
        add(f'{tag}_floor', 'galvanised', lambda: _one(cube(-w/2+44, w/2-44, -d+46, -46, 0, 3)-[cyl(r, 9, -3, x, y) for x, y, r in gl]), at_, 'gland plate in the floor', 'screws')
        if not glands: add(f'{tag}_floor_gland', 'plastic_black', lambda: _all(tube(33, 24.2, 8, 3), _one(tube(23.8, 17, 26, -12)+cyl(18, 5, -10))), mul(at_, [at(x, y) for x, y, _ in gl]), 'cable glands, plugged until used', 'lock nut')
        add(f'{tag}_back', mat, lambda: kit.door(w-6, h-6), [a*at(0, -d, h/2)*B for a in at_], 'back panel', 'twelve captive screws')
        add(f'{tag}_eye', 'zinc_flake', lambda: kit.eyebolt(12), mul(at_, [at(x, y, h) for x in (-w/2+48, w/2-48) for y in (-60, -d+60)]), 'lifting eyes', 'thread in the frame')
        D = []; hw = (w-8)/2
        for a, (l, r) in zip(at_, doors):
            for s, ang in ((-1, l), (1, r)):
                if ang is None: continue
                D.append((s, a*at(s*(w/2-1), 1, h/2, 0, 0, -s*ang)*at(-s*(hw/2+2), 0, 0)*F))
        dl = [q for _, q in D]; ST = {}
        for a, dr_ in zip(at_, doors):
            for s, g in zip((-1, 1), dr_):
                if g: ST[g] = 1
        for g in ST:                          # strap from the side sheet to the edge of a leaf that stands open
            c, s_ = math.cos(math.radians(g)), math.sin(math.radians(g)); x1, y1 = (3, 3) if g < 90 else (19, 1+2*s_+25*c+.3)
            for sd in (1, -1):
                q = [a for a, dr_ in zip(at_, doors) if dr_[1 if sd > 0 else 0] == g]
                if q: add(f'{tag}_hinge_strap_{g}{"" if sd > 0 else "_l"}', 'zinc_flake', (lambda sd=sd, x1=x1, y1=y1: _all(*[_one(cube(*sorted((sd*w/2, sd*(w/2+3))), -40, y1, z-30, z+30)+cube(*sorted((sd*w/2, sd*(w/2+x1))), y1-3, y1, z-30, z+30)) for z in (h*.12, h*.5, h*.88)])), q, 'hinge straps of the leaf that stands open', 'screws')
        add(f'{tag}_door', mat, lambda: kit.door(hw, h-8), dl, 'door leaf with folded edge and stiffener', 'three hinges')
        add(f'{tag}_door_field', mat, lambda: _all(frame(hw-130, h*.42, hw-144, h*.42-14, 5)), [q*at(0, h*.02, 25) for q in dl], 'pressed field that stiffens the door', 'pressed')
        add(f'{tag}_door_screw', 'zinc_flake', lambda: kit.bolt(8, 38, 'button'), [q*at(x, y, 25) for q in dl for x in (-hw/2+24, hw/2-24) for y in (-h/2+26, h/2-26)], 'captive corner screws, in threads of the frame when the door is shut', 'thread')
        add(f'{tag}_gasket', 'rubber', lambda: _all(frame(w-14, h-14, w-40, h-40, 7)), [a*at(0, -3.4, h/2)*F*at(0, 0, -3.2) for a in at_], 'door seal', 'glued')
        add(f'{tag}_hinge', 'plastic_black', lambda: kit.hinge(110), [q*at(-s*(hw/2-24), z, 25) for s, q in D for z in (-h*.38, 0, h*.38)], 'door hinges', 'screws')
        add(f'{tag}_latch', 'plastic_black', lambda: kit.latch(), [q*at(s*(hw/2-34), 0, 25) for s, q in D if s < 0], 'swing lever latch', 'screws')
        if louv: add(f'{tag}_louvre', 'plastic_grey', lambda: kit.louvre(hw*.66, 210, 8), [q*at(0, z, 25) for s, q in D for z in (-h*.36, h*.37)], 'air grille with filter', 'clips')
        add(f'{tag}_triangle', 'label_yellow', lambda: prism([(-55, -32), (55, -32), (0, 63)], .6), [q*at(rnd.uniform(-9, 9)-20*s, h*.2+rnd.uniform(-6, 6), 25, 0, 0, rnd.uniform(-3, 3)) for s, q in D], 'warning triangle', 'glued')
        add(f'{tag}_sticker', 'label', lambda: kit.label(105, 58), [q*at(rnd.uniform(-40, 40), h*(.1-.045*k)+rnd.uniform(-8, 8), 25, 0, 0, rnd.uniform(-2.5, 2.5)) for s, q in D for k in range(2)], 'identification and warning labels', 'glued')
        add(f'{tag}_plate', 'steel_machined', lambda: kit.data_plate(130, 90), [q*at(0, -h*.15, 25) for s, q in D if s > 0], 'data plate', 'rivets')
        return dl
    # ======================================================================== converter: six cabinets 880 apart
    W, H, DD = 860, 2150, 950; CX = [-2400+430+i*880 for i in range(6)]; cv = [at(x, 5400, FLOOR+150) for x in CX]
    dc = cabinet('conv', W, H, DD, cv, [(0, 0), (None, None), (112, None), (None, None), (104, None), (0, 28)], roof=[45, 45, 35, 35, 35, 35])
    for i in range(6): add(f'conv_number_{i}', 'paint_dark', (lambda i=i: extrude(Text(str(i+1), 64, align=(Align.CENTER, Align.CENTER)), 1.2)), [cv[i]*at(0, -.1, H+42)*F], 'cabinet number', 'painted')
    add('conv_name_strip', 'label', lambda: _all(kit.plate(W-60, 74, 3, 6), cube(-W/2+40, W/2-40, -41.9, -36.9, 0, 3), cube(-W/2+40, W/2-40, -41.9, -39, -25, -.1)), [c*at(0, -3.2, H+42)*F for c in cv], 'name strip over the doors, on an angle on the roof', 'screws')
    lamps = [c*at(x, -.1, H+42)*F for c in cv for x in (-330, -290, 290, 330)]
    for k, m_ in enumerate(('led_green', 'label_yellow', 'led_red', 'glass')): add(f'conv_lamp_{k}', m_, lambda: rev([(0, 0), (13, 0), (13, 5), (9, 13), (0, 15)]), lamps[k::4], 'signal lamps over the doors: ready, warning, fault, voltage present', 'nut')
    c0, c5 = cv[0]*at(W/4, 26, 0), cv[5]*at(-W/4, 26, 0)
    add('conv_panel', 'plastic_black', lambda: _all(_one(kit.plate(270, 200, 24, 10)-kit.plate(236, 150, 9, 3).moved(at(0, 14, 20))), *[cyl(7, 3, 24, x, -80) for x in (-90, -54, -18, 18, 54, 90)]), [c0*at(0, 5, 1500)*F], 'operator panel of the converter', 'clamps')
    add('conv_panel_glass', 'glass', lambda: kit.plate(235, 149, 1.4, 3), [c0*at(0, 26.8, 1514)*F], 'glass over the screen', 'glued')
    add('conv_screen', 'paint_blue', lambda: _all(kit.plate(234, 148, 1.2, 3)), [c0*at(0, 25.1, 1514)*F], 'screen of the converter', 'glued')
    add('conv_lamp_strip', 'led', lambda: cube(-200, 200, -62, -44.2, H-54, H-42), [cv[i] for i in (1, 2, 3, 4)], 'light strip that comes on with the door', 'magnets')
    add('module_label', 'label', lambda: cube(-70, 70, 3, 3.6, 100, 122), [cv[i]*at(x, -60, 95+660*r) for i in (1, 3) for x in (-205, 205) for r in range(3)], 'phase and serial number of the drawer', 'glued')
    add('conv_isolator', 'plastic_red', lambda: _all(rev([(0, 0), (52, 0), (52, 8), (34, 12), (34, 26), (0, 26)]), cube(-13, 13, -58, 58, 26, 48)), [c5*at(0, 0, 1210)*F], 'isolator of the grid side, can be locked', 'nut'); add('conv_isolator_generator', 'plastic_red', lambda: _all(rev([(0, 0), (52, 0), (52, 8), (34, 12), (34, 26), (0, 26)]), cube(-13, 13, -58, 58, 26, 48)), [c0*at(0, 0, 1210)*F], 'isolator of the generator side, can be locked: opens the disconnectors of both generator systems, because the magnets give voltage as soon as the rotor creeps', 'nut')
    add('conv_isolator_plate', 'label_yellow', lambda: _one(kit.plate(150, 150, 1.6, 8)-cyl(53, 9, -2)), [c*at(0, 0, 1210)*F for c in (c0, c5)], 'yellow plate behind the isolator', 'rivets')
    add('conv_socket', 'paint_blue', lambda: _one(kit.plate(86, 110, 40, 8)+rod((0, 6, 36), (0, 40, 88), 27)), [cv[0]*at(-W/4, 26, 1500)*F], 'service socket', 'four screws')
    add('conv_folder', 'plastic_grey', lambda: _all(cube(-150, 150, -112, 100, 0, 2), cube(-150, 150, -112, -108, 2.1, 34), cube(-150, 150, -108, 30, 32, 34)), [c0*at(0, 0, 640)*F], 'pocket for the drawings', 'rivets')
    # ---- cabinets 1 and 3: power modules, two columns of three drawers
    dr = [cv[i]*at(x, -60, 95+660*r) for i in (1, 3) for x in (-205, 205) for r in range(3)]
    add('module_tray', 'galvanised', lambda: ey([(-170, 0), (170, 0), (170, 110), (168, 110), (168, 2), (-168, 2), (-168, 110), (-170, 110)], -640, 0), dr, 'drawer that carries one phase of the power electronics', 'runners')
    add('module_runner', 'zinc_flake', lambda: _all(cube(-186, -170.5, -630, -20, -12, 24), cube(170.5, 186, -630, -20, -12, 24)), dr, 'runners of the drawer', 'screws to the side rails'); add('module_rail', 'galvanised', lambda: kit.box(863.6, 30, 36, 3).moved(at(0, -907.8, 0, 0, 0, 90)), [cv[i]*at(s*406.2, 0, 101+660*r) for i in (1, 3) for s in (1, -1) for r in range(3)], 'side rail from post to post: carries the drawers', 'M8 to the posts')
    add('module_front', 'cabinet', lambda: _one(cube(-172, 172, 0, 3, 0, 128)-[rod((x, -9, 64), (x, 9, 64), 11) for x in (-60, 0, 60)]), dr, 'front strip of the drawer', 'four screws')
    add('module_handle', 'plastic_black', lambda: kit.handle(90), mul(dr, [at(x, 3, 64)*F*at(0, 0, 0, 0, 0, 90) for x in (-125, 125)]), 'pull handles', 'screws')
    add('cold_plate', 'aluminium', lambda: _one(cube(-160, 160, -330, -300, 128, 560)-[rod((x, -299, z), (x, -312, z), 5) for x in (-150, 150) for z in (140, 340, 548)]), dr, 'water-cooled plate behind the power modules', 'two brackets')
    add('cold_plate_foot', 'galvanised', lambda: kit.bracket(80, 170, 40, 4).moved(L((0, -330, 2), (0, 0, -90))), mul(dr, [at(x) for x in (-120, 120)]), 'foot of the cold plate', 'M8')
    ig = mul(dr, [at(x, -300, 345)*F for x in (-104, 0, 104)])
    add('power_module', 'plastic_black', lambda: _one(kit.plate(96, 190, 34, 4)+cube(-10, 10, -44, 80, 33, 40)-[cyl(4, 60, -9, x, y) for x in (-41, 41) for y in (-86, 86)]), ig, 'power semiconductor module, one half bridge', 'four screws in thermal paste')
    add('module_screw', 'zinc_flake', lambda: kit.bolt(6, 44, 'socket'), mul(ig, [at(x, y, 34) for x in (-41, 41) for y in (-86, 86)]), 'module screws', 'torque in two rounds')
    add('module_terminal', 'copper', lambda: _one(cube(-15, 15, -20, 20, 34, 37)+cube(-15, 15, 17, 20, 34, 58)+cube(-15, 15, 17, 62, 56, 59)), mul(ig, [at(x, 62) for x in (-26, 26)])+mul(ig, [at(0, -66, 0, 0, 0, 180)]), 'power terminals', 'M8')
    add('pcb', 'plastic_grey', lambda: kit.plate(84, 104, 1.6, 3), [g*at(0, -8, 52) for g in ig], 'gate driver board', 'four stand-offs')
    def chips():
        q = random.Random(4); o = [cube(-34, -16, -34, -6, 53.6, 58), cube(4, 30, -40, -16, 53.6, 57), cube(-30, 26, 26, 40, 53.6, 64), cube(-36, -24, 6, 20, 53.6, 66), cube(-20, -8, 6, 20, 53.6, 66)]
        return _all(*o, *[cube(x, x+q.uniform(3, 7), y, y+4, 53.6, 56) for x, y in ((0, 0), (9, 0), (18, 0), (0, 9), (9, 9), (18, 9), (28, 2), (30, 12), (-6, -30), (-6, -20))])
    add('driver_chips', 'plastic_black', chips, ig, 'parts on the driver board', 'solder')
    add('driver_standoff', 'brass', lambda: _all(*[cyl(2.5, 12, 40, x, y) for x in (-14, 14) for y in (-48, 40)]), ig, 'stand-offs under the driver board', 'thread')
    for k, (nm, mt, th, z0) in enumerate((('laminated_bus_plus', 'copper', 3, 566), ('bus_insulation', 'plastic_red', 1.5, 569), ('laminated_bus_minus', 'copper', 3, 570.5))):
        add(nm, mt, (lambda th=th, z0=z0, k=k: _all(cube(-150+4*k, 150-4*k, -620, -238+12*k, z0, z0+th), *([cube(x-14, x+14, -241+12*k, -238+12*k, 420, z0) for x in ((-130, -26, 78) if k == 0 else (-78, 26, 130))] if k != 1 else []))), dr, 'laminated busbar from the modules back to the capacitors: plus, insulation, minus', 'M8 and insulating bushes')
    add('snubber', 'paint_white', lambda: _all(kit.plate(58, 42, 30, 4), *[cube(x-4, x+4, -30, -20, 4, 7) for x in (-18, 18)]), mul(dr, [at(x, -262+0, 573.5) for x in (-104, 0, 104)]), 'snubber capacitors on the busbar', 'M8')
    add('water_port', 'brass', lambda: _all(kit._hexc(24, 16, 0, True), cyl(9, 26, 16)), mul(dr, [at(s, -330, z)*B for s, z in ((-90, 480), (90, 480))]), 'quick couplings of the cold plate', 'thread')
    mp = [cv[i]*at(0, y) for i in (1, 3) for y in (-560, -640)]
    add('riser_pipe', 'stainless', lambda: kit.pipe([(0, 0, 60), (0, 0, 2170)], 42.4, None, 2), mp, 'cold and warm riser between the two columns of drawers', 'clamps')
    add('riser_clip', 'zinc_flake', lambda: kit.p_clip(42.4), [m*at(0, 0, z, 0, 90, 90) for m in mp for z in (300, 960, 1620, 2050)], 'clamps of the risers', 'M8 on a rail')
    add('riser_rail', 'galvanised', lambda: cube(18+0, 30, -700, -500, 0, 34).moved(at(4-0, 0, 0)), [cv[i]*at(0, 0, z-17) for i in (1, 3) for z in (300, 960, 1620, 2050)], 'rail across the cabinet that carries the risers', 'screws')
    def hs(s, y): return lambda: kit.hose([(s*90, -356, 480), (s*90, -430, 480), (s*(90-34), y, 505), (s*20+s*10, y, 520), (s*14+s*0, y, 520)][:-1]+[(s*-205+s*205+s*26, y, 520)], 14)
    for s, nm, y in ((1, 'cold', -560), (-1, 'warm', -640)):
        # from the plate to the riser: the riser stands at local x = -+205
        add(f'module_hose_{nm}', 'hose_black', (lambda s=s, y=y: kit.hose([(s*90, -372.2, 480), (s*90, -420, 480), (150, y+30, 440), (182, y, 430)], 15)), [d for i, d in enumerate(dr) if (i//3) % 2 == 0], f'{nm} water hose of the drawer', 'crimped ends')
        add(f'module_hose_{nm}_r', 'hose_black', (lambda s=s, y=y: kit.hose([(s*90, -372.2, 480), (s*90, -420, 480), (-150, y+30, 440), (-182, y, 430)], 15)), [d for i, d in enumerate(dr) if (i//3) % 2 == 1], f'{nm} water hose of the drawer', 'crimped ends')
    add('module_loom', 'cable_grey', lambda: _all(*kit.bundle([(-150, -205, 330), (-60, -200, 300), (60, -203, 306), (166, -210, 300), (166, -240, 150), (150, -300, 60)], 6, 5)), dr, 'control wires from the driver boards', 'ties')
    RING = [c*at(0, -200) for c in cv]+[at(x, 5500, MEZZ+100+1950-H) for x in (-2780, -1960, -1140)]+[at(x+110, -5050, MEZZ+80+1250-H) for x in (-2500, -1400, -300)]+[at(2960, -5670, MEZZ+120+1500-H)]
    add('conv_roof_ring', 'rubber', lambda: _one(rev([(13.8, H-7), (30, H-7), (30, H-2.1), (23.9, H-2.1), (23.9, H+.1), (30, H+.1), (30, H+4), (13.8, H+4)])), RING, 'ring round the pipe of the extinguishing gas', 'pressed in')
    add('conv_roof_plug', 'plastic_black', lambda: _all(_one(cyl(23.8, 8, H-8)+cyl(30, 4, H+.1))), [c*at(x, -200) for i, c in enumerate(cv) for x in ROOF_ if x and (i, x) not in ((2, -130), (2, 130), (0, 260), (5, 260), (0, -130), (1, -130))], 'plug in an unused opening', 'pressed in')
    add('conv_small_gland', 'plastic_black', lambda: _one(rev([(7.1, H-9), (30, H-9), (30, H-2.1), (23.9, H-2.1), (23.9, H+.1), (31, H+.1), (31, H+18), (7.1, H+18)])), [cv[i]*at(x, -200) for i, x in ((0, 260), (5, 260), (0, -130), (1, -130))], 'gland of a single cable: trip of the breaker, or motor of the earthing switch', 'lock nut')
    add('conv_front_gland', 'plastic_black', lambda: _one(rev([(20.3, H-9), (30, H-9), (30, H-2.1), (23.9, H-2.1), (23.9, H+.1), (31, H+.1), (31, H+18), (20.3, H+18)])), [cv[2]*at(x, -200) for x in (-130, 130)], 'gland of the chopper cables', 'lock nut')
    # ---- cabinet 2: capacitor bank, four shelves of 20
    c2 = cv[2]; sh = [c2*at(0, 0, 90+500*k) for k in range(4)]; cp = mul(sh, [at(x, y, 6) for x in np.linspace(-296, 296, 5) for y in (-150, -300, -450, -600)])
    add('capacitor_shelf', 'galvanised', lambda: _one(cube(-420, 420, -700, -50, 0, 6)-[cyl(12, 30, -9, x, y) for x in np.linspace(-222, 222, 4) for y in (-225, -375, -525)]+cube(-388, 388, -52, -50, -34, 1)), sh, 'shelf under one bank of capacitors', 'M8'); add('cabinet_side_rail', 'galvanised', lambda: kit.box(863.6, 30, 30, 3).moved(at(0, -907.8, -15, 0, 0, 90)), [s*at(q*404, 0, 0) for s in sh for q in (1, -1)]+[cv[4]*at(q*404, 0, 80+980*k) for k in range(2) for q in (1, -1)], 'side rail from post to post under a shelf', 'M8 to the posts')
    add('dc_capacitor', 'aluminium', lambda: rev([(0, 0), (56, 0), (58, 3), (58, 236), (55, 240), (55, 246), (58, 250), (58, 254), (0, 254)]), cp, 'film capacitor of the direct-current link', 'stud in the base')
    add('capacitor_lid', 'plastic_black', lambda: _one(rev([(0, 254), (52, 254), (52, 260), (0, 260)])+cube(-3, 3, -40, 40, 259, 268)), cp, 'lid with creepage rib', 'crimped')
    add('capacitor_post', 'brass', lambda: _all(*[_one(cyl(9, 18, 260, x)-cyl(4, 20, 270, x)) for x in (-22, 22)]), cp, 'terminals', 'moulded in')
    for k, (nm, mt, th, z0) in enumerate((('bank_bus_minus', 'copper', 3, 278), ('bank_bus_insulation', 'plastic_red', 1.5, 281), ('bank_bus_plus', 'copper', 3, 282.5))):
        add(nm, mt, (lambda th=th, z0=z0, k=k: _all(cube(-372+6*k, 372-6*k, -690, -78+8*k, z0, z0+th), *([cube(x-30, x+30, -78+8*k, -75+8*k, z0-90, z0+th) for x in ((-250, 60) if k == 0 else (-60, 250))] if k != 1 else []))), [s*at(0, 0, 6) for s in sh], 'laminated busbar over the bank', 'M8 to each terminal')
    add('bank_bolt', 'zinc_flake', lambda: kit.bolt(8, 14), mul(cp, [at(x, 0, 285.5) for x in (-22, 22)]), 'busbar bolts', 'torque and paint line')
    add('discharge_resistor', 'paint_green', lambda: _all(rod((-90, 0, 0), (90, 0, 0), 16), *[tube(19, 16, 8, z).moved(kit.X) for z in (-88, 80)], *[cube(x-3, x+3, -4, 4, -40, -19.1) for x in (-84, 84)]), [s*at(x, -76, 330) for s in sh for x in (-200, 200)][:8], 'discharge resistors: empty the bank within minutes', 'clips on the busbar')
    # ---- cabinet 4: two filter chokes with bare copper
    ch = [cv[4]*at(0, -430, 80+980*k) for k in range(2)]
    def ycore(): return _all(*[_one(cube(-370, 370, y, y+18.6, 60, 760)-cube(-250, -60, y-1, y+20, 170, 650)-cube(60, 250, y-1, y+20, 170, 650)) for y in np.linspace(-95, 76, 9)])
    add('choke_core', 'lamination', ycore, ch, 'three-limb core of the filter choke, stacked packets', 'tie bolts')
    add('choke_gap', 'plastic_red', lambda: _all(*[cube(x-61+1, x+61-1, 96.2, 99, z, z+4) for x in (-311, 0, 311) for z in (290, 410, 530)]), ch, 'gap spacers seen on the limbs', 'resin')
    turn = lambda: _ext(_face(_poly([(*q, 0) for q in kit._rr(196, 320, 34)]), _poly([(*q, 0) for q in kit._rr(132, 256, 14)])), (0, 0, 24))
    add('choke_turn', 'copper', turn, mul(ch, [at(x, 0, 180+36*i) for x in (-311, 0, 311) for i in range(13)]), 'turns of flat copper, edge wound', 'spacer combs')
    add('choke_comb', 'glass_laminate', lambda: _all(*[_one(cube(x-10, x+10, *sorted((s*160.2, s*167)), 172, 648)+[cube(x-10, x+10, *sorted((s*134, s*162)), 204.4+36*i, 215.6+36*i) for i in range(12)]) for x in (-46, 46) for s in (1, -1)]), mul(ch, [at(x) for x in (-311, 0, 311)]), 'combs that keep the turns apart', 'tape')
    add('choke_clamp', 'galvanised', lambda: _all(*[kit.angle(760, 60, 6).moved(at(-380, s*(101 if s > 0 else 96), z, 0, 0, 0) if s > 0 else L((380, -96, z), (0, 0, 180))) for s in (1, -1) for z in (60, 700)]), ch, 'clamping angles of the core', 'M12')
    add('choke_bolt', 'zinc_flake', lambda: _all(kit.bolt(12, 230).moved(at(0, 108, 0)*F), kit.nut(12).moved(at(0, -103, 0)*B)), mul(ch, [at(x, 0, z) for x in (-340, -150, 150, 340) for z in (90, 730)]), 'through bolts of the core', 'nut')
    add('choke_lead', 'copper', lambda: _one(cube(-25, 25, 163, 171, 216, 1184)+cube(-25, 25, 160.2, 164, 216, 240)+cube(-25, 25, 160.2, 164, 1160, 1184)), [ch[0]*at(x) for x in (-311, 0, 311)], 'copper bar from choke to choke', 'brazed to the turns')
    add('choke_lead_top', 'copper', lambda: _one(cube(-25, 25, 163, 171, 612, 1010)+cube(-25, 25, 160.2, 164, 612, 636)), [ch[1]*at(x) for x in (-311, 0, 311)], 'copper bar up to the breaker', 'brazed to the last turn')
    add('choke_shelf', 'galvanised', lambda: _all(*[cube(-420, 420, y-30, y+30, 0, 60) for y in (-120, 120)]), ch, 'rails the choke stands on', 'M12')
    add('choke_fan', 'plastic_black', lambda: kit.fan(180), [cv[4]*at(x, -30, 1940)*F for x in (-200, 200)], 'fans over the chokes', 'four screws')
    add('fan_plate', 'galvanised', lambda: _one(cube(-388, 388, -32, -30, 1810, 2070)-[rod((x, -40, 1940), (x, -20, 1940), 90) for x in (-200, 200)]), [cv[4]], 'plate that carries the fans', 'screws')
    # ---- cabinets 0 and 5: breaker, fuses, contactors
    bk = [cv[0], cv[5]]
    add('mount_plate', 'galvanised', lambda: cube(-385, 385, -512, -509, 3, 2090), bk, 'mounting plate', 'M8')
    add('breaker_body', 'plastic_grey', lambda: _one(cube(-230, 230, -509, -230, 1000, 1430)-cube(-150, 150, -240, -229, 1060, 1380)), bk, 'main circuit breaker', 'four M12')
    add('breaker_front', 'plastic_black', lambda: _all(cube(-148, 148, -240, -222, 1062, 1378), cube(-120, 20, -222, -218, 1260, 1350), cube(40, 60, -222, -170, 1090, 1230)), bk, 'front of the breaker with trip unit and charging lever', 'screws')
    add('breaker_button', 'plastic_red', lambda: _all(rod((-90, -222, 1130), (-90, -206, 1130), 16), rod((90, -222, 1330), (90, -212, 1330), 10)), bk, 'trip button', 'clip')
    add('breaker_button_on', 'led_green', lambda: _all(rod((-40, -222, 1130), (-40, -208, 1130), 16), rod((118, -222, 1330), (118, -212, 1330), 10)), bk, 'close button and lamp', 'clip')
    bars = mul(bk, [at(x) for x in (-155, 0, 155)])
    add('phase_bar', 'copper', lambda: _all(*[cube(-40, 40, y, y+10, 1430, 2060) for y in (-420, -395)], *[cube(-40, 40, y, y+10, 560, 1000) for y in (-420, -395)]), bars, 'phase bars, two a phase', 'M12 joints')
    add('bar_support', 'winding_epoxy', lambda: _one(cube(-250, 250, -450, -365, 0, 34)-[cube(x-41, x+41, y-.2, y+10.2, -5, 40) for x in (-155, 0, 155) for y in (-420, -395)]), [b*at(0, 0, z) for b in bk for z in (1560, 1880, 700)], 'bar supports of cast resin', 'M10')
    add('support_post', 'winding_epoxy', lambda: rod((0, -509, 17), (0, -450, 17), 17), [b*at(x, 0, z) for b in bk for z in (1560, 1880, 700) for x in (-200, 200)], 'post insulators', 'M10')
    add('bar_bolt', 'zinc_flake', lambda: _all(kit.bolt(12, 50).moved(at(0, -385)*F), kit.nut(12).moved(at(0, -420)*B)), mul(bars, [at(x, 0, z) for x in (-20, 20) for z in (1460, 1495, 960, 925, 600)]), 'joint bolts of the bars', 'spring washers')
    add('current_transformer', 'paint_dark', lambda: _one(_ext(_face(_poly([(x, y-402.5, 1690) for x, y in kit._rr(150, 130, 20)]), _poly([(x, y-402.5, 1690) for x, y in kit._rr(84, 39, 3)])), (0, 0, 60))), bars, 'current transformers round the phase bars', 'clamped')
    fu = mul(bk, [at(x, -509, 360) for x in np.linspace(-310, 310, 7)])
    add('fuse_base', 'plastic_grey', lambda: _all(cube(-38, 38, 0, 26, -110, 110), *[cube(-16, 16, 26, 52, z-14, z+14) for z in (-80, 80)]), fu, 'fuse bases', 'two screws')
    add('fuse_link', 'porcelain', lambda: _all(cube(-24, 24, 40, 88, -46, 46), *[cube(-22, 22, 42, 86, z-2, z+2) for z in (-48, 48)]), fu, 'fuse links', 'spring contacts')
    add('fuse_blade', 'zinc_flake', lambda: _all(*[cube(-3, 3, 52.1, 76, *sorted((s*50, s*98))) for s in (1, -1)]), fu, 'blade contacts of the fuses', 'press fit')
    ct = mul(bk, [at(x, -509, 175) for x in (-270, -110, 50, 210)])
    add('contactor', 'plastic_black', lambda: _all(cube(-62, 62, 0, 90, -70, 70), cube(-46, 46, 90, 128, -48, 48), cube(-18, 18, 128, 134, -30, 30)), ct, 'contactors: charging and filters', 'rail')
    add('contactor_screw', 'brass', lambda: _all(*[rod((x, 90, z), (x, 95, z), 6) for x in (-40, 0, 40) for z in (-60, 60)]), ct, 'terminal screws', 'thread')
    # ---- shared small things: rails with terminals, relays, wiring duct
    RAIL = []; TERM = []; RELAY = []; WIRE = []; MCB = []; DUCT = []
    def rail(a, x0, x1, z, y, kind):
        """one top-hat rail on a mounting plate whose face is at local y; filled with kind"""
        RAIL.append((a*at((x0+x1)/2, y, z), x1-x0)); x = x0+22; 
        while x < x1-24:
            if kind == 'T':
                for k in range(8):
                    if x > x1-24: break
                    TERM.append(a*at(x, y+8, z)); WIRE.append(a*at(x, y+8, z)); x += 8.2
                x += 11
            elif kind == 'R': RELAY.append(a*at(x+8, y+8, z)); WIRE.append(a*at(x+8, y+8, z)); x += 28 if rnd.random() < .85 else 60
            else: MCB.append(a*at(x+4, y+8, z)); WIRE.append(a*at(x+4, y+8, z)); x += 18 if rnd.random() < .88 else 40
    def duct(a, x0, x1, z, y): DUCT.append((a*at((x0+x1)/2, y, z), x1-x0))
    for b in bk: None
    # ======================================================================== control: cabinets on the port upper deck
    KX = [-2780+i*820 for i in range(3)]; ko = [at(x, 5700, MEZZ+100) for x in KX]; KW, KH, KD = 800, 1950, 550
    dk = cabinet('ctrl', KW, KH, KD, ko, [(None, None), (100, None), (0, 14)], base=100, rail=40, ey=30, glands=[(x, y, 26) for x in (-150, -70, 130, 200, 280) for y in (-400, -340)])
    add('ctrl_mount_plate', 'galvanised', lambda: cube(-355, 355, -472, -469, 60, 1890), ko, 'mounting plate', 'M8')
    for i, a in enumerate(ko):
        for k, z in enumerate((250, 480, 710, 940) if i != 0 else (250, 480, 710)): rail(a, -290, 290, z, -469, 'TRMT'[(k+i) % 4]); duct(a, -290, 290, z-115, -469)
        duct(a, -290, 290, (940 if i != 0 else 710)+115, -469)
        for x in (-322, 322): DUCT.append((a*at(x, -469, 1000, 0, 90, 0), 1700))
    rk = [ko[i]*at(0, 0, z) for i, zs in ((0, (980, 1270, 1560)), (1, (1230, 1520)), (2, (1230, 1520))) for z in zs]
    add('subrack', 'aluminium', lambda: _all(*[cube(s*225 if s > 0 else -227, 227 if s > 0 else -225, -400, -130, 0, 266) for s in (1, -1)], *[cube(-225, 225, y, y+12, z, z+10) for y in (-400, -142) for z in (0, 256)], *[cube(*sorted((s*227, s*242)), -132, -129, 0, 266) for s in (1, -1)]), rk, '19 inch rack, six units high', 'four screws')
    add('rack_bracket', 'galvanised', lambda: _all(*[cube(*sorted((s*230, s*233)), -469, -133, 20, 246) for s in (1, -1)]), rk, 'brackets from rack to plate', 'M6')
    cards = [r*at(-225+35.2*(k+.5), 0, 0) for r in rk for k in range(13) if rnd.random() < .93]
    add('card_front', 'plastic_grey', lambda: cube(-17.2, 17.2, -130, -127.5, 3, 263), cards, 'front plates of the plug-in cards', 'two screws')
    add('pcb_card', 'paint_green', lambda: cube(-1, 1, -380, -130, 14, 252), cards, 'plug-in cards', 'guides')
    add('card_connector', 'plastic_black', lambda: _all(cube(-9, 9, -127.5, -116, 60, 130), cube(-6, 6, -127.5, -122, 160, 176)), cards, 'front plugs', 'latches')
    add('card_led', 'led_green', lambda: _all(*[rod((x, -127.5, z), (x, -126, z), 1.8) for x in (-6, 6) for z in (215, 224, 233, 242)]), cards, 'status lamps', 'soldered')
    add('card_led_red', 'led_red', lambda: rod((0, -127.5, 200), (0, -126, 200), 2.2), cards[::4], 'fault lamps', 'soldered')
    add('card_lever', 'plastic_red', lambda: _all(cube(-14, 14, -127.5, -112, 4, 12), cube(-14, 14, -127.5, -112, 254, 262)), cards[::2], 'levers that push a card out', 'pins')
    hm = ko[2]*at(200, 0, 0)
    # panel PC on the closed leaf of cabinet 3
    add('hmi_panel', 'plastic_black', lambda: _all(_one(kit.plate(330, 240, 26, 10)-kit.plate(292, 200, 9, 3).moved(at(0, 0, 22))), *[cyl(7, 3, 26, x, -110) for x in (-60, -20, 20, 60)]), [ko[2]*at(-200, 26, 1350)*F], 'operator panel', 'clamps')
    add('hmi_glass', 'glass', lambda: kit.plate(291, 199, 1.5, 3), [ko[2]*at(-200, 49.9, 1350)*F], 'glass over the screen', 'glued')
    add('panel_lamp', 'led_green', lambda: rev([(0, 0), (11, 0), (11, 7), (8, 12), (0, 13)]), [ko[2]*at(-200+x, 26, 1160)*F for x in (-90, -45, 0)], 'signal lamps', 'nut')
    add('panel_switch', 'plastic_black', lambda: _all(rev([(0, 0), (15, 0), (15, 8), (12, 9), (0, 9)]), cube(-4, 4, -13, 13, 9, 24)), [ko[2]*at(-200+x, 26, 1160)*F for x in (45, 90)], 'selector switches', 'nut')
    add('stop_button', 'label_yellow', lambda: _all(*kit.stop_button().solids()[:2]), [ko[2]*at(-200, 26, 1040)*F], 'emergency stop, box', 'screws')
    add('stop_mushroom', 'plastic_red', lambda: _all(*kit.stop_button().solids()[2:4]), [ko[2]*at(-200, 26, 1040)*F], 'emergency stop, button', 'bayonet')
    # ---- breaker cabinets of the converter get control rails too
    for b in bk: None
    Gc = at(-300, -4920, MEZZ+80)
    for k, z in enumerate((250, 450, 650, 850)): rail(Gc, -260, 260, z, -259, 'TMRT'[k]); duct(Gc, -260, 260, z-100, -259)
    duct(Gc, -260, 260, 950, -259)
    # ---- the rails drawn once a length
    for ln in sorted({round(l) for _, l in RAIL}): add(f'din_rail_{ln}', 'zinc_flake', (lambda ln=ln: _ext(_face(_poly([(-ln/2, y, z) for y, z in ((0, -13), (1, -13), (1, -12.5), (7, -12.5), (7, -17.5), (8, -17.5), (8, -11.5), (1, -11.5), (1, 11.5), (8, 11.5), (8, 17.5), (7, 17.5), (7, 12.5), (0, 12.5))])), (ln, 0, 0))), [a for a, l in RAIL if round(l) == ln], 'top-hat rail', 'screws')
    add('terminal_block', 'plastic_grey', lambda: _one(ex([(0, -26), (22, -26), (30, -16), (38, -14), (38, 14), (30, 16), (22, 26), (0, 26)], -3.9, 3.9)), TERM, 'terminals', 'snapped on the rail')
    add('terminal_screw', 'zinc_flake', lambda: _all(rod((0, 27.4, -20), (0, 30, -20), 2.6), rod((0, 27.4, 20), (0, 30, 20), 2.6)), TERM, 'terminal screws', 'thread')
    rows_ = []                                   # rail by rail: the first four places take surge protectors, the next four an insulation monitor
    for l in MCB:
        if rows_ and (l.position-rows_[-1][-1].position).length < 70: rows_[-1].append(l)
        else: rows_.append([l])
    rows_ = [r for r in rows_ if len(r) > 10]; SPD = [l for r in rows_ for l in r[:4]]; MON = [r[4]*at((r[7].position-r[4].position).length/2) for r in rows_]; gone_ = {id(l) for r in rows_ for l in r[:8]}; MCB = [l for l in MCB if id(l) not in gone_]
    add('surge_protector', 'plastic_grey', lambda: _one(ex([(0, -45), (46, -45), (46, -24), (66, -24), (66, 24), (46, 24), (46, 45), (0, 45)], -8.6, 8.6)), SPD, 'surge protectors, one a pole, first on the rail: they lead the wave of a lightning strike to earth', 'rail'); add('surge_flag', 'led_green', lambda: cube(-4, 4, 66, 66.8, -4, 4), SPD, 'window: green while the protector is good', 'clipped')
    add('insulation_monitor', 'plastic_black', lambda: _all(_one(ex([(0, -45), (50, -45), (50, -30), (62, -30), (62, 30), (50, 30), (50, 45), (0, 45)], -26, 26)), cube(-18, 18, 62.1, 63, -2, 20)), MON, 'insulation monitor: tells of the first fault to earth in this network, before a second one makes a fire', 'rail')
    add('relay', 'plastic_black', lambda: _all(cube(-12, 12, 0, 34, -38, 38), cube(-10, 10, 34, 62, -14, 16)), RELAY, 'plug-in relays in their sockets', 'rail and clip')
    add('relay_lamp', 'led_green', lambda: cube(-2, 2, 62, 63, 6, 10), RELAY[::2], 'relay lamps', 'moulded in')
    add('small_breaker', 'paint_white', lambda: _all(_one(ex([(0, -42), (44, -42), (44, -22), (58, -22), (58, 22), (44, 22), (44, 42), (0, 42)], -8.6, 8.6)), cube(-4, 4, 58, 70, 2, 12)), MCB, 'small circuit breakers', 'rail')
    add('wire_up', 'cable_blue', lambda: _all(*[kit.pipe([(x, 14, 30), (x, 14, 48), (x+1.5, 24, 66), (x+1, 26, 84)], 2.4) for x in (-1.6,)]), WIRE[::2], 'wires from terminal to duct', 'ferrules')
    add('wire_dark', 'cable_black', lambda: _all(*[kit.pipe([(x, 14, 30), (x, 15, 46), (x-1.5, 22, 62), (x, 27, 84)], 2.4) for x in (1.6,)]), WIRE[1::2], 'wires from terminal to duct', 'ferrules')
    add('wire_down', 'cable_grey', lambda: kit.pipe([(0, 13, -30), (0, 14, -44), (1.5, 24, -62), (.5, 26, -84)], 2.4), WIRE, 'wires from terminal to duct', 'ferrules')
    def comb(ln):
        n = int(ln/12.5); o = [cube(-ln/2, ln/2, 0, 2, -30, 30)]
        for s in (1, -1): q = [(-ln/2, 2)]+[p for i in range(n) for p in ((-ln/2+i*12.5, 52), (-ln/2+i*12.5+8, 52), (-ln/2+i*12.5+8, 16), (-ln/2+(i+1)*12.5, 16))]+[(-ln/2+n*12.5, 2)]; o.append(_ext(_face(_poly([(x, y, s*28 if s < 0 else 28) for x, y in q])), (0, 0, 2 if s > 0 else -2)))
        return _all(*o)
    for ln in sorted({round(l) for _, l in DUCT}): 
        add(f'wire_duct_{ln}', 'plastic_grey', (lambda ln=ln: comb(ln)), [a for a, l in DUCT if round(l) == ln], 'slotted wiring duct', 'rivets')
        add(f'duct_lid_{ln}', 'plastic_grey', (lambda ln=ln: _ext(_face(_poly([(-ln/2, y, z) for y, z in ((46, -33), (55, -33), (55, 33), (46, 33), (46, 31), (53, 31), (53, -31), (46, -31))])), (ln, 0, 0))), [a for a, l in DUCT if round(l) == ln], 'lid of the wiring duct', 'snapped on')
    tails = [a*at(x, y) for a, l in ((ko[1], ((-150, -400), (-70, -400), (130, -400), (200, -400), (280, -400), (-150, -340), (-70, -340), (130, -340), (200, -340))), (ko[2], ((-150, -400), (-70, -400), (130, -400), (200, -400), (280, -400))), (ko[0], ((120, -400),))) for x, y in l]
    add('tail_sleeve', 'plastic_red', lambda: tube(15, 12.2, 26, 90.5), tails, 'sleeve where a cable is stripped', 'shrunk')
    add('cable_tail', 'cable_blue', lambda: _all(*[kit.pipe([(x, y, 90.2), (x, y, 118), (x*1.5, y-4, 150), (x*2.6, -26, 176), (x*2.6, -40, 200)], 6, 14) for x, y in ((-9, 0), (0, 8), (9, 0))]), tails, 'cores of the cable on their way to the terminals', 'ties')
    add('cabinet_lamp', 'led', lambda: cube(-180, 180, -62, -44.2, KH-54, KH-42), [ko[0], ko[1]], 'light strip that comes on with the door', 'magnets')
    add('hmi_screen', 'paint_blue', lambda: kit.plate(290, 198, 1.2, 3), [ko[2]*at(-200, 48.1, 1350)*F], 'screen of the operator panel', 'glued')
    add('hmi_lines', 'led_green', lambda: _all(*[cube(x, x+34, -70, -70+h_, 1.25, 1.6) for x, h_ in ((-130, 60), (-86, 92), (-42, 75), (2, 110), (46, 84), (90, 98))], cube(-130, 130, 66, 70, 1.25, 1.6), cube(-130, -20, 80, 88, 1.25, 1.6)), [ko[2]*at(-200, 48.1, 1350)*F], 'picture on the screen', 'light')
    # ---- batteries: open rack of four shelves
    bx_ = [at(-290+k*900, 5700, MEZZ) for k in range(2)]; shb = mul(bx_, [at(0, 0, 160+430*k) for k in range(4)])
    add('battery_rack', 'steel_painted', lambda: _all(*[cube(x-20, x+20, y-20, y+20, 40, 1800) for x in (-420, 420) for y in (-20, -520)], *[cube(-420, 420, y-20, y+20, 120+430*k, 160+430*k) for k in range(4) for y in (-20-0, -520) if False]), bx_, 'battery rack, posts', 'weld to the rails')
    add('battery_shelf', 'steel_painted', lambda: _one(cube(-400, 400, -540, 0, -30, 0)-cube(-396, 396, -536, -4, -31, -3)), shb, 'shelf with folded edge', 'M8 to the posts')
    ba = mul(shb, [at(-310+155*i, y) for i in range(5) for y in (-135, -395)])
    add('battery', 'plastic_black', lambda: _all(_one(cube(-72, 72, -115, 115, 0, 205)), cube(-70, 70, -113, 113, 205, 222)), ba, 'battery blocks of the uninterruptible supply', 'edge of the shelf')
    add('battery_post', 'brass', lambda: _all(cyl(9, 14, 222, -45, 70), cyl(9, 14, 222, 45, 70)), ba, 'battery terminals', 'cast in')
    add('battery_cap', 'plastic_red', lambda: rev([(0, 0), (15, 0), (15, 9), (0, 11)]), [b*at(45, 70, 239) for b in ba], 'terminal covers', 'clip')
    add('battery_link', 'copper', lambda: cube(-45, 155-45-45+45-0, 60, 80, 236, 239).moved(at(0, 0, 0)), [b for i, b in enumerate(ba) if (i//2) % 5 != 4], 'links from block to block', 'M8')
    add('battery_label', 'label', lambda: kit.label(90, 60), [b*at(0, 115, 110)*F for b in ba], 'battery labels', 'glued')
    # ---- lock-out board, mats, signs
    add('lockout_board', 'paint_red', lambda: _all(kit.plate(500, 380, 4, 12), *[rod((x, y, 4), (x, y, 26), 3) for x in (-180, -90, 0, 90, 180) for y in (60, -60)]), [ko[0]*at(-KW/2, -KD/2, 1350, 0, 0, 90)*F], 'lock-out board: hooks for padlocks and tags', 'screws')
    add('padlock', 'brass', lambda: _one(kit.plate(38, 34, 16, 4)+Solid.make_torus(12, 3, Plane(origin=(0, 17, 8), z_dir=(0, 0, 1)))), [ko[0]*at(-KW/2, -KD/2, 1350, 0, 0, 90)*F*at(x, y-29, 10) for x, y in ((-180, 60), (-90, 60), (90, 60), (0, -60))], 'padlocks', 'hook')
    add('insulating_mat', 'rubber', lambda: kit.plate(2300, 330, 6, 10), [at(-1860, 5900, MEZZ)], 'insulating mat in front of the control cabinets', 'laid')
    # ======================================================================== transformer. Local frame: middle of the tank bottom
    T = at(500, -5180, FLOOR+170); TW, TD, TH = 3260, 1440, 2560
    def tank():
        o = cube(-TW/2, TW/2, -TD/2, TD/2, 0, TH)-cube(-TW/2+10, TW/2-10, -TD/2+10, TD/2-10, 12, TH+9)
        return _one(o+[_one(cube(-TW/2-70, TW/2+70, -TD/2-70, TD/2+70, TH-22, TH)-cube(-TW/2+9, TW/2-9, -TD/2+9, TD/2-9, TH-30, TH+9))])
    add('tank', 'steel_painted', tank, [T], 'oil tank, 10 mm plate, filled with synthetic ester: it burns badly and the sea digests it', 'welded', process='welded, tested for leaks')
    OPEN['tank'] = ('box', -9000, 9000, 40, 9000, 300, 9000)
    add('tank_stiffener', 'steel_painted', lambda: _all(*[_one(cube(x-45, x+45, -TD/2-60, -TD/2, 30, TH-46)-cube(x-37, x+37, -TD/2-52, -TD/2+1, 29, TH-45)) for x in (-1200, -400, 400, 1200)]), [T], 'stiffeners of the tank wall', 'weld')
    add('tank_cover', 'steel_painted', lambda: cube(-TW/2-70, TW/2+70, -TD/2-70, TD/2+70, TH+6, TH+26), [T], 'tank cover', 'bolted on a cork-rubber seal')
    OPEN['tank_cover'] = ('box', -9000, 9000, 40, 9000, -900, 9000)
    add('tank_seal', 'rubber', lambda: _one(cube(-TW/2-30, TW/2+30, -TD/2-30, TD/2+30, TH, TH+6)-cube(-TW/2+20, TW/2-20, -TD/2+20, TD/2-20, TH-9, TH+9)), [T], 'seal under the cover', 'pressed')
    OPEN['tank_seal'] = ('box', -9000, 9000, 40, 9000, -900, 9000)
    ed = [(x, s*(TD/2+50)) for x in np.linspace(-TW/2+20, TW/2-20, 22) for s in (1, -1)]+[(s*(TW/2+50), y) for y in np.linspace(-TD/2+30, TD/2-30, 9) for s in (1, -1)]
    for nm, sel in (('', lambda y: y <= 40), ('_front', lambda y: y > 40)):
        q = [T*at(x, y, 0) for x, y in ed if sel(y)]
        add(f'cover_bolt{nm}', 'zinc_flake', lambda: _all(kit.bolt(16, 70).moved(at(0, 0, TH+29)), kit.nut(16).moved(at(0, 0, TH-25, 180, 0, 0)), kit.washer(16).moved(at(0, 0, TH+26.1))), q, 'cover bolts', 'nut, red paint line')
    OPEN['cover_bolt_front'] = 'drop'
    add('tank_fin', 'steel_painted', lambda: _one(cube(-3, 3, -160, 0, 200, 2350)+cube(-9, 9, -160, -150, 210, 2340)), [T*at(x, -TD/2, 0) for x in np.linspace(-1590, 1590, 45) if min(abs(x-q) for q in (-1200, -400, 400, 1200)) > 52]+[T*at(-TW/2, y, 0, 0, 0, -90) for y in ()], 'cooling fins', 'weld')
    add('tank_skid', 'steel_painted', lambda: _all(*[kit.ibeam(TW+100, 120, 120, 7, 11).moved(at(-TW/2-50, y, -60)) for y in (-480, 480)]), [T], 'skid beams', 'weld')
    add('skid_mount', 'rubber', lambda: _all(cyl(60, 34, -170), ), [T*at(x, y) for x in (-1450, 0, 1450) for y in (-480, 480)], 'vibration mounts', 'M16')
    add('skid_mount_plate', 'galvanised', lambda: kit.plate(180, 180, 16, 10).moved(at(0, 0, -136)), [T*at(x, y) for x in (-1450, 0, 1450) for y in (-480, 480)], 'plates over the mounts', 'M16')
    # core: nine packets of different width make the round limb
    ZC, HW, LX = 30, 1450, 960
    steps = [(-243, 150), (-218, 260), (-178, 360), (-128, 440), (-62, 490), (62, 440), (128, 360), (178, 260), (218, 150)]; edge = [-243, -218, -178, -128, -62, 62, 128, 178, 218, 243]
    def packet(i):
        w = steps[i][1]; y0, y1 = edge[i]+1, edge[i+1]-1; X0 = LX+w/2; z0, z1 = ZC, ZC+w; top = ZC+490+HW
        return _one(cube(-X0, X0, y0, y1, ZC+245-w/2, top+245-w/2)-[cube(*sorted((s*(LX-w/2), s*w/2)), y0-1, y1+1, ZC+245+w/2, top+245) for s in (1, -1)])
    def yoke(i): w = steps[i][1]; zt = ZC+490+HW+245; return cube(-LX-w/2, LX+w/2, edge[i]+1, edge[i+1]-1, zt-w/2+.1, zt+w/2)
    for i in range(9): add(f'core_packet_{i}', 'lamination', (lambda i=i: packet(i)), [T], 'packet of core sheets: nine widths step the limb to a round', 'clamping frame and bands', process='step-lapped sheet, stacked'); add(f'core_yoke_{i}', 'lamination', (lambda i=i: yoke(i)), [T], 'upper yoke, one packet of it: laid in sheet by sheet after the windings have been lowered over the limbs', 'clamping frame and yoke bolts', process='step-lapped sheet, stacked')
    limb = [T*at(x) for x in (-LX, 0, LX)]; z0, z1 = ZC+490+70, ZC+490+HW-70
    add('core_band', 'glass_laminate', lambda: _all(*[tube(258, 252, 40, z) for z in (z0-62,)]), limb, 'glass bands round the limb', 'cured')
    add('lv_winding', 'copper_insulated', lambda: _all(*[tube(318, 272, 78, z) for z in np.arange(z0-3, z1-70, 80).tolist()]), limb, 'low-voltage winding, paper-covered copper', 'pressed axially')
    add('pressboard_cylinder', 'glass_laminate', lambda: _all(tube(334, 330, z1-z0+11, z0-5), tube(352, 348, z1-z0+11, z0-5)), limb, 'pressboard cylinders with oil ducts between the windings', 'spacer strips')
    nd = 32; pd = (z1-z0)/nd
    add('hv_disc', 'copper_insulated', lambda: _one(rev([(368, 0), (446, 0), (450, 4), (450, pd-14), (446, pd-10), (368, pd-10)])), mul(limb, [at(0, 0, z0+5+i*pd) for i in range(nd)]), 'discs of the high-voltage winding', 'spacers, pressed axially')
    add('disc_spacer', 'glass_laminate', lambda: _all(*[cube(364, 456, -14, 14, 0, 9.6).moved(at(0, 0, 0, 0, 0, a)) for a in range(0, 360, 30)]), mul(limb, [at(0, 0, z0+5+i*pd-9.8) for i in range(nd+1)]), 'spacers: oil flows between the discs', 'comb strips')
    add('end_ring', 'glass_laminate', lambda: _all(tube(462, 266, 30, z0-35), _one(tube(462, 266, 30, z1+6)-[cube(x-44, x+44, -290, -260, z1, z1+40) for x in (-110, 20)])), limb, 'end rings of laminated board', 'pressure blocks')
    add('pressure_block', 'glass_laminate', lambda: _all(*[cube(300, 420, -40, 40, z1+36, z1+72).moved(at(0, 0, 0, 0, 0, a)) for a in (45, 135, 225, 315)]), limb, 'pressure blocks under the top frame', 'set screws')
    ct_ = ZC+490+HW-0; tz = ZC+490+HW+245
    fr = [(s, z) for s in (1, -1) for z in (ZC+245, tz)]
    for nm, top in (('core_frame', 0), ('core_frame_top', 1)): add(nm, 'paint_dark', lambda top=top: _all(*[_one(cube(-1500, 1500, *sorted((s*246, s*258)), z-150, z+150)+cube(-1500, 1500, *sorted((s*257, s*330)), z+(138 if z > 1000 else -150), z+(150 if z > 1000 else -138))) for s, z in fr if (z > 1000) == bool(top)]), [T], 'clamping frames on the '+('upper yoke: put on after the windings' if top else 'lower yoke'), 'tie bolts through the yoke')
    add('yoke_bolt', 'zinc_flake', lambda: _all(kit.stud(20, 560).moved(at(0, 280, 0, 90, 0, 0)), *[kit.nut(20).moved(at(0, s*258, 0)*(F if s > 0 else B)) for s in (1, -1)]), [T*at(x, 0, z) for x in (-1380, -480, 480, 1380) for z in (ZC+245, tz)], 'yoke bolts', 'nuts, insulated')
    add('tie_rod', 'steel_machined', lambda: _all(kit.stud(24, tz-ZC-245+330).moved(at(0, 0, ZC+245-165)), *[kit.nut(24).moved(at(0, 0, z)) for z in (tz+150.1,)], kit.nut(24).moved(at(0, 0, ZC+245-150.1, 180, 0, 0))), [T*at(x, s*300) for x in (-1440, -480, 480, 1440) for s in (1, -1)], 'tie rods between the frames', 'nuts, punched')
    add('core_foot', 'paint_dark', lambda: _all(*[cube(-60, 60, *sorted((s*246, s*330)), 12, ZC+245-150) for s in (1, -1)]), [T*at(x) for x in (-1200, 0, 1200)], 'feet under the bottom frame', 'dowels in the tank floor')
    ft = tz+150
    add('lead_support', 'oak', lambda: _all(_one(cube(-1450, 1450, 330.5, 352, 0, 40)+[cube(x-25, x+25, 258.2, 331, 0, 40) for x in (-1000, -200, 200, 1000)]), cube(-1450, 1450, 352.5, 374, 0, 40)), [T*at(0, 0, z) for z in (tz+20, tz-110)], 'wooden lead supports', 'nylon bolts')
    add('hv_lead', 'copper_insulated', lambda: kit.pipe([(0, 455, 1500), (0, 480, 1500), (0, 480, tz-20), (120, 420, TH-40), (120, -200, TH-40), (120, -380, TH-40), (120, -380, TH+26)], 26, 40), limb, 'leads from the high-voltage winding to the bushings, taped', 'cleats')
    add('tap_lead', 'copper_insulated', lambda: _all(*[kit.pipe([(x+18*k, 452, z0+430+30*k), (x+18*k, 512+14*g, z0+430+30*k), (x+18*k, 512+14*g, tz-60-16*k-64*g), (1512, 512+14*g, tz-60-16*k-64*g), (1512, 240.5, tz-60-16*k-64*g)], 11, 30) for g, x in enumerate((-860, 100, 1060)) for k in range(4)]), [T], 'tap leads to the tap changer', 'wooden cleats')
    tc = T*at(1500, 150)
    add('tap_cylinder', 'glass_laminate', lambda: _all(tube(90, 82, TH-554, 560)), [T*at(1512, 150)], 'insulating cylinder of the tap changer', 'hangs from the cover')
    OPEN['tap_cylinder'] = 'whole'
    add('tap_contact', 'copper', lambda: _all(*[tube(102, 90.2, 16, z) for z in np.arange(700, 1500, 90).tolist()], *[cube(-14, 14, 102, 128, z, z+14) for z in np.arange(701, 1500, 90).tolist()]), [T*at(1512, 150)], 'contact rings of the tap changer', 'bolts')
    add('tap_head', 'steel_painted', lambda: _all(tube(158, 60, 26, TH+26), rev([(0, TH+52), (145, TH+52), (145, TH+150), (110, TH+190), (0, TH+190)])), [T*at(1505, -190)], 'head and drive of the tap changer', 'M12')
    # cover furniture
    hvx = [x+120 for x in (-LX, 0, LX)]
    hvl = [T*at(x, -380, TH+26, 0, 0, a) for x, a in zip(hvx, (-9, 171, 168.3))]
    add('hv_socket', 'winding_epoxy', lambda: rev([(0, 0), (80, 0), (80, 18), (52, 24), (40, 90), (0, 90)]), hvl, 'socket of the plug-in connection, cast resin', 'clamp ring')
    add('bushing_ring', 'aluminium', lambda: _all(_one(tube(118, 80.2, 14, 0)-[cyl(6.1, 30, -5).moved(l) for l in bolt_circle(100, 8)]), *[kit.bolt(12, 30).moved(l*at(0, 0, 14)) for l in bolt_circle(100, 8)]), hvl, 'clamp ring of the socket', 'eight M12')
    add('hv_connector', 'rubber', lambda: _one(rev([(51.4, 30), (70, 36), (74, 60), (74, 300), (60, 330), (0, 330), (0, 90.2), (40.3, 90.2)])+rod((0, 0, 210), (190, 0, 210), 64)+rod((190, 0, 210), (290, 0, 210), 46)), hvl, '66 kV plug-in connector with conducting skin: safe to touch', 'screwed on the pin of the socket')
    add('connector_arrester', 'silicone', lambda: rev([(0, 330), (56, 330)]+[p for i in range(7) for p in ((44, 344+i*36), (66, 358+i*36), (44, 366+i*36))]+[(40, 600), (0, 600)]), hvl, 'surge arrester on the back of the connector', 'thread')
    add('connector_earth', 'copper', lambda: _all(cube(-3, 12, -7, 7, 600, 603), kit.pipe([(0, 74.5+5, 250), (0, 100, 200), (6, 112, 100), (0, 108, 22)], 9, 20)), hvl, 'earthing braid of the connector', 'M10')
    lvx = [x+d for x in (-LX, 0, LX) for d in (-110, 20)]
    add('lv_bushing', 'winding_epoxy', lambda: rev([(0, 0), (62, 0), (62, 16), (44, 20), (44, 60), (52, 66), (44, 74), (44, 100), (52, 106), (44, 114), (30, 130), (0, 130)]), [T*at(x, -40, TH+26) for x in lvx], 'low-voltage bushings', 'clamp ring')
    add('lv_flag', 'copper', lambda: _one(cube(-45, 45, -6, 6, 130, 270)-[rod((x, -9, z), (x, 9, z), 7) for x in (-22, 22) for z in (170, 230)]), [T*at(x, -40, TH+26) for x in lvx], 'terminal flags', 'brazed')
    add('lv_lead', 'copper', lambda: _one(cube(-40, 40, -46, -34, ZC+2442, TH+26)+cube(-40, 40, -365, -34, ZC+2442, ZC+2452)+cube(-40, 40, -365, -355, z1+80, ZC+2452)+cube(-40, 40, -365, -276, z1+80, z1+90)+cube(-40, 40, -286, -276, z1-35+1.5, z1+90)), [T*at(x) for x in lvx], 'flat copper from the low-voltage winding to the bushings', 'bolted')
    # conservator with its pipe, relay and breather
    CZ = 3420; cnx = -900
    cs = T*at(-1700, -840, CZ-130, 0, 0, 90); dz = -(CZ-130-TH-26)          # along the end of the tank, gauge to port
    add('conservator', 'steel_painted', lambda: rev([(0, 100), (210, 100), (228, 112), (228, 1510), (262, 1510), (262, 1526), (222, 1526), (222, 115), (207, 106), (0, 106)]).moved(kit.X), [cs], 'conservator with rubber membrane, 6 mm plate: room for the oil to grow', 'two saddles')
    add('conservator_cover', 'steel_painted', lambda: cyl(262, 14, 1526).moved(kit.X), [cs], 'end cover', 'fifteen M12'); add('conservator_bolt', 'zinc_flake', lambda: kit.bolt(12, 44), [cs*at(1540.2, 0, 0, a, 0, 0)*L((0, 0, 246), (0, 90, 0)) for a in range(0, 360, 24)], 'bolts of the end cover', 'nuts')
    add('conservator_saddle', 'steel_painted', lambda: _all(*[_one(ex([(-190, -120), (210, -120), (-40, dz+12), (-190, dz+12)], x-6, x+6)-rod((x-9, 0, 0), (x+9, 0, 0), 229)) for x in (330, 1250)], *[cube(x-70, x+70, -200, -38, dz, dz+12) for x in (330, 1250)]), [cs], 'saddles on the cover', 'welded, M16')
    add('oil_level_gauge', 'glass', lambda: _all(cyl(62, 10, 1554).moved(kit.X)), [cs], 'oil level gauge', 'bezel')
    add('gauge_bezel', 'paint_dark', lambda: _all(tube(82, 62.2, 22, 1540).moved(kit.X)), [cs], 'bezel of the level gauge', 'screws')
    add('relay_pipe', 'steel_painted', lambda: _all(kit.pipe([(1100, 0, -226), (1100, 0, -330), (1100, -200, -352)], 60, 80), kit.pipe([(1100, -440, -378), (1100, -510, -386), (1100, -510, dz)], 60, 60)), [cs], 'pipe from tank to conservator, rising', 'flanges')
    add('buchholz_relay', 'paint_red', lambda: _one(rod((1100, -200, -352), (1100, -440, -378), 48)+rod((1100, -200, -352), (1100, -216, -353.7), 78)+rod((1100, -424, -376.3), (1100, -440, -378), 78)+cube(1045, 1155, -375, -265, -330, -262)+rod((1100, -320, -263), (1100, -320, -225), 14)), [cs], 'gas relay: trips when a fault makes bubbles', 'two flanges')
    add('relay_window', 'glass', lambda: cube(1155, 1159, -355, -285, -324, -276), [cs], 'window of the gas relay with a scale', 'frame')
    add('breather_pipe', 'steel_painted', lambda: kit.pipe([(1350, 0, 226), (1350, 0, 276), (1350, 290, 276), (1600, 290, 276), (1600, 290, -884)], 27, 40), [cs], 'pipe to the breather', 'clips')
    add('silica_gel', 'plastic_red', lambda: cyl(48, 190, -1105, 1600, 290), [cs], 'drying beads', 'in the glass')
    add('breather_glass', 'glass', lambda: tube(55, 49, 200, -1110).moved(at(1600, 290)), [cs], 'glass of the breather', 'rubber rings')
    add('breather_cap', 'paint_dark', lambda: _all(cyl(64, 26, -910, 1600, 290), cyl(64, 34, -1144, 1600, 290)), [cs], 'caps of the breather', 'rods')
    add('thermometer', 'paint_dark', lambda: _all(*kit.gauge().solids()[:2]), [T*at(x, -250+d, TH+26, 0, 0, 180) for x, d in ((-500, 0), (-380, 20), (560, 0))], 'dial thermometers in pockets', 'thread')
    add('thermometer_face', 'label', lambda: _all(*kit.gauge().solids()[2:]), [T*at(x, -250+d, TH+26, 0, 0, 180) for x, d in ((-500, 0), (-380, 20), (560, 0))], 'pointer and marks', 'glued')
    add('pressure_relief', 'aluminium', lambda: _all(_one(tube(130, 50, 18, TH+26)-[cyl(6.1, 40, TH+15).moved(l) for l in bolt_circle(120, 6, start=30)]), rev([(0, TH+44), (110, TH+44), (110, TH+100), (60, TH+124), (0, TH+124)]), *[kit.bolt(12, 30).moved(l*at(0, 0, TH+47)) for l in bolt_circle(120, 6, start=30)]), [T*at(620, -580)], 'pressure relief valve', 'six M12')
    add('tank_lug', 'steel_painted', lambda: kit.lifting_lug(110), [T*at(x, y, TH+26) for x in (-1520, 1300) for y in (-640,)]+[T*at(x, -600, TH+26) for x in (-60,)], 'lifting lugs', 'weld')
    vl = [(1000, 160), (1000, 2300), (-1000, 160)]
    add('oil_valve', 'bronze', lambda: kit.valve(50).moved(at(0, 0, 0, 0, 0, 90)), [T*at(-TW/2-kit.valve_length(50)/2, 660-0, z, 0, 0, 90) for z in (160, 2380)], 'oil valves for filling and samples', 'thread')
    # oil-water cooler on the end wall
    oilcatch(add)
    ck = T*at(TW/2+240, 420)
    add('oil_cooler', 'steel_painted', lambda: _all(_one(tube(110, 100, 1540, 480)+[tube(150, 105, 20, z) for z in (480, 2000)])), [ck], 'oil-to-water cooler, shell', 'bracket'); add('cooler_tube_sheet', 'steel_machined', lambda: cyl(99.8, 20, 0), [ck*at(0, 0, z) for z in (480, 2000)], 'tube sheet: the tubes are rolled into it', 'weld')
    CUT.update(oil_cooler=[cut((0, 0, z), (-1, 0, 0), 34, 60, 130) for z in (560, 1930)]+[cut((0, 0, z), (0, 1, 0), 34, 60, 130) for z in (620, 1100)], cooler_oil_pipe=[cut((0, 0, 0), (0, 0, 1), 110.05, 0, 2500)], tank=[cut((TW/2, 420, z), (1, 0, 0), 34, -20, 5) for z in (560, 1930)], cooler_water_cold=[cut((TW/2+240, 420, 0), (0, 0, 1), 110.05, 300, 900)], cooler_water_warm=[cut((TW/2+240, 420, 0), (0, 0, 1), 110.05, 900, 1400)])
    add('cooler_tubes', 'copper', lambda: _all(*[cyl(9, 1500, 500, x, y) for x, y in [(26*(i+j/2), 26*j*.866) for i in range(-4, 5) for j in range(-4, 5)] if math.hypot(x, y) < 88]), [ck], 'tubes in the cooler', 'rolled in')
    OPEN['oil_cooler'] = ('box', 0, 900, 0, 900, 620, 1880)
    add('cooler_head', 'cast_iron_painted', lambda: _all(rev([(0, 2020), (150, 2020), (150, 2040), (117, 2040), (108, 2048), (100, 2130), (60, 2170), (0, 2175)]), rev([(0, 480), (150, 480), (150, 460), (117, 460), (108, 452), (100, 380), (60, 340), (0, 335)][::-1])), [ck], 'heads of the cooler', 'twelve M12')
    add('cooler_bolt', 'zinc_flake', lambda: _all(kit.bolt(12, 62).moved(at(0, 0, 2040)), kit.nut(12).moved(at(0, 0, 1980-0, 180, 0, 0)), kit.bolt(12, 62).moved(at(0, 0, 460, 180, 0, 0)), kit.nut(12).moved(at(0, 0, 500))), mul([ck], bolt_circle(130, 12)), 'head bolts', 'nuts')
    add('cooler_bracket', 'galvanised', lambda: kit.bracket(130-0, 130, 90, 8), [ck*at(-240, 0, z) for z in (800, 1700)], 'cooler brackets on the tank', 'M12')
    add('cooler_oil_pipe', 'steel_painted', lambda: _all(kit.pipe([(-20, 0, 1930), (-240, 0, 1930)], 76, None, 4), kit.pipe([(-20, 0, 560), (-240, 0, 560)], 76, None, 4)), [ck], 'oil pipes between tank and cooler', 'weld')
    W0 = T.inverse(); wy, wx = -4400+5180, 2650-500
    for nm, z, zz in (('cold', 2000-FLOOR-170, 620), ('warm', 2300-FLOOR-170, 1100)):
        add(f'cooler_water_{nm}', 'stainless', (lambda z=z, zz=zz: kit.pipe([(TW/2+240, 440, zz), (TW/2+240, 620, zz), (TW/2+240, wy, zz), (TW/2+240, wy, z), (wx-44.2, wy, z)], 76, 70, 3)), [T], f'{nm} water to the cooling builder\'s pipe', 'flange, saddle')
        add(f'water_flange_{nm}', 'stainless', lambda: kit.flange(76)[0], [T*at(wx, wy, z, 0, -90, 0)], 'flange at the hand-over', 'eight M16')
    add('marshalling_box', 'cabinet', lambda: kit.junction_box(420, 560, 200), [T*at(-TW/2-0, 200, 1500, 0, -90, 0)*at(0, 0, 0, 0, 0, 90)], 'marshalling box: thermometers, relay, tap changer', 'M8')
    bc = [(40, -1360, -172, -560, -250, -509.6), (86, -1330, -145, -440, -230, -389.6), (132, -1300, -118, 500, -250, 550.4)]; zq_ = TH+40.5      # out of the box, over the edge of the cover between two bolts, along between the bushings, to the foot of each gauge
    add('box_conduit', 'cable_black', lambda: _all(*[kit.pipe([(-TW/2-100, y, 1780), (-TW/2-100, y, zq_), (x1, y, zq_), (x1, y1, zq_), (x2, y1, zq_), (x2, y2, zq_), (x3, y2, zq_)], 22, 26) for y, x1, y1, x2, y2, x3 in bc]), [T], 'conduits to the instruments', 'saddles')
    add('trafo_plate', 'steel_machined', lambda: kit.data_plate(280, 200), [T*at(-TW/2, -420, 1500, 0, -90, 0)*at(0, 0, 0, 0, 0, 90)], 'data plate', 'rivets')
    # ======================================================================== switchgear: three bays on the starboard upper deck, fronts to the walkway
    GX = [-2500, -1400, -300]; gb = [at(x, -5250, MEZZ) for x in GX]; yb, zb = -420, 1900                      # local: breaker axis at y = -260, bus at y = -620
    def vessel(r, z0, z1, t=9, fl=46): return rev([(r-t, z0), (r+fl, z0), (r+fl, z0+24), (r+6, z0+24), (r, z0+34), (r, z1-34), (r+6, z1-24), (r+fl, z1-24), (r+fl, z1), (r-t, z1)])
    V1 = [g*at(0, -330) for g in gb]
    add('gis_vessel', 'aluminium', lambda: vessel(235, 520, 1560), V1, 'breaker vessel, filled with dry air under pressure: no SF6, which warms the climate and may no longer go into new switchgear of this voltage in the EU from 2028', 'flanges')
    OPEN['gis_vessel'] = ('box', -300, 300, 0, 300, 580, 1500)
    V3 = mul(V1, [at(112*math.cos(a), 112*math.sin(a)) for a in (math.pi/2, math.pi*7/6, math.pi*11/6)])
    fb = lambda r, n, z, d=16, l=62: [L((r*math.cos(2*math.pi*(i+.5)/n), r*math.sin(2*math.pi*(i+.5)/n), z)) for i in range(n)]
    add('gis_flange_bolt', 'zinc_flake', lambda: _all(kit.bolt(16, 64), kit.nut(16).moved(at(0, 0, -48.1, 180, 0, 0))), mul(V1, fb(262, 20, 1584)+fb(262, 20, 520+24)), 'flange bolts of the vessels', 'nuts, paint line')
    add('gis_dome', 'aluminium', lambda: rev([(0, 1560), (281, 1560), (281, 1584), (241, 1584)]+[(235*math.cos(a), 1590+110*math.sin(a)) for a in (.1, .4, .7)]+[(160, 1668), (160, 1700), (0, 1700)]), V1, 'dome on the breaker vessel', 'twenty M16')
    add('gis_foot', 'steel_painted', lambda: _all(rev([(0, 496), (281, 496), (281, 520), (0, 520)]), tube(120, 110, 246, 250), rev([(0, 226), (200, 226), (200, 250), (0, 250)])), V1, 'drive housing under the vessel', 'M16')
    add('interrupter_tube', 'porcelain', lambda: tube(60, 53, 520, 790), V3, 'ceramic vacuum tube of one phase: the contacts part inside it, and without air no arc can live', 'soldered to the end fittings')
    add('interrupter_top', 'aluminium', lambda: rev([(0, 1310), (66, 1310), (76, 1324), (76, 1392), (62, 1412), (24, 1416), (24, 1499), (0, 1499)]), V3, 'fixed contact with its shield: no sharp edges, the field would break down the air there', 'bolted to the barrier')
    add('interrupter_foot', 'aluminium', lambda: rev([(0, 790), (62, 790), (76, 776), (76, 716), (60, 700), (0, 700)][::-1]), V3, 'moving contact, end fitting', 'on the insulator')
    add('interrupter_ring', 'copper', lambda: _all(tube(66, 60.2, 14, 800), tube(66, 60.2, 14, 1284)), V3, 'contact rings', 'brazed')
    add('interrupter_post', 'winding_epoxy', lambda: rev([(0, 545), (44, 545), (44, 560), (28, 572), (28, 600), (38, 612), (28, 624), (28, 650), (38, 662), (28, 674), (40, 699.5), (0, 699.5)]), V3, 'insulator that carries the contacts', 'four M12')
    add('interrupter_plate', 'aluminium', lambda: cyl(222, 22, 522.5), V1, 'carrier plate of the three phases', 'screws in the vessel')
    add('interrupter_rod', 'glass_laminate', lambda: _all(*[cyl(9, 155, 545, 112*math.cos(a)+52*math.cos(a+2), 112*math.sin(a)+52*math.sin(a+2)) for a in (math.pi/2, math.pi*7/6, math.pi*11/6)]), V1, 'insulating rods that pull the contacts apart in a few hundredths of a second', 'pins')
    add('gis_drive', 'cabinet', lambda: kit.junction_box(280, 230, 118), [v*at(0, 120, 366)*F for v in V1], 'spring drive of the breaker', 'four M10')
    add('drive_window', 'glass', lambda: kit.plate(70, 40, 3, 4), [v*at(-60, 238.9, 398)*F for v in V1], 'window: spring charged or not', 'frame')
    add('drive_flag', 'label_yellow', lambda: cube(-24, 24, -12, 12, 0, .8), [v*at(-60, 238.05, 398)*F for v in V1], 'flag of the spring', 'pointer')
    add('isolator_drive', 'cabinet', lambda: kit.junction_box(170, 230, 90), [v*at(-234, 0, 1395, 0, -90, 0)*at(0, 0, 0, 0, 0, 90) for v in V1], 'motor drive of the isolator and earthing switch', 'four M8')
    add('isolator_mark', 'led_green', lambda: cube(-16, 16, -9, 9, 0, 1), [v*at(-324.05, 0, 1425, 0, -90, 0) for v in V1[:2]], 'position mark: closed', 'behind glass'); add('isolator_mark_open', 'led_red', lambda: cube(-16, 16, -9, 9, 0, 1), [v*at(-324.05, 0, 1425, 0, -90, 0) for v in V1[2:]], 'position mark: open', 'behind glass')
    add('drive_cable', 'cable_black', lambda: _all(kit.pipe([(-141, 180, 400), (-215, 240, 400), (-215, 240, 620), (-248, 80, 900), (-262, 0, 1100), (-262, 0, 1279.8)], 18, 40), kit.pipe([(60, 238.6, 420), (60, 303, 420), (60, 303, 620), (20, 322, 760)], 20, 40)), V1, 'cables of the drives', 'glands, ties')
    add('vessel_plate', 'steel_machined', lambda: kit.data_plate(150, 90), [v*at(-151.4, 180.4, 760, 0, 0, 40)*F for v in V1[1:]], 'data plate of the bay: dry air, its pressure', 'rivets')
    add('vessel_number', 'paint_dark', lambda: kit.label(60, 60), [v*at(0, 236, 1450)*F for v in V1[1:]], 'number of the bay', 'glued')
    add('gis_base_frame', 'galvanised', lambda: _all(*[cube(x-40, x+40, y-40, y+40, 100, 146) for x in (-300, 300) for y in (-620, -62)], *[cube(-340, 340, y-40, y+40, 146, 226) for y in (-620, -62)], *[cube(x-40, x+40, -580, -102, 146, 226) for x in (-150, 150)]), gb, 'base frame', 'M16 to the deck beams')
    add('gis_elbow', 'aluminium', lambda: _all(tube(112, 104, 80, -26).moved(at(0, -226, 1300, 90, 0, 0)), tube(150, 112.1, 16, 24).moved(at(0, -226, 1300, 90, 0, 0))), V1, 'branch to the busbar', 'flange')
    bus = [g*at(0, -330-408, 1300) for g in gb]
    add('gis_bus', 'aluminium', lambda: _all(tube(130, 122, 700, -350).moved(kit.X), *[tube(168, 130.1, 20, z).moved(kit.X) for z in (-350, 330)]), bus, 'busbar vessel', 'flanges')
    add('bus_bolt', 'zinc_flake', lambda: kit.bolt(12, 30), [b*at(s_*330, 0, 0, a, 0, 0)*L((0, 0, 150), (0, -90 if s_ > 0 else 90, 0)) for b in bus for s_ in (1, -1) for a in range(12, 360, 24)], 'bolts of the busbar flanges', 'nuts')
    add('bus_bellows', 'stainless', lambda: rev([(122, -200), (168, -200), (168, -182), (128, -182)]+[p for i in range(12) for p in ((130, -178+i*30), (150, -170+i*30), (150, -160+i*30), (130, -152+i*30))]+[(128, 182), (168, 182), (168, 200), (122, 200)]).moved(kit.X), [at((GX[i]+GX[i+1])/2, gb[0].position.Y-738, MEZZ+1300) for i in range(2)], 'bellows between the bays: takes up movement and heat', 'flanges')
    add('bus_conductor', 'aluminium', lambda: _all(*[rod((-1440, 58*math.cos(a), 58*math.sin(a)), (1440, 58*math.cos(a), 58*math.sin(a)), 20) for a in (math.pi/2, math.pi*7/6, math.pi*11/6)]), [at(GX[1], gb[0].position.Y-738, MEZZ+1300)], 'three conductors in the busbar', 'insulating discs'); add('bus_spider', 'winding_epoxy', lambda: _one(cyl(121.6, 18, -9)-[cyl(20.2, 40, -20, 58*math.cos(a), 58*math.sin(a)) for a in (math.pi, math.pi/3, -math.pi/3)]-cyl(20, 40, -20)).moved(kit.X*at(0, 0, 0)), [b*at(x) for b in bus for x in (-240, 240)], 'insulating disc that centres the three conductors', 'ring in the vessel')
    add('bus_end', 'aluminium', lambda: rev([(0, 350), (168, 350), (168, 370), (134, 370), (118, 404), (0, 418)]).moved(kit.X), [bus[2], bus[0]*at(0, 0, 0, 0, 0, 180)], 'end caps of the busbar', 'M12')
    add('epoxy_barrier', 'winding_epoxy', lambda: _all(rev([(0, 1500), (225, 1500), (225, 1518), (90, 1540), (60, 1556), (0, 1556)])), V1, 'gas-tight epoxy barrier', 'between flanges')
    vt = [g*at(0, -330) for g in gb]
    add('voltage_transformer', 'aluminium', lambda: _all(vessel(150, 1700.1, 2180, 8, 36), rev([(0, 2180), (186, 2180), (186, 2200), (140, 2204), (120, 2236), (0, 2246)])), [vt[1]], 'voltage transformer', 'flange')
    add('surge_arrester', 'aluminium', lambda: _all(vessel(130, 1700.1, 2300, 8, 34), rev([(0, 2300), (164, 2300), (164, 2320), (60, 2326), (0, 2326)]), cyl(20, 60, 2326)), [vt[0], vt[2]], 'surge arresters', 'flange')
    add('arrester_counter', 'paint_dark', lambda: _all(*kit.gauge().solids()[:2]), [v*at(60, 60, 2326, 0, 0, 180) for v in (vt[0], vt[2])], 'surge counters', 'thread')
    # cable housing: a flat box at the side of the vessel of bays 0 (to the tower) and 2 (from the transformer), three plugs in a row
    cbx = [gb[i]*at(550, -310) for i in (0, 2)]; rr = lambda w, h, r, z: _poly([(x, y, z) for x, y in kit._rr(w, h, r)])
    add('cable_box', 'aluminium', lambda: _all(_ext(_face(rr(452, 200, 60, 1000)), (0, 0, 190)), _ext(_face(rr(500, 248, 70, 976)), (0, 0, 23.9)), _ext(_face(rr(420, 170, 50, 1190)), (0, 0, 14)), rod((-226, 0, 1100), (-262, 0, 1100), 74), rod((-262, 0, 1100), (-284, 0, 1100), 104)), cbx, 'cable connection housing', 'flange')
    add('vessel_branch', 'aluminium', lambda: _one(tube(74, 66, 61, 205)+tube(104, 66, 20, 246)).moved(kit.X), [V1[i]*at(0, 20, 1100) for i in (0, 2)], 'branch from the breaker vessel to the cable housing', 'weld')
    add('branch_blind', 'aluminium', lambda: _all(_one(_one(tube(74, 66, 43, 205)+cyl(104, 20, 246)).moved(kit.X)-[cyl(6, 30, -19).moved(L((266, 90*math.cos(a), 90*math.sin(a)), (0, 90, 0))) for a in np.arange(0, 6.2, math.pi/4).tolist()]), *[kit.bolt(12, 18).moved(L((266, 90*math.cos(a), 90*math.sin(a)), (0, 90, 0))) for a in np.arange(0, 6.2, math.pi/4).tolist()]), [V1[1]*at(0, 20, 1100)], 'blanked branch of the middle bay', 'eight M12')
    add('cable_box_bolt', 'zinc_flake', lambda: _all(kit.bolt(12, 40).moved(at(0, 0, 976, 180, 0, 0))), mul(cbx, [at(x, s*112) for x in np.linspace(-180, 180, 7) for s in (1, -1)]+[at(s*238, y) for y in (-40, 40) for s in (1, -1)]), 'bolts of the cable housing', 'thread')
    CUT.update(vessel_branch=[cut((0, -20, 0), (0, 0, 1), 235.05, -500, 500)], branch_blind=[cut((0, -20, 0), (0, 0, 1), 235.05, -500, 500)], gis_elbow=[cut((0, 0, 0), (0, 0, 1), 235.05, 900, 1700)], gis_vessel=[cut((0, 20, 1100), (1, 0, 0), 66, 150, 300), cut((0, 0, 1300), (0, -1, 0), 104, 150, 300)])
    plug = mul(cbx, [at(x, 0) for x in (-135, 0, 135)])
    add('cable_end', 'rubber', lambda: rev([(0, 975), (60, 975), (60, 940), (52, 930), (52, 760), (40, 640), (36, 560), (0, 560)]), plug, '66 kV cable plugs', 'four bolts, plug-in')
    add('plug_ring', 'aluminium', lambda: _all(_one(tube(66, 52.5, 16, 918)-[cyl(5.1, 30, 910, 56*math.cos(a), 56*math.sin(a)) for a in (.8, 2.36, 3.9, 5.5)]), *[kit.bolt(10, 30).moved(at(56*math.cos(a), 56*math.sin(a), 918, 180, 0, 0)) for a in (.8, 2.36, 3.9, 5.5)]), [p*at(0, 0, 0) for p in plug], 'pressure ring of the plug', 'four M10')
    add('plug_sleeve', 'plastic_red', lambda: tube(41, 36.2, 60, 566), plug, 'phase sleeve', 'shrunk')
    add('density_monitor', 'paint_dark', lambda: _all(*kit.gauge().solids()[:2]), [g*at(x, -330+242-0, z)*at(0, 0, 0, 0, 0, 180)*at(0, 0, -20) for g in gb for x, z in ()]+[v*at(x, 236, z, 0, 0, 0)*at(0, 20, -20, 0, 0, 180) for v in V1 for x, z in ((-60, 1150), (70, 900))], 'density monitors: trip when dry air leaks out', 'self-closing coupling')
    add('density_face', 'label', lambda: _all(*kit.gauge().solids()[2:]), [v*at(x, 236, z, 0, 0, 0)*at(0, 20, -20, 0, 0, 180) for v in V1 for x, z in ((-60, 1150), (70, 900))], 'dials', 'glued')
    add('gas_line', 'stainless', lambda: _one(kit.pipe([(-60, 256, 1129.8), (-60, 256, 1090), (0, 256, 1060), (0, 256, 845), (70, 256, 845), (70, 256, 879.8)], 8, 14)+rod((0, 235.1, 1010), (0, 256, 1010), 7)), V1, 'line for the dry air to the monitors', 'clips')
    add('burst_disc', 'aluminium', lambda: _all(tube(70, 40, 60, 0), tube(92, 40, 16, 60), rev([(0, 76), (92, 76), (92, 90), (0, 90)])).moved(L((0, 0, 0), (0, 90, 0))), [v*at(232, 0, 1380) for v in V1], 'bursting disc', 'six M10')
    def duct_(q):                                 # q: how far the opening in the wall lies beside the disc, between two ribs of the cover
        def leg(g, y1): return prism([(322+g, 90-g), (502-g, 90-g), (502-g, -100), (502-g+q, -560), (502-g+q, y1), (322+g+q, y1), (322+g+q, -560), (322+g, -100)], 180-2*g, 1670+g)
        u = _one(cube(322, 502, -90, 90, 1290, 1850)+leg(0, -640)); v = _one(cube(325, 499, -87, 87, 1293, 1847)+leg(3, -650)); fl = _one(cube(292+q, 532+q, -640, -634, 1640, 1880)-cube(323+q, 501+q, -650, -630, 1671, 1849))
        return _one(_one(u-v-rod((300, 0, 1380), (330, 0, 1380), 92.4))+fl)
    for i, (v, q) in enumerate(zip(V1, (24, 0, -122))): add(f'burst_duct_{i}', 'galvanised', (lambda q=q: duct_(q)), [v], 'closed duct from the bursting disc to an opening in the side of the nacelle: glowing gas goes outside, not to people', 'collar on the disc, flange at the wall')
    # ---- air: extinguishing gas or dry air from the switchgear pushes the oxygen out of low places
    su = gb[2]*at(350, 170, 180, 0, 90, 0)*at(0, 0, 0, 0, 0, 90); lo_ = T*at(400, TD/2+.2, 230)*F
    add('air_sensor', 'plastic_grey', lambda: _all(_one(kit.plate(120, 160, 60, 8)+cyl(22, 30, 58, 0, -40)-cyl(17, 30, 70, 0, -40)), kit.gland(12).moved(at(0, 80, 30)*L((0, 0, 0), (-90, 0, 0)))), [su, lo_], 'oxygen sensor low down: warns when gas from the fire bottles or the switchgear pushes the air away', 'four screws')
    add('air_alarm', 'plastic_red', lambda: _all(_one(kit.plate(130, 130, 50, 8)+rev([(0, 48), (30, 48), (58, 92), (54, 92), (27, 52), (0, 52)]))), [gb[2]*at(350, 170, 1080, 0, 90, 0)*at(0, 0, 0, 0, 0, 90), T*at(400, TD/2+.2, 1500)*F], 'horn: leave this room', 'four screws'); add('air_alarm_lamp', 'led', lambda: rev([(0, 0), (30, 0), (30, 40), (22, 56), (0, 60)]).moved(at(0, 105)), [gb[2]*at(350, 170, 1080, 0, 90, 0)*at(0, 0, 0, 0, 0, 90), T*at(400, TD/2+.2, 1500)*F], 'flashing light with the horn', 'thread')
    add('air_sensor_cable', 'cable_black', lambda: kit.pipe([(0, 84, 30), (0, 1150, 30)], 12), [lo_], 'cable from the sensor to the horn', 'clips')
    cub = [g*at(0, 330, 0) for g in gb]
    dg = cabinet('gis', 700, 1250, 320, [g*at(0, 330, 0)*at(0, 0, 80) for g in gb], [(0, 0), (0, 0), (104, None)], base=80, louv=False)
    add('mimic_line', 'plastic_black', lambda: _all(cube(-2.5, 2.5, -230, 230, 0, 1), cube(-90, 90, 228, 233, 0, 1), *[_one(tube(17, 13, 1, 0)).moved(at(0, y)) for y in (120, -60)], *[cube(-22, 22, y-2, y+2, 0, 1) for y in (30, -150)]), [g*at(0, 330, 80)*at(-171, 26.2, 900)*F for g in gb[:2]], 'line diagram on the front', 'printed')
    add('gis_lamp', 'led_green', lambda: rev([(0, 0), (9, 0), (9, 6), (6, 10), (0, 11)]), [g*at(0, 330, 80)*at(-171+x, 26, 1080)*F for g in gb[:2] for x in (-110, 110)], 'position lamps', 'nut')
    add('gis_lamp_red', 'led_red', lambda: rev([(0, 0), (9, 0), (9, 6), (6, 10), (0, 11)]), [g*at(0, 330, 80)*at(-171+x, 26, 1080)*F for g in gb[:2] for x in (-70, 70)], 'position lamps', 'nut')
    add('gis_mount_plate', 'galvanised', lambda: cube(-300, 300, -262, -259, 3, 1200), [g*at(0, 330, 80) for g in gb], 'mounting plate', 'M8')
    # what hangs on the inside of the doors that stand open (left leaf: hinge at its left edge, right leaf: at its right)
    ins = [(dc[2], 426, H, -1), (dc[3], 426, H, -1), (dk[0], 396, KH, -1), (dg[4], 346, 1250, -1)]; IN = L((0, 0, 22.9), (0, 180, 0)); IS = L((0, 0, 18.9), (0, 180, 0))       # on the sheet, on the stiffener
    add('door_pocket', 'plastic_grey', lambda: _all(cube(-120, 120, 0, 200, 0, 2.5), cube(-120, 120, 0, 2.5, 2.6, 38), *[cube(*sorted((q*117.5, q*120)), 2.6, 130, 2.6, 38) for q in (1, -1)], cube(-117.4, 117.4, 2.6, 130, 35.5, 38)), [d*at(0, -h*.16, 0)*IS for d, w, h, q in ins], 'pocket for the circuit diagrams on the inside of the door', 'four rivets')
    add('door_drawing', 'label', lambda: _all(cube(-105, 105, 3, 236, 4, 9), cube(-98, 100, 3, 252, 11, 14), cube(-105, 96, 3, 228, 17, 27)), [d*at(0, -h*.16, 0)*IS for d, w, h, q in ins], 'circuit diagrams and the log of the last services', 'in the pocket')
    add('door_notice', 'label', lambda: _all(kit.label(150, 210), kit.label(90, 54).moved(at(14, -150))), [d*at(8*q, h*.13, 0)*IS for d, w, h, q in ins], 'table of the fuses, screwed to the door', 'glued')
    add('door_earth', 'cable_yellow_green', lambda: _one(kit.pipe([(0, 0, 0), (0, -30, 16), (-34, -84, 26), (-74, -40, 20), (-84, 0, 4)], 9, 24)+cyl(9, 4, -2, 0, 0)), [d*at(q*(w/2-60) if q > 0 else q*(w/2-60)+84, -h*.40, 0)*IN for d, w, h, q in ins], 'earthing lead from the door to the frame', 'stud and nut')
    add('door_strut', 'zinc_flake', lambda: _all(cube(-10, 10, -260, 260, 1, 4), *[kit.bolt(6, 3, 'button').moved(at(0, y, 4)) for y in (-245, 0, 245)]), [d*at(-q*(w/2-70), y*h, 0)*IN for d, w, h, q in ins for y in (.28, -.30)], 'stiffening strap', 'rivets')
    cabling(P, add, cabinet, dict(cv=cv, CX=CX, ko=ko, KX=KX, T=T, TH=TH, TW=TW, TD=TD, LX=LX, hvl=hvl, gb=gb, plug=plug, mp=mp, bx=bx_, rnd=rnd, CUT=CUT, FEET16=FEET16))
    # emergency stop on the closed leaf of the third control cabinet: its cable goes straight through the leaf; the same hole in the other two leaves has a plug
    lv = next(q for q in out if q.name == 'ctrl_door').at; pb = Vector(-1340, 5726, 6600); w = [l.inverse()*Location(pb) for l in lv]; k = min(range(len(lv)), key=lambda i: abs(w[i].position.Z)+abs(w[i].position.X)); o = w[k].position
    CUT.setdefault('ctrl_door', []).append(cut((o.X, o.Y, 0), (0, 0, 1), 7.2, -90, 90)); add('ctrl_door_plug', 'plastic_black', lambda: _one(cyl(7.0, 12, o.Z-10)+cyl(11, 3, o.Z+.1)), [l*at(o.X, o.Y) for i, l in enumerate(lv) if i != k], 'plug in the hole that the leaf with the emergency stop needs', 'pressed in')
    return finish(out, drills(TH, tz, ZC), CUT)

# ====================================================================== cables, trays, earthing, auxiliary transformer
CB, SB = 4315, 4315                                               # underside of the main trays
def lug(d, w, t=10):
    """compression lug: cable comes down from z = 0 upward, palm hangs below, its back on y = 0"""
    r = d*.42; return _all(tube(r, r*.8, 1.3*d, -1.3*d).moved(at(0, t+0.0)), _one(cube(-w/2, w/2, 0, t, -1.3*d-w*1.5, -1.3*d)-rod((0, -1, -1.3*d-w*.75), (0, t+1, -1.3*d-w*.75), w*.17)))
def cable(pts, d, R):
    """cable through pts, every corner an arc of exactly radius R. kit.pipe quietly tightens a corner where the legs are short; here that is an error"""
    p = [Vector(*q) for q in pts]; T = []; e = []; a = p[0]
    for i in range(1, len(p)-1): u, v = (p[i]-p[i-1]).normalized(), (p[i+1]-p[i]).normalized(); T.append(R*math.tan(math.acos(max(-1, min(1, u.dot(v))))/2))
    for i, l in enumerate((q-o).length for o, q in zip(p, p[1:])):
        need = (T[i-1] if i else 0)+(T[i] if i < len(T) else 0)
        if need > l+.01: raise ValueError(f'cable d {d}: leg {i} from {tuple(round(c) for c in p[i])} is {l:.0f} long, bends of {R} need {need:.0f}')
    for i in range(1, len(p)-1):
        t = T[i-1]
        if t < .5: continue
        u, v = (p[i]-p[i-1]).normalized(), (p[i+1]-p[i]).normalized(); s, f = p[i]-u*t, p[i]+v*t; w = (v-u).normalized(); m = p[i]+w*(math.hypot(R, t)-R)
        if (s-a).length > .01: e.append(Edge.make_line(a, s))
        e.append(Edge.make_three_point_arc(s, m, f)); a = f
    if (p[-1]-a).length > .01: e.append(Edge.make_line(a, p[-1]))
    return kit._sweep(Wire(e), d)
def cleat(ys, d, h, t=50):
    """clamp block for cables lying along x at the y given, centre z = 0"""
    y0, y1 = ys[0]-d/2-28, ys[-1]+d/2+28
    return _all(*[_one(cube(-t/2, t/2, y0, y1, *z)-[rod((-t, y, 0), (t, y, 0), d/2+.2) for y in ys]-[cyl(5.05, 21, h/2-20.5, 0, y) for y in (y0+11, y1-11)]) for z in ((-h/2, -.8), (.8, h/2))], *[kit.bolt(10, 20).moved(at(0, y, h/2)) for y in (y0+11, y1-11)])
def lerp(a, b, t): return tuple(p+(q-p)*t for p, q in zip(a, b))
ROOF_ = (-130, 0, 130, 260)
def xyz(l): return tuple(l.position)
def gratebolt(add, at_, tag):
    """M12 through a foot 8 mm thick and the grating of the upper deck, whose bars end 30 mm below"""
    add(f'grating_bolt_{tag}', 'zinc_flake', lambda: _all(kit.bolt(12, 60).moved(at(0, 0, -35, 180, 0, 0)), kit.nut(12).moved(at(0, 0, 8))), at_, 'M12 through the grating, with its nut', 'nut'); add(f'grating_plate_{tag}', 'galvanised', lambda: cube(-18, 32, -25, 25, -35, -30)-cyl(6.6, 30, -45), at_, 'plate under the grating: spreads the pull of the bolt over two bars', 'the bolt')
def chopper(add, cc):
    """direct-current chopper with its brake resistor: 15 MW for 3 s are 45 MJ, which heat 150 kg of steel grid by 600 degrees"""
    O = at(1345, 5700, MEZZ); W, D, HH = 500, 500, 1460
    add('brake_resistor_frame', 'galvanised', lambda: _all(*[cube(x-20, x+20, y-20, y+20, 8, HH) for x in (-W/2+20, W/2-20) for y in (-20, -D+20)], *[cube(x-45, x+45, y-45, y+45, 0, 8)-cyl(6.6, 30, -9, x+30, y+(-30 if y > -50 else 30))-(cyl(9, 4.5, -1, x+30, y-30) if y > -50 else cyl(1, 1, -9, x, y)) for x in (-W/2+45, W/2-45) for y in (-45, -D+45)]), [O], 'frame of the brake resistor', 'M12 studs on the deck')
    add('brake_resistor_stud', 'zinc_flake', lambda: studnut(12, 8), [O*at(x, -75, 8) for x in (-175, 235)], 'M12 stud welded to the deck plate', 'weld and nut'); add('brake_resistor_weld', 'steel_painted', lambda: weldring(12), [O*at(x, -75) for x in (-175, 235)], 'weld bead round the stud', 'weld')
    gratebolt(add, [O*at(x, -D+75) for x in (-175, 235)], 'brake'); add('brake_resistor_side', 'galvanised', lambda: _one(cube(-1.5, 1.5, -D, 0, 20, HH)-[cube(-9, 9, y-14, y+14, z, z+150) for y in range(-420, -60, 60) for z in (620, 1180)]), [O*at(s*(W/2+1.6)) for s in (1, -1)], 'side sheet with slots for the cooling air', 'screws')
    add('brake_resistor_front', 'galvanised', lambda: _one(cube(-W/2, W/2, .1, 3, 560, HH)-[cube(x-14, x+14, -9, 9, z, z+150) for x in range(-180, 181, 60) for z in (620, 1180)]), [O, O*at(0, -D-3.1)], 'front and back sheet with slots for the cooling air', 'screws'); add('brake_resistor_door', 'cabinet', lambda: kit.door(W-6, 520), [O*at(0, 0, 290)*F, O*at(0, -D, 290)*B], 'door of the chopper', 'latch')
    add('brake_resistor_roof', 'galvanised', lambda: _one(cube(-W/2-20, W/2+20, -D-20, 20, HH+60, HH+63)+[cube(x-2, x+2, y-15, y+15, HH, HH+61) for x in (-W/2+20, W/2-20) for y in (-20, -D+20)]), [O], 'raised roof: the hot air leaves under it', 'weld'); add('brake_resistor_shelf', 'galvanised', lambda: _one(cube(-W/2+.2, W/2-.2, -D+41, -41, 545, 550)-[cyl(26, 30, 530, x, -400) for x in (-150, 150)]), [O], 'floor between resistor and chopper', 'screws')
    add('brake_resistor_rail', 'galvanised', lambda: _one(cube(-W/2+.2, W/2-.2, -12, 12, 0, 40)-cube(-W/2-9, W/2+9, -9, 9, 3, 37)), [O*at(0, y, 600) for y in (-90, -D+90)], 'rail under the grids', 'weld'); add('brake_resistor_insulator', 'porcelain', lambda: _one(cube(-196, 196, -18, 18, 40.1, 78)-[cube(x-3.3, x+3.3, -19, 19, 62, 90) for x in range(-176, 177, 32)]), [O*at(0, y, 600) for y in (-90, -D+90)], 'comb of porcelain: holds the glowing grids apart', 'laid on the rail')
    add('brake_resistor_grid', 'stainless', lambda: _one(cube(-3, 3, -200, 200, 0, 660)-[cube(-9, 9, -165+66*i, -157+66*i, *((-9, 610) if i % 2 else (50, 670))) for i in range(1, 5)]), [O*at(x, -D/2, 662) for x in range(-176, 177, 32)], 'grid of heat-proof steel, slotted to one long strip: twelve take the full power for three seconds and are then 600 degrees hotter', 'porcelain combs')
    add('brake_resistor_link', 'stainless', lambda: cube(-13, 13, -18, 18, -40, -10), [O*at(-160+32*i, -D/2+(180 if i % 2 else -180), 1322) for i in range(11)], 'link from grid to grid', 'weld')
    add('chopper_plate', 'aluminium', lambda: cube(-210, 210, -D+45, -D+75, 60, 500), [O], 'heat sink of the chopper', 'M8 to the frame'); add('chopper_foot', 'galvanised', lambda: cube(-W/2+40.1, W/2-40.1, -D+41, -D+44.9, 80, 480), [O], 'plate behind the heat sink', 'weld to the posts')
    mo = [O*at(x, -D+75, z)*F for x in (-130, 0, 130) for z in (170, 390)]
    add('chopper_module', 'plastic_black', lambda: _one(kit.plate(110, 190, 38, 4)), mo, 'switch of the chopper: when the grid cannot take the power it leads the direct current through the resistor', 'four screws in thermal paste'); add('chopper_bus', 'copper', lambda: _all(*[_one(_one(cube(-200, 200, -D+113.1, -D+117, za, zb)+cube(x-20, x+20, -D+113.1, -176.2, zs, zs+6))+cube(x-20, x+20, -182, -176.2, 225, zs+6)) for za, zb, x, zs in ((235, 295, -55, 270), (305, 325, 40, 310))]), [O], 'plus and minus bar of the chopper', 'M8')
    add('chopper_lead', 'copper', lambda: _all(*[_one(cube(*sorted((s*140, s*160)), -D+117.1, -D+121, z, 655)+cube(*sorted((s*140, s*185)), -D+112, -D+121, 645, 655)+cube(*sorted((s*179.1, s*185)), -D+112, -D+121, 645, 700)) for s, z in ((-1, 240), (1, 308))]), [O], 'bars from the chopper to the first and the last grid', 'M12')
    lug_ = []
    for k, (x0, xe, yd) in enumerate(((-130, 1290, 5530), (130, 1385, 5530))):
        zc = 4790-50*k; q = [xyz(cc*at(x0, -200, 1990)), (cc.position.X+x0, 5200, zc), (xe, 5200, zc), (xe, yd, zc), (xe, yd, MEZZ+215)]
        add(f'chopper_cable_{k}', 'cable_black', (lambda q=q: kit.pipe(q, 40, 160)), None, 'cable from the capacitors to the chopper, copper 300 mm2: carries 14 kiloamperes for the three seconds', 'cleats')
        lug_ += [at(*q[-1])*at(0, 0, -50), at(*q[0])*at(0, 0, 50, 180, 0, 0)]
    add('chopper_cable_lug', 'copper', lambda: _one(tube(27, 20.1, 60, 0)+cube(-20, 20, -6, 6, 58, 100)), lug_, 'cable lug', 'pressed, M16')
    add('chopper_cable_grommet', 'rubber', lambda: _one(tube(34, 20.2, 46, -38)+tube(44, 33, 8, 0)), [at(x, 5530, MEZZ) for x in (1290, 1385)], 'grommet in the deck', 'pressed in')
    add('chopper_cable_hanger', 'galvanised', lambda: _one(cube(-20, 20, -20, 20, 4818, 5229.6)-cube(-17, 17, -17, 17, 4824, 5240)+cube(-20, 20, -34, 34, 4818.3, 4824)), [at(1100, 5200)], 'hanger of the chopper cables under a cross beam', 'weld'); add('chopper_cable_cleat', 'plastic_black', lambda: _one(cube(-15, 15, -34, 34, 4712, 4818.2)-[rod((-20, 0, z), (20, 0, z), 20.2) for z in (4740, 4790)]), [at(1100, 5200)], 'cleat', 'M10')
# ---------- row 5
def safety(add, cc):
    """safety chain: its own cabinet, its own sensors, wires instead of software"""
    O = at(750, -4920, MEZZ); W, D, z0, z1 = 420, 250, 150, 1350
    add('safety_stand', 'galvanised', lambda: _all(*[_one(cube(x-20, x+20, -D, 0, 8, z0)-cube(x-17, x+17, -D-9, 9, 11, z0-3)+cube(x-20, x+20, -D-60, 60, 0, 8)-[cyl(6.6, 30, -9, x, y) for y in (-D-42, 42)]) for x in (-170, 170)]), [O], 'feet of the safety cabinet', 'M12 studs on the deck'); gratebolt(add, [O*at(x, y) for x in (-170, 170) for y in (-D-42, 42)], 'safety')
    add('safety_case', 'paint_red', lambda: _one(cube(-W/2, W/2, -D, 0, z0, z1)-cube(-W/2+2, W/2-2, -D+2, 9, z0+2, z1-2)-[cyl(r, 9, z0-5, x, -125) for x, r in ((-110, 20.5), (0, 12.2), (90, 12.2), (135, 12.2))]), [O], 'safety cabinet: apart from the control, so that a hanging computer cannot stop it from working', 'M8 to the feet')
    dl = O*at(-W/2, 0, (z0+z1)/2, 0, 0, 100)*at(W/2, 0)*F
    add('safety_door', 'paint_red', lambda: kit.door(W-4, z1-z0-4), [dl], 'door of the safety cabinet', 'hinges'); add('safety_hinge', 'zinc_flake', lambda: _all(rod((0, 0, -40), (0, 0, 40), 6)), [O*at(-W/2-4.4, 4.4, z) for z in (z0+150, z1-150)], 'hinge pin of the door', 'weld')
    add('safety_plate', 'galvanised', lambda: _one(cube(-190, 190, -D+20, -D+23, z0+40, z1-40)+[cube(x-8, x+8, -D+2, -D+21, z-8, z+8) for x in (-170, 170) for z in (z0+80, z1-80)]), [O], 'mounting plate', 'M8')
    P0 = O*at(0, -D+23); add('safety_rail', 'zinc_flake', lambda: cube(-180, 180, 0, 8, -17.5, 17.5), [P0*at(0, 0, z) for z in (460, 760, 1060)], 'top-hat rail', 'screws')
    add('safety_controller', 'steel_yellow', lambda: _all(_one(kit.plate(140, 120, 95, 4)-[cube(-60, 60, s*50-7, s*50+7, 85, 99) for s in (1, -1)])), [P0*at(-90, 8, 1060)*F, P0*at(70, 8, 1060)*F], 'safety relay unit, one of two that watch each other: an open contact at the vibration switch, the second speed switch, the twist switch or any emergency stop opens the loop to the pitch cabinets, the converter breakers and the 66 kV breaker; the emergency stops also drop the rotor brake', 'rail')
    add('safety_monitor', 'plastic_grey', lambda: _one(kit.plate(70, 110, 100, 3)-cube(-25, 25, 10, 40, 97, 109)), [P0*at(x, 8, 760)*F for x in (-120, -30)], 'own monitor for overspeed and for vibration: hears the second switch on the speed ring and the switch on the main casting', 'rail'); add('safety_display', 'led_red', lambda: cube(-24, 24, 11, 39, 97, 99), [P0*at(x, 8, 760)*F for x in (-120, -30)], 'trip value and number of turns', 'clipped')
    add('safety_relay', 'plastic_black', lambda: _all(cube(-11, 11, 0, 34, -38, 38), cube(-9, 9, 34, 66, -14, 16)), [P0*at(x, 8, 760) for x in (40, 66, 92, 118, 144)], 'relay of one trip: pitch, brake, first and last converter breaker, 66 kV breaker', 'rail and clip'); add('safety_terminal', 'plastic_grey', lambda: _one(ex([(0, -26), (22, -26), (30, -16), (38, -14), (38, 14), (30, 16), (22, 26), (0, 26)], -3.9, 3.9)), [P0*at(-150+8.2*i, 8, 460) for i in range(36)], 'terminals', 'snapped on the rail')
    add('safety_reset', 'steel_machined', lambda: _all(rev([(0, 25.1), (17, 25.1), (17, 33), (14, 36), (0, 36)]), cube(-1.6, 1.6, -5, 5, 36, 62)), [dl*at(60, 200)], 'key for the reset: after a trip somebody must come and look', 'nut'); add('safety_lamp', 'led_green', lambda: rev([(0, 25.1), (11, 25.1), (11, 32), (8, 37), (0, 38)]), [dl*at(x, 200) for x in (-60, -20, 20)], 'lamps: chain closed, tripped, bridged for service', 'nut'); add('safety_label', 'label', lambda: kit.label(260, 50).moved(at(0, 0, 25)), [dl*at(0, 330)], 'name of the cabinet', 'glued')
    add('safety_wire', 'cable_blue', lambda: _all(*[kit.pipe([(x, 40, 1000), (x, 40+y, 975), (x+4, 40+y, 850), (x+2, 40, 830)], 3) for x, y in ((-140, 40), (-110, 46), (-60, 38), (40, 44), (90, 40), (130, 46))]), [P0], 'wires from unit to unit', 'ferrules')
    # ways out: one loom to a terminal box of the chain's own, from there a cable each to vibration switch, twist switch, own and port emergency stops, pitch, brake and two converter breakers; the starboard stops come straight to the cabinet; one cable to the 66 kV breaker, one in from the second speed switch
    q = [(640, -5045, MEZZ+330), (640, -5045, 4900), (640, -4170, 4690), (2700, -4170, 4690), (2990, -3700, 4640), (2990, 3700, 4640), (2990, 4170, 4690), (700, 4170, 4690), (600, 4170, 4766), (431, 4170, 4766)]
    add('safety_loom', 'cable_grey', lambda: kit.pipe(q, 40, 160), None, 'cable of the safety chain, to its own terminal box on the port side; no other wire runs in it', 'on the control cables, ties')
    add('safety_gland', 'plastic_black', lambda: _one(rev([(20.2, z0-14), (29, z0-14), (29, z0-.1), (20.4, z0-.1), (20.4, z0+2.1), (29, z0+2.1), (29, z0+12), (20.2, z0+12)])), [O*at(-110, -125)], 'gland of the loom', 'lock nut'); add('safety_grommet', 'rubber', lambda: _one(tube(28, 20.2, 46, -38)+tube(38, 27, 8, 0)), [at(640, -5045, MEZZ)], 'grommet in the deck', 'pressed in')
    q2 = [(750, -5045, MEZZ+330), (750, -5045, MEZZ+60), (750, -5187, MEZZ+60), (60, -5187, MEZZ+60), (60, -5187, MEZZ+330), (30, -5187, MEZZ+330)]
    add('safety_cable', 'cable_black', lambda: kit.pipe(q2, 16, 45), None, 'trip cable to the 66 kV breaker', 'clips on the deck')
    add('vibration_switch', 'paint_red', lambda: _all(_one(cube(-640, -560, 2420, 2500, 3500, 3580)), kit.gland(12).moved(at(-600, 2460, 3500, 180, 0, 0))), None, 'vibration switch on the main casting: a weight on a spring opens the chain, no electronics', 'four M8 on its foot')
    add('vibration_switch_foot', 'steel_painted', lambda: arm(-600, 2419.8, 3540, 40, [2560-v for v in (306.6, 309.8, 336.2, 340.0)]), None, 'foot of the vibration switch, bolted to the casting', 'M12 in the casting')
def clip(p, ax, d, L_, dia):
    """holder of one cable: ring, arm and foot on the face that lies L_ from the axis in direction d"""
    x, z = Vector(*ax), Vector(*d); F_ = Plane(origin=Vector(*p), x_dir=x, z_dir=z).location; r = dia/2+.3; e = L_-.3
    s = rod((-8, 0, 0), (8, 0, 0), r+3)
    if e > r+3: s = s+[cube(-8, 8, -5, 5, r+.5, e), cube(-14, 14, -20, 20, max(e-3, r+.5), e)]
    else: s = s+[cube(-8, 8, -r-14, r+14, e-3, e)]-cube(-20, 20, -60, 60, e, e+30)
    return _one(s-rod((-20, 0, 0), (20, 0, 0), r)-cube(-20, 20, 0, 60, -dia/2-.05, dia/2+.05)).moved(F_)      # open on one side: it goes on from there
WIRES = {      # every cable here is one wire of its own from end to end: what it is
    'safety_cable_speed': 'cable of the safety chain, from the second switch on the speed ring straight to the safety cabinet',
    'safety_cable_pitch': 'trip cable of the safety chain to its own two slip rings: when this loop opens, the pitch cabinets are to turn the blades out of the wind',
    'safety_cable_vibration': 'cable of the safety chain, from the vibration switch on the main casting',
    'safety_cable_brake': 'trip cable of the safety chain to the valve of the rotor brake, at the terminals of the hydraulic unit',
    'safety_cable_breaker_0': 'trip cable of the safety chain to the breaker of the first converter', 'safety_cable_breaker_5': 'trip cable of the safety chain to the breaker of the last converter',
    'stop_cable_twist': 'cable of the safety chain, from the switch that counts the turns of the power cables', 'stop_cable_own': 'cable of the safety chain, from the emergency stop on the control cabinet',
    **{f'stop_cable_{s}_{i}': f'cable of the safety chain, from box to box along the four emergency stops on the {s} side' for s in ('port', 'starboard') for i in range(4)},
    'key_cable_0': 'cable from the key box to the motor of the first earthing switch: it has power only while both keys of the rotor lock are in', 'key_cable_1': 'cable from the key box to the motor of the second earthing switch: it has power only while both keys of the rotor lock are in',
    'oil_level_cable': 'cable from the oil level switch in the catch tank to the marshalling box',
    'flap_cable_exhaust': 'cable from the fire panel to the flaps in the rear wall', 'flap_cable_intake': 'cable from the fire panel to the lower flaps on the starboard side', 'flap_cable_ustar': 'cable on to the upper flaps on the starboard side',
    'flap_cable_roof_0': 'cable from the fire panel to the first flap in the roof', 'flap_cable_roof_1': 'cable on to the second flap in the roof', 'flap_cable_roof_2': 'cable on to the third flap in the roof',
    'flap_cable_port': 'cable from the fire panel to the lower flaps on the port side', 'flap_cable_lift': 'cable on to the upper flaps on the port side', 'flap_cable_own': 'cable on to the drive of the intake flap', 'flap_cable_supply': 'cable on to the drive of the damper in the air duct'}
FLAPS = {     # row of motors along a wall: (axis, fixed coordinates, height of the line, motors (place along, other coordinate, lower end of the gland), end box)
    'exhaust': ('y', 6753, 6300, [(y, 6749.5, 6402) for y in (-2796.5, -2216.5, -971.5, -391.5, 878.5, 1458.5, 2703.5, 3283.5)], -2870),
    'upper_starboard': ('x', -6356, 5890, [(-500, -6351.5, 6102), (107, -6351.5, 6102), (713, -6351.5, 6102), (3278, -6358.5, 6102), (3833, -6358.5, 6102), (4844, -6345.5, 5977), (5474, -6345.5, 5977)], 5545),
    'lower_starboard': ('x', -6356, 2870, [(-500, -6351.5, 3117), (107, -6351.5, 3117), (713, -6351.5, 3117), (3278, -6359.5, 2967), (3833, -6359.5, 2967)], 3905),
    'upper_port': ('x', 6362, 6170, [(2846, 6357.5, 6257), (3431, 6357.5, 6257)], 2775), 'lower_port': ('x', 6349, 2750, [(4307, 6344.5, 2842), (4937, 6344.5, 2842)], 4240)}
def wires(add):
    """single cables, laid by a search through what is drawn (points and holders in electrical_wires.json)"""
    J = json.loads((pathlib.Path(__file__).with_name('electrical_wires.json')).read_text())
    for n, what in WIRES.items():
        q = J[n]; d = q['d']; mat = 'cable_yellow' if n.startswith(('safety', 'stop')) else 'cable_black'; add(n, mat, lambda q=q, d=d: kit.pipe([tuple(p) for p in q['pts']], d, 50), None, what, 'its own holders')
        if q['clips']: add('wire_clip_'+n.replace('_cable', ''), 'galvanised', lambda q=q, d=d: _all(*[clip(*c, d) for c in q['clips']]), None, 'holders of this cable: ring, arm and foot', 'a screw or glue on what stands behind')
    for d in (12, 14):
        U = [u for n in WIRES for u in J[n].get('tubes', ()) if J[n]['d'] == d]
        if U: add(f'wire_tube_{d}', 'galvanised', lambda U=U, d=d: _all(*[_one(rod(tuple(a), tuple(b), d/2+3)-rod(*[tuple(Vector(*p)+(Vector(*b)-Vector(*a)).normalized()*k) for p, k in ((a, -9), (b, 9))], d/2+.3)) for a, b in U]), None, 'steel tube that carries a cable over a long free stretch', 'clamped at the nearest holders')
    add('safety_box', 'paint_red', lambda: _all(kit.plate(300, 200, 90, 6), kit.plate(294, 194, 19.8, 6).moved(at(0, 0, 90.2)), *[rev([(0, 110), (6, 110), (5, 113), (0, 114)]).moved(at(x, y)) for x in (-138, 138) for y in (-88, 88)]), [at(280, 4170, 4711)], 'terminal box of the safety chain alone: here the cable from the safety cabinet parts into one for each switch and each trip', 'two bars on the cable tray')
    add('stop_tee', 'label_yellow', lambda: _all(_one(cube(-22, 22, -21, 21, .1, 43)-cyl(10.2, 9, -4)), cube(-20, 20, 21, 24, 3, 41)), [at(x, y, z+.1, 0, 0, a) for z in (3160, 7260) for x, y, a in ((3300, 3628, 180), (3300, -3628, 0), (-2778, 3750, -90), (-2778, -3750, -90))], 'small box on the conduit of an emergency stop: the cable of the safety chain comes in on one side and goes on at the other', 'on the conduit, one screw into the post')
    add('safety_box_bar', 'galvanised', lambda: _one(cube(-20, 20, 4110, 4287, 4696.2, 4711)+cube(-20, 20, 4050, 4111, 4705.4, 4711)), [at(x) for x in (180, 380)], 'bar under the terminal box, across the tray', 'clamped on the tray')
    add('safety_box_gland', 'plastic_black', lambda: kit.gland(14), [at(129.9, y, z, 0, -90, 0) for y in (4110, 4170) for z in (4740, 4790)]+[*[at(x, 4270.1, 4766, -90, 0, 0) for x in (180, 280, 330, 380)], at(885, -5045, 5609.9, 180, 0, 0), *[at(x+150, 5060, 2910.1) for x in (-1970, 2430)], at(-3990, 2670, 2360.1), at(840, -5045, 5609.9, 180, 0, 0)], 'gland of a single cable of the safety chain', 'thread'); add('safety_loom_gland', 'plastic_black', lambda: kit.gland(40), [at(430.1, 4170, 4766, 0, 90, 0)], 'gland of the loom', 'thread')
    def out(a, b): a, b = Vector(*a), Vector(*b); return Plane(origin=a, z_dir=(b-a)).location
    add('safety_plug', 'plastic_black', lambda: rev([(7.1, .3), (17, .3), (17, 14), (13.5, 18), (13.5, 40), (7.1, 46)]), [out((-4998.7, 560, 5652.7), (-4899.3, 560, 5642.2)), out((-4588.3, -1416.4, 9328.2), (-4468.9, -1416.4, 9315.7))], 'plug of the safety chain, at the slip ring and at the speed switch', 'bayonet')
    add('wire_gland', 'plastic_black', lambda: kit.gland(12), [at(-2445, y, 2900.1) for y in (5150, 5250)]+[at(x, 4676, 2880.1) for x in (-1735, -855)]+[at(-1230, -4760, 2719.9, 180, 0, 0)]+[at(x, y, z-.1, 180, 0, 0) for x, y, z in ((3600, 2632, 9586), (3600, 2666, 9586), (-2532, 2355, 9962), (-2532, 2391, 9962), (-2532, -2373, 9962))], 'gland of a single cable', 'thread')
    add('oil_cable_grommet', 'rubber', lambda: _one(tube(13.8, 6.2, 34, -32)+tube(18, 6.2, 5, .2)), [at(1700, -4315, 1330)], 'grommet where the cable of the oil level switch comes up through the floor', 'pressed in')
    tee = []
    for g, (ax, c, z, M_, e) in FLAPS.items():
        def P_(s, c=c, z=z, ax=ax, o=None): return (s, c if o is None else o, z) if ax == 'x' else (c if o is None else o, s, z)
        inn = 1 if e < min(m[0] for m in M_) else -1; s = sorted([e+15*inn]+[m[0] for m in M_])
        def line(M_=M_, s=s, P_=P_, z=z):
            o = [rod(P_(a+15.1), P_(b-15.1), 6) for a, b in zip(s, s[1:])]
            return _all(*o, *[rod((*P_(m[0], o=m[1])[:2], z+40.1), (*P_(m[0], o=m[1])[:2], m[2]-.1), 6) for m in M_])
        add(f'flap_line_{g}', 'cable_black', line, None, 'cable along a row of fire flaps, with a branch up to each motor', 'on the branches and the boxes')
        tee += [at(*P_(m[0])) if ax == 'x' else at(*P_(m[0]), 0, 0, 90) for m in M_]+[at(*P_(e+inn*15)) if ax == 'x' else at(*P_(e+inn*15), 0, 0, 90)]
    add('flap_tee', 'plastic_grey', lambda: kit.plate(30, 50, 60, 4).moved(at(0, 0, -20)), tee, 'small box where the cable of the fire flaps branches', 'on the cable, screwed to the frame of the flap')
def oilcatch(add):
    """the whole oil of the transformer, 9.0 m3 of synthetic ester, finds room here: a tray on the floor drains into three linked tanks hung between the outriggers"""
    x0, x1, y0, y1, zt = -1400, 2580, -6080, -4352, 1342; mt = [(500+x, -5180+y) for x in (-1450, 0, 1450) for y in (-480, 480)]; dr = [(-500, -4500), (2300, -4500)]
    def tray():
        o = cube(x0, x1, y0, y1, zt, zt+128)-cube(x0+4, x1-4, y0+4, y1-4, zt+4, zt+200)
        return _one(_one(o-[cyl(72, 40, zt-9, *m) for m in mt]-[cyl(80, 40, zt-9, *d) for d in dr])+[tube(84, 80, 190, zt-188).moved(at(*d)) for d in dr])
    add('oil_tray', 'galvanised', tray, None, 'tray under the transformer and its cooler: what leaks runs into the catch tanks below', 'on flat bars; the mounts of the transformer stand through it', process='welded, tested for leaks')
    add('oil_tray_bar', 'galvanised', lambda: cube(x0+30, x1-30, -20, 20, 1330, zt), [at(0, y) for y in (-6000, -5500, -5050, -4900, -4400)], 'flat bar that lifts the tray over the screws of the floor', 'weld to the tray')
    add('oil_tray_seal', 'rubber', lambda: tube(84, 60.2, 18, zt+4), [at(*m) for m in mt], 'ring between tray and mount: the plate of the mount presses it', 'pressed')
    add('oil_drain_grid', 'galvanised', lambda: _one(cyl(100, 12, zt+4)-[cyl(5, 40, zt-9, 18*(i+j/2), 18*j*.866) for i in range(-6, 7) for j in range(-5, 6) if math.hypot(18*(i+j/2), 18*j*.866) < 74]), [at(*d) for d in dr], 'thick plate with small holes: oil passes, a flame does not', 'laid in')
    M_ = [(-4180, 1080), (-5880, 1080), (-5880, 380), (-5600, 80), (-4900, -240), (-3960, -240), (-3960, 360), (-4180, 360)]; W_ = [(-4180, 1080), (-5580, 1080), (-5580, 420), (-4560, -160), (-3960, -160), (-3960, 360), (-4180, 360)]
    def inset(p, t):
        n = len(p); a = sum(p[i][0]*p[(i+1) % n][1]-p[(i+1) % n][0]*p[i][1] for i in range(n)); s = 1 if a > 0 else -1; e = []; o = []
        for i in range(n): (ax, ay), (bx, by) = p[i], p[(i+1) % n]; l = math.hypot(bx-ax, by-ay); nx, ny = -s*(by-ay)/l, s*(bx-ax)/l; e.append((nx, ny, nx*ax+ny*ay+t))
        for i in range(n): (a1, b1, c1), (a2, b2, c2) = e[i-1], e[i]; d = a1*b2-a2*b1; o.append(((c1*b2-c2*b1)/d, (a1*c2-a2*c1)/d))
        return o
    zl = -20
    for nm, p, a, b, ends in (('west', W_, -2470, -1130, ((-1130, 1),)), ('middle', M_, -870, 870, ((-870, -1), (870, 1))), ('east', M_, 1130, 2935, ((1130, -1),))):
        stub = [d for d in dr if a < d[0] < b]
        def tank(end, p=p, a=a, b=b, stub=stub, ends=ends, east=nm == 'east'):
            o = _one(ex(p, a, b)-ex(inset(p, 3), a+3, b-3)-[cyl(80, 60, 1060, *q) for q in stub]-[rod((q-9, -4400, zl), (q+9, -4400, zl), 80) for q, _ in ends])
            o = _one(o+[tube(84, 80, 62, 1078).moved(at(*q)) for q in stub]+[tube(84, 80, 72, -2).moved(at(q, -4400, zl, 0, 90*s, 0)) for q, s in ends])
            off = ((a-200, b-3) if east else (a+3, b+200)) if end else ((b-3.1, b+200) if east else (a-200, a+3.1))      # the end plate is a piece of its own: the tank is narrower at the top, so the frames slide in from this end
            return _one(o-cube(*off, -7000, -3000, -900, 1400))
        add(f'oil_catch_end_{nm}', 'galvanised', lambda tank=tank: tank(True), None, 'end plate of the catch tank: closes it after the frames have been pushed in', 'weld all round', process='welded, tested for leaks')
        add(f'oil_catch_{nm}', 'galvanised', lambda tank=tank: tank(False), None, 'catch tank under the floor, between two outriggers: with the other two and the tray it holds all the oil of the transformer', 'bearers on the outriggers', process='welded, tested for leaks')
        add(f'oil_catch_frame_{nm}', 'galvanised', (lambda p=p: _one(ex(inset(p, 3.1), -3, 3)-ex(inset(p, 55), -9, 9))), [at(a+(b-a)*k/3) for k in (1, 2)], 'frame inside the tank, stiffens its walls', 'weld')
    band = lambda: _one(tube(94, 91.1, 14)+cube(92, 106, -9, 9, 0, 14))
    add('oil_sleeve', 'rubber', lambda: tube(91, 84.1, 150), [at(x, y, 1082) for x, y in dr], 'sleeve between tray and tank: the tray moves with the floor', 'two bands'); add('oil_link', 'rubber', lambda: _one(tube(91, 84.1, 252, -126)), [at(x, -4400, zl, 0, 90, 0) for x in (-1000, 1000)], 'hose that joins two tanks at the bottom: all fill alike', 'two bands each end')
    add('oil_band', 'stainless', band, [at(x, y, z) for x, y in dr for z in (1100, 1200)]+[at(x+q, -4400, zl, 0, 90, 0) for x in (-1000, 1000) for q in (-112, 98)], 'band clamp', 'its screw')
    tip = {-2600: 5739.7, -1000: 6120.4, 1000: 6217.2, 3065: 6240.1}; br = []                 # where the outriggers end; their lower flange rises to the outside
    for x, s, xw in ((-2600, 1, -2470), (-1000, -1, -1130), (-1000, 1, -870), (1000, -1, 870), (1000, 1, 1130), (3065, -1, 2935)):
        k = 120/(tip[x]-4116); br.append((xw, s, at(xw, -4260, 479.9+k*(4260-4116)+.2)*L((0, 0, 0), (-math.degrees(math.atan(k)), 0, 0))))
    prof = [(0, 0), (-118, 0), (-118, 10), (-10, 10), (-10, 110), (0, 110)]; by = (-150, -450, -750, -1050)
    for s, sd in ((1, 'a'), (-1, 'b')):
        add(f'oil_bearer_{sd}', 'galvanised', (lambda s=s: _one(ey([(s*x, z) for x, z in prof], -1200, 0)-[c for y in by for c in (rod((-20, y, 65), (20, y, 65), 8.8), rod((s*1, y, 65), (-s*3.5, y, 65), 11.5))])), [l for _, q, l in br if q == s], 'angle that lies on the lower flange of the outrigger and carries the tank', 'studs of the tank')
        add(f'oil_bearer_stud_{sd}', 'zinc_flake', (lambda s=s: studnut(16, 10).moved(L((-s*10, 0, 0), (0, -s*90, 0)))), [l*at(0, y, 65) for _, q, l in br if q == s for y in by], 'M16 stud welded to the tank, with its nut', 'weld and nut'); add(f'oil_bearer_weld_{sd}', 'steel_painted', (lambda s=s: weldring(16).moved(L((0, 0, 0), (0, -s*90, 0)))), [l*at(0, y, 65) for _, q, l in br if q == s for y in by], 'weld bead round the stud', 'weld')
    vL = kit.valve_length(50)/2
    add('oil_catch_valve', 'bronze', lambda: kit.valve(50), [at(2935+vL, -4250, -160)], 'valve for pumping the tanks out, closed with a cap', 'thread')
    add('oil_catch_cap', 'brass', lambda: _one(kit._hexc(60, 30, 0, True)+cyl(17, 18, -17)).moved(kit.X), [at(2935+2*vL, -4250, -160)], 'cap of the valve', 'thread')
    add('oil_level_switch', 'plastic_grey', lambda: _all(_one(cyl(45, 60, 0)+cyl(8, 900, -900)+cyl(28, 70, -880)), kit.gland(12).moved(at(45, 0, 30, 0, 90, 0))), [at(1500, -4700, 1080)], 'float switch: reports the first litres and stops the machine when the tanks fill', 'thread in the lid')
def cabling(P, add, cabinet, g):
    cv, CX, ko, KX, T, TH, gb = g['cv'], g['CX'], g['ko'], g['KX'], g['T'], g['TH'], g['gb']; rnd = g['rnd']
    from layout import nodes, world_loc
    N = nodes(P); SL = world_loc(N, 'nacelle').inverse()*world_loc(N, 'stator'); TB = SL*at(0, 0, 0, -103., 0, 0)          # plane of the generator's terminal box
    xyz = lambda l: (l.position.X, l.position.Y, l.position.Z)
    z0 = CB+13; X3 = (-300, 0, 300); W_C = 860; c0, c5 = cv[0]*at(W_C/4, 26, 0), cv[5]*at(-W_C/4, 26, 0)
    # ---- trays
    add('main_tray', 'galvanised', lambda: kit.tray(3335, 400), [at(-3500, 4200, CB), at(-160, 4200, CB)], 'cable ladder under the upper deck', 'hangers')
    phx = [T.position.X+x-45-110 for x in (g['LX'], 0, -g['LX'])]; out_ = [_one(cube(phx[0]+72, phx[0]+242, -4430, -4385, CB+6, CB+70)), _one(cube(phx[1]-4, phx[1]+116, -4430, -4385, CB+6, CB+70)), _one(cube(phx[2]-41, phx[2]+59, -4430, -4385, CB+6, CB+70))]      # the lowest cable of each phase leaves through a gap in the rail
    add('main_tray_starboard', 'galvanised', lambda: _all(*[_one(s-out_) for s in _all(kit.tray(3335, 400)).moved(at(-2700, -4200, CB)).solids()]), None, 'cable ladder under the upper deck, its rail cut where cables leave', 'hangers')
    add('main_tray_short', 'galvanised', lambda: _all(*[_one(s-out_) for s in _all(kit.tray(2540, 400)).moved(at(640, -4200, CB)).solids()]), None, 'cable ladder under the upper deck', 'hangers')
    add('bridge_tray', 'galvanised', lambda: kit.tray(3985, 400), [at(2960, 0, CB, 0, 0, a) for a in (90, -90)], 'cable ladder across the nacelle', 'beams')
    add('tray_joint', 'zinc_flake', lambda: _all(*[_all(cube(-60, 60, *sorted((s*201.6, s*204)), 8, 52), *[kit.bolt(8, 14, 'button').moved(at(x, s*204, 30, -90*s, 0, 0)) for x in (-40, -15, 15, 40)]) for s in (1, -1)]), [at(-162.5, 4200, CB), at(637.5, -4200, CB), at(2960, 0, CB, 0, 0, 90)], 'splice of the ladder', 'M8')
    HX = [-2700, -1815, -930, -50, 700, 1390, 2100]; HS = [-2700, -1910, -1335, -150, 470, 1300, 2100]      # port, starboard: between the cables that pass there and the bolts of the cross beams
    H = [at(x) for x in HX]+[at(x, 0, 0, 0, 0, 180) for x in HS]
    add('tray_hanger', 'galvanised', lambda: _all(cube(-25, 25, 3950, 3986, CB-45, 5190), cube(-25, 25, 3986, 4420, CB-45, CB-1), cube(-60, 60, 3940, 4120, 5190, 5199.5), _ext(_face(_poly([(-3, 3986, CB-46), (-3, 4110, CB-46), (-3, 3986, CB-150)])), (6, 0, 0))), H, 'hanger with arm that carries the ladder', 'two M12 to the deck beam')
    add('hanger_bolt', 'zinc_flake', lambda: _all(*[_all(kit.stud(12, 28).moved(at(x, y, 5199.6, 180, 0, 0)), kit.nut(12).moved(at(x, y, 5190, 180, 0, 0))) for x in (-42, 42) for y in (4080, 4105)]), H, 'studs welded under the deck beam, with nuts: they carry the hanger', 'weld and nut'); add('hanger_weld', 'steel_painted', lambda: _all(*[weldring(12).moved(at(x, y, 5199.6, 180, 0, 0)) for x in (-42, 42) for y in (4080, 4105)]), H, 'weld beads round the four studs of a hanger', 'weld')
    add('tray_clamp', 'zinc_flake', lambda: _all(*[_all(_one(cube(-12, 12, y-14, y+14, CB+1.6, CB+5)-cyl(4.1, 20, CB-5, 0, y)), kit.bolt(8, 16).moved(at(0, y, CB+5))) for y in (4010, 4390)]), H, 'clamps of the ladder', 'M8')
    add('bridge_beam', 'galvanised', lambda: kit.ibeam(5200, 100, 55, 4, 6), [at(2960+x, -2600, CB-51, 0, 0, 90) for x in (-150, 150)], 'beams under the bridge', 'plates on the posts')
    BP = [(x, y) for x in (-70, 38) for y in (-81.4, 81.4)]; bp = [at(2960+x, a*(2528.8+y), 1342) for a in (1, -1) for x, y in BP]      # the bolts pass between the bars of the floor grating (pitch 40.7 mm) and beside the support bar at x 3015..3085
    add('bridge_post', 'galvanised', lambda: _one(cube(-50, 50, -50, 50, 1342, CB-116)-cube(-44, 44, -44, 44, 1343, CB-117)+cube(-90, 90, -102, 102, 1330.2, 1342)+cube(-230, 230, -50, 50, CB-116, CB-102)-[cyl(8.8, 40, 1320, x, y) for x, y in BP]-[cube(48, 92, *sorted((q*81, q*104)), 1330, 1334.5) for q in (1, -1)]), [at(2960, 2528.8), at(2960, -2528.8)], 'posts of the bridge, square tube, at the edge of the walkway', 'four M16')
    add('bridge_post_bolt', 'zinc_flake', lambda: kit.bolt(16, 68), bp, 'M16 through the foot of the bridge post and the floor grating', 'nut under the floor'); add('bridge_post_washer', 'zinc_flake', lambda: _one(cube(-30, 13.5, -30, 30, -8, 0)-cyl(8.8, 20, -10)), [l*at(0, 0, -42.1) for l in bp], 'plate under the grating: spreads the pull of the bolt over two bars', 'M16'); add('bridge_post_nut', 'zinc_flake', lambda: kit.nut(16), [l*at(0, 0, -50.2, 180) for l in bp], 'nut under the floor', 'thread')
    # ---- generator cables: six D90 from the terminal box down onto the ladder, three to cabinet 0, three to cabinet 1
    st = [TB*at(6958, -350+140*i, 4195) for i in range(6)]; st = sorted(st, key=lambda l: l.position.Z); gen = []; gy = (4075, 4200, 4325)
    for i, l in enumerate(st):
        up = i//3; y = gy[i % 3]; z = z0+45+104*up; k = 2-i % 3; gx = CX[0 if up else 1]+X3[k]; a = xyz(l); b = xyz(l*at(150))
        D, r0, r1, rise = (((850, 590, 265, 60), (800, 555, 232, 60), (704, 464, 188, 55)), ((850, 585, 343, 130), (800, 0, 0, 0), (704, 0, 0, 0)))[up][i % 3]      # way from ladder to roof in plan; where the rise begins and ends before it, height of the rise
        xs = gx-math.sqrt(D*D-(4640-y)**2); gen.append([a, b, (a[0]+600, y, a[2]-25), (-3640, y, z)]+([(xs-r0, y, z), (xs-r1, y, z+rise)] if rise else [])+[(xs, y, z+rise), (gx, 4640, z+rise), (gx, 4640, 3372)])
    for i, q in enumerate(gen): add(f'generator_cable_{i}', 'cable_black', (lambda q=q: cable(q, 90, 540)), None, 'generator cable, one of two systems of three; bends of 540 mm, six diameters', 'cleats')
    add('generator_gland', 'brass', lambda: _all(tube(62, 45.4, 30, 0), rev([(45.4, 30), (56, 30), (54, 52), (45.4, 60)])).moved(kit.X), [l*at(16.1) for l in st], 'glands of the terminal box', 'thread')
    add('phase_sleeve', 'plastic_red', lambda: tube(50, 47.7, 20).moved(kit.X), [l*at(78) for l in st[::3]], 'phase mark', 'shrunk'); add('phase_sleeve_2', 'label_yellow', lambda: tube(50, 47.7, 20).moved(kit.X), [l*at(78) for l in st[1::3]], 'phase mark', 'shrunk'); add('phase_sleeve_3', 'cable_blue', lambda: tube(50, 47.7, 20).moved(kit.X), [l*at(78) for l in st[2::3]], 'phase mark', 'shrunk')
    add('generator_cleat', 'plastic_black', lambda: cleat([-125, 0, 125], 90, 102), [at(x, 4200, z0+45+104*k) for x, k in ((-3243, 0), (-3243, 1), (-2987, 0), (-2999, 1))]+[at(-2730, 4200, z0+45)], 'cable clamps, stacked in two layers', 'M10')
    # ---- low-voltage cables: nine D70 from cabinets 3, 4, 5 over the bridge to the transformer
    ly = (4080, 4200, 4320); lx = (2840, 2960, 3080); lv = []; ends = []; Tx = T.position.X; ph = [Tx+x-45 for x in (g['LX'], 0, -g['LX'])]
    for c in range(3):
        for k in range(3):
            gx = CX[3+c]+X3[k]; z = z0+35+78*c; y, xb = ly[k], lx[k]; j = 2-k; xg = ph[j]+(110, 0, -110)[2-c]
            D = (700, 640, 600)[k]; xs = gx+math.sqrt(D*D-(4640-y)**2)      # from the roof over the rail of the ladder into its row, 60 higher until it lies there; the last three go straight on to the bridge
            q = [(gx, 4640, 3372), (gx, 4640, z+(0 if (c, k) == (1, 2) else 60))]+([(xs, y, z), (xb, y, z)] if (c, k) == (1, 2) else [(xs, y, z+60), (xs+350, y, z), (xb, y, z)] if c < 2 else [(xb, 3700, z+60), (xb, 3330, z)])+[(xb, -y, z), (xg, -y, z), (xg, -5030, 4452)]
            lv.append((q, j)); ends.append(at(xg, -5030, 4431, -90, 0, 180))
    for n, mt in enumerate(('cable_black', 'cable_black', 'cable_black')): 
        for m, (q, j) in enumerate([w for w in lv if w[1] == n]): add(f'lv_cable_{n}{m}', mt, (lambda q=q: cable(q, 70, 420)), None, 'low-voltage cable from converter to transformer, three a phase; bends of 420 mm, six diameters', 'cleats')
    add('lv_lug', 'copper', lambda: lug(70, 60, 12), ends, 'cable lugs', 'M20'); add('lv_lug_bolt', 'zinc_flake', lambda: _all(kit.bolt(20, 46).moved(at(0, 12, -136)*F), kit.nut(20).moved(at(0, -11, -136)*B)), ends, 'bolts of the lugs', 'spring washers')
    add('lug_sleeve', 'plastic_red', lambda: tube(38, 35.2, 40, 2).moved(at(0, 12)), ends[::3], 'phase mark, shrink sleeve', 'shrunk'); add('lug_sleeve_2', 'label_yellow', lambda: tube(38, 35.2, 40, 2).moved(at(0, 12)), ends[1::3], 'phase mark, shrink sleeve', 'shrunk'); add('lug_sleeve_3', 'cable_blue', lambda: tube(38, 35.2, 40, 2).moved(at(0, 12)), ends[2::3], 'phase mark, shrink sleeve', 'shrunk')
    add('lv_plate', 'copper', lambda: _one(cube(-190, 190, -10, 0, 4232, 4431)+cube(-190, 190, 0, 82, 4420, 4431)-[cyl(11, 13, 4419, x, 38) for x in (-110, 0, 110)]), [at(x, -5204) for x in ph], 'copper plate that joins two bushings and three cables of a phase', 'M12')
    add('lv_plate_bolt', 'zinc_flake', lambda: _all(kit.bolt(12, 40).moved(F), kit.nut(12).moved(at(0, -22)*B)), [at(x+dx+q, -5204, z) for x in ph for dx in (-65, 65) for q in (-22, 22) for z in (4256, 4316)], 'bolts of the terminal flags', 'spring washers')
    LVC = [at(x, 4200, z0+35) for x in (1900, 2385)]+[at(2960, y, z0+35+78*c, 0, 0, -90) for y in [249.06*k for k in (13, 9, 5, 1, -4, -8, -13)] for c in range(3)]+[at(2385, -4200, z0+35+78*c, 0, 0, 180) for c in range(3)]
    add('lv_cleat', 'plastic_black', lambda: cleat([-120, 0, 120], 70, 76), LVC, 'cable clamps, stacked', 'M10')
    # ---- bars at the back of the cabinets: where the cables end
    rb = [cv[i]*at(x, -790) for i in (0, 1, 3, 4, 5) for x in X3]
    add('rear_bar', 'copper', lambda: _one(cube(-30, 30, -8, 0, 500, 1773)-[rod((0, -9, z), (0, 1, z), 8) for z in (1100, 1700)]), rb, 'bars behind the equipment', 'post insulators')
    add('rear_post', 'winding_epoxy', lambda: rod((0, -8.1, 0), (0, -112, 0), 24), mul(rb, [at(0, 0, z) for z in (700, 1500)]), 'post insulators', 'M10')
    add('rear_rail', 'galvanised', lambda: cube(-388, 388, -908, -902.5, -25, 25), [cv[i]*at(0, 0, z) for i in (0, 1, 3, 4, 5) for z in (700, 1500)], 'rails for the insulators', 'screws')
    re = [cv[i]*at(x, -790, 1892) for i, D in ((0, 90), (1, 90)) for x in X3]; add('generator_lug', 'copper', lambda: _all(*lug(90, 60, 14).solids()), [e*at(0, 0, 0) for e in re], 'cable lugs of the generator cables', 'M20')
    add('converter_lug', 'copper', lambda: lug(70, 60, 14), [cv[i]*at(x, -790, 1892) for i in (3, 4, 5) for x in X3], 'cable lugs', 'M20')
    chopper(add, cv[2]); safety(add, cv[2]); wires(add)
    # ---- generator side: disconnector, earthing switch, earthing balls, trapped keys
    gc = [cv[0], cv[1]]; gx3 = [c*at(x, -790) for c in gc for x in X3]
    add('gen_disconnector', 'winding_epoxy', lambda: _one(cube(-42, 42, .2, 60, 1180, 1340)-cube(-32, 32, 50, 61, 1200, 1320)), gx3, 'disconnector of the generator side, one pole: it opens the bar behind it', 'M10 to the bar'); add('gen_disconnector_window', 'glass', lambda: cube(-32, 32, 52, 55, 1200, 1320), gx3, 'window: one sees that the contact stands open', 'clipped')
    add('earth_switch_bar', 'copper', lambda: _one(cube(-380, 380, -770, -740, 1400, 1408)+[cube(x-20, x+20, -902.4, -896.4, 1392, 1520) for x in (-150, 150)]+[cube(x-20, x+20, -902.4, -740, 1392, 1400) for x in (-150, 150)]+[cube(x+55, x+85, -768, -760, 1408, 1452) for x in X3]-[rod((x+70, -780, 1435), (x+70, -730, 1435), 6.1) for x in X3]), gc, 'earthed bar of the earthing switch', 'M10 to the rail of the frame')
    add('earth_switch_blade', 'copper', lambda: _one(cube(-15, 15, -759.5, -753.5, 1420, 1612)-rod((0, -780, 1435), (0, -730, 1435), 6.1)-rod((0, -780, 1590), (0, -730, 1590), 5.1)), [c*at(x+70) for c in gc for x in X3], 'blade of the earthing switch, drawn open: closed it ties the generator cable to earth', 'pivot pin')
    add('earth_switch_pin', 'steel_machined', lambda: _one(rod((0, -768.2, 1435), (0, -750, 1435), 6)+rod((0, -750, 1435), (0, -746, 1435), 10)), [c*at(x+70) for c in gc for x in X3], 'pivot of the blade', 'riveted'); add('earth_switch_jaw', 'copper', lambda: _one(cube(-18, 18, -789.8, -748, 1583, 1615)-cube(-12, 19, -760, -753, 1579, 1619)), [c*at(x) for c in gc for x in X3], 'jaw on the bar: the blade swings into it', 'M8')
    add('earth_switch_link', 'glass_laminate', lambda: _one(cube(-240, 380, -747.6, -741.6, 1582, 1598)+cube(200, 214, -747, -712, 1582, 1598)-[rod((x+70, -780, 1590), (x+70, -730, 1590), 5.1) for x in X3]), gc, 'insulating link: moves the three blades together', 'pins'); add('earth_switch_link_pin', 'steel_machined', lambda: _one(rod((0, -760, 1590), (0, -740, 1590), 5)+rod((0, -741.4, 1590), (0, -738, 1590), 8)), [c*at(x+70) for c in gc for x in X3], 'pin of the link', 'riveted')
    add('earth_switch_drive', 'plastic_red', lambda: _one(cube(172, 252, -770, -705, 1295, 1400)+rod((207, -718, 1395), (207, -718, 1581.8), 5)), gc, 'motor drive of the earthing switch: moves only when the rotor is locked and the disconnector open', 'M6')
    add('earthing_ball', 'zinc_flake', lambda: _one(rod((0, -.0, 1370), (0, 24, 1370), 7)+Solid.make_sphere(12.5).moved(at(0, 32, 1370))), gx3, 'ball for the clamp of a portable earthing lead', 'thread in the bar')
    kx = cv[0]*at(-W_C/2-.1, -200, 1250, 0, 0, 90)*F
    add('key_exchange', 'paint_red', lambda: _one(kit.plate(260, 340, 90, 8)-kit.plate(230, 310, 86, 6).moved(at(0, 0, -1))), [kx], 'key exchange: both keys of the rotor lock go in, one from each pin, then the key of the earthing switch comes free; with that in, the keys of the cabinet doors and of the transformer come free. So nobody opens a door while the generator can give voltage', 'four screws')
    ks = [(-70, 90), (70, 90), (-70, -10), (0, -10), (70, -10)]; add('key_lock', 'steel_machined', lambda: _one(cyl(17, 16)-cube(-2, 2, -7, 7, 6, 17)), [kx*at(x, y, 90) for x, y in ks]+[c0*at(110, 0, 1210)*F, c5*at(-110, 0, 1210)*F], 'lock that keeps its key until the switch stands right', 'nut')
    add('key', 'brass', lambda: _one(cube(-1.7, 1.7, -6, 6, 7, 40)+rod((-2, 0, 50), (2, 0, 50), 16)-rod((-9, 0, 56), (9, 0, 56), 4)), [kx*at(x, y, 90) for x, y in ks[2:]]+[c0*at(110, 0, 1210)*F], 'coded key: there is only one of each', 'in the lock'); add('key_label', 'label', lambda: kit.label(200, 26), [kx*at(0, y, 90) for y in (130, 40)], 'order of the keys', 'glued')
    # ---- 66 kV: switchgear bay 2 to the transformer
    pz = MEZZ+559.8; hv = []; px = [xyz(p) for p in g['plug'][3:]]; hp = [xyz(l*at(290, 0, 210)) for l in g['hvl']]
    y = -5560; yy = [y-(px[2][0]+340)*math.tan(math.radians(9)), y+(620-px[0][0])*math.tan(math.radians(9))]; yc = y+(620+222)*math.tan(math.radians(9)); hv = [[(px[2][0], y, pz), (px[2][0], y, 5260), (px[2][0], yy[0], hp[0][2]), hp[0]], [(px[0][0], y, pz), (px[0][0], y, 5150), (-222, yc, hp[1][2]), hp[1]], [(px[1][0], y, pz), (px[1][0], y, 5080), (850, y+170, hp[2][2]), hp[2]]]
    for i, q in enumerate(hv): add(f'hv_cable_{i}', 'cable_black', (lambda q=q: cable(q, 62, 372)), None, '66 kV cable from the switchgear to the transformer, single core, copper 185 mm2 of fine strands, EPR insulated, 62 mm thick: a flexible type, because it bends tight and twists as the nacelle yaws; bends of 372 mm, six diameters', 'cleats')
    # ---- 66 kV export: switchgear bay 0, under the deck, over the walkway, through the side door of the bedplate, down the middle
    ex_ = []; A = [(240, -780, 2420), (205, -650, 2290), (170, -520, 2160)]; ey_ = (-4070, -4200, -4330); ez_ = (4790, 4980, 4980);          # the first one passes under the sign that hangs from the edge beam
    pe = [xyz(p) for p in g['plug'][:3]]
    tgt = {-580: 120, -450: 240, -320: 0}; XC = (-580, -450, -320)
    for i in range(3):
        xc = XC[i]; zi = (2420, 2160, 2290)[i]; a = math.radians(tgt[xc]); X, Y = 250*math.cos(a), 250*math.sin(a); z = z0+56
        q = [(pe[i][0], -5560, pz), (pe[i][0], -5560, 4980), (pe[i][0], ey_[i], ez_[i]), (xc, ey_[i], 4700), (xc, -2580, 4700), (xc, -2580, zi+60), (X, Y, zi-60), (X, Y, -2300)]; ex_.append(q); add(f'export_cable_{i}', 'cable_black', (lambda q=q: cable(q, 62, 480)), None, 'export cable 66 kV, single core, copper 185 mm2 of fine strands, EPR insulated, 62 mm thick: a flexible type, because it bends tight and twists as the nacelle yaws; bends of 480 mm, 7.7 diameters; hangs down the middle of the tower, 250 mm from the axis at 0, 120, 240 degrees', 'cleats and a hanging grip')
    add('export_cleat', 'aluminium', lambda: cleat([-130, 0, 130], 62, 124), [at(-450, y, 4700, 0, 0, 90) for y in (-3530, -3150)]+[at(-450, -2580, z)*L((0, 0, 0), (0, 90, 0))*L((0, 0, 0), (90, 0, 0)) for z in (3650, 3050)], 'cleats of the export cables, made to hold a short circuit', 'two M10')
    add('overhead_ladder', 'galvanised', lambda: _all(kit.tray(900, 420)), [at(-450, -3985, 4700-56-14, 0, 0, 90)], 'ladder over the walkway', 'arms on the casting')
    zq = [ez_[i]-(ez_[i]-4700)*(-1100-pe[i][0])/(XC[i]-pe[i][0])-37 for i in range(3)]
    add('export_stirrup', 'galvanised', lambda: _all(cube(-1120, -1080, -4440, -3985, min(zq)-40, min(zq)), cube(-1120, -1080, -4440, -4405, min(zq)+.1, 5229.5), cube(-1120, -1080, -4005, -3985, min(zq)+.1, 5049.5), *[cube(-1118, -1082, ey_[i]-42, ey_[i]+42, min(zq)+.1, zq[i]) for i in range(3) if zq[i]-min(zq) > 3]), None, 'stirrup under the export cables', 'two M12 in the cross beam')
    add('overhead_post', 'galvanised', lambda: _one(cube(-287, 237, -20, 20, 4594, 4629)+cube(-287, -257, 19, 67, 4594, 4629)+cube(-287, -257, 37, 67, 4628, 5190)+cube(207, 237, -15, 15, 4628, 5190)+cube(-317, -227, -30, 75, 5189, 5199.5)+cube(177, 237, -40, 40, 5189, 5199.5)), [at(-450, -4092)], 'stirrup that hangs the ladder from the deck beam, its legs between the cables', 'weld under the beam')
    add('drop_ladder', 'galvanised', lambda: _all(kit.tray(1050, 420)), [at(-450, -2580+56+14, 2960)*L((0, 0, 0), (0, -90, 0))*L((0, 0, 0), (-90, 0, 0))], 'ladder down to the side door', 'arms on the casting')
    add('drop_arm', 'galvanised', lambda: _all(*[arm(x, -2496.9, z, 20, [-2497+k for k in d]) for x, z, d in ((-620, 3091, (107.9, 105.6, 119.5, 117.2)), (-280, 3091, (105.2, 107.2, 119, 121.3)), (-620, 3879, (386.7, 390.9, 404.8, 409.5)), (-280, 3616, (312.1, 318.4, 330.2, 337)))]), None, 'arms from the rungs to the casting, their ends cut to its slope', 'M12 in drilled holes')
    add('hanging_grip', 'stainless', lambda: _all(tube(70, 31.2, 14), *[tube(33.5, 31.2, 24, z) for z in range(14, 494, 48)]), [at(250*math.cos(math.radians(a)), 250*math.sin(math.radians(a)), 734.2) for a in (0, 120, 240)], 'woven grips that carry the weight of the 66 kV cables down to the saddle in the tower: about 200 kg each with the spreaders, twice that with the motion of the tower (assumed)', 'split collar on the hanger plate')
    add('aux_grip', 'stainless', lambda: _all(tube(44, 22.7, 10), *[tube(24.8, 22.7, 20, z) for z in range(10, 410, 40)]), [at(395*math.cos(math.radians(a)), 395*math.sin(math.radians(a)), 730.2) for a in (0, 20, 40, 60)], 'woven grips that carry the weight of the thin cables down to the saddle in the tower: about 60 kg each', 'split collar on the hanger plate')
    # ---- four auxiliary cables from the tower through the port door up to the control cabinets
    ax = []; TA = (60, 40, 20, 0); AX = (240, 360, 480, 600); KG = [KX[2]+x for x in (-150, -70, 130, 200)]
    for i in range(4):
        a = math.radians(TA[i]); q = [(420*math.cos(a), 420*math.sin(a), -2300), (395*math.cos(a), 395*math.sin(a), 500), (395*math.cos(a), 395*math.sin(a), 2150+45*i), (AX[i], 2600, 2350+45*i), (AX[i], 2600, 4880), (KG[i], 5300, 4880), (KG[i], 5300, MEZZ+190)]
        add(f'aux_cable_{i}', ('cable_black', 'cable_grey', 'cable_black', 'cable_grey')[i], (lambda q=q: kit.pipe(q, 45, 260)), None, 'auxiliary supply and signal cable from the tower', 'cleats')
    add('aux_cleat', 'plastic_black', lambda: cleat([-180, -60, 60, 180], 45, 60, 40), [at(420, 2600, z, 90, 0, 0)*at(0, 0, 0, 0, 0, 0)*at(0, 0, 0, 0, 90, 0)*at(0, 0, 0, 0, 0, 0) for z in ()]+[at(420, 2600, z)*L((0, 0, 0), (0, 90, 0))*L((0, 0, 0), (90, 0, 0)) for z in (4500, 3700, 3000)], 'cleats of the auxiliary cables', 'M10')
    add('aux_ladder', 'galvanised', lambda: _all(kit.tray(1750, 420)), [at(420, 2600-37, 2880)*L((0, 0, 0), (0, -90, 0))*L((0, 0, 0), (90, 0, 0))], 'ladder up the casting', 'arms')
    add('aux_arm', 'galvanised', lambda: _all(*[arm(x, 2549.9, z, 20, [2550-k for k in d]) for x, z, d in ((260, 3255, (309.9, 321.2, 329.6, 340.9)), (580, 3255, (418.3, 435.7, 440.8, 458)), (260, 3755, (587.2, 603.3, 612.9, 629.8)), (580, 3755, (742.5, 765.9, 773.3, 797.6)))]), None, 'arms that hold the ladder off the casting', 'M12')
    # ---- six hub power cables and the signal trunk: from the bearing builder's plugs at s = 6990 along the port wall of the casting, out of the port door, up to control cabinet 1
    ns = lambda q, a, r=925: xyz(SL*at(q, r*math.cos(math.radians(a)), r*math.sin(math.radians(a)))); HA = (62.5, 58.3, 66.7, 70.9, 75.1, 79.3, 83.5); PA = [SL*at(0, *[925*f(math.radians(a)) for f in (math.cos, math.sin)]) for k, a in enumerate(HA) if k != 1]      # along the top of the nose: the middle stays free to crawl through
    W_ = [(-4400, 1120, 4450), (-3826.4, 1118.4, 4274.3), (-3300, 1400, 4000), (-2200, 1730, 3500), (-1300, 2050, 3000), (-760, 2250, 2700)]      # up to the second point the cables keep within 1300 of the shaft: past the joint of the nose, so its bolts stay in reach
    HD = [(KX[1]-150, 5300), (KX[1]-150, 5360), (KX[1]-70, 5300), (KX[1]-70, 5360), (KX[1]+130, 5360), (KX[1]+130, 5300), (KX[1]+200, 5300)]
    HW = {0: -1372, 1: -1400, 2: -1310, 3: -1345, 4: -1034, 5: -1008, 6: -973}      # x where each crosses the walkway: 0 to 3 between the hanging sign and the air pipe, 4 to 6 behind the column of the deck
    for k, a in enumerate(HA):
        sk = 7290+42*k; b = 14*math.floor(a/14); b, top = (b, a) if a-b >= 8 else (b, b+8) if a-b > 2 else (b-14, a); q = [ns(7072, a), ns(sk, a), ns(sk, top, 1235)]      # out to the wall, then down along it in straight lines of 14 degrees
        while b > 1: q.append(ns(sk, b, 1235)); b -= 14
        a = 30 if k == 1 else 0
        dz = 52*(k-3); x = -560+56*(k-3); hx, hy = HD[k]; zt = 4960 if hy == 5300 else 4910
        q += [tuple(Vector(*W_[0])+(Vector(*W_[1])-Vector(*W_[0])).normalized()*46*(k-3)+Vector(0, 0, dz))]+[(p[0], p[1], p[2]+dz) for p in W_[1:]]+[(x, 2600, 2700+dz), (x, 2600, zt)]+[(HW[k], 3770, zt), (HW[k], 4130, zt)]+[(hx, hy, zt), (hx, hy, MEZZ+190)]
        add(f'hub_cable_{k}', 'cable_grey' if a == 30 else 'cable_black', (lambda q=q, a=a: kit.pipe(q, 20 if a == 30 else 30, 110)), None, 'signal trunk from the hub and the nose' if a == 30 else 'power cable for the pitch drives, from the slip ring', 'clamps on the wall and on the ladder')
    for ia, (a, (r0, r1, r2, r3)) in enumerate([(49, [1306.7, 1310.6, 1353.1, 1356.5]), (35, [1304.1, 1308.0, 1351.5, 1355.2]), (21, [1301.5, 1305.5, 1350.4, 1354.4])]):
        def comb(r0=r0, r1=r1, r2=r2, r3=r3):
            leg = lambda s0, s1, u, v: prism([(s0, 1253), (s1, 1253), (s1, v-.8), (s0, u-.8)], 36, -18).moved(L((0, 0, 0), (90, 0, 0)))
            return _one(cube(7256, 7576, -18, 18, 1203, 1257)+[leg(7256, 7280, r0, r1), leg(7552, 7576, r2, r3)]-[rod((7290+42*k, -30, 1225.8), (7290+42*k, 30, 1225.8), 10.2 if k == 1 else 15.2) for k in range(7)])
        add(f'hub_cable_comb_{ia}', 'plastic_black', comb, [SL*L((0, 0, 0), (a-90, 0, 0))], 'comb that holds the hub cables to the wall of the casting, over the head of who crawls into the hub', 'two M10 in the casting')
    add('hub_plug', 'plastic_black', lambda: rev([(0, 6990.1), (25, 6990.1), (25, 7030), (22, 7034), (22, 7056), (17, 7072), (0, 7072)]).moved(kit.X), PA, 'plugs that meet those of the bearing builder', 'bayonet ring')
    add('hub_plug_ring', 'stainless', lambda: tube(29, 25.1, 22, 6996).moved(kit.X), PA, 'bayonet rings', 'turn to lock')
    add('trunk_plug', 'plastic_grey', lambda: rev([(0, 6990.1), (17, 6990.1), (17, 7050), (11, 7072), (0, 7072)]).moved(kit.X), [SL*at(0, 925*math.cos(math.radians(58.3)), 925*math.sin(math.radians(58.3)))], 'plug of the signal trunk', 'ring')
    V_ = [Vector(*p) for p in W_[1:]]; WY = [1340, 1580, 1890, 2240, 2330]; tl = []; bl = []
    for j in range(4):
        d_ = V_[j+1]-V_[j]; t = d_.normalized(); n = t.cross(Vector(0, 0, 1)).normalized(); n = n if n.Y < 0 else n*-1; o = V_[j]+t*70-n*29; ln = d_.length-140; tl.append((round(ln), Plane(origin=o, x_dir=t, z_dir=n).location))
        for f_ in (.25, .75): c = V_[j]+d_*f_-n*30; bl.append((c, WY[j]+(WY[j+1]-WY[j])*f_))
    for j, (ln, l) in enumerate(tl): add(f'hub_ladder_{j}', 'galvanised', (lambda ln=ln: kit.tray(ln, 350)), [l], 'cable ladder along the inner wall of the casting', 'arms')
    add('hub_ladder_arm', 'galvanised', lambda: _all(*[arm(c.X, c.Y+5, c.Z+z, 18, [w[2], w[4], w[3], w[5]]) for (c, z), w in zip([(c, z) for c, _ in bl[:-1] for z in (-120, 120)], WALL)]), None, 'arms of the ladder', 'M10 in the casting')
    add('hub_ladder_out', 'galvanised', lambda: kit.tray(1900, 420), [at(-560, 2600-29, 2860)*L((0, 0, 0), (0, -90, 0))*L((0, 0, 0), (90, 0, 0))], 'ladder up the casting outside the door', 'arms')
    add('hub_out_arm', 'galvanised', lambda: _all(*[arm(x, 2557.9, z, 18, [2558-k for k in d]) for x, z, d in ((-740, 3216, (212.2, 210, 222.3, 220.3)), (-468, 3216, (203.8, 204.7, 216.1, 217.1)), (-740, 3929, (459.2, 462.8, 475.4, 479.1)), (-450, 3929, (496.5, 503.2, 514.9, 521.7)), (-740, 4404, (705.4, 713.4, 728.2, 736.7)), (-450, 4404, (781.1, 793.2, 807.1, 819.9)))]), None, 'arms of the ladder', 'M12')
    add('hub_out_clip', 'plastic_black', lambda: cleat([56*(k-3) for k in range(7)], 30, 44, 36), [at(-560, 2600, z)*L((0, 0, 0), (0, 90, 0))*L((0, 0, 0), (90, 0, 0)) for z in (3200, 3900, 4600)], 'clamps of the hub cables', 'M10')
    # rails that carry both groups over the walkway, hung from the edge beam of the upper deck
    yr = 4095; xa = [AX[i]+(KG[i]-AX[i])*(yr-2600)/2700 for i in range(4)]; xh = [HW[k] for k in range(7)]; zh = [4960 if HD[k][1] == 5300 else 4910 for k in range(7)]
    add('walkway_rail', 'galvanised', lambda: _all(*[_all(kit.box(x1-x0, 40, 26, 3).moved(at(x0, yr, z-13)), *[rod((x, yr, z+.1), (x, yr, 5190.5), 6) for x in xr], *[cube(x-22, x+22, yr-22, yr+22, 5190.4, 5199.5) for x in xr]) for x0, x1, z, xr in ((min(xa)-75, max(xa)+75, 4857, (min(xa)-61, max(xa)+61)), (-1417, -905, 4894.5, (-1275,)))], cube(-955, -905, 3986.3, 4073.2, 4868.5, 4894.5)), None, 'rails that carry the cables over the walkway', 'M12 rods under the deck beam, one end welded to the hanger of the cable ladder')
    da = [math.degrees(math.atan2(2700, KG[i]-AX[i])) for i in range(4)]
    add('walkway_tie', 'plastic_black', lambda: kit.cable_tie(46), [at(xa[i]+dx*math.cos(math.radians(da[i])), yr+dx*math.sin(math.radians(da[i])), 4880, 0, 0, da[i]) for i in range(4) for dx in (-42, 42)], 'cable ties', 'pulled tight')
    add('walkway_block', 'plastic_black', lambda: cube(-8, 8, -18, 18, 4894.6, 4944.6), [at(xh[k], yr) for k in range(7) if zh[k] == 4960], 'blocks under the upper row of hub cables', 'screw')
    # ---- light mesh tray over the ladder with thin cables: control cabinets to converter, transformer and switchgear
    def mesh(Lg, w=250, h=54): return _all(*[rod((0, y, z), (Lg, y, z), 2.2) for y, z in [(-w/2+w*i/5, 0) for i in range(6)]+[(s*w/2, zz) for s in (1, -1) for zz in (27, 54)]], *[cube(x-2, x+2, -w/2-2.2, w/2+2.2, -6.3, -2.3) for x in np.arange(50, Lg, 100).tolist()], *[cube(x-2, x+2, *sorted((s*(w/2+2.3), s*(w/2+6.3))), -6.3, h) for x in np.arange(50, Lg, 100).tolist() for s in (1, -1)])
    zm = 4640; my = 4150
    add('mesh_tray', 'zinc_flake', lambda: mesh(1500), [at(-2650+1500*i, my, zm) for i in range(4)], 'wire basket for control cables', 'arms on the hangers')
    add('mesh_arm', 'galvanised', lambda: _all(cube(-15, 15, 3986.5, 4290, zm-36, zm-7), cube(-15, 15, 3986.5, 3990, zm-60, zm-36)), [at(x) for x in HX if -2650 < x < 3300], 'arms of the wire basket', 'M8')
    CC = CX[2]; B_ = []
    B_.append(('cable_grey', [(KX[0]+120, 5300, MEZZ+190), (KX[0]+120, 5300, 4900), (KX[0]+320, my+300, 4860), (KX[0]+640, my+70, zm+40), (CC-720, my+70, zm+40), (CC-360, 4560, zm-20), (CC-300, 4640, 4330), (CC-300, 4640, 3480)], 15, 9))
    B_.append(('cable_black', [(KX[1]+200, 5360, MEZZ+190), (KX[1]+200, 5360, 4790), (KX[1]+400, my+330, 4812), (KX[1]+640, my+60, 4814), (KX[1]+860, my, zm+40), (CC-420, my, zm+40), (CC-60, 4560, zm-20), (CC, 4640, 4330), (CC, 4640, 3480)], 18, 7))
    B_.append(('cable_blue', [(KX[2]+280, 5300, MEZZ+190), (KX[2]+280, 5300, 4740), (KX[2]+430, 4900, 4700), (CC+240, 4660, zm-20), (CC+300, 4640, 4330), (CC+300, 4640, 3480)], 14, 7))
    q = [(KX[1]+280, 5300, MEZZ+190), (KX[1]+280, 5300, 4690), (KX[1]+500, 4900, 4680), (KX[1]+720, 4480, 4790), (-460, 4430, 4790), (-60, my-70, zm+40), (2800, my-70, zm+40), (2900, 3600, zm-30), (2900, -3700, zm-30), (2700, -4040, zm+20), (150, -4040, zm+20), (-150, -4020, 4835), (-640, -4020, 4862), (-700, -4460, 4895), (-880, -4545, 4400), (-1270, -4600, 4240), (-1280, -4740, 3950), (-1235, -4860, 3500), (-1235, -4860, 3345)]; B_.append(('cable_grey', q, 16, 7))
    for j, (col, q, d, n) in enumerate(B_): add(f'control_bundle_{j}', col, (lambda q=q, d=d, n=n: _all(*kit.bundle(q, d, n))), None, 'control cables, tied', 'ties')
    # ---- earthing: bar along the cabinets, braids, green-yellow loops
    eb = at(300, 5452, FLOOR+90)
    add('earth_bar', 'copper', lambda: _one(cube(-2650, 2650, 0, 8, -25, 25)-[prism([(x+7.03*math.cos(math.pi*(k+.5)/4), 7.03*math.sin(math.pi*(k+.5)/4)) for k in range(8)], 12, -10).moved(L((0, 0, 0), (90, 0, 0))) for x in np.arange(-2600, 2601, 100).tolist()]), [eb], 'earth bar along the cabinets', 'insulated posts')
    add('earth_bar_bolt', 'zinc_flake', lambda: _all(kit.bolt(12, 30).moved(at(0, 8)*F), kit.nut(12).moved(B)), mul([eb], [at(x) for x in np.arange(-2600, 2401, 200).tolist()]), 'bolts in the earth bar', 'spring washers')
    add('main_earth_lug', 'copper', lambda: _one(cube(-15, 47, 8.1, 13, -15, 15)+tube(17.2, 14.1, 34, -17).moved(at(32, 29.2))-rod((0, 0, 0), (0, 20, 0), 6.6)), [eb*at(2600)], 'lug of the main earthing lead on the earth bar', 'M12'); add('main_earth_bolt', 'zinc_flake', lambda: _all(kit.bolt(12, 30).moved(at(0, 13)*F), kit.nut(12).moved(B)), [eb*at(2600)], 'bolt of the main earthing lead', 'spring washer')
    add('earth_bar_post', 'winding_epoxy', lambda: rod((0, 0, 0), (0, -51.9, 0), 16), mul([eb], [at(x) for x in np.arange(-2500, 2501, 1000).tolist()]), 'posts of the earth bar', 'M8')
    def loop(s, w): q = random.Random(s); return kit.pipe([(0, 20, -4), (0, 34, -30), (w*.4+q.uniform(-10, 10), 46+q.uniform(-6, 10), -58-q.uniform(0, 14)), (w, 30, -10), (w, 20, 96)], 13, 30)
    for s in range(3): add(f'earth_loop_{s}', 'cable_yellow_green', (lambda s=s: loop(s, 90+14*s)), [eb*at(x) for x in np.arange(-2600, 2500, 200).tolist()[s::3]], 'earthing lead of a cabinet door or frame', 'lugs')
    def braid(Lg, w=32, t=5, up=-1):
        q = [(0, 0), (Lg*.16, 0), (Lg*.35, up*Lg*.16), (Lg*.65, up*Lg*.16), (Lg*.84, 0), (Lg, 0)]; return _ext(_face(_poly([(x, -w/2, z) for x, z in q]+[(x, -w/2, z+t) for x, z in reversed(q)])), (0, w, 0))
    add('braid', 'copper', lambda: _all(_one(ex([(0, -21.5), (4, -21.5), (4, -7), (14, -1), (14, 9), (4, 12), (4, 25.5), (0, 25.5), (0, 9), (9, 6.5), (9, 1.5), (0, -4)], -17, 17)-[cyl(3.1, 30, -20).moved(at(x, 4, z)*F) for x in (-9, 9) for z in (-14, 19)]), *[kit.bolt(6, 16).moved(at(x, 4, z)*F) for x in (-9, 9) for z in (-14, 19)]), [T*at(-1300, g['TD']/2+70, TH)]+[T*at(-1200+800*i, -g['TD']/2-70, TH, 0, 0, 180) for i in range(3)], 'earthing braid over the joint between tank and cover', 'M6 in tapped holes')
    add('bus_braid', 'copper', lambda: _all(braid(420, up=.7), *[kit.bolt(8, 16).moved(at(x, 0, 5)) for x in (20, 400)]), [gb[i]*at(340, -738, 1468.1) for i in (0, 1)], 'earthing braid over the bellows', 'M12 in both flanges')
    add('main_earth', 'cable_yellow_green', lambda: _all(kit.pipe([(2932, 5481.2, FLOOR+112), (2932, 5481.2, 1350), (2932, 4460, 1350), (2932, 4390, 1350)], 28, 30), kit.pipe([(-1130.2, -4600, 1700), (-1335, -4600, 1700), (-1335, -4300, 1560), (-1335, -4300, 1350)], 28, 60)), None, 'main earthing leads down to the frame', 'clips')
    # ---- water in the converter roof: two headers
    HZ = 4400
    for nm, y, k in (('cold', 5100, 0), ('warm', 5300, 1)):
        add(f'header_{nm}', 'stainless', (lambda y=y: kit.pipe([(-1300, y, HZ), (2952, y, HZ)], 89, None, 3)), None, f'{nm} water header over the cabinets', 'frames')
        add(f'header_cap_{nm}', 'stainless', lambda: rev([(0, 0), (46, 0), (46, 10), (34, 30), (0, 38)]).moved(L((0, 0, 0), (0, -90, 0))), [at(-1300, y, HZ)], 'cap of the header', 'weld')
        f, fa, fb_ = kit.flange(89); add(f'header_flange_{nm}', 'stainless', lambda: kit.flange(89)[0], [at(3000, y, HZ, 0, -90, 0)], 'flange at the hand-over', 'eight bolts')
    r0 = FLOOR+150+2170-1; add('header_drop_cold', 'stainless', lambda: _all(*[kit.pipe([(CX[i], 4840, r0), (CX[i], 4840, 4080), (CX[i], 5100, 4080), (CX[i], 5100, HZ-43)], 42.4, 90) for i in (1, 3)]), None, 'branches to the cabinets, cold', 'screwed'); add('header_drop_warm', 'stainless', lambda: _all(*[kit.pipe([(CX[i], 4760, r0), (CX[i], 4760, 3860), (CX[i]+160, 4760, 3860), (CX[i]+160, 5300, 3860), (CX[i]+160, 5300, HZ-43)], 42.4, 70) for i in (1, 3)]), None, 'branches to the cabinets, warm', 'screwed')
    vl_ = kit.valve_length(40)/2; g['CUT'].update(header_drop_cold=[cut((CX[i], 5100, 4240), (0, 0, 1), 23, -vl_, vl_) for i in (1, 3)], header_drop_warm=[cut((CX[i]+160, 5300, 4150), (0, 0, 1), 23, -vl_, vl_) for i in (1, 3)])
    add('branch_valve', 'brass', lambda: kit.valve(40), [at(CX[i], 5100, 4240, 0, 0, a)*L((0, 0, 0), (0, -90, 0)) for i, a in ((1, 20), (3, -15))]+[at(CX[i]+160, 5300, 4150, 0, 0, a)*L((0, 0, 0), (0, -90, 0)) for i, a in ((1, -10), (3, 35))], 'ball valves of the branches', 'thread')
    add('header_frame', 'galvanised', lambda: _all(*[cube(-30, 30, y-30, y+30, 0, 700) for y in (5010, 5385)], cube(-30, 30, 5040, 5355, HZ-3632-105, HZ-3632-48), *[kit.plate(120, 100, 6, 6).moved(at(0, y, 0)) for y in ()]), [at(x, 0, 3632) for x in (-1000, 300, 1700, 2600)], 'frames on the cabinet roof that carry the headers', 'four M10')
    add('header_clip', 'zinc_flake', lambda: _all(tube(49, 45, 30, -15).moved(kit.X), cube(-15, 15, 49, 78, -4, 4)), [at(x, y, HZ) for x in (-1000, 300, 1700, 2600) for y in (5100, 5300)], 'pipe clips', 'M10')
    add('header_gauge', 'paint_dark', lambda: _all(*kit.gauge().solids()[:2]), [at(2300, y, HZ+44, 0, 0, 180) for y in (5100, 5300)], 'pressure gauges', 'thread'); add('header_gauge_face', 'label', lambda: _all(*kit.gauge().solids()[2:]), [at(2300, y, HZ+44, 0, 0, 180) for y in (5100, 5300)], 'dials', 'glued')
    # ---- auxiliary transformer, dry, in a mesh cage on the starboard upper deck
    X = at(1750, -5350, MEZZ+40)
    add('aux_core', 'lamination', lambda: _one(cube(-430, 430, -65, 65, 150, 820)-cube(-300, -65, -66, 66, 280, 830)-cube(65, 300, -66, 66, 280, 830)), [X], 'core of the auxiliary transformer', 'clamps'); add('aux_core_yoke', 'lamination', lambda: cube(-430, 430, -65, 65, 820.1, 950), [X], 'upper yoke of the auxiliary transformer, laid in after the coils', 'clamps')
    add('aux_coil', 'winding_epoxy', lambda: rev([(92.6, 296), (150, 296), (158, 306), (158, 794), (150, 804), (92.6, 804)]), mul([X], [at(x) for x in ()]) or [X], 'cast-resin coil', 'blocks')
    add('aux_coil_side', 'winding_epoxy', lambda: _one(_ext(_face(_poly([(x, y, 296) for x, y in kit._rr(290-60, 300, 60)]), _poly([(x, y, 296) for x, y in kit._rr(134, 134, 2)])), (0, 0, 508))), [X*at(s*365) for s in (1, -1)], 'cast-resin coils', 'blocks')
    add('aux_terminal', 'copper', lambda: _all(cube(-15, 15, 159, 165, 730, 790)), [X], 'terminal', 'M12')
    add('aux_clamp', 'paint_dark', lambda: _all(*[cube(-470, 470, *sorted((s*66, s*106)), *z) for s in (1, -1) for z in ((150, 262),)], *[cube(x-40, x+40, -260, 260, 60, 149) for x in (-330, 330)]), [X], 'clamping frame and feet', 'through bolts'); add('aux_clamp_top', 'paint_dark', lambda: _all(*[cube(-470, 470, *sorted((s*66, s*106)), 838, 950) for s in (1, -1)]), [X], 'clamping bars on the upper yoke', 'through bolts')
    add('aux_bolt', 'zinc_flake', lambda: _all(kit.bolt(16, 230).moved(at(0, 106)*F), kit.nut(16).moved(at(0, -106)*B)), mul([X], [at(x, 0, z) for x in (-400, -180, 180, 400) for z in (206, 894)]), 'through bolts', 'nuts')
    add('aux_mount', 'rubber', lambda: _all(cyl(40, 48, 11.5), kit.plate(120, 120, 11, 8)), mul([X], [at(x, y) for x in (-330, 330) for y in (-210, 210)]), 'rubber mounts', 'M12')
    add('cage_post', 'galvanised', lambda: _all(cube(-20, 20, -20, 20, 8.1, 1500), kit.plate(100, 100, 8, 8)), mul([X], [at(x, y) for x in (-700, 0, 700) for y in (450,)]+[at(x, -450) for x in (-700, 700)]), 'posts of the cage', 'M10')
    def fence(w, h): return _all(*[rod((-w/2, 0, z), (w/2, 0, z), 2) for z in np.arange(25, h, 50).tolist()], *[rod((x, 4, 0), (x, 4, h), 2) for x in np.arange(-w/2+25, w/2, 50).tolist()], *[cube(-w/2, w/2, -8, 12, z, z+20) for z in (-20, h)])
    add('cage_mesh', 'zinc_flake', lambda: fence(659.6, 1380), [X*at(x, 450, 80) for x in (-350, 350)], 'mesh of the cage', 'clips'); add('cage_mesh_side', 'zinc_flake', lambda: fence(859.6, 1380), [X*at(x, 0, 80, 0, 0, 90) for x in (-700, 700)], 'mesh of the cage', 'clips')
    add('cage_latch', 'plastic_black', lambda: kit.latch(), [X*at(60, 456.1, 800)*F], 'lock of the cage', 'screws'); add('cage_sign', 'label_yellow', lambda: prism([(-95, -55), (95, -55), (0, 109)], 1.5), [X*at(-350, 456.1, 900)*F], 'danger sign', 'four ties')
    add('deck_rail_gis', 'galvanised', lambda: kit.ibeam(3310, 100, 100, 6, 9), [at(-3200, y, MEZZ+50) for y in (-5290, -5870)], 'rails that carry the switchgear from beam to beam', 'M16 through the deck into the cross beams')
    add('deck_rail_ctrl', 'galvanised', lambda: kit.box(4362, 60, 40, 4), [at(-3290, y, MEZZ+20) for y in (5180, 5670)], 'rails that carry control cabinets and batteries', 'M12 through the deck into the cross beams')
    add('deck_rail_aux', 'galvanised', lambda: kit.box(2230, 100, 40, 5), [at(1060, y, MEZZ+20) for y in (-5560, -5140)], 'rails under the auxiliary transformer', 'M12 through the deck into the cross beams')
    add('rail_clip', 'zinc_flake', lambda: _all(_one(cube(-20, 20, 0, 60, 0, 12)-cyl(8.05, 40, -10, 0, 34)), studnut(16, 12).moved(at(0, 34, 12))), [at(x, y-50.2, MEZZ, 0, 0, 180) for x in (-3150, -2200, -1100, 0) for y in (-5290, -5870)]+[at(x, y+50.2, MEZZ) for x in (1100, 2200, 3190) for y in (-5560, -5140)], 'clamps of the rails: a stud welded to the deck plate holds each', 'weld and nut')
    for k in range(3):
        xp = ph[k]; xr = 1675-65*k; yk = -5206-31*k; yd = -5206-12*k;      # yd: side by side through the opening of the deck
        e_ = (1750+365*(1-k), -5190, MEZZ+300); q = [(xp+168, -5180, 4431.2), (xp+168, -5180, 4580), (xp+168, yk, 4660), (xp+168, yk, 4840-50*k), (xr, yk, 4840-50*k), (xr, yk, 4950), (xr, yd, 5080), (xr, yd, MEZZ+90), e_] if k else [(xp+168, -5180, 4431.2), (xp+168, -5180, 4580), (xr, yk, 4800), (xr, yk, MEZZ+90), e_]
        add(f'aux_supply_{k}', 'cable_black', (lambda q=q: kit.pipe(q, 28, 120)), None, 'supply of the auxiliary transformer from the low-voltage side', 'lugs, clamps under the deck')
    # ---- distribution board beside it
    cabinet('dist', 700, 1500, 300, [at(2850, -5560, MEZZ+120)], [(0, 0)], base=80, louv=False, ey=26)
    add('dist_packer', 'galvanised', lambda: _one(cube(-30, 30, -30, 30, 0, 40)-cyl(8.8, 60, -10)), [at(2850+x, -5834, MEZZ) for x in (-275, 275)], 'packer under the back of the board, as high as the rail in front', 'M16')
    for n_ in (64, 104): add(f'base_bolt_{n_}', 'zinc_flake', (lambda n_=n_: kit.bolt(16, n_)), [l for l, m in g['FEET16'] if m == n_], 'M16 8.8 through the plinth and the deck: holds the cabinet in an emergency stop', 'nut under the deck')
    low = [at(l.position.X, l.position.Y, (MEZZ if l.position.Z > 3000 else FLOOR)-30) for l, m in g['FEET16']]
    add('base_washer', 'zinc_flake', lambda: _one(cube(-30, 30, -30, 30, -8, 0)-cyl(8.8, 20, -10)), low, 'plate under the deck, spreads the load of the bolt', 'M16'); add('base_nut', 'zinc_flake', lambda: kit.nut(16), [l*at(0, 0, -21) for l in low], 'nut under the deck', 'thread')
    # ---- ties and cable labels where one sees them
    add('cable_label', 'label', lambda: cube(-22, 22, -7, 7, 0, 1).moved(at(0, 0, 45.4)), [at(-3500, y, z0+45+104) for y in gy]+[at(-3350, y, z0+45+104) for y in gy], 'cable numbers', 'tied')
    add('tray_sign', 'label_yellow', lambda: kit.label(210, 74), [at(x, 3949, CB+0, 0, 0, 180)*at(0, 0, 0, 0, 0, 0)*B*at(0, 0, 0) for x in ()]+[at(2960, s*2579.8, CB-65, 0, 0, 0)*(F if s > 0 else B) for s in (1, -1)], 'headroom sign on the bridge', 'glued')
