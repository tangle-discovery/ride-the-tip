"""What is bolted, glued and laid into the blade: root closure, carbon planks, foam boards, webs with feet, glue, lightning system, edge shells, vortex strips, serrations, balance chambers, sensors, walkway, lamps.
Outer shape and layer thicknesses are the published ones (cad/blade.py). How the layers are divided into pieces, and every fitting and its place, is our design (assumed).
Frame 'blade': z root to tip, x suction side, y towards the trailing edge, origin on the pitch axis at the root face, millimetres. Drawn once, placed on three blades by the assembler."""
import math, functools, types, pathlib, sys, importlib.util, hashlib
import numpy as np
from build123d import *
from layout import P
from lib import Part, rev, tube, cyl, box, around
import kit
_f = pathlib.Path(__file__).resolve().parent.parent/'cad/blade.py'; _s = importlib.util.spec_from_file_location('cad_blade', _f); B = importlib.util.module_from_spec(_s); _s.loader.exec_module(B)      # the published shape; crew/blade.py must not hide it
layer, arc, loft_poly, loft_grids = B.layer, B.arc, B.loft_poly, B.loft_grids
class Blade(B.Blade, types.SimpleNamespace):
    __hash__, __eq__ = object.__hash__, object.__eq__
    @functools.lru_cache(None)
    def loop(b, s):
        """cad/blade.py thins the wall towards the trailing edge of every section. In the round root there is no edge: there the wall keeps its full thickness all the way round"""
        a, p, n, r, per = super().loop(s); w = float(np.clip((.10-s)/.04, 0, 1))
        if w > 0:
            e = p[None]-p[:, None]; dn = (e*n[:, None]).sum(2); d2 = (e*e).sum(2); q = np.where(dn > 1e-6*np.sqrt(d2)+1e-9, d2/np.maximum(2*dn, 1e-9), 1e9).min(1); q[0] = q[1]; q[-1] = q[-2]; r = r*(1-w)+np.maximum(r, np.minimum(q, 1e5))*w
        return a, p, n, r, per
    def web(b, i, S, inset=0.):
        """cad/blade.py cuts the web off square; it stands as much as 17 degrees off the skin, so one corner sank into the skin and the other hung 12 mm above it. Here both ends are cut along the skin"""
        W = super().web(i, S, inset)
        for w, s in zip(W, S):
            s = float(s); per = b.loop(s)[4]
            for sd, h, (p, q), (p1, q1) in (('SS', 'start', (0, 1), (3, 2)), ('PS', 'end', (3, 2), (0, 1))):
                a = arc(f'web{i}', h, s); dq = 60*b.k/per; o = b.below(sd, s, [a-dq, a+dq], b.skin(s)+5)[0]; u = o[1]-o[0]; up = w[p1]-w[p]; up = up/np.linalg.norm(up); u = u/np.linalg.norm(u); v = up-u*(up@u); m = (w[p]+w[q])/2; d = [(m-w[c])@v/(up@v) for c in (p, q)]; w[p] = w[p]+up*d[0]; w[q] = w[q]+up*d[1]
        return W
                                                           # so that build.py can read what a shape depends on and keep its mesh
def from_cad(name, version): return B.OLD[name].full()                                                         # a part of cad/blade.py with its pockets, out of the store

OLD = ('shell_', 'inner_skin_', 'te_uni', 'le_uni', 'root_insert', 'root_sleeve')             # taken over as they are, so that they can be opened together with the rest
REPLACES = [*(f'{a}_{b}' for a in ('spar_cap', 'core_aft', 'core_forward', 'shell', 'te_uni', 'le_uni', *(f'inner_skin_{c}' for c in ('te', 'le', 'aft', 'cap', 'forward'))) for b in ('ss', 'ps')), 'web_0', 'web_1', 'root_stud', 'root_insert', 'root_sleeve']
OPEN = {}                                                                                                 # filled in parts(): blade 1 is cut at 24 m, layer behind layer
COAT = {'closing_plate': (.80, .80, .77), 'closing_edge_angle': (.72, .73, .68)}
xyz = lambda l: np.array([l.position.X, l.position.Y, l.position.Z])
FINE = {f'{n}_{q}': t for q in ('ss', 'ps') for n, t in (('shell', 1.4), ('inner_skin_aft', 2.4), ('inner_skin_forward', 2.4), ('inner_skin_cap', 2.4))}                                                                   # the edge shells and patches stand only 3 mm proud of these two
KEY = 'crew2'+hashlib.sha1((_f.read_bytes())).hexdigest()[:8]                                                # heavy solids stay in cad/.cache as long as cad/blade.py is the same; raise the number when their code here changes
unit = lambda v: np.asarray(v, float)/np.linalg.norm(v)

def parts(P, N_):
    b = Blade(P); k = P.k; L = b.L; out = []; N = 'blade'
    def add(name, mat, shape, at=None, **q): out.append(Part(name, mat, N, shape, at=at if at is not None else [Location()], group='blade', **q)); return out[-1]
    from scipy.interpolate import CubicSpline
    def through(pts, step=60.):
        pts = np.asarray(pts, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1)**.5)]; c = CubicSpline(t, pts); q = np.linspace(0, t[-1], max(12, int(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()/step/k))); return c(q)
    ZC = 24000*k                                                    # opened machine: blade 1 is cut here, layer behind layer
    def spread(name, mat, shape, at, zc=ZC, **q):
        near = [l for l in at if l.position.Z < zc-250*k]; far = [l for l in at if l.position.Z >= zc-250*k]
        if near: add(name, mat, shape, near, **q)
        if far:
            f1 = functools.lru_cache(None)(shape)
            for i in (1, 2, 3): p_ = add(f'{name}_out{i}', mat, f1, far, **q); p_.node = f'blade_{i}'
            OPEN[f'{name}_out1'] = 'drop'
    SR = np.r_[0, .01, .02, .03, .045, .062, .082, .102, np.linspace(.13, .75, 20), .788, .816, .85, .88, .91, .94, .96, .98, .985, .99, .995, 1.]; SR = np.sort(np.r_[SR, [(p_+q_)/2 for p_, q_ in zip(SR[:-1], SR[1:]) if p_ > .044 and q_ < .30]])
    SR = np.sort(np.r_[SR, [(p_+q_)/2 for p_, q_ in zip(SR[:-1], SR[1:]) if p_ > .06 and q_ < .131], [(r+d)*k/L for r in (38600, 56120, 72000, 86000, 98000, 107000) for d in (-75, 75)], 2600*k/L])      # closer where the trailing edge grows out of the round root, or the layers run through each other between two stations; and short fields round the openings
    # ---------------------------------------------------------------- places on the blade
    def pl(p, z, x): return Location(Plane(origin=Vector(*map(float, p)), x_dir=Vector(*map(float, x)), z_dir=Vector(*map(float, z))))
    @functools.lru_cache(None)
    def skin(r, a, inside=False):
        """a frame on the outer skin (or on the inner one) r mm from the root at arc a: z away from the wall, x towards the tip"""
        side = 'SS' if a < b.le(r/L) else 'PS'; s = r/L; reg = 'all'
        if inside:
            reg = next((q for q in ('te', 'le', 'cap', 'a', 'b') if b.arcs(side, q, s)[0]-1e-4 <= a <= b.arcs(side, q, s)[1]+1e-4), 'a')
            if reg in ('te', 'le') and not .102 <= s <= .786: reg = 'a' if (reg == 'te') == (side == 'SS') else 'b'
        def pt(rr, aa):
            """where the drawn skin is: straight between the stations it is lofted through"""
            s = min(rr/L, .9999); j = int(np.clip(np.searchsorted(SR, s, 'right'), 1, len(SR)-1)); q0, q1 = b.arcs(side, reg, s); t = np.clip((aa-q0)/(q1-q0), 0, 1); o = []
            for st in map(float, SR[j-1:j+1]): c0, c1 = b.arcs(side, reg, st); x = [c0+(c1-c0)*t]; o.append(b.below(side, st, x, b.depths('inner_'+reg, st)[1])[0][0] if inside else b.at(st, x, 0.)[0])
            w = (s-SR[j-1])/(SR[j]-SR[j-1]); return o[0]*(1-w)+o[1]*w
        p = pt(r, a); u = unit(pt(r+40, a)-p) if r+40 < .9999*L else unit(p-pt(r-40, a)); v = pt(r, min(a+.004, .999))-pt(r, max(a-.004, .001)); n = unit(np.cross(u, v)); c = b.at(s, np.linspace(.05, .95, 19), 0.).mean(0); n = n*np.sign(n@(p-c)); n = -n if inside else n; x = unit(u-n*(u@n)); return pl(p, n, x)
    def web_pt(i, r, f, face):
        """point and frame on a web: f from 0 at the suction foot to 1 at the pressure foot, face +1 aft, -1 forward"""
        def at(q):                                                 # the web is drawn straight between its stations: what stands on it has to stand there, not on the curve between them
            j = int(np.clip(np.searchsorted(SW, q/L, 'right'), 1, len(SW)-1)); a, c = float(SW[j-1]), float(SW[j]); A, C = b.web(i, [a])[0], b.web(i, [c])[0]; w = (q/L-a)/(c-a); return A*(1-w)+C*w if 0 <= w <= 1 else b.web(i, [q/L])[0]
        W, V = at(r), at(r+50); e = (1, 2) if face > 0 else (0, 3); p = W[e[0]]*(1-f)+W[e[1]]*f; q = V[e[0]]*(1-f)+V[e[1]]*f; u = unit(q-p); n = unit(np.cross(u, W[e[1]]-W[e[0]])); n = n*np.sign(n@(W[e[0]]-W[1-e[0]])); return p, n, u       # square to the face: the ends of the web are cut slanting along the skin
    on_web = lambda i, r, f, face, lift=0.: (lambda p, n, u: pl(p+n*lift, n, u))(*web_pt(i, r, f, face))
    def rope(pts, r, n=10):
        """round line through many points: a loft of polygons, light to mesh"""
        pts = np.asarray(pts, float); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; ref = np.array([0, 1., 0]) if abs(t[:, 1]).max() < .9 else np.array([1., 0, 0]); u = np.cross(t, ref); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(t, u); a = np.linspace(0, 2*np.pi, n, endpoint=False)
        return ruled(pts[:, None]+r*(np.cos(a)[None, :, None]*u[:, None]+np.sin(a)[None, :, None]*v[:, None]))
    def ruled(W):
        from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections; from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon; from OCP.gp import gp_Pnt
        t = BRepOffsetAPI_ThruSections(True, True, 1e-3)
        for sec in W:
            m = BRepBuilderAPI_MakePolygon()
            for p in sec: m.Add(gp_Pnt(*map(float, p)))
            m.Close(); t.AddWire(m.Wire())
        t.Build(); return Solid(t.Shape())
    def screw(d, l, head=None, hh=None): return cyl(-l, .2, d/2, 'Z')+extrude(RegularPolygon(d*.92, 6), hh or d*.7)
    fine = lambda a, c, n: np.linspace(a, c, n)

    # ================================================================ root
    n, rb = P.stud_n, P.root_od/2-P.root_wall/2; ring = around(n, rb, 'Z'); d = P.stud_d; nut = -(P.ring_h+P.sleeve_len); W = 6*k
    from assembly import all_parts
    B.OLD = {q.name: q for q in all_parts(P)[1] if q.name.startswith(OLD)}; old = []
    # the sleeve under the nut comes in two lengths, one behind the other: a whole one strikes the web plates of the hub before it is off its stud
    B.HALF = P.sleeve_len/2; w = B.OLD.pop('root_sleeve'); two = [l*Location((0, 0, z)) for l in w.at for z in (0, B.HALF)]
    def half(): lo = -P.ring_h-P.sleeve_len; return kit._one(kit.rod((0, 0, lo), (0, 0, lo+B.HALF), P.sleeve_od/2)-kit.rod((0, 0, lo-1), (0, 0, lo+B.HALF+1), P.stud_d/2+2))
    old.append(Part('root_sleeve', w.material, N, half, at=two, group='blade', tol=w.tol, what='sleeve under the nut, two on each stud, so that the stud is long and soft', process=w.process, located_by=w.located_by, held_by=w.held_by, access=w.access))
    for q in B.OLD.values(): old.append(Part(q.name, q.material, N, functools.partial(from_cad, q.name, KEY), at=q.at, group='blade', what=q.what, process=q.process, located_by=q.located_by, held_by=q.held_by, access=q.access, fill=q.fill))
    # what goes through the skins: discs of the receptors, bushes, drains, screws of the rain ring
    REC = [(r*k, a) for r in (38600, 56120, 72000, 86000, 98000, 107000) for a in (.17, .845)]; TIPS = [(116000*k, .34), (116000*k, .66)]; thick = lambda r, a: float(np.linalg.norm(xyz(skin(r, a))-xyz(skin(r, a, True))))
    LIFT = [(2500*k, a) for a in (.235, .265, .68, .71)]; DRAIN = [(115300*k, .74)]; zc, nc = 1505*k, 10
    BOND = {'SS': [], 'PS': []}                    # where the carbon caps are tied to the lightning cable: both ends and every fifteen metres
    for r_ in (5450, 13700, 25700, 45700, 63700, 82700, 94700, 108700):
        for sd_ in ('SS', 'PS'): c0_, c1_ = b.arcs(sd_, 'cap', r_*k/L); BOND[sd_].append((r_*k, float((c0_+c1_)/2)))
    def pierced(l, name):
        side = lambda a: ('SS' if a < .5 else 'PS') == l; o = [(cyl(-150*k, 9*k, 35.2*k, 'Z'), [skin(r, a) for r, a in REC+TIPS if side(a)])]
        if name.startswith('inner_skin_cap'): o += [(cyl(-45*k, 30*k, 12.2*k, 'Z'), [skin(r, a, True) for r, a in BOND[l]])]
        if name.startswith('shell_') or 'inner_skin' in name: o += [(cyl(-150*k, 9*k, 24.2*k, 'Z'), [skin(r, a) for r, a in LIFT if side(a)])]
        if name.startswith('shell_'): o += [(cyl(-2.3*k, 9*k, 36.3*k, 'Z'), [skin(r, a) for r, a in LIFT if side(a)])]
        return o+[(cyl(-9.2*k, 9*k, 9.1*k, 'Z'), [skin(r, a)]) for r, a in DRAIN if side(a)]
    # walls that run round the trailing edge of the root are lofted again here, and the skins that did not close at the tip
    cut = lambda a, c: SR[(SR >= a-1e-9) & (SR <= c+1e-9)]
    def again(sd, region, depth, S, na, drilled):
        O_, I_ = b.grid(sd, region, depth, S, na); w = loft_poly(np.concatenate([O_, I_[:, ::-1]], 1)) if region == 'te' else loft_grids(O_, I_)      # the trailing-edge layer ends 1 mm thin, twisted: the kernel left that end open where it is bounded by curves
        if drilled: o = P.insert_od/2+1; pk = rev([(-5, 0), (-5, o), (P.insert_len, o), (P.insert_len, 0)], 'Z'); ls_ = around(P.stud_n, P.root_od/2-P.root_wall/2, 'Z')
        if drilled:
            for j in range(8): w = w-[pk.moved(l) for l in ls_[j::8]]                  # all at once, the kernel forgot one of them
        return w
    for q in old:
        l = q.name[-2:].upper(); ra = {'SS': 'a', 'PS': 'b'}.get(l)
        if q.name.startswith('shell_'): q.shape = functools.partial(again, l, 'all', 'skin', SR, 26, True)
        elif q.name.startswith(('inner_skin_aft', 'inner_skin_forward')): r_ = ra if 'aft' in q.name else {'a': 'b', 'b': 'a'}[ra]; q.shape = functools.partial(again, l, r_, 'inner_'+r_, np.sort(np.r_[SR[SR < .994], .994, .795, .802, .809]), 40 if r_ == 'b' else 18, True)      # three stations more where the edge layer ends and this skin grows out to the trailing edge: straight lines over that jump stood 23 mm out of the blade
        elif q.name.startswith('inner_skin_cap'): q.shape = functools.partial(again, l, 'cap', 'inner_cap', np.r_[SR[SR < .994], .994], 18, True)
        elif q.name.startswith(('inner_skin_te', 'inner_skin_le')): r_ = q.name[11:13]; q.shape = functools.partial(again, l, r_, 'inner_'+r_, np.r_[cut(.102, .76), .786], 12, False)
        elif q.name.startswith(('te_uni', 'le_uni')): r_ = q.name[:2]; q.shape = functools.partial(again, l, r_, r_, np.r_[cut(.102, .76), .786], 12, False)
        else: continue
        open_ = q.name.startswith(('shell_', 'inner_skin'))
        if open_: q.holes = pierced(l, q.name)
        q.key = KEY+'g'+(hashlib.sha1(repr([(c_.volume, [tuple(w.position) for w in L_]) for c_, L_ in q.holes]).encode()).hexdigest()[:8] if open_ else '')
    out += old; sb, en = P.stud_setback, P.stud_engage; e0 = nut-W-1.5*d; c_ = 3*k; sh = P.stud_shank/2
    add('root_stud', 'steel_bolt', lambda: rev([(e0, 0), (e0, d/2-c_), (e0+c_, d/2), (nut+20, d/2), (nut+24, sh), (sb-4, sh), (sb, d/2), (sb+en-c_, d/2), (sb+en, d/2-c_), (sb+en, 0)], 'Z'), ring, what=f'M{d:.0f} grade 10.9 stud through the pitch-bearing inner ring into the insert, waist {P.stud_shank:.0f} mm', process='rolled thread, shank reduced', located_by='tapped insert', held_by='nut, hydraulic tensioner', access='from inside the hub, one tensioner head at a time')
    add('root_washer', 'steel_ground', lambda: tube(nut-W, nut, d/2+1, 41*k, 'Z'), ring, what='hardened washer between nut and sleeve', process='turned, hardened, ground', located_by='stud', held_by='stud preload', access='from inside the hub')
    add('root_nut', 'zinc_flake', lambda: kit.nut(d), [l*Location((0, 0, nut-W-.8*d)) for l in ring], what=f'M{d:.0f} nut, strength class 10, tightened by stretching the stud', process='hot forged, tapped, zinc flake', located_by='stud thread', held_by='preload', access='from inside the hub, one tensioner head at a time')
    add('root_seal_mark', 'label_yellow', lambda: box(d*.45, d*.80, -2, 2, nut-W-d*.8-1.2, nut-W-d*.8-.05), ring, tol=20, what='paint line across stud and nut: a broken line shows a turned nut', process='paint marker', located_by='-', held_by='paint', access='seen from the hub')
    tail = P.insert_len*470/620; r_o = P.insert_od/2; bore = P.stud_setback+P.stud_engage+20
    add('root_insert_plug', 'foam', lambda: rev([(bore+.5, 0), (bore+.5, P.stud_d/2-.3), (P.insert_len, r_o-4.3), (P.insert_len, 0)], 'Z'), ring, tol=25, what='closed-cell foam plug: keeps resin out of the hollow tail of the insert', process='turned foam', located_by='insert bore', held_by='press fit', access='none')
    # closing plate at 900 mm: six sectors on an edge angle, hatch in the middle
    zb, Ri = 900*k, (P.root_od/2-104*k)*.999-6*k; T = 32*k; m = 12           # twelve pieces of the edge angle: with 24 every third bolt stood in the gap between two of them
    sector = lambda r0, r1, a, z0, z1: revolve(make_face(Polyline((r0, 0, z0), (r1, 0, z0), (r1, 0, z1), (r0, 0, z1), close=True)), Axis.Z, a).moved(Location((0, 0, 0), (0, 0, -a/2)))
    rh = 420*k; rib_x = [rh+110*k+j*(Ri-80*k-rh-150*k)/11 for j in range(12)]; gap = math.degrees(3*k/1500)
    add('closing_plate', 'glass_laminate', lambda: sector(rh, Ri-14*k, 60-gap, zb, zb+T)-cyl(zb-9, zb+T+9, 17*k, 'Z').moved(Location((Ri-190*k, 0, 0)))-[cyl(zb-9, zb+T+9, 6.6*k, 'Z').moved(Location((0, 0, 0), (0, 0, a))*Location((Ri-42*k, 0, 0))) for a in np.arange(-27.5, 28, 5).tolist()]-[cyl(zb-9, zb+T+9, 4*k, 'Z').moved(Location((0, 0, 0), (0, 0, -30*s_))*Location((x, s_*30*k, 0))) for x in rib_x for s_ in (-1, 1)]-[cyl(zb-9, zb+12*k, 4*k, 'Z').moved(Location((0, 0, 0), (0, 0, a))*Location((rh+37*k, 0, 0))) for a in (-15, 15)], [Location((0, 0, 0), (0, 0, 30+60*i)) for i in range(6)], tol=25, what='root closing plate in six pieces that pass the root opening one by one: two skins of 4 mm glass on foam; keeps people, tools and water out of the blade', process='infused, routed', located_by='edge angle', held_by='bolts M12', access='from the hub through the hatch'); out[-1].fill = .30
    def angle():
        w = 360/m-1.2; return sector(Ri-70*k, Ri-9*k, w, zb+T, zb+T+8*k)+sector(Ri-17*k, Ri-9*k, w, zb+T+4*k, zb+T+90*k)-[cyl(zb+T-9, zb+T+30, 6.6*k, 'Z').moved(Location((0, 0, 0), (0, 0, a))*Location((Ri-42*k, 0, 0))) for a in np.arange(-12.5, 13, 5).tolist()]
    add('closing_edge_angle', 'glass_laminate', angle, [Location((0, 0, 0), (0, 0, 360/m*i)) for i in range(m)], tol=25, what='angle laminated to the inside of the root', process='pressed glass laminate', located_by='jig', held_by='adhesive', access='from inside')
    add('closing_edge_glue', 'adhesive', lambda: sector(Ri-9*k, Ri+4*k, 360/m-2.5, zb+T+6*k, zb+T+84*k), [Location((0, 0, 0), (0, 0, 360/m*i)) for i in range(m)], tol=25, what='glue between angle and root laminate', process='paste adhesive', located_by='-', held_by='-', access='-')
    eb = around(72, Ri-42*k, 'Z', phase=2.5); add('closing_bolt', 'steel_bolt', lambda: cyl(zb-6*k, zb+T+26*k, 6*k, 'Z')+extrude(RegularPolygon(11*k, 6), 8*k).moved(Location((0, 0, zb-11*k))), eb, tol=15, what='M12 bolt of the closing plate', process='A4 stainless', located_by='hole', held_by='nut', access='from the hub')
    add('closing_bolt_washer', 'steel_ground', lambda: tube(zb-3*k, zb, 6.6*k, 18*k, 'Z'), eb, tol=15, what='large washer, spreads the load on the laminate'); add('closing_bolt_nut', 'steel_bolt', lambda: (extrude(RegularPolygon(11*k, 6), 10*k)-cyl(-1, 12*k, 6.1*k, 'Z')).moved(Location((0, 0, zb+T+8*k))), eb, tol=15, what='M12 lock nut')
    def rib(): r0, r1 = rh+70*k, Ri-80*k; return box(r0, r1, -4*k, 4*k, zb+T+6*k, zb+T+120*k)+box(r0, r1, -45*k, 45*k, zb+T, zb+T+8*k)+box(r0, r1, -30*k, 30*k, zb+T+114*k, zb+T+122*k)-[cyl(zb, zb+T+20*k, 4*k, 'Z').moved(Location((x, s_*30*k, 0))) for x in rib_x for s_ in (-1, 1)]
    add('closing_rib', 'aluminium', rib, [Location((0, 0, 0), (0, 0, 60*i)) for i in range(6)], tol=15, what='stiffener over each joint of the closing plate', process='extruded aluminium', located_by='joint', held_by='M10 screws', access='-')
    rs = [Location((0, 0, 0), (0, 0, 60*i))*Location((x, s*30*k, zb)) for i in range(6) for x in rib_x for s in (-1, 1)]
    add('closing_rib_screw', 'steel_bolt', lambda: (cyl(-.2, T+14*k, 4*k, 'Z')+cyl(-5*k, 0, 8*k, 'Z')-extrude(RegularPolygon(4*k, 6), 4*k).moved(Location((0, 0, -6*k)))), rs, tol=15, what='M8 socket screw through plate and stiffener')
    # hatch
    add('hatch_frame', 'aluminium', lambda: tube(zb-14*k, zb, rh-28*k, rh+48*k, 'Z')+tube(zb-1, zb+T, rh-28*k, rh-3*k, 'Z')-[cyl(zb-20*k, zb+5*k, 4.4*k, 'Z').moved(Location((0, 0, 0), (0, 0, 30*i+15))*Location((rh+37*k, 0, 0))) for i in range(12)], tol=15, what='hatch frame, let into the closing plate', process='turned ring', held_by='12 screws', located_by='plate')
    add('hatch_seal', 'rubber', lambda: Torus((rh-10*k), 5*k).moved(Location((0, 0, zb-18*k))), tol=10, what='hatch seal', process='extruded EPDM, joined')
    def lid(): s = cyl(zb-32*k, zb-23.2*k, rh+22*k, 'Z')+tube(zb-46*k, zb-32*k, rh-30*k, rh-18*k, 'Z'); return s+box(-rh+30*k, rh-30*k, -5*k, 5*k, zb-46*k, zb-31*k)+box(-5*k, 5*k, -rh+30*k, rh-30*k, zb-46*k, zb-31*k)
    add('hatch_lid', 'steel_painted', lid, tol=15, what='hatch, opens into the hub', process='pressed and welded', located_by='hinges', held_by='four latches', access='from the hub')
    hs = [Location((0, 0, 0), (0, 0, 30*i+15)) for i in range(12)]; add('hatch_frame_screw', 'steel_bolt', lambda: screw(8*k, 24*k).moved(Location((rh+37*k, 0, zb-14*k), (180, 0, 0))), hs, tol=8, what='M8 screw of the hatch frame')
    def latch(): return box(rh-60*k, rh+44*k, -12*k, 12*k, zb-56*k, zb-47*k)+cyl(zb-74*k, zb-46*k, 9*k, 'Z').moved(Location((rh-30*k, 0, 0)))+box(rh-34*k, rh+20*k, -6*k, 6*k, zb-74*k, zb-66*k)
    add('hatch_latch', 'steel_yellow', latch, [Location((0, 0, 0), (0, 0, a)) for a in (45, 135, 225, 315)], tol=8, what='quarter-turn latch, yellow so that an open one is seen')
    def hinge(): return cyl(-45*k, 45*k, 8*k, 'Z').moved(Location((rh+32*k, 0, zb-40*k), (90, 0, 0)))+box(rh-17*k, rh+30*k, -38*k, 38*k, zb-38*k, zb-32.2*k)
    add('hatch_hinge', 'steel_painted', hinge, [Location((0, 0, 0), (0, 0, a)) for a in (168, 192)], tol=8, what='hatch hinge')
    def grip(): return sweep(Plane(origin=(-70*k, 0, 0), z_dir=(0, 0, -1))*Circle(7*k), FilletPolyline((-70*k, 0, 0), (-70*k, 0, -55*k), (70*k, 0, -55*k), (70*k, 0, 0), radius=20*k)).solids()[0]
    add('hatch_handle', 'steel_yellow', grip, [Location((0, y*k, zb-32*k)) for y in (-160, 160)], tol=8, what='handle')
    # rain ring on the blade, just outside the brush of the spinner
    def ring_seg(i):
        a = np.linspace(i/nc+.0009, (i+1)/nc-.0009, 14); p0, q0, p1 = b.at(zc/L, a, 0.), b.at(zc/L, a, -10.), b.at((zc+120*k)/L, a, 0.); nn = (q0-p0)/np.linalg.norm(q0-p0, axis=1)[:, None]; uu = (p1-p0)/np.linalg.norm(p1-p0, axis=1)[:, None]
        return ruled(np.stack([p0+uu*z*k+nn*h*k for z, h in ((0, 1.), (0, 13.), (52, 14.), (112, 90.), (120, 84.), (64, 6.), (110, 5.), (110, 1.))], 1))
    for i in range(nc): add(f'rain_ring_{i}', 'glass_laminate', functools.partial(ring_seg, i), what='rain ring: throws off the water that runs down the blade, before the brush of the spinner', process='moulded glass laminate', located_by='tape line', held_by='adhesive: nothing is screwed into the root laminate', access='rope or platform'); COAT[f'rain_ring_{i}'] = (.80, .81, .79)
    # plates and marks on the root
    dp = skin(1900*k, .90); add('data_plate', 'aluminium', lambda: box(-75*k, 75*k, -110*k, 110*k, .3, 2*k), [dp], tol=8, what='blade data plate: number, mass, balance moment, date', process='engraved'); add('data_plate_rivet', 'aluminium', lambda: Sphere(4.5*k) & box(-6*k, 6*k, -6*k, 6*k, 2*k, 9*k), [dp*Location((x*k, y*k, 0)) for x in (-66, 66) for y in (-100, 100)], tol=4, what='rivet')
    zm = skin(380*k, .50); add('zero_mark', 'steel_yellow', lambda: extrude(make_face(Polyline((-160*k, -9*k), (60*k, -9*k), (60*k, -30*k), (150*k, 0), (60*k, 30*k), (60*k, 9*k), (-160*k, 9*k), close=True)), 2.3*k).moved(Location((0, 0, .2))), [zm], tol=6, what='zero mark: turned to the mark on the hub when the pitch is set')
    lb = [skin(r, a) for r, a in LIFT]
    add('lifting_bush', 'steel_machined', lambda T=max(thick(r, a) for r, a in LIFT): tube(-T-1*k, 1.5*k, 12.2*k, 24*k, 'Z')+tube(-2*k, 1.5*k, 24*k, 36*k, 'Z'), lb, tol=6, what='bush for the lifting yoke pin, through the whole laminate of 90 mm'); add('lifting_bush_plug', 'rubber', lambda: cyl(-18*k, 1.5*k, 12*k, 'Z')+cyl(1.6*k, 4*k, 17*k, 'Z')+cyl(1.4*k, 1.7*k, 12*k, 'Z'), lb, tol=6, what='plug: closes the bush in service')

    # ================================================================ structure in its real pieces
    tp, nw = 6.*k, 7; SC = cut(.01, 1.)                             # pultruded planks 6 mm thick, seven side by side
    for sd in ('SS', 'PS'):
        cap = np.array([b.cap(s) for s in SC]); top = cap.max(); nl = int(top//tp)
        for j in range(nl):
            dense = np.linspace(.01, 1., 800); ok = dense[np.interp(dense, SC, cap) >= (j+1)*tp-1e-6]
            if len(ok) < 8: continue
            s0, s1 = ok[0], ok[-1]; S = np.r_[s0, SC[(SC > s0+.006) & (SC < s1-.006)], s1]
            for q in range(nw):
                def plank(sd=sd, j=j, q=q, S=S):
                    G = []
                    for i_, s in enumerate(S):
                        thin = 1.9*k if i_ in (0, len(S)-1) else .1; c0, c1 = b.arcs(sd, 'cap', s); e = (c1-c0); g = .35*k/b.loop(float(s))[4]; a = [c0+e*q/nw+g, c0+e*(q+1)/nw-g]; dd = b.skin(s)+j*tp; o, i = b.below(sd, s, a, dd+thin, dd+tp-thin); G.append([o[0], o[1], i[1], i[0]])
                    return loft_poly(np.array(G))
                add(f'cap_plank_{sd.lower()}_{j:02d}_{q}', 'carbon', plank, tol=12, what=f'carbon plank {tp:.0f} mm thick, layer {j+1}, {s0*L/1000:.0f} to {s1*L/1000:.0f} m from the root: the cap grows thicker where the bending is largest', process='pultruded, end tapered by grinding, stacked and infused', located_by='plank jig in the shell mould', held_by='infusion resin', access='none after bonding')
    # foam boards: the published core, sawn at every joint
    solids = functools.lru_cache(None)(lambda sd, r: b.loft(sd, r, 'core', cut(.03, .75), 18)); zz = np.arange(next(r for r in np.arange(.03*L, .3*L, 100) if b.core(r/L) > 8), .75*L-300, 1220*k); zz = np.r_[zz, .75*L]; fwd = {'SS': dict(a='aft', b='forward'), 'PS': dict(a='forward', b='aft')}
    for sd in ('SS', 'PS'):
        for r in 'ab':
            for i, (z0, z1) in enumerate(zip(zz[:-1], zz[1:])):
                add(f'core_board_{fwd[sd][r]}_{sd.lower()}_{i:02d}', 'foam', functools.partial(lambda sd, r, z0, z1: ((solids(sd, r) & box(-6000*k, 6000*k, -6000*k, 6000*k, z0+.8, z1-.8))-[cyl(-150*k, 9*k, 35.2*k, 'Z').moved(skin(r_, a_)) for r_, a_ in REC if z0-60*k < r_ < z1+60*k and ('SS' if a_ < .5 else 'PS') == sd and r == ('a' if a_ < .5 else 'b')]).solids()[0], sd, r, z0, z1), tol=20, what='foam board of the sandwich shell, about 1.2 m long', process='sawn, scored into squares so that it follows the curve', located_by='neighbouring boards', held_by='infusion resin', access='none')
    # the cap is thicker than the foam beside it: a filler strip takes the step
    def wedge(sd, e):
        G = []
        for s in cut(.102, .75):
            c = b.arcs(sd, 'cap', s)[e]; per = b.loop(float(s))[4]; sg_ = -1 if e == 0 else 1; h = max(.6*k, b.depths('inner_cap', s)[1]-b.depths('inner_a', s)[1]-.3); w = 14*k+1.6*h; d0 = b.depths('inner_a', s)[1]+.1; p_, q_ = b.below(sd, s, [c+sg_*.4*k/per, c+sg_*w/per], d0, d0+h); G.append([p_[0], p_[1], q_[1]*.04+p_[1]*.96, q_[0]])
        return loft_poly(np.array(G))
    for sd in ('SS', 'PS'):
        for e in (0, 1): add(f'cap_edge_filler_{sd.lower()}_{e}', 'adhesive', functools.partial(wedge, sd, e), what='filler strip at the edge of the carbon cap: no sharp step for the load to trip over', process='laid in dry, infused with the shell', located_by='edge of the planks', held_by='resin', access='none')
    # webs: skin, foam, skin; feet of glass on the caps; glue under the feet
    SW = cut(.1, .94)
    hole = lambda r, up: (r-300*k, .35 if up else .51); holes_ = lambda: [on_web(1, *hole(r, a < .5), 1) for r, a in REC]
    def web_layer(i, u0, u1):
        G = []
        for s in SW:
            w = b.web(i, [s])[0]; t = np.linalg.norm(w[0]-w[1]); f, sk = layer(f'web{i}_filler', s)*k, layer(f'web{i}_skinLE', s)*k; X = {0: 0, 1: sk, 2: sk+f, 3: 2*sk+f}; a, c = X[u0]/t, X[u1]/t; G.append([w[0]+(w[1]-w[0])*(a+1e-4), w[0]+(w[1]-w[0])*(c-1e-4), w[3]+(w[2]-w[3])*(c-1e-4), w[3]+(w[2]-w[3])*(a+1e-4)])
        w = loft_poly(np.array(G))
        for l in holes_() if i else (): w = w-cyl(-90*k, 20*k, 16*k, 'Z').moved(l)                             # one by one: the kernel forgets some of many
        return w
    def width(i, sd, s, nrm, h_):
        """how far a foot reaches from the web: with its bead of glue it stays on the cap, because the skin beside the cap lies higher or lower"""
        a = arc(f'web{i}', 'start' if sd == 'SS' else 'end', s); per = b.loop(float(s))[4]; dq = 60*k/per; q, = b.below(sd, s, [a-dq, a+dq], b.skin(s)+5); c0, c1 = b.arcs(sd, 'cap', s); w = b.web(i, [s])[0]; return max(16*k, min(78*k, .11*h_+30*k, ((c1-a) if (q[1]-q[0])@nrm > 0 else (a-c0))*per-np.linalg.norm(w[0]-w[1])/2-17*k))
    def foot_at(i, sd, h, s):
        w = b.web(i, [s])[0]; c = ((0, 1) if sd == 'SS' else (3, 2))[h]; o = w[(3, 2)[h] if sd == 'SS' else (0, 1)[h]]; p = w[c]; up = unit(o-p); nrm = unit(p-w[((1, 0) if sd == 'SS' else (2, 3))[h]]); a = arc(f'web{i}', 'start' if sd == 'SS' else 'end', s); per = b.loop(float(s))[4]; dq = 60*k/per
        q = b.below(sd, s, [a-dq, a+dq], b.skin(s)+5); u = unit(q[0][1]-q[0][0]); u = u*np.sign(u@nrm); vv = unit(up-u*(up@u)); wd = width(i, sd, s, nrm, np.linalg.norm(o-p)); return p, u, vv, up, nrm, wd
    for i, nm in enumerate(('forward', 'aft')):
        J = dict(process='infused flat, bonded on a jig', located_by='web jig', held_by='adhesive to the caps', access='crawler; a person as far as about 40 m')
        add(f'web_skin_le_{i}', 'glass_laminate', functools.partial(web_layer, i, 0, 1), what=f'{nm} shear web, skin towards the leading edge, glass at plus and minus 45 degrees', **J); add(f'web_foam_{i}', 'foam', functools.partial(web_layer, i, 1, 2), what=f'{nm} shear web, foam core', **J); add(f'web_skin_te_{i}', 'glass_laminate', functools.partial(web_layer, i, 2, 3), what=f'{nm} shear web, skin towards the trailing edge', **J)
        for e, (sd, c) in enumerate((('SS', (0, 1)), ('PS', (3, 2)))):
            for h, face in enumerate((-1, 1)):
                def foot(i=i, sd=sd, c=c, h=h, face=face, what='foot'):
                    G = []
                    for s in SW:
                        w = b.web(i, [s])[0]; p = w[c[h]]; o = w[(3, 2)[h] if sd == 'SS' else (0, 1)[h]]; up = unit(o-p); nrm = unit(w[c[h]]-w[c[1-h]]); a = arc(f'web{i}', 'start' if sd == 'SS' else 'end', s); per = b.loop(float(s))[4]; dq = 60*k/per; u = unit(b.below(sd, s, [a+dq], b.skin(s)+5)[0][0]-b.below(sd, s, [a-dq], b.skin(s)+5)[0][0]); u = u*np.sign(u@nrm); wd = width(i, sd, s, nrm, np.linalg.norm(o-p)); t = 2.4*k; hh = min(90*k, .3*np.linalg.norm(o-p)); vv = unit(up-u*(up@u))
                        if what == 'foot': G.append([p+nrm*.05, p+u*wd, p+u*wd+vv*t, p+nrm*(t+4*k)+vv*(t+.1), p+nrm*t+vv*(t+4*k), p+nrm*t+up*hh, p+nrm*.05+up*hh])
                        else:
                            sg = 1 if (b.below(sd, s, [a+dq], b.skin(s)+5)[0][0]-b.below(sd, s, [a-dq], b.skin(s)+5)[0][0])@nrm > 0 else -1; w_ = wd+np.linalg.norm(w[0]-w[1])/2; q, = b.below(sd, s, [a+sg*(w_+x_*k)/per for x_ in (.2, 11)], b.depths('inner_cap', s)[1]+.15); lo = np.array([min((q_-p)@vv, -.6*k) for q_ in q]); G.append([p+u*(wd+.12)+vv*lo[0], p+u*(wd+11*k)+vv*lo[1], p+u*(wd+13*k)+vv*(lo[1]*.35), p+u*(wd+8*k)+vv*3.5*k, p+u*(wd+.12)+vv*(t+2.2*k)])
                    return loft_poly(np.array(G))
                add(f'web_foot_{i}_{sd.lower()}_{h}', 'glass_laminate', foot, what='foot of the web: glass laid round the corner onto the cap', **J); add(f'web_glue_edge_{i}_{sd.lower()}_{h}', 'adhesive', functools.partial(foot, what='bead'), what='glue pressed out beside the web foot: an unbroken bead shows that the joint is full', process='paste adhesive, scraped while soft', located_by='-', held_by='-', access='crawler')
            def bond(i=i, sd=sd, c=c):
                G = []
                for s in SW:
                    E_ = []
                    for h in (0, 1): p, u, vv, up, nrm, wd = foot_at(i, sd, h, s); E_.append((p+u*wd-vv*.12, p-vv*.12))
                    a = arc(f'web{i}', 'start' if sd == 'SS' else 'end', s); per = b.loop(float(s))[4]; w_ = wd+np.linalg.norm(E_[0][1]-E_[1][1])/2; o, = b.below(sd, s, [a-w_/per, a, a+w_/per], b.depths('inner_cap', s)[1]+.1); h = 0 if np.linalg.norm(E_[0][0]-o[2]) < np.linalg.norm(E_[1][0]-o[2]) else 1; G.append([*o, E_[h][0], E_[h][1], E_[1-h][1], E_[1-h][0]])
                return loft_poly(np.array(G))
            add(f'web_glue_{i}_{sd.lower()}', 'adhesive', bond, what='glue line under the web, 6 mm: the only thing that holds the web to the cap', process='paste adhesive from a mixing head, mould halves closed on it', located_by='web jig', held_by='-', access='ultrasonic scan from outside')

    # glue is never even: lumps where the mixing head paused, runs down the web from the upper joint. The lumps are gone: they stood in the beads and skins
    bead_at = lambda i, sd, h, r: foot_at(i, sd, h, r/L)
    rg = np.random.default_rng(23); runs = [[] for _ in range(3)]
    for i in (0, 1):
        for sd in ('SS', 'PS'):
            for h in (0, 1):
                if sd == 'PS':
                    for r in np.sort(rg.uniform(12000, 34000, 9))*k: p, u, vv, up, nrm, wd = bead_at(i, sd, h, float(r)); t_ = min(94*k, .3*np.linalg.norm(b.web(i, [r/L])[0][0]-b.web(i, [r/L])[0][3])+4*k); runs[int(rg.integers(3))].append(pl(p+up*t_+nrm*(.1), nrm, up))
    for j, l_ in enumerate((60, 110, 190)):
        def run_(l_=l_, j=j):
            x = np.linspace(0, 1, 9); wd = np.array([10, 8, 6, 5, 4.6, 4.6, 5.2, 6.4, 2.]); hh = wd*.62; wob = np.sin(x*5+j*2)*3*(1-x*.4); a = np.linspace(0, np.pi, 7); return ruled(np.array([[(q*l_*k, (w0+c*w1)*k, d_*h1*k) for c, d_ in zip(np.cos(a), np.sin(a))] for q, w0, w1, h1 in zip(x, wob, wd, hh)]))
        spread(f'glue_run_{j}', 'adhesive', run_, runs[j], what='glue that ran down the web before it set')
    # ================================================================ lightning
    fc, rc = .42, 11*k; R0, R1 = 12000*k, 109500*k
    cab = lambda r, lift=rc+2.5*k: (lambda p, n, u: p+n*lift)(*web_pt(0, r, fc, 1)); clamps = np.arange(12200*k, 109200*k, 1000*k); collinear = lambda p, d, *h: [p+d*x*k for x in h]
    def cable_():
        rr = np.arange(R0+150*k, R1, 1000*k); return rope([cab(r) for r in rr], rc, 12)
    add('lightning_cable', 'copper', cable_, tol=6, what='lightning cable from the tip to the root: 50 mm2 class copper braid, the carbon must never carry the strike', process='braided, insulated', located_by='forward web', held_by='clamp every metre', access='crawler')
    def clamp(): a = box(-17*k, 17*k, -48*k, 48*k, 0, 2.4*k)+(tube(-17*k, 17*k, rc+.15*k, rc+3.2*k, 'X') & box(-20*k, 20*k, -20*k, 20*k, -rc-1.2*k, 20*k)).moved(Location((0, 0, rc+2.5*k))); return a-cyl(-20*k, 20*k, rc+.12*k, 'X').moved(Location((0, 0, rc+2.5*k)))-[cyl(-1, 4*k, 2.45*k, 'Z').moved(Location((0, y*k, 0))) for y in (-36, 36)]
    spread('cable_clamp', 'aluminium', clamp, [on_web(0, r, fc, 1) for r in clamps], tol=6, what='saddle clamp of the lightning cable, one a metre: a loose cable whips itself through', process='pressed', located_by='web', held_by='glue and two rivets')
    spread('cable_clamp_rivet', 'steel_bolt', lambda: cyl(-6*k, 2.4*k, 2.4*k, 'Z')+(Sphere(5*k) & box(-6*k, 6*k, -6*k, 6*k, 0, 6*k)).moved(Location((0, 0, 2.3*k))), [on_web(0, r, fc, 1)*Location((0, y*k, 0)) for r in clamps for y in (-36, 36)], tol=5, what='blind rivet')
    rec = REC; tip = TIPS                                           # the outermost pair stands outside the drain hole: water must not sit beyond the point of the strike
    spread('receptor', 'copper', lambda: cyl(-7*k, .8*k, 35*k, 'Z')-extrude(RegularPolygon(7*k, 6), 5*k).moved(Location((0, 0, -3.5*k))), [skin(r, a) for r, a in [*rec, *tip]], tol=6, what='lightning receptor: metal disc level with the skin, the point the strike is meant to find', process='turned, screwed into its block', located_by='block', held_by='thread', access='rope')
    for r_ in sorted({r for r, _ in [*rec, *tip]}):
        t_ = [thick(r, a) for r, a in [*rec, *tip] if r == r_]
        def block(t=max(t_)): return cyl(-t-1, -7.1*k, 35*k, 'Z')+cyl(-t-34*k, -t-.5, 42*k, 'Z')+cyl(-t-52*k, -t-30*k, 16*k, 'Z') if t > 8*k else cyl(-t-34*k, -max(t, 7*k)-.5, 42*k, 'Z')+cyl(-t-52*k, -t-30*k, 16*k, 'Z')
        spread(f'receptor_block_{r_/1000/k:.0f}m', 'aluminium', block, [skin(r, a) for r, a in [*rec, *tip] if r == r_], tol=8, what='receptor block: fills the opening in the sandwich under the disc and stands inside the skin', process='cast, embedded in glass', held_by='laminate')
    def leadpts(r, a): s = 'SS' if a < .5 else 'PS'; p = xyz(skin(r, a, True)); q = cab(r-350*k); return p, q
    # ================================================================ outside: edge, vortex strips, serrations
    E0, E1, nE = 95600*k, 116200*k, 14; ez = np.linspace(E0, E1, nE+1)
    def le_strip(z0, z1, w0, w1, t0, t1, m=9):
        """thin shell on the leading edge between arc half-widths, thickness fades to its rims"""
        O, I = [], []
        for z in np.linspace(z0, z1, 4):
            s = z/L; per = b.loop(float(s))[4]; w = np.interp(z, (E0, E1), (w0, w1))*k/per; a = b.le(s)+np.linspace(-w, w, m); q = np.linspace(-1, 1, m); t = t1+(t0-t1)*(1-np.abs(q)**4); O.append([b.at(s, [x], -h)[0] for x, h in zip(a, t)]); I.append(b.at(s, a, -.05))
        return loft_grids(np.array(O), np.array(I))
    for i in range(nE): add(f'edge_shell_{i:02d}', 'gelcoat_white', functools.partial(le_strip, ez[i]+2*k, ez[i+1]-2*k, 230, 120, 4.5*k, 3.2*k), tol=6, what='leading-edge shell: soft polyurethane that takes the rain at up to 95 m/s', process='moulded, glued on', located_by='paint line', held_by='flexible adhesive', access='rope or robot, replaced when worn')
    # numbers and sling marks, painted
    for i in (1, 2, 3):
        for a, u in ((.25, 1), (.75, -1)):
            q = add(f'blade_number_{i}_{"s" if u > 0 else "p"}', 'paint_dark', functools.partial(lambda i: Compound(children=[extrude(f, 2.3*k) for f in Text(str(i), 620*k).faces()]), i), [skin(3600*k, a)*Location((0, 0, .1), (0, 0, 90))], what='number of the blade, painted'); q.node = f'blade_{i}'
    spread('sling_mark', 'paint_red', lambda: extrude(make_face(Polyline((-14*k, -350*k), (14*k, -350*k), (14*k, 350*k), (-14*k, 350*k), close=True)), 2.3*k), [skin(r*k, a)*Location((0, 0, .1)) for r in (17000, 21000, 72500, 76500) for a in (.10, .70, .90, .30)], what='mark for the lifting sling')
    def dot(r0, sg, R_=300*k):
        O, I = [], []
        for z in r0+R_*np.sin(np.linspace(-1.45, 1.45, 9)):
            s = float(z/L); per = b.loop(s)[4]; a = b.le(s)+sg*650*k/per+np.linspace(-1, 1, 7)*math.sqrt(R_**2-(z-r0)**2)/per; O.append(b.at(s, a, -1.1*k)); I.append(b.at(s, a, -.05))
        return loft_grids(np.array(O), np.array(I))
    for i, r_ in enumerate((87000, 97000, 107000)):
        for sg, q_ in ((-1, 's'), (1, 'p')): add(f'hover_mark_{i}_{q_}', 'paint_red', functools.partial(dot, r_*k, sg), tol=6, what='red dot of 600 mm near the leading edge: a helicopter pilot judges the distance to the blade by three of them', process='sprayed through a stencil', located_by='tape measure from the tip', held_by='paint', access='rope')
    # vortex generators
    vz = [np.arange(15000, 54000, 262)*k, np.arange(15000, 30000, 262)*k]
    def vg(h, w):
        def f():
            s = box(-140*k, 140*k, -w*.75*k, w*.75*k, .1*k, 3.2*k)
            for x in (-70, 70):
                for sg in (-1, 1): s += extrude(make_face(Polyline((-w*.6*k, 0, 3*k), (w*.6*k, 0, 3*k), (w*.5*k, 0, h*k), (w*.32*k, 0, h*k), close=True)), 1.*k, both=True).moved(Location((0, 0, 0), (0, 0, 90+sg*16))).moved(Location(((x+sg*w*.36)*k, 0, 0)))
            return s
        return f
    J = dict(what='vortex strip: small fins that stir fast air into the slow layer near the skin, so that the flow stays on the thick inner blade', process='injection moulded', located_by='template', held_by='double-sided tape and edge seal', access='rope')
    vq = lambda z0, z1, a: [skin(float(r), a) for r in np.arange(z0, z1, 286)*k]
    spread('vortex_strip_large', 'plastic_grey', vg(34, 84), vq(9000, 31000, .215), **J); spread('vortex_strip', 'plastic_grey', vg(22, 58), vq(31000, 58000, .245)+vq(9000, 24000, .135), **J)
    # serrations
    tz = np.arange(80000, 114500, 503)*k
    def te_frame(r):
        s = r/L; p = b.at(s, [1.], 0.)[0]; q = b.at(s, [.985], 0.)[0]; p2 = b.at((r+60)/L, [1.], 0.)[0]; aft = unit(p-q); u = unit(p2-p); u = unit(u-aft*(u@aft)); nn = np.cross(u, aft); c = b.at(s, np.linspace(.05, .45, 9), 0.).mean(0); nn = nn*np.sign(nn@(p-c)); return pl(p+nn*.05, nn, u)
    def serr(l):
        def f():
            pts = [(-249*k, -80*k), (249*k, -80*k), (249*k, 6*k)]
            for i in range(6): x = 249*k-i*83*k; pts += [(x-41.5*k, l*k), (x-83*k, 6*k)]
            return pts
        def g(): return extrude(make_face(Polyline(*f(), close=True)), 3*k).moved(Location((0, 0, 2.2*k)))
        return g
    sg = lambda r: te_frame(r); fr = [sg(float(r)) for r in tz]
    # aft must be +y of the frame: turn the frame where the hand came out the other way
    def fix(l, r): p = b.at(float(r)/L, [1.], 0.)[0]; q = b.at(float(r)/L, [.985], 0.)[0]; y = l.position; h = (l*Location((0, 10, 0))).position-l.position; return l if h.dot(Vector(*map(float, p-q))) > 0 else l*Location((0, 0, 0), (0, 0, 180))
    fr = [fix(l, r) for l, r in zip(fr, tz)]
    for j, (l0, sel) in enumerate(((330, slice(0, 22)), (280, slice(22, 44)), (220, slice(44, None)))): spread(f'serration_{j}', 'gelcoat_white', serr(l0), fr[sel], tol=5, what='trailing-edge serrations: break up the swishing noise', process='injection moulded', located_by='trailing edge', held_by='adhesive tape and sealant', access='rope')
    spread('serration_tape', 'plastic_black', lambda: box(-247*k, 247*k, -78*k, -8*k, .1, 2.15*k), fr, what='foam tape under a serration panel, 70 mm wide')
    dr = [skin(r, a) for r, a in DRAIN]; spread('drain_grommet', 'steel_machined', lambda: tube(-9*k, 1.2*k, 5*k, 9*k, 'Z')+tube(.2*k, 2*k, 9*k, 15*k, 'Z'), dr, tol=4, what='drain hole: lets condensed water out before it freezes or boils in a strike')

    # ---------------------------------------------------------------- the way from the web down to the root
    wall = lambda r, a, h: (lambda l: xyz(l*Location((0, 0, h))))(skin(float(r), a, True)); ar = .335; ang = math.radians(0)
    pz = np.array([0, Ri-190*k, 0]); aw = min(np.linspace(.02, .48, 200), key=lambda a: abs(math.atan2(*b.at(1500*k/L, [a], 0.)[0][[0, 1]])))         # arc straight above the gland
    along = lambda r: float(np.interp(r, (1700*k, 8700*k), (aw, .2375))); rx = float(np.interp(.118, (aw, .2375), (1700*k, 8700*k))); hc = lambda r: rc+2.5*k+16*k*math.exp(-((r-rx)/(260*k))**2)              # it steps over the lamp cable
    path = [cab(R0+150*k), cab(R0+20*k)+[0, 0, -60*k], (cab(R0)+wall(10900*k, .2375, 120*k))/2+[0, 0, -250*k], wall(10400*k, .2375, rc+30*k), wall(10150*k, .2375, rc+10*k)]+[wall(r, along(r), hc(r)) for r in np.arange(9950*k, 1850*k, -150*k)]+[pz+[0, 0, 1290*k], pz+[0, 0, 1000*k], pz+[0, 0, 880*k], pz+[0, 0, 780*k], np.array([0, 2350*k, 420*k]), np.array([0, 2350*k, 260*k]), np.array([0, 2350*k, 130*k])]
    add('lightning_cable_root', 'copper', lambda: rope(through(path, 80), rc, 10), tol=6, what='lightning cable, root end: leaves the web, runs along the wall and through the closing plate', process='braided, insulated', held_by='clamps', access='from the walkway')
    def rootclamp(): return clamp()
    def flat_(r):                                               # both feet on one surface: beside the cap the wall drops by a centimetre, so a clamp slides on along the cable until it is past that edge
        while any(abs(along(r)-q)*b.loop(float(r/L))[4] < 56*k for q in b.arcs('SS', 'cap', float(r/L))): r += 25*k
        return r
    rl = [skin(float(r), along(r), True) for r in map(flat_, np.arange(2300, 9500, 700)*k) if abs(r-rx) > 560*k]              # at the very points the cable is led through
    add('wall_clamp', 'aluminium', rootclamp, rl, tol=6, what='saddle clamp on the wall'); add('wall_clamp_rivet', 'steel_bolt', lambda: cyl(-6*k, 2.4*k, 2.4*k, 'Z')+(Sphere(5*k) & box(-6*k, 6*k, -6*k, 6*k, 0, 6*k)).moved(Location((0, 0, 2.3*k))), [l*Location((0, y*k, 0)) for l in rl for y in (-36, 36)], tol=5, what='blind rivet')
    pg_ = [Location((0, 0, 0), (0, 0, 90))*Location((Ri-190*k, 0, 0))]; pb_ = [Location((0, 0, 0), (0, 0, 90+60*i))*Location((Ri-190*k, 0, 0)) for i in range(1, 6)]; pn_ = lambda: (extrude(RegularPolygon(27*k, 6), 9*k)-cyl(-1, 12*k, 16.7*k, 'Z')).moved(Location((0, 0, zb+T+.1)))
    add('plate_gland', 'brass', lambda: tube(zb-22*k, zb-.1, rc+.3*k, 24*k, 'Z')+tube(zb-1, zb+T+11*k, rc+.3*k, 16.6*k, 'Z'), pg_, tol=5, what='gland where the lightning cable passes the closing plate, thread M33 x 1.5 (stated, not drawn)'); add('plate_gland_nut', 'brass', pn_, pg_, tol=5, what='nut M33 x 1.5 of the gland, screwed on from the other side of the closing plate')
    add('plate_blank', 'brass', lambda: cyl(zb-14*k, zb-.1, 24*k, 'Z')+cyl(zb-1, zb+T+11*k, 16.6*k, 'Z'), pb_, tol=5, what='plug of a spare opening, thread M33 x 1.5 (stated, not drawn)'); add('plate_blank_nut', 'brass', pn_, pb_, tol=5, what='nut M33 x 1.5 of the plug, screwed on from the other side of the closing plate')
    lug = Location((0, 2350*k, 0)); add('cable_lug', 'copper', lambda: tube(62*k, 129*k, rc+.1*k, 15*k, 'Z').fuse(box(-17*k, 17*k, -4*k, 4*k, 28*k, 63*k)+box(-17*k, 17*k, -4*k, 4*k, 60*k, 66*k)) - cyl(-20*k, 20*k, 8.5*k, 'Z').moved(Location((0, 0, 45*k), (90, 0, 0))), [lug], what='pressed cable lug, M16: here the lead goes over to the hub')
    # three brackets carry the free end between the closing plate and the lug
    pc = through(path, 20); zs = [z*k for z in (230, 470, 700)]; cz = [pc[np.argmin(abs(pc[:, 2]-z))] for z in zs]
    def inner_y(z): q = b.at(z/L, np.linspace(.002, .998, 500), b.depths('inner_a', z/L)[1]); q = q[q[:, 1] > 0]; return float(q[np.argmin(abs(q[:, 0])), 1])           # the published root ring does not stand quite central to the pitch axis
    for i, (z, c) in enumerate(zip(zs, cz)):
        def standoff(z=z, c=c): y0, yw = float(c[1]), inner_y(z)-9.5*k; m_ = Location((float(c[0]), y0, z)); return (box(-26*k, 26*k, rc+1.5*k, yw-y0-3*k, -3*k, 3*k)+box(-40*k, 40*k, yw-y0-4*k, yw-y0+1*k, -45*k, 45*k)+tube(-14*k, 14*k, rc+.2*k, rc+5*k, 'Z')+box(-5*k, 5*k, rc+4*k, rc+34*k, -30*k, 2*k)).moved(m_)
        add(f'lead_standoff_{i}', 'galvanised', standoff, what='bracket that holds the lightning lead clear of the root wall'); add(f'lead_standoff_glue_{i}', 'adhesive', functools.partial(lambda z, c: box(-44*k, 44*k, inner_y(z)-8.4*k-float(c[1]), inner_y(z)-1.2*k-float(c[1]), -49*k, 49*k).moved(Location((float(c[0]), float(c[1]), z))), z, c), what='glue pad under the bracket: nothing is drilled into the root')
    # the carbon caps are tied to the cable, or a strike jumps from the one to the other inside the blade
    def bond_mesh(sd, r):
        S = [(r-50*k)/L, (r+50*k)/L]; O_, I_ = b.grid(sd, 'cap', 'inner_cap', S, 18); d_ = np.linalg.norm(I_-O_, axis=2, keepdims=True); return loft_grids(O_, O_+(I_-O_)*np.minimum(1, .5*k/d_))
    def bond_box(): return box(-22*k, 22*k, -34*k, 34*k, .3*k, 2*rc+10*k)-cyl(-30*k, 30*k, rc+.15*k, 'X').moved(Location((0, 0, rc+2.5*k)))-[cyl(rc+4*k, 60*k, 6.2*k, 'Z').moved(Location((0, 0, rc+2.5*k), (z_, 0, 0))) for z_ in (90, -90)]
    BR = [r for r, _ in BOND['SS'][1:]]; rb_ = BOND['SS'][0][0]; ab_ = along(rb_); zc_ = rc+2.5*k
    o_ = skin(rb_, ab_, True); q_ = xyz(o_.inverse()*Location(tuple(map(float, wall(rb_+100*k, along(rb_+100*k), 0))))); CF = [o_*Location((0, 0, 0), (0, 0, math.degrees(math.atan2(q_[1], q_[0]))))]+[on_web(0, r, fc, 1) for r in BR]       # at the root the cable runs aslant
    add('cap_bond_connector', 'brass', bond_box, CF, tol=5, what='connector: the straps of both carbon caps to the lightning cable', process='cast brass, bolted', held_by='two halves bolted round the cable')
    for sd in ('SS', 'PS'):
        for i, (r, a) in enumerate(BOND[sd]):
            t_ = b.skin_in(r/L); u_ = skin(r, a, True); nm = f'{sd.lower()}_{i}'
            add(f'cap_bond_mesh_{nm}', 'copper', functools.partial(bond_mesh, sd, r), tol=12, what='copper mesh across the carbon cap, laid under the inner skin', process='expanded copper foil, wetted out with the inner skin', located_by='chalk line', held_by='infusion resin', access='none after bonding')
            add(f'cap_bond_stud_{nm}', 'brass', functools.partial(lambda t: cyl(-t+.6*k, 18*k, 12*k, 'Z'), max(t_, 1*k)), [u_], tol=4, what='stud: brings the mesh on the carbon cap out through the inner skin', process='turned, soldered to the mesh', held_by='laminate')
            def strap(sd=sd, r=r, a=a, i=i):
                per = b.loop(float(r/L))[4]; end = lambda q: (lambda y_: [xyz(CF[i]*Location((0, y_*d_, zc_))) for d_ in (78*k, 55*k, rc+5*k)])(1 if xyz(CF[i].inverse()*Location(tuple(map(float, q))))[1] > 0 else -1)
                if i == 0:                                      # at the root there is no web: along the wall
                    e = ab_+(sd == 'PS'); g = (18.6*k)/per*(1 if e > a else -1); q = [wall(r, a+g*.98, 8*k)]+[wall(r, float(x) % 1, 6.6*k+(22*k*math.exp(-((float(x) % 1-.118)*per/(170*k))**2) if sd == 'PS' else 0)) for x in np.linspace(a+4*g, e-g*8, max(4, int(abs(e-a)*per/(110*k))))]; return rope(through(q+end(q[-1]), 40), 6*k, 8)            # the one from the pressure side takes the shorter way, over the trailing edge, and steps over the lamp cable
                p = lambda f, h: (lambda q: q[0]+q[1]*h)(web_pt(0, r, f, 1)); H = float(np.linalg.norm(p(1, 0)-p(0, 0))); v = 1 if sd == 'PS' else -1; f0 = 1. if sd == 'PS' else 0.; at_ = lambda d, h: p(f0-v*d/H, h); m_ = xyz(skin(r, a, True)); w_ = unit(p(f0, 0)-m_); n_ = unit(xyz(u_*Location((0, 0, 1)))-m_); w_ = unit(w_-n_*(w_@n_)); D = float(abs((m_-p(f0, 0))@web_pt(0, r, f0, 1)[1]))
                q = [m_+w_*12.2*k*1.5+n_*9*k, m_+w_*60*k+n_*7*k]; d2 = max(90*k, D-190*k)
                if D > 300*k: q.append(m_+w_*(D-215*k)+n_*9*k)
                h_ = float(H*(fc if sd == 'SS' else 1-fc)); up = min(200*k, .45*h_); q += [at_(up, 24*k)]+[at_(float(x), 6.8*k) for x in np.linspace(up+90*k, h_-150*k, max(2, int((h_-240*k-up)/(400*k)))) if h_-150*k > up+90*k]
                return rope(through(q+end(q[-1]), 40), 6*k, 8)
            add(f'cap_bond_strap_{nm}', 'copper', strap, tol=5, what='strap from the carbon cap to the lightning cable', process='tinned copper braid 50 mm2, sleeved', held_by='pressed lugs, glued down on its way')
    # leads from the receptors through the aft web to the cable
    tw = lambda rh_: float(np.linalg.norm(b.web(1, [rh_/L])[0][0]-b.web(1, [rh_/L])[0][1]))
    rec2 = [(r, a, *hole(r, a < .5)) for r, a in rec]
    hl = [on_web(1, r, f, 1) for _, _, r, f in rec2]
    for i, (r, a, rh_, f) in enumerate(rec2):
        def lead(r=r, a=a, rh_=rh_, f=f):
            t_ = thick(r, a); up = skin(r, a); B_ = lambda h: xyz(up*Location((0, 0, -t_-h*k))); p, nn, u = web_pt(1, rh_, f, 1); t = tw(rh_); c = cab(rh_-160*k, rc+2.5*k)+web_pt(0, rh_-160*k, fc, 1)[2]*(10*k if a < .5 else -10*k); n0 = web_pt(0, rh_, fc, 1)[1]
            return rope(through([B_(52.2), B_(75), B_(100)+[0, 0, -30*k], *collinear(p, nn, 110, 60, 20), *collinear(p-nn*t, -nn, 5, 40, 62), *collinear(c, n0, 90, 60, 40), c+n0*(rc+4.5*k)], 30), 6*k, 8)
        add(f'receptor_lead_{i:02d}', 'copper', lead, tol=4, what='lead from a receptor to the lightning cable', process='insulated copper', held_by='grommet and clamp')
    # the outermost pair: its lead lies on the inner skin of the hollow tip, where the webs have ended
    r9 = float(np.arange(R0+150*k, R1, 1000*k)[-1]); c0 = cab(r9); ax = unit(cab(r9)-cab(r9-200*k)); lie = 8*k+2.5*k; zt = np.arange(111400*k, 115600*k, 600*k)
    add('tip_lead', 'copper', lambda: rope(through([c0+ax*4*k, c0+ax*250*k, c0+ax*500*k, c0+ax*860*k, wall(110750*k, .66, 40*k), wall(111150*k, .66, lie+2*k), *(wall(float(r), .66, lie) for r in zt), wall(115700*k, .66, lie), wall(115860*k, .66, 60*k), wall(115960*k, .66, 84*k), wall(115991*k, .66, 53*k)], 60), 8*k, 10), tol=4, what='lead of the outermost receptors, laid on the inner skin of the tip', process='insulated copper', held_by='saddles glued to the skin', access='none after bonding')
    add('tip_lead_bridge', 'copper', lambda: rope(through([wall(116010*k, .66, 53*k), wall(116025*k, .66, 100*k), wall(116025*k, .34, 100*k), wall(116002*k, .34, 53*k)], 14), 6*k, 8), tol=4, what='lead across the tip: joins the receptors of the two faces')
    add('tip_lead_splice', 'aluminium', lambda: tube(-70*k, 70*k, rc+.2*k, rc+3.5*k, 'Z').moved(pl(c0, ax, [1., 0, 0])), tol=6, what='crimped sleeve: main cable to tip lead')
    spread('tip_lead_saddle', 'aluminium', lambda: box(-17*k, 17*k, -36*k, 36*k, 0, 2.2*k)+(tube(-17*k, 17*k, 8.15*k, 11*k, 'X') & box(-20*k, 20*k, -20*k, 20*k, -9*k, 20*k)).moved(Location((0, 0, lie)))-cyl(-20*k, 20*k, 8.12*k, 'X').moved(Location((0, 0, lie))), [skin(float(r), .66, True) for r in zt[1:]], tol=6, what='saddle of the tip lead, glued to the skin')
    spread('web_grommet', 'rubber', lambda: tube(-60*k, 6*k, 6.2*k, 15.8*k, 'Z')+tube(.1, 6*k, 15*k, 26*k, 'Z'), hl, tol=5, what='rubber grommet where a lead passes the web')
    spread('lead_connector', 'brass', lambda: box(-22*k, 22*k, -16*k, 16*k, rc+2.5*k-15*k+1.5*k, rc+2.5*k+rc+20*k)-cyl(-30*k, 30*k, rc+.15*k, 'X').moved(Location((0, 0, rc+2.5*k)))-[cyl(rc*2+3*k, 60*k, 6.3*k, 'Z').moved(Location((x*k, 0, 0))) for x in (-10, 10)], [on_web(0, r-160*k, fc, 1) for _, _, r, _ in rec2 if True][::2], tol=5, what='connector: lead to main cable', process='cast brass, bolted')
    # ================================================================ glue at the edges
    def edge_glue(sd):
        G = []
        for s in cut(.102, .96):
            le = b.le(s); per = b.loop(float(s))[4]; w = np.interp(s, (.1, .96), (90, 45))*k/per; a = np.linspace(le-w, le-.05/per, 5) if sd == 'SS' else np.linspace(le+.05/per, le+w, 5); d0 = b.depths('inner_le', s)[1]; o, q = b.below(sd, s, a, d0+.05, d0+9*k); G.append([*o, *q[::-1]])
        return loft_poly(np.array(G))
    for sd in ('SS', 'PS'): add(f'le_glue_{sd.lower()}', 'adhesive', functools.partial(edge_glue, sd), what='glue seam behind the leading edge, where the two shells meet', process='paste adhesive, overlaminated', held_by='-', access='inside, crawler')
    def te_glue():
        G = []
        for s in cut(.102, .94):
            per = b.loop(float(s))[4]; d0 = b.depths('inner_te', s)[1]; P_ = lambda sd, a: b.below(sd, s, [a], d0+.4)[0][0]; gap_ = lambda a: float((P_('PS', 1-a)-P_('SS', a))@unit(b.at(s, [1-a], 0.)[0]-b.at(s, [a], 0.)[0])); aa = np.linspace(.004, .10, 60); g_ = np.array([gap_(a) for a in aa]); a0 = aa[np.argmax(g_ > 6*k)]; a1 = min(a0+130*k/per, .11); am = (a0+a1)/2
            G.append([P_('SS', a0), P_('SS', am), P_('SS', a1), (P_('SS', a1)*.5+P_('PS', 1-a1)*.5)+unit(P_('SS', a0)-P_('SS', a1))*30*k, P_('PS', 1-a1), P_('PS', 1-am), P_('PS', 1-a0)])
        return loft_poly(np.array(G))
    add('te_glue', 'adhesive', te_glue, what='glue wedge in the trailing edge, hollowed on its inner side by the scraper', process='paste adhesive', held_by='-', access='crawler')
    # the trailing edge is blunt, up to 120 mm at 40 m from the root: a strip closes it from the root to the tip
    def aft_(s): A, B_ = b.at(s, [0., 1.], 0.); m, q = (A+B_)/2, b.at(s, [.02, .98], 0.).mean(0); u = unit(B_-A); e = m-q; e = e*[1, 1, 0]; return A, B_, u, unit(e-u*(e@u))
    def te_strip():
        G = []
        for s in np.r_[2*k/L, SR[1:]]: A, B_, u, e = aft_(float(s)); gp = np.linalg.norm(B_-A); w_ = u*min(b.skin(float(s))+.5, .3*gp); d = b.depths('inner_te' if .09 < s < .76 else 'inner_a', float(s))[1]; pr = max(0., *((b.at(float(s), [a_], d)[0]-A)@e for a_ in (0., 1.)))+.3; G.append([A+e*.1, A+w_+e*pr, B_-w_+e*pr, B_+e*.1, B_+e*(pr+3*k)-u*min(.8*k, .2*gp), A+e*(pr+3*k)+u*min(.8*k, .2*gp)])
        return loft_poly(np.array(G))
    add('te_strip', 'gelcoat_white', te_strip, what='strip that closes the blunt trailing edge; the thick inner blade ends in a flat up to 120 mm high, which costs little lift and carries much load', process='glass laid over both halves, filled and painted', located_by='edges of the two halves', held_by='laminated on', access='rope')
    def te_joint():
        G = []
        for s in np.r_[645*k/L, SR[(SR > .008) & (SR < .065)]]:
            s = float(s); A, B_, u, e = aft_(s); d = b.depths('inner_a', s)[1]*.98; Ai, Bi = b.at(s, [0.], d)[0], b.at(s, [1.], d)[0]; G.append([A+u*.15, B_-u*.15, Bi-u*.15, Ai+u*.15])
        return loft_poly(np.array(G))
    add('te_root_joint', 'adhesive', te_joint, what='glue in the joint between the two halves of the root', process='paste adhesive, overlaminated', held_by='-', access='from inside')
    def tip_cap():
        q = b.at(1., np.linspace(0, 1, 44), 0.); c = q.mean(0); return loft_poly(np.array([c+(q-c)*f+[0, 0, h*k] for f, h in ((1., .1), (.97, 14), (.86, 30), (.62, 42), (.30, 48))]))
    add('tip_cap', 'gelcoat_white', tip_cap, what='cap that closes the hollow tip', process='moulded glass laminate', located_by='edge of the shell', held_by='adhesive', access='rope')
    # the open ends of the webs, 11.7 m from the root: foam is never left bare
    for i in (0, 1):
        def cap_(i=i):
            w = b.web(i, [float(SW[0])])[0]; w = w+[0, 0, -.1]; up = unit(w[3]-w[0]); q = [w[0]+up*95*k, w[1]+up*95*k, w[2]-up*95*k, w[3]-up*95*k]; nn = unit(w[0]-w[1]); t = 3*k; e = [q[0]+nn*t, q[1]-nn*t, q[2]-nn*t, q[3]+nn*t]; z = np.array([0, 0, 1.]); return loft_poly(np.array([[p-z*t for p in e], [p-z*.05 for p in e]]))+loft_poly(np.array([[e[0]-z*.1, q[0]+nn*.1-z*.1, q[3]+nn*.1-z*.1, e[3]-z*.1], [e[0]+z*70*k, q[0]+nn*.1+z*70*k, q[3]+nn*.1+z*70*k, e[3]+z*70*k]]))+loft_poly(np.array([[q[1]-nn*.1-z*.1, e[1]-z*.1, e[2]-z*.1, q[2]-nn*.1-z*.1], [q[1]-nn*.1+z*70*k, e[1]+z*70*k, e[2]+z*70*k, q[2]-nn*.1+z*70*k]]))
        add(f'web_end_{i}', 'glass_laminate', cap_, what='glass channel over the open end of the web', process='hand laid')
    # signs on the hub side of the closing plate, earth straps
    sg3 = [Location((0, 0, 0), (0, 0, a))*Location((r_*k, 0, zb-.2), (180, 0, 90)) for a, r_ in ((24, 760), (48, 1500), (142, 900), (204, 1250), (262, 760), (321, 1700))]
    add('sign_plate', 'label', lambda: kit.plate(210*k, 148*k, .8*k, 8*k), sg3, what='sign: rules for going into the blade'); add('sign_mark', 'label_yellow', lambda: extrude(make_face(Polyline((-38*k, -30*k), (38*k, -30*k), (0, 36*k), close=True)), .5*k).moved(Location((-52*k, 0, .85*k))), sg3, what='warning triangle'); add('sign_line', 'plastic_black', lambda: Compound(children=[box(-4*k, (90-13*(i % 3))*k, (34-15*i)*k, (39-15*i)*k, .85*k, 1.2*k) for i in range(5)]), sg3, what='lettering')
    def strap(): return rope(through([[(rh-24*k), 0, zb-46.1*k], [(rh-24*k), 0, zb-64*k], [(rh+20*k), 20*k, zb-100*k], [(rh+80*k), 30*k, zb-60*k], [(rh+95*k), 30*k, zb-18*k], [(rh+95*k), 30*k, zb-.1]], 8), 5*k, 8)
    add('earth_strap', 'cable_yellow_green', strap, [Location((0, 0, 0), (0, 0, a)) for a in (150, 210)], what='earth strap across the hatch hinge')
    # card that remembers the largest strike
    cd = on_web(0, 12650*k, fc, 1); add('strike_card', 'plastic_grey', lambda: box(-55*k, 55*k, -40*k, 40*k, rc*2+3*k, rc*2+12*k)+box(-50*k, 50*k, -36*k, 36*k, rc*2+11*k, rc*2+14*k), [cd], what='card that keeps the size of the strongest lightning strike'); add('strike_card_clip', 'plastic_black', lambda: (tube(-6*k, 6*k, rc+.1*k, rc+3*k, 'X').moved(Location((0, 0, rc+2.5*k))) & box(-9*k, 9*k, -30*k, 30*k, rc, rc*2+2.95*k)), [cd*Location((x*k, 0, 0)) for x in (-36, 36)], what='clip of the strike card')
    # ================================================================ outside: root spoiler on the pressure side near the trailing edge
    rz = np.arange(13500, 25500, 1000)*k
    def spoiler(z):
        G = []
        for r in np.linspace(z+4*k, z+996*k, 4):
            s = r/L; per = b.loop(float(s))[4]; a = .5+(.5-60*k/per)*1.; p, q, m_ = b.at(s, [a-45*k/per, a, a+.0001], 0.); n_ = unit(b.at(s, [a], -10.)[0]-q); t_ = unit(q-p); h = np.interp(r, (13500*k, 25500*k), (120, 60))*k; G.append([p+n_*.2, q+n_*.2, q+n_*h+t_*12*k, q+n_*h+t_*9*k, q-t_*4*k+n_*8*k, q-t_*10*k+n_*3*k, p+n_*3*k])
        return loft_poly(np.array(G))
    for i, z in enumerate(rz): add(f'root_spoiler_{i:02d}', 'gelcoat_white', functools.partial(spoiler, z), tol=6, what='root spoiler: a low fence that gives the thick inner blade more lift', process='moulded glass laminate', located_by='template', held_by='adhesive', access='rope')
    # ================================================================ inside the root: walkway, line, lamps, sensors
    yy = np.linspace(.05, .45, 400); mid = lambda r: float(yy[np.argmin([abs(b.at(r/L, [a], 80.)[0][1]) for a in yy])])
    wr = np.arange(1650, 10700, 1000)*k; lift = 150*k; wl = [skin(float(r), mid(float(r)), True)*Location((0, 0, lift)) for r in wr]
    def grate():                                                # glass, 1900 kg/m3; the material is counted as steel: fill .24
        f = Pos(0, 0)*Rectangle(990*k, 600*k); f -= [Pos((-495+22+ (i+.5)*43)*k, (-300+20+(j+.5)*40)*k)*Rectangle(37*k, 34*k) for i in range(22) for j in range(14)]; return extrude(f, 30*k)
    add('walkway_grate', 'grating', grate, wl, fill=.24, tol=20, what='walkway panel of moulded glass grating', process='moulded, sawn', located_by='feet', held_by='clips', access='-')
    ft = [l*Location((x*k, y*k, 0)) for l in wl for x in (-418, 418) for y in (-250, 250)]
    add('walkway_foot', 'aluminium', lambda: box(-22*k, 22*k, -26*k, 26*k, -8*k, -.1)+cyl(-lift+40*k, -6*k, 12*k, 'Z')-[cyl(-9*k, 1, 4*k, 'Z').moved(Location((x*k, y*k, 0))) for x in (-9.5, 9.5) for y in (-17, 17)], ft, tol=8, what='leg of the walkway, screwed in or out for the height')
    # the wall is hollow: every plate lies on it at its own angle
    fp = []
    for r in wr:
        a0 = mid(float(r)); f0 = skin(float(r), a0, True)
        for x in (-418, 418):
            for y in (-250, 250):
                da = 250*k/b.loop(float(r/L))[4]; dr = x*k; off = lambda l: xyz(f0.inverse()*l*Location((0, 0, 32*k)))
                if off(skin(float(r)+dr, a0+da, True))[1]*y < 0: da = -da
                for _ in range(5): o_ = off(skin(float(r)+dr, a0+da, True)); da *= y*k/o_[1]; dr += x*k-o_[0]          # its cup stands under the leg
                fp.append(skin(float(r)+dr, a0+da, True))
    add('walkway_foot_pad', 'rubber', lambda: cyl(.4*k, 11*k, 34*k, 'Z'), fp, tol=8, what='rubber pad glued to the wall'); add('walkway_foot_plate', 'aluminium', lambda: cyl(11.1*k, 19*k, 30*k, 'Z')+cyl(18*k, 44*k, 20*k, 'Z')-cyl(21*k, 50*k, 14.6*k, 'Z'), fp, tol=8, what='swivel plate of a walkway leg')
    add('walkway_clip', 'steel_bolt', lambda: box(-30*k, 30*k, -14*k, 14*k, 30.1*k, 33*k)+cyl(-7*k, 40*k, 4*k, 'Z'), [l*Location((x*k, y*k, 0)) for l in wl for x in (-408.5, 408.5) for y in (-267, 267)], tol=6, what='clip and bolt that hold a panel to its foot')
    ey = [skin(float(r), .40, True) for r in np.arange(1300, 11000, 1200)*k]; add('line_eye', 'steel_yellow', lambda: Torus(22*k, 5*k).moved(Location((0, 0, 40*k), (90, 0, 0)))+cyl(3*k, 16*k, 6*k, 'Z')+box(-35*k, 35*k, -35*k, 35*k, .1, 4*k), ey, tol=5, what='eye bolt for the safety line', held_by='bonded plate')
    add('safety_line', 'steel_ground', lambda: rope([xyz(l*Location((0, 0, 34*k))) for i, l in enumerate(ey)], 5*k, 8), tol=5, what='steel safety line: a person clips on at the hatch')
    lm = [skin(float(r), .10, True) for r in np.arange(1900, 11000, 1800)*k]
    add('lamp_body', 'aluminium', lambda: box(-330*k, 330*k, -38*k, 38*k, 22*k, 58*k)-box(-322*k, 322*k, -30*k, 30*k, 50*k, 60*k), lm, tol=8, what='LED lamp for work in the blade root'); add('lamp_lens', 'led', lambda: box(-321*k, 321*k, -29*k, 29*k, 50.2*k, 64*k), lm, tol=8, what='lens of the lamp')
    add('lamp_bracket', 'steel_painted', lambda: box(-15*k, 15*k, -55*k, 55*k, 1.6*k, 4.5*k)+box(-15*k, 15*k, -24*k, -21*k, 1.6*k, 22*k)+box(-15*k, 15*k, 21*k, 24*k, 1.6*k, 22*k), [l*Location((x*k, 0, 0)) for l in lm for x in (-250, 250)], tol=6, what='lamp bracket')
    lc = lambda r: wall(r, .118, 8*k); add('lamp_cable', 'rubber', lambda: rope([lc(r) for r in np.arange(1100, 11300, 300)*k], 6*k, 8), tol=5, what='lamp cable'); add('cable_clip', 'rubber', lambda: (tube(-6*k, 6*k, 6.1*k, 9*k, 'X') & box(-9*k, 9*k, -9*k, 9*k, -5*k, 9*k)).moved(Location((0, 0, 8*k)))+box(-6*k, 6*k, 7*k, 22*k, .1, 4*k), [skin(float(r), .118, True) for r in np.arange(1250, 11200, 600)*k], tol=5, what='cable clip')
    # strain sensors: four round the root, twice
    sa = (.25, .5, .70, .06); sr = (2600*k, 3400*k); sp = [skin(r, a, True) for r in sr for a in sa]; bx_ = skin(1420*k, .60, True)
    add('strain_sensor', 'steel_ground', lambda: box(-60*k, 60*k, -14*k, 14*k, .1, 3*k)+box(-22*k, 22*k, -10*k, 10*k, 3*k, 11*k), sp, tol=5, what='glass-fibre strain sensor: tells the pitch control how hard the blade is bent', located_by='template', held_by='adhesive'); add('strain_cover', 'rubber', lambda: box(-85*k, 85*k, -34*k, 34*k, .1, 16*k)-box(-62*k, 62*k, -16*k, 16*k, -1, 12*k), sp, tol=5, what='sealing cover of a sensor')
    for i, (r, a) in enumerate((r, a) for r in sr for a in sa):
        def lead2(i=i, r=r, a=a):
            rr = (1720+26*i)*k; da = 62*k/b.loop(float(r/L))[4] if r > 3000*k else 0.; A2 = .60+(-3.5+i)*.0016; pts = [wall(r-85.5*k, a, 7*k), wall(r-100*k, a, 7*k), wall(r-140*k, a, 7*k)]+[wall(q, a+da, 7*k) for q in np.linspace(r-300*k, rr+120*k, 4 if r < 3000*k else 9)]; aa = np.linspace(a+da+(.012 if A2 > a else -.012), A2-(.012 if A2 > a else -.012), max(4, int(abs(A2-a)/.012))); pts += [wall(rr, q, 7*k) for q in aa]+[wall(1640*k, A2, 7*k), wall(1575*k, A2, 14*k)]; return rope(through(pts, 25), 3*k, 6)
        add(f'strain_lead_{i}', 'rubber', lead2, tol=3, what='fibre lead of a strain sensor')
    add('sensor_box', 'cabinet', lambda: box(-120*k, 120*k, -170*k, 170*k, 8*k, 90*k)-box(-112*k, 112*k, -162*k, 162*k, 16*k, 95*k), [bx_], tol=8, what='junction box of the sensors'); add('sensor_box_lid', 'cabinet', lambda: box(-124*k, 124*k, -174*k, 174*k, 90.1*k, 96*k)+box(-60*k, 60*k, -90*k, 90*k, 95.9*k, 98*k), [bx_], tol=8, what='lid'); add('sensor_box_screw', 'steel_bolt', lambda: cyl(96*k, 100*k, 6*k, 'Z')+cyl(84*k, 97*k, 2.9*k, 'Z'), [bx_*Location((x*k, y*k, 0)) for x in (-117, 117) for y in (-167, 167)], tol=4, what='lid screw')
    add('sensor_box_foot', 'steel_painted', lambda: box(-18*k, 18*k, -24*k, 24*k, 3*k, 7.9*k), [bx_*Location((x*k, y*k, 0)) for x in (-95, 95) for y in (-120, 120)], tol=6, what='foot of the box'); add('sensor_gland', 'brass', lambda: cyl(119.5*k, 142*k, 7*k, 'X').moved(Location((0, 0, 14*k)))-cyl(110*k, 150*k, 3.2*k, 'X').moved(Location((0, 0, 14*k))), [bx_*Location((0, (-3.5+i)*24*k, 14*k)) for i in range(8)], tol=4, what='cable gland')
    # ================================================================ balance chamber between the webs
    Rb = (78700*k, 79700*k, 80700*k)                                # between the clamps of the cable, which goes through them
    def section(r, e=.2):
        s = r/L; w0, w1 = b.web(0, [s])[0], b.web(1, [s])[0]; t = 2.4*k; A_, D_ = w0[1], w0[2]; B_, C_ = w1[0], w1[3]; o = []
        for p, up, side in ((A_, D_, B_), (B_, C_, A_), (C_, B_, D_), (D_, A_, C_)): e1, e2 = unit(up-p), unit(side-p); o.append((p+e2*(t+e)+e1*(t+6*k), p+e1*(t+e)+e2*(t+6*k)))
        return [o[0][0], o[0][1], o[1][1], o[1][0], o[2][0], o[2][1], o[3][1], o[3][0]]
    def partition(r): h = 12*k; q = section(r); return loft_poly(np.array([[p+[0, 0, z] for p in q] for z in (-h, h)]))-cyl(-40*k, 40*k, rc+2*k, 'Z').moved(Location(tuple(map(float, cab(r)))))
    for i, r in enumerate(Rb): add(f'balance_wall_{i}', 'glass_laminate', functools.partial(partition, r), tol=8, what='wall of the balance chambers', process='foam-glass plate, laminated in', held_by='laminate', access='none')
    bc = lambda r: np.mean(section(r), 0); wt = [Location(Vector(*map(float, bc(r)+[0, y*k, 0]))) for r in Rb[1:] for y in (-150, 150)]
    spread('balance_rod', 'steel_bolt', lambda: cyl(-430*k, -12.2*k, 8*k, 'Z'), wt, tol=6, what='rod that carries the balance plates'); spread('balance_plate', 'galvanised', lambda: tube(0, 14.5*k, 8.4*k, 62*k, 'Z'), [l*Location((0, 0, (-60-15*i)*k)) for l in wt for i in range(7)], tol=8, what='balance weight: the three blades are matched to a few kilogram metres in ten thousand' if False else 'balance weight: added until the three blades pull alike'); spread('balance_nut', 'steel_bolt', lambda: extrude(RegularPolygon(15*k, 6), 13*k)-cyl(-1, 14*k, 8.1*k, 'Z'), [l*Location((0, 0, z*k)) for l in wt for z in (-164.5, -45.2)], tol=6, what='nut on the balance rod')
    far = 130000*k; big = 9000*k
    def cutat(q, z): OPEN[q.name] = ('box', -big, big, -big, big, ZC+z*k, far)
    for q in out:
        n_ = q.name
        if n_.startswith('shell_'): cutat(q, 0)
        elif n_.startswith('core_board'): cutat(q, 260)
        elif n_.startswith(('te_uni', 'le_uni')): cutat(q, 420)
        elif n_.startswith(('inner_skin', 'cap_edge')): cutat(q, 560)
        elif n_.startswith('cap_plank'): cutat(q, 200+60*int(n_.split('_')[3]))
        elif n_.startswith('web_skin'): cutat(q, 1500 if '_le_' in n_ else 1380)
        elif n_.startswith('web_foam'): cutat(q, 1440)
        elif n_.startswith(('web_foot', 'web_glue')): cutat(q, 1150)
        elif n_.startswith(('le_glue', 'te_glue')): cutat(q, 760)
        elif n_ == 'lightning_cable': cutat(q, 2100)
        elif n_.startswith(('te_strip', 'tip_cap', 'root_spoiler', 'edge_shell', 'balance_wall', 'receptor_lead', 'tip_lead')): cutat(q, 0)
    for q in out:
        if q.name.startswith(('cap_plank', 'core_board')): q.key = KEY+'w'
    return out
