// The published controller, NREL's ROSCO 2.10 (Apache-2.0), in the modes the IEA 15 MW monopile deck uses:
// tip-speed-ratio tracking on an estimated wind (WE_Mode 2), gain-scheduled pitch, setpoint smoothing, peak shaving.
// Written from ROSCO/rosco/controller/src (ControllerBlocks.f90, Controllers.f90, Filters.f90, Functions.f90).
// It is told rotor speed, torque and pitch. It is never told the wind: it works the wind out, late.
const sat = (x, a, b) => Math.min(b, Math.max(a, x))
const interp = (xs, ys, x) => { if (x <= xs[0]) return ys[0]; const n = xs.length; if (x >= xs[n - 1]) return ys[n - 1]; let i = 1; while (xs[i] < x) i++; return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1]) }
export function surface(T, beta, tsr) { // bilinear, held at the edges
  const B = T.betaDeg, L = T.tsr, find = (a, x) => { let i = 1; while (i < a.length - 1 && a[i] < x) i++; return i }
  beta = sat(beta, B[0], B[B.length - 1]); tsr = sat(tsr, L[0], L[L.length - 1])
  const i = find(B, beta), j = find(L, tsr), u = (beta - B[i - 1]) / (B[i] - B[i - 1]), v = (tsr - L[j - 1]) / (L[j] - L[j - 1]), a = T.cp[j - 1], b = T.cp[j]
  return (1 - v) * ((1 - u) * a[i - 1] + u * a[i]) + v * ((1 - u) * b[i - 1] + u * b[i])
}
// indices into the state vector
const OM = 0, VT = 1, VM = 2, VW = 3, P0 = 4, K0 = 13, OP = 16, HF = 17, VF = 18, VFI = 19, RF = 20, RFI = 21, SF = 22, SFI = 23, TF = 24, TFD = 25, BF = 26, BFD = 27, IP = 28, IT = 29, TQ = 30, MP = 31, PW = 32, WF = 33, WFD = 34, INIT = 35
export const SIZE = 36

export function createController(c) {
  const x = new Float64Array(SIZE), area = Math.PI * c.weR ** 2, Bmax = c.cpTable.betaDeg[c.cpTable.betaDeg.length - 1] * Math.PI / 180
  const low = (o, i, u, w, dt) => { x[o] = ((2 - w * dt) * x[o] + w * dt * (u + x[i])) / (2 + w * dt); x[i] = u; return x[o] } // first order, bilinear, as LPFilter
  const second = (o, d, u, w, dt) => { x[d] += (w * w * (u - x[o]) - 1.4 * w * x[d]) * dt; x[o] += x[d] * dt; return x[o] } // second order, damping 0.7
  const F = new Float64Array(9), Pn = new Float64Array(9)
  // ROSCO's extended Kalman filter: states are rotor speed, turbulent wind, mean wind
  function estimate(dt, om, beta, tq, hub) {
    const w = Math.max(om, 0.25 * c.minSpd), b = sat(beta, 0, Bmax), T = Math.max(tq, 1e-4 * c.ratedTq), op = w === om && b === beta && T === tq ? 1 : 0, was = x[OP]
    if (!x[INIT]) { x[HF] = hub; x[VW] = hub }
    x[HF] += (hub - x[HF]) * Math.min(1, dt * c.weCorner / 10); x[OP] = op
    if (!op) { x[VW] = x[HF]; return x[VW] } // outside normal running it falls back on a slow nacelle anemometer
    if (!x[INIT] || !was) { x[OM] = w; x[VT] = 0; x[VM] = Math.max(x[HF], 3); x[VW] = x[VM]; for (let i = 0; i < 9; i++) x[P0 + i] = 0; x[P0] = 0.01; x[P0 + 4] = 0.01; x[P0 + 8] = 1; x[K0] = x[K0 + 1] = x[K0 + 2] = 0; return x[VW] }
    const L = 6 * c.weR, vh = Math.max(x[VT] + x[VM], 0.5), a = Math.PI * x[VM] / (2 * L), cpA = Math.max(0, surface(c.cpTable, b * 180 / Math.PI, w * c.weR / vh)), g = c.weRho * area / (2 * c.weJ) / x[OM] * 3 * cpA * vh * vh
    F.fill(0); F[0] = interp(c.poleU, c.poles, vh); F[1] = g; F[2] = g; F[4] = -a; F[5] = -Math.PI * x[VT] / (2 * L)
    const Q1 = 1e-5, Q2 = Math.PI * x[VM] ** 3 * 0.18 ** 2 / L, Q3 = 4 / 600, R = 0.02, Ta = 0.5 * c.weRho * area * vh ** 3 / w * cpA
    x[OM] += dt * (Ta - T) / c.weJ; x[VT] -= dt * a * x[VT]
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) { let s = 0; for (let k = 0; k < 3; k++) s += F[3 * i + k] * x[P0 + 3 * k + j] + x[P0 + 3 * i + k] * F[3 * j + k]; Pn[3 * i + j] = x[P0 + 3 * i + j] + dt * (s - x[K0 + i] * R * x[K0 + j] + (i === j ? [Q1, Q2, Q3][i] : 0)) }
    // the source corrects against the previous estimate of rotor speed, not the predicted one
    const S = Pn[0] + R, e = w - prevOm; for (let i = 0; i < 3; i++) x[K0 + i] = Pn[3 * i] / S
    x[OM] = Math.max(1e-6, x[OM] + x[K0] * e); x[VT] += x[K0 + 1] * e; x[VM] += x[K0 + 2] * e
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) x[P0 + 3 * i + j] = Pn[3 * i + j] - x[K0 + i] * Pn[j]
    prevOm = x[OM]; x[VW] = x[VT] + x[VM]; return x[VW]
  }
  let prevOm = 0
  return {
    x, estimate(dt, om, beta, tq, hub) { if (x[INIT]) prevOm = x[OM]; const v = estimate(dt, om, beta, tq, hub); x[INIT] = 1; return v },
    get wind() { return x[VW] }, get minPitch() { return x[MP] }, get speed() { return x[WF] },
    start(om, pitch, tq, hub) { x.fill(0); x[WF] = om; x[TF] = tq; x[TQ] = tq; x[BF] = pitch; x[IP] = pitch; x[IT] = tq; x[HF] = hub; x[VW] = hub; x[VF] = x[VFI] = hub; x[MP] = interp(c.psU, c.psPitch, hub); x[RF] = x[RFI] = Math.min(c.vsRefSpd, c.tsr * hub / c.weR); x[PW] = tq * om * c.genEff },
    // one controller step; returns wanted pitch in out[0], wanted torque in out[1]
    step(dt, om, pitch, hub, out) {
      const w = second(WF, WFD, om, c.lpf, dt), tqF = second(TF, TFD, x[TQ], c.lpf, dt), v = this.estimate(dt, w, pitch, tqF, hub), vF = low(VF, VFI, v, c.weCorner, dt), bF = second(BF, BFD, pitch, 0.25 * c.lpf, dt)
      const rated = c.ratedTq * c.vsRefSpd * c.genEff
      const shift = low(SF, SFI, ((pitch - x[MP]) / 0.524 * c.ssVS - (rated - x[PW]) / rated * c.ssPC) * c.refSpd, c.ssCorner, dt)
      // blades
      const e = (shift < 0 ? c.refSpd - shift : c.refSpd) - w, kp = interp(c.pitchGS, c.kp, bF), ki = interp(c.pitchGS, c.ki, bF)
      x[IP] = sat(x[IP] + dt * ki * e, x[MP], 1.57); const want = sat(kp * e + x[IP], x[MP], 1.57)
      x[MP] = Math.max(0, interp(c.psU, c.psPitch, vF)); out[0] = sat(want, x[MP], 1.57)
      // torque
      let ref = sat(low(RF, RFI, c.tsr * v / c.weR, c.vsRefCorner, dt), c.minSpd, c.vsRefSpd); if (shift > 0) ref -= shift; ref = Math.max(ref, c.minSpd)
      const et = ref - w; x[IT] = sat(x[IT] + dt * c.vsKI * et, 0, c.ratedTq); const tq = sat(c.vsKP * et + x[IT], 0, c.ratedTq)
      x[TQ] += sat(tq - x[TQ], -c.maxTqRate * dt, c.maxTqRate * dt); x[PW] = x[TQ] * om * c.genEff; out[1] = x[TQ]; return out
    },
    // hand over without a jump, after somebody else held the blades or the torque
    take(pitch, tq) { x[IP] = pitch; if (tq !== x[TQ]) { x[IT] = tq; x[TQ] = tq } },
  }
}
