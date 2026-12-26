#!/usr/bin/env python3
"""How far does the blade twist under a steady wind, and what does that do to power, thrust and bending? A sum of its own, not the core's.
usage: twist_by_hand.py [--deck DECK_DIR]      two minutes on a quiet machine; writes validation/twist_by_hand.json
--deck reads the published BeamDyn blade files again (OpenFAST folder of IEA-15-240-RWT); without it the table kept in the json is used.

What is summed, section by section, steady, blade up, no gravity, no shear:
  torque along the blade = section pitching moment (Cm of the published polars, about the aerodynamic centre)
                         - lift x distance from the aerodynamic centre to the shear centre
                         + air force and spin of everything further out, acting off the tangent of the bent blade
  twist = integral of torque / GJ. It goes back into the angle of the section, and round again until it stands.
The shear centre and GJ come from the published 6x6 stiffness: the point where a shear force makes no twist.
Two routes to the air force: (1) this repository's core as it was before it had any twist (commit below, read from git);
(2) a plain blade element momentum sum written here, no core at all, at the rotor speed and pitch route 1 settled at without twist.
Left out: warping, shear flexibility, twist of the root bearing, the moment of the spin on the flat of the blade (it would take a little twist away)."""
import json,subprocess,sys,tempfile,numpy as np
from pathlib import Path
from scipy.optimize import brentq
from scipy.spatial.transform import Rotation as Rt
BEFORE='6070e50'; here=Path(__file__).resolve().parent; root=here.parent; store=here/'twist_by_hand.json'
ref=json.loads((root/'data/reference.json').read_text()); A=np.array(ref['aero']['rows'],float); E=np.array(ref['elastic']['rows'],float); pol=[np.array(p,float) for p in ref['polars']]
r,pre,swp,tw,c,af=A[:,0],A[:,1],A[:,2],np.radians(A[:,4]),A[:,5],A[:,6].astype(int)-1; n=len(r); L=r[-1]
w=np.gradient(r); w[0]=(r[1]-r[0])/2; w[-1]=(r[-1]-r[-2])/2; on=lambda x,y:np.interp(r/L,x,y); m,EIf,EIe=(on(E[:,0],E[:,k]) for k in (3,4,5))
HUB,CONE,TILT,RHO=3.97,np.radians(4),np.radians(6),1.225

def sections(deck):
    d=Path(deck)/'IEA-15-240-RWT'; t=(d/'IEA-15-240-RWT_BeamDyn_blade.dat').read_text().splitlines(); i=next(k for k,l in enumerate(t) if 'DISTRIBUTED PROPERTIES' in l)+1; T=[]
    while i<len(t):
        if len(t[i].split())==1: K=np.array([[float(x) for x in l.split()] for l in t[i+1:i+7]]); S=np.linalg.inv(K); T.append([float(t[i]),K[5,5],-S[1,5]/S[5,5],S[0,5]/S[5,5]]); i+=6
        i+=1
    b=(d/'IEA-15-240-RWT_BeamDyn.dat').read_text().splitlines(); j=next(k for k,l in enumerate(b) if 'kp_xr' in l)+2; nk=int(next(l for l in b if 'kp_total' in l).split()[0]); kp=[[float(x) for x in l.split()[:4]] for l in b[j:j+nk]]
    return dict(columns=['span fraction','GJ N m2','shear centre x m (towards suction side)','shear centre y m (towards trailing edge)'],rows=T,axis_columns=['x m','y m','z m','twist deg'],axis=kp,source='IEA-15-240-RWT_BeamDyn_blade.dat and IEA-15-240-RWT_BeamDyn.dat, commit 28ae083; about the reference axis')
old=json.loads(store.read_text()) if store.exists() else {}
sec=sections(sys.argv[sys.argv.index('--deck')+1]) if '--deck' in sys.argv else old['sections']
S=np.array(sec['rows']); kp=np.array(sec['axis']); GJ=on(S[:,0],S[:,1]); dx,dy=pre-np.interp(r,kp[:,2],kp[:,0]),swp-np.interp(r,kp[:,2],kp[:,1])
arm=dx*np.sin(tw)+dy*np.cos(tw)-on(S[:,0],S[:,3])      # aerodynamic centre behind the shear centre, along the chord; negative: ahead of it

def bent(F,om,pitch):
    """the blade under force F (N per node; out of plane, in plane, along) and spin: 49 stiff links and springs, large rotations. Returns nodes and moments."""
    cp,sp=np.cos(pitch),np.sin(pitch); X0=np.stack([pre,swp,r],1)@np.array([[cp,-sp,0],[sp,cp,0],[0,0,1.]])+[0,0,HUB]; ax=np.array([np.cos(CONE),0,-np.sin(CONE)]); l=np.linalg.norm(np.diff(X0,axis=0),axis=1); T0=[]
    for k in range(n-1):
        z=(X0[k+1]-X0[k])/l[k]; a=.5*(tw[k]+tw[k+1])+pitch; x=np.cross([np.sin(a),np.cos(a),0],z); x/=np.linalg.norm(x); T0.append(np.stack([x,np.cross(z,x),z],1))
    ef,ee=(.5*(q[1:]+q[:-1]) for q in (EIf,EIe)); X=X0.copy(); T=T0
    for _ in range(300):
        Q=F+(m*w*om**2)[:,None]*(X-np.outer(X@ax,ax)); M=np.zeros((n,3)); s=np.zeros(3)
        for k in range(n-2,-1,-1): s=s+Q[k+1]; M[k]=M[k+1]+np.cross(X[k+1]-X[k],s)
        R=np.eye(3); new=[]
        for k in range(n-1): q=T[k].T@(.5*(M[k]+M[k+1])); h=Rt.from_rotvec(T[k]@[q[0]/ee[k]*l[k]/2,q[1]/ef[k]*l[k]/2,0]).as_matrix(); new.append(h@R@T0[k]); R=h@h@R
        Y=np.vstack([X0[:1],X0[0]+np.cumsum([new[k][:,2]*l[k] for k in range(n-1)],0)]); d=np.abs(Y-X).max(); X=X+.5*(Y-X); T=new
        if d<1e-6: break
    return X,X0,M
def twist(F,un,ut,om,pitch,e):
    """twist in degrees, nose down positive, from the air force and the wind at each section (normal, tangential)"""
    al=np.degrees(np.arctan2(un,ut)-tw-pitch-e); cm=np.array([np.interp(a,pol[k][:,0],pol[k][:,3]) for a,k in zip(al,af)]); s=tw+pitch+e
    tq=cm*.5*RHO*(un**2+ut**2)*c**2*w-(F[:,0]*np.cos(s)-F[:,1]*np.sin(s))*arm; X,X0,M=bent(F,om,pitch); t=np.gradient(X,r,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]
    T=np.cumsum(tq[::-1])[::-1]+np.sum(M*t,1); g=T/GJ; return -np.concatenate([[0],np.cumsum(.5*(g[1:]+g[:-1])*np.diff(r))]),(X-X0)[-1,0]

JS="""import fs from 'node:fs';import {createTurbine,prepare} from '%s/sim/turbine.js';const ref=JSON.parse(fs.readFileSync('%s/data/reference.json')),E=JSON.parse(process.argv[1]),out={};
for(const U in E){const P=prepare(ref);E[U].forEach((x,i)=>P.twist[i]+=x);const t=createTurbine(ref,{prepared:P,U:+U,TI:0,Hs:0,shear:0,gravity:false,Utower:false,dt:.02});while(t.state.time<120)t.step(.1);
const S=t.state,[wn,wt]=t.bladeInduction(0),a=x=>Array.from(x);out[U]={F:a(t.bladeForce(0)),e:a(t.dump().arrays[13]),wn:a(wn),wt:a(wt),pitch:S.pitch[0],om:S.omega,P:S.power/1e6,T:S.thrust/1e6,M:S.rootFlap[0]/1e6,tip:S.tip[0].flap}};console.log(JSON.stringify(out))"""
def core(E):
    with tempfile.TemporaryDirectory() as d:
        tar=subprocess.run(['git','-C',str(root),'archive',BEFORE,'sim','data/reference.json'],capture_output=True,check=True).stdout; subprocess.run(['tar','-x','-C',d],input=tar,check=True)
        return json.loads(subprocess.check_output(['node','--input-type=module','-e',JS%(d,d),json.dumps({k:list(v) for k,v in E.items()})]))
def bem(U,pitch,om,e):
    """blade element momentum, Ning's one-equation form, even wind, tip and hub loss, Buhl's high-induction curve"""
    rad=(HUB+r)*np.cos(CONE)+pre*np.sin(CONE); R=(HUB+L)*np.cos(CONE)+pre[-1]*np.sin(CONE); V=U*np.cos(CONE)*np.cos(TILT); fn,ft,un,ut=np.zeros((4,n)); ut[:]=om*rad; un[:]=V
    for i in range(1,n-1):
        p,sig,x=pol[af[i]],3*c[i]/(2*np.pi*rad[i]),rad[i]
        def f(phi,full=False):
            al=np.degrees(phi-tw[i]-pitch-e[i]); cl,cd=np.interp(al,p[:,0],p[:,1]),np.interp(al,p[:,0],p[:,2]); s,o=np.sin(phi),np.cos(phi); cn,ct=cl*o+cd*s,cl*s-cd*o
            F=(2/np.pi)**2*np.arccos(np.exp(-1.5*(R-x)/(x*s)))*np.arccos(np.exp(-1.5*(x-HUB)/(HUB*s))); k,q=sig*cn/(4*F*s*s),sig*ct/(4*F*s*o)
            if k<=2/3: a=k/(1+k)
            else: g1,g2,g3=2*F*k-(10/9-F),2*F*k-F*(4/3-F),2*F*k-(25/9-2*F); a=(g1-np.sqrt(g2))/g3 if abs(g3)>1e-6 else 1-1/(2*np.sqrt(g2))
            if full: return cn,ct,V*(1-a),om*x*(1+q/(1-q))
            return s/(1-a)-V/(om*x)*o*(1-q)
        cn,ct,un[i],ut[i]=f(brentq(f,1e-3,np.pi/2-1e-3),True); W=.5*RHO*(un[i]**2+ut[i]**2)*c[i]; fn[i],ft[i]=W*cn,W*ct
    F=np.stack([fn*w,-ft*w,0*w],1); return F,un,ut,3*np.sum(ft*w*rad)*om*.95756/1e6,3*np.sum(fn*w)*np.cos(CONE)/1e6

if __name__=='__main__':
    Us=['8','10','12']; keep=lambda s,tip,e:dict(power_MW=round(s['P'],3),thrust_MN=round(s['T'],4),root_flap_MNm=round(s['M'],2),tip_bend_m=round(tip,2),pitch_deg=round(np.degrees(s['pitch']),2),rpm=round(s['om']*30/np.pi,3),tip_twist_deg=round(np.degrees(e[-1]),2)); one={U:{} for U in Us}; two={U:{} for U in Us}; e={U:np.zeros(n) for U in Us}; first=None
    for it in range(4):
        s=core(e); first=first or s
        for U in Us:
            q=s[U]; B=np.array(q['e'][:9]).reshape(3,3); F=np.array(q['F']).reshape(n,3)@B.T; rad=(HUB+r)*np.cos(CONE); one[U]['stiff in twist' if not it else 'with twist']=keep(q,q['tip'],e[U])
            e[U],_=twist(F,float(U)*np.cos(CONE)*np.cos(TILT)+np.array(q['wn']),q['om']*rad+np.array(q['wt']),q['om'],q['pitch'],e[U])
    for U in Us:
        q=first[U]; a=np.zeros(n)
        for it in range(12):
            F,un,ut,P,T=bem(float(U),q['pitch'],q['om'],a); b,tip=twist(F,un,ut,q['om'],q['pitch'],a); X,_,M=bent(F,q['om'],q['pitch']); two[U]['stiff in twist' if not it else 'with twist']=keep(dict(P=P,T=T,M=M[0,1]/1e6,pitch=q['pitch'],om=q['om']),tip,a); a=b
    out=dict(what='steady wind, no shear, no gravity; twist is nose down, degrees',route_1=f'core at commit {BEFORE}, before it had twist, with the controller',route_2='own blade element sum, rotor speed and pitch held as they were without twist, so at 12 m/s, where a controller would answer, the loss is not a real one; tip bend here includes the spin on the pre-bend, which that core left out',core=one,own_sum=two,twist_deg_along_blade=dict(r_m=r.round(2).tolist(),**{U:np.degrees(e[U]).round(3).tolist() for U in Us}),sections=sec)
    store.write_text(json.dumps(out,indent=1))
    for nm,o in (('core of '+BEFORE,one),('own sum',two)):
        for U in Us:
            for k,v in o[U].items(): print(f'{nm:16s} {U:>3s} m/s {k:15s}',' '.join(f'{a} {b}' for a,b in v.items()))
