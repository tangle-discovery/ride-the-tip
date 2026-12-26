"""Close pictures inside the machine, as somebody standing there would photograph them; used by renders/pic.py inside Blender. Everything solid is the model's;
added here are light and what a machine sheds: grease, oil, dust and the marks they leave. Metres in the frame of the site."""
import bpy, json, math, pathlib, re, sys
import numpy as np
import look, common, sky; from look import G, soft, flag, Vector, Matrix
P = sys.modules['__main__'] if hasattr(sys.modules['__main__'], 'HUB') else sys.modules['pic']; HUB, SHAFT, on_shaft = P.HUB, P.SHAFT, P.on_shaft
S = bpy.context.scene
# ---------- light ----------
GLOW = ('lens', 'led')
def lamps(names, power=110., colour=(1., .86, .68)):
    """every lamp the crew has hung up shines by its own glass; returns how many are near"""
    for k in GLOW:
        if k in look._m: b = look._m[k].node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (*colour, 1); b.inputs['Emission Strength'].default_value = power; look._m[k].cycles.emission_sampling = 'FRONT_BACK'
    c = Vector(S.camera.location); L = [o for v in names.values() for o in v if o.data.materials and o.data.materials[0].name.split('.')[0] in GLOW and max(o.dimensions) > .18]
    print('lamps of the machine:', len(L), *sorted({o.name.split('.')[0] for o in L}), flush=True); return len(L)
def lamp(at, to, size=(1.2, .14), power=60., colour=(1., .90, .76)): o = soft(at, to, size, power, colour); o.data.name = 'lamp'; return o
def key(at, to, size, power, colour=(1., 1., 1.)): o = soft(at, to, size, power, colour); o.data.name = 'key'; return o
# ---------- what a machine sheds ----------
class On(G):
    """the same short hand on a finished material, in the coordinates of the site"""
    def __init__(s, m): s.m, s.t = m, m.node_tree; s.b = s.t.nodes['Principled BSDF']; g = s.n('ShaderNodeNewGeometry'); s.P = s.p = s.p0 = g.outputs['Position']; s.N = g.outputs['Normal']; s.R = 0.
    def old(s, name): i = s.b.inputs[name]; return i.links[0].from_socket if i.links else (tuple(i.default_value)[:3] if i.type == 'RGBA' else i.default_value)
    def fbm(s, scale, detail=3, rough=.6, stretch=None): return s.noise(scale, detail, rough, at=s.P, stretch=stretch)
    def spread(s, k, col, rough, metal=0.):
        """lays a film over what is there: k 0..1"""
        s.put(s.b.inputs['Base Color'], s.mix(k, s.old('Base Color'), col)); r = s.old('Roughness'); s.put(s.b.inputs['Roughness'], s.f('ADD', s.f('MULTIPLY', r, s.f('SUBTRACT', 1., k)), s.f('MULTIPLY', k, rough))); m = s.old('Metallic'); s.put(s.b.inputs['Metallic'], s.f('ADD', s.f('MULTIPLY', m, s.f('SUBTRACT', 1., k)), s.f('MULTIPLY', k, metal)))
DRY = ('lens', 'led', 'screen', 'glass', 'sea', 'grease', 'spray', 'flag')
def dirty(rings=(), zones=(), spots=(), floor=None, film=.0, wet=(), plain=False):
    """rings: (centre, axis, radius, width, run): grease that creeps out at a seal and runs down `run` metres; zones: (centre, axis, s0, s1, r0, r1): grease inside a bearing, a film on what rolls, thick below it;
    spots: (x, y, z, radius): oil on a floor; floor: height of a floor people walk on; film: thin oil mist on everything;
    wet: (x, y, z, radius): water standing on a floor; plain: cut faces as grey iron with saw marks only"""
    n = 0
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.name.split('.')[0] in DRY or m.name.startswith(('boat', 'soft', 'flag')) or 'Principled BSDF' not in m.node_tree.nodes: continue
        g = On(m); n += 1; rough = g.fbm(9., 4, .7); fine = g.fbm(55., 3, .65); streak = g.fbm(1., 3, .65, (26., 26., 1.6)); up = g.sep(g.N)[2]; k = 0.
        if plain and m.name.split('.')[0] in ('sawn', 'cut'):
            saw = g.fbm(1., 2, .6, (900., 30., 30.)); g.put(g.b.inputs['Base Color'], g.mix(g.ramp(saw, .3, .7), (.30, .30, .295), (.40, .398, .39))); g.put(g.b.inputs['Roughness'], g.ramp(saw, .3, .7, .32, .46)); g.b.inputs['Metallic'].default_value = 1.; [g.t.links.remove(l) for l in list(g.b.inputs['Metallic'].links)]; continue
        def polar(c, ax): v = g.v('SUBTRACT', g.P, tuple(c)); a = g.v('DOT_PRODUCT', v, tuple(ax)); return v, a, g.v('LENGTH', g.v('CROSS_PRODUCT', v, tuple(ax)))
        for c, ax, r, w, run in rings:
            v, a, q = polar(c, ax); d = g.f('SQRT', g.f('ADD', g.f('POWER', a, 2.), g.f('POWER', g.f('SUBTRACT', q, r), 2.))); low = g.ramp(g.f('DIVIDE', g.sep(v)[2], r), .5, -1., .45, 1.); lump = g.ramp(g.f('ADD', g.f('MULTIPLY', g.f('DIVIDE', d, w), -.55), g.f('ADD', g.f('MULTIPLY', rough, .7), g.f('MULTIPLY', low, .42))), .42, .56)
            out = g.f('SUBTRACT', q, r); down = g.f('MULTIPLY', g.f('MULTIPLY', g.ramp(out, run, 0.), g.ramp(out, -.01, .01)), g.f('MULTIPLY', g.ramp(g.f('ABSOLUTE', a), 2.5*w, w), g.ramp(g.sep(v)[2], .2*r, -.3*r))); down = g.f('MULTIPLY', down, g.ramp(streak, .50, .60)); k = g.f('MAXIMUM', k, g.f('MAXIMUM', lump, g.f('MULTIPLY', down, .85)))
        if k != 0.: g.spread(g.f('MULTIPLY', k, .9), g.mix(g.ramp(fine, .3, .7), (.020, .012, .006), (.085, .040, .011)), g.ramp(fine, .3, .7, .16, .42))
        if zones:                                    # what rolls stays bright under an even amber film; grease gathers where two surfaces come close
            inside = 0.; soft_ = g.fbm(7., 1, .5); ao = g.n('ShaderNodeAmbientOcclusion', samples=5, only_local=False); ao.inputs['Distance'].default_value = .035; near = g.ramp(g.f('ADD', ao.outputs['AO'], g.f('MULTIPLY', soft_, .10)), .74, .34)
            for c, ax, s0, s1, r0, r1 in zones: v, a, q = polar(c, ax); inside = g.f('MAXIMUM', inside, g.f('MULTIPLY', g.f('MULTIPLY', g.ramp(a, s0, s0+.02), g.ramp(a, s1, s1-.02)), g.f('MULTIPLY', g.ramp(q, r0-.03, r0), g.ramp(q, r1+.012, r1))))
            thin = g.f('MULTIPLY', inside, g.ramp(soft_, .3, .7, .45, .60)); thick = g.f('MULTIPLY', inside, g.f('MULTIPLY', near, .92)); c = g.old('Base Color'); g.put(g.b.inputs['Base Color'], g.mix(thin, c, g.mix(1., c, (.86, .66, .36), 'MULTIPLY')))
            g.spread(thick, (.35, .20, .05), .25); g.put(g.b.inputs['Coat Weight'], g.f('MAXIMUM', g.old('Coat Weight'), g.f('MAXIMUM', thin, thick))); g.b.inputs['Coat Roughness'].default_value = .08
        o = 0.
        for x, y, z, r in spots:
            v = g.v('MULTIPLY', g.v('SUBTRACT', g.P, (x, y, z)), (1., 1., 3.)); o = g.f('MAXIMUM', o, g.ramp(g.f('ADD', g.f('DIVIDE', g.v('LENGTH', v), r), g.f('MULTIPLY', rough, .9)), 1.25, .85))
        if o != 0.: g.spread(g.f('MULTIPLY', g.f('MULTIPLY', o, g.ramp(up, .6, .9)), .82), (.018, .014, .011), .12)
        if floor is not None:                        # soles carry dirt along and rub the coat dull
            at = g.f('MULTIPLY', g.ramp(up, .75, .95), g.f('MULTIPLY', g.ramp(g.sep(g.P)[2], floor-.12, floor-.08), g.ramp(g.sep(g.P)[2], floor+.12, floor+.08))); sole = g.f('MULTIPLY', g.ramp(g.fbm(2.2, 5, .72), .42, .66), g.ramp(g.fbm(24., 2, .6), .3, .6, .55, 1.)); g.spread(g.f('MULTIPLY', at, g.f('MULTIPLY', sole, .62)), (.050, .043, .036), .62)
        w = 0.
        for x, y, z, r in wet: v = g.v('MULTIPLY', g.v('SUBTRACT', g.P, (x, y, z)), (1., 1., 4.)); w = g.f('MAXIMUM', w, g.ramp(g.f('ADD', g.f('DIVIDE', g.v('LENGTH', v), r), g.f('MULTIPLY', rough, .8)), 1.32, 1.10))
        if w != 0.:
            w = g.f('MULTIPLY', w, g.ramp(up, .8, .97)); c = g.old('Base Color'); g.put(g.b.inputs['Base Color'], g.mix(w, c, g.mix(1., c, (.38, .37, .35), 'MULTIPLY'))); g.put(g.b.inputs['Roughness'], g.f('MULTIPLY', g.old('Roughness'), g.ramp(w, 0, 1, 1., .5))); g.put(g.b.inputs['Coat Weight'], g.f('MAXIMUM', g.old('Coat Weight'), w)); g.b.inputs['Coat Roughness'].default_value = min(.06, g.b.inputs['Coat Roughness'].default_value); g.t.links.new(g.N, g.b.inputs['Coat Normal'])
        if film: g.spread(g.f('MULTIPLY', g.ramp(g.fbm(1.6, 5, .7), .48, .75), film), (.060, .042, .025), .34)
    print('dirt on', n, 'materials', flush=True)
def ship():
    """a boat that works every day: soot and rain down every wall, dried salt low down, rust at edges and fittings, soles on the deck. In the coordinates of the ship, so that it moves with her"""
    n = 0
    for m in list(bpy.data.materials):
        k_ = m.name.split('.')[0]
        if not k_.startswith('ctv_') or not m.use_nodes or 'Principled BSDF' not in m.node_tree.nodes or re.search('glass|lens|lamp|light|screen|flag|chrome|foam|water', k_): continue
        g = On(m); g.P = g.n('ShaderNodeTexCoord').outputs['Object']; n += 1; up = g.sep(g.N)[2]; wall = g.ramp(g.f('ABSOLUTE', up), .75, .35); st = g.fbm(1., 5, .68, (7., 7., .45)); big = g.fbm(1.1, 5, .66); fine = g.fbm(17., 5, .74); e = g.f('MULTIPLY', g.ramp(big, .47, .62), g.ramp(fine, .52, .63))
        g.spread(g.f('MULTIPLY', g.f('MULTIPLY', wall, g.ramp(st, .46, .70)), .50), (.10, .092, .080), .6); g.spread(g.f('MULTIPLY', g.ramp(big, .42, .72), .26), (.22, .205, .18), .62)
        g.spread(g.f('MULTIPLY', g.f('MULTIPLY', wall, g.ramp(g.fbm(1., 4, .62, (11., 11., .30)), .63, .74)), .62), (.20, .075, .022), .7)
        if not re.search('rope|rubber|cable|plastic|cloth', k_): g.spread(g.f('MULTIPLY', e, .80), (.13, .046, .015), .8)
        g.spread(g.f('MULTIPLY', g.ramp(up, .7, .95), g.f('MULTIPLY', g.ramp(g.fbm(2.6, 6, .72), .44, .64), .55)), (.055, .050, .043), .5)
    print('ship weathered:', n, 'materials', flush=True)
# ---------- the scenes ----------
def shoot(name, d, res, skip=None, keep=None, room=(.020, .021, .023)):
    global S
    S = bpy.context.scene; c = P.camera(d, res); f = Vector(d.get('focus') or d['look']); look.PX = (f-c.location).length*36./d['lens']/res[0]; print('a pixel is %.2f mm' % (1000*look.PX)); look.NEAR = True; look.room(room)
    if d.get('flash'):                                   # the photographer's own lamp, held a little above and to the left of the camera
        R = c.matrix_world.to_3x3(); at = c.location+R @ Vector((-.45, .5, .1)); key(at, f, (.42, .30), d['flash'], (1., .97, .92))
    n = {}
    def ok(p): return (d.get('deep') or P.skin(p)) and p.get('group') not in d.get('without', ()) and not (skip and re.match(skip, p['name'])) and (keep is None or keep(p))
    for v in P.machine(d, res, c, ok, .8).values():
        for o in v: n.setdefault(o.name.split('.')[0], []).append(o)
    return n
def pitch_axes():
    f = json.loads((P.NOW/'closed'/'frames.json').read_text()); out = []
    for i in '123': M = np.array(f.get(f'blade_axis_{i}') or f.get(f'pitch_{i}') or np.eye(4)); out.append((tuple(M[:3, 3]-.25*M[:3, 2]), tuple(M[:3, 2])))
    return out
NOCOVER = r'^(shell_|crane|cover_|nacelle_cover)'
def bearing(name, d, res):
    n = shoot(name, d, res, NOCOVER)
    key(on_shaft(6.6, 5.6, 22), on_shaft(5.7, 1.2, 40), (3.2, .5), 520, (1, .96, .90)); key(on_shaft(4.6, 4.8, 74), on_shaft(5.8, 1.2, 45), (.5, 2.2), 230, (.84, .92, 1.)); key(on_shaft(9.4, 3.4, 5), on_shaft(6.6, 1.3, 20), (1.6, .3), 150, (1, .82, .60)); lamps(n)
    dirty(plain=True, zones=[(HUB, SHAFT, 4.42, 5.42, 1.15, 1.335), (HUB, SHAFT, 5.64, 6.60, 1.15, 1.335)])
def generator(name, d, res):
    n = shoot(name, d, res, NOCOVER)
    key(on_shaft(6.0, 7.4, 52), on_shaft(5.6, 5., 78), (2.6, .45), 330, (1, .96, .90)); key(on_shaft(8.6, 4.2, 58), on_shaft(6., 5., 78), (.4, 1.8), 130, (.84, .92, 1.)); key(on_shaft(4.4, 3.2, 52), on_shaft(5.6, 5., 80), (1.2, .25), 60, (1, .82, .60)); lamps(n); look.ground(143.6, (.035, .036, .038), 300., .45); dirty(film=.12)
def yaw(name, d, res):
    n = shoot(name, d, res); m = lamps(n)
    if m < 2: lamp((-1.2, 2.3, 144.05), (0, 0, 142.5), (1.1, .14), 70); lamp((1.3, -2.4, 144.05), (0, 0, 142.5), (1.1, .14), 70)
    lamp((-2.2, -2.1, 143.9), d['focus'], (.4, .25), 40, (1, .96, .9)); dirty(rings=[((0, 0, 144.44), (0, 0, 1.), 2.98, .05, .35)], spots=[(1.9, 1.5, 142.13, .5), (-.6, 2.4, 142.13, .35), (2.5, -.4, 142.13, .3)], floor=142.13, film=.10)
def flange(name, d, res):
    n = shoot(name, d, res)
    if lamps(n) < 2: lamp((1.9, -1.9, 107.9), (0, 0, 104), (1.2, .15), 90); lamp((-1.5, 2., 109.6), (0, 0, 104), (1.2, .15), 90)
    dirty(spots=[(.5, -.7, 104.79, .3), (-1.5, .3, 104.79, .22)], floor=104.79, film=.05)
def pumps(name, d, res):
    n = shoot(name, d, res)
    if lamps(n) < 1: [lamp((x, 3.35, 149.42), (x, 3.6, 146), (1.17, .12), 62) for x in (1.2, 3.9)]
    key((4.9, .2, 145.5), (4., 3.6, 147.4), (1.6, 1.2), 95, (.72, .86, 1.)); key((1.2, 2.6, 148.6), (3.6, 4.6, 146.6), (.6, .35), 14, (1., .93, .84)); dirty(spots=[(3.35, 4.1, 145.72, .22)], floor=145.72, film=.10, wet=[(4.2, 4.1, 145.72, .62), (3.5, 3.75, 145.72, .35), (4.2, 4.5, 145.93, .4)])
def world(frame, p, d):
    """a point given in the frame of a blade or the like, in the frame of the site"""
    m = look.pose(P.NOW/'closed', math.radians(d.get('az', 0.)), math.radians(d.get('pitch', 0.))); F = json.loads((P.NOW/'closed'/'frames.json').read_text()); return tuple(m[frame] @ Matrix(F[frame]) @ Vector(p))
def studio(d, size, power=1., floor=None):
    """a hall at night: one long soft light above and to the left, a cool edge light from behind, a weak warm one low on the right"""
    c, t = Vector(d['cam']), Vector(d['look']); z = (t-c).normalized(); x = z.cross(Vector((0, 0, 1))).normalized(); y = Vector((0, 0, 1)); R = (t-c).length
    key(t-x*size*1.1+y*size*1.0-z*size*.7, t, (size*1.1, size*.35), 60*power*size**2, (1, .965, .91)); key(t+x*size*1.2+y*size*.8+z*size*.6, t, (size*.25, size*1.2), 30*power*size**2, (.80, .90, 1.)); key(t+x*size*.9-y*size*.15-z*size*1.0, t, (size*.4, size*.3), 6*power*size**2, (1, .86, .68))
    if floor is not None: look.ground(floor, (.030, .031, .033), 300., .38)
def bladeroot(name, d, res): n = shoot(name, d, res, room=(.03, .032, .036)); studio(d, 7., 1.); look.ground(d['look'][2]-3.4, (.045, .045, .044), 300., .45); dirty(film=.05)
def bladecut(name, d, res): n = shoot(name, d, res, room=(.03, .032, .036)); studio(d, 6., 1.); look.ground(d['look'][2]-4.2, (.045, .045, .044), 300., .45)
# how far each subsystem floats away, metres: along the shaft (x, less 6 degrees), to port (y), up (z)
APART = {'blade': (-20, 0, 6.5), 'hub': (-20, 0, 2.2), 'genrotor': (-14.5, 0, 1.5), 'bearing': (-8.3, 0, .9), 'stator': (-2.2, 0, .2), 'yaw': (4.5, 0, 0), 'tower': (4.5, 0, -6.5), 'deck': (17.5, 0, -1.), 'electrical': (17.5, 0, 7.5), 'cooling': (30.5, 0, 1.5), 'cover': (15., 0, 19.5)}
def exploded(name, d, res):
    """the subsystems apart along the shaft in the order in which they go together, over a dark clean floor. Of the three blades one is shown, and the tower goes through the floor"""
    c = P.camera(d, res); look.PX = 160*36./d['lens']/res[0]; look.NEAR = False; look.room((.020, .022, .026))
    G_ = P.machine({**d, 'cam': d['cam']}, res, c, lambda p: P.skin(p) and p.get('group') != 'transition', least=.8)
    for g, L in G_.items():
        v = Vector(APART.get(g, (0, 0, 0)))
        for o in L:
            if g == 'blade' and o['fr'][-1] in '23' or g == 'tower' and o.matrix_world.translation.z+max(o.dimensions)/2 < 128 and max(o.dimensions) < 20: bpy.data.objects.remove(o); continue
            o.matrix_world = Matrix.Translation(v) @ o.matrix_world
    look.ground(131.5, (.026, .028, .031), 900.); soft((-6, 14, 212), (0, 0, 150), (70, 10), 34000, (1, .97, .92)); soft((-88, 10, 168), (-14, 0, 150), (9, 40), 26000, (1, .92, .82)); soft((66, 44, 160), (8, 0, 150), (7, 34), 12000, (.74, .86, 1)); soft((10, -56, 172), (0, 0, 152), (96, 7), 22000, (.78, .89, 1))
