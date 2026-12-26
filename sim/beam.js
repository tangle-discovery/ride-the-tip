// Small finite-element beams: a twisted blade (two coupled bending planes) and a tower on a pile.
// Dense algebra is enough: under 220 unknowns, solved once at start.

export function cholesky(A, n) {
  const L = Float64Array.from(A)
  for (let j = 0; j < n; j++) {
    let d = L[j * n + j]; for (let k = 0; k < j; k++) d -= L[j * n + k] ** 2
    if (!(d > 0)) throw new Error('matrix not positive definite at ' + j)
    d = Math.sqrt(d); L[j * n + j] = d
    for (let i = j + 1; i < n; i++) { let s = L[i * n + j]; for (let k = 0; k < j; k++) s -= L[i * n + k] * L[j * n + k]; L[i * n + j] = s / d }
  }
  return L
}
export function solveChol(L, n, b) {
  for (let i = 0; i < n; i++) { let s = b[i]; for (let k = 0; k < i; k++) s -= L[i * n + k] * b[k]; b[i] = s / L[i * n + i] }
  for (let i = n - 1; i >= 0; i--) { let s = b[i]; for (let k = i + 1; k < n; k++) s -= L[k * n + i] * b[k]; b[i] = s / L[i * n + i] }
  return b
}
const mul = (A, n, x) => { const y = new Float64Array(n); for (let i = 0; i < n; i++) { let s = 0; for (let j = 0; j < n; j++) s += A[i * n + j] * x[j]; y[i] = s } return y }
const dot = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += a[i] * b[i]; return s }

export function modes(K, M, n, count) { // lowest modes, inverse iteration with mass-orthogonal deflation
  const L = cholesky(K, n), out = []
  for (let m = 0; m < count; m++) {
    let v = Float64Array.from({ length: n }, (_, i) => Math.sin(1.7 * i + m) + 1.1), w2 = 0
    for (let it = 0; it < 400; it++) {
      const w = solveChol(L, n, mul(M, n, v))
      for (const o of out) { const c = dot(o.v, mul(M, n, w)); for (let i = 0; i < n; i++) w[i] -= c * o.v[i] }
      const s = 1 / Math.sqrt(dot(w, mul(M, n, w))); for (let i = 0; i < n; i++) w[i] *= s
      const e = dot(w, mul(K, n, w)); v = w
      if (Math.abs(e - w2) < 1e-11 * e) { w2 = e; break } w2 = e
    }
    out.push({ w: Math.sqrt(w2), f: Math.sqrt(w2) / (2 * Math.PI), v })
  }
  return out
}

function hermite(EI, l) { const a = EI / l ** 3; return [12 * a, 6 * l * a, -12 * a, 6 * l * a, 6 * l * a, 4 * l * l * a, -6 * l * a, 2 * l * l * a, -12 * a, -6 * l * a, 12 * a, -6 * l * a, 6 * l * a, 2 * l * l * a, -6 * l * a, 4 * l * l * a] }
function geometric(N, l) { const a = N / (30 * l); return [36 * a, 3 * l * a, -36 * a, 3 * l * a, 3 * l * a, 4 * l * l * a, -3 * l * a, -l * l * a, -36 * a, -3 * l * a, 36 * a, -3 * l * a, 3 * l * a, -l * l * a, -3 * l * a, 4 * l * l * a] }
function massC(m, l) { const a = m * l / 420; return [156 * a, 22 * l * a, 54 * a, -13 * l * a, 22 * l * a, 4 * l * l * a, 13 * l * a, -3 * l * l * a, 54 * a, 13 * l * a, 156 * a, -22 * l * a, -13 * l * a, -3 * l * l * a, -22 * l * a, 4 * l * l * a] }

// Blade: node unknowns [x, x', y, y'], clamped at the root. Principal axes turned by the structural twist.
export function bladeFE(r, m, EIf, EIe, twist, { tension = null, spinSoft = 0 } = {}) {
  const nn = r.length, n = 4 * (nn - 1), K = new Float64Array(n * n), M = new Float64Array(n * n)
  for (let e = 0; e < nn - 1; e++) {
    const l = r[e + 1] - r[e], mid = a => 0.5 * (a[e] + a[e + 1]), th = mid(twist), c = Math.cos(th), s = Math.sin(th)
    const Kf = hermite(mid(EIf), l), Ke = hermite(mid(EIe), l), Mm = massC(mid(m), l), Kg = geometric(tension ? mid(tension) : 0, l)
    // normal x_s = (c,-s), chordwise y_s = (s,c)
    const D = [[c, -s, Kf], [s, c, Ke]]
    for (let a = 0; a < 4; a++) for (let b = 0; b < 4; b++) {
      const na = 4 * (e - 1 + (a >> 1)), nb = 4 * (e - 1 + (b >> 1)); if (na < 0 || nb < 0) continue
      const ra = a & 1, rb = b & 1, q = 4 * a + b
      for (let p = 0; p < 2; p++) for (let t = 0; t < 2; t++) {
        const I = na + 2 * p + ra, J = nb + 2 * t + rb
        for (const d of D) K[I * n + J] += d[p] * d[t] * d[2][q]
        if (p === t) { K[I * n + J] += Kg[q] - (p === 1 ? spinSoft * Mm[q] : 0); M[I * n + J] += Mm[q] }
      }
    }
  }
  return { K, M, n }
}

// Tower and pile in one plane: node unknowns [u, u'], clamped at the foot or held by springs {kx, kr, kxr}.
export function towerFE(z, m, EI, { topMass = 0, topInertia = 0, topOffset = 0, springs = null, axial = null } = {}) {
  const nn = z.length, f = springs ? 0 : 1, n = 2 * (nn - f), K = new Float64Array(n * n), M = new Float64Array(n * n)
  for (let e = 0; e < nn - 1; e++) {
    const l = z[e + 1] - z[e], Ke = hermite(EI[e], l), Me = massC(m[e], l), Kg = geometric(axial ? axial[e] : 0, l)
    for (let a = 0; a < 4; a++) for (let b = 0; b < 4; b++) {
      const I = 2 * (e - f) + a, J = 2 * (e - f) + b; if (I < 0 || J < 0) continue
      K[I * n + J] += Ke[4 * a + b] + Kg[4 * a + b]; M[I * n + J] += Me[4 * a + b]
    }
  }
  const t = n - 2
  M[t * n + t] += topMass; M[t * n + t + 1] += topMass * topOffset; M[(t + 1) * n + t] += topMass * topOffset; M[(t + 1) * n + t + 1] += topMass * topOffset ** 2 + topInertia
  if (springs) { K[0] += springs.kx; K[1] += springs.kxr; K[n] += springs.kxr; K[n + 1] += springs.kr }
  return { K, M, n, first: f }
}
export { mul, dot }
