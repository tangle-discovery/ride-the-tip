// Turbulence box: Mann (1998) uniform-shear spectral tensor, sampled in a periodic box and carried past the rotor
// by the mean wind (Taylor's hypothesis). L = 33.6 m, Gamma = 3.9: IEC 61400-1 values above 60 m.
// The same box loads the blades and is drawn on the page.

export function rng(seed) { // mulberry32
  let a = (seed >>> 0) || 1
  return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
}

function fftLines(re, im, n, stride, starts) { // in-place inverse FFT (unnormalised), radix 2
  const bits = Math.log2(n) | 0, rev = new Uint32Array(n), cs = new Float64Array(n / 2), sn = new Float64Array(n / 2)
  for (let i = 0; i < n; i++) { let r = 0; for (let b = 0; b < bits; b++) if (i & (1 << b)) r |= 1 << (bits - 1 - b); rev[i] = r }
  for (let i = 0; i < n / 2; i++) { cs[i] = Math.cos(2 * Math.PI * i / n); sn[i] = Math.sin(2 * Math.PI * i / n) }
  const R = new Float64Array(n), I = new Float64Array(n)
  for (const s of starts) {
    for (let i = 0; i < n; i++) { const p = s + rev[i] * stride; R[i] = re[p]; I[i] = im[p] }
    for (let len = 2; len <= n; len <<= 1) {
      const h = len >> 1, st = n / len
      for (let i = 0; i < n; i += len) for (let k = 0, w = 0; k < h; k++, w += st) {
        const a = i + k, b = a + h, xr = R[b] * cs[w] - I[b] * sn[w], xi = R[b] * sn[w] + I[b] * cs[w]
        R[b] = R[a] - xr; I[b] = I[a] - xi; R[a] += xr; I[a] += xi
      }
    }
    for (let i = 0; i < n; i++) { const p = s + i * stride; re[p] = R[i]; im[p] = I[i] }
  }
}

function hyp(x) { // 2F1(1/3, -3/2; 4/3; x), 0 <= x <= 1
  let term = 1, s = 1
  for (let n = 0; n < 60; n++) { term *= (1 / 3 + n) * (-1.5 + n) / ((4 / 3 + n) * (n + 1)) * x; s += term }
  return s
}

// Eddy lifetime / Gamma against k L, tabled once (it is the slow part): 4000 steps in log, error below 1e-6
const lifeAt = kl => { const z = 1 / (kl * kl); return Math.pow(kl, -2 / 3) / Math.sqrt(Math.pow(1 + z, -1 / 3) * hyp(z / (1 + z))) } // F(1/3,17/6;4/3;-z) by Pfaff's transformation
const LO = Math.log(1e-4), STEP = (Math.log(1e4) - LO) / 4000; let table = null
const life = kl => { table ??= Float64Array.from({ length: 4001 }, (_, i) => Math.log(lifeAt(Math.exp(LO + i * STEP)))); const x = Math.min(3999.999, Math.max(0, (Math.log(kl) - LO) / STEP)), i = x | 0; return Math.exp(table[i] + (x - i) * (table[i + 1] - table[i])) }

export function mannColumns(k1, k2, k3, L, G) { // sqrt of the spectral tensor, 3x3 row-major
  const k = Math.hypot(k1, k2, k3), out = [0, 0, 0, 0, 0, 0, 0, 0, 0]
  if (k < 1e-12) return out
  const kk0 = k * L, beta = G * life(kk0)
  const k30 = k3 + beta * k1, kk = k * k, h2 = k1 * k1 + k2 * k2, k02 = h2 + k30 * k30, k0 = Math.sqrt(k02)
  let z1, z2
  if (Math.abs(k1) < 1e-9) { z1 = -beta; z2 = 0 } else {
    const C1 = beta * k1 * k1 * (k02 - 2 * k30 * k30 + beta * k1 * k30) / (kk * h2)
    const C2 = k2 * k02 / Math.pow(h2, 1.5) * Math.atan2(beta * k1 * Math.sqrt(h2), k02 - k30 * k1 * beta)
    z1 = C1 - k2 / k1 * C2; z2 = k2 / k1 * C1 + C2
  }
  const E = Math.pow(k0 * L, 4) / Math.pow(1 + k02 * L * L, 17 / 6), p = Math.sqrt(E / (4 * Math.PI)) / k02
  out[0] = p * k2 * z1; out[1] = p * (k30 - k1 * z1); out[2] = -p * k2
  out[3] = p * (k2 * z2 - k30); out[4] = -p * k1 * z2; out[5] = p * k1
  out[6] = p * k02 * k2 / kk; out[7] = -p * k02 * k1 / kk
  return out
}

// The field is made `pad` times wider and higher than what is kept. A box that is only as wide as the rotor repeats itself
// at once sideways, has no room for wide eddies, and makes gusts that cover the whole rotor a third too weak (validation/disc_gust.mjs).
export function turbulenceBox(o) { const g = boxSteps(o); let q; do q = g.next(); while (!q.done); return q.value }
// the same work, which can be laid down between steps of a few ms: for a page that has no worker
export function* boxSteps({ nx = 256, ny = 32, nz = 32, dx = 12, dy = 11, L = 33.6, gamma = 3.9, seed = 1, pad = 2 } = {}) {
  const keep = [ny, nz]; ny *= pad; nz *= pad
  const N = nx * ny * nz, r = rng(seed), re = [0, 1, 2].map(() => new Float32Array(N)), im = [0, 1, 2].map(() => new Float32Array(N))
  const wave = (i, n, d) => 2 * Math.PI * (i <= n / 2 ? i : i - n) / (n * d)
  const gauss = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r())
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) for (let k = 0; k < nz; k++) {
    if (!k && !(j & 15)) yield
    if (i === nx / 2 || j === ny / 2 || k === nz / 2) continue
    const C = mannColumns(wave(i, nx, dx), wave(j, ny, dy), wave(k, nz, dy), L, gamma), p = (i * ny + j) * nz + k
    const a = [gauss(), gauss(), gauss()], b = [gauss(), gauss(), gauss()]
    for (let c = 0; c < 3; c++) {
      re[c][p] = C[3 * c] * a[0] + C[3 * c + 1] * a[1] + C[3 * c + 2] * a[2]
      im[c][p] = C[3 * c] * b[0] + C[3 * c + 1] * b[1] + C[3 * c + 2] * b[2]
    }
  }
  const sz = [], sy = [], sx = []
  for (let i = 0; i < nx * ny; i++) sz.push(i * nz)
  for (let i = 0; i < nx; i++) for (let k = 0; k < nz; k++) sy.push(i * ny * nz + k)
  for (let i = 0; i < ny * nz; i++) sx.push(i)
  const f = [], sd = []
  for (let c = 0; c < 3; c++) {
    for (const [n, stride, at] of [[nz, 1, sz], [ny, nz, sy], [nx, ny * nz, sx]]) for (let q = 0; q < at.length; q += 512) { fftLines(re[c], im[c], n, stride, at.slice(q, q + 512)); yield }
    f.push(re[c]); let s = 0; for (let p = 0; p < N; p++) s += re[c][p] ** 2; sd.push(Math.sqrt(s / N))
  }
  if (pad > 1) { const [my, mz] = keep; for (let c = 0; c < 3; c++) { const g = new Float32Array(nx * my * mz); for (let i = 0; i < nx; i++) for (let j = 0; j < my; j++) g.set(f[c].subarray((i * ny + j) * nz, (i * ny + j) * nz + mz), (i * my + j) * mz); f[c] = g } ny = my; nz = mz }
  // Scale so that the longitudinal component has unit standard deviation where it is read, between the grid points:
  // straight-line interpolation smooths it, by about 8 %. v and w keep Mann's ratios.
  const raw = boxFrom({ nx, ny, nz, dx, dy, length: nx * dx, f }), q = rng(12345), o = [0, 0, 0]; let s2 = 0; const n = 20000
  for (let i = 0; i < n; i++) { if (!(i & 4095)) yield; raw.sample(q() * nx * dx, (q() - 0.5) * (ny - 1) * dy, q() * (nz - 1) * dy, o); s2 += o[0] * o[0] }
  const unit = Math.sqrt(s2 / n); for (let c = 0; c < 3; c++) for (let p = 0; p < f[c].length; p++) f[c][p] /= unit
  return boxFrom({ nx, ny, nz, dx, dy, length: nx * dx, ratio: [1, sd[1] / sd[0], sd[2] / sd[0]], f })
}

// Rebuild a usable box from its plain fields, for example after a worker made them.
const fold = (x, m) => { if (x >= 0 && x <= m) return x; x -= Math.floor(x / (2 * m)) * 2 * m; return x > m ? 2 * m - x : x }
export function boxFrom({ nx, ny, nz, dx, dy, length, ratio, f }) {
  return {
    nx, ny, nz, dx, dy, length, ratio, f,
    sample(s, y, z, out) { // s: distance along the box
      let a = s / dx, b = y / dy + (ny - 1) / 2, c = z / dy
      a -= Math.floor(a / nx) * nx; b = fold(b, ny - 1); c = fold(c, nz - 1) // repeats along the wind; mirrored beyond its sides, where only the drawing looks
      let i = a | 0, j = b | 0, k = c | 0; const u = a - i, v = b - j, w = c - k
      if (i >= nx) i = 0
      const i1 = (i + 1) % nx, j1 = Math.min(j + 1, ny - 1), k1 = Math.min(k + 1, nz - 1)
      const A = (i * ny + j) * nz, B = (i * ny + j1) * nz, C = (i1 * ny + j) * nz, D = (i1 * ny + j1) * nz
      const w00 = (1 - u) * (1 - v), w01 = (1 - u) * v, w10 = u * (1 - v), w11 = u * v
      for (let q = 0; q < 3; q++) {
        const g = f[q]
        out[q] = (1 - w) * (w00 * g[A + k] + w01 * g[B + k] + w10 * g[C + k] + w11 * g[D + k]) + w * (w00 * g[A + k1] + w01 * g[B + k1] + w10 * g[C + k1] + w11 * g[D + k1])
      }
      return out
    }
  }
}
