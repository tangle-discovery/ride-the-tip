// Unpacks the machine beside the page, so that the picture never stops for it.
import { openPack } from './unpack.js'
import { rest, inTurn } from './rest.js'
const W = 4096; let pack
const oct = (x, y, z) => { const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; x /= s; y /= s; if (z < 0) { const u = (1 - Math.abs(y)) * (x < 0 ? -1 : 1); y = (1 - Math.abs(x)) * (y < 0 ? -1 : 1); x = u } return Math.round((x + 1) * 127.5) | Math.round((y + 1) * 127.5) << 8 }
onmessage = inTurn(async e => { const { id, open, group, level } = e.data
  try {
    if (open) { pack = await openPack(open, rest); let nc = 0, ns = 0; for (const it of pack.items) { it.first = nc; nc += it.count; it.slot = ns; ns += it.count * it.frames.length } const cd = new Float32Array(3072 * 4 * Math.ceil(nc / 1024)) // three rows of a matrix for every copy
      for (const it of pack.items) { await rest(); const M = pack.matrices(it); for (let c = 0; c < it.count; c++) { const o = c * 16, q = (it.first + c) * 12; for (let r = 0; r < 3; r++) for (let k = 0; k < 4; k++) cd[q + r * 4 + k] = M[o + k * 4 + r] } }
      const O = pack.order, film = O && { ...O, legs: null, way: null, out: await O.legs(O.slots), away: await O.legs(O.swap) }
      return postMessage({ id, nc, ns, film, cd, groups: pack.groups, parts: pack.parts, items: pack.items.map(i => ({ ...i })), leftOut: pack.leftOut }, [cd.buffer]) }
    const G = await pack.load(group, level), seen = new Map(); let n = 0; for (const g of G) if (!seen.has(g.index)) { seen.set(g.index, n); n += g.index.length } // items that share a mesh share its corners
    const d = new Uint16Array(Math.ceil(n / W) * W * 4), L = [], made = new Set() // every triangle written out, corner by corner
    for (const g of G) { await rest(); const { position: p, normal: N, index: I } = g, o = seen.get(I), nv = N.length / 4, q8 = new Uint16Array(nv), a = [65535, 65535, 65535], b = [0, 0, 0]
      for (let i = 0; i < nv; i++) { q8[i] = oct(N[4 * i], N[4 * i + 1], N[4 * i + 2]); for (let j = 0; j < 3; j++) { const v = p[4 * i + j]; if (v < a[j]) a[j] = v; if (v > b[j]) b[j] = v } }
      if (!made.has(I)) for (let i = 0; i < I.length; i++) { const v = I[i], q = (o + i) * 4; d[q] = p[4 * v]; d[q + 1] = p[4 * v + 1]; d[q + 2] = p[4 * v + 2]; d[q + 3] = q8[v] }
      made.add(I); L.push({ item: g.item.id, at: o, n: I.length / 3, offset: [...g.offset], step: g.step, a, b }) }
    postMessage({ id, n, d, L }, [d.buffer])
  } catch (err) { postMessage({ id, error: String(err && err.message || err) }) } })
