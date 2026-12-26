"""Pull the shapes the page draws out of the reference repository (Apache-2.0) into src/shape.json.
Run once:  python3 page/src/extract.py ~/ref/IEA-15-240-RWT"""
import json, sys, yaml, pathlib
import numpy as np
root = pathlib.Path(sys.argv[1]).expanduser()
d = yaml.safe_load(open(root / 'WT_Ontology/IEA-15-240-RWT.yaml'))
c = d['components']; b = c['blade']; os = b.get('outer_shape_bem') or b['outer_shape']; st = b.get('structure') or b['internal_structure_2d_fem']
g = np.linspace(0, 1, 41)
def at(o): return [round(float(v), 5) for v in np.interp(g, o['grid'], o['values'])]
an = {a['name']: a for a in st['anchors']}
ly = {l['name']: l for l in st['layers']}
out = dict(source='IEA-15-240-RWT WT_Ontology/IEA-15-240-RWT.yaml, commit 28ae083', grid=[round(float(x), 5) for x in g])
out['skin'] = at(ly['Shell_skin']['thickness']); out['cap'] = at(ly['Spar_Cap_SS']['thickness'])
out['foam'] = at(ly['TE_SS_filler']['thickness']); out['teu'] = at(ly['TE_reinforcement_SS']['thickness'])
for n in ('web0', 'web1', 'Spar_Cap_SS', 'Spar_Cap_PS'):
    out[n] = [at(an[n]['start_nd_arc']), at(an[n]['end_nd_arc'])]
def st_(o): return [[round(z, 3), round(v, 6)] for z, v in zip(o[0], o[1])]
def tube(t):
    s = t['structure']; z = t['reference_axis']['z']['values']
    return dict(z=z, d=t['outer_shape']['outer_diameter']['values'], t=s['layers'][0]['thickness']['values'])
out['tower'] = tube(c['tower']); out['monopile'] = tube(c['monopile'])
out['drivetrain'] = json.loads(json.dumps(c['drivetrain'], default=str)); out['hub'] = c['hub']
json.dump(out, open(pathlib.Path(__file__).parent / 'shape.json', 'w'), separators=(',', ':'))
print({k: (v if not isinstance(v, (list, dict)) else '...') for k, v in out.items()}); print(out['tower'], out['monopile'])
