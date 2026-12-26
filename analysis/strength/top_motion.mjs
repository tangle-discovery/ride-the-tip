// How hard the tower top shakes: highest acceleration of the nacelle in the hardest running case, in the storm, in the strongest wind she runs in, and in a gust that meets a lost grid.
// The files in analysis/loads hold moments only; machines on their feet, the roof, the crane and people need the acceleration. Straight from the physics core, cases word for word those of analysis/common/make_loads.mjs.
// usage: node top_motion.mjs OUT.json [seconds=300] [only=names,with,commas]; results are added to OUT.json. About three minutes of one core a case.
import fs from 'node:fs'; import { turbulenceBox } from '../../sim/wind.js'; import { createTurbine, prepare, designGust } from '../../sim/turbine.js'
const [file, T = 300, only] = process.argv.slice(2), ref = JSON.parse(fs.readFileSync(new URL('../../data/reference.json', import.meta.url))), P = prepare(ref)
const Hs = U => 0.9 + 0.0085 * U * U, Tp = U => 5.5 + 0.8 * Math.sqrt(U) + 1.0 * Hs(U) * .5, sg = U => 2 * .14 * (0.072 * (10 / 2 + 3) * (U / 2 - 4) + 10)
const runs = [['dlc61_U50', { U: 50, TI: .11, shear: .11, Hs: 9, Tp: 13, mode: 'feather', pitch0: Math.PI / 2, omega0: 0.01, seed: 5 }], ...[12, 24].map(U => [`dlc13_U${U}`, { U, TI: sg(U) / U, Hs: Hs(U), Tp: Tp(U), seed: 7 + U, protect: false }]),
  ...[11.4, 24].map(U => [`gust_grid_loss_U${U}`, { U, TI: 0, Hs: Hs(U), Tp: Tp(U), seed: 1 }])]
for (const [n, o] of runs.filter(r => !only || only.split(',').includes(r[0]))) { let nx = 256; while (nx * 12 < (+T + 60) * o.U && nx < 2048) nx *= 2
  const stop = n.startsWith('gust'), t = createTurbine(ref, { prepared: P, ...o, ...(o.TI ? { box: turbulenceBox({ nx, seed: o.seed }) } : {}) }), s = t.state, v = t.v, N = v.length, IT = N - 5, r = { fa: 0, ss: 0, both: 0, omega: 0, base: 0, thrust: 0, strain: 0 }
  let a = 0, b = 0, was = null, lost = false; const end = stop ? 180 : +T + 60
  if (stop) { while (s.time < 100) t.step(.05); t.set({ gust: { A: designGust(o.U), T: 10.5 } }) }                       // the grid is lost as the gust passes its top, 5.25 s in
  while (s.time < end && !s.broken) { if (stop && !lost && s.time > 105.25) { t.set({ gridLost: true }); lost = true } t.step(.05); a = v[IT] + v[IT + 1]; b = v[IT + 2] + v[IT + 3]
    if (was && s.time >= 60) { const x = (a - was[0]) / .05, y = (b - was[1]) / .05, h = Math.hypot(x, y); r.fa = Math.max(r.fa, Math.abs(x)); r.ss = Math.max(r.ss, Math.abs(y)); r.omega = Math.max(r.omega, s.omega); r.base = Math.max(r.base, s.towerBaseM); r.thrust = Math.max(r.thrust, Math.abs(s.thrust)); if (s.strain > r.strain) { r.strain = s.strain; r.strain_at = s.strainAt } if (h > r.both) { r.both = h; r.at = +s.time.toFixed(1) } } was = [a, b] }
  r.broken = s.broken; r.seconds = end; console.log(n, JSON.stringify(r)); const d = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file)) : { unit: 'm/s2 at the tower top, N m, N, rad/s', runs: {} }; d.runs[n] = r; fs.writeFileSync(file, JSON.stringify(d, null, 1)) }
