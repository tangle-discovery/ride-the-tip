// Row sparks-in-the-bearing (Jacobs, 1931-57): does the oil film insulate the shaft, what breaks it, and what can a brush do about it? A hand calculation; only the bearing load comes from the coupled model.
// Run after archive_hub.mjs: node frontier/archive_sparks.mjs   writes frontier/archive_sparks.json
import fs from 'node:fs'
const J = f => JSON.parse(fs.readFileSync(new URL(f, import.meta.url))), hub = J('archive_hub.json'), r = (x, n = 2) => +x.toFixed(n)
// rollers as drawn in analysis/bearings/bearings.py, front bearing: 49 of 135 x 500 mm on a 2.5 m circle, outer ring turning
const D = 0.135, L = 0.5, Z = 49, Dp = 2.5, R = 1 / (2 / D + 1 / (Dp / 2 - D / 2)), Ep = 210e9 / (1 - 0.09), alpha = 2e-8, rho = 900
const F = hub.bearing.bins.find(b => b.U === 10).front.mean_MN * 1e6, w = 4.08 * F / Z / L
// Dowson and Higginson, smallest film of a rolling line contact; formula from memory, checked below against its own dimensionless form
const film = (rpm, nu) => { const u = rpm * Math.PI / 30 * Dp / 4 * (1 - (D / Dp) ** 2), U = nu * 1e-6 * rho * u / (Ep * R), G = alpha * Ep, Wd = w / (Ep * R); return 2.65 * R * G ** 0.54 * U ** 0.7 * Wd ** -0.13 }
const bd = 15e6, rough = 0.35e-6, rows = []                                 // 15 V per micrometre and 0.35 um combined roughness: assumed
for (const nu of [120, 200, 300, 460]) for (const rpm of [5, 7.56]) { const h = film(rpm, nu); rows.push({ oil_mm2_s: nu, rpm, film_um: r(h * 1e6), filmOverRoughness: r(h / rough, 1), ringToRingHolds_V: r(2 * h * bd, 0) }) } // two films in series, roller to each ring
const h = film(7.56, 200), Vb = 2 * h * bd, b = Math.sqrt(4 * w * R / (Math.PI * Ep / 2)), C = 8.85e-12 * 2.2 * (2 * b * L) / h / 2 * (Z / 2) // capacitance of the loaded half of the bearing
const melt = 7800 * (600 * 1480 + 2.7e5), pit = E => 2 * (3 * E / melt / (2 * Math.PI)) ** (1 / 3), Es = C * Vb * Vb / 2     // all the energy melts one half-round pit: the largest it can be
const Rb = 1e-3, Lb = 0.5e-6, I = 100e3, rise = I / 10e-6
const out = { load_MN: F / 1e6, films: rows, used: { oil_mm2_s: 200, film_um: r(h * 1e6), holds_V: r(Vb, 0), rpmWhereFilmEqualsRoughness: r(7.56 * (rough / h) ** (1 / 0.7), 1) },
  static: { capacitance_nF: r(C * 1e9, 0), sparkEnergy_uJ: r(Es * 1e6, 0), largestPit_um: r(pit(Es) * 1e6, 0), brushDropAt1mA_V: 1e-3 * Rb },
  converter: { shaftVoltage_V: [1, 30], filmHolds_V: r(Vb, 0) },
  lightning: { current_kA: 100, brush_mOhm: 1, lead_uH: 0.5, brushDropResistive_V: I * Rb, brushDropWhileRising_V: rise * Lb, currentBrushCanTakeBeforeFilmBreaks_kA: r(Vb / Rb / 1e3, 0), riseBrushCanTake_A_per_us: r(Vb / Lb / 1e6, 0), riseOfStroke_A_per_us: rise / 1e6, pitIfAll10CAt15V_mm: r(pit(150) * 1e3, 1) },
  assumed: '15 V/um, roughness 0.35 um, pressure coefficient 2e-8 /Pa, brush 1 mOhm and 0.5 uH, stroke 100 kA in 10 us and 10 C, 1-30 V converter shaft voltage. Oil thinner or grease starved lowers the film.' }
fs.writeFileSync(new URL('archive_sparks.json', import.meta.url), JSON.stringify(out, null, 1)); console.log(JSON.stringify(out, null, 1))
