// Wind for the row edge-wind-aloft: same point spectrum everywhere, only the likeness between distant points changes.
// Spectrum: IEC 61400-1 Kaimal. Likeness (coherence, not squared) of the u component between points r apart:
//   iec     exp(-12 sqrt((f r/U)^2 + (0.12 r/340.2)^2))                           the standard
//   neutral exp(-35/2 ((f r/U)^1.16 + (0.05 r/340.2)^1.16))                       Dangi 2026, eq. 4.10 and Table 4.3 (fitted squared, sideways)
//   stable  exp(-8/2  ((f r/U)^0.81 + (0.05 r/340.2)^0.81))                       the same, stable air
// The fits are for sideways distance; they are used in every direction here because the thesis has none for height.
// v and w are the same numbers in every variant (standard likeness), so only u differs. Hub-point variance of u over the used time is set to 1.
// Method: for each frequency the coherence on a periodic 64 x 64 plane (8 m, 512 m wide, more than twice the rotor radius plus the rotor)
// is turned into its lateral spectrum by FFT, multiplied by shared white noise, and transformed back.
import { rng, boxFrom } from '../sim/wind.js'
const LC = 340.2
export const coherence = { iec: (r, f, U) => Math.exp(-12 * Math.hypot(f * r / U, 0.12 * r / LC)), neutral: (r, f, U) => Math.exp(-17.5 * ((f * r / U) ** 1.16 + (0.05 * r / LC) ** 1.16)), stable: (r, f, U) => Math.exp(-4 * ((f * r / U) ** 0.81 + (0.05 * r / LC) ** 0.81)) }
function fft(re, im, n, stride, s0, R, I, tw) { const bits = Math.log2(n) | 0
  for (let i = 0; i < n; i++) { let r = 0; for (let b = 0; b < bits; b++) if (i & (1 << b)) r |= 1 << (bits - 1 - b); R[i] = re[s0 + r * stride]; I[i] = im[s0 + r * stride] }
  for (let len = 2; len <= n; len <<= 1) { const h = len >> 1, st = n / len; for (let i = 0; i < n; i += len) for (let k = 0, w = 0; k < h; k++, w += st) { const a = i + k, b = a + h, xr = R[b] * tw[0][w] - I[b] * tw[1][w], xi = R[b] * tw[1][w] + I[b] * tw[0][w]; R[b] = R[a] - xr; I[b] = I[a] - xi; R[a] += xr; I[a] += xi } }
  for (let i = 0; i < n; i++) { re[s0 + i * stride] = R[i]; im[s0 + i * stride] = I[i] } }
const twid = n => [Float64Array.from({ length: n / 2 }, (_, i) => Math.cos(2 * Math.PI * i / n)), Float64Array.from({ length: n / 2 }, (_, i) => Math.sin(2 * Math.PI * i / n))]
export function kaimalBox({ U, kind = 'iec', seed = 1, T = 819.2, nx = 2048, m = 64, dy = 8, share = null }) {
  const Tw = { [nx]: twid(nx), [m]: twid(m) }, R = new Float64Array(nx), I = new Float64Array(nx), N = nx * m * m, r = rng(seed * 7919 + 13), half = nx / 2
  const gauss = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r()), f = []
  const comp = [[kind, 340.2, 1], ['iec', 113.4, 0.8], ['iec', 27.72, 0.5]]
  const dist = Float64Array.from({ length: m * m }, (_, q) => Math.hypot(Math.min(q % m, m - q % m), Math.min((q / m) | 0, m - ((q / m) | 0))) * dy)
  const cr = new Float64Array(m * m), ci = new Float64Array(m * m)
  for (const [kd, Lk, sg] of share ? comp.slice(0, 1) : comp) { const re = new Float32Array(N), im = new Float32Array(N)
    for (let i = 1; i < half; i++) { const fr = i / T, S = 4 * Lk / U / (1 + 6 * fr * Lk / U) ** (5 / 3) * sg * sg / T
      for (let q = 0; q < m * m; q++) { cr[q] = coherence[kd](dist[q], fr, U); ci[q] = 0 }
      for (let a = 0; a < m; a++) fft(cr, ci, m, 1, a * m, R, I, Tw[m]); for (let a = 0; a < m; a++) fft(cr, ci, m, m, a, R, I, Tw[m])
      for (let q = 0; q < m * m; q++) { const A = Math.sqrt(Math.max(0, cr[q]) / (m * m) * S), a = gauss(), b = gauss(); re[i * m * m + q] = A * a; im[i * m * m + q] = A * b } }
    // plane transforms, then time; real part of the one-sided sum gives the spectrum S
    for (let i = 1; i < half; i++) { const o = i * m * m; for (let a = 0; a < m; a++) fft(re, im, m, 1, o + a * m, R, I, Tw[m]); for (let a = 0; a < m; a++) fft(re, im, m, m, o + a, R, I, Tw[m]) }
    for (let q = 0; q < m * m; q++) fft(re, im, nx, m * m, q, R, I, Tw[nx])
    f.push(re) }
  if (share) f.push(share.f[1], share.f[2]) // same v and w; the random numbers of u come first, so they are the same too
  const box = boxFrom({ nx, ny: m, nz: m, dx: U * T / nx, dy, length: U * T, ratio: [1, 0.8, 0.5], f })
  return box }
// hub-point standard deviation of u over the stretch of the box that a run of length T passes, then rescale all of u to 1 (v, w to theirs)
export function normalise(box, U, hub, t0, t1) { const o = [0, 0, 0], x = []; for (let t = t0; t < t1; t += 0.2) { box.sample(U * t, 0, hub, o); x.push(o[0]) }
  const mean = x.reduce((a, b) => a + b, 0) / x.length, sd = Math.sqrt(x.reduce((a, b) => a + (b - mean) ** 2, 0) / x.length), u = box.f[0]; for (let i = 0; i < u.length; i++) u[i] = (u[i] - mean) / sd; return { mean, sd } }
