// edge-rain-that-rests: what can a pause give back, and is a blade at sea ever without one?  writes frontier/edge_rain.json
// Rig numbers: Verma et al. 2025 (PDF p. 6-7, 12-13). Rain: Verma et al. 2021, coastal site De Kooy, lognormal 0.1445 / 0.8275 (Table 7), wet about 12 % of
// the time (Table 8 text), offshore drop sizes of its Table 1, damage rate of its eq. 20 to 24. Fall speed: Atlas and Ulbrich's fit, 9.65 - 10.3 exp(-0.6 d) (from memory).
import fs from 'node:fs'; import { ref } from './edge_tools.mjs'
const out = {}
// 1. Healing alone. Life without pause = 1. A pause after t_ret gives back at most the harm done so far.
const cases = [[0.2, 1, 4.8], [0.5, 1, 3.8], [0.2, 5, 4.8], [0.5, 5, 3.8]]
out.healing = cases.map(([t, n, got]) => ({ pauseAfterShareOfLife: t, pauses: n, longestLifePossibleIfAllHealed: +(1 + n * t).toFixed(2), measuredMeanOverOtherSettings: got }))
out.hardening = [[0.2, 4.8], [0.5, 3.8]].map(([t, g]) => ({ pauseAfterShareOfLife: t, measured: g, slowdownAfterFirstPause: +((g - t) / (1 - t)).toFixed(2) }))
// 2. Rain at the tip. Tip speed follows the published control: 5.0 to 7.56 rpm at tip-speed ratio 9.
const c = ref.controller, R = 120.97, tip = u => u < 3 || u > 25 ? 0 : R * Math.min(c.vsRefSpd, Math.max(c.minSpd, c.tsr * u / R)), hit = u => Math.hypot(tip(u), 2 / 3 * u)
const f = (I, d) => { const a = 1.026 * I ** 0.1376, n = 2.8264 * I ** 0.0953, F = x => 1 - Math.exp(-((x / a) ** n)); return F(d + 0.05) - F(d - 0.05) } // share of water in drops within 0.05 mm of d
const vf = d => Math.max(0.1, 9.65 - 10.3 * Math.exp(-0.6 * d)), wetP = (I, dI) => Math.exp(-((Math.log(I) - 0.1445) ** 2) / (2 * 0.8275 ** 2)) / (I * 0.8275 * Math.sqrt(2 * Math.PI)) * dI
const pw = V => 1000 * 1480 * V / (1 + 1000 * 1480 / (1100 * 1730)) // water hammer, coating density and sound speed assumed (1100, 1730)
const wind = u => { const A = 9.767, k = 2.12; return Math.exp(-(((u - 0.5) / A) ** k)) - Math.exp(-(((u + 0.5) / A) ** k)) }
let H = 0; const gaps = [], harmV = {}, harmI = {}
for (let u = 3.5; u < 25; u++) for (let I = 0.1; I < 40; I *= 1.1) { const V = hit(u), dI = I * 0.0953; let rate = 0, harm = 0
  for (let d = 0.1; d < 6; d += 0.1) { const q = 530.5 * I / vf(d) / d ** 3 * f(I, d), s = q * V * Math.PI * (d * 1e-3) ** 2 / 4; rate += s; harm += q * V * (1 - Math.exp(-15 * d)) * d * d * pw(V) ** 5.7 } // s: drops whose own width covers a given point, per second
  const w = wind(u) * wetP(I, dI); H += w * harm; gaps.push([1 / rate, w * harm, w]); harmV[u] = (harmV[u] || 0) + w * harm; const c = I < 2.5 ? 'light, under 2.5 mm/h' : I < 10 ? 'moderate, 2.5 to 10' : 'heavy, over 10'; harmI[c] = (harmI[c] || 0) + w * harm }
gaps.sort((a, b) => a[0] - b[0]); const qt = (p, j) => { const T = gaps.reduce((s, g) => s + g[j], 0); let s = 0; for (const g of gaps) { s += g[j]; if (s >= p * T) return +g[0].toFixed(1) } }
out.secondsBetweenHitsOnOnePoint = { byHarm: { p5: qt(0.05, 1), median: qt(0.5, 1), p95: qt(0.95, 1) }, byWetTime: { p5: qt(0.05, 2), median: qt(0.5, 2) }, shortestAnywhere: +gaps[0][0].toFixed(1), rig: { at2p5Hz: 0.4, at27p7Hz: 0.036 }, relaxation_s: 'at most 1.18 (Table 4)' }
out.ifADropMarksTwiceItsWidth_s = { byHarmMedian: +(qt(0.5, 1) / 4).toFixed(1), byHarmP5: +(qt(0.05, 1) / 4).toFixed(1) }
out.harmByRain = Object.fromEntries(Object.entries(harmI).map(([k, v]) => [k, +(v / H).toFixed(2)])); out.harmAboveRatedWind = +(Object.entries(harmV).filter(([u]) => +u > 10.6).reduce((s, [, v]) => s + v, 0) / H).toFixed(2)
// 3. What the unknown factor is worth in tip speed: life goes as speed to minus (1 + 5.7) in the damage law above
out.factorAsTipSpeed = [3.6, 4.2, 5].map(g => ({ lifeFactor: g, sameAsTipSpeedChange: +(g ** (1 / 6.7)).toFixed(3), sameAsLoweringRatedTipSpeedFrom95To: +(95 / g ** (1 / 6.7)).toFixed(0) }))
fs.writeFileSync(new URL('edge_rain.json', import.meta.url), JSON.stringify(out, null, 1)); console.log(JSON.stringify(out, null, 1))
