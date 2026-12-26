import sys; sys.path[:0]=['HOME/machine/analysis/strength','HOME/machine/analysis']
import geo,numpy as np
for n in ('yaw.yaw_ball_0','yaw.yaw_ball_1'):
    if n in geo.table():
        X=geo.into('tower_top',geo.centres(n)); print(n,len(X),'z',X[:,2].min()*1e3,X[:,2].max()*1e3,'r',np.hypot(X[:,0],X[:,1]).mean()*1e3)
for n in geo.names('yaw.yaw_ball_*'): print(n,geo.count(n))
for n in ('yaw.yaw_ring_moving','yaw.yaw_ring_fixed'):
    P=np.concatenate([geo.into('tower_top',p[0] if isinstance(p,tuple) else p) for p in geo.split(n)]); r=np.hypot(P[:,0],P[:,1])*1e3; z=P[:,2]*1e3
    print(n,'r',r.min().round(1),r.max().round(1),'z',z.min().round(1),z.max().round(1))
    q=np.unique(np.round(np.c_[r,z][(abs(r-3100)<60)],0),axis=0); print(q[np.argsort(q[:,1])].tolist())
