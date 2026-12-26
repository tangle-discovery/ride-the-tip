// Another machine, made by hand on the machine itself: pull the rotor wider, tap the hub for another blade, tap the ground, pull the wind.
import * as THREE from 'three'
import { mean, scaleFor } from './weibull.js'
import { runYear, energy, keyOf } from './year.js'
import { esc } from './text.js'
const $ = id => document.getElementById(id), words = ['', '', 'Two', 'Three', 'Four', 'Five']
export function makeRemake(app, h) {
  const root = $('mk'), sim = app.sim, m = sim.machine, el = {}, v = new THREE.Vector3(), a = [0, 0], b = [0, 0]; let drag = null, on = false, wait = 0, grew = 1, rp = 100, y0 = 40, refused = ''; const taken = []
  for (const k of ['size', 'blades', 'ground', 'wind', 'known']) el[k] = root.querySelector(`[data-m=${k}]`)
  const plain = () => m.size === 1 && m.blades === 3 && !m.onLand
  const at = (x, y, z, o) => { v.set(x, y, z).project(app.cam); o[0] = (v.x * .5 + .5) * innerWidth; o[1] = (.5 - v.y * .5) * innerHeight; return v.z < 1 }
  const big = d => d >= 100 ? d.toFixed(0) : d >= 10 ? d.toFixed(0) : d.toFixed(1), mw = x => x >= 1 ? (x >= 10 ? x.toFixed(0) : x.toFixed(1)) + ' MW' : (x * 1000).toFixed(0) + ' kW'
  // years until its own weight has worn out a blade that is only made longer: frontier/limit-result.md, five sizes, between them drawn straight on a log scale
  const wear = s => { const q = app.D.limit; if (!q || s < 1.05 || m.onLand || m.blades !== 3) return ''; let i = 0; while (i < q.length - 2 && q[i + 1][0] < s) i++; const f = (s - q[i][0]) / (q[i + 1][0] - q[i][0]), y = 25 / Math.exp(Math.log(q[i][1]) * (1 - f) + Math.log(q[i + 1][1]) * f); return `<i>its own weight wears it out in ${y >= 10 ? Math.round(y) : y.toFixed(y < 4 ? 1 : 0)} years</i>` }
  const text = () => { const D = 241.94 * sim.scale, V = mean(m.wind); el.size.innerHTML = `<b>${big(D)} m across</b> ${mw(15 * sim.scale ** 2)}${wear(sim.scale)}${refused ? `<i>${esc(refused)}</i>` : ''}`; el.size.setAttribute('aria-valuenow', D.toFixed(0)); el.size.setAttribute('aria-valuetext', `${big(D)} metres across`)
    el.blades.innerHTML = `<b>${words[m.blades]} blades</b>`; el.ground.innerHTML = `<b>${m.onLand ? 'On land' : 'At sea'}</b>`; el.wind.innerHTML = `<b>${V.toFixed(1)} m/s</b> average wind`; el.wind.setAttribute('aria-valuenow', V.toFixed(1)); el.known.innerHTML = m.onLand ? h.cnum('page.house', 'a house, 9 m') : h.cnum('page.boat', 'a boat, 20 m long') }
  const build = () => { clearTimeout(wait); wait = setTimeout(() => { root.classList.add('busy'); $('text').textContent = 'Working out its physics.'; app.wx.U = Math.max(4.5, mean(m.wind)); sim.remake(app.wx.U); app.hand.reset(); app.hand.round = -1 }, 260) }
  sim.onrefused = why => { root.classList.remove('busy'); refused = why; text() }
  sim.onmade = () => { refused = ''; root.classList.remove('busy'); text(); app.year = null; h.replace(); if (app.trail) app.trail.clear(); if (m.size > grew + .01 && m.size > 1.04) h.notes.event('longer', 2.5); grew = Math.max(1, m.size); const r = runYear(app, m, () => { if (r.done && keyOf(m) === mine) { app.year = energy(r, m) } }), mine = keyOf(m); if (r.done) app.year = energy(r, m) }
  const setSize = s => { m.size = sim.scale = Math.round(Math.max(.05, Math.min(1.6, s)) * 200) / 200; text() }
  const setWind = V => { m.wind = { ...m.wind, scale: scaleFor(Math.max(4, Math.min(13, V)), m.wind.shape), source: 'yours' }; text(); clearTimeout(wait); wait = setTimeout(() => { app.wx.U = Math.max(4.5, mean(m.wind)); sim.tell({ weather: { U: app.wx.U } }); const r = app.runs && app.runs[keyOf(m)]; if (r && r.done) app.year = energy(r, m) }, 200) }
  el.blades.onclick = () => { m.blades = m.blades === 5 ? 2 : m.blades + 1; text(); build() }
  el.ground.onclick = () => { m.onLand = !m.onLand; text(); build() }
  for (const k of ['size', 'wind']) { const e = el[k]
    e.addEventListener('pointerdown', q => { drag = { k, x: q.clientX, s: sim.scale, V: mean(m.wind), r: rp }; e.setPointerCapture(q.pointerId); q.preventDefault(); e.focus({ preventScroll: true }); app.ride.hold = k === 'size' })
    e.addEventListener('pointermove', q => { if (!drag || drag.k !== k) return; if (k === 'size') setSize(drag.s * Math.max(.05, 1 + (q.clientX - drag.x) / drag.r)); else setWind(drag.V + (q.clientX - drag.x) * .02) })
    const up = () => { if (!drag) return; const s = drag.s; drag = null; app.ride.hold = false; if (k === 'size' && s !== sim.scale) build() }; e.addEventListener('pointerup', up); e.addEventListener('pointercancel', up)
    e.addEventListener('keydown', q => { const d = q.key === 'ArrowRight' ? 1 : q.key === 'ArrowLeft' ? -1 : 0; if (!d) return; q.preventDefault(); q.stopPropagation(); if (k === 'size') { setSize(sim.scale + d * .05); build() } else setWind(mean(m.wind) + d * .2) }) }
  // no handle lies on another: each looks for the nearest free place above or below where it belongs
  const put = (e, x, y) => { const hh = e.offsetHeight, ww = e.offsetWidth, lo = (h.top || 90) + 6, hi = h.floor() - hh - 6, R = innerWidth < 720 ? 62 : 226; x = Math.max(8, Math.min(innerWidth - R - ww, x)); let best = y; for (const d of e === el.known ? [0, -34, -52, 14, 30] : [0, -52, 52, -104, 104, 156, -156, 208, 260]) { const yy = Math.max(lo, Math.min(hi, y + d)); best = yy; if (!taken.some(t => x < t[0] + t[2] + 6 && t[0] < x + ww + 6 && yy < t[1] + t[3] + 6 && t[1] < yy + hh + 6)) break } taken.push([x, best, ww, hh]); e.style.transform = `translate(${x.toFixed(1)}px,${best.toFixed(1)}px)` }
  text()
  return { plain, build, text,
    // what the visitor has just made, in numbers, and the one doubt that matters most for its shape
    say(num) { if (plain()) return ''; const w = sim.weak, pick = re => w.find(x => re.test(x)), doubt = (m.size < .5 && pick(/Reynolds/)) || (m.blades === 2 && pick(/teeter/)) || (m.size > 1.1 && pick(/laminate/)) || w[w.length - 1] || ''; return `You have made a ${mw(15 * m.size ** 2)} machine with ${words[m.blades].toLowerCase()} blades. It makes ${num('year')} a year in this wind, turns once in ${num('turn')} and bends its blades ${num('bend')}. ${doubt.split('. ').slice(0, 2).join('. ').replace(/\.?$/, '.')}` },
    update() { const want = h.placeId() === 'wind' && app.full && app.full.shown && !app.expose && !app.wreck.active && app.s < .2; if (want !== on) { on = want; root.hidden = !on; if (on) text() } if (!on) return
      taken.length = 0; const z = sim.scale, g = m.onLand ? 15 : 0, hub = 15 + 135 * z, R = 120.97 * z; app.cam.updateMatrixWorld()
      at(-12 * z, 0, hub, b); at(-12 * z, R, hub, a); const lx = a[0]; at(-12 * z, -R, hub, a); const s = a[0] > lx ? -1 : 1
      at(0, 0, g, a); put(el.ground, innerWidth < 720 ? Math.max(a[0] + 16, 206) : a[0] - el.ground.offsetWidth / 2, a[1] + (innerWidth < 720 ? -30 : 10)); y0 = -s * (6 + 62 * z); at(0, y0, g, a); if (innerWidth < 720) put(el.known, a[0] - 60, a[1] + 8); else put(el.known, a[0] - el.known.offsetWidth / 2, a[1] + 8)
      at(-12 * z, s * R, hub, a); rp = Math.max(30, Math.abs(a[0] - b[0])); const nar = innerWidth < 720; nar ? put(el.size, innerWidth, b[1] - 8) : put(el.size, a[0] - 20, a[1] - 24); put(el.blades, b[0] - el.blades.offsetWidth / 2, b[1] - 74)
      at(-12 * z, -s * R * 1.05, hub, a); innerWidth < 720 ? put(el.wind, 0, b[1] + Math.max(56, Math.abs(a[0] - b[0]) * .62)) : put(el.wind, a[0] - el.wind.offsetWidth * .6, b[1] - 24) },
    // the thing of known size, drawn at its true size beside the tower
    draw(c) { if (!on) return; const g = m.onLand ? 15 : 0; const P = m.onLand ? [[-5, 0], [5, 0], [5, 5.5], [0, 9], [-5, 5.5]] : [[-9, 0], [8, 0], [10, 2.6], [3, 2.2], [3, 5.6], [-2, 5.6], [-2, 2], [-10, 2.2]]
      at(0, y0, g, b); at(0, y0, g + 10, a); const px = (b[1] - a[1]) / 10; c.beginPath(); P.forEach((p, i) => { a[0] = b[0] + p[0] * px; a[1] = b[1] - p[1] * px; i ? c.lineTo(a[0], a[1]) : c.moveTo(a[0], a[1]) }); c.closePath(); c.fillStyle = 'rgba(246,189,10,.9)'; c.fill(); c.strokeStyle = '#14181a'; c.lineWidth = 1.2; c.stroke() } }
}
