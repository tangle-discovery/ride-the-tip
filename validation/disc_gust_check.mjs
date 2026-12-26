// Gusts that cover the whole rotor: what the box can hold, wave by wave, against the wind model itself (validation/disc_gust.mjs).
// No random numbers: the waves the box is made of are summed directly. A narrow box has no room for wide eddies.
// The model number is for waves up to twice the box length, which is what the box's longest wave stands for.
// Then four real boxes, to see that "one unit of turbulence" arrives as one unit where the blades read it.
import {turbulenceBox,mannColumns} from '../sim/wind.js'
const L=33.6,G=3.9,rad=[.3,.55,.75,.92].map(x=>x*121)
const J0=x=>{let s=0;const n=24+Math.ceil(x);for(let i=0;i<n;i++)s+=Math.cos(x*Math.sin(Math.PI*(i+.5)/n));return s/n}
const memo=new Map(),W=q=>{const k=Math.round(q*1e5);if(!memo.has(k))memo.set(k,rad.reduce((s,r)=>s+J0(q*r),0)/4);return memo.get(k)}
export function holds(pad,nx=256,dx=12,n=32,d=11){const m=n*pad;let T=0,D=0;const w=(i,n,d)=>2*Math.PI*(i<=n/2?i:i-n)/(n*d)
 for(let i=0;i<nx/2;i++)for(let j=0;j<m;j++)for(let k=0;k<m;k++){if(j===m/2||k===m/2)continue;const k1=w(i,nx,dx),k2=w(j,m,d),k3=w(k,m,d);if(!i&&!j&&!k)continue;const C=mannColumns(k1,k2,k3,L,G),p=(C[0]**2+C[1]**2+C[2]**2)*(i?2:1),q=Math.hypot(k2,k3);T+=p;if(q<.2)D+=p*W(q)**2}
 return Math.sqrt(D/T)}
const want=.416,wide=process.argv[2]==='wide',h=(wide?[1,2,4]:[1,2]).map(p=>holds(p)),b=[1,2,3,4].map(seed=>{const x=turbulenceBox({seed}),o=[0,0,0];let s=0,n=0;for(let a=6;a<3072;a+=12)for(let k=0;k<64;k++){const r=121*Math.sqrt((k+.5)/64),t=k*2.39996;x.sample(a,r*Math.sin(t),150+r*Math.cos(t),o);s+=o[0]**2;n++}return Math.sqrt(s/n)})
const ok=Math.abs(h[1]/want-1)<.08&&b.every(x=>Math.abs(x-1)<.08)
console.log(ok?'ok   ':'FAIL ',`whole-rotor gust as a share of the gust at one point: model ${want}, our box ${h[1].toFixed(3)}, a box only as wide as we keep ${h[0].toFixed(3)}, twice as wide again ${wide?h[2].toFixed(3):'0.438 (worked out on 24 December; to do it again: argument "wide")'}; turbulence delivered at the blades ${b.map(x=>x.toFixed(2)).join(' ')} of what was asked`)
process.exit(ok?0:1)
