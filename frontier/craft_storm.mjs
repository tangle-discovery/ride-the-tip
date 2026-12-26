// Row leave-it-free-in-a-storm: is a rotor locked in a storm worse off than one left free to turn? Putnam 1948, p. 201, guessed 10 % on the worst blade load.
// usage: node frontier/craft_storm.mjs [seconds]   writes frontier/craft_storm.json. Blades feathered, no grid. 50 m/s at hub height is the class I fifty-year ten-minute wind; 11 % turbulence and shear 0.11 as the standard asks for that case.
// Tried and left out: nose 20 degrees off the wind. There the model's blades shake themselves until the tower gives way, locked or free, with over half the blade stalled; that is the row edge-stopped-rotor, and the model is not to be trusted in it.
// Every case sees the same wind (same seed), so a difference is the lock and nothing else. Largest over all three blades after 40 s.
import fs from 'node:fs'
import { createHash } from 'node:crypto'
import { createTurbine, prepare } from '../sim/turbine.js'
import { turbulenceBox } from '../sim/wind.js'
const core = Object.fromEntries(['turbine.js', 'beam.js', 'wind.js'].map(n => [n, createHash('sha256').update(fs.readFileSync(new URL('../sim/' + n, import.meta.url))).digest('hex').slice(0, 12)])) // which core this was run on
const ref = JSON.parse(fs.readFileSync(new URL('../data/reference.json', import.meta.url))), prepared = prepare(ref), soft = prepare({ ...ref, geom: { ...ref.geom, towerBaseLimit: null, strainLimit: null } }), T = +(process.argv[2] || 120), W = 40, D = Math.PI / 180, dt = 0.05, boxes = {}
function run({ U, yaw, seed, how, pitch = 90 }) {
  const t = createTurbine(ref, { prepared: pitch === 90 ? prepared : soft, box: boxes[seed] ??= turbulenceBox({ seed }), U, TI: 0.11, shear: 0.11, Hs: 0, Tp: 7, seed, yawError: yaw * D, mode: 'feather', pitch0: pitch * D, omega0: how === 'free' ? 0.001 : 0, azimuth0: how === 'locked, one down' ? Math.PI / 3 : 0, fixed: how !== 'free', gridLost: true, protect: false, dt: 0.02 }), S = t.state
  let flap = 0, edge = 0, root = 0, tower = 0, twist = 0, sum = 0, k = 0, turns = 0, stall = 0, most = 0, tw = 0
  while (S.time < T + W && !S.broken) { t.step(dt); if (S.time < W) continue; for (let b = 0; b < 3; b++) { flap = Math.max(flap, Math.abs(S.rootFlap[b])); edge = Math.max(edge, Math.abs(S.rootEdge[b])); root = Math.max(root, Math.hypot(S.rootFlap[b], S.rootEdge[b])) }
    tower = Math.max(tower, S.towerBaseM); twist = Math.max(twist, Math.abs(S.aeroTorque)); sum += S.aeroTorque; k++; turns += Math.abs(S.omega) * dt / 2 / Math.PI; most = Math.max(most, Math.abs(S.omega)); stall = Math.max(stall, S.stalled) }
  const m = x => +(x / 1e6).toFixed(1); return { U, yaw, seed, how, pitch, outOfPlane_MNm: m(flap), inPlane_MNm: m(edge), root_MNm: m(root), towerFoot_MNm: m(tower), rotorTorqueMax_MNm: m(twist), rotorTorqueMean_MNm: m(sum / k), turnsPerHour: +(turns / (k * dt) * 3600).toFixed(0), rpmMax: +(most * 30 / Math.PI).toFixed(2), stalledShare: +stall.toFixed(2), broken: S.broken && S.broken.why } }
const out = { core, ratedTorque_MNm: +(prepared.ctl.ratedTq / 1e6).toFixed(1), seconds: T, runs: [] }, t0 = Date.now()
for (const yaw of [0, 8]) for (const seed of [1, 2, 3]) for (const how of ['locked, one up', 'locked, one down', 'free']) { const r = run({ U: 50, yaw, seed, how }); out.runs.push(r); console.log(JSON.stringify(r), ((Date.now() - t0) / 1000).toFixed(0) + ' s') }
const mean = q => q.reduce((a, b) => a + b, 0) / q.length, r1 = x => +x.toFixed(1)
// Putnam's own case: locked upright AND locked at the working blade angle. The model's breaking limits are switched off here so the load can be read.
out.flat = [1, 2, 3].map(seed => { const r = run({ U: 50, yaw: 0, seed, how: 'locked, one up', pitch: 0 }); console.log(JSON.stringify(r)); return r })
// one number per wind: the two locked positions are averaged, not the worse picked, or the lock would look bad only for having had two throws
out.summary = [0, 8].map(yaw => { const o = { yaw }; for (const k of ['outOfPlane_MNm', 'inPlane_MNm', 'root_MNm', 'towerFoot_MNm', 'rotorTorqueMax_MNm']) { const g = (how, f) => out.runs.filter(r => r.yaw === yaw && (r.how === 'free') === (how === 'free')).map(r => r[k]), L = g('locked'), F = g('free'); o[k] = { locked: r1(mean(L)), locked_range: [Math.min(...L), Math.max(...L)], free: r1(mean(F)), free_range: [Math.min(...F), Math.max(...F)], saved_pct: Math.round(100 * (1 - mean(F) / mean(L))) } } return o })
fs.writeFileSync(new URL('craft_storm.json', import.meta.url), JSON.stringify(out, null, 1)); console.log(JSON.stringify(out.summary, null, 0))
