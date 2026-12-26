"""Moment at the tower ring 106 m up in a gust, published machine, two codes. usage: ring_by_openfast.py RUN_DIR     -> validation/ring_by_openfast.json
OpenFAST does not print that ring. Its own shear and moment at the tower top, carried down 38 m, plus the push of the swinging tower above the ring and of the weight that leans over it, give it.
The same sum taken down to the foot is laid beside the foot moment OpenFAST does print: that shows how good the sum is."""
import sys,json,subprocess,numpy as np; from pathlib import Path
here=Path(__file__).resolve().parent; R=str(here.parent)+'/'; sys.path.insert(0,str(here)); from read_outb import read; out=[]
ref=json.load(open(R+'data/reference.json')); S=np.array([[q[0],q[3]] for q in ref['support']['rows']]); H=144.386
JS="""import {createTurbine} from '%ssim/turbine.js';import {model,UNBREAKABLE,STIFF} from '%svalidation/probe.mjs';const A=+process.argv.at(-1);const {ref,P}=model(UNBREAKABLE),t=createTurbine(ref,{prepared:P,U:11,TI:0,Hs:0,protect:false,dt:.01,...STIFF,rings:true}),k=P.rings.findIndex(r=>Math.round(r.z)===106),R=[];while(t.state.time<80)t.step(.05);t.set({gust:{A,T:10.5,delay:40}});while(t.state.time<145){t.step(.05);const S=t.state;R.push([S.time-81.1,S.towerBaseM/1e6,S.ringM[k]/1e6,S.towerWallM/1e6,S.towerTop[0]])}console.log(JSON.stringify(R))"""%(R,R)
for A in ('4.06','9'):
    x=read(next(Path(sys.argv[1]).glob(f'G11_{A}/*/*Monopile.outb'))); t=x['Time']; 
    dt=t[1]-t[0]
    def M(z,base=False):
        z_=np.linspace(z,H,200); m=np.interp(z_,S[:,0],S[:,1]); sh=((z_-15)/(H-15))**1.9
        X=x['PtfmSurge']; th=np.radians(x['PtfmPitch']); td=x['YawBrTDxt']; f=lambda s,q: X+th*(q-0)+td*s
        k=np.ones(int(.2/dt))/int(.2/dt); acc=lambda y: np.convolve(np.gradient(np.gradient(y,t),t),k,'same')
        ax,at,ad=acc(X),acc(th),acc(td)
        tw=lambda s,q: ax+at*q+ad*s
        top=x['YawBrMyp']*1e3+x['YawBrFxp']*1e3*(H-z)
        own=np.array([-np.trapezoid(m*(ax[i]+at[i]*z_+ad[i]*sh)*(z_-z),z_) for i in range(len(t))])
        dz=td*(1-((z-15)/(H-15))**1.9)+th*(H-z); lean=948e3*9.81*dz
        return top+own+lean
    a=M(106.);b=M(15.); w=(t>30)&(t<65); of=x['TwrBsMyt']*1e3
    c=np.array(json.loads(subprocess.check_output(['node','--input-type=module','-e',JS,'--',A]))); q=(c[:,0]>30)&(c[:,0]<65)
    print(A,'OpenFAST foot %.0f, my sum of it %.0f; ring 106 by sums %.1f'%(of[w].max()/1e6,b[w].max()/1e6,a[w].max()/1e6),'| core foot %.0f ring %.1f %.1f'%(c[q,1].max(),c[q,2].max(),c[q,3].max()), 'share OF %.3f core %.3f'%(a[w].max()/of[w].max(),c[q,2].max()/c[q,1].max()))
    out.append(dict(gust=float(A),U=11,openfast=dict(foot=of[w].max()/1e6,foot_by_this_sum=b[w].max()/1e6,ring_106=a[w].max()/1e6),core=dict(foot=c[q,1].max(),ring_106=c[q,2].max())))
(here/'ring_by_openfast.json').write_text(json.dumps(out,indent=1,default=float)+'\n')
