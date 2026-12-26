// The tower's own beat against the turn of the rotor, felt on the machine: take heavy parts off, put them back, and see how far the same small push rocks it.
// The beat comes from sim/turbine.js (prepare: the bent tower with this weight on top); the weights from run/machine_drawn.json; the rocking from one swinging mass with that beat, pushed once a turn.
import * as THREE from 'three'
const NAME = { stator: 'coils', genrotor: 'magnets', electrical: 'transformer', cover: 'cover', cooling: 'coolers', deck: 'floors and crane' }
const HASTE = 4, MORE = 100, UNEVEN = 200 * 40, ZETA = .01 // time runs faster, the sway is drawn larger; one blade 200 kg too heavy 40 m out, and 1 % damping: both assumed
// The shaft, its bearings and the bedplate stay: everything else hangs on them.
export function makeBeat(app) {
  const c = app.crew, D = app.D.beat, geom = app.D.ref.geom, ids = Object.keys(NAME).filter(k => D.t[k]).sort((a, b) => D.t[b][0] - D.t[a][0]), off = new Set(), slot = {}, go = {}, of = ids.map(() => [])
  ids.forEach((k, i) => { slot[k] = 10 + i; go[k] = 0 }); for (let q = 0; q < c.ns; q++) { const i = ids.indexOf(c.items[c.slotItem[q]].P.group); if (i >= 0) of[i].push(q) }
  const b = { on: false, off, ids, NAME, f: D.drawn, mass: 0, soil: false, paper: false, ph: 0, y: 0, v: 0, changed: null, D }
  // weight, its middle and its spread on top of the tower without what was taken off
  const top = () => { let M = geom.nacMass + geom.hubMass + 3 * D.blade, c0 = geom.topOffset, I = geom.topInertia, s = M * c0, q = I / D.share + M * c0 * c0, m = 0; for (const k of off) { const [kg, x, z] = D.t[k]; M -= kg; m += kg; s -= kg * z; q -= kg * (z * z) } const cc = s / M; return { nacMass: geom.nacMass - m, topOffset: cc, topInertia: Math.max(1e6, (q - M * cc * cc) * D.share) } }
  const ask = () => app.sim.tell({ beat: top() }); app.sim.onbeat = r => { b.f = r.f * D.cal; b.mass = r.mass; b.changed && b.changed() }
  b.hz = () => (b.paper ? D.paper : b.f) * (b.soil ? D.soil : 1); b.turn = D.turn; b.more = () => { const r = b.turn / b.hz(); return 1 / Math.hypot(1 - r * r, 2 * ZETA * r) }
  b.slow = () => { const w = 2 * Math.PI * b.hz(), W = 2 * Math.PI * b.turn; return b.mass ? UNEVEN * W * W / (b.mass * w * w) : 0 } // how far the same push leans it when it comes slowly, m
  b.tons = () => (geom.nacMass + geom.hubMass + 3 * D.blade - [...off].reduce((a, k) => a + D.t[k][0], 0)) / 1e3
  b.flip = k => { if (!slot[k]) return false; b.paper = false; off.has(k) ? off.delete(k) : off.add(k); if (!off.has(k)) for (const q of of[ids.indexOf(k)]) c.put(q, 0, 0, 0, slot[k]); ask(); return true }
  b.back = () => { for (const k of [...off]) b.flip(k); b.paper = false }
  b.set = on => { if (on === b.on) return; b.on = on; if (on) { ids.forEach((k, i) => { for (const q of of[i]) c.put(q, 0, 0, 0, slot[k]) }); c.moving = true; ask(); b.y = b.v = 0 } else { off.clear(); for (const k of ids) { go[k] = 0; c.body[slot[k]].set(0, 0, 0, 0) } of.forEach(l => { for (const q of l) c.put(q, 0, 0, 0, 0) }); c.moving = false; app.sway = 0; app.spin = null } c.dirty = true }
  let gone = {}; b.tick = dt => { const T = dt * app.slow * HASTE, n = Math.max(1, Math.ceil(T / .05)), h = T / n, w = 2 * Math.PI * b.hz(), W = 2 * Math.PI * b.turn, a = b.slow() * w * w
    for (let i = 0; i < n; i++) { b.ph += W * h; b.v += (a * Math.sin(b.ph) - w * w * b.y - 2 * ZETA * w * b.v) * h; const was = b.y; b.y += b.v * h; if (was < 0 && b.y >= 0) { b.beatAt = performance.now(); try { navigator.vibrate && navigator.vibrate(Math.min(60, 8 * b.more())) } catch {} } }
    app.sway = b.y * MORE; app.spin = b.ph
    for (const k of ids) { const g = off.has(k) ? 1 : 0; if (go[k] === g && gone[k] === g) continue; go[k] += Math.sign(g - go[k]) * Math.min(Math.abs(g - go[k]), app.byHand ? 1 : dt / .9); const e = go[k] * go[k] * (3 - 2 * go[k]); c.body[slot[k]].set(0, 0, 26 * e, Math.min(.98, e * 1.1)); if (go[k] === g && gone[k] !== g) { gone[k] = g; if (g) for (const q of of[ids.indexOf(k)]) c.put(q, 0, 0, 0, -1) } c.dirty = true } }
  b.MORE = MORE; b.HASTE = HASTE; return b
}
