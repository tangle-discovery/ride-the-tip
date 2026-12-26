// The solved flow for the page, and the proof that it is a real one: only what flow/export.py wrote from the results kept in flow/results may stand in page/index.html.
// For trying the page before a result exists: FLOW_DIR=folder outside this repository, PAGE_OUT=file outside this repository node page/build.mjs (and MISSES=file for a made-up run/published.json)   Such a page says at its top that its flow is made up, and page/check calls it wrong.
import { readFileSync, readdirSync, existsSync, realpathSync } from 'node:fs'
import { dirname, join, resolve, sep, basename } from 'node:path'
import { fileURLToPath } from 'node:url'
const root = realpathSync(join(dirname(fileURLToPath(import.meta.url)), '..')), J = p => JSON.parse(readFileSync(p, 'utf8')), real = p => existsSync(p) ? realpathSync(p) : join(realpathSync(dirname(resolve(p))), basename(p)), within = p => real(p) === root || real(p).startsWith(root + sep)
export function faults(H, bin) {
  const out = [], R = readdirSync(join(root, 'flow/results')).filter(f => /^ours_.*\.json$/.test(f)).map(f => J(join(root, 'flow/results', f))), same = (a, b) => typeof a === 'number' && Math.abs(a - b) <= 1e-6 * Math.abs(b)
  if (H.made_up) out.push('it calls itself made up'); if (!H.speeds?.length) out.push('no wind speed in it')
  for (const s of H.speeds || []) if (!R.some(r => r.U === s.wind && r.cells === s.mesh_cells && !!r.bent === !!s.bent && same(s.torque_Nm, r.torque) && same(s.thrust_N, r.thrust))) out.push(`${s.tag} m/s: no result in flow/results has these cells, this torque and this thrust`)
  if (!H.standing?.method_tested_on?.misses?.length || !H.standing.limits?.length || (H.speeds || []).some(s => !H.standing.ours?.[String(s.wind)]?.cells?.includes(s.mesh_cells))) out.push('its misses and limits (standing) are missing or belong to another mesh')
  const n = (H.blocks || []).reduce((m, b) => Math.max(m, b.offset + 2 * b.shape.reduce((x, y) => x * y, 1)), 0); if (!n || n !== bin.length) out.push('blade_flow.bin has another length than its list says'); return out
}
// from the shaft outwards, how far the two finest meshes of a wind still disagree about the force on a metre of blade by more than APART percent; the outermost tenth, where the blade ends, is left out
const APART = 10
function apart(s) {
  const R = readdirSync(join(root, 'flow/results')).filter(f => /^ours_.*\.json$/.test(f)).map(f => J(join(root, 'flow/results', f))).filter(r => r.U === s.wind && !!r.bent === !!s.bent && r.cells <= s.mesh_cells).sort((a, b) => b.cells - a.cells), [a, b] = R; if (!b || a.cells !== s.mesh_cells) return null
  const at = (r, k, x) => { let i = 1; while (i < r.r.length - 1 && r.r[i] < x) i++; const u = (x - r.r[i - 1]) / (r.r[i] - r.r[i - 1]); return r[k][i - 1] * (1 - u) + r[k][i] * u }, end = Math.max(...a.r) * .9, bad = a.r.filter((x, i) => x < end && ['normal', 'driving'].some(k => Math.abs(a[k][i] / at(b, k, x) - 1) * 100 > APART))
  return { metres: bad.length ? Math.ceil(Math.max(...bad)) : 0, percent: APART }
}
export function flowFiles() {
  const trial = process.env.FLOW_DIR, d = trial || join(root, 'flow/page'), a = join(d, 'blade_flow.json'), b = join(d, 'blade_flow.bin')
  if (trial) { if (within(trial)) throw Error('FLOW_DIR lies in the repository: a flow for trying must stay outside'); if (!process.env.PAGE_OUT || within(process.env.PAGE_OUT)) throw Error('a page with a flow for trying must be written outside the repository: PAGE_OUT=...') }
  if (!existsSync(a) && !existsSync(b)) return null; if (!existsSync(a) || !existsSync(b)) throw Error('only one of blade_flow.json and blade_flow.bin is there')
  const head = J(a), bin = readFileSync(b); if (!trial) { const f = faults(head, bin); if (f.length) throw Error('flow/page/blade_flow: ' + f.join('; ')) } for (const s of head.speeds) { const q = trial ? null : apart(s); if (q) s.apart = q } return { head: trial ? { ...head, trial: true } : head, bin, trial: !!trial }
}
