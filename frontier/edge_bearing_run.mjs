// One 10-minute run read twice: once by the pitch bearing, once by the main bearings. usage: edge_bearing_run.mjs U seed   prints one JSON line
// 4 to 24 m/s: the committed load series (analysis/loads, three wind samples, waves). Below and above that the machine idles, and is run here in still water.
// Wind is the core's own turbulence box, long enough not to repeat. Time step 0.02 s: against 0.01 it moves the spread of pitch, tilt and yaw by under half a percent (14 m/s, 100 s). Below 3 and above 25 m/s the machine idles with feathered blades.
// OURS, not the reference's: pitch bearing 130 balls of 100 mm a row, two rows, 5440 mm (cad/params.py); main bearing roller sets (analysis/bearings/bearings.py).
import { windClass } from '../sim/turbine.js'
import { run, stat, ref } from './edge_tools.mjs'
import { loadSeries } from './archive_tools.mjs'
const U = +process.argv[2], seed = +process.argv[3], idle = U < 3 || U > 25, fromSeries = () => { const c = loadSeries(U, seed), a = c.azimuth_rad, f = [c.flap1_Nm, c.flap2_Nm, c.flap3_Nm], hub = g => a.map((x, i) => f.reduce((s, m, b) => s + m[i] * g(x + b * 2 * Math.PI / 3), 0)); return { broken: null, log: [], s: { time: c.t_s, omega: c.omega_rad_s, pitch: c.pitch1_rad, thrust: c.thrust_N, f1: f[0], yaw: hub(Math.sin), tilt: hub(Math.cos) } } },
  { s, broken, log } = !idle ? fromSeries() : run({ U, TI: windClass(U), seed, shear: 0.14, dt: 0.02, protect: false, ...(idle ? { mode: 'feather', pitch0: Math.PI / 2, omega0: 0.01 } : {}) }), n = s.time.length, D2R = Math.PI / 180
// protect false: the quick cut-out at 25 m/s is off, or a long gust at 22 to 24 m/s would leave us the loads of a stopped machine; speed against the trip is kept in the line printed
// --- pitch: every swing between two turning points, its size and how long it took; swings under 0.002 degrees are ignored as numerical
const p = s.pitch.map(x => x / D2R), tp = [[s.time[0], p[0]]]; let dir = 0, ext = [s.time[0], p[0]]
for (let i = 1; i < n; i++) { const v = p[i]; if (dir >= 0 && v > ext[1] || dir <= 0 && v < ext[1]) { if (!dir) dir = Math.sign(v - ext[1]); ext = [s.time[i], v] } else if (Math.abs(v - ext[1]) > 0.002) { tp.push(ext); dir = -dir || Math.sign(v - ext[1]); ext = [s.time[i], v] } } tp.push(ext)
const swings = []; for (let i = 1; i < tp.length; i++) { const d = Math.abs(tp[i][1] - tp[i - 1][1]), t = tp[i][0] - tp[i - 1][0]; if (d > 0.002 && t > 0) swings.push([+d.toFixed(4), +t.toFixed(2)]) }
const rate = []; for (let i = 1; i < n; i++) rate.push(Math.abs(p[i] - p[i - 1]) / (s.time[i] - s.time[i - 1])); rate.sort((a, b) => a - b)
// --- main bearings: statics of analysis/bearings/bearings.py
const g = 9.81, c = Math.cos(6 * D2R), sn = Math.sin(6 * D2R), W = [[272777, 4.356], [130300, -0.575], [15730, 0.10]], SP = 1.2, sc = 1 + 3.97 / 75, wt = W.reduce((a, q) => a + q[0], 0) * g, wm = W.reduce((a, q) => a + q[0] * q[1], 0) * g * c
const F1 = [], P2 = [], F2 = [], rps = []; for (let i = 0; i < n; i++) { const My = s.tilt[i] * sc, Mz = s.yaw[i] * sc, R2z = -(wm - My) / SP, R1z = wt * c - R2z, R2y = Mz / SP, Fr1 = Math.hypot(R2y, R1z), Fr2 = Math.hypot(R2y, R2z), Fa = Math.abs(s.thrust[i] + wt * sn), al = 10 * D2R, e = 1.5 * Math.tan(al)
  F1.push(Fr1); F2.push(Fr2); P2.push(Fa <= e * Fr2 ? Fr2 + 0.45 / Math.tan(al) * Fa : 0.67 * Fr2 + 0.67 / Math.tan(al) * Fa); rps.push(Math.abs(s.omega[i]) / 2 / Math.PI) }
const down = a => a.filter((_, i) => i % 5 === 0).map(x => +x.toPrecision(5))
console.log(JSON.stringify({ U, seed, idle, broken: broken && broken.why, events: log.map(e => [e.t, e.text]), rpmMax: +(Math.max(...s.omega) * 30 / Math.PI).toFixed(2), secondsAboveTripSpeed: +(0.1 * s.omega.filter(x => x > ref.controller.tripSpd).length).toFixed(1), pitch: { swings, rateP50: rate[rate.length >> 1], rateP95: rate[Math.floor(0.95 * rate.length)], rateMax: rate[rate.length - 1], mean: stat(p)[0], sd: stat(p)[1] }, flapMean: stat(s.f1)[0], main: { rps: down(rps), F1: down(F1), F2: down(F2), P2: down(P2) } }))
