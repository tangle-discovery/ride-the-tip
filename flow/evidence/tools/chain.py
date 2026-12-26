"""one farm job per mesh; the next is sent when the former is home and sound. chain.py BATCH NAME... (runs until all are done or stopped); state in ~/scratch/flow/home/BATCH"""
import json, os, pathlib, shutil, subprocess, sys, time
H = pathlib.Path.home(); S = H/'scratch/flow'; FARM = str(H/'shop/bin/farm'); DONE = H/'lane/farm/done'; B, names = sys.argv[1], sys.argv[2:]; home = S/'home'/B; home.mkdir(parents=True, exist_ok=True)
CPU = dict(quick=16, coarse=32, fine=48, extra=48); HOURS = dict(quick=5, coarse=8, fine=8, extra=8); prev = {'coarse': 'quick', 'fine': 'coarse', 'extra': 'fine'}
CPU.update(json.loads(os.environ.get('CPUS', '{}'))); HOURS.update(json.loads(os.environ.get('HRS', '{}')))
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def link(a, b):      # one copy of a file on this disk, whatever the number of folders it shows in
    if b.exists(): b.unlink()
    os.link(a, b)
def send(n):
    base, lv = n.rsplit('_', 1); plain = base.endswith('+plain'); real = f"{base.replace('+plain', '')}_{lv}"; b = B+('p' if plain else ''); J = f"{b}-{real}{os.environ.get('AGAIN', '')}"; d = S/'send'/J
    if os.environ.get('ADOPT') and (DONE/J).exists(): return J, b, real      # sent before by a driver that has stopped
    shutil.rmtree(d, ignore_errors=True); (d/'data').mkdir(parents=True)
    shutil.copytree(H/'machine/flow', d/'flow', ignore=shutil.ignore_patterns('results', 'page', '__pycache__', '*.png')); shutil.copy(H/'machine/data/rotor_performance.json', d/'data'); pre = ''
    if lv in prev and not plain: (d/'state').mkdir(); link(home/f"{base}_{prev[lv]}.state.npz", d/'state'/f"{base}_{prev[lv]}.state.npz"); pre = f'mkdir -p fres/{b}; cp {J}/state/* fres/{b}/; '
    if plain: pre = 'export FLOW_PLAIN_START=1; '
    if os.environ.get('FRESH'): pre += 'export FLOW_FRESH=1; '      # case folder divided for another number of processes: start it again
    if real.startswith('phase6') or os.environ.get('PLAINP'): pre += 'export FLOW_PRESSURE=plain; '
    subprocess.run([FARM, 'run', J, '--cpus', str(CPU[lv]), '--hours', str(HOURS[lv]), '--send', J, '--get', *[f'fres/{b}/{real}{e}' for e in ('.json', '.skin.npz', '.status.txt', '.state.npz') if e != '.state.npz' or (lv in prev.values() and not plain)], f'frun/{b}/{real}/log*', f'frun/{b}/{real}/*.json', f'frun/{b}/{real}/postProcessing/forces/**', '--', 'bash', '-c', f'{pre}bash {J}/flow/farm_job.sh {b} {real}'], cwd=S/'send', check=True, stdout=subprocess.DEVNULL); return J, b, real
jobs, bad = {}, set()
while True:
    left = [n for n in names if not (home/f'{n}.json').exists() and n not in bad]
    for n in left:
        base, lv = n.rsplit('_', 1)
        if n in jobs: continue
        if lv == 'quick' or base.endswith('+plain') or (home/f'{base}_{prev[lv]}.state.npz').exists(): jobs[n] = send(n); log(n, 'sent')
        elif f'{base}_{prev[lv]}' in bad: bad.add(n); log(n, 'not sent: the mesh before it failed')
    for n, (J, b, real) in list(jobs.items()):
        e = DONE/J/'exit'
        if n in left and e.exists() and e.read_text().strip():
            time.sleep(3); f = DONE/J/f'fres/{b}'
            if e.read_text().strip() == '0' and (f/f'{real}.json').exists():
                for x in f.glob(f'{real}*'): link(x, home/x.name.replace(real, n))
                j = json.load(open(home/f'{n}.json')); log(n, 'HOME torque', j['torque'], 'thrust', j['thrust'], 'residuals', j['residuals'])
            else: bad.add(n); log(n, 'FAILED', e.read_text().strip(), (DONE/J/'log.txt').read_text(errors='replace')[-300:].replace('\n', ' | '))
    if not left: log('all ended; failed:', sorted(bad)); break
    time.sleep(15)
