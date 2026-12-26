// Bending of blade 1 at work, for frontier/craft_ice.py: moments about its own chord and across it, for the last 30 s of 50 s in rough wind.
// usage: node frontier/craft_ice.mjs   writes frontier/craft_ice_moments.json
import fs from 'node:fs'
import { createHash } from 'node:crypto'
import { createTurbine, prepare, windClass } from '../sim/turbine.js'
const core = Object.fromEntries(['turbine.js', 'beam.js', 'wind.js'].map(n => [n, createHash('sha256').update(fs.readFileSync(new URL('../sim/' + n, import.meta.url))).digest('hex').slice(0, 12)])) // which core this was run on
const ref = JSON.parse(fs.readFileSync(new URL('../data/reference.json', import.meta.url))), P = prepare(ref), at = [10, 20, 30, 40, 45], out = { core, eta: at.map(i => +(P.r[i] / P.L).toFixed(4)), cases: [] }
for (const U of [8, 16]) { const t = createTurbine(ref, { prepared: P, U, TI: windClass(U), Hs: 0, Tp: 7, seed: 7, sections: at, dt: 0.02 }), c = { U, omega: 0, flap: at.map(() => []), edge: at.map(() => []) }; let k = 0, w = 0
  while (t.state.time < 50) { t.step(0.1); if (t.state.time < 20) continue; at.forEach((_, j) => { c.flap[j].push(Math.round(t.state.sec[2 * j])); c.edge[j].push(Math.round(t.state.sec[2 * j + 1])) }); w += t.state.omega; k++ } c.omega = w / k; out.cases.push(c) }
fs.writeFileSync(new URL('craft_ice_moments.json', import.meta.url), JSON.stringify(out)); console.log(out.eta, out.cases.map(c => [c.U, c.omega, c.edge.map(e => (Math.max(...e) - Math.min(...e)) / 2e6), c.flap.map(e => (Math.max(...e) - Math.min(...e)) / 2e6)]))
