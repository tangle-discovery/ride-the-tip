// Every number a visitor can see says measured, published, calculated or assumed, and its source or its sum is one tap away. This makes the table for it: sentence -> for each of its numbers the word and the source.
//   {name} in a sentence: word and source follow from the file the number is read from (page/values.mjs; a claim brings its own word)
//   a typed number: from its line in page/numbers.tsv: the kind gives the word, the source is that of the part's own text in crew/say_*.jsonl; a line may say both itself in a fourth and fifth column
//   a number in crew/limits.json: from the entry itself
// What has no word or no source is listed; page/build.mjs stops there when FINAL is set.   node page/marks.mjs   prints what is missing
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { corpus } from './numbers.mjs'
import { noteOf, sureOf, isCut } from './notes.mjs'
import { SAYS, fileRests } from './loads.mjs'
import { numbersIn, squeeze, split } from './src/nums.js'
import { plain, folk } from './src/text.js'
const here = dirname(fileURLToPath(import.meta.url)), root = join(here, '..')
const WORD = { published: 'published', source: 'published', chosen: 'assumed', past: 'computed', plain: 'computed', live: 'computed', tested: 'computed', open: 'computed' }, WORDS = ['measured', 'published', 'computed', 'assumed']
const IEA = 'The published reference turbine: IEA-15-240-RWT, https://github.com/IEAWindSystems/IEA-15-240-RWT, commit 28ae083'
const KEYS = ['hook', 'does', 'why', 'made', 'fails', 'learned', 'ours'], A = '\uE000', Z = '\uE001'
export function makeMarks(numbers, claims, limits) {
  const C = Object.fromEntries(claims.map(c => [c.id, c])), say = {}, table = {}, S = [], ids = new Map(), missing = []
  const id = s => { if (!ids.has(s)) { ids.set(s, S.length); S.push(s) } return ids.get(s) }
  for (const f of ['say_a', 'say_b']) for (const l of readFileSync(join(root, 'crew', f + '.jsonl'), 'utf8').split('\n')) if (l.trim()) { const d = JSON.parse(l); d.ours = noteOf(d.ours, sureOf(d)); const k = `${f} ${d.group || ''} ${String(d.part).split('|')[0]}`.replace(/ +/g, ' '); (say[k] ||= []).push(d) }
  const rows = new Map(readFileSync(join(here, 'numbers.tsv'), 'utf8').split('\n').filter(l => l && l[0] !== '#').map(l => { const r = l.split('\t'); return [r[1] + '\t' + r[2], r] }))
  // word and source of a number that is read from files
  const file = files => { if (!files.length) return null; const one = f => { const c = C[f.split(' ')[1]]; return c ? [c.kind, `${c.label}: ${c.source}${c.note ? ' ' + c.note : ''}`] : /^data\/reference/.test(f) ? ['published', IEA] : /^page\/src\/machine\.pack/.test(f) ? ['assumed', 'Our own design: read or counted in the drawing you see.'] : /^crew\/.*\.py$/.test(f) ? ['assumed', `Our own design: a size in the drawing program ${f}.`] : /^crew\/facts\//.test(f) ? ['assumed', `A rule we chose, kept in ${f}.`] : /PARTS\.csv/.test(f) ? ['computed', 'Weighed by our programs from the drawn shapes: crew/PARTS.csv.'] : ['computed', `The result is kept in ${f}, next to the program that made it.${fileRests(f.split(' ')[0]) ? ' ' + SAYS : ''}`] }
    const q = files.map(one), k = new Set(q.map(x => x[0])); return [k.size === 1 ? q[0][0] : 'computed', [...new Set(q.map(x => x[1]))].join(' ')] }
  // what stands behind a sentence of a part's own text
  const part = (place, s, kind) => { const d = (say[place] || []).find(d => KEYS.some(k => (d[k] || '').includes(s))); if (!d) return null; const f = KEYS.filter(k => (d[k] || '').includes(s)), L = Array.isArray(d.source) ? d.source.filter(q => q.title && q.title !== 'general practice' && q.title !== 'Our own calculation') : [], near = L.filter(q => !q.for || String(q.for).split(/[,\s]+/).some(x => f.includes(x))), cite = (near.length ? near : L).map(q => `${q.title}${q.url ? ' ' + q.url : ''}`), ours = d.ours && !f.includes('ours') ? numbers.fill(d.ours) : ''
    const sum = (Array.isArray(d.source) ? d.source : []).filter(q => q.title === 'Our own calculation' && q.where).map(q => `Our sum: ${q.where}.`)
    if (kind === 'published') return /calculated|our sum|reasoning ours/i.test(s) ? ['computed', [numbers.fill(s), IEA].join(' From the figures of: ')] : ['published', IEA]
    if (kind === 'source') return cite.length ? ['published', cite.join('; ')] : null
    if (kind === 'chosen') return ['assumed', `Our choice.${ours ? ' ' + ours : ''}`]
    if (kind === 'plain') return ['computed', `Plain arithmetic, or an everyday figure of speech.${ours ? ' ' + ours : ''}`]
    return ours || sum.length || f.includes('ours') ? ['computed', [ours || numbers.fill(s), ...sum, kind === 'past' ? 'It belongs to an earlier shape that we gave up.' : ''].filter(Boolean).join(' ')] : null }
  const put = (place, s, of, local = {}) => { // s with {names}; of(k) gives word and source of the k-th typed number
    const m = s.replace(/\{?\{([a-z]+\.\w+)\}\}?/g, (_, k) => A + k + Z), names = [], full = m.replace(/\uE000([^\uE001]*)\uE001/g, (_, k) => { names.push(k); return A + (/^here\./.test(k) ? local[k.slice(5)][0] : numbers.value(k)[0]) + Z })
    const seen = folk(plain(squeeze(full))), key = seen.replace(/[\uE000\uE001]/g, ''); let at = -1
    // numbers are looked for in the finished sentence; a place counts as read from a file when it lies between the two marks
    const spans = []; { let i = 0; for (const c of seen) { if (c === A) spans.push([i, 0, names[++at]]); else if (c === Z) { if (spans.length) spans[spans.length - 1][1] = i } else i++ } }
    for (const [begin, raw] of split(key)) { const lead = begin + raw.length - raw.trimStart().length, one = raw.trim(), list = [] /* a number read from a file can bring whole sentences with it */; for (const q0 of numbersIn(one)) { const q = { i: q0.i + lead, t: q0.t }; const p = spans.find(p => q.i >= p[0] && q.i < p[1]), w = p ? /^here\./.test(p[2]) ? local[p[2].slice(5)].slice(1) : file(numbers.value(p[2])[1]) : of(q.t); if (!w || !WORDS.includes(w[0]) || !w[1]) { missing.push(`${place}: ${q.t} in "${key}"`); list.push(null) } else list.push([WORDS.indexOf(w[0]), id(w[1])]) }
    if (list.length) table[one] = list } }
  for (const [place, s] of corpus(true)) { const r = rows.get(place + '\t' + s); if (r && r[3] === 'in-source') continue; if (/^say_/.test(place) && (say[place] || []).some(d => isCut(d, s)) || r && /^say_/.test(place) && !(say[place] || []).some(d => KEYS.some(k => (d[k] || '').includes(s)))) continue; put(place, s, () => r && (r[3] && r[4] ? [r[3], r[4] === 'IEA' ? IEA : r[4]] : /^say_/.test(place) ? part(place, s, r[0]) : r[0] === 'published' ? null : r[4] ? [WORD[r[0]], r[4]] : null)) }
  for (const l of limits) for (const [s, of, local] of l.marks || []) put('crew/limits.json ' + l.id, s, local ? t => of[t] || null : (() => { let i = 0; return () => of[i++] || null })(), local)
  return { s: S, t: table, missing }
}
