"""Shared by the pictures, run inside Blender: loads the meshes of the machine's own solids, materials, sea, sky."""
import json, math, os, pathlib
import numpy as np
try: import bpy; from mathutils import Matrix, Vector
except ImportError: bpy = None                          # the sea alone is needed beside Blender too
MESH = pathlib.Path(os.environ.get('MESH', 'pic/mesh'))
def clear(): bpy.ops.wm.read_factory_settings(use_empty=True)
# ---------- materials ----------
def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; return m, t, t.nodes['Principled BSDF']
def N(t, kind, **kw):
    n = t.nodes.new(kind)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def ramp(t, src, a, b, lo=0., hi=1.):
    r = N(t, 'ShaderNodeMapRange'); r.inputs['From Min'].default_value = a; r.inputs['From Max'].default_value = b; r.inputs['To Min'].default_value = lo; r.inputs['To Max'].default_value = hi; r.clamp = True; t.links.new(src, r.inputs['Value']); return r.outputs[0]
def mix(t, f, a, b):
    m = N(t, 'ShaderNodeMix', data_type='RGBA'); s = [i for i in m.inputs if i.type == 'RGBA']
    if hasattr(f, 'node'): t.links.new(f, m.inputs[0])
    else: m.inputs[0].default_value = f
    for v, i in ((a, s[0]), (b, s[1])):
        if hasattr(v, 'node'): t.links.new(v, i)
        else: i.default_value = (*v[:3], 1)
    return [o for o in m.outputs if o.type == 'RGBA'][0]
def noise(t, scale, detail=6, rough=.6, stretch=None, coord='Object'):
    c = N(t, 'ShaderNodeTexCoord'); n = N(t, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
    if stretch: m = N(t, 'ShaderNodeMapping'); m.inputs['Scale'].default_value = stretch; t.links.new(c.outputs[coord], m.inputs[0]); t.links.new(m.outputs[0], n.inputs[0])
    else: t.links.new(c.outputs[coord], n.inputs[0])
    return n.outputs[0]
# colour, metallic, roughness, bevel radius m, wear: dirt amount, streaks along z, brushed
LOOK = {
 'lens': ((1, .9, .75), 0, .3, 0, 0),
 'gelcoat_white': ((.78, .79, .78), 0, .28, 0, .10), 'grp_cover': ((.74, .75, .74), 0, .35, .02, .22), 'steel_painted': ((.66, .68, .68), 0, .38, .008, .25), 'cast_iron_painted': ((.13, .20, .25), 0, .38, .015, .35),
 'cast_iron': ((.20, .205, .21), .55, .5, .01, .35), 'steel_ground': ((.56, .57, .58), 1, .16, .003, .12), 'steel_machined': ((.50, .505, .51), 1, .27, .004, .18), 'steel_bolt': ((.36, .36, .35), 1, .4, .002, .3),
 'steel_yellow': ((.78, .43, .02), 0, .42, .008, .35), 'steel_bare': ((.10, .06, .04), .2, .7, .004, .6), 'bearing_steel': ((.62, .625, .63), 1, .09, .003, .06), 'brass': ((.62, .40, .13), 1, .28, .003, .15),
 'magnet': ((.33, .34, .36), 1, .3, .002, .1), 'lamination': ((.16, .165, .18), .8, .42, .001, .2), 'copper_insulated': ((.36, .07, .02), .1, .35, .006, .25), 'copper': ((.70, .32, .16), 1, .25, .003, .2),
 'rubber': ((.018, .018, .018), 0, .6, .005, .2), 'aluminium': ((.60, .61, .62), 1, .33, .004, .15), 'cabinet': ((.52, .56, .57), 0, .4, .006, .15), 'winding_epoxy': ((.30, .05, .03), 0, .28, .008, .2),
 'grating': ((.32, .33, .33), .9, .5, .002, .4), 'carbon': ((.012, .012, .013), 0, .3, .002, .1), 'glass_laminate': ((.35, .40, .24), 0, .4, .002, .1), 'foam': ((.62, .52, .26), 0, .9, .002, .1), 'web_sandwich': ((.42, .45, .33), 0, .45, .002, .1), 'adhesive': ((.25, .33, .24), 0, .4, .002, .1)}
CUT = (.55, .035, .02)                                   # painted section faces, as in a cutaway shown to the public
# parts that wear another coat than their material's usual one, so that the eye can tell them apart
COAT = {'stator_frame': (.20, .24, .27), 'gen_rotor_disc': (.42, .44, .45), 'gen_rotor_skin': (.42, .44, .45), 'gen_rotor_web': (.34, .36, .37), 'gen_rotor_box_ring': (.42, .44, .45), 'rear_frame': (.16, .19, .21), 'yaw_drive_ring': (.16, .19, .21), 'radiator_beam': (.40, .42, .43), 'radiator_post': (.40, .42, .43), 'hub_casting': (.17, .23, .27)}
_m = {}
def material(name, cut=False, part=''):
    part = part.removesuffix('_open'); k = name+('|cut' if cut else '|'+part if part in COAT else '')
    if k in _m: return _m[k]
    c, metal, ro, bev, dirt = LOOK.get(name, ((.5, .5, .5), 0, .5, .004, .2)); m, t, b = nodes(k)
    c = COAT.get(part, c)
    if cut: c, metal, ro, bev, dirt = CUT, 0, .42, .003, .1
    b.inputs['Metallic'].default_value = metal
    big = noise(t, .35, 4, .65); fine = noise(t, 9 if metal else 3, 5, .7)
    dark = tuple(x*(.45 if not metal else .6) for x in c); col = mix(t, ramp(t, big, .42, .75, 0, dirt), c, dark); col = mix(t, ramp(t, fine, .5, .8, 0, dirt*.6), col, tuple(x*.55+.02 for x in c)); 
    if name == 'gelcoat_white' and not cut:             # two red bands near the tip, as pilots ask for; part of the paint, not of the solids. z runs along the blade
        x = N(t, 'ShaderNodeSeparateXYZ'); t.links.new(N(t, 'ShaderNodeTexCoord').outputs['Object'], x.inputs[0]); w = []
        for mid in (102., 114.): c1 = N(t, 'ShaderNodeMath', operation='COMPARE'); c1.inputs[1].default_value = mid; c1.inputs[2].default_value = 3.; t.links.new(x.outputs[2], c1.inputs[0]); w.append(c1.outputs[0])
        ad = N(t, 'ShaderNodeMath', operation='MAXIMUM'); [t.links.new(v, ad.inputs[i]) for i, v in enumerate(w)]; col = mix(t, ad.outputs[0], col, (.55, .02, .015))
    t.links.new(col, b.inputs['Base Color'])
    t.links.new(ramp(t, fine, .3, .75, ro*.75, min(1, ro*1.45)), b.inputs['Roughness'])
    if bev and os.environ.get('BEVEL', '1') == '1':      # from 200 m away a 5 mm edge is not worth its time
        w = N(t, 'ShaderNodeBevel', samples=4); w.inputs['Radius'].default_value = bev; bu = N(t, 'ShaderNodeBump'); bu.inputs['Strength'].default_value = .12 if metal else .06; bu.inputs['Distance'].default_value = .004; t.links.new(fine, bu.inputs['Height']); t.links.new(w.outputs[0], bu.inputs['Normal']); t.links.new(bu.outputs[0], b.inputs['Normal'])
    if name in ('gelcoat_white', 'grp_cover', 'steel_painted', 'steel_yellow', 'cabinet', 'cast_iron_painted') and not cut: b.inputs['Coat Weight'].default_value = .25; b.inputs['Coat Roughness'].default_value = .12
    _m[k] = m; return m
def glow(strength=30.):
    m, t, b = nodes('lens'); b.inputs['Emission Color'].default_value = (1, .84, .62, 1); b.inputs['Emission Strength'].default_value = strength; return m
# ---------- meshes ----------
def add_mesh(name, V, F, mats, idx=None, smooth=35):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel()); me.loops.add(3*len(F)); me.loops.foreach_set('vertex_index', np.asarray(F, np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, 3*len(F), 3, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(len(F), 3, np.int32)); [me.materials.append(m) for m in mats]
    if idx is not None: me.polygons.foreach_set('material_index', np.asarray(idx, np.int32))
    me.update(); me.validate()
    if smooth: me.set_sharp_from_angle(angle=math.radians(smooth))
    return me
def frames_moved(info, azimuth=0., pitch=0., turned=False):
    """world matrix that moves each frame's parts: the rotor turned, the blades pitched (radians). turned: the matrices already carry the rotor's turn"""
    f = {k: Matrix(m) for k, m in info.items()}; R = f['rotor']; turn = R @ Matrix.Rotation(azimuth, 4, 'X') @ R.inverted(); out = {}
    for k in f:
        g = Matrix.Identity(4)
        if k == 'rotor' or k.startswith(('blade', 'pitch')):
            if k.startswith(('blade_1', 'blade_2', 'blade_3', 'pitch_')): q = f['pitch_'+k[-1]]; g = q @ Matrix.Rotation(-pitch, 4, 'Z') @ q.inverted()
            g = turn @ g @ (turn.inverted() if turned else Matrix.Identity(4))
        elif k.startswith('cage'): g = Matrix.Identity(4) if turned else R @ Matrix.Rotation(azimuth*.527, 4, 'X') @ R.inverted()
        out[k] = g
    return out
def load(folder=MESH, skip=(), only=None, azimuth=0., pitch=0., coll=None, turned=False):
    """folder: from renders/mesh.py (whole parts) or renders/cut.py (the opened machine)"""
    folder = pathlib.Path(folder); J = json.loads((folder/'parts.json').read_text()); info = next((p for p in J if p['name'] == '_nodes'), None); info = (info or next(p for p in json.loads((MESH/'parts.json').read_text()) if p['name'] == '_nodes'))['frames']; mv = frames_moved(info, azimuth, pitch, turned); coll = coll or bpy.context.scene.collection; n = 0; objs = {}
    for p in J:
        f = folder/f"{p['name']}.npz"
        if p['name'] in skip or p['name'][0] == '_' or (only and p['name'] not in only) or not f.exists(): continue
        if 'copies' not in p: fr = p['frame'] if isinstance(p['frame'], list) else [p['frame']]; k = len(p['matrices']); p['copies'] = [dict(frame=fr[i] if len(fr) == k else fr[i*len(fr)//k], m=m) for i, m in enumerate(p['matrices'])]
        d = np.load(f); cut = d['cut'].astype(np.int32) if 'cut' in d else None; mats = [glow() if p['name'] == 'work_lamp_lens' else material(p['material'], part=p['name'])]+([material(p['material'], True)] if cut is not None and cut.any() else [])
        me = add_mesh(p['name'], d['V'], d['F'], mats, cut if len(mats) > 1 else None)
        for i, c in enumerate(p['copies']): o = bpy.data.objects.new(f"{p['name']}.{i}", me); o.matrix_world = mv[c['frame']] @ Matrix(c['m']); coll.objects.link(o); objs.setdefault(p['name'], []).append(o); n += 1
    print('loaded', len(objs), 'parts', n, 'copies'); return objs, info, mv
# ---------- the sea: a wave field from a spectrum, seen through the camera's own grid ----------
EARTH = 7.4e6                                             # metres: the round earth, with the usual bending of light in the air. From a boat the foot of a machine nine kilometres off is below the horizon
def elfouhaily(k, U, age=.84):
    """(curvature spectrum, spread) of wind waves of every length, from the swell-free peak down to ripples of a centimetre: Elfouhaily, Chapron, Katsaros and Vandemark 1997. U: wind 10 m over the water. age: .84 for a sea that has had time to grow, more for a young one"""
    g, km, cm = 9.82, 370., .23; kp = g/U**2*age**2; cp = math.sqrt(g/kp); c = np.sqrt(g/k*(1+(k/km)**2)); us = U*math.sqrt((.8+.065*U)*1e-3); r = np.sqrt(k/kp); pm = np.exp(-1.25*(kp/k)**2)
    gam = 1.7 if age <= 1 else 1.7+6*math.log(age); jp = gam**np.exp(-(r-1)**2/(2*(.08*(1+4*age**-3))**2)); low = .5*.006*math.sqrt(age)*cp/c*pm*jp*np.exp(-age/math.sqrt(10)*(r-1)); am = .01*(1+(1 if us < cm else 3)*math.log(us/cm)); high = .5*max(am, 0.)*cm/c*np.exp(-.25*(k/km-1)**2)*pm*jp
    return low+high, np.tanh(math.log(2)/4+4*(c/cp)**2.5+.13*us/cm*(cm/c)**2.5)
def gusts(x, y, deep=1.):
    """how much higher or lower than usual the ripples stand at a place; its mean square is 1. Patches of 5 to 200 m, no two alike"""
    a = 0.
    for i, (L, h) in enumerate(((190., .55), (71., .6), (27., .6), (10.3, .45), (4.1, .3))): c, s = math.cos(1.9*i+.3), math.sin(1.9*i+.3); u, v = (c*x+s*y)/L*6.283*.6, (c*y-s*x)/L*6.283; a = a+h*np.sin(u+1.9*np.sin(.37*v+i)+.8*np.sin(1.7*v))*np.sin(v+1.6*np.sin(.41*u+2*i)+.7*np.sin(1.3*u+i))
    g = np.exp(.95*deep*a); return (g/math.sqrt(1+.60*deep**2)).astype(np.float32)
class Sea:
    """a wind sea: each tile carries its own band of wavelengths and lies at its own angle, so that no eye finds the repeat"""
    def __init__(s, Hs=1.7, Tp=6.6, heading=0., chop=1., seed=3, wind=0., age=.84, swell=False, calm=.45, tiles=((1270., 2048, 14., .31), (217., 2048, 1.5, -.47), (33., 2048, 0., 1.12))):
        rng = np.random.default_rng(seed); g = 9.81; t = []; kp = (2*np.pi/Tp)**2/g; prev = 0.; var = 0.
        for L, n, short, rot in tiles:
            k1 = 2*np.pi*np.fft.fftfreq(n, L/n); kx, ky = np.meshgrid(k1, k1, indexing='ij'); k = np.hypot(kx, ky); k[0, 0] = 1; lo = prev; hi = 2*np.pi/short if short else np.pi*n/L*.9; prev = hi
            w = np.sqrt(g*k); wp = np.sqrt(g*kp); sig = np.where(w < wp, .07, .09); S = g*g*w**-5.*np.exp(-1.25*(wp/w)**4)*3.0**np.exp(-(w-wp)**2/(2*sig**2*wp**2)); S *= .5*np.sqrt(g/k)/k    # frequency to wavenumber plane
            th = np.arctan2(ky, kx)-heading+rot; p = np.clip(9*(k/kp)**-.45, 1.2, 9); D = np.abs(np.cos(th/2))**(2*p); D /= np.maximum(1e-9, 2.6/np.sqrt(p)); S = np.where((k > lo) & (k <= hi), S*D, 0); S[0, 0] = 0
            S = S*(1+(chop**2-1)/(1+(2*np.pi/np.maximum(k, 1e-6)/7.)**4))      # chop: how much higher than by the spectrum the waves under 7 m are, as a fresh wind makes them
            if wind:                                     # the measured spectrum of that wind, running before it; Hs and Tp are then its own
                B, De = elfouhaily(k, wind, age); co = np.cos(np.arctan2(ky, kx)-heading+rot); S = np.where((k > lo) & (k <= hi), B/k**4*(1+De*(2*co*co-1))/np.pi*(co > 0), 0); S[0, 0] = 0; S *= 1+(chop**2-1)/(1+(2*np.pi/np.maximum(k, 1e-6)/5.)**4)      # chop > 1: a tide running against the wind makes the waves under 5 m steeper
                if swell:                                # a film's sea has the height and period of its load case; the wind of the hour adds what it raises itself, down to the ripples. Of both the higher
                    if not t: q = np.geomspace(kp/60, kp*400, 6000); o_ = np.sqrt(g*q); f_ = g*g*o_**-5.*np.exp(-1.25*(wp/o_)**4)*3.0**np.exp(-(o_-wp)**2/(2*np.where(o_ < wp, .07, .09)**2*wp**2))*.5*np.sqrt(g/q); s.gain = (Hs/4)**2/float((f_*np.gradient(q)).sum())
                    th_ = np.arctan2(ky, kx)-heading+rot; p_ = np.clip(9*(k/kp)**-.45, 1.2, 9); D_ = np.abs(np.cos(th_/2))**(2*p_); a_ = np.linspace(-np.pi, np.pi, 181); pp = np.linspace(1.2, 9, 60); nm = np.array([np.trapezoid(np.abs(np.cos(a_/2))**(2*z), a_) if hasattr(np, 'trapezoid') else np.trapz(np.abs(np.cos(a_/2))**(2*z), a_) for z in pp]); J_ = np.where((k > lo) & (k <= hi), g*g*w**-5.*np.exp(-1.25*(wp/w)**4)*3.0**np.exp(-(w-wp)**2/(2*sig**2*wp**2))*.5*np.sqrt(g/k)/k*D_/np.interp(p_, pp, nm)*s.gain, 0); J_[0, 0] = 0; S = np.maximum(S, J_)
                S = S*(1-calm/(1+(2*np.pi/np.maximum(k, 1e-6)/(.35 if calm < .5 else .6))**4))      # ripples under a hand's breadth: a good part of them is gone between two gusts
            A = np.sqrt(S*(2*np.pi/L)**2)*(rng.normal(size=k.shape)+1j*rng.normal(size=k.shape))/np.sqrt(2); var += np.sum(np.abs(A)**2)/2; t.append([L, n, rot, k, kx, ky, A])
        s.scale = Hs/4/np.sqrt(var) if not wind else np.sqrt(2.); s.soft = 28. if wind else 0.; s.lam = 1.35 if wind else 1.1; s.w = [np.sqrt(g*q[3]) for q in t]; s.t = t; s.T = None; s.move(0.)
    def move(s, time):
        """the same sea `time` seconds later. Band-limited copies: waves smaller than a pixel are left to the roughness"""
        if s.T == time: return s
        try: import scipy.fft; F = lambda X: scipy.fft.ifft2(X.astype(np.complex64), workers=-1)
        except ImportError: F = np.fft.ifft2
        s.T = time; s.L = []; f = lambda X, n: (F(X).real*n*n).astype(np.float32)
        for (L, n, rot, k, kx, ky, A), w in zip(s.t, s.w):
            A = A*s.scale*np.exp(-1j*w*time); lev = []; full = np.sum(np.abs(A)**2*k*k)/2
            for q in range(9):
                m = max(64, n >> q); cut = np.pi*n/L*.9/2**q; B = A*np.exp(-(k/cut)**4)
                if m < n: i = np.r_[0:m//2, n-m//2:n]; B = B[np.ix_(i, i)]; K, X, Y = (z[np.ix_(i, i)] for z in (k, kx, ky))      # a smooth copy needs fewer points
                else: K, X, Y = k, kx, ky
                G = B*np.exp(-(K/s.soft)**2) if s.soft else B       # crests are sharpened by waves longer than half a metre; ripples riding on them are not
                Dxx, Dyy, Dxy = f(-G*X*X/K, m), f(-G*Y*Y/K, m), f(-G*X*Y/K, m); lev.append((cut, m, [f(B, m), f(-1j*G*X/K, m), f(-1j*G*Y/K, m), (1+s.lam*Dxx)*(1+s.lam*Dyy)-(s.lam*Dxy)**2], max(0., full-np.sum(np.abs(B)**2*K*K)/2)))
            s.L.append((L, rot, lev))
        return s
    def at(s, x, y, foot):
        """displaced position, folding (small where a crest breaks) and slope variance left out, for a pixel footprint in metres"""
        out = [np.zeros_like(x) for _ in range(3)]; J = np.ones_like(x); left = np.zeros_like(x)
        for t_, (L, rot, lev) in enumerate(s.L):
            fin = len(s.L)-t_                                # 1: the finest band
            gu = 1. if fin > 2 or not s.soft else gusts(x, y, 1. if fin == 1 else .45)      # cat's paws and slicks: the ripples stand higher where a gust has just touched the water, and nearly die where a film calms it
            co, si = math.cos(rot), math.sin(rot); px, py = co*x+si*y, co*y-si*x; q = np.clip(np.log2(np.maximum(foot, 1e-3)*lev[0][0]/np.pi*1.3), 0, len(lev)-1.001); i = q.astype(int); fr = q-i
            for m in range(len(lev)):
                w = np.where(i == m, 1-fr, 0)+np.where(i+1 == m, fr, 0); sel = np.flatnonzero(w > 0)
                if not len(sel): continue
                n = lev[m][1]; T = lev[m][2]; ww = w[sel].astype(np.float32); u = (px[sel]/L % 1)*n; v = (py[sel]/L % 1)*n; a = u.astype(np.int64); b = v.astype(np.int64); U = (u-a).astype(np.float32); W = (v-b).astype(np.float32); a %= n; b %= n; c = (a+1) % n; d = (b+1) % n
                g = lambda T: ww*((T[a, b]*(1-U)+T[c, b]*U)*(1-W)+(T[a, d]*(1-U)+T[c, d]*U)*W)
                h1, h2 = g(T[1]), g(T[2]); out[2][sel] += g(T[0])*(gu if fin > 2 or not s.soft else gu[sel]); out[0][sel] += s.lam*(co*h1-si*h2); out[1][sel] += s.lam*(si*h1+co*h2); J[sel] += g(T[3]-1); left[sel] += ww*lev[m][3]
        return out, J, left
def film_sea(Hs, Tp, U):
    """the water of a film: height and period of the load case, ripples of its wind (U at the hub, .74 of it ten metres over the water); every wave runs at its own speed, w^2 = g k"""
    return Sea(Hs=Hs, Tp=Tp, heading=.35, wind=max(3.5, .74*U), swell=True, tiles=((1270., 1024, 25., .31), (217., 1024, 4.3, -.47), (37., 1024, .9, 1.12), (7.3, 1024, 0., .6)))
def froth(s, time, x, y, lim):
    """where a crest has folded over in the last seconds: 1 fresh, fading"""
    out = np.zeros(len(x)); fine = np.full(len(x), .45); pack = np.sin(x/47.+1.3*np.sin(y/61.))*np.sin(y/29.+1.1*np.sin(x/83.)+.7); pack = .10*np.clip(pack+.1, -1, 1)
    for back in (0., 1.6): s.move(time-back); out = np.maximum(out, np.clip((lim+.13-s.at(x, y, fine)[1]+pack)/.20, 0, 1)*math.exp(-back/2.4))
    return out
def sea_points(sea, M, lens, sensor, shift, res, over=1.12, step=1.3, far=None, graze=1., true=None, dense=0., rows=0.):
    """grid laid through the camera's pixels onto the water, one point every `step` pixels, displaced by the wave field. M: the camera's 4x4 matrix. Pure numpy: renders/film_side.py runs it beside Blender"""
    c = M[:3, 3]; R = M[:3, :3]; W, H = res; fx = lens/sensor*W; nx = int(W*over/step); sx, sy = shift[0]*W, shift[1]*W
    # columns in azimuth, rows in depression angle: even near the horizon, no holes at the edges
    corner = [(px-W/2+sx, H/2-py+sy) for px in (-W*.08, W/2, W*1.08) for py in (-H*.05, H/2, H*1.08)]; d = np.array([R@np.array([a/fx, b/fx, -1.]) for a, b in corner]); az = np.arctan2(d[:, 1], d[:, 0]); mid = np.arctan2(-R[1, 2], -R[0, 2]); az = (az-mid+np.pi) % (2*np.pi)-np.pi; dep = np.arcsin(-d[:, 2]/np.linalg.norm(d, axis=1))
    far = far or 1.6*math.sqrt(2*EARTH*c[2]); lo, hi = math.atan(c[2]/far), min(math.radians(89.), max(dep.max(), .1)); a = np.linspace(az.min(), az.max(), nx)+mid; pix = 1/fx; ny = int(min(H*1.5, 2.0*(hi-lo)*fx)/step)+2
    e = lo+(hi-lo)*np.linspace(0, 1, ny)**1.35; E, Az = np.meshgrid(e, a, indexing='ij')
    if rows and not dense:                               # films: `rows` rows to every pixel, each with the true slope of its ripples
        r1 = [c[2]/math.tan(hi)*.97]
        while r1[-1] < far: r1.append(r1[-1]+max(.03, (r1[-1]**2+c[2]**2)/(c[2]*fx*rows)))
        rr = np.array(r1[::-1]); ny = len(rr); E, Az = np.meshgrid(np.arctan(c[2]/rr), a, indexing='ij'); gap = np.abs(np.gradient(rr)); dense = True
    elif dense:                                          # a long lens near the water: a row of pixels spans metres of it, and what one sees are the fronts of waves shorter than that. So the rows lie `dense` metres apart, farther only far off
        r0 = c[2]/math.tan(min(math.radians(89.), max(dep.max(), 1e-3))); tilt = abs(R[2, 2]) > .05; r1, q = [c[2]/math.tan(hi)*.97 if dense > .1 else r0*(.55 if tilt else .97)], 900.; near_ = r0 if tilt else c[2]/max(H/2-sy, 1.)*fx      # near_: about where the picture's lower edge meets the water; a tilted camera sees into the troughs before it
        while r1[-1] < far: r1.append(r1[-1]+(dense*max(1., (r1[-1]/q)**1.6) if dense > .1 else dense*max(1., r1[-1]/near_)**1.5))
        rr = np.array(r1[::-1]); ny = len(rr); E, Az = np.meshgrid(np.arctan(c[2]/rr), a, indexing='ij'); gap = np.abs(np.gradient(rr))
    r = c[2]/np.tan(E); x = (c[0]+r*np.cos(Az)).ravel(); y = (c[1]+r*np.sin(Az)).ravel(); dist = np.hypot(r, c[2])
    foot = (np.maximum(dist*pix*np.minimum(np.sin(E)**-graze, 30), dist*(a[1]-a[0])).astype(np.float64)*.45).ravel(); foot = np.maximum(dist*(a[1]-a[0]), gap[:, None]).astype(np.float64).ravel()*.33 if dense else foot; (dx, dy, dz), J, left = sea.at(x, y, foot); X = x+dx; Y = y+dy; Z = dz-r.ravel()**2/(2*EARTH); n = None
    if dense:                                            # between two rows lie many ripples. Each corner gets the slope the water has just there, ripples down to a pixel's breadth included: neighbouring rows then mirror different parts of the sky, as a real sea does
        thin = (dist*(a[1]-a[0])*(.5 if not rows else .8)*(1+np.minimum(dist/1500., 3.))).ravel(); h = np.maximum(.006, thin*.6); q0 = sea.at(x, y, thin); left = q0[2]; a1 = sea.at(x+h, y, thin)[0][2]; b1 = sea.at(x, y+h, thin)[0][2]; n = np.stack([-(a1-q0[0][2])/h, -(b1-q0[0][2])/h, np.ones_like(h)], 1); print('slope of the ripples drawn: mean square %.4f, left to roughness %.4f' % ((n[:, 0]**2+n[:, 1]**2).mean(), left.mean())); n /= np.linalg.norm(n, axis=1)[:, None]
        v = np.stack([c[0]-X, c[1]-Y, c[2]-Z], 1); v /= np.linalg.norm(v, axis=1)[:, None]; d = (n*v).sum(1); n += v*np.maximum(0, .03-d)[:, None]; n /= np.linalg.norm(n, axis=1)[:, None]
    if (c[2] < 20 if true is None else true) and not dense:              # from near the water the rows of the grid lie metres apart, too far for the ripple between them: each corner gets the true slope of the water where it stands
        h = np.maximum(.02, foot*.5); a1 = sea.at(x+h, y, foot)[0][2]; b1 = sea.at(x, y+h, foot)[0][2]; n = np.stack([-(a1-dz)/h, -(b1-dz)/h, np.ones_like(h)], 1); n /= np.linalg.norm(n, axis=1)[:, None]; v = np.stack([c[0]-X, c[1]-Y, c[2]-Z], 1); v /= np.linalg.norm(v, axis=1)[:, None]
        d = (n*v).sum(1); n += v*np.maximum(0, .05-d)[:, None]; n /= np.linalg.norm(n, axis=1)[:, None]      # a slope that turns away from the eye is hidden behind its own crest
    return dict(ny=ny, nx=nx, V=np.stack([X, Y, Z], 1).astype(np.float32), N=None if n is None else n.astype(np.float32), fold=J.astype(np.float32), left=left.astype(np.float32), height=dz.astype(np.float32), foot=foot, fine=bool(dense))
def sea_mesh(sea, cam, res, **k):
    q = cam.data; return sea_object(sea_points(sea, np.array(cam.matrix_world), q.lens, q.sensor_width, (q.shift_x, q.shift_y), res, **k))
def sea_object(s):
    global FINE; FINE = bool(s.get('fine'))
    ny, nx = s['ny'], s['nx']; i = np.arange(ny*nx).reshape(ny, nx); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); F = np.vstack([q[:, [0, 2, 1]], q[:, [0, 3, 2]]]); me = add_mesh('sea', s['V'], F, [sea_material(*([DEEP] if DEEP else []))], None, None); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    if s['N'] is not None and (QUICK or s.get('fine')): me.attributes.new('nv', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(s['N'], np.float32).ravel())
    elif s['N'] is not None: me.normals_split_custom_set_from_vertices(s['N'].tolist())
    for nme in ('fold', 'left', 'height'): me.attributes.new(nme, 'FLOAT', 'POINT').data.foreach_set('value', s[nme])
    o = bpy.data.objects.new('sea', me); bpy.context.scene.collection.objects.link(o); print('sea', ny, 'x', nx, 'height sd %.2f m, folding below .45: %.2f %%' % (s['height'][s['foot'] < .5].std() if (s['foot'] < .5).any() else s['height'].std(), 100*(s['fold'] < .45).mean())); return o
QUICK = False                                            # films: the slope of the water travels as a plain attribute, which Blender loads many times faster than normals of its own
FINE = False                                             # the sea carries the true slope of its ripples, corner by corner
WIND = None                                              # heading of the wind when the foam is to be drawn out along it
RIPPLE = None                                            # (height in metres, heading): wavelets under a metre as slopes of their own, where the grid is too coarse for them
DEEP = None                                              # the colour of the water in the troughs and on the crests, when a picture has its own
def sea_material(deep=((.0030, .010, .015), (.008, .029, .036))):
    m, t, b = nodes('sea'); at = lambda n: (lambda a: (setattr(a, 'attribute_name', n), a.outputs['Fac'])[1])(N(t, 'ShaderNodeAttribute'))
    h, J, left = at('height'), at('fold'), at('left'); b.inputs['IOR'].default_value = 1.333; lv = N(t, 'ShaderNodeMath', operation='POWER'); lv.inputs[1].default_value = .25; t.links.new(left, lv.inputs[0]); lw = N(t, 'ShaderNodeMath', operation='MULTIPLY_ADD'); lw.inputs[1].default_value = -.44; lw.inputs[2].default_value = .5; lw.use_clamp = True; t.links.new(lv.outputs[0], lw.inputs[0]); t.links.new(lw.outputs[0], b.inputs['Specular IOR Level'])      # far off the lens sees the fronts of waves too small to draw, never a flat mirror: less of the sky, more of the deep
    body = mix(t, ramp(t, h, -.6, 1.5), *deep); fo = noise(t, 1.6, 6, .7)
    if WIND is not None and WIND is not False: mp = N(t, 'ShaderNodeMapping'); mp.vector_type = 'TEXTURE'; mp.inputs['Rotation'].default_value = (0, 0, WIND); mp.inputs['Scale'].default_value = (3.2, 1., 1.); tc = N(t, 'ShaderNodeTexCoord'); no = N(t, 'ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 5.5; no.inputs['Detail'].default_value = 9; no.inputs['Roughness'].default_value = .72; t.links.new(tc.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], no.inputs[0]); fo = no.outputs[0]
    wind = WIND is not None and WIND is not False
    f = N(t, 'ShaderNodeMath', operation='MULTIPLY'); t.links.new(ramp(t, J, .66, .38), f.inputs[0]); t.links.new(ramp(t, fo, .49, .58) if wind else ramp(t, fo, .42, .62), f.inputs[1]); t.links.new(mix(t, f.outputs[0], body, (.62, .67, .68)), b.inputs['Base Color'])
    if wind:                                             # froth: dense only where a crest has just gone over, behind it a veil that the wind draws into threads
        for l in list(f.inputs[0].links)+list(f.inputs[1].links): t.links.remove(l)
        a_ = N(t, 'ShaderNodeMath', operation='MULTIPLY_ADD'); a_.inputs[1].default_value = 1.5; t.links.new(fo, a_.inputs[0]); t.links.new(ramp(t, J, .66, .38), a_.inputs[2]); t.links.new(ramp(t, a_.outputs[0], 1.18, 2.05), f.inputs[0]); f.inputs[1].default_value = .85
    s = N(t, 'ShaderNodeMath', operation='POWER'); s.inputs[1].default_value = .25; t.links.new(left, s.inputs[0]); r = N(t, 'ShaderNodeMath', operation='MULTIPLY_ADD'); r.inputs[1].default_value = .92; r.inputs[2].default_value = .06; t.links.new(s.outputs[0], r.inputs[0]); r2 = N(t, 'ShaderNodeMath', operation='ADD'); t.links.new(r.outputs[0], r2.inputs[0]); f2 = N(t, 'ShaderNodeMath', operation='MULTIPLY'); f2.inputs[1].default_value = .5; t.links.new(f.outputs[0], f2.inputs[0]); t.links.new(f2.outputs[0], r2.inputs[1]); t.links.new(r2.outputs[0], b.inputs['Roughness'])
    if wind: r.inputs[1].default_value = .55; r.inputs[2].default_value = .04; lw.inputs[1].default_value = -.18      # the grid is fine enough that little is left to the roughness, and the sky is mirrored
    if RIPPLE:
        r.inputs[1].default_value = .55; c = N(t, 'ShaderNodeTexCoord'); hs = []      # what the wavelets show is no longer in the roughness
        for sc, st, turn in ((1.3, .45, 0.), (3.4, .5, .5)): mp = N(t, 'ShaderNodeMapping'); mp.vector_type = 'TEXTURE'; mp.inputs['Rotation'].default_value = (0, 0, RIPPLE[1]+turn); mp.inputs['Scale'].default_value = (1., 1/st, 1.); n = N(t, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = 3; n.inputs['Roughness'].default_value = .5; t.links.new(c.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], n.inputs[0]); hs.append((n.outputs[0], 1.3/sc))
        a = N(t, 'ShaderNodeMath', operation='MULTIPLY_ADD'); a.inputs[1].default_value = hs[1][1]; t.links.new(hs[1][0], a.inputs[0]); t.links.new(hs[0][0], a.inputs[2]); bu = N(t, 'ShaderNodeBump'); bu.inputs['Strength'].default_value = 1.; bu.inputs['Distance'].default_value = RIPPLE[0]; t.links.new(a.outputs[0], bu.inputs['Height']); t.links.new(bu.outputs['Normal'], b.inputs['Normal'])
    if QUICK or FINE: nv = N(t, 'ShaderNodeAttribute'); nv.attribute_name = 'nv'; t.links.new(nv.outputs['Vector'], b.inputs['Normal'])
    return m
# ---------- sky ----------
def sky(elev=9., azim=0., strength=.35, clouds=.6, size=1.2):
    """sun azimuth measured from +x towards +y, degrees"""
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']; s = N(t, 'ShaderNodeTexSky', sky_type='NISHITA'); s.sun_elevation = math.radians(elev); s.sun_rotation = math.radians(90-azim); s.sun_size = math.radians(size); s.sun_intensity = .55; s.altitude = 150; s.air_density = 1.; s.dust_density = 1.6; s.ozone_density = 1.2; bg.inputs[1].default_value = strength
    c = N(t, 'ShaderNodeTexCoord'); sp = N(t, 'ShaderNodeSeparateXYZ'); t.links.new(c.outputs['Generated'], sp.inputs[0]); up = N(t, 'ShaderNodeMath', operation='MAXIMUM'); up.inputs[1].default_value = .035; t.links.new(sp.outputs[2], up.inputs[0]); cb = N(t, 'ShaderNodeCombineXYZ')
    for i in (0, 1): d = N(t, 'ShaderNodeMath', operation='DIVIDE'); t.links.new(sp.outputs[i], d.inputs[0]); t.links.new(up.outputs[0], d.inputs[1]); t.links.new(d.outputs[0], cb.inputs[i])
    n = N(t, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .55; n.inputs['Detail'].default_value = 12; n.inputs['Roughness'].default_value = .62; n.inputs['Distortion'].default_value = .5; mp = N(t, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.7, 1.6, 1); mp.inputs['Rotation'].default_value = (0, 0, .5); t.links.new(cb.outputs[0], mp.inputs[0]); t.links.new(mp.outputs[0], n.inputs[0])
    cl = ramp(t, n.outputs[0], .50, .78, 0, clouds); fade = ramp(t, sp.outputs[2], .0, .10); mu = N(t, 'ShaderNodeMath', operation='MULTIPLY'); t.links.new(cl, mu.inputs[0]); t.links.new(fade, mu.inputs[1]); br = N(t, 'ShaderNodeMix', data_type='RGBA', blend_type='MIX'); ii = [i for i in br.inputs if i.type == 'RGBA']; t.links.new(mu.outputs[0], br.inputs[0]); t.links.new(s.outputs[0], ii[0]); ii[1].default_value = (1.6, 1.35, 1.15, 1); t.links.new([o for o in br.outputs if o.type == 'RGBA'][0], bg.inputs[0]); return w
def camera(loc, look, hfov, res):
    c = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', c); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.sensor_fit = 'HORIZONTAL'; c.angle = math.radians(hfov); c.clip_end = 1e5; bpy.context.scene.camera = o; bpy.context.view_layer.update(); return o
def render(path, res, samples, threads=0, border=None, exposure=0., look=None):
    """draws on the cards when there are any and keeps the light itself: PATH.npy, linear, half floats. renders/lens.py makes the picture of it"""
    import farm_gpu, time
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = float(os.environ.get('NOISE', .008)); c.adaptive_min_samples = min(64, samples); c.use_denoising = os.environ.get('DENOISE', '1') == '1'; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; c.max_bounces = 10; c.diffuse_bounces = 5; c.glossy_bounces = 5; c.transmission_bounces = 8; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 12; c.sample_clamp_direct = 0; c.use_light_tree = True; c.blur_glossy = .3; farm_gpu.on()
    s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_mode = 'RGB'; s.render.image_settings.color_depth = '16'; s.render.image_settings.exr_codec = 'ZIP'; p = pathlib.Path(path).resolve().with_suffix('.exr'); p.parent.mkdir(parents=True, exist_ok=True); s.render.filepath = str(p)
    if threads: s.render.threads_mode = 'FIXED'; s.render.threads = threads
    k = os.environ.get('PART')                           # "k/n": strip k of n from the top, 32 rows more at each side for the denoiser; joined by common.join
    if k: k, n = map(int, k.split('/')); q = 32/res[1]; border = (0., max(0., 1-(k+1)/n-q), 1., min(1., 1-k/n+q))
    if os.environ.get('CROP'): X_, Y_, w_, h_ = map(int, os.environ['CROP'].split(',')); border = (X_/res[0], 1-(Y_+h_)/res[1], (X_+w_)/res[0], 1-Y_/res[1])      # with PART=0/1 SOLO=1: only this patch, x,y,width,height in pixels of the whole
    if border: s.render.use_border = True; s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_min_y, s.render.border_max_x, s.render.border_max_y = border
    t = time.time(); bpy.ops.render.render(write_still=True); print('drawn in %.0f s' % (time.time()-t), flush=True); keep(p, 2.**exposure)
def join(path, n, h):
    """the strips PATH-p0.npy ... of a picture h rows high in one array, faded into each other where they overlap"""
    A = [np.load(f'{path}-p{k}.npy') for k in range(n)]; w = A[0].shape[1]; S = np.zeros((h, w, 3), np.float32); W = np.zeros((h, 1, 1), np.float32); y = 0
    for k, a in enumerate(A):
        m = len(a); y = 0 if k == 0 else h-m if k == n-1 else round(h*k/n)-(m-round(h/n))//2; r = np.arange(m, dtype=np.float32); f = np.minimum(1., np.minimum((r+1)/48 if k else 1., (m-r)/48 if k < n-1 else 1.)); f = np.broadcast_to(np.maximum(f, 1e-3), (m,))[:, None, None]; S[y:y+m] += a*f; W[y:y+m] += f
    np.save(f'{path}.npy', (S/W).astype(np.float16))
def keep(p, gain=1.):
    """the same light as an array, first row at the top"""
    im = bpy.data.images.load(str(p)); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; x = np.empty(w*h*im.channels, np.float32); im.pixels.foreach_get(x); L = x.reshape(h, w, -1)[::-1, :, :3]*gain; bpy.data.images.remove(im); p.unlink()
    y = L.mean(2); hi, md = float(np.percentile(y, 95)), float(np.median(y))
    if not np.isfinite(hi) or hi < .02 and not os.environ.get('PART'): raise RuntimeError(f'REFUSED {p.stem}: the picture is black (95 % of it below {hi:.4f}); no lamp, or the camera stands inside something')
    if float(np.percentile(np.log(y+1e-4), 97)-np.percentile(np.log(y+1e-4), 3)) < 1.6: print(f'WARNING {p.stem}: hardly any contrast, does a wall stand before the lens?', flush=True)
    np.save(p.with_suffix('.npy'), L.astype(np.float16))
