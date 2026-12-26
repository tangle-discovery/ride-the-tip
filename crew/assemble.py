"""Put the latest good build of every module together: crew/slot python crew/assemble.py [N]
-> ~/scratch/crew/now/{closed,open}: parts.json (every record with `group`), links to the meshes, frames.json (node matrices, metres). With a round number N the table of pieces goes to crew/ROUNDS.md.
A module that has never been built is drawn from the base (what cad/ has). Names become group__name only where two modules use the same one."""
import sys, ast, json, os, pathlib, time
R = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))); MOD = R/'mod'
def main(rnd=None):
    tab = {}; gone = set()                                       # parts of cad/ that a built module draws better
    for f in pathlib.Path(__file__).resolve().parent.glob('*.py'):
        if not (MOD/f.stem/'closed'/'parts.json').exists() and not (MOD/f.stem/'open'/'parts.json').exists(): continue
        for n in ast.parse(f.read_text()).body:
            if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'REPLACES':
                gone |= set(eval(compile(ast.Expression(n.value), str(f), 'eval'), {'__builtins__': {}}))
    lost = [f'{d.name}.{x[0]} ({how})' for d in sorted(MOD.iterdir()) for how in ('closed', 'open') if (d/how/'sum.json').exists() for x in json.loads((d/how/'sum.json').read_text()).get('bad', [])]
    if lost and not os.environ.get('PARTIAL'): sys.exit(f'not put together, these parts could not be drawn: {", ".join(lost[:12])}. PARTIAL=1 does it all the same, for trials only')
    for how in ('closed', 'open'):
        out = R/'now'/how; out.mkdir(parents=True, exist_ok=True); res = []; seen = set(); keep = {'parts.json', 'frames.json'}
        for d in sorted(MOD.iterdir()):
            f = d/how/'parts.json'
            if not f.exists(): continue
            for r in json.loads(f.read_text()):
                if d.name == 'base' and r['part'] in gone and any((MOD/m.stem/how/'parts.json').exists() for m in [MOD/r['group']]): continue
                src = d/how/(r['name']+'.npz')
                if r['name'] in seen: r['name'] = f"{d.name}__{r['name']}"
                seen.add(r['name']); l = out/(r['name']+'.npz'); keep.add(l.name)
                t = str(src)
                if not l.is_symlink() or os.readlink(l) != t: l.unlink(missing_ok=True); l.symlink_to(t)
                res.append(r)
                if how == 'closed': k = tab.setdefault(r['group'], [0, 0]); k[0] += 1; k[1] += r.get('solids', 1)*len(r['matrices'])
        for l in out.iterdir():
            if l.name not in keep: l.unlink()
        (out/'parts.json').write_text(json.dumps(res))
    n = sum(v[1] for v in tab.values()); print(f'{n} pieces of {sum(v[0] for v in tab.values())} kinds: '+', '.join(f'{k} {v[1]}' for k, v in sorted(tab.items(), key=lambda x: -x[1][1])))
    if rnd:
        f = pathlib.Path(__file__).resolve().parent/'ROUNDS.md'; s = f.read_text() if f.exists() else '# Rounds\n\nPieces are closed solids, copies counted. Three blades.\n'
        f.write_text(s+f"\n## Round {rnd}, {time.strftime('%H:%M', time.gmtime())} UTC: {n} pieces, {sum(v[0] for v in tab.values())} kinds\n"+', '.join(f'{k} {v[1]}' for k, v in sorted(tab.items(), key=lambda x: -x[1][1]))+'\n')
main(sys.argv[1] if len(sys.argv) > 1 else None)
