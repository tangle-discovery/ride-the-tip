// The machine every script in run/ uses. That is the switch: MACHINE=drawn (default), MACHINE=published, or MACHINE=weights (drawn weights on the published stiffness). See sim/drawn.js.
import fs from 'node:fs'; import { createHash } from 'node:crypto'; import { machine } from '../sim/drawn.js'; import { prepare } from '../sim/turbine.js'
const rd = f => JSON.parse(fs.readFileSync(new URL(f, import.meta.url)))
export const which = process.env.MACHINE || 'drawn', ref0 = rd('../data/reference.json'), drawn = rd('machine_drawn.json')
if (!['drawn', 'published', 'weights'].includes(which)) throw new Error('MACHINE is drawn, published or weights')
export const mark = createHash('sha256').update(JSON.stringify([drawn.geom, drawn.elastic, drawn.support])).digest('hex').slice(0, 12) // which weighing a result belongs to
export const refOf = (w = which, o) => w === 'published' ? ref0 : machine(ref0, drawn, w === 'weights' ? { stiffness: 'published' } : o)
export const ref = refOf(), prepared = prepare(ref)
// The everyday sea: expected wave height and period for each wind at the design site, US East Coast, from the file that comes with the reference turbine (Documentation/ArchetypeOffshoreSites-DistributionParameters.xlsx, sheet DLC Inputs). Before 24 December an assumed formula stood here
const SITE = [[4, 1.102, 8.515], [6, 1.179, 8.310], [8, 1.316, 8.006], [10, 1.537, 7.651], [12, 1.836, 7.441], [14, 2.188, 7.461], [16, 2.598, 7.643], [18, 3.061, 8.047], [20, 3.617, 8.521], [22, 4.027, 8.987], [24, 4.516, 9.452]]
const site = (U, c) => { const u = Math.max(4, Math.min(24, U)), k = Math.min(9, Math.floor((u - 4) / 2)), a = SITE[k], b = SITE[k + 1]; return +(a[c] + (b[c] - a[c]) * (u - a[0]) / 2).toFixed(2) }
export const Hs = U => site(U, 1), Tp = U => site(U, 2)
export const STORM = { Hs: 10.1, Tp: 16.3 } // fifty years, 30 m of water: run/storm_sea.py
export const settings = rd('settings.json'), stopPitch = process.env.STOP_PITCH ? JSON.parse(process.env.STOP_PITCH) : settings.stop_pitch   // pitch program of the emergency stop
// one list, or two with the blade angle at the loss as the switch: { switch_deg, below: list, above: list }
const ways = Array.isArray(stopPitch) ? [stopPitch] : [stopPitch.below, stopPitch.above]; if ((!Array.isArray(stopPitch) && !(stopPitch.switch_deg > 0)) || ways.some(w => !Array.isArray(w) || !w.length || w.some((q, i) => q.length !== 2 || !(q[1] > 0) || (i ? q[0] <= w[i - 1][0] : q[0] !== 0)))) throw new Error('stop_pitch: [[0, deg/s], [later second, deg/s], ...] or { switch_deg, below: [...], above: [...] }')
export const stopWay = deg => Array.isArray(stopPitch) ? stopPitch : deg < stopPitch.switch_deg ? stopPitch.below : stopPitch.above
// a stop counts only when the machine was in service until the grid went: call this at the loss, before the order. Without it a machine already parked (the core's cut-out at 25 m/s) passes for a gentle stop
export const inService = t => { const q = t.log.find(q => /blades to feather/.test(q.text)); if (q || t.state.stopped || t.options.mode === 'feather') throw new Error(`no stop: before the grid went she was already shutting down${q ? ` (${q.t} s: ${q.text})` : ', parked from the start'}`) }
// the gust travels with the wind and is timed at the axis of the tower; the hub stands upwind and meets it this many seconds sooner. Set it off so much later and it reaches the hub when it reaches the whole field of OpenFAST
export const gustLate = U => prepared.g.overhang / U
// what leaves the terminals of the generator, W: for the drawn machine shaft power less the losses of its own generator (run/generator_losses.json), for the published one its 95.756 %. Loads do not know of it
// page/rating.json is the one switch, for page and runs alike: 'drawn' only when the cooling is drawn
const LOSS = rd('generator_losses.json').abc, OWN = which !== 'published' && rd('../page/rating.json').generator === 'drawn'
export const rating = rd('../page/rating.json').generator; if (!['published', 'drawn'].includes(rating)) throw new Error('page/rating.json: generator is published or drawn')
export const output = S => outputOf(S, OWN ? 'drawn' : 'published')
export const outputOf = (S, kind) => { if (kind !== 'drawn' || !(S.torque > 0)) return S.power; const n = S.omega * 30 / Math.PI, T = S.torque / 1e6; return S.torque * S.omega - 1e3 * (LOSS[0] * T * T + LOSS[1] * n + LOSS[2] * n * n) }
const sayWay = p => p.map(([s, v], i) => `${i ? `, from ${s} s on ` : ''}${v}`).join('') + ' degrees a second'
export const sayPitch = p => Array.isArray(p) ? sayWay(p) : `${sayWay(p.below)} when the blades stand below ${p.switch_deg} degrees at the loss, else ${sayWay(p.above)}`
// what each ring of the tower carries: the file of analysis/strength when it is there and belongs to these walls, else the core's own sum
const file = new URL('../analysis/strength/ring_limits.json', import.meta.url)
export function ringLimits(P, name) {
  const own = P.rings.map(r => ({ z: +r.z.toFixed(1), wall: r.t * 1e3, carries: r.limit, from: 'the sum in sim/turbine.js' })); if (name !== 'drawn' || !fs.existsSync(file)) return own
  const f = JSON.parse(fs.readFileSync(file)); return own.map(r => { const q = f.rings.find(q => Math.abs(q.z - r.z) < .1); if (!q) throw new Error(`analysis/strength/ring_limits.json has no ring at ${r.z} m`)
    if (Math.abs(q.wall_mm / r.wall - 1) > .03) throw new Error(`analysis/strength/ring_limits.json is about another tower: ${q.wall_mm} mm at ${r.z} m, the weighed solids have ${r.wall.toFixed(1)}`)
    if (!(q.carries_MNm > 0)) throw new Error(`ring_limits.json: no carries_MNm at ${r.z} m`); return { ...r, carries: q.carries_MNm * 1e6, own: r.carries, from: 'analysis/strength/ring_limits.json', factors: { material: f.gamma_material, weight: f.gamma_weight, load: f.gamma_load } } }) }
// share of the strength used with the factors of a design standard: as used() in analysis/strength/tower_walls.py
export function shareWithFactors(r, ring, M, kind) { const g = ring.factors; if (!g) return null; const A = Math.PI * r.t * (r.D - r.t), W = Math.PI / 32 * (r.D ** 4 - (r.D - 2 * r.t) ** 4) / r.D, s = ring.carries / W + r.N / A; return (M * (g.load[kind] ?? 1.35) / W + g.weight * r.N / A) * g.material / s }
