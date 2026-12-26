#!/usr/bin/env python3
"""The parts list of the machine from the last whole build of every module:  python crew/parts_list.py    -> crew/PARTS.csv, crew/PARTS-totals.md, crew/PARTS.marks.json      (numpy only, seconds; reads parts.json and the meshes, no CAD)
One row for each kind of part. pieces = closed solids, all copies counted. Box: the part's own axes, not turned to its smallest box. Mass = volume of the closed mesh x density x fill
(fill: how much of the solid is really material, for coils, honeycomb and cabinets drawn full). The mesh is a little smaller than the true round part: bolts read 2 to 5 % light.
size: is the main size published, computed or assumed? From what the builder wrote (kind), from the part of the same name in cad/, or from the table KNOWN below, which names the entries of cad/params.py; else assumed."""
import os, re, json, csv, pathlib, time, ast, fnmatch, zipfile; import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; W = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))); MOD, MEM = W/'mod', W/'cache/parts_list'
OUT = pathlib.Path(os.environ.get('PARTS_DIR', HERE))
MODULES = ('hub', 'blade', 'bearing', 'genrotor', 'stator', 'yaw', 'electrical', 'cooling', 'deck', 'cover', 'tower', 'transition')
def shape_of(npz):
    """volume m3, box mm, is the mesh closed; measured from the first corner of the box, so far-away parts lose no digits"""
    d = np.load(npz); V, F = d['V'].astype(float), d['F']; lo, hi = V.min(0), V.max(0); a, b, c = (V[F[:, i]]-(lo+hi)/2 for i in range(3)); n = np.cross(b-a, c-a)
    A = np.linalg.norm(n, axis=1).sum(); return abs(float(np.einsum('ij,ij->', a, np.cross(b, c)))/6), (hi-lo)*1000, bool(np.linalg.norm(n.sum(0)) < 2e-3*max(A, 1e-12))
KNOWN = [        # kinds whose main size stands in cad/params.py under another name than their own: subsystem, names, entries. The kind of the first entry counts
 ('blade', 'shell_[ps]s inner_skin_* te_uni* le_uni* spar_cap* cap_plank* web_0 web_1 web_skin* web_foam* core_*', 'rotor_diameter root_od root_wall'), ('blade', 'root_stud* root_nut* root_sleeve*', 'stud_n stud_shank sleeve_len'), ('blade', 'root_insert*', 'insert_od insert_len'), ('hub', 'hub_casting', 'hub_diameter hub_wall'),
 ('hub', 'pitch_ring* pitch_ball', 'pb_pcd pb_h pb_ball'), ('bearing', 'main_shaft', 'shaft_od shaft_wall'), ('bearing', 'nose', 'nose_od nose_wall'), ('genrotor', 'magnet_block*', 'r_magnet_i magnet_arc gen_length'), ('genrotor', 'rim_segment', 'r_rotor_o r_rotor_i gen_length'), ('genrotor', 'disc_plate box_skin box_web', 'rotor_disc_t drum_box'), ('genrotor', 'brake_disc_segment*', 'brake_t'),
 ('stator', 'lam_packet* coil_copper* slot_liner* slot_wedge*', 'r_stator_o r_slot_o r_slot_i gen_length'), ('stator', 'stator_disc', 'stator_disc_t'), ('tower', 'tower_shell* tower_section*', 'TOWER_T TOWER_OD'), ('transition', 'pile_can* monopile transition_piece tp_shell* tp_can*', 'PILE_T water_depth')]
def known(g, n, BASE):
    for sub, pat, use in KNOWN:
        if sub == g and any(fnmatch.fnmatch(n, q) for q in pat.split()): u = use.split(); return BASE.get(u[0], 'computed'), use      # TOWER_T, PILE_T are lists of our own sums (analysis/strength/walls_list.py)
def replaces(m):
    """names in cad/ that a builder draws better, read from the text of the file (as crew/pack.py does)"""
    try:
        for n in ast.parse((HERE/f'{m}.py').read_text()).body:
            if isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'REPLACES' for t in n.targets): return set(eval(compile(ast.Expression(n.value), m, 'eval'), {'__builtins__': {}}))
    except Exception as e: print('cannot read what', m, 'replaces:', e)
    return set()
def cad_says():
    """what cad/ says of its parts, read from the text: {part: (file, published / computed / assumed)}"""
    out = {}
    for f in sorted((ROOT/'cad').glob('*.py')):
        t = f.read_text()
        for m in re.finditer(r"\badd\('(\w+)'", t): e = t.find('\n    add(', m.end()); k = re.search(r"kind='(\w+)'", t[m.end():e if e > 0 else len(t)]); out[m[1]] = (f'cad/{f.name}', k[1] if k else 'assumed')
    return out
def crc(npz):
    with zipfile.ZipFile(npz) as z: return ':'.join(f'{i.CRC:08x}' for i in z.infolist() if i.filename in ('V.npy', 'F.npy'))
def materials():
    """density, colour ... of every material, read from the text of cad/lib.py and crew/layout.py"""
    src = (ROOT/'cad/lib.py').read_text(); s = src[src.index('MATERIALS = {')+12:]; MAT = ast.literal_eval(s[:s.index('\n}')+2])
    t = (HERE/'layout.py').read_text(); i = t.index('lib.MATERIALS.update(')+21; MAT.update(ast.literal_eval(t[i:t.index('})', i)+1])); return MAT
def main():
    MAT = materials()
    BASE_ = (ROOT/'cad/params.py').read_text(); SRC = {a: k for a, k in re.findall(r"'(\w+)':\s*\([^'\n]*'[^']*',\s*'(published|computed|assumed)'", BASE_)}
    CAD = cad_says(); MEM.mkdir(parents=True, exist_ok=True); rows = []; mem = MEM/'volumes.json'; vol = json.loads(mem.read_text()) if mem.exists() else {}; new = {}; odd = []; old_fill = MEM/'base.json'; old_fill = {k: v['fill'] for k, v in json.loads(old_fill.read_text())['parts'].items()} if old_fill.exists() else {}      # for a base built before parts.json knew the fill
    built = [d.name for d in sorted(MOD.iterdir()) if (d/'closed/parts.json').exists()]; gone = set().union(*[replaces(b) for b in built if b != 'base']); own = set(); when = 0; todo = []
    for d in sorted(built, key=lambda b: b == 'base'):                                         # cad/'s parts last: what a builder draws again counts once
        j = MOD/d/'closed/parts.json'; when = max(when, j.stat().st_mtime) if d != 'base' else when
        for r in json.loads(j.read_text()):
            if d == 'base' and (r['name'] in gone or r['name'] in own): continue
            own.add(r['name']); todo.append((d, r))
    facts = MOD.parent/'facts.json'; facts = json.loads(facts.read_text()) if facts.exists() else {}            # crew/facts.py: the checked word on where a size comes from
    for mod, r in todo:
        f = MOD/mod/'closed'/f"{r['name']}.npz"
        if not f.exists(): odd.append((r['name'], 'its mesh is just being replaced: not counted')); continue
        k = f"{r['name']}:{crc(f)}"; v = new[k] = vol.get(k) or [x if not isinstance(x, np.ndarray) else x.tolist() for x in shape_of(f)]                  # measured once for each mesh, remembered by its checksum
        n = r.get('part', r['name']); cad = CAD.get(n); copies = len(r['matrices']); r['material'] in MAT or (odd.append((n, f"material {r['material']} unknown: density of painted steel used")), MAT.setdefault(r['material'], MAT['steel_painted'])); pieces = copies*r.get('solids', 1); fill = r.get('fill') or (old_fill.get(n) if mod == 'base' else None) or 1.; mass = v[0]*MAT[r['material']][0]*fill
        size, use = known(r['group'], n, SRC) or (cad[1] if cad else r['kind'] if r.get('kind', 'assumed') in ('published', 'computed') else 'assumed', '')
        q = facts.get(f"{r['group']}.{n}")
        if q: size, use = q['size_source'], use if q['size_source'] == size else ''
        if not v[2]: odd.append((n, 'mesh not closed: mass unsure'))
        rows.append(dict(part=n, subsystem=r['group'], what=r.get('what', ''), material=r['material'], pieces=pieces, copies=copies, box_x_mm=round(v[1][0], 1), box_y_mm=round(v[1][1], 1), box_z_mm=round(v[1][2], 1), mass_each_kg=float(f'{mass:.4g}'), mass_total_kg=float(f'{mass*copies:.5g}'),
                         fill=round(fill, 3), load=q['load'] if q else '', size=size, size_from=use, drawn_by=f'crew/{mod}.py' if mod != 'base' else cad[0] if cad else 'cad/'))
    mem.write_text(json.dumps(new)); order = {m: i for i, m in enumerate(MODULES)}; rows.sort(key=lambda r: (order.get(r['subsystem'], 99), r['subsystem'], -r['mass_total_kg']))
    with open(OUT/'PARTS.csv', 'w', newline='') as f: w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
    from one_machine import marks; (OUT/'PARTS.marks.json').write_text(json.dumps(marks(MOD), indent=1)+'\n')            # which drawing programs these numbers come from
    T = {}
    for r in rows: q = T.setdefault(r['subsystem'], dict(kinds=0, pieces=0, mass=0., big=[], published=0, computed=0, assumed=0)); q['kinds'] += 1; q['pieces'] += r['pieces']; q['mass'] += r['mass_total_kg']; q['big'].append((r['mass_total_kg'], r['part'])); q[r['size']] += 1
    L = ['# Parts list, totals', '', f"Written by `python crew/parts_list.py` from the last whole build of each module (the newest {time.strftime('%H:%M', time.gmtime(when))} UTC; modules with a build of their own: {', '.join(b for b in built if b != 'base')}); the rows are in `PARTS.csv`. Pieces are closed solids, copies counted, three blades.",
         'Mass is volume of the mesh times density. It is calculated, and it is only as good as the wall thicknesses, many of which are assumed.', '', '| subsystem | kinds | pieces | mass, t | heaviest | main size published / computed / assumed, kinds |', '|---|---|---|---|---|---|']
    for g, q in T.items(): L.append(f"| {g} | {q['kinds']} | {q['pieces']:,} | {q['mass']/1000:,.1f} | {', '.join(f'{n} {m/1000:.1f} t' for m, n in sorted(q['big'], reverse=True)[:3])} | {q['published']} / {q['computed']} / {q['assumed']} |")
    L.append(f"| **all** | **{len(rows)}** | **{sum(q['pieces'] for q in T.values()):,}** | **{sum(q['mass'] for q in T.values())/1000:,.0f}** | | {' / '.join(str(sum(q[k] for q in T.values())) for k in ('published', 'computed', 'assumed'))} |")
    if odd: L += ['', '## To look at', ''] + [f'- {a}: {b}' for a, b in odd[:40]]
    (OUT/'PARTS-totals.md').write_text('\n'.join(L)+'\n'); print('\n'.join(L[5:]))
if __name__ == '__main__': main()
