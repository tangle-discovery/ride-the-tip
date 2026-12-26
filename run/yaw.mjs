// What turns the nacelle on the tower: the whole moment at the yaw bearing in this core (S.yawM of sim/turbine.js).    MACHINE=drawn node run/yaw.mjs CASE [SECONDS]   -> one line of JSON
// CASE = KIND-WIND-YAWERROR-SEED[-w], for example etm-24--8-31.   etm: extreme turbulence of the standard (class I B), ntm: normal turbulence, both running
//   stuck: normal turbulence, at 60 s one blade stays where it is, the grid is lost and the two others go to feather; jam: one blade stays where it is and the machine runs on for 60 s before it stops
//   storm: 50 m/s, parked, blades out of the wind, rotor free
// above_what_is_held_s: seconds in which the moment times the factor lies over the 86 MNm that brakes and drives hold as drawn (yaw owner, 24 December), in all and in one go
// old: the sum of the three blade roots about the vertical axis, as analysis/strength/base.py takes it
import { createTurbine, windClass } from '../sim/turbine.js'; import { turbulenceBox } from '../sim/wind.js'; import { ref, prepared as P, which, Hs, Tp, STORM, inService } from './machine.mjs'
const [, kind, w, err, seed] = process.argv[2].match(/^([a-z]+)-(\d+)-(-?\d+)-(\d+)/), U = +w, T = +(process.argv[3] || 600), D = Math.PI / 180, etm = U => .28 * (.072 * 8 * (U / 2 - 4) + 10) / U, storm = kind === 'storm'
const o = storm ? { U, TI: .11, shear: .11, ...STORM, mode: 'feather', pitch0: Math.PI / 2, omega0: .01 } : { U, TI: kind === 'etm' ? etm(U) : windClass(U), Hs: Hs(U), Tp: Tp(U), protect: false } // in service until the grid goes; the order to the blades comes with the loss below
const own = { ...P, ctl: { ...P.ctl }, g: { ...P.g, towerWallLimit: null, ringCheck: false, strainLimit: null } }; let nx = 256; while (nx * 12 < (T + 60) * U && nx < 2048) nx *= 2
const t = createTurbine(ref, { prepared: own, dt: 1 / 120, ...o, yawError: err * D, seed: +seed, box: turbulenceBox({ nx, seed: +seed }) }), S = t.state, a = [], old = [], sc = 1 + 3.97 / 75; let did = 0, bad = 0
while (S.time < T + 60) { t.step(1 / 30); if (S.broken) throw new Error(S.broken.why); if (S.time < 60) continue
  if ((kind === 'stuck' && !did) || (kind === 'jam' && did === 1 && S.time > 120)) { inService(t); }
  if (kind === 'stuck' && !did) { did = 1; t.set({ stuck: 0, gridLost: true, protect: true }) } if (kind === 'jam' && !did) { did = 1; t.set({ stuck: 0 }) } if (kind === 'jam' && did === 1 && S.time > 120) { did = 2; t.set({ gridLost: true, protect: true }) }
  a.push(S.yawM / 1e6); old.push(sc * [0, 1, 2].reduce((s, b) => s + S.rootFlap[b] * Math.sin(S.azimuth + b * 2 * Math.PI / 3), 0) / 1e6); bad += !S.modelValid }
const k = a.reduce((m, v, i) => Math.abs(v) > Math.abs(a[m]) ? i : m, 0), mean = a.reduce((s, v) => s + v, 0) / a.length, r = x => +x.toFixed(2)
const spell = L => { let n = 0, best = 0, all = 0; for (const v of a) { if (Math.abs(v) > L) { n++; all++; best = Math.max(best, n) } else n = 0 } return [r(all / 30), r(best / 30)] }
console.log(JSON.stringify({ case: process.argv[2], machine: which, U, TI: r(100 * o.TI), yaw_error_deg: +err, seed: +seed, highest: r(Math.abs(a[k])), at_s: r(k / 30), above_80_pct_s: r(a.filter(v => Math.abs(v) > .8 * Math.abs(a[k])).length / 30), above_what_is_held_s: { 'x1.35': spell(86 / 1.35), 'x1.1': spell(86 / 1.1) }, mean: r(mean), sd: r(Math.sqrt(a.reduce((s, v) => s + (v - mean) ** 2, 0) / a.length)), old_way_highest: r(Math.max(...old.map(Math.abs))), outside_model_pct: r(100 * bad / a.length) }))
