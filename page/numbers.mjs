// Which sentences of the page carry a number, and where each number comes from.   node page/numbers.mjs   exit 1 if one is typed by hand that may change with the shapes
//   a number that follows from the shapes stands as {name} and is filled from its file by page/values.mjs
//   every other number in a sentence has a line in page/numbers.tsv: kind, place, sentence. The kinds: published (the reference machine, not ours to change), source (somebody else's finding, named beside it), chosen (a setting or a guess of ours,
//   said to be one), past (a shape we gave up), plain (arithmetic and everyday measures), live (the words round a number that the running model puts in),
//   tested (our comparison with OpenFAST or with NASA's measurements, for the published machine), open (our own sum about a part that is not being redrawn, for which no file keeps the result: it has to be looked at when that part changes)
// A new sentence with a number, or a changed one, stops the build until somebody has looked at it.   node page/numbers.mjs list   prints the sentences that are not in the list, ready to be sorted;   others   prints those of crew/facts, frontier.jsonl and knowledge, which are not checked here
import { readFileSync, readdirSync, existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { transformSync } from 'esbuild'
import { makeValues, open } from './values.mjs'
import { numbersIn } from './src/nums.js'
const here = dirname(fileURLToPath(import.meta.url)), root = join(here, '..'), KINDS = ['published', 'source', 'chosen', 'past', 'plain', 'live', 'tested', 'open']
const WORDS = /\b(eleven|thirteen|fourteen|fifteen|sixteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|millions?|half a (?:year|millimetre|metre))\b/i, small = s => numbersIn(s).length > 0, has = s => small(s.replace(/\{?\{[a-z]+\.\w+\}\}?/g, '')) || /\d/.test(s.replace(/\{?\{[a-z]+\.\w+\}\}?/g, '').replace(/&#?\w+;/g, '')) || WORDS.test(s)
const sentences = s => s.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').split(/(?<=[.!?])\s+(?=[A-Z'"0-9{])/).map(q => q.trim()).filter(Boolean)
const words = s => (s.match(/(^|[\s(])[A-Za-z]{2,}(?=[\s,.:;!?)]|$)/g) || []).length
// the strings of a program, comments and regular expressions left out; what is put in by the program itself shows as a dot
function strings(code) {
  const out = []; let i = 0
  const quoted = q => { let s = ''; i++; while (code[i] !== q) { if (code[i] === '\\') { s += code[i + 1] === 'n' ? ' ' : code[i + 1]; i += 2 } else s += code[i++] } i++; return s }
  const template = () => { let s = ''; i++; while (code[i] !== '`') { if (code[i] === '\\') { s += code[i + 1]; i += 2 } else if (code[i] === '$' && code[i + 1] === '{') { i += 2; run('}'); s += '\u00b7' } else s += code[i++] } i++; return s }
  const run = end => { let depth = 0; for (; i < code.length;) { const c = code[i]; if (c === end && !depth) { i++; return } if (c === '{') depth++; if (c === '}') depth--; if (c === '"' || c === "'") { out.push(quoted(c)); continue } if (c === '`') { out.push(template()); continue }
    if (c === '/' && /(^|[(,=:[!&|?{};\n>]|return|=>)\s*$/.test(code.slice(Math.max(0, i - 12), i))) { i++; let set = false; while (code[i] !== '/' || set) { if (code[i] === '\\') i++; else if (code[i] === '[') set = true; else if (code[i] === ']') set = false; i++ } } i++ } }
  run(); return out
}
export function corpus(filled) { // filled: also the sentences whose only numbers are read from files
  const all = [], add = (place, s) => { for (const q of sentences(s)) if ((has(q) || filled && /\{[a-z]+\.\w+\}/.test(q)) && words(q) >= 2) all.push([place, q]) }
  for (const f of ['say_a', 'say_b', 'say']) { const p = join(root, 'crew', f + '.jsonl'); if (existsSync(p)) readFileSync(p, 'utf8').split('\n').forEach((l, i) => { if (!l.trim()) return; const d = JSON.parse(l); for (const k of ['hook', 'does', 'why', 'made', 'fails', 'learned', 'ours']) if (d[k]) add(`${f} ${d.group || ''} ${String(d.part).split('|')[0]}`.replace(/ +/g, ' '), d[k]) }) }
  for (const f of readdirSync(join(here, 'src')).filter(f => f.endsWith('.js')).sort()) if (f !== 'known.js') for (const s of strings(transformSync(readFileSync(join(here, 'src', f), 'utf8'), { minifyWhitespace: true, charset: 'utf8', legalComments: 'none' }).code)) { if (/^[\w\s.#\-[\]=>,:"']*$/.test(s) && !/ [a-z]{2,} [a-z]{2,}/i.test(s)) continue; if (/\bgl_|precision |uniform |\bvec[234]\b|#version|void main|roughnessFactor|discard;|smoothstep\(/.test(s)) continue; add(f, s.replace(/<style[\s\S]*?<\/style>/g, '')) }
  const html = readFileSync(join(here, 'src/index.html'), 'utf8').replace(/<script[\s\S]*?<\/script>|<!--[\s\S]*?-->/g, ''); add('index.html', html); for (const m of html.matchAll(/(?:content|aria-label|title|alt)="([^"]*)"/g)) add('index.html', m[1])
  const shots = join(here, 'src/shots.json'); if (existsSync(shots)) { const d = JSON.parse(readFileSync(shots, 'utf8')); add('shots.json', d.line || ''); for (const k of ['hero', 'open']) if (d[k]) add('shots.json', d[k].alt || '') }
  for (const c of JSON.parse(readFileSync(join(root, 'data/claims/page.json'), 'utf8'))) for (const k of ['source', 'note']) add('page.json ' + c.id, c[k] || '')
  const seen = new Set(); return all.filter(q => { const k = q.join('\t'); return seen.has(k) ? false : seen.add(k) })
}
export function check(values) {
  const rows = readFileSync(join(here, 'numbers.tsv'), 'utf8').split('\n').filter(l => l && l[0] !== '#').map(l => l.split('\t')), known = new Map(rows.map(r => [r[1] + '\t' + r[2], r[0]])), all = corpus(), bad = [], count = {}
  for (const [p, s] of all) { try { if (p !== 'index.html' && !/start\.|tries\./.test(s)) values.fill(s) } catch (e) { bad.push(`${p}: ${e.message}`) } const k = known.get(p + '\t' + s); if (k) { known.delete(p + '\t' + s); if (KINDS.includes(k)) { count[k] = (count[k] || 0) + 1; continue } } bad.push(k ? `${p}: kind "${k}" is not one of ${KINDS.join(', ')}` : `${p}: a number is typed by hand: ${s}`) }
  return { bad, gone: [...known.keys()], count, all }
}
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  if (process.argv[2] === 'list') { const f = join(here, 'numbers.tsv'), old = existsSync(f) ? readFileSync(f, 'utf8') : ''; for (const [p, s] of corpus()) if (!(old + '\n').includes(p + '\t' + s + '\n') && !old.includes(p + '\t' + s + '\t')) console.log(`?\t${p}\t${s}`); process.exit(0) }
  if (process.argv[2] === 'others') { // the same sort of sentence in files that belong to others: a weight, a force, a share or a life, typed
    const show = (p, s) => { for (const q of sentences(s)) if (/\d[\d,.]*( to \d[\d,.]*)? ?(tonnes?|t\b|kN|MN|MNm|MPa|GPa|percent|per cent|%|times|years|kg)|half a year/.test(q)) console.log(p + '\t' + q) }
    for (const f of readdirSync(join(root, 'crew/facts')).filter(f => f.endsWith('.jsonl')).sort()) readFileSync(join(root, 'crew/facts', f), 'utf8').split('\n').forEach((l, i) => { if (l.trim()) { const d = JSON.parse(l); for (const k of ['does', 'without', 'made', 'size']) if (d[k]) show(`crew/facts/${f}:${i + 1}`, d[k]) } })
    readFileSync(join(root, 'frontier.jsonl'), 'utf8').split('\n').forEach((l, i) => { if (l.trim()) { const d = JSON.parse(l); for (const k in d) if (typeof d[k] === 'string' && k !== 'id') show(`frontier.jsonl:${i + 1} ${d.id} ${k}`, d[k]) } })
    for (const d of JSON.parse(readFileSync(join(root, 'knowledge/items.json'), 'utf8'))) for (const k in d) if (typeof d[k] === 'string' && k !== 'id') show(`knowledge/items.json ${d.id} ${k}`, d[k]); process.exit(0) }
  const r = check(makeValues(await open())); for (const b of r.bad) console.log(b); for (const g of r.gone) console.log('no longer said, take it out of page/numbers.tsv:', g); console.log(r.bad.length || r.gone.length ? 'page/numbers: not in order' : `page/numbers: no number that follows from the shapes is typed by hand (${Object.entries(r.count).map(q => q.reverse().join(' ')).join(', ')})`); process.exit(r.bad.length || r.gone.length ? 1 : 0)
}
