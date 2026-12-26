#!/usr/bin/env python3
"""Opens the STEP files with a CAD kernel that did not write them, and measures parts against the parts list:

    python step/check.py                     every file in step/, 12 parts each, against crew/PARTS.csv
    python step/check.py hub yaw n=40        these files, more parts
    python step/check.py dir=build/step parts=build/PARTS.csv        the files and list of a build of your own

The files are written by Open CASCADE. They are read here by truck (truck-stepio 0.3, written in Rust from nothing, no line of Open CASCADE in it); step/kernel/ holds the small program, built by cargo on the first run (needs Rust and,
that once, the network). The chosen parts go to truck with every line of the file they refer to, unchanged. Each solid is turned into triangles there and its volume and box are taken.
Chosen: the half with the most mass, the rest by lot (always the same lot). Compared: volume with mass / (density x fill) of the list, and the three sides of the box.
Passed: volume within 2 % (5 % for parts under 300 mm, whose mesh in the list is coarse and up to 5 % light), sides within 0.5 % or 3 mm. A part truck cannot read is counted by itself and never as passed; Open CASCADE measures it instead, exactly, against the same list, and it is named as such (step/again.py). One that differs there is a fault like any other.
Over all files the result also goes into step/CHECK.txt, which step/README.md quotes (python crew/export.py readme).
NOT PASSED: a part that differs, a file without a single part measured, or fewer than two thirds of the chosen parts read."""
import csv, gzip, json, os, pathlib, random, re, resource, subprocess, sys, tempfile; from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(ROOT/'crew')); from parts_list import materials
opt = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a); names = [a for a in sys.argv[1:] if '=' not in a]; N = int(opt.get('n', 12)); DIR = pathlib.Path(opt.get('dir', HERE)); LIST = pathlib.Path(opt.get('parts', ROOT/'crew/PARTS.csv'))
GB = int(opt.get('gb', 3)); BIG = int(opt.get('most', 60000))          # entities one part may have
REF = re.compile(r'#(\d+)'); TEXT = re.compile(r"'(?:[^']|'')*'")
def program():
    out = pathlib.Path(os.environ.get('CARGO_TARGET_DIR', HERE/'kernel/target')); exe = out/'release/step-check'; src = HERE/'kernel/src/main.rs'
    if not exe.exists() or exe.stat().st_mtime < src.stat().st_mtime:
        print('building step/kernel ...', flush=True)
        try: subprocess.run(['cargo', 'build', '--release', '--locked', '-q', '--manifest-path', str(HERE/'kernel/Cargo.toml')], check=True)
        except (OSError, subprocess.CalledProcessError) as e: sys.exit(f'NOT PASSED: the second kernel could not be built, nothing was measured ({e}). It needs Rust, https://rustup.rs')
    return exe
def entities(f):
    """number -> text of every entity"""
    t = (gzip.open if f.suffix == '.gz' else open)(f, 'rt', encoding='latin-1').read(); a = t.index('DATA;')+5; assert 'END-ISO-10303-21;' in t[-200:], 'the file ends too early'; E = {}
    for m in re.finditer(r"\s*#(\d+)\s*=\s*((?:[^';]|'(?:[^']|'')*')*);", t[a:]): E[int(m[1])] = m[2]
    return t[:a], E
refs = lambda s: [int(x) for x in REF.findall(TEXT.sub("''", s))]
kind = lambda s: re.match(r'\s*\(?\s*(\w+)', s)[1]
def solids(E):
    """name of a part -> [(outer shell, [shells of its hollows]), ...]"""
    K = {}; [K.setdefault(kind(s), []).append(i) for i, s in E.items()]; out = {}
    for i in K.get('SHAPE_DEFINITION_REPRESENTATION', ()):
        pds, rep = refs(E[i])[:2]; pd = refs(E[pds])[-1]
        if kind(E[pd]) != 'PRODUCT_DEFINITION' or 'BREP' not in kind(E[rep]): continue
        name = re.search(r"'((?:[^']|'')*)'", E[refs(E[refs(E[pd])[0]])[-1]])[1]; L = out.setdefault(name, [])
        for q in refs(E[rep])[:-1]:
            k = kind(E[q])
            if k == 'MANIFOLD_SOLID_BREP': L.append((refs(E[q])[0], []))
            elif k == 'BREP_WITH_VOIDS': a, *b = refs(E[q]); L.append((a, [refs(E[x])[0] if kind(E[x]) == 'ORIENTED_CLOSED_SHELL' else x for x in b]))
    return {k: v for k, v in out.items() if v}
def closure(E, start, most):
    seen = set(start); todo = list(start)
    while todo:
        for r in refs(E[todo.pop()]):
            if r not in seen: seen.add(r); todo.append(r)
        if len(seen) > most: return None
    return seen
def one(exe, p, i, fine):
    """one shell, in a process of its own with GB of memory (gb=3) and 90 s: some shapes make truck run away"""
    limit = lambda: resource.setrlimit(resource.RLIMIT_AS, (GB << 30, GB << 30))
    try: r = subprocess.run([str(exe), str(p), str(fine), str(i)], capture_output=True, text=True, timeout=90, preexec_fn=limit); x = next((l.split()[1:] for l in r.stdout.splitlines() if l.startswith(f'#{i} ')), ['FAILED', f'no answer within {GB} GB'])
    except subprocess.TimeoutExpired: x = ['FAILED', 'no answer in 90 s']
    if x[0] != 'FAILED': x = ['FAILED', f'{x[8]} of {x[7]} faces not meshed'] if x[8] != '0' else ['FAILED', 'its triangles do not close'] if x[9] != 'closed' else x
    if x[0] == 'FAILED': one.why[i] = x
    return x
one.why = {}
def same(d, side, box): return abs(d) <= (5 if max(box) < 300 else 2) and all(abs(e-w) <= max(3, .005*w) for e, w in zip(side, box))
def again(f, names, goal, tmp):
    """parts the second kernel could not read, measured by the kernel that wrote them: (agree, differ, not measured)"""
    if not names: return [], [], []
    a, o = tmp/'names.json', tmp/f'{f.name}.again.json'; a.write_text(json.dumps(names)); o.unlink(missing_ok=True)
    try: q = subprocess.run([sys.executable, str(HERE/'again.py'), str(f), str(a), str(o)], capture_output=True, text=True, timeout=3000); why = q.stderr.strip()[-150:]
    except subprocess.TimeoutExpired: why = 'no end in 50 minutes'
    R = json.loads(o.read_text()) if o.exists() else {}; good, bad, no = [], [], []
    for n in names:
        if n not in R: no.append(n); continue
        x = R[n]; want, box = goal[n]; d = 100*(x['mm3']/want-1); w = f"{n} ({d:+.1f} %{'' if x['valid'] else ', not a valid solid'})"; (good if x['valid'] and same(d, x['box'], box) else bad).append(w)
    if no: print('    Open CASCADE did not measure', ', '.join(no), why)
    return good, bad, no
def look(f, T, exe, MAT, tmp):
    g = f.name.split('.')[0]; head, E = entities(f); S = solids(E); R = {n: T[g, n] for n in S if (g, n) in T}; order = sorted(R, key=lambda n: -float(R[n]['mass_total_kg'])); rest = order[N//2:]; random.Random(g).shuffle(rest)
    pick, shells, skipped = [], set(), []
    for n in order[:N//2]+rest:
        if len(pick) >= N: break
        c = closure(E, [x for a, b in S[n] for x in (a, *b)], BIG)
        if c is None: skipped.append(n); continue
        pick.append(n); shells |= c
    p = tmp/f'{g}.step'; p.write_text(head+'\n'+''.join(f'#{i} = {E[i]};\n' for i in sorted(shells))+'ENDSEC;\nEND-ISO-10303-21;\n', encoding='latin-1')
    ask = lambda i: next((q for q in (one(exe, p, i, k) for k in (.02, .1, .01, .3, .005)) if q[0] != 'FAILED'), None) or one.why[i]
    with ThreadPoolExecutor(int(opt.get('jobs', 2))) as ex: need = [x for n in pick for a, b in S[n] for x in (a, *b)]; said = dict(zip(need, ex.map(ask, need)))
    good, bad, lost, byhand, worst = [], [], [], [], (0, ''); goal = {}
    def sizes(n):
        """volume and the three sides of a part, or why not"""
        V = 0.; lo, hi = [1e99]*3, [-1e99]*3
        for outer, holes in S[n]:
            for i in (outer, *holes):
                x = said[i]
                if x[0] == 'FAILED': return ' '.join(x[1:])
                V += abs(float(x[0]))*(1 if i == outer else -1); lo = [min(a, float(b)) for a, b in zip(lo, x[1:4])]; hi = [max(a, float(b)) for a, b in zip(hi, x[4:7])]
        return V, [b-a for a, b in zip(lo, hi)]
    for n in pick:
        q = R[n]; want = float(q['mass_each_kg'])/(MAT.get(q['material'], MAT['steel_painted'])[0]*float(q['fill'] or 1))*1e9; box = [float(q[f'box_{a}_mm']) for a in 'xyz']
        goal[n] = want, box
        for finer in (None, .01, .005):            # triangles of a round part are a little off; one that differs is measured again with finer ones, and only the finest answer counts
            if finer:
                for i in [x for a, b in S[n] for x in (a, *b)]:
                    x = one(exe, p, i, finer); said[i] = x if x[0] != 'FAILED' else said[i]
            z = sizes(n)
            if isinstance(z, str): break
            V, side = z; d = 100*(V/want-1); ok = same(d, side, box)
            if ok: break
        if isinstance(z, str): lost.append(f'{n} ({z[:60]})'); continue
        h = HAND.get(f'{g}.{n}')
        if not ok and h and abs(want/1e6/h['dm3']-1) < .01: byhand.append(f'{n} (truck {d:+.0f} %, the list {100*(want/1e6/h["dm3"]-1):+.1f} % from the sum by hand)'); continue
        (good if ok else bad).append(n)
        if abs(d) > abs(worst[0]): worst = (d, n)
        if not ok or 'show' in names: print(f"    {'ok ' if ok else 'DIFFERS'} {n}: volume {V/1e6:.4g} against {want/1e6:.4g} dm3 ({d:+.1f} %), box {' x '.join(f'{b:.1f}' for b in side)} against {' x '.join(map(str, box))} mm")
    og, ob, on = again(f, [x.split(' (')[0] for x in lost], goal, tmp); look.sums.append((len(pick), len(good), len(bad), len(lost), len(byhand), len(og), len(ob), len(on))); look.differ += [f'{g}.{x}' for x in ob]; look.none += [f'{g}.{x}' for x in on]; look.lost += [f'{g}.{x.split(" ")[0]}' for x in lost]; fine = good and not bad and not ob and not on and len(good) >= 2*len(pick)/3
    print(f"{g:11} {'passed    ' if fine else 'NOT PASSED'} {len(E):8} entities, {len(S):4} kinds with a solid; chosen {len(pick)}: {len(good)} agree, {len(bad)} differ, {len(lost)} truck cannot read{': '+', '.join(lost) if lost else ''}; largest difference of volume {worst[0]:+.2f} % ({worst[1]})"+(f'; measured by Open CASCADE instead: {len(og)} agree'+(f', DIFFER: {", ".join(ob)}' if ob else '')+(f', NOT MEASURED: {", ".join(on)}' if on else '') if lost else '')+(f'; truck wrong, settled by hand: {", ".join(byhand)}' if byhand else '')+(f'; {len(skipped)} left out as too long' if skipped else '')+(f'; {len(S)-len(R)} single bodies of parts made of several, not measured' if len(S) > len(R) else ''), flush=True); return fine
look.sums = []; look.lost = []; look.differ = []; look.none = []; HAND = json.loads((HERE/'by_hand.json').read_text())      # parts on which truck was found wrong by a sum on paper: round faces with an opening in them
def main():
    exe = program(); MAT = materials(); T = {(r['subsystem'], r['part']): r for r in csv.DictReader(open(LIST))}; want = [n for n in names if n != 'show']
    F = [f for f in sorted([*DIR.glob('*.step'), *DIR.glob('*.step.gz')]) if not f.name.startswith('machine') and (not want or f.name.split('.')[0] in want)]; bad = [n for n in want if n not in {f.name.split('.')[0] for f in F}]
    if not F: sys.exit('NOT PASSED: no STEP file there')
    with (tempfile.TemporaryDirectory() if 'keep' not in opt else __import__('contextlib').nullcontext(opt['keep'])) as t:
        for f in F:
            try: ok = look(f, T, exe, MAT, pathlib.Path(t))
            except Exception as e: ok = False; print(f'{f.name}: NOT PASSED, cannot be read: {e!r}')
            if not ok: bad.append(f.name.split('.')[0])
    if DIR == HERE and not want:
        a, b, c, d, e, h, i, k = map(sum, zip(*look.sums)) if look.sums else (0,)*8
        (HERE/'CHECK.txt').write_text(f'The files were written by Open CASCADE and opened by truck, a CAD kernel written in Rust that shares no code with it. {a} parts of {len(F)} files were chosen; of {b} it measured volume and box as in `crew/PARTS.csv`, {c} differ, {d} it could not turn into closed triangles, which says nothing about them ({", ".join(look.lost)}); of these Open CASCADE itself measured {h} as in the list'+(f', {i} differ ({", ".join(look.differ)})' if i else '')+(f', {k} could not be measured by either ({", ".join(look.none)})' if k else '')+f'; on {e} truck was wrong itself, shown by a sum on paper (`step/by_hand.json`). '+(f'NOT PASSED: {", ".join(bad)}. ' if bad else '')+'Nobody has looked at the files in a CAD program with a screen. Again: `python step/check.py`.\n')
    print(f'NOT PASSED: {", ".join(bad)}' if bad else f'passed: {len(F)} files read by a second kernel, the chosen parts agree with {LIST.name}'); sys.exit(bool(bad))
if __name__ == '__main__': main()
