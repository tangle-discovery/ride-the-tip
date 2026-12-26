// Puts the word of page/marks.mjs on every number in a sentence: the number becomes a button, its underline is the word, and a tap opens its source.
// Looked up by the whole sentence as it stands on the page. A sentence that is not in the table takes the word of the block it stands in (data-w, data-s). What has neither goes into app.unmarked, and page/check fails on it.
import { numbersIn, squeeze, split } from './nums.js'
const WORDS = ['measured', 'published', 'computed', 'assumed'], BLOCK = /^(P|DIV|LI|H1|H2|H3|H4|TD|TH|DT|DD|SMALL|SUMMARY|BLOCKQUOTE|FOOTER|FIGCAPTION|SECTION|HEADER|DETAILS|TABLE|TR|TBODY|DL|BR)$/, OFF = 'svg,script,style,a,button,label,input,[data-nomark],[contenteditable]'
export function makeMark(app, h) {
  const M = app.D.marks || { s: [], t: {} }, open = [], un = app.unmarked = new Set(), roots = ['live', 'high', 'truth', 'text', 'tag', 'note', 'sheet', 'ctl', 'broke'].map(i => document.getElementById(i)).filter(Boolean)
  for (const k in M.t) if (k.includes('\u00b7')) open.push([k.split('\u00b7').map(squeeze).filter(q => q.length > 1), M.t[k]])
  // sentences round a number that the running page puts in: their fixed words are looked for one after the other
  const loose = s => { for (const [parts, list] of open) { let i = 0, ok = parts.length > 0; const at = []; for (const p of parts) { const j = s.indexOf(p, i); if (j < 0) { ok = false; break } at.push([j, j + p.length]); i = j + p.length } if (ok) return { at, list } } return null }
  const own = el => { const o = el && el.closest('[data-w]'); return o && o.dataset.w && o.dataset.s ? [WORDS.indexOf(o.dataset.w), o.dataset.s] : null }
  const find = s => { const N = numbersIn(s); if (!N.length) return []; const t = M.t[s], l = t ? null : loose(s); let k = 0
    return N.map((n, i) => { const w = t ? t[i] : l && l.at.some(a => n.i >= a[0] && n.i < a[1]) ? l.list[k++] : null; return { ...n, w } }) }
  const lines = root => { const out = []; let cur = null; const walk = el => { for (const n of [...el.childNodes]) if (n.nodeType === 3) { if (n.data) { (cur ||= (out.push([]), out[out.length - 1])).push(n) } } else if (n.nodeType === 1) { const b = BLOCK.test(n.tagName); if (b) cur = null; if (n.matches(OFF) || n.hidden) { if (!b && cur) cur.push({ skip: 1, data: n.textContent }) } else walk(n); if (b) cur = null } }; walk(root); return out }
  const mark = root => { if (root.closest('[data-nomark]')) return
    for (const run of lines(root)) { const all = run.map(n => n.data).join(''); if (!numbersIn(all).length) continue; const put = []
      for (const [at, raw] of split(all)) { const lead = raw.length - raw.trimStart().length, s = squeeze(raw)
        // the finished sentence has single blanks only; where each of its letters stands in the text as it is
        const map = []; { let was = true; for (let i = lead; i < raw.length && map.length < s.length; i++) { const sp = /[\s\u00a0]/.test(raw[i]); if (sp && was) continue; map.push(at + i); was = sp } }
        for (const n of find(s)) put.push([map[n.i], map[n.i + n.t.length - 1] + 1, n.w, s, n.t]) }
      let pos = 0; const spans = run.map(n => { const a = pos; pos += n.data.length; return [n, a, pos] })
      for (let [a, b, w, s, t] of put.reverse()) { const q = spans.find(q => a >= q[1] && b <= q[2]); if (!q || q[0].skip) continue; w ||= own(q[0].parentElement); if (!w) { un.add(`${t} in "${s.slice(0, 160)}"`); continue }
        const n = q[0], el = document.createElement('button'); el.className = 'n q'; el.dataset.k = WORDS[w[0]]; el.src_ = typeof w[1] === 'number' ? M.s[w[1]] : w[1]; el.line_ = s; n.splitText(b - q[1]); const m = n.splitText(a - q[1]); m.replaceWith(el); el.append(m); q[2] = a } } }
  const run = new Set(); let due = 0; const go = () => { due = 0; for (const r of run) { run.delete(r); if (r.isConnected) { mark(r); seen.get(r)?.takeRecords() } } }
  const seen = new Map(); for (const r of roots) { const o = new MutationObserver(() => { run.add(r); due ||= requestAnimationFrame(go) }); seen.set(r, o); o.observe(r, { childList: true, subtree: true, characterData: true }); run.add(r) }
  go()
  document.addEventListener('click', e => { const q = e.target.closest && e.target.closest('button.q'); if (!q) return; e.preventDefault(); e.stopPropagation(); h.source('Where this number comes from', q.textContent, '', q.dataset.k, q.src_, '', q.line_) }, true)
  return { mark, all: () => roots.forEach(mark) }
}
