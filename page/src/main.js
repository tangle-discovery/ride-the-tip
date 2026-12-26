import { designGust, windClass } from '../../sim/turbine.js'
import { makeSim } from './sim.js'
import { bladeSections } from './sections.js'
import { makeLite } from './lite.js'
import { makeHand } from './hand.js'
import { makeHud } from './hud.js'
import { makeInside } from './inside.js'
import { makeSound } from './sound.js'
import { CAM } from './view.js'
import { makeShot } from './shot.js'
import { makeLook } from './look.js'

const $ = id => document.getElementById(id), nap = (ms = 0) => new Promise(r => setTimeout(r, ms)), clock = () => performance.now()
const unpack = async id => { const s = $(id).textContent; if (!s) return null; const b = Uint8Array.from(atob(s), c => c.charCodeAt(0)); $(id).textContent = ''; return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() }
const Q = new URLSearchParams(location.search || location.hash.slice(1))

// How fast is this device at the kind of work the full scene asks for? Timed, not guessed from a name.
function gpuTime() { const c = document.createElement('canvas'); c.width = c.height = 192; const g = c.getContext('webgl2', { failIfMajorPerformanceCaveat: true, antialias: false }); if (!g) return 1e3
  const sh = (t, s) => { const o = g.createShader(t); g.shaderSource(o, s); g.compileShader(o); return o }, p = g.createProgram(); g.attachShader(p, sh(g.VERTEX_SHADER, '#version 300 es\nvoid main(){ gl_Position = vec4(vec2(gl_VertexID==1?3.:-1., gl_VertexID==2?3.:-1.),0.,1.); }')); g.attachShader(p, sh(g.FRAGMENT_SHADER, '#version 300 es\nprecision highp float; out vec4 o; void main(){ vec2 a = gl_FragCoord.xy*.01; for(int i=0;i<160;i++) a = fract(sin(a.yx*vec2(12.9,78.2)+a)*4.37); o = vec4(a,0.,1.); }')); g.linkProgram(p); g.useProgram(p)
  const px = new Uint8Array(4), go = () => { const t = clock(); g.drawArrays(g.TRIANGLES, 0, 3); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); return clock() - t }; const a = go(); if (a > 250) return a; const b = Math.min(go(), go()); const x = g.getExtension('WEBGL_lose_context'); x && x.loseContext(); return b }

async function start() {
  const D = JSON.parse(new TextDecoder().decode(await unpack('d')))
  const reduced = matchMedia('(prefers-reduced-motion:reduce)').matches, small = Math.min(innerWidth, innerHeight) < 600
  const sim = makeSim(D.ref, D.start.o, D.start.box, D.start[innerWidth < innerHeight ? 'tall' : 'wide'], D.machine, D.made); sim.info = D.info; sim.weak = D.weak; await nap()
  const sec = bladeSections(D.ref, D.shape); await nap()
  const app = { D, sim, sec, reduced, small, designGust, windClass, slow: 1, s: 1, goal: 1, expose: 0, full: null, fast: false, sound: makeSound(), wx: { U: 11, storm: .06, dusk: .12, target: null }, wreck: { active: false, spin: 0 }, ride: { yaw: 0, tilt: 0, zoom: 1, orbit: { a: -2.25, e: .10, d: 330 } }, Q, CAM }
  if (DISCO) { const t = () => { app.touched = true; document.body.classList.remove('calm') }; addEventListener('click', t, { once: true, capture: true }); $('ov').addEventListener('pointerup', t, { once: true }); let w = innerWidth; addEventListener('resize', () => { if (innerWidth !== w || !app.touched) { w = innerWidth; if (app.look.on && !app.look.verb && !app.look.hit) app.look.whole() } }) }
  window.__app = app; app.unpack = unpack
  const lite = app.lite = makeLite($('lite'), sim, sec); app.look = makeLook(app); app.hand = makeHand(app); app.hud = makeHud(app); app.inside = makeInside(app); app.shot = makeShot(app)
  let W = 0, H = 0, live = false, tPrev = clock(), cost = 0, gap = 0, seen = 0, soft = false, wasGl = false
  const size = () => { W = innerWidth; H = innerHeight; const d = app.liteDpr = Math.min(devicePixelRatio || 1, small ? 1.5 : 1.25) * (app.slim || 1); lite.size(Math.round(W * d), Math.round(H * d)); app.hand.size(W, H); app.inside.size(W, H); app.hud.layout(); if (app.full) app.full.size() }
  addEventListener('resize', size); size(); document.addEventListener('visibilitychange', () => { tPrev = clock(); seen = gap = 0 })
  await sim.ready; sim.tick(0)

  const atTip = () => Math.abs(app.s - 1) < .02 && Math.abs(app.goal - 1) < .02 && !app.wreck.active && !app.expose
  app.frame = dtReal => { const dt = Math.min(dtReal, .5) * app.slow * (app.haste || 1); sim.wantElev = !!app.full; if (app.look.on) app.s = app.goal = 0; app.hand.story(dt)
    // travelling: anywhere once the full scene is there, and between the tip and the inside of the blade without it
    const mid = x => x > .99 && x < 2.01, go = app.goal - app.s; if ((app.full && app.full.shown) || (!app.inside.none && mid(app.s) && mid(app.goal))) app.s = Math.abs(go) > .0005 ? app.s + Math.sign(go) * Math.min(Math.abs(go), Math.max(.10, Math.abs(go)) * dtReal * (app.reduced ? 1e3 : 1.9)) : app.goal
    const inn = app.inside.frame(dtReal, dt) && !app.look.on
    const w = app.wx, k = 1 - Math.exp(-dt / 6), g = Math.max(0, Math.min(1, (sim.options.U - 12) / 13)); w.storm += ((w.target ?? .06 + .94 * g) - w.storm) * k
    const glNow = app.full && app.full.shown && (app.fast || app.look.on || !atTip()); if (glNow !== wasGl) { wasGl = glNow; document.body.classList.toggle('full', !!glNow) }
    if (inn) ; else if (glNow) app.full.frame(dtReal, dt); else if (sim.state.time > 0 && !app.look.on) lite.draw(w.storm)
    app.hand.draw(dtReal, atTip() && !app.look.on); if (!app.look.on) app.hud.mk.draw(app.hand.ctx); app.hud.update(dtReal, dt); app.sound.update(sim, app); if (!app.byHand) sim.tick(dt) }
  let good = 0, bad = 0; const glNowSlow = () => { if (!app.fast || !wasGl) return bad = 0; bad = app.full.level > 1 && app.full.ms > 90 ? bad + 1 : 0; return bad > 8 }
  const step = now => { const ms = now - tPrev; tPrev = now
    if (app.shot.up) { const ready = sim.state.time > 0 && lite.ok; if (ready && app.shot.warm()) { app.frame(0); document.body.classList.add('moving') } if (!ready || app.shot.held()) return requestAnimationFrame(step); app.shot.leave() }
    // judged by the time between frames, not by what the device says it is: step down at once when they are dear
    if (live && !app.fast && !(app.full && app.full.shown)) { gap += (Math.min(ms, 1500) - gap) * .4; if (++seen > 2 && gap > 90) { if (!soft) { soft = true; lite.soft() } else if ((app.slim || 1) > .6) app.slim = (app.slim || 1) * .7; seen = 0; gap = 0; size() } }
    const w0 = clock(); try { app.frame(Math.min(.5, ms / 1000)) } catch (e) { if (!app.stumbled) console.error('frame', e); app.stumbled = (app.stumbled || 0) + 1; if (app.stumbled > 50) throw e } /* one bad frame must not stop the page */ cost += (clock() - w0 - cost) * .3
    if (!live && sim.state.time > 0 && lite.ok) { live = true; document.body.classList.add('moving') }
    // the choice between painter and full scene stays open, by the time its frames take
    if (glNowSlow()) app.fast = false; else if (app.full && app.full.shown && !app.fast && wasGl && app.full.ms < 24 && ++good > 90) { app.fast = true; good = 0 }
    if (app.byHand) return; const rest = app.full && app.full.shown && !app.fast ? Math.max(40, app.full.ms * 1.2) : cost > 25 ? 40 : 0; app.rested = rest; rest ? setTimeout(() => requestAnimationFrame(step), rest) : requestAnimationFrame(step) }
  app.byHand = !!Q.get('halt'); app.live = () => { live = true; app.shot.drop(); document.body.classList.add('moving') }
  if (!app.byHand) requestAnimationFrame(step)

  // The full scene comes in behind this, in slices, and only takes over when its own frames are quick enough.
  let building = null
  app.build = () => building || (building = (async () => { const { makeFull } = await import('./full.js'); const b = Uint8Array.from(atob($('g').textContent), c => c.charCodeAt(0)); $('g').textContent = ''; const f = await makeFull(app, b, nap, Q); app.full = f; f.size(); return f })().catch(e => { console.error('scene', e); building = null }))
  app.show = () => { app.full.shown = true; if (DISCO) requestAnimationFrame(() => requestAnimationFrame(() => document.body.classList.add('up'))); if (!app.facts) setTimeout(async () => { try { app.facts = JSON.parse(new TextDecoder().decode(await unpack('x'))) } catch (e) { console.warn('facts', e.message); app.facts = {} } }, 300) }
  app.need = async () => { if (app.full && app.full.shown) return; document.body.classList.add('making'); if (!sim.state.broken) app.shot.show(app.goal > 2.5 && app.goal < 8.5 ? 'open' : ''); await nap(60); const f = await app.build(); if (f) { await f.warm(); app.show() } document.body.classList.remove('making'); app.shot.hide() }
  // it opens on the whole machine; where the full scene cannot be drawn, on the ride
  const can = (() => { try { const g = document.createElement('canvas').getContext('webgl2'); if (g) { const x = g.getExtension('WEBGL_lose_context'); x && x.loseContext() } return !!g } catch { return false } })()
  app.can = can; document.body.classList.toggle('one', can); document.body.classList.remove('boot', 'whole') // until here the page stands as it will open
  if (can && !Q.get('tip')) { app.look.enter(); app.look.whole() }
  if (window.__early) { $('limits').textContent = 'What we know is not right'; $('wrong').textContent = 'What we got wrong'; app.hud[window.__early]() }
  if (app.byHand) return
  if (app.look.on) { await nap(30); if (DISCO) await new Promise(r => { requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 60))); setTimeout(r, 600) }) /* the picture first */; sim.tell({ spare: 1 }); const f = await app.build(); if (f) { await f.warm(); if (f.ms < 60) app.fast = true; app.show() } else { document.body.classList.add('up'); app.toTip() } return }
  await new Promise(r => setTimeout(r, app.shot.up ? 350 : 1500)); sim.tell({ spare: 1 }); app.gpu = gpuTime()
  if (app.gpu < 14) { const f = await app.build(); if (!f) return; const ms = await f.warm(); if (ms < 60) { app.fast = true; app.show() } }
}
start().catch(e => { console.error(e); document.body.classList.remove('hero'); const l = $('live'); if (l) l.textContent = 'The live machine could not start here (' + e.message + '). The picture is a render of it.' })
