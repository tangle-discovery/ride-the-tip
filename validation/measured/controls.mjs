// Could the wake test have failed? The same pitch steps with the core's wake made instant, twice as fast and twice as slow. The changed cores are text copies in a temporary folder; sim/ is not touched. Also: core and OpenFAST on one Phase VI input.
// usage: node validation/measured/controls.mjs   -> validation/measured/controls.json
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { pathToFileURL } from 'node:url'
import { createTurbine } from '../../sim/turbine.js'
import { machines, transient, csv } from './machines.mjs'
const here = new URL('.', import.meta.url), sim = new URL('../../sim/', here), src = fs.readFileSync(new URL('turbine.js', sim), 'utf8'), line = 'const t1 = 1.1 / (1 - 1.3'
if (src.split(line).length !== 2) throw new Error('wake line not found once: the core changed, look again')
const out = { wake: {}, phase6_same_input: [] }, sum = c => { const { oldenburg } = machines(c), o = {}; for (const [d, a, b] of [['rising', 5, -0.9], ['falling', -0.9, 5]]) { const s = oldenburg(a, b); for (const q of ['thrust', 'flap']) { const x = transient(s.t, s[q]); o[`${q} ${d}`] = { overshoot: x.overshoot, recovery: x.recovery } } } return o }
out.wake['as built'] = sum(createTurbine)
for (const [name, k] of [['instant (times x 0.01)', 0.01], ['times x 0.5', 0.5], ['times x 2', 2]]) {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'wake-')); for (const f of fs.readdirSync(sim)) fs.copyFileSync(new URL(f, sim), path.join(d, f))
  fs.writeFileSync(path.join(d, 'turbine.js'), src.replace(line, `const t1 = ${k} * 1.1 / (1 - 1.3`)); out.wake[name] = sum((await import(pathToFileURL(path.join(d, 'turbine.js')))).createTurbine); fs.rmSync(d, { recursive: true }) }
// the experimenters' second route to the same loads, from measured velocities
{ const L = csv('../../data/measured/oldenburg_1p8m/loads_reconstructed.csv'); out.second_route = {}; for (const [q, n] of [['F_thrust', 'thrust'], ['M_flap', 'flap']]) for (const [d, k] of [['rising', 'pos'], ['falling', 'neg']]) for (const v of ['recon', 'reconUA']) { const x = transient(L.t_s, L[`${q}_${v}_${k}`]); out.second_route[`${n} ${d}, ${v}`] = { overshoot: x.overshoot, recovery: x.recovery } } }
// OpenFAST r-test UAE_Upwind_Rigid_WRamp_PwrCurve.outb, commit dd5feaaa: RotTorq, RotThrust (kN m, kN) as the wind ramps 1 m/s per second; density 1.225, 71.9 rpm
const OF = [[7, 0.823, 1.285], [9, 1.349, 1.611], [11, 1.316, 1.746], [15, 1.078, 2.305], [20, 1.163, 3.055]], { phase6 } = machines(createTurbine)
for (const [U, q, t] of OF) { const c = phase6(U, { polars: 'deck', rho: 1.225, rpm: 71.9 }); out.phase6_same_input.push({ U, torque_openfast: q * 1000, torque_core: c.torque, thrust_openfast: t * 1000, thrust_core: c.thrust }) }
fs.writeFileSync(new URL('controls.json', here), JSON.stringify(out, (k, v) => typeof v === 'number' ? +v.toPrecision(4) : v, 1)); for (const k in out.wake) console.log(k, JSON.stringify(out.wake[k], (k, v) => typeof v === 'number' ? +v.toPrecision(3) : v)); console.log(JSON.stringify(out.second_route)); console.table(out.phase6_same_input)
