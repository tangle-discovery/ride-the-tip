#!/usr/bin/env python3
"""The storm sea of fifty years and of one year in the 30 m of water where the pile stands.     storm_sea.py -> run/storm_sea.json
Start: the design site of the reference turbine (US East Coast, Documentation/ArchetypeOffshoreSites-DistributionParameters.xlsx, sheet DLC Inputs): 1 year 40 m/s, 9.69 m, 11.31 s; 50 years 50 m/s, 16.65 m, 18.50 s, from buoys mostly in deep water.
Three ways to bring it to depth d:
  TMA      deep-water JONSWAP times the depth function of Kitaigorodskii (Bouws, Guenther, Rosenthal, Vincent 1985, J. Geophys. Res. 90)
  Vincent  the most a saturated spectrum holds above 0.9 of the peak frequency: Hs = sqrt(alpha g d) / (pi 0.9 fp), alpha 0.0081 (Vincent 1982, CERC, ADA120681)
  ratio    Hs at most 0.55 d (measured in 5 to 9 m of water, a DTIC report seen as a search extract), or the deep value if that is lower
Highest single wave: 1.86 Hs (IEC 61400-3), but no higher than it can stand: Miche 0.142 L tanh(2 pi d / L) and 0.78 d.   Periods to try: 11.1 to 14.3 sqrt(Hs/g).
None of these papers and standards could be opened from here; formulas from memory, 0.142, 0.78 and 0.55 confirmed in search extracts only. The harder of two forecasts counts; the ratio is a ceiling measured elsewhere. Tide and storm surge at the site have no source: each metre more water allows 0.78 m more wave."""
import json, pathlib; import numpy as np
g, D = 9.81, 30.; w = np.linspace(.15, 4, 8000); SITE = {'1 year': (40, 9.686, 11.307), '50 years': (50, 16.654, 18.505)}
def number(w, d):
    k = w*w/g/np.sqrt(np.tanh(w*w*d/g))
    for _ in range(40): k = k-(g*k*np.tanh(k*d)-w*w)/(g*np.tanh(k*d)+g*k*d/np.cosh(np.minimum(k*d, 300))**2)
    return k
def tma(H, T, d, gam):
    wp = 2*np.pi/T; s = np.where(w <= wp, .07, .09); S = w**-5*np.exp(-1.25*(wp/w)**4)*gam**np.exp(-.5*((w-wp)/(s*wp))**2); S *= H*H/16/np.trapezoid(S, w); x = 2*number(w, d)*d; S *= np.tanh(x/2)**2/(1+x/np.sinh(np.minimum(x, 600))); return 4*np.sqrt(np.trapezoid(S, w)), 2*np.pi/w[S.argmax()]
# steady wave of finite height on calm water by a Fourier series (Rienecker and Fenton 1981, from memory): how high its crest stands over the water at rest
def wave(H,T,d,N=16):
    w=2*np.pi/T; k=w*w/g/np.sqrt(np.tanh(w*w*d/g)); th=np.arange(N+1)*np.pi/N; j=np.arange(1,N+1)
    U=w/k; a=.025*H; b=np.zeros(N); b[0]=a*U/np.tanh(k*d); x=np.r_[a*np.cos(th),U,b,k,U*d,.5*U*U]
    def F(x,h):
        e=x[:N+1];U=x[N+1];B=x[N+2:2*N+2];k=x[2*N+2];Q=x[2*N+3];R=x[2*N+4]; z=d+e[:,None]
        q=np.exp(j*k*(z-d));r=np.exp(-j*k*(z+d));D=1+np.exp(-2*j*k*d);S=(q-r)/D;C=(q+r)/D;c=np.cos(j*th[:,None]);s=np.sin(j*th[:,None])
        psi=-U*z[:,0]+(B*S*c).sum(1)+Q; u=-U+(B*k*j*C*c).sum(1); v=(B*k*j*S*s).sum(1)
        return np.r_[psi,.5*u*u+.5*v*v+g*e-R,e[0]-e[-1]-h,(e[0]+e[-1])/2+e[1:-1].sum(),U*k-w]   # U = phase speed
    for h in np.linspace(.05*H,H,80): 
        for it in range(40):
            f=F(x,h); J=np.empty((len(f),len(x)))
            for m in range(len(x)): y=x.astype(complex); y[m]+=1e-30j; J[:,m]=F(y,h).imag/1e-30
            sc=np.maximum(abs(J).max(0),1e-12); dx=np.linalg.lstsq(J/sc,-f,rcond=1e-13)[0]/sc; x=x+dx
            if abs(f).max()<1e-9: break
        ok=it
    return x[0],2*np.pi/x[2*N+2],ok,abs(F(x,H)).max()
r = lambda x: round(float(x), 2); out = {}
for n, (U, H, T) in SITE.items():
    for d in (D, D+3):
        ways = {'TMA': max(tma(H, T, d, q) for q in (1., 3.3)), 'Vincent': (min(H, np.sqrt(.0081*g*d)/(np.pi*.9/T)), T), 'ratio': (min(H, .55*d), T)}; o = dict(wind=U, deep=[H, T], ways={k: dict(Hs=r(a), Tp=r(b)) for k, (a, b) in ways.items()}); Hs, Tp = max(ways.values()); L = 2*np.pi/number(np.array([2*np.pi/Tp]), d)[0]
        o['hardest'] = dict(Hs=r(Hs), Tp=r(Tp), periods_to_try=[r(11.1*np.sqrt(Hs/g)), r(14.3*np.sqrt(Hs/g))]); o['single_wave'] = dict(wanted_1p86_Hs=r(1.86*Hs), miche=r(.142*L*np.tanh(2*np.pi*d/L)), solitary_0p78_d=r(.78*d), length=r(L), height=r(min(1.86*Hs, .142*L*np.tanh(2*np.pi*d/L), .78*d)), breaks=bool(1.86*Hs > min(.142*L*np.tanh(2*np.pi*d/L), .78*d))); out[f'{n}, {d:.0f} m of water'] = o; print(n, d, json.dumps(o))
# decided 24 December: design by the higher of the two ways that follow the waves into shallow water, 10.1 m and 16.3 s; the 16.5 m once, as a second line
PLATFORM = 14.4; W = []
for add in (0., 3.): cr, L, _, e = wave(1.86*10.1, 16.3, D+add); assert e < 1e-6; W.append(dict(water_added_m=add, height=r(1.86*10.1), period=16.3, crest_over_still_water=r(cr), crest_over_the_usual_sea_level=r(cr+add), platform_top=PLATFORM, over_the_platform=r(cr+add-PLATFORM))); print(W[-1])
out['design'] = dict(Hs=10.1, Tp=16.3, wind=50, second_line=dict(Hs=16.5, Tp=[14.4, 18.5]), highest_wave=W, note='3 m for tide and surge together: assumed. A breaking wave of 23.4 m and its slam: not calculated')
(pathlib.Path(__file__).resolve().parent/'storm_sea.json').write_text(json.dumps(out, indent=1)+'\n')
