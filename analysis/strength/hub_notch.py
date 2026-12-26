#!/usr/bin/env python3
# ring in the blade bore: outer side a cylinder (as now, 45 deg notch) or a cone pointing at the hub centre (90 deg), with a round in the corner; areas by thin slices, weight for 3 rings
import numpy as np
Ri,rb,zb=4280.,2710.,np.sqrt(4280.**2-2710.**2)-600
def grid(f,r1=3700,n=3000,m=1500):
    r=np.linspace(rb,r1,n); z=np.linspace(zb-10,3400,m); R,Z=np.meshgrid(r,z); w=f(R,Z)&(np.hypot(R,Z)<Ri)&(Z>zb); return (w*2*np.pi*R).sum()*(r[1]-r[0])*(z[1]-z[0])*3*7.2e-9
print('angle at the root now, degrees',np.degrees(np.arccos(3010/Ri)), ' outer side high',np.sqrt(Ri**2-3010**2)-zb)
print('now, sharp  t',round(grid(lambda R,Z:R<3010),2))
def notchfill(k):   # round k in the 45 degree notch: centre k below the ball and k outside the ring
    c=np.array([3010+k,np.sqrt((Ri-k)**2-(3010+k)**2)]); t=c*Ri/(Ri-k)
    return lambda R,Z:(R<3010)|((Z>c[1]) & (R<t[0]) & (np.hypot(R-c[0],Z-c[1])>k) & ((R<c[0])|(R*c[1]<Z*c[0])))
for k in (60,100,150): print('now with round',k,round(grid(notchfill(k)),2))
for tip in (100,120,150,180):
    a=np.arctan2(rb+tip,zb); root=Ri*np.sin(a)
    print('cone tip',tip,'root r',round(root),'t',round(grid(lambda R,Z:np.arctan2(R,Z)<a),2),end=' ')
    for k in (100,150):
        d=np.arcsin(k/(Ri-k)); c=(Ri-k)*np.array([np.sin(a+d),np.cos(a+d)])
        print('round',k,round(grid(lambda R,Z:(np.arctan2(R,Z)<a)|((np.arctan2(R,Z)<a+d)&(np.hypot(R,Z)>np.sqrt((Ri-k)**2-k**2))&(np.hypot(R-c[0],Z-c[1])>k))),2),end=' ')
    print()
