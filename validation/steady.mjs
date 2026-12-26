// Steady rotor against the published table: rigid rotor at the published speed and pitch, then the free machine under its own controller.
import fs from 'node:fs'; import {createTurbine,prepare} from '../sim/turbine.js'
const D=p=>JSON.parse(fs.readFileSync(new URL('../data/'+p,import.meta.url)))
const ref=D('reference.json'),T=D('rotor_performance.json'),col=k=>T.columns.indexOf(k),P=prepare(ref)
console.log('blade Hz',P.modesBlade.map(x=>x.toFixed(3)).join(' '),'| tower Hz',P.modesTower.map(x=>x.toFixed(3)).join(' '),'| blade kg',P.bladeMass.toFixed(0))
const at=(u,k)=>{const c=col(k),R=T.rows;for(let i=1;i<R.length;i++)if(u<=R[i][0])return R[i-1][c]+(R[i][c]-R[i-1][c])*(u-R[i-1][0])/(R[i][0]-R[i-1][0])}
const run=(u,mode)=>{const pub={p:at(u,'Power [MW]'),t:at(u,'Thrust [MN]'),th:at(u,'Pitch [deg]'),om:at(u,'Rotor Speed [rpm]'),m:at(u,'Blade Moment [MNm]')}
 const rigid=mode==='rigid',t=createTurbine(ref,{prepared:P,U:u,TI:0,shear:0,Hs:0,rigid,fixed:rigid,gravity:!rigid,pitch0:pub.th*Math.PI/180,omega0:pub.om*Math.PI/30,Utower:!rigid})
 t.step.call; const n=rigid?800:20000,k0=n-Math.round(2*Math.PI/t.state.omega/0.01);let s=[0,0,0,0,0,0,0],c=0;for(let i=0;i<n;i++){t.step(0.01000001);if(i>=k0){const S=t.state;[ (rigid?S.aeroTorque*S.omega*0.95756:S.power)/1e6,S.thrust/1e6,S.pitch[0]*180/Math.PI,S.omega*30/Math.PI,S.rootFlap[0]/1e6,S.tip[0].flap,S.towerTop[0]].forEach((x,j)=>s[j]+=x);c++}}
 return {u,pub,s:s.map(x=>x/c),clr:t.state.minClearance,b:t.state.broken}}
if(process.argv[2]) { for(const m of ['rigid','free']){console.log(m,' U |  P pub  P | thrust pub  T | pitch pub  th | rpm pub rpm | flap pub M | tip m | tower m | clearance')
 for(const u of process.argv.slice(2).map(Number)){const r=run(u,m),p=r.pub,s=r.s,f=x=>x.toFixed(2);console.log(u,'|',f(p.p),f(s[0]),'|',f(p.t),f(s[1]),'|',f(p.th),f(s[2]),'|',f(p.om),f(s[3]),'|',f(p.m),f(s[4]),'|',f(s[5]),'|',f(s[6]),'|',f(r.clr),r.b?r.b.why:'')}}}
