// Why the core tops out at 85 kW on MOD-0 when the machine held 100. A separate textbook blade-element momentum solver (Prandtl tip loss, Buhl's relation at high
// load; no shear, no bare tube), sharing no code with the core, is held against the core and against NASA's own curve, then one input is moved at a time.
// usage: node validation/measured/mod0_peak.mjs   -> mod0_peak.json
import fs from 'node:fs'
import { chord } from './mod0_hand.mjs'
import { run } from './mod0.mjs'
const here = new URL('.', import.meta.url), M = JSON.parse(fs.readFileSync(new URL('../../data/measured/mod0/machine.json', here))), C = JSON.parse(fs.readFileSync(new URL('mod0_core.json', here))), D = Math.PI / 180, R = 750 * 0.0254, ra = 172.5 * 0.0254, B = 2, cone = 3 * D
const lin = (P, a, k) => { let i = 1; while (i < P.length - 1 && P[i][0] < a) i++; const f = (a - P[i - 1][0]) / (P[i][0] - P[i - 1][0]); return P[i - 1][k] + f * (P[i][k] - P[i - 1][k]) }
export function solve(U, { rpm = 31, rho = 1.225, pitch = 0, late = false, tip = true, delay = false, n = 80 } = {}) { // for each ring, find the inflow angle that satisfies blade and air at once
  const w = rpm * Math.PI / 30, Un = U * Math.cos(cone), h = (R - ra) / n; let Q = 0, T = 0
  for (let j = 0; j < n; j++) { const r = ra + (j + 0.5) * h, c = chord(r), s = B * c / (2 * Math.PI * r)
    const at = ph => { const al = ph / D - pitch, S = Math.sin(ph), Co = Math.cos(ph); let cl = lin(M.polar, al, 1), cd = lin(M.polar, al, 2); if (late && al > 8 && al <= 15.5) cd = 0.0112 + 0.002 * (al - 8)
      if (delay && al > 0 && al < 30) cl += 3 * (c / r) ** 2 * Math.max(0, 5.89 * Math.sin((al + 1.15) * D) - cl) // Snel's form; the constant 3 is from memory
      const F = tip ? Math.max(1e-4, 2 / Math.PI * Math.acos(Math.exp(-B / 2 * (R - r) / (r * S)))) : 1, cn = cl * Co + cd * S, ct = cl * S - cd * Co, k = s * cn / (4 * F * S * S); let a = k / (1 + k)
      if (k > 2 / 3) { const g1 = 2 * F * k - (10 / 9 - F), g2 = 2 * F * k - F * (4 / 3 - F), g3 = 2 * F * k - (25 / 9 - 2 * F); a = Math.abs(g3) < 1e-6 ? 1 - 0.5 / Math.sqrt(g2) : (g1 - Math.sqrt(g2)) / g3 }
      const kp = s * ct / (4 * F * S * Co), b = kp / (1 - kp); return { a, b, cn, ct, res: S / (1 - a) - Un / (w * r) * Co / (1 + b) } }
    let lo = 1e-5, hi = Math.PI / 2; for (let i = 0; i < 50; i++) { const m = (lo + hi) / 2; at(m).res > 0 ? hi = m : lo = m }
    const z = at((lo + hi) / 2), q = 0.5 * rho * ((Un * (1 - z.a)) ** 2 + (w * r * (1 + z.b)) ** 2) * c * B * h; Q += q * z.ct * r * Math.cos(cone); T += q * z.cn }
  return { kW: 0.95 * (Q * w / 1000 - 7.5), T: T / 1000 }
}
const r1 = x => +x.toFixed(1), o = {}
o.against_core = [5, 6, 7, 8, 9, 10].map(U => { const z = C.base.find(q => q.U === U), t = solve(U); return { U, core_kW: r1(z.power_kW), textbook_kW: r1(t.kW), core_thrust: r1(z.thrust_kN), textbook_thrust: r1(t.T) } })
// NASA CP-2185 Fig. 9 (OSTI 6296674, PDF page 25), "Prandtl model", 32 rpm, pitch 0: triangles read off by eye, about +-1 kW and 0.1 mph
o.against_nasa_prandtl = [[9.9, 5.7], [11.8, 27.5], [13.9, 52.4], [15.9, 75.6], [19.7, 110], [21.8, 118.4], [25.7, 113.6], [27.7, 97], [29.7, 74.7], [31.7, 46.8]].map(([v, k]) => ({ mph: v, m_s: +(v * 0.44704).toFixed(2), nasa_kW: k, drag_as_printed: r1(solve(v * 0.44704, { rpm: 32 }).kW), drag_held_to_stall: r1(solve(v * 0.44704, { rpm: 32, late: true }).kW) }))
const U = Array.from({ length: 41 }, (_, i) => 6 + i / 4), peak = q => { const a = U.map(u => [u, solve(u, { n: 40, ...q }).kW]), m = a.reduce((x, y) => y[1] > x[1] ? y : x); return { peak_kW: +m[1].toFixed(0), at_m_s: m[0], reaches_100_at: a.find(z => z[1] >= 100)?.[0] ?? null } }
o.highest_power = {}; for (const [k, q] of Object.entries({ 'as run': {}, 'air 5 % denser (0 C)': { rho: 1.29 }, 'pitch 1 deg toward feather': { pitch: 1 }, 'pitch 2 deg toward feather': { pitch: 2 }, 'no tip loss at all': { tip: false }, 'lift held up by rotation (Snel form)': { delay: true }, 'drag held low until stall': { late: true } })) o.highest_power[k] = peak(q)
o.core_drag_held_to_stall = [7, 8, 9, 10, 11].map(u => { const r = run(u, { lateDrag: true, dt: 0.008 }); return { U: u, kW: r1(r.power_kW), stalled: +r.stalled.toFixed(2) } })
fs.writeFileSync(new URL('mod0_peak.json', here), JSON.stringify(o, null, 1)); for (const k in o) { console.log(k); console.table(o[k]) }
