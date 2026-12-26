"""Draws the pulling frame for the sea cables (crew/puller.py) and tests it against transition piece and tower. It is a tool, so it never enters mod/ of the machine, its weight or its pages: its own folder is CREW_DIR/tools/mod/puller.
python crew/puller_test.py            only draws and weighs, here
crew/puller_farm.sh                   draws and tests on the farm, over both hatches, and brings home the log
Left out: what comes after the cables are in (order: the cable's cores, the upper clamp, the riser cables) and the lids of the two hatches with their locks."""
import json, os, pathlib, re, shutil, subprocess, sys
W = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))); T = pathlib.Path(os.environ.get('PULLER_OUT', W/'tools')); H = pathlib.Path(__file__).resolve().parent; FARM = 'FARM_CPUS' in os.environ
LATER = re.compile('^(riser_cable_|riser_gland_|phase_core_|fibre_cable_|armour_ring_|armour_wire|hangoff_resin|hangoff_tag|trefoil_boot|hose_clip_boot|earth_braid|earth_lead|cable_inner_sheath|deck2_hatch_lid|deck2_hatch_lock)')
T.mkdir(parents=True, exist_ok=True); subprocess.run([sys.executable, H/'build.py', 'puller', 'closed'], env={**os.environ, 'CREW_DIR': str(T)}, check=True)
sys.path[:0] = [str(H), str(H.parent/'cad')]; import numpy as np, layout, lib, puller
d = T/'mod/puller/closed'; w = {}
for p in json.loads((d/'parts.json').read_text()):
    z = np.load(d/(p['name']+'.npz')); Q = z['V'].astype(float)[z['F']]; w[p['name']] = abs(np.einsum('ij,ij->i', Q[:, 0], np.cross(Q[:, 1], Q[:, 2])).sum()/6)*lib.MATERIALS[p['material']][0]*p['fill']*len(p['matrices'])
own = sum(v for k, v in w.items() if not k.startswith(('puller_cable', 'puller_head', 'puller_swivel', 'puller_socket'))); print(f'frame with winch and rope {own:.0f} kg:', {k: round(v) for k, v in w.items() if v > 1})
for k, (a, b) in puller.strength(own).items(): print(f'{k:66s} {a:8.1f}'+(f' of {b:7.1f}  {a/b:.0%}' if b else ''))
if not FARM: print('drawn; the test runs on the farm: crew/puller_farm.sh'); sys.exit(0)
F = T/'fit'; shutil.rmtree(F, ignore_errors=True); (F/'mod').mkdir(parents=True); (F/'mod/puller').symlink_to((T/'mod/puller').resolve())
for m in ('transition', 'tower'):
    s = (W/'mod'/m/'closed').resolve(); c = F/'mod'/m/'closed'; c.mkdir(parents=True); R = json.loads((s/'parts.json').read_text()); K = [r for r in R if m == 'tower' or not LATER.match(r['name'])]; print(m, 'kinds', len(R), 'left out', sorted(r['name'] for r in R if r not in K))
    for q in s.iterdir():
        if q.name != 'parts.json': (c/q.name).symlink_to(q)
    (c/'parts.json').write_text(json.dumps(K))
RUN = 'import sys, runpy; sys.path.insert(0, sys.argv[1]); import clash; clash.BUILDERS += ("puller",); sys.argv = sys.argv[2:]; runpy.run_path(sys.argv[0], run_name="__main__")'      # fit.py must know the tool only here
sys.exit(subprocess.run([sys.executable, '-c', RUN, str(H), str(H/'fit.py'), 'about=puller', *sys.argv[1:]], env={**os.environ, 'CREW_DIR': str(F)}).returncode)
