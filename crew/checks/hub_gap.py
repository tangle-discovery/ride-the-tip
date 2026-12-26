"""smallest distance from joint pieces of the hub to the neighbour, from the built meshes (manifold min_gap)"""
import os; os.environ['OMP_NUM_THREADS']='1'; os.environ['OPENBLAS_NUM_THREADS']='1'; os.nice(12); os.environ.setdefault('X','')
import sys, json, numpy as np, manifold3d as m3, time
M=os.path.expanduser('~/scratch/crew/mod/'); t0=time.time()
def rd(mod): return {r['name']:r for r in json.load(open(M+mod+'/closed/parts.json'))}
def man(mod,n):
    z=np.load(f'{M}{mod}/closed/{n}.npz'); V=z['V'].astype(float)*1000; u,inv=np.unique(np.round(V,3),axis=0,return_inverse=True); return m3.Manifold(m3.Mesh(u.astype(np.float32),inv.reshape(-1)[z['F']].astype(np.uint32))),V.min(0),V.max(0)
H=rd('hub')
def gaps(names,mod,reach=80.):
    B=rd(mod); S={}
    for n,r in B.items():
        z=np.load(f'{M}{mod}/closed/{n}.npz')['V'].astype(float)*1000
        if len(z): S[n]=(z.min(0),z.max(0))
    for a in names:
        if a not in H: print(a,'not in the build'); continue
        ma,lo,hi=man('hub',a); T=np.array(H[a]['matrices'][0],float)[:3]; T[:,3]*=1000; c=T[:,:3]@((lo+hi)/2)+T[:,3]; e=np.abs(T[:,:3])@((hi-lo)/2); A=ma.transform(T); out=[]
        for n,(l2,h2) in S.items():
            best=None
            for Q in B[n]['matrices']:
                Q=np.array(Q,float)[:3].copy(); Q[:,3]*=1000; c2=Q[:,:3]@((l2+h2)/2)+Q[:,3]; e2=np.abs(Q[:,:3])@((h2-l2)/2)
                if np.all(np.abs(c-c2)<e+e2+reach): best=Q if best is None else best; 
                if best is not None:
                    try: g=man(mod,n)[0].transform(best).min_gap(A,reach)
                    except Exception as ex: g=None
                    if g is not None and g<reach-.01: out.append((round(g,2),n)); break
                    best=None
                if time.time()-t0>float(os.environ.get('T',100)): break
        print(a,sorted(out)[:6],round(time.time()-t0),'s',flush=True)
gaps(sys.argv[2:],sys.argv[1])
