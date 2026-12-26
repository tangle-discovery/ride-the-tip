"""The hub: pitch bearings with seals and grease system, pitch drives, cabinets, cables, casting with its fittings, spinner frame.
Frames: blade_axis (z = 0 is the joint face between pitch ring and blade, x downwind) for what repeats at each blade, rotor (x along the shaft, z up at blade 1) for the rest.
Main dimensions come from cad/params.py; all fittings are our design: assumed."""
import math, os, random
from layout import P, S
from build123d import *
from lib import Part                         # after build123d, which has a Part of its own
import kit as K
REPLACES = ['pitch_hub_bolt', 'pitch_drive', 'pitch_motor', 'pitch_cabinet', 'pitch_cabinet_hardware', 'pitch_web_plate', 'spinner', 'hub_casting', 'hub_stud', 'pitch_ring_fixed', 'pitch_ring_moving', 'pitch_gear_tooth', 'pitch_ball']
OPEN, COAT = {}, {}; BARE = {'hub_casting': 'planes', 'hub_cast_pad': 'planes', 'hub_cast_pad_side_1': 'planes', 'hub_cast_pad_side_2': 'planes'}
FINE = {'pitch_ring_fixed': .8, 'pitch_ring_moving': .8}      # the balls run 1.5 mm clear in their grooves
import sys, pathlib
FONT = next((str(q) for n in ('lib/python3*/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans-Bold.ttf', 'fonts/Ubuntu-B.ttf', 'fonts/SourceCodePro-Bold.ttf') for q in sorted(pathlib.Path(sys.prefix).glob(n))), None)      # letters cast in relief need a closed font
R0 = lambda *a: Location((0, 0, 0), a)
def ba(a, r, z=0): return Location((0, 0, z), (0, 0, a))*Location((r, 0, 0))                     # blade_axis: x outwards at angle a
def ra(a, x, r, y=0): return Location((0, 0, 0), (a, 0, 0))*Location((x, y, r))                   # rotor: z outwards at angle a round the shaft
def sp(a, b, R): return Location((0, 0, 0), (a, 0, 0))*Location((0, 0, 0), (0, b, 0))*Location((0, 0, R))   # on a sphere, z outwards
def pol(a, r, z): return (r*math.cos(math.radians(a)), r*math.sin(math.radians(a)), z)
def wall(a, r, z): return Plane(origin=pol(a, r, z), x_dir=pol(a+90, 1, 0), z_dir=pol(a, 1, 0)).location  # on a cylinder: x along the round, y up, z outwards
def arc(a0, a1, r, z, step=6.):
    n = max(1, int(abs(a1-a0)/step+.99)); return [pol(a0+(a1-a0)*i/n, r, z) for i in range(n+1)]
def sect(r0, r1, a0, a1, z0, z1, step=3.):
    """a piece of a flat ring"""
    n = max(1, int(abs(a1-a0)/step+.99)); A = [a0+(a1-a0)*i/n for i in range(n+1)]
    return K.prism([pol(a, r1, 0)[:2] for a in A]+[pol(a, r0, 0)[:2] for a in reversed(A)], z1-z0, z0)
def ringx(pts): return K.rev([(r, x) for x, r in pts]).moved(R0(0, 90, 0))                      # (x, radius) outline turned round the shaft
rod_ = K.rod
def bend(R, d, a0, a1, z=0., n=12):
    """round bar or cable along a part of a circle about z: few triangles, unlike a pipe through many points"""
    c, s = math.cos(math.radians(a0)), math.sin(math.radians(a0)); q = [(R+d/2*math.cos(2*math.pi*i/n), z+d/2*math.sin(2*math.pi*i/n)) for i in range(n)]
    f = K._face(K._poly([(r*c, r*s, h) for r, h in q])); return Solid(K._so(K.BRepPrimAPI_MakeRevol(f, K.gp_Ax1(K.gp_Pnt(0, 0, 0), K.gp_Dir(0, 0, 1)), math.radians(a1-a0)).Shape()))
def grip(L, h=62., d=26.):
    """plain step or handhold: bar on two legs with foot plates"""
    return K._all(rod_((-L/2, 0, h), (L/2, 0, h), d/2), *[K._one(rod_((s*(L/2-14), 0, 6), (s*(L/2-14), 0, h-d*.47), d*.42)) for s in (1, -1)], *[K.plate(62, 74, 6, 8).moved(Location((s*(L/2-14), 0, 0))) for s in (1, -1)], *[K._hexc(18, 8, 6).moved(Location((s*(L/2-14), y, 0))) for s in (1, -1) for y in (-26, 26)])
def bore(s, d, locs, z0=-400., z1=400.):
    """round holes along z of each place, from z0 to z1"""
    c = K.cyl(d/2, z1-z0, z0); q = s-[c.moved(l) for l in locs]; return K._one(q)
def four(x, y=None, z=0.): return [Location((i*x, j*(x if y is None else y), z)) for i in (1, -1) for j in (1, -1)]
def ball_(r): return Solid.make_sphere(r, Plane(origin=(0, 0, 0), z_dir=(0, 1, 0)), -90, 90)
HALF = ('hub_jib', 'pitch_web_bolt', 'pitch_web_washer', 'pitch_web_rib', 'hub_web_lug', 'hub_grating', 'hub_manhole_handle', 'hub_anchor', 'pitch_limit_switch', 'pitch_limit_post', 'lightning_post', 'lightning_insulator', 'lightning_pad', 'lightning_cable',
        'hub_guard_post', 'hub_guard_strap', 'pitch_pointer', 'hub_web_label', 'hub_tread_pad', 'hub_link_tray', 'hub_link_hanger', 'hub_link_tie', 'hub_step', 'hub_lifting_lug', 'hub_blade_number', 'hub_outer_box')                     # stand on what the opened picture leaves out
BOSS = ('pitch_web_plate', 'pitch_web_strap', 'hub_walk_line', 'pitch_web_rim', 'hub_manhole_edge', 'hub_manhole_lid', 'pitch_limit_bar', 'lightning_rail', 'hub_guard_rail', 'hub_link_cable')
# What changes together with the casting and the larger main bearing (crew/LAYOUT.md, main bearing). studs: number, thread, circle, depth in the shaft flange; dowel: circle of the dowels; wall: how far tray, ring cables and
# central box move outwards on the back wall, so that nuts and tensioner have room; box: the same for the central box; rail: from the back wall to the end of a rail; rim: gap between web plate and casting, wide enough to lift the pieces in
TODAY = dict(studs=(72, 64, 1640, 145), dowel=1760, wall=0, box=0, rail=140, rim=25)
PLAN = dict(studs=(72, 72, 1780, 160), dowel=1900, wall=85, box=95, rail=400, rim=60)
NOW = dict(PLAN, studs=P.head['hub_studs'], dowel=P.head['dowel']) if P.head else TODAY          # the switch is in crew/layout.py
CAST = P.head['casting'] if P.head else dict(R=4400., hollow=4400.-P.hub_wall, ecc=0., flat=9000., front=1150., back=190., fillet=220., collar=0., cw=0.)          # every wall of the casting; what stands on a wall takes its place from here
RIN, BACK = CAST['hollow'], CAST['back']
# radii of the inner corners, a PROPOSAL of the strength owner, not released: drawn only with CREW_HUBR=1 (with an own CREW_DIR), off otherwise. tip: the outer side of the ring round a blade bore is a cone that points at the hub centre, square to the hollow, so wide at its free end; without it a cylinder
ROUND = dict(tip=120., ring_hollow=150., hollow_front=100., hollow_back=100., edges=15.) if P.head and os.environ.get('CREW_HUBR') else {}; ROUNDED = []
def soft(s, place, r, pick):
    """round the edges of `s` that `pick` chooses; half the radius if the kernel refuses; each trial has to stay one valid body of nearly the same weight"""
    E = [e for e in s.edges() if pick([e.position_at(t) for t in (.02, .2, .4, .6, .8, .98)])]; got = 0
    for k in (r, r/2) if E and r else ():
        try: q = max(s.fillet(k, E).solids(), key=lambda b: b.volume)
        except Exception: continue
        if q.is_valid and abs(q.volume/s.volume-1) < .03: s, got = q, k; break
    ROUNDED.append((place, r, got, len(E))); print('hub: casting, rounding', *ROUNDED[-1], round(s.volume/1e9, 3), flush=True); return s
def inner(a, b, h=0.):
    """a place on the inside of the casting, z looking into the hub, h off the wall: on the hollow (moved forward by ecc), or on the flat face in front where the hollow would reach further"""
    r = RIN*math.cos(math.radians(b)); return ra(a, -CAST['flat']+h, r)*R0(0, 90, 0)*R0(0, 0, 180) if RIN*math.sin(math.radians(-b))+CAST['ecc'] > CAST['flat'] else Location((-CAST['ecc'], 0, 0))*sp(a, b, RIN-h)*R0(180, 0, 0)
WALL = ('hub_stud', 'hub_wall_handhold', 'hub_wall_tray_bracket', 'hub_ring_tie', 'hub_lamp', 'hub_fire', 'hub_camera', 'hub_stop_button', 'hub_socket', 'hub_extinguisher', 'hub_sling')
WALL1 = ('hub_wall_tray', 'hub_ring_cable', 'hub_bore_edge')
def rule_for(name):
    return 'gap' if name == 'hub_wall_tray_bracket' else 'half' if name.startswith(HALF) else 'boss' if name.startswith(BOSS) else 'gap' if name.startswith(WALL) else 'turn' if name.startswith(WALL1) else None
def parts(P, N):
    out = []; rng = random.Random(7); C = K._all; cb, cy, tb = K.cube, K.cyl, K.tube; OPEN.clear(); COAT.clear()
    def add(name, mat, node, shape, at=None, what='', open=None, coat=None, held='bolts', **q):
        out.append(Part(name, mat, node, shape, at=at or [Location()], group='hub', what=what, held_by=held, **q)); open = open or rule_for(name)
        if open != 'gap' and (open or node == 'rotor'): OPEN[name] = open or 'whole'
        if coat: COAT[name] = coat
    cast = []                                                        # holes for what is screwed into the casting
    B = 'blade_axis'; spin = lambda l: [t*R0(0, 0, rng.uniform(0, 60)) for t in l]
    H = P.pb_h; z0 = -H; rp = P.pb_pcd/2; ro = rp+240; rbi = P.root_od/2-P.root_wall/2-150
    b1 = Location((0, 0, 0), (0, -P.cone, 0))*Location((0, 0, P.hub_r))                              # blade_axis_1 in the rotor frame
    # ================================================================ pitch bearing
    n2 = K.bolt_circle(ro-90, 120)
    s8 = [ba(3.75+7.5*i, 2756, -44) for i in range(48)]; at4 = [R0(0, 0, a) for a in (0, 90, 180, 270)]; rows = (-130., -246.); inl = [((1 if k % 2 else -1)*(7.5+15*(k//2)), rows[(k//2+k) % 2]) for k in range(6)]; cam = [R0(0, 0, a) for a in (308, 312, 331)]; nb = int(P.pb_balls)
    groove = lambda s: s-[Solid.make_torus(rp, P.pb_ball*.515, Plane(origin=(0, 0, z))) for z in rows]
    # the balls of a row go in through one hole in the outer ring, at the angle of a ball and of a stud (they coincide every 36 degrees); the stud passes through the plug and keeps it
    fill_ = lambda j, r0, r1, q: K.rod((r0, 0, rows[j]), (r1, 0, rows[j]), q).moved(R0(0, 0, (72, 252)[j]))
    add('pitch_ring_fixed', 'steel_ground', B, lambda: groove(K.rev([(rp+5, z0), (ro, z0), (ro, -60), (rp+5, -60)]))-[fill_(j, rp-20, ro+20, 50.5) for j in (0, 1)], what='outer ring of the pitch bearing, bolted to the hub', open='ring', held='120 M42 studs, nuts on the ring', process='42CrMo4 ring forging, turned, raceways induction hardened and ground', located_by='spigot in the hub boss', access='from inside the spinner',
        holes=[(cy(23, H, z0-10), n2), (cy(4, 22, -20.5), s8), (cy(7, 11, -8.6), [t*wall(a, ro, z) for t in at4 for a, z in inl]), (cy(3.5, 200, -196), [t*wall(a, ro, z) for t in at4 for a, z in inl])])
    for j in (0, 1): add(f'pitch_ring_plug_{j}', 'steel_ground', B, lambda j=j: K._one(groove(fill_(j, rp+5.6, ro-1, 50.45))-cy(23, H, z0-10).moved(n2[(24, 84)[j]])), None, 'plug of the hole through which the balls of a row went in, its end ground as part of the race', open='half', held='a stud of the ring passes through it')
    add('pitch_ring_moving', 'steel_ground', 'pitch', lambda: groove(K.rev([(rbi, z0+40), (rp-5, z0+40), (rp-5, 0), (rbi, 0)])), what='inner ring with internal gear, carries the blade', held=f'{P.stud_n} M{P.stud_d:.0f} blade studs', process='42CrMo4 ring forging, raceways and teeth induction hardened', located_by='blade root spigot', access='from inside the hub',
        holes=[(cy(P.stud_d/2+2, H+20, z0+20), K.bolt_circle(rbi+150, P.stud_n)), (cy(5, 26, -31), [c*ba(q, 2440, -332)*R0(180, 0, 0) for c in cam for q in (1, 3)])])
    add('pitch_gear_tooth', 'steel_ground', 'pitch', lambda: K.prism([(3.6, -28), (3.6, 28), (-46, 10), (-46, -10)], 210, z0+45), K.bolt_circle(rbi-4, 190), 'tooth of the internal pitch gear, module 25, 210 mm wide, 190 teeth (drawn as straight flanks)', held='one piece with its ring', process='gear milled in the ring', located_by='integral', access='from inside the hub; the flank at 0 degrees wears first')
    add('pitch_ball', 'bearing_steel', B, lambda: Solid.make_sphere(P.pb_ball/2), [Location((0, 0, z))*l for z in rows for l in K.bolt_circle(rp, nb)], '100 mm balls, two rows, four-point contact', held='rings', process='100Cr6, ground and lapped', located_by='raceways and cage', access='filler plug')
    add('pitch_hub_bolt', 'steel_bolt', B, lambda: K.stud(42, 656).moved(Location((0, 0, z0-300))), n2, 'M42 stud, pitch bearing outer ring to hub, threaded in the last 120 mm of its hole', open='half', held='tensioned')
    add('pitch_hub_washer', 'steel_bolt', B, lambda: K.washer(42), [l*Location((0, 0, -60)) for l in n2], 'hardened washer under the nut', open='half')
    add('pitch_hub_nut', 'steel_bolt', B, lambda: K.nut(42), [l*Location((0, 0, -52.8))*R0(0, 0, rng.uniform(0, 60)) for l in n2], 'M42 nut, set with a tensioner', open='half', held='tension of the stud')
    add('pitch_hub_nut_mark', 'paint_red', B, lambda: K._ext(K._face(K._poly([(22, -4, 33.7), (30, -4, 33.7), (31.6, -4, 32), (31.6, -4, .1), (41, -4, .1), (41, -4, -7), (62, -4, -7), (62, -4, -6), (43, -4, -6), (42, -4, 1.1), (33, -4, 1.1), (33, -4, 32.4), (30.6, -4, 34.7), (22, -4, 34.7)])), (0, 7, 0)),
        [l*Location((0, 0, -52.8))*R0(0, 0, rng.uniform(-14, 14)) for l in n2], 'paint line over nut, washer and ring: shows if a nut has turned', open='half', held='paint')
    add('pitch_seal_top', 'rubber', B, lambda: K.rev([(2752, -60), (2766, -60), (2766, -50), (2743, -50), (2735, -43), (2727, -35), (2719, -20), (2715.5, -18), (2715.5, -24), (2720, -39), (2728, -46), (2736, -49), (2744, -54)]), holes=[(cy(4.2, 20, -20.5), s8)], what='lip seal between the rings, keeps rain and salt out', open='ring', held='clamp ring')
    add('pitch_seal_clamp', 'stainless', B, lambda: K._one(sect(2744, 2768, .25, 29.75, -50, -44)-[cy(4.4, 20, -56, *pol(a, 2756, 0)[:2]) for a in (3.75, 11.25, 18.75, 26.25)]), [R0(0, 0, 30*i) for i in range(12)], 'clamp ring of the lip seal, in twelve pieces', open='half')
    add('pitch_seal_screw', 'stainless', B, lambda: K.bolt(8, 20, 'socket'), spin(s8), 'M8 screw of the clamp ring', open='half')
    add('pitch_seal_bottom', 'rubber', B, lambda: K.rev([(2725, -356), (2725, -326), (2718, -319.5), (2700, -319.5), (2700, -322), (2712, -324), (2718, -334), (2718, -356)]), what='inner lip seal: keeps the grease in the bearing', open='ring', held='pressed into its groove')
    g = 360/nb
    add('pitch_ball_spacer', 'plastic_grey', B, lambda: K.rev([(0, -15.0), (9, -15.8), (17.5, -18.1), (22, -20.0), (27, -22.8), (31, -25.7), (35, -29.1), (35, 29.1), (31, 25.7), (27, 22.8), (22, 20.0), (17.5, 18.1), (9, 15.8), (0, 15.0)]).moved(R0(90, 0, 0)), [ba(g*(i+.5), rp, z) for z in rows for i in range(nb)], 'cage piece: holds two neighbouring balls apart', open='half', held='between the balls')
    # ================================================================ greasing of the raceways, on the outside of the boss
    zl = [-404-20*k for k in range(6)]                # six lines side by side, four distributors a blade
    def gline(k):
        """from a block at 0 deg to an inlet: along the boss, then up over the ring"""
        s = 1 if k % 2 else -1; j = k//2; a1 = s*(7.5+15*j); z = zl[k]; zt = rows[(j+k) % 2]; a0 = s*(.4+.3*j)
        return [pol(a0, 2970, -544.7), pol(a0, 2970, z), *arc(s*4, a1, 2970, z, 5), pol(a1, 2970, zt-16)]
    def gsolid(k):
        q = gline(k); s = 1 if k % 2 else -1; a1 = s*(7.5+15*(k//2)); z = zl[k]; lo = K.pipe(q[:2]+[pol(s*2.2, 2970, z)], 8, 22); hi = K.pipe([pol(a1-s*1.6, 2970, z), pol(a1, 2970, z), q[-1]], 8, 22)
        return C(lo, bend(2970, 8, min(s*2.2, a1-s*1.6), max(s*2.2, a1-s*1.6), z), hi)
    for k in range(6): add(f'pitch_grease_line_{k+1}', 'stainless', B, lambda k=k: gsolid(k), at4, 'grease line to one inlet of the raceway, bent in three pieces', open='half', held='clamps and cutting-ring joints')
    add('pitch_grease_inlet', 'brass', B, lambda: K._one(K._hexc(17, 16)+cy(7, 30, -8)), [t*wall(a, 2960, z) for t in at4 for a, z in inl], 'screw-in elbow of the grease inlet', open='half', held='thread')
    add('pitch_grease_nut', 'stainless', B, lambda: K._one(K._hexc(14, 14, 0, True)-cy(4.05, 40, -9)), [t*ba(a, 2970, z-22) for t in at4 for a, z in inl], 'union nut of the grease line', open='half', held='thread')
    add('pitch_grease_clamp', 'plastic_black', B, lambda: K.saddle(8, 6), [t*wall(s*a, 2970, -454) for t in at4 for a in (3.2, 13, 28, 39) for s in (1, -1)], 'clamp for six grease lines', open='half', held='two M6 in the boss')
    dl = [t*wall(0, 2980, -600) for t in at4]
    add('pitch_grease_plate', 'galvanised', B, lambda: bore(K.plate(240, 110, 20, 10), 10, [Location((x, 0, 0)) for x in (-76, 76)]), [t*wall(0, 2960, -600) for t in at4], 'seat for the distributor block', open='half')
    add('pitch_grease_block', 'aluminium', B, lambda: K._one(cb(-88, 88, -32, 32, 0, 62)-[cy(5, 12, 53.5, x, y) for x in (-44, 0, 44) for y in (-15, 15)]-[cy(5.2, 90, -9, x, 0) for x in (-76, 76)]-[cy(4, 9, -7.6).moved(Location((-88, 16, 30))*R0(0, -90, 0))]), dl, 'progressive distributor: gives every inlet its share', open='half', held='two M10 through the block')
    add('pitch_grease_block_bolt', 'zinc_flake', B, lambda: K.bolt(10, 74, 'socket'), [l*Location((x, 0, 62)) for l in dl for x in (-76, 76)], 'M10 through the distributor', open='half')
    add('pitch_grease_block_port', 'brass', B, lambda: K._one(K._hexc(14, 15)+cy(5, 26, -8)), [l*Location((x, y, 62)) for l in dl for x in (-44, 0, 44) for y in (-15, 15)], 'outlet of the distributor with its check valve', open='half', held='thread')
    add('pitch_grease_pin', 'stainless', B, lambda: K.rev([(0, 0), (3, 0), (3, 22), (8, 22), (8, 30), (0, 30)]), [l*Location((88, 16, 30))*R0(0, 90, 0) for l in dl], 'indicator pin: moves with every stroke', open='half', held='in the block')
    add('pitch_grease_nipple', 'zinc_flake', B, lambda: K.grease_nipple(), [l*Location((-88, 16, 30))*R0(0, -90, 0) for l in dl], 'nipple for a hand gun', open='half', held='thread')
    add('pitch_grease_feed', 'hose_black', B, lambda: bend(2995, 14, 1.7, 88.3, -615), at4, 'main grease hose from block to block round the boss', open='half', held='clips')
    fc = [a for a in range(6, 360, 12) if a % 90 > 4]
    add('pitch_grease_feed_clip', 'galvanised', B, lambda: K.p_clip(14), [wall(a, 2995, -615) for a in fc], 'clip of the main grease hose', open='half', held='M6 in a stand-off')
    add('pitch_grease_feed_foot', 'zinc_flake', B, lambda: bore(K._hexc(13, 35-K.clip_height(14)), 6, [Location((0, 0, 0))], 35-K.clip_height(14)-10.2), [wall(a, 2960, -615)*Location((0, 17.05, 0)) for a in fc], 'stand-off under a clip', open='half', held='thread in the boss')
    bt = [3.75+7.5*i for i in range(48) if (i % 4) in (0, 3)]
    add('pitch_waste_bottle', 'silicone', B, lambda: K._one(K.rev([(0, 0), (30, 0), (34, 4), (34, 128), (30, 138), (18, 144), (18, 156), (0, 156)])-K.rev([(0, 3), (31, 3), (31, 126), (27, 136), (15, 143), (15, 160), (0, 160)])), [ba(a, 3012, -372) for a in bt], 'bottle for spent grease', open='half', held='spring clip')
    add('pitch_waste_grease', 'grease', B, lambda: K.rev([(0, 3.1), (30.9, 3.1), (30.9, 62), (24, 66), (8, 78), (0, 80)]), [ba(a, 3012, -372) for a in bt], 'spent grease in the bottle', open='half', held='lies in the bottle')
    add('pitch_waste_cap', 'plastic_red', B, lambda: K._one(K.rev([(0, 0), (22, 0), (22, 24), (12, 26), (12, 30), (0, 30)])-cy(18.1, 22, -10)), [ba(a, 3012, -226) for a in bt], 'screw cap with inlet', open='half', held='thread')
    add('pitch_waste_elbow', 'brass', B, lambda: K.pipe([(0, 0, -197), (0, 0, -172.8), (-54, 0, -172.8)], 14, 14), [ba(a, 3012, 0) for a in bt], 'outlet elbow from the space between the raceways', open='half', held='thread in the ring')
    add('pitch_waste_clip', 'stainless', B, lambda: K._one(tb(36.5, 34.2, 14)+cb(-53, -34.6, -9, 9, 0, 14)-cb(20, 40, -16, 16, -1, 20)), [ba(a, 3012, -300) for a in bt], 'spring clip of the bottle', open='half', held='M6')
    # ================================================================ web plate across the boss, with its lugs, ribs and gratings
    zp = z0-(P.sleeve_len+250); za = zp-30; Rw = math.sqrt((RIN-CAST['ecc'])**2-(P.hub_r-H+(zp-z0))**2)-NOW['rim']; pin = 150.; rc = rbi-45-pin+20-15; drv = (150, 210)
    FT = 15. if P.head else 30.; zu = zp-FT          # thickness of the plate across the boss, its under side
    ring = bool(P.head); RB = ro-250; XF = 2570-rc if ring else 0.          # larger head: the plate stands inside the ring of the casting; each drive has its own carrier on two cast seats of that ring (face XF outside the drive's axis)
    if ring: Rw = RB-20
    D = [ba(a, rc) for a in drv]; kl = [R0(0, 0, a) for a in (240.75, 249.75)]; ls = [ba(a, 2275) for a in (180, 270)]; el = [ba(117, 2275)]; anc = [ba(a, 1050, zp) for a in (45, 135, 225, 315)]; posts = [R0(0, 0, a) for a in (20, 70, 110, 160, 200, 250, 290, 340)]
    geye = [ba(a, 2650, za)*R0(180, 0, 0) for a in (156.5, 203.5)] if not ring else [d*Location((20, y, za-170))*R0(180, 0, 0) for d, y in zip(D, (410, -410))]      # eyes for the line that guides a gearbox out of its hole
    CUT = (52, 126 if ring else 139.5, 260, 322); NS = 6 if ring else 8; LA, LR = ([a for a in range(5, 360, 10) if min(abs(a-d) for d in drv) > 16], 2640) if ring else (range(5, 360, 10), 2855)
    sb_ = [R0(0, 0, c)*Location((1180+220*j, y, 0)) for c in CUT for j in range(NS) for y in (-45, 45)]       # the plate goes through the boss, 5420 wide, in four pieces
    wh = [(258., D), (11., sb_), (17., [ba(a, LR) for a in LA]), (150., [ba(a, 2050) for a in (15, 45, 75, 105, 285, 345)]), (11., [t*l for t in D for l in K.bolt_circle(285, 24)]), (10., [l*Location((x, y, 0)) for l in kl for x in (2030, 2310) for y in (-78, 0, 78)]),
          (6., [l*Location((-190, 0, 0))*q for l in ls for q in four(49)]), (5., [l*Location((-172, 0, 0))*q for l in el for q in four(41)]), (5., [l*Location((880, 0, 0))*q for l in posts for q in four(32)]), (12., anc+geye*(not ring))]
    if ring: wh = [(r, L) for r, L in wh if r != 258. and not (r == 11. and len(L) == 48)]
         # radius, places: every bolt has its hole
    def web(): return K._ext(K._face(K._circ(Rw, zu), K._circ(700, zu), *[K._circ(r, zu, l.position.X, l.position.Y) for r, L in wh for l in L]), (0, 0, FT))-([cb(-380, 900, -640, 640, zu-20, zp+20).moved(d) for d in D] if ring else [])
    def quarter(a0, a1):
        e = 1.5; A = [a0+(a1-a0)*i/8 for i in range(9)]; n = lambda a, q: (q*-math.sin(math.radians(a)), q*math.cos(math.radians(a))); p0, p1 = n(a0, e), n(a1, -e)
        w = lambda i, a, R: tuple(u+v for u, v in zip(pol(a, R, 0)[:2], p0 if i == 0 else p1 if i == 8 else (0, 0))); L = list(enumerate(A)); q = [w(i, a, 3400) for i, a in L]+[w(i, a, 600) for i, a in L[::-1]]
        return K._one(web() & K.prism(q, FT+30, zu-15))
    for i, (a0, a1) in enumerate(zip(CUT, CUT[1:]+(CUT[0]+360,))): add(f'pitch_web_plate_{i+1}', 'steel_painted', B, lambda a0=a0, a1=a1: quarter(a0, a1), coat=(.40, .44, .45), what='piece of the stiffening plate across the boss: carries the drives, lets a man through in the middle; the four pieces go in one by one', held='M30 in cast lugs, straps over the joints')
    add('pitch_web_strap', 'steel_painted', B, lambda: bore(cb(1130, 2360 if ring else 2800, -80, 80, zp, zp+16), 22, [Location((1180+220*j, y, 0)) for j in range(NS) for y in (-45, 45)], zp-10, zp+30), [R0(0, 0, c) for c in CUT], 'strap over the joint of two pieces of the plate', coat=(.40, .44, .45), held='M20 on both sides of the joint')
    add('pitch_web_strap_bolt', 'zinc_flake', B, lambda: C(K.bolt(20, 75).moved(Location((0, 0, 3.4))), K.washer(20)), [l*Location((0, 0, zp+16)) for l in sb_], 'M20 of the strap')
    add('pitch_web_strap_nut', 'zinc_flake', B, lambda: K.nut(20), [l*Location((0, 0, zu))*R0(180, 0, rng.uniform(0, 60)) for l in sb_], 'self-locking nut of the strap')
    lug = [ba(a, LR, zu) for a in LA]; LP = [(-70, -60, 0), (90, -60, 0), (90, -60, -170), (55, -60, -170), (-70, -60, -50)] if ring else [(-62, -60, 0), (195, -60, 0), (265, -60, -110), (250, -60, -170), (180, -60, -170), (-62, -60, -50)]
    add('hub_web_lug', 'cast_iron_painted', B, lambda: K._one(K._ext(K._face(K._poly(LP)), (0, 120, 0))-cy(15, 90, -60)), lug, 'cast lug in the hub under the plate', held='cast with the hub')
    add('pitch_web_bolt', 'steel_bolt', B, lambda: K.bolt(30, 58+FT), [l*Location((0, 0, FT+5.2))*R0(0, 0, rng.uniform(0, 60)) for l in lug], 'M30, plate to lug')
    add('pitch_web_washer', 'zinc_flake', B, lambda: K.washer(30), [l*Location((0, 0, FT)) for l in lug], 'washer of the plate bolt')
    RR, RS = (2540, 1820) if ring else (2840, 1885)
    add('pitch_web_rib', 'steel_painted', B, lambda: K._ext(K._face(K._poly([(712, -8, 0), (RR, -8, 0), (RR, -8, -36), (RR-240, -8, -120), (712, -8, -120)])), (0, 16, 0)), [ba(a, 0, zu) for a in range(0, 360, 30) if a not in drv and not (ring and a == 180)]+([ba(180, 0, zu)*Location((0, y, 0)) for y in (-90, 90)] if ring else [])          # two under the jib that lifts a gearbox
   , 'stiffening rib under the plate', coat=(.40, .44, .45), held='welded on both sides')
    add('pitch_web_rib_short', 'steel_painted', B, lambda: K._ext(K._face(K._poly([(712, -8, 0), (RS, -8, 0), (RS, -8, -40), (RS-80, -8, -120), (712, -8, -120)])), (0, 16, 0)), [ba(a, 0, zu) for a in drv], 'stiffening rib that ends before the drive, carries the gratings beside it', coat=(.40, .44, .45), held='welded on both sides')
    add('pitch_web_rim', 'steel_painted', B, lambda: K.rev([(700, zu-120), (712, zu-120), (712, zu), (700, zu)]), what='rim of the man-hole', held='welded round when the four pieces stand')
    mats = [22.5+45*i for i in range(8)]
    add('hub_grating', 'grating', B, lambda: K.grating(900, 560, 45), [ba(a, 1290, zu-150) for a in mats], 'grating on the ribs: floor when this blade hangs down', held='four clips')
    add('hub_grating_clip', 'galvanised', B, lambda: C(bore(cb(-30, 30, -12, 12, -5, 0), 8, [Location((0, 0, 0))]), K.bolt(8, 60).moved(Location((0, 0, -5))*R0(180, 0, 0))), [ba(a, 1290, zu-150)*Location((x, y, 0)) for a in mats for x in (-330, 330) for y in (-235, 235)], 'saddle clip of the grating', held='M8')
    add('hub_manhole_handle', 'steel_yellow', B, lambda: K.handle(360), [ba(a, 800, zp)*R0(0, 0, 90) for a in (0, 90, 180, 270)], 'grab handle at the man-hole to the blade', held='two M10')
    add('hub_manhole_edge', 'rubber', B, lambda: K.rev([(692, zu-124), (720, zu-124), (720, zu-120), (700, zu-120), (700, zp), (712, zp), (712, zp+6), (692, zp+6)]), what='edge guard of the man-hole', held='pressed on')
    add('hub_anchor', 'steel_yellow', B, lambda: K.eyebolt(24), [l*Location((0, 0, 12)) for l in anc], 'anchor point for a harness, yellow', held='M24 through a doubler plate')
    add('hub_jib_eye', 'steel_yellow', B, lambda: K.eyebolt(24), geye, 'eye beside a pitch drive: a small hand hoist from here holds the gearbox in line while it leaves its hole, 10 degrees off plumb', held='M24 through the plate')
    add('hub_anchor_plate', 'steel_yellow', B, lambda: bore(K.plate(120, 120, 12, 14), 24, [Location((0, 0, 0))]), anc, 'doubler plate of the anchor point', held='four rivets')
    # ================================================================ pitch drives. Local z is the drive's axis, z of blade_axis
    blue = (.04, .16, .36)
    def ring_bolts(r, n, z, up=True, a0=None): return [t*b_*Location((0, 0, z))*(R0(0, 0, rng.uniform(0, 60)) if up else R0(180, 0, rng.uniform(0, 60))) for t in D for b_ in K.bolt_circle(r, n, 0, 180/n if a0 is None else a0)]
    def pinion():
        q = []                                                       # 13 teeth of module 25 on the pitch radius 162.5; two drives a blade kept, bending of the tooth 1.56 x (20*140)/(25*205) = 0.85 of what is allowed
        for i in range(13):
            for r, w in ((131, 18.5), (152.7, 20), (162.5, 18.8), (173, 15.2), (184, 9.4), (184, -9.4), (173, -15.2), (162.5, -18.8), (152.7, -20), (131, -18.5)): a = 2*math.pi*(i+.5)/13; t = w/r; q.append((r*math.cos(a-t), r*math.sin(a-t)))
        return bore(K.prism(q, 205, z0+50), 160, [Location((0, 0, 0))])
    def mesh(l, n):
        """a small wheel of n teeth turned so that a gap of it stands over the nearest of the 190 teeth of the ring"""
        a = math.degrees(math.atan2(l.position.Y, l.position.X)); e = 360/190; return l*R0(0, 0, (round(a/e)*e-a)*190/n)
    add('pitch_pinion', 'steel_ground', B, pinion, [mesh(l, 13) for l in D], 'pinion, 13 teeth of module 25, meshes with the ring', held='splined shaft and end plate')
    add('pitch_pinion_shaft', 'steel_machined', B, lambda: bore(K.rev([(0, -640), (100, -640), (100, -330), (92, -320), (92, -310), (79.9, -310), (79.9, -105.1), (0, -105.1)]), 16, K.bolt_circle(56, 6, 0, 30), -128.), D, 'output shaft of the pitch gearbox', held='gearbox bearings')
    add('pitch_pinion_cap', 'steel_machined', B, lambda: bore(K.rev([(0, -105), (86, -105), (86, -91), (82, -87), (0, -87)]), 16.4, K.bolt_circle(56, 6, 0, 30)), D, 'end plate that holds the pinion on its shaft', held='six M16')
    add('pitch_pinion_cap_bolt', 'steel_bolt', B, lambda: K.bolt(16, 40), ring_bolts(56, 6, -87), 'M16 of the end plate')
    add('pitch_drive_nose', 'steel_painted', B, lambda: K.rev([(101, zp+50), (190, zp+50), (178, zp+90), (150, zp+200), (150, zp+246), (132, zp+252), (101, zp+252)]), D, 'nose of the gearbox with the pinion bearing', coat=blue)
    add('pitch_drive_nose_rib', 'steel_painted', B, lambda: K._ext(K._face(K._poly([(189.4, -7, zp+50), (226, -7, zp+50), (222, -7, zp+70), (156, -7, zp+215), (149.4, -7, zp+215), (149.4, -7, zp+200), (177.4, -7, zp+90)])), (0, 14, 0)), [t*R0(0, 0, 45*i) for t in D for i in range(8)], 'rib of the gearbox nose', coat=blue, held='cast on')
    add('pitch_drive_shaft_seal', 'rubber', B, lambda: K.rev([(101, zp+252), (128, zp+252), (126, zp+262), (108, zp+270), (101, zp+268)]), D, 'V-ring on the output shaft', held='sits tight on the shaft')
    add('pitch_drive_flange', 'steel_painted', B, lambda: K._one(K.rev([(101, zp), (212.1, zp), (212.1, za-50), (312, za-50), (312, za), (250, za), (250, zp+50), (101, zp+50)])-[cy(11, 80, za-65, 285*math.cos(a), 285*math.sin(a)) for a in [math.pi*i/12 for i in range(24)]]), D, 'flange of the gearbox: lies on the hub side of the plate, so that the drive lifts straight out; eccentric seat sets the play in the teeth', coat=blue, held='24 M20')
    add('pitch_drive_flange_bolt', 'zinc_flake', B, lambda: K.bolt(20, 90 if ring else 110), ring_bolts(285, 24, za-53.4, False, a0=0), 'M20, gearbox to '+('its carrier, 36 mm deep in its top plate: all are turned from the hub side, nothing has to be held on the blade side' if ring else 'web plate'))
    add('pitch_drive_flange_washer', 'zinc_flake', B, lambda: K.washer(20), ring_bolts(285, 24, za-50, False, a0=0), 'washer of the M20')
    if not ring: add('pitch_drive_flange_nut', 'zinc_flake', B, lambda: K.nut(20), ring_bolts(285, 24, zp, a0=0), 'self-locking nut on the blade side of the plate')
    if ring: carriers(add, D, za, XF, RB)
    J = [zp-268, zp-560, zp-806]                                                                    # joints between the stages
    add('pitch_gear_stage_1', 'steel_painted', B, lambda: bore(K.rev([(150, J[0]), (234, J[0]), (234, J[0]+26), (212, J[0]+26), (212, zp), (150, zp)]), 12.2, K.bolt_circle(223, 24, 0, 7.5), J[0]-90, J[0]+90), D, 'housing of the first planetary stage: ring gear inside', coat=blue)
    add('pitch_gear_stage_2', 'steel_painted', B, lambda: bore(bore(K.rev([(140, J[1]), (216, J[1]), (216, J[1]+24), (196, J[1]+24), (196, J[0]-26), (234, J[0]-26), (234, J[0]), (140, J[0])]), 12.2, K.bolt_circle(223, 24, 0, 7.5), J[0]-90, J[0]+90), 12.2, K.bolt_circle(206.5, 24, 0, 7.5), J[1]-90, J[1]+90), D, 'housing of the second planetary stage', coat=blue)
    add('pitch_gear_stage_3', 'steel_painted', B, lambda: bore(bore(K.rev([(120, J[2]), (200, J[2]), (200, J[2]+22), (176, J[2]+22), (176, J[1]-24), (216, J[1]-24), (216, J[1]), (120, J[1])]), 12.2, K.bolt_circle(206.5, 24, 0, 7.5), J[1]-90, J[1]+90), 12.2, K.bolt_circle(188, 20, 0, 9), J[2]-90, J[2]+90), D, 'housing of the third planetary stage', coat=blue)
    add('pitch_gear_motor_flange', 'steel_painted', B, lambda: bore(bore(K.rev([(60, zp-840), (205, zp-840), (205, zp-816), (200, zp-806), (60, zp-806)]), 12, K.bolt_circle(188, 20, 0, 9), zp-836.5), 16, K.bolt_circle(176, 12), zp-900., zp-819.5), D, 'adapter between gearbox and motor', coat=blue)
    add('pitch_gear_shaft', 'steel_machined', B, lambda: K.rev([(0, zp-900), (24, zp-900), (24, zp-560), (48, zp-556), (48, zp-270), (90, zp-266), (90, zp+100), (0, zp+100)]), D, 'sun shafts of the three stages', held='planets')
    for i, (r, zz, n, u, dn, l_) in enumerate(((223, J[0], 24, 26, 26, 72), (206.5, J[1], 24, 24, 24, 72), (188, J[2], 20, 22, 0, 52))):     # the third joint is screwed into the adapter: below it sits the brake
        add(f'pitch_gear_joint_bolt_{i+1}', 'zinc_flake', B, lambda l_=l_: K.bolt(12, l_), ring_bolts(r, n, zz+u), f'M12 of joint {i+1} between the stages')
        if dn: add(f'pitch_gear_joint_nut_{i+1}', 'zinc_flake', B, lambda: K.nut(12), ring_bolts(r, n, zz-dn, False), f'nut of joint {i+1}')
    add('pitch_gear_rib', 'steel_painted', B, lambda: cb(195, 210, -5, 5, J[1]+36, J[0]-38), [t*R0(0, 0, 30*i) for t in D for i in range(12)], 'cooling rib on the second stage', coat=blue, held='cast on')
    add('pitch_gear_plug', 'brass', B, lambda: K._one(K._hexc(24, 14)+cy(14, 3)), [t*Location((0, 0, zp-430))*R0(0, 0, a)*Location((196, 0, 0))*R0(0, 90, 0) for t in D for a in (45, 225)], 'oil plug', held='thread')
    add('pitch_gear_sight', 'glass', B, lambda: K.rev([(0, 0), (16, 0), (14, 10), (0, 11)]), [t*R0(0, 0, 155 if ring else 0)*Location((212, 0, zp-(140 if ring else 150)))*R0(0, 90, 0) for t in D], 'oil sight glass', held='brass ring')
    add('pitch_gear_sight_ring', 'brass', B, lambda: K._one(K._hexc(40, 9)-cy(16.1, 30, -4)), [t*R0(0, 0, 155 if ring else 0)*Location((212, 0, zp-(140 if ring else 150)))*R0(0, 90, 0) for t in D], 'ring of the sight glass', held='thread')
    add('pitch_gear_plate', 'aluminium', B, lambda: K.data_plate(120, 70), [t*R0(0, 0, 180)*Location((212, 0, zp-(120 if ring else 130)))*R0(0, 90, 0)*R0(0, 0, 90) for t in D], 'data plate of the gearbox', held='four rivets')
    add('pitch_gear_lug', 'steel_yellow', B, lambda: K.lifting_lug(42), [t*R0(0, 0, a)*Location((211.9, 0, zp-170))*R0(0, 90, 0) for t in D for a in (90, 270)], 'lifting lug', held='welded')
    zm = zp-840; mt = list(zip(D, (200, 160)))
    add('pitch_brake', 'steel_painted', B, lambda: bore(K.rev([(30, zm-100), (150, zm-100), (156, zm-92), (156, zm-70), (150, zm-64), (150, zm-20), (196, zm-20), (196, zm), (30, zm)]), 16.4, K.bolt_circle(176, 12), zm-60, zm+60), D, 'spring-set brake on the motor shaft', coat=blue)
    add('pitch_brake_lever', 'steel_yellow', B, lambda: K._one(K.pipe([(150.3, 0, zm-46), (185, 0, zm-46), (222, 0, zm-90)], 12, 30)+K.rev([(0, 0), (12, 2), (14, 14), (9, 28), (0, 30)]).moved(Location((218, 0, zm-88), (0, 135, 0)))), [t*R0(0, 0, a) for t, a in zip(D, (75, 68))], 'hand lever: opens the brake', held='pin in the brake')
    add('pitch_brake_bolt', 'zinc_flake', B, lambda: K.bolt(16, 40), [t*l*Location((0, 0, zm-20))*R0(180, 0, rng.uniform(0, 60)) for t in D for l in K.bolt_circle(176, 12)], 'M16, brake and motor to the gearbox')
    def body():
        n = 36; q = [(r*math.cos(2*math.pi*(i+f)/n), r*math.sin(2*math.pi*(i+f)/n)) for i in range(n) for r, f in ((132, -.3), (160, -.14), (160, .14), (132, .3))]; return bore(K._one(K.prism(q, 262, zm-370)-cy(104, 300, zm-390)), 10, K.bolt_circle(118, 8, 0, 22.5), zm-400, zm-351)
    add('pitch_motor_body', 'paint_dark', B, body, D, 'finned housing of the pitch motor')
    add('pitch_motor_winding', 'winding_epoxy', B, lambda: K.rev([(70, zm-360), (103.9, zm-360), (103.9, zm-110), (70, zm-110)]), D, 'stator winding', held='shrunk into the housing')
    add('pitch_motor_rotor', 'lamination', B, lambda: K.rev([(0, zm-480), (18, zm-480), (22, zm-372), (22, zm-350), (69, zm-350), (69, zm-120), (24, zm-120), (24, zm-60), (0, zm-60)]), D, 'rotor and shaft of the motor', held='ball bearings')
    add('pitch_motor_shield', 'paint_dark', B, lambda: bore(K.rev([(24, zm-392), (150, zm-392), (156, zm-388), (156, zm-370), (24, zm-370)]), 10.2, K.bolt_circle(118, 8, 0, 22.5), zm-430, zm-330), D, 'end shield', held='eight M10')
    add('pitch_motor_shield_top', 'paint_dark', B, lambda: K.rev([(26, zm-108), (158, zm-108), (158, zm-100), (26, zm-100)]), D, 'end shield at the brake', held='tie bolts')
    add('pitch_motor_cowl', 'paint_dark', B, lambda: K._one(K.rev([(18.4, zm-470), (120, zm-470), (150, zm-458), (156, zm-440), (156, zm-392), (152, zm-392), (152, zm-438), (147, zm-454), (118, zm-466), (18.4, zm-466)])-[cb(36+22*i, 46+22*i, -4, 4, zm-480, zm-460).moved(R0(0, 0, 30*j)) for i in range(4) for j in range(12)]), D, 'fan cowl with slots', held='four screws')
    add('pitch_motor_bolt', 'zinc_flake', B, lambda: K.bolt(10, 40, 'socket'), ring_bolts(118, 8, zm-392, False), 'M10 of the end shield')
    add('pitch_encoder_motor', 'aluminium', B, lambda: K.rev([(0, zm-540), (24, zm-540), (29, zm-535), (29, zm-478), (34, zm-476), (34, zm-470.1), (18.1, zm-470.1), (18.1, zm-480.3), (0, zm-480.3)]), D, 'encoder on the motor shaft', held='three screws')
    add('pitch_motor_box', 'paint_dark', B, lambda: K.junction_box(170, 130, 84), [t*R0(0, 0, a)*Location((160, 0, zm-215))*R0(0, 90, 0) for t, a in mt], 'terminal box of the motor', held='four screws')
    add('pitch_motor_gland', 'brass', B, lambda: K.gland(24), [t*R0(0, 0, a)*Location((192, y, zm-300))*R0(180, 0, 0) for t, a in mt for y in (-35, 35)], 'gland of motor and brake cable', held='thread')
    add('pitch_motor_plate', 'stainless', B, lambda: K.data_plate(90, 50), [t*R0(0, 0, a+90)*Location((160, 0, zm-240))*R0(0, 90, 0) for t, a in mt], 'data plate of the motor', held='rivets')
    # ================================================================ lubrication of the teeth, encoder, limit switches, lock pins: posts on the web plate
    def spur(z, m, b, h0, bore=10):
        r = z*m/2; q = []
        for i in range(z):
            for R, w in ((r-1.2*m, .85*m), (r, .6*m), (r+.75*m, .24*m), (r+.75*m, -.24*m), (r, -.6*m), (r-1.2*m, -.85*m)): a = 2*math.pi*(i+.5)/z; t = w/R; q.append((R*math.cos(a-t), R*math.sin(a-t)))
        return K._one(K.prism(q, b, h0)-cy(bore, 3*b, h0-b))
    post = lambda h, a, w, n, d=0, b=0: C(bore(cb(-a/2, a/2, -a/2, a/2, 0, n), d, four(b)) if d else cb(-a/2, a/2, -a/2, a/2, 0, n), K.box(h, w, w, 5).moved(Location((0, 0, n))*R0(0, -90, 0)))
    add('pitch_lube_pinion', 'plastic_black', B, lambda: spur(8, 25, 170, -295), [mesh(l, 8) for l in ls], 'open-pored lubricating pinion: paints grease on the teeth', held='its hollow axle')
    add('pitch_lube_axle', 'stainless', B, lambda: K.rev([(0, -380), (9.9, -380), (9.9, -115), (0, -115)]), ls, 'hollow axle, feeds the grease', held='arm')
    add('pitch_lube_arm', 'galvanised', B, lambda: K._one(K.prism(K._rnd(0, 0, 40, -90, 90, 8)+[(-230, 40), (-230, -40)], 16, -330)-cy(10, 60, -350)), ls, 'arm of the lubricating pinion', held='bolted on the post')
    lp = [l*Location((-190, 0, zp)) for l in ls]
    add('pitch_lube_post', 'galvanised', B, lambda: post(516, 120, 80, 14, 12, 49), lp, 'post on the web plate', held='four M12')
    add('pitch_lube_post_bolt', 'zinc_flake', B, lambda: K.bolt(12, 40), [l*Location((x, y, 14)) for l in lp for x in (-49, 49) for y in (-49, 49)], 'M12 of the post')
    pl = [l*Location((-420, 0, zp)) for l in ls]
    add('pitch_lube_pump', 'steel_painted', B, lambda: C(cb(-90, 90, -90, 90, 0, 16), K._hexc(120, 90, 16), K.rev([(0, 106), (90, 106), (90, 118), (0, 118)]), K.rev([(0, 340), (92, 340), (92, 356), (40, 372), (0, 372)])), pl, 'grease pump with its hopper lid', coat=(.62, .06, .03), held='four M10')
    add('pitch_lube_motor', 'paint_dark', B, lambda: K.rev([(0, 0), (44, 0), (44, 100), (38, 108), (38, 150), (0, 150)]).moved(Location((0, -60, 61), (90, 0, 0))), pl, 'motor of the grease pump', held='flange')
    add('pitch_lube_tank', 'silicone', B, lambda: tb(88, 83, 222, 118), pl, 'clear hopper of the pump', held='between base and lid')
    add('pitch_lube_tank_grease', 'grease', B, lambda: K.rev([(0, 118), (82.9, 118), (82.9, 230), (40, 236), (0, 224)]), pl, 'grease in the hopper', held='lies in the hopper')
    add('pitch_lube_hose', 'hose_black', B, lambda: K.hose([(-350, 0, zp+61), (-290, 30, zp+80), (-120, 90, zp+260), (0, 30, -470), (0, 0, -380)], 14), ls, 'hose from the pump to the axle', held='screwed ends')
    add('pitch_encoder_pinion', 'plastic_grey', B, lambda: spur(8, 25, 40, -230, 6), [mesh(l, 8) for l in el], 'small pinion of the blade encoder, runs in the ring', held='encoder shaft')
    add('pitch_encoder', 'aluminium', B, lambda: K.rev([(0, -330), (29, -330), (29, -262.1), (26, -258), (10, -258), (10, -250), (5.9, -250), (5.9, -185), (0, -185)]), el, 'encoder that reads the blade angle', held='spring arm')
    add('pitch_encoder_arm', 'stainless', B, lambda: K._one(K.prism(K._rnd(0, 0, 44, -90, 90, 8)+[(-200, 30), (-200, -30)], 6, -262)-cy(26.5, 40, -280)-cb(-140, -60, -8, 8, -290, -240)), el, 'spring arm presses the pinion into the teeth', held='two M8')
    add('pitch_encoder_post', 'galvanised', B, lambda: post(586, 100, 60, 12, 10, 41), [l*Location((-172, 0, zp)) for l in el], 'post of the encoder', held='four M10')
    add('pitch_encoder_post_bolt', 'zinc_flake', B, lambda: K.bolt(10, 36), [l*Location((-172+x, y, zp+12)) for l in el for x in (-41, 41) for y in (-41, 41)], 'M10 of the post')
    sl = [ba(a, 2270) for a in (318, 322, 326)]
    add('pitch_limit_switch', 'paint_dark', B, lambda: C(K.junction_box(50, 90, 40).moved(Location((-20, 0, -395))*R0(0, 90, 0)), cy(9, 24).moved(Location((20, 0, -395))*R0(0, 90, 0)), cb(44, 50, -8, 8, -404, -340), cy(14, 10).moved(Location((55, 18.1, -340))*R0(90, 0, 0))), sl, 'limit switch with roller lever', held='two screws on the bar')
    add('pitch_limit_bar', 'galvanised', B, lambda: sect(2225, 2250, 296, 330, -430, -350, 4), what='bar for the three limit switches', held='two posts')
    add('pitch_limit_post', 'galvanised', B, lambda: post(418, 100, 50, 12), [ba(a, 2237, zp) for a in (315.5, 328.5)], 'post of the limit switches', held='four M10')
    add('pitch_limit_cam', 'steel_yellow', B, lambda: bore(sect(2300, 2470, 0, 4, -332, -320, 2), 10, [ba(q, 2440) for q in (1, 3)]), cam, 'cam on the moving ring: works the switch at the end of the travel', held='two M10 in the ring')
    add('pitch_limit_cam_bolt', 'zinc_flake', B, lambda: K.bolt(10, 30), [c*ba(q, 2440, -332)*R0(180, 0, 0) for c in cam for q in (1, 3)], 'M10 of the cam')
    hx = lambda s: s.moved(Location((0, 0, -240))*R0(0, 90, 0))       # turned part along x at the height of the teeth
    add('pitch_lock_body', 'steel_yellow', B, lambda: K._one(cb(2040, 2300, -75, 75, -320, -160)-hx(cy(31, 400, 2000))), kl, 'housing of the blade lock pin', held='six M20 on its column', coat=(.8, .5, .02))
    add('pitch_lock_pin', 'steel_ground', B, lambda: hx(K.rev([(0, 1960), (22, 1960), (30.9, 1968), (30.9, 2300), (18, 2318), (0, 2318)])), kl, 'lock pin, drawn back: runs into the gap between two teeth', held='housing and spring catch')
    add('pitch_lock_handle', 'steel_yellow', B, lambda: C(hx(cy(40, 20, 1940)), K.pipe([(1950, 0, -200.3), (1950, 0, -110), (1950, 150, -110)], 18, 30)), kl, 'handle of the lock pin', held='screwed into the pin')
    add('pitch_lock_column', 'steel_painted', B, lambda: C(bore(cb(2010, 2330, -105, 105, zp, zp+20), 20, [Location((x, y, 0)) for x in (2030, 2310) for y in (-78, 0, 78)], -2000., 2000.), K.box(500, 160, 220, 10).moved(Location((2170, 0, zp+20))*R0(0, -90, 0)), cb(2030, 2310, -90, 90, zp+520, zp+540)), kl, 'column of the blade lock on the web plate', held='eight M20')
    add('pitch_lock_bolt', 'zinc_flake', B, lambda: K.bolt(20, 60), [l*Location((x, y, zp+20)) for l in kl for x in (2030, 2310) for y in (-78, 0, 78)], 'M20 of the column')
    # ================================================================ lightning: from the blade's lug over a sliding shoe to the casting
    add('lightning_lug', 'copper', B, lambda: K._one(cb(-17, 17, 2340, 2345.9, 2, 61.5)-rod_((0, 2300, 45), (0, 2400, 45), 8.5)), what='lug of the strap, lies against the lug of the blade', held='M16')
    add('lightning_lug_bolt', 'stainless', B, lambda: K.bolt(16, 34), [Location((0, 2340, 45))*R0(90, 0, 0)], 'M16 through both lugs', held='nut')
    add('lightning_lug_washer', 'stainless', B, lambda: K.washer(16), [Location((0, 2354.1, 45))*R0(-90, 0, 0)], 'washer on the blade side')
    add('lightning_lug_nut', 'stainless', B, lambda: K.nut(16), [Location((0, 2356.9, 45))*R0(-90, 0, 0)], 'nut of the lug bolt', held='thread')
    add('lightning_strap', 'copper', B, lambda: K._ext(K._face(K._poly([(-17, 2345.9, 1.9), (-17, 2340, 1.9), (-17, 2314, -100), (-17, 2300, -330), (-17, 2334, -371), (-17, 2411.9, -371), (-17, 2411.9, -366), (-17, 2337, -366), (-17, 2306, -328), (-17, 2320, -100)])), (34, 0, 0)), what='woven copper strap from blade to shoe', held='two lugs')
    add('lightning_shoe', 'bronze', B, lambda: sect(2412, 2458, 88.2, 91.8, -400, -366, 1), what='sliding shoe on the contact rail, pressed on by springs', held='bracket on the moving ring')
    add('lightning_shoe_bracket', 'stainless', B, lambda: K._ext(K._face(K._poly([(-110, 2404, -320), (-110, 2404, -326), (-86, 2404, -326), (-86, 2404, -388), (-80, 2404, -388), (-80, 2404, -326), (80, 2404, -326), (80, 2404, -388), (86, 2404, -388), (86, 2404, -326), (110, 2404, -326), (110, 2404, -320)])), (0, 68, 0)), what='bracket of the shoe', held='two M12 in the moving ring')
    add('lightning_shoe_spring', 'stainless', B, lambda: K.spring(20, 40, 3, 3), [Location((x, 2436, -366)) for x in (-48, 48)], 'spring of the shoe', held='between bracket and shoe')
    add('lightning_rail', 'copper', B, lambda: sect(2415, 2455, -8, 98, -412, -400, 2), what='contact rail: the shoe runs on it while the blade turns', held='insulated posts')
    lpa = (-5, 20, 45, 70, 95)
    add('lightning_post', 'galvanised', B, lambda: C(cb(-30, 30, -30, 30, 0, 10), cy(16, 390, 10)), [ba(a, 2435, zp) for a in lpa], 'post of the contact rail', held='four M8')
    add('lightning_insulator', 'porcelain', B, lambda: K.rev([(0, 400), (26, 400), (26, 412), (19, 418), (26, 424), (19, 430), (26, 436), (26, 448), (0, 448)]), [ba(a, 2435, zp) for a in lpa], 'insulator under the contact rail', held='M12 on both sides')
    add('lightning_cable', 'cable_black', B, lambda: K.cable([pol(-7, 2435, -424), pol(-9, 2435, -500), pol(-10, 2440, zp+60), pol(-10, 2590, zp+36), pol(-10, 2690, zp+90), pol(-10, 2833, zp+90)], 22), what='lightning cable to the casting', held='clamps and two lugs')
    add('lightning_pad', 'cast_iron_painted', B, lambda: K._one(cb(2842, 3040, -60, 60, zp+30, zp+150) & Solid.make_sphere(RIN-CAST['ecc'], Plane(origin=(0, 0, -P.hub_r)), -90, 90).moved(R0(0, 0, 10))-[cy(6, 42, -41).moved(Location((2834, 0, z))*R0(0, -90, 0)) for z in (zp+54, zp+126)]), [R0(0, 0, -10)], 'pad of the lightning cable on the casting', held='cast with the hub')
    add('lightning_pad_lug', 'copper', B, lambda: C(K._one(cb(2776, 2834, -17, 17, zp+73, zp+107)-rod_((2700, 0, zp+90), (2834, 0, zp+90), 11.05)), K._one(cb(2834, 2841.9, -24, 24, zp+40, zp+140)-[rod_((2800, 0, z), (2900, 0, z), 6.1) for z in (zp+54, zp+126)])), [R0(0, 0, -10)], 'lug on the pad', held='two M12')
    add('lightning_pad_bolt', 'stainless', B, lambda: K.bolt(12, 40), [R0(0, 0, -10)*Location((2834, 0, z))*R0(0, -90, 0) for z in (zp+54, zp+126)], 'M12 of the lug')
    # ================================================================ cabinets between the blades, seen from the middle of the hub
    cab = [(-300, 1000, 'axis'), (-1230, 640, 'battery'), (640, 700, 'field')]; CL = {n: [ra(60+120*i, x, 2000) for i in range(3)] for x, w, n in cab}
    job = {'axis': 'pitch controller and inverter of one blade: when the safety chain opens or the grid is lost, it turns its blade to feather by itself, from its own batteries', 'battery': 'batteries that bring the blade home without the grid', 'field': 'terminals, fuses and heater of one blade'}
    for x, w, n in cab:
        A = CL[n]; h = 2 if w > 800 else 1; dw = (w-20)/h; rt = 'rotor'; dx = [dw*(i-(h-1)/2) for i in range(h)]; dn = R0(180, 0, 0)
        add(f'pitch_{n}_cabinet', 'cabinet', rt, lambda w=w: K._one(cb(-w/2, w/2, -300, 300, 30, 880)-cb(-w/2+3, w/2-3, -297, 297, 20, 877)), A, job[n], held='rubber mounts')
        add(f'pitch_{n}_door', 'cabinet', rt, lambda dw=dw: K.door(dw-4, 588), [l*Location((q, 0, 30))*dn for l in A for q in dx], 'cabinet door, looks at the shaft axis', held='hinges and latch')
        add(f'pitch_{n}_latch', 'plastic_black', rt, lambda: K.latch(), [l*Location((q+(-1 if i else 1)*(dw/2-46), 0, 5))*dn for l in A for i, q in enumerate(dx)], 'swing handle', held='door')
        add(f'pitch_{n}_hinge', 'zinc_flake', rt, lambda: K.hinge(80), [l*Location((q+(1 if i else -1)*(dw/2-26), y, 5))*dn for l in A for i, q in enumerate(dx) for y in (-200, 200)], 'door hinge', held='screws')
        add(f'pitch_{n}_louvre', 'steel_painted', rt, lambda dw=dw: K.louvre(dw*.5, 130, 6), [l*Location((q, -190, 5))*dn for l in A for q in dx], 'louvre with filter mat', held='clips')
        add(f'pitch_{n}_sign', 'label_yellow', rt, lambda: K.prism([(-45, -39), (45, -39), (0, 39)], .8), [l*Location((q+rng.uniform(-30, 30), 120, 5))*R0(180, 0, rng.uniform(-3, 3)) for l in A for q in dx], 'voltage warning', held='glued')
        add(f'pitch_{n}_label', 'label', rt, lambda: K.data_plate(120, 60), [l*Location((q, 215, 5))*dn for l in A for q in dx], 'name plate with the circuit number', held='rivets')
        add(f'pitch_{n}_eye', 'zinc_flake', rt, lambda: K.eyebolt(12), [l*Location((sx*(w/2-30), sy*270, 880)) for l in A for sx in (1, -1) for sy in (1, -1)], 'lifting eye', held='M12')
        add(f'pitch_{n}_mount', 'rubber', rt, lambda: K.rev([(0, 0), (30, 0), (24, 16), (24, 24), (30, 40), (0, 40)]), [l*Location((sx*(w/2-90), sy*225, 880)) for l in A for sx in (1, -1) for sy in (1, -1)], 'rubber mount', held='M12 on both sides')
        gn = 8 if w > 800 else 5; nd = int((w-120)/45)
        add(f'pitch_{n}_gland_plate', 'aluminium', rt, lambda w=w: K.plate(w-120, 130, 4, 6), [l*Location((0, s*300, 620))*R0(-90*s, 0, 0) for l in A for s in (1, -1)], 'gland plate', held='ten M6')
        add(f'pitch_{n}_gland', 'plastic_black', rt, lambda: K.gland(22), [l*Location(((j-(gn-1)/2)*(w-220)/gn, s*304, 620))*R0(-90*s, 0, 0) for l in A for s in (1, -1) for j in range(gn)], 'cable gland', held='thread')
        add(f'pitch_{n}_inside', 'zinc_flake', rt, lambda w=w: K._one(cb(-w/2+30, w/2-30, -280, 280, 850, 853)+[cy(6, 24.5, 852.5, x*(w/2-55), y*255) for x in (1, -1) for y in (1, -1)]), A, 'mounting plate', held='four studs')
        add(f'pitch_{n}_device', 'plastic_grey', rt, lambda: C(cb(-20, 20, -40, 40, 0, 60), cb(-20, 20, -24, 24, 60, 74), cb(-7, 7, -5, 9, 74, 82)), [l*Location(((j-(nd-1)/2)*45, yy, 843))*dn for l in A for yy in (-190, -60) for j in range(nd)], 'breaker or terminal on the rail', held='35 mm rail')
        add(f'pitch_{n}_rail', 'zinc_flake', rt, lambda w=w: cb(-w/2+40, w/2-40, -17, 17, 843, 850), [l*Location((0, yy, 0)) for l in A for yy in (-190, -60)], '35 mm rail', held='screws')
    add('pitch_battery_block', 'paint_dark', 'rotor', lambda: C(cb(-60, 60, -80, 80, 0, 170), cy(8, 14, 170, -35, 60), cy(8, 14, 170, 35, 60)), [l*Location(((i-1.5)*135, 160, 850))*R0(180, 0, 0) for l in CL['battery'] for i in range(4)], 'battery block', fill=.31, held='strap')
    add('pitch_inverter', 'aluminium', 'rotor', lambda: K._one(cb(-150, 150, -110, 110, 0, 260)-[cb(-148+18.5*i, -139+18.5*i, -120, 120, 200, 270) for i in range(17)]), [l*Location((q, 160, 850))*R0(180, 0, 0) for l in CL['axis'] for q in (-280, 60)], 'inverter of a pitch motor with its heat sink', held='four M8')
    # backs, sides and ends of the cabinets: the cut hub shows them first
    for x, w, n in cab:
        A = CL[n]; L_ = w-190; nx = 6 if w > 800 else 4; ed = [(-L_/2+16+(L_-32)*i/(nx-1), y) for i in range(nx) for y in (-179, 179)]+[(q*(L_/2-16), y) for q in (1, -1) for y in (-90, 0, 90)]
        add(f'pitch_{n}_back', 'galvanised', rt, lambda L_=L_: K.plate(L_, 390, 3, 10), [l*Location((0, 0, 880)) for l in A], 'service panel in the back of the cabinet', held='screws')
        add(f'pitch_{n}_back_screw', 'stainless', rt, lambda: K.bolt(6, 16, 'button'), [l*Location((px, py, 883)) for l in A for px, py in ed], 'M6 of the service panel', held='cage nut')
        add(f'pitch_{n}_back_rib', 'galvanised', rt, lambda: K._prof([(-26, 0), (-26, 2), (-14, 2), (-11, 24), (11, 24), (14, 2), (26, 2), (26, 0), (12.4, 0), (9.4, 22), (-9.4, 22), (-12.4, 0)], 340).moved(R0(0, 0, 90)*Location((-170, 0, 0))), [l*Location((q*w, 0, 883)) for l in A for q in ((-.17, .17) if w < 800 else (-.27, 0, .27))], 'pressed rib that stiffens the panel', held='spot welds')
        add(f'pitch_{n}_back_plate', 'label', rt, lambda: K.data_plate(150, 90), [l*Location((w*(.085 if w > 800 else 0), 60, 883)) for l in A], 'terminal plan behind a foil', held='rivets')
        add(f'pitch_{n}_back_mark', 'label_yellow', rt, lambda: K.prism([(-32, -28), (32, -28), (0, 28)], .8), [l*Location((w*(.1 if w > 800 else .02), -70, 883))*R0(0, 0, rng.uniform(-3, 3)) for l in A], 'voltage warning', held='glued')
        add(f'pitch_{n}_grip', 'plastic_black', rt, lambda: K.handle(150), [l*Location((q*w, s*300, 330))*R0(-90*s, 0, 0) for l in A for s in (1, -1) for q in ((-.25, .25) if w < 800 else (-.32, .32))], 'grip to lift the cabinet by', held='two M8')
        add(f'pitch_{n}_side_vent', 'steel_painted', rt, lambda w=w: K.louvre(w*.3, 110, 5), [l*Location((0, s*300, 190))*R0(-90*s, 0, 0) for l in A for s in (1, -1)], 'louvre in the side of the cabinet', held='clips')
        add(f'pitch_{n}_seam', 'cabinet', rt, lambda w=w: C(*[cb(-w/2+6, w/2-6, s*300-(0 if s > 0 else 3), s*300+(3 if s > 0 else 0), 772, 790) for s in (1, -1)]), A, 'folded seam round the cabinet', held='folded')
    ends = [ra(60+120*i, -1230-320, 2000)*Location((0, 0, 0))*R0(0, -90, 0) for i in range(3)]+[ra(60+120*i, 640+350, 2000)*R0(0, 90, 0) for i in range(3)]
    zc_ = lambda l, up, y: l*Location((up if ends.index(l) < 3 else -up, y, 0))
    add('pitch_end_vent', 'plastic_grey', rt, lambda: K.louvre(250, 250, 9), [zc_(l, 330, -90) for l in ends], 'outlet of the cabinet fan with its filter', held='clips')
    add('pitch_end_heater_label', 'label', rt, lambda: K.data_plate(110, 60), [zc_(l, 540, -90) for l in ends], 'plate of the cabinet heater', held='rivets')
    add('pitch_end_box', 'plastic_grey', rt, lambda: K.junction_box(130, 180, 70), [zc_(l, 330, 170) for l in ends], 'box for the service socket on the end of the cabinets', held='four M6')
    add('pitch_end_gland', 'brass', rt, lambda: K.gland(14), [zc_(l, 330, 170)*Location((sx*65, 0, 35))*R0(0, 90*sx, 0) for l in ends for sx in (1, -1)], 'gland of the socket box', held='thread')
    # frame that carries the cabinets: two channels along the shaft, struts down to pads on the casting
    add('hub_cabinet_rail', 'galvanised', 'rotor', lambda: K.channel(2700, 100, 50, 6).moved(Location((-1650, 0, 0))*R0(90, 0, 0)), [ra(60+120*i, 0, 2920, y) for i in range(3) for y in (-225, 225)], 'channel under the cabinets', held='bolted to the struts')
    Ri = RIN
    for i, (x, y) in enumerate([(x, y) for x in (-1450, -300, 900) for y in (-225, 225)]):
        p = Vector(x, y, 2970); q = Vector(x, 1.9*y, math.sqrt(Ri**2-(x+CAST['ecc'])**2-(1.9*y)**2)); u = (q-p).normalized()
        add(f'hub_cabinet_strut_{i+1}', 'galvanised', 'rotor', lambda p=p, q=q, u=u: K._one(rod_(p, q, 30)-rod_(q*(1-20/q.length), q*(1+200/q.length), 200)), [R0(60+120*j, 0, 0) for j in range(3)], 'strut from the casting to the cabinet frame', held='foot plate and clamp')
        add(f'hub_strut_foot_{i+1}', 'steel_painted', 'rotor', lambda q=q: C(bore(K.plate(170, 170, 20, 20), 16, four(62)), *[K.bolt(16, 40).moved(Location((sx*62, sy*62, 20))) for sx in (1, -1) for sy in (1, -1)]).moved(Plane(origin=q, z_dir=q*-1).location), [R0(60+120*j, 0, 0) for j in range(3)], 'foot of the strut on a machined pad', held='four M16'); cast.append((cy(8, 26, -20.5), [R0(60+120*j, 0, 0)*Plane(origin=q, z_dir=q*-1).location*l for j in range(3) for l in four(62)]))
    add('hub_cabinet_cross', 'galvanised', 'rotor', lambda: K.angle(560, 60, 6).moved(Location((0, -280, 0))*R0(0, 0, 90)), [ra(60+120*i, x, 2970.2) for i in range(3) for x in (-1560, -880, -380, 280, 1010)], 'cross angle of the cabinet frame', held='M12')
    # ================================================================ central harness: plugs of the slip ring, star, branches to the cabinets
    pa = [30+60*i for i in range(6)]
    add('hub_slipring_plug', 'plastic_black', 'rotor', lambda: C(K._one(K.rev([(0, 4), (32.2, 4), (32.2, -9), (38, -9), (38, 30), (34, 34), (34, 90), (0, 90)])), K._one(K._hexc(66, 24, 90)-cy(24.1, 90, 90))).moved(R0(0, -90, 0)), [ra(a, 4630, 110) for a in pa], 'plug on the socket of the slip ring', held='bayonet ring')
    RB = 1785.7+K.clip_height(48)                              # on the cross bar of the rail; the middle of the hub stays free for a load on the way to the bore
    def trunk(i):
        y, z = -110*math.sin(math.radians(pa[i])), 110*math.cos(math.radians(pa[i])); s = -1 if i % 2 else 1; f = lambda x, r, w: tuple(ra(60+120*(i//2), x, r, w).position); xc = 900-90*(i % 2)
        return [(4530, y, z), (2000, y, z), f(2000, 600, 75*s), f(2000, 1250, 260*s), f(1650, RB, 260*s), f(1250, RB, 260*s), f(xc, 2760, 440*s), f(-120+49*s, 2760, 440*s), f(-300+48.75*s, 2660, 430*s), f(-300+48.75*s, 2620, 400*s), f(-300+48.75*s, 2620, 338*s)]
    for i in range(6): add(f'hub_trunk_cable_{i+1}', ('cable_black', 'cable_grey')[i % 2], 'rotor', lambda i=i: K.cable(trunk(i), 48), None, 'main cable from the slip ring to a pitch cabinet', held='clamps')
    add('hub_trunk_bar', 'steel_painted', 'rotor', lambda: cb(1420, 1480, -355, 355, 1775.6, 1785.6), [R0(60+120*j, 0, 0) for j in range(3)], 'cross bar on the rail: carries two main cables past it', held='welded on the rail')
    add('hub_trunk_bar_clamp', 'plastic_black', 'rotor', lambda: K.saddle(48, 1), [ra(60+120*j, 1450, RB, 260*q) for j in range(3) for q in (1, -1)], 'clamp of a main cable on the cross bar', held='two M8')
    # safety chain: a pair of wires of its own to every pitch cabinet, from two slip rings of its own; places agreed with crew/bearing.py
    RS = 1785.7+K.clip_height(14)
    def safe(i):
        a = math.radians(120*i); c = lambda x, r: (x, -r*math.sin(a), r*math.cos(a)); f = lambda x, r, w: tuple(ra(60+120*i, x, r, w).position)
        e = lambda x, r, b: (x, -r*math.sin(a+math.radians(b)), r*math.cos(a+math.radians(b))); return [c(4623, 70), c(4560, 70), c(4440, 86), c(3520, 86), e(3465, 80, 15), e(3410, 77, 30), e(1967, 77, 30), f(1967, 600, 75), f(1967, 1250, 300), f(1650, RS, 328), f(1200, RS, 328), f(940, 2480, 400), f(155, 2480, 400), f(155, 2480, 302)]
    for i in range(3): add(f'hub_safety_cable_{i+1}', 'cable_yellow', 'rotor', lambda i=i: K.cable(safe(i), 14), None, 'cable of the safety chain to one pitch cabinet: when this loop opens, the cabinet turns its blade to feather by itself', held='plug, clamps and gland')
    add('hub_safety_plug', 'plastic_black', 'rotor', lambda: K.rev([(9.95, 0), (15, 0), (15, 30), (11, 38), (7.02, 38), (7.02, 12), (9.95, 12)]).moved(R0(0, -90, 0)), [ra(120*i, 4636, 70) for i in range(3)], 'plug of the safety chain on the slip ring', held='bayonet ring')
    add('hub_safety_gland', 'brass', 'rotor', lambda: K.gland(14), [ra(60+120*i, 155, 2480, 300)*R0(-90, 0, 0) for i in range(3)], 'gland of the safety cable in the side of the pitch cabinet', held='thread')
    add('hub_safety_clamp', 'plastic_black', 'rotor', lambda: K.saddle(14, 1), [ra(60+120*i, 1450, RS, 328) for i in range(3)], 'clamp of the safety cable on the cross bar', held='two M6')
    CX = (650, 245, 40)                                       # clamps on the straight run past the cabinets
    # numbered sleeves and ties along the straight runs of the main cables
    def runs(i, lo, step):
        o = []; q = [Vector(*p) for p in trunk(i)]
        for p0, p1 in zip(q[:7], q[1:8]):
            L_ = (p1-p0).length
            if L_ > 700 and p0.X < 3400: o += [Plane(origin=p0+(p1-p0)*((lo+step*k)/L_), z_dir=p1-p0).location for k in range(int((L_-lo-300)//step)+1)]
        return o
    add('hub_trunk_sleeve', 'label_yellow', 'rotor', lambda: tb(25.4, 24.05, 46), [l for i in range(6) for l in runs(i, 330, 1400)], 'number sleeve on a main cable', held='shrunk on')
    add('hub_trunk_tie', 'plastic_black', 'rotor', lambda: K._one(tb(26.6, 24.05, 9)+cb(24.6, 34, -6, 6, 0, 9)), [l*R0(0, 0, rng.uniform(0, 360)) for i in range(6) for l in runs(i, 400, 240) if min(abs((R0(-60-120*(i//2), 0, 0)*l).position.X-c) for c in CX) > 40], 'tie with a tag on a main cable', held='tooth lock')
    # star in the frame of the shaft: x along it. A middle on three arms, between the blades. Whenever a blade is level one arm stands in the way of people: any one of them swings aside by 46 degrees, the other two hold the middle
    zw = P.hub_r-(P.shaft_flange_t-200)-BACK; HI, tw_ = 172., 46.; hinge = lambda t: Location((0, 0, HI))*R0(t, 0, 0)
    def star():
        s = rod_((3570, 0, 0), (3600, 0, 0), 145)
        for i in range(3):
            m = R0(60+120*i, 0, 0)
            for q in (cb(3480, 3571, -10, 10, 60, 144), rod_((3480, 0, HI), (3500, 0, HI), 41)+cb(3480, 3500, -30, 30, 100, HI), rod_((3580, 0, HI), (3600, 0, HI), 30)+cb(3580, 3600, -30, 30, 100, HI)): s = s+q.moved(m)
            s = s-rod_((3400, 0, HI), (3700, 0, HI), 10.1).moved(m)-rod_((3500, 0, HI), (3521, 0, HI), 45).moved(m)
            for t in (0, tw_, -tw_): s = s-rod_((3470, 0, 32), (3510, 0, 32), 5.2).moved(m*hinge(t))
        s = s-rod_((3400, 0, 0), (3700, 0, 0), 40)-[rod_((3500, 0, 0), (3700, 0, 0), 5).moved(R0(60*i, 0, 0)*Location((0, 0, 60))) for i in range(6)]
        for a in pa: s = s-(rod_((3560, 0, 110), (3610, 0, 110), 25)+cb(3560, 3610, -25, 25, 110, 200)).moved(R0(a, 0, 0))-rod_((3560, -30, 110), (3610, -30, 110), 3).moved(R0(a, 0, 0))-rod_((3560, 30, 110), (3610, 30, 110), 3).moved(R0(a, 0, 0))
        for a in (0, 120, 240): s = s-(rod_((3560, 0, 86), (3610, 0, 86), 7.6)+cb(3560, 3610, -7.6, 7.6, 86, 200)).moved(R0(a, 0, 0))        # the cables of the safety chain are laid in too
        return K._one(s)
    three_ = [R0(60+120*i, 0, 0) for i in range(3)]; bs_ = [(y, z) for y in (-35, 35) for z in (1240,)]
    add('hub_cable_star', 'steel_painted', 'rotor', star, None, 'middle of the star: holds the main cables and carries the tube that drives the slip ring; two of its three arms are enough for that', held='three arms')
    def arm_():
        s = rod_((3500.1, 0, HI), (3579.9, 0, HI), 21)
        for q in (cb(3500.1, 3579.9, -10, 10, HI, 1174), rod_((3500.1, 0, HI), (3520, 0, HI), 40), cb(3549, 3574.3, -60, 60, 1150, 1290)): s = s+q
        return K._one(s-rod_((3540, 0, 1262), (3580, 0, 1262), 8.2)-rod_((3400, 0, HI), (3700, 0, HI), 10.1)-rod_((3490, 0, HI+32), (3530, 0, HI+32), 5.2)-[rod_((3540, y, z), (3580, y, z), 10.2) for y, z in bs_])
    add('hub_star_arm', 'steel_yellow', 'rotor', arm_, three_, 'arm of the star, swings aside by 46 degrees to either hand when a blade is level and people or loads have to pass; only one at a time, with the rotor locked', held='hinge pin in the middle, spring pin and two M20 at the fork')
    add('hub_star_hinge', 'stainless', 'rotor', lambda: K._one(rod_((3474, 0, HI), (3604, 0, HI), 10)+rod_((3474, 0, HI), (3479.9, 0, HI), 15)), three_, 'hinge pin of an arm of the star', held='head and spring ring')
    add('hub_star_pin', 'stainless', 'rotor', lambda: K._one(rod_((3468, 0, HI+32), (3519, 0, HI+32), 5)+rod_((3462, 0, HI+32), (3479.9, 0, HI+32), 9)), three_, 'locking pin: holds the arm straight, or swung to one of two sides', held='spring ball')
    add('hub_star_screw', 'zinc_flake', 'rotor', lambda: K.bolt(20, 45), [m*Location((3549, y, z))*R0(0, -90, 0) for m in three_ for y, z in bs_], 'M20 that ties an arm to its fork', held='thread in the fork')
    add('hub_star_flag', 'paint_red', 'rotor', lambda: K._one(cb(3574.4, 3574.95, -55, 55, 1195, 1285)-[rod_((3570, y, z), (3580, y, z), 11) for y, z in bs_+[(0, 1262)]]), three_, 'red field on the fork: seen from the door it says that the arm is not in place and the rotor must not turn', held='paint')
    sf_ = [(y, z) for y in (-205, 205) for z in (1380, 1428)]; sb = [ra(60+120*i, 3660, z, y)*R0(0, -90, 0) for i in range(3) for y, z in sf_]; cast.append((cy(8, 62, -61), sb))
    def fork():
        s = cb(3575, 3600, -230, 230, 1180, 1300)
        for q in [cb(3580, 3662, q-10, q+10, 1180, 1450) for q in (-165, 165)]+[cb(3660, 3680, min(q*130, q*230), max(q*130, q*230), 1358, 1450) for q in (1, -1)]: s = s+q
        return K._one(s-[rod_((3650, y, z), (3690, y, z), 8.4) for y, z in sf_]-[rod_((3570, y, z), (3610, y, z), 10) for y, z in bs_]-rod_((3570, 0, 1262), (3610, 0, 1262), 8.2))
    # home and pinned, or the rotor stays locked: the spring pin goes through arm and fork and only its far end closes the switch
    add('hub_star_home_pin', 'stainless', 'rotor', lambda: K._one(rod_((3496, 0, 1262), (3604, 0, 1262), 8)+rod_((3490, 0, 1262), (3500, 0, 1262), 15)), three_, 'spring pin that keeps an arm home without power; its end reaches through the fork and presses the switch', held='spring in its sleeve')
    add('hub_star_pin_sleeve', 'steel_painted', 'rotor', lambda: rod_((3512, 0, 1262), (3548.9, 0, 1262), 15)-rod_((3500, 0, 1262), (3560, 0, 1262), 8.1), three_, 'sleeve with the spring of the pin', held='welded to the arm')
    add('hub_star_switch', 'plastic_red', 'rotor', lambda: C(K._one(cb(3612, 3652, -20, 20, 1237, 1287)+cb(3600.1, 3612, 12, 20, 1237, 1287)+cb(3600.1, 3612, -20, -12, 1237, 1287)), rod_((3604.1, 0, 1262), (3611.9, 0, 1262), 4)), three_, 'safety switch behind the fork: closed only while the arm is home and its pin is through; the three stand in one loop with the stop buttons', held='two M5 in the fork')
    def loop(k):                                                # one loop on the back wall: central box, stop button at 240, switch 300, button 0, switch 60, button 120, switch 180, and back
        g = lambda t, x, r_, w=0: tuple(ra(t, x, r_, w).position); xw, xs, rr = zw-4.1, 3632, 1574.5; d_ = math.degrees(math.asin(120/rr)); d2 = math.degrees(math.asin(110/rr)); SBX, SBW = 20., 36.1      # side of a stop button
        sw = lambda t, q: [g(t, xw, rr, q*120), g(t, xw, 1410, q*120), g(t, xs, 1335, q*120), g(t, xs, 1262, q*120), g(t, xs, 1262, q*20.1)]; bt = lambda t, q: [g(t, xw, rr, q*110), g(t, xw-SBX, 1500, q*110), g(t, xw-SBX, 1500, q*SBW)]
        ring = lambda a, b: [g(a+(b-a)*i/n, xw, rr) for n in [max(2, round(abs(b-a)/5))] for i in range(1, n)]
        S = [(240, bt, d2), (300, sw, d_), (360, bt, d2), (420, sw, d_), (480, bt, d2), (540, sw, d_)]
        if k == 0: return [g(187.5, xw-20, 1779.9+NOW['box']), g(187.5, xw-20, 1690), g(187.5, xw, 1650), g(187.5, xw, rr)]+ring(187.5, 240-d2)+bt(240, 1)
        t, fn, dt = S[k-1]
        if k < 6: u, fm, du = S[k]; return fn(t, -1)[::-1]+ring(t+dt, u-du)+fm(u, 1)
        return fn(t, -1)[::-1]+[g(182.5, xw, rr), g(182.5, xw, 1650), g(182.5, xw-20, 1690), g(182.5, xw-20, 1779.9+NOW['box'])]
    for k in range(7): add(f'hub_star_wire_{k+1}', 'cable_yellow', 'rotor', lambda k=k: K.cable(loop(k), 8), None, 'wire of the safety chain on the back wall: from the central box through the three stop buttons and the three star switches, one after the other, and back', held='clips on the back wall')
    # and from the central box into the loop of the pitch cabinet beside it, which hangs on the two slip rings of the chain
    RL = 1775.6+K.clip_height(14); RT = 1785.7+K.clip_height(14); lk_ = lambda x, r_, w: tuple(ra(180, x, r_, w).position)
    add('hub_safety_link', 'cable_yellow', 'rotor', lambda: K.cable([lk_(*q) for q in ((3600, 1779.9+NOW['box'], -150), (3600, 1712, -150), (3430, 1712, -150), (3290, 1802, -145), (3130, RL, -60), (1570, RL, -60), (1500, RT, -60), (1400, RT, -60), (1320, 1780, -80), (1225, 1780, -330), (850, 2480, -400), (155, 2480, -400), (155, 2480, -302))], 14), None, 'cable that puts the stop buttons and star switches in line with the safety chain: from the central box to the pitch cabinet beside it, which hangs on the two slip rings of the chain', held='clamps on the rail, glands')
    add('hub_safety_link_clamp', 'plastic_black', 'rotor', lambda: K.saddle(14, 1), [ra(180, x, r_, -60) for x, r_ in ((3000, RL), (2400, RL), (1800, RL), (1450, RT))], 'clamp of the cable on the rail', held='two M5')
    add('hub_safety_link_gland', 'brass', 'rotor', lambda: K.gland(14), [ra(180, 155, 2480, -300)*R0(90, 0, 0)], 'gland of the cable in the side of the pitch cabinet', held='thread')
    add('hub_star_wire_clip', 'plastic_black', 'rotor', lambda: cb(zw-10, zw, -7, 7, 1569, 1580)-cb(zw-8.2, zw+1, -9, 9, 1570.4, 1578.6), [R0(a, 0, 0) for a in (202.5, 222.5, 247.5, 272.5, 287.5, 317.5, 342.5, 12.5, 37.5, 47.5, 72.5, 97.5, 132.5, 152.5, 167.5)], 'clip of the switch wire', held='glued')
    add('hub_star_fork', 'steel_painted', 'rotor', fork, three_, 'fork on the back wall of the hub: holds an arm of the star and leaves room for the end of a rail', held='four M16')
    add('hub_cable_star_screw', 'zinc_flake', 'rotor', lambda: K.bolt(16, 60), [l*R0(0, 0, rng.uniform(0, 60)) for l in sb], 'M16 of a fork', held='thread in the casting')
    def clip(): b_ = cb(3541, 3569.9, -36, 36, 85, 144)-rod_((3500, 0, 110), (3600, 0, 110), 24.05)-[rod_((3500, y, 110), (3600, y, 110), 3.3) for y in (-30, 30)]; return C(*[K._one(b_ & cb(3500, 3600, -50, 50, *z)) for z in ((50, 109.8), (110.2, 200))])
    add('hub_cable_star_clamp', 'plastic_black', 'rotor', clip, [R0(a, 0, 0) for a in pa], 'clamp of a main cable on the star, in two halves: the cable is laid in', held='two M6')
    add('hub_cable_star_bolt', 'stainless', 'rotor', lambda: K.bolt(6, 45, 'socket'), [ra(a, 3541, 110, y)*R0(0, -90, 0) for a in pa for y in (-30, 30)], 'M6 of a cable clamp', held='thread in the star')
    # ================================================================ nose of the hub: ring, cover, hatch
    small = CAST['front'] < 1000; xn, co, nbr, nbn = (-4400, 720, 650, 24) if small else (-4247, 1290, 1240, 36)          # small opening: the cover stands on a raised ring cast round it, so nothing is cut from the wall
    nb20 = [ra(360/nbn*i, xn-28, nbr)*R0(0, -90, 0) for i in range(nbn)]
    add('hub_nose_cover', 'steel_painted', 'rotor', lambda: ringx([(xn-28, 420), (xn-8, 420), (xn-8, co), (xn-28, co)]), None, 'cover on the nose of the hub', held=f'{nbn} M20', holes=[(cy(10, 74, -71), nb20)])
    cast.append((cy(10, 74, -71), nb20))
    add('hub_nose_bolt', 'zinc_flake', 'rotor', lambda: K.bolt(20, 70), nb20, 'M20 of the nose cover')
    hl = Location((xn-28, 0, 0))*R0(0, -90, 0)
    add('hub_hatch_seal', 'rubber', 'rotor', lambda: tb(456, 430, 12), [hl], 'seal of the hatch', held='glued')
    add('hub_hatch_lid', 'aluminium', 'rotor', lambda: cy(466, 8, 12), [hl], 'lid of the hatch in the nose', held='two hinges, five clamps')
    add('hub_hatch_rib', 'aluminium', 'rotor', lambda: K.angle(700, 40, 5).moved(Location((-350, 0, 20))), [hl*R0(0, 0, a) for a in (0,)]+[hl*Location((0, y, 0)) for y in (-200, 200)], 'stiffener of the lid', held='welded')
    add('hub_hatch_handle', 'steel_yellow', 'rotor', lambda: K.handle(150), [hl*Location((-230, 120, 20))], 'handle of the hatch', held='two M10')
    add('hub_hatch_hinge', 'zinc_flake', 'rotor', lambda: K.hinge(120), [hl*ba(a, 480, 20) for a in (168, 192)], 'hinge of the hatch', held='six M8')
    add('hub_hatch_clamp', 'zinc_flake', 'rotor', lambda: C(K.stud(16, 70), K.nut(16).moved(Location((0, 0, 32))), bore(cb(-80, 20, -16, 16, 20, 32), 16.2, [Location((0, 0, 0))])), [hl*ba(a, 512) for a in (0, 60, 120, 240, 300)], 'swing clamp of the hatch', held='stud in the cover')
    # the same cover from inside: ribs, wheel of the hatch, sign, chain of clamps
    ci = Location((xn-8, 0, 0))*R0(0, 90, 0)                    # on the inner face of the cover, z looks into the hub
    if not small: add('hub_cover_rib', 'steel_painted', 'rotor', lambda: K._ext(K._face(K._poly([(470, -5, 0), (1135, -5, 0), (1135, -5, 26), (1060, -5, 62), (520, -5, 62), (470, -5, 40)])), (0, 10, 0)), [ci*R0(0, 0, 30*i+15) for i in range(12)], 'rib on the inside of the nose cover', held='welded')
    add('hub_cover_ring', 'steel_painted', 'rotor', lambda: tb(468, 456, 52), [ci], 'stiff ring round the hatch', held='welded')
    add('hub_cover_weld', 'steel_painted', 'rotor', lambda: K.rev([(468.1, .1), (476, .1), (472.5, 3), (470.5, 5), (468.1, 8)]), [ci], 'weld of the ring', held='weld')
    add('hub_cover_label', 'label', 'rotor', lambda: K.label(220, 130), [(inner(a, -math.degrees(math.acos(800/RIN)))*R0(0, 0, 90) if small else ci*R0(0, 0, a)*Location((800, 0, 0))*R0(0, 0, 90)) for a in (0, 150)], 'instruction for the way out', held='glued')
    add('hub_cover_arrow', 'label_yellow', 'rotor', lambda: K.prism([(-90, -22), (20, -22), (20, -50), (90, 0), (20, 50), (20, 22), (-90, 22)], .8), [(inner(a, -math.degrees(math.acos(640/RIN)))*R0(0, 0, 180) if small else ci*R0(0, 0, a)*Location((640, 0, 0))*R0(0, 0, 180)) for a in (0, 90, 180, 270)], 'arrow to the hatch', held='glued')
    add('hub_hatch_wheel', 'steel_yellow', 'rotor', lambda: C(Solid.make_torus(150, 13, Plane(origin=(0, 0, -110))), *[rod_(pol(120*i+20, 29.4, -110), pol(120*i+20, 137.8, -110), 8) for i in range(3)], K.rev([(0, 11.9), (16, 11.9), (16, -96), (30, -96), (30, -124), (0, -124)])), [hl], 'wheel that opens the hatch from inside', held='pin')
    add('hub_hatch_bar', 'zinc_flake', 'rotor', lambda: C(*[cb(34, 405, -14, 14, -14, -4).moved(R0(0, 0, 120*i)) for i in range(3)], K._one(tb(60, 16.2, 14, -28))), [hl], 'lock bars of the hatch, driven by the wheel', held='guides on the lid')
    add('hub_hatch_guide', 'steel_painted', 'rotor', lambda: C(cb(300, 330, -30, -16, -18, 11.9), cb(300, 330, 16, 30, -18, 11.9), cb(300, 330, -30, 30, -24, -18)), [hl*R0(0, 0, 120*i) for i in range(3)], 'guide of a lock bar', held='welded to the lid')
    # ================================================================ outside of the casting: ribs, lugs, pads, spinner brackets
    R = 4400
    def meridian(r0, r1, b0, b1_, w):
        n = max(2, int((b1_-b0)/2)); A = [math.radians(b0+(b1_-b0)*i/n) for i in range(n+1)]; return K._ext(K._face(K._poly([(r1*math.sin(t), -w/2, r1*math.cos(t)) for t in A]+[(r0*math.sin(t), -w/2, r0*math.cos(t)) for t in reversed(A)])), (0, w, 0))
    add('hub_cast_rib', 'cast_iron_painted', 'rotor', lambda: meridian(R, R+90, -58, 36, 70), [R0(60+120*i+s*6.5, 0, 0) for i in range(3) for s in (1, -1)], 'cast rib between two blade bosses', held='cast with the hub')
    add('hub_cast_pad', 'cast_iron_painted', 'rotor', lambda: K.rev([(0, R-2.6), (150, R-2.6), (140, R+30), (134, R+34), (0, R+34)]), [sp(60+120*i, 0, 0) for i in range(3)], 'raised pad with a machined face for a spinner bracket', held='cast with the hub', holes=[(cy(10, 33, R+3), four(92))])
    lg = [sp(60+120*i+s*17, 8, R-2)*R0(0, 0, 90) for i in range(3) for s in (1, -1)]
    def lug():
        """420 wide, 140 thick, eye 138 at 190 above the foot, foot rounded 40 into the ball (sizes of the strength owner, by hand)"""
        b = Solid.make_sphere(R, Plane(origin=(0, 0, 2-R), z_dir=(1, 0, 0)), -90, 90) & cb(-400, 400, -260, 260, -120, 60); o = K._one(K._ext(K._face(K._poly([(-210, -70, -60), (210, -70, -60), *[(210*math.cos(math.pi*i/16), -70, 190+210*math.sin(math.pi*i/16)) for i in range(17)]])), (0, 140, 0))+b)
        d = lambda e: [abs((e.position_at(t)-Vector(0, 0, 2-R)).length-R) for t in (.1, .5, .9)]; E = [e for e in o.edges() if max(d(e)) < .1 and all(abs(p.X) < 211 and abs(p.Y) < 71 for p in (e.position_at(.1), e.position_at(.9)))]
        return K._one((o.fillet(40, E) & cb(-249, 249, -109, 109, -120, 420))-Solid.make_sphere(R-6, Plane(origin=(0, 0, 2-R), z_dir=(1, 0, 0)), -90, 90)-rod_((0, -80, 190), (0, 80, 190), 69))
    add('hub_lifting_lug', 'cast_iron_painted', 'rotor', lug, lg, 'lifting lug on the casting: always lift on four of the six. The shackles, for a pin of about 130 mm, are brought along for the lift', held='cast with the hub')
    add('spinner_ring_rear', 'grp_cover', 'rotor', lambda: ringx([(2490, 5148), (2490, 5140), (2520, 5140), (2524, 5070), (2596, 5070), (2600, 5140), (2630, 5140), (2630, 5148)]), None, 'frame ring of the spinner behind the blades', open='turn', held='laminated in')
    ed8 = [ra(5*i+2.5, 3664, 5080)*R0(0, 90, 0) for i in range(72)]
    add('spinner_edge_seal', 'rubber', 'rotor', lambda: ringx([(3632, 5052), (3632, 5111), (3650, 5111), (3656, 5136), (3668, 5147), (3700, 5159), (3701, 5152), (3672, 5141), (3664, 5124), (3660, 5108), (3660, 5052)]), None, 'rubber lip: closes the gap between spinner and generator drum, both turn together', open='turn', held='clamp strip and screws', holes=[(cy(4, 34, -31), ed8)])
    add('spinner_edge_strip', 'stainless', 'rotor', lambda: ringx([(3660, 5056), (3660, 5104), (3664, 5104), (3664, 5056)]), None, 'clamp strip of the rubber lip', open='turn', held='72 M8', holes=[(cy(4.2, 34, -31), ed8)])
    add('spinner_edge_screw', 'stainless', 'rotor', lambda: K.bolt(8, 30, 'button'), ed8, 'M8 of the rubber lip', open='gap')
    add('spinner_stringer', 'grp_cover', 'rotor', lambda: K._ext(K._face(K._poly([(-1500, -80, 5148), (-1500, -45, 5145), (-1500, -36, 5080), (-1500, 36, 5080), (-1500, 45, 5145), (-1500, 80, 5148)])), (3990, 0, 0)), [R0(60+120*i+s, 0, 0) for i in range(3) for s in (-18, -6, 6, 18)], 'hat stringer of the spinner between two blades', open='gap', held='laminated in')
    for j, x in enumerate((-1400, 1700)):
        l0 = ra(0, x, math.sqrt(R*R-x*x)+45)
        add(f'hub_cast_pad_side_{j+1}', 'cast_iron_painted', 'rotor', lambda l0=l0: K._one(K.rev([(0, -160), (150, -160), (140, 30), (134, 34), (0, 34)])-[cy(10, 33, 3).moved(l) for l in four(92)]-Solid.make_sphere(R, Plane(origin=l0.inverse().position, z_dir=(1, 0, 0)), -90, 90)), [R0(120*i+60, 0, 0)*l0 for i in range(3)], 'raised pad for the outer spinner posts', held='cast with the hub')
    for j, x in enumerate((-1400, 0, 1700)):
        h0 = R+34 if x == 0 else math.sqrt(R*R-x*x)+79
        add(f'spinner_post_{j+1}', 'steel_painted', 'rotor', lambda h0=h0: C(bore(K.plate(240, 240, 20, 20), 20.2, four(92)), *[K.bolt(20, 50).moved(Location((sx*92, sy*92, 20))) for sx in (1, -1) for sy in (1, -1)], K.box(4954-h0-20, 100, 100, 8).moved(Location((0, 0, 20))*R0(0, -90, 0)), cb(-110, 110, -110, 110, 4954-h0, 4968-h0), *[K._ext(K._face(K._poly([(50, -5, 20), (100, -5, 20), (50, -5, 130)])), (0, 10, 0)).moved(R0(0, 0, 90*q)) for q in range(4)]), [ra(60+120*i, x, h0) for i in range(3)], 'post between hub and spinner', open='gap', held='four M20 on a cast pad')
    add('spinner_beam', 'galvanised', 'rotor', lambda: K.box(1100, 120, 80, 6).moved(Location((0, -550, 0))*R0(0, 0, 90)), [ra(60+120*i, x, 5008) for i in range(3) for x in (-1400, 0, 1700)], 'cross beam under the stringers', open='gap', held='rubber mounts')
    cast.append((cy(10, 27, -22.5), [inner(60+120*i+s*17, b) for i in range(3) for s in (1, -1) for b in (-50, 38)]))      # harness anchors
    service(P, add, rng, cast)
    casting(P, add, rng, b1, cast)
    inside(P, add, rng, b1)
    outside(P, add, rng, b1)
    details(P, add, rng, b1)
    return out
def carriers(add, D, za, xf, rb):
    """larger head: a welded box round each pitch gearbox, screwed to two cast seats on the ring in the blade bore. Seats and screws: strength owner, by hand, provisional; plates of the box: first guess, not calculated. Own x of a drive looks out to the ring"""
    cb, cy, B = K.cube, K.cyl, 'blade_axis'; t = 40.; z0, z1 = za-300., za+200.          # 500 high; 30 higher than asked, clear of the round edge at the free end of the ring
    M = [(sy*500+q*65, (z0+z1)/2+k*125) for sy in (1, -1) for q in (1, -1) for k in (-1.5, -.5, .5, 1.5)]; zb = za-170; ax = lambda x, y, z: Location((x, y, z))*R0(0, 90, 0); rc = 2570-xf
    def seat():
        bore_ = lambda r: cy(r, 900, z0-200).moved(Location((-rc, 0, 0))); far = cb(xf-60, xf+400, -900, 900, z0-190, z1+190)
        o = K._one((cy(rb+120, 900, z0-200).moved(Location((-rc, 0, 0)))-bore_(rb)) & cb(xf-60, xf+400, 180, 820, z0-190, z1+190)); o = K._one(o+(cb(xf, xf+200, 375, 625, z0, z1) & bore_(rb+60)))
        r_ = lambda p: math.hypot(p.X+rc, p.Y); E = [e for e in o.edges() if all(abs(r_(e.position_at(u))-rb) < .5 and 374 < e.position_at(u).Y < 626 and z0-1 < e.position_at(u).Z < z1+1 for u in (.1, .5, .9))]
        return K._one((o.fillet(40, E) & cb(xf-60, xf+400, 320, 680, z0-50, z1+50) & bore_(rb+5))-[cy(16, 78).moved(ax(xf, y, z)) for y, z in M if y > 0])
    add('hub_drive_seat', 'cast_iron_painted', B, seat, D, 'cast seat on the ring of the hub for the carrier of a pitch drive, its face milled', held='cast with the hub')
    add('hub_drive_seat_low', 'cast_iron_painted', B, lambda: seat().mirror(Plane.XZ), D, 'the other seat of the carrier', held='cast with the hub')
    def box():          # its open sides end 170 below the top plate, so that a gearbox drawn up by the jib and let down past the rail swings free (crew/checks/gearbox.py); the back plate goes deeper, on two ribs. the hole is a close fit round the rim of the gearbox (radius 250): the rim carries the side force of the teeth, 403 kN, the screws only pull and torque
        o = cb(-370, xf, -370, 370, za, za+t)+cb(xf-t, xf, -625, 625, z0, z1)+cb(-370, -330, -370, 370, zb, za+1)
        for sy in (1, -1):
            o = o+cb(-370, xf-1, min(sy*330, sy*370), max(sy*330, sy*370), zb, za+1)+K._ext(K._face(K._poly([(-60, min(sy*330, sy*370), za+t-1), (xf-1, min(sy*330, sy*370), za+t-1), (xf-1, min(sy*330, sy*370), z1), (xf-80, min(sy*330, sy*370), z1)])), (0, 40, 0))
            o = o+K._ext(K._face(K._poly([(60, min(sy*330, sy*370), zb+1), (xf-1, min(sy*330, sy*370), zb+1), (xf-1, min(sy*330, sy*370), z0), (xf-90, min(sy*330, sy*370), z0)])), (0, 40, 0))
            for x0, z in ((-120, (z0+z1)/2-145), (50, (z0+z1)/2+105)): o = o+K.prism([(x0, sy*369), (xf-1, sy*369), (xf-1, sy*625), (xf-t, sy*625)][::sy], t, z)
        o = o+cb(-450, -369, -450, 450, zb, zb+30)+cb(-370, 80, 369, 450, zb, zb+30)+cb(-370, 80, -450, -369, zb, zb+30)          # closed rim round the open lower end, through which the gearbox comes and goes
        win = cb(-400, -300, -140, 140, za-135, za-50)          # window to the sight glass and the plate of the gearbox
        return K._one(o-[cy(250.2, 100, za-20), win]-[cy(10, 100, za-20).moved(l) for l in K.bolt_circle(285, 24)]-[cy(19.5, 80).moved(ax(xf-60, y, z)) for y, z in M])
    add('pitch_drive_carrier', 'steel_painted', B, box, D, 'carrier of a pitch drive: takes the push of the teeth from the gearbox flange into the ring of the hub', held='sixteen M36 in two cast seats', process='welded from plate 40, faces milled', coat=(.40, .44, .45))
    add('pitch_drive_carrier_bolt', 'steel_bolt', B, lambda: K.bolt(36, 120), [d*Location((xf-t-6, y, z))*R0(0, -90, 0) for d in D for y, z in M], 'M36 10.9 of the carrier, 72 mm deep in the seat', held='thread in the cast seat, preload')
    add('pitch_drive_carrier_washer', 'zinc_flake', B, lambda: K.washer(36), [d*Location((xf-t, y, z))*R0(0, -90, 0) for d in D for y, z in M], 'washer of the M36')
def service(P, add, rng, cast):
    """what it takes to change a pitch gearbox, one tonne, without a ship: a jib in each boss, a rail along the shaft between each two blades. The blade of the boss hangs down. Motor, brake, their cables and the oil hoses come off; the jib lifts the gearbox straight up out of the plate and swings it over the man-hole; two hoists on the rail above take it over, lay it level, lower it below the main cables and lead it into the bore. crew/checks/gearbox.py runs this way through all solids"""
    cb, cy, tb, C = K.cube, K.cyl, K.tube, K._all; B, rt = 'blade_axis', 'rotor'; za = -P.pb_h-(P.sleeve_len+250)-(15. if P.head else 30.); zw = P.hub_r-(P.shaft_flange_t-200)-BACK; Ri = RIN
    T = Location((-1450, 0, 0)); c6 = K.bolt_circle(120, 6, 0, 30); zc = za-145; ze = -3400.; top = ze-196.          # ze: eye of the arm
    lk = [cy(8.2, 40, 70).moved(Location((0, 0, ze-30))*R0(0, 0, a)*R0(0, 90, 0)) for a in (0, 90, 270)]
    add('hub_jib_socket', 'steel_painted', B, lambda: C(*[K.box(125, 60, 60, 5).moved(Location((x, y, za))*R0(0, 90, 0)) for x in (-140, 140) for y in (-140, 140)], bore(cb(-180, 180, -180, 180, zc, zc+20), 22, c6, zc-20, zc+40)), [T], 'foot of the jib: stands over a rib of the plate', held='welded to the plate')
    add('hub_jib_column', 'steel_painted', B, lambda: K._one(K.rev([(74, top+6), (84, top+6), (84, zc-20), (150, zc-20), (150, zc), (74, zc)])-[cy(11, 60, zc-40).moved(l) for l in c6]+tb(96, 83.5, 20, ze+80)+cy(84, 6, top)-lk), [T], 'column of the jib, tube 168 x 10', held='six M20')
    add('hub_jib_bolt', 'zinc_flake', B, lambda: K.bolt(20, 62), [T*l*Location((0, 0, zc-20))*R0(180, 0, rng.uniform(0, 60)) for l in c6], 'M20 of the jib column, tightened to 137 kN', held='nut, preload')
    add('hub_jib_nut', 'zinc_flake', B, lambda: K.nut(20), [T*l*Location((0, 0, zc+20.1)) for l in c6], 'nut under the jib', held='thread')
    def arm():
        s = K._one(tb(97, 84.4, 266, ze-187)-lk)
        for q in (K.box(1150, 140, 140, 8).moved(Location((-1239, 0, ze-110))), rod_((-80, 0, ze+70), (-450, 0, ze-45), 20)-cy(90, 400, ze-190), cb(-1234, -1159, -10, 10, ze-44, ze+30)-rod_((-1199, -30, ze), (-1199, 30, ze), 16)): s = s+q
        return K._one(s)
    add('hub_jib_arm', 'steel_yellow', B, arm, [T], 'arm of the jib, box 140 x 140 x 8: its eye reaches over both drives and over the man-hole', held='turns on the column, three bolts lock it')
    add('hub_jib_lock', 'zinc_flake', B, lambda: K.bolt(16, 24), [T*Location((0, 0, ze-30))*R0(0, 0, a)*R0(0, 90, 0)*Location((0, 0, 97.2)) for a in (0, 90, 270)], 'M16 that locks the arm while the rotor turns', held='thread in sleeve and column')
    # one rail between each two blades: it hangs over the man-hole while the blade opposite hangs down
    A = [60+120*i for i in range(3)]; x0, x1, r0, hb = -3800., zw-NOW['rail'], 1690., 85.5; bb = [(y, z) for y in (-80, 80) for z in (1400, 1500)]; bf = [(y, z) for y in (-80, 80) for z in (1650, 1750)]      # so far out that the rails below stand clear of the hoist at a jib; the rear end steps inwards to screws between the bore and the hub studs
    add('hub_rail_beam', 'steel_painted', rt, lambda: K.ibeam(x1-x0, 171, 180, 6, 9.5).moved(Location((x0, 0, r0))), [R0(a, 0, 0) for a in A], 'rail for trolleys along the shaft, HEA 180, 7.3 m free between its ends: carries a pitch gearbox from the man-hole to the bore', held='end plates')
    add('hub_rail_plate', 'steel_painted', rt, lambda: C(K._one(cb(x0-20, x0, -110, 110, 1605, 1795)-[rod_((x0-25, y, z), (x0+5, y, z), 11) for y, z in bf]), cb(x1, x1+20, -110, 110, 1355, 1777), *[cb(x1+20, zw-20, q-8, q+8, 1360, 1560 if NOW['rail'] < 200 else 1680) for q in (-50, 50)], K._one(cb(zw-20, zw, -110, 110, 1355, 1566)-[rod_((zw-25, y, z), (zw+5, y, z), 11) for y, z in bb])), [R0(a, 0, 0) for a in A], 'end plates of the rail', held='welded to the rail, four M20 each')
    back = [ra(a, zw-20, z, y)*R0(0, -90, 0) for a in A for y, z in bb]; front = [ra(a, x0, z, y)*R0(0, 90, 0) for a in A for y, z in bf]
    add('hub_rail_bolt', 'zinc_flake', rt, lambda: K.bolt(20, 60), [l*R0(0, 0, rng.uniform(0, 60)) for l in back+front], 'M20 of the rail, tightened to 137 kN: the rail pulls on it at every turn', held='thread in the casting, preload')
    cast.append((cy(10, 62, -61), back)); cast.append((cy(10, 62, -61), front)); zf = r0-hb                                   # zf: under side of the rail
    add('hub_cast_pad_rail', 'cast_iron_painted', rt, lambda: K._one((cb(-4200, x0-20.1, -115, 115, 1600, 1800) & ball_(Ri+1))-[rod_((x0-85, y, z), (x0, y, z), 10) for y, z in bf]), [R0(a, 0, 0) for a in A], 'cast pad for the front end of the rail', held='cast with the hub')
    add('hub_rail_stop', 'steel_yellow', rt, lambda: C(*[cb(x, x+40, s*60-15, s*60+15, zf+9.6, zf+50) for x in (x0+120, x1-70) for s in (1, -1)]), [R0(a, 0, 0) for a in A], 'stops for the trolleys at both ends', held='welded on the flange')
    P1 = [ra(A[0], x, 0) for x in (x1-175, x1-415, x1-655)]
    add('hub_trolley', 'steel_yellow', rt, lambda: C(*[K._one(cb(-90, 90, min(s*98, s*106), max(s*98, s*106), zf-90, zf+60)+[rod_((x, s*55, zf+39.8), (x, s*102, zf+39.8), 30) for x in (-48, 48)]) for s in (1, -1)], rod_((0, -98, zf-45), (0, 98, zf-45), 22), K._one(rod_((48, 106, zf+39.8), (48, 130, zf+39.8), 12)+rod_((48, 118, zf+39.8), (48, 130, zf+39.8), 55))), P1, 'trolley for 1.5 t with a wheel for a hand chain: it stays where it is on the sloping rail', held='wheels on the lower flange')
    add('hub_chain_hoist', 'paint_red', rt, lambda: C(K._one(cb(-45, 45, -14, 14, zf-100, zf-8)-rod_((0, -40, zf-45), (0, 40, zf-45), 22.2)), cb(-90, 90, -75, 75, zf-250, zf-100), rod_((0, 0, zf-250), (0, 0, zf-300), 7), K.pipe([(0, 0, zf-300.1), (0, 0, zf-330), (0, 34, zf-352), (0, 0, zf-385), (0, -26, zf-362)], 16, 14)), P1, 'hand chain hoist for 1.5 t with 3 m of lift. Three are needed, brought along for the work: one goes to the eye of a jib, two stay on the rail', held='eye on the bar of the trolley', fill=.6)
    def yoke():                                                # face at z 0, bow upwards
        p = K._one(cy(200, 20, 0)-cy(30, 40, -10)-[cy(8.8, 40, -10).moved(l) for l in K.bolt_circle(176, 12)])
        for q in (cb(100, 120, -40, 40, 19, 190), cb(-120, -100, -40, 40, 19, 190), cb(-120, 120, -10, 10, 150, 190)): p = p+q
        return K._one(p)
    add('hub_lift_yoke', 'steel_yellow', rt, yoke, [ra(A[0], x1-655, zf-527)], 'lifting yoke: screwed to the gearbox where the motor was, with room for two hooks side by side', held='hangs in the hook of a hoist; twelve M16 at work')
def casting(P, add, rng, b1, cast):
    """the hub itself, as cad/hub.py has it, with the fillets of a casting at the bosses; ribs, marks and ladder on its outside"""
    q = CAST; xq = -math.sqrt(q['R']**2-780**2)-40          # where the cast radius of 40 round the cover's ring meets the skin
    R, Ri = q['R'], q['hollow']; zr = P.hub_r-P.pb_h; ro = P.pb_pcd/2+240; sf = P.hub_r-(P.shaft_flange_t-200); cb, cy, tb, C = K.cube, K.cyl, K.tube, K._all
    arms = [R0(120*i, 0, 0)*R0(0, -P.cone, 0) for i in range(3)]; ball = lambda r, x=0.: Solid.make_sphere(r, Plane(origin=(x, 0, 0), z_dir=(1, 0, 0), x_dir=(0, -math.sin(math.radians(60)), math.cos(math.radians(60)))), -90, 90)
    def boss():
        f = q['fillet']; zc = math.sqrt((R+f)**2-(ro+f)**2); c = Vector(ro+f, 0, zc); e = c*(R/(R+f)); m = c+(Vector(ro, 0, zc)-c+e-c).normalized()*f; p = lambda r, z: (r, 0, z); a, l = Edge.make_line, []
        l = [a(p(2640, 2300), p(2640, zr)), a(p(2640, zr), p(ro-8, zr)), a(p(ro-8, zr), p(ro, zr-8)), a(p(ro, zr-8), p(ro, zc)), Edge.make_three_point_arc(p(ro, zc), m, e), a(e, p(e.X-60, e.Z-40)), a(p(e.X-60, e.Z-40), p(2640, 2300))]
        return Solid(K._so(K.BRepPrimAPI_MakeRevol(K._face(Wire(l).wrapped), K.gp_Ax1(K.gp_Pnt(0, 0, 0), K.gp_Dir(0, 0, 1))).Shape()))
    def cover_ring():
        """raised ring round the small opening in the nose, its inner corner to the ball one true arc of 40"""
        p = lambda x, r: Vector(r, 0, x); t = math.sqrt(.5)*40; l = [(-4408, 500), (-4408, 740), (xq+40, 740)]; m = [(xq, 780), (-4200, 780), (-4200, 500), (-4408, 500)]
        e = [Edge.make_line(p(*u), p(*v)) for k in (l, m) for u, v in zip(k, k[1:])]+[Edge.make_three_point_arc(p(xq+40, 740), p(xq+40-t, 780-t), p(xq, 780))]
        return Solid(K._so(K.BRepPrimAPI_MakeRevol(K._face(Wire(e).wrapped), K.gp_Ax1(K.gp_Pnt(0, 0, 0), K.gp_Dir(0, 0, 1))).Shape())).moved(R0(0, 90, 0))
    def corners(s):
        """the inner corners round, one kind after the other"""
        if not ROUND: return s
        ROUNDED.clear(); c, xb = Vector(-q['ecc'], 0, 0), sf-q['back']; rc = ro-250+q['cw']; near = lambda v, w: abs(v-w) < 1.5
        off = lambda p, b: (lambda l: math.hypot(l.X, l.Y))((b.inverse()*Location(tuple(p))).position)          # distance from the axis of a blade
        wall = lambda p: near((p-c).length, Ri); bore = lambda P_: any(all(near(off(p, b), ro-250) for p in P_) for b in arms)
        s = soft(s, 'ring round a blade bore to the hollow', ROUND['ring_hollow'], lambda P_: all(wall(p) for p in P_) and any(all(rc-350 < off(p, b) < rc+600 for p in P_) and max(off(p, b) for p in P_)-min(off(p, b) for p in P_) < 60 for b in arms))
        s = soft(s, 'hollow to the flat front face', ROUND['hollow_front'], lambda P_: all(near(p.X, -q['flat']) for p in P_) and all(wall(p) for p in P_))
        s = soft(s, 'hollow to the back wall', ROUND['hollow_back'], lambda P_: all(near(p.X, xb) for p in P_) and all(wall(p) for p in P_))
        rx = lambda p: math.hypot(p.Y, p.Z)
        s = soft(s, 'edges of the opening in the nose', ROUND['edges'], lambda P_: all(near(rx(p), q['front']) for p in P_) and max(p.X for p in P_)-min(p.X for p in P_) < 1)
        s = soft(s, 'inner edge of the bore in the back wall', ROUND['edges'], lambda P_: all(near(rx(p), 1330) and near(p.X, xb) for p in P_))
        return soft(s, 'inner edges of the blade bores', ROUND['edges'], lambda P_: bore(P_) and all(p.length < R-300 for p in P_))
    def hub():
        o = ball(R)
        for b in arms: o = o+boss().moved(b)
        rg = math.sqrt(R*R-(sf-950)**2); o = o+ringx([(sf-1200, 1000), (sf, 1000), (sf, 2180), (sf-950, rg+2), (sf-1200, 1500)])-cb(sf, sf+3000, -9000, 9000, -9000, 9000)
        core = ball(Ri, -q['ecc']) & cb(-q['flat'], sf-q['back'], -9000, 9000, -9000, 9000); tip = ROUND.get('tip', 0)
        for b in arms if tip else ():          # the rings are cut out of the core. The cone's side bulges by half a millimetre: an exact cone the kernel silently leaves out, and as a free surface it is cut well but its mesh is wrong
            z = math.sqrt(Ri**2-(ro-250)**2)-q['collar']; t = ro-250+tip; k = (z+q['collar']+200)/z; p = lambda r, h: Vector(r, 0, h); zt = z*k; l = [Edge.make_line(p(ro-260, z), p(t, z)), Edge.make_three_point_arc(p(t, z), p(t*(1+k)/2+.5, (z+zt)/2), p(t*k, zt)), Edge.make_line(p(t*k, zt), p(ro-260, zt)), Edge.make_line(p(ro-260, zt), p(ro-260, z))]
            c = Solid(K._so(K.BRepPrimAPI_MakeRevol(K._face(Wire(l).wrapped), K.gp_Ax1(K.gp_Pnt(0, 0, 0), K.gp_Dir(0, 0, 1))).Shape())); v = core.volume; core = core-c.moved(b)
            if v-core.volume < 1e9: raise ValueError('the ring was not cut out of the core')
        s = o-core; s = s-cy(1330, 700, sf-600).moved(R0(0, 90, 0))
        for b in arms:
            if q['collar'] and not tip: z = math.sqrt(Ri**2-(ro-250)**2); s = s+((cy(ro-250+q['cw'], q['collar']+60, z-q['collar'])-cy(ro-260, q['collar']+80, z-q['collar']-10)).moved(b) & ball(R-20))
            s = s-cy(ro-250, 3200 if q['collar'] else 2500, 1500 if q['collar'] else 2600).moved(b)
        if q['front'] < 1000: return corners(K._one(s+cover_ring()-cy(q['front'], 2100, -4600).moved(R0(0, 90, 0))))
        s = s+ringx([(-4255, 1100), (-4255, 1310), (-4187, 1330), (-4127, 1100)])        # machined seat round the opening in the nose
        return K._one(s-cy(1150, 2100, -4600).moved(R0(0, 90, 0)))
    sf = P.hub_r-(P.shaft_flange_t-200)
    add('hub_casting', 'cast_iron_painted', 'rotor', hub, None, 'spheroidal graphite iron hub, spherical body with three pitch bosses', open=['aft', 'boss'], held='72 M64 studs to the main shaft', process='cast EN-GJS-400-18-LT, bosses milled in one setting', located_by='spigot on main shaft flange',
        holes=[(cy(23, 330, zr-320), [b*l for b in arms for l in K.bolt_circle(ro-90, 120)]), (cy(NOW['studs'][1]/2+2, 210, sf-200).moved(R0(0, 90, 0)), [ra(360/NOW['studs'][0]*i, 0, NOW['studs'][2]) for i in range(NOW['studs'][0])]), (cy(25, 60, sf-50).moved(R0(0, 90, 0)), [ra(45*i+2.5, 0, NOW['dowel']) for i in range(8)]), *cast])
    # letters cast in relief, each on the sphere; machined pad with the part number
    def words(t, a, b0, h, step, r, deep=16):
        o = []
        for i, c in enumerate(t):
            if c == ' ': continue
            g = extrude(Text(c, h, font_path=FONT, align=(Align.CENTER, Align.CENTER)), deep+12); o += [K._one(q.moved(sp(a, b0+step*i, r-12))-ball_(r-2)) for q in g.solids()]
        return Compound(children=o)
    three = [R0(120*i, 0, 0) for i in range(3)]
    add('hub_cast_letters', 'cast_iron_painted', 'rotor', lambda: words('EN-GJS-400-18-LT', 60, -41, 120, 1.25, R), three, 'grade of iron, cast in relief', held='cast with the hub')
    add('hub_cast_number', 'cast_iron_painted', 'rotor', lambda: words('HUB 15-240', 60, 3.5, 120, 1.25, R), three, 'casting number in relief', held='cast with the hub')
    for i in range(3): add(f'hub_blade_number_{i+1}', 'paint_dark', 'rotor', lambda i=i: words(str(i+1), 0, 0, 260, 1, R, 2), [R0(120*i+s*47.5, 0, 0)*R0(0, 14, 0) for s in (1, -1)], f'number of blade {i+1} painted on the casting', held='paint')
    # steps and handholds over the outside of the hub
    add('hub_step', 'steel_yellow', 'rotor', lambda: grip(380), [sp(60+120*i+13.5, b, R-4)*R0(0, 0, 90) for i in range(3) for b in range(-54, 36, 5) if not 4 < b < 12], 'step on the outside of the hub, to walk round it in the spinner', held='two M12 in the casting')
    # conduit and grease main over the crown between two bosses
    for n, d, a, mat in (('conduit', 26, 56.4, 'plastic_black'), ('grease_main', 16, 55.4, 'hose_black'), ('earth_strap', 12, 57.2, 'cable_yellow_green')):
        add(f'hub_outer_{n}', mat, 'rotor', lambda a=a, d=d: bend(R+20+d/2, d, 30.11, 129.89).moved(R0(a, 0, 0)*R0(-90, 0, 0)*R0(0, 0, 180)), three, {'conduit': 'cable conduit of lamps and sensors in the spinner', 'grease_main': 'grease main to the distributors', 'earth_strap': 'earth wire of the spinner frame'}[n], held='clips on the casting')
        add(f'hub_outer_{n}_clip', 'galvanised' if n != 'conduit' else 'plastic_black', 'rotor', lambda d=d: K.p_clip(d), [t*sp(a, b, R+20+d/2) for t in three for b in range(-57, 40, 8)], 'clip', held='M6')
        add(f'hub_outer_{n}_foot', 'zinc_flake', 'rotor', lambda d=d: bore(cy(8, 21+d/2-K.clip_height(d), 0), K._bs(d), [Location((0, 0, 0))], 21+d/2-K.clip_height(d)-1.65*K._bs(d)), [t*sp(a, b, R-1)*Location((0, d/2+K._bs(d)*1.4+max(1.6, .035*d), 0)) for t in three for b in range(-57, 40, 8)], 'stud weld under the clip', held='welded')
    add('hub_outer_box', 'plastic_grey', 'rotor', lambda: K.junction_box(170, 300, 90), [sp(60+120*i-3.6, b, R-2) for i in range(3) for b in (-61, 41)], 'junction box at the end of the conduit', held='four M8')
    # front of the spinner: ring on six struts from the hub
    skin_ = skin
    add('spinner_ring_front', 'grp_cover', 'rotor', lambda: K._one(skin_(-3790, -3782, 0, 360, 41, 150, 2)+skin_(-3650, -3642, 0, 360, 41, 150, 2)+skin_(-3790, -3642, 0, 360, 142, 150, 3)), None, 'box ring in the nose of the spinner', open='turn', held='laminated in')
    ang = [30+60*i for i in range(6)]; at = egg(); rr = at(-3716)[0]-150*at(-3716)[1][1]-24; q0 = Vector(R*math.sin(math.radians(-52)), 0, R*math.cos(math.radians(52))); q1 = Vector(-3690, 0, rr-60); q0 = q0+(q1-q0).normalized()*100      # high enough for the whole foot of the fork to clear the ball
    add('spinner_front_strut', 'galvanised', 'rotor', lambda: bore(K.box((q1-q0).length-150, 100, 100, 6), 30.2, [Location((45, 0, 0))]).moved(Plane(origin=q0+(q1-q0).normalized()*75, x_dir=q1-q0, z_dir=Vector(0, 1, 0)).location), [R0(a, 0, 0) for a in ang], 'strut from the hub to the front ring', open='gap', held='forks at both ends')
    pin = lambda r: rod_((0, -100, 120), (0, 100, 120), r); m20 = [Location((x, y, 0)) for x in (-52, 52) for y in (-24, 24)]
    fork = lambda: C(bore(cb(-75, 75, -90, 90, 0, 20), 20.2, m20), K._one(cb(-40, 40, -74, -54, 20, 170)-pin(15.1)), K._one(cb(-40, 40, 54, 74, 20, 170)-pin(15.1)), pin(15), *[K.bolt(20, 50).moved(l*Location((0, 0, 20))) for l in m20])
    d_ = (q1-q0).normalized()
    add('spinner_front_fork', 'steel_painted', 'rotor', fork, [R0(a, 0, 0)*l for a in ang for l in (Plane(origin=q0, x_dir=(0, 1, 0), z_dir=d_).location*R0(0, 0, 90),)], 'fork of the strut on the hub', open='gap', held='four M20 on a cast pad')
    add('hub_cast_pad_front', 'cast_iron_painted', 'rotor', lambda: K._one(bore(cb(-100, 100, -110, 110, -340, 0), 20, m20, -31.).moved(Plane(origin=q0, x_dir=(0, 1, 0), z_dir=d_).location*R0(0, 0, 90))-ball_(R-1)), [R0(a, 0, 0) for a in ang], 'cast pad under the fork', open='gap', held='cast with the hub')
    add('spinner_front_mount', 'rubber', 'rotor', lambda: K.rev([(0, 0), (70, 0), (58, 30), (58, 40), (70, 80), (0, 80)]).moved(Plane(origin=q1-d_*75, z_dir=d_).location), [R0(a, 0, 0) for a in ang], 'rubber mount of the front ring', open='gap', held='M20 on both sides')
def inside(P, add, rng, b1):
    """the room in the hub: lamps, cables from drive to cabinet, harness from cabinet to cabinet, back wall with its boxes"""
    cb, cy, tb, C = K.cube, K.cyl, K.tube, K._all; rt = 'rotor'; three = [R0(120*i, 0, 0) for i in (2, 0, 1)]; zw = P.hub_r-(P.shaft_flange_t-200)-BACK    # back wall: a flat ring r 1330..2280
    W = lambda a, r, h=0.: ra(a, zw-h, r)*R0(0, -90, 0)                                       # on the back wall, z looks upwind into the hub, x outwards
    back = [60+120*i for i in range(3)]
    add('hub_main_box', 'cabinet', rt, lambda: K.junction_box(420, 600, 180), [W(180, 1990+NOW['box'])], holes=[(cy(3, 12, -20.5), [W(180, 1990+NOW['box']).inverse()*Location((zw-97, s_*300, -1836-NOW['box']))*R0(-90*s_, 0, 0)*l for s_ in (1, -1) for l in four(31, 45, 10)])], what='central junction box: supply, bus and emergency stop chain of all three blades', fill=.15, held='four M12')
    add('hub_main_box_entry', 'plastic_black', rt, lambda: C(bore(cb(-34, 34, -48, 48, 0, 10), 6.2, four(31, 45)), *[cb(-28, -1, -44+30*j, -16+30*j, 10, 15.5) for j in range(3)], *[cb(1, 28, -44+30*j, -16+30*j, 10, 15.5) for j in range(3)], *[K.bolt(6, 20, 'button').moved(Location((x, y, 10))) for x in (-31, 31) for y in (-45, 45)]), [Location((zw-97, s_*300, -1836-NOW['box']))*R0(-90*s_, 0, 0) for s_ in (1, -1)], 'entry frame of the central box with a rubber block round every cable', held='four M6')
    add('hub_main_box_latch', 'plastic_black', rt, lambda: K.latch(), [W(180, 1990+NOW['box'], 180)*Location((x, 250, 0)) for x in (-120, 120)], 'latch of the central box', held='nut behind the lid')
    add('hub_main_box_sign', 'label_yellow', rt, lambda: K.prism([(-60, -52), (60, -52), (0, 52)], .8), [W(180, 1990+NOW['box'], 180)*R0(0, 0, 93)*Location((30, 0, 0))], 'voltage warning', held='glued')
    sn, sd, sr, se = NOW['studs']; HS = [W(360/sn*i, sr) for i in range(sn)]; sp = 88/64*sd; sa, sw = K.AF(sd)/2, .17*sd; sf = P.hub_r-(P.shaft_flange_t-200); wd = NOW['wall']
    add('hub_stud', 'steel_bolt', rt, lambda: K.stud(sd, sf+se-(zw-sp)).moved(Location((0, 0, -(sf+se-zw)))), HS, f'M{sd} stud, hub to main shaft: tapped into the shaft flange', held='nut, hydraulic tensioner', located_by='tapped shaft flange')
    add('hub_stud_washer', 'steel_bolt', rt, lambda: K.washer(sd), HS, 'washer of the shaft stud')
    add('hub_stud_nut', 'steel_bolt', rt, lambda: K.nut(sd), [l*Location((0, 0, sw+.12))*R0(0, 0, rng.uniform(0, 60)) for l in HS], f'M{sd} nut on the back wall of the hub', held='tension of the stud')
    add('hub_stud_mark', 'paint_white', rt, lambda: K._ext(K._face(K._poly([(20, -5, sp+.1), (sd/2-1, -5, sp+.1), (sd/2+1.1, -5, sp-2), (sd/2+1.1, -5, sw+.8*sd+1.12), (sa-1.5, -5, sw+.8*sd+1.12), (sa+1.9, -5, sw+.8*sd-2.08), (sa+1.9, -5, sw+1.02), (sa+17.5, -5, sw+1.02), (sa+17.5, -5, .9), (sa+44.5, -5, .9), (sa+44.5, -5, .05), (sa+16.7, -5, .05), (sa+16.7, -5, sw+.07), (sa+.9, -5, sw+.07), (sa+.9, -5, sw+.8*sd-3.08), (sa-2.5, -5, sw+.8*sd+.22), (sd/2+.1, -5, sw+.8*sd+.22), (sd/2+.1, -5, sp-2.5), (sd/2-2, -5, sp-.75), (20, -5, sp-.8)])), (0, 10, 0)), [l*R0(0, 0, rng.uniform(-15, 15)) for l in HS], 'paint line over stud, nut, washer and wall', held='paint')
    add('hub_wall_handhold', 'steel_yellow', rt, lambda: grip(420), [W(a, 1440)*R0(0, 0, 90) for a in range(30, 360, 60)], 'handhold round the opening to the shaft', held='two M12')
    add('hub_bore_edge', 'rubber', rt, lambda: K._one(ringx([(zw-8, 1322), (zw-8, 1352), (zw, 1352), (zw, 1330), (zw+60, 1330), (zw+60, 1322)])-cb(zw-20, zw+80, -1500, 1500, -1500, .5)), [R0(0, 0, 0), R0(180, 0, 0)], 'edge guard of the opening to the shaft, in two halves', held='pressed on')
    add('hub_wall_tray', 'galvanised', rt, lambda: C(sect(1790+wd, 1793+wd, -170, 170, 60, 120), sect(1880+wd, 1883+wd, -170, 170, 60, 120), *[cb(1793+wd, 1880+wd, -14, 14, 62, 74).moved(R0(0, 0, a)) for a in range(-168, 170, 12)]).moved(R0(0, -90, 0)).moved(Location((zw, 0, 0))), None, 'ring tray for the cables from cabinet to cabinet', held='brackets on the wall')
    add('hub_wall_tray_bracket', 'galvanised', rt, lambda: C(cb(1770+wd, 1900+wd, -20, 20, 0, 5), *[cb(x+wd, x+wd+5, -20, 20, 5, 62) for x in (1800, 1865)]), [ra(a, zw, 0)*R0(0, -90, 0) for a in range(6, 360, 24) if abs(a-180) > 11], 'bracket of the ring tray', held='M10 in the wall')
    for i, (r, h, d, m) in enumerate(((1812, 88, 26, 'cable_black'), (1840, 87, 24, 'cable_grey'), (1862, 85, 18, 'cable_black'), (1826, 108, 16, 'cable_blue'), (1850, 107, 14, 'cable_yellow_green'))):
        add(f'hub_ring_cable_{i+1}', m, rt, lambda r=r+wd, h=h, d=d, i=i: bend(r, d, math.degrees(math.asin(316/r)), 360-math.degrees(math.asin(316/r))).moved(Location((zw-h, 0, 0))*R0(0, 90, 0)), None, 'cable from the central box round to the cabinets', held='ties in the ring tray')
    add('hub_ring_tie', 'plastic_black', rt, lambda: cb(1794+wd, 1879+wd, -3, 3, 118, 121), [ra(a, zw, 0)*R0(0, -90, 0) for a in range(3, 360, 18) if abs(a-180) > 11], 'cable tie across the bundle', held='tray rung')
    # lamps on the back wall and over the cabinets
    lm = [W(a, 2080) for a in (22, 98, 142, 218, 262, 338)]
    lc = [ra(60+120*i, x, 2965, y)*R0(180, 0, 0) for i in range(3) for x, y in ()]
    add('hub_lamp', 'plastic_grey', rt, lambda: K.lamp(640).moved(R0(180, 0, 0)*R0(0, 0, 90)), lm, 'lamp', held='two M8')
    add('hub_lamp_lens', 'led', rt, lambda: K.lamp_lens(640).moved(R0(180, 0, 0)*R0(0, 0, 90)), lm, 'lens of the lamp', held='clips')
    add('hub_lamp_cable', 'cable_black', rt, lambda: K.cable([(0, -330, 28), (0, -400, 20), (-60, -440, 12), (-170, -440, 14), (-196, -430, 60)], 10), lm, 'lamp cable down to the ring tray', held='clips')
    add('hub_fire_detector', 'paint_white', rt, lambda: K._one(K.rev([(0, 0), (56, 0), (56, 14), (48, 18), (44, 40), (30, 52), (0, 54)])), [W(a, 2140) for a in (60, 180.5+119)], 'smoke and heat detector', held='bayonet base')
    add('hub_fire_ring', 'plastic_red', rt, lambda: tb(57.5, 56.1, 8, 3), [W(a, 2140) for a in (60, 299.5)], 'red ring of the detector base', held='clipped on')
    cam = [W(120, 2130), W(0, 2130)]
    add('hub_camera', 'paint_white', rt, lambda: C(cy(38, 10), rod_((0, 0, 10), (0, 0, 60), 11), cb(-26, 26, -30, 90, 60, 112), cb(-32, 32, -36, 110, 112, 117), rod_((0, 90, 86), (0, 104, 86), 18)), cam, 'camera that looks at the drives', held='three screws')
    add('hub_camera_glass', 'glass', rt, lambda: rod_((0, 104, 86), (0, 107, 86), 15), cam, 'window of the camera', held='ring')
    add('hub_stop_button', 'plastic_red', rt, lambda: K.stop_button(), [W(a, 1500) for a in (0, 120, 240)], 'emergency stop', held='two screws')
    add('hub_socket', 'paint_blue', rt, lambda: C(cb(-45, 45, -45, 45, 0, 60), K.rev([(0, 60), (34, 60), (34, 90), (28, 94), (0, 94)]), cb(-20, 20, 36, 42, 60, 100)), [W(a, 1980) for a in (165, 197)], 'socket 230 V', held='four screws')
    add('hub_extinguisher', 'paint_red', rt, lambda: K.rev([(0, 0), (70, 4), (75, 20), (75, 380), (62, 425), (24, 452), (24, 470), (0, 470)]).moved(Location((-235, 0, 85))*R0(0, 90, 0)), [W(75, 2080)*R0(0, 0, 90)], 'fire extinguisher', held='bracket with strap')
    add('hub_extinguisher_head', 'plastic_black', rt, lambda: C(cb(235, 275, -14, 14, 70, 100), cb(250, 340, -8, 8, 100, 108), K.pipe([(262, 14, 85), (262, 60, 85), (200, 98, 85), (-60, 98, 85)], 14, 40), rod_((-60, 98, 85), (-150, 98, 85), 11)), [W(75, 2080)*R0(0, 0, 90)], 'valve and hose of the extinguisher', held='thread')
    add('hub_extinguisher_strap', 'webbing', rt, lambda: C(*[K._one(tb(77.5, 75.2, 30).moved(Location((x, 0, 85))*R0(0, 90, 0))) for x in (-170, 60)], *[cb(x, x+30, -40, 40, 0, 9.3) for x in (-170, 60)]), [W(75, 2080)*R0(0, 0, 90)], 'straps and bracket of the extinguisher', held='two M8')
    add('hub_sling_bag', 'webbing', rt, lambda: K.rev([(0, 0), (120, 10), (150, 60), (150, 300), (110, 380), (40, 400), (0, 400)]).moved(Location((-200, 0, 152))*R0(0, 90, 0)), [W(285, 2080)*R0(0, 0, 90)], 'bag with slings, left on its hook', held='carabiner')
    add('hub_sling_hook', 'stainless', rt, lambda: C(cb(-20, 20, -20, 20, 0, 5), K.pipe([(0, 0, 5), (0, 0, 152), (40, 0, 152)], 10, 12)).moved(Location((205, 0, 0))), [W(285, 2080)*R0(0, 0, 90)], 'hook for the bag', held='two M8')
    # motor, brake and encoder cables: from the terminal box of a drive to the cabinet beside it
    zp = -P.pb_h-(P.sleeve_len+250); zm = zp-840; rc = P.root_od/2-P.root_wall/2-150-45-150+5
    def lead(s, y, j, d):
        """s = 1: the drive on +y, whose cabinet is the one at 300 degrees"""
        a = 150 if s > 0 else 210; b = 200 if s > 0 else 160; T = b1*ba(a, rc)*R0(0, 0, b); f = lambda *q: tuple((T*Location(q)).position); g = lambda x, w, r: tuple(ra(-60*s, x, r, w).position); x = -300+97.5*(j+1.5)      # glands 6 and 7; 1 to 3 belong to the battery, 4 and 5 to the main cables, 8 to the field cabinet
        y = -s*y; return [f(192, y, zm-330), f(196, y, zm-420), f(215, y-4*j*s, zm-560-20*j),        # mirror images, so that the two cables of a drive never cross
                g(x-240, -s*(520+15*j), 2300-14*j), g(x-20, -s*(470+8*j), 2560), g(x, -s*430, 2620), g(x, -s*330, 2620)]
    for n, y, j, d, m in (('motor', -35, 0, 23, 'hose_braid'), ('brake', 35, 1, 23, 'cable_black')):
        for s in (1, -1): add(f'pitch_{n}_cable_{"ab"[s < 0]}', m, rt, lambda s=s, y=y, j=j, d=d: K.cable(lead(s, y, j, d), d), three, f'{n} cable from the drive to its cabinet', held='glands and ties')
    # patch cables between the cabinets of one blade, brackets for the main cable on its way past them
    for n, cx, sx, m_ in (('battery', -1230, 84, 3), ('field', 640, 96, 1)):
        for j in range(m_):
            xa = -300+97.5*((j if n == 'battery' else 7-j)-3.5); xb = cx+sx*((2-j) if n == 'battery' else -2)
            def pc(xa=xa, xb=xb, j=j, w=1): return K.cable([(xa, w*338, 620), (xa, w*(380+9*j), 620), (xa+(xb-xa)*.35, w*(420+22*j), 640+12*j), (xb-(xb-xa)*.3, w*(420+22*j), 646+9*j), (xb, w*(380+9*j), 620), (xb, w*338, 620)], (20, 18, 18)[j])
            add(f'pitch_{n}_patch_{j+1}', ('cable_black', 'cable_grey', 'cable_black')[j], rt, lambda pc=pc: C(pc(), pc(w=-1)), [ra(60+120*i, 0, 2000) for i in range(3)], f'cable from the controller to the {n} cabinet', held='glands and ties')
    tb_ = [ra(60+120*i, x, 0) for i in range(3) for x in (650, 245, 40)]
    add('hub_trunk_bracket', 'galvanised', rt, lambda: C(*[K._ext(K._face(K._poly([(-20, s*230, 2914), (-20, s*478, 2914), (-20, s*478, 2791), (-20, s*400, 2791), (-20, s*400, 2796), (-20, s*473, 2796), (-20, s*473, 2909), (-20, s*230, 2909)])), (40, 0, 0)) for s in (1, -1)]), tb_, 'bracket for the main cable', held='M10 on the cabinet frame')
    add('hub_trunk_clamp', 'plastic_black', rt, lambda: C(*[K.saddle(48, 1).moved(Location((0, s*440, 2760))*R0(180, 0, 0)) for s in (1, -1)]), tb_, 'clamp of the main cable', held='two M10')
    # harness from cabinet to cabinet, hung under the web plate
    zt = P.hub_r+zp-30-120-36                                                                # under the ribs and gratings
    A = lambda i: [t*b1*R0(0, 0, 0) for t in three]
    add('hub_link_tray', 'galvanised', rt, lambda: K.tray(3000, 200).moved(Location((2000, 0, -1016-190))*R0(0, 0, 90)*Location((-1500, 0, 0))), [t*b1 for t in three], 'cable tray across under the web plate', held='hangers on the ribs')
    add('hub_link_hanger', 'galvanised', rt, lambda: C(*[cb(2000+s*106-3, 2000+s*106+3, -15, 15, -1160, -1000) for s in (1, -1)], cb(1880, 2120, -15, 15, -1000, -994)), [t*b1*Location((0, y, -16)) for t in three for y in (-1155, 0, 1155)], 'hanger of the tray', held='M10 in the rib')
    for i, (x, d, m) in enumerate(((1920, 28, 'cable_black'), (1952, 24, 'cable_grey'), (1980, 24, 'cable_black'), (2010, 20, 'cable_blue'))):
        def lk(x=x, d=d, i=i):
            z = -1016-190+13+d/2; q = [(x+2*math.sin(i+k*2.1), -1500+1500*k, z) for k in range(3)]; f = lambda p: tuple((b1*Location(p)).position); g = lambda s, xx, w, r: tuple(ra(-60*s, xx, r, w).position); xx = 640+96*(i-1)
            yt = 486+34*(3-i); xm = (xx+x-200)/2; return [g(-1, xx, 330, 2620), g(-1, xx, yt, 2620), g(-1, xm, yt+70, 2630)]+[f(p) for p in q]+[g(1, xm, -yt-70, 2630), g(1, xx, -yt, 2620), g(1, xx, -330, 2620)]      # clear of the main cable, and none across another
        add(f'hub_link_cable_{i+1}', m, rt, lambda lk=lk, d=d: K.cable(lk(), d), three, 'cable from cabinet to cabinet', held='ties in the tray')
    add('hub_link_tie', 'plastic_black', rt, lambda: K._one(cb(1902, 2090, -3, 3, -1164, -1161)), [t*b1*Location((0, y, 0)) for t in three for y in range(-1375, 1400, 250)], 'cable tie across the tray', held='tray rung')
def details(P, add, rng, b1):
    """what people and years add: rails, scales, tanks, labels, plugs, spare coils, grease in the teeth"""
    cb, cy, tb, C = K.cube, K.cyl, K.tube, K._all; B, rt = 'blade_axis', 'rotor'; three = [R0(120*i, 0, 0) for i in range(3)]; bl = [t*b1 for t in three]; z0 = -P.pb_h; zp = z0-(P.sleeve_len+250); za = zp-30; rc = P.root_od/2-P.root_wall/2-150-45-150+5; D = [ba(a, rc) for a in (150, 210)]
    # grease pushed out of the teeth, thicker where the pinions run
    def lump(a, k):
        return K.prism([(2398.4, -13), (2398.4, 13), (2380, 15+k), (2362, 9), (2358, -4), (2370, -14-k), (2390, -12)], 7+k, 0)
    add('pitch_grease_film', 'grease', B, lambda: lump(0, 2), [ba((i+.5)*360/190+rng.uniform(-.06, .06), 0, z) for i in range(190) for z in (-324, -105) if z > -300 or not any(c-.6 < (i+.5)*360/190 < c+4.6 for c in (308, 312, 331))], 'grease pushed out at the ends of the teeth', held='sticks')
    # scale of the blade angle on the moving ring, pointer on the post beside it
    add('pitch_scale', 'stainless', B, lambda: sect(2401, 2440, 205, 303, -322, -320, 2), what='scale of the blade angle, riveted under the moving ring', held='rivets')
    add('pitch_scale_tick', 'paint_dark', B, lambda: cb(2404, 2418, -1, 1, -322.6, -322), [R0(0, 0, a) for a in range(206, 303) if (298-a) % 10], 'degree line of the scale', held='engraved')
    add('pitch_scale_ten', 'paint_red', B, lambda: cb(2404, 2434, -1.5, 1.5, -322.6, -322), [R0(0, 0, 298-10*i) for i in range(10)], 'line at every tenth degree, the first is blade angle zero', held='engraved')
    add('pitch_pointer', 'steel_yellow', B, lambda: C(K._one(K.prism([(2250, -12), (2380, -12), (2428, 0), (2380, 12), (2250, 12)], 3, -337)), cb(2250, 2262, -12, 12, -400, -337.05)), [R0(0, 0, 298)], 'pointer of the angle scale, on zero while the blade works', held='screwed to the switch bar')
    # guard rail round the man-hole on the blade side
    posts = [R0(0, 0, a) for a in (20, 70, 110, 160, 200, 250, 290, 340)]; h32 = [Location((880, 0, 0))*l for l in four(32)]
    add('hub_guard_post', 'steel_yellow', B, lambda: C(bore(K.plate(90, 90, 10, 8).moved(Location((880, 0, zp))), 10, h32, -2000.), cy(17, 465.5, zp+10, 880), *[K.bolt(10, 30).moved(Location((880+x, y, zp+10))) for x, y in ((-32, -32), (32, 32), (-32, 32), (32, -32))]), posts, 'post of the guard rail', held='four M10 in the web plate')
    for i, z in enumerate((zp+245, zp+473)): add(f'hub_guard_rail_{i+1}', 'steel_yellow', B, lambda z=z: C(*[bend(880+(0 if z > zp+300 else 32), 30, a0, a1, z+(17 if z > zp+300 else 0)) for a0, a1 in ((17, 163), (197, 343))]), what='guard rail round the opening to the blade, open on two sides', held='welded to the posts')
    sy = (-301, -200, -100, 0, 100, 200, 301); sx, sg = 880*math.cos(math.radians(20)), lambda y: 50*(1-(y/301)**2)      # from post to post, a loop round each
    add('hub_guard_strap', 'webbing', B, lambda: C(*[K._ext(K._face(K._poly([(sx+17.1, y, zp+h-sg(y)) for y in sy]+[(sx+17.1, y, zp+h+40-sg(y)) for y in sy[::-1]])), (4, 0, 0)) for h in (275, 430)], *[tb(21, 17.05, 40, zp+h).moved(Location((sx, q*301, 0))) for h in (275, 430) for q in (1, -1)]), [R0(0, 0, a) for a in (0, 180)], 'strap across the gap in the rail', held='loops round the posts')
    add('hub_tread_pad', 'paint_dark', B, lambda: K.plate(200, 150, 1.5, 18), [ba(a, r_, zp)*R0(0, 0, 90+rng.uniform(-3, 3)) for r_ in (1180, 1520) for a in range(8, 360, 24 if r_ < 1300 else 30) if min(abs(a-c) for c in (52, 139.5, 260, 322)) > (9 if r_ < 1300 else 7)], 'anti-slip pad', held='glued')
    add('hub_walk_line', 'label_yellow', B, lambda: tb(1010, 992, .6, zp), what='yellow line: end of the safe ground round the opening', held='paint')
    # a lid over one man-hole edge, hinged, stands open
    add('hub_manhole_lid', 'aluminium', B, lambda: K._one(sect(20, 690, -88, 88, zp+6, zp+11, 8)-[cb(150+130*i, 210+130*i, -40+260*j, 40+260*j, zp, zp+20) for i in range(3) for j in (-1, 0, 1)]), what='half lid of the man-hole, bolted down', held='hinges')
    # oil expansion tank with dipstick beside each drive, and its hose
    tk = [ba(a, 2050, zp) for a in (163, 197)]
    add('pitch_oil_tank', 'paint_blue', B, lambda: C(cb(-60, 60, -50, 50, 0, 10), K._one(K.rev([(0, 10), (52, 10), (55, 14), (55, 226), (50, 240), (20, 252), (0, 252)])-cy(13, 30, 239.9, 34, 0))), tk, 'oil expansion tank of the gearbox', held='four M8', coat=(.04, .16, .36))
    add('pitch_oil_stick', 'stainless', B, lambda: C(K._hexc(27, 14, 252), cy(4, 70, 266), Solid.make_torus(14, 3, Plane(origin=(0, 0, 349), z_dir=(1, 0, 0)))), tk, 'dipstick with ring', held='thread')
    add('pitch_oil_breather', 'plastic_red', B, lambda: K.rev([(0, 240), (13, 240), (13, 262), (17, 264), (17, 284), (0, 286)]).moved(Location((34, 0, 0))), tk, 'breather', held='thread')
    for k, (a, s) in enumerate(((163, -1), (197, 1))): add(f'pitch_oil_hose_{k+1}', 'hose_black', B, lambda a=a, s=s: K.hose([tuple((ba(a, 2050, zp)*Location((0, 0, 0))).position+Vector(*pol(a+s*90, 55.4, 0))+Vector(0, 0, 50)), tuple((ba(a, 2050, zp)).position+Vector(*pol(a+s*90, 110, 0))+Vector(0, 0, 50)), tuple((ba(a+s*5.4, 2062, zp+85)).position), *[tuple((ba(163-13 if s < 0 else 197+13, rc)*R0(0, 0, 180+67.5*s)*Location((q, 0, zp+165))).position) for q in (255, 162.6)]], 18), what='hose from the tank to the gearbox', held='screwed ends')
    # labels on drives, plates and boxes
    add('pitch_drive_sticker', 'label_yellow', B, lambda: K.label(80, 50), [t*R0(0, 0, 140)*Location((212, 0, zp-205+20))*R0(0, 90, 0)*R0(0, 0, 90+rng.uniform(-4, 4)) for t in D], 'oil label', held='glued')
    add('hub_web_label', 'label', B, lambda: K.label(150, 90), [ba(a, r, za-120-.0)*Location((0, 0, 0)) for a, r in ()] or [ba(37, 2440, zp+.0)*R0(0, 0, 97), ba(262, 1500, zp)*R0(0, 0, 80), ba(75, 1400, zp)*R0(0, 0, 172)], 'instruction label on the web plate', held='glued')
    # blind plugs between the glands of the cabinets, stickers in a crowd on their doors
    for x, w, n, gn in ((-300, 1000, 'axis', 8), (-1230, 640, 'battery', 5), (640, 700, 'field', 5)):
        A = [ra(60+120*i, x, 2000) for i in range(3)]
        add(f'pitch_{n}_blank', 'plastic_grey', rt, lambda: K._one(cy(13, 6)-cb(-9, 9, -1.5, 1.5, 3, 9)-cb(-1.5, 1.5, -9, 9, 3, 9)), [l*Location(((j-(gn-1)/2)*(w-220)/gn+dx, s*304, 620+dz))*R0(-90*s, 0, 0) for l in A for s in (1, -1) for j in range(gn) for dx, dz in ((0, 42), (0, -42)) if rng.random() < .8], 'blind plug in a spare hole', held='thread')
        add(f'pitch_{n}_sticker', 'label', rt, lambda: K.label(64, 24), [l*Location((rng.uniform(-w*.3, w*.3), rng.uniform(-80, 80), 5))*R0(180, 0, rng.uniform(-6, 6)) for l in A for _ in range(4)], 'bar code and test label', held='glued')
        add(f'pitch_{n}_earth', 'cable_yellow_green', rt, lambda w=w: K.cable([(w/2-20, 314.1, 852), (w/2-20, 352, 856), (w/2-24, 372, 910), (w/2-40, 330, 966), (w/2-40, 268, 975)], 9), A, 'earth wire from the cabinet to its frame', held='two lugs M10')
        add(f'pitch_{n}_earth_lug', 'copper', rt, lambda w=w: C(cb(w/2-30, w/2-10, 300, 306, 840, 876), rod_((w/2-20, 306, 852), (w/2-20, 314, 852), 9)), A, 'earth lug', held='M10')
    # inside wall of the casting: handholds, anchors, pads with cable clips, lamps round the way out through the nose
    Ri = RIN; inn = inner; ec = CAST['ecc']
    add('hub_nose_handhold', 'steel_yellow', rt, lambda: grip(420), [inn(a, -69)*Location((0, 0, 5.2))*R0(0, 0, 90) for a in range(0, 360, 40)], 'handhold round the way out through the nose', held='two M12')
    add('hub_wall_step', 'steel_yellow', rt, lambda: grip(360), [inn(60+120*i+9, b)*Location((0, 0, 3.8))*R0(0, 0, 90) for i in range(3) for b in (-61.5, -57.8, -53.9, -50.2, -46.5, -42.8, -39, 30, 34, 38, 42)], 'step on the inner wall of the hub', held='two M12')
    add('hub_wall_anchor', 'steel_yellow', rt, lambda: C(bore(K.plate(110, 110, 10, 12), 20, [Location((0, 0, 0))]), K.eyebolt(20).moved(Location((0, 0, 10)))), [inn(60+120*i+s*17, b) for i in range(3) for s in (1, -1) for b in (-50, 38)], 'anchor point for a harness', held='M20')
    nl = [inn(a, -61) for a in (30, 90, 150, 210, 270, 330)]
    add('hub_nose_lamp', 'plastic_grey', rt, lambda: K.lamp(640).moved(R0(180, 0, 0)*R0(0, 0, 90)).moved(Location((0, 0, 14))), nl, 'lamp near the nose', held='two brackets')
    add('hub_nose_lamp_lens', 'led', rt, lambda: K.lamp_lens(640).moved(R0(180, 0, 0)*R0(0, 0, 90)).moved(Location((0, 0, 14))), nl, 'lens of the lamp', held='clips')
    add('hub_nose_lamp_foot', 'galvanised', rt, lambda: C(*[cb(-30, 30, y-12, y+12, 5, 14) for y in (-200, 200)]), nl, 'bracket of the lamp', held='M10 in the casting')
    for i, (b, d, m) in enumerate(((-55.2, 20, 'cable_black'), (-55.75, 16, 'cable_grey'), (-56.2, 12, 'cable_yellow_green'))):
        add(f'hub_nose_cable_{i+1}', m, rt, lambda b=b, d=d: bend((Ri-16-d/2)*math.cos(math.radians(b)), d, 0, 352).moved(Location(((Ri-16-d/2)*math.sin(math.radians(b))-ec, 0, 0))*R0(0, 90, 0)), None, 'cable of the lamps and sensors round the nose', held='clips')
        add(f'hub_nose_cable_clip_{i+1}', 'plastic_black', rt, lambda d=d: C(K._one(tb(d/2+2.5, d/2+.02, 12).moved(R0(90, 0, 0)).moved(Location((0, 6, 0)))), cb(-6, 6, -6, 6, -d/2-16, -d/2-2)), [inn(a, b, 16+d/2) for a in range(5, 365, 15) if not 168 < a % 360 < 184 and a % 120 != 65], 'clip of the cable', held='M6 in the casting')
    add('hub_nose_box', 'plastic_grey', rt, lambda: K.junction_box(150, 336, 110), [inn(176, -55.7)], 'junction box of the lamps round the nose', held='four M8')
    add('hub_nose_box_supply', 'cable_black', rt, lambda: K.cable([tuple(inn(176, b, 40).position) for b in (-53, -44, -34)]+[tuple(ra(180, -1800, 3500, 560).position), tuple(ra(180, -1398, 2820, 470).position), tuple(ra(180, -1398, 2620, 420).position), tuple(ra(180, -1398, 2620, 338).position)], 20), None, 'supply cable of the nose lamps, from the battery cabinet', held='glands and clips')
    # things left behind: a coil of cable on a handhold, a bag, a tag
    coil = lambda: C(*[bend(150+7*((k*3) % 5), 11, 0, 359.9, 8+7*k, 8).moved(Location((3*(k % 3), 5*((k*2) % 3)-5, 0), (.9*((k % 3)-1), .8*((k % 2)-.5), 0))) for k in range(6)])
    co = [inn(60+17, 34, 0), inn(180-17, -46, 0)]
    add('hub_spare_coil', 'cable_black', rt, coil, co, 'coil of spare cable, tied to the wall', held='cable ties on a hook')
    add('hub_spare_coil_hook', 'stainless', rt, lambda: K._one(cb(110, 142, -12, 12, 2, 6)+rod_((126, 0, 5), (126, 0, 60), 4.5)+rod_((122, 0, 60), (200, 0, 64), 4.5)), co, 'hook of the coil', held='M8')
def egg():
    """spinner, outer skin as (x, radius) of an ellipse in front and a cylinder behind, and the outward normal"""
    a, r0, x0 = 4100., 5190., -1500.
    def at(x):
        if x >= x0: return r0, (0., 1.)
        c = (x0-x)/a; r = r0*math.sqrt(max(0., 1-c*c)); n = (-c/a, r/r0**2); q = math.hypot(*n); return r, (n[0]/q, n[1]/q)
    return at
def skin(x0, x1, a0, a1, t0, t1, n=14):
    """a sheet of the spinner between two stations and two angles, from t0 to t1 below the outer skin. Its profile is a true ellipse (the inner one within .3 mm of parallel at 40 mm): on a curve through points the kernel lost holes and left solids open"""
    from OCP.gp import gp_Pnt, gp_Dir, gp_Ax1, gp_Ax2, gp_Elips; from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    at = egg(); L = lambda p, q: [Edge.make_line((p[0], 0, p[1]), (q[0], 0, q[1]))] if math.dist(p, q) > 1e-6 else []
    def profile(t):
        def pt(x):
            r, (nx, nr) = at(x); x = x-nx*t; return (x, r-t if x >= -1500 else (5190-t)*math.sqrt(max(0., 1-((-1500-x)/(4100-t))**2)))
        p, q = pt(x0), pt(x1)
        if x0 >= -1500: return p, q, L(p, q)
        m = q if x1 < -1500 else (-1500., 5190.-t); el = gp_Elips(gp_Ax2(gp_Pnt(-1500, 0, 0), gp_Dir(0, -1, 0), gp_Dir(0, 0, 1)), 5190-t, 4100-t); an = lambda w: math.atan2((-1500-w[0])/(4100-t), w[1]/(5190-t))
        for g in (1, -1):
            e = Edge(BRepBuilderAPI_MakeEdge(el, *sorted((g*an(p), g*an(m)))).Edge()); ends = [(v.X, v.Z) for v in (e.start_point(), e.end_point())]
            if min(math.dist(ends[0], p), math.dist(ends[1], p)) < .01: return p, q, [e]+L(m, q)
        raise ValueError('spinner profile')
    (p, q, o), (u, v, i) = profile(t0), profile(t1)
    f = K._face(Wire(o+i+L(q, v)+L(p, u)).wrapped).Moved(R0(a0, 0, 0).wrapped); ax = gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0))
    return Solid(K._so((K.BRepPrimAPI_MakeRevol(f, ax, math.radians(a1-a0)) if a1-a0 < 359.9 else K.BRepPrimAPI_MakeRevol(f, ax)).Shape()))
def by6(c, l): return [(c, l[j::6]) for j in range(6) if l[j::6]]      # holes in six goes: of a hundred at once the kernel forgets some
def on(x, a, h=0.):
    """on the outer skin: z outwards, x along the round"""
    r, (nx, nr) = egg()(x); c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); n = (nx, -nr*s, nr*c); return Plane(origin=(x+n[0]*h, -r*s+n[1]*h, r*c+n[2]*h), x_dir=(0, -c, -s), z_dir=n).location
def outside(P, add, rng, b1):
    """what one sees of the hub from the air: panels with joints and screws, collars at the blades, hatches, numbers"""
    cb, cy, tb, C = K.cube, K.cyl, K.tube, K._all; R = 'rotor'; three = [R0(120*i, 0, 0) for i in range(3)]; bl = [t*b1 for t in three]; hole = 2660.; XN, XT, XR, XE = -4180., -5270., 2760., 3640.; g = .085    # joints: nose, tip, rear, edge; half gap in degrees = 7.5 mm
    # screws: along both sides of every joint. Each goes through its panel into a foot of the flanges behind it
    def free(x, a, m=60.):                                      # not in a blade opening or its collar
        p = on(x, a).position; return all((lambda v: v.Z < 0 or math.hypot(v.X, v.Y) > 2930+m)((l.inverse()*Location(p)).position) for l in bl)
    xs = [XN+110+330*j for j in range(40) if XN+110+330*j < XR-90]; clear = lambda x: not (-3825 < x < -3605 or 2455 < x < 2665)           # the frame rings stand there
    sx = [(x, 60*i+s*.62) for i in range(6) for x in xs for s in (1, -1) if free(x, 60*i) and clear(x)]+[(x, 60*i+30+s*.62) for i in range(6) for x in (XR+110+270*j for j in range(3)) for s in (1, -1)]
    ringn = lambda x: int(2*math.pi*egg()(x)[0]/340)
    for x in (XT-55, XT+55, XN-60, XN+60, XR-60, XR+60, XE-70): n = ringn(x); sx += [(x, 360*(j+.5)/n) for j in range(n) if free(x, 360*(j+.5)/n, 30) and abs((360*(j+.5)/n+15) % 30-15) > (.9 if x < XE-100 else 1.2)]
    sc = [on(x, a, -1) for x, a in sx]; m12 = cy(6.1, 70, -60)
    def through(x0, x1, a0=0, a1=360): return by6(m12, [on(x, a, -1) for x, a in sx if x0 < x < x1 and (a-a0) % 360 <= a1-a0])
    fb = [(i, on(x, 60*i, -82)*Location((18.8, 0, 0))*R0(0, 90, 0)) for i in range(6) for x in xs if free(x, 60*i, 130) and clear(x)]; fr = [(x, on(x, 360*(j+.5)/n, -88)*Location((0, 19, 0))*R0(-90, 0, 0)) for x, n in ((XN, 62), (XR, 84)) for j in range(n) if abs((360*(j+.5)/n+30) % 60-30) > .8]
    zt = 1330.
    def foot(a, r):
        """where a line parallel to the blade axis meets the skin"""
        z = 1200.
        for _ in range(40):
            p = (b1*Location(pol(a, r, z))).position; z += (egg()(p.X)[0]-math.hypot(p.Y, p.Z))*.9
        p = (b1*Location(pol(a, r, z))).position; return b1.inverse()*on(p.X, math.degrees(math.atan2(-p.Y, p.Z)), 9)
    fl = [foot(2+8*i, 2968) for i in range(45)]; m10 = cy(5.1, 60, -45)
    def collar_in(x0, x1, a0, a1): return by6(m10, [l for l in (b*q for b in bl for q in fl) if (lambda p: x0-30 < p.X < x1+30 and (math.degrees(math.atan2(-p.Y, p.Z))-a0+1) % 360 < a1-a0+2)(l.position)])
    hs = lambda t, a=352, b=272, h=9: Location((3200+a*math.cos(t), 0, 0))*R0(math.degrees(-math.asin(b*math.sin(t)/5190)), 0, 0)*Location((0, 0, 5190+h))
    ho = [R0(60+120*i, 0, 0) for i in range(3)]; h8 = [hs(math.pi*2*(j+.5)/24) for j in range(24)]; m8 = cy(4.1, 50, -40)
    sand = dict(fill=.285)                                      # panels are a sandwich: 5 mm of glass laminate outside and inside, 30 mm of foam (80 kg/m3) between; drawn as one body, weighed as (10*1700+30*80)/(40*1700)
    XD = 3470.                                                  # drain holes
    big = lambda: [cy(hole, 9000, -2000).moved(l) for l in bl]
    add('spinner_ring_edge', 'grp_cover', R, lambda: ringx([(3440, 5111), (3440, 5060), (3448, 5052), (3632, 5052), (3632, 5149.9), (3500, 5149.9), (3500, 5111)]), None, 'stiff edge of the spinner towards the nacelle: glass laminate round a foam core', open='turn', held='laminated in', fill=.35, holes=through(XE-100, XE))
    add('spinner_nose_tip', 'grp_cover', R, lambda: K._one(skin(-5599.9999, XT-6, 0, 360, 0, 40)-cy(8.2, 200, -5700).moved(R0(0, 90, 0))), None, 'round cap on the tip of the spinner', open='turn', held='ring of M12', **sand, holes=through(-9000, XT))
    add('spinner_tip_strap', 'grp_cover', R, lambda: skin(XT-80, XT+80, 0, 360, 40, 50, 6), None, 'strap behind the joint of the cap: both rings of screws are screwed into it', open='turn', held='laminated to the nose shell', holes=through(-9000, XT+100))
    add('spinner_tip_receptor', 'stainless', R, lambda: C(K.rev([(8.2, .1), (90, .1), (84, 9), (8.2, 12)]), K.bolt(16, 60, 'button').moved(Location((0, 0, 12)))), [Location((-5600, 0, 0))*R0(0, -90, 0)], 'lightning receptor on the tip', held='M16')
    add('spinner_nose_shell', 'grp_cover', R, lambda: skin(XT+6, XN-7, 0, 360, 0, 40), None, 'nose shell of the spinner', open='turn', held='two rings of M12', **sand, holes=through(XT, XN))
    for i in range(6):
        a0, a1 = 60*i+g, 60*i+60-g; b = bl[(i+1)//2 % 3]; hx = 60*(2*(i//2)+1)
        add(f'spinner_panel_{i+1}', 'grp_cover', R, lambda a0=a0, a1=a1, b=b: K._one(skin(XN+7, XR-7, a0, a1, 0, 40)-cy(hole, 9000, -2000).moved(b)), None, 'side panel of the spinner, goes round half a blade opening', open='turn', held='M12 along its joints', **sand, holes=through(XN, XR, a0, a1)+collar_in(XN, XR, a0, a1))
        add(f'spinner_rear_panel_{i+1}', 'grp_cover', R, lambda i=i: K._one(skin(XR+7, XE, 60*i-30+g, 60*i+30-g, 0, 40)-([K._ext(K._face(K._poly([(3200+330*math.cos(t), 250*math.sin(t), 4500) for t in [math.pi*2*j/28 for j in range(28)]])), (0, 0, 1500)).moved(R0(60*i, 0, 0))] if i % 2 else [])-[cy(20, 900, 4900).moved(Location((0, 0, 0), (60*i+s*18, 0, 0))*Location((XD, 0, 0))) for s in (1, -1)]), None, 'rear panel of the spinner', open='turn', held='M12 along its joints', **sand, holes=through(XR, XE, 60*i-30, 60*i+30)+([(m8, [R0(60*i, 0, 0)*l for l in h8])] if i % 2 else [])+collar_in(XR, XE, 60*i-30, 60*i+30))
        seg = ((XN+82, -3800), (-3632, 2480), (2640, XR-82)) if i % 2 else ((XN+82, -3800), (-3632, -3350), (2360, 2480), (2640, XR-82))         # between the frame rings
        ds = lambda i=i, seg=seg: [skin(x0, x1, 60*i-.083, 60*i+.083, 40, 118, 5) for x0, x1 in seg]; sh = lambda i=i: skin(XN+7.1, XR-7.1, 60*i-.083, 60*i+.083, 5, 40)
        add(f'spinner_joint_seal_{i+1}', 'rubber', R, lambda i=i, ds=ds, sh=sh: C(*ds(), *(sh() if i % 2 else sh()-cy(hole+20, 9000, -2000).moved(bl[(i//2) % 3])).solids()), None, 'gasket in the long joint between two panels', open='turn', held='glued', holes=by6(cy(6.1, 60, -58), [l for j, l in fb if j == i]))
    for n, x, h, t in (('nose', XN, 6.9, 128), ('tip', XT, 5.9, 40), ('rear', XR, 6.9, 128)): add(f'spinner_ring_seal_{n}', 'rubber', R, lambda x=x, h=h, t=t: skin(x-h, x+h, 0, 360, 5, t, 4), None, 'gasket in the round joint', open='turn', held='glued', holes=by6(cy(6.1, 60, -58), [l for q, l in fr if q == x]))
    for i in range(6):                                          # flanges inside, on both sides of every long joint
        seg = ((XN+82, -3800), (-3632, 2480), (2640, XR-82)) if i % 2 else ((XN+82, -3800), (-3632, -3350), (2360, 2480), (2640, XR-82))
        k = lambda i=i, seg=seg: [skin(x0, x1, 60*i+s*.084-(.126 if s < 0 else 0), 60*i+s*.084+(.126 if s > 0 else 0), 40, 120, 8) for x0, x1 in seg for s in (1, -1)]+[skin(x0, x1, 60*i+(.211 if s > 0 else -.85), 60*i+(.85 if s > 0 else -.211), 40, 50, 8) for x0, x1 in seg for s in (1, -1)]+[skin(XR+82, 3498, 60*i+29.15, 60*i+30.85, 40, 50)]
        add(f'spinner_joint_flange_{i+1}', 'grp_cover', R, lambda k=k: C(*k()), None, 'flanges of two panels, back to back, each with a foot for the screws of its panel; strap behind the joint of the rear panels', open='turn', held='laminated on, bolted together', holes=by6(cy(6.1, 60, -58), [l for j, l in fb if j == i])+by6(m12, [on(x, a, -1) for x, a in sx if XN < x < 3500 and min(abs((a-60*i+180) % 360-180), abs((a-60*i-30+180) % 360-180) if x > XR else 9) < 1.3]))
    # the skin stands at 42 degrees at the nose joint: 5.8 mm along the shaft are 8.6 mm of flange there
    for n, x, w in (('nose', XN, 12.8), ('rear', XR, 19.)): add(f'spinner_ring_flange_{n}', 'grp_cover', R, lambda x=x, w=w: C(*[skin(*sorted((x+s*7, x+s*w)), 0, 360, 40, 130, 3) for s in (1, -1)], *[skin(*sorted((x+s*(w+.1), x+s*80)), 0, 360, 40, 50, 3) for s in (1, -1)]), None, 'flanges of the round joint, back to back, with feet for the screws of the panels', open='turn', held='laminated on, bolted together', holes=by6(cy(6.1, 60, -58), [l for q, l in fr if q == x])+through(x-61, x+61))
    add('spinner_screw', 'stainless', R, lambda: K._one(K.rev([(0, -49), (6, -49), (6, 2.2), (11.5, 2.2), (9.6, 6.6), (5, 8.2), (0, 8.2)])-K._hex(7, 6, 4)), [l*R0(0, 0, rng.uniform(0, 60)) for l in sc], 'M12 of the spinner panels', open='gap', held='insert in the flange')
    add('spinner_screw_washer', 'plastic_grey', R, lambda: K.rev([(6.2, 0), (17, 0), (15, 2.2), (6.2, 2.2)]), [l*Location((0, 0, 0)) for l in sc], 'sealing washer under a panel screw', open='gap', held='under the head')
    add('spinner_flange_bolt', 'stainless', R, lambda: K.bolt(12, 56), [l*R0(0, 0, rng.uniform(0, 60)) for _, l in fb+fr], 'M12 through two panel flanges', open='gap', held='nut')
    add('spinner_flange_nut', 'stainless', R, lambda: C(K.washer(12), K.nut(12).moved(Location((0, 0, 2.05)))), [l*Location((0, 0, -37.7))*R0(180, 0, 0) for _, l in fb+fr], 'nut with washer on the inside of the spinner', open='gap', held='thread')
    # collar at each blade: flared skirt, belt of blocks, brush, dark gap of 15 mm to the blade
    blk = 40; SK = [(2925, 300), (2800, zt), (2735, zt), (2735, zt-30), (2767, zt-30), (2891, 300)]
    bb = [ba(9*i+a, 2745) for i in range(blk) for a in (-2.6, 2.6)]
    body = lambda t=0: skin(-5000, 3600, 0, 360, t, 2500, 14)
    add('spinner_collar', 'grp_cover', R, lambda: K._one(K.rev(SK)-body(0).moved(b1.inverse())), bl, 'collar round the blade root, stands flat while the spinner is round', open='gap', held='screwed and glued to the spinner', **sand, holes=[(cy(8, 12, zt-8.3), bb)])
    add('spinner_collar_foot', 'grp_cover', R, lambda: K._one((tb(3010, 2790, 1500, 100) & skin(-4000, 3300, -60, 60, -9, 0).moved(b1.inverse()))-K.rev([(0, 300), (2925, 300), (2800, zt), (0, zt)])), bl, 'flange of the collar on the spinner', open='gap', held='M10 all round', holes=by6(m10, fl))
    add('spinner_collar_screw', 'stainless', R, lambda: K.bolt(10, 40, 'button'), [b*l for b in bl for l in fl], 'M10 of the collar foot', open='gap', held='insert')
    def rib(): return K._ext(K._face(K._poly([(2735, -9, zt-31), (2700, -9, zt-31), (2700, -9, zt-60), (2755, -9, zt-240), (2779, -9, zt-240)])), (0, 18, 0))
    add('spinner_collar_rib', 'grp_cover', R, rib, [b*R0(0, 0, 9*i+4.5) for b in bl for i in range(blk)], 'rib under the belt', open='gap', held='laminated on')
    add('spinner_collar_ring', 'aluminium', R, lambda: K.rev([(2687, zt-30), (2734.5, zt-30), (2734.5, zt), (2800, zt), (2800, zt+8), (2687, zt+8)]), bl, 'ring that carries the belt and the brush', open='gap', held='M12 in the collar', holes=[(cy(8.1, 12, zt-2), bb)])
    rad = lambda r: [(r*math.cos(math.radians(t)), r*math.sin(math.radians(t))) for t in (-4.15, -2.8, -1.4, 0, 1.4, 2.8, 4.15)]
    def block():
        s = K.prism(rad(2795)+rad(2703)[::-1], 118, zt+8)
        return K._one(s-K.prism(rad(2835)+rad(2779)[::-1], 40, zt+92)-cb(2735, 2825, -70, 70, zt+38, zt+62)-[cy(q, 200, z, *pol(a, 2745, 0)[:2]) for a in (-2.6, 2.6) for q, z in ((13, zt+110), (8.2, zt-20))])
    add('spinner_belt_block', 'paint_white', R, block, [b*R0(0, 0, 9*i) for b in bl for i in range(blk)], 'block of the belt round the blade root: carries the rain seal, comes off one by one', open='gap', held='two M16', fill=.217)          # glass laminate, 1700 kg/m3; the paint is counted as steel
    add('spinner_belt_bolt', 'zinc_flake', R, lambda: K.bolt(16, 118, 'socket'), [b*ba(9*i+a, 2745, zt+110) for b in bl for i in range(blk) for a in (-2.6, 2.6)], 'M16 of a belt block', open='gap', held='ring')
    add('spinner_belt_grip', 'paint_dark', R, lambda: C(*[cb(2735.1, 2792, s*50-5, s*50+5, zt+44, zt+56) for s in (1, -1)], cb(2792, 2801, -55, 55, zt+44, zt+56)), [b*R0(0, 0, 9*i) for b in bl for i in range(blk)], 'grip in the block', open='gap', held='two screws')
    add('spinner_belt_joint', 'rubber', R, lambda: K.prism([pol(a, r, 0)[:2] for a, r in ((4.17, 2711), (4.17, 2781), (4.83, 2781), (4.83, 2711))], 84, zt+8), [b*R0(0, 0, 9*i) for b in bl for i in range(blk)], 'rubber between two blocks', open='gap', held='pressed in')
    def tufts():
        q = []
        for i in range(24): q += [pol(.375*i+.02, 2650+4*((i*7) % 3), 0)[:2], pol(.375*i+.3, 2651+5*((i*5) % 3), 0)[:2], pol(.375*i+.36, 2667, 0)[:2]]
        return K.prism(q+[pol(a, 2702.5, 0)[:2] for a in (8.98, 6, 3, .02)], 22, zt+60)
    add('spinner_brush', 'plastic_black', R, tufts, [b*R0(0, 0, 9*i) for b in bl for i in range(blk)], 'brush strip: leaves 15 mm to the blade, which turns', open='gap', held='slides into the block')
    add('spinner_rain_lip', 'rubber', R, lambda: K.rev([(2702.5, zt+90), (2702.5, zt+118), (2675, zt+126), (2657, zt+140), (2653, zt+138), (2669, zt+118), (2685, zt+110), (2685, zt+90)]), bl, 'rain lip over the brush', open='gap', held='clamped in the blocks')
    # rain ring on the blade is the blade builder's; two crew hatches, dark and oval, the third opening is closed with a plain cover
    ov = lambda a, b, r0, r1: K._ext(K._face(K._poly([(3200+a*math.cos(t), b*math.sin(t), 4500) for t in [math.pi*2*j/40 for j in range(40)]])), (0, 0, 1500)) & skin(2700, 3630, -10, 10, -r1, -r0)
    add('spinner_hatch_lid', 'paint_dark', R, lambda: K._one(ov(322, 242, -12, 14)), ho, 'crew hatch in the spinner', open='gap', held='hinges and four turn locks', fill=.217)
    add('spinner_hatch_frame', 'aluminium', R, lambda: K._one(ov(372, 292, 0, 9)-ov(331, 251, -40, 40)), ho, 'frame of the crew hatch', open='gap', held='24 screws', holes=[(m8, h8)])
    add('spinner_hatch_seal', 'rubber', R, lambda: K._one(ov(329, 249, -30, 2)-ov(323, 243, -60, 40)), ho, 'seal of the crew hatch', open='gap', held='glued into the frame')
    add('spinner_hatch_screw', 'stainless', R, lambda: K.bolt(8, 26, 'button'), [h*l for h in ho for l in h8], 'M8 of the hatch frame', open='gap')
    add('spinner_hatch_hinge', 'stainless', R, lambda: K.hinge(110), [h*ra(2.95, 3200+s*110, 5190+10)*R0(0, 0, 90) for h in ho for s in (1, -1)], 'hinge of the crew hatch', open='gap', held='six M8')
    add('spinner_hatch_handle', 'steel_yellow', R, lambda: K.handle(180), [h*ra(-1.4, 3200, 5190+13)*R0(0, 0, 0) for h in ho], 'handle of the crew hatch', open='gap', held='two M10')
    add('spinner_hatch_lock', 'stainless', R, lambda: K._one(K.rev([(0, 0), (26, 0), (26, 5), (22, 8), (0, 8)])-cb(-14, 14, -3, 3, 4, 20)), [h*hs(t, 270, 190, 14) for h in ho for t in (.7, 2.44, 3.84, 5.58)], 'turn lock of the crew hatch', open='gap', held='nut behind the lid')
    add('spinner_drain', 'stainless', R, lambda: K._one(K.rev([(17, -44), (19.5, -44), (19.5, 0), (34, 0), (32, 4), (17, 5)])), [on(XD, 60*i+s*18, 0) for i in range(6) for s in (1, -1)], 'drain hole with its bush at the lowest edge', open='gap', held='glued in')
    # lifting points, numbers, rain lip at the rear
    lp = [on(x, 60*i+a, 0) for i in range(6) for x, a in ((-3900, 12), (-3900, 48), (3300, 24), (3300, -24))]
    add('spinner_lift_cup', 'stainless', R, lambda: K._one(K.rev([(0, 0), (62, 0), (60, 5), (0, 6)])), lp, 'plate of a lifting point', open='gap', held='four countersunk screws, M20 insert')
    add('spinner_lift_plug', 'plastic_red', R, lambda: K.rev([(0, 6), (17, 6), (15, 11), (0, 12)]), lp, 'plug in the thread of a lifting point', open='gap', held='thread')
    for i in range(3):
        def num(i=i):
            f = Text(str(i+1), 820, font_path=FONT, align=(Align.CENTER, Align.CENTER)); s = extrude(f, 600).moved(Location((0, 0, 4700))); return K._one((s & tb(5191.4, 5190.4, 2400, -1200).moved(R0(0, 90, 0))))
        add(f'spinner_number_{i+1}', 'paint_dark', R, num, [R0(120*i+s*42, 0, 0)*Location((-100, 0, 0))*(R0(0, 0, 0) if s > 0 else R0(0, 0, 180)) for s in (1, -1)], f'number of blade {i+1}, painted beside it', open='gap', held='paint')
