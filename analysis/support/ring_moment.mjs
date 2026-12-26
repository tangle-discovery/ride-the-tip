// Highest bending moment at the tower's weakest ring (106 m) and at its foot in the hardest runs of analysis/loads, straight from the physics core:
// the load files hold only the foot, and thrust times arm says nothing about a stopped rotor in a storm. Also the sea bed, both directions. usage: node ring_moment.mjs OUT.json [seconds=600] [only=names,with,commas]; results are added to OUT.json
// The cases are those of analysis/common/make_loads.mjs, word for word; the foot moment must come out the same as in the files.
import fs from 'node:fs'; import { turbulenceBox } from '../../sim/wind.js'; import { createTurbine, prepare } from '../../sim/turbine.js'
const [file, T = 600, only] = process.argv.slice(2), ref = JSON.parse(fs.readFileSync(new URL('../../data/reference.json', import.meta.url))), P = prepare(ref)
const Hs = U => 0.9 + 0.0085 * U * U, Tp = U => 5.5 + 0.8 * Math.sqrt(U) + 1.0 * Hs(U) * .5, sg = U => 2 * .14 * (0.072 * (10 / 2 + 3) * (U / 2 - 4) + 10)
const runs = [['dlc61_U50', { U: 50, TI: .11, shear: .11, Hs: 9, Tp: 13, mode: 'feather', pitch0: Math.PI / 2, omega0: 0.01, seed: 5 }], ...[12, 10, 14, 18, 24].map(U => [`dlc13_U${U}`, { U, TI: sg(U) / U, Hs: Hs(U), Tp: Tp(U), seed: 7 + U, protect: false }])]
for (const [n, o] of runs.filter(r => !only || only.split(',').includes(r[0]))) { let nx = 256; while (nx * 12 < (+T + 60) * o.U && nx < 2048) nx *= 2
  const t = createTurbine(ref, { prepared: P, ...o, box: turbulenceBox({ nx, seed: o.seed }) }), s = t.state, r = { foot: 0, ring: 0, seabed: 0 }
  while (s.time < +T + 60 && !s.broken) { t.step(.05); if (s.time >= 60) { if (s.towerBaseM > r.foot) r.foot = s.towerBaseM; if (s.mudM > r.seabed) r.seabed = s.mudM; if (s.towerWallM > r.ring) Object.assign(r, { ring: s.towerWallM, at: s.time - 60, foot_then: s.towerBaseM, thrust_then: s.thrust }) } }
  r.broken = s.broken; console.log(n, JSON.stringify(r))
  const d = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file)) : { z: 106, runs: {} }; d.runs[n] = r; fs.writeFileSync(file, JSON.stringify(d, null, 1)) }
