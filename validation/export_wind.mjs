// Write the page's turbulence box as HAWC binaries for OpenFAST. usage: export_wind.mjs OUTDIR seed U TI [NX]     NX: planes along the wind, 12 m apart (256)
import fs from 'node:fs';import {turbulenceBox} from '../sim/wind.js'
const [dir,seed,U,TI,NX=256]=process.argv.slice(2),b=turbulenceBox({seed:+seed,nx:+NX}),{nx,ny,nz}=b;fs.mkdirSync(dir,{recursive:true})
// InflowWind reads x forward, y from left (high) to right, z upward
for(let c=0;c<3;c++){const o=new Float32Array(nx*ny*nz);let p=0;for(let i=0;i<nx;i++)for(let j=ny-1;j>=0;j--)for(let k=0;k<nz;k++)o[p++]=b.f[c][(i*ny+j)*nz+k]*TI*U;fs.writeFileSync(`${dir}/${'uvw'[c]}.bin`,Buffer.from(o.buffer))}
console.log(JSON.stringify({nx,ny,nz,dx:b.dx,dy:b.dy,refHt:(nz-1)/2*b.dy}))
