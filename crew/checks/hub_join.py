"""volume shared between hub pieces and the pieces of a neighbour near the joint: hub_join.py blade|bearing|genrotor [t=]"""
import os; os.environ['OMP_NUM_THREADS']='1'; os.environ['OPENBLAS_NUM_THREADS']='1'; os.nice(12)
import json, sys, time, numpy as np, manifold3d as m3, collections
t0=time.time(); M=os.path.expanduser('~/scratch/crew/mod/'); o=sys.argv[1]; LIMIT=float(sys.argv[2]) if len(sys.argv)>2 else 90
def pieces(mod):
    K=[];P=[]; d=M+mod+'/closed/'
    if not os.path.exists(d+'parts.json'): d=M+mod+'/open/'; print('open build used for',mod)
    for r in json.load(open(d+'parts.json')):
        z=np.load(d+r['name']+'.npz'); V=z['V'].astype(float)*1000
        if not len(V): continue
        lo,hi=V.min(0),V.max(0); k=len(K); K.append([r['name'],d,(lo+hi)/2,(hi-lo)/2,None])
        for fr,T in zip(r['frame'],r['matrices']):
            if fr.endswith(('_2','_3')): continue
            T=np.array(T,float)[:3].copy(); T[:,3]*=1000; T[0,3]+=SH*(mod=='hub'); c=T[:,:3]@K[k][2]+T[:,3]; e=np.abs(T[:,:3])@K[k][3]-.5; P.append((k,T,c-e,c+e))
    return K,P
def man(q):
    if q[4] is None:
        z=np.load(q[1]+q[0]+'.npz'); V=z['V'].astype(float)*1000; u,inv=np.unique(np.round(V,3),axis=0,return_inverse=True)
        try:
            q[4]=m3.Manifold(m3.Mesh(u.astype(np.float32),inv.reshape(-1)[z['F']].astype(np.uint32)))
            if q[4].status()!=m3.Error.NoError or not q[4].volume()>0: raise ValueError
        except Exception: q[4]=False; REJ.append(q[0])
    return q[4]
REJ=[]; SH=float(os.environ.get('SHIFT',0))
K1,P1=pieces('hub'); K2,P2=pieces(o); lo2=np.array([p[2] for p in P2]); hi2=np.array([p[3] for p in P2]); cand=collections.defaultdict(list)
for i,p in enumerate(P1):
    j=np.where(np.all((lo2<p[3])&(hi2>p[2]),axis=1))[0]
    for q in j: cand[(p[0],P2[q][0])].append((i,q))
print(len(P1),len(P2),len(cand),'pairs of kinds near',round(time.time()-t0,1),'s'); left=0; res=[]
ONLY=[w for w in (sys.argv[3].split(',') if len(sys.argv)>3 else []) if w]
if ONLY: cand={k:v for k,v in cand.items() if any(w in K1[k[0]][0] for w in ONLY)}
size=lambda k: np.prod(K1[k[0]][3])*np.prod(K2[k[1]][3])
for k in sorted(cand,key=size):
    if time.time()-t0>LIMIT: left+=1; continue
    l=cand[k]; st=l if len(l)<=5 else [l[int(x)] for x in np.linspace(0,len(l)-1,5)]; w=(0,None)
    for i,q in st:
        if man(K1[k[0]]) is False or man(K2[k[1]]) is False: continue
        v=man(K1[k[0]]).transform(P1[i][1])^man(K2[k[1]]).transform(P2[q][1]); x=v.volume()
        if x>w[0]: w=(x,v.bounding_box())
    if w[0]>300: res.append((w[0]/1000,K1[k[0]][0],K2[k[1]][0],len(l),[round(x) for x in w[1]]))
for r in sorted(res,reverse=True)[:60]: print('%9.1f cm3  %-26s %-30s %d near'%r[:4],r[4])
print('largest left out:',[(K1[k[0]][0],K2[k[1]][0]) for k in sorted(cand,key=size)[-8:]]) if left else None; print('meshes the checker cannot use:',REJ); print(len(res),'share volume;',left,'not looked at',round(time.time()-t0,1),'s')
if os.environ.get('SAY'):
    print(len(cand),'pairs after the name filter'); c=collections.Counter(k[0] for k in cand); print({K1[a][0]:n for a,n in c.items()})
    for n in ('spinner_brush','lightning_lug'):
        p=[p for p in P1 if K1[p[0]][0]==n][:1]; print(n,[np.round(p[0][2]),np.round(p[0][3])] if p else 'none')
    for nm in [q[0] for q in K2 if q[0].startswith(('root','lug','rain','shell','outer','strip'))][:12]:
        p=[p for p in P2 if K2[p[0]][0]==nm][0]; print(nm,np.round(p[2]),np.round(p[3]))
if os.environ.get('DBG'):
    A,B=os.environ['DBG'].split(','); b1=np.array([]); 
    a=[p for p in P1 if K1[p[0]][0]==A]; bb=[p for p in P2 if K2[p[0]][0].startswith(B)]; print(A,len(a),B,{K2[p[0]][0] for p in bb})
    for sh in ((0,0,0),(60,0,0),(-60,0,0),(0,60,0),(0,-60,0),(0,120,0)):
        t=0; n=0; t1=time.time()
        for p in a:
            T=p[1].copy(); T[:,3]+=sh; M1=man(K1[p[0]]).transform(T)
            for q in bb:
                if np.all((q[2]<p[3]+130)&(q[3]>p[2]-130)): v=(M1^man(K2[q[0]]).transform(q[1])).volume(); t+=v; n+=v>300
        print(sh,'cm3',round(t/1000,1),'pairs',n,round(time.time()-t1,1),'s')
