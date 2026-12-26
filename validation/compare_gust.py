"""The gust and the machine's own controller, two codes. usage: compare_gust.py RUN_DIR U T0 A [A ...]  -> validation/gust_comparison.json
OpenFAST changes the whole field at once; here the gust travels and meets the hub 1.1 s before the tower, so the core's clock is moved by that much.
This core runs 80 s first to forget its start; OpenFAST has 40 s of steady wind before the gust.
The published deck's blades cannot twist, so the core runs with torsion and straighten off (validation/probe.mjs gust)."""
import sys,json,subprocess,numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent; sys.path.insert(0,str(here)); from read_outb import read
run,U,T0=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]); out=[]
names=['hub wind m/s','pitch deg','rpm','power MW','tip bend m','root flap MNm','tower base MNm']
for A in sys.argv[4:]:
    auto,hold=[np.array(z) for z in json.loads(subprocess.check_output(['node',str(here/'probe.mjs'),'gust',str(U),str(T0),A,'{"torsion":false,"straighten":false}']))]
    x=read(next(Path(run).glob(f'G{U:g}_{A}/*/*Monopile.outb'))); t=np.arange(T0-10,T0+25,.05); g=lambda k,s=1:np.interp(t,x['Time'],x[k])*s
    tips=[k for k in ('OoPDefl1','OoPDefl2','OoPDefl3') if k in x]
    of=[g('Wind1VelX'),g('BldPitch1'),g('RotSpeed'),g('GenPwr',1e-3),np.max([g(k) for k in tips],0),g('RootMyc1',1e-3),np.hypot(g('TwrBsMyt',1e-3),g('TwrBsMxt',1e-3))]
    co=[np.interp(t,auto[:,0],auto[:,i+1]) for i in range(7)]; ho=[np.interp(t,hold[:,0],hold[:,i+1]) for i in range(7)]
    print(f'gust {A} m/s, blades measured in OpenFAST: {len(tips)}'); row=dict(A=float(A),U=U,T0=T0,channels=[])
    for n,a,b,c in zip(names,co,of,ho): row['channels'].append(dict(name=n,core=[float(a.min()),float(a.max())],openfast=[float(b.min()),float(b.max())],held=[float(c.min()),float(c.max())])); print(f'  {n:16s} controller: core {a.min():7.2f} to {a.max():7.2f} | OpenFAST {b.min():7.2f} to {b.max():7.2f} (highest {100*(a.max()/b.max()-1):+.1f} %) || held pitch, core {c.min():7.2f} to {c.max():7.2f}')
    row['series']=dict(t=(t[::4]-T0).round(2).tolist(),core=[c[::4].round(3).tolist() for c in co],openfast=[c[::4].round(3).tolist() for c in of]); out.append(row)
(here/'gust_comparison.json').write_text(json.dumps(out))
