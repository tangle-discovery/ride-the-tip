"""Quick look at a built module: crew/slot blender -b -P crew/preview.py -- OUT.png FOLDER[,FOLDER2] AZ EL DIST [TX TY TZ] [WIDTH 640] [SAMPLES 16] [clip=NEAR] [only=a,b] [hide=a,b] [box=x0,x1,y0,y1,z0,z1]
FOLDER e.g. ~/scratch/crew/mod/hub/closed. AZ: camera direction from the target, degrees from +x towards +y; EL up; DIST metres; target in metres, world (hub centre -12.031 0 150; floor of the nacelle z 145.716).
only / hide: beginnings of part names. clip: cut everything nearer than NEAR metres. box: only copies whose origin lies inside, world metres. Light grey clay-like materials: the final look is the picture-maker's."""
import bpy, json, sys, math, pathlib; import numpy as np; from mathutils import Vector, Matrix
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
a = sys.argv[sys.argv.index('--')+1:]; kw = dict(x.split('=') for x in a if '=' in x); a = [x for x in a if '=' not in x]; out, D = a[0], a[1].split(','); az, el, dist = map(float, a[2:5]); T = list(map(float, a[5:8])) or [-6, 0, 149.6]; w = int(a[8]) if len(a) > 8 else 560; sm = int(a[9]) if len(a) > 9 else 12; w = w if 'big' in kw else min(w, 640); sm = sm if 'big' in kw else min(sm, 12)       # one render at a time for all of us: big=1 only when it matters
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
C = json.loads((pathlib.Path(__file__).resolve().parent/'coats.json').read_text()); mt = {}
def mat(n, cut, col):
    k = f'{n}|{cut}|{col}'
    if k not in mt:
        m = bpy.data.materials.new(k); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; c, me, ro = C.get(n, ((.5, .5, .5), 0, .5)); c = col or c
        b.inputs['Base Color'].default_value = (*((.6, .05, .02) if cut else c), 1); b.inputs['Metallic'].default_value = 0 if cut else min(me, .9); b.inputs['Roughness'].default_value = .5 if cut else max(ro, .22); mt[k] = m
    return mt[k]
only = tuple(kw['only'].split(',')) if 'only' in kw else (); hide = tuple(kw['hide'].split(',')) if 'hide' in kw else (); bx = list(map(float, kw['box'].split(','))) if 'box' in kw else None; n = 0
for d in D:
    d = pathlib.Path(d)
    for r in json.loads((d/'parts.json').read_text()):
        if only and not r['name'].startswith(only) or hide and r['name'].startswith(hide): continue
        M = [m for m in r['matrices'] if not bx or all(bx[2*i] <= m[i][3] <= bx[2*i+1] for i in range(3))]
        if not M: continue
        z = np.load(d/(r['name']+'.npz')); V, F, c = z['V'], z['F'], z['cut']; me = bpy.data.meshes.new(r['name']); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(len(F), 3, np.int32))
        for x in (0, 1): me.materials.append(mat(r['material'], x, tuple(r['colour']) if r.get('colour') else None))
        me.polygons.foreach_set('material_index', c.astype(np.int32)); me.update(); me.validate(); me.set_sharp_from_angle(angle=math.radians(32))
        for m in M: o = bpy.data.objects.new(r['name'], me); o.matrix_world = Matrix(m); sc.collection.objects.link(o); n += 1
print(n, 'objects')
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; t = wd.node_tree; b = t.nodes['Background']; g = t.nodes.new('ShaderNodeTexGradient'); tc = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, math.radians(90), 0); rr = t.nodes.new('ShaderNodeValToRGB'); rr.color_ramp.elements[0].color = (.08, .09, .1, 1); rr.color_ramp.elements[1].color = (.9, .95, 1, 1)
t.links.new(tc.outputs['Generated'], mp.inputs[0]); t.links.new(mp.outputs[0], g.inputs[0]); t.links.new(g.outputs[0], rr.inputs[0]); t.links.new(rr.outputs[0], b.inputs[0]); b.inputs[1].default_value = .8
A, E = math.radians(az), math.radians(el); t_ = Vector(T); p = t_+dist*Vector((math.cos(A)*math.cos(E), math.sin(A)*math.cos(E), math.sin(E)))
s = bpy.data.lights.new('s', 'SUN'); s.energy = 3.2; s.angle = .03; so = bpy.data.objects.new('s', s); so.rotation_euler = (math.radians(48), 0, math.radians(az+90-35)); sc.collection.objects.link(so)
cam = bpy.data.cameras.new('c'); cam.lens = 50; co = bpy.data.objects.new('c', cam); co.location = p; co.rotation_euler = (t_-p).to_track_quat('-Z', 'Y').to_euler(); cam.clip_start = float(kw.get('clip', max(.02, dist*.02))); cam.clip_end = 2000; sc.collection.objects.link(co); sc.camera = co
sc.render.engine = 'CYCLES'; sc.cycles.samples = sm; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; sc.render.threads_mode = 'FIXED'; sc.render.threads = 6; sc.render.resolution_x = w; sc.render.resolution_y = int(w*.66); sc.render.filepath = out; sc.view_settings.view_transform = 'AgX'; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True)
