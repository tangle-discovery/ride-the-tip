// Round three: a gust the controller cannot survive, played on the page's own worker with the page's own start, wind and waves.
// node page/tries.mjs OUT.json GUST SEED,SEED.. CASE CASE ..   CASE is "none" or LEAD:DEGREES (seconds before the gust lands : blade angle the hand goes to)
import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { L } from './src/layout.js'
const [, , out, gust, seeds, ...cases] = process.argv, page = readFileSync(new URL('./index.html', import.meta.url), 'utf8'), D = JSON.parse(gunzipSync(Buffer.from(page.match(/id="d"[^>]*>([^<]*)/)[1], 'base64')))
let buf = new Float32Array(L.size), broken = null, lost = null; const deg = 180 / Math.PI
globalThis.self = { postMessage(m) { if (m.buf) buf = m.buf; if (m.broken) broken = m.broken; if (m.lost) lost = m.lost } }
Object.assign(globalThis, { DISCO: false, onmessage: null, postMessage: self.postMessage }); await import('./src/phys.js'); const tell = m => globalThis.onmessage({ data: m }), U = 11, A = +gust
const rows = existsSync(out) ? JSON.parse(readFileSync(out, 'utf8')) : []
for (const seed of seeds.split(',').map(Number)) { await tell({ init: 1, ref: D.ref, machine: D.machine || { size: 1, blades: 3, onLand: false }, made: D.made, o: { ...D.start.o, seed }, boxSize: { ...D.start.box, seed }, warm: D.start.wide })
  for (const c of cases) { const [lead, to] = c === 'none' ? [0, null] : c.split(':').map(Number); broken = lost = null
    await tell({ fresh: { U, TI: .1, Hs: 2.2, Tp: 8, seed, azimuth0: 1.6, settled: true } }); await tell({ gust: { A, delay: 15 } }); await tell({ dt: .05, buf })
    const t0 = buf[L.gustT0]; let wind = null, wall = 0, on = false, off = false, cmd = 0, from = 0
    while (buf[L.time] < t0 + 13.5 && !broken) { const s = buf[L.time] - t0; if (wind == null && s > -3) wind = +buf[L.wind].toFixed(2) // three seconds before it lands: a check that each seed really is another wind
      if (to != null && !on && s >= -lead) { on = true; from = cmd = buf[L.pitch] * deg }
      if (on && !off) { cmd += Math.sign(to - cmd) * Math.min(Math.abs(to - cmd), .6); await tell({ hold: cmd / deg }); if (s >= 9) { off = true; await tell({ free: 1 }) } }
      await tell({ dt: .05, buf }) }
    const r = { gust: A, seed, top: Math.round((D.ref.geom.nacMass + D.ref.geom.hubMass) / 1e3) /* tonnes of nacelle and hub: the build sees by it whether these tries belong to the machine of today */, wind, lead: to == null ? null : lead, to, from: +from.toFixed(1), hand: to == null ? null : broken ? broken.why : 'stands', handLimit: broken && to != null ? broken.value : undefined, controller: to == null ? (broken ? broken.why : 'stands') : lost ? lost.why : 'stands', bendHand: to == null ? null : +buf[L.pYou].toFixed(1), bendController: to == null ? null : +buf[L.pGhost].toFixed(1) }
    rows.push(r); console.log(JSON.stringify(r)); writeFileSync(out, JSON.stringify(rows, null, 0).replace(/\},/g, '},\n') + '\n') } }
