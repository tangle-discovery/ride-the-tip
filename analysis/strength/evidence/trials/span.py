import sys; sys.path[:0]=['HOME/machine/analysis/strength','HOME/machine/analysis']
from base import *; import castings as C, line
B=script('bearings/bearings'); (mr,xr),(mg,xg),(ms,xs)=(turning()[k] for k in ('rotor','gen_rotor','shaft')); s1=float(along(geo.centres('bearing.carb_outer'))[0]); s2=float(along(geo.centres('bearing.srb_outer'))[0]); print('front',s1,'rear',s2)
B.W.update(rotor=(mr,s1-xr),gen_rotor=(mg,s1-xg),lss=(ms,s1-xs)); Cc=B.rating(B.CARB)[0],B.rating(B.SRB)[0]; W=[*turning().values(),*standing().values()]
SP=[s2-s1,1.6,2.0,2.6,3.2,4.0]; Dm=np.zeros((len(SP),2)); hi=np.zeros((len(SP),2)); bm=np.zeros(len(SP))
ct=np.cos(np.radians(6))
for r in series().runs:
    d=r['d']; My,Mz=hub_moments(d)
    for i,sp in enumerate(SP):
        F1,F2,Fa,*_=B.reactions(d['thrust_N'],My,Mz,sp); hi[i]=np.maximum(hi[i],(np.abs(F1).max(),np.abs(F2).max())); at=6.87975+sp-SP[0]; Mw=sum(q*G*ct*(at-x) for q,x in W)
        bm[i]=max(bm[i],np.hypot(My*GF-Mw*GW,Mz*GF).max(),np.hypot(My*GF-Mw,Mz*GF).max())
        if r['dlc']!='DLC1.2': continue
        n=d['omega_rad_s']/2/np.pi*r['hours']*3600/len(F1)
        for j,(b,F) in enumerate(((B.CARB,F1),(B.SRB,F2))): Dm[i,j]+=float((n*(B.Peq(b,np.abs(F),Fa if j else 0*Fa)/Cc[j])**(10/3)).sum())/1e6
for i,sp in enumerate(SP): print('spacing %.2f'%sp,'largest F MN',(hi[i]/1e6).round(1),'relative life',(Dm[0]/Dm[i]).round(1),'rating needed x',((Dm[i]/Dm[0])**.3).round(2),'bedplate end moment %.0f MNm'%(bm[i]/1e6),flush=True)
