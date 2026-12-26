// Every claim in data/claims/analysis.json must be, word for word, the one in its result file analysis/*/results_*.json, and none may be missing or left over.
// Fails otherwise: then somebody ran a sum anew and did not merge it. Cure: look at the differences, then python analysis/common/collect.py.
import fs from 'node:fs'; const R = new URL('../', import.meta.url), rd = f => JSON.parse(fs.readFileSync(new URL(f, R))), left = rd('analysis/common/left_out.json'), now = new Map, bad = [];
for (const d of fs.readdirSync(new URL('analysis', R), { withFileTypes: true }).filter(d => d.isDirectory())) for (const f of fs.readdirSync(new URL(`analysis/${d.name}`, R)).filter(f => /^results_.*\.json$/.test(f))) {
  const k = `${d.name}/${f}`; if (left[k]) continue; const q = rd(`analysis/${k}`).claims;
  for (const c of Array.isArray(q) ? q : []) { if (now.has(c.id)) bad.push(`${c.id}: in two result files, ${now.get(c.id).k} and ${k}`); now.set(c.id, { c, k }); }
}
const same = (a, b) => a === b || (a && b && typeof a === 'object' && typeof b === 'object' && Object.keys(a).length === Object.keys(b).length && Object.keys(a).every(k => same(a[k], b[k])));
const old = new Map(rd('data/claims/analysis.json').map(c => [c.id, c]));
for (const [id, { c, k }] of now) { const o = old.get(id); if (!o) bad.push(`${id}: in ${k}, not merged`); else if (!same(o, c)) bad.push(`${id}: ${o.value} merged, ${c.value} in ${k}${o.value === c.value ? ' (words differ)' : ''}`); }
for (const id of old.keys()) if (!now.has(id)) bad.push(`${id}: merged, but no result file has it any more`);
if (now.size < 100) bad.push(`only ${now.size} claims found: the result files were not read`);
for (const b of bad) console.log('  ' + b); console.log(bad.length ? `FAIL ${bad.length} claims do not match their result files` : `ok   ${now.size} claims equal their result files`); process.exit(bad.length ? 1 : 0);
