"""floating pieces, light: corner-to-face distance both ways, only triangles beside the piece. The value can only be too large (edge against edge is not measured), so a kind that passes really touches"""
import os; os.environ['OMP_NUM_THREADS']='1'; os.environ['OPENBLAS_NUM_THREADS']='1'; os.nice(12)
import json, sys, time, numpy as np
t0=time.time(); LIM=float(sys.argv[1]); ST=int(sys.argv[2]); TOL=4.; K=[];P=[]
for d in (os.path.expanduser('~/scratch/crew/mod/hub/closed/'),os.path.expanduser('~/scratch/crew/hub_base/closed/')):
    for r in json.load(open(d+'parts.json')):
        z=np.load(d+r['name']+'.npz'); V=z['V'].astype(np.float64)*1000; F=z['F']; lo,hi=V.min(0),V.max(0); k=len(K); K.append((r['name'],V[F],(lo+hi)/2,(hi-lo)/2,'hub_base' in d,V))
        for fr,T in zip(r['frame'],r['matrices']):
            if fr.endswith(('_2','_3')): continue
            T=np.array(T,float)[:3].copy(); T[:,3]*=1000; c=T[:,:3]@K[k][2]+T[:,3]; e=np.abs(T[:,:3])@K[k][3]; P.append((k,T,c-e,c+e))
lo=np.array([p[2] for p in P]); hi=np.array([p[3] for p in P]); ki=np.array([p[0] for p in P]); nt=np.array([len(K[k][1]) for k in ki])
def pt(p,t):
    """p (n,3), t (m,3,3): smallest distance of a point to a triangle"""
    a,b,c=t[:,0],t[:,1],t[:,2]; ab,ac=b-a,c-a; n=np.cross(ab,ac); L=np.linalg.norm(n,axis=1); ok=L>1e-6; a,b,c,ab,ac,n=a[ok],b[ok],c[ok],ab[ok],ac[ok],n[ok]/L[ok,None]
    if not len(a): return 1e9
    ap=p[:,None]-a[None]; h=np.einsum('nmk,mk->nm',ap,n); d00=(ab*ab).sum(1);d01=(ab*ac).sum(1);d11=(ac*ac).sum(1); d20=np.einsum('nmk,mk->nm',ap,ab); d21=np.einsum('nmk,mk->nm',ap,ac); D=d00*d11-d01*d01; v=(d11*d20-d01*d21)/D; w=(d00*d21-d01*d20)/D
    best=np.where((v>=0)&(w>=0)&(v+w<=1),np.abs(h),1e9).min()
    for q0,q1 in ((a,b),(b,c),(c,a)):
        e=q1-q0; x=p[:,None]-q0[None]; s=np.clip(np.einsum('nmk,mk->nm',x,e)/(e*e).sum(1),0,1); best=min(best,np.sqrt(((x-s[...,None]*e)**2).sum(2)).min())
    return best
def near(i,lo_,hi_,m=8.):
    k,T=P[i][:2]; t=K[k][1]
    if len(t)>400:                                      # in the piece's own frame first
        R=T[:,:3]; c=R.T@((lo_+hi_)/2-T[:,3]); e=np.abs(R.T)@((hi_-lo_)/2)+m; t=t[np.all((t.min(1)<=c+e)&(t.max(1)>=c-e),axis=1)]
    t=t@T[:,:3].T+T[:,3]; return t[np.all((t.min(1)<=hi_+m)&(t.max(1)>=lo_-m),axis=1)]
out=[];left=[]
for k in range(len(K)):
    if K[k][4] or k<ST: continue
    idx=np.where(ki==k)[0]
    if time.time()-t0>LIM: left.append(K[k][0]); continue
    for i in ([idx[0],idx[len(idx)//2],idx[-1]] if len(idx)>2 else idx):
        j=np.where((lo<=hi[i]+TOL).all(1)&(hi>=lo[i]-TOL).all(1))[0]; j=j[j!=i]; best=99.; who='-'
        for q in j[np.argsort(nt[j])]:
            if ki[q]==k and K[k][0].endswith(('bolt','nut','washer','screw')): continue
            l2,h2=np.maximum(lo[i],lo[q])-TOL,np.minimum(hi[i],hi[q])+TOL; A,B=near(i,l2,h2),near(q,l2,h2)
            if not len(A) or not len(B): continue
            a,b=np.unique(A.reshape(-1,3),axis=0),np.unique(B.reshape(-1,3),axis=0); x=99.
            for p,t in ((a,B),(b,A)):
                for s in range(0,len(p),200):
                    x=min(x,min(pt(p[s:s+200],t[u:u+400]) for u in range(0,len(t),400)))
                    if x<=TOL: break
                if x<=TOL: break
            if x<best: best,who=x,K[ki[q]][0]
            if best<=TOL: break
        if best>TOL: out.append((round(float(best),1),K[k][0],who,np.round((lo[i]+hi[i])/2).astype(int).tolist())); break
for o in sorted(out,key=lambda o:-o[0]): print(*o)
print(len(out),'kinds with a piece farther than',TOL,'mm from everything;',len(left),'kinds not reached',round(time.time()-t0),'s', left[:5])
