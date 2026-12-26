# where a field is largest: chk.py CASE TIME
import sys,re,numpy as np
c,t=sys.argv[1:3]
def rd(f):
    b=open(f'{c}/{t}/{f}','rb').read(); i=b.index(b'internalField'); m=re.compile(rb'internalField\s+nonuniform List<(\w+)>\s+(\d+)\s*\(').match(b,i); n=int(m[2]); d=3 if m[1]==b'vector' else 1; return np.frombuffer(b,'f8',n*d,m.end()).reshape(n,d).squeeze()
C=rd('C'); r=np.hypot(C[:,1],C[:,2])
for f in ('U','p','k','omega','nut'):
    v=rd(f); a=np.linalg.norm(v,axis=1) if v.ndim>1 else abs(v); o=np.argsort(-a)[:4]; print(f,[(float(f'{a[i]:.3g}'),'r %.3f phi %.1f x %.3f'%(r[i],np.degrees(np.arctan2(C[i,1],C[i,2])),C[i,0])) for i in o], 'pct99.9 %.3g'%np.percentile(a,99.9))
