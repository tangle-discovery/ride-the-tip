// Is there a skill in it? One gust, several hands, against the machine's own controller in the same wind.
// The machine first runs 80 s to forget its start; then the gust comes at four different moments of whatever it is doing.
// A hand is a pitch angle asked for (absolute, degrees) between two times counted from the start of the gust; before and after, the controller.
// usage: verb.mjs [U] [A]    A defaults to the gust height of the design standard. Writes validation/verb_U_A.json
import fs from 'node:fs';import {createTurbine,prepare,designGust} from '../sim/turbine.js'
const ref=JSON.parse(fs.readFileSync(new URL('../data/reference.json',import.meta.url))),P=prepare(ref),d=Math.PI/180,U=+(process.argv[2]||11),A=+(process.argv[3]||designGust(U).toFixed(2))
const hands={'controller':null,'hold still from the start':[0,11,null],'8 deg, 2 s early':[-2,9,8],'8 deg, as it starts':[0,9,8],'8 deg, at the peak':[4.5,9,8],'5 deg, 2 s early':[-2,9,5],'flat (0 deg), 2 s early':[-2,9,0]}
const seed=createTurbine(ref,{prepared:P,U,TI:0,Hs:0,dt:.02}),spare=createTurbine(ref,{prepared:P,U,TI:0,Hs:0,dt:.02}),R={};while(seed.state.time<80)seed.step(.05)
console.log(`${U} m/s, gust ${A} m/s; settled: pitch ${(seed.state.pitch[0]/d).toFixed(2)} deg, ${(seed.state.omega*9.5493).toFixed(2)} rpm`)
for(let k=0;k<4;k++){for(const [n,h] of Object.entries(hands)){const t=spare;t.copyFrom(seed);t.set({mode:'auto'});const g=t.state.time+4;t.set({gust:{A,T:10.5,delay:4}});let tip=0,clr=99,rpm=0,e=0,base=0,p0=null
  while(t.state.time<g+20&&!t.state.broken){const s=t.state.time-g;if(h){if(s>=h[0]&&s<h[1]){p0??=t.state.pitch[0];t.set({mode:'manual',pitchCmd:h[2]==null?p0:h[2]*d})}else if(t.options.mode!=='auto')t.set({mode:'auto'})}t.step(.05);const S=t.state;tip=Math.max(tip,...S.tip.map(x=>x.flap));if(s>0)clr=Math.min(clr,S.minClearance);rpm=Math.max(rpm,S.omega*9.5493);base=Math.max(base,S.towerBaseM/1e6);e+=S.power*.05/3.6e6}
  (R[n]??=[]).push({tip,clr,rpm,base,e,trip:t.state.stopped,broke:t.state.broken?.why})}for(let i=0;i<29;i++)seed.step(.05)}
const rg=(a,f=1)=>`${Math.min(...a).toFixed(f)}..${Math.max(...a).toFixed(f)}`
for(const [n,a] of Object.entries(R))console.log(n.padEnd(26),'tip',rg(a.map(x=>x.tip)),'m | clears by',rg(a.map(x=>x.clr)),'| rpm',rg(a.map(x=>x.rpm),2),'| tower',rg(a.map(x=>x.base),0),'MNm | energy',rg(a.map(x=>x.e)),'kWh',a.filter(x=>x.trip).length?`| tripped ${a.filter(x=>x.trip).length} of 4`:'',a.find(x=>x.broke)?.broke||'')
fs.writeFileSync(new URL(`verb_${U}_${A}.json`,import.meta.url),JSON.stringify(R))
