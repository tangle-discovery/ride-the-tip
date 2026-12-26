// The stop with the grid gone, for the machine as weighed, with other walls, weights and pitch programs: largest moment at the foot of every can of the tower. Same wind, sea and steps as the case `stop` and `storm` in run/cases.mjs.
//   node tower_stop.mjs JOBS.json I N     does every N-th job from I and prints one JSON line each; a job: {name, weights: drawn|clean, hub: kg taken off, walls: [[lo, hi, mm]...], U, seed, pitch: [[seconds after the loss, deg/s]...], gust: seconds after the start of an extreme gust at which the grid goes, storm: true, Hs, Tp: another storm sea}
import fs from 'node:fs'; import { createTurbine, prepare, windClass, designGust } from '../../sim/turbine.js'; import { turbulenceBox } from '../../sim/wind.js'; import { machine } from '../../sim/drawn.js'; import { inService } from '../../run/machine.mjs'
const rd = f => JSON.parse(fs.readFileSync(new URL(f, import.meta.url))), ref0 = rd('../../data/reference.json'), D0 = rd('../../run/machine_drawn.json'), F = rd('tower_faults.json'), D = Math.PI / 180
const Hs = U => +(0.9 + 0.0085 * U * U).toFixed(2), Tp = U => +(5.5 + 0.8 * Math.sqrt(U) + 0.5 * Hs(U)).toFixed(2), I4 = (d, t) => Math.PI / 64 * (d ** 4 - (d - 2 * t) ** 4), A = (d, t) => Math.PI / 4 * (d ** 2 - (d - 2 * t) ** 2)
export function build(j) {
  const d = structuredClone(D0), g = d.geom, off = j.weights === 'clean' ? F.top : 0, k = (g.nacMass - off) / g.nacMass; g.nacMass -= off; for (const q of ['nacYIner', 'yawPitchIner', 'topInertia']) g[q] *= k
  if (j.hub) { g.hubIner *= (g.hubMass - j.hub) / g.hubMass; g.hubMass -= j.hub }
  d.support.rows = d.support.rows.map(r => { let [z, od, t, m, EI] = r; if (j.weights === 'clean') m -= z >= 15 && z < 28 ? F.tower / 13 : z >= -10 && z < 15 ? F.tp / 25 : 0
    for (const [lo, hi, f] of j.walls || []) if (z >= lo && z < hi) { m += 7850 * (A(od, f / 1e3) - A(od, t / 1e3)); EI *= I4(od, f / 1e3) / I4(od, t / 1e3); t = f } return [z, od, t, m, EI] })
  const r = machine(ref0, d); r.geom = { ...r.geom, towerWallLimit: null, strainLimit: null, ringCheck: false }; return r }
export function one(j) {
  const r = build(j), P = prepare(r), full = P.ctl.maxPitchRate, U = j.U, seed = j.seed, settle = j.storm ? 60 : 100, end = j.storm ? 660 : settle + 30 + 60; let nx = 256; while (nx * 12 < (settle + (j.storm ? 600 : 150)) * U && nx < 2048) nx *= 2
  const o = j.storm ? { U: 50, TI: .11, shear: .11, Hs: j.Hs ?? 9, Tp: j.Tp ?? 13, mode: 'feather', pitch0: Math.PI / 2, omega0: .01, seed } : { U, TI: j.gust ? 0 : windClass(U), Hs: Hs(U), Tp: Tp(U), seed, protect: false }      // protection only from the loss on: at 24 m/s a turbulent wind passes 25 for a while and the machine had parked itself before the grid went
 
  const t = createTurbine(r, { prepared: P, dt: 1 / 120, rings: true, ...o, ...(j.gust ? {} : { box: turbulenceBox({ nx, seed }) }) }), S = t.state, M = P.rings.map(() => 0), out = { foot: 0, seabed: 0, rpm: 0, root: 0, back: 0 }, at = 130; let lost = false, blown = false
  while (S.time < end - 1e-6 && !S.broken) {
    if (!j.storm) { if (j.gust && !blown && S.time > at - j.gust) { blown = true; t.set({ gust: { A: designGust(U), T: 10.5 } }) } if (!lost && S.time > at) { lost = true; inService(t); out.pitch_at_loss = S.pitch === undefined ? null : [].concat(S.pitch)[0] / D; out.rpm_at_loss = S.omega * 30 / Math.PI; t.set({ gridLost: true, protect: true }) }
      if (lost && j.pitch) { let v = full / D; for (const [s, q] of j.pitch) if (S.time - at >= s - 1e-6) v = q; P.ctl.maxPitchRate = v * D } }
    t.step(1 / 60); if (S.time < settle) continue
    S.ringM.forEach((q, i) => { M[i] = Math.max(M[i], q / 1e6) }); out.foot = Math.max(out.foot, S.towerBaseM / 1e6); out.seabed = Math.max(out.seabed, S.mudM / 1e6); out.rpm = Math.max(out.rpm, S.omega * 30 / Math.PI); out.back = Math.min(out.back, S.thrust / 1e6); for (let b = 0; b < 3; b++) out.root = Math.max(out.root, Math.hypot(S.rootFlap[b], S.rootEdge[b]) / 1e6) }
  for (const k in out) out[k] = +out[k].toFixed(3); return { ...j, ...out, z: P.rings.map(q => +q.z.toFixed(1)), M: M.map(q => +q.toFixed(2)), broken: S.broken ?? null } }
if (process.argv[1] === new URL(import.meta.url).pathname) { const [f, i, n] = process.argv.slice(2), J = JSON.parse(fs.readFileSync(f)); J.forEach((j, q) => { if (q % +n === +i) { console.log(JSON.stringify(one(j))); console.error(`${q + 1} of ${J.length} done`) } }) }
