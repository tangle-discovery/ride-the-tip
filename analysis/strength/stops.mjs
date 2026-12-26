// The hardest stop: the grid is lost while a sudden gust passes (IEC 61400-1 design case 2.3), at several moments of the gust and at several speeds of the blades.
// Moments at the foot, at the weakest ring (106 m) and at the sea bed, and the acceleration of the tower top. As in analysis/support/gust_buckling.py the model does not halt at the
// strength of the tower wall, so that the whole moment is seen; whether the wall holds it is judged afterwards in tower.py. usage: node stops.mjs OUT.json [only=part of a name]
import fs from 'node:fs'; import { createTurbine, prepare, designGust } from '../../sim/turbine.js'
const [file, only = ''] = process.argv.slice(2), ref = JSON.parse(fs.readFileSync(new URL('../../data/reference.json', import.meta.url))); ref.geom = { ...ref.geom, towerWallLimit: null }
const P = prepare(ref), Hs = U => 0.9 + 0.0085 * U * U, Tp = U => 5.5 + 0.8 * Math.sqrt(U) + 1.0 * Hs(U) * .5, full = P.ctl.maxPitchRate, runs = []
for (const U of [11.4, 18, 24]) { runs.push([`U${U}_no_gust`, U, false, 0, 1]); for (const at of [2.6, 5.25, 7.9]) runs.push([`U${U}_loss_${at}s`, U, true, at, 1]) }
for (const share of [.75, .5, .35]) for (const at of [5.25, 7.9]) runs.push([`U24_loss_${at}s_rate_${share}`, 24, true, at, share])
runs.push(['U11.4_loss_5.25s_rate_0.5', 11.4, true, 5.25, .5], ['U11.4_loss_7.9s_rate_0.5', 11.4, true, 7.9, .5])
for (const [n, U, g, at, share] of runs.filter(r => r[0].includes(only))) {
  P.ctl.maxPitchRate = full
  const t = createTurbine(ref, { prepared: P, U, TI: 0, Hs: Hs(U), Tp: Tp(U), seed: 1 }), s = t.state, v = t.v, IT = v.length - 5
  const r = { rate_deg_s: full * share * 180 / Math.PI, foot: 0, ring: 0, seabed: 0, acc: 0, rpm: 0, back: 0 }; let was = null, lost = false
  while (s.time < 60) t.step(.05)
  if (g) t.set({ gust: { A: designGust(U), T: 10.5 } })
  while (s.time < 110 && !s.broken) {
    if (!lost && s.time >= 60 + at) { P.ctl.maxPitchRate = full * share; t.set({ gridLost: true }); lost = true }
    t.step(.05); const a = v[IT] + v[IT + 1], b = v[IT + 2] + v[IT + 3]
    r.foot = Math.max(r.foot, s.towerBaseM); r.ring = Math.max(r.ring, s.towerWallM); r.seabed = Math.max(r.seabed, s.mudM); r.rpm = Math.max(r.rpm, s.omega * 30 / Math.PI); r.back = Math.min(r.back, s.thrust)
    if (was) r.acc = Math.max(r.acc, Math.hypot(a - was[0], b - was[1]) / .05); was = [a, b]
  }
  r.broken = s.broken; console.log(n, JSON.stringify(r))
  const d = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file)) : { gust: 'IEC extreme operating gust, class I B', unit: 'N m, N, m/s2', runs: {} }; d.runs[n] = r; fs.writeFileSync(file, JSON.stringify(d, null, 1))
}
