"""STEP, STL, 3MF, DXF and parts.csv"""
import copy, csv, math, pathlib, zipfile
from build123d import *
from assembly import frames, world_loc
from lib import MATERIALS, around
import ezdxf, check, drivetrain, support
HERE = pathlib.Path(__file__).resolve().parent
def col(m): r, g, b = MATERIALS[m][1]; return Color(r, g, b)
def step_parts(P, N, ps, out, log=print):
    """one file per part in its own frame; over 0.3 MB it is zipped. A part whose key has not changed is not written again, so a stopped run can go on"""
    import json, lib, time
    d = out/'step'; d.mkdir(parents=True, exist_ok=True); f = lib.CACHE/'step.json'; done = json.loads(f.read_text()) if f.exists() else {}; want = {p.name for p in ps if p.step}; bad = []
    for q in [*d.glob('*.step'), *d.glob('*.step.zip')]:
        if q.name.split('.')[0] not in want: q.unlink()
    def pack():
        for q in d.glob('*.step'):
            z_ = d/f'{q.name}.zip'; z_.unlink(missing_ok=True)
            if q.stat().st_size > 3e5:
                with zipfile.ZipFile(z_, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z: z.write(q, q.name)
                q.unlink()
    for p in ps:
        if not p.step or (done.get(p.name) == p.key and ((d/f'{p.name}.step').exists() or (d/f'{p.name}.step.zip').exists())): continue
        t = time.time()
        try:
            s = copy.copy(p.full())
            if not s.is_valid: bad.append(p.name); log('  INVALID, not written', p.name, flush=True); continue
            s.label = p.name; s.color = col(p.material); export_step(s, str(d/f'{p.name}.step')); done[p.name] = p.key; f.write_text(json.dumps(done))
        except Exception as e: bad.append(p.name); log('  FAILED', p.name, repr(e)[:160], flush=True)
        if time.time()-t > 15: log(f'  {p.name} {time.time()-t:.0f} s', flush=True)
    pack(); n = [*d.glob('*.step'), *d.glob('*.step.zip')]; log(f'{len(n)} of {len(want)} part files, {sum(q.stat().st_size for q in n)/1e6:.1f} MB; largest', sorted(((round(q.stat().st_size/1e6, 1), q.name) for q in n), reverse=True)[:6], 'failed', bad, flush=True); return bad
def step_assembly(P, N, ps, out):
    """the whole machine in world axes, zipped"""
    groups = {}
    for p in ps:
        if not p.step: continue
        base = p.full()
        for fr, nm in frames(p):
            W = world_loc(N, fr)
            for i, l in enumerate(p.at): q = copy.copy(base).moved(W*l); q.label = nm if p.qty == 1 else f'{nm}_{i+1}'; q.color = col(p.material); groups.setdefault(p.group, []).append(q)
    asm = Compound(label='IEA-15-240-RWT', children=[Compound(label=g, children=c) for g, c in groups.items()])
    f = out/'machine.step'; export_step(asm, str(f)); n = f.stat().st_size
    with zipfile.ZipFile(out/'machine.step.zip', 'w', zipfile.ZIP_DEFLATED) as z: z.write(f, 'machine.step')
    f.unlink(); return n, (out/'machine.step.zip').stat().st_size
PRINT = {'hub_casting': 40, 'bedplate': 40, 'carb_outer': 25, 'carb_inner': 25, 'carb_roller': 25, 'carb_cage': 25, 'srb_outer': 25, 'srb_inner': 25, 'srb_roller': 25, 'main_shaft': 25, 'nose': 25, 'stator_segment': 10, 'stator_frame': 40, 'gen_rotor_disc': 60}
THIN = .7                                                         # mm, thinnest wall of the desk blade: the true trailing edge would be under 0.1 at 1:200
def stl(P, N, ps, out):
    d = out/'print'; d.mkdir(parents=True, exist_ok=True)
    [q.unlink() for q in d.glob('*')]
    for p in ps:
        if p.name in PRINT: k = PRINT[p.name]; s = scale(p.full(), 1/k); export_stl(s, str(d/f'{p.name}_1to{k}.stl'), tolerance=.03, angular_tolerance=.35)
    import trimesh, numpy as np                                  # a desk blade, watertight, 1:200, in one lofted solid
    from blade import Blade, loft_grids
    b = Blade(P); S = np.linspace(0, 1, 40)
    G = np.array([b.at(s, np.linspace(0, 1, 97)[:-1], 0) for s in S]); n, m = G.shape[:2]
    for g_ in G:                                                 # push the two skins apart where they are closer than THIN
        le = g_[m//2]; c = le-(g_[1]+g_[-1])/2; nn = np.array([-c[1], c[0], 0]); nn /= np.linalg.norm(nn); nn *= np.sign((g_[m//4]-g_[m-m//4])@nn)
        for j in range(1, m//2-3):
            h = max(THIN*200-(g_[j]-g_[m-j])@nn, 0)/2; g_[j] += nn*h; g_[m-j] -= nn*h
            if j == 1: g_[0] += nn*h
    V = np.vstack([G.reshape(-1, 3), G[0].mean(0), G[-1].mean(0)])/200; F = []
    for i in range(n-1):
        for j in range(m): a, c, e, f = i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j; F += [(a, c, e), (a, e, f)]
    for j in range(m): F += [(n*m, (j+1) % m, j), (n*m+1, (n-1)*m+j, (n-1)*m+(j+1) % m)]
    t = trimesh.Trimesh(V, F); t.fix_normals(); assert t.is_watertight; t.export(d/'blade_1to200.stl')
    names = ('carb_outer', 'carb_inner', 'carb_roller', 'carb_cage'); q = {p.name: p for p in ps}
    m3 = Mesher()
    for i, nm in enumerate(names): s = scale(q[nm].full(), 1/25); s = s.solids()[0] if hasattr(s, 'solids') else s; s.label = nm; m3.add_shape(s.moved(Location((0, i*130, 0))), linear_deflection=.03, angular_deflection=.3)
    m3.write(str(d/'carb_bearing_1to25.3mf'))
def dxf(P, out):
    d = out/'dxf'; d.mkdir(parents=True, exist_ok=True)
    def new(): doc = ezdxf.new('R2010', setup=True); doc.units = ezdxf.units.MM; [doc.layers.add(n, color=c) for n, c in (('CUT', 7), ('HOLES', 1), ('NOTE', 3))]; return doc, doc.modelspace()
    def sector(ms, ri, ro, n):
        """one of n equal ring segments, straddling +X"""
        a = 180/n; r = math.radians(a)
        for q in (ri, ro): ms.add_arc((0, 0), q, -a, a, dxfattribs={'layer': 'CUT'})
        for s in (1, -1): ms.add_line((ri*math.cos(r), s*ri*math.sin(r)), (ro*math.cos(r), s*ro*math.sin(r)), dxfattribs={'layer': 'CUT'})
    # lamination
    doc, ms = new(); sp = 360/P.slots; sw = sp*P.slot_arc; n = P.lam_slots; A = sp*n; pt = lambda r, a: (r*math.cos(math.radians(a-A/2)), r*math.sin(math.radians(a-A/2))); L = {'layer': 'CUT'}
    ar = lambda r, a, b: ms.add_arc((0, 0), r, a-A/2, b-A/2, dxfattribs=L)
    ar(P.r_yoke_i, 0, A); ms.add_line(pt(P.r_yoke_i, 0), pt(P.r_stator_o, 0), dxfattribs=L); ms.add_line(pt(P.r_yoke_i, A), pt(P.r_stator_o, A), dxfattribs=L); a0 = 0
    for i in range(n):
        c = (i+.5)*sp; ar(P.r_stator_o, a0, c-sw/2); ar(P.r_slot_i, c-sw/2, c+sw/2)
        for a in (c-sw/2, c+sw/2): ms.add_line(pt(P.r_slot_i, a), pt(P.r_stator_o, a), dxfattribs=L)
        a0 = c+sw/2
    ar(P.r_stator_o, a0, A); doc.saveas(d/'stator_lamination_segment.dxf')
    # flange, whole ring
    f = support.flange_dims(P, P.tower_od[0], P.tower_t[0], P.tower_z[0]); doc, ms = new()
    for r in (f['ri'], f['ro']): ms.add_circle((0, 0), r, dxfattribs=L)
    for i in range(f['n']): a = 2*math.pi*i/f['n']; ms.add_circle((f['rb']*math.cos(a), f['rb']*math.sin(a)), (f['d']+6)/2, dxfattribs={'layer': 'HOLES'})
    doc.saveas(d/'tower_base_flange.dxf')
    # brake disc segment, 10 off
    g = P.g; doc, ms = new(); sector(ms, 4640*g, P.r_rotor_o, 10)
    for i in range(10): a = math.radians(-18+3.6*(i+.5)); r = (P.r_rotor_o+P.r_rotor_i)/2; ms.add_circle((r*math.cos(a), r*math.sin(a)), 19*g, dxfattribs={'layer': 'HOLES'})
    doc.saveas(d/'brake_disc_segment.dxf')
    # generator rotor end disc
    doc, ms = new(); [ms.add_circle((0, 0), r, dxfattribs=L) for r in (P.shaft_od/2+(P.shaft_fillet+10)*g, P.r_rotor_o)]
    for n_, r, q in ((16, 3550*g, 430*g), (96, 1900*g, 27*g)):
        for i in range(n_): a = 2*math.pi*i/n_; ms.add_circle((r*math.cos(a), r*math.sin(a)), q, dxfattribs={'layer': 'HOLES'})
    doc.saveas(d/'generator_rotor_disc.dxf')
def parts_csv(P, ps, M, path):
    with open(path, 'w', newline='') as f:
        w = csv.writer(f); w.writerow('part,qty,material,process,located_by,held_by,access,mass_each_kg,mass_total_kg,kind,group,what'.split(','))
        for p in ps: n = p.qty*len(frames(p)); w.writerow([p.name, n, p.material, p.process, p.located_by, p.held_by, p.access, f'{M[p.name]/n:.4g}', f'{M[p.name]:.0f}', p.kind, p.group, p.what])
def mass_md(P, ps, M, path):
    rows, o = check.table(ps, M); L = ['# Mass against the reference', '', 'Written by `cad/build.py`. Reference: Nacelle Mass Properties and Overview sheets of the published workbook, tonnes. Ours: volume of the solids, bolt holes cut, times density (computed; many wall thicknesses are assumed).', '', '| group | reference t | ours t | miss | why |', '|---|---|---|---|---|']
    for k, d, r, m in rows: L.append(f'| {d} | {r/1000:.1f} | {m/1000:.1f} | {(m/r-1)*100:+.0f}% | {check.WHY.get(k, "")} |')
    nac = [k for k in check.REF if k not in ('Blades', 'Hub_System', 'Tower', 'Monopile', 'Transition piece')]; R = {k: (r, m) for k, d, r, m in rows}
    a, b = (sum(R[k][i] for k in nac) for i in (0, 1)); L.append(f'| **nacelle rows together** | **{a/1000:.1f}** | **{b/1000:.1f}** | **{(b/a-1)*100:+.0f}%** | |')
    L += ['', f'Parts the reference does not list separately (root steel, shaft sleeves and studs, crane, cables, ladders, seals): {o/1000:.1f} t.']; path.write_text('\n'.join(L)+'\n'); return rows
def step_check(P, ps, out, log=print):
    """read every part file back: one or more valid solids, same volume as the CAD"""
    import tempfile
    d = out/'step'; bad = []; n = 0
    for p in ps:
        if not p.step: continue
        q = d/f'{p.name}.step'
        try:
            with tempfile.TemporaryDirectory() as t:
                if not q.exists(): zipfile.ZipFile(d/f'{p.name}.step.zip').extractall(t); q = pathlib.Path(t)/f'{p.name}.step'
                s = import_step(str(q))
            a, b = sum(z.volume for z in s.solids()), sum(z.volume for z in p.full().solids()); n += 1
            if abs(a/b-1) > 1e-3: a, b = check.volume(p, s), check.volume(p)      # finer integration before calling it a fault
            if abs(a/b-1) > 1e-3 or not all(z.is_valid for z in s.solids()): bad.append(p.name); log(f'  {p.name}: read back {a/1e9:.4f} m3, CAD {b/1e9:.4f} m3, valid {[z.is_valid for z in s.solids()][:3]}', flush=True)
        except Exception as e: bad.append(p.name); log('  ', p.name, repr(e)[:160], flush=True)
    log(f'{n} part files read back, {len(bad)} wrong {bad}'); return bad
