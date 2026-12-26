// The same question put to the coupled model: blades feathered, rotor idling, steady wind with no turbulence, nacelle turned
// out of the wind. Does the motion die or live, in which bending mode, and does it hang on the assumed structural damping?
// Amplitude is read from the modal coordinates themselves (metres at the tip, flap mode 1 and edge mode 1), at each mode's own
// frequency (Hann window, 24 s). The first version of this file read tip.edge, which the core measures in the rotor plane; on a
// feathered blade that is flapwise motion, so its "edge" figures were mislabelled.
// The tower's own sideways and fore-aft swing is read too: on the real machine that was the motion that grew most. The limits of tower and blade are switched off, because a broken
// machine stands still in this model and would read as a motion that died; the time at which the tower wall would have gone (183 MNm, 106 m up) is noted instead.
// The model has no vortex shedding and no delay in lift with angle; the blades twist under load, with a lag and without inertia of their own in twist.
// Run: node frontier/edge_standstill_turbine.mjs   writes frontier/edge_standstill_turbine.json
import fs from 'node:fs'
import { createTurbine, prepare } from '../sim/turbine.js'
const ref = JSON.parse(fs.readFileSync(new URL('../data/reference.json', import.meta.url))), base = prepare(ref), out = [], file = new URL('edge_standstill_turbine.json', import.meta.url)
const F = base.modesBlade, dt = 0.05, nw = Math.round(24 / dt), nb = base.nb, D = 0.0048
const amp = (x, i0, f) => { let a = 0, b = 0, s = 0, m = 0; for (let i = 0; i < nw; i++) m += x[i0 + i] / nw
  for (let i = 0; i < nw; i++) { const h = 0.5 - 0.5 * Math.cos(2 * Math.PI * (i + 0.5) / nw), p = 2 * Math.PI * f * i * dt; a += h * (x[i0 + i] - m) * Math.cos(p); b += h * (x[i0 + i] - m) * Math.sin(p); s += h } return 2 * Math.hypot(a, b) / s }
const LIMIT = base.g.towerWallLimit; base.g.towerWallLimit = base.g.strainLimit = null; const nt = Math.round(48 / dt), slow = (x, i0) => { let lo = 1e9, hi = -1e9; for (let i = i0; i < i0 + nt && i < x.length; i++) { lo = Math.min(lo, x[i]); hi = Math.max(hi, x[i]) } return (hi - lo) / 2 }, END = +(process.argv[2] ?? 400)
for (const [U, yaw, z] of [[15, 28, D], [15, 0, D], [15, -28, D], [15, 28, 0.01], [15, 28, 0.002], [15, 15, D], [15, 90, D], [10, 28, D]]) {
  const prepared = { ...base, Cb: base.Cb.map(c => c * z / D) }
  const t = createTurbine(ref, { prepared, U, TI: 0, shear: 0.14, Hs: 0, Tp: 7, seed: 1, mode: 'feather', yawError: yaw * Math.PI / 180, pitch0: Math.PI / 2, omega0: 0.001 }), x = [0, 1].map(() => [[], [], []]), side = [], fore = [], wall = []; let rpm = 0, gone = null, bad = 0
  for (let i = 0; i < END / dt; i++) { const s = t.step(dt); for (let b = 0; b < 3; b++) for (const a of [0, 1]) x[a][b].push(t.q[b * nb + a]); fore.push(s.towerTop[0]); side.push(s.towerTop[1]); wall.push(s.towerWallM / 1e6); if (s.towerWallM > LIMIT && gone === null) gone = +s.time.toFixed(0); if (!s.modelValid) bad++; if (i > (END - 100) / dt) rpm = Math.max(rpm, Math.abs(s.omega) * 30 / Math.PI) }
  const span = (a, lo, hi) => x[a].map(y => { let m = 0; for (let i = lo / dt; i + nw <= hi / dt; i += nw >> 1) m = Math.max(m, amp(y, Math.round(i), F[a])); return +m.toFixed(3) })
  const every = Array.from({ length: END / 100 }, (_, k) => [100 * k, 100 * k + 100]), top = (y, lo, hi) => { let m = 0; for (let i = lo / dt; i + nt <= hi / dt; i += nt >> 1) m = Math.max(m, slow(y, Math.round(i))); return +m.toFixed(3) }, big = (lo, hi) => { let m = 0; for (let i = lo / dt; i < hi / dt; i++) m = Math.max(m, wall[Math.round(i)]); return +m.toFixed(0) }
  const row = { U, yawDeg: yaw, structuralDampingPct: +(100 * z).toFixed(2), hundredsOfSeconds: every.map(e => e.join('-')), flapMode_m: every.map(e => span(0, ...e)), edgeMode_m: every.map(e => span(1, ...e)), towerTopSideways_m: every.map(e => top(side, ...e)), towerTopForeAft_m: every.map(e => top(fore, ...e)), towerWallLargest_MNm: every.map(e => big(...e)), towerWallPasses183At_s: gone, rpmMaxLast100s: +rpm.toFixed(2), timeOutsideWhatTheModelCanSay_pct: +(100 * bad * dt / END).toFixed(0) }
  out.push(row); console.log(JSON.stringify(row)); fs.writeFileSync(file, JSON.stringify({ modesHz: F.slice(0, 2), towerModeHz: base.modesTower[0], edgeModeTipDirection: [base.px[1][base.n - 1], base.py[1][base.n - 1]], note: 'half of peak-to-peak in metres; blade modes at the tip, blades 1 to 3, one list per hundred seconds; tower at its top; limits switched off', rows: out }, null, 1)) }
