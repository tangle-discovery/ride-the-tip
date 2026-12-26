// Similarity: with no gravity, no shear and no water the scaled rotor must repeat itself (power s^2, moment s^3, tip s).
import fs from 'node:fs';import {createTurbine} from '../sim/turbine.js'
const ref=JSON.parse(fs.readFileSync(new URL('../data/reference.json',import.meta.url)));let b
for(const s of [1,.5,1.5]){const t=createTurbine(ref,{scale:s,U:12,TI:0,shear:0,Hs:0,gravity:false,dt:.01*s});while(t.state.time<150*s)t.step(.05);const S=t.state,v=[S.power/s**2/1e6,S.thrust/s**2/1e6,S.rootFlap[0]/s**3/1e6,S.tip[0].flap/s];b??=v;console.log(s,v.map(x=>x.toFixed(3)).join(' '),'worst drift',(100*Math.max(...v.map((x,i)=>Math.abs(x/b[i]-1)))).toFixed(2)+'%','blade Hz x s',(t.params.modesBlade[0]*s).toFixed(4),'tower Hz',t.params.modesTower[0].toFixed(4))}
