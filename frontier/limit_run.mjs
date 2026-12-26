// One size of the machine through its life: operating bins for fatigue, extreme turbulence for strain and clearance.
// usage: limit_run.mjs scale [seconds=300] [seed=11]   prints one JSON line. Assumptions are listed in limit-result.md.
import fs from 'node:fs';import {createTurbine,prepare,windClass} from '../sim/turbine.js'
import {turbulenceBox} from '../sim/wind.js'
const s=+process.argv[2],T=+(process.argv[3]||300),seed=+(process.argv[4]||11),wavesOff=process.argv[5]==='nowaves',D=p=>JSON.parse(fs.readFileSync(new URL('../data/'+p,import.meta.url)))
const ref=D('reference.json'),P=prepare(ref,{scale:s}),sections=[0,4,9,14,19,24,29,34,39]
// East Coast site of the reference repository (Stewart et al. 2016): wind Weibull 9.767, 2.12; expected Hs and Tp by wind speed
const Us=[4,6,8,10,12,14,16,18,20,22,24],Hs=[1.102,1.179,1.316,1.537,1.836,2.188,2.598,3.061,3.617,4.027,4.4],Tp=[8.515,8.31,8.006,7.651,7.441,7.461,7.643,8.047,8.521,8.987,9.3]
// protect:false: these are cases of normal running. At a mean of 22 to 24 m/s our quick cut-out at 25 m/s would stop the machine in the longer gusts, and a stopped blade swinging edgewise would be counted as running.
// Every wind speed has its own box, wide enough for the rotor (it grows with it) and long enough not to repeat itself in the run.
const boxFor=U=>{let nx=256;while(nx*12<(T+40)*U&&nx<2048)nx*=2;return turbulenceBox({nx,seed:seed*100+U,dy:11*Math.max(1,s)})}
const cdf=u=>1-Math.exp(-((u/9.767)**2.12)),bins=[]
const run=(U,TI,h,tp)=>{const t=createTurbine(ref,{prepared:P,box:boxFor(U),U,TI,Hs:wavesOff?0:h,Tp:tp,seed,sections,protect:false});const warm=40;const mud=[],sec=sections.map(()=>[[],[]]);let e=0,c=99,tipMax=-99,k=0
 while(t.state.time<T+warm&&!t.state.broken){t.step(.05);const S=t.state;if(S.time<warm)continue;mud.push(S.mudFA);sections.forEach((_,j)=>{sec[j][0].push(S.sec[2*j]);sec[j][1].push(S.sec[2*j+1])});e=Math.max(e,S.strain);c=Math.min(c,S.minClearance);tipMax=Math.max(tipMax,S.tip[0].flap)}
 return {U,mud,sec,strain:e,clear:c,tip:tipMax,broken:t.state.broken}}
// rainflow by the four-point rule, residue doubled
export function rainflow(x){const p=[];for(const v of x){const n=p.length;if(n>1&&(p[n-1]-p[n-2])*(v-p[n-1])>=0)p[n-1]=v;else if(!n||v!==p[n-1])p.push(v)}const out=[],go=q=>{const st=[];for(const v of q){st.push(v);while(st.length>=4){const [a,b,c,d]=st.slice(-4),r=Math.abs(b-c);if(r<=Math.abs(a-b)&&r<=Math.abs(c-d)){out.push([r,(b+c)/2]);st.splice(-3,2)}else break}}return st};const res=go(p);const before=out.length;go(res.concat(res));return out.concat()}
const year=365.25*86400,life=25*year
// steel: DNV curve D in sea water with cathodic protection, thickness effect, design factor 3
const Ro=5*s,t=.055341*s,W=Math.PI/4*(Ro**4-(Ro-t)**4)/Ro,thk=(55.341*s/25)**.2
const steel=(r)=>{const S=r/W/1e6*thk;if(S<=0)return 0;const N=Math.min(1e30,S>Math.pow(10,(11.764-6)/3)?10**11.764/S**3:10**15.606/S**5);return 1/N}
// glass laminate at the trailing edge and carbon at the spar, shifted Goodman line on strain
const good=(amp,mean,Rt,Rc,m,gm,gf)=>{const num=Rt+Rc-Math.abs(2*gm*mean-Rt+Rc),N=num<=0?1:Math.max(1,(num/(2*gf*amp))**m);return 1/N}
let dMud=0,dTE=sections.map(()=>0),dSp=sections.map(()=>0),avail=0,maxS=0,clr=99
const pitchAxis=ref.elastic.rows.map(q=>q[1])
for(let b=0;b<Us.length;b++){const U=Us[b],pr=cdf(U+1)-cdf(U-1);avail+=pr;const r=run(U,windClass(U),Hs[b],Tp[b]);if(r.broken){console.error('broke',s,U,r.broken.why)}const scale=pr*life/T
 let d=0;for(const [rg] of rainflow(r.mud))d+=steel(rg);dMud+=d*scale*3
 const bin={U,mudDamageShare:d*scale*3,clear:r.clear,strain:r.strain,tip:r.tip};bins.push(bin);const before=[...dTE]
 sections.forEach((i,j)=>{const c=P.chord[i],xTE=Math.max(P.half[i]*(i<3?1:0),(1-pitchAxis[i])*c*.95),te=r.sec[j][0].map((m,k)=>r.sec[j][1][k]*xTE/P.EIe[i]*-1),sp=r.sec[j][0].map(m=>-m*P.half[i]/P.EIf[i])
  for(const [rg,mn] of rainflow(te))dTE[j]+=good(rg/2,mn,.01366,.01064,10,2.205,1.634)*scale
  for(const [rg,mn] of rainflow(sp))dSp[j]+=good(rg/2,mn,.0135,.00914,14,2.205,1.634)*scale});bin.edge=dTE.map((x,j)=>+(x-before[j]).toPrecision(3))}
const etm=U=>.14*2*(.072*(9.767*.8862/2+3)*(U/2-4)+10)/U
const ex=[10,11,12,14,18,24].map(U=>run(U,etm(U),Hs[Us.findIndex(x=>x>=U)],Tp[Us.findIndex(x=>x>=U)]));for(const r of ex){maxS=Math.max(maxS,r.strain);clr=Math.min(clr,r.clear)}
const free=createTurbine(ref,{prepared:P,U:3,TI:0,shear:0,Hs:0,omega0:.3/s,gravity:false});for(let i=0;i<30/.05*s;i++)free.step(.05)
const tip=Math.max(...ex.map(r=>r.tip))
console.log(JSON.stringify({scale:s,MW:+(15*s*s).toFixed(1),seed,T,wavesOff,towerHz:P.modesTower[0],bladeHz:P.modesBlade.slice(0,2),rpm:P.ctl.vsRefSpd*30/Math.PI,availability:avail,damage:{edgeAlong:dTE.map((x,j)=>[+(P.r[sections[j]]/P.L).toFixed(2),+x.toPrecision(3)]),mudline:dMud,edgewise:Math.max(...dTE),edgeAt:P.r[sections[dTE.indexOf(Math.max(...dTE))]]/P.L,spar:Math.max(...dSp),spAt:P.r[sections[dSp.indexOf(Math.max(...dSp))]]/P.L},extreme:{strain:maxS,clear:clr,tipMax:tip,freeClear:free.state.minClearance},bins,broken:ex.concat().filter(r=>r.broken).map(r=>[r.U,r.broken.why])}))
