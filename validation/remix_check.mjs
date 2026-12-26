// Machines a stranger might make. Each must start, run 40 s of turbulent wind, keep rated power and stay whole.
// usage: remix_check.mjs [NAME]   with no name: all, in separate processes
import fs from 'node:fs';import {spawn} from 'node:child_process';import {fileURLToPath} from 'node:url';import {remix} from '../sim/remix.js';import {createTurbine,windClass} from '../sim/turbine.js'
const ref=JSON.parse(fs.readFileSync(new URL('../data/reference.json',import.meta.url))),ms={
 'as published':{},'two blades':{blades:2},'four blades':{blades:4},'farm size, on land':{size:.11,onLand:true,shear:.2},'22 MW':{size:1.211}}
const one=process.argv[2]
if(!one){let bad=0;await Promise.all(Object.keys(ms).map(k=>new Promise(r=>{const c=spawn(process.execPath,[fileURLToPath(import.meta.url),k],{stdio:'inherit'});c.on('exit',x=>{bad+=x?1:0;r()})})));process.exit(bad?1:0)}
const m=remix(ref,ms[one]),i=m.info,run=(U,TI,T)=>{const t=createTurbine(m.ref,{...m.options,U,TI,seed:3});let p=0,n=0,mx=0,clr=99,peak=0;while(t.state.time<T&&!t.state.broken){t.step(.05);if(t.state.time>T*.4){p+=t.state.power;n++;peak=Math.max(peak,t.state.power)}mx=Math.max(mx,t.state.strain);clr=Math.min(clr,t.state.minClearance)}return{p:p/n,mx,clr,broken:t.state.broken,rpm:t.state.omega*9.549,floor:t.state.windEst}}
const T=Math.max(8,40*Math.min(1,ms[one].size||1)),a=run(14,windClass(14),T),b=run(8,0,Math.max(5,T/2)),good=!a.broken&&!b.broken&&Math.abs(a.p/1e6/i.ratedMW-1)<.05
console.log(good?'ok   ':'FAIL ',one.padEnd(19),`rotor ${i.rotor.toFixed(0)} m, ${i.ratedMW.toFixed(2)} MW at ${i.ratedRpm.toFixed(1)} rpm, tsr ${i.tsr}, best Cp ${i.cpMax.toFixed(3)} | 14 m/s turbulent: ${(a.p/1e6).toFixed(3)} MW, strain ${(a.mx*1e6).toFixed(0)} ue, clears tower by ${a.clr.toFixed(1)} m | 8 m/s: ${(b.p/1e6).toFixed(3)} MW ${b.rpm.toFixed(1)} rpm`,a.broken?.why||'',b.broken?.why||'');process.exit(good?0:1)
