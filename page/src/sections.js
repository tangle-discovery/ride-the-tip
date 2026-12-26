// The blade's sections and its layup at any radius, from the reference tables.
export const NC = 44 // points per side
export const BL = 117
const interp = (xs, ys, x) => { let i = 0; while (i < xs.length - 2 && xs[i + 1] < x) i++; const f = Math.min(1, Math.max(0, (x - xs[i]) / (xs[i + 1] - xs[i]))); return ys[i] + f * (ys[i + 1] - ys[i]) }

export function bladeSections(ref, shape) {
  const A = ref.aero.rows, E = ref.elastic.rows, G = shape.grid, X = []
  for (let i = 0; i <= NC; i++) X.push((1 + Math.cos(Math.PI * i / NC)) / 2) // trailing edge to leading edge
  const foils = ref.airfoils.map(a => { const p = a.slice(1); let k = 0; p.forEach((q, i) => { if (q[0] < p[k][0]) k = i }); const lo = p.slice(0, k + 1).reverse(), up = p.slice(k); const f = (P, x) => interp(P.map(q => q[0]), P.map(q => q[1]), x); return { lo: X.map(x => f(lo, x)), up: X.map(x => f(up, x)) } })
  // section at r: list of {q, n, s} running trailing edge > pressure side > nose > suction side > trailing edge
  const at = r => {
    const f = Math.min(48.999, r / BL * 49), i = f | 0, u = f - i, mix = k => A[i][k] * (1 - u) + A[i + 1][k] * u, c0 = mix(5), pa = interp(E.map(e => e[0] * BL), E.map(e => e[1]), r)
    const t = Math.max(0, (r - (BL - .55)) / .55), c = c0 * Math.sqrt(Math.max(.0004, 1 - t * t)), pts = [], a = foils[Math.round(A[i][6]) - 1], b = foils[Math.round(A[i + 1][6]) - 1]
    const push = (x, y, side) => pts.push({ q: (x - .4) * c + (.4 - pa) * c0, n: y * c, x, side })
    for (let k = 0; k <= NC; k++) push(X[k], a.lo[k] * (1 - u) + b.lo[k] * u, -1)
    for (let k = NC - 1; k >= 0; k--) push(X[k], a.up[k] * (1 - u) + b.up[k] * u, 1)
    let s = 0; pts[0].d = 0; for (let k = 1; k < pts.length; k++) { s += Math.hypot(pts[k].q - pts[k - 1].q, pts[k].n - pts[k - 1].n); pts[k].d = s }
    // arc fraction the reference way: 0 at the trailing edge, over the suction side, 0.5 at the nose
    for (const p of pts) { p.arc = 1 - p.d / s; p.le = p.d - pts[NC].d }
    pts.chord = c; pts.per = s; return pts
  }
  const g = (k, r, e) => interp(G, e === undefined ? shape[k] : shape[k][e], r / BL)
  const lay = (r, arc) => { // thickness stack at this place, m
    const ss = arc < .5, cap = ss ? 'Spar_Cap_SS' : 'Spar_Cap_PS', a0 = g(cap, r, 0), a1 = g(cap, r, 1), inCap = arc >= a0 && arc <= a1, skin = g('skin', r), nose = Math.abs(arc - .5) < .035, tail = arc < .05 || arc > .95
    return { skin, core: inCap ? g('cap', r) : nose ? .004 : tail ? g('teu', r) * .6 : g('foam', r), kind: inCap ? 1 : nose || tail ? 2 : 0 }
  }
  return { at, lay, g }
}

