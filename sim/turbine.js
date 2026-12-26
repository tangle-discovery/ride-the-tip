// Coupled model of the IEA 15 MW reference turbine. One file for the page and for the checks.
// Unknowns: 4 bending modes per blade, 2 tower modes fore-aft, 2 side-side, rotor angle (17), plus pitch actuators,
// wake states and the controller. The blades twist under load, but only as fast as the load itself (no torsional mass, so no flutter).
// Left out, and why it matters: flutter, dynamic stall, drivetrain twist, yaw motion, breaking waves. SI units; frames in CONTRACT.md.
import { turbulenceBox, rng } from './wind.js'
import { bladeFE, towerFE, modes, mul, dot, cholesky, solveChol } from './beam.js'
import { createController, surface } from './rosco.js'

const STALL_OK = 0.15 // assumed: a measured rotor was right at 0 and badly wrong at 0.91 (validation/measured/stall.json); the edge lies between and was not measured. Normal running here stays under 0.09
// The blade's own beat in twist is 3.5 a second (from the published stiffness and inertia) and the three blades beat edgewise against a free hub at 3.6. This model has no
// twisting mass, so it must not try to follow anything that fast: the twist answers air, weight and spin, not the blade's own shaking, with this lag.
const TWIST_LAG = 0.1 // assumed, s
const BEND_OK = 0.2 // assumed: beyond a fifth of the blade's length small-bending sums are off by more than a few per cent
const G = 9.81, SEA = 1025, D2R = Math.PI / 180, DEPTH = 30
const lerpT = (xs, ys, x) => { if (x <= xs[0]) return ys[0]; for (let i = 1; i < xs.length; i++) if (x <= xs[i]) return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1]); return ys[ys.length - 1] }

const IEA15 = { blades: 3, hubRad: 3.97, tilt: 6 * D2R, cone: 4 * D2R, overhang: 12.097571763912535, twr2shft: 4.349459414248071, towerTop: 144.386, towerBase: 15, mudline: -30,
  hubMass: 69131, hubIner: 969952, genIner: 1836784, nacMass: 644857 + 28249, nacCM: [-5.125, 0, 4.315], nacYIner: 32929058, yawPitchIner: 1.0e7,
  topInertia: 1.9e8, topOffset: 4.6, rho: 1.225, zetaBlade: 0.0048, zetaTower: 0.01, pitchActuator: 3.14, // actuator rad/s
  strainLimit: 0.00914, towerWallLimit: 183e6, towerWeakAt: 106 } // carbon Xc/E1 of the published material table. The tower's wall buckles 106 m up when that ring carries 183 MNm, safety factors out (analysis/support/gust_buckling.py; lower bound for a welded shell, EN 1993-1-6 constants from memory); the foot would yield later, at 1058. null switches a limit off

// The machine at length scale s, nothing redesigned: sections, walls and laminates x s, tip speed kept, water depth kept.
export function scaleGeom(s, own) { const BASE = { ...IEA15, ...own }, g = { ...BASE }, L = k => { g[k] = BASE[k] * s }; ['hubRad', 'overhang', 'twr2shft', 'topOffset'].forEach(L); g.pitchActuator = BASE.pitchActuator / s; if (BASE.towerWallLimit != null) g.towerWallLimit = BASE.towerWallLimit * s ** 3; g.towerWeakAt = BASE.towerBase + (BASE.towerWeakAt - BASE.towerBase) * s; g.towerTop = BASE.towerBase + (BASE.towerTop - BASE.towerBase) * s
  ;['hubMass', 'nacMass'].forEach(k => { g[k] = BASE[k] * s ** 3 }); ['hubIner', 'genIner', 'nacYIner', 'yawPitchIner', 'topInertia'].forEach(k => { g[k] = BASE[k] * s ** 5 }); g.nacCM = BASE.nacCM.map(x => x * s); g.hubH = g.towerTop + g.twr2shft + g.overhang * Math.sin(g.tilt); return g }
function scaleRef(ref, s) { if (s === 1) return ref
  const c = ref.controller, sc = (a, k) => a.map(x => x * k)
  return { ...ref, aero: { ...ref.aero, rows: ref.aero.rows.map(q => q.map((x, i) => i < 3 || i === 5 ? x * s : x)) }, elastic: { ...ref.elastic, rows: ref.elastic.rows.map(q => [q[0], q[1], q[2], q[3] * s * s, q[4] * s ** 4, q[5] * s ** 4]) }, ...(ref.torsion && { torsion: { ...ref.torsion, rows: ref.torsion.rows.map(q => [q[0], q[1] * s ** 4, q[2] * s]) } }),
    support: { ...ref.support, rows: ref.support.rows.map(q => [q[0] > 15 ? 15 + (q[0] - 15) * s : q[0], q[1] * s, q[2] * s, q[3] * s * s, q[4] * s ** 4]) },
    controller: { ...c, refSpd: c.refSpd / s, vsRefSpd: c.vsRefSpd / s, minSpd: c.minSpd / s, tripSpd: c.tripSpd / s, ratedTq: c.ratedTq * s ** 3, maxTqRate: c.maxTqRate * s * s, maxPitchRate: c.maxPitchRate / s, kp: sc(c.kp, s), vsKP: c.vsKP * s ** 4, vsKI: c.vsKI * s ** 3, lpf: c.lpf / s, weCorner: c.weCorner / s, vsRefCorner: c.vsRefCorner / s, ssCorner: c.ssCorner / s, weJ: c.weJ * s ** 5, weR: c.weR * s, poles: sc(c.poles, 1 / s) } } }

export function prepare(ref0, { scale = 1 } = {}) { // geometry, polars and mode shapes; done once
  const ref = scaleRef(ref0, scale), GEOM = scaleGeom(scale, ref0.geom), // ref.geom overrides hub, tilt, cone, masses: another machine through the same core
     A = ref.aero.rows, E = ref.elastic.rows, n = A.length, col = (R, i) => Float64Array.from(R, q => q[i])
  const r = col(A, 0), pre = col(A, 1), swp = col(A, 2), twist = col(A, 4).map(x => x * D2R), chord = col(A, 5)
  const L = r[n - 1], grid = E.map(q => q[0] * L), at = i => Float64Array.from(r, x => lerpT(grid, E.map(q => q[i]), x))
  const m = at(3), EIf = at(4), EIe = at(5), w = new Float64Array(n)
  for (let i = 0; i < n; i++) w[i] = 0.5 * ((i < n - 1 ? r[i + 1] - r[i] : 0) + (i > 0 ? r[i] - r[i - 1] : 0))
  // polars on a half-degree grid
  const NA = 721, cl = new Float32Array(n * NA), cd = new Float32Array(n * NA), cm = new Float32Array(n * NA)
  for (let i = 0; i < n; i++) { const P = ref.polars[Math.round(A[i][6]) - 1]; let k = 0
    for (let j = 0; j < NA; j++) { const a = -180 + j * 0.5; while (k < P.length - 2 && P[k + 1][0] < a) k++
      const f = Math.min(1, Math.max(0, (a - P[k][0]) / (P[k + 1][0] - P[k][0]))); cl[i * NA + j] = P[k][1] + f * (P[k + 1][1] - P[k][1]); cd[i * NA + j] = P[k][2] + f * (P[k + 1][2] - P[k][2]); cm[i * NA + j] = (P[k][3] ?? 0) + f * ((P[k + 1][3] ?? 0) - (P[k][3] ?? 0)) } }
  // twisting: stiffness, and how far the shear centre lies behind the line where the lift acts
  const Tq = ref.torsion && ref.torsion.rows, GJ = Tq && Float64Array.from(r, x => lerpT(Tq.map(q => q[0] * L), Tq.map(q => q[1]), x)), arm = Tq && Float64Array.from(r, (x, i) => lerpT(Tq.map(q => q[0] * L), Tq.map(q => q[2]), x) - swp[i])
  // Angle where each section stalls: first peak of lift either side of zero. Sections with little lift (the root cylinder) never count.
  const stUp = new Float64Array(n).fill(999), stDn = new Float64Array(n).fill(-999)
  for (let i = 0; i < n; i++) for (const sg of [1, -1]) { let best = 0, at = 0; for (let j = 4; j < 60; j++) { const c = sg * cl[i * NA + 360 + sg * j]; if (c > best) { best = c; at = j / 2 } else if (best > 0 && c < best - 0.02) break } if (best > 0.4) (sg > 0 ? stUp : stDn)[i] = sg * at }
  // section half thickness, for bending strain
  const half = Float64Array.from(A, (q, i) => { const c = ref.airfoils[Math.round(q[6]) - 1].slice(1); let a = -9, b = 9; for (const p of c) { a = Math.max(a, p[1]); b = Math.min(b, p[1]) } return 0.5 * (a - b) * chord[i] })
  const fe = bladeFE(r, m, EIf, EIe, twist), md = modes(fe.K, fe.M, fe.n, 4), nb = 4
  const px = [], py = [], sx = [], sy = []
  for (const q of md) { const tip = Math.hypot(q.v[fe.n - 4], q.v[fe.n - 2]) * Math.sign(Math.abs(q.v[fe.n - 4]) > Math.abs(q.v[fe.n - 2]) ? q.v[fe.n - 4] : q.v[fe.n - 2])
    const g = o => Float64Array.from({ length: n }, (_, i) => i ? q.v[4 * (i - 1) + o] / tip : 0); px.push(g(0)); sx.push(g(1)); py.push(g(2)); sy.push(g(3)) }
  const pack = (a) => { const v = new Float64Array(fe.n); for (let i = 1; i < n; i++) { v[4 * i - 4] = px[a][i]; v[4 * i - 3] = sx[a][i]; v[4 * i - 2] = py[a][i]; v[4 * i - 1] = sy[a][i] } return v }
  const V = [0, 1, 2, 3].map(pack), Kb = [], KgW = [], KgG = [], Cb = []
  const nW = new Float64Array(n), nG = new Float64Array(n); for (let i = n - 2; i >= 0; i--) { const l = r[i + 1] - r[i], mm = 0.5 * (m[i] + m[i + 1]); nG[i] = nG[i + 1] + mm * l; nW[i] = nW[i + 1] + mm * l * (GEOM.hubRad + 0.5 * (r[i] + r[i + 1])) }
  const integ = (N, a, b) => { let s = 0; for (let i = 0; i < n - 1; i++) { const l = r[i + 1] - r[i], NN = 0.5 * (N[i] + N[i + 1]), xa = (px[a][i + 1] - px[a][i]) / l, xb = (px[b][i + 1] - px[b][i]) / l, ya = (py[a][i + 1] - py[a][i]) / l, yb = (py[b][i + 1] - py[b][i]) / l; s += NN * l * (xa * xb + ya * yb) } return s }
  for (let a = 0; a < nb; a++) for (let b = 0; b < nb; b++) { const k = dot(V[a], mul(fe.K, fe.n, V[b])); Kb.push(a === b ? k : 0); KgW.push(integ(nW, a, b)); KgG.push(integ(nG, a, b)); Cb.push(a === b ? 2 * GEOM.zetaBlade * k / md[a].w : 0) }
  // a blade built with a forward curve is pulled straight by its own spin and weight: axial pull times the slope of that curve
  const pull = (N, a) => { let s = 0; for (let i = 0; i < n - 1; i++) s += 0.5 * (N[i] + N[i + 1]) * (px[a][i + 1] - px[a][i]) * (pre[i + 1] - pre[i]) / (r[i + 1] - r[i]); return s }, PW = [0, 1, 2, 3].map(a => pull(nW, a)), PG = [0, 1, 2, 3].map(a => pull(nG, a))
  // tower and pile above the mudline, clamped there as in the published OpenFAST deck; water moves with the pile
  const S = ref.support.rows.filter(q => q[0] >= GEOM.mudline - 5e-4), zs = [], mt = [], EIt = [], od = []
  for (let i = 0; i < S.length - 1; i++) { const a = S[i], b = S[i + 1], l = b[0] - a[0]; if (l < 0.01) continue; const k = 4; for (let j = 0; j < k; j++) { const f = (j + 0.5) / k, d = a[1] + f * (b[1] - a[1]); zs.push(a[0] + l * j / k); od.push(d)
    const wet = a[0] + l * f < 0 ? 2 * SEA * Math.PI * d * d / 4 : 0; mt.push(a[3] + f * (b[3] - a[3]) + wet); EIt.push(a[4] + f * (b[4] - a[4])) } }
  zs.push(GEOM.towerTop); od.push(S[S.length - 1][1])
  const bladeMass = m.reduce((s, x, i) => s + x * w[i], 0), rna = GEOM.nacMass + GEOM.hubMass + GEOM.blades * bladeMass
  const ax = []; { let N = -rna * G; for (let e = mt.length - 1; e >= 0; e--) { ax[e] = N; const dry = zs[e] < 0 ? mt[e] - 2 * SEA * Math.PI * od[e] ** 2 / 4 : mt[e]; N -= dry * G * (zs[e + 1] - zs[e]) } }
  const tf = towerFE(zs, mt, EIt, { topMass: rna, topOffset: GEOM.topOffset, topInertia: GEOM.topInertia, axial: ax }), tm = modes(tf.K, tf.M, tf.n, 2)
  const bare = towerFE(zs, mt, EIt, {}); const nz = zs.length, tphi = [], tslp = []
  for (const q of tm) { const T = q.v[tf.n - 2]; tphi.push(Float64Array.from({ length: nz }, (_, i) => i ? q.v[2 * i - 2] / T : 0)); tslp.push(Float64Array.from({ length: nz }, (_, i) => i ? q.v[2 * i - 1] / T : 0)) }
  const TV = tm.map(q => q.v.map(x => x / q.v[tf.n - 2])), Mt = [], Kt = [], Ct = []
  for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) { Mt.push(dot(TV[a], mul(bare.M, tf.n, TV[b]))); Kt.push(a === b ? dot(TV[a], mul(tf.K, tf.n, TV[a])) : 0); }
  // Damping as the published deck has it: 1 % of critical on the bare tower above its foot, nothing in the pile. Soil and water would add some.
  { const k0 = zs.findIndex(z => z >= GEOM.towerBase - 1e-6), up = towerFE(zs.slice(k0), mt.slice(k0), EIt.slice(k0), {}), um = modes(up.K, up.M, up.n, 2), bend = (a, b) => { let s = 0; for (let e = k0; e < nz - 1; e++) { const l = zs[e + 1] - zs[e], c = (q, x) => { const f = tphi[q], g = tslp[q]; return (f[e] * (-6 + 12 * x) + g[e] * l * (-4 + 6 * x) + f[e + 1] * (6 - 12 * x) + g[e + 1] * l * (-2 + 6 * x)) / l ** 2 }; for (const x of [0.5 - 0.5 / Math.sqrt(3), 0.5 + 0.5 / Math.sqrt(3)]) s += EIt[e] * l / 2 * c(a, x) * c(b, x) } return s }
    for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) Ct.push(2 * GEOM.zetaTower * bend(a, b) / Math.sqrt(um[a].w * um[b].w)) }
  // bending at height z0, read at the foot of the element that begins there. The published table begins its cans 1 mm above the round figure (106.001), hence the 2 mm: without them the element below was taken, and the ring at 106 m read at 102.75 m
  const curv = (z0) => { let e = 0; while (zs[e + 1] <= z0 + 2e-3) e++; const l = zs[e + 1] - zs[e]; return [0, 1].map(a => EIt[e] * (-6 * tphi[a][e] / l ** 2 + 6 * tphi[a][e + 1] / l ** 2 - 4 * tslp[a][e] / l - 2 * tslp[a][e + 1] / l)) }
  // Two shapes carry the tower's motion well but not every load's bending: a wave on the pile, or a twist at the top, bends the steel in ways they cannot show.
  // rest(z0) is what is missing: bending at height z0 from a unit push (even) or unit moment (odd) at every node, exact static answer less what the two shapes give.
  const Lt = cholesky(tf.K, tf.n), rest = (z0, md) => { let e = 0; while (zs[e + 1] <= z0 + 2e-3) e++; const l = zs[e + 1] - zs[e], c = new Float64Array(tf.n), put = (i, x) => { if (i >= 0) c[i] += x * EIt[e] }
    put(2 * e - 2, -6 / l ** 2); put(2 * e - 1, -4 / l); put(2 * e, 6 / l ** 2); put(2 * e + 1, -2 / l); const y = solveChol(Lt, tf.n, c); for (let i = 0; i < tf.n; i++) for (let a = 0; a < 2; a++) y[i] -= md[a] / Kt[3 * a] * TV[a][i]; return y }
  const mBase = curv(GEOM.towerBase), mMud = curv(GEOM.mudline), mWeak = curv(GEOM.towerWeakAt ?? GEOM.towerBase), rBase = rest(GEOM.towerBase, mBase), rMud = rest(GEOM.mudline, mMud), rWeak = rest(GEOM.towerWeakAt ?? GEOM.towerBase, mWeak)
  // Every ring of the tower where a can begins: what it carries before its wall buckles, from its own width and wall (rows: mm) and the weight standing on it. EN 1993-1-6 annex D, class B, no safety factors;
  // constants from memory, the same sum as analysis/support/strength.py (ec3). GEOM.ringCheck makes the core stop at the first ring that gives way instead of at towerWallLimit.
  const buckles = (D, t, N, FY = 345e6) => { const R = (D - t) / 2, cr = 0.605 * 200e9 * t / R, al = 0.62 / (1 + 1.91 * (Math.sqrt(R / t) / 25) ** 1.44), la = Math.sqrt(FY / cr), lp = Math.sqrt(al / 0.4), k = la <= 0.2 ? 1 : la < lp ? 1 - 0.6 * (la - 0.2) / (lp - 0.2) : al / la ** 2
    return (k * FY - N / (Math.PI * t * (D - t))) * Math.PI / 32 * (D ** 4 - (D - 2 * t) ** 4) / D }
  const rings = S.filter((q, i) => q[0] >= GEOM.towerBase - 1e-6 && i < S.length - 1 && S[i + 1][0] - q[0] > 0.01).map(q => { let e = 0; while (zs[e + 1] <= q[0] + 1e-6) e++; const m = curv(q[0]); const t = q[2] / 1e3; return { z: q[0], D: q[1], t, N: -ax[e], limit: buckles(q[1], t, -ax[e]), m, rest: rest(q[0], m) } })
  const flat = a => { const f = new Float64Array(nb * n); a.forEach((x, k) => f.set(x, k * n)); return f }
  return { wr: r.reduce((s, x, i) => s + x * w[i], 0), PX: flat(px), PY: flat(py), scale, g: GEOM, n, nb, L, r, w, stUp, stDn, pre, swp, twist, chord, m, EIf, EIe, half, NA, cl, cd, cm, GJ, arm, PW, PG, px, py, Kb, Cb, KgW, KgG, modesBlade: md.map(q => q.f), modesTower: tm.map(q => q.f), bladeMass, rna,
    zs, od, tphi, tslp, Mt, Kt, Ct, mBase, mMud, mWeak, rBase, rMud, rWeak, rings, R: GEOM.hubRad + L, ctl: ref.controller }
}

// MacCamy and Fuchs (1954): a wide pile scatters short waves. Inertia coefficient against k times radius; 2 for long waves.
export function maccamyFuchs(x) { if (x < 0.02) return 2
  const h = x / 2, q = -h * h, lg = Math.log(h) + 0.5772156649015329; let a = 1, b = h, j0 = 0, j1 = 0, s0 = 0, s1 = 0, H = 0
  for (let m = 0; m < 40; m++) { j0 += a; j1 += b; s0 += a * H; s1 += b * (H + H + 1 / (m + 1)); H += 1 / (m + 1); a *= q / ((m + 1) ** 2); b *= q / ((m + 1) * (m + 2)) }
  const y0 = 2 / Math.PI * (lg * j0 - s0), y1 = -2 / (Math.PI * x) + (2 * lg * j1 - s1) / Math.PI
  return 4 / (Math.PI * x * x * Math.hypot(j0 - j1 / x, y0 - y1 / x)) }
const NUM = ['U', 'TI', 'shear', 'Hs', 'Tp', 'seed', 'yawError', 'waveDir', 'torqueScale', 'dt', 'pitch0', 'omega0', 'azimuth0', 'carry']
function check(p) { for (const k of NUM) if (p[k] != null || (k in p && (k === 'U' || k === 'dt'))) if (typeof p[k] !== 'number' || !Number.isFinite(p[k])) throw new TypeError(`${k} must be a number, got ${JSON.stringify(p[k])}`)
  for (const x of [].concat(p.pitchCmd ?? [])) if (typeof x !== 'number' || !Number.isFinite(x)) throw new TypeError(`pitchCmd must be an angle in radians, got ${JSON.stringify(p.pitchCmd)}`)
  if (p.Hs > 0 && p.Tp != null && !(p.Tp > 0.5)) throw new RangeError('Tp, the wave period, must be above half a second'); if (p.dt != null && !(p.dt > 0 && p.dt <= 0.05)) throw new RangeError('dt must lie between 0 and 0.05 s'); if (p.gust && !Number.isFinite(p.gust.A)) throw new TypeError('gust needs a height A in m/s') }
export { IEA15 as GEOM }
export function createTurbine(ref, opt = {}) {
  const P = opt.prepared || prepare(ref, { scale: opt.scale || 1 }), GEOM = P.g, HH = GEOM.hubH, { n, nb } = P, B = GEOM.blades, N = B * nb + 5, IT = B * nb, IP = N - 1
  const o = { U: 10, TI: 0.14, shear: 0.14, Hs: 1.5, Tp: 7, seed: 1, mode: 'auto', yawError: 0, waveDir: 0, pitchCmd: null, torqueScale: 1, gridLost: false, protect: true, gravity: true, rigid: false, carry: null, torsion: true, straighten: true, dt: 0.01, ...opt }; check(o)
  // carry: speed at which the gusts travel, m/s; null means U. Another code may carry its box at the wind of another height.
  let box = o.box || (o.TI > 0 ? turbulenceBox({ seed: o.seed, ...(o.boxSize || {}) }) : null)
  const c0 = Math.cos(GEOM.tilt), s0 = Math.sin(GEOM.tilt), nx = c0, nz = -s0, cb = Math.cos(GEOM.cone), sb = Math.sin(GEOM.cone)
  const apex = [-GEOM.overhang * c0, 0, GEOM.twr2shft + GEOM.overhang * s0], q = new Float64Array(N), v = new Float64Array(N), acc = new Float64Array(N)
  const M = new Float64Array(N * N), F = new Float64Array(N), wn = new Float64Array(B * n), wt = new Float64Array(B * n), wi = new Float64Array(2 * B * n), qsn = new Float64Array(2 * B * n)
  const pos = new Float64Array(3 * B * n), fa = new Float64Array(3 * B * n), J = new Float64Array(3 * (nb + 5)), bias = new Float64Array(3 * B * n), rel = new Float64Array(3 * B * n), lean = new Float64Array(2), tmp = [0, 0, 0], ixs = new Int32Array(nb + 5), stall = new Float64Array(B), tw = new Float64Array(B * n), mz = new Float64Array(B * n), sc = new Float64Array(3 * n), twists = !!P.GJ && o.torsion && !o.rigid
  const PX = P.PX, PY = P.PY, mW = Float64Array.from(P.m, (x, k) => x * P.w[k]), prof = new Float64Array(1025); let profA = NaN
  const shearAt = h => { if (profA !== o.shear) { profA = o.shear; for (let k = 0; k <= 1024; k++) prof[k] = Math.pow(Math.max(1, k * 0.5) / HH, o.shear) } const x = h * 2; if (x < 40 || x >= 1023) return Math.pow(h / HH, o.shear); const k = x | 0; return prof[k] + (x - k) * (prof[k + 1] - prof[k]) }
  const per = x => Array(B).fill(x), pit = per(0), pr = per(0), log = []; let why = o.U > 25 ? 'wind' : '', time = 0, adv = 0, Tq = 0, gust = null, stopped = false, Um = o.U, alarm = 0, tpass = per(99), lastPass = 99, first = true
  const C = createController(P.ctl), ask = [0, 0]; let wx = 1, wy = 0, waves = []; const NW = 36
  const RST = [P.rBase, P.rMud, P.rWeak, ...P.rings.map(q => q.rest)], TOP = P.rBase.length, atTop = new Float64Array(4) // push x, moment x, push y, moment y handed to the tower's top
  const sea = () => { waves = []; wx = o.waveDir ? Math.cos(o.waveDir) : 1; wy = o.waveDir ? Math.sin(o.waveDir) : 0; if (!(o.Hs > 0) || GEOM.mudline >= 0) return; const r = rng(o.seed + 77), fp = 1 / o.Tp, gam = 3.3; let S = [], m0 = 0
    for (let i = 0; i < NW; i++) { const f = fp * (0.55 + 2.4 * (i + 0.1 + 0.8 * r()) / NW), df = fp * 2.4 / NW, sg = f <= fp ? 0.07 : 0.09, e = Math.exp(-((f - fp) ** 2) / (2 * sg * sg * fp * fp)); const s = f ** -5 * Math.exp(-1.25 * (f / fp) ** -4) * gam ** e; S.push([f, s * df]); m0 += s * df }
    for (const [f, s] of S) { const w = 2 * Math.PI * f; let k = w * w / G; for (let i = 0; i < 40; i++) k = w * w / (G * Math.tanh(k * DEPTH)); const a = Math.sqrt(2 * s * (o.Hs / 4) ** 2 / m0)
      // inertia force on the pile (Morison with the MacCamy-Fuchs coefficient), projected on the two modes
      const g = [0, 0], h = RST.map(() => 0); for (let e = 0; e < P.zs.length - 1 && P.zs[e] < 0; e++) { const z = 0.5 * (P.zs[e] + P.zs[e + 1]), l = P.zs[e + 1] - P.zs[e], A = maccamyFuchs(k * P.od[e] / 2) * SEA * Math.PI * P.od[e] ** 2 / 4 * a * w * w * Math.cosh(k * (z + DEPTH)) / Math.sinh(k * DEPTH) * l; for (let j = 0; j < 2; j++) g[j] += A * 0.5 * (P.tphi[j][e] + P.tphi[j][e + 1]); RST.forEach((R, j) => { h[j] += A * 0.5 * ((e ? R[2 * e - 2] : 0) + R[2 * e]) }) }
      waves.push({ a, w, k, p: 2 * Math.PI * r(), g, h }) } }
  sea()
  const eog = (tt) => { if (!gust) return 0; const s = tt - gust.t0; if (s <= 0 || s >= gust.T) return 0; if (gust.w) { const x = s / gust.T * (gust.w.length - 1), i = x | 0; return gust.w[i] + (x - i) * (gust.w[Math.min(i + 1, gust.w.length - 1)] - gust.w[i]) } return -0.37 * gust.A * Math.sin(3 * Math.PI * s / gust.T) * (1 - Math.cos(2 * Math.PI * s / gust.T)) }
  const field = (x, y, z, tt, out) => { const h = Math.max(1, z), mean = (o.U + eog(tt - x / Math.max(o.U, 1))) * shearAt(h), sg = o.TI * o.U
    if (box && sg > 0) { box.sample(adv + (o.carry ?? o.U) * (tt - time) - x, y, h, out); out[0] = mean + sg * out[0]; out[1] *= sg; out[2] *= sg } else { out[0] = mean; out[1] = 0; out[2] = 0 }
    if (o.yawError) { const c = Math.cos(o.yawError), s = Math.sin(o.yawError), a = out[0], b = out[1]; out[0] = a * c - b * s; out[1] = a * s + b * c } return out }
  const S = { time: 0, azimuth: 0, omega: 0, pitch: pit, pitchRate: 0, torque: 0, power: 0, thrust: 0, windHub: o.U, towerTop: [0, 0], towerBaseM: 0, mudM: 0, rootFlap: per(0), rootEdge: per(0), tip: per(0).map(() => ({ flap: 0, edge: 0, speed: 0, clearance: 99 })), strain: 0, aeroTorque: 0, minClearance: 99, stopped: false, modelValid: true, invalid: null, stalled: 0, twist: per(0), broken: null, ringUse: 0, ringAt: 0, ringM: P.rings.map(() => 0), ringFA: P.rings.map(() => 0), ringSS: P.rings.map(() => 0) }
  const axes = Array.from({ length: B }, () => new Float64Array(12)) // per blade: ex, ey, ez, er
  const say = s => { log.push({ t: +time.toFixed(2), text: s }); if (log.length > 200) log.shift() }
  // Rated line of the published control: start near equilibrium so nothing is thrown at the first instant.
  { const u = Math.max(3, Math.min(25, o.U)), c = P.ctl; v[IP] = Math.max(c.minSpd, Math.min(c.refSpd, c.tsr * u / P.R)); const th = u <= 10.6 ? lerpT(c.psU, c.psPitch, u) : lerpT([10.6, 11.5, 12.26, 14.1, 16.2, 18.4, 20.8, 23.3, 25], [0, 0.081, 0.118, 0.177, 0.23, 0.279, 0.325, 0.37, 0.4], u)
    if (o.pitch0 != null) o.pitchStart = o.pitch0; pit.fill(o.pitchStart ?? th); if (o.omega0 != null) v[IP] = o.omega0; if (o.U > 25 && o.mode === 'auto') { pit.fill(Math.PI / 2); v[IP] = 0.02; stopped = true }
    Tq = stopped ? 0 : Math.min(c.ratedTq, 0.5 * GEOM.rho * Math.PI * P.R ** 2 * u ** 3 * Math.max(0, surface(c.cpTable, pit[0] / D2R, v[IP] * P.R / u)) / Math.max(v[IP], 0.1)); C.start(v[IP], pit[0], Tq, u); q[IP] = o.azimuth0 || 0 }

  function element(b, i, Vn, Vt, th, rad, k, dt) { // lift, drag and the wake that answers them
    const j = b * n + i, un = Vn + wn[j], ut = Vt + wt[j], W2 = un * un + ut * ut, phi = Math.atan2(un, ut); let al = (phi - th) / D2R; al -= 360 * Math.floor((al + 180) / 360)
    if (al > P.stUp[i] || al < P.stDn[i]) stall[b] += P.w[i] * P.r[i]
    const x = (al + 180) * 2, i0 = Math.min(P.NA - 2, x | 0), f = x - i0, o0 = i * P.NA + i0, cl = P.cl[o0] + f * (P.cl[o0 + 1] - P.cl[o0]), cd = P.cd[o0] + f * (P.cd[o0 + 1] - P.cd[o0]), qd = 0.5 * GEOM.rho * W2 * P.chord[i], cp = Math.cos(phi), sp = Math.sin(phi)
    out.n = qd * (cl * cp + cd * sp); out.t = qd * (cd * cp - cl * sp); if (twists) mz[j] = qd * P.chord[i] * (P.cm[o0] + f * (P.cm[o0 + 1] - P.cm[o0])) * P.w[i]
    const V0 = Math.max(0.5, Math.abs(Vn)), sf = Math.max(1e-3, Math.abs(sp)), Rr = P.R * cb
    const ft = 2 / Math.PI * Math.acos(Math.min(1, Math.exp(-0.5 * B * Math.max(1e-4, Rr - rad) / (rad * sf)))), fh = 2 / Math.PI * Math.acos(Math.min(1, Math.exp(-0.5 * B * Math.max(1e-4, rad - GEOM.hubRad) / (GEOM.hubRad * sf)))), Fl = Math.max(0.02, ft * fh)
    const a = Math.min(0.95, Math.max(-0.5, -wn[j] / V0)), fg = a <= 1 / 3 ? 1 : 0.25 * (5 - 3 * a), Vp = Math.max(0.2 * V0, Math.abs(V0 + fg * wn[j])), kk = B / (4 * Math.PI * GEOM.rho * rad * Fl * Vp)
    const qn = Math.max(-0.95 * V0, Math.min(0.5 * V0, -kk * out.n)), qt = Math.max(-0.5 * Math.abs(Vt), Math.min(0.5 * Math.abs(Vt) + 1, -kk * out.t))
    if (k === 0) { wn[j] += 0.12 * (qn - wn[j]); wt[j] += 0.12 * (qt - wt[j]); wi[j] = wi[j + B * n] = 0; return }
    // dynamic wake, Øye's two filters
    const t1 = 1.1 / (1 - 1.3 * Math.min(0.5, Math.max(0, a))) * P.R / V0, t2 = (0.39 - 0.26 * (rad / P.R) ** 2) * t1
    for (let c = 0; c < 2; c++) { const jj = j + c * B * n, y = c ? qt : qn, w = c ? wt : wn, H = y + 0.6 * t1 * (y - qsn[jj]) / dt; if (first) { wi[jj] = w[j]; qsn[jj] = y; continue } qsn[jj] = y; wi[jj] = H + (wi[jj] - H) * Math.exp(-dt / t1); w[j] = wi[jj] + (w[j] - wi[jj]) * Math.exp(-dt / t2) }
  }
  const out = { n: 0, t: 0 }

  function loads(dt, wake) { // kinematics, wind, forces, mass matrix
    M.fill(0); F.fill(0); stall.fill(0); atTop.fill(0); let thrust = 0, tq = 0
    const top = [q[IT] + q[IT + 1], q[IT + 2] + q[IT + 3]], sl = P.tslp.map(s => s[s.length - 1]), ry = q[IT] * sl[0] + q[IT + 1] * sl[1], rx = -(q[IT + 2] * sl[0] + q[IT + 3] * sl[1])
    const vy = v[IT] * sl[0] + v[IT + 1] * sl[1], vx = -(v[IT + 2] * sl[0] + v[IT + 3] * sl[1]), vtx = v[IT] + v[IT + 1], vty = v[IT + 2] + v[IT + 3], om = v[IP]
    lean[0] = sl[0]; lean[1] = sl[1]
    const Ox = om * nx + vx, Oy = vy, Oz = om * nz, gx = vy * om * nz, gy = -vx * om * nz, gz = -vy * om * nx // rate of the shaft direction x spin
    for (let b = 0; b < B; b++) {
      const psi = q[IP] + b * 2 * Math.PI / B, c = Math.cos(psi), s = Math.sin(psi), e = axes[b], erx = c * s0, ery = -s, erz = c * c0, etx = -s * s0, ety = -c, etz = -s * c0
      e[0] = cb * nx + sb * erx; e[1] = sb * ery; e[2] = cb * nz + sb * erz; e[3] = -etx; e[4] = -ety; e[5] = -etz; e[6] = cb * erx - sb * nx; e[7] = cb * ery; e[8] = cb * erz - sb * nz; e[9] = erx; e[10] = ery; e[11] = erz
      const cp = Math.cos(pit[b]), sp = Math.sin(pit[b]), Xx = cp * e[0] - sp * e[3], Xy = cp * e[1] - sp * e[4], Xz = cp * e[2] - sp * e[5], Yx = sp * e[0] + cp * e[3], Yy = sp * e[1] + cp * e[4], Yz = sp * e[2] + cp * e[5]
      for (let i = 0; i < n; i++) {
        let dx = P.pre[i], dy = P.swp[i], ux = 0, uy = 0
        for (let a = 0; a < nb; a++) { const qa = q[b * nb + a], va = v[b * nb + a]; dx += qa * PX[a * n + i]; dy += qa * PY[a * n + i]; ux += va * PX[a * n + i]; uy += va * PY[a * n + i] }
        const z = GEOM.hubRad + P.r[i], Ux = z * e[6] + dx * Xx + dy * Yx, Uy = z * e[7] + dx * Xy + dy * Yy, Uz = z * e[8] + dx * Xz + dy * Yz
        const vrx = ux * Xx + uy * Yx, vry = ux * Xy + uy * Yy, vrz = ux * Xz + uy * Yz, sX = apex[0] + Ux, sY = Uy, sZ = apex[2] + Uz, p = 3 * (b * n + i)
        pos[p] = top[0] + sX + ry * sZ; pos[p + 1] = top[1] + sY - rx * sZ; pos[p + 2] = GEOM.towerTop + sZ - ry * sX + rx * sY
        const wxu = Oy * Uz - Oz * Uy, wyu = Oz * Ux - Ox * Uz, wzu = Ox * Uy - Oy * Ux
        const bx = Oy * wzu - Oz * wyu + 2 * (Oy * vrz - Oz * vry) + gy * Uz - gz * Uy, by = Oz * wxu - Ox * wzu + 2 * (Oz * vrx - Ox * vrz) + gz * Ux - gx * Uz, bz = Ox * wyu - Oy * wxu + 2 * (Ox * vry - Oy * vrx) + gx * Uy - gy * Ux
        bias[p] = bx; bias[p + 1] = by; bias[p + 2] = bz; rel[p] = sX; rel[p + 1] = sY; rel[p + 2] = sZ
        const Vx = vtx + (vy * sZ) + om * (-nz * Uy) + vrx, Vy = vty + (-vx * sZ) + om * (nz * Ux - nx * Uz) + vry, Vz = (vx * sY - vy * sX) + om * nx * Uy + vrz
        // wind here, with the tower standing in it
        field(pos[p], pos[p + 1], pos[p + 2], time, tmp)
        if (pos[p + 2] < GEOM.towerTop) { const D = lerpT(P.zs, P.od, pos[p + 2]) / 2, X = (pos[p] - top[0]) / D, Y = (pos[p + 1] - top[1]) / D, r2 = X * X + Y * Y; if (r2 > 1) { tmp[1] -= 2 * X * Y / (r2 * r2) * tmp[0]; tmp[0] *= 1 - (X * X - Y * Y) / (r2 * r2) } } // air parting round the tower: slower ahead of it, and sideways
        const wx = tmp[0] - Vx, wy = tmp[1] - Vy, wz = tmp[2] - Vz, Vn = wx * e[0] + wy * e[1] + wz * e[2], Vt = wx * e[3] + wy * e[4] + wz * e[5], rad = z * cb + (P.pre[i] * sb)
        element(b, i, Vn, Vt, P.twist[i] + pit[b] - tw[b * n + i], rad, wake, dt)
        const fx = (out.n * e[0] + out.t * e[3]) * P.w[i], fy = (out.n * e[1] + out.t * e[4]) * P.w[i], fz = (out.n * e[2] + out.t * e[5]) * P.w[i], mm = mW[i]
        fa[p] = fx; fa[p + 1] = fy; fa[p + 2] = fz; thrust += fx * nx + fz * nz; tq += nx * (Uy * fz - Uz * fy) + nz * (Ux * fy - Uy * fx)
        const Fx = fx - mm * bx, Fy = fy - mm * by, Fz = fz - mm * (bz + (o.gravity ? G : 0))
        atTop[0] += Fx; atTop[1] += sZ * Fx - sX * Fz; atTop[2] += Fy; atTop[3] += sZ * Fy - sY * Fz
        for (let a = 0; a < nb; a++) { const k = 3 * a, f1 = PX[a * n + i], f2 = PY[a * n + i]; J[k] = f1 * Xx + f2 * Yx; J[k + 1] = f1 * Xy + f2 * Yy; J[k + 2] = f1 * Xz + f2 * Yz; ixs[a] = b * nb + a }
        for (let a = 0; a < 2; a++) { let k = 3 * (nb + a); J[k] = 1 + sl[a] * sZ; J[k + 1] = 0; J[k + 2] = -sl[a] * sX; ixs[nb + a] = IT + a; k = 3 * (nb + 2 + a); J[k] = 0; J[k + 1] = 1 + sl[a] * sZ; J[k + 2] = -sl[a] * sY; ixs[nb + 2 + a] = IT + 2 + a }
        { const k = 3 * (nb + 4); J[k] = -nz * Uy; J[k + 1] = nz * Ux - nx * Uz; J[k + 2] = nx * Uy; ixs[nb + 4] = IP }
        for (let a = 0; a < nb + 5; a++) { const A = ixs[a], j0 = J[3 * a], j1 = J[3 * a + 1], j2 = J[3 * a + 2]; F[A] += j0 * Fx + j1 * Fy + j2 * Fz; for (let d = 0; d <= a; d++) { const B = ixs[d]; M[A * N + B] += mm * (j0 * J[3 * d] + j1 * J[3 * d + 1] + j2 * J[3 * d + 2]) } }
      }
      const gzl = o.gravity ? -G * e[8] : 0
      for (let a = 0; a < nb; a++) { let s1 = 0; for (let d = 0; d < nb; d++) s1 += (P.Kb[a * nb + d] + om * om * P.KgW[a * nb + d] + gzl * P.KgG[a * nb + d]) * q[b * nb + d] + P.Cb[a * nb + d] * v[b * nb + d]; if (o.straighten) s1 += om * om * P.PW[a] + gzl * P.PG[a]; F[b * nb + a] -= s1 }
    }
    // tower, nacelle, hub
    for (let d = 0; d < 2; d++) for (let a = 0; a < 2; a++) { const A = IT + 2 * d + a; let w = 0; for (let b = 0; b < 2; b++) { const B = IT + 2 * d + b; M[A * N + B] += P.Mt[2 * a + b]
      M[A * N + B] += GEOM.nacMass * (1 + sl[a] * GEOM.nacCM[2]) * (1 + sl[b] * GEOM.nacCM[2]) + GEOM.hubMass * (1 + sl[a] * apex[2]) * (1 + sl[b] * apex[2]) + sl[a] * sl[b] * (GEOM.yawPitchIner + (d ? 0 : GEOM.nacMass * GEOM.nacCM[0] ** 2 + GEOM.hubMass * apex[0] ** 2))
      w += P.Kt[2 * a + b] * q[B] + P.Ct[2 * a + b] * v[B] } F[A] -= w
      if (!d) F[A] += G * sl[a] * (GEOM.nacMass * GEOM.nacCM[0] + GEOM.hubMass * apex[0]) // weight ahead of the tower leans it into the wind
      { const k = d ? wy : wx; if (k) for (const u of waves) F[A] += k * u.g[a] * Math.sin(u.p - u.w * time) } }  // the rotor angle is relative to the nacelle, so generator torque does no work on the tower
    atTop[1] += G * (GEOM.nacMass * GEOM.nacCM[0] + GEOM.hubMass * apex[0])
    if (o.Utower !== false) for (let e = 0; e < P.zs.length - 1; e++) if (P.zs[e] > 0) { const z = 0.5 * (P.zs[e] + P.zs[e + 1]), u = o.U * Math.pow(z / HH, o.shear), f = 0.5 * GEOM.rho * 0.5 * P.od[e] * u * u * (P.zs[e + 1] - P.zs[e]); for (let a = 0; a < 2; a++) F[IT + a] += f * 0.5 * (P.tphi[a][e] + P.tphi[a][e + 1]) }
    M[IP * N + IP] += GEOM.hubIner + GEOM.genIner; F[IP] -= Tq * Math.max(0, Math.min(1, v[IP] / 0.02)) // a generator can stop a rotor, not drive it backwards
    S.thrust = thrust; S.aeroTorque = tq
  }

  function solve() { // Cholesky on the lower triangle, in place
    for (let j = 0; j < N; j++) { let d = M[j * N + j]; for (let k = 0; k < j; k++) d -= M[j * N + k] ** 2; d = Math.sqrt(d); M[j * N + j] = d; for (let i = j + 1; i < N; i++) { let s = M[i * N + j]; for (let k = 0; k < j; k++) s -= M[i * N + k] * M[j * N + k]; M[i * N + j] = s / d } }
    for (let i = 0; i < N; i++) { let s = F[i]; for (let k = 0; k < i; k++) s -= M[i * N + k] * acc[k]; acc[i] = s / M[i * N + i] }
    for (let i = N - 1; i >= 0; i--) { let s = acc[i]; for (let k = i + 1; k < N; k++) s -= M[k * N + i] * acc[k]; acc[i] = s / M[i * N + i] }
  }

  function control(dt) {
    const c = P.ctl; field(apex[0], 0, HH, time, tmp); S.windHub = tmp[0]; Um += (S.windHub - Um) * dt / 30
    C.step(dt, v[IP], pit[0], S.windHub, ask); S.windEst = C.wind; S.pitchFloor = C.minPitch; const wf = C.speed // the controller is not told the wind on the rotor; it infers it
    const wa = GEOM.pitchActuator; let cmd, tref = 0, rate = c.maxPitchRate
    if (!stopped && o.mode === 'auto' && o.protect) { if (wf > c.tripSpd) { stopped = true; why = 'speed'; say(`Over-speed trip at ${(wf * 30 / Math.PI).toFixed(2)} rpm: blades to feather`) } else if (o.gridLost) { stopped = true; why = 'grid'; say('Grid lost: no torque to hold the rotor, blades to feather') } else if (Um > 25) { stopped = true; why = 'wind'; say('Mean wind above 25 m/s: blades to feather') } }
    if (stopped && o.mode === 'auto' && !o.gridLost && Um < 22 && wf < 0.4) { stopped = false; C.take(pit[0], 0); say(why === 'wind' ? 'Wind back under 22 m/s: restarting' : 'Restarting') }
    if (o.mode === 'feather' || (stopped && o.mode === 'auto')) { cmd = Math.PI / 2; C.take(pit[0], 0) }
    else { cmd = ask[0]; tref = ask[1]; if (o.mode === 'manual' && o.pitchCmd != null) { cmd = Array.isArray(o.pitchCmd) ? o.pitchCmd : Math.max(-0.5, Math.min(1.66, o.pitchCmd)); C.take(pit[0], tref) } }
    if (o.gridLost) tref = 0; tref *= o.torqueScale
    if (o.gridLost) Tq = 0; else Tq += Math.max(-c.maxTqRate * dt, Math.min(c.maxTqRate * dt, tref - Tq))
    if (o.fixed) return
    for (let b = 0; b < B; b++) { if (o.stuck === b) { pr[b] = 0; continue } const t = Array.isArray(cmd) ? cmd[b] : cmd, ac = wa * wa * (t - pit[b]) - 2 * 0.707 * wa * pr[b]; pr[b] = Math.max(-rate, Math.min(rate, pr[b] + ac * dt)); pit[b] += pr[b] * dt }
    S.pitchRate = pr[0]
  }

  const sw = new Float64Array(3), sway = p => { // what a point of a blade is dragged along with when the tower's top moves and nods and the rotor speeds up: the blade's mass resists that too
    const spin = acc[IP], ary = acc[IT] * lean[0] + acc[IT + 1] * lean[1], arx = -(acc[IT + 2] * lean[0] + acc[IT + 3] * lean[1]), X = rel[p], Y = rel[p + 1], Z = rel[p + 2]
    sw[0] = acc[IT] + acc[IT + 1] + ary * Z - spin * nz * Y; sw[1] = acc[IT + 2] + acc[IT + 3] - arx * Z + spin * (nz * (X - apex[0]) - nx * (Z - apex[2])); sw[2] = arx * Y - ary * X + spin * nx * Y }
  const Tz = new Float64Array(n)
  function sense() { // reactions, strain, clearance; breaking
    let strain = 0, where = 0, turn = 0
    for (let b = 0; b < B; b++) {
      const e = axes[b], cp = Math.cos(pit[b]), sp = Math.sin(pit[b]); let mx = 0, my = 0, Mz = 0, sfx = 0, sfy = 0, sfz = 0, px = 0, py = 0, pz = 0, cl = 99, aero = 0, qx = 0, qy = 0, qz = 0, hx = 0, hy = 0, hz = 0
      if (twists) for (let i = 0; i < n; i++) { const p = 3 * (b * n + i), t = P.twist[i] + pit[b], c = Math.cos(t) * P.arm[i], s = Math.sin(t) * P.arm[i]; sc[3 * i] = pos[p] + s * e[0] + c * e[3]; sc[3 * i + 1] = pos[p + 1] + s * e[1] + c * e[4]; sc[3 * i + 2] = pos[p + 2] + s * e[2] + c * e[5] }
      for (let i = n - 1; i >= 0; i--) {
        const p = 3 * (b * n + i); if (i < n - 1) { const ax = px - pos[p], ay = py - pos[p + 1], az = pz - pos[p + 2]; mx += ay * sfz - az * sfy; my += az * sfx - ax * sfz; Mz += ax * sfy - ay * sfx }
        px = pos[p]; py = pos[p + 1]; pz = pos[p + 2]
        if (twists) { // moment about the shear centre, along the bent blade: positive turns the nose up, into more lift. Air, weight and spin only (see TWIST_LAG)
          if (i < n - 1) { const ax = pos[p + 3] - px, ay = pos[p + 4] - py, az = pos[p + 5] - pz; qx += ay * hz - az * hy; qy += az * hx - ax * hz; qz += ax * hy - ay * hx }
          const u = 3 * Math.min(n - 1, i + 1), d = 3 * Math.max(0, i - 1), tx = sc[u] - sc[d], ty = sc[u + 1] - sc[d + 1], tz = sc[u + 2] - sc[d + 2], dx = sc[3 * i] - px, dy = sc[3 * i + 1] - py, dz = sc[3 * i + 2] - pz
          Tz[i] = ((qx - dy * hz + dz * hy) * tx + (qy - dz * hx + dx * hz) * ty + (qz - dx * hy + dy * hx) * tz) / Math.hypot(tx, ty, tz) + aero + 0.5 * mz[b * n + i]; aero += mz[b * n + i]
          const mm = mW[i]; hx += fa[p] - mm * bias[p]; hy += fa[p + 1] - mm * bias[p + 1]; hz += fa[p + 2] - mm * (bias[p + 2] + (o.gravity ? G : 0)) }
        if (i < n - 1 && P.r[i] < 0.97 * P.L) { const tw = P.twist[i] + pit[b], c = Math.cos(tw), s = Math.sin(tw), chx = s * e[0] + c * e[3], chy = s * e[1] + c * e[4], chz = s * e[2] + c * e[5], Mf = mx * chx + my * chy + Mz * chz, ep = Math.abs(Mf) * P.half[i] / P.EIf[i]; if (ep > strain) { strain = ep; where = P.r[i] } }
        let ax = bias[p], ay = bias[p + 1], az = bias[p + 2]; for (let a = 0; a < nb; a++) { const f1 = PX[a * n + i] * acc[b * nb + a], f2 = PY[a * n + i] * acc[b * nb + a]; ax += f1 * (cp * e[0] - sp * e[3]) + f2 * (sp * e[0] + cp * e[3]); ay += f1 * (cp * e[1] - sp * e[4]) + f2 * (sp * e[1] + cp * e[4]); az += f1 * (cp * e[2] - sp * e[5]) + f2 * (sp * e[2] + cp * e[5]) }
        sway(p); ax += sw[0]; ay += sw[1]; az += sw[2]; const mm = mW[i], X = fa[p] - mm * ax, Y = fa[p + 1] - mm * ay; turn += rel[p] * Y - rel[p + 1] * X; sfx += X; sfy += Y; sfz += fa[p + 2] - mm * (az + (o.gravity ? G : 0))
        if (P.r[i] > 0.5 * P.L && pz < GEOM.towerTop && pz > 0) { const f = lerpT(P.zs, P.tphi[0], pz), g = lerpT(P.zs, P.tphi[1], pz), tx = q[IT] * f + q[IT + 1] * g, ty = q[IT + 2] * f + q[IT + 3] * g; cl = Math.min(cl, Math.hypot(px - tx, py - ty) - lerpT(P.zs, P.od, pz) / 2 - 0.15 * P.chord[i]) }
      }
      if (twists) { let f = 0; const g = Math.min(1, o.dt / TWIST_LAG); for (let i = 0; i < n; i++) { if (i) f += 0.5 * (Tz[i - 1] / P.GJ[i - 1] + Tz[i] / P.GJ[i]) * (P.r[i] - P.r[i - 1]); tw[b * n + i] += (f - tw[b * n + i]) * g } S.twist[b] = tw[b * n + n - 1] }
      S.rootFlap[b] = mx * e[3] + my * e[4] + Mz * e[5]; S.rootEdge[b] = mx * e[0] + my * e[1] + Mz * e[2]
      let fl = 0, ed = 0, fv = 0; for (let a = 0; a < nb; a++) { fl += q[b * nb + a] * PX[a * n + n - 1]; ed += q[b * nb + a] * PY[a * n + n - 1] }
      const T = S.tip[b], co = fl * cp + ed * sp, si = ed * cp - fl * sp; T.flap = co; T.edge = si; T.speed = v[IP] * P.R * cb
      const down = Math.cos(q[IP] + b * 2 * Math.PI / B); if (down < -0.9) { tpass[b] = Math.min(tpass[b], cl); T.clearance = cl } else { if (tpass[b] < 99) { lastPass = tpass[b]; S.minClearance = lastPass; tpass[b] = 99 } T.clearance = cl }
      if (cl < 0 && !S.broken) fail('blade on tower', `Blade ${b + 1} struck the tower`, cl, 0)
    }
    // Moment about the tower's axis that the yaw bearing, its brakes and drives hold: all forces on the blades with their arms (so the side push on the rotor too), the shaft's leaning torque, and hub and nacelle resisting the sideways sway. Without wind on the nacelle itself.
    { const ay = h => acc[IT + 2] + acc[IT + 3] + (acc[IT + 2] * lean[0] + acc[IT + 3] * lean[1]) * h; S.yawM = turn - (GEOM.hubIner + GEOM.genIner) * acc[IP] * nz - GEOM.nacMass * GEOM.nacCM[0] * ay(GEOM.nacCM[2]) - GEOM.hubMass * apex[0] * ay(apex[2]) }
    S.strain = strain; S.strainAt = where; if (o.sections) sections()
    const M0 = (m, k, i) => { const R = RST[k]; let x = m[0] * q[IT + 2 * i] + m[1] * q[IT + 2 * i + 1] + R[TOP - 2] * atTop[2 * i] + R[TOP - 1] * atTop[2 * i + 1]; const to = i ? wy : wx; if (to) for (const u of waves) x += to * u.h[k] * Math.sin(u.p - u.w * time); return x } // the two shapes, and what they leave out
    S.towerBaseFA = M0(P.mBase, 0, 0); S.towerBaseSS = M0(P.mBase, 0, 1); S.mudFA = M0(P.mMud, 1, 0); S.mudSS = M0(P.mMud, 1, 1)
    S.towerBaseM = Math.hypot(S.towerBaseFA, S.towerBaseSS); S.mudM = Math.hypot(S.mudFA, S.mudSS); S.towerWallM = Math.hypot(M0(P.mWeak, 2, 0), M0(P.mWeak, 2, 1))
    if (GEOM.ringCheck || o.rings) { S.ringUse = 0; P.rings.forEach((r, k) => { const M = S.ringM[k] = Math.hypot(S.ringFA[k] = M0(r.m, 3 + k, 0), S.ringSS[k] = M0(r.m, 3 + k, 1)); if (M / r.limit > S.ringUse) { S.ringUse = M / r.limit; S.ringAt = k } }) } // share of what the worst ring can carry
    if (GEOM.ringCheck && !S.broken && S.ringUse > 1) { const r = P.rings[S.ringAt]; fail('tower wall', `The tower wall buckled ${r.z.toFixed(0)} m up`, S.ringM[S.ringAt], r.limit) }
    const Mlim = GEOM.ringCheck ? null : GEOM.towerWallLimit, Elim = GEOM.strainLimit
    if (!S.broken && Elim != null && strain > Elim) fail('blade spar', `Spar cap crushed ${where.toFixed(0)} m from the root`, strain, Elim) // carbon Xc/E1 of the published material table
    if (!S.broken && Mlim != null && S.towerWallM > Mlim) fail('tower wall', `The tower wall buckled ${GEOM.towerWeakAt.toFixed(0)} m up`, S.towerWallM, Mlim)
    S.stalled += (Math.max(...stall) / P.wr - S.stalled) * Math.min(1, o.dt / 1) // one-second mean over the worst blade of the share past stall, each metre weighed by its lever arm to the root: there the section data are not to be trusted (validation/measured)
    let far = 0; for (const T of S.tip) far = Math.max(far, Math.abs(T.flap)); S.invalid = S.tip[0].speed >= 0.45 * 340 ? 'sound' : S.stalled >= STALL_OK ? 'stall' : far > BEND_OK * P.L ? 'bend' : null; S.modelValid = !S.invalid
  }
  function sections() { // bending moments of blade 1 about its own chord and normal at chosen stations, for fatigue
    const e = axes[0], cp = Math.cos(pit[0]), sp = Math.sin(pit[0]); S.sec ??= new Float64Array(2 * o.sections.length)
    let mx = 0, my = 0, mz = 0, fx = 0, fy = 0, fz = 0
    for (let i = n - 1; i >= 0; i--) { const p = 3 * i; if (i < n - 1) { const ax = pos[p + 3] - pos[p], ay = pos[p + 4] - pos[p + 1], az = pos[p + 5] - pos[p + 2]; mx += ay * fz - az * fy; my += az * fx - ax * fz; mz += ax * fy - ay * fx }
      const k = o.sections.indexOf(i); if (k >= 0) { const w = P.twist[i] + pit[0], c = Math.cos(w), s = Math.sin(w); S.sec[2 * k] = mx * (s * e[0] + c * e[3]) + my * (s * e[1] + c * e[4]) + mz * (s * e[2] + c * e[5]); S.sec[2 * k + 1] = mx * (c * e[0] - s * e[3]) + my * (c * e[1] - s * e[4]) + mz * (c * e[2] - s * e[5]) }
      sway(p); let ax = bias[p] + sw[0], ay = bias[p + 1] + sw[1], az = bias[p + 2] + sw[2]
      for (let a = 0; a < nb; a++) { const f = PX[a * n + i] * acc[a], g = PY[a * n + i] * acc[a], X = f * cp + g * sp, Y = g * cp - f * sp; ax += X * e[0] + Y * e[3]; ay += X * e[1] + Y * e[4]; az += X * e[2] + Y * e[5] }
      const m = P.m[i] * P.w[i]; fx += fa[p] - m * ax; fy += fa[p + 1] - m * ay; fz += fa[p + 2] - m * (az + (o.gravity ? G : 0)) }
  }
  const fail = (part, why, value, limit) => { S.broken = { part, why, value, limit, time, omega: v[IP], pitch: pit[0], wind: S.windHub }; say(why) }

  function one(dt) {
    control(dt); loads(dt, 1); if (o.fixed || o.rigid) { for (let k = 0; k < IP; k++) M[IP * N + k] = 0; if (o.fixed) F[IP] = 0; if (o.rigid) for (let k = 0; k < IP; k++) F[k] = 0 } solve() // what is held is taken out before solving, not after
    if (o.fixed) { acc[IP] = 0 } if (o.rigid) for (let i = 0; i < IP; i++) acc[i] = 0
    for (let i = 0; i < N; i++) { v[i] += acc[i] * dt; q[i] += v[i] * dt }
    first = false; time += dt; adv += (o.carry ?? o.U) * dt; sense()
    S.time = time; S.omega = v[IP]; S.azimuth = q[IP] % (2 * Math.PI); S.torque = Tq; S.power = Tq * v[IP] * P.ctl.genEff; S.towerTop[0] = q[IT] + q[IT + 1]; S.towerTop[1] = q[IT + 2] + q[IT + 3]; S.stopped = stopped
  }
  // settle the wake, then the static bending, before time starts
  for (let k = 0; k < 160; k++) loads(o.dt, 0)
  // A machine with geom.settled starts as bent as its weight, spin and mean wind hold it. Without that it starts upright, and a heavy nacelle dropped on an upright tower in one instant swings it to twice its
  // standing lean, which breaks the tower of the drawn machine (sim/drawn.js sets it). The published machine starts as it always did, so that every stored comparison stays what it was.
  if (GEOM.settled && !o.rigid) { const w0 = waves, ti = o.TI; waves = []; o.TI = 0; for (let k = 0; k < 200; k++) { loads(o.dt, 0); for (let b = 0; b < B; b++) for (let a = 0; a < nb; a++) q[b * nb + a] += 0.3 * F[b * nb + a] / P.Kb[a * nb + a]; for (let a = 0; a < 4; a++) q[IT + a] += 0.3 * F[IT + a] / P.Kt[3 * (a % 2)] } waves = w0; o.TI = ti }
  let rest = 0
  const arrays = [C.x, q, v, acc, wn, wt, wi, qsn, pos, fa, bias, pit, pr, tw, mz, ...axes]
  const dump = () => ({ arrays, box, waves, gust, tpass, o, S, k: [time, adv, Tq, Um, alarm, lastPass, rest], stopped, first })
  return {
    dump, // for copyFrom only
    // Become another machine at this instant (same prepared model). Step size and who holds the pitch stay our own.
    copyFrom(other) { const d = other.dump(), { dt, mode } = o; arrays.forEach((a, i) => { for (let j = 0; j < a.length; j++) a[j] = d.arrays[i][j] })
      Object.assign(o, d.o); o.dt = dt; o.mode = mode; box = d.box; waves = d.waves; wx = o.waveDir ? Math.cos(o.waveDir) : 1; wy = o.waveDir ? Math.sin(o.waveDir) : 0; gust = d.gust && { ...d.gust }; tpass = [...d.tpass]; stopped = d.stopped; first = d.first
      ;[time, adv, Tq, Um, alarm, lastPass, rest] = d.k
      const { pitch, towerTop, rootFlap, rootEdge, tip, twist, broken, sec, ...plain } = d.S; Object.assign(S, plain); S.broken = broken && { ...broken }
      for (let i = 0; i < B; i++) { S.rootFlap[i] = rootFlap[i]; S.rootEdge[i] = rootEdge[i]; S.twist[i] = twist[i]; Object.assign(S.tip[i], tip[i]) } S.towerTop[0] = towerTop[0]; S.towerTop[1] = towerTop[1]; return S },
    state: S, log, params: P, options: o, q, v,
    step(dt) { if (S.broken) return S; rest += Math.min(dt, 0.25); while (rest >= o.dt - 1e-9 && !S.broken) { one(o.dt); rest -= o.dt } return S },
    set(p) { check(p); if (p.gust) { gust = { A: p.gust.A, T: p.gust.T || 10.5, t0: time + (p.gust.delay ?? 0), w: p.gust.w } /* w: any other shape, evenly spaced over T, m/s */; p = { ...p }; delete p.gust; say('Gust on its way') } const reseed = p.seed != null && p.seed !== o.seed, w = p.Hs != null || p.Tp != null || p.waveDir != null || reseed; const had = o.TI; Object.assign(o, p); if (reseed || (!box && o.TI > 0)) box = turbulenceBox({ seed: o.seed, ...(o.boxSize || {}) }); if (w) sea() },
    wind: (x, y, z, tt = time) => field(x, y, z, tt, [0, 0, 0]), windInto: field,
    elevation(x, tt = time) { let s = 0; for (const u of waves) s += u.a * Math.cos(u.k * x * wx - u.w * tt + u.p); return s },
    bladeShape(b, into) { const R = into || Array.from({ length: n }, () => ({ r: 0, x: 0, y: 0, z: 0, twist: 0 })); for (let i = 0; i < n; i++) { let x = P.pre[i], y = P.swp[i]; for (let a = 0; a < nb; a++) { x += q[b * nb + a] * P.px[a][i]; y += q[b * nb + a] * P.py[a][i] } const e = R[i]; e.r = P.r[i]; e.x = x; e.y = y; e.z = P.r[i]; e.twist = P.twist[i]; e.turn = tw[b * n + i] } return R },
    bladeWorld(b) { return pos.subarray(3 * b * n, 3 * (b + 1) * n) }, bladeForce(b) { return fa.subarray(3 * b * n, 3 * (b + 1) * n) },
    bladeInduction(b) { return [wn.subarray(b * n, (b + 1) * n), wt.subarray(b * n, (b + 1) * n)] }, // m/s at the blade itself: normal (negative slows the wind), tangential; times the loss factor gives the annulus mean
    towerShape(z) { const f = lerpT(P.zs, P.tphi[0], z), g = lerpT(P.zs, P.tphi[1], z); return [q[IT] * f + q[IT + 1] * g, q[IT + 2] * f + q[IT + 3] * g] },
  }
}

// IEC 61400-1 extreme operating gust: height of the gust for rotor diameter D, class I reference wind, turbulence class B
export const designGust = (U, D = 241.94, Iref = 0.14) => Math.min(1.35 * (0.8 * 1.4 * 50 - U), 3.3 * Iref * (0.75 * U + 5.6) / (1 + 0.1 * D / 42))
export const windClass = (U, Iref = 0.14) => Iref * (0.75 * U + 5.6) / U // IEC normal turbulence, class B by default
