"""data/claims/cad.json"""
import json, pathlib, params, check
R = pathlib.Path(__file__).resolve().parents[1]
def write(P, ps, M):
    c = []; add = lambda i, l, v, u, k, s, n='': c.append(dict(id='cad.'+i, label=l, value=v, unit=u, kind=k, source=s, note=n))
    for r in params.table():
        n = r['note']
        if r['kind'] == 'assumed': n = (n+'. ' if n else '')+'Our design choice; a strength check or a maker\'s catalogue would settle it.'
        add(r['id'], r['id'].replace('_', ' '), r['value'], r['unit'], r['kind'], r['source'], n)
    rows, o = check.table(ps, M)
    for k, d, r, m in rows:
        add('mass.'+k.lower().replace(' ', '_'), f'Mass of {d}, our solids', round(m), 'kg', 'computed', 'cad/check.py + cad/params.py', f'reference {r:.0f} kg, miss {(m/r-1)*100:+.0f}%. '+check.WHY.get(k, ''))
    t = R/'tolerances/results.json'
    if t.exists():
        t = json.loads(t.read_text()); g, s = t['air_gap'], t['root_studs']; src = 'tolerances/stack.py + tolerances/results.json'; w = 'Uses assumed tolerances and an assumed load; see tolerances/README.md'
        add('gap.lost', 'Air gap always lost to magnets and heat', g['always_lost_mm'], 'mm', 'computed', src, w); add('gap.median', 'Typical smallest air gap round the ring', g['smallest_round_the_ring_median_mm'], 'mm', 'computed', src, w); add('gap.worst', 'Air gap with every error at its limit', g['worst_case_mm'], 'mm', 'computed', src, w)
        add('stud.stretch', 'Stretch of a blade-root stud at preload', s['stretch_mm'], 'mm', 'computed', src, w); add('stud.share', 'Share of the outside load a root stud feels while the joint is shut', s['load_factor'], '-', 'computed', src, w+'. analysis/root_joint has the finite-element value')
    (R/'data/claims').mkdir(exist_ok=True); (R/'data/claims/cad.json').write_text(json.dumps(c, indent=1))
