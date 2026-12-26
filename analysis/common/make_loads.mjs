// Load time series for the parts analyses, from the shared physics core (sim/turbine.js).
// usage: node make_loads.mjs OUTDIR [seconds=600] [seeds=1] [jobs=6] [only=part of a name, to remake a few in a finished series]    -> one CSV per run + index.json, the format analysis/ reads
// Each run has its own turbulence box, long enough not to repeat itself (up to 24 km), so the long slow gusts are in it.
import fs from 'node:fs'; import { createHash } from 'node:crypto'; import zlib from 'node:zlib'; import { Worker, isMainThread, workerData, parentPort } from 'node:worker_threads'; import { turbulenceBox } from '../../sim/wind.js'; import { createTurbine, prepare, windClass } from '../../sim/turbine.js'
const [out, T = 600, seeds = 1, jobs = 6, only = ''] = isMainThread ? process.argv.slice(2) : workerData.args, ref = JSON.parse(fs.readFileSync(new URL('../../data/reference.json', import.meta.url))), P = prepare(ref)
fs.mkdirSync(out, { recursive: true }); const sha = f => createHash('sha256').update(fs.readFileSync(new URL('../../sim/' + f, import.meta.url))).digest('hex').slice(0, 12)
const index = { from: 'sim/turbine.js with the published controller (sim/rosco.js)', sources: Object.fromEntries(['turbine.js', 'rosco.js', 'beam.js', 'wind.js'].map(f => [f, sha(f)])), columns: ['t_s', 'azimuth_rad', 'omega_rad_s', 'pitch1_rad', 'thrust_N', 'torque_Nm', 'flap1_Nm', 'edge1_Nm', 'flap2_Nm', 'flap3_Nm', 'tower_fa_Nm', 'tower_ss_Nm', 'mudline_Nm'], runs: [] }
const Hs = U => 0.9 + 0.0085 * U * U, Tp = U => 5.5 + 0.8 * Math.sqrt(U) + 1.0 * Hs(U) * .5          // assumed joint wind-wave, fetch-limited sea
const runs = [] // protect: false, because these cases are normal running: at a mean of 24 m/s our quick cut-out at 25 would stop the machine in every longer gust
for (let U = 4; U <= 24; U += 2) for (let s = 1; s <= seeds; s++) runs.push([`dlc12_U${U}_s${s}`, 'DLC1.2', { U, TI: windClass(U), Hs: Hs(U), Tp: Tp(U), seed: 100 * s + U, protect: false }])
for (const U of [10, 12, 14, 18, 24]) { const sg = 2 * .14 * (0.072 * (10 / 2 + 3) * (U / 2 - 4) + 10); runs.push([`dlc13_U${U}`, 'DLC1.3', { U, TI: sg / U, Hs: Hs(U), Tp: Tp(U), seed: 7 + U, protect: false }]) }   // IEC extreme turbulence, c = 2, class I B
runs.push(['dlc61_U50', 'DLC6.1', { U: 50, TI: .11, shear: .11, Hs: 9, Tp: 13, mode: 'feather', pitch0: Math.PI / 2, omega0: 0.01, seed: 5 }]) // parked from the start: feathering from full speed in 50 m/s breaks the tower
const one = ([n, dlc, o]) => { let nx = 256; while (nx * 12 < (+T + 60) * o.U && nx < 2048) nx *= 2
  const t = createTurbine(ref, { prepared: P, ...o, box: turbulenceBox({ nx, seed: o.seed }) }), L = [], s = t.state; let next = 60
  while (s.time < +T + 60 && !s.broken) { t.step(.05); if (s.time >= next - 1e-6) { next += .1; L.push([s.time - 60, s.azimuth, s.omega, s.pitch[0], s.thrust, s.torque, s.rootFlap[0], s.rootEdge[0], s.rootFlap[1], s.rootFlap[2], s.towerBaseFA, s.towerBaseSS, s.mudFA].map(x => +x.toPrecision(5)).join(',')) } }
  fs.writeFileSync(`${out}/${n}.csv.gz`, zlib.gzipSync(index.columns.join(',') + '\n' + L.join('\n') + '\n')); console.log(n, s.broken ? JSON.stringify(s.broken) : 'ok'); return { file: `${n}.csv.gz`, dlc, U: o.U, seconds: +T, broken: s.broken } }
if (isMainThread) { const done = [], todo = runs.map((_, i) => i).filter(i => runs[i][0].includes(only)).reverse()   // longest first
  await Promise.all(Array.from({ length: Math.min(+jobs, runs.length) }, () => new Promise((ok, no) => { const w = new Worker(new URL(import.meta.url), { workerData: { args: [out, T, seeds, jobs, only] } })
    const give = () => { const i = todo.shift(); if (i === undefined) { w.terminate(); ok() } else w.postMessage(i) }
    w.on('message', ([i, r]) => { done[i] = r; give() }); w.on('error', no); give() })))
  if (only) { const old = JSON.parse(fs.readFileSync(`${out}/index.json`)); if (JSON.stringify(old.sources) !== JSON.stringify(index.sources)) throw new Error('the physics has changed since the rest of this series was made: remake all of it'); old.runs.forEach((r, i) => { done[i] ??= r }) }
  index.runs = done; fs.writeFileSync(`${out}/index.json`, JSON.stringify(index, null, 1)) }
else parentPort.on('message', i => parentPort.postMessage([i, one(runs[i])]))
