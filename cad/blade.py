"""The blade. Shape and layup are the published ones; the root joint is ours.
Blade frame: z root to tip, x suction side / downwind, y towards the trailing edge, origin on the pitch axis at the root face."""
import json, math, functools
import numpy as np
from build123d import *
from lib import *
from params import HERE

BS = json.load(open(HERE/'data/blade_structure.json'))
REF = json.load(open(HERE.parent/'data/reference.json'))
AF = [np.array(a[1:])[::-1] for a in REF['airfoils']]            # row 0 is the reference point; reversed: TE, suction side, LE, pressure side, TE

def _i(tab, s): return np.interp(s, tab['grid'], tab['values'])
def layer(name, s): return 1000*_i(BS['layers'][name]['thickness'], s)
def arc(name, h, s): return _i(BS['anchors'][name][h+'_nd_arc'], s)

class Blade:
    def __init__(b, P):
        b.P = P; b.k = P.k; b.L = P.blade_len
    @functools.lru_cache(None)
    def loop(b, s):
        """section at span fraction s: nd-arc, points (xaf-yaf frame, mm, pitch axis at origin), inward normals, half thickness"""
        f = s*(len(AF)-1); i = min(int(f), len(AF)-2); w = f-i
        A = AF[i]*(1-w)+AF[i+1]*w
        c = _i(BS['chord'], s)*1000*b.k; off = _i(BS['section_offset_y'], s)*1000*b.k
        A = np.array(A)
        te = 0.0015                                               # finite trailing edge, 3 mm per metre of chord
        n = len(A); u = np.linspace(-1, 1, n)
        xn = np.clip((A[:, 0]-.6)/.4, 0, 1); mid = A[[0, -1], 1].mean()
        A[:, 1] += np.where(u < 0, 1, -1)*np.maximum(0, te-abs(A[0, 1]-mid))*xn
        p = np.c_[A[:, 1]*c, A[:, 0]*c-off]                      # (x suction, y TE)
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; a = d/d[-1]
        t = np.gradient(p, d, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
        nrm = np.c_[t[:, 1], -t[:, 0]]
        cen = p.mean(0)
        if ((p-cen)*nrm).sum() > 0: nrm = -nrm                   # inward
        # largest ball inside the section that touches each point: an inner surface kept inside it can never fold or meet the other side
        e = p[None]-p[:, None]; dn = (e*nrm[:, None]).sum(2); d2 = (e*e).sum(2)
        r = np.where(dn > 1e-6*np.sqrt(d2)+1e-9, d2/np.maximum(2*dn, 1e-9), 1e9).min(1)
        r = np.minimum(r, np.minimum(np.r_[r[1:], r[-1]], np.r_[r[0], r[:-1]]))
        # near the trailing edge the plain half thickness is smoother than the ball
        ile = np.argmin(p[:, 1]); ss, ps = p[:ile+1], p[ile:]
        h = (np.interp(p[:, 1], ss[::-1, 1], ss[::-1, 0])-np.interp(p[:, 1], ps[:, 1], ps[:, 0]))/2
        w = np.clip((np.minimum(a, 1-a)-.15)/.1, 0, 1); r = np.minimum(r, 1e5)*w+h*(1-w)
        return a, p, nrm, np.maximum(r, .8), d[-1]
    def at(b, s, a, depth):
        """points at nd-arc a (array) and depth below the outer surface, in the blade frame"""
        A, p, n, h, per = b.loop(float(s)); a = np.asarray(a, float)
        q = np.c_[np.interp(a, A, p[:, 0]), np.interp(a, A, p[:, 1])]; m = np.c_[np.interp(a, A, n[:, 0]), np.interp(a, A, n[:, 1])]
        m /= np.linalg.norm(m, axis=1)[:, None]
        H = np.interp(a, A, h); x = np.maximum(0, depth-.5*H)/(.45*H)     # layers squeeze together where the edge is too thin for them
        q = q + m*np.where(depth < .5*H, depth, .5*H+.45*H*x/(1+x))[:, None]
        return b.place(s, q)
    def place(b, s, q):
        th = -math.radians(_i(BS['twist'], s)); co, si = math.cos(th), math.sin(th)
        x = q[:, 0]*co-q[:, 1]*si+_i(BS['prebend'], s)*1000*b.k; y = q[:, 0]*si+q[:, 1]*co
        return np.c_[x, y, np.full(len(q), s*b.L)]
    def le(b, s):                                                # nd-arc of the leading edge
        A, p, *_ = b.loop(float(s)); return A[np.argmin(p[:, 1])]
    def skin(b, s): return layer('Shell_skin', s)*b.k+1
    def skin_in(b, s): return layer('Shell_skin_inner', s)*b.k
    def core(b, s): return layer('TE_SS_filler', s)*b.k
    def cap(b, s): return layer('Spar_Cap_SS', s)*b.k
    def arcs(b, side, what, s):
        """start and end nd-arc of a region of one shell half"""
        le = b.le(s); g = 1e-4
        c0, c1 = (arc('Spar_Cap_'+side, h, s) for h in ('start', 'end'))
        r = {'SS': (0., le), 'PS': (le, 1.)}[side]
        on = .0817 < s < .8163; tw = arc('TE_reinforcement_SS', 'end', s) if on else 0
        lw = (arc('LE_reinforcement', 'end', s)-arc('LE_reinforcement', 'start', s))/2 if on else 0
        if side == 'SS': R = {'te': (0, tw-g), 'a': (tw, c0-g), 'b': (c1+g, le-lw), 'le': (le-lw+g, le)}
        else: R = {'le': (le, le+lw-g), 'a': (le+lw, c0-g), 'b': (c1+g, 1-tw), 'te': (1-tw+g, 1)}
        R.update(all=r, cap=(c0, c1)); return R[what]
    def depths(b, what, s):
        sk, co, ca, si = b.skin(s), b.core(s), b.cap(s), b.skin_in(s)
        te, le = max(1., layer('TE_reinforcement_SS', s)*b.k), max(1., layer('LE_reinforcement', s)*b.k)
        return {'te': (sk, sk+te), 'le': (sk, sk+le), 'inner_te': (sk+te, sk+te+si), 'inner_le': (sk+le, sk+le+si), 'skin': (0, sk), 'core': (sk, sk+co), 'cap': (sk, sk+ca), 'inner_a': (sk+co, sk+co+si), 'inner_cap': (sk+ca, sk+ca+si), 'inner_b': (sk+co, sk+co+si), 'shell': (0, sk+co+si)}[what]
    def spacing(b, a0, a1, n, le=None):
        t = np.linspace(0, 1, n)
        return a0+(a1-a0)*t
    def grid(b, side, region, depth, S, na):
        """outer and inner point grids [span][arc] of one layer"""
        O, I = [], []
        if depth != 'skin': return b.under(side, region, depth, S, na)
        for s in S:
            a0, a1 = b.arcs(side, region, s); t = np.linspace(0, 1, na)
            if region == 'all': t = (1-np.cos(np.pi*t))/2*.6+t*.4 
            if region == 'all' and side == 'SS': pass
            a = a0+(a1-a0)*t; d0, d1 = b.depths(depth, s)
            O.append(b.at(s, a, d0)); I.append(b.at(s, a, max(d1, d0+.2)))
        return np.array(O), np.array(I)
    @functools.lru_cache(None)
    def bed(b, side, s, na=26):
        """the inner face of the outer skin at one station, as the very curve the solid is lofted through, so that the layers under it can lie on it"""
        I = b.grid(side, 'all', 'skin', [s], na)[1][0]; a0, a1 = b.arcs(side, 'all', s); t = np.linspace(0, 1, na); a = a0+(a1-a0)*((1-np.cos(np.pi*t))/2*.6+t*.4)
        c = Edge.make_spline([Vector(*map(float, p)) for p in I]).geom_adaptor().Curve().Curve(); u0, u1 = c.FirstParameter(), c.LastParameter()
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(I, axis=0), axis=1))]
        return a, u0+(u1-u0)*l/l[-1], c
    def under(b, side, region, depth, S, na):
        """a layer under the outer skin: its points are measured from the skin's own inner face, along that face's normal"""
        O, I = [], []
        for s in map(float, S):
            a0, a1 = b.arcs(side, region, s); d0, d1 = b.depths(depth, s)
            o, i = b.below(side, s, np.linspace(a0, a1, na), d0, max(d1, d0+.2)); O.append(o); I.append(i)
        return np.array(O), np.array(I)
    def below(b, side, s, a, *depths):
        from OCP.gp import gp_Pnt, gp_Vec
        s = float(s); A, U, c = b.bed(side, s); a = np.asarray(a, float); Q, M = [], []; p, v = gp_Pnt(), gp_Vec()
        for u in np.interp(a, A, U): c.D1(float(u), p, v); Q.append((p.X(), p.Y(), p.Z())); M.append((v.Y(), -v.X(), 0))
        Q, M = np.array(Q), np.array(M); M /= np.linalg.norm(M, axis=1)[:, None]
        if (M*(b.at(s, a, b.skin(s)+2)-b.at(s, a, 0))).sum() < 0: M = -M                              # inwards
        return [Q+M*np.linalg.norm(b.at(s, a, d)-b.at(s, a, b.skin(s)), axis=1)[:, None] for d in depths]    # keeps the squeeze where the edge is thin
    def web(b, i, S, inset=0.):
        """corner points of a web: four per station (SS-LE, SS-TE, PS-TE, PS-LE), landing on the inner skin over the caps"""
        out = []
        for s in S:
            d = b.depths('inner_cap', s)[1]+6
            t = (layer(f'web{i}_filler', s)+2*layer(f'web{i}_skinLE', s))*b.k
            p = b.below('SS', s, [arc(f'web{i}', 'start', s)], d)[0][0]; q = b.below('PS', s, [arc(f'web{i}', 'end', s)], d)[0][0]
            u = (q-p)/np.linalg.norm(q-p); n = np.array([-u[1], u[0], 0])
            if n[1] > 0: n = -n
            out.append([p+n*t/2, p-n*t/2, q-n*t/2, q+n*t/2])
        return np.array(out)
    # ---- light meshes
    def shell_mesh(b, side, ns=46, na=23):
        S = np.r_[np.linspace(0, .06, 6), np.linspace(.085, .94, ns-14), np.linspace(.955, 1., 8)]
        O, I = b.grid(side, 'all', 'shell', S, na); return closed_mesh(O, I, S)
    def layer_mesh(b, side, region, depth, S, na): 
        O, I = b.grid(side, region, depth, S, na); return closed_mesh(O, I, S)
    def web_mesh(b, i, n=26):
        S = np.linspace(.085, .945, n); W = b.web(i, S); return closed_mesh(W[:, [0, 3]], W[:, [1, 2]], S)
    # ---- CAD solids
    def loft(b, side, region, depth, S, na=26):
        O, I = b.grid(side, region, depth, S, na)
        return loft_grids(O, I)
    def web_solid(b, i, S):
        W = b.web(i, S); return loft_poly(W)

def web_fill(b, i):
    S = np.linspace(.1, .93, 60); t, f = (np.array([layer(f'web{i}_{q}', s) for s in S]) for q in ('skinLE', 'filler')); return float(((2*t*1940+f*130)/((2*t+f)*1940)).mean())
def loft_poly(W):
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon
    from OCP.gp import gp_Pnt
    t = BRepOffsetAPI_ThruSections(True, True, 1e-3)
    for sec in W:
        m = BRepBuilderAPI_MakePolygon()
        for p in sec: m.Add(gp_Pnt(*map(float, p)))
        m.Close(); t.AddWire(m.Wire())
    t.Build(); return Solid(t.Shape())

def loft_grids(O, I):
    """solid through closed sections made of two splines and two short lines"""
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeEdge
    from OCP.gp import gp_Pnt
    sp = lambda q: Edge.make_spline([Vector(*map(float, p)) for p in q]).wrapped
    ln = lambda p, q: BRepBuilderAPI_MakeEdge(gp_Pnt(*map(float, p)), gp_Pnt(*map(float, q))).Edge()
    t = BRepOffsetAPI_ThruSections(True, True, 1e-2)
    for o, i in zip(O, I):
        w = BRepBuilderAPI_MakeWire()
        for e in (sp(o), ln(o[-1], i[-1]), sp(i[::-1]), ln(i[0], o[0])): w.Add(e)
        t.AddWire(w.Wire())
    t.CheckCompatibility(False); t.Build(); return Solid(t.Shape())

def closed_mesh(O, I, S):
    """outer grid, inner grid, and the four edge strips, smooth on each face; V,F,N,UV"""
    V, F, N, UV = [], [], [], []; base = 0
    def face(G, flip, uv=None):
        nonlocal base
        ns, na = G.shape[:2]; du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1) if na > 2 else np.repeat((G[:, -1:]-G[:, :1]), na, 1)
        n = np.cross(du, dv); l = np.linalg.norm(n, axis=2, keepdims=True); n = n/np.maximum(l, 1e-9)
        idx = np.arange(ns*na).reshape(ns, na)+base
        a, b_, c, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
        tri = np.concatenate([np.stack([a, b_, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
        if flip: tri = tri[:, ::-1]; n = -n
        V.append(G.reshape(-1, 3)); N.append(n.reshape(-1, 3)); F.append(tri); base += ns*na
        UV.append(np.stack(np.meshgrid(np.linspace(0, 1, na), S if len(S) == ns else np.linspace(0, 1, ns)), -1).reshape(-1, 2))
    c = (O[len(O)//2].mean(0)+I[len(I)//2].mean(0))/2
    # orientation: outer face normal must point from inner to outer
    du = O[1:, :-1]-O[:-1, :-1]; dv = O[:-1, 1:]-O[:-1, :-1]
    fl = (np.cross(du, dv)*(O-I)[:-1, :-1]).sum() < 0
    face(O, fl); face(I, not fl)
    # fl False means cross(span, arc) is outward
    face(np.stack([O[:, 0], I[:, 0]], 1), fl if True else fl); face(np.stack([O[:, -1], I[:, -1]], 1), not fl)
    face(np.stack([O[0], I[0]], 0), not fl) ; face(np.stack([O[-1], I[-1]], 0), fl)
    V, N, UV = map(np.concatenate, (V, N, UV)); F = np.concatenate(F)
    # make each strip face outwards: compare with the centroid of the thin wall
    return V, F, N, UV

def parts(P, nodes):
    b = Blade(P); out = []
    SR = np.r_[0, .01, .02, .03, .045, .062, .082, .102, np.linspace(.13, .75, 20), .788, .816, .85, .88, .91, .94, .96, .98, 1.]
    cut = lambda a, b_: SR[(SR >= a-1e-9) & (SR <= b_+1e-9)]      # every layer is lofted through the same stations, or neighbours would drift into each other between them
    SW = cut(.1, .94)
    mt = lambda f: f
    N = 'blade'                                                  # drawn once, placed on three pitch nodes by the assembler
    def add(name, mat, shape, mesh=None, **k): out.append(Part(name, mat, N, shape, mesh=mesh, group='blade', process=k.pop('process', 'vacuum infusion in heated mould, epoxy'), ref_mass='Blades', kind=k.pop('kind', 'published'), **k))
    J = dict(located_by='trailing- and leading-edge mould flanges', held_by='structural adhesive at LE, TE and webs', access='from the root end by crawler; a person can enter to about 40 m')
    for sd, nm in (('SS', 'suction'), ('PS', 'pressure')):
        l = sd.lower()
        add(f'shell_{l}', 'gelcoat_white', functools.partial(b.loft, sd, 'all', 'skin', SR), functools.partial(b.shell_mesh, sd), what=f'{nm}-side shell: gelcoat and outer triax skin (the page mesh shows the whole sandwich)', **J)
        SE = cut(.102, .788); fwd = {'SS': dict(a='aft', b='forward'), 'PS': dict(a='forward', b='aft')}[sd]
        for r in ('a', 'b'):
            add(f'core_{fwd[r]}_{l}', 'foam', functools.partial(b.loft, sd, r, 'core', cut(.03, .75), 18), 'skip', what=f'{fwd[r]} sandwich core panel, {nm} side', **J)
        for r, w in (('te', 'trailing'), ('le', 'leading')):
            add(f'{r}_uni_{l}', 'glass_laminate', functools.partial(b.loft, sd, r, r, SE, 8), 'skip', what=f'{w}-edge unidirectional reinforcement, {nm} side', **J)
            add(f'inner_skin_{r}_{l}', 'glass_laminate', functools.partial(b.loft, sd, r, 'inner_'+r, SE, 8), 'skip', what=f'inner triax skin over the {w} edge, {nm} side', **J)
        for r in ('a', 'cap', 'b'):
            add(f'inner_skin_{"cap" if r == "cap" else fwd[r]}_{l}', 'glass_laminate', functools.partial(b.loft, sd, r, 'inner_'+r, SR, 18), 'skip', what=f'inner triax skin, {nm} side', **J)
        SC = cut(.01, 1.)
        add(f'spar_cap_{l}', 'carbon', functools.partial(b.loft, sd, 'cap', 'cap', SC, 10), functools.partial(b.layer_mesh, sd, 'cap', 'cap', np.r_[.002, np.linspace(.03, .99, 26)], 4), what=f'carbon spar cap, {nm} side, 0.9 m wide', process='pultruded carbon planks, stacked and infused', located_by='plank jig in the shell mould', held_by='co-infused in the shell', access='none after bonding')
    for i in (0, 1):
        add(f'web_{i}', 'web_sandwich', functools.partial(b.web_solid, i, SW), functools.partial(b.web_mesh, i), what=['forward', 'aft'][i]+' shear web, biax skins on foam', process='infused flat, bonded on a jig', located_by='web jig', held_by='adhesive to the caps', access='crawler', fill=web_fill(b, i))
        out[-1].web = i
    # root joint
    n, r = P.stud_n, P.root_od/2-P.root_wall/2
    locs = around(n, r, 'Z')
    k = b.k; sb, en = P.stud_setback, P.stud_engage; bore = sb+en+20; tail = P.insert_len*470/620; ro_, L_ = P.insert_od/2, P.insert_len; nut = -(P.ring_h+P.sleeve_len)
    gap = 2*math.pi*r/n-P.insert_od; assert gap > 8, f'root inserts {gap:.0f} mm apart: too close'
    out.append(Part('root_insert', 'steel_machined', N, lambda: rev([(0, P.stud_d/2+2), (sb, P.stud_d/2+2), (sb, P.stud_d/2), (bore, P.stud_d/2), (L_, ro_-4), (L_, ro_-3), (tail, ro_), (0, ro_)], 'Z'), at=locs, group='blade', tol=25,
        what='bonded steel insert, tapped bore. The tail is hollow and thins to 1 mm, so the load leaves it slowly: a solid tail overloads the glue at its tip two to three times. Flexible glue (about 1000 MPa) on the last 100 mm, closed-cell foam plug in the hollow', process='turned, tapped, grit-blasted, bonded', located_by='root plate of the mould', held_by=f'adhesive bond over {P.insert_len:.0f} mm', access='none: a failed bond is a blade repair'))
    def stud():
        d, s_ = P.stud_d/2, P.stud_shank/2; e0 = nut-1.5*P.stud_d
        return rev([(e0, 0), (e0, d), (nut+20, d), (nut+24, s_), (sb-4, s_), (sb, d), (sb+en, d), (sb+en, 0)], 'Z')+(extrude(RegularPolygon(P.stud_d*.885, 6), P.stud_d*.8)-Cylinder(d*.9, 200)).moved(Location((0, 0, nut-P.stud_d*.8)))
    out.append(Part('root_stud', 'steel_bolt', N, stud, at=locs, group='blade', tol=30,
        what=f'M{P.stud_d:.0f} grade 10.9 stud, shank {P.stud_shank:.0f}: through the pitch-bearing inner ring into the insert, thread starting {sb:.0f} mm below the face', process='rolled thread, shank reduced', located_by='tapped insert', held_by='nut, hydraulic tensioner', access='from inside the hub, one tensioner head at a time'))
    pocket = rev([(-5, 0), (-5, ro_+1), (L_, ro_+1), (L_, 0)], 'Z')
    for p in out:
        if p.name.startswith(('shell_', 'inner_skin_aft', 'inner_skin_forward', 'inner_skin_cap', 'spar_cap')): p.holes = [(pocket, locs)]
    if P.sleeve_len > 0: out.append(Part('root_sleeve', 'steel_machined', N, lambda: tube(nut, -P.ring_h, P.stud_d/2+2, P.sleeve_od/2, 'Z'), at=locs, group='blade', tol=25, what='sleeve under the nut, so that the stud is long and soft', process='turned, faces parallel', located_by='stud', held_by='stud preload', access='from inside the hub'))
    return out, b

def layup_mass(b, n=400):
    """integrate the published layup over the published surface: the check on both the solids and the reference mass"""
    S = (np.arange(n)+.5)/n; dz = b.L/n; M = {}
    for s in S:
        per = b.loop(float(s))[4]; ds = dz
        def add(k, area, rho): M[k] = M.get(k, 0)+area*ds*1e-9*rho
        w = {sd: arc('Spar_Cap_'+sd, 'end', s)-arc('Spar_Cap_'+sd, 'start', s) for sd in ('SS', 'PS')}
        add('gelcoat', per*1, 1235); add('outer skin', per*layer('Shell_skin', s)*b.k, 1940); add('inner skin', per*b.skin_in(s), 1940)
        add('carbon caps', per*(w['SS']+w['PS'])*b.cap(s), 1220)
        lw = 800*b.k*2*0+arc('LE_reinforcement', 'end', s)-arc('LE_reinforcement', 'start', s); tw = 2*arc('TE_reinforcement_SS', 'end', s)
        add('edge reinforcement', per*(lw*layer('LE_reinforcement', s)+tw*layer('TE_reinforcement_SS', s))*b.k, 1940)
        add('core', per*max(0, 1-w['SS']-w['PS']-lw-tw)*b.core(s), 130)
        for i in (0, 1):
            t1 = layer(f'web{i}_skinLE', s)
            if t1 > 0:
                W = b.web(i, [s])[0]; h = np.linalg.norm(W[0]-W[3]); add('webs', h*2*t1*b.k, 1940); add('webs', h*layer(f'web{i}_filler', s)*b.k, 130)
    return M
if __name__ == '__main__':
    from params import make
    b = Blade(make()); m = layup_mass(b); print({k: round(v) for k, v in m.items()}, round(sum(m.values())))
    V, F, N, UV = b.shell_mesh('SS'); print(len(V), len(F), V.min(0), V.max(0))
    import time; t = time.time(); s = b.loft('SS', 'all', 'skin', np.linspace(0, 1, 30)); print(s.is_valid, s.volume/1e9, time.time()-t)
