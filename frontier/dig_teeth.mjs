// Row dig-teeth-out-of-line, part 2: how far does the angle of the air on the outer blade swing in one turn?   usage: node frontier/dig_teeth.mjs   writes frontier/dig_teeth_angle.json
// The core does not hand out this angle, so a copy of it is made with one line added that notes it down; nothing else is touched.
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { createHash } from 'node:crypto'
import { pathToFileURL } from 'node:url'
const src = new URL('../sim/turbine.js', import.meta.url), text = fs.readFileSync(src, 'utf8'), mark = 'if (al > P.stUp[i] || al < P.stDn[i])'; if (text.split(mark).length !== 2) throw new Error('core has changed: no single place to note the angle')
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'teeth-')), f = path.join(dir, 'turbine.mjs'); fs.writeFileSync(f, text.replace(mark, 'globalThis.AL[j] = al; globalThis.W2[j] = W2; ' + mark).replace(/from '\.\//g, `from '${new URL('../sim/', import.meta.url).href}`))
globalThis.AL = new Float64Array(400); globalThis.W2 = new Float64Array(400); const { createTurbine, prepare } = await import(pathToFileURL(f).href), { turbulenceBox } = await import('../sim/wind.js'); fs.rmSync(dir, { recursive: true })
const ref = JSON.parse(fs.readFileSync(new URL('../data/reference.json', import.meta.url))), P = prepare(ref), dt = 0.02, rows = [], r1 = x => +x.toFixed(2), core = createHash('sha256').update(text).digest('hex').slice(0, 12), n = P.n
const pick = [...P.r.keys()].filter(i => P.r[i] / P.R > 0.8 && P.r[i] / P.R < 0.95)
for (const TI of [0, 0.14]) for (const U of [8, 11, 14, 20]) {
  const t = createTurbine(ref, { prepared: P, box: TI ? turbulenceBox({ seed: 4 }) : undefined, U, TI, shear: 0.14, Hs: 0, Tp: 8, seed: 4, dt }), S = t.state, W = 80, T = 100, h = pick.map(() => []); let sp = 0, k = 0, lo = pick.map(() => 1e9), hi = pick.map(() => -1e9), sw = pick.map(() => []), az = 0
  while (S.time < W + T) { const a0 = S.azimuth % (2 * Math.PI); t.step(dt); if (S.time < W) continue; const a1 = S.azimuth % (2 * Math.PI); pick.forEach((i, q) => { const al = AL[i]; h[q].push(al); lo[q] = Math.min(lo[q], al); hi[q] = Math.max(hi[q], al); sp += Math.sqrt(W2[i]); k++ })
    if (a1 < a0) { if (az) pick.forEach((i, q) => sw[q].push(hi[q] - lo[q])); az = 1; lo.fill(1e9); hi.fill(-1e9) } }
  const mid = a => a.reduce((x, y) => x + y, 0) / a.length, all = h.flat(), o = { wind: U, gusts_pct: TI * 100, airSpeed: r1(sp / k), angle_mean_deg: r1(mid(all)), angle_low: r1(all.reduce((a, b) => Math.min(a, b))), angle_high: r1(all.reduce((a, b) => Math.max(a, b))), swing_in_one_turn_deg: r1(mid(sw.map(mid))), swing_least: r1(Math.min(...sw.flat())), swing_most: r1(Math.max(...sw.flat())), turns: sw[0].length, broken: !!S.broken }
  rows.push(o); console.log(JSON.stringify(o)); fs.writeFileSync(new URL('dig_teeth_angle.json', import.meta.url), JSON.stringify({ core, stations_m: pick.map(i => r1(P.r[i])), chord_m: pick.map(i => r1(P.chord[i])), rows }, null, 1)) }
