// Behaviour under turbulence and abuse, from the same core the page runs.
import fs from 'node:fs'; import {createTurbine,prepare,windClass} from '../sim/turbine.js'
const ref=JSON.parse(fs.readFileSync(new URL('../data/reference.json',import.meta.url))),P=prepare(ref),f=(x,n=2)=>x.toFixed(n)
const cases={
 'NTM 11 m/s':[{U:11,TI:windClass(11)},180], 'NTM 18 m/s':[{U:18,TI:windClass(18),Hs:4,Tp:9},180],
 'gust at rated':[{U:11.5,TI:.0},60,t=>t.set({gust:{A:9,T:10.5,delay:20}})],
 'storm 42 m/s feathered':[{U:42,TI:.11,Hs:9,Tp:13},120],
 'grid lost 14 m/s':[{U:14,TI:.0},60,t=>t.set({gridLost:true})],
 'lever at fine pitch, 20 m/s':[{U:20,TI:.0},90,t=>t.set({mode:'manual',pitchCmd:0})],
 'grid lost, protection off, 14 m/s':[{U:14,TI:0,protect:false},120,t=>t.set({gridLost:true,mode:'manual',pitchCmd:.1})]}
const pick=process.argv[2];for(const [k,[o,T,go]] of Object.entries(cases)){if(pick&&!k.includes(pick))continue;const t0=performance.now(),t=createTurbine(ref,{prepared:P,...o});t.step(.05);go&&go(t)
 let mx={om:0,flap:0,base:0,strain:0,clr:99,tip:-99},p=0,c=0;while(t.state.time<T&&!t.state.broken){t.step(.05);const s=t.state;mx.om=Math.max(mx.om,s.omega*30/Math.PI);mx.flap=Math.max(mx.flap,Math.abs(s.rootFlap[0]),Math.abs(s.rootFlap[1]));mx.base=Math.max(mx.base,s.towerBaseM);mx.strain=Math.max(mx.strain,s.strain);mx.clr=Math.min(mx.clr,s.minClearance);mx.tip=Math.max(mx.tip,s.tip[0].flap);p+=s.power;c++}
 console.log(k,'| P mean',f(p/c/1e6),'MW | rpm max',f(mx.om),'| flap max',f(mx.flap/1e6),'| base',f(mx.base/1e6),'MNm | strain',f(mx.strain*1e6,0),'ue | clear',f(mx.clr),'| tip',f(mx.tip),'|',((performance.now()-t0)/t.state.time).toFixed(1),'ms per s',t.state.broken?JSON.stringify(t.state.broken):'','\n   ',t.log.map(l=>l.t+' '+l.text).join('; '))}
