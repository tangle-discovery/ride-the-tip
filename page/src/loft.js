// A small painter for lofted shapes in plain 2D canvas: rings of points joined by lit facets, drawn far to near.
import { V, rotorAxes } from './view.js'
import { L } from './layout.js'
const SUN = [-.70, -.66, .285], sl = Math.hypot(...SUN); for (let i = 0; i < 3; i++) SUN[i] /= sl
const N = 72, lut = (r, g, b, dk) => Array.from({ length: N }, (_, i) => { const l = i / (N - 1), k = dk + (1 - dk) * l, w = Math.max(0, l - .8) * 1.3; const f = (c, a, e) => Math.min(255, Math.round(255 * Math.pow(Math.min(1, c * (a + (e - a) * k) + w * .5), 1))); return `rgb(${f(r, .34, 1.02)},${f(g, .40, .99)},${f(b, .47, .94)})` })
export const PAINT = { gel: lut(1.0, .975, .93, .06), red: lut(.90, .135, .115, .08), worn: lut(.60, .56, .48, 0), yellow: lut(.96, .70, .05, .05), steel: lut(.92, .90, .85, .05) }
const X = new Float32Array(4096), Y = new Float32Array(4096), Z = new Float32Array(4096)
// rings: count m of points per ring, world coordinates in a flat array
export function paint(c, P, rings, m, pal, light, closed = true, flip = 1) {
  const n = rings * m; for (let i = 0; i < n; i++) { const a = P[3 * i] - V.p[0], b = P[3 * i + 1] - V.p[1], d0 = P[3 * i + 2] - V.p[2], d = a * V.F[0] + b * V.F[1] + d0 * V.F[2]; Z[i] = d; if (d > .35) { const k = V.f / d; X[i] = V.cx + k * (a * V.R[0] + b * V.R[1] + d0 * V.R[2]); Y[i] = V.cy - k * (a * V.U[0] + b * V.U[1] + d0 * V.U[2]) } }
  const far = Z[0] > Z[n - 1], last = closed ? m : m - 1; c.lineWidth = 1
  for (let q = 0; q < rings - 1; q++) { const i = far ? q : rings - 2 - q; for (let k = 0; k < last; k++) { const a = i * m + k, b = i * m + (k + 1) % m, d = b + m, e = a + m; if (Z[a] < .4 || Z[b] < .4 || Z[d] < .4 || Z[e] < .4) continue
      const ar = (X[d] - X[a]) * (Y[e] - Y[b]) - (Y[d] - Y[a]) * (X[e] - X[b]); if (ar * flip >= 0) continue
      const ux = P[3 * d] - P[3 * a], uy = P[3 * d + 1] - P[3 * a + 1], uz = P[3 * d + 2] - P[3 * a + 2], vx = P[3 * e] - P[3 * b], vy = P[3 * e + 1] - P[3 * b + 1], vz = P[3 * e + 2] - P[3 * b + 2]
      let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = flip / (Math.hypot(nx, ny, nz) || 1); nx *= l; ny *= l; nz *= l
      const s = nx * SUN[0] + ny * SUN[1] + nz * SUN[2], v = (.16 + .16 * nz + .74 * Math.max(0, s)) * light, col = (typeof pal === 'function' ? pal(i, k) : pal)[Math.max(0, Math.min(N - 1, v * N | 0))]
      c.fillStyle = col; c.strokeStyle = col; c.beginPath(); c.moveTo(X[a], Y[a]); c.lineTo(X[b], Y[b]); c.lineTo(X[d], Y[d]); c.lineTo(X[e], Y[e]); c.closePath(); c.fill(); c.stroke() } } }

export function bladeRings(sec, rs, per) { // section outlines, thinned to `per` points
  const m = per, S = new Float32Array(rs.length * m * 2); rs.forEach((r, i) => { const p = sec.at(r), n = p.length - 1; for (let k = 0; k < m; k++) { let u = k / (m - 1); const q = p[Math.round(u * n)]; S[(i * m + k) * 2] = q.q; S[(i * m + k) * 2 + 1] = q.n } }); return { S, m, rs, P: new Float32Array(rs.length * m * 3) } }
const A = { n: [0, 0, 0], er: [0, 0, 0], et: [0, 0, 0], ez: [0, 0, 0], ex: [0, 0, 0], ey: [0, 0, 0] }
// put a blade in the world from the physics' own deflected shape. shp(i,k): station, 0 flap 1 edge
export function poseBlade(sim, g, b, pitch, shp, az, still, ghost) { rotorAxes(sim, az + b * 6.2831853 / sim.B, A); const z = sim.scale, cp = Math.cos(pitch), sp = Math.sin(pitch), { S, m, rs, P } = g, tw = sim.geo.twist, hx = V.hub
  for (let i = 0; i < rs.length; i++) { const f = Math.min(48.999, rs[i] / 117 * 49), j = f | 0, u = f - j, dx = still ? sim.geo.pre[j] + u * (sim.geo.pre[j + 1] - sim.geo.pre[j]) : shp(j, 0) + u * (shp(j + 1, 0) - shp(j, 0)), dy = still ? sim.geo.swp[j] : shp(j, 1) + u * (shp(j + 1, 1) - shp(j, 1)), e0 = still ? 0 : ghost ? sim.gTurn(j) : sim.turn(b, j), e1 = still ? 0 : ghost ? sim.gTurn(j + 1) : sim.turn(b, j + 1), t = tw[j] + u * (tw[j + 1] - tw[j]) + e0 + u * (e1 - e0), s = Math.sin(t), c = Math.cos(t)
    for (let k = 0; k < m; k++) { const q = S[(i * m + k) * 2], n = S[(i * m + k) * 2 + 1], X0 = dx + q * s + n * c, Y0 = dy + q * c - n * s, xx = cp * X0 + sp * Y0, yy = cp * Y0 - sp * X0, o = (i * m + k) * 3; for (let a = 0; a < 3; a++) P[o + a] = hx[a] + z * ((3.97 + rs[i]) * A.ez[a] + xx * A.ex[a] + yy * A.ey[a]) } }
  return P }
export function tube(rings, m, fn) { const P = new Float32Array(rings * m * 3); return { P, rings, m, fn } }
