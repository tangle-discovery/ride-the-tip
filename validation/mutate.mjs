// Can the checks be fooled? Break the core on purpose, one fault at a time, in a scratch copy, and see whether the checks that check.sh runs notice.
// usage: mutate.mjs [NAME ...]     writes validation/mutate.json when run without names. Takes some minutes; not part of check.sh.
// Every line counts as caught only if the same check passed on the untouched copy a moment before.
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { spawn } from 'node:child_process'; import { fileURLToPath } from 'node:url'
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), T = 'sim/turbine.js', W = 'sim/wind.js', R = 'sim/rosco.js', core = g => ['validation/check_core.mjs', g], only = f => ['validation/' + f]
// name, who thought of it, file, what stands there, what is put there instead, checks to run, most telling first
const faults = [
  ['wave force x 5', 'reviewer', T, 'SEA * Math.PI * P.od[e] ** 2 / 4 * a * w * w', '5 * SEA * Math.PI * P.od[e] ** 2 / 4 * a * w * w', [core('sea')]],
  ['tower shadow off', 'reviewer', T, 'if (r2 > 1)', 'if (r2 < 0)', [core('stiff8'), core('steady8')]],
  ['edgewise root moment doubled', 'reviewer', T, 'S.rootEdge[b] = mx', 'S.rootEdge[b] = 2 * mx', [core('parts'), only('section_check.mjs')], x => x.replace('2 * mx * e[0] + my * e[1] + Mz * e[2]', '2 * (mx * e[0] + my * e[1] + Mz * e[2])')],
  ['side-to-side tower moment always zero', 'reviewer', T, 'S.towerBaseSS = M0(P.mBase, 0, 1)', 'S.towerBaseSS = 0 * M0(P.mBase, 0, 1)', [core('stiff8'), core('ring')]],
  ['sea bed moment x 3', 'reviewer', T, 'S.mudFA = M0(P.mMud, 1, 0)', 'S.mudFA = 3 * M0(P.mMud, 1, 0)', [core('sea'), core('stiff8')]],
  ['all five of the reviewer at once', 'reviewer', null, null, null, [core('sea'), core('stiff8'), core('parts')]],
  ['tower damping x 10', 'reviewer', T, 'zetaTower: 0.01,', 'zetaTower: 0.1,', [core('ring')]],
  ['left-out tower shapes left out again', 'lead', T, 'return y }', 'return y.fill(0) }', [core('sea'), core('stiff8')]],
  ['gravity 5 % too strong', 'ours', T, 'const G = 9.81,', 'const G = 10.3,', [core('parts'), only('section_check.mjs')]],
  ['twist under load with the wrong sign', 'ours', T, 'P.twist[i] + pit[b] - tw[b * n + i]', 'P.twist[i] + pit[b] + tw[b * n + i]', [core('twist10'), core('steady8')]],
  ['wake off', 'ours', T, '0.5 * V0, -kk * out.n)), qt =', '0.5 * V0, -0 * kk * out.n)), qt =', [core('stiff8')]],
  ['pitch controller twice as eager', 'ours', R, 'kp = interp(c.pitchGS, c.kp, bF), ki = interp(c.pitchGS, c.ki, bF)', 'kp = 2 * interp(c.pitchGS, c.kp, bF), ki = 2 * interp(c.pitchGS, c.ki, bF)', [core('gust')]],
  ['wind box no wider than the rotor, so it repeats sideways', 'ours', W, 'seed = 1, pad = 2 }', 'seed = 1, pad = 1 }', [only('wind_check.mjs')]],
  ['wind box half as long, copied once', 'ours', W, 'return boxFrom({ nx, ny, nz, dx, dy, length: nx * dx, ratio: [', 'for (const g of f) g.copyWithin(g.length / 2, 0, g.length / 2); return boxFrom({ nx, ny, nz, dx, dy, length: nx * dx, ratio: [', [only('wind_check.mjs')]],
  ['pull of the spin on the bent blade left out', 'ours', T, 'if (o.straighten) s1 +=', 'if (false) s1 +=', [core('spin'), core('steady12')]],
  ['moment at the ring that buckles read 10 % low', 'ours', T, 'S.towerWallM = Math.hypot(', 'S.towerWallM = 0.9 * Math.hypot(', [core('lean')]],
  ['blade 3 reads its root moment 5 % low', 'ours', T, 'S.rootFlap[b] = mx * e[3] + my * e[4] + Mz * e[5]', 'S.rootFlap[b] = (b === 2 ? 0.95 : 1) * (mx * e[3] + my * e[4] + Mz * e[5])', [core('stiff8'), core('gusty')]],
  ['blade root does not feel the rotor speed up', 'found against OpenFAST', T, 'const spin = acc[IP],', 'const spin = 0,', [core('freewheel')]],
  ['sideways gusts not felt', 'ours', T, 'out[1] *= sg;', 'out[1] = 0;', [core('gusty')]],
]
const base = process.env.TMPDIR || os.tmpdir(), dir = fs.mkdtempSync(path.join(base, 'mutate-')); process.on('exit', () => fs.rmSync(dir, { recursive: true, force: true }))
const copy = n => { const d = path.join(dir, String(n)); for (const p of ['sim', 'validation', 'data/reference.json']) fs.cpSync(path.join(root, p), path.join(d, p), { recursive: true }); return d }
const swap = (s, a, b) => { if (s.split(a).length !== 2) throw new Error(`"${a}" stands ${s.split(a).length - 1} times in the core, wanted once: mend this list`); return s.replace(a, () => b) }
const spoil = (d, f) => { const list = f[2] ? [f] : faults.filter(x => x[1] === 'reviewer' && x[2]).slice(0, 5); for (const [, , file, a, b, , more] of list) { const p = path.join(d, file); let s = swap(fs.readFileSync(p, 'utf8'), a, b); if (more) s = more(s); fs.writeFileSync(p, s) } }
const run = (d, c) => new Promise(yes => { let s = ''; const p = spawn(process.execPath, c, { cwd: d }); p.stdout.on('data', x => s += x); p.stderr.on('data', x => s += x); p.on('close', code => yes({ code, bad: s.split('\n').filter(l => /^(WRONG|DRIFT|NEW|FAIL)/.test(l)), tail: s.trim().split('\n').at(-1) })) })
const pick = process.argv.slice(2), todo = faults.filter(f => !pick.length || pick.includes(f[0])), clean = {}, at = copy('clean')
{ const need = [...new Set(todo.flatMap(f => f[5].map(c => c.join(' '))))]; await Promise.all([0, 1, 2].map(async () => { for (let c; c = need.shift();) { clean[c] = await run(at, c.split(' ')); console.log('untouched core:', c, clean[c].code ? 'FAILS ' + (clean[c].bad[0] || clean[c].tail) : 'passes') } })) }
const out = []; const queue = todo.map((f, i) => [f, i])
await Promise.all([0, 1, 2].map(async () => { for (let q; q = queue.shift();) { const [f, i] = q, d = copy(i); spoil(d, f); let by = null, alone = null; const quiet = []
  for (const c of f[5]) { const k = c.join(' '), r = await run(d, c); const name = l => l.slice(6).split(/\s{2,}| recorded/)[0].trim(), old = new Set(clean[k].bad.map(name)), fresh = r.bad.filter(l => !old.has(name(l))); if (!clean[k].code && r.code && (fresh.length || !r.bad.length)) { by = { check: k, lines: fresh.length ? fresh.map(l => l.replace(/\s+/g, ' ')) : [r.tail] }; alone = fresh.some(l => /^(WRONG|FAIL)/.test(l)); break } quiet.push(k) }
  out[i] = { fault: f[0], from: f[1], caught: !!by, by_something_independent_of_the_core: alone, ...by, said_nothing: quiet }; console.log(by ? 'caught' : 'MISSED', f[0].padEnd(58), by ? `${by.check.split('/').pop()}: ${by.lines.length} line(s), first: ${by.lines[0].slice(0, 110)}` : ''); fs.rmSync(d, { recursive: true, force: true }) } }))
const missed = out.filter(o => !o.caught).length; console.log(missed ? `${missed} MISSED` : `all ${out.length} caught`)
if (!pick.length) fs.writeFileSync(path.join(root, 'validation/mutate.json'), JSON.stringify({ when: new Date().toISOString().slice(0, 16) + 'Z', core: await new Promise(y => { const p = spawn('git', ['log', '-1', '--format=%h', '--', 'sim'], { cwd: root }); let s = ''; p.stdout.on('data', x => s += x); p.on('close', () => y(s.trim())); p.on('error', () => y('')) }), untouched: Object.fromEntries(Object.entries(clean).map(([k, v]) => [k, v.code ? 'fails' : 'passes'])), faults: out }, null, 1))
process.exit(missed ? 1 : 0)
