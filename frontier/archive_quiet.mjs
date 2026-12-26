// Row quiet-broke-the-studs (MOD-1, 1980-81): if this machine is slowed to be quieter, does it walk into one of its own notes?
// Run: node frontier/archive_quiet.mjs [held|capped|samples]   writes frontier/archive_quiet.json
// 1 hand: speeds at which one, two and three beats a turn meet the tower and the shaft   2 rotor held at each speed, steady sheared wind (5 m/s for the slow speeds: at 9 m/s the blades would stall below 4 rpm and the model has no dynamic stall)   3 the speed limit lowered inside the published controller, turbulent wind, one seed
// Loads are 1 Hz damage-equivalent, rainflow; exponent 4 for the steel tower base, 10 for the blade root. No waves, so that the rotor's own beat is not hidden.
import fs from 'node:fs'
import { createTurbine, prepare } from '../sim/turbine.js'
import { del, sd, mean, noRepeat } from './archive_tools.mjs'
const ref = JSON.parse(fs.readFileSync(new URL('../data/reference.json', import.meta.url))), P = prepare(ref), c = ref.controller, rpm = 30 / Math.PI, r = (x, n = 3) => +x.toFixed(n), dt = 0.05
const fT = P.modesTower[0], lo = c.minSpd * rpm, hi = c.refSpd * rpm
// shaft: torsion spring from the published ElastoDyn deck (DTTorSpr); rotor inertia is the controller's weJ less the generator
const K = 69737644900, Jg = 1836784, Jr = c.weJ - Jg
const hand = { tower_Hz: r(fT, 4), slowest_rpm: r(lo, 2), fastest_rpm: r(hi, 2), oneP_Hz: [r(lo / 60), r(hi / 60)], threeP_Hz: [r(3 * lo / 60), r(3 * hi / 60)], rpm_1P_meets_tower: r(60 * fT, 2), rpm_2P_meets_tower: r(30 * fT, 2), rpm_3P_meets_tower: r(20 * fT, 2),
  threeP_over_tower_at_slowest: r(3 * lo / 60 / fT, 2), tower_over_oneP_at_fastest: r(fT / (hi / 60), 2), shaft_Hz_generator_free: r(Math.sqrt(K * (1 / Jg + 1 / Jr)) / 2 / Math.PI, 1), shaft_Hz_generator_held: r(Math.sqrt(K / Jr) / 2 / Math.PI, 2),
  mod1: { oneP_over_shaft: r(0.383 / 0.41, 2), source: 'NASA TM-82721 p. 18-20' } }
function run(opt, T0, T, cap) { const R = cap ? { ...ref, controller: { ...c, refSpd: Math.min(c.refSpd, cap / rpm), vsRefSpd: Math.min(c.vsRefSpd, cap / rpm * c.vsRefSpd / c.refSpd) } } : ref
  const t = createTurbine(R, { dt: 0.02, Hs: 0, Tp: 7, boxSize: noRepeat(opt.U, T0 + T), ...(cap ? { prepared: prepare(R) } : { prepared: P }), ...opt }), tb = [], ts = [], fl = [], ed = [], pw = [], om = [], eb = [], es = [] // eb, es: the stretch before the counted one, to see whether the motion has settled
  for (let i = 0; i < (T0 + T) / dt; i++) { t.step(dt); if (i * dt >= T0 - T && i * dt < T0) { eb.push(t.state.towerBaseFA / 1e6); es.push(t.state.towerBaseSS / 1e6) } if (i * dt >= T0) { tb.push(t.state.towerBaseFA / 1e6); ts.push(t.state.towerBaseSS / 1e6); fl.push(t.state.rootFlap[0] / 1e6); ed.push(t.state.rootEdge[0] / 1e6); pw.push(t.state.power / 1e6); om.push(t.state.omega * rpm) } }
  return { towerDEL4: r(del(tb, 4, T), 2), towerSd: r(sd(tb), 2), towerSideDEL4: r(del(ts, 4, T), 2), changeSinceStretchBefore_pct: T0 >= T ? [r(100 * (del(tb, 4, T) / del(eb, 4, T) - 1), 0), r(100 * (del(ts, 4, T) / del(es, 4, T) - 1), 0)] : null, broken: t.state.broken?.part ?? null, flapDEL10: r(del(fl, 10, T), 2), edgeDEL10: r(del(ed, 10, T), 2), power_MW: r(mean(pw), 2), powerSd_pct: r(100 * sd(pw) / mean(pw), 1), rpm: [r(Math.min(...om), 2), r(mean(om), 2), r(Math.max(...om), 2)] } }
const file = new URL('archive_quiet.json', import.meta.url), part = process.argv[2] || 'both', old = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file)) : {}
const out = { units: 'MN m, MW, rpm', core: 'sim/turbine.js with sim/rosco.js; root flap spread reads about 9 % high against OpenFAST in the same wind', hand, held: old.held ?? [], capped: old.capped ?? [] }
if (part === 'both' || part === 'held') out.held = [[5, 3], [5, 3.25], [5, 20 * fT], [5, 3.7], [5, 4.2], [5, 5], [9, 5], [9, 6], [9, 7.56]].map(([U, n]) => ({ U, held_rpm: r(n, 2), threeP_Hz: r(n / 20, 3), ...run({ U, TI: 0, shear: 0.14, fixed: true, omega0: n / rpm, protect: false }, 600, 60) }))
if (part === 'both' || part === 'capped') out.capped = [[9, 0], [9, 5.05], [11, 0], [11, 6.5], [11, 6], [11, 5.5], [11, 5.05]].map(([U, cap]) => ({ U, cap_rpm: cap || 'none', ...run({ U, TI: 0.12, shear: 0.14, seed: 3 }, 40, 240, cap) }))
// 4 the question of 3 with three wind samples of ten minutes: the tower's sideways swing dies so slowly (minutes) that four minutes of one sample say little
out.cappedThreeSamples = old.cappedThreeSamples ?? []
if (part === 'samples') { out.held = old.held; out.capped = old.capped; const caps = [0, 6, 5.05], rows = caps.flatMap(cap => [3, 4, 5].map(seed => ({ U: 11, cap_rpm: cap || 'none', seed, ...run({ U: 11, TI: 0.12, shear: 0.14, seed }, 120, 600, cap) })))
  out.cappedThreeSamples = rows; out.cappedMeans = caps.map(cap => { const q = rows.filter(x => x.cap_rpm === (cap || 'none')), m = k => r(mean(q.map(x => x[k])), 1); return { cap_rpm: cap || 'none', towerDEL4: m('towerDEL4'), towerSideDEL4: m('towerSideDEL4'), power_MW: m('power_MW') } }) }
fs.writeFileSync(file, JSON.stringify(out, null, 1)); console.log(JSON.stringify(hand)); console.table(out.held); console.table(out.capped)
