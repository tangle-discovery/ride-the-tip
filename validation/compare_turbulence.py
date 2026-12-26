"""The same turbulence, two codes. usage: compare_turbulence.py RUN_DIR U TI SEED [OUT.json]   (writes validation/turbulence_comparison.json)
RUN_DIR is what analysis/openfast/run_turbulence.py left. The core reads the very files of wind that OpenFAST read, and carries them at the speed OpenFAST
carried them (the wind at the height of the box centre, not the hub). If the two hub winds do not then match, nothing after that means anything and the script stops.
The published deck's blades cannot twist, so the core runs with torsion and straighten off. The first 75 s, in which both codes forget their start, are left out."""
import sys,json,subprocess,re,hashlib,tempfile,numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent; sys.path.insert(0,str(here)); from read_outb import read
run,U,TI,seed=Path(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]); out=Path(sys.argv[5]) if len(sys.argv)>5 else here/'turbulence_comparison.json'; DROP=75.
x=read(next(run.glob('*/*Monopile.outb'))); T=float(x['Time'][-1]); inflow=(run/'IEA-15-240-RWT/IEA-15-240-RWT_InflowFile.dat').read_text()
val=lambda k:float(re.search(r'(?m)^\s*(\S+)\s+'+k+r'\s',inflow)[1]); grid={k:int(val(k)) for k in ('nx','ny','nz')}|{k:val(k) for k in ('dx','dy')}; carry,shear,ref=val('URef'),val('PLExp_Hawc'),val('RefHt_Hawc')
assert abs(carry*(150/ref)**shear-U)<1e-6,f'the run was made for another wind than {U} m/s'
mark=lambda d:hashlib.sha256(b''.join((Path(d)/f'{c}.bin').read_bytes() for c in 'uvw')).hexdigest()[:16]
with tempfile.TemporaryDirectory() as d: subprocess.check_output(['node',str(here/'export_wind.mjs'),d,str(seed),f'{U:g}',str(TI)]); today=mark(d)
used=mark(run/'wind'); print(f'wind box of the run {used}, seed {seed} gives {today} today:',"the same" if used==today else "NOT the same; the comparison is still fair, both codes read the run's own files, but this seed now means other wind")
r=json.loads(subprocess.check_output(['node',str(here/'probe.mjs'),'gusty',json.dumps(dict(dir=str(run/'wind'),U=U,TI=TI,shear=shear,carry=carry,T=T,grid=grid)),'{"torsion":false,"straighten":false}'])); names,o=r['names'],np.array(r['rows']); t=o[:,0]
c=lambda k,s=1.:np.interp(t,x['Time'],x[k])*s; H=144.386-15 # tower top: OpenFAST gives it relative to the moving tower foot, so the foot's shift and lean are added
of=np.array([t,c('Wind1VelX'),c('GenPwr',1e-3),c('RotSpeed'),c('BldPitch1'),*[c(f'RootMyc{i}',1e-3) for i in (1,2,3)],*[c(f'RootMxc{i}',1e-3) for i in (1,2,3)],c('OoPDefl1'),c('TwrBsMyt',1e-3),c('TwrBsMxt',1e-3),
  c('YawBrTDxt')+c('PtfmSurge')+H*np.sin(np.radians(c('PtfmPitch'))),c('YawBrTDyt')+c('PtfmSway')-H*np.sin(np.radians(c('PtfmRoll'))),np.abs(c('-ReactMYss',1e-6))*np.sign(c('TwrBsMyt')),c('-ReactMXss',1e-6)]).T
if np.corrcoef(o[t>DROP,17],of[t>DROP,17])[0,1]<0: of[:,17]*=-1 # the foundation reports the pull on it, with its own sign
m=t>DROP; hub=float(np.corrcoef(o[m,1],of[m,1])[0,1]); print(f'carried at {carry:.3f} m/s; {m.sum()*.05:.0f} s compared after the first {DROP:.0f}; hub wind correlation {hub:.5f}, largest difference {abs(o[m,1]-of[m,1]).max():.3f} m/s')
if hub<.999: sys.exit('the two codes did not see the same wind: nothing written')
pc=lambda a,b:100*(a/b-1); res=[]
print(f"{'':26s}{'mean':>17s}{'spread (sd)':>25s}{'highest':>25s}{'lowest':>17s}   follow each other")
for i,n in enumerate(names):
    if not i: continue
    u,v=o[m,i],of[m,i]; q=dict(name=n,core=dict(mean=u.mean(),sd=u.std(),max=u.max(),min=u.min()),openfast=dict(mean=v.mean(),sd=v.std(),max=v.max(),min=v.min()),corr=np.corrcoef(u,v)[0,1],sd_pct=pc(u.std(),v.std()),max_pct=pc(abs(u).max(),abs(v).max())); res.append(q)
    print(f'{n:26s}{u.mean():8.2f} {v.mean():8.2f} {u.std():8.3f} {v.std():8.3f} {q["sd_pct"]:+6.1f} % {u.max():8.2f} {v.max():8.2f} {q["max_pct"]:+6.1f} % {u.min():8.2f} {v.min():8.2f}   {q["corr"]:.3f}')
k=m&(t<=DROP+120) # two minutes for the page
if o.shape[0]: out.write_text(json.dumps(dict(U=f'{U:g}',TI=f'{TI:g}',seed=str(seed),seconds=T,dropped=DROP,carried_at=carry,box=used,box_of_this_seed_today=today,core_options=dict(torsion=False,straighten=False),lag=0,hub_wind_correlation=hub,broken=r.get('broken'),channels=res,
  series=dict(t=t[k][::5].round(2).tolist(),core=o[k][::5,1:].round(3).tolist(),openfast=of[k][::5,1:].round(3).tolist())),default=float))
