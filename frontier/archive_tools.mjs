import fs from 'node:fs'; import zlib from 'node:zlib'
// Shared by the archive_*.mjs scripts: rainflow counting and 1 Hz damage-equivalent range.
export function rainflow(x) { x = x.filter((v, i) => !i || v !== x[i - 1]); const p = [x[0]]; for (let i = 1; i < x.length - 1; i++) if ((x[i] - x[i - 1]) * (x[i + 1] - x[i]) < 0) p.push(x[i]); p.push(x[x.length - 1])
  const s = [], out = []; for (const v of p) { s.push(v); while (s.length >= 3) { const n = s.length, X = Math.abs(s[n - 1] - s[n - 2]), Y = Math.abs(s[n - 2] - s[n - 3]); if (X < Y) break; if (n === 3) { out.push([Y, 0.5]); s.shift() } else { out.push([Y, 1]); s.splice(n - 3, 2) } } }
  for (let i = 1; i < s.length; i++) out.push([Math.abs(s[i] - s[i - 1]), 0.5]); return out }
export const del = (x, m, T) => (rainflow(x).reduce((a, [r, c]) => a + c * r ** m, 0) / T) ** (1 / m)
export const mean = x => x.reduce((a, b) => a + b, 0) / x.length
export const sd = x => { const m = mean(x); return Math.sqrt(x.reduce((a, b) => a + (b - m) ** 2, 0) / x.length) }
// The core's own wind box is 3 km long and then starts again: at 24 m/s that is every two minutes, so a gust would come back and slow ones would be missing.
// Length in 12 m steps that a run of these seconds does not use up, 24 km at most.
export const noRepeat = (U, seconds) => { let nx = 256; while (nx * 12 < U * seconds && nx < 2048) nx *= 2; return { nx } }
// One run of the committed load series (analysis/loads: normal running 4 to 24 m/s, three wind samples a speed, 600 s, with waves), columns by name. The machine must have been running and whole.
export function loadSeries(U, sample) { const dir = new URL('../analysis/loads/', import.meta.url), file = `dlc12_U${U}_s${sample}.csv.gz`, meta = JSON.parse(fs.readFileSync(new URL('index.json', dir))).runs.find(r => r.file === file)
  if (!meta || meta.broken) throw new Error(`${file}: ${meta ? 'broken' : 'not in the index'}`)
  const L = zlib.gunzipSync(fs.readFileSync(new URL(file, dir))).toString().trim().split('\n'), names = L[0].split(','), c = Object.fromEntries(names.map(n => [n, []])); for (const l of L.slice(1)) l.split(',').forEach((v, i) => c[names[i]].push(+v))
  if (Math.max(...c.pitch1_rad) > 0.7) throw new Error(`${file}: the machine feathered, these are not loads of normal running`); return c }
