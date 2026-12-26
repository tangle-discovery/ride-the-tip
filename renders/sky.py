"""The weather over the sea: real clouds, that is a volume of water drops lit by sun and sky, drawn once and then used as light, as mirror image in the water and as what the lens sees behind the machine.
    blender -b -P renders/sky.py -- pano WEATHER OUT.exr WIDTH SAMPLES             the whole sky, equirectangular
    blender -b -P renders/sky.py -- plate WEATHER OUT.exr W H SAMPLES CAM.json     what one camera sees of it, sharp (CAM.json from renders/pic.py)
Lengths in the cloud scene: 1 unit = 100 m. Sky without clouds: Nishita's model as Blender has it. The sun lamp has the strength the same model gives its own sun (SUN_PER_SKY, measured by `sun`)."""
import bpy, json, math, os, pathlib, sys, time
from mathutils import Matrix, Vector
# sun: degrees up, degrees from +x (downwind) towards +y (port). cover: how much of the sky; base, top: metres; size: metres, one cloud; high: thin ice cloud above; far: haze length in metres
WEATHER = {
 'evening': dict(sun=(13., 108.), dust=1.2, cover=.44, base=950., top=2600., size=4200., high=0., none=True, far=30000., seed=4.),
 'clear':   dict(sun=(17., 108.), dust=.8, cover=.30, base=1100., top=2300., size=3300., high=0., none=True, far=38000., seed=11.),
 'low':     dict(sun=(18., 138.), dust=1.2, cover=.45, base=950., top=2600., size=4200., high=0., far=16000., milky=.24, lift=1.35, seed=4.),      # lift: the model counts light scattered once and leaves the sky of a low sun too dark; how much is our choice by eye. Main picture: low sun from the left; haze and a few heaps of cloud, far off and low
 'cut':     dict(sun=(18., 138.), dust=.3, high=0., none=True, far=60000., milky=.30, milk=.62, tint=(.36, .80, 1.6), seed=4.),      # the nacelle cut open: the sun of the main picture, clear air; the colour of the haze over the horizon set by eye
 'noon':    dict(sun=(34., 122.), dust=.8, cover=.42, base=1200., top=2800., size=3800., high=.3, far=38000., seed=7.),
 'bank':    dict(sun=(37., 165.), dust=.4, cover=.48, base=1000., top=3000., size=2600., high=0., none=True, far=45000., seed=21., bil=1.3, fine=1.2, edge=.09, dens=6.),      # as over the Thornton Bank photograph
 'bankB':   dict(sun=(37., 165.), dust=.4, cover=.48, base=1000., top=3000., size=2600., high=.1, far=45000., seed=21., bil=1.5, fine=1.6, edge=.03, dens=22.),      # the same heaps with a harder edge and more water in them, for the long lens of the main picture
 'heaps':   dict(sun=(42., 218.), dust=.4, high=.1, far=80000., base=1000., dens=9., tint=(.79, .985, 1.19), seed=21., step=.35, step_all=4., groups=420, clear=(26., 41., 13000.), turn={1077: (1.9, .8)},
     set=(('big', 30.0, 4500., .52, 20.), ('old', 34.6, 4900., .6, 40.), ('tower', 38.4, 8600., 1.0, 100.), ('mid2', 35.6, 9800., .9, 10.), ('small', 27.6, 7400., .8, 60.), ('old', 37.0, 6300., .6, 0.), ('old', 37.6, 3800., .5, 150.), ('old2', 28.8, 9900., 1.3, 30.), ('mid', 34.9, 14500., 1.0, 200.), ('broad', 39.4, 16800., 1.1, 130.), ('small2', 31.2, 12200., 1.3, 0.), ('bank', 28.0, 19500., 1.0, 75.), ('small', 33.2, 18500., 1.1, 0.), ('small2', 26.9, 10800., 1.1, 90.), ('mid2', 29.6, 15200., .8, 160.))),      # as 'fair', but each heap grown by itself (renders/heaps.py): a few of very different size and age, open blue between; those the main picture sees are placed by hand
 'blue':    dict(sun=(42., 218.), dust=.7, high=0., far=60000., tint=(.82, .985, 1.16), seed=21., none=True),      # a cloudless day, only air and haze, as over many photographs of wind farms at sea
 'fair':    dict(sun=(42., 218.), dust=.4, high=.1, far=45000., edge=.02, dens=40., small=8., rough=.6, tint=(.82, 1., 1.16), step=.0019, cover=.64, base=1000., top=2900., size=3000., seed=21., bil=1.6, fine=.55, puff=1.5, calm=.04, thick=.4, lean=1.4, ends=1050.),      # fair-weather heaps with one flat base; sun high and nearly behind the camera of the main picture, as in the photograph it is set beside
 'grey':    dict(sun=(24., 60.), dust=2., cover=.74, base=700., top=1700., size=5200., high=.6, far=16000., seed=2.)}
def sun_strength(elev):
    """W per m2 across the beam that Blender's lamp needs to match the disc of its own sky (strength 1): measured on a white card, see renders/README.md"""
    f = pathlib.Path(__file__).resolve().parent/'sun.json'; T = json.loads(f.read_text()) if f.exists() else {}; k = sorted(float(x) for x in T)
    if not k: return (300.*math.exp(-.12/math.sin(math.radians(max(elev, 2)))), (1, .85, .68))
    lo = max([x for x in k if x <= elev], default=k[0]); hi = min([x for x in k if x >= elev], default=k[-1]); w = 0 if hi == lo else (elev-lo)/(hi-lo); a, b = T[str(lo)], T[str(hi)]; c = [x*(1-w)+y*w for x, y in zip(a, b)]; m = max(c); return m, tuple(x/m for x in c)
class T:
    def __init__(s, t): s.t = t
    def n(s, kind, **kw):
        n = s.t.nodes.new(kind)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def put(s, sock, v):
        if hasattr(v, 'node'): s.t.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and sock.type == 'RGBA': sock.default_value = (*v[:3], 1)
        else: sock.default_value = v
    def f(s, op, a, b=0., c=0.): n = s.n('ShaderNodeMath', operation=op); [s.put(n.inputs[i], x) for i, x in enumerate((a, b, c))]; return n.outputs[0]
    def v(s, op, a, b=(0, 0, 0)): n = s.n('ShaderNodeVectorMath', operation=op); s.put(n.inputs[0], a); s.put(n.inputs[1], b); return n.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT') else n.outputs[0]
    def ramp(s, x, a, b, lo=0., hi=1., smooth=False):
        n = s.n('ShaderNodeMapRange', clamp=True); n.interpolation_type = 'SMOOTHSTEP' if smooth else 'LINEAR'; [s.put(n.inputs[i], q) for i, q in enumerate((x, a, b, lo, hi))]; return n.outputs[0]
    def noise(s, at, scale, detail, rough, kind='3D', w=0.):
        n = s.n('ShaderNodeTexNoise', noise_dimensions=kind); s.put(n.inputs['Vector'], at); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
        if 'W' in n.inputs and kind == '4D': n.inputs['W'].default_value = w
        return n.outputs[0]
    def mix(s, f, a, b, how='MIX'):
        n = s.n('ShaderNodeMix', data_type='RGBA', blend_type=how); q = [i for i in n.inputs if i.type == 'RGBA']; s.put(n.inputs[0], f); s.put(q[0], a); s.put(q[1], b); return [o for o in n.outputs if o.type == 'RGBA'][0]
def nishita(g, w, disc=False, strength=1., way=None):
    """the sky of the model. It counts light scattered once, so that the air over the horizon comes out too dark and too brown: there it is lifted to the pale milk that many scatterings make"""
    k = g.n('ShaderNodeTexSky', sky_type='NISHITA'); e, a = w['sun']; k.sun_disc = disc; k.sun_elevation = math.radians(e); k.sun_rotation = math.radians(90-a); k.altitude = 20; k.air_density = 1.; k.dust_density = w['dust']; k.ozone_density = 1.
    if disc: return k.outputs[0]
    if way is None: way = g.n('ShaderNodeTexCoord').outputs['Generated']
    elif 'Vector' in k.inputs: g.put(k.inputs['Vector'], way)
    x = g.n('ShaderNodeSeparateXYZ'); g.put(x.inputs[0], way); c = k.outputs[0]; lum = g.v('DOT_PRODUCT', c, (.25, .60, .15)); cool = min(1., max(0., (e-6)/22)); tint = tuple(p+(q-p)*cool for p, q in zip((1.10, 1.0, .88), w.get('tint', (.93, 1.0, 1.10)))); gc = g.n('ShaderNodeCombineXYZ'); [g.put(gc.inputs[i], g.f('MULTIPLY', lum, t*w.get('milk', 1.22))) for i, t in enumerate(tint)]
    k_ = g.f('POWER', g.ramp(x.outputs[2], w.get('milky', .17), 0.), 2.2); return g.mix(g.f('MULTIPLY', k_, .88), c, gc.outputs[0])
def clean(w, disc=False):
    """world with the sky of the model only"""
    q = bpy.data.worlds.new('clean'); bpy.context.scene.world = q; q.use_nodes = True; g = T(q.node_tree); g.put(q.node_tree.nodes['Background'].inputs[0], nishita(g, w, disc)); q.cycles.sampling_method = 'MANUAL'; q.cycles.sample_map_resolution = 1024; return q, g
def lamp(w, size=.53):
    P, c = sun_strength(w['sun'][0]); l = bpy.data.lights.new('sun', 'SUN'); l.energy = P; l.color = c; l.angle = math.radians(size); o = bpy.data.objects.new('sun', l); e, a = map(math.radians, w['sun']); d = Vector((math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e))); o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o); return o
def mist(g, w, P, sig, far, out):
    """cloud of the density sig, and the haze before it"""
    sc = g.n('ShaderNodeVolumeScatter'); g.put(sc.inputs['Color'], (1, 1, 1)); sc.inputs['Anisotropy'].default_value = .45; g.put(sc.inputs['Density'], g.f('MULTIPLY', sig, g.f('SUBTRACT', 1., far))); ab = g.n('ShaderNodeVolumeAbsorption'); g.put(ab.inputs['Color'], (0, 0, 0)); g.put(ab.inputs['Density'], g.f('MULTIPLY', sig, far)); em = g.n('ShaderNodeEmission')
    # what lies in haze takes the colour of the sky just over the horizon in its own direction
    vm = g.n('ShaderNodeCombineXYZ'); q = g.v('NORMALIZE', P); s2 = g.n('ShaderNodeSeparateXYZ'); g.put(s2.inputs[0], q); g.put(vm.inputs[0], s2.outputs[0]); g.put(vm.inputs[1], s2.outputs[1]); g.put(vm.inputs[2], g.f('MAXIMUM', s2.outputs[2], .004)); sk = nishita(g, w, way=vm.outputs[0])
    g.put(em.inputs[0], sk); g.put(em.inputs[1], g.f('MULTIPLY', sig, far)); a1 = g.n('ShaderNodeAddShader'); a2 = g.n('ShaderNodeAddShader'); g.t.links.new(sc.outputs[0], a1.inputs[0]); g.t.links.new(ab.outputs[0], a1.inputs[1]); g.t.links.new(a1.outputs[0], a2.inputs[0]); g.t.links.new(em.outputs[0], a2.inputs[1]); g.t.links.new(a2.outputs[0], out.inputs['Volume'])
def grown(w):
    """single heaps out of renders/heaps.py; the material adds the finest knobs, hard where the cloud grows, soft at the base and where it dissolves"""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import heaps, tempfile; O, D = heaps.place(w, tempfile.mkdtemp())
    for k, v in D.items():
        old = next(q[3] for q in heaps.KINDS_ if q[0] == k); m = bpy.data.materials.new('heap-'+k); m.use_nodes = True; t_ = m.node_tree; t_.nodes.clear(); g = T(t_); out = g.n('ShaderNodeOutputMaterial'); P = g.n('ShaderNodeNewGeometry').outputs['Position']; se = g.n('ShaderNodeSeparateXYZ'); g.put(se.inputs[0], P)
        a = g.n('ShaderNodeAttribute'); a.attribute_name = 'inside'; deep = g.f('MULTIPLY', g.f('SUBTRACT', a.outputs['Fac'], .5), 2*heaps.WIDE)      # metres under the surface
        away = g.v('LENGTH', P); up = g.f('ADD', g.f('MULTIPLY', g.f('SUBTRACT', se.outputs[2], w['base']/100), 100.), g.f('MULTIPLY', g.f('MULTIPLY', away, away), 100/(2*63710*1.17)))      # metres over the base, which sinks behind the round earth
        wn = g.n('ShaderNodeTexNoise'); g.put(wn.inputs['Vector'], P); wn.inputs['Scale'].default_value = 1.6; wn.inputs['Detail'].default_value = 3.; o_ = g.n('ShaderNodeVectorMath', operation='SCALE'); g.put(o_.inputs[0], g.v('SUBTRACT', wn.outputs['Color'], (.5, .5, .5))); o_.inputs['Scale'].default_value = .35
        vo = g.n('ShaderNodeTexVoronoi', feature='F1'); g.put(vo.inputs['Vector'], g.v('ADD', P, o_.outputs[0])); vo.inputs['Scale'].default_value = 1.25; vo.inputs['Detail'].default_value = 6.; vo.inputs['Roughness'].default_value = .62; vo.inputs['Lacunarity'].default_value = 2.2
        fine = g.noise(P, 2.2, 9., .64, '4D', w['seed']); low = g.ramp(up, 0., 170., 1., 0.); hard = g.f('SUBTRACT', 1., g.f('MAXIMUM', low, old))
        d = g.f('ADD', deep, g.f('ADD', g.f('MULTIPLY', g.f('SUBTRACT', .42, vo.outputs['Distance']), g.f('ADD', 6., g.f('MULTIPLY', hard, 12.))), g.f('MULTIPLY', g.f('SUBTRACT', fine, .5), g.f('SUBTRACT', 120., g.f('MULTIPLY', hard, 45.)))))
        edge = g.f('SUBTRACT', 85., g.f('MULTIPLY', hard, 55.)); q = g.f('MINIMUM', g.f('MAXIMUM', g.f('DIVIDE', d, edge), 0.), 1.); q = g.f('MULTIPLY', q, g.ramp(a.outputs['Fac'], .14, .36)); far = g.f('SUBTRACT', 1., g.f('EXPONENT', g.f('DIVIDE', away, -w['far']/100)))
        mist(g, w, P, g.f('MULTIPLY', q, g.f('MULTIPLY', g.f('ADD', 1., g.f('MULTIPLY', hard, 1.6)), w.get('dens', 9.)*(1-.55*old))), far, out); v.materials.append(m)
def clouds(w, half=700.):
    """heaps of cloud with a flat base: a wide noise says where, height says how much, a fine one eats the rim"""
    b, t = w['base']/100, w['top']/100; me = bpy.data.meshes.new('layer'); x = max(half, w.get('ends', 0)*1.05); z0, z1 = b-.3, t+1; me.from_pydata([(-x, -x, z0), (x, -x, z0), (x, x, z0), (-x, x, z0), (-x, -x, z1), (x, -x, z1), (x, x, z1), (-x, x, z1)], [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); o = bpy.data.objects.new('layer', me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new('cloud'); m.use_nodes = True; t_ = m.node_tree; t_.nodes.clear(); g = T(t_); out = g.n('ShaderNodeOutputMaterial'); P = g.n('ShaderNodeNewGeometry').outputs['Position']; se = g.n('ShaderNodeSeparateXYZ'); g.put(se.inputs[0], P); X, Y, Z = se.outputs; S = w['size']/100; sd = w['seed']
    if w.get('lean'):                                    # a heap is no column drawn up from a map: with height it bulges and leans this way and that
        ln = g.n('ShaderNodeTexNoise'); g.put(ln.inputs['Vector'], P); ln.inputs['Scale'].default_value = 2.6/S; ln.inputs['Detail'].default_value = 4.; ls = g.n('ShaderNodeSeparateXYZ'); g.put(ls.inputs[0], g.v('SUBTRACT', ln.outputs['Color'], (.5, .5, .5))); X, Y = (g.f('ADD', q, g.f('MULTIPLY', o_, w['lean']*S)) for q, o_ in ((X, ls.outputs[0]), (Y, ls.outputs[1])))
    def flat(k): c = g.n('ShaderNodeCombineXYZ'); g.put(c.inputs[0], X); g.put(c.inputs[1], Y); c.inputs[2].default_value = sd*17.3+k; return c.outputs[0]
    h = g.f('DIVIDE', g.f('SUBTRACT', Z, b), t-b); where = g.noise(flat(0.), 1/S, 3., .5); group = g.noise(flat(50.), .22/S, 2., .5); c = w['cover']
    cov = g.f('ADD', g.f('MULTIPLY', g.f('SUBTRACT', where, .5), 2.6), g.f('ADD', g.f('MULTIPLY', g.f('SUBTRACT', group, .5), 1.7), (c-.5)*1.5))      # above 0: cloud
    puff = g.noise(P, 1.9/S*2.2, 9., .56, '4D', sd); puff2 = g.noise(P, .75, 7., .64, '4D', sd+3)
    wn = g.n('ShaderNodeTexNoise'); g.put(wn.inputs['Vector'], P); wn.inputs['Scale'].default_value = 5./S; wn.inputs['Detail'].default_value = 3.; off = g.n('ShaderNodeVectorMath', operation='SCALE'); g.put(off.inputs[0], g.v('SUBTRACT', wn.outputs['Color'], (.5, .5, .5))); off.inputs['Scale'].default_value = .16*S
    vo = g.n('ShaderNodeTexVoronoi', feature='F1'); g.put(vo.inputs['Vector'], g.v('ADD', P, off.outputs[0])); vo.inputs['Scale'].default_value = w.get('heads', 4.2)/S; vo.inputs['Detail'].default_value = w.get('small', 5.); vo.inputs['Roughness'].default_value = w.get('rough', .52); vo.inputs['Lacunarity'].default_value = 2.15; bil = g.f('SUBTRACT', .5, vo.outputs['Distance'])      # heads like cauliflower, heads on heads
    tall = g.ramp(h, .0, 1., 0., 1.25); eat = g.ramp(h, .0, .25, .35, 1.)
    d = g.f('ADD', cov, g.f('ADD', g.f('MULTIPLY', g.f('SUBTRACT', puff, .5), w.get('puff', 1.9)), g.f('MULTIPLY', eat, g.f('ADD', g.f('MULTIPLY', bil, w.get('bil', 1.15)), g.f('MULTIPLY', g.f('SUBTRACT', puff2, .5), w.get('fine', .8))))))
    if w.get('calm'): d = g.f('ADD', cov, g.f('MULTIPLY', g.f('SUBTRACT', d, cov), g.ramp(cov, -w['calm'], w.get('thick', .15), 0., 1.)))      # no loose puffs: rags hang only on a cloud
    d = g.f('SUBTRACT', d, tall)
    away = g.v('LENGTH', P); edge = w.get('edge', .07)
    d = g.f('MULTIPLY', g.ramp(d, .0, edge, 0., 1.), g.ramp(g.f('ADD', h, g.f('MULTIPLY', g.f('SUBTRACT', puff2, .5), .07)), .0, .05, 0., 1.)); d = g.f('MULTIPLY', d, g.ramp(away, w.get('ends', 640.), w.get('ends', 640.)*.52)); far = g.f('SUBTRACT', 1., g.f('EXPONENT', g.f('DIVIDE', away, -w['far']/100)))      # the layer thins out before it ends, there is no last row
    sig = g.f('MULTIPLY', d, w.get('dens', 5.))           # .05 per metre
    mist(g, w, P, sig, far, out); me.materials.append(m)
    try: m.cycles.volume_step_rate = 1.
    except Exception: pass
    o.visible_shadow = True; return o
def veil(g, w, sky):
    """thin ice cloud eight kilometres up: too thin to need a volume; it only brightens the sky behind it, most near the sun"""
    d = g.n('ShaderNodeTexCoord').outputs['Generated']; s = g.n('ShaderNodeSeparateXYZ'); g.put(s.inputs[0], d); z = g.f('MAXIMUM', s.outputs[2], .03); z = g.f('ADD', z, .02); c = g.n('ShaderNodeCombineXYZ'); g.put(c.inputs[0], g.f('DIVIDE', s.outputs[0], z)); g.put(c.inputs[1], g.f('DIVIDE', s.outputs[1], z)); c.inputs[2].default_value = w['seed']; r = g.n('ShaderNodeMapping'); r.inputs['Rotation'].default_value = (0, 0, .7+w['seed']); r.inputs['Scale'].default_value = (.35, 1.5, 1); g.put(r.inputs[0], c.outputs[0])
    n = g.noise(r.outputs[0], .55, 9., .60); big = g.noise(c.outputs[0], .20, 2., .5); e, a = map(math.radians, w['sun']); S = (math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e)); mu = g.v('DOT_PRODUCT', d, S); near = g.ramp(mu, .2, 1., .55, 2.6, True)
    k = g.f('MULTIPLY', g.f('MULTIPLY', g.ramp(n, .42, .86, 0, 1, True), g.ramp(big, .38, .66)), g.f('MULTIPLY', g.ramp(s.outputs[2], .02, .16), w['high'])); P, col = sun_strength(w['sun'][0]); return g.mix(g.f('MULTIPLY', k, .55), sky, g.mix(near, (0, 0, 0), tuple(P*x*.050 for x in col)))
def scene(w, veiled=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; q, g = clean(w)
    if veiled and w['high']: b = q.node_tree.nodes['Background']; g.put(b.inputs[0], veil(g, w, b.inputs[0].links[0].from_socket))
    lamp(w); w.get('none') or (grown if w.get('set') else clouds)(w); me = bpy.data.meshes.new('sea'); me.from_pydata([(-3e3, -3e3, 0), (3e3, -3e3, 0), (3e3, 3e3, 0), (-3e3, 3e3, 0)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new('sea'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (.012, .03, .045, 1); p.inputs['Roughness'].default_value = .3; me.materials.append(m); o = bpy.data.objects.new('sea', me); o.visible_camera = False; s.collection.objects.link(o); return s
def draw(s, out, W, H, spp, border=None, part=False):
    s.render.resolution_x, s.render.resolution_y = W, H; s.render.resolution_percentage = 100; c = s.cycles; s.render.engine = 'CYCLES'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .012; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 24; c.volume_bounces = 24; c.volume_step_rate = 1.; c.volume_preview_step_rate = 1.; c.volume_max_steps = 3000; c.sample_clamp_indirect = 0
    s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '16'; s.render.image_settings.exr_codec = 'ZIP'; s.render.filepath = str(out); import farm_gpu; farm_gpu.on()
    if border: s.render.use_border = True; s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_min_y, s.render.border_max_x, s.render.border_max_y = border
    if k := os.environ.get('PART') if part else None:    # only what strip k/n of the picture sees, the rest stays black; the strips overlap as in common.render
        k, n = map(int, k.split('/')); q = 48/H; s.render.use_border = True; s.render.use_crop_to_border = False; s.render.border_min_x, s.render.border_max_x = 0., 1.; s.render.border_min_y, s.render.border_max_y = max(0., 1-(k+1)/n-q), min(1., 1-k/n+q)
    if part and os.environ.get('CROP'): X_, Y_, w_, h_ = map(int, os.environ['CROP'].split(',')); s.render.use_border = True; s.render.use_crop_to_border = False; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = max(0, (X_-16)/W), min(1, (X_+w_+16)/W), max(0, 1-(Y_+h_+16)/H), min(1, 1-(Y_-16)/H)
    t = time.time(); bpy.ops.render.render(write_still=True); print('sky %d x %d, %d samples: %.0f s' % (W, H, spp, time.time()-t), flush=True)
def steps(o, metres): o.data.materials[0].node_tree      # placeholder for Blender's automatic step: a tenth of the box; set through the rate
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]; pathlib.Path(a[2] if a[0] != 'sun' else a[1]).resolve().parent.mkdir(parents=True, exist_ok=True)
    if a[0] == 'sun':                                    # what the disc of the model gives a white card that faces it, without the sky's own share
        import numpy as np; R = {}
        for e in (3, 5, 8, 11, 13, 16, 20, 25, 30, 35, 45, 60):
            v = []
            for disc in (True, False):
                bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; clean(dict(sun=(float(e), 0.), dust=1.), disc); me = bpy.data.meshes.new('c'); me.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new('w'); m.use_nodes = True; m.node_tree.nodes.clear(); d = m.node_tree.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (1, 1, 1, 1); o_ = m.node_tree.nodes.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(d.outputs[0], o_.inputs[0]); me.materials.append(m); s.collection.objects.link(bpy.data.objects.new('c', me)); c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); o.location = (0, 0, 5); s.collection.objects.link(o); s.camera = o; f = pathlib.Path('sun_tmp.exr').resolve(); s.view_settings.view_transform = 'Raw'; draw(s, f, 32, 32, 2048); im = bpy.data.images.load(str(f)); x = np.array(im.pixels[:]).reshape(-1, 4)[:, :3].mean(0); v.append(x); bpy.data.images.remove(im)
            R[str(float(e))] = [round(float(q*math.pi/math.sin(math.radians(e))), 3) for q in v[0]-v[1]]; print(e, R[str(float(e))], v[1], flush=True)
        pathlib.Path(a[1]).write_text(json.dumps(R)); sys.exit()
    w = WEATHER[a[1]]; s = scene(w); rate = float(os.environ.get('STEP') or (w.get('step', .02) if a[0] == 'plate' else w.get('step_all', .02)))
    for m in bpy.data.materials:
        if m.name.startswith(('cloud', 'heap')): m.cycles.volume_step_rate = rate      # how finely the ray walks through the clouds: coarse steps make cotton of them; as light and mirror image coarse will do
    if a[0] == 'pano':
        W = int(a[3]); c = bpy.data.cameras.new('c'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; c.clip_end = 1e5; o = bpy.data.objects.new('c', c); o.location = (0, 0, .1); o.rotation_euler = (math.pi/2, 0, -math.pi/2); s.collection.objects.link(o); s.camera = o; draw(s, a[2], W, W//2, int(a[4]))
    else:
        C = json.loads(pathlib.Path(a[6]).read_text()); c = bpy.data.cameras.new('c'); c.sensor_fit = 'HORIZONTAL'; c.sensor_width = C['sensor']; c.lens = C['lens']; c.shift_x, c.shift_y = C['shift']; c.clip_end = 1e5; o = bpy.data.objects.new('c', c); M = Matrix(C['matrix']); M.translation = M.translation/100; o.matrix_world = M; s.collection.objects.link(o); s.camera = o; draw(s, a[2], int(a[3]), int(a[4]), int(a[5]), part=True)
