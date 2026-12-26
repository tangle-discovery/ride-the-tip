"""Hangs the drawn machine on the computed motion (renders/motion.py), inside Blender. The machine is loaded with az=0, pitch=0; every bending shape is a shape key, so what bends, bends as computed."""
import re, bpy, json, math, pathlib, sys
import numpy as np
from mathutils import Matrix, Vector
TOP = Vector((0, 0, 144.386))
def cage(G_, F):
    """rollers between a ring that stands (the nose) and one that turns: the cage goes with the middle of the two speeds at the rollers, by their drawn size"""
    R = Matrix(F['rotor']); ax = R.to_3x3().col[0].normalized()
    for o in (o for L in G_.values() for o in L if o.name.startswith(('carb_roller', 'srb_roller'))):
        K = np.array([list(v) for v in o.bound_box]); w = o.matrix_world @ Vector(K.mean(0))-R.translation; rp = (w-ax*w.dot(ax)).length; rr = float(np.sort(np.ptp(K, axis=0))[1])/2; k = (rp+rr)/(2*rp); print('cage turns at %.3f of the shaft (rollers of %.0f mm on a circle of %.0f mm)' % (k, 2000*rr, 2000*rp), flush=True); return k
    return .5
def thin(G_, px):
    """meshes with more triangles than the film can show get fewer: about four to a pixel of their box, never under 60. px: size of a pixel at the machine, metres"""
    import time; t = time.time(); U = {}; Q = bpy.data.scenes.new('thin'); C = Q.collection; Y = Q.view_layers[0]; a = b = n = big = 0      # a scene of its own: only the one mesh is worked out each time
    for L in G_.values():
        for o in L: U.setdefault(o.data.name, (o.data, []))[1].append(o)
    T = bpy.data.objects.new('thin', next(iter(U.values()))[0]); C.objects.link(T); mod = T.modifiers.new('d', 'DECIMATE')
    for me, L in U.values():
        m = len(me.polygons); d = np.sort(np.ptp(np.array(L[0].bound_box), axis=0))/px; want = max(36, 3*(d[2]*d[1]+d[2]*d[0]+d[1]*d[0])); a += m*len(L)
        if d[1]*px > 2. and re.search('shell|_can|skin|te_strip', L[0].name): big += m*len(L); want = max(want, 80000)      # wide shells: their two skins lie centimetres apart, a coarse one lets the inner skin through the outer
        if m < 1.4*want: b += m*len(L); continue
        T.data = me; mod.ratio = want/m; Y.update(); new = bpy.data.meshes.new_from_object(T.evaluated_get(Y.depsgraph)); new.set_sharp_from_angle(angle=math.radians(35)); b += len(new.polygons)*len(L); n += 1
        for o in L: o.data = new
    bpy.data.objects.remove(T); bpy.data.scenes.remove(Q); print('thinned %d meshes: %.1f -> %.1f million triangles (wide shells %.1f), %.0f s' % (n, a/1e6, b/1e6, big/1e6, time.time()-t), flush=True); return G_
def seen(G_, step=.14, whole=('blade',)):
    """leaves out what stands inside: rays from 60 sides, `step` metres apart, over the nacelle with the hub and over the foot; what none of them meets no camera outside can see. The blades stay whole, rails and masts are met somewhere along their length"""
    import time; from mathutils.bvhtree import BVHTree; t = time.time(); bpy.context.view_layer.update(); hit = set(); n = 0; rng = np.random.default_rng(1); own, VV, FF, m = [], [], [], 0; U = {}
    for g, L in G_.items():                              # one search tree over all triangles: Blender's own test would ask every object for every ray
        if g == 'blade': continue
        for o in L:
            me = o.data
            if me.name not in U: me.calc_loop_triangles(); v = np.empty(3*len(me.vertices), np.float32); me.vertices.foreach_get('co', v); f = np.empty(3*len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get('vertices', f); U[me.name] = v.reshape(-1, 3), f.reshape(-1, 3)
            v, f = U[me.name]; M = np.array(o.matrix_world); VV.append(v@M[:3, :3].T+M[:3, 3]); FF.append(f+m); m += len(v); own += [o.name]*len(f)
    tree = BVHTree.FromPolygons(np.concatenate(VV).tolist(), np.concatenate(FF).tolist(), all_triangles=True); cast = tree.ray_cast; print('search tree of %.1f million triangles, %.0f s' % (len(own)/1e6, time.time()-t), flush=True)
    for mid, half in ((Vector((-3., 0, 150.)), 13.5), (Vector((0, 0, 9.)), 13.)):
        for el in (-50, -20, 0, 20, 50):
            for az in range(0, 360, 30):
                e, a = math.radians(el), math.radians(az+el/5); f = -Vector((math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e))); x = f.cross(Vector((0, 0, 1))).normalized(); y = x.cross(f); g = np.arange(-half, half, step); u, v = np.meshgrid(g, g); u = u.ravel(); v = v.ravel(); k = u*u+v*v < half*half; u, v = u[k]+rng.random(k.sum())*step, v[k]+rng.random(k.sum())*step; o = np.array(mid)-60*np.array(f)+u[:, None]*np.array(x)+v[:, None]*np.array(y); n += len(o)
                for p in o:
                    h = cast(p, f)[2]
                    if h is not None: hit.add(own[h])
    out = {}; a = b = 0
    for g, L in G_.items():
        for o in L:
            a += 1
            if g in whole or o.name in hit or g == 'tower' and max(o.dimensions) > 3.: out.setdefault(g, []).append(o); b += 1
            else: bpy.data.objects.remove(o)
    print('seen from outside: %d of %d pieces, %.1f million rays, %.0f s' % (b, a, n/1e6, time.time()-t), flush=True); return out
def join(G_):
    """welds what moves together into one body: ten objects instead of ten thousand, which a film has to carry through every frame. What a part knew as an object (its coat, middle, axis, edge, its own number) goes onto its faces, and the materials read it there"""
    import time; t = time.time(); sets = {}; C = bpy.context.scene.collection; rng = np.random.default_rng(2); n = 0
    for g, L in G_.items():
        for o in L:
            fr = o['fr']; k = fr if fr.startswith(('blade_1', 'blade_2', 'blade_3')) else 'blade_'+fr[-1] if fr.startswith('pitch_') else 'rotor' if fr.startswith(('rotor', 'blade')) else 'cage' if fr.startswith('cage') else 'top'; sets.setdefault((g if g in ('blade', 'tower', 'transition') else 'nacelle', k[:7] if k.startswith('blade') else k), []).append(o)
    out = {}
    for (g, k), L in sets.items():
        for o in L:
            M = o.matrix_world; me = o.data = o.data.copy(); m = len(me.polygons); P = o.get('paint')
            for name, kind, v in (('paint', 'FLOAT_COLOR', list(P) if P is not None else (0, 0, 0, 0)), ('ctr', 'FLOAT_VECTOR', M @ Vector(o['ctr'])), ('axv', 'FLOAT_VECTOR', (M.to_3x3() @ Vector(o['axv'])).normalized()), ('edge', 'FLOAT', (o['edge'],)), ('rnd', 'FLOAT', (rng.random(),))):
                a = me.attributes.new(name, kind, 'FACE'); a.data.foreach_set('value' if kind == 'FLOAT' else 'color' if 'COLOR' in kind else 'vector', np.tile(np.asarray(v, np.float32), m))
        J = bpy.data.objects.new(f'{g} {k}', bpy.data.meshes.new(f'{g} {k}')); C.objects.link(J); bpy.context.view_layer.update()
        with bpy.context.temp_override(active_object=J, object=J, selected_objects=[J, *L], selected_editable_objects=[J, *L]): bpy.ops.object.join()
        J['fr'] = k; J['ctr'] = [0., 0., 0.]; J['axv'] = [1., 0., 0.]; J['edge'] = .001; me = J.data; q = np.empty(3*len(me.vertices), np.float32); me.vertices.foreach_get('co', q); me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', q); out.setdefault(g, []).append(J); n += len(me.polygons)
    for m in {s.material for L in out.values() for o in L for s in o.material_slots if s.material}:
        T = m.node_tree
        if not T: continue
        for a in list(T.nodes):
            if a.type == 'ATTRIBUTE' and a.attribute_type == 'OBJECT': a.attribute_type = 'GEOMETRY'; continue
            for sock, name, get in ((a.outputs.get('Random') if a.type == 'OBJECT_INFO' else None, 'rnd', 'Fac'), (a.outputs.get('Object') if a.type == 'TEX_COORD' else None, 'rest', 'Vector')):
                if sock is None or not sock.links: continue
                b = T.nodes.new('ShaderNodeAttribute'); b.attribute_type = 'GEOMETRY'; b.attribute_name = name
                for l in list(sock.links): T.links.new(b.outputs[get], l.to_socket)
    bpy.data.orphans_purge(do_recursive=True) if hasattr(bpy.data, 'orphans_purge') else None; print('welded: %d objects of %.1f million triangles, %.0f s' % (sum(map(len, out.values())), n/1e6, time.time()-t), flush=True); return out
class Rig:
    def __init__(s, G_, frames, case, cage=.5):
        s.cage = cage
        s.case = case; s.F = {k: Matrix(m) for k, m in json.loads(pathlib.Path(frames).read_text()).items()}; C = bpy.context.scene.collection; s.R = s.F['rotor']; s.e = {}; s.keys = []; ax = s.R.to_3x3().col[0].normalized(); up = Vector((0, 0, 1)); up = (up-ax*up.dot(ax)).normalized(); side = ax.cross(up)      # Rx(psi) takes up towards -side
        for k in ('top', 'rotor', 'blade_1', 'blade_2', 'blade_3', 'cage'): e = bpy.data.objects.new('move_'+k, None); C.objects.link(e); e.rotation_mode = 'QUATERNION'; s.e[k] = e
        s.sim = {}; s.axis = {}
        for k in '123':                                  # which blade of the simulation is this one: by the direction of its root
            B = s.F[f'pitch_{k}']; z = B.to_3x3().col[2].normalized(); psi = math.atan2(z.dot(-side), z.dot(up)); s.sim[k] = int(round(psi/(2*math.pi/3))) % 3; s.axis[k] = B
        print('blades of the drawing -> of the simulation', s.sim, flush=True); n = m = 0
        for g, L in G_.items():
            for o in L:
                fr = o['fr']; M = o.matrix_world.copy(); k = fr[-1] if fr.startswith(('blade', 'pitch')) and fr[-1] in '123' and g != 'none' else None
                if fr.startswith(('blade_1', 'blade_2', 'blade_3', 'pitch_')) and not fr.startswith('blade_axis'): o.parent = s.e['blade_'+k]
                elif fr.startswith(('rotor', 'blade')): o.parent = s.e['rotor']
                elif fr.startswith('cage'): o.parent = s.e['cage']
                elif g == 'transition': pass
                elif g == 'tower': pass
                else: o.parent = s.e['top']
                o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = M; blade = o.parent is not None and o.parent.name.startswith('move_blade')
                if (g == 'blade' and blade) or g == 'tower':
                    P = np.empty(3*len(o.data.vertices), np.float32); o.data.vertices.foreach_get('co', P); P = P.reshape(-1, 3); A = np.array(M); W = P@A[:3, :3].T+A[:3, 3]
                    if blade:
                        B = np.array(s.axis[k]); r = (W-B[:3, 3])@(B[:3, 2]/np.linalg.norm(B[:3, 2])); z = Vector(B[:3, 2]).normalized(); X = np.array((ax-z*ax.dot(z)).normalized()); Y = np.array(z.cross(Vector(X))); f = [(np.interp(r, case.r, case.px[a])[:, None]*X+np.interp(r, case.r, case.py[a])[:, None]*Y) for a in range(4)]; idx = [4*s.sim[k]+a for a in range(4)]; tag = 'blade'
                    else: q = [np.interp(W[:, 2], case.z, t) for t in case.tower]; f = [np.outer(q[0], (1, 0, 0)), np.outer(q[1], (1, 0, 0)), np.outer(q[0], (0, 1, 0)), np.outer(q[1], (0, 1, 0))]; idx = range(4); tag = 'tower'
                    if max(np.abs(x).max() for x in f) < .004: continue
                    if o.data.users > 1: o.data = o.data.copy()
                    o.shape_key_add(name='rest', from_mix=False); inv = np.linalg.inv(A[:3, :3])
                    for a, d in enumerate(f): key = o.shape_key_add(name=f's{a}', from_mix=False); key.slider_min = -10; key.slider_max = 10; key.data.foreach_set('co', (P+d@inv.T).astype(np.float32).ravel())
                    s.keys.append((o, tag, list(idx))); m += 1
                n += 1
        for L in G_.values():
            for o in L:
                o.cycles.use_deform_motion = False
                if o.parent is None: o.cycles.use_motion_blur = False
        print('rig:', n, 'objects,', m, 'bend', flush=True)
    def where(s, t):
        """the matrices that move the parts, seconds into the case"""
        q = s.case.at(t); R = s.R; ry, rx = q['lean']; top = Matrix.Translation((q['top'][0], q['top'][1], 0)) @ Matrix.Translation(TOP) @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Translation(-TOP); turn = top @ R @ Matrix.Rotation(q['azimuth'], 4, 'X') @ R.inverted(); out = {'top': top, 'rotor': turn, 'cage': top @ R @ Matrix.Rotation(q['azimuth']*s.cage, 4, 'X') @ R.inverted()}
        for k in '123': B = s.axis[k]; out['blade_'+k] = turn @ B @ Matrix.Rotation(-q['pitch'], 4, 'Z') @ B.inverted()
        return out, q
    def pose(s, t, shutter=0.):
        """stands the machine as computed at t; the shutter (seconds) is open round it"""
        S = bpy.context.scene; steps = ((0, -shutter/2), (1, 0.), (2, shutter/2)) if shutter else ((1, 0.),); last = {}
        for f, d in steps:
            M, q = s.where(t+d)
            for k, m in M.items():
                e = s.e[k]; l, r, _ = m.decompose()
                if k in last and last[k].dot(r) < 0: r.negate()
                last[k] = r; e.location = l; e.rotation_quaternion = r
                if shutter: e.keyframe_insert('location', frame=f); e.keyframe_insert('rotation_quaternion', frame=f)
            b = q['blade'].ravel()
            if f != 1: continue                          # blades and tower bend far less than a pixel while the shutter is open: only the turning is blurred
            for o, tag, idx in s.keys:
                kb = o.data.shape_keys.key_blocks
                for a, i in enumerate(idx):
                    kb[a+1].value = float(b[i] if tag == 'blade' else q['tower'][i])
        if shutter:
            S.render.use_motion_blur = True; S.render.motion_blur_shutter = 1.
            if not getattr(s, 'straight', 0):            # straight lines between the three moments
                for A in bpy.data.actions:
                    for c in A.fcurves:
                        for p in c.keyframe_points: p.interpolation = 'LINEAR'
                bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; s.straight = 1
        S.frame_set(1); bpy.context.view_layer.update(); return s.case.at(t)
