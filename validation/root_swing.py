#!/usr/bin/env python3
"""Swing of the flapwise blade root moment at 18 and 24 m/s, one effect at a time, published machine, the same wind point for point.
usage: root_swing.py DECK OPENFAST LIBDISCON OUT [JOBS]      -> OUT/root_swing.json
OpenFAST: simple blade (ElastoDyn, cannot twist) as the deck has it | without unsteady air on the profile | without the lag of the wake | BeamDyn blade, which twists (wake without lag)
this core: blade that cannot twist | blade that twists | twists and waves      each 60 s dropped, 300 s kept"""
import sys,os,json,subprocess,pathlib; import numpy as np
from concurrent.futures import ThreadPoolExecutor
here=pathlib.Path(__file__).resolve().parent; root=here.parent; sys.path.insert(0,str(here)); from read_outb import read
deck,of,dll,out=[str(pathlib.Path(a).resolve()) for a in sys.argv[1:5]]; jobs=int(sys.argv[5]) if len(sys.argv)>5 else 8; T=360; env={**os.environ,'NX':'1024','OMP_NUM_THREADS':'1'}; env.pop('LD_LIBRARY_PATH',None)
CORE="""import { createTurbine, prepare, windClass } from '%s/sim/turbine.js'; import { turbulenceBox } from '%s/sim/wind.js'; import { STIFF, UNBREAKABLE, ref as R } from '%s/validation/probe.mjs'
const [how, u, seed] = process.argv.slice(-3), U = +u, ref = { ...R, geom: { ...R.geom, ...UNBREAKABLE } }, box = turbulenceBox({ nx: 1024, seed: +seed }), hs = .9 + .0085 * U * U
const t = createTurbine(ref, { prepared: prepare(ref), U, TI: windClass(U), seed: +seed, box, protect: false, carry: U * ((box.nz - 1) / 2 * box.dy / 150) ** .14, ...(how === 'stiff' ? STIFF : {}), ...(how === 'waves' ? { Hs: hs, Tp: 5.5 + .8 * Math.sqrt(U) + .5 * hs } : { Hs: 0 }) }), L = [], s = t.state
while (s.time < 360) { t.step(.05); if (s.broken) throw new Error(s.broken.why); if (s.time > 60) L.push([t.wind(0, 0, 150)[0], s.pitch[0] * 180 / Math.PI, s.rootFlap[0] / 1e6, s.rootFlap[1] / 1e6, s.rootFlap[2] / 1e6]) } console.log(JSON.stringify(L))"""%((root,)*3)
def core(c): how,U,seed=c; return np.array(json.loads(subprocess.check_output(['node','--input-type=module','-e',CORE,'--',how,str(U),str(seed)])))
def fast(c):
    how,U,seed=c; how='' if how=='simple' else how; TI=repr(.14*(.75*U+5.6)/U); subprocess.run([sys.executable,str(root/'analysis/openfast/run_turbulence.py'),deck,of,dll,out,str(T),str(U),TI,str(seed)]+([how] if how else []),env=env,check=True); d=pathlib.Path(out)/f'T{U}s{seed}{how}'
    if 'terminated normally' not in (d/'log.txt').read_text(errors='replace'): return (d/'log.txt').read_text(errors='replace')[-500:]
    x=read(next(d.glob('*/*Monopile.outb'))); k=x['Time']>60; f=[]
    for b in '123':
        if how=='bend': th=np.radians(x['BldPitch'+b]); f.append((x[f'B{b}RootMyr']*np.cos(th)-x[f'B{b}RootMxr']*np.sin(th))/1e6)
        else: f.append(x[f'RootMyc{b}']/1e3)
    return np.stack([x['Wind1VelX'],x['BldPitch1'],*f],1)[k]
todo=[(k,h,U,s) for U in (18,24) for s in (200+U,300+U) for k,h in (('of','simple'),('of','noUA'),('of','noDBEMT'),('of','bend'),('core','stiff'),('core','twist'),('core','waves'))]; R={}
with ThreadPoolExecutor(jobs) as ex:
    for (k,h,U,s),x in zip(todo,ex.map(lambda q:(core if q[0]=='core' else fast)(q[1:]),todo)):
        R[f'{k}-{h}-{U}-{s}']=dict(failed=x) if isinstance(x,str) else dict(wind_sd=float(x[:,0].std()),pitch_mean=float(x[:,1].mean()),pitch_sd=float(x[:,1].std()),root_mean=float(x[:,2:].mean()),root_sd=float(x[:,2:].std(0).mean()),root_max=float(x[:,2:].max())); print(k,h,U,s,R[f'{k}-{h}-{U}-{s}'],flush=True); (pathlib.Path(out)/'root_swing.json').write_text(json.dumps(R,indent=1)+'\n')
