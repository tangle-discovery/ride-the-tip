// The two measured machines, built for the core, and the treatment applied alike to core and measurement (defined in PREDICTION.md).
import fs from 'node:fs'
const here = new URL('.', import.meta.url), D = Math.PI / 180
export const read = p => fs.readFileSync(new URL(p, here), 'utf8')
const ctl = JSON.parse(read('../../data/reference.json')).controller // required by the core, idle here: speed and pitch are held
const outline = [[0, 0], [0, 0.1], [1, -0.1]] // only used for spar strain, which is switched off
const mean = a => a.reduce((s, x) => s + x, 0) / a.length, lerp = (xs, ys, x) => { let i = 1; while (i < xs.length - 1 && xs[i] < x) i++; const f = Math.min(1, Math.max(0, (x - xs[i - 1]) / (xs[i] - xs[i - 1]))); return ys[i - 1] + f * (ys[i] - ys[i - 1]) }
export const csv = p => { const L = read(p).trim().split(/\r?\n/).map(l => l.split(',')); return Object.fromEntries(L[0].map((h, i) => [h, L.slice(1).map(r => r[i] === 'nan' ? NaN : isNaN(+r[i]) ? r[i] : +r[i])])) }

// stations [r from hub radius, twist deg, chord, polar index from 1]; `split` puts extra stations between the published ones
function makeRef({ st, polars, geom, support, elastic, split = 1 }) {
  const a = []; st.forEach((q, i) => { a.push(q); if (i < st.length - 1) for (let k = 1; k < split; k++) { const f = k / split, p = st[i + 1], w = q.map((x, j) => x + f * (p[j] - x)); w[3] = f < 0.5 ? q[3] : p[3]; a.push(w) } })
  return { controller: ctl, aero: { rows: a.map(q => [q[0], 0, 0, 0, q[1], q[2], q[3]]) }, elastic: { rows: elastic }, support: { rows: support }, polars, airfoils: polars.map(() => outline),
    geom: { tilt: 0, cone: 0, towerBase: 0, mudline: 0, hubMass: 1, hubIner: 1, genIner: 1, nacMass: 1, nacCM: [0, 0, 0], nacYIner: 1, yawPitchIner: 1, topInertia: 1, topOffset: 0, strainLimit: null, towerBaseLimit: null, ...geom } }
}
const held = { TI: 0, shear: 0, Hs: 0, rigid: true, fixed: true, gravity: false, Utower: false, mode: 'manual', protect: false }
const flapOverAxis = (t, b) => { const f = t.bladeForce(b); let s = 0; for (let i = 0; i < f.length; i += 3) s += f[i]; return t.state.rootFlap[b] + s * t.params.g.hubRad }

// ---- A. Phase VI
// Rotational lift correction of Snel and others (1993): cl + 3 (c/r)^2 (attached-flow cl - cl). The form and the constant 3 are from memory; no source
// that states them could be opened. Lift only. Faded out from 30 to 50 deg (our choice). Slope and zero-lift angle from the header of the Ohio State polar. Not fitted to anything here.
const snel = (P, cr) => { const pts = []; for (let a = -180; a <= 180; a += 0.5) pts.push(a); return pts.map(a => { const cl = lerp(P.map(q => q[0]), P.map(q => q[1]), a), cd = lerp(P.map(q => q[0]), P.map(q => q[2]), a), g = a <= 0 || a >= 50 ? 0 : a <= 30 ? 1 : (50 - a) / 20
  return [a, cl + g * 3 * cr * cr * Math.max(0, 7.12499 * Math.sin((a + 0.38) * D) - cl), cd] }) }
const P6 = JSON.parse(read('../../data/measured/phase6/machine.json'))
// ---- B. Oldenburg rotor
export const OL = JSON.parse(read('../../data/measured/oldenburg_1p8m/machine.json')), HUB = 0.09, RT = 0.9, U0 = 6.06
const lossF = (r, un, ut) => { const s = Math.max(1e-3, Math.abs(Math.sin(Math.atan2(un, ut)))), f = x => 2 / Math.PI * Math.acos(Math.min(1, Math.exp(-1.5 * Math.max(1e-4, x)))); return Math.max(0.02, f((RT - r) / (r * s)) * f((r - HUB) / (HUB * s))) }
function pitchAt(t, p0, p1) { // half speed in the first and last 10 ms of 70 ms
  const v = 1 / 0.06, x = Math.min(0.07, Math.max(0, t)), s = v * (Math.min(x, 0.01) / 2 + Math.max(0, Math.min(x, 0.06) - 0.01) + Math.max(0, x - 0.06) / 2); return p0 + (p1 - p0) * s }
export const ci = JSON.parse(read('../../data/measured/oldenburg_1p8m/axial_induction_ci95.json')), OLR = ci.r_over_R.map(x => +x.toFixed(2)), Runit = RT / U0
export const machines = createTurbine => {
function phase6(U, { dt = 0.001, split = 1, polars = 'measured 2D', pitch = 4.815, rho = 1.246, rpm = 72, wind = 1 } = {}) {
  const two = P6.airfoil_names.length // the last polar is the plain Ohio State one
  const own = P6.airfoil_names.map(k => P6.polars[k]), st = P6.blade.map(q => [q[0], q[1], q[2], q[3] === 1 ? 1 : polars === 'deck' ? q[3] : two])
  if (polars === 'snel') P6.blade.forEach((q, i) => { if (q[3] !== 1) { own.push(snel(P6.polars.Mod_S809_Outboard, q[2] / (0.432 + q[0]))); st[i][3] = own.length } })
  const ref = makeRef({ st, split, polars: own, elastic: P6.elastic.map(q => [q[0], 0, q[1], q[2], q[3], q[4]]),
    support: [[0, 0.6096, 0, 260.467, 2.3587e8], [11.5, 0.4064, 0, 207.107, 7.947e7]], geom: { blades: 2, hubRad: 0.432, overhang: 1.401, twr2shft: 0.692, towerTop: 11.5, rho } })
  const t = createTurbine(ref, { ...held, U: U * wind, omega0: rpm * Math.PI / 30, pitch0: pitch * D, dt }), rev = 60 / rpm, a = [], b = [], c = []
  while (t.state.time < 14 * rev) { t.step(dt); if (t.state.time > 12 * rev) { a.push(t.state.aeroTorque); b.push(t.state.thrust); c.push(t.state.stalled) } }
  return { torque: mean(a), thrust: mean(b), stalled: mean(c) }
}
function oldenburg(p0, p1, { dt = 0.00035, split = 1 } = {}) {
  const names = [...new Set(OL.blade.map(q => q[0]))], w0 = 480 * Math.PI / 30
  const ref = makeRef({ st: OL.blade.map(q => [q[1] / 1000 - HUB, q[4], q[2] / 1000, names.indexOf(q[0]) + 1]), split, polars: names.map(k => OL.polars[k].rows),
    elastic: [[0, 0, 0, 1e-6, 100, 100], [1, 0, 0, 1e-6, 100, 100]], support: [[0, 0.07, 0, 5, 1e5], [1.365, 0.07, 0, 5, 1e5]], geom: { hubRad: HUB, overhang: 0.125, twr2shft: 0.09, towerTop: 1.365, rho: 1.2 } })
  const t = createTurbine(ref, { ...held, U: U0, omega0: w0, pitch0: p0 * D, dt }), r = Array.from(t.params.r, x => x + HUB), n = r.length
  const o = { t: [], thrust: [], flap: [], flapAxis: [], torque: [], ring: [], blade: [], ti: [] }, T0 = 2; let k = 0
  while (t.state.time < T0 + 3) { const tt = t.state.time - T0, p = pitchAt(tt, p0, p1) * D; for (let b = 0; b < 3; b++) t.state.pitch[b] = p
    t.step(dt); if (tt < -0.6) continue
    o.t.push(t.state.time - T0); o.thrust.push(t.state.thrust); o.torque.push(t.state.aeroTorque); o.flap.push(mean(t.state.rootFlap)); o.flapAxis.push(mean([0, 1, 2].map(b => flapOverAxis(t, b))))
    if (k++ % 4 === 0) { const bl = [], ri = []; for (const x of OLR) { const a = [0, 0]; for (let b = 0; b < 3; b++) { const [wn, wt] = t.bladeInduction(b), A = Array.from(wn, v => -v / U0), Fv = r.map((q, i) => lossF(q, U0 + wn[i], w0 * q + wt[i])); a[0] += lerp(r, A, x * RT) / 3; a[1] += lerp(r, A.map((v, i) => v * Fv[i]), x * RT) / 3 } bl.push(a[0]); ri.push(a[1]) } o.ti.push(o.t.at(-1)); o.blade.push(bl); o.ring.push(ri) } }
  return o
}
return { phase6, oldenburg }
}
// the same treatment for core and measurement
function smooth(t, y, w = 0.02) { const h = w / 2, o = []; let i = 0, j = 0, s = 0, c = 0; for (let k = 0; k < t.length; k++) { while (j < t.length && t[j] <= t[k] + h) { if (y[j] === y[j]) { s += y[j]; c++ } j++ } while (t[i] < t[k] - h) { if (y[i] === y[i]) { s -= y[i]; c-- } i++ } o.push(s / c) } return o }
const span = (t, y, a, b) => y.filter((_, i) => t[i] >= a && t[i] <= b)
export function transient(t, raw) { const y = smooth(t, raw), before = mean(span(t, raw, -0.5, -0.1)), after = mean(span(t, raw, 1.5, 2.5)), st = after - before, sg = Math.sign(st); let pk = 0, tp = 0, area = 0, k63 = null
  for (let i = 1; i < t.length; i++) { const e = sg * (y[i] - after); if (t[i] >= 0 && t[i] <= 0.5 && e > pk) { pk = e; tp = t[i] } if (t[i] >= 0.07 && t[i] <= 1) area += e * (t[i] - t[i - 1]); if (k63 == null && t[i] >= 0 && sg * (y[i] - before) >= 0.632 * Math.abs(st)) k63 = t[i] }
  return { before, after, overshoot: pk / Math.abs(st), peak_t: tp, recovery: pk ? area / pk : null, t63: k63 } }

