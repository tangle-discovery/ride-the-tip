// Reads machine.pack (written by crew/pack.py). No dependency; runs in a Worker, on the main thread and in Node.
//   const pack = await openPack(bytes); pack.parts, pack.items, pack.groups, pack.frames; pack.matrices(item); await pack.load('tower', 'far')
const inflate = async u8 => new Uint8Array(await new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer())
const uz = v => v >>> 1 ^ -(v & 1)
// Triangles are told as a walk over the surface: each step crosses an open edge and says which corner lies behind it (a new one, the next or last one on the rim, or an old one by number), so shared corners cost next to nothing.
export class Rim { // open edges u->v with the corner behind them
  constructor(nv, nt) { const m = 3 * nt + 3; this.u = new Int32Array(m); this.v = new Int32Array(m); this.o = new Int32Array(m); this.open = new Uint8Array(m); this.no = new Int32Array(m); this.ni = new Int32Array(m); this.out = new Int32Array(nv).fill(-1); this.in = new Int32Array(nv).fill(-1); this.stack = new Int32Array(m); this.n = this.top = 0 }
  right(b) { let e = this.out[b]; while (e >= 0 && !this.open[e]) e = this.no[e]; this.out[b] = e; return e < 0 ? -1 : this.v[e] }
  left(a) { let e = this.in[a]; while (e >= 0 && !this.open[e]) e = this.ni[e]; this.in[a] = e; return e < 0 ? -1 : this.u[e] }
  add(u, v, o) { let e = this.out[v]; while (e >= 0 && !(this.open[e] && this.v[e] === u)) e = this.no[e] // the other side of an edge that is already open: both are closed
    if (e >= 0) { this.open[e] = 0; return }
    e = this.n++; this.u[e] = u; this.v[e] = v; this.o[e] = o; this.open[e] = 1; this.no[e] = this.out[u]; this.out[u] = e; this.ni[e] = this.in[v]; this.in[v] = e; this.stack[this.top++] = e }
  pop() { while (this.top) { const e = this.stack[--this.top]; if (this.open[e]) { this.open[e] = 0; return e } } return -1 }
}
class Bytes { constructor(u8, at) { this.b = u8; this.i = at } var() { let v = 0, s = 1, c; do { c = this.b[this.i++]; v += (c & 127) * s; s *= 128 } while (c & 128); return v } }
export function readMesh(S, nv, nt) { // S: the chunk's streams walk, ref, how, low, high
  const P = new Uint16Array(3 * nv), F = new Uint32Array(3 * nt), R = new Rim(nv, nt); let n = 0, f = 0
  const corner = (a, b, d) => { const h = S.how.b[S.how.i++], m = [h % 6, (h / 6 | 0) % 6, h / 36 | 0], k = 3 * n
    for (let x = 0; x < 3; x++) { const A = a < 0 ? 0 : P[3 * a + x], B = b < 0 ? A : P[3 * b + x], D = d < 0 ? A : P[3 * d + x], q = m[x]
      P[k + x] = q === 0 ? A + B - D : q === 1 ? A : q === 2 ? B : q === 3 ? D : (q === 4 ? A + B - D : A + B >> 1) + uz(S.low.b[S.low.i++] | S.high.b[S.high.i++] << 8) }
    return n++ }
  while (f < nt) { const e = R.pop()
    if (e < 0) { const c = [0, 0, 0]; for (let i = 0; i < 3; i++) { const r = S.ref.var(); c[i] = r ? n - r : corner(i ? c[i - 1] : n - 1, i > 1 ? c[0] : -1, -1) }
      F.set(c, 3 * f++); R.add(c[0], c[1], c[2]); R.add(c[1], c[2], c[0]); R.add(c[2], c[0], c[1]); continue }
    const s = S.walk.b[S.walk.i++]; if (!s) continue
    const a = R.u[e], b = R.v[e], c = s === 1 ? corner(a, b, R.o[e]) : s === 2 ? R.right(b) : s === 3 ? R.left(a) : n - S.ref.var()
    F[3 * f] = b; F[3 * f + 1] = a; F[3 * f + 2] = c; f++; R.add(a, c, b); R.add(c, b, a) }
  return { P, F } }
// Normals: around a corner, faces that meet at less than the crease angle share one normal; a corner is doubled where they do not.
export function shade(P, F, crease) { const nv = P.length / 3, nt = F.length / 3, N = new Float32Array(3 * nt), start = new Uint32Array(nv + 1), C = Math.cos(crease * Math.PI / 180)
  for (let t = 0; t < nt; t++) { const a = 3 * F[3 * t], b = 3 * F[3 * t + 1], c = 3 * F[3 * t + 2], ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx
    N[3 * t] = x; N[3 * t + 1] = y; N[3 * t + 2] = z; for (let i = 0; i < 3; i++) start[F[3 * t + i] + 1]++ }
  for (let v = 0; v < nv; v++) start[v + 1] += start[v]
  const fill = start.slice(), at = new Uint32Array(3 * nt), len = new Float32Array(nt); for (let t = 0; t < nt; t++) { const x = N[3 * t], y = N[3 * t + 1], z = N[3 * t + 2]; len[t] = Math.sqrt(x * x + y * y + z * z) || 1e-9 }
  for (let i = 0; i < 3 * nt; i++) at[fill[F[i]]++] = i
  let cap = nv * 2 + 16, pos = new Uint16Array(4 * cap), nor = new Int8Array(4 * cap), n = 0; const idx = new Uint32Array(3 * nt); let done = new Uint8Array(64), todo = []; const near = [new Int32Array(nv).fill(-1), new Int32Array(nv).fill(-1)], nx = [new Int32Array(3 * nt), new Int32Array(3 * nt)] // faces round the corner by the corner after and the corner before it
  for (let v = 0; v < nv; v++) { const s = start[v], m = start[v + 1] - s; if (m > done.length) done = new Uint8Array(2 * m); else done.fill(0, 0, m)
    for (let j = 0; j < m; j++) { const c = at[s + j], b = c - c % 3; for (let k = 0; k < 2; k++) { const o = F[b + (c % 3 + 1 + k) % 3]; nx[k][j] = near[k][o]; near[k][o] = j } }
    for (let i = 0; i < m; i++) { if (done[i]) continue; done[i] = 1; todo.push(i); let x = 0, y = 0, z = 0; if (n >= cap) { cap *= 2; const p = new Uint16Array(4 * cap), q = new Int8Array(4 * cap); p.set(pos); q.set(nor); pos = p; nor = q }
      while (todo.length) { const j = todo.pop(), c = at[s + j], t = c / 3 | 0, k = c % 3, p1 = F[3 * t + (k + 1) % 3], p2 = F[3 * t + (k + 2) % 3]; idx[c] = n
        const ax = P[3 * p1] - P[3 * v], ay = P[3 * p1 + 1] - P[3 * v + 1], az = P[3 * p1 + 2] - P[3 * v + 2], bx = P[3 * p2] - P[3 * v], by = P[3 * p2 + 1] - P[3 * v + 1], bz = P[3 * p2 + 2] - P[3 * v + 2]
        const w = Math.acos(Math.max(-1, Math.min(1, (ax * bx + ay * by + az * bz) / (Math.sqrt((ax * ax + ay * ay + az * az) * (bx * bx + by * by + bz * bz)) || 1)))) / len[t]; x += N[3 * t] * w; y += N[3 * t + 1] * w; z += N[3 * t + 2] * w
        for (let k = 0; k < 2; k++) for (let q = near[k][k ? p1 : p2]; q >= 0; q = nx[k][q]) { if (done[q]) continue; const g = at[s + q] / 3 | 0
          if (N[3 * t] * N[3 * g] + N[3 * t + 1] * N[3 * g + 1] + N[3 * t + 2] * N[3 * g + 2] >= C * len[t] * len[g]) { done[q] = 1; todo.push(q) } } }
      const l = 127 / (Math.sqrt(x * x + y * y + z * z) || 1); pos[4 * n] = P[3 * v]; pos[4 * n + 1] = P[3 * v + 1]; pos[4 * n + 2] = P[3 * v + 2]; nor[4 * n] = Math.round(x * l); nor[4 * n + 1] = Math.round(y * l); nor[4 * n + 2] = Math.round(z * l); n++ }
    for (let j = 0; j < m; j++) { const c = at[s + j], b = c - c % 3; near[0][F[b + (c % 3 + 1) % 3]] = near[1][F[b + (c % 3 + 2) % 3]] = -1 } }
  return { position: pos.slice(0, 4 * n), normal: nor.slice(0, 4 * n), index: n < 65536 ? new Uint16Array(idx) : idx } }
const mul = (a, b, o, k) => { for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[k + 4 * c + r] = a[r] * b[4 * c] + a[4 + r] * b[4 * c + 1] + a[8 + r] * b[4 * c + 2] + a[12 + r] * b[4 * c + 3] }
const rigid = (q, x, y, z) => { const [i, j, k, w] = q; return [1 - 2 * (j * j + k * k), 2 * (i * j + k * w), 2 * (i * k - j * w), 0, 2 * (i * j - k * w), 1 - 2 * (i * i + k * k), 2 * (j * k + i * w), 0, 2 * (i * k + j * w), 2 * (j * k - i * w), 1 - 2 * (i * i + j * j), 0, x, y, z, 1] }
export const STREAMS = ['walk', 'ref', 'how', 'low', 'high']
export async function openPack(u8, rest = () => null) { // rest: gives way between slices (rest.js)
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength); if (dv.getUint32(0, true) !== 0x4b43504d) throw Error('not a machine.pack')
  const nh = dv.getUint32(4, true), np = dv.getUint32(8, true), base = 12 + nh + np, head = JSON.parse(new TextDecoder().decode(await inflate(u8.subarray(12, 12 + nh)))), place = await inflate(u8.subarray(12 + nh, base))
  // places: sets of copies, each a list of runs "start, then the same small step n times"; turns and steps are looked up in tables. Every column is stored as four planes of bytes
  let at = 0; const col = (n, real) => { const b = new Uint8Array(4 * n); for (let k = 0; k < n; k++) for (let j = 0; j < 4; j++) b[4 * k + j] = place[at + k + j * n]; at += 4 * n; return real ? new Float32Array(b.buffer) : new Uint32Array(b.buffer) }
  const [nq, nr, ns] = head.place, Q = [0, 1, 2, 3].map(() => col(nq, 1)), quat = i => { const q = Q.map(c => c[i]), l = Math.hypot(...q); return q.map(v => v / l) }
  const run = { q: col(nr), n: col(nr), s: col(nr) }, pos = [0, 1, 2].map(() => { let p = 0; return Float64Array.from(col(nr), v => (p = p + uz(v) | 0) * 1e-5) }), step = { q: col(ns), p: [0, 1, 2].map(() => col(ns, 1)) }
  const first = []; { let p = 0; for (const n of head.sets) { first.push(p); p += n } }
  const matsOf = id => { const o = []; for (let r = first[id]; r < first[id] + head.sets[id]; r++) { let M = rigid(quat(run.q[r]), pos[0][r], pos[1][r], pos[2][r]); o.push(M); if (run.n[r] > 1) { const s = run.s[r], L = rigid(quat(step.q[s]), step.p[0][s], step.p[1][s], step.p[2][s]); for (let k = 1; k < run.n[r]; k++) { const T = new Float64Array(16); mul(M, L, T, 0); o.push(M = T) } } } return o }
  const parts = head.name.map((name, id) => ({ id, name, home: head.homes ? head.homes[head.home[id]] : null, material: head.materials[head.material[id]], colour: head.colours[head.colour[id]], group: head.groups[head.group[id]].name, frames: [], pieces: head.pieces[id], what: head.whats[head.what[id]], box: [0, 1, 2, 3, 4, 5].map(k => head.box[k][id] / 1e3), items: [] }))
  const I = head.item, items = I.part.map((part, id) => { const p = parts[part], fr = head.frameSets[I.frames[id]]; p.items.push(id); for (const f of fr) if (!p.frames.includes(f)) p.frames.push(f); return { id, part, frames: fr, set: I.set[id], sub: I.sub[id], count: I.count[id], radius: I.radius[id] / 1e3, crease: I.crease[id], inside: !!I.inside[id], flip: I.flip ? I.flip[id] : 0 } })
  const groups = head.groups.map(g => ({ name: g.name, order: g.order, outside: !!g.outside, box: g.box, bytes: { far: g.far[1], near: g.near[1] }, triangles: g.triangles })), frames = Object.fromEntries(Object.entries(head.frames).map(([k, m]) => [k, Float32Array.from({ length: 16 }, (_, i) => m[i % 4][i >> 2])]))
  const pack = { marks: head.marks || null, frames, groups, parts, items, leftOut: head.leftOut,
    matrices(item) { const A = matsOf(item.set), B = item.sub < 0 ? null : matsOf(item.sub), o = new Float32Array(16 * item.count); let k = 0; for (const a of A) for (const b of B || [0]) { if (b) mul(a, b, o, k); else o.set(a, k); k += 16 } return o },
    async raw(group, level) { const [from, n] = head.groups.find(g => g.name === group)[level], out = []; if (!n) return out
      const u = await inflate(u8.subarray(base + from, base + from + n)), d = new DataView(u.buffer), nm = d.getUint32(0, true), h = 4 + 4 * STREAMS.length, S = {}; let p = h + 32 * nm; STREAMS.forEach((s, i) => { S[s] = new Bytes(u, p); p += d.getUint32(4 + 4 * i, true) }); const its = new Bytes(u, p)
      for (let i = 0; i < nm; i++) { await rest(); const U = k => d.getUint32(h + 4 * (k * nm + i), true), f = k => d.getFloat32(h + 4 * (k * nm + i), true), m = readMesh(S, U(0), U(1)), ids = []; for (let k = 0, q = 0; k < U(2); k++) ids.push(q += its.var()); out.push({ items: ids, ...m, crease: U(3), step: f(4), offset: [f(5), f(6), f(7)] }) } return out },
    async load(group, level) { const out = []; for (const m of await pack.raw(group, level)) { await rest(); const s = shade(m.P, m.F, m.crease); for (const i of m.items) out.push({ item: items[i], offset: m.offset, step: m.step, ...s }) } return out } }
  // the order of assembly: for every copy in every frame (frame after frame, copy after copy) the run that brings it, and the run that takes it in the exchange; -1 none
  if (head.order) { const o = head.order, end = Math.max(0, ...head.groups.flatMap(g => [g.far[0] + g.far[1], g.near[0] + g.near[1]])), u = await inflate(u8.subarray(base + end, base + end + o.bytes)), n = o.slots, out = []
    for (let part = 0, p = 0; part < 2; part++) { const a = new Int32Array(n); let v = 0; for (let i = 0; i < n; i++, p++) { const q = u[p] | u[p + 2 * n] << 8 | u[p + 4 * n] << 16 | u[p + 6 * n] << 24; v += uz(q >>> 0); a[i] = v } out.push(a) }
    const [step, from, to, way, unit, flag] = o.run; pack.order = { steps: o.steps, exchange: o.exchange, step, from, to, way, unit, flag, ways: o.ways, units: o.units, slots: out[0], swap: out[1],
      // the way out of every copy, in the frame it lives in: legs of x, y, z, length (0: to the open), and where each copy's legs begin
      async legs(which) { const at = new Uint32Array(n + 1), l = []; let k = 0; for (const it of items) { await rest(); const A = matsOf(it.set), nb = it.count / A.length, m = it.flip ? -1 : 1; for (let f = 0; f < it.frames.length; f++) for (const T of A) for (let b = 0; b < nb; b++, k++) { at[k] = l.length; const r = which[k]; if (r < 0) continue; const w = o.ways[way[r]]; for (let j = 0; j < w.length; j += 4) { const x = m * w[j], y = w[j + 1], z = w[j + 2]; l.push(T[0] * x + T[4] * y + T[8] * z, T[1] * x + T[5] * y + T[9] * z, T[2] * x + T[6] * y + T[10] * z, w[j + 3]) } } } at[k] = l.length; return { at, l: Float32Array.from(l) } } } }
  return pack }
