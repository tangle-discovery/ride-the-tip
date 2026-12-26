"""Puts renewed load series in the place of the old ones and says what moved.   python take_loads.py FOLDER [write]      FOLDER: what make_loads.mjs, stops.mjs, still.mjs, top_motion.mjs and ring_moment.mjs wrote on the farm
Without 'write' it only compares. Everything is taken together or not at all: moments of one core with stops of another would mean nothing."""
import sys, json, gzip, shutil, csv, io; from pathlib import Path; import numpy as np
AN = Path(__file__).resolve().parents[1]; NEW = Path(sys.argv[1]); OLD = AN / 'loads'; go = 'write' in sys.argv
def read(p):
    r = list(csv.reader(io.StringIO(gzip.open(p, 'rt').read()))); i = next(k for k, q in enumerate(r) if 't_s' in q[0]); return r[i], np.array([[float(x) for x in q] for q in r[i + 1:]])
a, b = (json.loads((d / 'index.json').read_text()) for d in (OLD, NEW)); fa, fb = ({r['file']: r for r in q['runs']} for q in (a, b)); missing = sorted(set(fa) - set(fb)) + [f for f in fb if not (NEW / f).exists()]; broken = [f for f, r in fb.items() if r.get('broken') and not fa.get(f, {}).get('broken')]
need = [q for q in ('stops.json', 'still.json', 'top_motion.json', *[f'ring_{c}.json' for c in ('dlc61_U50', 'dlc13_U10', 'dlc13_U12', 'dlc13_U14', 'dlc13_U18', 'dlc13_U24')]) if not (NEW / q).exists()]
print('sources before', a.get('sources')); print('sources now   ', b.get('sources')); print('missing', missing + need, 'newly broken', broken)
big = {}
for f in fb:
    if f not in fa or f in missing: continue
    (h, x), (g, y) = read(OLD / f), read(NEW / f); assert h == g, f
    for j, c in enumerate(h):
        if j < 2: continue
        for w, z in ((0, x), (1, y)): big.setdefault((fb[f]['dlc'], c), [[0, 0], [[], []]]); q = big[fb[f]['dlc'], c]; q[0][w] = max(q[0][w], float(np.abs(z[:, j]).max())); q[1][w].append(float(z[:, j].std()))
for (k, c), (m, s) in big.items(): print(f'{k:8} {c:16} largest {m[0]:11.4g} -> {m[1]:11.4g} x {m[1]/max(m[0],1e-9):.2f}   swing {np.mean(s[0]):10.4g} -> {np.mean(s[1]):10.4g} x {np.mean(s[1])/max(np.mean(s[0]),1e-9):.2f}')
ring = {'z': 106, 'runs': {}}
for q in NEW.glob('ring_*.json'): d = json.loads(q.read_text()); ring['z'] = d['z']; ring['runs'] |= d['runs']
o = json.loads((AN / 'support/ring_moment.json').read_text())['runs']; print('ring at 106 m', {k: (round(o.get(k, {}).get('ring', 0) / 1e6), round(v['ring'] / 1e6)) for k, v in ring['runs'].items()})
if go:
    assert not missing and not need, 'not complete: nothing taken'
    for f in [*fb, 'index.json']: shutil.copy(NEW / f, OLD / f)
    for q in ('stops.json', 'still.json', 'top_motion.json'): shutil.copy(NEW / q, AN / 'strength' / q)
    (AN / 'support/ring_moment.json').write_text(json.dumps(ring, indent=1)); print('taken')
