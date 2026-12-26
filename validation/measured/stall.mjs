// How much stalled blade can the core carry? Measured points exist at 7 and 15 m/s only; between them the two rotation-corrected section sets are
// a computed stand-in, not a measurement. usage: node validation/measured/stall.mjs   -> validation/measured/stall.json
import fs from 'node:fs'
import { createTurbine } from '../../sim/turbine.js'
import { machines, csv } from './machines.mjs'
const here = new URL('.', import.meta.url), { phase6 } = machines(createTurbine), M = csv('../../data/measured/phase6/measured.csv'), pc = (a, b) => +(100 * (a - b) / b).toFixed(1), rows = []
for (const U of [7, 8, 8.25, 8.5, 8.75, 9, 10, 11, 13, 15]) { const a = phase6(U), d = phase6(U, { polars: 'deck' }), s = phase6(U, { polars: 'snel' }), m = q => { const i = M.quantity.findIndex((x, k) => x === q && M.wind_m_s[k] === U); return i < 0 ? null : M.mean[i] }
  const r = { U, stalled: +a.stalled.toFixed(3), torque: a.torque, thrust: a.thrust, torque_measured: m('torque'), thrust_measured: m('thrust'), deck: d, snel: s }
  r.error_percent = m('torque') == null ? null : { torque: pc(a.torque, m('torque')), thrust: pc(a.thrust, m('thrust')), torque_deck: pc(d.torque, m('torque')), thrust_deck: pc(d.thrust, m('thrust')), torque_snel: pc(s.torque, m('torque')), thrust_snel: pc(s.thrust, m('thrust')) }
  r.computed_gap_percent = { torque_to_deck: pc(a.torque, d.torque), thrust_to_deck: pc(a.thrust, d.thrust), torque_to_snel: pc(a.torque, s.torque), thrust_to_snel: pc(a.thrust, s.thrust) }
  rows.push(r); console.log(U, 'stalled', r.stalled, 'Q', a.torque.toFixed(0), 'T', a.thrust.toFixed(0), '| deck', d.torque.toFixed(0), d.thrust.toFixed(0), '| snel', s.torque.toFixed(0), s.thrust.toFixed(0), JSON.stringify(r.error_percent), JSON.stringify(r.computed_gap_percent)) }
fs.writeFileSync(new URL('stall.json', here), JSON.stringify(rows, (k, v) => typeof v === 'number' ? +v.toPrecision(5) : v, 1))
