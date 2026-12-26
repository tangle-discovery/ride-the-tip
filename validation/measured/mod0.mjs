// The full-size MOD-0 (38 m, two blades, downwind) through the core. Expected results and bands: PREDICTION-mod0.md, committed before this was run.
// usage: node validation/measured/mod0.mjs [base|vary|check]   -> mod0_core.json, mod0_vary.json, mod0_check.json
import fs from 'node:fs'
import { createTurbine } from '../../sim/turbine.js'
import { chord, mass, out as offset } from './mod0_hand.mjs'
const here = new URL('.', import.meta.url), J = (p, o) => fs.writeFileSync(new URL(p, here), JSON.stringify(o, (k, v) => typeof v === 'number' ? +v.toPrecision(5) : v, 1).replace(/\n\s+(?=-?[\d.]+[,\n])/g, ' '))
const M = JSON.parse(fs.readFileSync(new URL('../../data/measured/mod0/machine.json', here))), ctl = JSON.parse(fs.readFileSync(new URL('../../data/reference.json', here))).controller
const p = M.published, IN = 0.0254, D = Math.PI / 180, rg = p.gauge_station_in * IN, rt = p.tip_station_in * IN, rj = M.assumed.joint_station_in[0] * IN, ra = p.airfoil_start_in * IN, L = rt - rg, W0 = p.rpm * D * 6
const thick = r => 0.24 * chord(Math.max(r, ra)), E = 2.0e11, EI = r => { const wall = r < rt - 0.33 * (rt - rj) ? 0.00787 : 0.00483; return E * Math.PI / 8 * (0.95 * thick(r)) ** 3 * wall } // spar drawn as filling the section, Fig. 3c; only used when the blade may bend
const spread = (a, b, n) => Array.from({ length: n }, (_, i) => a + (b - a) * i / (n - 1)), e = 1e-3
const tube = [[-180, 0, 0.6], [0, 0, 0.6], [180, 0, 0.6]] // bare steel tube inboard of the airfoil, drag assumed; it sits near the axis and carries almost nothing
export function build(o = {}) {
  const c = { cone1: null, dcd: 0, lateDrag: false, evenMass: false, split: 1, rho: M.assumed.rho[0], tilt: 0, overhang: M.assumed.overhang_m[0], ...o }, H = M.assumed.hub_height_m[0]
  const R = [...spread(rg, rj - e, 5), ...spread(rj + e, ra - e, 2), ...spread(ra + e, rt, 28 * c.split)]
  const polar = M.polar.map(q => { let cd = q[2]; if (Math.abs(q[0]) <= 54) { if (c.lateDrag && q[0] > 8 && q[0] <= 15.5) cd = 0.0112 + 0.002 * (q[0] - 8); cd = Math.max(0.004, cd + c.dcd) } return [q[0], q[1], cd] })
  const cone = c.cone1 ?? p.blade_cone_deg, off = r => c.cone1 != null ? 0 : offset(r) - offset(rg) - (r - rg) * Math.tan(cone * D) // the 7 deg extension, as a fixed bend on a 3 deg cone
  const even = p.blade_total_kg / (rt - p.hub_interface_in * IN), m = r => c.evenMass ? even : mass(r)
  const ref = { controller: ctl, aero: { rows: R.map(r => [r - rg, off(r), 0, 0, p.twist_deg, r < ra ? 0.43 : chord(r), r < ra ? 2 : 1]) }, polars: [polar, tube], airfoils: [[[0, 0], [0, 0.12], [1, -0.12]], [[0, 0], [0, 0.5], [1, -0.5]]],
    elastic: { rows: [...spread(rg, rj - e, 4), ...spread(rj + e, rt, 40)].map(r => [(r - rg) / L, 0, 0, m(r), EI(r), EI(r)]) }, support: { rows: [[0, 0.02, 0, 500, 1.31e10], [H, 0.02, 0, 500, 1.31e10]] }, // truss tower: no solid cylinder for the air to go round, so tower effect is off; its stiffness only matters when things may bend, and is set to the stated 1.6 to 1.7 Hz
    geom: { blades: 2, tilt: c.tilt * D, cone: -cone * D, hubRad: rg, overhang: -c.overhang, twr2shft: 0, towerTop: H, towerBase: 0, mudline: 0, hubMass: 1000, hubIner: 1000, genIner: 1000, nacMass: 5000, nacCM: [0, 0, 0.5], nacYIner: 1e4, yawPitchIner: 1e4, topInertia: 1e4, topOffset: 0, strainLimit: null, towerBaseLimit: null, rho: c.rho } }
  return ref
}
export function run(U, o = {}, make = createTurbine) {
  const c = { pitch: p.pitch_deg, shear: M.assumed.shear_exponent[0], wind: 1, dt: 0.004, T: 40, bend: false, gravity: true, rpm: p.rpm, ...o }, w = c.rpm * D * 6, rev = 2 * Math.PI / w
  const t = make(build(o), { TI: 0, shear: c.shear, Hs: 0, rigid: !c.bend, fixed: true, gravity: c.gravity, Utower: false, mode: 'manual', protect: false, U: U * c.wind, omega0: w, pitch0: c.pitch * D, dt: c.dt }), f = [], g = [], q = [], h = [], s = []
  while (t.state.time < c.T) { t.step(c.dt); if (t.state.time > c.T - rev) { f.push(t.state.rootFlap[0]); g.push(t.state.rootEdge[0]); q.push(t.state.aeroTorque); h.push(t.state.thrust); s.push(t.state.stalled) } }
  const mean = a => a.reduce((x, y) => x + y, 0) / a.length, hi = Math.max, lo = Math.min, mid = a => (hi(...a) + lo(...a)) / 2e3, half = a => (hi(...a) - lo(...a)) / 2e3, rotor = mean(q) * w / 1000
  return { U, rotor_kW: rotor, power_kW: 0.95 * (rotor - 7.5), thrust_kN: mean(h) / 1000, flat_steady: mid(f), flat_cyclic: half(f), edge_steady: mid(g), edge_cyclic: half(g), stalled: mean(s), ...(c.trace ? { f, g } : {}), ...(o.freq ? { f1: t.params.modesBlade, mass: t.params.m.reduce((x, m, i) => x + m * t.params.w[i], 0) } : {}) }
}
// above rated the machine feathers to hold 100 kW: find that pitch
const held = (U, o = {}) => { const r = run(U, o); if (r.power_kW <= 100) return { ...r, pitch: 0 }; let a = 0, b = 25; for (let i = 0; i < 11; i++) { const m = (a + b) / 2; run(U, { ...o, pitch: m, T: 25, dt: 0.008 }).power_kW > 100 ? a = m : b = m } return { ...run(U, { ...o, pitch: (a + b) / 2 }), pitch: (a + b) / 2 } }
const show = r => [r.U, r.power_kW, r.flat_steady, r.flat_cyclic, r.edge_steady, r.edge_cyclic, r.stalled, r.pitch ?? 0].map(x => x.toFixed(2).padStart(8)).join(' ')
// Separate, labelled runs: the core's own source with a line added in memory. sim/ is not changed.
// wake: air slowed by NASA's blockage across the width of the tower. oldFault: undo the fix of adcf33c, so that a held rotor is dropped after the equations are solved.
export async function altered({ wake = null, oldFault = false }) {
  let s = fs.readFileSync(new URL('../../sim/turbine.js', here), 'utf8').replace(/from '\.\//g, `from '${new URL('../../sim/', here).href}`)
  const put = (mark, add) => { if (s.split(mark).length !== 2) throw Error('core changed: cannot place ' + add.slice(0, 40)); s = s.replace(mark, add) }, m = 'field(pos[p], pos[p + 1], pos[p + 2], time, tmp)'
  if (wake != null) put(m, m + `; { const z = pos[p + 2], h = ${p.tower_height_m}; if (z < h && Math.abs(pos[p + 1]) < 0.5 * (${p.tower_top_width_m} + ${p.tower_base_width_m - p.tower_top_width_m} * (h - z) / h)) tmp[0] *= ${1 - wake} }`)
  if (oldFault) put('if (o.fixed || o.rigid) {', 'if (false) {')
  const f = `${process.env.TMPDIR || '/tmp'}/mod0_core_${process.pid}_${Math.random().toString(36).slice(2)}.mjs`; fs.writeFileSync(f, s); try { return (await import('file://' + f)).createTurbine } finally { fs.unlinkSync(f) }
}
const withWake = (b = p.tower_blockage_90pct) => altered({ wake: b })
const speeds = [3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5, 9, 10, 11, 12, 13], few = [5, 6, 7, 8]
const what = process.argv[1].endsWith('mod0.mjs') ? process.argv[2] ?? 'base' : null
if (what === 'base') { const wake = await withWake(), base = speeds.map(U => held(U)), w = speeds.map((U, i) => ({ ...run(U, { pitch: base[i].pitch }, wake), pitch: base[i].pitch })); J('mod0_core.json', { units: 'm/s, kW, kN, kN m at station 45; steady = (max+min)/2 and cyclic = (max-min)/2 over one turn', base, with_tower_wake: w })
  for (const [n, a] of [['base', base], ['with tower wake, blockage 0.35', w]]) { console.log(n + '\n       U    power  flat st flat cyc  edge st edge cyc  stalled    pitch'); a.forEach(r => console.log(show(r))) } }
if (what === 'check') { const k = {}; for (const [n, o] of Object.entries({ base: {}, 'half time step': { dt: 0.002 }, 'twice the stations': { split: 2 }, 'twice the time': { T: 80 } })) k[n] = few.map(U => run(U, o))
  k['weight only, 31 rpm'] = [run(0.5, { rho: 1e-9, shear: 0, freq: true })]; k['spin only'] = [run(0.5, { rho: 1e-9, gravity: false })]; J('mod0_check.json', k); for (const n in k) { console.log(n, k[n][0].mass ?? ''); k[n].forEach(r => console.log(show(r))) } }
if (what === 'vary') { const wake2 = await withWake(0.64), v = { base: {}, 'wind 10 % less than the anemometer says': { wind: 0.9 }, 'wind 10 % more': { wind: 1.1 }, 'air 3 % denser': { rho: 1.262 }, 'shear 0': { shear: 0 }, 'shear 0.3': { shear: 0.3 }, 'pitch +1 deg (feather)': { pitch: 1 }, 'pitch -1 deg': { pitch: -1 }, 'drag +0.003': { dcd: 0.003 }, 'drag -0.003': { dcd: -0.003 }, 'drag rises only at stall': { lateDrag: true }, 'one cone of 3.8 deg': { cone1: 3.8 }, 'even mass along the blade': { evenMass: true }, 'axis tilted 8.5 deg': { tilt: 8.5 }, '33 rpm (design)': { rpm: 33 } }, k = {}
  for (const n in v) { k[n] = few.map(U => run(U, v[n])); console.log(n); k[n].forEach(r => console.log(show(r))) }
  k['blockage 0.64 (with stairs, as in 1975)'] = few.map(U => run(U, {}, wake2)); const both = await withWake(), o = { bend: true, freq: true, dt: 0.002, T: 30 }
  k['blade may bend, spar stiffness from the drawing'] = few.map(U => run(U, o)); k['blade may bend and wake 0.35'] = few.map(U => run(U, o, both)); for (const n of Object.keys(k).slice(-3)) { console.log(n, k[n][0].f1 ? k[n][0].f1.map(x => x.toFixed(2)) + ' Hz' : ''); k[n].forEach(r => console.log(show(r))) } J('mod0_vary.json', k) }
// Run only after the comparison had been seen: wake and 10 % more wind together. Not a prediction.
if (what === 'after') { const w = await withWake(), a = speeds.filter(U => U < 8).map(U => run(U, { wind: 1.1 }, w)); J('mod0_after.json', a); a.forEach(r => console.log(show(r))) }
// The fault this case found in the core: speed held, blades free to bend, 7 m/s. Largest flatwise moment in each two seconds, with the old line and with the committed core.
if (what === 'fault') { const old = await altered({ oldFault: true }), k = {}; for (const [n, make] of [['before the fix', old], ['committed core', createTurbine]]) { const t = make(build(), { TI: 0, shear: 0.15, Hs: 0, rigid: false, fixed: true, gravity: true, Utower: false, mode: 'manual', protect: false, U: 7, omega0: W0, pitch0: 0, dt: 0.002 }), m = [0, 0, 0, 0, 0]; while (t.state.time < 9.99) { t.step(0.002); const i = Math.min(4, t.state.time / 2 | 0); m[i] = Math.max(m[i], Math.abs(t.state.rootFlap[0]) / 1000) } k[n] = m; console.log(n, m.map(x => x.toFixed(0)).join(' '), 'kN m') } J('mod0_fault.json', { what: 'largest flatwise moment at the gauge, kN m, in seconds 0-2, 2-4, 4-6, 6-8, 8-10', ...k }) }
