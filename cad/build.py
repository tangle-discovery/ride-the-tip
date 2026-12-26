#!/usr/bin/env python
"""python cad/build.py [--only glb,step,mass,csv,check,...] [--scale-check] [--set rotor_diameter=200000 ...]"""
import sys, time, argparse, pathlib, warnings
warnings.filterwarnings('ignore')
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); OUT = HERE/'out'
from build123d import *
import numpy as np
from params import make
from assembly import all_parts, frames, world_loc
import gltf_out

EXTERIOR = ('shell_ss', 'shell_ps', 'spinner', 'gen_rotor_rim', 'nacelle_cover_upper', 'nacelle_cover_lower', 'radiator', 'radiator_post', 'met_mast', 'tower_section_1', 'tower_section_2', 'tower_section_3', 'tower_section_4',
            'tower_door', 'transition_piece', 'monopile', 'external_platform', 'platform_rail', 'boat_landing')
def glb(P, N, ps, path, coarse=1.):
    import pagemesh; light = pagemesh.table(P); G = gltf_out.GLB(); ids = {None: G.node('machine', None, None, rotation=[-2**-.5, 0, 0, 2**-.5])}; rows = []
    for n in N.values(): ids[n.name] = G.node(n.name, ids[n.parent], n.loc)
    for p in ps:
        if p.mesh == 'skip': continue
        before = len(G.bin)
        V, F, Nn, UV = light[p.name]() if p.name in light else p.mesh() if p.mesh else gltf_out.tessellate(p.solid(), p.tol*coarse, (.5 if p.qty < 20 else .9)*min(coarse, 1.7)**.5)
        m = G.mesh(p.name, V, F, Nn, UV, p.material, p.qty > 1)
        for fr, nm in frames(p): G.attach(nm, ids[fr], m, p.at)
        rows.append((len(G.bin)-before, p.name, len(V), len(F), p.qty))
    size = G.save(path); rows.sort(reverse=True)
    tri = sum(r[3]*r[4]*len(frames(next(p for p in ps if p.name == r[1]))) for r in rows); dc = sum(len(frames(next(p for p in ps if p.name == r[1]))) for r in rows)
    glb.stats = f'{size/1e6:.2f} MB, {tri/1e3:.0f} thousand triangles with all copies, {dc} draw calls'; print(f'{path}: {glb.stats}'); return size, rows

def nodes_md(P, N, ps, path, size):
    L = ['# Nodes in machine.glb', '', f'{glb.stats}. Written by `cad/build.py`; do not edit.', '',
     'Units are metres. The root node `machine` is rotated -90 degrees about X, so the scene is y-up as glTF requires while **every node below it keeps the CONTRACT frame** (x downwind, y left, z up).',
     'Each part is a node with a clean pivot; its geometry sits in a child called `<name>.mesh`, which carries the scale that undoes vertex quantisation. Move, hide or re-material the named node (`getObjectByName(name)`), never the `.mesh` child.',
     'Repeated parts (bolts, rollers, magnets, coils) are one node with GPU instancing (`InstancedMesh` in three.js). Materials are named; there are no textures. Only the blade shells, caps and webs have UVs: u along the arc, v = span fraction. For the rest use triplanar mapping in the node frame.',
     'Blade shells have 46 span stations so they can be bent in a vertex shader using v (or z / blade length).', '', '## Moving frames', '', '| node | parent | pivot in world, m (x, y, z) | what |', '|---|---|---|---|']
    for n in N.values():
        p = world_loc(N, n.name).position; L.append(f'| `{n.name}` | `{n.parent or "machine"}` | {p.X/1000:.3f}, {p.Y/1000:.3f}, {p.Z/1000:.3f} | {n.what} |')
    import drivetrain, math; B = drivetrain.bearing_geom(P); c1, c2 = (1+B['d1']/2/B['pr'])/2, (1+B['d2']/2/B['pr']*math.cos(math.radians(B['beta'])))/2
    L += ['', f'Rolling: the outer rings turn, the inner rings stand still, so without slip a roller set turns at (1 + d cos(contact angle)/pitch diameter)/2 of rotor speed: {c1:.3f} for `cage_1`, {c2:.3f} for `cage_2`. Rollers are instanced and do not spin about their own axes.', '', '## Parts', '', '| node | on frame | copies | material | what |', '|---|---|---|---|---|']
    for p in sorted(ps, key=lambda p: p.group):
        if p.mesh == 'skip': continue
        fr = frames(p); nm = fr[0][1] if len(fr) == 1 else f'b1_{p.name}`, `b2_{p.name}`, `b3_{p.name}'
        L.append(f'| `{nm}` | `{p.node if len(fr) == 1 else p.node+"_1..3"}` | {p.qty} | {p.material} | {p.what} |')
    path.write_text('\n'.join(L)+'\n')

def solids(ps, log=print):
    """build every solid; returns names that failed or are not valid"""
    bad = []
    for p in ps:
        t = time.time()
        try:
            s = p.full()
            if not s.is_valid or s.volume <= 0 or len(s.solids()) < 1: bad.append(p.name); log('  INVALID', p.name)
        except Exception as e: bad.append(p.name); log('  FAILED', p.name, repr(e)[:200])
        if time.time()-t > 20: log(f'  {p.name} took {time.time()-t:.0f} s')
    return bad

VARIANTS = [dict(rotor_diameter=200000.), dict(hub_height=130000.), dict(pole_pairs=80), dict(rotor_diameter=280000., hub_height=170000., pole_pairs=120)]
def scale_check(which=None):
    """rebuild everything at other main dimensions: solids valid, page model written, drawings drawn"""
    import tempfile, drawings, json
    f = HERE/'.cache/scale.json'; ok = True; res = json.loads(f.read_text()) if f.exists() else {}
    for i, v in enumerate(VARIANTS):
        if which is not None and i != which: continue
        t = time.time(); P = make(**v); N, ps, b = all_parts(P); bad = solids(ps)
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d); size, _ = glb(P, N, [p for p in ps if p.name not in bad], d/'m.glb'); drawings.all_sheets(P, d/'dr')
        r = res[str(i)] = dict(set=v, parts=len(ps), bad=bad, glb_MB=round(size/1e6, 2), seconds=round(time.time()-t), blade_m=round(P.blade_len/1000, 1), poles=P.poles, slots=P.slots, gen_length_mm=round(P.gen_length), tower_top_m=round(P.tt_z/1000, 1), power_MW=round(P.rated_power_MW, 2))
        print('PASS' if not bad else 'FAIL', r, flush=True); ok &= not bad; f.write_text(json.dumps(res))
        [q.unlink() for q in (HERE/'.cache').glob('*.alt*.bin')]
    (OUT/'scale_check.md').write_text('# Resizing\n\nWritten by `python cad/build.py --scale-check`: every solid rebuilt and tested, page model and drawings written. Strength is **not** checked at the new size.\n\n| change | parts | not valid | blade m | tower top m | poles / slots | stack mm | MW |\n|---|---|---|---|---|---|---|---|\n'+''.join(f"| {', '.join(f'{k} = {x:g}' for k, x in r['set'].items())} | {r['parts']} | {', '.join(r['bad']) or 'none'} | {r['blade_m']} | {r['tower_top_m']} | {r['poles']} / {r['slots']} | {r['gen_length_mm']} | {r['power_MW']} |\n" for _, r in sorted(res.items())))
    return ok

STAGES = ('solids', 'glb', 'csv', 'drawings', 'tolerances', 'dxf', 'step', 'print', 'assembly', 'clash')
if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Rebuild the CAD. Without options: everything but the interference check (--only clash). Solids are kept in cad/.cache and reused until a source file changes.')
    ap.add_argument('--only', default='', help='comma list of '+', '.join(STAGES)); ap.add_argument('--scale-check', nargs='?', const='all', help='rebuild at four other sizes (or give one index 0 to 3)')
    ap.add_argument('--set', nargs='*', default=[], metavar='name=value', help='for example rotor_diameter=200000 hub_height=130000 pole_pairs=80'); a = ap.parse_args()
    if a.scale_check: sys.exit(0 if scale_check(None if a.scale_check == 'all' else int(a.scale_check)) else 1)
    import export, check, subprocess
    P = make(**{k: float(v) for k, v in (s.split('=') for s in a.set)}); OUT.mkdir(exist_ok=True); t = time.time(); want = a.only.split(',') if a.only else STAGES[:-1]      # the interference check takes far longer than all the rest: ask for it
    N, ps, b = all_parts(P); light = set(want) <= {'dxf', 'drawings', 'tolerances'}; bad = [] if light or want == ['step'] else solids(ps)      # these stages need no solids, or build them one by one
    if not light and want != ['step']: print(f'{len(ps)} parts, {len(bad)} not valid, {time.time()-t:.0f} s', flush=True)
    if 'glb' in want: glb(P, N, [p for p in ps if p.name in EXTERIOR], OUT/'exterior.glb', 3.); ext = glb.stats; size, rows = glb(P, N, ps, OUT/'machine.glb'); glb.stats += f'. `exterior.glb` has the same node names but only what is seen from outside: {ext}'; nodes_md(P, N, ps, OUT/'nodes.md', size); assert size < 2.5e6, 'page model over 2.5 MB'; print(*rows[:12], sep='\n'); print('most triangles', sorted(((r[3]*r[4]*len(frames(next(p for p in ps if p.name == r[1]))), r[1]) for r in rows), reverse=True)[:12])
    if 'csv' in want: M = check.masses(ps); export.parts_csv(P, ps, M, HERE.parent/'parts.csv'); export.mass_md(P, ps, M, OUT/'mass.md'); import claims; claims.write(P, ps, M)
    if 'tolerances' in want: subprocess.run([sys.executable, str(HERE.parent/'tolerances/stack.py')], check=True, stdout=subprocess.DEVNULL)
    if 'drawings' in want: import drawings; drawings.all_sheets(P)
    if 'dxf' in want: export.dxf(P, OUT)
    if 'step' in want: bad += export.step_parts(P, N, ps, OUT); bad += export.step_check(P, ps, OUT)
    if 'print' in want: export.stl(P, N, ps, OUT)
    if 'assembly' in want: print('assembly STEP bytes, zipped bytes', export.step_assembly(P, N, ps, OUT))
    if 'clash' in want:
        check.clash(P, N, ps); check.blade_layers(P, ps); left = check.report(P, N, ps, OUT/'interference.md'); print(len(left), 'kinds of overlap, see out/interference.md')
    print(f'done in {time.time()-t:.0f} s'); sys.exit(1 if bad else 0)
