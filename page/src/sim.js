// The page's side of the physics worker: the turbine of CONTRACT.md, one tick old at most.
import { L, G, GRID, MB, INVALID } from './layout.js'
import { inPage } from './inpage.js'
export const worker = () => DISCO ? inPage(WORKER) : new Worker(URL.createObjectURL(new Blob([WORKER], { type: 'text/javascript' })))
export function makeSim(ref, o, boxSize, warm, machine, made) {
  const w = worker(), { NX, NY, NZ, LX, WY, HZ } = GRID, SL = NY * NZ * 4, grid = new Uint8Array(NX * SL)
  let b = new Float32Array(L.size), spare = new Float32Array(L.size), busy = false, due = 0, wait = null, ok
  const st = { time: 0, azimuth: 0, omega: 0, pitch: [0, 0, 0, 0, 0], pitchRate: 0, torque: 0, power: 0, thrust: 0, windHub: 0, windEst: 0, pitchFloor: 0, towerTop: [0, 0], towerBaseM: 0, mudM: 0, rootFlap: [0, 0, 0, 0, 0], rootEdge: [0, 0, 0, 0, 0], tip: [0, 1, 2, 3, 4].map(() => ({ flap: 0, edge: 0, speed: 0, clearance: 99 })), strain: 0, strainAt: 0, minClearance: 99, modelValid: true, stopped: false, broken: null }
  const s = { ready: null, b, grid, gridNew: 1, yaw: 0, scale: machine.size, B: machine.blades, land: !!machine.onLand, machine: { ...machine }, weak: [], info: null, making: false, geo: null, state: st, options: { U: o.U, shear: .14, Hs: 0, TI: 0 }, onlog: null, wantElev: false, ry: 0, rx: 0, adv: 0, gust: { t0: 0, A: 0 }, ghost: { az: 0, pitch: 0, power: 0, flap: 0, stopped: 0, omega: 0, broken: 0, speed: 0, windEst: 0 }, eYou: 0, eGhost: 0, pYou: 0, pGhost: 0, tYou: 0, tGhost: 0, held: false, lull: false }
  s.ready = new Promise(r => { ok = r })
  const read = () => { s.b = b; st.time = b[L.time]; st.azimuth = b[L.az]; st.omega = b[L.omega]; s.B = b[L.B] || s.B; st.invalid = INVALID[b[L.invalid]] || null; st.twist = b[L.twist]; st.lock = b[L.lock]; for (let i = 0; i < MB; i++) { st.pitch[i] = b[L.pitch + i]; st.rootFlap[i] = b[L.flap + i]; st.rootEdge[i] = b[L.edge + i]; const T = st.tip[i], k = L.tip + 4 * i; T.flap = b[k]; T.edge = b[k + 1]; T.speed = b[k + 2]; T.clearance = b[k + 3] }
    st.pitchRate = b[L.pitchRate]; st.torque = b[L.torque]; st.power = b[L.power]; st.thrust = b[L.thrust]; st.windHub = b[L.wind]; st.windEst = b[L.windEst]; st.pitchFloor = b[L.pitchFloor]; st.stalled = b[L.stalled]; st.towerTop[0] = b[L.top]; st.towerTop[1] = b[L.top + 1]; st.towerBaseM = b[L.baseM]; st.mudM = b[L.mudM]; st.ringM = b[L.ring]; st.ringZ = b[L.ringZ]; st.ringLim = b[L.ringLim]; st.strain = b[L.strain]; st.strainAt = b[L.strainAt]; st.minClearance = b[L.minClear]; st.modelValid = b[L.valid] > .5; st.stopped = b[L.stopped] > .5
    s.ry = b[L.ry]; s.rx = b[L.rx]; s.adv = b[L.adv]; const p = s.options; p.U = b[L.U]; p.shear = b[L.shear]; p.Hs = b[L.Hs]; p.TI = b[L.TI]; s.gust.t0 = b[L.gustT0]; s.gust.A = b[L.gustA]; for (const k in G) s.ghost[k] = b[L.g + G[k]]; s.eYou = b[L.eYou]; s.eGhost = b[L.eGhost]; s.pYou = b[L.pYou]; s.pGhost = b[L.pGhost]; s.held = b[L.held] === 1; s.lull = b[L.held] === 2; s.tYou = b[L.tYou]; s.tGhost = b[L.tGhost] }
  w.onmessage = e => { const m = e.data
    if (m.buf) { spare = b; b = m.buf; if (m.sl) { for (let i = 0; i < m.id.length; i++) grid.set(m.sl.subarray(i * SL, (i + 1) * SL), m.id[i] * SL); s.gridNew++ } busy = false; read(); if (wait) { const r = wait; wait = null; r() } }
    else if (m.grid) { grid.set(m.grid); s.gridNew++ } else if (m.beat) { if (s.onbeat) s.onbeat(m.beat) } else if (m.lost) s.ghost.lost = m.lost; else if (m.refused) { s.making = false; if (s.onrefused) s.onrefused(m.refused) } else if (m.ready) { s.geo = axis(m.ready); ok(s) } else if (m.made) { s.making = false; s.info = m.made.info; s.weak = m.made.weak; s.scale = m.made.machine.size; s.land = !!m.made.machine.onLand; if (s.onmade) s.onmade() } else if (m.broken) st.broken = m.broken; else if (m.log && s.onlog) s.onlog(m.log) }
  w.onerror = e => console.error('physics', e.message)
  w.postMessage({ init: 1, ref, o, boxSize, warm, machine, made })
  s.tell = m => w.postMessage(m)
  s.tick = dt => { due += dt; if (busy || !s.geo) return; busy = true; const d = Math.min(due, .5); due = 0; w.postMessage({ dt: d, buf: spare, elev: s.wantElev }, [spare.buffer]) }
  s.step = dt => new Promise(r => { const go = () => { if (busy) { wait = go; return } busy = true; wait = r; w.postMessage({ dt, buf: spare, elev: s.wantElev }, [spare.buffer]) }; go() }) // for photographs
  s.turn = (i, k) => b[L.turn + i * 50 + k]; s.gTurn = k => b[L.gTurn + k]
  s.fresh = q => { st.broken = null; s.ghost.lost = null; w.postMessage({ fresh: q }) }
  s.remake = U => { s.making = true; st.broken = null; s.ghost.lost = null; w.postMessage({ remix: { ...s.machine, U } }) }
  // the physics follows the line where the air forces attack, up to 0.4 m beside the pitch axis; the skin and every part in it are drawn round the pitch axis, so the same bend is laid on that
  let off = null; const axis = g => { const z = g.r[49] / 117; off = [0, 1].map(k => Float32Array.from(g.pre, (p, i) => k ? -g.swp[i] : ref.axis[i] * z - p)); g.pre = Float32Array.from(g.pre, (p, i) => p + off[0][i]); g.swp = new Float32Array(50); return g }
  s.shape = (bl, i, k) => b[L.shape + (bl * 50 + i) * 2 + k] + (off ? off[k][i] : 0)
  s.gShape = (i, k) => b[L.gShape + i * 2 + k]
  s.world = (bl, i, k) => b[L.world + bl * 150 + i * 3 + k]
  s.elevation = x => { const f = Math.min(510.99, Math.max(0, (x + 600) / 1200 * 511)), i = f | 0; return b[L.elev + i] * (1 - f + i) + b[L.elev + i + 1] * (f - i) }
  s.windU = (x, y, z) => { let a = Math.floor((x - s.adv) / LX * NX); a = ((a % NX) + NX) % NX; let j = (y / WY + .5) * NY | 0, i = z / HZ * NZ | 0; j = j < 0 ? 0 : j >= NY ? NY - 1 : j; i = i < 0 ? 0 : i >= NZ ? NZ - 1 : i; return grid[((a * NY + j) * NZ + i) * 4] / 255 * 64 } // nearest cell of the same field
  return s
}
