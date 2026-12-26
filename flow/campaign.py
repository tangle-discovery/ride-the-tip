"""Every run of this section, in order, two at a time, each one after the run it starts from. Finished runs are skipped, broken ones go on where they stopped.
  python campaign.py [--work ~/scratch/flow] [--slots 2] [--only quick] [--list]"""
import argparse, json, os, pathlib, shutil, subprocess, sys, time
HERE = pathlib.Path(__file__).resolve().parent; PY = sys.executable
OUT = pathlib.Path(os.environ.get('FLOW_RESULTS', HERE/'results'))                  # run.sh sends a repeat elsewhere, so that check.py can lay it beside the stored results
def table():
    pub = json.load(open(HERE.parent/'data/rotor_performance.json')); at = lambda u: next(dict(zip(pub['columns'], [a+(u-r[0])/(q[0]-r[0])*(b-a) for a, b in zip(r, q)])) for r, q in zip(pub['rows'], pub['rows'][1:]) if r[0] <= u <= q[0])
    R = []; bent = json.load(open(HERE/'data/bent_10.json'))
    add = lambda name, start, iters, mesh, case: R.append(dict(name=name, start=start, iters=iters, mesh=mesh, case=case))
    P6 = lambda U: dict(U=U, rpm=72, rho=1.246, nu=1.46e-5)
    def ours(U): p = at(U); return dict(U=U, rpm=p['Rotor Speed [rpm]'], rho=1.225, nu=1.48e-5), ['--pitch', f'{p["Pitch [deg]"]:.4f}']
    pair = [('quick', None, 800), ('coarse', 'quick', 1000), ('fine', 'coarse', 1000), ('extra', 'fine', 800)]                                      # each mesh starts from the solution on the one before
    for lv, frm, it in pair:
        for U in (7, 10, 15): add(f'phase6_{U}_{lv}', frm and f'phase6_{U}_{frm}', it, ['--rotor', 'phase6', '--level', lv], P6(U))
        for U in (10, 6, 12): c, m = ours(U); add(f'ours_{U}_{lv}', frm and f'ours_{U}_{frm}', it, ['--rotor', 'ours', '--level', lv, *m], c)
        add(f'ours_bent_10_{lv}', frm and f'ours_bent_10_{frm}', it, ['--rotor', 'ours', '--level', lv, '--pitch', '0', '--bent', str(HERE/'data/bent_10.json')], dict(U=10, rpm=bent['omega']*30/3.141592653589793, rho=1.225, nu=1.48e-5))
        add(f'ours_7p5_nocone_{lv}', frm and f'ours_7p5_nocone_{frm}', it, ['--rotor', 'ours', '--level', lv, '--pitch', '0', '--cone', '0'], dict(U=7.5, rpm=5.33, rho=1.225, nu=1.48e-5))
    return R
def sound(d):
    """stops here if a run did not come out sound: the solver's own exit code has been looked at before; this looks for numbers that are not numbers and forces that ran away"""
    import math, re
    F = []
    for q in ('force', 'moment'):
        R = {}
        for f in sorted(d.glob(f'postProcessing/forces/*/{q}.dat'), key=lambda f: float(f.parent.name)): R.update((float(v[0]), [float(x) for x in v[1:4]]) for v in (re.sub(r'[()]', ' ', l).split() for l in open(f) if l[0] != '#'))
        a = [R[k] for k in sorted(R)]
        if not a: sys.exit(f'{d.name}: NOT SOUND, no {q} history')
        if not all(math.isfinite(x) for v in a for x in v): sys.exit(f'{d.name}: NOT SOUND, the {q} is not a number')
        late = [abs(v[0]) for v in a[len(a)//2:]]; mid = sorted(late)[len(late)//2]
        if max(late[-20:]) > 5*mid+1e-9: sys.exit(f'{d.name}: NOT SOUND, the {q} about the axis ran from {mid:.4g} to {max(late[-20:]):.4g}')
    t = (d/'log.simple').read_text(errors='replace'); last = re.findall(r'Solving for (\w+), Initial residual = (\S+),', t)[-6:]
    if not last or any(not math.isfinite(float(v)) or float(v) > .1 for _, v in last): sys.exit(f'{d.name}: NOT SOUND, last residuals {last}')
    (d/'sound').write_text(str(last))
def settled(d, n=150):
    import re; out = []
    for q in ('moment', 'force'):
        R = {}
        for f in sorted(d.glob(f'postProcessing/forces/*/{q}.dat'), key=lambda f: float(f.parent.name)): R.update((float(l.split()[0]), float(re.sub(r'[()]', ' ', l).split()[1])) for l in open(f) if l[0] != '#')
        t = max(R); a = [v for k, v in R.items() if k > t-n]; b = [v for k, v in R.items() if t-2*n < k <= t-n]; out.append((sum(a)/len(a))/(sum(b)/len(b))-1 if b else 1.)
    return int(t), out
def again(d, ranks):
    """a folder divided for another number of processes cannot go on: True if it may start afresh, a stop if that would throw solved steps away (FLOW_FRESH=1 allows it)"""
    import re; f = d/'system/decomposeParDict'
    if (d/'sound').exists() or not f.exists() or int(re.search(r'numberOfSubdomains (\d+)', f.read_text())[1]) == int(ranks): return False
    steps = [p.name for q in (d, d/'processor0') if q.is_dir() for p in q.iterdir() if re.fullmatch(r'[1-9]\d*', p.name)]
    if steps and not os.environ.get('FLOW_FRESH'): sys.exit(f'{d.name}: solved to iteration {max(map(int, steps))} on another number of processes than {ranks}: give RANKS as before, or FLOW_FRESH=1 to start again')
    return True
def job(r, work):
    """one run from nothing to its reduced result; called in a process of its own"""
    d = work/r['name']; d.mkdir(parents=True, exist_ok=True); env = dict({'FLOW_PRESSURE': 'plain' if r['name'].startswith('phase6') else 'tight'}, **os.environ); env.update(RANKS=os.environ.get('RANKS', '1'), OMP_NUM_THREADS='1', FLOW_PY=PY); sh = lambda a, log: subprocess.run(a, check=True, env=env, stdout=open(d/log, 'a'), stderr=subprocess.STDOUT)
    say = lambda t: open(env['FLOW_STATUS'], 'a').write(f"{time.strftime('%H:%M:%S')} {r['name']}: {t}\n"); OUT.mkdir(parents=True, exist_ok=True); env.setdefault('FLOW_STATUS', str(OUT.resolve()/f'{r["name"]}.status.txt'))
    if again(d, env['RANKS']): say(f"was divided for another number of processes: starts afresh on {env['RANKS']}"); shutil.rmtree(d); d.mkdir()
    if not (d/'mesh.json').exists(): say('meshing'); sh([PY, str(HERE/'mesh.py'), str(d), *r['mesh']], 'log.mesh')
    if (b := json.load(open(d/'mesh.json')).get('bad_corners')) != 0: sys.exit(f"{r['name']}: NOT SOUND, {b} folded corners in the mesh")
    c = r['case']
    if not (d/'case.json').exists(): sh([PY, str(HERE/'case.py'), str(d), *sum((['--'+k, repr(v)] for k, v in c.items()), []), '--iters', str(r['iters']), '--ranks', os.environ.get('RANKS', '1')], 'log.case')
    start = OUT/f"{r['start']}.state.npz" if r['start'] and not os.environ.get('FLOW_PLAIN_START') else None
    if start and not start.exists(): sys.exit(f"{r['name']}: not started, there is no sound state of {r['start']} in {OUT}")
    if not (d/'sound').exists():
        while True:                                                # on until torque and thrust have settled: the mean of the last 150 iterations within 0.3 % of the 150 before; a stalled blade may never do that, so at three times the planned length it ends and says so
            try: sh(['bash', str(HERE/'solve.sh'), str(d), *([str(start.resolve())] if start else [])], 'log.time')
            except subprocess.CalledProcessError as e: sys.exit(f"{r['name']}: the solver ended with {e.returncode}")
            it, change = settled(d); say(f'iteration {it}, change of torque {change[0]:+.2%}, of thrust {change[1]:+.2%}')
            if max(map(abs, change)) < .003 or it >= 3*r['iters']: break
            (d/'end').write_text(str(it+250))
        sound(d)
    if not (OUT/f'{r["name"]}.state.npz').exists() and (d/'mesh.json').exists(): sh([PY, str(HERE/'carry.py'), 'keep', str(d), str(OUT/f'{r["name"]}.state.npz')], 'log.keep')
    say('sound; reducing'); sh([PY, str(HERE/'post.py'), str(d), str(OUT/f'{r["name"]}.json')], 'log.post'); (d/'done').write_text(''); say('done')
if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('--work', default=str(pathlib.Path.home()/'scratch/flow/run')); A.add_argument('--slots', type=int, default=2); A.add_argument('--only', default='', help='comma list; a run is taken if its name holds one of them'); A.add_argument('--list', action='store_true'); A.add_argument('--job'); a = A.parse_args(); work = pathlib.Path(a.work); T = [r for r in table() if any(o in r['name'] for o in a.only.split(','))]
    if a.job: job(next(r for r in table() if r['name'] == a.job), work); sys.exit()
    done = lambda n: (work/n/'done').exists()
    if a.list:
        for r in T: print(r['name'], 'done' if done(r['name']) else '-', r['start'], r['iters'], r['case'])
        sys.exit()
    run, failed = {}, set(); order = open(work/'order.txt').read().split() if (work/'order.txt').exists() else None        # a list of names in the work folder changes the order, also while it runs
    while True:
        for n, p in list(run.items()):
            if p.poll() is not None: run.pop(n); print(time.strftime('%H:%M'), n, 'finished' if done(n) else 'FAILED', flush=True); failed |= set() if done(n) else {n}
        if (work/'order.txt').exists(): o = open(work/'order.txt').read().split(); T = sorted((r for r in table() if r['name'] in o), key=lambda r: o.index(r['name']))
        left = [r for r in T if not done(r['name']) and r['name'] not in run and r['name'] not in failed]; slots = int((work/'slots').read_text()) if (work/'slots').exists() else a.slots
        ready = [r for r in left if not r['start'] or done(r['start'])]
        while len(run) < slots and ready: r = ready.pop(0); print(time.strftime('%H:%M'), r['name'], 'starts', flush=True); run[r['name']] = subprocess.Popen(['nice', '-n', '15', PY, __file__, '--work', str(work), '--job', r['name']], start_new_session=True)
        if not run: break
        time.sleep(5)
    sys.exit(1 if failed else 0)
