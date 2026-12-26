import numpy as np
# pin on elastic beds: disc 100 mm, gap 34, housing 204. Bed stiffness from line contact, about E/ (some) ; varied
E=2.1e11; G=8.1e10; d=.16; I=np.pi*d**4/64; A=np.pi*d*d/4*.9; W=np.pi*d**3/32
def pin(F,kd,kh,t=.1,g=.034,L=.204,n=338):
    h=(t+g+L)/n; x=np.arange(n+1)*h; N=2*(n+1); K=np.zeros((N,N)); f=np.zeros(N); phi=12*E*I/(G*A*h*h)
    k=E*I/h**3/(1+phi)*np.array([[12,6*h,-12,6*h],[6*h,(4+phi)*h*h,-6*h,(2-phi)*h*h],[-12,-6*h,12,-6*h],[6*h,(2-phi)*h*h,-6*h,(4+phi)*h*h]])
    for i in range(n): j=np.arange(4)+2*i; K[np.ix_(j,j)]+=k
    dsk=x<=t+1e-9; hs=x>=t+g-1e-9; w=np.full(n+1,h)
    # disc: rigid plate moving by D (unknown) with bed kd, only pushing; housing bed kh, both flanks (clearance ignored)
    M=np.zeros((N+1,N+1)); M[:N,:N]=K; on=dsk.copy()
    for it in range(30):
        Q=M.copy(); 
        for i in np.nonzero(on)[0]: Q[2*i,2*i]+=kd*h; Q[2*i,N]-=kd*h; Q[N,2*i]-=kd*h; Q[N,N]+=kd*h
        for i in np.nonzero(hs)[0]: Q[2*i,2*i]+=kh*h
        r=np.zeros(N+1); r[N]=F; u=np.linalg.solve(Q,r); push=kd*(u[N]-u[0:N:2]); new=dsk&(push>0)
        if (new==on).all(): break
        on=new
    q=np.where(on,push,0)-np.where(hs,kh*u[0:N:2],0); V=np.cumsum(q)*h; m=np.cumsum(V)*h
    return u[N],abs(m).max(),push[on].max(),(kh*abs(u[0:N:2])[hs]).max()
F=1e6
for kd,kh in ((1e11,1e11),(5e10,5e10),(3e10,5e10),(2e11,2e11)):
    D,m,pd,ph=pin(F,kd,kh); print('bed %.0e %.0e'%(kd,kh),'per MN: moves %.3f mm, moment %.3f MNm (lever %.0f mm), disc edge %.0f MPa, housing edge %.0f MPa'%(D*1e3,m/1e6,m/F*1e3,pd/d/1e6,ph/d/1e6))
T=(21.5+3.2)*1.1; r=5.044; tot=T/r; Mrd=1.5*W*650e6/1.1/1e6; print('total',tot,'MN; pin bears',Mrd,'MNm, shear',.6*900/1.25*np.pi*.0064)
D,m,pd,ph=pin(F,5e10,5e10); k=1/(D*1e3)
for nm,f in (('equal',tot/2),('0.3 mm out of place',tot/2+k*.3/2),('0.22 mm',tot/2+k*.22/2),('one pin, one blade missing',tot),('one pin, complete rotor, wind only',3.2*1.1/r),('one pin complete, 1.35x wind',3.2*1.35/r)):
    print(nm,'%.2f MN'%f,'bending %.2f'%(f*m/1e6/Mrd),'elastic edge, no plastic reserve %.2f'%(f*m/W/1e6/(650/1.1)),'disc edge %.0f MPa'%(f*pd/d/1e6),'housing edge %.0f'%(f*ph/d/1e6))
