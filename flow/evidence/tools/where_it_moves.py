# where the finest mesh of the published rotor does not come to rest: change of the velocity and pressure between the last two stored states, cell by cell
import sys,re,json,pathlib,numpy as np
c=pathlib.Path('frun/d1/phase6_7_extra'); I=json.load(open(c/'mesh.json')); n=I['cells']; P=sorted(c.glob('processor[0-9]*'),key=lambda p:int(p.name[9:]))
T=sorted((int(d.name) for d in P[0].iterdir() if re.fullmatch(r'[1-9]\d*',d.name))); print('states',T,flush=True)
def lab(f):
    b=f.read_bytes(); m=re.search(rb'\n(\d+)\s*\(',b); k=int(m[1]); raw=b[m.end():]; 
    if b'format      binary' in b[:900] or re.search(rb'format\s+binary',b[:900]): return np.frombuffer(raw,'i4' if b'label=32' in b[:900] else 'i8',k)
    return np.array(raw.split(b')')[0].split(),int)
def rd(p,t,f,m):
    b=(p/str(t)/f).read_bytes(); q=re.search(rb'internalField\s+nonuniform\s+List<(\w+)>\s+(\d+)\s*\(',b); d=3 if q[1]==b'vector' else 1; return np.frombuffer(b,'f8',int(q[2])*d,q.end()).reshape(-1,d)
A=[lab(p/'constant/polyMesh/cellProcAddressing') for p in P]; assert sum(map(len,A))==n
def field(t,f,d):
    o=np.zeros((n,d))
    for p,a in zip(P,A): o[a]=rd(p,t,f,len(a))
    return o
sys.path.insert(0,'flow-where1/flow'); import mesh
pt,cells,_,J,_=mesh.build('phase6','extra',tip_pitch=3.); assert len(cells)==n; C=pt[cells].mean(1); R=I['R']; r=np.hypot(C[:,1],C[:,2]); phi=np.degrees(np.arctan2(C[:,1],C[:,2])); L=np.array(I['r'])
U1,U0=field(T[-1],'U',3),field(T[-2],'U',3); d=np.linalg.norm(U1-U0,axis=1); p1,p0=field(T[-1],'p',1)[:,0],field(T[-2],'p',1)[:,0]; dp=abs(p1-p0)
import carry; B=carry.blocks(I); at=0; print('block shape: rms change of U, share of it, largest U')
tot=(d**2).sum()
for k,b in enumerate(B): s=[sum(x) for x in b]; m=int(np.prod(s)); q=slice(at,at+m); at+=m; print(k,s,'%.3g'%np.sqrt((d[q]**2).mean()),'%.1f %%'%(100*(d[q]**2).sum()/tot),'%.3g'%np.linalg.norm(U1[q],axis=1).max())
for nm,v in (('change of U',d),('change of p',dp),('U',np.linalg.norm(U1,axis=1)),('p',abs(p1))):
    o=np.argsort(-v)[:12]; print(nm,'percentiles 50 99 99.9 max','%.3g %.3g %.3g %.3g'%tuple(np.percentile(v,[50,99,99.9,100]))); [print('   %.3g at r/R %.3f phi %.1f x %.2f'%(v[i],r[i]/R,phi[i],C[i,0])) for i in o]
b=np.r_[0,.2,.5,.9,.99,1.01,1.05,1.2,1.5,2,3,5]; h=np.histogram(r/R,b,weights=d**2)[0]; print('share of the change by r/R:',[(f'{x:g}-{y:g}',f'{100*q/tot:.1f} %') for x,y,q in zip(b,b[1:],h)])
print('share by x/R:',[(f'{x:g}',f'{100*q/tot:.1f} %') for x,q in zip(np.arange(-10,20,2),np.histogram(C[:,0]/R,np.arange(-10,21,2),weights=d**2)[0])])
