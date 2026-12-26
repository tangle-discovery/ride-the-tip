"""What does the rotor-wide wind look like before the worst tower load, in plain turbulence? By hand: linear, so the average wind before a peak is the cross-correlation of wind and load.
Tower = one mass on a spring, 5.8 s, damping 8 %. Thrust follows the wind at once with +kd, and settles to the steady slope ks after the controller's time constant.
Slopes from validation/published_table.json (steady) and the core's thrust at held pitch; wind: correlation of the disc average as a sum of decaying waves (Kaimal-like, length 340 m, cut by a 242 m disc)."""
import json, numpy as np
from pathlib import Path
out={}; f=np.geomspace(1e-4,.6,6000); w=2*np.pi*f; tau=np.arange(-40,20.1,.1)
for U,kd,ks,tc in ((9,.33,.33,4.),(12,.25,-.13,4.),(14,.25,-.11,4.),(18,.25,-.06,4.)):
    L=340.; S=1/(1+6*f*L/U)**(5/3)*np.exp(-1.0*(2*np.pi*f/U*121*.62)**1.0)      # disc average: small waves wash out
    H=(kd*1j*w*tc+ks)/(1+1j*w*tc); wn=2*np.pi/5.8; G=H*wn**2/(wn**2-w**2+2j*.08*wn*w)
    R=np.array([np.trapezoid(S*(np.conj(G)*np.exp(1j*w*x)).real,f) for x in tau])       # wind at time x when the load peaks at 0
    sx,su=np.sqrt(np.trapezoid(S*abs(G)**2,f)),np.sqrt(np.trapezoid(S,f)); m=R/sx/su*3                            # a three-sigma peak, in sd of the disc wind
    near=(tau>-12)&(tau<4); i=np.where(near)[0][m[near].argmax()]; back=(tau<tau[i])&(tau>-25); j=np.where(back)[0][m[back].argmin()]
    out[U]=dict(top_sd=round(float(m[i]),2),top_s=round(float(tau[i]),1),drop_sd=round(float(m[j]),2),drop_s=round(float(tau[j]),1)); print(U,out[U],' every 2 s from -30:',[round(float(m[k]),2) for k in range(100,441,20)])
Path(__file__).with_suffix('.json').write_text(json.dumps(out,indent=1))
