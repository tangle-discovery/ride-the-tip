#!/usr/bin/env python3
"""The published deck again, but with BeamDyn blades: they twist, the ElastoDyn blades of every other run here cannot.
usage: run_twist.py DECK_DIR OPENFAST LIBDISCON OUT TMAX U [DT ORDER REFINE BLADES]      runs one steady wind (still water, no shear, as run_cases.py)
       run_twist.py --collect OUT DECK_DIR [TURNS]                                 means over the last whole turns -> validation/twist_openfast.json
Only 10 m/s has been run with these settings. The start values for 8 and 12 m/s are there for whoever runs them."""
import sys,json,subprocess,shutil,re,os,time,numpy as np
from pathlib import Path
here=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(here/'validation')); from read_outb import read
START={8:(6.3,0.,.6),10:(7.4,0.,.92),12:(7.7,4.3,.75)}   # rpm, pitch deg, tower bend as a share of the ElastoDyn run at 10 m/s. The rotor loses up to 0.7 rpm while the straight blades take up their bend
# The deck's dynamic wake (DBEMT_Mod 2) is switched off. It only delays the wake, so a settled mean in steady wind does not need it, and with BeamDyn blades
# it goes wrong here: 10 m/s, 60 s in, induction 0.46 at 97 m radius where the section's own load carries 0.15, Cp 0.26, 5.7 rpm. Same with half the time step.
# With it off the induction agrees with the load at every radius. The cause was not found. ElastoDyn blades do not show it.
# Mesh: one element of order 7, quadrature at the published stations. Under a given steady load (BeamDyn driver, 10 m/s) it gives tip 14.29 m and 3.61 degrees,
# the deck's own order 10 with refine 2 gives 14.35 and 3.54. Orders 5, 6 and 8 are cheaper or dearer but wrong in twist at the tip: 4.40, 5.54, 4.62.
P='IEA-15-240-RWT-Monopile'
def helpers():
    src=Path(__file__).with_name('run_cases.py').read_text().split('with ThreadPoolExecutor')[0]; ns={'__file__':str(Path(__file__).with_name('run_cases.py'))}
    save=sys.argv; sys.argv=['','.','.','.','.','1','1']; exec(compile(src,'run_cases','exec'),ns); sys.argv=save; return ns['sub']
def go(deck,ofast,dll,out,tmax,U,dt='0.0025',order='7',refine='1',blades='BeamDyn'):
    sub=helpers(); U=float(U); d=Path(out)/f"{'B' if blades=='BeamDyn' else 'E'}{U:g}"; shutil.rmtree(d,ignore_errors=True); d.mkdir(parents=True)
    for n in ('IEA-15-240-RWT',P): shutil.copytree(Path(deck)/n,d/n)
    m=d/P; rpm,th,b0=START[U]
    sub(m/f'{P}.fst',[('TMax',tmax),('DT',dt),('DT_Out',0.05),('OutFileFmt',3),('CompElast',2 if blades=='BeamDyn' else 1),('SttsTime',1.0)])
    sub(m/f'{P}_ElastoDyn.dat',[('RotSpeed',rpm),('TTDspFA',round(.488*b0,4)),('PtfmSurge',round(.0822*b0,4)),('PtfmPitch',round(.2046*b0,4))]+[(f'BlPitch({i})',th) for i in (1,2,3)])
    sub(m/f'{P}_ServoDyn.dat',[('DLL_FileName',f'"{dll}"')]); sub(m/f'{P}_SeaState.dat',[('WaveMod',0)]); sub(m/f'{P}_AeroDyn15.dat',[('DBEMT_Mod',0)])
    sub(d/'IEA-15-240-RWT/IEA-15-240-RWT_InflowFile.dat',[('HWindSpeed',U),('PLexp',0.0)])
    b=d/'IEA-15-240-RWT/IEA-15-240-RWT_BeamDyn.dat'; sub(b,[('refine',refine),('order_elem',order)])
    s=b.read_text(); b.write_text(s[:s.index('====== Outputs for all blade stations')])
    f=m/f'{P}_AeroDyn15.dat'; q=f.read_text(); assert q.count('\nVrel\n')==1; f.write_text(q.replace('\nVrel\n','\nVrel\nCm\nCm_Qs\nTheta\n'))   # section moment, the same without unsteady air, and angle at every blade station
    env={k:v for k,v in os.environ.items() if k!='LD_LIBRARY_PATH'}; env['OMP_NUM_THREADS']='1'; t=time.time()
    r=subprocess.run([ofast,f'{P}.fst'],cwd=m,stdout=open(d/'log.txt','w'),stderr=subprocess.STDOUT,env=env); print(f'{d.name} exit {r.returncode}, {time.time()-t:.0f} s')
def blades(deck):
    """the two published blade files side by side: total mass, its moment about the root, stiffness along the span"""
    d=Path(deck)/'IEA-15-240-RWT'; t=(d/'IEA-15-240-RWT_ElastoDyn_blade.dat').read_text().splitlines(); i=next(k for k,l in enumerate(t) if 'BlFract' in l)+2; E=[]
    while len(t[i].split())==6: E.append([float(x) for x in t[i].split()]); i+=1
    E=np.array(E); t=(d/'IEA-15-240-RWT_BeamDyn_blade.dat').read_text().splitlines(); i=next(k for k,l in enumerate(t) if 'DISTRIBUTED PROPERTIES' in l)+1; B=[]
    while i<len(t):
        if len(t[i].split())==1:
            q=np.array([[float(x) for x in l.split()] for l in t[i+1:i+14] if len(l.split())==6]); C=np.linalg.inv(q[:6]); B.append([float(t[i]),q[6,0],1/C[4,4],1/C[3,3],q[5,5]]); i+=13
        i+=1
    B=np.array(B); L=117.; x=np.linspace(0,1,2001); e=[np.interp(x,E[:,0],E[:,k]) for k in (3,4,5)]; b=[np.interp(x,B[:,0],B[:,k]) for k in (1,2,3)]; I=lambda y:float(np.trapezoid(y,x))
    o=dict(mass_t=[I(e[0])*L/1e3,I(b[0])*L/1e3],mass_moment_t_m=[I(e[0]*x)*L*L/1e3,I(b[0]*x)*L*L/1e3]); g=(x>.2)&(x<.9)
    for n,k in (('flap',1),('edge',2)): o[n+'_stiffness_BeamDyn_over_ElastoDyn_20_to_90_percent_span']=[float((b[k]/e[k])[g].min()),float((b[k]/e[k])[g].mean()),float((b[k]/e[k])[g].max())]
    return o
def collect(out,deck,turns=3):
    rows=[]; W=(3*68516+69131)*9.81*np.sin(np.radians(6))/1e6; old={r['U']:r['openfast'] for r in json.loads((here/'validation/steady_comparison.json').read_text())}
    for d in sorted(Path(out).glob('B*'),key=lambda p:float(p.name[1:])):
        f=d/P/f'{P}.outb'
        if not f.exists(): print(d.name,'no output'); continue
        x=read(f); t=x['Time']; az=np.unwrap(np.radians(x['Azimuth'])); U=float(d.name[1:]); th=np.radians(x['BldPitch1']); cp,sp=np.cos(th),np.sin(th); k=[x[f'B1TipRD{a}r'] for a in 'xyz']; w=np.stack(k,1); a=np.linalg.norm(w,axis=1)
        # tip rotation (Wiener-Milenkovic) applied to the chord line: change of its angle, nose down positive
        from scipy.spatial.transform import Rotation as Rt
        R=Rt.from_rotvec(w/a[:,None]*(4*np.arctan(a/4))[:,None]); t0=np.radians(-1.24239); c=np.array([np.sin(t0),np.cos(t0),0]); q=R.apply(c); tw=np.degrees(np.arctan2(q[:,0],q[:,1])-t0)
        ch=dict(power_MW=x['GenPwr']/1e3,thrust_MN=x['RotThrust']/1e3-W,air_thrust_MN=x['RtFldFxh']/1e6,root_flap_MNm=(x['B1RootMyr']*cp-x['B1RootMxr']*sp)/1e6,tip_bend_m=x['B1TipTDxr']*cp-x['B1TipTDyr']*sp,tip_twist_deg=tw,tower_base_MNm=x['TwrBsMyt']/1e3,pitch_deg=x['BldPitch1'],rpm=x['RotSpeed'])
        end=az[-1]; g=[(az>end-2*np.pi*turns*(j+1))&(az<=end-2*np.pi*turns*j) for j in (0,1)]; last={n:float(y[g[0]].mean()) for n,y in ch.items()}; before={n:float(y[g[1]].mean()) for n,y in ch.items()}
        o={k:old[U][k] for k in ('power_MW','thrust_MN','rootflap_MNm','tip_oop_m','towerbase_MNm','pitch_deg','rpm')} if U in old else None; rows.append(dict(U=U,seconds=float(t[-1]),turns=turns,beamdyn=last,turns_before=before,elastodyn=o)); print(U,' '.join(f'{n} {v:.3f} ({before[n]:.3f})' for n,v in last.items())); print('     ElastoDyn',o)
    m=(Path(out)/'settings.json'); s=json.loads(m.read_text()) if m.exists() else {}
    json.dump(dict(what='steady wind, no shear, still water, ROSCO; mean over whole turns; elastodyn = the same machine with blades that cannot twist (steady_comparison.json)',signs='tip twist nose down positive; tip bend out of the rotor plane; thrust without the rotor weight along the tilted shaft; turns_before = the same mean over the turns before, to show how settled it is',settings=s,blade_files=blades(deck),rows=rows),open(here/'validation/twist_openfast.json','w'),indent=1)
if __name__=='__main__':
    if sys.argv[1]=='--collect': collect(*sys.argv[2:4],*map(int,sys.argv[4:]))
    else: go(*sys.argv[1:])
