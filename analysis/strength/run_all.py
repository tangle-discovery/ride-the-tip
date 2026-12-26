#!/usr/bin/env python3
"""Runs every calculation of this folder and writes analysis/load_path.json and the table in analysis/README.md.   python analysis/strength/run_all.py"""
import sys, json, time, fnmatch, concurrent.futures; from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import base, geo
CHAPTERS = ['line', 'turning_line', 'nacelle_line', 'standing_line', 'outside_line', 'people_line', 'danger_line', 'gearbox_hoist', 'rest_line', 'idle']
PATH = ['blade', 'pitch', 'hub', 'shaft', 'main bearings', 'nose', 'magnets', 'rim', 'disc', 'stator', 'brake', 'rotor lock', 'bedplate', 'yaw', 'main frame', 'deck', 'machines', 'crane', 'roof', 'cover', 'tower', 'transition', 'pile', 'outside', 'people', 'cables', 'assembly']
MISSING = 'could not be computed'
def plain(t):
    """a path from the build folder or the repository on, never the whole one: this text is published"""
    for full, short in ((geo.CREW, 'BUILD'), (HERE.parents[1], '.'), (Path.home(), '~')): t = t.replace(str(full), short)
    return t
def load():
    for c in CHAPTERS:
        if (HERE / f'{c}.py').exists(): __import__(c)
def compute():
    """[(record)] of every kind, computed ones run now"""
    load(); o = []
    for k in base.KINDS:
        t = time.time(); e = {}
        try: r = k['f']()
        except Exception as x: r = dict(util=None, limit='', value=plain(f'{MISSING}: {type(x).__name__}: {x}')[:300], numbers={})
        n = dict(r['numbers']); note = n.pop('note_', None); f = n.pop('file', None)
        o.append(dict(id=k['id'], title=k['title'], where=k['where'], parts=k['parts'], load=dict(case=k['case'], source=k['source'], values={a: n[a] for a in ('moment', 'thrust', 'torque', 'force', 'load', 'pull', 'shear', 'wind', 'mass', 'side', 'reaction', 'pressure', 'yawing') if a in n}), standard=k['std'], calculation=k['file'] + (f', {f}' if f and f != k['file'] else ''), utilisation=None if r['util'] is None else round(r['util'], 3), limit=r['limit'], result=r['value'], verdict='not computed' if r['util'] is None else 'holds' if r['util'] <= 1 else 'fails', numbers=n, **({'simplified': note} if note else {}), seconds=round(time.time() - t, 1)))
    for k in base.EYE: o.append(dict(id=k['id'], title=k['title'], where=k['where'], parts=k['parts'], load=dict(case=k['case']), verdict='by eye', reason=k['why']))
    return o
def cover(rec):
    """which parts are named by nobody"""
    n = geo.names('*'); hit = {}; dead = []
    for k in rec:
        m = geo.names(*k['parts']); k['part_kinds'] = len(m); k['pieces'] = geo.count(*k['parts']) if m else 0
        if not m: dead.append(k['id'])
        for q in m: hit.setdefault(q, []).append(k['id'])
    rest = [q for q in n if q not in hit]; idle = set()
    for g, why in base.NOT: idle |= set(geo.names(*g))
    return [q for q in rest if q not in idle], dead, len(idle & set(rest)), len(n)
def gone():
    """names that a sum or a row by eye asks for and that no builder draws any more"""
    return {k['id']: d for k in base.KINDS + base.EYE if (d := [g for g in k['parts'] if g[0] != '-' and not geo.names(g)])}
if __name__ == '__main__':
    t = time.time(); R = compute(); left, dead, idle, n = cover(R)
    print('slowest:', ', '.join(f"{k['id']} {k['seconds']}" for k in sorted(R, key=lambda k: -k.get('seconds', 0))[:14])); [k.pop('seconds', None) for k in R]
    json.dump(dict(what='every kind of part that carries load, along the path of the force: load, calculation, utilisation (1 = at the limit) and verdict. Written by analysis/strength/run_all.py from the parts as drawn; nothing here has been built', part_kinds=n, carrying_nothing=idle, unnamed=left, kinds=R), open(HERE.parent / 'load_path.json', 'w'), indent=1, default=float)
    c = {v: sum(k['verdict'] == v for k in R) for v in ('holds', 'fails', 'by eye', 'not computed')}; print(c, 'part names', n, 'idle', idle, 'unnamed', len(left), 'without parts', dead, f'{time.time()-t:.0f} s')
    import table; table.write(R, c, n, idle, left); table.changes(R); table.claims(R)
    bad = [k['id'] for k in R if str(k.get('result', '')).startswith(MISSING)]
    lost = gone()
    if bad: print('FAULT: rows that ended in an error, not in a result: ' + ', '.join(bad))
    if lost: print('FAULT: names asked for that are not among the drawn parts: ' + '; '.join(f'{k}: {" ".join(v)}' for k, v in lost.items()))
    if bad or lost: sys.exit(1)
