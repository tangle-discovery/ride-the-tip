#!/usr/bin/env python3
"""What follows when a size is changed?   python crew/follow.py hub_height=130000 [modules=yaw,tower]      draws no solid, a few minutes
Every builder's file is read twice, at the published size and at the new one: which files stop with an error, how many kinds get a new shape, how many copies come, go or move within their own frame.
A new shape here means: the numbers it is drawn from have changed. Whether the solid is sound shows only when it is built (./make.sh hub_height=130000)."""
import sys, os, json, subprocess, pathlib, tempfile
HERE = pathlib.Path(__file__).resolve().parent; MODULES = ('base', 'hub', 'blade', 'bearing', 'genrotor', 'stator', 'yaw', 'electrical', 'cooling', 'deck', 'cover', 'tower', 'transition')
def read(mods, out):
    sys.path[:0] = [str(HERE.parent/'cad'), str(HERE)]; import importlib.util as u; q = u.spec_from_file_location('crew_build', HERE/'build.py'); B = u.module_from_spec(q); sys.modules['crew_build'] = B; q.loader.exec_module(B)
    globals()['fingerprint'] = B.fingerprint; B.BASEKEY = ''; r = {}; import traceback, lib
    for m in mods:
        try:
            N = B.nodes(B.P); base = B.all_parts(B.P)[1]; ps = base if m == 'base' else B.load(m).parts(B.P, N); r[m] = {}
            for p in ps: r[m][p.name] = (B.key(p, None, None, None) or f'? {p.key}', p.node, [B.C.M(l).round(1).tolist() for l in p.at])
        except Exception as e: t = traceback.extract_tb(e.__traceback__); w = [f for f in t if '/crew/' in f.filename or '/cad/' in f.filename][-1]; r[m] = f'{pathlib.Path(w.filename).name}:{w.lineno} {e!r:.160}'
        pathlib.Path(out).write_text(json.dumps(r)); print('  read', m, os.environ.get('MACHINE') or 'as published', flush=True)
def main():
    a = sys.argv[1:]; mods = next((x[8:].split(',') for x in a if x.startswith('modules=')), MODULES); size = ' '.join(x for x in a if not x.startswith('modules=')); R = []
    with tempfile.TemporaryDirectory() as d:
        for i, s in enumerate(('', size)): f = f'{d}/{i}.json'; subprocess.run([sys.executable, __file__, '--read', f, *mods], env={**os.environ, 'MACHINE': s, 'CREW_DIR': f'{d}/{i}', 'OMP_NUM_THREADS': '1'}, check=False); R.append(json.load(open(f)))
    print(f'\n{size}\n| file | kinds | new shape | same shape, other places or number | come, go | |\n|---|---|---|---|---|---|')
    for m in mods:
        x, y = (q.get(m) for q in R)
        if isinstance(x, str) or isinstance(y, str) or x is None or y is None: print(f'| {m} | | | | | **stops**: {y if isinstance(x, dict) else "already at the published size: "+str(x)} |'); continue
        both = x.keys() & y.keys(); new = [n for n in both if x[n][0] != y[n][0] and not (x[n][0][0] == '?')]; blind = [n for n in both if x[n][0][0] == '?' and x[n][0] != y[n][0]]; moved = [n for n in both if n not in new and x[n][2] != y[n][2]]
        print(f"| {m} | {len(y)} | {len(new)}{f' (+{len(blind)} drawn again)' if blind else ''} | {len(moved)} | +{len(y.keys()-x.keys())} -{len(x.keys()-y.keys())} | {'nothing changes' if not new and not moved and not blind and len(x) == len(y) else 'e.g. '+', '.join(sorted(new+moved)[:4])} |")
if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--read': read(sys.argv[3:], sys.argv[2])
    elif len(sys.argv) > 1: main()
    else: print(__doc__)
