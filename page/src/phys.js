// The physics, off the main thread: the visitor's turbine, and beside it the ghost, the same machine in the same wind left to its own controller.
// Both step at 0.01 s, so they are bit-identical until a hand moves one of them (validation/copy_check.mjs).
import { prepare, createTurbine } from '../../sim/turbine.js'
import { turbulenceBox, boxSteps } from '../../sim/wind.js'
import { remix } from '../../sim/remix.js'
import { L, G, GRID, INVALID } from './layout.js'
import { output } from './output.js'
import { rest, inTurn } from './rest.js'
let lossOf = null; const out = s => output(s, lossOf, P.scale || 1)
let ref, t, ghost, P, box, seen = 0, adv = 0, head = 0, sweep = 0, redo = 0, base = {}, held = false, twin = true, acc = { a: 0, b: 0, pa: 0, pb: 0, t: 0 }, gust = [0, 0], broken = null, warm = null, goalU = null, ref0 = null, loud = null, lostG = null, land = false, lull = false, rate = .2, rate0 = null
const rows = Array.from({ length: 50 }, () => ({ r: 0, x: 0, y: 0, z: 0, twist: 0 })), w = [0, 0, 0], { NX, NY, NZ, X0, LX, DX, WY, HZ } = GRID, SL = NY * NZ * 4
const blow = async o => { if (!DISCO) return turbulenceBox(o); const g = boxSteps(o); let q; while (!(q = g.next()).done) await rest(); return q.value }
const post = (m, x) => postMessage(m, x || []), zero = () => { acc = { a: 0, b: 0, pa: 0, pb: 0, ta: 0, tb: 0, t: 0 } }
const ALL = Array.from({ length: 50 }, (_, i) => i) // bending of blade 1 at every station, for the picture inside it
const make = o => { base = { ...base, ...o }; t = createTurbine(ref, { prepared: P, box, sections: ALL, ...base }); ghost = null; goalU = null; adv = 0; held = lull = false; twin = true; broken = null; zero(); gust = [0, 0]; seen = 0; lostG = null }
const second = () => ghost || (ghost = createTurbine(ref, { prepared: P, box, ...base })) // made when there is time, or when a hand needs it
const settled = () => { if (warm) { t.copyFrom({ dump: () => ({ ...warm, box }) }); adv = warm.k[1] } } // a machine that has already run for 80 s in this wind
const geo = () => ({ g: P.g, R: P.R, twist: Float32Array.from(P.twist), r: Float32Array.from(P.r), pre: Float32Array.from(P.pre), swp: Float32Array.from(P.swp), fb: P.modesBlade, ft: P.modesTower })
const enc = (v, s, o) => { const q = (v / s + o) * 255; return q < 0 ? 0 : q > 255 ? 255 : q + .5 | 0 }
const slice = (k, out, at) => { const x = (k + .5) * DX + adv, T = t.state.time; let o = at; for (let j = 0; j < NY; j++) for (let i = 0; i < NZ; i++) { t.windInto(x, ((j + .5) / NY - .5) * WY, (i + .5) / NZ * HZ, T, w); out[o++] = enc(w[0], 64, 0); out[o++] = enc(w[1], 32, .5); out[o++] = enc(w[2], 32, .5); o++ } }
const lo = () => Math.ceil((X0 - adv) / DX), hi = () => Math.floor((X0 + LX - adv) / DX) - 1, mod = k => ((k % NX) + NX) % NX
const full = async () => { const d = new Uint8Array(NX * SL); for (let k = lo(), h = hi(); k <= h; k++) { await rest(); slice(k, d, mod(k) * SL) } head = lo(); post({ grid: d }, [d.buffer]) }
const worst = q => { let m = -99; for (const x of q.state.tip) m = Math.max(m, x.flap); return m } // a machine is judged by its worst blade
function follow(dt) { // step both; since the hand came on, keep account of bend and energy
  const on = held || lull; if (!t.state.broken) { t.step(dt); if (on) { acc.ta = Math.max(acc.ta, t.state.towerBaseM); acc.a += out(t.state) * dt; acc.t += dt; acc.pa = Math.max(acc.pa, worst(t)) } }
  if (!twin) { ghost.step(dt); if (on) { acc.tb = Math.max(acc.tb, ghost.state.towerBaseM); if (!ghost.state.broken) acc.b += out(ghost.state) * dt; else if (!lostG) post({ lost: { ...(lostG = ghost.state.broken) } }); acc.pb = Math.max(acc.pb, worst(ghost)) } } // before the first grab the ghost would only repeat the machine
  if (goalU != null && !t.state.broken) { const u = t.options.U, d = Math.max(-rate * dt, Math.min(rate * dt, goalU - u)); if (Math.abs(goalU - u) < 1e-6) goalU = null; else { t.set({ U: u + d }); if (!twin) ghost.set({ U: u + d }) } }
  adv += t.options.U * dt; if (t.state.broken && !broken) { broken = { ...t.state.broken }; post({ broken }) }
  while (seen < t.log.length) post({ log: t.log[seen++].text }) }
function write(b, elev) { const s = t.state, nB = s.tip.length, q = t.q, k = q.length - 5, n = P.tslp[0].length - 1, a = P.tslp[0][n], c = P.tslp[1][n], o = t.options, z = P.scale || 1, g = (twin || !ghost ? t : ghost).state
  b[L.time] = s.time; b[L.az] = s.azimuth; b[L.omega] = s.omega; for (let i = 0; i < nB; i++) { b[L.pitch + i] = s.pitch[i]; b[L.flap + i] = s.rootFlap[i]; b[L.edge + i] = s.rootEdge[i]; const T = s.tip[i]; b[L.tip + 4 * i] = T.flap; b[L.tip + 4 * i + 1] = T.edge; b[L.tip + 4 * i + 2] = T.speed; b[L.tip + 4 * i + 3] = T.clearance }
  b[L.pitchRate] = s.pitchRate; b[L.torque] = s.torque; b[L.power] = out(s); b[L.thrust] = s.thrust; b[L.wind] = s.windHub; b[L.windEst] = s.windEst; b[L.pitchFloor] = s.pitchFloor; b[L.stalled] = s.stalled || 0; b[L.invalid] = Math.max(0, INVALID.indexOf(s.invalid ?? (s.modelValid ? null : 'stall'))); b[L.twist] = s.twist ? s.twist[0] : 0; b[L.g + G.windEst] = g.windEst; b[L.top] = s.towerTop[0]; b[L.top + 1] = s.towerTop[1]; b[L.baseM] = s.towerBaseM; b[L.mudM] = s.mudM; { const r = s.ringUse != null && P.rings && P.rings[s.ringAt]; b[L.ring] = r ? s.ringM[s.ringAt] : s.towerWallM || 0; b[L.ringUse] = r ? s.ringUse : 0; b[L.ringZ] = r ? r.z : 0; b[L.ringLim] = r ? r.limit : 0 } b[L.strain] = s.strain; b[L.strainAt] = s.strainAt; b[L.minClear] = s.minClearance; b[L.valid] = s.modelValid ? 1 : 0; b[L.stopped] = s.stopped ? 1 : 0
  b[L.ry] = q[k] * a + q[k + 1] * c; b[L.rx] = -(q[k + 2] * a + q[k + 3] * c); b[L.adv] = adv; b[L.U] = o.U; b[L.shear] = o.shear; b[L.Hs] = o.Hs; b[L.TI] = o.TI; b[L.gustT0] = gust[0]; b[L.gustA] = gust[1]; b[L.eYou] = acc.a; b[L.eGhost] = acc.b; b[L.pYou] = acc.pa; b[L.pGhost] = acc.pb; b[L.held] = held ? 1 : lull ? 2 : 0; b[L.lock] = s.aeroTorque || 0; b[L.tYou] = acc.ta; b[L.tGhost] = acc.tb; b[L.tHeld] = acc.t
  if (s.sec) b.set(s.sec, L.sec); b[L.B] = nB; for (let i = 0; i < nB; i++) { t.bladeShape(i, rows); for (let j = 0; j < 50; j++) { b[L.shape + (i * 50 + j) * 2] = rows[j].x / z; b[L.shape + (i * 50 + j) * 2 + 1] = rows[j].y / z; b[L.turn + i * 50 + j] = -(rows[j].turn || 0) } b.set(t.bladeWorld(i), L.world + i * 150) }
  b[L.g + G.az] = g.azimuth; b[L.g + G.pitch] = g.pitch[0]; b[L.g + G.power] = out(g); b[L.g + G.flap] = g.tip[0].flap; b[L.g + G.stopped] = g.stopped ? 1 : 0; b[L.g + G.omega] = g.omega; b[L.g + G.broken] = g.broken ? 1 : 0; b[L.g + G.speed] = g.tip[0].speed; b[L.g + G.top] = g.towerTop[0]; b[L.g + G.side] = g.towerTop[1]; (twin || !ghost ? t : ghost).bladeShape(0, rows); for (let j = 0; j < 50; j++) { b[L.gShape + 2 * j] = rows[j].x / z; b[L.gShape + 2 * j + 1] = rows[j].y / z; b[L.gTurn + j] = -(rows[j].turn || 0) }
  if (elev) for (let i = 0; i < 512; i++) b[L.elev + i] = t.elevation(-600 + 1200 * i / 511, s.time) }
onmessage = inTurn(async e => { const m = e.data
  if (m.init) { lossOf = m.ref.loss || null; ref0 = m.ref; land = !!m.machine.onLand; ref = m.made ? { ...m.ref, geom: m.made.geom, controller: m.made.controller } : m.ref; loud = ref; P = prepare(ref, { scale: m.machine.size }); box = await blow({ seed: m.o.seed, ...m.boxSize }); warm = m.warm; make(m.o); settled(); post({ ready: geo() }); await full(); return }
  if (m.remix) { let r; try { r = remix(ref0, m.remix) } catch (e) { post({ refused: e.message }); return } const o = r.options; loud = ref = r.ref; P = o.prepared; land = !!m.remix.onLand; warm = null; box = await blow({ seed: 7, nx: 64, ...o.boxSize }); make({ U: m.remix.U || 11, TI: .10, Hs: o.Hs, Tp: o.Tp, shear: o.shear, dt: o.dt, azimuth0: 1.6, gust: null }); for (let i = 0; i < 120; i++) { await rest(); follow(.05) } post({ ready: geo() }); post({ made: { info: r.info, weak: r.weak, machine: m.remix } }); await full() }
  if (m.fresh) {  if (rate0 != null) { P.ctl.maxPitchRate = rate0; rate0 = null } make(m.fresh); if (m.fresh.settled) settled(); await full() }
  if (m.gust) { gust = [t.state.time + m.gust.delay, m.gust.A]; const g = { gust: { A: m.gust.A, T: 10.5, delay: m.gust.delay } }; t.set(g); if (!twin) ghost.set(g); redo = NX }
  if (m.weather) { const { U, rate: k, ...w } = m.weather; rate = k || .2; if (land) w.Hs = 0; Object.assign(base, w); t.set(w); if (!twin) ghost.set(w); if (U) goalU = base.U = U }
  if (m.hold != null) { if (!held) { held = true; lull = false; twin = false; zero(); lostG = null; second().copyFrom(t); ghost.set({ mode: 'auto' }) } t.set({ mode: 'manual', pitchCmd: m.hold }) }
  // the same gust twice, side by side: this machine meets it with the calm at its front filled in, the ghost as the standard writes it
  if (m.lull) { const { A, delay } = m.lull, w = Array.from({ length: 421 }, (_, i) => { const s = i / 420, v = -.37 * A * Math.sin(3 * Math.PI * s) * (1 - Math.cos(2 * Math.PI * s)); return s < .5 ? Math.max(0, v) : v })
    held = false; twin = false; lull = true; zero(); lostG = null; second().copyFrom(t); ghost.set({ mode: 'auto' }); t.set({ mode: 'auto' }); gust = [t.state.time + delay, A]; ghost.set({ gust: { A, T: 10.5, delay } }); t.set({ gust: { A, T: 10.5, delay, w } }); redo = NX }
  if (m.pitchRate) { rate0 ??= P.ctl.maxPitchRate; P.ctl.maxPitchRate = m.pitchRate }
  if (m.free) t.set({ mode: 'auto' })
  if (m.settle) { held = lull = false; twin = true }
  if (m.set) { Object.assign(base, m.set); t.set(m.set); if (!twin) ghost.set(m.set) }
  if (m.quiet) { const c = loud.controller; ref = m.quiet === 1 ? loud : { ...loud, controller: { ...c, refSpd: c.refSpd * m.quiet, vsRefSpd: c.vsRefSpd * m.quiet } }; P = prepare(ref, { scale: P.scale || 1 }); const d = t; make({ U: d.options.U, azimuth0: d.state.azimuth, gust: null }); for (let i = 0; i < 200; i++) { await rest(); follow(.05) } await full() }
  if (m.grid != null) t.set({ gridLost: m.grid })
  if (m.dt != null) { let d = Math.min(m.dt, 5); while (d > 1e-6) { const h = Math.min(.05, d); follow(h); d -= h }
    let sl = null, id = []; const l = lo(), h = hi(); if (head - l > NX) await full(); else while (head > l) id.push(--head)
    if (m.dt > 0) { const n = redo > 0 ? 10 : 1; redo -= n; for (let i = 0; i < n; i++) { sweep = (sweep + 1) % NX; id.push(l + sweep % (h - l + 1)) } }
    if (id.length) { sl = new Uint8Array(id.length * SL); id.forEach((k, i) => slice(k, sl, i * SL)); id = id.map(mod) }
    write(m.buf, m.elev); post({ buf: m.buf, sl, id }, sl ? [m.buf.buffer, sl.buffer] : [m.buf.buffer]) }
  if (m.beat) { const at = q => prepare({ ...ref, geom: { ...ref.geom, ...q } }).modesTower[0], f = at(m.beat), f2 = at({ ...m.beat, nacMass: m.beat.nacMass + 2e4 }); post({ beat: { f, mass: 2e4 / (f * f / (f2 * f2) - 1) } }) } // the swinging mass: what a little more weight does to the beat
  if (m.spare) second()
  if (m.farm) { const r = remix(m.ref, m.farm), Q = r.options.prepared, g = Q.g; post({ geom: { R: Q.R, hub: g.hubH, blade: Q.bladeMass, fb: Q.modesBlade[0], ft: Q.modesTower[0] } }) // a year is added up from steady winds
    for (const U of [4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 20, 25]) { const q = createTurbine(r.ref, { ...r.options, U, TI: 0, Hs: 0 }), T = 70; while (q.state.time < T) { await rest(); q.step(.25) }
      let p = 0, n = 0; while (q.state.time < T + 16) { await rest(); q.step(.05); p += output(q.state, m.ref.loss, Q.scale || 1); n++ } post({ U, P: p / n }) } post({ done: true }) }
})
