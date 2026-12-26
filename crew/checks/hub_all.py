"""all pairs of hub pieces that share volume, blade 1 and rotor frame, from built meshes. hub_all.py [names that must be in the pair]"""
import os; os.environ['OMP_NUM_THREADS']='1'; os.environ['OPENBLAS_NUM_THREADS']='1'; os.nice(12)
import json, sys, time, numpy as np, manifold3d as m3, collections
t0=time.time(); D=os.path.expanduser('~/scratch/crew/mod/hub/closed/'); B=os.path.expanduser('~/scratch/crew/hub_base/closed/')
want=[x for x in sys.argv[1:] if '=' not in x]; LIMIT=float(dict(x.split('=') for x in sys.argv[1:] if '=' in x).get('t',95))
SKIP=[w for w in dict(x.split('=') for x in sys.argv[1:] if '=' in x).get('skip','').split(',') if w]; K=[]; P=[]                                                                                # kinds; pieces
for d in (D,B):
    for r in json.load(open(d+'parts.json')):
        z=np.load(d+r['name']+'.npz'); V=z['V'].astype(float)*1000; lo,hi=V.min(0),V.max(0); k=len(K); K.append([r['name'],d,(lo+hi)/2,(hi-lo)/2,None])
        for fr,M in zip(r['frame'],r['matrices']):
            if fr.startswith('blade_axis') and not fr.endswith('_1'): continue
            M=np.array(M,float); T=M[:3].copy(); T[:,3]*=1000; P.append((k,T,T[:,:3]@K[k][2]+T[:,3],np.abs(T[:,:3])@K[k][3]))
def man(k):
    if K[k][4] is None:
        z=np.load(K[k][1]+K[k][0]+'.npz'); V=z['V'].astype(float)*1000; u,inv=np.unique(np.round(V,3),axis=0,return_inverse=True); K[k][4]=m3.Manifold(m3.Mesh(u.astype(np.float32),inv.reshape(-1)[z['F']].astype(np.uint32)))
    return K[k][4]
C=np.array([p[2] for p in P]);E=np.array([p[3] for p in P])-.5; ki=np.array([p[0] for p in P]); lo=C-E; hi=C+E; print(len(P),'pieces',round(time.time()-t0,1),'s')
# sweep on a 400 mm grid is too fine for the casting: sort by x, vectorised window
o=np.argsort(lo[:,0]); lo,hi,ki=lo[o],hi[o],ki[o]; PP=[P[i] for i in o]; cand=collections.defaultdict(list)
for i in range(len(PP)):
    e=np.searchsorted(lo[:,0],hi[i,0]); 
    if e<=i+1: continue
    j=np.arange(i+1,e); m=(lo[j,1]<hi[i,1])&(hi[j,1]>lo[i,1])&(lo[j,2]<hi[i,2])&(hi[j,2]>lo[i,2])
    for q in j[m]: cand[(min(ki[i],ki[q]),max(ki[i],ki[q]))].append((i,q))
print(len(cand),'pairs of kinds near each other',round(time.time()-t0,1),'s')
res=[]; left=0
DONE=os.path.expanduser('~/scratch/crew/hub_all_done.json'); stamp=str(os.path.getmtime(D+'parts.json')); dn=json.load(open(DONE)) if os.path.exists(DONE) else {}; dn=dn if dn.get('stamp')==stamp else {'stamp':stamp}
sz=lambda k:os.path.getsize(K[k][1]+K[k][0]+'.npz')
for (a,b),l in sorted(cand.items(), key=lambda q: sz(q[0][0])+sz(q[0][1])):
    na,nb=K[a][0],K[b][0]
    if K[a][1]==B and K[b][1]==B: continue
    if na+'|'+nb in dn:
        if dn[na+'|'+nb]: res.append(tuple(dn[na+'|'+nb]))
        continue
    if want and not any(w in na or w in nb for w in want): continue
    if SKIP and any(w in na or w in nb for w in SKIP): continue
    if time.time()-t0>LIMIT: left+=1; continue
    st=l if len(l)<=6 else [l[int(x)] for x in np.linspace(0,len(l)-1,6)]; w=(0,None); n=0
    for i,q in st:
        try:
            v=man(PP[i][0]).transform(PP[i][1])^man(PP[q][0]).transform(PP[q][1]); x=v.volume()
        except Exception as ex: x=0
        if x>60: n+=1
        if x>w[0]: w=(x,v.bounding_box())
    dn[na+'|'+nb]=0
    if w[0]>300: dn[na+'|'+nb]=(w[0]/1000,na,nb,n,len(st),len(l),[round(x) for x in w[1]]); res.append(dn[na+'|'+nb])
json.dump(dn,open(DONE,'w'))
for r in sorted(res,key=lambda r:-r[0]): print('%8.1f cm3  %-28s %-28s %d of %d looked at, %d near'%tuple(r[:6]),r[6])
print(len(res),'pairs of kinds share volume;',left,'not looked at',round(time.time()-t0,1),'s')
