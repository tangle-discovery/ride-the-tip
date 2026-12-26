// Which numbers rest on the load series analysis/loads. That series was run on the PUBLISHED machine (analysis/loads/index.json), ours is heavier: until the final run every life and share that comes from it says so.
// The rule goes by the source, not by hand: a claim by its program, a row of analysis/load_path.json by the source of its load, a result file by the program beside it. After the final run on our own machine: OURS = true, and the words go
import { readFileSync, existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
const root = join(dirname(fileURLToPath(import.meta.url)), '..'), OURS = false
export const SAYS = OURS ? '' : 'With the loads of the published machine and blades that do not shake; above 21 m/s not proven. Our own is heavier, to be calculated again.'
// program: the claims of it that do not depend on the series
const USE = { 'analysis/bearings/bearings.py': /bearings\.C_(front|rear)$/, 'analysis/bearings/contact_fe.py': null, 'analysis/bearings/pitch.py': null, 'analysis/bearings/creep.py': /creep_(drawn|hand|stop)$/, 'analysis/root_joint/fatigue.py': null, 'analysis/root_joint/insert_tip.py': null, 'analysis/shaft/fatigue.py': null, 'analysis/support/strength.py': /sigma_cr$/ }
const FILES = ['crew/checks/foot_life.json', 'analysis/shaft/results_fatigue.json', 'analysis/root_joint/results_fatigue.json', 'analysis/root_joint/results_insert_tip.json', 'analysis/bearings/results_bearings.json', 'analysis/bearings/results_pitch.json', 'analysis/support/results_strength.json']
const series = /analysis\/(loads|support|root_joint)|top_motion|stops\.json/, kinds = JSON.parse(readFileSync(join(root, 'analysis/load_path.json'), 'utf8')).kinds, row = id => kinds.find(k => k.id === id)
export const claimRests = c => { const p = /^analysis\/[\w/]+\.py/.exec(c.source || ''); if (OURS || !p) return false; if (p[0] in USE) return !(USE[p[0]] && USE[p[0]].test(c.id))
  if (existsSync(join(root, p[0])) && /from common\.loads import[^\n]*Loads|\bLoads\(/.test(readFileSync(join(root, p[0]), 'utf8'))) throw Error(`page/loads.mjs: ${p[0]} reads the load series and is not in the list (claim ${c.id})`); return false }
export const fileRests = (file, id) => !OURS && (FILES.includes(file) || file === 'analysis/load_path.json' && !!id && series.test(row(id)?.load?.source || ''))
export const idIn = n => (/kinds[.,]id=(\w+)/.exec([].concat(n.at || n.keys || []).join(',')) || [])[1]
// a part whose strength was summed with that series; "group.name". A size that names a later list of its own is left alone
// and one that names another program than the row of the part (a stiffness, say) too
const glob = p => new RegExp('^' + p.replace(/[.+^${}()[\]\\]/g, '\\$&').replace(/\*/g, '.*') + '$'), parts = kinds.filter(k => series.test(k.load?.source || '') && k.calculation).flatMap(k => [].concat(k.parts || []).map(p => [glob(p), k.calculation]))
export const partRests = (name, size) => !OURS && parts.some(([r, by]) => (size || '').includes(by) && r.test(name))
