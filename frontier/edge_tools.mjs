// Shared by the edge runs: rainflow counting, equivalent loads, one 10-minute run of the coupled model.
import fs from 'node:fs'
import { createTurbine, prepare } from '../sim/turbine.js'
import { noRepeat } from './archive_tools.mjs'
export const ref = JSON.parse(fs.readFileSync(new URL('../data/reference.json', import.meta.url)))
const turning = x => { const p = []; for (const v of x) { const n = p.length; if (n > 1 && (p[n - 1] - p[n - 2]) * (v - p[n - 1]) >= 0) p[n - 1] = v; else if (!n || v !== p[n - 1]) p.push(v) } return p }
// Four-point rainflow, what is left over closed on itself: list of ranges. The seam where the leftover meets itself must be cleaned to turning points again. Until 24 December, 04:15, it was not, and the
// largest swing of the record was lost in two records of three. Checked below against ASTM E1049-85 and against the largest swing: node frontier/edge_tools.mjs check
export function ranges(x) { const out = [], go = q => { const s = []; for (const v of q) { s.push(v); while (s.length >= 4) { const [a, b, c, d] = s.slice(-4), r = Math.abs(b - c); if (r <= Math.abs(a - b) && r <= Math.abs(c - d)) { out.push(r); s.splice(-3, 2) } else break } } return s }
  const rest = go(turning(x)); go(turning(rest.concat(rest))); return out }
export const del = (x, m, seconds) => (ranges(x).reduce((s, r) => s + r ** m, 0) / seconds) ** (1 / m) // equivalent range at 1 Hz
export const stat = x => { const m = x.reduce((a, b) => a + b, 0) / x.length; return [m, Math.sqrt(x.reduce((a, b) => a + (b - m) ** 2, 0) / x.length)] }
export const P = prepare(ref)
// still sea, so that the wind is the only thing that moves the tower
export function run(opt, { warm = 60, T = 600, every = 0.1 } = {}) { const t = createTurbine(ref, { prepared: P, Hs: 0, boxSize: noRepeat(opt.U, warm + T), ...opt }), k = ['time', 'omega', 'azimuth', 'pitch', 'thrust', 'f1', 'f2', 'f3', 'towerFA', 'yaw', 'tilt', 'wind', 'wall'], s = Object.fromEntries(k.map(x => [x, []]))
  while (t.state.time < warm + T && !t.state.broken) { t.step(every); const S = t.state; if (S.time < warm) continue; const f = S.rootFlap, a = S.azimuth, th = 2 * Math.PI / 3
    // moments the three blades put on the hub, in the frame of the nacelle: tilt (nods) and yaw
    const row = [S.time, S.omega, a, S.pitch[0], S.thrust, f[0], f[1], f[2], S.towerBaseFA, f[0] * Math.sin(a) + f[1] * Math.sin(a + th) + f[2] * Math.sin(a + 2 * th), f[0] * Math.cos(a) + f[1] * Math.cos(a + th) + f[2] * Math.cos(a + 2 * th), S.windHub, S.towerWallM]; k.forEach((x, i) => s[x].push(row[i])) }
  return { s, broken: t.state.broken, log: t.log } }
if (process.argv[1]?.endsWith('edge_tools.mjs') && process.argv[2] === 'check') { // ASTM E1049-85, figure 6, as a repeating record: 3, 4, 7 and 9 once each
  const got = ranges([-2, 1, -3, 5, -1, 3, -4, 4, -2]).sort((a, b) => a - b); if (String(got) !== '3,4,7,9') throw new Error('rainflow: ' + got)
  let seed = 1; const u = () => (seed = seed * 16807 % 2147483647) / 2147483647; for (let k = 0; k < 2000; k++) { const x = Array.from({ length: 3 + Math.floor(60 * u()) }, () => Math.round(100 * u())), big = Math.max(...x) - Math.min(...x); if (big && Math.max(...ranges(x)) !== big) throw new Error('largest swing lost: ' + x) }
  console.log('rainflow: the textbook record and 2000 random ones agree') }
