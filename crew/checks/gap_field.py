"""Field run for a wider gap: how much more current the rated torque takes at 12 mm than at 10.     on the farm: python crew/checks/gap_field.py     (two machines, one after the other)     short: coarse mesh, the same way to the end, writes gap_field_short.json only
The field model of analysis/generator/magnetics.py, current on the torque axis. Gap 10 as published; gap 12 with the whole stator iron 2 mm further in, rotor and magnets untouched. The wave formula behind crew/checks/heat_road.py says 4 percent. Ends itself if the torque at gap 10 is more than 3 percent off the stored run (coarse mesh there is this one). Nothing here has been built."""
import json, sys; from pathlib import Path
A = Path(__file__).resolve().parents[2]/'analysis'; sys.path[:0] = [str(A/'generator'), str(A)]
import numpy as np, magnetics as G; from magnetics import R, Machine, TRATED; import ngsolve; ngsolve.SetNumThreads(1)
D0 = json.loads((A/'generator/results_magnetics.json').read_text())['data']; sg = D0['sign']; T0 = D0['torque']['coarse']/D0['Trated']; o = {}; SHORT = 'short' in sys.argv[1:]; MESH = dict(h=2., order=2) if SHORT else {}; KEEP = dict(R); ST = [k for k in ('yi', 'si', 'so', 'op', 'st') if k in R]; print('radii', KEEP, flush=True)
for nm, d in (('gap 10', 0.), ('gap 12, stator 2 mm further in', .002)):
    R.update(KEEP); R.update({k: KEEP[k]-d for k in ST}); m = Machine(**MESH); m.solve(); dax, lam = m.dqangle(); q = dax+sg*np.pi/2; ni = D0['NI']; m.solve(ni, q); t = abs(m.torque()); r = dict(linkage=float(lam), torque_at_published_current=float(t/TRATED))
    print(nm, r, flush=True)
    if not d and abs(t/TRATED/T0-1) > .03: print('STOP: torque at gap 10 does not repeat the stored run', t/TRATED); break
    for _ in range(3): ni *= TRATED/t; m.solve(ni, q); t = abs(m.torque())
    r.update(current_for_rated_torque=float(ni/D0['NI']), torque_reached=float(t/TRATED)); o[nm] = r; print(nm, r, flush=True)
if len(o) == 2: a, b = o.values(); o['current at 12 over current at 10'] = b['current_for_rated_torque']/a['current_for_rated_torque']; o['torque at the same current'] = b['torque_at_published_current']/a['torque_at_published_current']; print(o, flush=True); Path(__file__).with_name('gap_field_short.json' if SHORT else 'gap_field.json').write_text(json.dumps(o, indent=1)+'\n')
