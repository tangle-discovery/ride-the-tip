// MOD-0 by hand, before the core is run on it: weights, spin and simple lift-slope sums. Does not import the core.
// usage: node validation/measured/mod0_hand.mjs   -> mod0_hand.json
import fs from 'node:fs'
const here = new URL('.', import.meta.url), M = JSON.parse(fs.readFileSync(new URL('../../data/measured/mod0/machine.json', here))), p = M.published, IN = 0.0254, FT = 0.3048, D = Math.PI / 180, G = 9.80665
const rt = p.tip_station_in * IN, r0 = p.hub_interface_in * IN, rg = p.gauge_station_in * IN, rj = M.assumed.joint_station_in[0] * IN, ra = p.airfoil_start_in * IN, w = p.rpm * Math.PI / 30, me = p.extension_kg, mt = p.blade_total_kg, mb = mt - me
export const chord = r => (p.root_chord_ft + (p.tip_chord_ft - p.root_chord_ft) * (r - ra) / (rt - ra)) * FT
// blade mass falls linearly from the joint, slope fixed by the published centre of gravity
const cg = (mt * p.cg_station_in * IN - me * (r0 + rj) / 2) / mb, f = (cg - rj) / (rt - rj), k = (0.5 - f) / (1 / 3 - f / 2), m0 = mb / ((rt - rj) * (1 - k / 2))
export const mass = r => r < rj ? me / (rj - r0) : m0 * (1 - k * (r - rj) / (rt - rj))
export const out = r => Math.min(r, rj) * Math.tan(7 * D) + Math.max(0, r - rj) * Math.tan(3 * D) // how far downwind of the hub plane
const sum = (a, b, g, n = 4000) => { let s = 0; const h = (b - a) / n; for (let i = 0; i < n; i++) s += g(a + (i + 0.5) * h) * h; return s }, load = g => sum(rg, rj, g) + sum(rj, rt, g)
const o = {}, kN = x => +(x / 1000).toFixed(2)
o.outboard_mass_kg = +load(mass).toFixed(1); o.mass_slope = +k.toFixed(3)
o.edge_cyclic_weight_quick = kN(mt * G * (p.cg_station_in * IN - rg)); o.edge_cyclic_weight = kN(G * load(r => mass(r) * (r - rg)))
o.flat_spin = kN(-w * w * load(r => mass(r) * r * (out(r) - out(rg)))); o.flat_spin_single_cone_3p8 = kN(-w * w * load(r => mass(r) * r * (r - rg) * Math.tan(3.8 * D)))
o.flat_weight_swing = kN(G * load(r => mass(r) * (out(r) - out(rg))))
// aerodynamics: attached lift slope from the traced curve, wake held still; one wind of 8 m/s, axial induction a guess of 0.3
const slope = 5.09, rho = 1.225, shear = M.assumed.shear_exponent[0], H = M.assumed.hub_height_m[0], U = 8, a = 0.3
const dM = dU => sum(ra, rt, r => 0.5 * rho * w * r * chord(r) * slope * dU(r) * (r - rg))
o.flat_swing_shear_8ms = kN(dM(r => U * shear * r / H)); o.flat_thrust_mean_8ms = kN(0.5 * rho * Math.PI * rt * rt * U * U * 4 * a * (1 - a) / 2 * (2 / 3 * rt - rg))
o.flat_wake_dip_8ms = kN(dM(() => U * (1 - a) * p.tower_blockage_90pct))
// dip is one-sided: half the full range is half the dip. Weight and shear act together with the blade up (+) and against the wake with it down (-), so they add
o.flat_cyclic_no_wake = +(o.flat_weight_swing + o.flat_swing_shear_8ms).toFixed(1); o.flat_cyclic_with_wake = +(o.flat_cyclic_no_wake + o.flat_wake_dip_8ms / 2).toFixed(1)
o.share_without_wake = +(o.flat_cyclic_no_wake / o.flat_cyclic_with_wake).toFixed(2)
// NASA's own statement (TM-73711 p8): blockage 0.64 to 0.35 cuts flatwise load by about a third: load = c + d x blockage
{ const c = (0.35 - 0.64 * 2 / 3) / (2 / 3 - 1); o.share_without_wake_from_nasa_stairs = +(c / (c + 0.35)).toFixed(2) }
o.flat_steady_8ms = +(o.flat_thrust_mean_8ms + o.flat_spin).toFixed(1); o.edge_steady_at_100kW = kN((100 / 0.95 + 7.5) * 1000 / w / 2 * 0.92)
o.rotor_kW_for_100kW = +(100 / 0.95 + 7.5).toFixed(1); o.kNm_to_1000lbft = 0.7376
fs.writeFileSync(new URL('mod0_hand.json', here), JSON.stringify(o, null, 1)); if (process.argv[1].endsWith('mod0_hand.mjs')) console.log(o)
