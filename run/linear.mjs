// The running core, made linear: how acceleration answers a small push in each of its 17 unknowns, at many rotor angles, without air. Input to run/campbell.py.
// Nothing in the core is changed for this: unknowns are set from outside, one very short step is taken, and the change of speed is read.
// usage: linear.mjs published|drawn|drawn-head|drawn-head-blades|drawn-support OUT.json    (drawn-X: the drawn machine with X taken from the published one, at 7.56 rpm only: tests of WHY the beat differs)     lines: { rpm, azimuths, A: [[17 x 34 numbers], ...] }
import fs from 'node:fs'; import { createTurbine, prepare } from '../sim/turbine.js'; import { refOf } from './machine.mjs'
const [w, out] = process.argv.slice(2), [base, ...without] = w.split('-'), pub = refOf('published'), own = refOf(base), gp = without.includes('head') && prepare(pub).g
const r0 = { ...own, ...(gp ? { geom: Object.fromEntries(Object.keys(own.geom).filter(k => gp[k] !== undefined).map(k => [k, gp[k]])) } : {}), ...(without.includes('blades') ? { elastic: pub.elastic } : {}), ...(without.includes('support') ? { support: pub.support } : {}) }, ref = { ...r0, polars: r0.polars.map(p => p.map(q => [q[0], 0, 0, 0])) }, P = prepare(ref), NAZ = 12, dt = 1e-5, rows = []
for (const rpm of without.length ? [7.56] : [0, 2, 4, 5, 6, 7, 7.56, 8.5, 9.5]) { const om = rpm * Math.PI / 30, A = [], az = []
  const t = createTurbine(ref, { prepared: P, U: .5, TI: 0, shear: 0, Hs: 0, dt, omega0: om, pitch0: 0, mode: 'manual', pitchCmd: 0, torqueScale: 0, Utower: false, protect: false, torsion: false }), N = t.q.length, IP = N - 1
  // pushes round the unbent machine
  const eq = new Float64Array(N), acc = (dq, dv, psi) => { for (let i = 0; i < N; i++) { t.q[i] = eq[i] + (dq[i] || 0); t.v[i] = dv[i] || 0 } t.q[IP] = psi + (dq[IP] || 0); t.v[IP] = om + (dv[IP] || 0); const v0 = Float64Array.from(t.v); t.state.broken = null; t.step(dt); return Float64Array.from(t.v, (v, i) => (v - v0[i]) / dt) }
  for (let k = 0; k < NAZ; k++) { const psi = 2 * Math.PI * k / NAZ, M = []; az.push(psi)
    for (let j = 0; j < 2 * N; j++) { const h = j % N === IP ? 1e-5 : 1e-3, d = s => { const a = {}; a[j % N] = s * h; return j < N ? acc(a, {}, psi) : acc({}, a, psi) }, p = d(1), m = d(-1); M.push(Array.from(p, (x, i) => (x - m[i]) / (2 * h))) }
    A.push(M) } // A[k][j][i]: d acceleration i / d state j
  rows.push({ rpm, az, A }); process.stderr.write(rpm + ' ') }
fs.writeFileSync(out, JSON.stringify({ machine: w, N: 17, rows }))
