// The physics core on two machines that were measured. Bands and definitions were fixed in PREDICTION.md before this ran.
// usage: node validation/measured/run.mjs   -> validation/measured/results.json, series.json   (about 50 s of processor time)
import fs from 'node:fs'
import { createTurbine } from '../../sim/turbine.js'
import { machines, transient, csv, ci, OLR, Runit } from './machines.mjs'
const here = new URL('.', import.meta.url), { phase6, oldenburg } = machines(createTurbine)
const R = { made_by: 'node validation/measured/run.mjs', prediction: 'validation/measured/PREDICTION.md', cases: [] }
const M = csv('../../data/measured/phase6/measured.csv')
const add = (c, quantity, unit, measured, low, high, core, band, extra = {}) => { const gap = core - measured, ok = band.rel != null ? Math.abs(gap) <= band.rel * Math.abs(measured) || (low != null && core >= low && core <= high) : Math.abs(gap) <= band.abs
  c.rows.push({ quantity, unit, measured, low, high, core, gap, gap_percent: 100 * gap / measured, band, accepted: ok, ...extra, ...(quantity.startsWith('axial') ? { inside_ci95: Math.abs(gap) <= extra.ci95 } : {}) }) }
{ const c = { name: 'NREL/NASA Ames Phase VI, sequence S', kind: 'wind tunnel, 10.06 m, two blades', rows: [], numerics: {}, variations: {} }; R.cases.push(c)
  const base = {}; for (const U of [7, 15]) base[U] = phase6(U)
  M.quantity.forEach((q, i) => add(c, `${q}, ${M.wind_m_s[i]} m/s`, M.unit[i], M.mean[i], M.low[i], M.high[i], base[M.wind_m_s[i]][q], { rel: M.wind_m_s[i] < 10 ? 0.1 : 0.15 }))
  c.numerics = { dt_halved: { 7: phase6(7, { dt: 0.0005 }), 15: phase6(15, { dt: 0.0005 }) }, stations_doubled: { 7: phase6(7, { split: 2 }), 15: phase6(15, { split: 2 }) } }
  c.variations = { 'deck polars, adjusted for rotation inboard': { 7: phase6(7, { polars: 'deck' }), 15: phase6(15, { polars: 'deck' }) }, 'wind raised for tunnel walls (1.4 %, 0.5 %)': { 7: phase6(7, { wind: 1.014 }), 15: phase6(15, { wind: 1.005 }) }, 'pitch 3 deg at the 75 % reference (wrong reading, for scale)': { 7: phase6(7, { pitch: 3 }), 15: phase6(15, { pitch: 3 }) } }
  c.curve_core = [5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 20, 25].map(U => ({ U, ...phase6(U) }))
}
{ const c = { name: 'Oldenburg 1.8 m rotor, pitch steps', kind: 'open-jet wind tunnel, three blades', R_over_U_s: Runit, rows: [], numerics: {}, variations: {} }; R.cases.push(c)
  const L = csv('../../data/measured/oldenburg_1p8m/loads_strain_gauge.csv'), I = csv('../../data/measured/oldenburg_1p8m/axial_induction.csv'), series = {}
  for (const [dir, p0, p1] of [['rising', 5, -0.9], ['falling', -0.9, 5]]) {
    const key = ['pos', 'neg'].find(k => { const x = transient(L.t_s, L['F_thrust_SG_' + k]); return (x.after > x.before) === (dir === 'rising') }), s = oldenburg(p0, p1), h = oldenburg(p0, p1, { dt: 0.000175 }), g = oldenburg(p0, p1, { split: 2 })
    for (const [q, u, col, rel] of [['thrust', 'N', 'F_thrust', 0.1], ['flap', 'N m', 'M_flap', 0.1], ['torque', 'N m', 'M_aero', 0.2]]) { const m = transient(L.t_s, L[`${col}_SG_${key}`]), k = transient(s.t, s[q]), k2 = transient(h.t, h[q]), k3 = transient(g.t, g[q])
      if (dir === 'falling') { add(c, `steady ${q}, pitch -0.9`, u, m.before, null, null, k.before, { rel }); add(c, `steady ${q}, pitch 5.0`, u, m.after, null, null, k.after, { rel }) }
      if (q === 'torque') { c.variations[`torque transient, load ${dir} (no band set)`] = { measured: m, core: k } } else {
        add(c, `${q} overshoot, load ${dir}`, 'of the step', m.overshoot, null, null, k.overshoot, { abs: 0.1 }, { peak_time_measured: m.peak_t, peak_time_core: k.peak_t }); add(c, `${q} recovery time, load ${dir}`, 's', m.recovery, null, null, k.recovery, { rel: 0.35 }) }
      c.numerics[`${q}, load ${dir}`] = { baseline: k, dt_halved: k2, stations_doubled: k3 } }
    c.variations[`flap moment about the shaft axis, load ${dir}`] = transient(s.t, s.flapAxis)
    OLR.forEach((x, i) => { const m = transient(I.t_s, I[`aa_${key}_r${x.toFixed(2)}`]), k = transient(s.ti, s.ring.map(a => a[i])), b = transient(s.ti, s.blade.map(a => a[i])), e = { ci95: ci['ci95_' + key][i], core_at_blade: b.before, scored: x >= 0.3 && x <= 0.9 }
      if (dir === 'falling') { add(c, `axial induction r/R ${x}, pitch -0.9`, '-', m.before, null, null, k.before, { abs: 0.05 }, e); add(c, `axial induction r/R ${x}, pitch 5.0`, '-', m.after, null, null, k.after, { abs: 0.05 }, { ...e, core_at_blade: b.after }) }
      add(c, `induction t63 r/R ${x}, load ${dir}`, 's', m.t63, null, null, k.t63, { rel: 0.35 }, { ...e, core_at_blade: b.t63 }) })
    const pick = s.t.map((_, i) => i).filter(i => i % 14 === 0); series[dir] = { core: { t: pick.map(i => s.t[i]), thrust: pick.map(i => s.thrust[i]), flap: pick.map(i => s.flap[i]), torque: pick.map(i => s.torque[i]) }, measured_columns: `loads_strain_gauge.csv, *_${key}` } }
  fs.writeFileSync(new URL('series.json', here), JSON.stringify(series, (k, v) => typeof v === 'number' ? +v.toPrecision(5) : v))
}
fs.writeFileSync(new URL('results.json', here), JSON.stringify(R, (k, v) => typeof v === 'number' ? +v.toPrecision(5) : v, 1))
for (const c of R.cases) { console.log('\n' + c.name); for (const r of c.rows) console.log((r.scored === false ? '  -  ' : r.accepted ? ' HIT ' : 'MISS ') + r.quantity.padEnd(44), String(+r.measured.toPrecision(4)).padStart(9), r.low != null ? `[${r.low}, ${r.high}]` : '', String(+r.core.toPrecision(4)).padStart(9), r.unit, r.gap_percent.toFixed(1) + ' %') ; console.log(JSON.stringify(c.name.startsWith('NREL') ? [c.numerics, c.variations, c.curve_core] : c.variations, (k, v) => typeof v === 'number' ? +v.toPrecision(4) : v)) }
