// Knocking on the blade: a finger is a 100 g hammer. What is heard is the blow alone, from our own sum (knock.py), with one short echo that is the same for every knock.
import D from './knock.json'
export const HAND = .1, HOLE = 2 // the hole we put in the glue: a hand's width across, two metres along the blade, as in the sum
export function makeKnock(app) {
  const at = r => { const e = Math.max(D.eta[0], Math.min(D.eta[1], r / 117)), u = (e - D.eta[0]) / (D.eta[1] - D.eta[0]); return { u, k: u < .5 ? 0 : 1 } }
  const ms = (kind, r, hole) => { const { u } = at(r), t = hole ? 'missing' : 'glued', a = D[kind][0][t].ms, b = D[kind][1][t].ms; return a + (b - a) * u }
  // the blow, then the hollow's short echo (ours), into any audio context
  const play = (c, kind, r, hole) => { const R = c.sampleRate, echo = c.createBuffer(1, Math.round(R * .16), R), d = echo.getChannelData(0); let q = 7; for (let i = 0; i < d.length; i++) { q = (q * 16807) % 2147483647; const t = i / R; d[i] = (q / 1073741823.5 - 1) * Math.exp(-t / .022) * Math.min(1, t / .0008) * .22 } d[0] = 1
    const f = D[kind][at(r).k][hole ? 'missing' : 'glued'].force, b = c.createBuffer(1, f.length + 2, D.rate); b.getChannelData(0).set(f); const s = c.createBufferSource(); s.buffer = b; const v = c.createConvolver(); v.normalize = false; v.buffer = echo; const hp = c.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 130; const g = c.createGain(); g.gain.value = 1.4 / Math.sqrt(f.reduce((a, x) => a + x * x, 0)) // every blow equally strong, so the ear judges the tone
    s.connect(v); v.connect(hp); hp.connect(g); g.connect(c.destination); s.start() }
  let c = null; const sound = (kind, r, hole) => { if (!app.sound || !app.sound.on) return; try { c ||= new (window.AudioContext || window.webkitAudioContext)(); c.resume(); play(c, kind, r, hole) } catch (e) { console.warn('knock', e.message) } }
  return { ms, sound, play, longer: r => ms('skin', r, true) / ms('skin', r, false), thick: (kind, r) => { const { u } = at(r); return D[kind][0].mm + (D[kind][1].mm - D[kind][0].mm) * u } }
}
