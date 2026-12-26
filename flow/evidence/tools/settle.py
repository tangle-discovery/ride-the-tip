import os
# from the full force histories (every 5 iterations), per farm job: change of the mean of the last 150 iterations against the 150 before, and the swing within the last 150
import glob,re,numpy as np,collections,sys
G=collections.defaultdict(dict)
for f in glob.glob(os.path.expanduser('~')+'/lane/farm/done/*/frun/*/*/postProcessing/forces/*/*.dat'):
    p=f.split('/'); 
    if len(sys.argv)>1 and sys.argv[1] not in f: continue
    for l in open(f):
        if l[0]!='#': v=re.sub(r'[()]',' ',l).split(); G[p[6],p[9],p[-1][:-4]][float(v[0])]=float(v[1])
for k,R in sorted(G.items()):
    t=np.array(sorted(R)); v=np.array([R[a] for a in t]); T=t[-1]; m=lambda a,b:v[(t>a)&(t<=b)].mean(); w=v[t>T-150]
    if T>300: print(*k,int(T),'mean %+.2f %%'%(100*(m(T-150,T)/m(T-300,T-150)-1)),'swing +-%.2f %%'%(100*np.ptp(w)/2/abs(w.mean())))
