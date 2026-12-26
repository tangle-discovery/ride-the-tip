// A copied machine must live the same life: copy mid-gust, run both on, compare; then prove the two are independent.
import fs from 'node:fs';import {createTurbine,prepare} from '../sim/turbine.js';import {turbulenceBox} from '../sim/wind.js'
const ref=JSON.parse(fs.readFileSync(new URL('../data/reference.json',import.meta.url))),prepared=prepare(ref),box=turbulenceBox({seed:4}),k={prepared,box,U:12,TI:.15,Hs:2,Tp:8,dt:.02}
const a=createTurbine(ref,k),b=createTurbine(ref,{...k,U:8,Hs:0});a.step(.05);a.set({gust:{A:5,T:10.5,delay:6}});while(a.state.time<8.03)a.step(.033);b.step(.05);b.copyFrom(a)
const now=JSON.stringify(a.state)===JSON.stringify(b.state);for(let i=0;i<300;i++){a.step(.04);b.step(.04)}
const worst=Math.max(...a.q.map((x,i)=>Math.abs(x-b.q[i])),Math.abs(a.state.power-b.state.power));console.log('state equal at the copy',now,'| largest difference 12 s later',worst)
a.set({mode:'manual',pitchCmd:.3});for(let i=0;i<100;i++){a.step(.04);b.step(.04)}const apart=Math.abs(a.state.tip[0].flap-b.state.tip[0].flap);console.log('after one takes the pitch: tips differ by',apart.toFixed(2),'m, other still in',b.options.mode)
if(!now||worst>0||apart<.5||b.options.mode!=='auto')process.exit(1)
