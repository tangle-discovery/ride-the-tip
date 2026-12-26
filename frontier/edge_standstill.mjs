// Does the air feed or drain a stopped blade that swings in its edge mode? One blade, standing upright, rotor locked.
// Uses the polars, chord, twist and mode shapes that sim/turbine.js prepares from data/reference.json.
// Method: strip theory. The wind meets the blade at angle beta (0 = from the nose along the root chord, 90 = square
// on the pressure side, 180 = from the tail). The blade moves in one mode; the work of the air over a cycle gives
// the damping ratio. Lift follows the angle of attack late by a time k*chord/speed; k = 0 is the quasi-steady answer.
// NOT in it: vortex shedding, wind along the span, torsion, sweep of the three blades and tower moving together,
// any change of drag with time. So it can show where instability is possible and what it hangs on; it cannot give a true amplitude.
// Run: node frontier/edge_standstill.mjs   writes frontier/edge_standstill.json
import fs from 'node:fs'
import { prepare } from '../sim/turbine.js'
const D = Math.PI / 180, RHO = 1.225, P = prepare(JSON.parse(fs.readFileSync(new URL('../data/reference.json', import.meta.url))))
const n = P.n, look = (T, i, al) => { al -= 360 * Math.floor((al + 180) / 360); const x = (al + 180) * 2, j = Math.min(P.NA - 2, x | 0), f = x - j, o = i * P.NA + j; return T[o] + f * (T[o + 1] - T[o]) }
const mass = [0, 1, 2, 3].map(a => { let s = 0; for (let i = 0; i < n; i++) s += P.m[i] * P.w[i] * (P.px[a][i] ** 2 + P.py[a][i] ** 2); return s })
const om = P.modesBlade.map(f => 2 * Math.PI * f)
function power(a, U, beta, qdot, k) { // rate of work of the air on the mode at modal tip speed qdot
  let W = 0
  for (let i = 0; i < n; i++) {
    const vx = qdot * P.px[a][i], vy = qdot * P.py[a][i], un = U * Math.sin(beta) - vx, ut = U * Math.cos(beta) - vy, w2 = un * un + ut * ut, phi = Math.atan2(un, ut)
    const al = (phi - P.twist[i]) / D, a0 = (beta - P.twist[i]) / D; let da = al - a0; da -= 360 * Math.round(da / 360)
    const lag = 1 / (1 + (om[a] * k * P.chord[i] / U) ** 2)
    const cl = look(P.cl, i, a0 + lag * da), cd = look(P.cd, i, al), q = 0.5 * RHO * w2 * P.chord[i] * P.w[i], c = Math.cos(phi), s = Math.sin(phi)
    W += q * ((cl * c + cd * s) * vx + (cd * c - cl * s) * vy)
  } return W }
// mean power over a cycle at tip amplitude A -> equivalent damping ratio of the air
export function zeta(a, U, betaDeg, k = 0, A = 0.05) { const N = 48, V = A * om[a]; let s = 0; for (let j = 0; j < N; j++) s += power(a, U, betaDeg * D, V * Math.cos(2 * Math.PI * (j + 0.5) / N), k); return -(s / N) / (mass[a] * om[a] * V * V) }
const deck = 0.0048, out = { modesHz: P.modesBlade, edgeModeTipDirection: [P.px[1][n - 1], P.py[1][n - 1]], deckDampingRatio: deck, cases: [] }
// check: with lift removed and constant drag, square on, the flap mode has the closed form zeta = rho U Cd sum(c w px^2) / (2 M w) * (1) for U >> v
{ const scl = P.cl.slice(), scd = P.cd.slice(); P.cl.fill(0); P.cd.fill(1); let s = 0; for (let i = 0; i < n; i++) s += P.chord[i] * P.w[i] * (P.px[0][i] ** 2 + 0.5 * P.py[0][i] ** 2)
  const exact = RHO * 20 * s / (2 * mass[0] * om[0]), got = zeta(0, 20, 90, 0, 0.01); out.check = { closedForm: exact, computed: got, error: got / exact - 1 }; P.cl.set(scl); P.cd.set(scd) }
for (const mode of [0, 1]) for (const U of [10, 15, 20, 30, 50]) for (const k of [0, 1, 2, 4]) {
  let worst = [1, 0]; const neg = { 0.002: 0, 0.0048: 0, 0.01: 0 }, bands = []; let on = null
  for (let b = -180; b < 180; b++) { const z = zeta(mode, U, b, k); if (z < worst[0]) worst = [z, b]; for (const s in neg) if (z + +s < 0) neg[s]++
    if (z + deck < 0) { if (on === null) on = b } else if (on !== null) { bands.push([on, b - 1]); on = null } } if (on !== null) bands.push([on, 179])
  let limit = null; if (k === 0 && worst[0] + deck < 0) { limit = 'over 15'; for (let A = 0.1; A <= 15; A += 0.1) if (zeta(mode, U, worst[1], 0, A) + deck >= 0) { limit = +A.toFixed(1); break } }
  out.cases.push({ mode: ['flap', 'edge'][mode], U, lagChords: k, worstAirDampingPct: +(100 * worst[0]).toFixed(3), atWindAngleDeg: worst[1], unstableDegreesOf360: { ifStructure0p2pct: neg[0.002], ifDeck0p48pct: neg[0.0048], if1pct: neg[0.01] }, bandsAtDeck: bands, tipAmplitudeWhereGrowthStops_m: limit })
}
fs.writeFileSync(new URL('edge_standstill.json', import.meta.url), JSON.stringify(out, null, 1))
console.log(out.modesHz, out.edgeModeTipDirection, out.check); for (const c of out.cases) console.log(c.mode, c.U, 'k' + c.lagChords, c.worstAirDampingPct + '%', '@' + c.atWindAngleDeg, JSON.stringify(Object.values(c.unstableDegreesOf360)), JSON.stringify(c.bandsAtDeck), c.tipAmplitudeWhereGrowthStops_m)
