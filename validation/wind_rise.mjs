// What a quick rise of the average wind does to the tower: the page's own machine, controller, waves and wind (page/src/phys.js, D of page/index.html).
// node validation/wind_rise.mjs RATE FROM TO TRIES SECONDS   wind goes from FROM to TO by RATE m/s each second and stays; one line of JSON
import { readFileSync } from 'node:fs'; import { gunzipSync } from 'node:zlib'; import { L } from '../page/src/layout.js'
const [rate, from, to, tries, stay] = process.argv.slice(2).map(Number), D = JSON.parse(gunzipSync(Buffer.from(readFileSync(new URL('../page/index.html', import.meta.url), 'utf8').match(/id="d"[^>]*>([^<]*)/)[1], 'base64')))
let broken = null, buf = new Float32Array(L.size); globalThis.self = { postMessage(m) { if (m.buf) buf = m.buf; if (m.broken) broken = m.broken } }; Object.assign(globalThis, { DISCO: false, onmessage: null, postMessage: self.postMessage })
await import('../page/src/phys.js'); const tell = m => globalThis.onmessage({ data: m }), go = async s => { for (let i = 0; i < s / .05 && !broken; i++) await tell({ dt: .05, buf }) }, why = {}; let n = 0
for (let k = 0; k < tries; k++) { await tell({ init: 1, ref: D.ref, machine: D.machine || { size: 1, blades: 3, onLand: false }, made: D.made, o: { ...D.start.o, seed: 7 + k }, boxSize: { ...D.start.box, seed: 7 + k }, warm: D.start.wide }); broken = null
  if (from !== 11) { await tell({ weather: { U: from, rate: .2 } }); await go(Math.abs(from - 11) / .2 + 10) } await go(10); if (broken) throw Error('broke before the rise')
  await tell({ weather: { U: to, rate } }); await go(Math.abs(to - from) / rate + stay); if (broken) { n++; why[broken.why] = (why[broken.why] || 0) + 1 } }
console.log(JSON.stringify({ rate, from, to, seconds: +(Math.abs(to - from) / rate).toFixed(1), tries, broke: n, why }))
