"""blender -b -P cad/look.py -- OUT.png view [w h]   quick look at out/machine.glb; views below. clip cuts the model with the camera's near plane."""
import bpy, sys, math, pathlib
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; H = pathlib.Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(H/'out/machine.glb'))
# name: target, camera direction, ortho width (0 = perspective), distance, near clip, hidden name prefixes
V = {'whole': ((-6, 0, 100), (-1, .5, .05), 330, 400, .1, ()), 'nacelle': ((-5, 0, 150), (-.9, -1, .45), 34, 60, .1, ()),
     'section': ((-5, 0, 149), (0, -1, 0), 24, 60, 60, ()), 'open': ((-4, 0, 149), (.55, -1, .5), 26, 60, .1, ('nacelle_cover', 'spinner')),
     'bearing': ((-6.3, 0, 151), (0, -1, 0), 7, 60, 60, ()), 'gen': ((-6.5, 0, 153), (-1, -.0, 0), 1.6, 60, 60-.2, ()),
     'root': ((-12, 0, 153.5), (0, -1, 0), 9, 60, 60, ()), 'back': ((-3, 0, 149), (1, -.8, .5), 30, 60, .1, ('nacelle_cover_upper',)),
     'base': ((0, 0, 10), (.9, -1, .4), 34, 60, .1, ()), 'yaw': ((-3.5, 0, 145), (0, -1, 0), 5, 60, 60, ()), 'bladeroot': ((-13, 0, 165), (-1, -1.2, -.2), 40, 90, .1, ('spinner',))}
t, d, w, dist, clip, hide = V[a[1]]; W, Hh = (int(a[2]), int(a[3])) if len(a) > 3 else (1200, 900)
for o in bpy.data.objects:
    if any(o.name.startswith(h) for h in hide): o.hide_render = True
s = bpy.context.scene; c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(c); s.camera = c
d = Vector(d).normalized(); c.location = Vector(t)+d*dist; c.rotation_euler = (-d).to_track_quat('-Z', 'Z' if abs(d.z) < .99 else 'Y').to_euler()
c.data.type = 'ORTHO'; c.data.ortho_scale = w; c.data.clip_start = clip; c.data.clip_end = 2000
L = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); L.data.energy = 3; L.data.angle = .05; s.collection.objects.link(L); L.rotation_euler = (d+Vector((.3, -.2, .9))).to_track_quat('Z', 'Y').to_euler()
wd = bpy.data.worlds.new('w'); s.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.75, .82, .9, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .9
s.render.engine = 'CYCLES'; s.cycles.samples = 24; s.cycles.use_denoising = False; s.cycles.max_bounces = 3; s.render.threads_mode = 'FIXED'; s.render.threads = 2
s.render.resolution_x, s.render.resolution_y = W, Hh; s.render.filepath = a[0]; s.view_settings.view_transform = 'Standard'; bpy.ops.render.render(write_still=True)
