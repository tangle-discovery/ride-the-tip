// Is the turbulence box what it claims? Divergence-free tensor, variance ratios, spectrum slope, shear stress, and that it does not repeat itself.
import { turbulenceBox, mannColumns } from '../sim/wind.js'
let bad = 0; const say = (name, x, lo, hi, note = '') => { const ok = x >= lo && x <= hi; if (!ok) bad++; console.log(ok ? 'ok   ' : 'FAIL ', name.padEnd(58), Math.abs(x) < 1e-3 && x ? x.toExponential(1) : x.toFixed(3), `allowed ${lo} to ${hi}`, note) }
let worst = 0; for (const k of [[.01, .02, .03], [.05, -.02, .01], [.1, .1, -.2]]) { const C = mannColumns(...k, 33.6, 3.9); for (let a = 0; a < 3; a++) worst = Math.max(worst, Math.abs(k[0] * C[a] + k[1] * C[3 + a] + k[2] * C[6 + a]) / Math.hypot(...C) / Math.hypot(...k)) }
say('divergence left in the tensor', worst, 0, 1e-12)
const b = turbulenceBox({ seed: 3 }), { nx, ny, nz, dx, f } = b, u = f[0]
say('sideways gusts / lengthwise', b.ratio[1], .6, .8, '(IEC asks for more than 0.7 of its own model)'); say('upward gusts / lengthwise', b.ratio[2], .45, .65, '(more than 0.5)')
const band = (lo, hi) => { let s = 0, c = 0; for (let j = 0; j < ny; j += 4) for (let k = 0; k < nz; k += 4) for (let q = lo; q < hi; q++) { let R = 0, I = 0; for (let i = 0; i < nx; i++) { const v = u[(i * ny + j) * nz + k], a = 2 * Math.PI * q * i / nx; R += v * Math.cos(a); I += v * Math.sin(a) } s += R * R + I * I; c++ } return s / c }
say('slope of the spectrum in the inertial range', Math.log(band(48, 64) / band(12, 16)) / Math.log(4), -2.1, -1.4, '(-1.67)')
let uw = 0, uu = 0; for (let p = 0; p < nx * ny * nz; p++) { uw += u[p] * f[2][p]; uu += u[p] ** 2 } say('shear stress uw / u u', uw / uu, -.45, -.2, '(must be negative)')
// Repeats. Sideways and upward: opposite edges must be strangers, 341 m apart (a box no wider than the rotor has them as neighbours). Along the wind: no copy of the box inside itself.
const like = (A, B) => { let ab = 0, aa = 0, bb = 0; for (let i = 0; i < A.length; i++) { ab += A[i] * B[i]; aa += A[i] ** 2; bb += B[i] ** 2 } return ab / Math.sqrt(aa * bb) }, pick = g => { const o = []; for (let i = 0; i < nx; i++) for (let q = 0; q < 32; q++) o.push(u[g(i, q)]); return o }
say('left edge like right edge', like(pick((i, q) => (i * ny + 0) * nz + q), pick((i, q) => (i * ny + ny - 1) * nz + q)), -.4, .4); say('bottom like top', like(pick((i, q) => (i * ny + q) * nz), pick((i, q) => (i * ny + q) * nz + nz - 1)), -.4, .4)
let far = 0; for (let s = nx / 8; s <= nx / 2; s++) far = Math.max(far, like(pick((i, q) => (i * ny + q) * nz + q), pick((i, q) => ((i + s) % nx * ny + q) * nz + q))); say('most alike with itself, moved 384 to 1536 m along', far, -.5, .5)
{ const o = [0, 0, 0], p = [0, 0, 0]; b.sample(700, 20, 150, o); b.sample(700 + nx * dx, 20, 150, p); say('one box length on, the same wind again', p[0] - o[0], -1e-9, 1e-9, '(the box is 3072 m long: runs must be shorter)') }
process.exit(bad ? 1 : 0)
