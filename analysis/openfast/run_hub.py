#!/usr/bin/env python3
"""Moments at the hub of the published machine at 24 m/s in both codes, same wind point for point: two cases of analysis/common/make_loads.mjs.
usage: run_hub.py DECK_DIR OPENFAST LIBDISCON OUT      -> OUT/hub.json, OUT/NAME.csv.gz (10 rows a second, t = 0 after the first 60 s)
Hub moment from the roots: the three flapwise root moments added up as arrows in the turning rotor, the same sum in both codes; it leaves out the lever of 4 m from the axis to the roots.
LSSTipMys, LSSTipMzs are OpenFAST's own, with that lever. OpenFAST runs on still water; the core on still water and stiff blades ("like"), and as make_loads.mjs has it ("own")."""
import sys, os, json, gzip, subprocess, pathlib; import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT/'validation')); from read_outb import read
deck, of, dll, out = [str(pathlib.Path(a).resolve()) for a in sys.argv[1:5]]; T = 660.; env = {**os.environ, 'NX': '2048'}; env.pop('LD_LIBRARY_PATH', None)
CORE = """import { createTurbine, prepare, windClass } from '%s/sim/turbine.js'; import { turbulenceBox } from '%s/sim/wind.js'; import { STIFF, UNBREAKABLE, ref as R } from '%s/validation/probe.mjs'
const [how, TI, seed] = process.argv.slice(-3), U = 24, ref = { ...R, geom: { ...R.geom, ...UNBREAKABLE } }, box = turbulenceBox({ nx: 2048, seed: +seed }), hs = .9 + .0085 * U * U
const t = createTurbine(ref, { prepared: prepare(ref), U, TI: +TI, seed: +seed, box, protect: false, ...(how === 'like' ? { ...STIFF, Hs: 0, carry: U * ((box.nz - 1) / 2 * box.dy / 150) ** .14 } : { Hs: hs, Tp: 5.5 + .8 * Math.sqrt(U) + .5 * hs }) }), L = [], s = t.state
while (s.time < 660) { t.step(.05); if (s.broken) throw new Error(s.broken.why); if (s.time > 60) L.push([s.time - 60, t.wind(0, 0, 150)[0], s.azimuth, s.pitch[0] * 180 / Math.PI, s.torque / 1e6, s.thrust / 1e6, ...[...s.rootFlap].map(x => x / 1e6), ...[...s.rootEdge].map(x => x / 1e6)]) } console.log(JSON.stringify(L))""" % ((ROOT,)*3)
class28 = 2*.14*(.072*8*8+10)/24; CASES = {'dlc13_U24': (class28, 31), 'dlc12_U24_s2': (float(subprocess.check_output(['node', '--input-type=module', '-e', f"import {{ windClass }} from '{ROOT}/sim/turbine.js'; console.log(windClass(24))"])), 224)}
def core(a): n, how = a; TI, seed = CASES[n]; return np.array(json.loads(subprocess.check_output(['node', '--input-type=module', '-e', CORE, '--', how, repr(TI), str(seed)])))
def fast(n): TI, seed = CASES[n]; subprocess.run([sys.executable, str(HERE/'run_turbulence.py'), deck, of, dll, out, str(int(T)), '24', repr(TI), str(seed)], env=env, check=True); d = pathlib.Path(out)/f'T24s{seed}'; assert 'terminated normally' in (d/'log.txt').read_text(errors='replace'), n; return read(next(d.glob('*/*Monopile.outb')))
arrow = lambda f: np.hypot(f[0]-(f[1]+f[2])/2, np.sqrt(.75)*(f[1]-f[2]))
with ThreadPoolExecutor(6) as p: F = {n: p.submit(fast, n) for n in CASES}; C = {(n, h): p.submit(core, (n, h)) for n in CASES for h in ('like', 'own')}; F = {k: v.result() for k, v in F.items()}; C = {k: v.result() for k, v in C.items()}
res = {}
for n, x in F.items():
    t = C[n, 'like'][:, 0]; g = lambda k, s=1.: np.interp(t+60, x['Time'], x[k])*s; o = {'wind': g('Wind1VelX'), 'pitch_deg': g('BldPitch1'), 'RotTorq_MNm': g('RotTorq', 1e-3), 'RotThrust_MN': g('RotThrust', 1e-3)}
    for b in '123': o[f'RootMyc{b}_MNm'] = g(f'RootMyc{b}', 1e-3); o[f'RootMyb{b}_MNm'] = g(f'RootMyb{b}', 1e-3)
    o['LSSTipMys_MNm'], o['LSSTipMzs_MNm'] = g('LSSTipMys', 1e-3), g('LSSTipMzs', 1e-3); o['LSSTip_together_MNm'] = np.hypot(o['LSSTipMys_MNm'], o['LSSTipMzs_MNm']); o['hub_from_roots_MNm'] = arrow([o[f'RootMyc{b}_MNm'] for b in '123'])
    S = {'t_s': t, **{'of_'+k: v for k, v in o.items()}}; hub = {}
    for h in ('like', 'own'):
        c = C[n, h]; m = min(len(t), len(c)); c = c[:m]; q = {'wind': c[:, 1], 'pitch_deg': c[:, 3], 'torque_MNm': c[:, 4], 'thrust_MN': c[:, 5], **{f'RootMyc{b+1}_MNm': c[:, 6+b] for b in range(3)}, 'hub_from_roots_MNm': arrow(c[:, 6:9].T)}; S.update({f'core_{h}_{k}': np.interp(t, c[:, 0], v) for k, v in q.items()})
    st = lambda v: dict(max=float(v.max()), min=float(v.min()), mean=float(v.mean()), sd=float(v.std()), p99=float(np.percentile(v, 99)))
    a, b = S['of_hub_from_roots_MNm'], S['core_like_hub_from_roots_MNm']; res[n] = dict(U=24, TI=CASES[n][0], seed=CASES[n][1], seconds=float(t[-1]), wind_together=float(np.corrcoef(S['of_wind'], S['core_like_wind'])[0, 1]), hub_together=float(np.corrcoef(a, b)[0, 1]), stats={k: st(v) for k, v in S.items() if k != 't_s'})
    top = []; free = np.ones(len(t), bool)      # the ten highest instants of OpenFAST, 10 s apart, and what the core has within 1 s of them
    for _ in range(10): i = int(np.argmax(np.where(free, a, -1))); w = abs(t-t[i]) < 1; top.append([round(float(t[i]), 1), round(float(a[i]), 2), round(float(b[w].max()), 2)]); free &= abs(t-t[i]) > 10
    res[n]['peaks_t_openfast_core'] = top
    with gzip.open(pathlib.Path(out)/f'{n}.csv.gz', 'wt') as f: f.write(','.join(S)+'\n'); np.savetxt(f, np.stack([v[::2] for v in S.values()], 1), fmt='%.4g', delimiter=',')
(pathlib.Path(out)/'hub.json').write_text(json.dumps(res, indent=1)+'\n')
for n, r in res.items(): print(n, 'wind', round(r['wind_together'], 5), 'hub', round(r['hub_together'], 3)); [print('  ', k, {a: round(b, 2) for a, b in v.items()}) for k, v in r['stats'].items()]; print('   peaks', r['peaks_t_openfast_core'])
