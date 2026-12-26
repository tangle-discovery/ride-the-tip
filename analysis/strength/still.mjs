// The still case: no air, no waves, rotor held. What weight alone leaves in the blade root moments of the core, and so in every load series: moment of the three blades at the hub, added up as base.hub_moments does.
//   node still.mjs OUT.json      by hand beside it: blade masses times their distance ahead of the root plane
import fs from 'node:fs'; import { createTurbine, prepare } from '../../sim/turbine.js'
const ref = JSON.parse(fs.readFileSync(new URL('../../data/reference.json', import.meta.url))), P = prepare(ref), out = []
for (const az of [0, 30, 60, 90]) for (const gravity of [true, false]) {
  const t = createTurbine(ref, { prepared: P, U: .001, TI: 0, shear: 0, Hs: 0, Tp: 7, seed: 1, mode: 'manual', pitchCmd: 0, pitch0: 0, omega0: 0, gravity, torqueScale: 0, protect: false })
  const s = t.state, IP = t.q.length - 1; let n = 0, My = 0, Mz = 0, f = [0, 0, 0], T = 0
  while (s.time < 60) { t.q[IP] = az * Math.PI / 180; t.v[t.v.length - 1] = 0; t.step(.05); if (s.time > 40) { n++; T += s.thrust; for (let b = 0; b < 3; b++) { const a = az * Math.PI / 180 + b * 2 * Math.PI / 3; My += s.rootFlap[b] * Math.cos(a); Mz += s.rootFlap[b] * Math.sin(a); f[b] += s.rootFlap[b] } } }
  out.push({ azimuth: az, now: s.azimuth * 180 / Math.PI, gravity, My: My / n, Mz: Mz / n, flap: f.map(x => x / n), thrust: T / n })
}
for (const o of out) console.log(JSON.stringify(o)); fs.writeFileSync(process.argv[2], JSON.stringify({ about: 'moment of the blades at the hub from weight alone in the core, N m; + tilts the rotor back', runs: out }, null, 1))
