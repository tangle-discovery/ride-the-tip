// The same question as disc_gust.py, asked of the Mann model itself: its spectral tensor integrated over wave numbers, no box, no FFT.
// Whole-rotor gust = standard deviation of the wind averaged over the disc / that at one point.
import {mannColumns} from '../sim/wind.js'
const L=33.6,G=3.9,R=121,rad=[.3,.55,.75,.92].map(x=>x*R)
const J0=x=>{let s=0;const n=24+Math.ceil(x);for(let i=0;i<n;i++)s+=Math.cos(x*Math.sin(Math.PI*(i+.5)/n));return s/n} // ring average of a wave
const N=+(process.argv[2]||70),lo=Math.log(2e-5),hi=Math.log(3),h=(hi-lo)/N,W=q=>rad.reduce((s,r)=>s+J0(q*r),0)/4,cut=[0,Math.PI/(256*12),2*Math.PI/7200]
let T=cut.map(()=>0),D=cut.map(()=>0),far=0;const filt=[]
for(let a=0;a<N;a++){const k1=Math.exp(lo+(a+.5)*h);for(let b=0;b<N;b++){const q=Math.exp(lo+(b+.5)*h),w=W(q)**2,nt=36;for(let t=0;t<nt;t++){const th=2*Math.PI*(t+.5)/nt,k2=q*Math.cos(th),k3=q*Math.sin(th),C=mannColumns(k1,k2,k3,L,G),p=(C[0]**2+C[1]**2+C[2]**2)*k1*h*q*q*h*2*Math.PI/nt;cut.forEach((c,i)=>{if(k1>=c){T[i]+=p;D[i]+=p*w}});far+=p*Math.cos(k2*222)}}}
console.log('Mann model, grid',N,': whole-rotor gust',Math.sqrt(D[0]/T[0]).toFixed(3),'of the point value;',Math.sqrt(D[1]/T[1]).toFixed(3),'for waves up to 6.1 km, twice our box, which is what its longest wave stands for;',Math.sqrt(D[2]/T[2]).toFixed(3),'up to 7.2 km; opposite edges correlate',(far/T[0]).toFixed(3))
