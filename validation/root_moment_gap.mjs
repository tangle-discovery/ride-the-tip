// Why do both codes show about 14 MNm at the blade root at 25 m/s where the published table says 8?
// Splits this core's mean root moment into what the air does and what spin and weight do. Writes root_moment_gap.json
import fs from 'node:fs';import {createTurbine,prepare} from '../sim/turbine.js'
const J=f=>JSON.parse(fs.readFileSync(new URL(f,import.meta.url))),ref=J('../data/reference.json'),T=J('../data/rotor_performance.json'),P=prepare(ref),c=T.columns,iM=c.indexOf('Blade Moment [MNm]'),tab=u=>{const r=T.rows.map(q=>q.map(Number));let i=1;while(r[i][0]<u)i++;const f=(u-r[i-1][0])/(r[i][0]-r[i-1][0]);return r[i-1][iM]+f*(r[i][iM]-r[i-1][iM])},out=[]
for(const U of [8,10,12,16,20,25]){const t=createTurbine(ref,{prepared:P,U,TI:0,shear:0,Hs:0,dt:.02});while(t.state.time<70)t.step(.05);let tot=0,air=0,n=0;const w=P.w,cb=Math.cos(P.g.cone),sb=Math.sin(P.g.cone),c0=Math.cos(P.g.tilt),s0=Math.sin(P.g.tilt)
 while(t.state.time<100){t.step(.05);const S=t.state,p=t.bladeWorld(0),f=t.bladeForce(0),a=S.azimuth,er=[Math.cos(a)*s0,-Math.sin(a),Math.cos(a)*c0],nn=[c0,0,-s0],ez=er.map((x,i)=>cb*x-sb*nn[i]),en=er.map((x,i)=>sb*x+cb*nn[i]),d=(u,o)=>u[0]*o[0]+u[1]*o[1]+u[2]*o[2];let m=0;for(let i=0;i<P.n;i++){const F=[f[3*i],f[3*i+1],f[3*i+2]],q=[p[3*i]-p[0],p[3*i+1]-p[1],p[3*i+2]-p[2]];m+=d(q,ez)*d(F,en)-d(q,en)*d(F,ez)}air+=m;tot+=S.rootFlap[0];n++}
 out.push({U,total:tot/n/1e6,air:air/n/1e6,spinAndWeight:(tot-air)/n/1e6,table:tab(U)})}
for(const r of out)console.log(`${r.U} m/s: total ${r.total.toFixed(1)} = air ${r.air.toFixed(1)} + spin and weight ${r.spinAndWeight.toFixed(1)} | published table ${r.table.toFixed(1)} MNm`)
fs.writeFileSync(new URL('root_moment_gap.json',import.meta.url),JSON.stringify(out,null,1))
