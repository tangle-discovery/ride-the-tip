// Puts three archive rows to the coupled model. Run: node frontier/archive_model.mjs   writes frontier/archive_model.json
// A  Rosenbrock 1955 / MOD-2: is blade-root fatigue set by turbulence or by what repeats every turn? What does the turning blade see that a mast does not?
// B  von Karman 1945: does a rotor locked with one blade up, feathered, suffer while it stands?
// Fatigue is a 1 Hz damage-equivalent load, rainflow counted, Wohler exponent 10 (glass laminate). 300 s after a 60 s start.
import fs from 'node:fs'
import { createTurbine, prepare } from '../sim/turbine.js'
import { noRepeat } from './archive_tools.mjs'
const ref = JSON.parse(fs.readFileSync(new URL('../data/reference.json', import.meta.url))), prepared = prepare(ref), T = 300, dt = 0.05, mW = 10
function rainflow(x) { const p = [x[0]]; for (let i = 1; i < x.length - 1; i++) if ((x[i] - x[i - 1]) * (x[i + 1] - x[i]) < 0) p.push(x[i]); p.push(x[x.length - 1])
  const s = [], out = []; for (const v of p) { s.push(v); while (s.length >= 3) { const n = s.length, X = Math.abs(s[n - 1] - s[n - 2]), Y = Math.abs(s[n - 2] - s[n - 3]); if (X < Y) break; if (n === 3) { out.push([Y, 0.5]); s.shift() } else { out.push([Y, 1]); s.splice(n - 3, 2) } } }
  for (let i = 1; i < s.length; i++) out.push([Math.abs(s[i] - s[i - 1]), 0.5]); return out }
const del = x => (rainflow(x).reduce((a, [r, c]) => a + c * r ** mW, 0) / T) ** (1 / mW)
const stat = x => { const m = x.reduce((a, b) => a + b) / x.length; return { mean: m, sd: Math.sqrt(x.reduce((a, b) => a + (b - m) ** 2, 0) / x.length) } }
function run(opt) { const t = createTurbine(ref, { prepared, Hs: 0, Tp: 7, boxSize: noRepeat(opt.U, T + 60), ...opt }), f = [], e = [], tip = []; for (let i = 0; i < (T + 60) / dt; i++) { t.step(dt); if (i * dt >= 60) { f.push(t.state.rootFlap[0] / 1e6); e.push(t.state.rootEdge[0] / 1e6); tip.push(t.state.tip[0].flap) } }
  const a = stat(f), b = stat(tip); return { flapDEL_MNm: +del(f).toFixed(2), edgeDEL_MNm: +del(e).toFixed(2), flapMean_MNm: +a.mean.toFixed(1), tipFlapRange_m: +(Math.max(...tip) - Math.min(...tip)).toFixed(2), rpm: +(t.state.omega * 30 / Math.PI).toFixed(2), broken: t.state.broken && [t.state.broken.why, +t.state.broken.time.toFixed(0)] } }
const out = { units: 'MN m, m', A: [], sampling: [], B: [] }
for (const U of [10]) { out.A.push({ U, case: 'steady even wind: tower and weight only', ...run({ U, TI: 0, shear: 0 }) }, { U, case: 'steady sheared wind, no turbulence', ...run({ U, TI: 0, shear: 0.14 }) }); for (const seed of [1, 2, 3]) out.A.push({ U, seed, case: 'turbulence 14 %, no shear', ...run({ U, TI: 0.14, shear: 0, seed }) }, { U, seed, case: 'both', ...run({ U, TI: 0.14, shear: 0.14, seed }) }) }
// the same wind box heard by a mast at hub height and by a point at 90 m radius turning at 7.56 rpm; share of variance above half the rotor frequency
{ const w = 7.56 * Math.PI / 30, R = 90, U = 10; for (const seed of [1, 2, 3]) { const t = createTurbine(ref, { prepared, U, TI: 0.14, shear: 0, Hs: 0, seed, boxSize: noRepeat(U, 8192 * 0.075) }), N = 8192, h = 0.075, a = [], b = []
  for (let i = 0; i < N; i++) { const s = i * h; a.push(t.wind(-150, 0, 150, s)[0]); b.push(t.wind(-150, R * Math.sin(w * s), 150 + R * Math.cos(w * s), s)[0]) }
  const band = x => { const m = stat(x).mean; let hi = 0, tot = 0; for (let k = 1; k < 700; k++) { let c = 0, d = 0; for (let i = 0; i < N; i++) { const p = 2 * Math.PI * k * i / N; c += (x[i] - m) * Math.cos(p); d += (x[i] - m) * Math.sin(p) } const P = c * c + d * d, f = k / (N * h); tot += P; if (f > 0.5 * w / (2 * Math.PI)) hi += P } return hi / tot }
  out.sampling.push({ seed, sdMast: +stat(a).sd.toFixed(3), sdBlade: +stat(b).sd.toFixed(3), shareAboveHalfP_mast: +band(a).toFixed(3), shareAboveHalfP_blade: +band(b).toFixed(3) }) } }
for (const [U, pitch] of [[10, 90], [25, 90], [35, 90], [25, 0]]) out.B.push({ U, pitch, case: 'locked, blade 1 up', ...run({ U, TI: 0.14, shear: 0.14, seed: 1, fixed: true, mode: 'manual', azimuth0: 0, omega0: 0, pitch0: pitch * Math.PI / 180, pitchCmd: pitch * Math.PI / 180, protect: false, gridLost: true }) })
fs.writeFileSync(new URL('archive_model.json', import.meta.url), JSON.stringify(out, null, 1)); console.log(JSON.stringify(out, null, 1))
