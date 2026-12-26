// What counts as a number in a sentence: one rule for the build (page/marks.mjs, which gives each its word and its source) and for the page (mark.js, which finds it again and makes it a button).
// Left out, because they are names and not quantities: years of a calendar, standards, programs, sizes of bolts and grades of steel (M64, S355), numbers of files and joints.
const NAMES = /&#?\w+;|https?:\S+|\bcommit \w+|\bIEC[ -][\d-]+|\bISO[ -][\d-]+|\bEN[ -][\d-]+|\bDNV[\w -]*\d+|\bOpenFAST [\d.]+|\bIEA[ -]15\S*|\b[A-Za-z]+[-.]?\d[\w.-]*|\b(?:1[89]|20)\d\d\b(?![\d,.]*\d| ?(?:mm|m|kg|kN|t|tonnes?|metres|kilometres|volts|hours|bolts|studs|times|°|%)\b)|\b(?:Joint|Section|Floor|Class|Type|No\.) \d+\b/g
const BIG = 'eleven|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|millions?'
const UNIT = 'metres?|centimetres|millimetres|kilometres|tonnes|kilos?|kilograms|litres|volts|watts|degrees|percent|per cent|seconds|minutes|hours|days|weeks|months|years|times|bars?|parts? in'
const NUM = new RegExp(`\\d{1,3}(?:[ \\u00a0]\\d{3})+(?!\\d)|\\d[\\d,]*(?:\\.\\d+)?(?<!,)|\\b(?:(?:${BIG})(?:[- ](?:one|two|three|four|five|six|seven|eight|nine|${BIG}))*|(?:two|three|four|five|six|seven|eight|nine|ten|twelve)(?=[- ](?:${UNIT})\\b))\\b`, 'gi')
export const numbersIn = s => { const bare = s.replace(NAMES, q => ' '.repeat(q.length)); return [...bare.matchAll(NUM)].map(m => ({ i: m.index, t: m[0] })) }
export const squeeze = s => s.replace(/[\s\u00a0]+/g, ' ').trim()
// sentences with the place where each begins
export const split = s => { const o = []; let i = 0; for (const m of s.matchAll(/[.!?](?=\s+[A-Z'"0-9])/g)) { o.push([i, s.slice(i, m.index + 1)]); i = m.index + 1 } if (i < s.length) o.push([i, s.slice(i)]); return o }
