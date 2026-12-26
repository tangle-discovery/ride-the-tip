"""One clean wave on the pile, no wind, rotor standing still: this core, OpenFAST (HydroDyn, strip theory with a fixed inertia coefficient of 2.0; ours uses MacCamy and Fuchs, 2.04 to 2.07 here) and the sum by hand.
usage: compare_waves.py RUN_DIR PERIOD HEIGHT [RUN_DIR PERIOD HEIGHT ...]   -> validation/waves_comparison.json
All sizes are half the swing at the wave's own period, after the start has died away as far as it will; `lag` is how far the moment runs behind the water, in degrees."""
import sys,json,subprocess,numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent; sys.path.insert(0,str(here)); from read_outb import read
def tone(t,y,f): # through a smooth window, so that the tower's own swing does not leak in
    w=1-np.cos(2*np.pi*(t-t[0])/(t[-1]-t[0])); m=(y*w).sum()/w.sum(); z=2*(w*(y-m)*np.exp(-2j*np.pi*f*t)).sum()/w.sum(); return float(m),z
JS="import * as H from '%s/hand.mjs';import {ref,model} from '%s/probe.mjs';const [T,a]=process.argv.slice(1).map(Number),g=model().P.g,w=H.waveMoment(ref,g,T,a),l=H.foot(ref,g,0,H.tower(ref,g).lean);console.log(JSON.stringify({force:w.force/1e6,mud:w.moving/1e6,base:w.base/1e6,lean:l.mud/1e6}))"%(here,here)
out=[]
for run,T,H in zip(sys.argv[1::3],map(float,sys.argv[2::3]),map(float,sys.argv[3::3])):
    x=read(next(Path(run).glob('*/*Monopile.outb'))); end=float(x['Time'][-1]); f=1/T; m=x['Time']>end-T*int((end-30)/T)
    of={k:tone(x['Time'][m],np.asarray(x[c][m],float)*s,f) for k,c,s in (('water','Wave1Elev',1),('force','HydroFxi',1e-6),('mud','-ReactMYss',1e-6),('base','TwrBsMyt',1e-3))}
    o=np.array(json.loads(subprocess.check_output(['node',str(here/'probe.mjs'),'wave',str(T),str(H),str(end),'{"U":0.5,"fixed":true,"omega0":0,"mode":"manual","pitchCmd":1.5708,"pitch0":1.5708,"Utower":false,"noair":true}']))); k=o[:,0]>end-T*int((end-30)/T)
    co={n:tone(o[k,0],o[k,i],f) for n,i in (('water',1),('mud',2),('base',4))}; hand=json.loads(subprocess.check_output(['node','--input-type=module','-e',JS,str(T),str(H/2)]))
    lag=lambda q:float(np.degrees(np.angle(q['water'][1]/q['mud'][1]))); r=dict(period=T,height=H,seconds=end,water_m=dict(core=abs(co['water'][1]),openfast=abs(of['water'][1])),wave_force_MN=dict(openfast=abs(of['force'][1]),hand=hand['force']))
    for q,n in (('mud','sea_bed_MNm'),('base','tower_foot_MNm')): r[n]=dict(core=abs(co[q][1]),openfast=abs(of[q][1]),hand=hand[q])
    r['lag_deg']=dict(core=lag(co),openfast=lag(of)); r['standing_moment_at_sea_bed_MNm']=dict(core=abs(co['mud'][0]),openfast=abs(of['mud'][0]),hand=hand['lean']); out.append(r)
    print(f'{T:g} s, {H:g} m:',' | '.join(f"{n} "+' '.join(f'{a} {b:.4g}' for a,b in v.items()) for n,v in r.items() if isinstance(v,dict)))
(here/'waves_comparison.json').write_text(json.dumps(out,indent=1))
