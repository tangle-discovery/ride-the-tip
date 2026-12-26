"""Pull the blade structure out of the reference turbine definition into cad/data/blade_structure.json,
so that the CAD stands alone. Run once: python cad/extract_reference.py PATH/TO/IEA-15-240-RWT"""
import json, sys, pathlib, yaml
root = pathlib.Path(sys.argv[1])
b = yaml.safe_load(open(root/'WT_Ontology/IEA-15-240-RWT.yaml'))['components']['blade']
st = b['structure']; out = {'source': 'IEA-15-240-RWT WT_Ontology/IEA-15-240-RWT.yaml, commit 28ae083f, Apache-2.0', 'anchors': {}, 'layers': {}}
o = b['outer_shape']
for k in ('chord', 'twist', 'section_offset_y', 'rthick'): out[k] = o[k]
out['prebend'] = b['reference_axis']['x']; out['span'] = b['reference_axis']['z']; out['root'] = st['root']
for a in st['anchors']:
    out['anchors'][a['name']] = {h: a[h] for h in ('start_nd_arc', 'end_nd_arc') if isinstance(a.get(h), dict) and 'values' in a[h]}
for l in st['layers']: out['layers'][l['name']] = {'material': l['material'], 'thickness': l['thickness']}
def r(x):
    if isinstance(x, float): return float(f'{x:.6g}')
    if isinstance(x, dict): return {k: r(v) for k, v in x.items()}
    return [r(v) for v in x] if isinstance(x, list) else x
json.dump(r(out), open(pathlib.Path(__file__).parent/'data/blade_structure.json', 'w'))
