"""How strong should gusts be that cover the whole rotor? From the standard's own formulas (IEC 61400-1, Kaimal spectrum and
exponential coherence), with no turbulence box. Standard deviation of the disc-mean wind over that at one point."""
import numpy as np
def ratio(U,R=121.,s1=1.,L1=42.):
    f=np.logspace(-4.5,0.7,500); L=8.1*L1; S=4*L/U/(1+6*f*L/U)**(5/3)*s1**2; rad=R*np.array([.3,.55,.75,.92]); a=np.arange(16)*np.pi/8
    y=np.concatenate([r*np.sin(a) for r in rad]); z=np.concatenate([r*np.cos(a) for r in rad]); d=np.hypot(y[:,None]-y,z[:,None]-z)
    q=np.array([np.exp(-12*np.sqrt((g*d/U)**2+(.12*d/L)**2)).mean() for g in f]); T=np.trapezoid(S,f); far=np.array([np.exp(-12*np.sqrt((g*222/U)**2+(.12*222/L)**2)) for g in f])
    lo=f>1/600; return np.sqrt(np.trapezoid(S*q,f)/T),np.sqrt(np.trapezoid((S*q)[lo],f[lo])/T),np.trapezoid(S*far,f)/T
if __name__=='__main__':
    for U in (8,12,18): r=ratio(U); print(f'{U} m/s: whole-rotor gust {r[0]:.3f} of the point value; {r[1]:.3f} counting only what fits in 600 s; opposite edges correlate {r[2]:.3f}')
