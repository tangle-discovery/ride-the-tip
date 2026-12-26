// Four 10-minute runs for edge-wind-aloft that share one set of random numbers. usage: edge_wind_run.mjs U seed [iec,stable] [hold]   prints one JSON line a wind
// hold: the over-speed trip and the limits of tower and blade are switched off, so that a shutdown or a break does not decide the comparison
// iec, neutral, stable: standard's class B turbulence at the hub; neutral08: the neutral wind at the 8 % measured in neutral air.
// Time step 0.02 s (0.01 changes the spread of the tower moment by 1.5 %, the same in every variant).
import fs from 'node:fs'
import { windClass } from '../sim/turbine.js'
import { kaimalBox, normalise } from './edge_wind.mjs'
import { run, del, stat, P } from './edge_tools.mjs'
const U = +process.argv[2], seed = +process.argv[3], T = 600, mean3 = a => a.reduce((x, y) => x + y) / 3, only = process.argv[4]?.split(','), hold = process.argv[5] === 'hold'; if (hold) P.g.towerWallLimit = P.g.strainLimit = null; let first = null, box, raw
for (const [name, kind, TI] of [['iec', 'iec', windClass(U)], ['neutral', 'neutral', windClass(U)], ['neutral08', null, 0.08], ['stable', 'stable', windClass(U)]]) {
  if (only && !only.includes(name) && name !== 'iec' && !(name === 'neutral' && only.includes('neutral08'))) continue // neutral08 is the neutral wind made weaker, so it needs that box
  if (kind) { box = kaimalBox({ U, kind, seed, share: first }); first ??= box; if (only && !only.includes(name)) continue; raw = normalise(box, U, 150, 60, 660) }
  const { s, broken, log } = run({ U, TI, seed, box, shear: 0.14, dt: 0.02, protect: !hold })
  if (process.env.KEEP) fs.writeFileSync(`${process.env.KEEP}/${U}_${seed}_${name}${hold ? '_hold' : ''}.f32`, Float32Array.from(['f1', 'f2', 'f3', 'towerFA', 'yaw', 'tilt', 'omega', 'wall'].flatMap(k => s[k]))) // the series themselves, so that a question about counting needs no new run
  const o = [0, 0, 0], disc = []; for (let t = 60; t < 660; t += 0.5) { let a = 0, n = 0; for (let y = -112; y <= 112; y += 16) for (let z = 38; z <= 262; z += 16) if (y * y + (z - 150) ** 2 < 120 ** 2) { box.sample(U * t, y, z, o); a += o[0]; n++ } disc.push(a / n) }
  console.log(JSON.stringify({ U, seed, wind: name, hold, TI: +TI.toFixed(4), broken: broken && broken.why, events: log.map(e => e.text), rpmMax: +(Math.max(...s.omega) * 30 / Math.PI).toFixed(2), hubSdBeforeScaling: +raw.sd.toFixed(3), hubSdInRun: +stat(s.wind)[1].toFixed(3), discMeanSd: +stat(disc)[1].toFixed(3),
    del: { towerFA: del(s.towerFA, 4, T), flap: mean3([s.f1, s.f2, s.f3].map(x => del(x, 10, T))), yaw: del(s.yaw, 4, T), tilt: del(s.tilt, 4, T) }, sd: { towerFA: stat(s.towerFA)[1], flap: mean3([s.f1, s.f2, s.f3].map(x => stat(x)[1])), yaw: stat(s.yaw)[1] }, max: { towerFA: Math.max(...s.towerFA), towerWall: Math.max(...s.wall), flap: Math.max(...s.f1, ...s.f2, ...s.f3) } })) }
