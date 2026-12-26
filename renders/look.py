"""What the pictures' surfaces, light and lens are. Used by renders/pic.py inside Blender; renders/common.py gives the sea.
Every length in a material is in metres on the part itself: orange peel 3 mm, saw marks 1 mm, tape 18 mm wide. Nothing here adds a part.
Each object carries four numbers for its materials: ctr and axv (the centre and direction it was turned or stacked about, found from its shape),
edge (how far its corners are rounded, metres) and paint (the builder's own colour, if there is one).
In a mesh file `cut` marks each triangle: 0 the part's own skin, 1 a section face (painted dull red), 2 a machined face left bare on a casting."""
import bpy, json, math, os, pathlib, re, sys
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import common
NEAR = os.environ.get('NEAR', '1') == '1'                # rounded corners and dirt in the corners cost rays: only where the camera is close
CACHE = pathlib.Path(os.environ.get('SHOTS_DIR', 'pic/shots')).resolve()/'cache'
PX = .002                                                # metres one pixel covers where the camera looks: marks finer than about three pixels are left out, they would only shimmer
# ---------- a short hand for shader nodes ----------
class G:
    def __init__(s, name):
        s.cheap = None; s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']; s.p0 = s.n('ShaderNodeTexCoord').outputs['Object']; s.R = s.n('ShaderNodeObjectInfo').outputs['Random']
        s.p = s.v('ADD', s.p0, s.comb(s.f('MULTIPLY', s.R, 37.), s.f('MULTIPLY', s.R, 91.), s.f('MULTIPLY', s.R, 13.)))   # copies of a part do not wear alike
    def n(s, kind, **kw):
        n = s.t.nodes.new(kind)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def put(s, sock, v):
        if hasattr(v, 'node'): s.t.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and sock.type == 'RGBA': sock.default_value = (*v[:3], 1)
        else: sock.default_value = v
    def f(s, op, a, b=0., c=0.):
        n = s.n('ShaderNodeMath', operation=op); [s.put(n.inputs[i], x) for i, x in enumerate((a, b, c))]; return n.outputs[0]
    def v(s, op, a, b=(0, 0, 0)):
        n = s.n('ShaderNodeVectorMath', operation=op); s.put(n.inputs[0], a)
        if op == 'SCALE': s.put(n.inputs['Scale'], b)
        elif op not in ('NORMALIZE', 'LENGTH'): s.put(n.inputs[1], b)
        return n.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH') else n.outputs[0]
    def comb(s, x, y, z): n = s.n('ShaderNodeCombineXYZ'); [s.put(n.inputs[i], q) for i, q in enumerate((x, y, z))]; return n.outputs[0]
    def sep(s, a): n = s.n('ShaderNodeSeparateXYZ'); s.put(n.inputs[0], a); return n.outputs
    def noise(s, scale, detail=2., rough=.55, at=None, stretch=None):
        n = s.n('ShaderNodeTexNoise')
        if at is None:                                   # what is finer than three pixels would only be grain: its mean instead
            at = s.p
            if scale > .33/PX: v = s.n('ShaderNodeValue'); v.outputs[0].default_value = .5; return v.outputs[0]
            detail = min(detail, max(0., math.log2(.33/PX/scale)))
        if stretch: at = s.v('MULTIPLY', at, stretch)
        s.put(n.inputs['Vector'], at); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; return n.outputs[0]
    def ramp(s, x, a, b, lo=0., hi=1.):
        n = s.n('ShaderNodeMapRange', clamp=True); [s.put(n.inputs[i], q) for i, q in enumerate((x, a, b, lo, hi))]; return n.outputs[0]
    def mix(s, f, a, b, how='MIX'):
        n = s.n('ShaderNodeMix', data_type='RGBA', blend_type=how); q = [i for i in n.inputs if i.type == 'RGBA']; s.put(n.inputs[0], f); s.put(q[0], a); s.put(q[1], b); return [o for o in n.outputs if o.type == 'RGBA'][0]
    def attr(s, name, out='Vector'): a = s.n('ShaderNodeAttribute', attribute_type='OBJECT', attribute_name=name); return a.outputs[out]
    def bump(s, h, dist, strength=1., normal=None):
        n = s.n('ShaderNodeBump'); s.put(n.inputs['Height'], h); n.inputs['Distance'].default_value = dist; n.inputs['Strength'].default_value = strength
        if normal is not None: s.t.links.new(normal, n.inputs['Normal'])
        return n.outputs[0]
    def set(s, **kw): [s.put(s.b.inputs[k.replace('_', ' ')], v) for k, v in kw.items()]; return s
    # --- the same few things on every surface ---
    def round(s):
        """rounded corners: the normal, and how near a corner is (0 on a face, 1 on the edge)"""
        if not NEAR: return None, None
        w = s.n('ShaderNodeBevel', samples=4); s.put(w.inputs['Radius'], s.attr('edge', 'Fac')); g = s.n('ShaderNodeNewGeometry'); return w.outputs[0], s.ramp(s.v('DOT_PRODUCT', w.outputs[0], g.outputs['Normal']), .998, .85)
    def lathe(s):
        """radius and distance along the axis the part was turned about, and the direction of the tool"""
        q = s.v('SUBTRACT', s.p0, s.attr('ctr')); x = s.attr('axv'); c = s.v('CROSS_PRODUCT', x, q); vt = s.n('ShaderNodeVectorTransform', vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD'); s.put(vt.inputs[0], c); return s.v('LENGTH', c), s.v('DOT_PRODUCT', x, q), s.v('NORMALIZE', vt.outputs[0])
    def beads(s, how, pitch=.0055):
        """the ripple of a weld: half-moons one behind the other in the direction the arc went, a little uneven"""
        q = s.v('SUBTRACT', s.p0, s.attr('ctr')); x = s.attr('axv')
        if how == 'line': u = s.v('DOT_PRODUCT', x, q)
        else: e1 = s.v('NORMALIZE', s.v('CROSS_PRODUCT', x, (.36, .48, .8))); e2 = s.v('CROSS_PRODUCT', x, e1); u = s.f('MULTIPLY', s.f('ARCTAN2', s.v('DOT_PRODUCT', q, e1), s.v('DOT_PRODUCT', q, e2)), s.v('LENGTH', s.v('CROSS_PRODUCT', x, q)))
        t = s.f('FRACT', s.f('DIVIDE', s.f('ADD', u, s.f('MULTIPLY', s.noise(60., 2), .006)), pitch)); return s.f('POWER', t, 1.6)
    def dust(s, col, rough, amount=.35, tone=(.30, .28, .25)):
        """settles on what faces up, thinner where it was wiped"""
        z = s.sep(s.n('ShaderNodeNewGeometry').outputs['Normal'])[2]; d = s.f('MULTIPLY', s.ramp(z, .55, .98, 0, amount), s.ramp(s.noise(2.3, 3), .35, .65)); return s.mix(d, col, tone), s.f('ADD', rough, s.f('MULTIPLY', d, .45))
    def corners(s, col, amount=.6, dist=.05, tone=(.035, .028, .02)):
        """oily dirt where two faces of the same part meet inwards"""
        if not NEAR or os.environ.get('AO', '1') != '1': return col
        a = s.n('ShaderNodeAmbientOcclusion', samples=3, only_local=False); a.inputs['Distance'].default_value = dist; return s.mix(s.f('MULTIPLY', s.ramp(a.outputs['AO'], .75, .2, 0, amount), s.ramp(s.noise(30, 2), .25, .6, .35, 1)), col, tone)
    def around(s, P):
        """a wall round an upright axis rolled out flat: metres along the wall, metres up"""
        q = s.sep(P); return s.f('MULTIPLY', s.f('ARCTAN2', q[1], q[0]), 5.), q[2]
    def runs(s, u, z, cell=(2.6, 2.4), few=.80, longest=2.0, wide=.022, seed=0.):
        """rust that begins at a scratch or a weld and is washed down: few, none like the other, dark at the head, thin and pale at the end. 0..1"""
        at = s.comb(s.f('ADD', s.f('DIVIDE', u, cell[0]), seed), s.f('DIVIDE', z, cell[1]), 0.); n = s.n('ShaderNodeTexVoronoi', voronoi_dimensions='2D', feature='F1'); s.put(n.inputs['Vector'], at); n.inputs['Scale'].default_value = 1.; n.inputs['Randomness'].default_value = .9
        c = s.sep(n.outputs['Color']); d = s.v('SUBTRACT', at, n.outputs['Position']); d = s.sep(d); down = s.f('MULTIPLY', d[1], -cell[1]); L = s.f('ADD', .06, s.f('MULTIPLY', s.f('POWER', c[1], 2.6), longest)); t = s.f('DIVIDE', down, L)
        way = s.noise(1.3, 3, .6, at=s.comb(s.f('MULTIPLY', c[2], 40.), z, seed)); du = s.f('SUBTRACT', s.f('MULTIPLY', d[0], cell[0]), s.f('MULTIPLY', s.f('SUBTRACT', way, .5), s.f('MULTIPLY', t, .10)))      # it does not run quite straight
        w = s.f('MULTIPLY', wide, s.f('MULTIPLY', s.f('ADD', .35, s.f('MULTIPLY', c[2], 1.3)), s.f('ADD', .5, s.f('MULTIPLY', t, .9)))); w = s.f('MAXIMUM', w, .7*PX); fine = s.noise(1., 4, .7, at=s.comb(s.f('MULTIPLY', u, 70.), s.f('MULTIPLY', z, 2.2), seed))
        side = s.ramp(s.f('ADD', s.f('DIVIDE', s.f('ABSOLUTE', du), w), s.f('MULTIPLY', s.f('SUBTRACT', fine, .5), 1.6)), 1.5, .1); fall = s.f('POWER', s.ramp(t, 1., 0.), 1.4); on = s.f('GREATER_THAN', c[0], few); head = s.ramp(down, -.012, .012)
        return s.f('MULTIPLY', s.f('MULTIPLY', side, fall), s.f('MULTIPLY', on, head))
    def feet(s, P, z0, every=15., longest=3.2, wide=.085):
        """rust washed down from feet that stand `every` degrees round the wall at the height z0, as the struts of the platform do; each its own length, some none. 0..1"""
        q = s.sep(P); a = s.f('DIVIDE', s.f('SUBTRACT', s.f('ARCTAN2', q[1], q[0]), FOOT), math.radians(every)); k = s.f('ROUND', a); n = s.n('ShaderNodeTexWhiteNoise', noise_dimensions='1D'); s.put(n.inputs['W'], s.f('ADD', k, 41.3)); c = s.sep(n.outputs['Color'])
        L = s.f('ADD', .25, s.f('MULTIPLY', s.f('POWER', c[0], 2.2), longest)); t = s.f('DIVIDE', s.f('SUBTRACT', z0, q[2]), L); u = s.f('MULTIPLY', s.f('SUBTRACT', a, k), 5*math.radians(every)); way = s.noise(1., 3, .6, at=s.comb(s.f('MULTIPLY', k, 7.7), q[2], 1.)); fine = s.noise(1., 4, .7, at=s.comb(s.f('MULTIPLY', u, 26.), s.f('MULTIPLY', q[2], .8), k))
        w = s.f('MAXIMUM', s.f('MULTIPLY', wide, s.f('ADD', .5, c[1])), .8*PX); d = s.f('ABSOLUTE', s.f('SUBTRACT', u, s.f('ADD', s.f('MULTIPLY', s.f('SUBTRACT', c[2], .5), .20), s.f('MULTIPLY', s.f('SUBTRACT', way, .5), .10)))); side = s.ramp(s.f('ADD', s.f('DIVIDE', d, w), s.f('MULTIPLY', s.f('SUBTRACT', fine, .5), 1.8)), 1.6, .1)
        return s.f('MULTIPLY', s.f('MULTIPLY', side, s.f('POWER', s.ramp(t, 1., 0.), 1.2)), s.ramp(t, -.02, .02))
    def end(s, col, rough, normal=None, tangent=None):
        s.put(s.b.inputs['Base Color'], col); s.put(s.b.inputs['Roughness'], rough)
        if normal is not None: s.t.links.new(normal, s.b.inputs['Normal'])
        if tangent is not None: s.t.links.new(tangent, s.b.inputs['Tangent'])
        if s.cheap:                                      # what light meets on its second and later bounces needs neither scratches nor rounded corners: colour, gloss, done. Halves the time
            q = s.n('ShaderNodeBsdfPrincipled'); s.put(q.inputs['Base Color'], s.cheap[0]); s.put(q.inputs['Roughness'], s.cheap[1]); s.put(q.inputs['Metallic'], s.cheap[2]); m = s.n('ShaderNodeMixShader'); s.put(m.inputs[0], s.n('ShaderNodeLightPath').outputs['Is Camera Ray']); s.t.links.new(q.outputs[0], m.inputs[1]); s.t.links.new(s.b.outputs[0], m.inputs[2]); s.t.links.new(m.outputs[0], next(n for n in s.t.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
        return s.m
# ---------- surfaces ----------
def paint(name, c, rough=.3, peel=.35, cast=0., chips=.5, under=(.33, .32, .31), coat=.22, dust=.3, grain=0., own=True, streaks=0., sea=False, greasy=False, wavy=0., weld=None):
    g = G(name); a = g.attr('paint'); c = g.mix(g.attr('paint', 'Alpha'), c, a) if own else c; g.cheap = (c, rough, 0.); N, e = g.round(); big = g.noise(1.7, 3)
    c = g.mix(.9, c, g.mix(g.ramp(big, .3, .7), (.955, .952, .945) if streaks else (.86, .855, .84), (1.015, 1.015, 1.015) if streaks else (1.05, 1.05, 1.05)), 'MULTIPLY'); c = g.mix(1., c, g.comb(*[g.ramp(g.R, 0, 1, .93, 1.05)]*3), 'MULTIPLY')
    if streaks:                                          # rain leaves lines down an outside wall
        q = g.sep(g.n('ShaderNodeNewGeometry').outputs['Position']); k = g.noise(1., 4, .65, at=g.comb(g.f('MULTIPLY', q[0], min(5., .12/PX)), g.f('MULTIPLY', q[1], min(5., .12/PX)), g.f('MULTIPLY', q[2], .10))); c = g.mix(g.ramp(k, .50, .78, 0, streaks), c, (.30, .27, .22))
        if sea or greasy: ang = g.v('MULTIPLY', g.n('ShaderNodeNewGeometry').outputs['Position'], (1., 1., .06)); st = g.noise(2.6, 4, .7, at=ang)
        if greasy: c = g.mix(g.f('MULTIPLY', g.ramp(q[2], 136., 144.2, 0, .8), g.ramp(st, .48, .66)), c, (.055, .040, .022))      # what drips from the yaw ring
        if sea or greasy:                                # a few long runs, more short ones, brown at the head and ochre at the end
            u, zz = g.around(g.n('ShaderNodeNewGeometry').outputs['Position']); k1 = g.runs(u, zz, few=.86 if sea else .95); k2 = g.runs(u, zz, (.9, .8), .88 if sea else .97, .35, .010, 7.3); k = g.f('MAXIMUM', k1, g.f('MULTIPLY', k2, .8))
            if WEAR and sea:                                 # seen from near: rust below the feet of the struts, and dried salt, a pale bloom that rain has drawn into streaks, thickest where the spray reaches
                P_ = g.n('ShaderNodeNewGeometry').outputs['Position']; k = g.f('MAXIMUM', k, g.f('MULTIPLY', g.feet(P_, 12.4), WEAR)); sl = g.noise(1., 5, .68, at=g.comb(g.f('MULTIPLY', u, 3.4), g.f('MULTIPLY', zz, .28), 9.)); c = g.mix(g.f('MULTIPLY', g.f('MULTIPLY', g.ramp(sl, .46, .72), g.f('MULTIPLY', g.ramp(zz, 2.5, 4.5), g.ramp(zz, 13., 5.))), .42*WEAR), c, (.62, .58, .48))
            c = g.mix(g.f('MULTIPLY', k, .80), c, g.mix(k, (.36, .17, .045), (.13, .040, .012)))
    c = g.corners(c, .65); r = g.ramp(g.noise(6., 3), .3, .7, rough*.8, rough*1.3); c, r = g.dust(c, r, dust); met = 0.
    h = g.f('MULTIPLY', g.noise(330., 1), peel*.00035) if PX < .006 else 0.      # relief finer than a pixel only makes specks
    if grain and PX < .002: h = g.f('ADD', h, g.f('MULTIPLY', g.noise(1100., 1), grain*.00025))
    if cast and PX < .03: h = g.f('ADD', h, g.f('ADD', g.f('MULTIPLY', g.noise(75., 3, .6), cast*.0016), g.f('MULTIPLY', g.noise(9., 1), cast*.004)))
    if wavy: h = g.f('ADD', h, g.f('ADD', g.f('MULTIPLY', g.noise(.55, 2, .5), wavy*.006), g.f('MULTIPLY', g.noise(2.1, 1), wavy*.0006)))      # rolled plate and moulded skin are never quite flat: seen only in what they mirror
    if weld and PX < .004: h = g.f('ADD', h, g.f('MULTIPLY', g.beads(weld), .0007))
    if chips and e is not None:
        k = g.ramp(g.f('ADD', g.f('MULTIPLY', e, .42*chips+.12), g.noise(110., 3, .7)), .86, .90); c = g.mix(k, c, under); met = g.f('MULTIPLY', k, .85); r = g.f('ADD', r, g.f('MULTIPLY', k, .12)); h = g.f('SUBTRACT', h, g.f('MULTIPLY', k, .0003))
    if sea:                                              # black slime, green-brown weed under it: closed and wet low down, patchy higher up, a mere stain at the end; nowhere an edge
        P = g.n('ShaderNodeNewGeometry').outputs['Position']; u, z = g.around(P); dv = g.n('ShaderNodeCameraData').outputs['View Distance']; z = g.f('ADD', z, g.f('MULTIPLY', g.f('MULTIPLY', dv, dv), 1/(2*common.EARTH)));      # the neighbours stand sunk behind the round earth: their water line sinks with them
        w0 = g.noise(.30, 2, .5, at=P); w1 = g.noise(1.7, 6, .68, at=P); w2 = g.noise(14., 5, .72, at=P); w3 = g.noise(1., 4, .65, at=g.comb(g.f('MULTIPLY', u, 7.), g.f('MULTIPLY', z, .55), 3.))
        up = g.f('ADD', z, g.f('MULTIPLY', g.f('SUBTRACT', w0, .5), -1.8)); w4 = g.noise(.62, 7, .60, at=P); patch = g.f('ADD', g.f('ADD', g.f('MULTIPLY', w4, .42), g.f('MULTIPLY', w1, .22)), g.f('ADD', g.f('MULTIPLY', w2, .06), g.f('MULTIPLY', w3, .30)))
        slime = g.ramp(g.f('SUBTRACT', patch, g.ramp(up, 1.3, 4.0, .18, .74)), -.05, .13); slime = g.f('MULTIPLY', slime, g.ramp(up, 1.6, 3.9, .97, .30)); weed = g.ramp(g.f('SUBTRACT', patch, g.ramp(up, .3, 2.0, .22, .70)), -.02, .06)
        sc = g.mix(g.ramp(w2, .36, .64), (.010, .013, .008), (.040, .042, .022)); wc = g.mix(g.ramp(w2, .38, .62), (.020, .026, .008), (.085, .082, .024)); wc = g.mix(g.f('MULTIPLY', g.f('MULTIPLY', g.ramp(g.noise(9., 5, .7, at=P), .54, .66), g.ramp(w4, .50, .60)), .6), wc, (.21, .20, .16)); c = g.mix(slime, c, sc); c = g.mix(weed, c, wc); wet = g.ramp(g.f('ADD', z, g.f('ADD', g.f('MULTIPLY', g.f('SUBTRACT', w1, .5), .8), g.f('MULTIPLY', g.f('SUBTRACT', w3, .5), 1.5))), 2.0, 1.6); c = g.mix(g.f('MULTIPLY', wet, .85), c, g.mix(1., c, (.35, .37, .36), 'MULTIPLY'))
        k = g.f('MAXIMUM', g.f('MULTIPLY', slime, .8), weed); r = g.f('ADD', g.f('MULTIPLY', r, g.f('SUBTRACT', 1., k)), g.f('MULTIPLY', k, g.ramp(wet, 0., 1., .72, .16))); coat = g.f('MULTIPLY', g.f('SUBTRACT', 1., k), coat)
        if PX < .05: h = g.f('ADD', h, g.f('MULTIPLY', g.f('MULTIPLY', w2, weed), .04))
    g.set(Metallic=met, Coat_Weight=coat, Coat_Roughness=.16); n = g.bump(h, 1., 1., N) if hasattr(h, 'node') else N
    if n is not None and (hasattr(coat, 'node') or coat): g.t.links.new(n, g.b.inputs['Coat Normal'])
    return g.end(c, r, n)
def worn(name, below, c=(.018, .019, .021)):
    """painted letters and strokes: bleached by the sun, chalky, rubbed and flaked so that the coat below shows"""
    g = G(name); g.cheap = (c, .5, 0.); P = g.n('ShaderNodeNewGeometry').outputs['Position']; u, z = g.around(P); big = g.noise(1.4, 4, .65, at=P); fine = g.noise(26., 5, .74, at=P); rub = g.noise(1., 5, .72, at=g.comb(g.f('MULTIPLY', u, 30.), g.f('MULTIPLY', z, 1.6), 5.))
    c = g.mix(g.ramp(big, .3, .7), c, (.075, .077, .078)); c = g.mix(g.f('MULTIPLY', g.ramp(rub, .50, .72), .45), c, below); k = g.ramp(g.f('ADD', g.f('MULTIPLY', fine, .55), g.f('MULTIPLY', big, .45)), .565, .60); c = g.mix(g.f('MULTIPLY', k, .92), c, below); g.set(Coat_Weight=.05); return g.end(c, g.ramp(big, .3, .7, .42, .66))
def metal(name, c, rough=.22, how='turned', aniso=.65, marks=1., stain=.2, tint=(.30, .24, .17), dust=.15, speck=0., oil=.25):
    """how: turned (rings about the axis), ground (finer rings), drawn (lines along the axis), raw (no direction)"""
    g = G(name); g.cheap = (c, rough, 1.); N, e = g.round(); T = None; rr = g.ramp(g.R, 0, 1, .85, 1.18)
    if how in ('turned', 'ground'):
        r, a, T = g.lathe(); s = {'turned': 1., 'ground': 2.4}[how]; q = g.comb(r, a, g.f('MULTIPLY', g.R, 9.)); wide = g.noise(min(38*s, .25/PX), 3, .7, at=q); fine = g.noise(min(430*s, .4/PX), 2, .6, at=q); ro = g.f('MULTIPLY', g.ramp(g.f('ADD', g.f('MULTIPLY', wide, .6), g.f('MULTIPLY', fine, .4)), .3, .7, rough*.65, rough*1.5), rr); h = g.f('MULTIPLY', fine, .00008*marks/s)
    elif how == 'drawn':
        r, a, T0 = g.lathe(); vt = g.n('ShaderNodeVectorTransform', vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD'); g.put(vt.inputs[0], g.attr('axv')); T = vt.outputs[0]; q = g.v('ADD', g.v('MULTIPLY', g.p0, (1., 1., 1.)), g.v('SCALE', g.attr('axv'), g.f('MULTIPLY', a, -.985))); fine = g.noise(min(500., .4/PX), 2, .6, at=q); ro = g.f('MULTIPLY', g.ramp(fine, .3, .7, rough*.7, rough*1.4), rr); h = g.f('MULTIPLY', fine, .00006*marks)
    else: fine = g.noise(260., 3, .65); ro = g.f('MULTIPLY', g.ramp(fine, .3, .7, rough*.75, rough*1.3), rr); h = g.f('MULTIPLY', fine, .00010*marks)
    # hairline scratches in two directions
    if NEAR and PX < .006:
        s1 = g.noise(1., 1, at=g.v('MULTIPLY', g.p, (900., 14., 60.))); s2 = g.noise(1., 1, at=g.v('MULTIPLY', g.p, (25., 60., 1100.))); sc = g.ramp(g.f('MAXIMUM', s1, s2), .72, .82); ro = g.f('ADD', ro, g.f('MULTIPLY', sc, .18)); h = g.f('SUBTRACT', h, g.f('MULTIPLY', sc, .00003))
    st = g.ramp(g.noise(3.1, 4, .65), .48, .74); c = g.mix(1., c, g.comb(*[g.ramp(g.R, 0, 1, .86, 1.06)]*3), 'MULTIPLY'); c = g.mix(g.f('MULTIPLY', st, stain), c, tint); ro = g.f('ADD', ro, g.f('MULTIPLY', st, stain*.35))
    if speck: c = g.mix(g.ramp(g.noise(700., 2, .7), .52, .70, 0, speck), c, (.10, .10, .10))
    if e is not None: c = g.mix(g.f('MULTIPLY', e, .35), c, (.85, .85, .84))
    c = g.corners(c, .75, .04); c, ro = g.dust(c, ro, dust); g.set(Metallic=1., Anisotropic=aniso if T is not None else 0.)
    if oil: g.set(Coat_Weight=g.ramp(g.noise(4.3, 2), .50, .66, 0, oil), Coat_Roughness=.06, Coat_Tint=(1., .93, .78))
    return g.end(c, ro, g.bump(h, 1., 1., N), T)
def galvanised(name, c=(.37, .385, .395), rough=.38):
    g = G(name); g.cheap = (c, rough, .85); N, e = g.round(); v = g.n('ShaderNodeTexVoronoi', feature='F1'); g.put(v.inputs['Vector'], g.v('ADD', g.p, g.v('SCALE', g.comb(g.noise(120., 1), g.noise(131., 1), g.noise(117., 1)), .006))); v.inputs['Scale'].default_value = 85.; k = g.sep(v.outputs['Color'])[0]
    c = g.mix(1., c, g.comb(*[g.ramp(k, 0, 1, .88, 1.06)]*3), 'MULTIPLY'); c = g.mix(g.ramp(g.noise(2.5, 4, .7), .5, .75, 0, .55), c, (.42, .42, .41)); r = g.ramp(k, 0, 1, rough*.95, rough*1.3); c = g.corners(c, .6); c, r = g.dust(c, r, .2); g.set(Metallic=.85); return g.end(c, r, g.bump(g.f('MULTIPLY', g.noise(160., 2), .0002), 1., 1., N))
def plain(name, c, rough, metal=0., bump=(300., .0002), coat=0., sheen=0., own=False, dust=.35, spread=.12, corner=.4):
    g = G(name); N, e = g.round(); c = g.mix(g.attr('paint', 'Alpha'), c, g.attr('paint')) if own else c; g.cheap = (c, rough, metal); c = g.mix(1., c, g.comb(*[g.ramp(g.noise(5., 3), .3, .7, 1-spread, 1+spread)]*3), 'MULTIPLY'); c = g.corners(c, corner); c, r = g.dust(c, g.ramp(g.noise(9., 3), .3, .7, rough*.8, rough*1.25), dust); g.set(Metallic=metal, Coat_Weight=coat, Coat_Roughness=.1, Sheen_Weight=sheen, Sheen_Roughness=.4); return g.end(c, r, g.bump(g.f('MULTIPLY', g.noise(bump[0], 2), bump[1]), 1., 1., N))
def braid(name, c=(.020, .020, .021), rough=.46, pitch=.0035, met=0.):
    """woven cover of a hose: threads crossing at a slant, whatever way the hose runs"""
    g = G(name); g.cheap = (c, rough, met); N, e = g.round(); q = g.sep(g.v('SCALE', g.p0, 2*math.pi/pitch/1.7)); sn = lambda a: g.f('SINE', a); w1 = sn(g.f('ADD', g.f('ADD', q[0], q[1]), q[2])); w2 = sn(g.f('ADD', g.f('SUBTRACT', q[0], q[1]), g.f('MULTIPLY', q[2], .8))); h = g.f('MAXIMUM', g.f('MULTIPLY', w1, sn(g.f('MULTIPLY', g.f('SUBTRACT', q[0], q[2]), .25))), w2)
    c = g.mix(g.ramp(h, -.6, .9), tuple(x*.35 for x in c), tuple(x*1.7 for x in c)); c, r = g.dust(c, rough, .45); g.set(Sheen_Weight=0. if met else .15, Metallic=met); return g.end(c, r, g.bump(g.f('MULTIPLY', h, .0005), 1., 1., N))
def taped(name, c=(.23, .055, .018), rough=.33, width=.019, coat=.8):
    """half-lapped tape under resin: the overlap runs at a slant round the coil"""
    width = max(width, 4*PX); g = G(name); g.cheap = (c, rough, 0.); N, e = g.round(); r, a, T = g.lathe(); q = g.sep(g.p0); s = g.f('FRACT', g.f('DIVIDE', g.f('ADD', a, g.f('MULTIPLY', g.f('ADD', g.f('ADD', q[0], q[1]), q[2]), .22)), width)); lap = g.ramp(s, 0., .10)
    k = g.ramp(g.noise(14., 3, .7), .35, .7); c = g.mix(k, tuple(x*.55 for x in c), tuple(x*1.35 for x in c)); c = g.mix(1., c, g.comb(*[g.ramp(s, 0, 1, .62, 1.1)]*3), 'MULTIPLY'); c = g.mix(1., c, g.comb(*[g.ramp(g.R, 0, 1, .8, 1.15)]*3), 'MULTIPLY'); c = g.corners(c, .6, .03); c, ro = g.dust(c, rough, .2)
    h = g.f('ADD', g.f('MULTIPLY', g.f('MULTIPLY', s, lap), .0005), g.f('MULTIPLY', g.noise(420., 2), .00012)); g.set(Coat_Weight=coat, Coat_Roughness=.13, Coat_Tint=(1, .86, .62)); return g.end(c, ro, g.bump(h, 1., 1., N))
def laminated(name, c=(.085, .092, .105), rough=.40):
    """sheets half a millimetre thick seen edge-on: a few stand proud, some have a burr or a trace of varnish"""
    g = G(name); g.cheap = (c, rough, .8); N, e = g.round(); r, a, T = g.lathe(); q = g.comb(a, g.f('MULTIPLY', g.R, 7.), 0.); w = g.noise(min(2000., .5/PX), 0, at=q); w2 = g.noise(min(230., .2/PX), 2, .7, at=q); m = g.f('ADD', g.f('MULTIPLY', w, .55), g.f('MULTIPLY', w2, .45)); c = g.mix(g.ramp(m, .32, .68), tuple(x*.35 for x in c), tuple(x*1.9 for x in c)); c = g.mix(g.ramp(g.noise(7., 3), .5, .72, 0, .5), c, (.09, .035, .02)); c = g.corners(c, .6); g.set(Metallic=.8, Coat_Weight=.25, Coat_Roughness=.2); return g.end(c, g.ramp(m, .3, .7, rough*.7, rough*1.35), g.bump(g.f('MULTIPLY', m, .0003), 1., 1., N))
def layered(name, a, b, rough=.35, ply=.0009, metal=0., weave=0.):
    """a sawn edge of a laminate: plies as thin wandering lines"""
    g = G(name); g.cheap = (tuple((p+q)/2 for p, q in zip(a, b)), rough, metal); N, e = g.round(); r, x, T = g.lathe(); w = g.noise(1., 3, .6, at=g.comb(g.f('MULTIPLY', x, 1/ply), g.f('MULTIPLY', g.noise(4., 2), 3.), 0.)); w2 = g.noise(300., 2, .6); c = g.mix(g.ramp(w, .3, .7), a, b); c = g.mix(g.ramp(w2, .55, .75, 0, .35), c, tuple(q*1.5 for q in b)); c, ro = g.dust(c, g.ramp(w2, .3, .7, rough*.7, rough*1.4), .2); g.set(Metallic=metal); return g.end(c, ro, g.bump(g.f('ADD', g.f('MULTIPLY', w, .0002), g.f('MULTIPLY', w2, .0001)), 1., 1., N))
def section(name, c=(.235, .020, .013), rough=.46):
    """the painted cut face: brushed on by hand over saw marks, the edge left bare"""
    g = G(name); g.cheap = (c, rough, 0.); N, e = g.round(); q = g.p0; saw = g.noise(1., 2, .7, at=g.v('ADD', g.v('MULTIPLY', q, (700., 16., 700.)), (0, 0, 0))); br = g.noise(1., 3, .6, at=g.v('MULTIPLY', q, (9., 70., 9.))); c = g.mix(g.ramp(br, .3, .72), tuple(x*.68 for x in c), tuple(min(1, x*1.3) for x in c)); c = g.mix(g.ramp(g.noise(3., 2), .55, .75, 0, .3), c, (.17, .03, .02)); r = g.ramp(br, .3, .7, rough*.8, rough*1.2); met = 0.
    if e is not None: k = g.ramp(g.f('ADD', g.f('MULTIPLY', e, .8), g.f('MULTIPLY', g.noise(60., 3, .7), .5)), .55, .70); c = g.mix(k, c, (.62, .61, .60)); met = g.f('MULTIPLY', k, .95); r = g.f('SUBTRACT', r, g.f('MULTIPLY', k, .16))
    g.set(Metallic=met); return g.end(c, r, g.bump(g.f('ADD', g.f('MULTIPLY', saw, .00022), g.f('MULTIPLY', br, .00012)), 1., 1., N))
def grease(name, c=(.17, .085, .018)):
    g = G(name); w = g.noise(45., 3, .6); c = g.mix(g.ramp(w, .3, .7), tuple(x*.35 for x in c), tuple(x*1.6 for x in c)); g.set(Coat_Weight=1., Coat_Roughness=.05, Subsurface_Weight=.15, Subsurface_Radius=(.01, .006, .002), Subsurface_Scale=.5); return g.end(c, .28, g.bump(g.f('MULTIPLY', w, .004), 1., 1.))
def gelcoat(name, c=(.54, .57, .53), bands=False, streaks=.05):
    g = G(name); a = g.attr('paint'); c = g.mix(g.attr('paint', 'Alpha'), c, a); g.cheap = (c, .27, 0.); N, e = g.round(); q = g.sep(g.p0)
    lp = g.noise(1., 3, .6, at=g.v('MULTIPLY', g.p0, (1.6, 1.6, .035))); c = g.mix(g.ramp(lp, .45, .8, 0, streaks*2), c, (.49, .48, .44)); soil = 0.; dull = None
    if bands:                                            # years at sea: rain has worn the leading edge dull towards the tip, grease and rust-brown water from the root bolts has run outward, the outer half is a shade greyer
        edge = g.f('ADD', g.f('MULTIPLY', q[2], g.f('ADD', g.f('MULTIPLY', q[2], -8.526e-5), 2.506e-2)), -2.424); le = g.f('MULTIPLY', g.ramp(g.f('SUBTRACT', q[1], edge), .24, .05),      # the leading edge by its place, fitted to the drawn shell from 35 m out to within 5 cm: a direction would be lost when a film welds the parts
                          g.f('MULTIPLY', g.ramp(q[2], 35., 108.), g.ramp(g.noise(1.4, 5, .7), .32, .62, .35, 1.))); c = g.mix(g.f('MULTIPLY', le, .75), c, (.33, .32, .30))
        rs = g.noise(1., 4, .62, at=g.v('MULTIPLY', g.p0, (3.2, 3.2, .10))); c = g.mix(g.f('MULTIPLY', g.ramp(rs, .50, .74), g.ramp(q[2], 17., 1., 0., .42)), c, (.27, .22, .16)); c = g.mix(g.ramp(q[2], 8., 95., 0., .16), c, (.55, .55, .53)); soil = g.f('MULTIPLY', le, .25)
        # two red bands near the tip, as pilots ask for: paint, not a part. z runs along the blade. Laid over the greying, which would make them pink; the worn edge shows through a little
        for mid, half in ((102., 3.), (114.6, 3.6)): red = g.f('COMPARE', q[2], mid, half); dull = red if dull is None else g.f('MAXIMUM', dull, red); c = g.mix(red, c, g.mix(g.f('MULTIPLY', le, .18), (.21, .0065, .0065), (.33, .32, .30)))
    c, r = g.dust(c, g.f('ADD', g.ramp(g.noise(2., 3), .3, .7, .20, .34), soil), .12); g.set(Coat_Weight=.12 if WEAR else .3, Coat_Roughness=.28 if WEAR else .06)
    if WEAR and dull is not None: dull = g.f('MAXIMUM', dull, g.f('MULTIPLY', le, .8)); r = g.f('ADD', r, g.f('MULTIPLY', dull, .32)); g.set(Coat_Weight=g.f('MULTIPLY', .12, g.f('SUBTRACT', 1., dull)), Specular_IOR_Level=g.f('SUBTRACT', .5, g.f('MULTIPLY', dull, .35)))      # marking paint and a leading edge worn by rain are dull: glossy, they would mirror a low sun white
    return g.end(c, r, N)
def glow(name, c=(1, .84, .62), power=30.):
    g = G(name); g.set(Emission_Color=c, Emission_Strength=power); return g.end(c, .3)
def glass(name, c=(.92, .96, .95)):
    g = G(name); g.set(Transmission_Weight=1., IOR=1.5); return g.end(c, .04)
KINDS = {
 'cast_iron_painted': lambda n: paint(n, (.075, .145, .175), .42, peel=1., cast=1., chips=.7, coat=.10),
 'cast_iron': lambda n: metal(n, (.24, .24, .245), .46, 'raw', marks=6., stain=.5, tint=(.10, .075, .05)),
 'steel_painted': lambda n: paint(n, (.50, .52, .53), .32, peel=.7, chips=.6),
 'steel_yellow': lambda n: paint(n, (.80, .47, .002), .36, peel=.8, chips=1.),
 'tower_paint': lambda n: paint(n, (.52, .55, .51), .34, peel=.5, chips=0., dust=.1, streaks=.35, greasy=True, wavy=1.),
 'tp_paint': lambda n: paint(n, (.60, .27, .010), .36, peel=.8, chips=.2, dust=.1, streaks=.45, sea=True, wavy=.8),
 'letter_tp': lambda n: worn(n, (.60, .27, .010)), 'letter_tower': lambda n: worn(n, (.52, .55, .51)),
 'weld_ring_tower': lambda n: paint(n, (.52, .55, .51), .34, peel=.5, chips=0., dust=.1, streaks=.35, greasy=True, weld='ring'), 'weld_line_tower': lambda n: paint(n, (.52, .55, .51), .34, peel=.5, chips=0., dust=.1, streaks=.35, greasy=True, weld='line'),
 'weld_ring_tp': lambda n: paint(n, (.60, .27, .010), .36, peel=.8, chips=.2, dust=.1, streaks=.45, sea=True, weld='ring'), 'weld_line_tp': lambda n: paint(n, (.60, .27, .010), .36, peel=.8, chips=.2, dust=.1, streaks=.45, sea=True, weld='line'),
 'weld_ring': lambda n: paint(n, (.50, .52, .53), .32, peel=.7, chips=0., weld='ring'), 'weld_line': lambda n: paint(n, (.50, .52, .53), .32, peel=.7, chips=0., weld='line'),
 'cabinet': lambda n: paint(n, (.56, .575, .565), .40, peel=0., grain=1., chips=.25, coat=.0, dust=.2),
 'grp_cover': lambda n: paint(n, (.53, .56, .52), .38, peel=1.6, chips=0., coat=.25, streaks=.16, wavy=1.4),
 'steel_turned': lambda n: metal(n, (.42, .415, .405), .20, 'turned', .75),
 'steel_machined': lambda n: metal(n, (.38, .372, .360), .25, 'turned', .70, stain=.32),
 'machined_iron': lambda n: metal(n, (.30, .294, .285), .28, 'turned', .60, stain=.4, oil=.4),
 'steel_ground': lambda n: metal(n, (.49, .488, .48), .125, 'ground', .45, stain=.12, oil=.4),
 'bearing_steel': lambda n: metal(n, (.53, .528, .52), .085, 'ground', .40, marks=.5, stain=.10, dust=.05, oil=.6),
 'gear_steel': lambda n: metal(n, (.33, .32, .305), .20, 'ground', .3, stain=.45, tint=(.12, .08, .04), oil=.8),
 'steel_bolt': lambda n: metal(n, (.33, .333, .33), .40, 'raw', marks=1.5, stain=.3, speck=.35, tint=(.25, .235, .21), oil=.1),
 'bolt_black': lambda n: metal(n, (.075, .072, .070), .38, 'raw', marks=1.2, stain=.3, oil=.3),
 'steel_bare': lambda n: metal(n, (.16, .10, .065), .62, 'raw', marks=8., stain=.8, tint=(.10, .040, .015), oil=0.),
 'stainless': lambda n: metal(n, (.47, .455, .43), .20, 'drawn', .55, stain=.1),
 'aluminium': lambda n: metal(n, (.55, .555, .56), .32, 'raw', marks=1., stain=.15, tint=(.40, .40, .40)),
 'brass': lambda n: metal(n, (.70, .47, .17), .20, 'turned', .6, stain=.4, tint=(.30, .15, .04)),
 'bronze': lambda n: metal(n, (.58, .34, .14), .22, 'turned', .6, stain=.45, tint=(.22, .10, .03)),
 'copper': lambda n: metal(n, (.80, .37, .19), .22, 'drawn', .5, stain=.5, tint=(.30, .10, .04)),
 'copper_insulated': lambda n: taped(n, (.30, .075, .020), .30, .022, .9), 'winding_epoxy': lambda n: taped(n, (.24, .045, .018), .33, .019, .8),
 'copper_varnished': lambda n: plain(n, (.42, .11, .035), .22, .75, (200., .0002), 1.), 'magnet': lambda n: metal(n, (.36, .365, .38), .22, 'raw', stain=.15, oil=.2),
 'lamination': laminated, 'galvanised': galvanised, 'grating': lambda n: galvanised(n, (.33, .345, .35), .42),
 'rubber': lambda n: plain(n, (.019, .019, .020), .55, bump=(500., .0003), sheen=.1), 'rubber_hose': braid, 'cable': lambda n: plain(n, (.013, .013, .014), .33, bump=(90., .0004), coat=.15, sheen=.12, own=True), 'plastic': lambda n: plain(n, (.03, .03, .032), .38, bump=(1400., .00012), own=True),
 'insulator': lambda n: plain(n, (.27, .045, .020), .16, coat=.8, own=True), 'grease': grease, 'gelcoat_white': lambda n: gelcoat(n, bands=True), 'gelcoat': gelcoat,
 'glass_laminate': lambda n: layered(n, (.20, .27, .13), (.42, .47, .30), .34), 'carbon': lambda n: layered(n, (.006, .006, .007), (.035, .035, .038), .27, .0012, .2), 'foam': lambda n: plain(n, (.62, .50, .24), .9, bump=(400., .0012)), 'balsa': lambda n: layered(n, (.45, .31, .15), (.66, .50, .28), .75, .004), 'web_sandwich': lambda n: layered(n, (.35, .36, .25), (.52, .52, .38), .4), 'adhesive': lambda n: plain(n, (.16, .27, .18), .35, bump=(40., .002)),
 'zinc_flake': lambda n: metal(n, (.36, .365, .365), .40, 'raw', marks=1.5, stain=.25, speck=.35, tint=(.27, .255, .23), oil=.1), 'zinc_anode': lambda n: metal(n, (.42, .42, .40), .55, 'raw', marks=6., stain=.7, tint=(.55, .55, .52), oil=0.),
 'joint_coat': lambda n: paint(n, (.535, .56, .52), .36, peel=.6, chips=0., dust=.1, own=False, streaks=.5, greasy=True), 'hover_red': lambda n: paint(n, (.23, .012, .010), .36, peel=.4, chips=0., own=False), 'paint_red': lambda n: paint(n, (.44, .022, .016), .32, peel=.6), 'paint_blue': lambda n: paint(n, (.022, .085, .25), .32, peel=.7), 'paint_green': lambda n: paint(n, (.03, .15, .08), .34, peel=.7), 'paint_dark': lambda n: paint(n, (.045, .050, .056), .36, peel=.6), 'paint_white': lambda n: paint(n, (.68, .69, .68), .33, peel=.6),
 'hose_black': lambda n: plain(n, (.017, .017, .018), .42, bump=(420., .0003), coat=.2, sheen=.1, own=True), 'hose_braid': lambda n: braid(n, (.34, .335, .325), .34, .0028, 1.),
 **{f'cable_{k}': (lambda c: lambda n: plain(n, c, .34, bump=(90., .0004), coat=.15, sheen=.12, own=True))(c) for k, c in dict(black=(.013, .013, .014), grey=(.17, .175, .18), blue=(.015, .06, .25), yellow_green=(.40, .47, .02)).items()},
 'plastic_grey': lambda n: plain(n, (.28, .295, .30), .40, bump=(1400., .00012), own=True), 'plastic_black': lambda n: plain(n, (.022, .022, .023), .38, bump=(1400., .00012), own=True), 'plastic_red': lambda n: plain(n, (.45, .02, .015), .33, own=True), 'porcelain': lambda n: plain(n, (.17, .055, .025), .10, coat=1., own=True), 'silicone': lambda n: plain(n, (.27, .285, .31), .42, own=True), 'label': lambda n: plain(n, (.74, .74, .71), .36, own=True),
 'rope': lambda n: braid(n, (.45, .36, .20), .85, .006), 'webbing': lambda n: braid(n, (.55, .16, .015), .75, .004), 'insulation': lambda n: plain(n, (.45, .45, .44), .45, .3, (60., .002)), 'oak': lambda n: layered(n, (.16, .085, .04), (.34, .20, .10), .65, .004), 'plywood': lambda n: plain(n, (.055, .030, .018), .38, bump=(700., .0004), coat=.3, dust=.6, spread=.3), 'led': glow,
 'lens': glow, 'led_red': lambda n: glow(n, (1, .05, .02), 12.), 'led_green': lambda n: glow(n, (.03, .62, .16), 2.2), 'led_blue': lambda n: glow(n, (.1, .3, 1), 8.), 'screen': lambda n: glow(n, (.25, .6, .8), 1.6), 'glass': glass,
 'label_white': lambda n: plain(n, (.75, .75, .73), .35, own=True), 'label_yellow': lambda n: plain(n, (.72, .50, .006), .36, own=True), 'torque_mark': lambda n: plain(n, (.75, .06, .02), .4, own=True), 'cut': section}
KINDS['sawn'] = lambda n: metal(n, (.50, .497, .485), .30, 'raw', marks=3., stain=.12, oil=0., dust=.1)
INSIDE = {'grp_cover': 'glass_laminate', 'gelcoat': 'glass_laminate', 'gelcoat_white': 'glass_laminate', 'copper_insulated': 'copper', 'winding_epoxy': 'copper', 'copper_varnished': 'copper', 'cable': 'copper', **{f'cable_{k}': 'copper' for k in ('black', 'grey', 'blue', 'yellow_green')}, 'hose_black': 'rubber', 'hose_braid': 'rubber', 'rubber_hose': 'rubber', 'stainless': 'sawn', 'aluminium': 'sawn', 'galvanised': 'sawn', 'grating': 'sawn'}
OWN = ('rubber', 'lamination', 'copper', 'brass', 'bronze', 'magnet', 'glass_laminate', 'carbon', 'foam', 'balsa', 'web_sandwich', 'adhesive', 'plastic', 'plastic_grey', 'plastic_black', 'plastic_red', 'porcelain', 'insulator', 'silicone', 'label', 'oak', 'plywood', 'insulation', 'grease', 'glass')
def inside(k, thin):
    """what a saw shows: thick castings get the red paint of a display machine, steel is ground bright, anything else shows its own stuff"""
    return INSIDE.get(k) or (k if k in OWN else 'cut' if k.startswith('cast_iron') and not thin else 'sawn')
# other names the builders may use; the first pattern that fits
LIKE = [(r'glycol', 'silicone'), (r'coil_tape|mica', 'winding_epoxy'), (r'torque|paint_mark|witness', 'torque_mark'), (r'led.?red|lamp_red|aviation', 'led_red'), (r'led.?green', 'led_green'), (r'led.?blue', 'led_blue'), (r'screen|display', 'screen'), (r'lens|led|light|lamp', 'lens'), (r'window|glazing|gauge_glass|^glass$', 'glass'), (r'grease', 'grease'), (r'label|plate_data|data_?plate|sticker|decal', 'label_white'), (r'stainless|inox|a4', 'stainless'),
 (r'bolt_black|black_oxide|oxide', 'bolt_black'), (r'bolt|stud|nut|washer|zinc|fastener|screw', 'steel_bolt'), (r'braid|hose', 'rubber_hose'), (r'cable|jacket|pvc|wire(?!_way)', 'cable'), (r'rubber|seal|gasket|epdm|nbr', 'rubber'), (r'lamin(ation|ated_steel)|electrical_steel', 'lamination'), (r'glass_lam|gfrp|grp_lam|uniax|biax|triax', 'glass_laminate'), (r'carbon', 'carbon'), (r'foam|pvc_core', 'foam'), (r'balsa', 'balsa'), (r'adhesive|glue', 'adhesive'), (r'gelcoat', 'gelcoat'), (r'grp|cover', 'grp_cover'),
 (r'magnet|ndfeb', 'magnet'), (r'coil|winding|tape', 'winding_epoxy'), (r'varnish|enamel', 'copper_varnished'), (r'copper|busbar', 'copper'), (r'brass', 'brass'), (r'bronze', 'bronze'), (r'alumin', 'aluminium'), (r'grating|expanded', 'grating'), (r'galv', 'galvanised'), (r'gear|pinion|tooth|teeth', 'gear_steel'), (r'bearing|roller|chrome', 'bearing_steel'), (r'ground|hardened|polished', 'steel_ground'), (r'iron_mach|machined_iron', 'machined_iron'), (r'machin|turned', 'steel_turned'),
 (r'yellow|safety', 'steel_yellow'), (r'cast.*paint|paint.*cast', 'cast_iron_painted'), (r'cast|iron|ductile', 'cast_iron'), (r'powder|cabinet|enclosure', 'cabinet'), (r'plastic|nylon|polym|pa6|ptfe|pe_', 'plastic'), (r'insulator|porcelain|epoxy|bushing', 'insulator'), (r'rust|corrod|bare', 'steel_bare'), (r'paint|coat', 'steel_painted'), (r'steel|metal', 'steel_painted')]
_m, unknown = {}, set()
def kind(name):
    if name in KINDS: return name
    k = next((v for p, v in LIKE if re.search(p, name.lower())), None)
    if k is None: unknown.add(name)
    return k or 'steel_painted'
def material(name):
    k = kind(name)
    if k not in _m: _m[k] = KINDS[k](k)
    return _m[k]
FILMS_ = re.compile(r'^(\w+__)?(rust_run|salt_run|slime_|weed_film|weed_fender|weed_jtube|grease_streak)')
LETTER = re.compile(r'^(letter_|id_letter_|tide_)')
OUTSIDE = re.compile(r'^(tower_section|tower_shell)'); YELLOW_OUT = re.compile(r'^(transition_piece|tp_shell|monopile|boat_landing)')
# ---------- shapes ----------
def shape(V, F):
    """the axis a part was turned about, found from its faces (the normal of every turned face meets the axis), or else its longest side; a point on it; its size"""
    lo, hi = V.min(0).astype(float), V.max(0).astype(float); d = hi-lo; o = (lo+hi)/2; L = d.max()/2+1e-9; flat = (o, np.eye(3)[int(np.argmax(d))], d); T = V[F].astype(float); n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); A = np.linalg.norm(n, axis=1); ok = A > 1e-12
    if ok.sum() < 24: return flat
    n = n[ok]/A[ok, None]; p = T[ok].mean(1); A = A[ok]
    if len(n) > 6000: k = np.random.default_rng(0).choice(len(n), 6000, p=A/A.sum()); n, p, A = n[k], p[k], np.ones(6000)
    p = (p-o)/L; J = np.c_[n, np.cross(p, n)]; w = A/A.sum()
    try:
        for _ in range(8): M = (J*w[:, None]).T@J; B = np.linalg.pinv(M[:3, :3], rcond=1e-6); C = M[3:, 3:]-M[3:, :3]@B@M[:3, 3:]; q = np.linalg.eigh((C+C.T)/2)[1][:, 0]; qb = -B@M[:3, 3:]@q; r = np.abs(J@np.r_[qb, q]); w = A/(1e-3+r); w /= w.sum()
    except np.linalg.LinAlgError: return flat
    side = np.abs(n@q) < .985
    if A[side].sum() < 1e-12 or (A*(r < .02))[side].sum()/A[side].sum() < .55: return flat
    return o+np.cross(q, qb)*L, q, d
def normals(V, F, angle=38.):
    """welds the corners, then one normal a corner: the faces round it within `angle`, big faces counting most, so planes stay flat and fillets run smoothly into them"""
    key = np.round(V/2e-5).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); V = V[first]; F = inv[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])] if False else F
    n = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]).astype(np.float64); A = np.linalg.norm(n, axis=1); u = (n/np.maximum(A, 1e-20)[:, None]).astype(np.float32); c = F.ravel(); o = np.argsort(c, kind='stable'); cs = c[o]; fs = (o//3); acc = (u[fs]*A[fs][:, None]).astype(np.float64); C = math.cos(math.radians(angle)); live = np.arange(len(o)); w = A[fs]
    for k in range(1, 64):
        live = live[live+k < len(o)]; live = live[cs[live] == cs[live+k]]
        if not len(live): break
        a, b = live, live+k; ok = (u[fs[a]]*u[fs[b]]).sum(1) > C; a, b = a[ok], b[ok]; np.add.at(acc, a, u[fs[b]]*w[b][:, None]) if False else None; acc[a] += u[fs[b]]*w[b][:, None]; acc[b] += u[fs[a]]*w[a][:, None]          # a and b are each unique, so plain += is safe
    N = np.empty((len(o), 3), np.float32); N[o] = acc/np.maximum(np.linalg.norm(acc, axis=1), 1e-20)[:, None]; return V, F, N
def thin(V, F, sel, limit=.03):
    """which of the chosen section triangles belong to a piece of sheet: twice the area over the outline of each connected patch is its thickness"""
    T = F[sel]; lab = np.arange(len(V))
    for _ in range(400):
        m = lab[T].min(1); new = lab.copy(); np.minimum.at(new, T.ravel(), np.repeat(m, 3)); new = new[new]
        if (new == lab).all(): break
        lab = new
    g = lab[T[:, 0]]; A = np.linalg.norm(np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]), axis=1)/2; e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); ge = np.tile(g, 3); u, inv, n = np.unique(np.sort(e, 1), axis=0, return_inverse=True, return_counts=True); rim = n[inv.ravel()] == 1; L = np.linalg.norm(V[e[:, 0]]-V[e[:, 1]], axis=1); N = len(V); area = np.bincount(g, A, N); out = np.bincount(ge[rim], L[rim], N); return 2*area[g]/np.maximum(out[g], 1e-9) < limit
def read(f):
    """a mesh file, welded, with its normals; kept for the next picture"""
    f = pathlib.Path(f); f = f.resolve(); st = f.stat(); CACHE.mkdir(parents=True, exist_ok=True); k = CACHE/f'{f.parent.parent.name}_{f.parent.name}_{f.stem}_{int(st.st_mtime)}_{st.st_size}_v3.npz'
    if k.exists(): d = np.load(k); return d['V'], d['F'], d['N'], d['cut'], d['c'], d['x'], d['d']
    d = np.load(f); V0, F0 = d['V'].astype(np.float32), d['F'].astype(np.int32); cut = d['cut'].astype(np.uint8) if 'cut' in d and len(d['cut']) == len(F0) else np.zeros(len(F0), np.uint8); c, x, s = shape(V0, F0); V, F, N = normals(V0, F0); ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); N = N.reshape(-1, 3, 3)[ok].reshape(-1, 3); F, cut = F[ok], cut[ok]; sel = np.flatnonzero(cut == 1)
    if len(sel): cut[sel[thin(V, F, sel)]] = 3
    for old in CACHE.glob(f'{f.parent.parent.name}_{f.parent.name}_{f.stem}_[0-9]*_[0-9]*.npz'): old.unlink(missing_ok=True)
    np.savez(k, V=V, F=F.astype(np.int32), N=N, cut=cut, c=c, x=x, d=s); return V, F, N, cut, c, x, s
def size(f):
    """longest side of a part, from the store alone when it is there: most parts of a far view are too small to be worth reading"""
    f = pathlib.Path(f).resolve(); st = f.stat(); k = CACHE/f'{f.parent.parent.name}_{f.parent.name}_{f.stem}_{int(st.st_mtime)}_{st.st_size}_v3.npz'
    return float(np.load(k)['d'].max()) if k.exists() else 1e9
def mesh(name, V, F, N, cut, mats, fine=True):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(3*len(F)); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, 3*len(F), 3, dtype=np.int32)); [me.materials.append(m) for m in mats]
    if len(mats) > 1: me.polygons.foreach_set('material_index', cut.astype(np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update(calc_edges=True)
    if fine and len(me.loops) == len(N): me.normals_split_custom_set(N.tolist())
    else: me.set_sharp_from_angle(angle=math.radians(38))         # too small in the picture to see the difference
    return me
def rgb(c):
    if isinstance(c, str): c = c.lstrip('#'); c = [((int(c[i:i+2], 16)/255+.055)/1.055)**2.4 for i in (0, 2, 4)]
    return tuple(float(x) for x in c[:3])
def pose(folder, azimuth, pitch):
    """matrices that turn the rotor by `azimuth` and the blades by `pitch` (radians) from how the meshes stand"""
    f = next((q for q in (folder/'frames.json', pathlib.Path(os.environ.get('CREW_DIR', 'pic')).resolve()/'now'/folder.name/'frames.json') if q.exists()), None)
    if f is None: info = next(p for p in json.loads((common.MESH/'parts.json').read_text()) if p['name'] == '_nodes')['frames']; return common.frames_moved(info, math.radians(83)+azimuth, pitch, folder.name.startswith('cut83'))
    return common.frames_moved(json.loads(f.read_text()), azimuth, pitch)
def load(folder, keep=None, coll=None, azimuth=0., pitch=0., edge=1., least=0., near=None, tone=True, each=None):
    """keep(part) -> bool. least: parts smaller than this (metres) are not worth a pixel and stay out. near: ((x, y, z), metres): copies of parts under 8 m farther away stay out. each(part, frame, middle, sizes) -> bool, asked for every copy before anything is built. Returns {group: [objects]}, {name: [objects]}"""
    folder = pathlib.Path(folder); J = json.loads((folder/'parts.json').read_text()); coll = coll or bpy.context.scene.collection; groups, names = {}, {}; mv = pose(folder, azimuth, pitch); tri = small = 0; every = {p['name'] for p in J}
    for p in J:
        f = folder/f"{p['name']}.npz"
        if p['name'][0] == '_' or f"{p.get('group')}__{p['name']}" in every or not f.exists() or (keep and not keep(p)): continue
        if least and size(f) < least: small += len(p.get('matrices', p.get('copies', []))); continue
        if FILMS_.match(p['name']): continue              # rust, slime and weed that the module draws as thin plates are painted on the wall here, see paint()
        try: V, F, N, cut, c, x, d = read(f)
        except Exception as e: print('cannot read', p['name'], repr(e)[:120], flush=True); continue
        if d.max() < least: small += len(p.get('matrices', p.get('copies', []))); continue
        mn = p.get('material', 'steel_painted'); g_, k_ = p.get('group'), kind(mn); mn = 'tower_paint' if OUTSIDE.match(p['name']) or g_ == 'tower' and k_ in ('steel_painted', 'paint_white') and d.max() > 4 else 'tp_paint' if YELLOW_OUT.match(p['name']) or g_ == 'transition' and (k_ in ('steel_yellow', 'steel_bare') or k_ == 'steel_painted' and re.search('can|weld|flange|pile', p['name'])) else mn
        if LETTER.match(p['name']) and g_ in ('transition', 'tower'): mn = 'letter_tp' if g_ == 'transition' else 'letter_tower'
        if kind(mn) == 'aluminium' and p.get('colour') and min(p['colour']) > .6: mn = 'steel_painted'      # aluminium that has a colour of its own is painted
        if p['name'].startswith('tower_joint_coat'): mn = 'joint_coat'      # touched up by brush after bolting; twenty years of rain have brought it near the tower's grey
        if p['name'].startswith('hover_mark'): mn = 'hover_red'
        if p['name'].startswith('base_scuff'): mn = 'steel_painted'      # rubbed down to the grey primer, not to bare rusty steel
        if 'weld' in p['name'] and kind(mn) in ('tower_paint', 'tp_paint', 'steel_painted'): mn = ('weld_line' if re.search('long|seam|_line', p['name']) else 'weld_ring')+{'tower_paint': '_tower', 'tp_paint': '_tp'}.get(kind(mn), '')
        if p['name'].startswith('serration') and kind(mn) == 'gelcoat_white': mn = 'gelcoat'      # the teeth are glued on after painting: no red bands, and their own z does not run from the blade root
        mats = [material(mn)]
        if cut.any(): k = kind(mn); mats += [material(inside(k, False)), material('machined_iron' if 'cast' in k else 'steel_turned'), material(inside(k, True))]
        mm = p['matrices'] if 'matrices' in p else [q['m'] for q in p['copies']]; fr = p['frame'] if 'frame' in p and 'matrices' in p else [q['frame'] for q in p['copies']]; fr = fr if isinstance(fr, list) else [fr]; fr = [fr[i] if len(fr) == len(mm) else fr[i*len(fr)//len(mm)] for i in range(len(mm))]; here = []
        for i, m in enumerate(mm):
            M = mv.get(fr[i], Matrix.Identity(4)) @ Matrix(m); mid = M @ Vector(c)
            if near and d.max() < 8 and (mid-Vector(near[0])).length > near[1] or each and not each(p, str(fr[i]), mid, d): continue
            here.append((i, M))
        if not here: continue
        me = mesh(p['name'], V, F, N, cut, mats, d.max() > 8*PX); s = float(np.sort(d)[1]); e = edge*min(.006, max(.0006, .02*s)); e = max(e, .4*PX) if s > 12*PX else e; e = min(e, .12*float(np.sort(d)[0])+2e-4)
        col = p.get('colour') or COATS.get(p.get('part', p['name']))
        if tone and g_ in TONE and k_ in ('steel_painted', 'paint_white', 'cast_iron_painted'): col = [x*y for x, y in zip(rgb(col) if col else (.6, .62, .62), TONE[g_])]
        for i, M in here:
            o = bpy.data.objects.new(f"{p['name']}.{i}", me); o.matrix_world = M; o['ctr'] = [float(q) for q in c]; o['axv'] = [float(q) for q in x]; o['edge'] = e; o['fr'] = str(fr[i])
            if col is not None: o['paint'] = [*rgb(col), 1.]
            coll.objects.link(o); groups.setdefault(p.get('group', 'all'), []).append(o); names.setdefault(p['name'], []).append(o)
        tri += len(F)
    print('loaded', len(names), 'kinds', sum(map(len, names.values())), 'objects', round(tri/1e6, 2), 'million triangles;', f'{small} pieces under a pixel;' if small else '', 'unknown materials: '+', '.join(sorted(unknown)) if unknown else 'all materials known', flush=True); return groups, names
# coats of parts the crew has not redrawn, so that the eye can tell one from the other
TONE = {'genrotor': (.31, .345, .355), 'stator': (.24, .29, .32)}      # the generator wears a mid grey: a step darker than spinner and cover, as on photographs
COATS = {'stator_frame': (.16, .20, .235), 'gen_rotor_disc': (.40, .42, .43), 'gen_rotor_skin': (.40, .42, .43), 'gen_rotor_web': (.32, .34, .35), 'gen_rotor_box_ring': (.40, .42, .43), 'rear_frame': (.13, .155, .175), 'yaw_drive_ring': (.13, .155, .175), 'hub_casting': (.36, .39, .40)}
# ---------- light ----------
def soft(loc, look, size, power, colour=(1, 1, 1), seen=False, spread=180.):
    """a large soft panel out of the frame: gives polished metal something bright to mirror, with a hard dark edge beside it"""
    l = bpy.data.lights.new('soft', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = colour; l.spread = math.radians(spread); o = bpy.data.objects.new('soft', l); o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = seen; bpy.context.scene.collection.objects.link(o); return o
def flag(loc, look, size, tone=.004):
    """a black board out of the frame: the dark edge in a reflection"""
    me = bpy.data.meshes.new('flag'); a, b = size[0]/2, size[1]/2; me.from_pydata([(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new('flag'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (tone, tone, tone, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1; me.materials.append(m); o = bpy.data.objects.new('flag', me); o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; o.visible_shadow = False; bpy.context.scene.collection.objects.link(o); return o
def sun(elev, azim, power=4., colour=(1, .80, .58), size=.8):
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = power; l.color = colour; l.angle = math.radians(size); o = bpy.data.objects.new('sun', l); e, a = math.radians(elev), math.radians(azim); d = Vector((math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e))); o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o); return o
def sky(elev, azim, strength=.35, clouds=.6, power=4., colour=(1, .80, .58), dust=.35, cloud=(1.35, 1.33, 1.34), blue=(.63, .85, 1.38), low=(.72, 1.05, 1.95)):
    w = common.sky(elev, azim, strength, clouds); k = next(n for n in w.node_tree.nodes if n.type == 'TEX_SKY'); k.sun_disc = False; k.dust_density = dust; k.altitude = 0; t = w.node_tree; bg = t.nodes['Background']; src = bg.inputs[0].links[0].from_socket; mu = t.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1.; ii = [i for i in mu.inputs if i.type == 'RGBA']; t.links.new(src, ii[0]); ii[1].default_value = (*blue, 1)
    el = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(t.nodes['Texture Coordinate'].outputs['Generated'], el.inputs[0]); lr = t.nodes.new('ShaderNodeMapRange'); lr.inputs[1].default_value = 0.; lr.inputs[2].default_value = .16; t.links.new(el.outputs[2], lr.inputs[0]); lo = t.nodes.new('ShaderNodeMix'); lo.data_type = 'RGBA'; jj = [i for i in lo.inputs if i.type == 'RGBA']; t.links.new(lr.outputs[0], lo.inputs[0]); jj[0].default_value = (*low, 1); jj[1].default_value = (*blue, 1); t.links.new([o for o in lo.outputs if o.type == 'RGBA'][0], ii[1])      # a clear band of paler blue just over the water
    t.links.new([o for o in mu.outputs if o.type == 'RGBA'][0], bg.inputs[0]); cl = next(n for n in w.node_tree.nodes if n.type == 'MIX' and n.blend_type == 'MIX'); [i for i in cl.inputs if i.type == 'RGBA'][1].default_value = (*cloud, 1); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 512; return w, sun(elev, azim, power, colour)
def room(tone=(.012, .013, .015)):
    """a dark hall: what is not a lamp mirrors nearly black"""
    w = bpy.data.worlds.new('room'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']; c = t.nodes.new('ShaderNodeTexCoord'); s = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(c.outputs['Generated'], s.inputs[0]); r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[0].color = (*[x*.3 for x in tone], 1); r.color_ramp.elements[1].position = 1.; r.color_ramp.elements[1].color = (*[x*3 for x in tone], 1); mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; t.links.new(s.outputs[2], mr.inputs[0]); t.links.new(mr.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.; return w
def ground(z, tone=(.018, .019, .021), size=400., rough=.33):
    me = bpy.data.meshes.new('ground'); a = size/2; me.from_pydata([(-a, -a, z), (a, -a, z), (a, a, z), (-a, a, z)], [], [(0, 1, 2, 3)]); g = G('ground'); q = g.noise(.35, 4, .6); w = g.noise(6., 3, .6); g.set(Specular_IOR_Level=.4); me.materials.append(g.end(g.mix(g.ramp(q, .3, .7), tuple(x*.75 for x in tone), tuple(x*1.25 for x in tone)), g.ramp(g.f('ADD', g.f('MULTIPLY', q, .5), g.f('MULTIPLY', w, .5)), .35, .65, rough*.8, rough*1.35))); o = bpy.data.objects.new('ground', me); bpy.context.scene.collection.objects.link(o); return o
def camera(loc, look, hfov, res, focus=None, fstop=None):
    o = common.camera(loc, look, hfov, res)
    if fstop: o.data.dof.use_dof = True; o.data.dof.focus_distance = (Vector(focus or look)-Vector(loc)).length; o.data.dof.aperture_fstop = fstop; o.data.dof.aperture_blades = 9
    return o
