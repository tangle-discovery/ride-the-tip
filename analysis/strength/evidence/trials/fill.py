import sys; sys.path[:0]=['HOME/machine/analysis/strength','HOME/machine/analysis']
from base import *
import numpy as np
M,c=head(); hz=axis()[0][2]-TOP; xc,zc=c[0],c[2]-TOP
R=geo.into('tower_top',geo.centres('yaw.yaw_ball_0')); R=float(np.hypot(R[:,0],R[:,1]).mean()); print('R',R)
A=np.deg2rad(np.arange(0,360,15)); dn=np.zeros(24); up=np.zeros(24); fat=np.zeros(24); mx=[0,0]
for r in series().runs:
    d=r['d']; My,Mz=hub_moments(d); a=motion().get(r['file'].split('.')[0],{}).get('both',.8)
    fa=(My+d['thrust_N']*hz)*GF+M*G*xc*GW; ro=d['torque_Nm']*GF
    for s in (1,-1):
        q=((fa+s*M*a*GF*zc)[None]*np.cos(A)[:,None]+0*A[:,None])*2/R   # lee side (+x if thrust along +x) pressed
        q1=q+(ro[None]*np.sin(A)[:,None])*2/R; dn=np.maximum(dn,q1.max(1)); up=np.maximum(up,(-q1).max(1))
    mx=[max(mx[0],float(np.abs(fa).max())),max(mx[1],float(np.abs(ro).max()))]
    fat=np.maximum(fat,(((My+d['thrust_N']*hz)[None]*np.cos(A)[:,None]+d['torque_Nm'][None]*np.sin(A)[:,None])*2/R).std(1))
W=M*G*GW; print('max fore-aft, roll MNm',np.array(mx)/1e6,'weight MN',W/1e6)
for t,a,b,f in zip(np.rad2deg(A),dn,up,fat): print('%4.0f press %.1f lift %.1f net %.1f MN  sway(std) %.2f'%(t,a/1e6,b/1e6,max(a+W,b-W)/1e6,f/1e6))
