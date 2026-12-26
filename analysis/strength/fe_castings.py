#!/usr/bin/env python3
"""Finite elements of what a hand formula does not fit: hub casting, bedplate, tower top. The solids are the ones crew/hub.py, crew/yaw.py and crew/tower.py draw, without the small bolt holes; quadratic tetrahedra (gmsh), linear elastic, solved by tet10.py (one case again by CalculiX as a check).
Loads are put on as unit cases on the machined faces; the time series are run over the unit stresses afterwards by castings.py.
   python fe_castings.py meta                         here: frames, weights and boxes of the parts as drawn -> fe_meta.json
   python fe_castings.py hub|bedplate|towertop size=130 [wall=45] [plate=1] [ring=0] [ribs=0] [ccx=1]     on the farm -> analysis/work/fe/TAG.npz
   bash farm_fe.sh                                    sends all of them;   python fe_castings.py take: the hottest nodes -> fe_*.json"""
import sys, os, json, time, fnmatch; from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np, tet10
RHO = dict(hub=7100., bedplate=7100., towertop=7850.); EN = dict(hub=(169e9, .275), bedplate=(169e9, .275), towertop=(210e9, .3))       # EN-GJS-400-18-LT, EN 1563, and S355, from memory
PART = dict(hub='hub.hub_casting', bedplate='yaw.bedplate', towertop='tower.tower_top_flange'); META = HERE / 'fe_meta.json'; OUT = ROOT / 'analysis/work/fe'
RIBBED = ('bedplate_rib_*', 'bedplate_door_rim', 'window_rim', 'flank_rib', 'belly_rib', 'foot_gusset', 'nose_flange_gusset')
def meta():
    import geo; R = np.linalg.inv(geo.frame('rotor')); T = geo.table(); r = T.get('hub.pitch_web_plate'); web = json.loads(META.read_text())['web']          # the drawn plate has been cut into four sheets since: the round plate of before is kept as the variant that is computed
    if r: V = geo.mesh('hub.pitch_web_plate')[0]; web = dict(at=[(R @ np.array(q)).tolist() for q in r['matrices']], hole=float(np.hypot(V[:, 0], V[:, 1]).min()), z=float(V[:, 2].mean()))
    o = dict(shaft=(np.linalg.inv(geo.frame('nacelle')) @ geo.frame('nacelle_shaft')).tolist(), web=web, part={k: dict(mass=round(float(geo.mass_cg(n)[0])), box=geo.own(n).round(3).tolist()) for k, n in PART.items()}, tower_top=geo.TOP)
    META.write_text(json.dumps(o, indent=1)); print({k: v for k, v in o['part'].items()})
def with_ring(s, P, how='1', rear='', web=46.):
    """the outer ring of each pitch bearing, 120 studs hold it down: it keeps the boss round. Loads go in at its top"""
    from build123d import Solid, Plane; cyl = lambda r, h, o, z: Solid.make_cylinder(r, h, Plane(origin=tuple(o), z_dir=tuple(z))); ro, ri = P.pb_pcd / 2 + 240, P.pb_pcd / 2 + 5; h = P.pb_h - 60 + 2
    for i in range(3):
        a, c = np.radians(120 * i), np.radians(P.cone); Z = np.array([-np.sin(c), -np.sin(a) * np.cos(c), np.cos(a) * np.cos(c)]); o = Z * (P.hub_r - P.pb_h - 2); s = s + (cyl(ro, h, o, Z) - cyl(ri, h, o, Z) - (cyl(P.pb_pcd / 2 + float(how[5:]), 7, o, Z) if how.startswith('drawn') and float(how[5:]) > 5 else cyl(1, 1, o, Z)))
        if how in ('inner', 'disc', 'true'): s = s + (cyl(ri + 1, h, o, Z) - cyl(P.pb_pcd / 2 - 260, h, o, Z))                       # the moving ring too, as if the balls were welded: too stiff
        if how.startswith('drawn'):                                      # drawn55: as in crew/hub.py, the moving ring 40 mm clear of the casting and 10 mm of the outer ring, joined to it only at the two rows of balls; the outer ring sits on the casting from 55 mm outside the ball circle on, where the studs press it down (drawn5: with its whole face). 'true' welds the moving ring to the casting, where it makes a false corner at the edge of the bore that decided every life
            rp = P.pb_pcd / 2; s = s + (cyl(rp - 5, h - 42, o + Z * 42, Z) - cyl(rp - 260, h, o + Z * 40, Z))
            for z_ in (-130, -246): s = s + (cyl(rp + 6, 40, Z * (P.hub_r + z_ - 20), Z) - cyl(rp - 6, 60, Z * (P.hub_r + z_ - 30), Z))
        if how == 'disc': s = s + cyl(P.pb_pcd / 2 - 250, 100, o, Z)                                                      # and a full disc of 100 mm in it, for web plate and blade root: far too stiff
        if how == 'true' or how.startswith('drawn'): zf = P.hub_r - P.pb_h; s = s + (cyl(2620, 1300, o + Z * (h - 1), Z) - cyl(2500, 1400, o + Z * (h - 2), Z)) + (cyl(3040 if web > 0 else 601, max(web, 1), Z * (zf - 889), Z) - cyl(602 if web <= 0 else 600, max(web, 1) + 14, Z * (zf - 895), Z))      # 1.3 m of blade root, 120 mm of laminate, and the web plate from wall to wall (web=: its thickness, 46 as first drawn)
    if rear: x = P.hub_r - (P.shaft_flange_t - 200); s = s + (cyl(2450, 300, (x - .5, 0, 0), (1, 0, 0)) + cyl(1885, 2300, (x, 0, 0), (1, 0, 0)) - cyl(1665, 2400, (x - 1, 0, 0), (1, 0, 0)))      # shaft flange and 2 m of shaft in place of a rigid wall
    return max(s.solids(), key=lambda b: b.volume)
def proposal_hub(m, q):
    """a hub of our own shape after the drawing in crew/hub.py (casting), [mm]: R: outside radius of the ball (free up to 5000 between the blades); wall; g: rounding between ball and boss; ecc: the hollow moved forward by so much, which makes the wall between bosses and shaft thicker by it and the front thinner; collar: a ring inside round every blade bore, so deep, cw wide; plate: a cast plate across every bore, man: its manhole;
    front: radius of the opening in the nose; flat: the hollow ends in a flat face so far in front of the middle, which leaves a thick nose; back: thickness of the wall at the shaft"""
    import math; from build123d import Solid, Plane, Location, Vector, Edge, Wire; P, K, R0 = m.P, m.K, m.R0; f = lambda k, d: float(q.get(k, d)); R = f('R', 4400); Ri = R - f('wall', 70); ecc, collar, cw, pl, man = f('ecc', 0), f('collar', 0), f('cw', 180), f('plate', 0), f('man', 1000); cb, cy = K.cube, K.cyl
    zr = P.hub_r - P.pb_h; ro = P.pb_pcd / 2 + 240; sf = P.hub_r - (P.shaft_flange_t - 200); arms = [R0(120 * i, 0, 0) * R0(0, -P.cone, 0) for i in range(3)]; big = lambda a: max(a.solids(), key=lambda b: b.volume)
    ball = lambda r, x=0.: Solid.make_sphere(r, Plane(origin=(x, 0, 0), z_dir=(1, 0, 0), x_dir=(0, -math.sin(math.radians(60)), math.cos(math.radians(60)))), -90, 90)
    def boss():
        g = f("g", 220); zc = math.sqrt((R + g)**2 - (ro + g)**2); c = Vector(ro + g, 0, zc); e = c * (R / (R + g)); mid = c + (Vector(ro, 0, zc) - c + e - c).normalized() * g; p = lambda r, z: (r, 0, z); a = Edge.make_line
        l = [a(p(2640, 2300), p(2640, zr)), a(p(2640, zr), p(ro, zr)), a(p(ro, zr), p(ro, zc)), Edge.make_three_point_arc(p(ro, zc), mid, e), a(e, p(e.X - 60, e.Z - 40)), a(p(e.X - 60, e.Z - 40), p(2640, 2300))]
        return Solid(K._so(K.BRepPrimAPI_MakeRevol(K._face(Wire(l).wrapped), K.gp_Ax1(K.gp_Pnt(0, 0, 0), K.gp_Dir(0, 0, 1))).Shape()))
    o = ball(R)
    for b in arms: o = o + boss().moved(b)
    rg = math.sqrt(R * R - (sf - 950)**2); o = o + m.ringx([(sf - 1200, 1000), (sf, 1000), (sf, 2180), (sf - 950, rg + 2), (sf - 1200, 1500)]) - cb(sf, sf + 3000, -9000, 9000, -9000, 9000)
    core = ball(Ri, -ecc) & cb(-f('flat', 9000), sf - f('back', 190), -9000, 9000, -9000, 9000)
    if f('tip', 0):                                                     # tip=mm: the outer side of the ring in each blade bore is a cone that points at the hub centre, square to the hollow, instead of a cylinder that meets it at 45 degrees; tip: width at its free end. Cut out of the core: added to the shell, the library loses the hollow
        from OCP.BRepBuilderAPI import BRepBuilderAPI_NurbsConvert as NC      # as an exact cone it is silently not cut
        for b in arms: r0, z = ro - 250, math.sqrt(Ri**2 - (ro - 250)**2) - collar; t = r0 + f('tip', 0); k = (z + collar + 200) / z; v0 = core.volume; core = core - Solid(NC((Solid.make_cone(t, t * k, z * (k - 1), Plane((0, 0, z))) - cy(r0 - 10, 2000, z - 10)).wrapped).Shape()).moved(b); assert v0 - core.volume > 1e9, 'the ring was not cut out of the core'
    s = o - core; s = s - cy(1330, 700, sf - 600).moved(R0(0, 90, 0))
    for b in arms:
        if collar and not f('tip', 0): z = math.sqrt(Ri**2 - (ro - 250)**2); s = s + ((cy(ro - 250 + cw, collar + 60, z - collar) - cy(ro - 260, collar + 80, z - collar - 10)).moved(b) & ball(R - 20))
        s = s - cy(ro - 250, 2500, 2600 if not collar else 1500).moved(b) if not pl else s - cy(ro - 250, 2500, math.sqrt(Ri**2 - (ro - 250)**2) + 20).moved(b)
        if pl: z = math.sqrt(Ri**2 - (ro - 250)**2) - pl + 20; s = s + (cy(ro - 200, pl, z) - cy(man / 2, 3 * pl, z - pl)).moved(b)
    s = big(s - cy(f('front', 1150), 2100, -4600).moved(R0(0, 90, 0)))
    if 'round' in q:                                                    # round=150:100 radius where the rings leave the hollow, and where the hollow meets its flat front face and the back wall
        def on(e): p = np.array([tuple(e.position_at(u)) for u in np.linspace(.02, .98, 9)]); return e.length > 50 and abs(np.linalg.norm(p + [ecc, 0, 0], axis=1) - Ri).max() < 3 and np.linalg.svd(p[:, 1:])[1][1] > 50, np.ptp(p[:, 0]) < 1      # not the seam of the ball, which runs in one plane with the shaft
        H = [(e, *on(e)) for e in s.edges()]; a, c_ = [float(v) for v in q['round'].split(':')]; r_, c2 = [e for e, h, l in H if h and not l], [e for e, h, l in H if h and l]; assert len(r_) == 3 and len(c2) >= 2, (len(r_), len(c2)); s = big(s.fillet(a, r_)); H = [(e, *on(e)) for e in s.edges()]; s = big(s.fillet(c_, [e for e, h, l in H if h and l])); assert s.is_valid; print(f'  hollow rounded: rings {a:.0f}, flat face and back wall {c_:.0f}')
    print('  proposal', f'{s.volume / 1e9 * RHO["hub"] / 1e3:.1f} t', flush=True); return s
def proposal(m, q):
    """a bedplate of our own shape, drawn with the tools of crew/yaw.py [mm]: r0 radius of the tube at the nose, t wall at the foot, tn at the nose (growing from the middle of the bend), webs=.33,.66 cross walls (share of the bend from the foot), wt their thickness, man their manhole,
    open=u:v:length:width:rim,...   oval openings; u round the tube (0 belly, .25 port, .5 crown, .75 starboard), v along it (0 nose, 1 foot), rim: how much thicker the edge is, 180 mm wide; spin=90 turns them"""
    import math; from build123d import Plane, Location, Circle, loft, extrude, Solid, Pos; f = lambda k, d: float(q.get(k, d)); m.R0 = f('r0', 2200); m._body.cache_clear(); m._surf.cache_clear(); m._grid.cache_clear(); t, tn, man = f('t', 110), f('tn', 150), f('man', 1100); WT = [float(a) for a in str(q.get('wt', 80)).split(',')]; n = 9; ZB = m.ZB; J = [float(a) for a in q['joint'].split(':')] if 'joint' in q else None      # joint=face:ri:ro:bi:bo:tb:run  the nose with its cone and the narrowing end of the bedplate, one body, as if the studs never let go; loads enter at the front of the nose tube
    J2 = J[7:] if J else []                                              # and :ni:no:re:tn  two circles of studs: the nose ends in a ring out to re, tn thick, its cone (ni to no) between the circles
    if J: m.p0 = (m.SH * m.Loc((J[0], 0, 0))).position
    p0 = m.p0
    if J: arc_ = math.pi / 2 * (abs(p0.X) + abs(p0.Z - ZB)) / 2; wr = J[6] / arc_; w0 = f('hold', 0) / arc_; n = 25      # hold: so far behind the joint face the tube keeps its size: room for the tensioner on the outer nuts
    def station(w):                                                      # w 0 nose, 1 foot
        u = w * math.pi / 2; x = p0.X * (1 - math.sin(u)); z = ZB + (p0.Z - ZB) * math.cos(u); tx, tz = -p0.X * math.cos(u), -(p0.Z - ZB) * math.sin(u); r = m.R0 + (m.R1 - m.R0) * w**1.15; k = min(1., max(0., w - w0) / wr) if J else 1.; k = k * k * (3 - 2 * k); return Plane(Location((x, 0, z), (0, 90 + math.degrees(math.atan2(-tz, tx)) + m.P.tilt * (1 - w), 0))), J[4] + (r - J[4]) * k if J else r, max(t + (tn - t) * max(0., 1 - 2 * w), (J[4] - J[3]) * (1 - k) if J else 0)
    if J and f('long', 0):                                               # the tube begins with the very circle on which the turned ring ends, square to the shaft (as in crew/yaw.py tube_new): skins that nearly lay in each other were what no mesher took. The inside runs 30 past both ends, else nothing is cut out
        z0 = J[5] + f('long', 0) + 25; ax_ = m.SH * m.Loc((J[0], 0, 0), (0, 90, 0)); end = lambda z, r: (Plane(ax_ * m.Loc((0, 0, z))) * Circle(r)).face(); rod = Solid.make_cylinder(J[4], z0, Plane(m.SH * m.Loc((J[0], 0, 0), (0, 90, 0))))
        for ns in (10, 7, 11, 8, 14):                                    # with some counts of sections the bent body does not join anything put on its end, and no error is given: a rod on the end shows it by the weight
            st = [station(float(w)) for w in np.linspace(z0 / arc_, 1, ns)[1:]]; out = loft([end(z0, J[4])] + [(p * Circle(a)).face() for p, a, _ in st])
            if abs(sum(b.volume for b in (rod + out).solids()) / (rod.volume + out.volume) - 1) < .002: break
        else: raise RuntimeError('no count of sections gives a tube that joins')
        pl, r, w = st[-1]; inn = loft([end(z0 - 30, J[3]), end(z0, J[3])] + [(p * Circle(a - b)).face() for p, a, b in st] + [(Plane(pl.location * m.Loc((0, 0, 30))) * Circle(r - w)).face()]); s = out - inn; F, ri, ro, bi, bo, tb = J[:6]; ni, no, re, tn_ = J2
        import nose_shape as NS; s1, inner, big_, bigi, co, *seat = (float(a) for a in q['cone'].split(':')); pts = [(r, 0, s_) for r, s_ in NS.outline(face=F, s1=s1, inner=inner, big=big_, bigi=bigi, co=co, seat=seat, ri=ri, re=re, no=no, tn=tn_, tb=tb, bi=bi, bo=bo, long=f('long', 0), fine=f('smooth', 0), front=[tuple(float(a) for a in c.split(':')) for c in q['front2'].split(',')] if 'front2' in q else (), bore=f('nb', 1000))]
        from build123d import revolve, Axis, make_face, Polyline; top = max(p[2] for p in pts); i_ = next(j for j, p in enumerate(pts) if abs(p[2] - top) < 1e-6); turn = lambda L, a, g=90: revolve(make_face(Polyline((0, 0, L[0][2] - a), (L[0][0], 0, L[0][2] - a), *L[0 if a else 1:], (0, 0, L[-1][2]), close=True)), Axis.Z, 360).moved(m.SH * m.Loc((0, 0, 0), (0, 90, 0)) * m.Loc((0, 0, 0), (0, 0, g)))
        for g in (75, 120, 200, 90, 40):                                 # where the seams of ring and tube lie to each other decides whether the two join; no error is given, so the weight tells
            a_, b_ = turn(pts[:i_ + 1], 0, g), turn(pts[i_ + 1:][::-1], 50, g + 15); big_1 = lambda q_: max(q_.solids(), key=lambda b: b.volume) if q_.solids() else None; want = s.volume + a_.volume - turn(pts[i_ + 1:][::-1], 0, g).volume      # outer bodies first, then both bores
            whole = big_1(a_ + out)
            if whole is None or abs(whole.volume / (a_.volume + out.volume) - 1) > .005: continue
            bored = big_1(whole - b_); bored = bored and big_1(bored - inn)
            if bored is not None and abs(bored.volume / want - 1) < .02: break
        else: raise RuntimeError('nose and tube did not join')
        s = bored; print(f'  tube from {ns} sections, seam at {g}, with the nose {s.volume * 7.1e-9:.1f} t of {want * 7.1e-9:.1f}', flush=True)
    else: st = [station(i / (n - 1)) for i in range(n)]; out = loft([(pl * Circle(r)).face() for pl, r, _ in st]); inn = loft([(pl * Circle(r - w)).face() for pl, r, w in st]); s = out - inn
    for nr, v in enumerate([float(a) for a in q.get('webs', '').split(',') if a]):      # wt=50,120: one thickness for each cross wall
        wt = WT[min(nr, len(WT) - 1)]
        pl, r, w = station(1 - v); up = f('bore', 0) and v > .55; web = extrude(pl * (Circle(r - w / 2) if up else Circle(r - w / 2) - Circle(man / 2)), wt / 2, both=True)
        if up and 'brim' in q:                                           # brim=outside radius:length  a ring round the bore, square to the cross wall
            br, bl = (float(a) for a in q['brim'].split(':')); d_ = np.array([math.cos(math.radians(m.P.tilt)), 0, -math.sin(math.radians(m.P.tilt))]); n_ = np.array(tuple(pl.z_dir)); c_ = np.array(tuple(pl.origin)); p_ = np.array(tuple(p0)); p_ = p_ + d_ * ((c_ - p_) @ n_) / (d_ @ n_); web = web + Solid.make_cylinder(br, bl, Plane(origin=tuple(p_ - n_ * bl / 2), z_dir=tuple(n_)))
        if up: web = web - Solid.make_cylinder(f('bore', 0) / 2, 9000, Plane(origin=tuple(p0), z_dir=(math.cos(math.radians(m.P.tilt)), 0, -math.sin(math.radians(m.P.tilt)))))      # manhole in line with the bore of the shaft
        if 'lines' in q:                                                 # a hole for the hub cables to port, one for grease and signal to starboard, against the wall
            for d, sy in ((150, 1), (90, -1)):
                if q['lines'] == '2' and sy < 0: from build123d import SlotOverall; web = web - extrude(pl * Pos(0, sy * (r - w - 60 - 30 - 60)) * SlotOverall(210, 60), wt, both=True)      # grease and signal lines side by side
                else: web = web - extrude(pl * Pos(0, sy * (r - w - 60 - d / 2 - 120)) * Circle(d / 2), wt, both=True)
        s = s + web
    cuts = []
    for o in [a for a in q.get('round', '').split(',') if a]:            # round holes by place: x:z:side:diameter:rim, side 1 port, -1 starboard
        from scipy.optimize import minimize; x, z, sd, d, rim = (float(a) for a in o.split(':')); g = lambda c: float(np.hypot(*(np.array([(P_ := m.at(c[0], c[1]).position).X, P_.Z]) - (x, z)))); c = minimize(g, (.5 - .25 * sd, .8), method='Nelder-Mead', options=dict(xatol=1e-4, fatol=1)).x; print('  hole', o, 'at u, v', c.round(3), 'misses by', round(g(c)), 'mm', flush=True)
        l = m.at(c[0], c[1]); w = station(min(1., max(0., c[1])))[2]; e = max(60., .4 * d); s = s + Solid.make_cylinder(d / 2 + e, w * 1.2 + rim, Plane(origin=(0, 0, -w * .6))).moved(l) if rim else s; cuts.append(Solid.make_cylinder(d / 2, 1200, Plane(origin=(0, 0, -500))).moved(l))
    for o in [a for a in q.get('open', '').split(',') if a]:
        u, v, L, W, rim = (float(a) for a in o.split(':')); w = station(v)[2]; l = m.at(u, v, 0, f('spin', 0)); s = s + m.prism(m.oval(L + 360, W + 360), w * .6 + rim, -w * .6).moved(l); cuts.append(m.prism(m.oval(L, W), 700, -500).moved(l))
    for c in cuts: s = s - c
    s = s - m.bx(-6000, 6000, -6000, 6000, -3000, m.YB); HL = m.SH * m.Loc((m.S['nflange1'], 0, 0), (0, 90, 0)); fa, fb = f('fa', 550), f('fb', 260)
    if J:
        from build123d import revolve, Axis, make_face, Polyline; F, ri, ro, bi, bo, tb = J[:6]; fa = 0; rc = f('rc', 60); bk = min(170, F - 7016); arc = [(1235 + rc - rc * math.cos(a), 0, 6996 - rc + rc * math.sin(a)) for a in [math.pi / 2 * i / 6 for i in range(7)]]
        pts = [(1000, 0, 6300), (1235, 0, 6300)] + arc + [(max(1400, 1235 + rc + 5), 0, 6996), (ro, 0, F - bk), (ro, 0, F), (bo, 0, F), (bo, 0, F + tb + 40), (bi, 0, F + tb + 40), (bi - 5, 0, F + tb + 25), (bi - 25, 0, F + tb + 5), (bi - 40, 0, F + tb), (ri, 0, F + tb), (ri, 0, F - bk + 40), (1000, 0, f('wb', 7050))]
        if J2:
            ni, no, re, tn = J2; f0 = F - tn; c = 60; pts = [(1000, 0, 6300), (1235, 0, 6300)] + arc + [(max(1400, 1235 + rc + 5), 0, 6996), (no, 0, f0 - c), (no + c * .3, 0, f0 - c * .3), (no + c, 0, f0), (re, 0, f0), (re, 0, F + tb), (bo + c, 0, F + tb), (bo + c * .3, 0, F + tb + c * .3), (bo, 0, F + tb + c), (bi, 0, F + tb + c), (bi - c * .3, 0, F + tb + c * .3), (bi - c, 0, F + tb), (ri, 0, F + tb), (ri, 0, f0), (ni - c, 0, f0), (ni - c * .3, 0, f0 - c * .3), (ni, 0, f0 - c), (1000, 0, f('wb', 7050))]
        if 'cone' in q:                                                  # cone=s1:inner:big:bigi:co[:front:rear:r:corner:corner]  the smooth nose of nose_shape.py with the seat of the stator disc, in place of the stepped one
            import nose_shape as NS; s1, inner, big_, bigi, co, *seat = (float(a) for a in q['cone'].split(':')); pts = [(r, 0, s_) for r, s_ in NS.outline(face=F, s1=s1, inner=inner, big=big_, bigi=bigi, co=co, seat=seat, ri=ri, re=re, no=no, tn=tn, tb=tb, bi=bi, bo=bo, long=f('long', 0), fine=f('smooth', 0), front=[tuple(float(a) for a in c.split(':')) for c in q['front2'].split(',')] if 'front2' in q else (), bore=f('nb', 1000))]
        nose = revolve(make_face(Polyline(*pts, close=True)), Axis.Z, 360).moved(m.SH * m.Loc((0, 0, 0), (0, 90, 0)))
    else: nose = extrude(Plane((0, 0, 0)) * (Circle(m.R0 + 20) - Circle(m.R0 - 420)), 150).moved(HL)
    if fa:                                                              # the inside corner behind the nose flange, filled with a quarter of an ellipse: fa along the tube, fb inwards
        from build123d import revolve, Axis, make_face, Polyline; ri = m.R0 - tn; w_ = [(ri + tn / 2, 0, 100), (ri + tn / 2, 0, 150 + fa)] + [(ri - fb + fb * math.sin(k), 0, 150 + fa - fa * math.cos(k)) for k in [math.pi / 2 * (1 - j / 14) for j in range(15)]] + [(ri - fb, 0, 100)]; s = s + revolve(make_face(Polyline(*w_, close=True)), Axis.Z, 360).moved(HL)
    foot0 = None; foot = m._ext(m._face(m.kit._circ(m.R1 + 160, m.YB), m.kit._circ(m.R1 - 330, m.YB)), (0, 0, f('ft', 190))); big = lambda a: max(a.solids(), key=lambda b: b.volume)
    if not (J and f('long', 0)): s = s + nose
    s = big(s + foot); print('  proposal', f'{s.volume / 1e9 * RHO["bedplate"] / 1e3:.1f} t', flush=True); return s
def as_listed(which, s):
    """volume and middle of a drawn casting against the list its owner exported by himself (drawn_solids.json): a turned, moved or half drawn body stops here, before anything is solved"""
    L = json.loads((HERE / 'drawn_solids.json').read_text())[which]; v, c = s.volume / 1e9, np.array(tuple(s.center())); far = float(np.linalg.norm(c - L['middle_mm'])); print(f"  against the owner's list: volume {v:.3f} of {L['volume_m3']:.3f} m3, middle {far:.0f} mm away", flush=True); assert abs(v / L['volume_m3'] - 1) < .01 and far < 25, 'the solid is not the one its owner drew'
def solid(which, q):
    """the solid [mm, own frame of the module] and the weight of the casting alone"""
    sys.path[:0] = [str(ROOT), str(ROOT / 'crew'), str(ROOT / 'cad')]; import build as B; from build123d import Solid, Plane; M = json.loads(META.read_text())
    mod = PART[which].split('.')[0]; m = B.load(mod); m = m
    if which == 'hub' and 'cast' in q:                                   # cast=FILE.brep: the hub as crew/hub.py draws it (own frame, without bolt holes), with bearing rings and shaft as asked
        from build123d import import_brep; B.nodes(B.P); s = max(import_brep(q['cast']).solids(), key=lambda b: b.volume); as_listed('hub', s); m0 = s.volume / 1e9 * RHO[which]; print('  print of the drawn casting', __import__('hashlib').sha256(Path(q['cast']).read_bytes()).hexdigest()[:16], f'{s.volume / 1e9:.3f} m3, {len(s.faces())} faces', flush=True); return (s if q.get('ring') == '0' else with_ring(s, B.P, q.get('ring', '1'), q.get('rear', ''), float(q.get('web', 46)))), m0
    if which == 'hub' and 'new' in q: M = json.loads(META.read_text()); B.nodes(B.P); s = proposal_hub(m, q); m0 = s.volume / 1e9 * RHO[which]; return (s if q.get('ring') == '0' else with_ring(s, B.P, q.get('ring', '1'), q.get('rear', ''), float(q.get('web', 46)))), m0
    if which == 'bedplate' and 'cast' in q:                              # cast=FILE.brep: the casting behind the joint as crew/yaw.py draws it (without bolt holes), with the nose of the proposal in front; so what is calculated is what is drawn
        from build123d import import_brep; B.nodes(B.P); s = proposal(m, q); face = float(q['joint'].split(':')[0]); half = Solid.make_cylinder(4000, face - 3000, Plane((0, 0, 3000))).moved(m.SH * m.Loc((0, 0, 0), (0, 90, 0))); big = lambda a: max(a.solids(), key=lambda b: b.volume)
        nose, bed = big(s & half), import_brep(q['cast']); bed = big(bed); as_listed('bedplate', bed); over = nose & bed; over = sum(a.volume for a in over.solids()) if over else 0.; s = nose + bed; n_ = len(s.solids()); s = big(s); miss = nose.volume + bed.volume - over - s.volume
        print('  print of the drawn casting', __import__('hashlib').sha256(Path(q['cast']).read_bytes()).hexdigest()[:16]); print(f'  as drawn: nose {nose.volume / 1e9:.3f} m3, casting {bed.volume / 1e9:.3f}, in both {over / 1e9:.4f}, joined {s.volume / 1e9:.3f}, bodies {n_}, valid {s.is_valid}', flush=True); assert n_ == 1 and abs(miss) < 1e7 and s.is_valid, 'nose and casting did not join'
        from OCP.BRepClass3d import BRepClass3d_SolidClassifier as CL; from OCP.gp import gp_Pnt; from OCP.TopAbs import TopAbs_IN; cl = CL(s.wrapped); ax = m.SH * m.Loc((0, 0, 0), (0, 90, 0)); mid = (J_[3] + J_[4]) / 2 if len(J_ := [float(a) for a in q['joint'].split(':')]) > 4 else 1650.; ok = []
        for d_ in (-60, 0, 60):
            for a in range(0, 360, 30): v = (ax * m.Loc((mid * np.cos(np.radians(a)), mid * np.sin(np.radians(a)), face + d_))).position; cl.Perform(gp_Pnt(v.X, v.Y, v.Z), .01); ok.append(cl.State() == TopAbs_IN)
        cy_ = bed.center().Y; print(f'  joint: iron at {sum(ok)} of {len(ok)} places round it, before, in and behind the face; middle of the casting {cy_:.0f} mm beside the shaft', flush=True); assert all(ok) and abs(cy_) < 60, 'nose and casting do not meet all round: is the casting turned?'; return s, s.volume / 1e9 * RHO[which]
    if which == 'bedplate' and 'new' in q: B.nodes(B.P); s = proposal(m, q); return s, s.volume / 1e9 * RHO[which]
    if which == 'bedplate': m.NB = m.FB = 0                             # no bolt holes in the flanges
    if which == 'bedplate' and 'wall' in q: m.WALL = float(q['wall'])
    if which == 'bedplate' and 'door' in q: m.DOOR = tuple(float(q['door']) * a for a in m.DOOR)
    if 'wall' in q and which == 'hub': B.P.hub_wall = float(q['wall'])
    N = B.nodes(B.P); B.all_parts(B.P); ps = m.parts(B.P, N); get = lambda p: p.shape() if callable(p.shape) and not hasattr(p.shape, 'wrapped') else p.shape; big = lambda s: max(s.solids(), key=lambda x: x.volume)
    def placed(p): a = get(p); return [a.moved(l) if l is not None else a for l in (p.at or [None])]
    one = lambda n: next(p for p in ps if p.name == n); cyl = lambda r, h, o, z: Solid.make_cylinder(r, h, Plane(origin=tuple(o), z_dir=tuple(z)))
    if which == 'towertop':
        s = placed(one('tower_top_flange'))[0]; bb = s.bounding_box(); z1 = bb.max.Z; z0 = z1 - 10000; box = cyl(5000, 10000, (0, 0, z0), (0, 0, 1))
        for p in ps:
            if fnmatch.fnmatch(p.name, 'tower_shell*'):
                for a in placed(p):
                    if a.bounding_box().max.Z > z1 - 5000: s = s + (a & box)
        s = big(s); return s, s.volume / 1e9 * RHO[which]
    s = placed(one(PART[which].split('.')[1]))[0]
    if which == 'bedplate' and q.get('ribs') != '0':                    # ribs, rims and gussets are cast in one piece with the tube
        for p in ps:
            if any(fnmatch.fnmatch(p.name, g) for g in RIBBED):
                n = 0
                for a in placed(p):
                    try: t = s + a; ok = big(t).volume >= s.volume * .999
                    except Exception as e: ok = False
                    if ok: s = big(t); n += 1
                print('  joined', p.name, n, 'of', len(p.at or [None]), flush=True)
    if which == 'bedplate' and 'rings' in q:                            # study: flat rings inside the tube, 120 mm thick, that keep it round; rings=.2,.45,.62:depth
        import math; from build123d import Location, Circle, extrude; at, dep = q['rings'].split(':'); p0 = m.p0; ZB = m.ZB
        for v in map(float, at.split(',')):
            u = v * math.pi / 2; x = p0.X * (1 - math.sin(u)); z = ZB + (p0.Z - ZB) * math.cos(u); tx, tz = -p0.X * math.cos(u), -(p0.Z - ZB) * math.sin(u); a = math.degrees(math.atan2(-tz, tx)) + B.P.tilt * (1 - v); r = m.R0 + (m.R1 - m.R0) * v**1.15 - m.WALL + 12; pl = Plane(Location((x, 0, z), (0, 90 + a, 0)))
            g = extrude(pl * (Circle(r) - Circle(r - float(dep))), 60, both=True)
            for c in m.door_prism(0): g = g - c
            s = s + g
        s = big(s)
    if q.get('nose'):                                                   # study: the first 1.5 m of the nose tube bolted on, as drawn 2200 x 100, loads at its end
        S0 = np.array(M['shaft']); d = -S0[:3, 0]; pts = None; o = np.array([*m.p0]); s = s + (cyl(1100, 1500, o, d) - cyl(1000, 1500, o, d)); s = big(s)
    if q.get('plate'):                                                  # the 30 mm plate across each boss, here grown together with the casting instead of sitting on lugs
        for a in M['web']['at']: a = np.array(a); o, Z = a[:3, 3] * 1e3, a[:3, 2]; h = 30. if float(q['plate']) == 1 else float(q['plate']); o = o + Z * (M['web']['z'] * 1e3 - h + 15); s = s + (cyl(3070, h, o, Z) - cyl(M['web']['hole'] * 1e3, 2 * h, o - Z * h / 2, Z))   # plate=1: as drawn; else its thickness in mm, grown inwards
        v = s.volume; s = big(s); assert s.volume > .99 * v, 'a plate does not touch the casting'
    m0 = s.volume / 1e9 * RHO[which]
    if which == 'hub' and q.get('ring') != '0': s = with_ring(s, B.P)
    return s, m0
ALG = 1 if 'alg=1' in sys.argv else 10                                 # 10 (HXT) is quick and now and then dies; 1 is slow and sure
CURVE = int(os.environ.get('FE_CURVE', 14))                                                               # elements round a full circle
def mesh(s, size, threads, fine=''):
    import gmsh; from build123d import export_brep
    OUT.mkdir(parents=True, exist_ok=True); f = OUT / f'tmp_{os.getpid()}.brep'; export_brep(s, str(f)); gmsh.initialize(); opt = gmsh.option.setNumber; opt('General.Terminal', 0); opt('General.NumThreads', 1);      # with several threads gmsh 4.15 dies while it makes the skin of the bedplate; one needs 20 s
    gmsh.model.occ.importShapes(str(f)); gmsh.model.occ.synchronize(); f.unlink()
    for k, v in {'Mesh.MeshSizeMax': size, 'Mesh.MeshSizeMin': size * .4, 'Mesh.MeshSizeFromCurvature': CURVE, 'Mesh.MeshSizeExtendFromBoundary': 1, 'Mesh.ElementOrder': 1, 'Mesh.Algorithm': 6, 'Mesh.Algorithm3D': ALG, 'Mesh.Optimize': 1}.items(): opt(k, v)
    if fine:                                                             # size:radius:x:y:z:x:y:z...  small elements in balls round some places [mm]
        a = [float(b) for b in fine.split(':')]; g = gmsh.model.mesh.field; L = []
        for i in range(2, len(a), 3): n = g.add('Ball'); L.append(n); [g.setNumber(n, k, v) for k, v in dict(VIn=a[0], VOut=size, Radius=a[1], Thickness=2 * a[1], XCenter=a[i], YCenter=a[i+1], ZCenter=a[i+2]).items()]
        n = g.add('Min'); g.setNumbers(n, 'FieldsList', L); g.setAsBackgroundMesh(n); opt('Mesh.MeshSizeMin', a[0] * .4)
    for k, way in ((1., ALG), (1., 11 - ALG), (.8, ALG), (.8, 11 - ALG), (.65, 11 - ALG)):                                             # a coarse skin can cut through itself in a thin wall: then the volume stays empty and gmsh says so only in its own log. Say why, and take smaller elements
        opt('Mesh.MeshSizeFactor', k); opt('Mesh.Algorithm3D', way); gmsh.model.mesh.clear(); gmsh.logger.start()
        try: gmsh.model.mesh.generate(2); gmsh.model.mesh.generate(3)
        except Exception as e: print('  mesher:', str(e)[:200], flush=True)
        log = gmsh.logger.get(); say = [l for l in log if l.startswith(('Error', 'Warning'))] + [l for l in log if 'ntersect' in l or 'oint (' in l or 'acet' in l][-6:]; gmsh.logger.stop(); empty = [v for _, v in gmsh.model.getEntities(3) if not len(gmsh.model.mesh.getElements(3, v)[0])]
        if not empty: break
        print(f'  volume left empty at {k} of the size {size:.0f}, mesher {way}:', '; '.join(say[:10])[:1200], flush=True)
    assert not empty, 'no size filled the volume'
    if k < 1 or way != ALG: print(f'  meshed at {k} of the asked sizes by mesher {way}', flush=True)
    gmsh.model.mesh.setOrder(2); t, X, _ = gmsh.model.mesh.getNodes(); X = X.reshape(-1, 3) / 1e3; new = np.zeros(int(t.max()) + 1, int); new[t] = np.arange(len(t)); et, _, en = gmsh.model.mesh.getElements(3); T = new[en[list(et).index(11)].reshape(-1, 10)][:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]
    st, _, sn = gmsh.model.mesh.getElements(2); S = new[sn[list(st).index(9)].reshape(-1, 6)]; gmsh.finalize(); used = np.unique(T); m = np.full(len(X), -1); m[used] = np.arange(len(used)); return X[used], m[T], m[S]
def press(X, S, pick, load):
    """consistent nodal forces of a traction field load(x) -> vector per area on the picked surface triangles (straight sides)"""
    Q = S[pick]; a, b, c = X[Q[:, 0]], X[Q[:, 1]], X[Q[:, 2]]; A = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; F = np.zeros_like(X)
    for i, (p, q) in enumerate(((a, b), (b, c), (c, a))): np.add.at(F, Q[:, 3 + i], load((p + q) / 2) * A[:, None] / 3)
    return F
def ring_loads(X, S, pick, o, ax):
    """six unit cases on a flat ring face: force along x y z and moment about x y z of the axes ax (columns), 1 N and 1 N m, spread linearly"""
    Q = S[pick]; a, b, c = X[Q[:, 0]], X[Q[:, 1]], X[Q[:, 2]]; A = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; m = ((np.vstack([(a + b), (b + c), (c + a)]) / 2) - o) @ ax; w = np.tile(A / 3, 3); n = np.argmin([np.sum(w * m[:, i]**2) - np.sum(w * m[:, i])**2 / w.sum() for i in range(3)]); u, v = (n + 1) % 3, (n + 2) % 3
    At = w.sum(); m0 = [np.sum(w * m[:, i]) / At for i in range(3)]; Iu, Iv = (np.sum(w * (m[:, i] - m0[i])**2) for i in (u, v)); out = []
    for i in range(3): out.append(press(X, S, pick, lambda x, i=i: np.tile(ax[:, i] / At, (len(x), 1))))
    def mom(i):
        def f(x):
            y = (x - o) @ ax; t = np.zeros_like(y)
            if i == n: t[:, u] = -(y[:, v] - m0[v]) / (Iu + Iv); t[:, v] = (y[:, u] - m0[u]) / (Iu + Iv)
            elif i == u: t[:, n] = (y[:, v] - m0[v]) / Iv
            else: t[:, n] = -(y[:, u] - m0[u]) / Iu
            return t @ ax.T
        return f
    out += [press(X, S, pick, mom(i)) for i in range(3)]
    for i, F in enumerate(out):                                          # the resultant must be what was asked for
        R = np.r_[F.sum(0) @ ax, np.cross(X - o - ax @ np.array(m0), F).sum(0) @ ax]; assert abs(R[i] - 1) < .02 and np.abs(np.delete(R, i)).max() < .05, (i, R)
    return out, float(At), [float(q) for q in m0]
def solve(tag, X, T, fix, cases, E_, NU_):
    from common import ccx; from common.ccx import WORK
    o = ['*NODE, NSET=ALL'] + [f'{i+1}, {p[0]:.7f}, {p[1]:.7f}, {p[2]:.7f}' for i, p in enumerate(X)] + ['*ELEMENT, TYPE=C3D10, ELSET=S'] + [f'{i+1}, ' + ', '.join(str(q + 1) for q in e) for i, e in enumerate(T)]
    o += ['*MATERIAL, NAME=GJS', '*ELASTIC', f'{E_}, {NU_}', '*SOLID SECTION, ELSET=S, MATERIAL=GJS', '*NSET, NSET=FIX', ccx.lines(np.asarray(fix) + 1), '*BOUNDARY', 'FIX, 1, 3']
    for F in cases:
        k = np.nonzero(np.abs(F).max(1) > 0)[0]; o += ['*STEP', '*STATIC', '*CLOAD, OP=NEW'] + [f'{i+1}, {j+1}, {F[i, j]*1e6:.8g}' for i in k for j in range(3) if F[i, j]] + ['*NODE FILE', 'U', '*EL FILE', 'S', '*END STEP']
    b = ccx.run(tag, '\n'.join(o) + '\n', timeout=7000); g = lambda n: [np.array([q[i + 1][:k] for i in range(len(X))]) / 1e6 for q, k in ((q, 3 if n == 'DISP' else 6) for q in ccx.frd_fields(b, n))]; U, S = g('DISP'), g('STRESS')
    for p in (WORK / tag).glob('*'):
        if p.stat().st_size > 5e6: p.unlink()
    return U, S
def vm(s): x, y, z, xy, yz, zx = np.moveaxis(s, -1, 0); return np.sqrt(.5 * ((x - y)**2 + (y - z)**2 + (z - x)**2) + 3 * (xy**2 + yz**2 + zx**2))
def faces(X, S):
    a, b, c = X[S[:, 0]], X[S[:, 1]], X[S[:, 2]]; n = np.cross(b - a, c - a); return (a + b + c) / 3, n / np.linalg.norm(n, axis=1)[:, None]
def faces(X, S):
    a, b, c = X[S[:, 0]], X[S[:, 1]], X[S[:, 2]]; n = np.cross(b - a, c - a); return (a + b + c) / 3, n / np.linalg.norm(n, axis=1)[:, None]
def casting_only(X, seat):
    """skin of the hub without the pitch bearings, and without 12 mm to each side of the line where a ring begins to sit on it: the glue makes a corner there that never settles; that is a contact edge and belongs to the stud joint"""
    c = np.radians(4); o = np.ones(len(X), bool)
    for a in (0, 2 * np.pi / 3, 4 * np.pi / 3): z = np.array([-np.sin(c), -np.sin(a) * np.cos(c), np.cos(a) * np.cos(c)]); h = X @ z; r = np.linalg.norm(X - np.outer(h, z), axis=1); o &= ~((h > 3.6105) & (r < 3.1)) & ~((np.abs(h - 3.61) < .012) & (np.abs(r - 2.72 - seat / 1e3) < .012))
    return o
def go(which, q):
    t = time.time(); size = float(q['size']); n_thr = int(q.get('threads', 2)); tag = which + (f"_new{q['new']}" if 'new' in q else '') + ''.join(f'_{k[0]}{q[k]}' if k != 'plate' else '_plate' + (q[k] if q[k] != '1' else '') for k in ('wall', 'plate', 'ring', 'ribs', 'door', 'nose') if k in q) + ('_x' + q['rings'].replace(',', '-').replace(':', 'd') if 'rings' in q else '') + f'_{size:.0f}' + ('_ccx' if 'ccx' in q else ''); M = json.loads(META.read_text())
    s, m0 = solid(which, q); print(tag, f'solid {m0/1e3:.1f} t, {time.time()-t:.0f} s', flush=True); X, T, S = mesh(s, size, n_thr, q.get('fine', '')) if 'mesher' not in q else __import__('mesh2').mesh(q['mesher'], s, size, n_thr, q.get('fine', '')); bent = tet10.sound(X, T); C, n = faces(X, S)
    v = np.linalg.det(X[T[:, 1:4]] - X[T[:, :1]]) / 6; print(tag, len(X), 'nodes', len(T), 'tets', f'{v.sum()*RHO[which]/1e3:.1f} t with what is added, {bent} straightened, {time.time()-t:.0f} s', flush=True); rims = []; vs = s.volume / 1e9; assert abs(v.sum() / vs - 1) < .006, f'mesh {v.sum():.3f} m3 against solid {vs:.3f}: a face of the solid is faulty'
    if which == 'bedplate':
        N = np.array(M['shaft']); o, ax = N[:3, 3], N[:3, :3]; s_ = (C - o) @ ax[:, 0]; face = (np.abs(n @ ax[:, 0]) > .999) & (np.hypot(*((C - o) @ ax)[:, 1:].T) < (1.12 if q.get('nose') else float(q.get('r0', 2200)) / 1e3 + .05 if 'new' in q else 1.56)); s0 = s_[face].min(); top = face & (np.abs(s_ - s0) < .003)
        z0 = X[:, 2].min(); fix = np.nonzero(np.abs(X[:, 2] - z0) < .002)[0]; cases, A, m = ring_loads(X, S, top, o + ax[:, 0] * s0, ax); names = ['Fs', 'Fy', 'Fz', 'Ms', 'My', 'Mz']; far = (X[:, 2] > z0 + .30) & (np.abs((X - o) @ ax[:, 0] - s0) > (1.75 if q.get('nose') else .45 if 'joint' in q else .22)); at = s0
    elif which == 'towertop':
        z1 = X[:, 2].max(); z0 = X[:, 2].min(); top = (n[:, 2] > .999) & (C[:, 2] > z1 - .003); fix = np.nonzero(X[:, 2] < z0 + .003)[0]; cases, A, m = ring_loads(X, S, top, np.array([0, 0, z1]), np.eye(3)); names = ['Fx', 'Fy', 'Fz', 'Mx', 'My', 'Mz']; far = (X[:, 2] > z0 + 1.5) & (X[:, 2] < z1 - .05); at = z1
    else:
        cone = np.radians(4); xm = X[:, 0].max(); r = np.hypot(X[:, 1], X[:, 2]); fix = np.nonzero((np.abs(X[:, 0] - xm) < .002) & (r < 1.95))[0]; cases, names = [], []; far = np.abs(X[:, 0] - xm) > .35; at = xm          # axes of the rotor: x along the shaft towards the nacelle, blade 1 along z leaned by the cone
        for i in range(3):
            a = 2 * np.pi * i / 3; R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]) @ np.array([[np.cos(cone), 0, -np.sin(cone)], [0, 1, 0], [np.sin(cone), 0, np.cos(cone)]]); h = C @ R[:, 2]; f = (n @ R[:, 2] > .999) & (h > 3); top = f & (np.abs(h - h[f].max()) < .003); L, A, m = ring_loads(X, S, top, R[:, 2] * h[f].max(), R)
            cases += L; k = np.unique(S[top]); y = X[k] @ R; rims.append((k, np.arctan2(y[:, 1], y[:, 0]), R)); names += [f'{w}{i+1}' for w in ('Fflap', 'Fedge', 'Fpull', 'Medge', 'Mflap', 'Mtwist')]; far &= X @ R[:, 2] < h[f].max() - (.305 if q.get('ring') != '0' else .12)
    if which == 'hub' and q.get('rear'): far &= X[:, 0] < 3.6            # what stands on the shaft is judged with the shaft; else its nodes fill the list and hide the hub's
    soft = None
    if which == 'bedplate' and q.get('nosesteel'):                       # the nose ahead of the joint is a steel forging
        soft = np.where((X[T[:, :4]].mean(1) - o) @ ax[:, 0] < float(q['joint'].split(':')[0]) / 1e3, 210 / 169, 1.)
    if which == 'hub' and (q.get('ring') == 'true' or q.get('ring', '').startswith('drawn')):                       # the laminate of the blade root is six times softer than iron (28 GPa along the blade, assumed)
        g = X[T[:, :4]].mean(1); soft = np.ones(len(T)); zt = max(float(y.max()) for y in [X[k] @ R[:, 2] for k, _, R in rims]) - 1.28; Zs = [R[:, 2] for _, _, R in rims]
        for z_ in Zs: soft[(g @ z_ > zt) & (np.linalg.norm(g - np.outer(g @ z_, z_), axis=1) < 2.7)] = 28 / 169
        far &= np.all([(X @ z_ < zt - .3) for z_ in Zs], 0)
        if q['ring'] != 'true': far &= casting_only(X, float(q['ring'][5:]))
    print('loads: ' + '; '.join(f'{n_} {np.linalg.norm(L_.sum(0)):.4g} N, {np.linalg.norm(np.cross(X, L_).sum(0)):.4g} N m about the middle' for n_, L_ in list(zip(names, cases))[:6]), flush=True)
    for n_, L_ in zip(names, cases) if which == 'bedplate' else (): got = np.linalg.norm(L_.sum(0)) if n_[0] == 'F' else np.linalg.norm(np.cross(X, L_).sum(0)); assert abs(got - 1) < .02, f'load {n_} sums up to {got:.3f} instead of 1'      # tet10.solve compares the reactions with these loads, force and moment, before any stress is read
    E, nu = EN[which]; U, Q = solve(f'fe_{tag}', X, T, fix, cases, E, nu) if 'ccx' in q else tet10.solve(X, T, fix, cases, E, nu, n_thr, soft); k = np.unique(S); new = np.full(len(X), -1); new[k] = np.arange(len(k))
    oval = [[float(4 * np.hypot(*[np.mean(((u[r] @ R)[:, 0] * np.cos(a) + (u[r] @ R)[:, 1] * np.sin(a)) * f(2 * a)) for f in (np.cos, np.sin)]) * 2) for r, a, R in rims] for u in U]
    # only what can matter goes home: all of the surface for the coarse picture mesh, else the 5000 nodes that feel the loads most. Big files block the way back for everyone
    Q = np.asarray(Q, np.float32); from castings import SIZE, PICTURE
    if tag != PICTURE[which] and 'full' not in q: b = sum(vm(Q[i, k].astype(float)) * SIZE[which][w.rstrip('123')] for i, w in enumerate(names)); k = np.sort(k[np.argsort(-np.where(far[k], b, 0))[:int(q.get('keep', 5000))]]); S = S[:0]
    np.savez_compressed(OUT / f'{tag}.npz', X=X[k].astype(np.float32), S=new[S].astype(np.int32) if len(S) else S.astype(np.int32), far=far[k], Q=Q[:, k], names=names, oval=oval, at=at, mass=m0, nodes=len(X), tets=len(T), size=size, **({'cast': __import__('hashlib').sha256(Path(q['cast']).read_bytes()).hexdigest()[:16]} if 'cast' in q else {}), **({'nosesteel': float(q['joint'].split(':')[0]) / 1e3} if q.get('nosesteel') else {}), move=[np.linalg.norm(u, axis=1).max() for u in U])
    np.savez_compressed(OUT / f'{tag}_moved.npz', X=X, T=T.astype(np.int32), S=np.nonzero(new >= 0)[0].astype(np.int32), U=np.asarray(U, np.float32), far=far, names=names, at=at, mass=m0, E=E, nu=nu, tag=tag, **({} if soft is None else dict(soft=soft)))      # how the whole moves: with it spot.py from=... cuts out any place later without a new whole run
    print(tag, f'done, {time.time()-t:.0f} s', flush=True); return dict(tag=tag, solid=s, X=X, T=T, S=np.nonzero(new >= 0)[0], U=U, soft=soft, far=far, names=names, at=at, mass=m0, E=E, nu=nu, threads=n_thr)
def vm(s): x, y, z, xy, yz, zx = np.moveaxis(s, -1, 0); return np.sqrt(.5 * ((x - y)**2 + (y - z)**2 + (z - x)**2) + 3 * (xy**2 + yz**2 + zx**2))
if __name__ == '__main__':
    q = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
    if sys.argv[1] == 'meta':
        try: meta()
        except Exception as e: print('a module is being rebuilt, the frames of the last build stay:', repr(e)); assert META.exists()
    elif sys.argv[1] == 'take': import castings; castings.take()
    else: go(sys.argv[1], q)
