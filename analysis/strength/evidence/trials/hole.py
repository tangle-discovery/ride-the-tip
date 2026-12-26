import numpy as np
S='SCRATCH/bt3/'
d=np.load(S+'bed_ours_t100to160_r1900_from0.5_webs2x80h1100_n48.npz'); s,T=d['s'],float(d['T']); u=s/T; X=d['X']
for w in (.33,.66):
    j=np.nonzero(abs(u-w)<.02)[0]; c=X[j].mean(0); r=np.linalg.norm(X[j]-c,axis=1); print(w,len(j),[a.round(2).tolist() for a in np.histogram(r,12)])
