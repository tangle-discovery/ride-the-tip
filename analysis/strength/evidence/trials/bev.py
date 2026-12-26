import sys,glob,os; sys.path[:0]=['HOME/machine/analysis/strength','HOME/machine/analysis','HOME/machine/analysis/reference_bedplate']
import numpy as np, castings as C
from base import series
c=[]
for r in series().runs:
    h=C.history('bedplate',r['d'],1.35,1.1); c.append(h[:,np.unique(np.concatenate([np.argsort(-np.abs(x))[:3] for x in h]+[np.argsort(-np.hypot(h[a],h[b]))[:5] for a,b in ((4,5),(3,4),(3,5))]))])
H=np.concatenate(c,1); print(H.shape)
for f in sorted(glob.glob(sys.argv[1]+'/bed_ours_*.npz'),key=os.path.getmtime):
    d=np.load(f); s,T=d['s'],float(d['T']); far=np.nonzero(np.minimum(s,T-s)>.5)[0]; e,_=C.envelope(d['Q'][:,far],H); i=int(np.argmax(e)); w=np.sort(e)
    print(os.path.basename(f)[9:-4],'%.0f t'%(float(d['mass'])/1e3),'max %.0f MPa, 99%% %.0f, 95%% %.0f'%(e[i]/1e6,w[int(.99*len(w))]/1e6,w[int(.95*len(w))]/1e6),'at s/T %.2f th %.0f'%(s[far[i]]/T,np.degrees(d['th'][far[i]])),'X',d['X'][far[i]].round(2),flush=True)
