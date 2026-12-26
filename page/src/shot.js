// The first thing on the page is a photograph-grade render of the whole machine (renders/, made from our own solids).
// It holds for two seconds and then becomes the live machine: the picture is moved, turned and enlarged until one of its blades
// lies on the live blade, tip on tip and hub on hub, while it fades. page/src/shots.json holds the two points in each crop.
import { V, tipView, project } from './view.js'
const HOLD = 1900, LEAST = 700 // ms since the picture was first painted; and at the least since it was ready to be seen by this script
export function makeShot(app) {
  const el = document.getElementById('shot'), img = el && el.querySelector('img'), P = app.D.shots, body = document.body; let since = 0, until = 0, tries = 0, timer = 0, now = el
  const h = { up: !!img && body.classList.contains('hero'), img, el }
  if (img) (img.decode ? img.decode() : Promise.resolve()).catch(() => 0).then(() => { since = performance.now(); const p = performance.getEntriesByType('paint').pop(); until = Math.max(since + LEAST, (p ? p.startTime : since) + HOLD) })
  h.held = () => h.up && (!since || performance.now() < until) // still being looked at
  h.warm = () => tries++ < 3 // a few frames of the live picture are drawn behind it, so that the first one seen is not a slow one
  const off = () => { clearTimeout(timer); now.hidden = true; now.classList.remove('gone', 'seat', 'wait'); still() }
  const still = () => { img.style.scale = img.style.translate = img.style.rotate = '' }
  const fade = () => { now.classList.add('gone'); clearTimeout(timer); timer = setTimeout(off, 4000) }
  for (const f of document.querySelectorAll('.shot')) f.addEventListener('transitionend', e => { if (e.target === now && now.classList.contains('gone')) off() })
  const seat = () => { const W = innerWidth, H = innerHeight, p = P[W <= H ? 'tall' : 'wide'], s = Math.max(W / p.w, H / p.h), x0 = (W - p.w * s) * p.at[0], y0 = (H - p.h * s) * p.at[1], on = q => [x0 + q[0] * p.w * s, y0 + q[1] * p.h * s]
    if (!p.tip_in) return null // no points given: the picture only fades
    tipView(app.sim, W, H); const o = [0, 0, 0], q = [0, 0, 0]; for (let i = 0; i < 3; i++) q[i] = app.sim.world(0, 49, i); if (!project(q[0], q[1], q[2], o)) return null; const t1 = [o[0], o[1]]; if (!project(V.root[0], V.root[1], V.root[2], o)) return null
    const t0 = on(p.tip_in), h0 = on(p.hub_in), a = [h0[0] - t0[0], h0[1] - t0[1]], b = [o[0] - t1[0], o[1] - t1[1]]; let turn = (Math.atan2(b[1], b[0]) - Math.atan2(a[1], a[0])) * 180 / Math.PI; turn = ((turn + 540) % 360) - 180
    return { o: t0, dx: t1[0] - t0[0], dy: t1[1] - t0[1], turn, k: Math.hypot(...b) / Math.hypot(...a) } }
  h.leave = () => { if (!h.up) return; h.up = false; body.classList.remove('hero'); const s = !app.reduced && app.s === 1 && P && seat()
    if (s) { el.classList.add('seat'); img.style.transformOrigin = `${s.o[0]}px ${s.o[1]}px`; img.style.scale = s.k; img.style.translate = `${s.dx}px ${s.dy}px`; img.style.rotate = s.turn + 'deg' } // grows first, turns after, so that its edges stay outside the screen
    fade() }
  // a render stands in while the full scene is being drawn for the first time: the opened machine for a place inside it, else the whole one
  h.show = name => { if (!img || h.up) return; if (!now.hidden) off(); now = document.getElementById('shot-' + name) || el; now.hidden = false; now.classList.add('wait') }
  h.hide = () => { if (!img || h.up || now.hidden) return; now.classList.remove('wait'); fade() }
  h.drop = () => { if (!img) return; h.up = false; body.classList.remove('hero'); el.hidden = true }
  if (h.up) for (const k of ['pointerdown', 'keydown', 'wheel']) addEventListener(k, () => { until = 0 }, { once: true, capture: true, passive: true }) // whoever is in a hurry need not wait
  return h
}
