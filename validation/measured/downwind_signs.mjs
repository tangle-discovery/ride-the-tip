// Does the core behave with the rotor behind the tower? Three plain cases on an invented uniform blade (no measurement, not MOD-0),
// each with the answer worked out by hand first. usage: node validation/measured/downwind_signs.mjs   -> downwind_signs.json
import fs from 'node:fs'
import { createTurbine } from '../../sim/turbine.js'
const D = Math.PI / 180, G = 9.81, here = new URL('.', import.meta.url), ctl = JSON.parse(fs.readFileSync(new URL('../../data/reference.json', here))).controller
const HUB = 1, L = 18, M = 60, EI = 4e7, CONE = -4 * D, N = 37, DT = 0.005, out = [] // 60 kg/m, 18 m, coned 4 deg away from the tower
const flat = [[-180, 0, 0.01], [-10, -1.1, 0.01], [10, 1.1, 0.01], [180, 0, 0.01]] // a plain made-up section
const ref = { controller: ctl, aero: { rows: Array.from({ length: N }, (_, i) => [L * i / (N - 1), 0, 0, 0, 0, 1, 1]) }, elastic: { rows: [[0, 0, 0, M, EI, 20 * EI], [1, 0, 0, M, EI, 20 * EI]] }, polars: [flat], airfoils: [[[0, 0], [0, 0.1], [1, -0.1]]],
  support: { rows: [[0, 0.02, 0, 500, 1e9], [29, 0.02, 0, 500, 1e9]] }, geom: { blades: 2, tilt: 0, cone: CONE, hubRad: HUB, overhang: -3, twr2shft: 1, towerTop: 29, towerBase: 0, mudline: 0, hubMass: 1000, hubIner: 1000, genIner: 1000, nacMass: 5000, nacCM: [0, 0, 0.5], nacYIner: 1e4, yawPitchIner: 1e4, topInertia: 1e4, topOffset: 0, strainLimit: null, towerWallLimit: null, towerWeakAt: 15 } }
const run = (o, rpm, T, rev) => { const t = createTurbine(ref, { TI: 0, shear: 0, Hs: 0, fixed: true, mode: 'manual', protect: false, Utower: false, omega0: rpm * D * 6, pitch0: 0, dt: DT, ...o }), a = []; while (t.state.time < T) { t.step(DT); if (t.state.time > T - rev) a.push([t.state.azimuth, t.state.rootFlap[0], t.state.rootEdge[0], t.state.tip[0].flap, t.bladeWorld(0).at(-3)]) } return { t, a } }
const amp = (a, i) => { const x = a.map(q => q[i]); return [(Math.max(...x) + Math.min(...x)) / 2, (Math.max(...x) - Math.min(...x)) / 2] }, near = (a, az) => a.reduce((p, q) => Math.abs(q[0] - az) < Math.abs(p[0] - az) ? q : p)
const say = (name, hand, core, tol, note) => { const ok = Math.abs(core - hand) <= tol * Math.abs(hand); out.push({ name, by_hand: hand, core, tolerance: tol, ok, note }); console.log(ok ? 'ok  ' : 'FAIL', name.padEnd(62), hand.toPrecision(5), core.toPrecision(5)) }
const W = M * L * G, arm = L / 2
const w = 40 * D * 6, I = M * ((HUB + L) ** 3 - HUB ** 3) / 3 - HUB * M * ((HUB + L) ** 2 - HUB ** 2) / 2, pull = -w * w * Math.sin(-CONE) * Math.cos(CONE) * I // spin moment at 40 rpm
// Tip of a clamped uniform beam under its own pull: six powers of x, energy at rest. Shares nothing with the core. A looser check here ("between 0 and the cone offset") once passed a core that was 13 % off
function bend(w) { const n = 6, A = Array.from({ length: n }, () => new Float64Array(n + 1)), K = 2000, c = Math.cos(CONE), s = Math.sin(-CONE)
  for (let q = 0; q < K; q++) { const x = (q + 0.5) / K, h = L / K, T = M * w * w * c * c * ((HUB + L) ** 2 - (HUB + x * L) ** 2) / 2; for (let i = 0; i < n; i++) { const a = i + 2; A[i][n] -= h * M * w * w * (HUB + x * L) * s * c * x ** a; for (let j = 0; j < n; j++) { const b = j + 2; A[i][j] += h * (EI * a * (a - 1) * x ** (a - 2) * b * (b - 1) * x ** (b - 2) / L ** 4 + T * a * x ** (a - 1) * b * x ** (b - 1) / L ** 2) } } }
  for (let i = 0; i < n; i++) for (let k = 0; k < n; k++) if (k !== i) { const f = A[k][i] / A[i][i]; for (let j = i; j <= n; j++) A[k][j] -= f * A[i][j] } return A.reduce((t, r, i) => t + r[n] / r[i], 0) }
{ // 1. weight, 2 rpm, air removed by density. The slow spin still pulls a little: (2/40)^2 of case 2, left out of the first hand sum and added after the core showed it
  ref.geom.rho = 1e-9; const { t, a } = run({ U: 0.5, rigid: true }, 2, 30.1, 30)
  say('weight: edgewise swing = weight x arm', W * arm, amp(a, 2)[1], 0.01, 'N m')
  say('weight: flap, blade up, tip falls away from the tower (+)', W * arm * Math.sin(-CONE) + pull / 400, near(a, 0)[1], 0.005, 'N m')
  say('weight: flap, blade down, tip pulled to the tower (-)', -W * arm * Math.sin(-CONE) + pull / 400, near(a, Math.PI)[1], 0.005, 'N m')
  say('rotor hub sits downwind of the tower axis', 3, t.bladeWorld(0)[0] - Math.sin(-CONE) * HUB, 0.01, 'm')
  // 2. spin only, still air, no weight: the pull straightens the cone
  const s = run({ U: 0.5, rigid: true, gravity: false }, 40, 5, 1.5); say('spin: root flap moment pulls toward the plane of rotation (-)', pull, amp(s.a, 1)[0], 0.01, 'N m')
  const f = run({ U: 0.5, gravity: false }, 40, 25, 1.5), x = amp(f.a, 3)[0]; say('spin, bending blade: tip moves upwind by the beam sum (-)', bend(w), x, 0.01, 'm')
  delete ref.geom.rho }
{ // 3. steady even wind, no weight: thrust pushes downwind, away from the tower
  const o = { U: 8, gravity: false }, s = run({ ...o, rigid: true }, 31, 20, 2), r = structuredClone(ref); r.geom.cone = -CONE; r.geom.overhang = 3
  const u = createTurbine(r, { TI: 0, shear: 0, Hs: 0, fixed: true, mode: 'manual', protect: false, Utower: false, omega0: 31 * D * 6, pitch0: 0, dt: DT, ...o, rigid: true }); while (u.state.time < 20) u.step(DT)
  say('wind: thrust downwind equals that of the upwind twin', u.state.thrust, s.t.state.thrust, 0.005, 'N'); say('wind: torque equals that of the upwind twin', u.state.aeroTorque, s.t.state.aeroTorque, 0.005, 'N m')
  const e = run(o, 31, 25, 2), e0 = (ref.geom.rho = 1e-9, run(o, 31, 25, 2)); delete ref.geom.rho; const dx = e.a.at(-1)[4] - e0.a.at(-1)[4]
  out.push({ name: 'wind: tip of a bending blade moves downwind, away from the tower', core: dx, ok: dx > 0 && e.a.at(-1)[4] > 0, note: 'm, against the same rotor spinning without air' }); console.log(out.at(-1).ok ? 'ok  ' : 'FAIL', out.at(-1).name, dx.toFixed(3), 'm; tip now', e.a.at(-1)[4].toFixed(2), 'm downwind of the tower axis') }
fs.writeFileSync(new URL('downwind_signs.json', here), JSON.stringify(out, (k, v) => typeof v === 'number' ? +v.toPrecision(6) : v, 1)); if (out.some(q => !q.ok)) process.exitCode = 1
