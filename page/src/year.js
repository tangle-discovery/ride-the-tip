// What the machine as it stands would make in a year, in the wind as it stands: twelve steady winds run in a second worker, then added up.
import { worker as work } from './sim.js'
import { yearEnergy } from '../../sim/remix.js'
export const keyOf = m => [m.size, m.blades, !!m.onLand, m.shear].join()
export function runYear(app, m, tell) { const runs = app.runs || (app.runs = {}), k = keyOf(m); let r = runs[k]; if (!r) { r = runs[k] = { pts: [], geom: null, done: false, ears: new Set() }; const w = work(); w.onmessage = q => { const d = q.data; if (d.geom) r.geom = d.geom; else if (d.done) { r.done = true; w.terminate() } else if (d.U) r.pts.push(d); for (const f of r.ears) f(r) }; w.postMessage({ farm: { ...m }, ref: app.D.ref }) } if (tell) r.ears.add(tell); return r }
export const energy = (r, m) => r && r.done ? yearEnergy([[3, 0], ...r.pts.map(q => [q.U, q.P])], m.wind) * .95 : 0
export const wh = E => { const n = v => v >= 100 ? v.toFixed(0) : v >= 10 ? v.toFixed(1) : v.toFixed(2); return E / 1e9 >= 1 ? [n(E / 1e9), 'GWh'] : [n(E / 1e6), 'MWh'] }
