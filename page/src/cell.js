// What is inside the blade at any radius: every layer at its published thickness, the light that finds its way in, and the strain the core computes.
// Section axes: q along the chord to the trailing edge, n towards the suction side, metres of the 117 m blade. No drawing here.
import { BL, bladeSections } from './sections.js'
import { L } from './layout.js'
export { BL }
export const PLY = { carbon: .0051587, triax: .001, biax: .001, gel: .001 } // published ply and coat thickness, WT_Ontology/IEA-15-240-RWT.yaml, materials and layers
// shear web foam and skin, published (cad/data/blade_structure.json): thickness in mm against span fraction
const WF = [[.102, 42.9], [.612, 20.1], [1, 20]], WS = [[.102, 2], [.939, .52], [1, .5]], LU = [[.082, 0], [.102, 3], [.796, 2.01], [.816, 0]]
// how far the glass along the trailing edge and the nose reaches, as a share of the way round (same file)
const TW = [[.082, 5], [.1, 48], [.2, 59], [.34, 72], [.5, 87], [.7, 112], [.796, 104], [.83, 40], [1, 30]], NW2 = [[.1, 25], [.2, 30], [.34, 36], [.5, 45], [.7, 60], [.8, 50], [.83, 30], [1, 30]]
const pw = (T, x) => { let i = 0; while (i < T.length - 2 && T[i + 1][0] < x) i++; const u = Math.min(1, Math.max(0, (x - T[i][0]) / (T[i + 1][0] - T[i][0]))); return (T[i][1] + u * (T[i + 1][1] - T[i][1])) / 1000 }
export const WEB = [11.7, 110.6] // the webs run between these radii
export const NA = 64, MID = 32, NW = 5 // segments round the shell, the nose, segments up a web
const SUB = [4, 9, 1, 2, 5, 2, 1, 5, 3], E = { carbon: 114.5e9, triax: 28.7e9, uni: 44.6e9 }
export const FOOT = { w1s: 16, w0s: 21, w0p: 43, w1p: 48, cs: [14, 23], cp: [41, 50] } // indices of the web feet and the cap edges on the arc
const GLUE = .008 // bond line under a web, ours: the published blade has no glue in it
export function makeCell(ref, sec) {
  const cache = [], S = ref.elastic.rows, EI = (r, k) => { const x = r / BL; let i = 0; while (i < S.length - 2 && S[i + 1][0] < x) i++; const u = Math.min(1, Math.max(0, (x - S[i][0]) / (S[i + 1][0] - S[i][0]))); return S[i][k] + u * (S[i + 1][k] - S[i][k]) }
  function build(r) {
    const p = sec.at(r), g = sec.g, te = pw(TW, r / BL), le = pw(NW2, r / BL), wd = .035 / p.per, f = [0, te, g('Spar_Cap_SS', r, 0) - wd, g('Spar_Cap_SS', r, 0), g('web1', r, 0), g('web0', r, 0), g('Spar_Cap_SS', r, 1), g('Spar_Cap_SS', r, 1) + wd, .5 - le, .5], b = [1, 1 - te, g('Spar_Cap_PS', r, 1) + wd, g('Spar_Cap_PS', r, 1), g('web1', r, 1), g('web0', r, 1), g('Spar_Cap_PS', r, 0), g('Spar_Cap_PS', r, 0) - wd, .5 + le, .5]
    for (let i = 1; i < 9; i++) { f[i] = Math.max(f[i], f[i - 1] + .0022); b[i] = Math.min(b[i], b[i - 1] - .0022) } for (let i = 8; i > 0; i--) { f[i] = Math.min(f[i], f[i + 1] - .0022); b[i] = Math.max(b[i], b[i + 1] + .0022) }
    const arc = [], push = (F, back) => { const o = []; for (let i = 0; i < 9; i++) for (let k = 0; k < SUB[i]; k++) o.push(F[i] + (F[i + 1] - F[i]) * k / SUB[i]); return back ? o.reverse() : o }; arc.push(...push(f), .5, ...push(b, 1))
    const oq = new Float64Array(NA + 1), on = new Float64Array(NA + 1), iq = new Float64Array(NA + 1), inn = new Float64Array(NA + 1), nq = new Float64Array(NA + 1), nn = new Float64Array(NA + 1), sk = new Float64Array(NA + 1), co = new Float64Array(NA + 1), sq = new Float64Array(NA + 1), kind = new Uint8Array(NA + 1)
    const at = a => { let k = 0; while (k < p.length - 2 && p[k + 1].arc > a) k++; const u = Math.min(1, Math.max(0, (p[k].arc - a) / (p[k].arc - p[k + 1].arc || 1))); return [p[k].q + u * (p[k + 1].q - p[k].q), p[k].n + u * (p[k + 1].n - p[k].n)] }
    for (let i = 0; i <= NA; i++) { const a = at(arc[i]); oq[i] = a[0]; on[i] = a[1] }
    const thick = q => { let hi = 0, lo = 0; for (let i = 0; i < MID; i++) if ((oq[i] - q) * (oq[i + 1] - q) <= 0) { hi = on[i] + (on[i + 1] - on[i]) * (q - oq[i]) / (oq[i + 1] - oq[i] || 1); break } for (let i = MID; i < NA; i++) if ((oq[i] - q) * (oq[i + 1] - q) <= 0) { lo = on[i] + (on[i + 1] - on[i]) * (q - oq[i]) / (oq[i + 1] - oq[i] || 1); break } return Math.abs(hi - lo) }
    const c = p.chord, noseR = .02 * c + .01
    for (let i = 0; i <= NA; i++) { const A = Math.max(0, i - 1), B = Math.min(NA, i + 1); let x = on[B] - on[A], y = -(oq[B] - oq[A]); const l = Math.hypot(x, y) || 1; x /= l; y /= l; nq[i] = x; nn[i] = y
      const s = i < MID ? i : NA - i, cap = s >= 14 && s <= 23, y0 = sec.lay(r, arc[i]); sk[i] = y0.skin; kind[i] = cap ? 1 : s < 4 ? 3 : s > 29 ? 2 : 0; co[i] = cap ? g('cap', r) : s === 29 ? g('foam', r) * .55 : s === 30 ? Math.max(g('foam', r) * .2, pw(LU, r / BL)) : s < 4 ? g('teu', r) : s > 29 ? pw(LU, r / BL) : g('foam', r) }
    // pick the side that points into the section
    { let s = 0, mq = 0, mn = 0; for (let i = 0; i < NA; i++) { mq += oq[i] / NA; mn += on[i] / NA } for (let i = 0; i <= NA; i++) s += (mq - oq[i]) * nq[i] + (mn - on[i]) * nn[i]; if (s < 0) for (let i = 0; i <= NA; i++) { nq[i] *= -1; nn[i] *= -1 } }
    for (let i = 0; i <= NA; i++) { const s = i < MID ? i : NA - i, T = PLY.gel + 2 * sk[i] + co[i], h = s > 28 ? Math.max(noseR, T) : Math.max(.0008, thick(oq[i]) * .47); sq[i] = Math.min(1, h / T); iq[i] = oq[i] + nq[i] * T * sq[i]; inn[i] = on[i] + nn[i] * T * sq[i] }
    const on1 = r >= WEB[0] && r <= WEB[1], th = r < 5 ? .02 : pw(WF, r / BL), ws = pw(WS, r / BL), webs = [[FOOT.w0s, FOOT.w0p], [FOOT.w1s, FOOT.w1p]].map(([a, b]) => { const dx = iq[b] - iq[a], dy = inn[b] - inn[a], l = Math.hypot(dx, dy), ux = dx / l, uy = dy / l; return { a: [iq[a], inn[a]], b: [iq[b], inn[b]], u: [ux, uy], p: [-uy, ux], l, th: th + 2 * ws, ws } })
    // stiffness centre, from the same layers
    let EA = 0, Eq = 0, En = 0; for (let i = 0; i < NA; i++) { const ds = Math.hypot(oq[i + 1] - oq[i], on[i + 1] - on[i]), k = kind[i] === 1 && kind[i + 1] === 1 ? E.carbon * co[i] : kind[i] >= 2 && kind[i + 1] >= 2 ? E.uni * co[i] : 0, e = ds * (E.triax * 2 * sk[i] + k) * sq[i]; EA += e; Eq += e * (oq[i] + oq[i + 1]) / 2; En += e * (on[i] + on[i + 1]) / 2 }
    return { r, arc, oq, on, iq, in: inn, nq, nn, sk, co, sq, kind, webs, webOn: on1 ? 1 : 0, ec: [Eq / EA, En / EA], EA, chord: c, cap: g('cap', r), foam: g('foam', r), skin: g('skin', r), teu: g('teu', r) }
  }
  const base = i => cache[i] || (cache[i] = build(Math.max(.05, Math.min(BL - .02, i))))
  const LERP = ['oq', 'on', 'iq', 'in', 'nq', 'nn', 'sk', 'co', 'sq'], mix = (a, b, u) => a + (b - a) * u
  // a section between two whole metres, cheap enough to ask for forty times a frame
  // the same places are asked for frame after frame while the visitor stands still
  const kept = new Map(), ring = r => { r = Math.max(.05, Math.min(BL - .02, r)); let o = kept.get(r); if (!o) { if (kept.size > 420) kept.clear(); kept.set(r, o = section(r)) } return o }
  function section(r) { const i = Math.floor(r), u = r - i, A = base(i), B = base(i + 1), o = { r, arc: A.arc.map((a, k) => mix(a, B.arc[k], u)), kind: A.kind, webOn: r >= WEB[0] && r <= WEB[1] ? 1 : 0, ec: [mix(A.ec[0], B.ec[0], u), mix(A.ec[1], B.ec[1], u)] }
    for (const k of LERP) { const a = A[k], b = B[k], c = new Float64Array(NA + 1); for (let j = 0; j <= NA; j++) c[j] = a[j] + (b[j] - a[j]) * u; o[k] = c }
    for (const k of ['chord', 'cap', 'foam', 'skin', 'teu']) o[k] = mix(A[k], B[k], u)
    o.webs = A.webs.map((w, k) => { const v = B.webs[k], a = [mix(w.a[0], v.a[0], u), mix(w.a[1], v.a[1], u)], b = [mix(w.b[0], v.b[0], u), mix(w.b[1], v.b[1], u)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy); return { a, b, u: [dx / l, dy / l], p: [-dy / l, dx / l], l, th: mix(w.th, v.th, u), ws: mix(w.ws, v.ws, u) } }); return o }

  // LIGHT. Sun and sky fall on the outside; some of it comes through glass and foam, none through carbon; then it bounces about in three rooms.
  // Solved exactly as a flat radiosity problem at a dozen radii. How much each layer lets through is our estimate, not a measurement.
  const RS = [1, 5, 10, 14, 19, 25, 32, 40, 50, 60, 72, 84, 96, 106, 114], sol = [], NP = NA + 4 * NW
  const through = R => { const t = new Float64Array(NA); for (let i = 0; i < NA; i++) { const k = R.kind[i] === R.kind[i + 1] ? R.kind[i] : R.co[i] > R.co[i + 1] ? R.kind[i] : R.kind[i + 1], glass = 1e3 * (2 * R.sk[i] + (k >= 2 ? R.co[i] : 0)) * R.sq[i], foam = k === 0 ? 1e3 * R.co[i] * R.sq[i] : 0; t[i] = k === 1 && R.cap > .0015 ? 0 : .42 * Math.exp(-glass / 9) * Math.exp(-foam / 55) } return t }
  function solve(j) {
    const R = base(RS[j]), n = NP, P = [], rho = new Float64Array(n), room = new Uint8Array(n), tau = through(R), wt = .40 * Math.exp(-2e3 * R.webs[0].ws / 9) * Math.exp(-1e3 * (R.webs[0].th - 2 * R.webs[0].ws) / 55), W = R.webOn
    for (let i = 0; i < NA; i++) { const m = i + .5; P.push([R.iq[i], R.in[i], R.iq[i + 1], R.in[i + 1], (R.nq[i] + R.nq[i + 1]) / 2, (R.nn[i] + R.nn[i + 1]) / 2]); rho[i] = R.kind[i] === 1 && R.kind[i + 1] === 1 ? .05 : .60; room[i] = !W ? 0 : m < FOOT.w1s || m > FOOT.w1p ? 2 : m < FOOT.w0s || m > FOOT.w0p ? 1 : 0 }
    R.webs.forEach((w, k) => { for (const sd of [-1, 1]) for (let i = 0; i < NW; i++) { const a = i / NW * w.l, b = (i + 1) / NW * w.l, ox = w.p[0] * sd * w.th / 2, oy = w.p[1] * sd * w.th / 2; P.push([w.a[0] + w.u[0] * a + ox, w.a[1] + w.u[1] * a + oy, w.a[0] + w.u[0] * b + ox, w.a[1] + w.u[1] * b + oy, w.p[0] * sd, w.p[1] * sd]); const q = P.length - 1; rho[q] = W ? .58 : 0; room[q] = W ? (k ? (sd > 0 ? 2 : 1) : (sd > 0 ? 1 : 0)) : 9 } })
    const F = new Float64Array(n * n); for (let i = 0; i < n; i++) { const a = P[i], l = Math.hypot(a[2] - a[0], a[3] - a[1]) || 1e-9; let s = 0; for (let k = 0; k < n; k++) { if (k === i || room[k] !== room[i] || room[i] === 9) continue; const b = P[k], mx = (b[0] + b[2] - a[0] - a[2]) / 2, my = (b[1] + b[3] - a[1] - a[3]) / 2; if (mx * a[4] + my * a[5] <= 0 || mx * b[4] + my * b[5] >= 0) continue
        const d = (x, y, u, v) => Math.hypot(x - u, y - v), f = Math.abs(d(a[0], a[1], b[0], b[1]) + d(a[2], a[3], b[2], b[3]) - d(a[0], a[1], b[2], b[3]) - d(a[2], a[3], b[0], b[1])) / (2 * l); F[i * n + k] = f; s += f } if (s > 0) for (let k = 0; k < n; k++) F[i * n + k] /= s }
    // (1 - rho F - web transmission) B = tau E
    const M = new Float64Array(n * 2 * n); for (let i = 0; i < n; i++) { for (let k = 0; k < n; k++) M[i * 2 * n + k] = (i === k ? 1 : 0) - rho[i] * F[i * n + k]; M[i * 2 * n + n + i] = 1; if (W && i >= NA) { const w = (i - NA) / NW | 0, o = (w ^ 1) * NW + (i - NA) % NW + NA; for (let k = 0; k < n; k++) M[i * 2 * n + k] -= wt * F[o * n + k] } }
    for (let i = 0; i < n; i++) { const p = M[i * 2 * n + i]; for (let k = i; k < 2 * n; k++) M[i * 2 * n + k] /= p; for (let j2 = 0; j2 < n; j2++) if (j2 !== i) { const f = M[j2 * 2 * n + i]; if (f) for (let k = i; k < 2 * n; k++) M[j2 * 2 * n + k] -= f * M[i * 2 * n + k] } }
    const G = new Float32Array(n * NA); for (let i = 0; i < n; i++) for (let k = 0; k < NA; k++) G[i * NA + k] = M[i * 2 * n + n + k] * tau[k]
    return sol[j] = { G, R, sun: new Float32Array(n), sky: new Float32Array(n), t: -1 } }
  let tick = 0
  function light(j, sun, up) { const s = sol[j] || solve(j); if (s.t === tick) return s; s.t = tick; const R = s.R, a = new Float64Array(NA), b = new Float64Array(NA); for (let i = 0; i < NA; i++) { const x = -(R.nq[i] + R.nq[i + 1]) / 2, y = -(R.nn[i] + R.nn[i + 1]) / 2; a[i] = Math.max(0, x * sun[0] + y * sun[1]); b[i] = .62 + .38 * (x * up[0] + y * up[1]) }
    for (let i = 0; i < NP; i++) { let u = 0, v = 0; for (let k = 0, o = i * NA; k < NA; k++) { const g = s.G[o + k]; u += g * a[k]; v += g * b[k] } s.sun[i] = u; s.sky[i] = v } return s }
  // sun and up: directions in section axes [q, n, outboard]
  function lightAt(r, sun, up, A, B) { let j = 0; while (j < RS.length - 2 && RS[j + 1] < r) j++; const u = Math.min(1, Math.max(0, (r - RS[j]) / (RS[j + 1] - RS[j]))), x = light(j, sun, up), y = light(j + 1, sun, up); for (let i = 0; i < NP; i++) { A[i] = x.sun[i] + (y.sun[i] - x.sun[i]) * u; B[i] = x.sky[i] + (y.sky[i] - x.sky[i]) * u } }

  // STRAIN. Curvature of the section from the core's bending moments and the published stiffness: plane sections stay plane.
  function bend(sim, r, o = {}) { const f = Math.min(48.999, Math.max(0, r / BL * 49)), i = f | 0, u = f - i, z = sim.scale, b = sim.b, m = k => b[L.sec + 2 * i + k] * (1 - u) + b[L.sec + 2 * i + 2 + k] * u; o.kn = -m(0) / (EI(r, 4) * z ** 4) * z; o.kq = m(1) / (EI(r, 5) * z ** 4) * z; return o } // per metre of the 117 m drawing
  const strain = (k, ec, q, n) => k.kn * (n - ec[1]) + k.kq * (q - ec[0])
  return { ring, base, lightAt, bend, strain, through, NP, GLUE, fresh() { tick++ }, EI, planks: r => Math.round(sec.g('cap', r) / PLY.carbon) }
}
