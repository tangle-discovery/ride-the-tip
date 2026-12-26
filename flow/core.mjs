// The page's own physics core at the operating points that the flow is solved for: spanwise load with bending and twisting off, and the bent shape at 10 m/s.
// node flow/core.mjs -> flow/data/core.json, flow/data/bent_10.json
import fs from 'node:fs'; import { createTurbine } from '../sim/turbine.js'
const J = p => JSON.parse(fs.readFileSync(new URL(p, import.meta.url))), ref = J('../data/reference.json'), pub = J('../data/rotor_performance.json')
const at = u => { const r = pub.rows, i = Math.max(1, r.findIndex(q => q[0] >= u)), a = r[i - 1], b = r[i], f = (u - a[0]) / (b[0] - a[0]); return Object.fromEntries(pub.columns.map((c, k) => [c, a[k] + f * (b[k] - a[k])])) }
const out = []
for (const U of [6, 10, 12]) {
  const p = at(U), rpm = p['Rotor Speed [rpm]'], pitch = p['Pitch [deg]'], om = rpm * Math.PI / 30
  for (const [name, o] of [['rigid', { rigid: true, torsion: false, straighten: false }]]) {
    const t = createTurbine(ref, { U, TI: 0, shear: 0, Hs: 0, mode: 'manual', pitchCmd: pitch * Math.PI / 180, pitch0: pitch * Math.PI / 180, omega0: om, fixed: true, ...o }), P = t.params, n = P.n, N = new Float64Array(n), T = new Float64Array(n); let c = 0, F = 0, Q = 0
    while (t.state.time < 60) { t.step(0.05); if (t.state.time < 60 - 2 * 60 / rpm) continue; c++; F += t.state.thrust; Q += t.state.aeroTorque
      const f = t.bladeForce(0), x = t.bladeWorld(0), st = Math.sin(P.g.tilt), ct = Math.cos(P.g.tilt)
      for (let i = 0; i < n; i++) { const fx = f[3 * i], fy = f[3 * i + 1], fz = f[3 * i + 2], az = t.state.azimuth; const ax = fx * ct - fz * st, up = fz * ct + fx * st, s = Math.sin(az), k = Math.cos(az); N[i] += ax / P.w[i]; T[i] -= (fy * k + up * s) / P.w[i] } }
    out.push({ U, rpm: +rpm.toFixed(4), pitch: +pitch.toFixed(4), what: name, thrust: F / c, torque: Q / c, omega_held: t.state.omega, r: [...P.r].map(z => +((z + P.g.hubRad) * Math.cos(P.g.cone)).toFixed(3)), normal: [...N].map(x => +(x / c).toFixed(1)), driving: [...T].map(x => +(x / c).toFixed(1)),
      published: { power_MW: p['Power [MW]'], aero_power_MW: p['Power [MW]'] * p['Aero Power Coefficient [-]'] / p['Power Coefficient [-]'], thrust_MN: p['Thrust [MN]'], torque_MNm: p['Torque [MNm]'] } })
  } }
fs.writeFileSync(new URL('data/core.json', import.meta.url), JSON.stringify({ made_by: 'node flow/core.mjs', note: 'steady wind, no shear, 6 degrees of tilt and the tower as in the core, mean over two turns; loads per metre of blade, normal = along the shaft, driving = in the sense of rotation', cases: out }))
for (const o of out) console.log(o.U, o.rpm, o.pitch, 'thrust', (o.thrust / 1e6).toFixed(3), 'torque', (o.torque / 1e6).toFixed(2), 'published', o.published, 'held', o.omega_held, 'mid', o.normal[35], o.driving[35])
{ const t = createTurbine(ref, { U: 10, TI: 0, shear: 0, Hs: 0 }), P = t.params; while (t.state.time < 200) t.step(0.1); const n = P.n, A = Array.from({ length: n }, () => [0, 0, 0, 0]); let c = 0; const s0 = t.state.time; while (t.state.time < s0 + 2 * 2 * Math.PI / t.state.omega) { t.step(0.05); const B = t.bladeShape(0); c++; for (let i = 0; i < n; i++) { A[i][0] = P.r[i]; A[i][1] += B[i].x - P.pre[i]; A[i][2] += B[i].y - P.swp[i]; A[i][3] += B[i].turn } }
  const b = A.map((a, i) => [a[0], a[1] / c, a[2] / c, a[3] / c]); fs.writeFileSync(new URL('data/bent_10.json', import.meta.url), JSON.stringify({ made_by: 'node flow/core.mjs', U: 10, omega: t.state.omega, pitch: t.state.pitch[0], thrust: t.state.thrust, power: t.state.power, columns: ['span m', 'added x m (downwind)', 'added y m (to the trailing edge)', 'turn rad (positive: nose up, more angle of attack)'], rows: b.map(r => r.map(x => +x.toFixed(5))) })); console.log('bent tip', b.at(-1), 'omega', t.state.omega, 'pitch', t.state.pitch[0], 'thrust', t.state.thrust) }
