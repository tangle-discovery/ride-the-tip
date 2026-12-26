"""The pictures of the machine. Everything solid is the model's own (crew/, cad/); added are only sea, sky, spray, vessel, light and dirt.
On the farm, from the top of the repository, after renders/stage.py:
    blender -b -P renders/pic.py -- cam NAME CAM.json W H             where the camera stands, for renders/sky.py plate
    blender -b -P renders/pic.py -- draw NAME OUT W H SAMPLES [key=value ...]     OUT.npy, linear light; renders/lens.py makes the PNG
From this computer: renders/draw.sh NAME ...   (one job a picture)
Metres in the frame of the site: x downwind, y to port, z up; sea level and tower axis at the origin."""
import bpy, json, math, os, pathlib, re, sys, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import look, common, sky; from look import G, Vector, Matrix, soft
W = pathlib.Path(os.environ.get('CREW_DIR', 'pic')).resolve(); NOW = W/'now'; SKY = W/'sky'
HUB = np.array([-12.031, 0., 150.]); TILT = math.radians(6.); SHAFT = np.array([math.cos(TILT), 0., -math.sin(TILT)])
def on_shaft(s, r=0., a=0.):
    """a point s metres behind the hub centre, r from the shaft, a degrees from up towards port"""
    up = np.array([math.sin(TILT), 0., math.cos(TILT)]); a = math.radians(a); return tuple(float(x) for x in HUB+s*SHAFT+r*(math.cos(a)*up+math.sin(a)*np.array([0, 1., 0])))
CUT = ('bearing', 'genrotor', 'stator', 'hub')
# cam, look: metres; lens: mm on a chip 36 mm wide; shift: of the lens, in chip widths; az, pitch: rotor and blades in degrees; open: subsystems that are cut; sky: renders/sky.py; ev: exposure; step: of the water, in pixels; raw: no noise removal, which smears the water: the grain stays
BOAT = dict(focus=(0, 0, 10.), az=0., pitch=0., case=('run08', 562.2), sky='low', sea=(1.44, 8.48, .1), wind=6.3, chop=1.15, calm=.45, caps=.002, wash=1., drops=5000, deep=((.0012, .0032, .0020), (.0045, .0105, .0072)), foot=226., wear=1.3, people=((-6.48, -3.02, 14.40, 205., 'stand'),), step=1.3, dense=.02, raw=True, blur=1/500, ev=-3.6, spp=512)
SHOTS = {
 # hero, sea: Elfouhaily's measured spectrum for 8.2 m/s, but the waves under 5 m stand 35 % higher than it says (chop), as a tide running against the wind makes them; so this water is not "measured"
 # hero, wide: from the deck of a crew boat, eye 4 m over the water, 76 and 150 m from the foot; the upright one looks up, the wide one stands nearly level with its lens shifted. Wind, sea and the bend and turn of the rotor are those of one moment of run08: 8 m/s at the hub, waves 1.44 m high, 8.48 s; 6.3 m/s near the surface is our estimate from that. caps: share of the water that is white, about what is measured in such wind
 'hero': dict(cam=(-60.7, -45.7, 4.), look=(-31.6, -15.5, 31.2), lens=28., far=((0., .31, 2600.), (0., .075, 4700.), (0., -.47, 3600.)), size=(3840, 5760), **BOAT),
 'wide': dict(cam=(-119.8, -90.3, 4.), look=(-91.95, -49.0, 8.36), lens=14., shift=.135, far=((0., .35, 2600.), (0., .05, 4700.), (0., .72, 3600.)), size=(3840, 2160), **BOAT),
 'evening': dict(cam=(-960, -560, 7.5), look=(0, 0, 7.5), lens=70., shift=.225, az=0., pitch=0., case=('run12', 100.), sky='evening', sea=(1.5, 6.2), boat=(46, -62, 128), far=True, blur=1/125, ev=-3.6, size=(3840, 2160), spp=512),
 'heli': dict(cam=(36, 44, 178), look=(1.5, 0, 151), lens=38., az=66., pitch=4., sky='bank', sea=(1.5, 6.2), boat=(60, -30, 200), far=True, blur=1/500, fstop=8., focus=(5, 0, 155), ev=-3.6, size=(3840, 2560), spp=512),
 'landing': dict(cam=(23., 15., 6.4), look=(4., .6, 8.0), lens=32., az=20., pitch=4., sky='evening', sea=(1.1, 5.4), far=True, fstop=8., focus=(6, 0, 6), boat='berth', ev=-3.6, size=(3840, 2560), spp=512),
 'cutaway': dict(cam=(3.2, 24, 156.1), look=(-3.2, .3, 150.6), lens=41.4, az=0., pitch=86., open='all', gone=('blade_1',), sky='cut', deep=((.0010, .0045, .0080), (.0030, .0110, .0180)), lamp=4.2, panel=4800., people=((1.1, -4.65, 149.85, 60., 'stand'),), dev='sat=1.2 wb=.95,1.,1.08', sea=(1.7, 6.6), fstop=5.6, focus=(-3.5, 2, 150), ev=-3.6, size=(3840, 2400), spp=768),
 'bearing': dict(scene='bearing', open=CUT, cam=on_shaft(7.9, 4.0, 40), look=on_shaft(5.55, .75, 42), lens=47., focus=on_shaft(5.9, 1.32, 42), fstop=5.6, az=0., pitch=86., ev=0., size=(3840, 2560), spp=1024),
 'generator': dict(scene='generator', open=CUT, without=('cover', 'cooling', 'electrical', 'deck', 'hub', 'blade', 'yaw'), cam=on_shaft(6.6, 7.0, 62), look=on_shaft(5.9, 5.0, 85.5), lens=43., focus=on_shaft(6.1, 5.1, 87), fstop=8., az=0., pitch=86., ev=0., size=(3840, 2560), spp=1024),
 'yaw': dict(scene='yaw', open='all', cam=(4.3, .9, 146.8), look=(2.75, 2.0, 145.7), lens=24., focus=(2.95, 2.0, 145.9), flash=110., fstop=5.6, ev=0., size=(3840, 2560), spp=1024),
 'flange': dict(scene='flange', cam=(-1.3, -3.9, 5.75), look=(-.35, -4.85, 5.3), focus=(-.38, -4.8, 5.3), lens=35., fstop=5.6, flash=15., ev=0., size=(3840, 2560), spp=1024),
 'bladeroot': dict(scene='bladeroot', near=('blade',), only='blade_1', frame='blade_1', cam=(3.6, 2.6, -7.2), look=(-.2, .1, .2), lens=45., focus=(1.9, 1.4, -.3), fstop=8., az=90., pitch=0., ev=0., size=(3840, 2560), spp=1024),
 'bladecut': dict(scene='bladecut', deep=True, open='all', near=('blade',), only='blade_1', frame='blade_1', cam=(4.6, -1.0, 29.5), look=(.2, .2, 23.2), lens=42., focus=(.5, .6, 24.), fstop=8., az=0., pitch=0., ev=0., size=(3840, 2560), spp=1024),
 'exploded': dict(scene='exploded', cam=(-82, 126, 186), look=(-2., 0, 154.3), lens=75.6, az=0., pitch=86., ev=0., size=(3840, 2560), spp=768),
 'pumps': dict(scene='pumps', cam=(2.5, 2.75, 147.3), look=(3.72, 4.85, 146.72), lens=35., focus=(3.6, 4.5, 146.8), fstop=5.6, ev=0., size=(3840, 2560), spp=1024)}
WALL = ((15., 144.386), (5., 3.25))                    # radius of the tower's outside, metres; set again from the mesh in machine()
INNER = re.compile(r'^(\w+__)?(core_|inner_skin|te_uni|le_uni|spar_cap|web_\d|cap_plank|glue_|closing_)')
def skin(p): return not (p.get('group') == 'blade' and (INNER.match(p['name']) or p.get('material') in ('carbon', 'foam', 'adhesive', 'web_sandwich', 'balsa')))      # deep inside the closed blades: nobody sees it
def far_from(P, o): lo, hi = P.min(1), P.max(1); return np.linalg.norm(np.maximum(0, np.maximum(lo-o, o-hi)), axis=1)
def boxes(folder):
    """own box of every mesh"""
    f = W/f'boxes_{folder.name}.json'; st = (folder/'parts.json').stat().st_mtime
    if f.exists() and f.stat().st_mtime > st: return json.loads(f.read_text())
    out = {}
    for p in json.loads((folder/'parts.json').read_text()):
        q = folder/f"{p['name']}.npz"
        if q.exists(): V = np.load(q)['V']; out[p['name']] = [*map(float, V.min(0)), *map(float, V.max(0))]
    q = f.with_suffix(f'.{os.getpid()}'); q.write_text(json.dumps(out)); os.replace(q, f); return out
def machine(d, res, c, keep=None, least=.7, margin=1.):
    """loads what the lens can see, larger than `least` pixels, and what could throw a shadow or shine into the picture. Returns {group: [objects]}"""
    M = np.array(c.matrix_world); eye = M[:3, 3]; x, y, z = M[:3, 0], M[:3, 1], -M[:3, 2]; cd = c.data; tx = cd.sensor_width/cd.lens/2; ty = tx*res[1]/res[0]; ox, oy = cd.shift_x*2*tx, cd.shift_y*2*tx; px = 2*tx/res[0]; op = d.get('open', ()); K8 = np.array([(i & 1, i >> 1 & 1, i >> 2 & 1) for i in range(8)]); G_ = {}; n = [0, 0]
    for which in ('closed', 'open'):
        if which == 'open' and not op or which == 'closed' and op == 'all': continue
        folder = NOW/which; B = boxes(folder); az, pi = math.radians(d.get('az', 0.)), math.radians(d.get('pitch', 4.)); mv = {k: np.array(m) for k, m in look.pose(folder, az, pi).items()}
        f = folder/'tower_shell.npz'
        if f.exists() and not op: global WALL; V = np.load(f)['V']; q = np.arange(15., 145., 2.); r = np.hypot(V[:, 0], V[:, 1]); WALL = (q, np.array([r[np.abs(V[:, 2]-a) < 4.].max(initial=3.) for a in q]))
        def ok(p):
            if op != 'all' and (p.get('group') in op) != (which == 'open') or p['name'] not in B or p.get('group') in d.get('without', ()) or keep and not keep(p) or d.get('near') and p.get('group') not in d['near']: return False
            k = len(p['matrices']); fr = p['frame'] if isinstance(p['frame'], list) else [p['frame']]; fr = [fr[i*len(fr)//k] for i in range(k)]; b = np.array(B[p['name']]).reshape(2, 3); C = np.c_[np.where(K8, b[1], b[0]), np.ones(8)]
            P = np.einsum('nij,kj->nki', np.stack([mv.get(q, np.eye(4)) for q in fr]) @ np.array(p['matrices'], float), C)[..., :3]; q = P-eye; X, Y, Z = q@x, q@y, q@z; size = np.linalg.norm(P.max(1)-P.min(1), axis=1); D = np.maximum(far_from(P, eye), .02); tw, th = tx*1.05, ty*1.05
            seen = (Z.max(1) > 0) & ((X-(ox+tw)*Z).min(1) < 0) & ((X-(ox-tw)*Z).max(1) > 0) & ((Y-(oy+th)*Z).min(1) < 0) & ((Y-(oy-th)*Z).max(1) > 0); o = (size > least*px*D) & (seen | (size > 2.)) if margin > 0 else seen & (size > least*px*D)
            if p.get('material') in ('led', 'lens') and not d.get('sky'): o |= D.reshape(len(o), -1).min(1) < 14.      # a lamp beside the picture still lights it
            if p.get('group') == 'tower' and not op and d.get('sky'): o &= np.hypot(P[..., 0], P[..., 1]).max(1) > np.interp(P[..., 2].mean(1), WALL[0], WALL[1])-.06      # what stands inside the closed tower
            if d.get('only'): o &= np.array([q == d['only'] or q in ('blade_axis_'+d['only'][-1], 'pitch_'+d['only'][-1]) for q in fr])
            if d.get('gone'): o &= np.array([not (q in d['gone'] or q in tuple('pitch_'+g[-1] for g in d['gone']) and p.get('group') == 'blade') for q in fr])      # a blade that points past the lens would stand in the way
            if d.get('whole'): o[:] = o.any()           # the assembly film counts the copies as crew/order.json does: all of a kind or none
            n[0] += int(o.sum()); n[1] += k
            if not o.any(): return False
            p['matrices'] = [m for m, a in zip(p['matrices'], o) if a]; p['frame'] = [m for m, a in zip(fr, o) if a]; return True
        g, _ = look.load(folder, keep=ok, azimuth=az, pitch=pi, tone=bool(op))
        for k, v in g.items(): G_.setdefault(k, []).extend(v)
    print('machine: %d pieces of %d matter here' % tuple(n), flush=True); return G_
def in_frame(d):
    """camera places given in the frame of a blade, brought into the frame of the site"""
    if d.get('frame') and not d.get('done'):
        f = NOW/('open' if d.get('open') else 'closed'); F = Matrix(json.loads((f/'frames.json').read_text())[d['frame']]); M = look.pose(f, math.radians(d.get('az', 0.)), math.radians(d.get('pitch', 0.)))[d['frame']] @ F
        for k in ('cam', 'look', 'focus'):
            if d.get(k): d[k] = tuple(M @ Vector(d[k]))
        d['done'] = True; print('in the site:', d['cam'], d['look'], flush=True)
    return d
def camera(d, res):
    in_frame(d)
    f = (d.get('focus') or d['look']); c = common.camera(d['cam'], d['look'], 40., res); q = c.data; q.sensor_fit = 'HORIZONTAL'; q.sensor_width = 36.; q.lens = d['lens']; q.shift_y = d.get('shift', 0.); q.shift_x = d.get('shiftx', 0.); q.clip_start = .02; q.clip_end = 2e5
    if d.get('roll'): c.rotation_euler = (c.matrix_world.to_3x3() @ Matrix.Rotation(math.radians(d['roll']), 3, 'Z')).to_euler()
    if d.get('fstop'): q.dof.use_dof = True; q.dof.focus_distance = (Vector(f)-Vector(d['cam'])).length; q.dof.aperture_fstop = d['fstop']; q.dof.aperture_blades = 9
    bpy.context.view_layer.update(); return c
def light(d, name, plate=True):
    """the clouds as the world: what the lens sees from the sharp plate, everything else from the whole sky"""
    w = sky.WEATHER[d['sky']]; q = bpy.data.worlds.new('sky'); bpy.context.scene.world = q; q.use_nodes = True; g = sky.T(q.node_tree); bg = q.node_tree.nodes['Background']; pano = bpy.data.images.load(str(SKY/f"{d['sky']}.exr")); pano.colorspace_settings.name = 'Non-Color'; e = g.n('ShaderNodeTexEnvironment'); e.image = pano; col = e.outputs[0]; f = SKY/('view-'+name+os.environ.get('TAG', '')+('-p'+os.environ['PART'].split('/')[0] if os.environ.get('PART') else '')+'.exr')
    if plate and f.exists(): p = bpy.data.images.load(str(f)); p.colorspace_settings.name = 'Non-Color'; i = g.n('ShaderNodeTexImage'); i.image = p; i.extension = 'EXTEND'; g.put(i.inputs[0], g.n('ShaderNodeTexCoord').outputs['Window']); col = g.mix(g.n('ShaderNodeLightPath').outputs['Is Camera Ray'], col, i.outputs[0])
    bg.inputs[1].default_value = w.get('lift', 1.); g.put(bg.inputs[0], col); q.cycles.sampling_method = 'MANUAL'; q.cycles.sample_map_resolution = 2048; return sky.lamp(w), pano, w
def air(pano, w, names=None, scale=1.):
    """air between the lens and far things: they fade into the sky just over the horizon behind them"""
    for m in bpy.data.materials:
        if not m.use_nodes or names and m.name not in names or m.name.startswith(('flag', 'soft')): continue
        t = m.node_tree; out = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
        if not out or not out.inputs['Surface'].links: continue
        g = sky.T(t); src = out.inputs['Surface'].links[0].from_socket; k = g.f('MULTIPLY', g.f('EXPONENT', g.f('DIVIDE', g.n('ShaderNodeCameraData').outputs['View Distance'], -w['far']*scale)), 1.); k = g.f('SUBTRACT', 1., k); I = g.v('SCALE', g.n('ShaderNodeNewGeometry').outputs['Incoming'], (0, 0, 0)); I.node.inputs['Scale'].default_value = -1.; s = g.n('ShaderNodeSeparateXYZ'); g.put(s.inputs[0], I); c = g.n('ShaderNodeCombineXYZ'); g.put(c.inputs[0], s.outputs[0]); g.put(c.inputs[1], s.outputs[1]); c.inputs[2].default_value = .012; e = g.n('ShaderNodeTexEnvironment'); e.image = pano; g.put(e.inputs[0], g.v('NORMALIZE', c.outputs[0]))
        em = g.n('ShaderNodeEmission'); em.inputs[1].default_value = w.get('lift', 1.); g.put(em.inputs[0], e.outputs[0]); mx = g.n('ShaderNodeMixShader'); g.put(mx.inputs[0], g.f('MULTIPLY', k, g.n('ShaderNodeLightPath').outputs['Is Camera Ray'])); t.links.new(src, mx.inputs[1]); t.links.new(em.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs['Surface'])
def waves(Hs, Tp, heading=.35, chop=1., wind=0., calm=.45):
    import pickle; f = W/(f'sea_{Hs}_{Tp}_{heading}'+(f'_{chop}' if chop != 1 else '')+(f'_w{wind}g{calm}' if wind else '')+'.pkl')
    if f.exists(): return pickle.loads(f.read_bytes())
    s = common.Sea(Hs=Hs, Tp=Tp, heading=heading, chop=chop, wind=wind, **({'swell': True, 'calm': calm, 'tiles': ((1270., 1024, 24., .31), (217., 2048, 6., -.6), (54., 2048, 1.2, 1.12), (17., 2048, 0., -.47))} if wind else {})); q = f.with_suffix(f'.{os.getpid()}'); q.write_bytes(pickle.dumps(s, 4)); os.replace(q, f); return s      # several jobs share the folder
def stir(me, more):
    """water full of air beside steel is no mirror: rougher there"""
    a = me.attributes['left']; q = np.empty(len(me.vertices), np.float32); a.data.foreach_get('value', q); a.data.foreach_set('value', np.maximum(q, more.astype(np.float32)))
def water(d, c, res, step=1., caps=.0035):
    k = os.environ.get('PART', '').split('/'); dense = d.get('dense', 0.) if len(k) < 2 or int(k[0]) == int(k[1])-1 else 0.      # strips above the water need only its shine
    common.DEEP = d.get('deep'); common.RIPPLE = d.get('ripple') and (d['ripple'], d['sea'][2]); common.WIND = d.get('wind') and d['sea'][2]; s = waves(*d['sea'], **({'wind': d['wind'], 'chop': d.get('chop', 1.), 'calm': d.get('calm', .45)} if d.get('wind') else {})); o = common.sea_mesh(s, c, res, step=step if dense or not d.get('dense') else 2., dense=dense, graze=.35 if d['cam'][2] < 25 else .8); me = o.data; n = len(me.vertices); co = np.empty(3*n, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); v = np.empty(n, np.float32); at = me.attributes['fold']; at.data.foreach_get('value', v); q = np.hypot(co[:, 0]-c.location.x, co[:, 1]-c.location.y); near = q < max(250, 3*c.location.z)
    caps = d.get('caps', caps)
    if d.get('wind') and near.sum() > 1000:              # foam has a past: where a crest folded over it stays for seconds, thins out and is torn. It lies still while the wave runs on
        far_ = q < 1800; x_, y_ = co[far_, 0].astype(float), co[far_, 1].astype(float); fine = np.full(len(x_), .22); pack = np.sin(x_/47.+1.3*np.sin(y_/61.))*np.sin(y_/29.+1.1*np.sin(x_/83.)+.7); pack = .17*np.clip(pack+.1, -1, 1); foam = np.zeros(len(x_)); lim = None
        for back in (0., .35, .8, 1.5, 2.5, 4., 6., 8.5):
            s.move(-back); J_ = s.at(x_, y_, fine)[1]-pack; lim = float(np.quantile(J_, caps)) if lim is None else lim; foam = np.maximum(foam, np.clip((lim+.07-J_)/.13, 0, 1) if back < .1 else np.clip((lim+.10-J_)/.13, 0, 1)*.5*math.exp(-back/3.5))      # white only where the crest is just going over; behind it a veil that thins into threads
        s.move(0.); v[:] = 1.; v[far_] = .66-.28*foam; print('foam: folded below %.2f, white share %.2f %%' % (lim, 100*(foam > .5).mean()))
    elif caps and near.sum() > 1000: k = np.quantile(v[near], caps); k = float(k)-.50; v -= k if d.get('caps') else max(0, k-.08)      # caps given: that share of the near water is white, whether the waves fold more or less
    r = np.hypot(co[:, 0], co[:, 1])-5.; ring = np.exp(-np.maximum(r, 0)/1.3); y = co[:, 1]; x = co[:, 0]; wake = np.where(x > 0, np.exp(-x/26.)*np.exp(-(y/(4+x*.10))**2), 0)*.8; f = np.maximum(ring, wake); v = np.minimum(v, .80-.42*f) if not d.get('wind') else v; at.data.foreach_set('value', v)
    if d.get('wind') and d.get('sea'):                   # the pile stands in the way: water climbs the side the waves come from, falls back white, and rings run out from it
        co_ = np.arctan2(y, x)-d['sea'][2]; rr = np.maximum(r, 0); i = np.flatnonzero(rr < 25); al = x*math.cos(d['sea'][2])+y*math.sin(d['sea'][2]); ac = y*math.cos(d['sea'][2])-x*math.sin(d['sea'][2]); lap = .5+.5*np.sin(5*co_+1.+1.3*np.sin(2*co_))*np.sin(11*co_+rr); eta = .6*np.where(np.cos(co_) < 0, .60*np.cos(co_)**2-.42*np.sin(co_)**4, -.42*np.sin(co_)**4-.10)
        co[i, 2] += (eta[i]*np.exp(-rr[i]/1.5)*(.8+.3*lap[i])+.05*np.cos(2*np.pi*rr[i]/1.7)*np.exp(-rr[i]/7.)).astype(np.float32)      # it climbs in front, sinks at the flanks
        lane = (al > -3)*np.exp(-np.maximum(al, 0)/30.)*np.exp(-((np.abs(ac)-5.5-.05*np.maximum(al, 0)-.5*np.sin(al/3.1))/(.8+.045*np.maximum(al, 0)))**2); ws = d.get('wash', 0.); froth = np.maximum(np.maximum((.85+.15*ws)*np.exp(-rr/(.22+.40*ws))*np.clip(2.2*lap-.9+.55*ws, 0, 1), (.34+.36*ws)*np.exp(-rr/1.6)*lap), (.22+.30*ws)*lane)      # in a sea of this height hardly any white: photographs show dark water that simply ends at the steel, here and there a thin seam
        v = np.minimum(v, .66-.28*np.clip(froth, 0, 1)); v = np.minimum(v, .66-.28*.2*wake/.8); at.data.foreach_set('value', v.astype(np.float32)); me.vertices.foreach_set('co', co.ravel()); me.update(); stir(me, np.exp(-rr/1.6)*.05)
    b_ = d.get('boat')
    if isinstance(b_, tuple) and len(b_) > 3:            # the boat's own waves, in the water as well as under its foam
        import boat; go = min(1., (b_[3]/18)**2); ca, sa = math.cos(math.radians(b_[2])), math.sin(math.radians(b_[2])); X, Y = co[:, 0]-b_[0], co[:, 1]-b_[1]; u, q = ca*X+sa*Y, ca*Y-sa*X; i = np.flatnonzero((u > -130) & (u < 16) & (np.abs(q) < 65)); u, q = u[i], np.abs(q[i]); ah = np.maximum(12.6-u, 0.); side = np.where(u > 13.4, 0., 3.02+1.28*np.where(u > 2, 1-np.clip((u-2)/11.6, 0, 1)**2.2, 1.)); crest = side+.35+.20*np.maximum(ah-5., 0); on = (u < 13.4) & (q > side-.6); lump = .5+.5*np.sin(1.9*u+2.1*np.sin(.7*u))*np.sin(2.7*q+.9*u)
        roll = on*np.exp(-((q-crest)/(.45+.05*ah))**2)*np.exp(-ah/9.); aft = np.maximum(-12.8-u, 0.); jet = (u < -12.4)*np.exp(-(q/(3.1+.035*aft))**4)*np.exp(-aft/45.)      # the bow throws a white roll to each side, the jets leave a churned lane astern
        co[i, 2] += (boat.wake_waves(u, ca*Y[i]-sa*X[i], b_[3])+go*(.95*roll*(.7+.5*lump)+.40*jet*lump)).astype(np.float32); spill = on*np.exp(-np.maximum(q-crest-.3, 0)/(1.0+.10*ah))*np.exp(-ah/14.); belt = (np.abs(u) < 13.2)*(np.exp(-np.maximum(q-side, 0)/.40)*(.62+.5*lump)+.55*np.exp(-np.maximum(q-side, 0)/1.8)*(.5+.6*lump)); trail = .62*(u < -12.4)*np.exp(-aft/70.)*np.maximum(np.exp(-((q-5.-.13*aft)/(.7+.02*aft))**2), np.exp(-(q/(4.+.06*aft))**4)*(.55+.5*lump)); fr = np.clip(np.maximum(np.maximum(1.3*go*spill*(.65+.5*lump), belt*(.18+.82*go)), np.maximum(.95*jet*(.55+.6*lump), trail)*(.35+.65*go)), 0, 1); v[i] = np.minimum(v[i], .66-.28*fr); at.data.foreach_set('value', v.astype(np.float32)); me.vertices.foreach_set('co', co.ravel()); me.update(); m_ = np.zeros(n, np.float32); m_[i] = .06*(.3+.7*go)*(u < 13.4)*(np.abs(u) < 60)*np.exp(-np.maximum(q-side, 0)/2.); stir(me, m_)
    return o, s
def vessel(d, s):
    import boat; b_ = d['boat']; at = lambda p, q: s.at(np.asarray(p, float), np.asarray(q, float), np.full(np.shape(p), .3))[0]; C = bpy.context.scene.collection
    if b_ == 'berth': b, w = boat.boat(C, wake=True, knots=4, drops=False, state='landing'); boat.berth(b, (6.48, 0.), math.pi); boat.lay_on_sea(b, w, at, follow=.35)
    else: kn = b_[3] if len(b_) > 3 else 4; b, w = boat.boat(C, wake=not d.get('wind'), knots=kn); b.location = (b_[0], b_[1], 0); b.rotation_euler[2] = math.radians(b_[2]); boat.lay_on_sea(b, w, at, knots=kn if kn > 4 else 0)
    import near; near.ship(); return b
def spray(n=26000, r=5.05, seed=4, way=math.pi, high=1.):
    """water thrown up where the waves meet the pile: many fine drops, a few of a centimetre, torn into streaks by the open shutter"""
    rng = np.random.default_rng(seed); b = rng.integers(0, 7, n); a = way+np.linspace(-1.35, 1.35, 7)[b]+rng.normal(0, .13, n); up = np.abs(rng.normal(0, 1, n))*np.array([.9, .35, 1.5, .4, .7, .3, 1.])[b]*high; q = r+.05+np.abs(rng.normal(0, .28, n))*(.4+up*.7); s = np.clip(rng.lognormal(math.log(.0035), .55, n), .0015, .016); C = np.stack([q*np.cos(a), q*np.sin(a), up*1.1-.15], 1)
    O = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1.], [0, 0, -1.]]); T = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]); st = 1+rng.gamma(2., 1.2, n); E = O[None]*s[:, None, None]; E[..., 2] *= st[:, None]
    V = (C[:, None]+E).reshape(-1, 3); F = (T[None]+6*np.arange(n)[:, None, None]).reshape(-1, 3); g = G('spray'); g.set(Transmission_Weight=.8, IOR=1.33); me = common.add_mesh('spray', V, F, [g.end((.93, .96, .97), .12)], None, None); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); bpy.context.scene.collection.objects.link(bpy.data.objects.new('spray', me))
def neighbours(G_, c, w, places=None):
    """the rest of the farm: the same machine in rows, only its outer skins, each rotor at its own angle (golden steps, so that no two agree), sunk behind the round earth as far off things are"""
    skins = [o for g in ('blade', 'cover', 'tower', 'transition', 'hub') for o in G_.get(g, []) if max(o.dimensions) > 3.5]; many = {}
    for o in skins: many[o.data.name] = many.get(o.data.name, 0)+1
    skins = [o for o in skins if many[o.data.name] <= 12]; names = {o.name for o in skins}; deck = [o for o in G_.get('transition', []) if o.name not in names and max(o.dimensions) > .9 and 12.8 < (o.matrix_world @ Vector(o['ctr'])).z < 17.2]; R = Matrix(json.loads((NOW/'closed'/'frames.json').read_text())['rotor']); rng = np.random.default_rng(5); n = 0; eye = c.location; fwd = -(c.matrix_world.to_3x3() @ Vector((0, 0, 1))); half = math.atan(18./c.data.lens)*1.15
    spots = [(1750.*i, 1500.*j+420*(i % 2)) for i in range(-9, 10) for j in range(-9, 10) if i or j]; spots = [(u*math.cos(.42)-v*math.sin(.42), u*math.sin(.42)+v*math.cos(.42)) for u, v in spots]
    if places: h_ = math.atan2(fwd.y, fwd.x); spots = [(eye.x+D*math.cos(h_+a), eye.y+D*math.sin(h_+a)) for _, a, D in places]      # a few placed by hand: angle left of the middle of the picture, distance
    if spots:
        for x, y in spots:
            D = math.hypot(x-eye.x, y-eye.y)
            a = math.atan2(y-eye.y, x-eye.x)-math.atan2(fwd.y, fwd.x); a = (a+math.pi) % (2*math.pi)-math.pi
            if D < 1500 or D > 15000 or abs(a) > half: continue
            T = Matrix.Translation((x, y, -D*D/(2*common.EARTH))) @ Matrix.Rotation(rng.normal(0, .09), 4, 'Z');      # none stands quite like the next: their vanes differ by some degrees
            turn = R @ Matrix.Rotation(2*math.pi/3*((.503+.618034*n) % 1), 4, 'X') @ R.inverted(); n += 1; lo = 3.5 if D < 5000 else 6.
            for o in skins+(deck if D < 4500 else []):  # the nearer ones with platform and railing
                if max(o.dimensions) < lo and D >= 4500: continue
                q = o.copy(); q.matrix_world = T @ (turn if o['fr'].startswith(('rotor', 'blade', 'pitch')) else Matrix.Identity(4)) @ o.matrix_world; bpy.context.scene.collection.objects.link(q)
    print('far machines', n, 'of', len(skins), 'pieces each', flush=True)
def spin(G_, shutter, rate=7.56):
    """the rotor turns while the shutter is open"""
    s = bpy.context.scene; s.render.use_motion_blur = True; s.render.motion_blur_shutter = 1.; R = Matrix(json.loads((NOW/'closed'/'frames.json').read_text())['rotor']); a = rate*2*math.pi/60*shutter/2; e = bpy.data.objects.new('turn', None); s.collection.objects.link(e); e.matrix_world = R; e.rotation_mode = 'QUATERNION'; bpy.context.view_layer.update()
    for f, q in ((0, -a), (1, 0.), (2, a)): e.rotation_quaternion = (R @ Matrix.Rotation(q, 4, 'X')).to_quaternion(); e.keyframe_insert('rotation_quaternion', frame=f)
    s.frame_set(1); bpy.context.view_layer.update(); I = e.matrix_world.inverted()
    for o in [o for g in ('blade', 'hub', 'genrotor') for o in G_.get(g, []) if o['fr'].startswith(('rotor', 'blade', 'pitch'))]: m = o.matrix_world.copy(); o.parent = e; o.matrix_parent_inverse = I; o.matrix_world = m
def lamps(on=1.):
    """the nacelle's own work light, warm, under the crane beam and under the upper decks"""
    for x, y, z in ((-3.2, -1.2, 152.6), (.4, -1.2, 152.6), (3.6, -1.2, 152.6)): soft((x, y, z), (x, .8, 146), (.9, .16), 130*on, (1, .80, .55))
    for x, y, z, p in ((-1, 5., 149.2, 40), (2, 5., 149.2, 40), (-1, -5., 149.2, 55), (2, -5., 149.2, 55), (-5.2, -1.5, 151.6, 45), (-11.6, 0, 152.2, 60), (-5.4, 1.6, 153.6, 110), (-7., 3.4, 154.4, 90)): soft((x, y, z), (x, y*.8, 146), (1.0, .14), p*on, (1, .80, .55))
def outside(name, d, res):
    c = camera(d, res); f = Vector(d.get('focus') or d['look']); dist = (f-c.location).length; look.PX = dist*36./d['lens']/res[0]; print('a pixel is %.1f mm' % (1000*look.PX)); look.NEAR = look.PX < .02; look.WEAR = d.get('wear', 0.); look.FOOT = math.radians(d.get('foot', 0.))
    op = d.get('open'); hide = ('bearing', 'electrical', 'yaw', 'deck') if not op and dist > 300 else ()
    def keep(p): return skin(p) and p.get('group') not in hide and not (op and p.get('group') == 'transition')
    G_ = machine(d, res, c, keep); _, pano, w = light(d, name)
    if d.get('foot'):                                    # the wind has turned: the nacelle followed it on its yaw bearing, tower and foundation stand where they always stood. Degrees between the two, 0 as drawn
        T = Matrix.Rotation(math.radians(d['foot']), 4, 'Z')
        for o in G_.get('tower', [])+G_.get('transition', []): o.matrix_world = T @ o.matrix_world
        bpy.context.view_layer.update()
    if d.get('sea'):
        o, s = water(d, c, res, d.get('step', 1.))
        if d.get('boat'): vessel(d, s)
        if d.get('drops'): spray(d['drops'], way=math.pi+d['sea'][2], high=.8)
        elif d['cam'][2] < 60 and not d.get('foot'): spray()
    if d.get('far'): neighbours(G_, c, w, d['far'] if isinstance(d['far'], tuple) else None)
    for x, y, z, yaw, pose in d.get('people', ()):       # for size only, not part of the machine: 1.80 m tall
        import people; o = people.technician(bpy.context.scene.collection, pose, 'orange', 3, lamp=False); o.location = (x, y, z); o.rotation_euler[2] = math.radians(yaw)
    air(pano, w, scale=d.get('clear', 1.))
    if d.get('case'):                                    # stands bent and turning as computed at that moment of the case
        import rig, motion; rig.Rig(G_, NOW/'closed'/'frames.json', motion.Case(d['case'][0])).pose(d['case'][1], d.get('blur', 0.))
    elif d.get('blur'): spin(G_, d['blur'])
    if op == 'all': lamps(12*d.get('lamp', 1.))
    if d.get('panel'): soft((-3, -10, 167), (-4, 0, 149), (22, 5), d['panel'], (.86, .93, 1.)); soft((14, 16, 158), (-2, 0, 149), (3, 12), d['panel']*.35, (1, .95, .88))      # out of the frame: two large pale panels, as a photographer would set them up
    return c
def options(d, a):
    for q in a:
        k, v = q.split('=', 1)
        try: v = eval(v, {'__builtins__': {}, 'on_shaft': on_shaft})
        except Exception: pass
        d[k] = v
    return d
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]; t0 = time.time(); common.clear()
    if a[0] == 'cam': d = options(dict(SHOTS[a[1]]), a[5:]); res = (int(a[3]), int(a[4])); c = camera(d, res); q = c.data; p = pathlib.Path(a[2]); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(dict(lens=q.lens, sensor=q.sensor_width, shift=(q.shift_x, q.shift_y), matrix=[list(r) for r in c.matrix_world], sky=d.get('sky'), dev=d.get('dev', '')))); sys.exit()
    name, out, res, spp = a[1], a[2], (int(a[3]), int(a[4])), int(a[5]); d = options(dict(SHOTS[name]), a[6:]); f = d.get('scene')
    if f is None: outside(name, d, res)
    else: import near; getattr(near, f)(name, d, res)
    print('scene %.0f s' % (time.time()-t0), flush=True); os.environ['DENOISE'] = '0' if d.get('raw') and spp > 200 else os.environ.get('DENOISE', '1'); common.render(out+('-p'+os.environ['PART'].split('/')[0] if os.environ.get('PART') else ''), res, spp, exposure=d.get('ev', 0.)); print('done %.0f s' % (time.time()-t0), flush=True)
