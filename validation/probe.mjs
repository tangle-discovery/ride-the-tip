// Runs of the core that both the checks and the comparisons with OpenFAST use, so that one definition serves all.
// usage: probe.mjs steady U [OPTIONS]   |   reduce FILE SETTLE      |   gust U T0 A [OPTIONS]   |   gusty RUN [OPTIONS]   |   wave PERIOD HEIGHT SECONDS [OPTIONS]      prints JSON; OPTIONS is JSON, for example '{"torsion":false,"straighten":false}'
import fs from 'node:fs'; import { createTurbine, prepare } from '../sim/turbine.js'; import { boxFrom } from '../sim/wind.js'
export const ref = JSON.parse(fs.readFileSync(new URL('../data/reference.json', import.meta.url))), STIFF = { torsion: false, straighten: false } // the published OpenFAST deck: blades that cannot twist
const kept = {}; export const model = (geom = {}) => kept[JSON.stringify(geom)] ??= (r => ({ ref: r, P: prepare(r) }))({ ...ref, geom: { ...ref.geom, ...geom } })
export const NOAIR = { rho: 1e-9 }, UNBREAKABLE = { towerWallLimit: null, strainLimit: null, ringCheck: false }, // OpenFAST's machine never breaks, so ours must not stop half way
  deg = 180 / Math.PI, rpm = 30 / Math.PI

// A curve over one turn, `n` mean values by rotor angle (0: this blade straight up)
export const byAngle = (az, y, n = 36) => { const s = Array(n).fill(0), c = Array(n).fill(0); az.forEach((a, i) => { const k = Math.floor((a / (2 * Math.PI) % 1 + 1) % 1 * n) % n; s[k] += y[i]; c[k]++ }); return s.map((x, k) => x / c[k]) }
export const swing = C => { let a = 0, b = 0; C.forEach((y, k) => { const t = 2 * Math.PI * (k + .5) / C.length; a += y * Math.cos(t); b += y * Math.sin(t) }); return 4 * Math.hypot(a, b) / C.length } // full swing of the once-per-turn part
// Dent that the tower makes as the blade goes by: lowest point near straight down, below a smooth curve through the rest of the turn
export const dent = C => { const n = C.length, X = [], Y = [], f = k => { const t = 2 * Math.PI * (k + .5) / n; return [1, Math.cos(t), Math.sin(t), Math.cos(2 * t), Math.sin(2 * t)] }; C.forEach((y, k) => { const d = 360 * (k + .5) / n; if (d < 130 || d > 250) { X.push(f(k)); Y.push(y) } })
  const A = Array.from({ length: 5 }, (_, i) => [...Array.from({ length: 5 }, (_, j) => X.reduce((s, r) => s + r[i] * r[j], 0)), X.reduce((s, r, q) => s + r[i] * Y[q], 0)]); for (let i = 0; i < 5; i++) for (let k = 0; k < 5; k++) if (k !== i) { const m = A[k][i] / A[i][i]; for (let j = i; j < 6; j++) A[k][j] -= m * A[i][j] }
  const p = A.map((r, i) => r[5] / r[i]); let low = 0; C.forEach((y, k) => { const d = 360 * (k + .5) / n; if (d > 160 && d < 230) low = Math.min(low, y - f(k).reduce((s, x, i) => s + x * p[i], 0)) }); return -low }
// Size and phase of one tone, seen through a smooth (Hann) window that hides the other tones
export const tone = (t, y, f) => { const a = t[0], T = t.at(-1) - a, w = t.map(x => 1 - Math.cos(2 * Math.PI * (x - a) / T)), W = w.reduce((p, q) => p + q, 0), m = y.reduce((s, v, i) => s + v * w[i], 0) / W; let c = 0, s = 0; t.forEach((x, i) => { c += w[i] * (y[i] - m) * Math.cos(2 * Math.PI * f * x); s += w[i] * (y[i] - m) * Math.sin(2 * Math.PI * f * x) }); return { mean: m, size: 2 * Math.hypot(c, s) / W, phase: Math.atan2(-s, c) } }
// Pitch and damping of something left to ring: the same tone in the first and the second half
export function ring(t, y, f) { const h = t.length >> 1; let r; for (let k = 0; k < 6; k++) { const a = tone(t.slice(0, h), y.slice(0, h), f), b = tone(t.slice(h, 2 * h), y.slice(h, 2 * h), f), dt = t[h] - t[0]; let d = b.phase - a.phase; d -= 2 * Math.PI * Math.round(d / 2 / Math.PI); f += d / 2 / Math.PI / dt; r = { f, zeta: Math.log(a.size / b.size) / (2 * Math.PI * f * dt), size: a.size } } return r }

const sum = (R, k) => R.map(r => r[k])
const KEYS = ['time', 'azimuth', 'power_MW', 'thrust_MN', 'pitch_deg', 'rpm', 'rootflap_MNm', 'tip_oop_m', 'towerbase_MNm', 'side_MNm', 'mud_MNm', 'edge_MNm', 'twist_deg', 'torque_MNm']
export function reduce(R, settle) { // rows in the order of KEYS -> means over whole turns after `settle`, shapes over one turn, side-to-side ringing
  const W = R.filter(r => r[0] > settle), T = sum(W, 0), az = sum(W, 1), o = {}; KEYS.forEach((k, i) => { if (i > 1 && i !== 11) o[k] = i === 9 || i === 10 ? tone(T, sum(W, i), .1).mean : W.reduce((s, r) => s + r[i], 0) / W.length })
  o.flap_by_angle = byAngle(az, sum(W, 6)); o.edge_by_angle = byAngle(az, sum(W, 11)); o.edgeswing_MNm = swing(o.edge_by_angle); o.towerdent_MNm = dent(o.flap_by_angle); const s = ring(sum(R, 0), sum(R, 9), .174); o.sidering_Hz = s.f; o.sidering_pct = 100 * s.zeta; return o }
export function steady(U, opt = {}, { settle = 80, turns = 4, dt = .02 } = {}) { // even wind, no shear, still water, its own controller
  const { ref, P } = model(), t = createTurbine(ref, { prepared: P, U, TI: 0, shear: 0, Hs: 0, dt, ...opt }), R = [], each = [0, 0, 0, 0, 0, 0]; let end = 1e9
  while (t.state.time < end && !t.state.broken) { t.step(.04); const S = t.state; if (S.time > settle && end > 1e8) end = S.time + turns * 2 * Math.PI / S.omega; if (end < 1e8) for (let b = 0; b < 3; b++) { each[b] += S.rootFlap[b]; each[3 + b] += S.tip[b].flap }
    if (S.time > 40) R.push([S.time, S.azimuth, S.power / 1e6, S.thrust / 1e6, S.pitch[0] * deg, S.omega * rpm, S.rootFlap[0] / 1e6, S.tip[0].flap, S.towerBaseFA / 1e6, -S.towerBaseSS / 1e6, S.mudFA / 1e6, S.rootEdge[0] / 1e6, S.twist[0] * deg, S.torque / 1e6]) }
  const odd = Math.max(...each.map((x, i) => Math.abs(3 * x / (i < 3 ? each[0] + each[1] + each[2] : each[3] + each[4] + each[5]) - 1))) // how far one blade's mean root moment or tip bend lies from the three together
  return { ...reduce(R, settle), one_blade_apart: odd, broken: t.state.broken?.why } }

// One gust of the design standard over the machine's own controller, or over blades held where they were. Runs `settle` s first to forget the start.
export function gust(U, T0, A, opt = {}, { settle = 80, hold = false, after = 25, dt = .01 } = {}) {
  const { ref, P } = model(UNBREAKABLE), t = createTurbine(ref, { prepared: P, U, TI: 0, Hs: 0, protect: false, dt, ...opt }), R = []; while (t.state.time < settle) t.step(.05); t.set({ gust: { A, T: 10.5, delay: T0 } }); let p0 = null
  while (t.state.time < settle + T0 + after && !t.state.broken) { if (hold && t.state.time > settle + T0 - .5) { p0 ??= t.state.pitch[0]; t.set({ mode: 'manual', pitchCmd: p0 }) } t.step(.05); const S = t.state; R.push([S.time - settle - 1.1, S.windHub, S.pitch[0] * deg, S.omega * rpm, S.power / 1e6, Math.max(...S.tip.map(x => x.flap)), S.rootFlap[0] / 1e6, S.towerBaseM / 1e6]) } return R }

// The same gusts as another code: the box is read from the files that code read (HAWC layout, as export_wind.mjs writes them), not made again from its seed.
export function boxOf(dir, { nx, ny, nz, dx, dy, scale }) { const f = ['u', 'v', 'w'].map(c => { const a = new Float32Array(new Uint8Array(fs.readFileSync(`${dir}/${c}.bin`)).buffer), o = new Float32Array(nx * ny * nz); let p = 0; for (let i = 0; i < nx; i++) for (let j = ny - 1; j >= 0; j--) for (let k = 0; k < nz; k++) o[(i * ny + j) * nz + k] = a[p++] / scale; return o }); return boxFrom({ nx, ny, nz, dx, dy, length: nx * dx, f }) }
export const GUSTY = ['time', 'hub wind m/s', 'power MW', 'rpm', 'pitch deg', 'root flap MNm', 'root flap 2 MNm', 'root flap 3 MNm', 'root edge MNm', 'root edge 2 MNm', 'root edge 3 MNm', 'tip out of plane m', 'tower base MNm', 'tower base sideways MNm', 'tower top m', 'tower top sideways m', 'sea bed MNm', 'sea bed sideways MNm']
export function gusty({ dir, U, TI, shear, carry, T, grid }, opt = {}) { const { ref, P } = model(UNBREAKABLE), t = createTurbine(ref, { prepared: P, box: boxOf(dir, { ...grid, scale: TI * U }), U, TI, shear, carry, Hs: 0, protect: false, ...opt }), R = [], M = 1e6
  while (t.state.time < T - .01) { t.step(.05); const S = t.state; R.push([S.time, t.wind(0, 0, 150)[0], S.power / M, S.omega * rpm, S.pitch[0] * deg, ...[...S.rootFlap].map(x => x / M), ...[...S.rootEdge].map(x => x / M), S.tip[0].flap, S.towerBaseFA / M, -S.towerBaseSS / M, S.towerTop[0], S.towerTop[1], S.mudFA / M, -S.mudSS / M]) } return { names: GUSTY, rows: R, broken: t.state.broken?.why } }

// Waves of chosen periods and heights, each a single clean wave. The core only makes a whole sea, so one of its own waves is picked out by period and the rest left out.
export function regular(waves, opt, m = model()) {
  const make = o => createTurbine(m.ref, { prepared: m.P, TI: 0, shear: 0, dt: .02, ...opt, ...o }), k = 14, seed = make({ Hs: 1, Tp: 10 }).dump().waves[k], kept = waves.map(([T, H]) => { const Tp = 10 * T * seed.w / 2 / Math.PI; return make({ Tp, Hs: H / 2 / seed.a }).dump().waves[k] })
  const t = make({ Hs: 1, Tp: 10 }), d = t.dump(); t.copyFrom({ dump: () => ({ ...d, waves: kept }) }); return t }

if (process.argv[1]?.endsWith('probe.mjs')) { const a = process.argv.slice(3), o = a.length > 1 && a.at(-1).startsWith('{') ? JSON.parse(a.pop()) : {}, n = a.map(Number); let r
  if (process.argv[2] === 'steady') r = steady(n[0], o, { settle: 110, dt: .01 }); else if (process.argv[2] === 'reduce') r = reduce(JSON.parse(fs.readFileSync(process.argv[3])), n[1]); else if (process.argv[2] === 'gusty') r = gusty(JSON.parse(a[0]), o); else if (process.argv[2] === 'gust') r = [false, true].map(hold => gust(...n, o, { hold }))
  else if (process.argv[2] === 'wave') { const { noair, ...q } = o, t = regular([[n[0], n[1]]], { U: 10, dt: .01, ...q }, model(noair ? NOAIR : {})); r = []; while (t.state.time < n[2]) { t.step(.05); const S = t.state; r.push([S.time, t.elevation(0), S.mudFA / 1e6, S.mudSS / 1e6, S.towerBaseFA / 1e6, S.towerBaseSS / 1e6, S.towerTop[0], S.rootFlap[0] / 1e6, S.thrust / 1e6, S.power / 1e6, S.omega * rpm]) } }
  console.log(JSON.stringify(r)) }
