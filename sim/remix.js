// machine.json -> a working machine. Change the size, the blade count, the wind or put it on land; the physics follows.
//  size    1 = 242 m rotor, 15 MW. Everything scales as the published design would if nothing were redesigned.
//  blades  1 blade is refused: the model has no counterweight. 2 to 5 run.
//  onLand  clamps the tower at its base and leaves out pile, sea and waves.
// A new rotor needs its controller retuned, as in life: the power surface the controller believes in is computed here, by
// this core's own blade forces, and the best tip-speed ratio is read off it.
import { prepare } from './turbine.js'

// Blade-element momentum for a stiff rotor square to an even wind: same polars, twist, tip and hub losses as sim/turbine.js.
export function powerSurface(ref, { prepared } = {}) {
  const { betaDeg: B, tsr: L } = ref.controller.cpTable, P = prepared || prepare(ref), { n, NA } = P, Nb = P.g.blades, D = Math.PI / 180, cb = Math.cos(P.g.cone), hub = P.g.hubRad, R = P.R * cb
  const cp = L.map(l => B.map(b => { let tq = 0
    for (let i = 0; i < n; i++) { const rad = (hub + P.r[i]) * cb + P.pre[i] * Math.sin(P.g.cone), x = l * rad / P.R, V = cb, th = P.twist[i] + b * D; let wn = -0.3 * V, wt = 0, ft = 0 // wind speed 1
      for (let k = 0; k < 300; k++) { const un = V + wn, ut = x + wt, W2 = un * un + ut * ut, phi = Math.atan2(un, ut); let al = (phi - th) / D; al -= 360 * Math.floor((al + 180) / 360)
        const g = (al + 180) * 2, i0 = Math.min(NA - 2, g | 0), f = g - i0, o = i * NA + i0, cl = P.cl[o] + f * (P.cl[o + 1] - P.cl[o]), cd = P.cd[o] + f * (P.cd[o + 1] - P.cd[o]), q = 0.5 * W2 * P.chord[i], c = Math.cos(phi), s = Math.sin(phi), sf = Math.max(1e-3, Math.abs(s)), fn = q * (cl * c + cd * s); ft = q * (cd * c - cl * s)
        const F = Math.max(0.02, 4 / Math.PI ** 2 * Math.acos(Math.min(1, Math.exp(-0.5 * Nb * Math.max(1e-4, R - rad) / (rad * sf)))) * Math.acos(Math.min(1, Math.exp(-0.5 * Nb * Math.max(1e-4, rad - hub) / (hub * sf)))))
        const a = Math.min(0.95, Math.max(-0.5, -wn / V)), fg = a <= 1 / 3 ? 1 : 0.25 * (5 - 3 * a), K = Nb / (4 * Math.PI * rad * F * Math.max(0.2 * V, Math.abs(V + fg * wn))), qn = Math.max(-0.95 * V, Math.min(0.5 * V, -K * fn)), qt = Math.max(-0.5 * x, Math.min(0.5 * x + 1, -K * ft)), dn = qn - wn, dt = qt - wt
        wn += 0.15 * dn; wt += 0.15 * dt; if (Math.abs(dn) + Math.abs(dt) < 1e-5) break }
      tq -= Nb * ft * rad * P.w[i] }
    return +(tq * l / P.R / (0.5 * Math.PI * P.R ** 2)).toFixed(6) }))
  return { betaDeg: B, tsr: L, cp, source: 'sim/remix.js, computed by this repository' }
}

// Returns what createTurbine needs: { ref, options, info, weak }
export function remix(ref0, m = {}) {
  const s = m.size ?? 1, blades = m.blades ?? 3
  const known = ['name', 'size', 'blades', 'onLand', 'wind', 'sea', 'shear', 'U', 'seed', 'TI']; for (const k of Object.keys(m)) if (!known.includes(k) && !/^[_$#/]|^about|^help|^note/.test(k)) throw new Error(`"${k}" is not something machine.json knows. It knows: ${known.slice(0, 7).join(', ')}`)
  for (const [k, v] of Object.entries(m.wind || {})) if ((k === 'scale' || k === 'shape') && !(typeof v === 'number' && v > 0)) throw new Error(`wind.${k} must be a number above zero`)
  if (!(s >= 0.05 && s <= 2)) throw new Error('size must lie between 0.05 and 2')
  if (!(Number.isInteger(blades) && blades >= 2 && blades <= 5)) throw new Error('blades must be 2, 3, 4 or 5')
  const same = blades === 3, geom = { ...ref0.geom, blades, ...(m.onLand ? { mudline: 15 } : {}) }
  let ref = { ...ref0, geom }
  if (!same) { // retune: find the rotor's own best working point at full size, then hold the same power and tip speed
    const T = powerSurface(ref), c = ref0.controller; let best = 0, tsr = c.tsr; T.cp.forEach((r, j) => { const k = T.betaDeg.indexOf(0), v = r[k]; if (v > best) { best = v; tsr = T.tsr[j] } })
    ref = { ...ref, controller: { ...c, cpTable: T, tsr } }
  }
  const prepared = prepare(ref, { scale: s }), D = 2 * prepared.R
  const weak = [] // what this model cannot promise about the changed machine
  if (s < 0.5) weak.push('Lift and drag are for a blade this size and speed. A small blade has thinner air flow around it (lower Reynolds number), so real output would be lower.')
  if (s !== 1) weak.push('Every wall and laminate is scaled in thickness. The blade has not been designed again for this size; a real one would be.')
  if (blades === 2) weak.push('Two blades usually sit on a teetering hub. This one is rigid, so its hub takes the full rocking load.')
  if (m.onLand) weak.push('The ground is taken as rigid.')
  return { ref, weak, options: { prepared, scale: s, shear: m.shear ?? 0.14, Hs: m.onLand ? 0 : m.sea?.Hs ?? 1.5, Tp: m.sea?.Tp ?? 7, dt: Math.min(0.01, 0.01 * s), boxSize: { dx: 12 * Math.max(s, 0.25), dy: 11 * s } },
    info: { name: m.name || 'unnamed', ratedMW: 15 * s * s, rotor: D, hub: prepared.g.hubH, ratedRpm: prepared.ctl.vsRefSpd * 30 / Math.PI, bladeHz: prepared.modesBlade.slice(0, 2), towerHz: prepared.modesTower[0], bladeMass: prepared.bladeMass, tsr: ref.controller.tsr, cpMax: Math.max(...ref.controller.cpTable.cp.flat()) } }
}

// Energy in a year from a power curve and a Weibull wind. `curve` = [[wind, watts], ...]
export function yearEnergy(curve, { scale, shape }) {
  const F = u => 1 - Math.exp(-((u / scale) ** shape)); let e = 0
  for (let i = 0; i < curve.length - 1; i++) e += 0.5 * (curve[i][1] + curve[i + 1][1]) * (F(curve[i + 1][0]) - F(curve[i][0]))
  return e * 8766 // watt hours
}
