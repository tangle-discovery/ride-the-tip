"""What is OpenFAST's unsteady blade aerodynamics worth? Same wind, with it, without it, and this core.
usage: explain_gap.py RUN_WITH RUN_WITHOUT   (this core's series come from turbulence_comparison.json)"""
import sys,json,numpy as np
from pathlib import Path
here=Path(__file__).parent; sys.path.insert(0,str(here)); from read_outb import read
g=lambda d:read(next(Path(d).glob('*/*Monopile.outb'))); a,b=g(sys.argv[1]),g(sys.argv[2]); c=json.loads((here/'turbulence_comparison.json').read_text()); n=[x['name'] for x in c['channels']]
assert abs(a['Wind1VelX']-b['Wind1VelX']).max()<1e-3,'the two runs did not see the same wind'
out={}; ct=np.array(c['series']['t']); cs=np.array(c['series']['core'])
print(f'{"":18s}{"with":>18s}{"without":>18s}{"this core":>18s}   (sd, max after 75 s, MNm)')
for k,nm in (('RootMyc1','root flap MNm'),('RootMxc1','root edge MNm'),('TwrBsMyt','tower base MNm'),('OoPDefl1','tip out of plane m')):
    s=1 if k=='OoPDefl1' else 1e-3; f=lambda d:(d[k][d['Time']>75]*s); u,v,w=f(a),f(b),cs[ct>75,n.index(nm)]
    out[nm]={q:dict(sd=float(z.std()),max=float(z.max()),mean=float(z.mean())) for q,z in (('with',u),('without',v),('core',w))}
    print(f'{nm:18s}'+''.join(f'{z.std():9.2f}{z.max():9.2f}' for z in (u,v,w)))
(here/'gap_explained.json').write_text(json.dumps(out,indent=1))
