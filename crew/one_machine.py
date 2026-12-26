#!/usr/bin/env python3
"""Do solids, parts list, STEP files, weights, page, pictures, order and simulation all come from the same drawing programs?

    python crew/one_machine.py [COMMIT]          against the programs as they stand at COMMIT (default HEAD). Exit 1 and NOT PASSED if one thing differs, has no mark, or is missing
    python crew/one_machine.py solids            only the build in CREW_DIR (default build/, else the workshop's), before anything is made from it

Every drawing writes down its source (crew/build.py, sum.json): `source` is git's own print of crew/NAME.py, `common` one print over everything all modules are drawn with (COMMON below).
Whatever is made from the solids carries these marks on:  parts list crew/PARTS.marks.json; STEP step/NAME.json; weights run/machine_drawn.json; page: the head of page/src/machine.pack, and the page must hold exactly that pack;
pictures renders/build.txt; order crew/order_great.json and crew/order_result.json; simulation: its cases name the weighing they were run with (run/machine.mjs).
`head`, only there when the larger head was switched on (CREW_BED=new): a set with it does not pass as the machine of a commit, and one half with, half without it is called a mix.
Here the marks are only compared: the solids are not drawn again. A mark says which programs drew a thing, not that they are right."""
import base64, hashlib, json, os, pathlib, re, struct, subprocess, sys, zlib
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent
MODULES = ('hub', 'blade', 'bearing', 'genrotor', 'stator', 'yaw', 'electrical', 'cooling', 'deck', 'cover', 'tower', 'transition')
COMMON = [f'crew/{n}.py' for n in ('bore', 'build', 'crew_holes', 'fitted', 'kit', 'layout', 'letters', 'ruled')]+['crew/electrical_wires.json', 'crew/font/DejaVuSans-Bold.ttf', 'renders/cut.py', 'cad/data/blade_structure.json', 'data/reference.json']      # and every cad/*.py
def blob(b): return hashlib.sha1(b'blob %d\0' % len(b)+b).hexdigest()      # git's own print of a file: `git rev-parse COMMIT:crew/NAME.py` gives the same
def common_of(prints):
    """prints: file -> git's print of it, for COMMON and every cad/*.py"""
    return hashlib.sha1('\n'.join(f'{k} {prints.get(k, "missing")}' for k in sorted({*COMMON, *(k for k in prints if re.fullmatch(r'cad/\w+\.py', k))})).encode()).hexdigest()
def switched():
    """the larger head is drawn only with CREW_BED=new until bedplate and stator disc are released (crew/layout.py); then this and the switch go. Empty without it"""
    return ' '.join(f'{k}={os.environ[k]}' for k in ('CREW_BED', 'CREW_WALL') if os.environ.get(k)) if os.environ.get('CREW_BED') == 'new' else {}
def here():
    """the marks of the programs in this folder, now"""
    P = {str(f.relative_to(ROOT)): blob(f.read_bytes()) for f in [ROOT/k for k in COMMON]+sorted((ROOT/'cad').glob('*.py')) if f.exists()}; c = common_of(P); w = switched()
    if w: c = hashlib.sha1(f'{c} {w}'.encode()).hexdigest(); w = dict(head=w)          # also in the print of the shared files, so that what hands on only that print fails too
    return {'base': dict(common=c, **w), **{f.stem: dict(source=blob(f.read_bytes()), common=c, **w) for f in HERE.glob('*.py')}}
def at(commit):
    """the same at a commit. Any repository will do, also one with a new history: only the files of that commit are asked for"""
    t = subprocess.run(['git', '-C', str(ROOT), 'ls-tree', '-r', commit], capture_output=True, text=True, check=True).stdout; P = {l.split('\t')[1]: l.split()[2] for l in t.splitlines()}; c = common_of(P)
    return {'base': dict(common=c), **{m: dict(source=P.get(f'crew/{m}.py'), common=c) for m in MODULES}}
def marks(mod, how='closed'):
    """what the build in the folder mod says of itself: for whoever makes something from it and hands the marks on"""
    out = {}
    for f in sorted(pathlib.Path(mod).glob(f'*/{how}/sum.json')): q = json.loads(f.read_text()); out[f.parent.parent.name] = {k: q[k] for k in ('source', 'common', 'head') if k in q}
    return out
def compare(M, want, only=None):
    """faults of a set of marks, in words"""
    if not M: return ['carries no mark']
    out = []; new = sorted(m for m, q in M.items() if q.get('head')); old = sorted(m for m, q in M.items() if not q.get('head'))
    if new and old: out.append(f'TWO MACHINES MIXED: {", ".join(new)} with the larger head ({M[new[0]]["head"]}), {", ".join(old)} without')
    elif new: out.append(f'drawn with the larger head ({M[new[0]]["head"]}), which is not the machine of a commit yet')
    for m in only or ('base', *MODULES):
        q = M.get(m)
        if q is None: out.append(f'{m}: not in it')
        elif not q.get('common'): out.append(f'{m}: no mark')
        elif 'source' in want[m] and q.get('source') != want[m]['source']: out.append(f'{m}: other source')
        elif q['common'] != want[m]['common']: out.append(f'{m}: other shared files')
    return out
def rd(p): p = ROOT/p; return json.loads(p.read_text()) if p.exists() else None
def pack_head(b): n = struct.unpack('<I', b[4:8])[0]; return json.loads(zlib.decompress(b[12:12+n], -15))
def pictures():
    f = ROOT/'renders/build.txt'
    if not f.exists(): return None
    M = {}
    for l in f.read_text().splitlines():
        w = l.split()
        if len(w) > 2 and w[1] in ('closed', 'open'): M.setdefault(w[1], {})[w[0]] = {k: v for k, v in (x.split('=') for x in w if x.startswith(('source=', 'common=')))}
    return M
def sim():
    """the runs belong to the weights that lie beside them"""
    r = subprocess.run(['node', '-e', "import('./run/machine.mjs').then(m => console.log(m.mark))"], capture_output=True, text=True, cwd=ROOT); mark = r.stdout.strip()
    if r.returncode or not mark: return ['run/machine.mjs does not answer']
    bad = []
    for f in ('seeds', 'campbell', 'load_set', 'two_codes'):
        q = rd(f'run/{f}.json')
        if q is None: bad.append(f'run/{f}.json is not there'); continue
        s = {q['mark']} if 'mark' in q else {x.get('mark') for x in q.values() if isinstance(x, dict) and 'mark' in x}; bad += [] if s == {mark} else [f'run/{f}.json: '+('another weighing' if s else 'no mark')]
    c = rd('run/cases/peaks.json') or {}; old = [k for k, v in c.items() if v.get('mark') != mark]; return bad+([f'run/cases: {", ".join(old)} of another weighing'] if old else [] if c else ['run/cases/peaks.json is not there'])
def main(a):
    if 'solids' in a: a.remove('solids'); only = True
    else: only = False
    commit = a[0] if a else 'HEAD'; R = []; q = subprocess.run(['git', '-C', str(ROOT), 'log', '-1', '--format=%h of %cd', '--date=iso', commit], capture_output=True, text=True); name = 'of commit '+q.stdout.strip()
    if q.returncode and not a: want, name = here(), 'in this folder (no git here)'
    elif q.returncode: sys.exit(f'NOT PASSED: no commit {commit} here')
    else: want = at(commit)
    mod = pathlib.Path(os.environ.get('CREW_DIR') or next((d for d in (ROOT/'build', pathlib.Path.home()/'scratch/crew') if (d/'mod').is_dir()), ROOT/'build'))/'mod'
    for how in ('closed', 'open'):
        if only or mod.is_dir(): R.append((f'solids, {how}', compare(marks(mod, how), want)+[f'{f.parent.parent.name}: {len(b)} parts could not be drawn' for f in mod.glob(f'*/{how}/sum.json') if (b := json.loads(f.read_text())['bad'])]))
        else: R.append((f'solids, {how}', None))
    if not only:
        R.append(('parts list', compare(rd('crew/PARTS.marks.json'), want)))
        for m in (*MODULES, 'machine'): q = rd(f'step/{m}.json'); R.append((f'STEP {m}', ['not there'] if q is None else compare(q.get('marks'), want, (m, 'base') if m != 'machine' else None)))
        R.append(('weights', compare((rd('run/machine_drawn.json') or {}).get('marks'), want))); R.append(('simulation', sim()))
        p = ROOT/'page/src/machine.pack'; b = p.read_bytes(); R.append(('page, pieces', compare(pack_head(b).get('marks'), want))); h = (ROOT/'page/index.html').read_text(errors='replace'); k = base64.b64encode(b).decode().rstrip('=')
        R.append(('page, whole', [] if k[:-4] in h else ['page/index.html does not hold page/src/machine.pack as it lies there: node page/build.mjs']))
        M = pictures(); R.append(('pictures', ['carry no mark (renders/build.txt)'] if not M else [f'{h_}, {x}' for h_ in ('closed', 'open') for x in compare(M.get(h_), want)]))
        for f in ('order_great', 'order_result'): q = rd(f'crew/{f}.json'); R.append((f'order, crew/{f}.json', ['not there'] if q is None else compare(q.get('solids'), want)))
    bad = 0; print(f'programs {name}; shared files {want["base"]["common"][:10]}')
    for n, w in R:
        bad += bool(w); short = '; '.join(w[:5])+(f'; and {len(w)-5} more' if len(w) > 5 else '') if w else ''
        print(f'  {n:27} '+('not here, not compared' if w is None else 'NOT PASSED  '+short if w else 'same'))
    print(f'NOT PASSED: {bad} of {len(R)} are not of this commit' if bad else 'passed: everything that is here comes from the programs of this commit'); return bool(bad)
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
