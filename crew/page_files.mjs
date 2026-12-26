// Is everything there that a built page loads from beside itself?   node crew/page_files.mjs [page/index.html]      (make.sh and rebuild.sh ask it after every build; ends with 1 when something is missing)
// The page is one file but for the solved wind on the blade, wind.js, fetched on a touch. It must lie beside the page and be of the same flow: a page and a wind.js of two builds do not fit, and the page would only say "not there".
// FINAL=1: a page without a solved wind in it does not pass either.
import { readFileSync, existsSync } from 'node:fs'; import { gunzipSync } from 'node:zlib'; import { dirname, join } from 'node:path'
const page = process.argv[2] || 'page/index.html', bad = []; if (!existsSync(page)) { console.error(`NOT PASSED: ${page} is not there`); process.exit(1) }
const html = readFileSync(page, 'utf8'), beside = dirname(page), names = new Set(), blocks = [...html.matchAll(/<script id="(\w)" type="text\/plain">([^<]*)</g)]
const code = html.replace(/<script id="\w" type="text\/plain">[^<]*</g, '<')
for (const m of code.matchAll(/\b(?:src|href)\s*=\s*["'`]([\w./-]+\.(?:js|mjs|css|json|bin|gz|png|webp|jpg|svg|woff2?|wasm|glb|pack))\b/g)) if (!m[1].startsWith('//')) names.add(m[1])
for (const m of code.matchAll(/\b(?:fetch|import)\(\s*["'`]([\w./-]+\.\w+)/g)) names.add(m[1])
let data = null; for (const [, , b] of blocks) { try { const q = JSON.parse(gunzipSync(Buffer.from(b, 'base64'))); if (q && q.rating) data = q } catch { } }
if (!data) bad.push('the data of the page cannot be read out of it'); if (!names.has('wind.js')) bad.push('the page no longer loads wind.js by that name: mend this check')
const key = data?.flow?.key; if (!key) { names.delete('wind.js'); if (process.env.FINAL) bad.push('no solved wind in the page (flow/page is missing)') }
for (const n of names) if (!existsSync(join(beside, n))) bad.push(`${n} is not beside the page`)
if (key && existsSync(join(beside, 'wind.js'))) { const k = /^__wind\("(\w+)","[\w+/=]{1000,}"\)\s*$/.exec(readFileSync(join(beside, 'wind.js'), 'utf8')); if (!k) bad.push('wind.js is cut off or not what the page expects'); else if (k[1] !== key) bad.push(`wind.js is of another build: ${k[1]}, the page wants ${key}`) }
console.log(bad.length ? `NOT PASSED, ${page}: ${bad.join('; ')}` : `passed: beside ${page} lies all that it loads (${[...names].join(', ') || 'nothing needed'})`); process.exit(bad.length ? 1 : 0)
