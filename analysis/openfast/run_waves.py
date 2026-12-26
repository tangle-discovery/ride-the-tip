#!/usr/bin/env python3
"""The published monopile deck in regular waves, no wind, rotor parked and feathered: the wave load on its own.
usage: run_waves.py DECK_DIR OPENFAST OUT [H:T ...] [--read]        default 2:8 6:12 (height m : period s); writes validation/waves_openfast.json
--read collects finished runs without running them again.
Every wave is run twice: machine free to move, and held still (tower and pile top locked), which leaves the bare force of the wave.
Edits to the deck: WaveMod 1P0 with WaveHs = height and WaveTp = period, WaveTMax 480 s so both periods fit it a whole number of times,
no inflow, no aerodynamics, no controller, generator and yaw locked, blades at 90 degrees, rotor speed 0. Wave theory and coefficients stay as published."""
import sys,json,subprocess,shutil,os,numpy as np
from pathlib import Path
from scipy.optimize import minimize
here=Path(__file__).resolve().parents[2]; sys.path[:0]=[str(here/'validation'),str(Path(__file__).parent)]; from read_outb import read
from run_twist import helpers,P
LONG={True:(160,96.),False:(60,24.)}   # free, held still: seconds run, seconds used at the end (whole periods of both waves)
def run(deck,ofast,out,H,T,free):
    sub=helpers(); d=Path(out)/f"H{H:g}T{T:g}{'free' if free else 'held'}"; shutil.rmtree(d,ignore_errors=True); d.mkdir(parents=True)
    for n in ('IEA-15-240-RWT',P): shutil.copytree(Path(deck)/n,d/n)
    m=d/P; dof=lambda *k:[(x,'True' if free else 'False') for x in k]
    sub(m/f'{P}.fst',[('TMax',LONG[free][0]),('DT_Out',0.05),('CompInflow',0),('CompAero',0),('CompServo',0)])
    sub(m/f'{P}_ElastoDyn.dat',[('RotSpeed',0),('GenDOF','False'),('YawDOF','False')]+[(f'BlPitch({i})',90) for i in (1,2,3)]+dof('TwFADOF1','TwFADOF2','TwSSDOF1','TwSSDOF2','PtfmSgDOF','PtfmSwDOF','PtfmHvDOF','PtfmRDOF','PtfmPDOF','PtfmYDOF'))
    sub(m/f'{P}_SeaState.dat',[('WaveMod','1P0'),('WaveTMax',480),('WaveHs',H),('WaveTp',T)])
    f=m/f'{P}_HydroDyn.dat'; s=f.read_text(); i=s.index('END of output channels'); f.write_text(s[:i]+'"HydroFxi, HydroMyi"\n'+s[i:])
    env={k:v for k,v in os.environ.items() if k!='LD_LIBRARY_PATH'}; env['OMP_NUM_THREADS']='1'
    r=subprocess.run([ofast,f'{P}.fst'],cwd=m,stdout=open(d/'log.txt','w'),stderr=subprocess.STDOUT,env=env); print(d.name,'exit',r.returncode,flush=True); return m/f'{P}.outb'
def first(t,y,T,ring):
    """amplitude and lag (degrees behind the crest) at the wave period. The tower's start-up ringing, which hardly decays, is fitted beside it: its frequency and damping are solved for"""
    def fit(p):
        C=[np.ones_like(t)]+[g(2*np.pi*k*t/T) for k in (1,2,3) for g in (np.cos,np.sin)]
        if ring: u=t-t[0]; C+=[np.exp(-p[1]*2*np.pi*p[0]*u)*g(2*np.pi*p[0]*u) for g in (np.cos,np.sin)]
        X=np.stack(C,1); c,*_=np.linalg.lstsq(X,y,rcond=None); return float(np.std(y-X@c)),c
    p=None
    if ring:
        grid=[(f,z) for f in np.arange(.160,.190,.001) for z in (.001,.005,.01)]; p=min(grid,key=lambda q:fit(q)[0]); p=minimize(lambda q:fit(q)[0],p,method='Nelder-Mead',options=dict(xatol=1e-7,fatol=1e-6,initial_simplex=[p,(p[0]+.0005,p[1]),(p[0],p[1]+.002)])).x
    e,c=fit(p); return dict(amplitude=float(np.hypot(c[1],c[2])),phase=float(np.degrees(np.arctan2(c[2],c[1]))),second_harmonic=float(np.hypot(c[3],c[4])),left_over_sd=e,**(dict(ring_amplitude=float(np.hypot(c[7],c[8])),ring_Hz=float(p[0]),ring_damping=float(p[1])) if ring else {}))
def hand(H,T):
    """first-order wave, Morison inertia only, Cm 2, 10 m pile from the sea bed at 30 m to the still water line"""
    w=2*np.pi/T; k=w*w/9.81
    for _ in range(200): k=.5*(k+w*w/9.81/np.tanh(30*k))
    a=1025*9.81*np.pi*25*2*H/2; q=30*k; F=a*np.tanh(q); M=a*(30*np.tanh(q)-(1-1/np.cosh(q))/k); return dict(wave_number=k,force_MN=F/1e6,moment_about_sea_bed_MNm=M/1e6)
if __name__=='__main__':
    A=[a for a in sys.argv[1:] if a!='--read']; deck,ofast,out=A[:3]; W=[tuple(map(float,x.split(':'))) for x in A[3:]] or [(2.,8.),(6.,12.)]; rows=[]
    for H,T in W:
        row=dict(height_m=H,period_s=T,hand=hand(H,T))
        for free in (False,True):
            f=Path(out)/f"H{H:g}T{T:g}{'free' if free else 'held'}"/P/f'{P}.outb'
            if not (f.exists() and '--read' in sys.argv): f=run(deck,ofast,out,H,T,free)
            x=read(f); g=x['Time']>=x['Time'][-1]-LONG[free][1]+.01; t=x['Time'][g]; rf=first(t,x['Wave1Elev'][g],T,False)
            ch=dict(sea_bed_MNm=x['-ReactMYss']/1e6,tower_base_MNm=x['TwrBsMyt']/1e3) if free else dict(wave_force_MN=x['HydroFxi']/1e6,sea_bed_MNm=(x['HydroMyi']+30*x['HydroFxi'])/1e6)
            o={}
            for n,y in ch.items(): q=first(t,y[g],T,free); q['ahead_of_crest_deg']=(rf['phase']-q.pop('phase')+180)%360-180; o[n]=q
            row['free to move' if free else 'held still']=o; row['crest_m']=rf['amplitude']
        rows.append(row); print(json.dumps(row))
    json.dump(dict(what='regular waves, no wind, no air, rotor parked with blades at 90 degrees. amplitude = half the swing at the wave period',code='OpenFAST 4.2.1, ElastoDyn, SubDyn, HydroDyn, SeaState',
     wave_theory='first-order (Airy) wave, WaveMod 1, no stretching above still water, no second-order kinematics; 30 m of water, 1025 kg/m3',
     coefficients='strip theory (Morison) on one 10 m cylinder: SimplCd 1.0, SimplCa 1.0 (so inertia 2.0), drag and added mass at the ends of the cylinder 0; MacCamy-Fuchs diffraction off (MCFD 0); pile clamped at the sea bed; damping of the pile none',
     window='free to move: last 96 of 160 s, harmonics 1 to 3 of the wave and the free ringing of the tower fitted together; held still: last 24 of 60 s',hand='inertia force only, for the held case',rows=rows),open(here/'validation/waves_openfast.json','w'),indent=1)
