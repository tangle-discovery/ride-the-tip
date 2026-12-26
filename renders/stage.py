"""Puts the module meshes together for the pictures, on whatever machine draws them:  python renders/stage.py [FROM] [TO]
FROM (default build, as crew/farm.sh leaves it there) holds mod/<module>/{closed,open}; TO (default pic) gets its own copy, so that a module drawn anew in the middle of a picture cannot spoil it:
TO/mod, TO/now/{closed,open} (crew/assemble.py) and TO/shots/cache (welded, with normals: renders/look.py read). TO/build.txt says which build this is."""
import ast, hashlib, json, math, os, pathlib, shutil, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; A = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'build').resolve(); B = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else 'pic').resolve()
os.environ['SHOTS_DIR'] = str(B/'shots')
want = {'shape', 'normals', 'thin', 'read'}; G = dict(np=np, math=math, os=os, pathlib=pathlib, __file__=str(HERE/'look.py'), HERE=HERE)      # the same functions as in the pictures, without Blender
for n in ast.parse((HERE/'look.py').read_text()).body:
    if isinstance(n, ast.FunctionDef) and n.name in want or isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'CACHE' for t in n.targets): exec(compile(ast.Module([n], []), 'look.py', 'exec'), G)
def warm(f):
    try: G['read'](f); return None
    except Exception as e: return f'{f}: {e!r}'[:160]
def marks(s):
    """which drawing programs these solids came from, as crew/build.py wrote it down; crew/one_machine.py compares it"""
    q = json.loads((s/'sum.json').read_text()) if (s/'sum.json').exists() else {}; return ''.join(f' {k}={q[k]}' for k in ('source', 'common') if q.get(k))
def reach(s):
    """the box round everything in a module folder, metres, in the frame of the site. Blades stand at another angle of the rotor in the opened machine: for them metres along the shaft and from it, which no turn of the rotor changes"""
    lo, hi, big = np.full(3, 1e9), np.full(3, -1e9), {}
    for p in json.loads((s/'parts.json').read_text()):
        f = s/(p['name']+'.npz')
        if not f.exists(): continue
        V = np.load(f)['V']; c = np.array([[x, y, z, 1.] for x in (V[:, 0].min(), V[:, 0].max()) for y in (V[:, 1].min(), V[:, 1].max()) for z in (V[:, 2].min(), V[:, 2].max())])
        X = np.einsum('nij,kj->nki', np.array(p['matrices'], float), c)[..., :3].reshape(-1, 3)
        if s.parent.name == 'blade': q = X-(-12.031, 0., 150.); e = np.array([math.cos(math.radians(6)), 0., -math.sin(math.radians(6))]); l = q@e; X = np.stack([l, np.linalg.norm(q-l[:, None]*e, axis=1), 0*l], 1)
        a, b = X.min(0), X.max(0); big[p['name']] = (a, b); lo, hi = np.minimum(lo, a), np.maximum(hi, b)
    return lo, hi, big
if __name__ == '__main__':
    t = time.time(); stamp = []
    for d in sorted((A/'mod').iterdir()):
        for how in ('closed', 'open'):
            s, q = d/how, B/'mod'/d.name/how
            if not (s/'parts.json').exists(): continue
            h = hashlib.sha256(b''.join(f.name.encode()+str(f.stat().st_size).encode() for f in sorted(s.glob('*.npz')))+(s/'parts.json').read_bytes()).hexdigest()[:10]; stamp.append(f'{d.name} {how} {h} '+time.strftime('%Y-%m-%d %H:%M', time.gmtime((s/'parts.json').stat().st_mtime))+marks(s))
            if (q/'stamp').exists() and (q/'stamp').read_text() == h: continue
            shutil.rmtree(q, ignore_errors=True); shutil.copytree(s, q); (q/'stamp').write_text(h)
    full = ('bearing', 'blade', 'cooling', 'cover', 'deck', 'electrical', 'genrotor', 'hub', 'stator', 'tower', 'transition', 'yaw'); gone = [f'{m} {how}' for m in full for how in ('closed', 'open') if not (B/'mod'/m/how/'parts.json').exists() or not json.loads((B/'mod'/m/how/'parts.json').read_text())]
    when = lambda m, how: (A/'mod'/m/how/'parts.json').stat().st_mtime
    if not gone and (old := [m for m in full if when(m, 'closed')-when(m, 'open') > 1200]): 
        no = 'drawn closed long after they were drawn open, cut pictures would show older shapes: '+', '.join(old)
        if not os.environ.get('PARTIAL'): sys.exit('REFUSED: '+no+'.   (PARTIAL=1 goes on all the same, for trials only)')
        print('WARNING:', no); open(B/'TRIAL', 'a').write('older cut-open shapes: '+', '.join(old)+'\n')
    if gone and not os.environ.get('PART_BUILD'): sys.exit('REFUSED: the build is not whole, missing: '+', '.join(gone)+'.   (PART_BUILD=1 goes on all the same)')
    wrong = []                                           # cutting takes away: a module that is larger cut open than closed was drawn wrongly
    for m in full:
        if all((B/'mod'/m/h/'parts.json').exists() for h in ('closed', 'open')): lo, hi, _ = reach(B/'mod'/m/'closed'); wrong += [f'{m}.{k}' for k, (a, b) in reach(B/'mod'/m/'open')[2].items() if (a < lo-1.).any() or (b > hi+1.).any()]
    if wrong:
        no = 'cut open these reach more than a metre beyond the closed module: '+', '.join(wrong[:12])+(f' and {len(wrong)-12} more' if len(wrong) > 12 else '')
        if not os.environ.get('PARTIAL'): sys.exit('REFUSED: '+no)
        print('WARNING:', no); open(B/'TRIAL', 'a').write(no+'\n')
    subprocess.run([sys.executable, str(HERE.parent/'crew/assemble.py')], env={**os.environ, 'CREW_DIR': str(B)}, check=True); subprocess.run([sys.executable, str(HERE.parent/'crew/frames.py')], env={**os.environ, 'CREW_DIR': str(B)}, check=True); (B/'build.txt').write_text('\n'.join(stamp)+'\n')
    F = sorted({f.resolve() for h in ('closed', 'open') for f in (B/'now'/h).glob('*.npz')})
    with ProcessPoolExecutor(int(os.environ.get('FARM_CPUS', 6))) as ex: bad = [r for r in ex.map(warm, F, chunksize=8) if r]
    for how in ('closed', 'open'):                       # does every module arrive in the machine?
        n = {}
        for p in json.loads((B/'now'/how/'parts.json').read_text()): n[p.get('group')] = n.get(p.get('group'), 0)+len(p.get('matrices', p.get('copies', [])))
        print(how, ', '.join(f'{k} {v}' for k, v in sorted(n.items(), key=str)))
        if (lost := [m for m in full if not n.get(m)]) and not os.environ.get('PART_BUILD'): sys.exit(f'REFUSED: {how} lacks '+', '.join(lost))
    print(*bad, sep='\n'); print(len(F), 'meshes ready, %.0f s' % (time.time()-t))
