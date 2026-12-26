"""The gust shapes in two codes. usage: compare_lull.py RUN_DIR [T0]   -> validation/lull_openfast.json
Peaks are read after the gust starts, and compared as changes against the standard's shape in the same code."""
import sys,json,re,numpy as np
from pathlib import Path
here=Path(__file__).parent; sys.path.insert(0,str(here)); from read_outb import read
run,T0=Path(sys.argv[1]),float(sys.argv[2]) if len(sys.argv)>2 else 60.; core=json.loads((here/'lull_11_stiff.json').read_text())['runs']; sh=json.loads((here/'lull_shapes.json').read_text())['shapes']; out={}; ref=None
for n,q in sh.items():
    f=list((run/re.sub(r'\W+','_',n)).glob('*/*Monopile.outb'))
    if not f: print(n,'not finished'); continue
    x=read(f[0]); k=(x['Time']>T0)&(x['Time']<T0+q['T']+14); tips=[c for c in ('OoPDefl1','OoPDefl2','OoPDefl3') if c in x]; roots=[c for c in ('RootMyb1','RootMyb2','RootMyb3') if c in x] or ['RootMyc1']
    before=(x['Time']>T0-8)&(x['Time']<T0)
    v=dict(tip=max(x[c][k].max() for c in tips),flap=max(x[c][k].max() for c in roots)/1e3,base=x['TwrBsMyt'][k].max()/1e3,baseLow=x['TwrBsMyt'][k].min()/1e3,rpm=x['RotSpeed'][k].max(),pitch=x['BldPitch1'][k].max(),baseBefore=[x['TwrBsMyt'][before].min()/1e3,x['TwrBsMyt'][before].max()/1e3])
    v={a:(round(float(b),2) if not isinstance(b,list) else [round(float(c),1) for c in b]) for a,b in v.items()}; ref=ref or v; v['vsStandard']=[round((v[a]/ref[a]-1)*100,1) for a in ('tip','flap','base')]; v['core']=core[n]['vsStandard']; out[n]=v
    print(f"{n:30s} OpenFAST tip {v['tip']:.2f} m root {v['flap']:.1f} tower {v['base']:.0f} (low {v['baseLow']:.0f}) MNm rpm {v['rpm']:.2f} | change % tip/root/tower: OpenFAST {v['vsStandard']}  ours {v['core']} | before the gust the tower stood at {v['baseBefore']}")
(here/'lull_openfast.json').write_text(json.dumps(out,indent=1))
