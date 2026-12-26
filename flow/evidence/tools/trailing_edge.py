import sys,numpy as np; sys.path.insert(0,__import__('os').path.expanduser('~/machine/flow')); import mesh as M, shapes
S=shapes.ours(); P=S['P']; w=np.linalg.norm(P[:,shapes.NC]-P[:,shapes.NC+2*shapes.NF],axis=1); rp=np.hypot(P[...,1],P[...,2])[:,0]
print('stations of the solid', len(rp)); 
for a in range(24,32): print('around r',a, 'w mm', round(1000*float(np.interp(a,rp,w)),2))
for a in range(78,92,1): print('around r',a, 'w mm', round(1000*float(np.interp(a,rp,w)),2), end='; ')
print()
for l in ('quick','coarse','fine'):
    lv=M.LEVEL[l]; r,Kb,g=M.radii(S,lv,'ours'); new=r[:Kb+1]
    R,rh=S['R'],S['r_hub']; mid=1.3*(R-rh)/lv['Kb']; old=M.stretch(lv['Kb'],.45*mid,6e-5*R*lv['r']*1.5,R-rh)+rh
    for n,x in (('old',old),('new',new)):
        k=2/np.interp(x,rp,w); sl=np.diff(x)**2/12*abs(np.diff(k)/np.diff(x)); i=np.argsort(sl)[-6:][::-1]; print(l,n,len(x)-1,'slide in cell heights, worst:',[(round(float(sl[j]),1),round(float(x[j]),1)) for j in i],'near 82 m:',np.round(sl[(x[:-1]>78)&(x[:-1]<88)],1))
