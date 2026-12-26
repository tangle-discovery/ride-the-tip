// The average of a Weibull wind, and back again.
const g = [676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7]
export const gamma = z => { z -= 1; let x = .99999999999980993; for (let i = 0; i < 8; i++) x += g[i] / (z + i + 1); const t = z + 7.5; return Math.sqrt(2 * Math.PI) * Math.pow(t, z + .5) * Math.exp(-t) * x }
export const mean = w => w.scale * gamma(1 + 1 / w.shape), scaleFor = (V, k) => +(V / gamma(1 + 1 / k)).toFixed(3)
