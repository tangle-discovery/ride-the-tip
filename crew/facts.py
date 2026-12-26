#!/usr/bin/env python3
"""What every kind of part does, what goes wrong without it, how it is made, where its size comes from.
    python crew/facts.py            merges crew/facts/*.jsonl into CREW_DIR/facts.json, prints the coverage, writes crew/FACTS.md
    python crew/facts.py check      the same test, writes nothing; exit 1 if a kind lacks one of the four, two rules of equal rank fight, a rule catches nothing,
                                    or a claim does not hold (a source marked published that names none, an analysis file that is not there)
    python crew/facts.py show GLOB [module]    what the parts with such a name say, and which rule says it
    python crew/facts.py open N_file.jsonl     every rule of a file with the list of parts it catches: read it after each change; `open ways` lists what is made in which way
    python crew/facts.py unchecked [module]    the kinds whose answer is "not checked" though they carry load or keep people safe (the second a guess by their names)

THE FILES. One rule a line. The first digit of the file name is the level: 1 material, 2 family of one subsystem, 3 things that are the same everywhere (bolts, labels, seals), 4 particular parts, 5 what a part does, where its own description only names it.
A rule: p = names, globs split by |   in = subsystems (optional)   mat = materials (optional)   way = a row of ways.jsonl (made, size and load in one word)
        does, without, made, size, from (published, measured, computed, assumed), src (needed if from = published), load (computed, by eye, none), calc (needed if load = computed), note (what the calculation covers)
        not = names for which the rule's `without` is not true; they fall to a lower rule or to "not checked"   each = true: a family rule whose `without` is true of every single piece
WHAT HAPPENS WITHOUT IT has three kinds of answer, told apart in `reason`: own (the rule's sentence stands for this one kind only), group (one sentence for several kinds: it is said of them together), none (only a loose family rule of level 1 or 2 caught it, or nothing did: the answer is "not checked", and that counts as an answer).
        stale = true: the sum named in calc has been replaced and the new one is not entered here yet; the page then says so and leaves the old note out
        proof = the test (a file) or the source that was opened, in words, that stands behind the rule's `without`; the page shows it only with checked = true beside it, set after the truth checker has looked
Each of the four is taken from the highest rule that has it. Rank: level first, then the length of the name that matched without its stars: the more exact name wins. Two rules of one rank with different words are an error.
A name is tried as it stands and without the tails that only tell copies apart (lift_, _window, _front, _lifted, _cut, _out1, _step, a number at the end), so that a rule survives when such copies come and go.
In the words, {what} is the part's own description from the source, {file} the file that draws it, {box} its outside measure as drawn. No CAD, one process, numpy only."""
import os, re, sys, json, time, fnmatch, pathlib, zipfile, collections
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; W = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))); RULES = HERE/'facts'
UNCHECKED = 'What happens without it was not checked.'; TOGETHER = 'Said of a group of parts, not of this one alone: '
FOUR = ('does', 'without', 'made', 'size'); SOURCES = ('published', 'measured', 'computed', 'assumed'); LOADS = ('computed', 'by eye', 'none')
TAILS = {'cover': r'_cut$', 'tower': r'_front$|_window(_\d+)?$', 'yaw': r'_lifted$|_cut_off$|_(port|stbd)$', 'genrotor': r'_x$', 'stator': r'_step$', 'transition': r'_window$', 'blade': r'_out\d*$', 'cooling': r'_(port|starboard|s)$'}
def stems(mod, n):
    """the name, and the name without the tails that only tell copies apart"""
    out = [n]
    if mod == 'cover': n = re.sub(r'^(lift|ustar)_', '', n); out.append(n)
    for _ in range(4):
        m = re.sub(TAILS[mod], '', n) if mod in TAILS else n
        if m == n: m = re.sub(r'_?\d+$', '', n)
        if m == n or not m: break
        n = m; out.append(n)
    out.append(re.sub(r'_(top|low|rear|front)$', '', out[-1]))
    return list(dict.fromkeys(out))
def box(npz, mem):
    """outside measure as drawn, from the head of the mesh; remembered by size and date of the file"""
    import numpy as np
    s = npz.stat(); k = f'{npz.parent.parent.name}/{npz.stem}'; tag = f'{s.st_size}:{s.st_mtime_ns}'
    if mem.get(k, [0])[0] != tag: V = np.load(npz)['V'].astype(float); mem[k] = [tag, [round(float(x)*1000, 1) for x in V.max(0)-V.min(0)]]
    return mem[k][1]
def kinds():
    out = collections.OrderedDict(); m = W/'cache/facts_box.json'; mem = json.loads(m.read_text()) if m.exists() else {}
    for f in sorted(W.glob('mod/*/closed/parts.json')):
        mod = f.parent.parent.name
        for r in json.loads(f.read_text()):
            n = r.get('part', r['name']); k = f'{mod}.{n}'
            if k in out: continue
            z = f.parent/f"{r['name']}.npz"
            try: b = box(z, mem)
            except Exception: b = None                                      # being replaced at this moment
            out[k] = dict(mod=mod, group=r['group'], part=n, mat=r['material'], what=(r.get('what') or '').strip(), box=b, copies=len(r['matrices'])*r.get('solids', 1), stems=stems(mod if mod != 'base' else r['group'], n))
    try: m.parent.mkdir(exist_ok=True); m.write_text(json.dumps(mem))
    except OSError: pass
    return out
TESTED = {'hub.pitch_battery_block': 'pitch_battery', 'electrical.brake_resistor_grid': 'brake_resistor', 'electrical.safety_controller': 'safety_chain'}      # `without` of these stands in run/without.json: the part taken out of the running machine, in the truth checker's words
def load_rules():
    ways, rules, bad = {}, [], []
    for f in sorted(RULES.glob('*.jsonl')):
        for i, l in enumerate(f.read_text().splitlines(), 1):
            if not l.strip(): continue
            try: r = json.loads(l)
            except ValueError as e: bad.append(f'{f.name}:{i} cannot be read: {e}'); continue
            r['at'] = f'{f.name}:{i}'
            if f.name == 'ways.jsonl':
                if r['way'] in ways: bad.append(f"{r['at']} way {r['way']} is there twice")
                ways[r['way']] = r; r['used'] = 0; continue
            r['level'] = int(f.name[0]); r['pats'] = [(p, len(re.sub(r'[*?]', '', p)), None if re.search(r'[*?\[]', p) is None else re.compile(fnmatch.translate(p))) for p in r['p'].split('|')]; r['mods'] = r['in'].split('|') if r.get('in') else None; r['mats'] = r['mat'].split('|') if r.get('mat') else None; r['no'] = [re.compile(fnmatch.translate(p)) for p in r['not'].split('|')] if r.get('not') else []; r['hit'] = {p: 0 for p, _, _ in r['pats']}; r['parts'] = []; rules.append(r)
    for r in rules:
        if r.get('way'):
            w = ways.get(r['way'])
            if not w: bad.append(f"{r['at']} unknown way {r['way']}"); continue
            w['used'] += 1
            for k in ('made', 'size', 'from', 'src', 'load', 'calc', 'note'):
                if k in w and k not in r: r[k] = w[k]
    for w in ways.values():
        if not w['used']: bad.append(f"{w['at']} way {w['way']} is used by no rule")
    P = (ROOT/'cad/params.py').read_text(); known = dict(re.findall(r"'(\w+)':\s*\([^'\n]*'[^']*',\s*'(published|computed|assumed)'", P)); known.update(TOWER_OD='published', TOWER_T='computed', TOWER_Z='published', PILE_T='computed')
    for r in rules:                                                        # do the claims hold?
        if r.get('from', 'assumed') not in SOURCES or r.get('load', 'none') not in LOADS: bad.append(f"{r['at']} unknown source or load")
        if r.get('from') == 'published':
            if not r.get('src'): bad.append(f"{r['at']} says published and names no source")
            for n in re.findall(r'params\.py (\w+)', r.get('src', '')):
                if known.get(n) != 'published': bad.append(f"{r['at']} {n} is not marked published in cad/params.py")
        if r.get('load') == 'computed' and not (r.get('calc') and (ROOT/r['calc']).is_file()): bad.append(f"{r['at']} says computed; no such file: {r.get('calc')}")
        for n in re.findall(r'\b(?:analysis|tolerances|crew|cad|data)/[\w/]+\.(?:py|json|md|mjs)', json.dumps({k: r[k] for k in ('size', 'src', 'note', 'does', 'without', 'made', 'proof') if k in r})):
            if not (ROOT/n).is_file(): bad.append(f"{r['at']} names a file that is not there: {n}")
    return ways, rules, bad
def fam_(k): s = k['stems']; return s[-2] if len(s) > 1 and s[-2].startswith(s[-1]+'_') and re.search(r'_(top|low|rear|front)$', s[-2]) else s[-1]
SAFE = re.compile(r'lifeline|ladder|rung|rail|guard|toe_|grating|hatch|gate|stair|step|platform|anchor|rope|harness|rescue|extinguish|fire|smoke|alarm|stop_|lock|escape|exit|emerg|first_aid|lift_|brake|interlock|barrier|landing', re.I)
def cap(s): return s[:1].upper()+s[1:]
VERB = re.compile(r': |\b(holds?|carr(y|ies)|keeps?|shows?|takes?|closes?|stops?|joins?|protects?|catch(es)?|lets?|guides?|press(es)?|counts?|measures?|lifts?|warns?|tells?|feeds?|opens?|locks?|clamps|turns|spreads|reads|gives|drives|seals|brings|leads|Part of)\b')
def bare(t): return len(t.split()) <= 8 and '. ' not in t and ' that ' not in t and not VERB.search(t)
def fill(t, k):
    w = re.sub(r'^(on the bedplate|inside the bedplate|yaw drive|main frame|hydraulic unit|yaw grease|yaw deck): ', '', k['what']); w = re.sub(r'^yaw (gear|pinion)$', r'yaw \1', w); w = cap(w.rstrip('. ')) or cap(k['part'].replace('_', ' '))
    b = k['box']; f = 'cad/' if k['mod'] == 'base' else f"crew/{k['mod']}.py"
    return re.sub(r'  +', ' ', t.replace('{what}', w).replace('{file}', f if f != 'cad/' else 'cad/hub.py').replace('{box}', ' x '.join(f'{x:,.0f}' if x >= 10 else f'{x:.1f}' for x in b)+' mm' if b else 'not measured')).strip()
def resolve(K, rules):
    facts, why, bad = {}, {}, []; byname = collections.defaultdict(list); glob = []; near = {}
    for r in rules:
        for p, n, rx in r['pats']:
            if rx is None: byname[p].append((r, p, n))
            else: glob.append((r, p, n, rx))
    for key, k in K.items():
        best = {}
        def offer(r, p, n):
            if r['mods'] and (k['group'] if k['mod'] == 'base' else k['mod']) not in r['mods']: return
            if r['mats'] and k['mat'] not in r['mats']: return
            r['hit'][p] += 1
            if not r['parts'] or r['parts'][-1] != key: r['parts'].append(key)
            rank = (r['level'], n)
            for f in ('does', 'without', 'made', 'size', 'load'):
                if f not in r or f == 'without' and (r['level'] <= 2 and not r.get('each') and p != k['part'] or any(x.match(s) for x in r['no'] for s in k['stems'])): continue
                b = best.get(f)
                if b is None or rank > b[0]: best[f] = (rank, r)
                elif rank == b[0] and b[1] is not r and any(r.get(q) != b[1].get(q) for q in ((f,) if f in ('does', 'without', 'made') else (f, 'from', 'src') if f == 'size' else (f, 'calc', 'note'))): bad.append((key, f, b[1]['at'], r['at']))
        for s in k['stems']:
            for q in byname.get(s, ()): offer(*q)
        g_ = k['group'] if k['mod'] == 'base' else k['mod']
        if g_ not in near: near[g_] = [x for x in glob if not x[0]['mods'] or g_ in x[0]['mods']]
        for r, p, n, rx in near[g_]:
            if (not r['mats'] or k['mat'] in r['mats']) and any(rx.match(s) for s in k['stems']): offer(r, p, n)
        g = {f: fill(best[f][1][f], k) if f in best else '' for f in FOUR}; z = best['size'][1] if 'size' in best else {}; l = best['load'][1] if 'load' in best else {}
        g['size_source'] = z.get('from', 'assumed') if z else ''; g['load'] = l.get('load', '')
        if z.get('src'): g['size'] += f" Source: {z['src']}."
        if g['size'] and k['box'] and '{box}' not in z['size']: g['size'] += ' '+fill('As drawn it fills a box of {box}.', k)
        if g['load'] == 'by eye': g['size'] += ' Strength: sized by eye'+(f", {l['note']}." if l.get('note') else '.')
        if g['load'] == 'computed' and l.get('stale'): g['size'] += ' Strength: an older sum, which has been replaced; the new one is not entered here yet.'
        elif g['load'] == 'computed': g['size'] += f" Strength: computed in {l['calc']}"+(f" ({l['note']})." if l.get('note') else '.')
        facts[key] = {f: g[f] for f in (*FOUR, 'size_source', 'load')}; why[key] = {f: best[f][1]['at'] for f in best}
    n = collections.Counter(w['without'] for w in why.values() if 'without' in w); at = {r['at']: r for r in rules}
    for key, g in facts.items():                                           # whose reason is it?
        a = why[key].get('without'); g['reason'] = 'none' if a is None else 'own' if n[a] == 1 or at[a].get('each') else 'group'
        if a and at[a].get('proof') and at[a].get('checked'): g['proof'] = at[a]['proof']
        if key in TESTED:
            q = json.loads((ROOT/'run/without.json').read_text()); w = q[TESTED[key]]['words']
            if q['words_hold_for'] == q['mark']: g.update(without=f"{w} ({cap(q['beside_all'])}.)", reason='own', proof=f"run/without.json: {q[TESTED[key]]['case']}; {q['beside_all']}. Assumed: {q[TESTED[key]]['assumed']}"); continue
            g.pop('proof', 0); print('run/without.json: the words were set for other numbers, not shown:', key)
        if g['reason'] == 'none': g['without'] = UNCHECKED
        if g['reason'] == 'group': g['without'] = TOGETHER+g['without']
    # a glob that lost on every field to a more exact one is dead weight, but not wrong; one that catches nothing is
    return facts, why, bad
def table(H, R): return ['| '+' | '.join(H)+' |', '|'+'---|'*len(H)]+['| '+' | '.join(str(x) for x in r)+' |' for r in R]
def main(a):
    t0 = time.time(); K = kinds(); ways, rules, bad = load_rules(); F, why, fights = resolve(K, rules)
    if a[:1] == ['show']:
        for k in F:
            if fnmatch.fnmatch(K[k]['part'], a[1]) and (len(a) < 3 or K[k]['mod'] == a[2]): print(k, f"[{K[k]['mat']}]", *(f'\n  {f}: {F[k][f]}   <{why[k].get(f, "")}>' for f in F[k]))
        return 0
    if a[:1] == ['unchecked']:
        by = collections.defaultdict(list)
        for k, v in F.items():
            if v['reason'] == 'none' and a[1:2] in ([], [K[k]['mod']]): by[K[k]['mod'], 'carries load' if v['load'] in ('computed', 'by eye') else 'keeps people safe, by its name' if SAFE.search(K[k]['part']+' '+K[k]['what']) else ''].append(k)
        for (m, c), l in sorted(by.items()):
            if c: print(f'{m}, {c}: {len(l)} kinds\n    '+' '.join(sorted({re.sub(r'[0-9]+', '#', fam_(K[k])) for k in l})))
        return 0
    if a[:1] == ['open'] and a[1] == 'ways':                               # every way of making and all that is said to be made so
        by = collections.defaultdict(set); made = {json.dumps(w.get('made')): n for n, w in ways.items()}
        for k in F: by[made.get(json.dumps({r['at']: r for r in rules}[why[k]['made']]['made']), 'own words') if 'made' in why[k] else 'none'].add(f"{K[k]['mod']}.{re.sub(r'[0-9]+', '#', fam_(K[k]))}[{K[k]['mat']}]")
        for n in sorted(by): print(f'{n}:', ' '.join(sorted(by[n])))
        return 0
    if a[:1] == ['open']:
        for r in rules:
            if r['at'].startswith(a[1]): print(r['at'], '|', r['p'], '|', r.get('way', ''), '|', r.get('does', ''), '\n    ', len(r['parts']), ' '.join(sorted({re.sub(r'\d+', '#', x) for x in r['parts']}))[:1500])
        return 0
    lack = {k: [f for f in (*FOUR, 'size_source', 'load') if not F[k][f]] for k in F}; lack = {k: v for k, v in lack.items() if v}
    seen = set(); fl = []
    for k, f, x, y in fights:
        if (f, x, y) not in seen: seen.add((f, x, y)); fl.append(f'{x} and {y} fight over "{f}" of {k}')
    SRC = {f.stem: f.read_text() for f in HERE.glob('*.py') if f.stem != 'facts'}; later = lambda r: ' and '.join(sorted({f'crew/{m}.py' for p, _, rx in r['pats'] if rx is None and '.' not in p for m, t in SRC.items() if (not r['mods'] or m in r['mods']) and re.sub(r'_?$', '', p) in t}))      # told, still counted: the source is ahead of the solids
    dead = [f"{r['at']} catches nothing: {r['p']}"+(f' (named in {later(r)}: waits for the next drawing)' if later(r) else '') for r in rules if not r['parts']]; idle = [f"{r['at']} {p}" for r in rules if r['parts'] for p, n in r['hit'].items() if not n]
    per = collections.defaultdict(lambda: collections.Counter())
    for k in F:
        c = per[K[k]['mod']]; c['kinds'] += 1; c['pieces'] += K[k]['copies']
        for f in FOUR: c[f] += bool(F[k][f])
        c[F[k]['size_source']] += 1; c['reason '+F[k]['reason']] += 1; c['proof'] += bool(F[k].get('proof')); c['load '+F[k]['load']] += 1
    H = ['subsystem', 'kinds', 'does', 'without', 'made', 'size', 'published', 'measured', 'computed', 'assumed', 'strength computed', 'by eye', 'carries no load']; col = ('kinds', *FOUR, *SOURCES, 'load computed', 'load by eye', 'load none')
    tot = sum(per.values(), collections.Counter()); R = [[m, *(c[x] for x in col)] for m, c in per.items()]+[['all', *(tot[x] for x in col)]]
    for r in [H]+R: print(f'{r[0]:11}', *(f'{str(x)[:9]:>9}' for x in r[1:]))
    print(f'{len(F)} kinds, {len(rules)} rules, {len(ways)} ways of making; all four said: {len(F)-len(lack)}; {time.time()-t0:.1f} s')
    print(f"what happens without it: a sentence of its own {tot['reason own']}, said of a group {tot['reason group']}, not checked {tot['reason none']}; tested or from an opened source {tot['proof']}")
    wait = [f"{r['at']} {r['p']}" for r in rules if r.get('proof') and not r.get('checked')]
    if wait: print(f'reasons with a proof that nobody else has looked at yet, not shown: {len(wait)}', *wait, sep='\n    ')
    n = [k for k, v in F.items() if bare(v['does'])]; print(f'does only its own short description, worth a sentence (a guess by its words, no error): {len(n)}'+(' '+', '.join(n[:8]) if n else ''))
    for t, l in (('lack something', [f'{k} [{K[k]["mat"]}] {", ".join(v)}'+('' if K[k]['mod'] not in SRC or re.sub(r'_?\d+$', '', K[k]['part']) in SRC[K[k]['mod']] else ' (not written out in the source: perhaps gone with the next drawing)') for k, v in lack.items()]), ('rules of equal rank that fight', fl), ('rules that catch nothing', dead), ('claims that do not hold', bad)):
        print(f'{t}: {len(l)}'); [print('   ', x) for x in l[:int(os.environ.get('SHOW', 40))]]
    if idle: print(f'names inside working rules that catch nothing at the moment (no error, kinds come and go): {len(idle)}'); [print('   ', x) for x in idle[:int(os.environ.get('IDLE', 0))]]
    wrong = bool(lack or fl or dead or bad)
    if a[:1] == ['check']: return int(wrong)
    (W/'facts.json').write_text(json.dumps(F, ensure_ascii=False, indent=0)); print('wrote', 'CREW_DIR/facts.json'); report(K, F, H, R); return int(wrong)
CORRECTED = [      # by hand; the counts are those of the day of the check
    ['blade: cap_plank_*', 224, 'published', 'assumed', 'Thickness and width of the whole spar cap are published. That it is laid from planks 6 mm thick, seven side by side, is our choice.'],
    ['genrotor: magnet_block_n, magnet_block_n_x, magnet_block_s', 3, 'published', 'assumed', 'Inner radius, share of the pole pitch (0.80) and length of a pole are published. The division into blocks, the base plate of 8 mm and the cover of 1.2 mm are ours.'],
    ['stator: coil_copper, slot_liner, slot_wedge, each also as _step', 6, 'published', 'assumed', 'The slot is published. Ten turns, the liner and the wedge are ours, and the slot is drawn open, not with the published mouth of 20 mm.'],
    ['hub: hub_casting', 1, 'published', 'assumed', 'Only the diameter of 7,940 mm is published. The wall of 70 mm and the shape are ours.'],
    ['yaw: bedplate', 1, 'published', 'assumed', 'Centre line and end diameters follow the reference. The reference has steel of 50 mm; ours is cast iron with a wall of our own.'],
    ['bearing: srb_cage', 1, 'computed', 'assumed', 'No file computes the cage.'],
    ['blade: root_nut', 1, 'computed', 'assumed', 'It follows from the thread M42, and that was assumed.'],
]
def report(K, F, H, R):
    fam = lambda k: re.sub(r'\d+', '#', fam_(K[k]))
    L = ['# What the parts say, counted', '', 'Written by `python crew/facts.py` from the rules in `crew/facts/`; do not edit by hand. `python crew/facts.py check` tests the rules. Nothing here has been built: how a part is made is how such parts are made in a workshop, not a record of one that was.', '', '## Where the sizes come from', '', *table(H, R), '',
         '- **published**: the dimension that counts (diameter, wall, thickness) is in the IEA 15 MW reference, or in a standard the part names. Lengths of single pieces are ours even then, and the part says so.', '- **measured**: none. Nobody here held a real part.', '- **computed**: the size came out of a file in `analysis/` or `tolerances/`.', '- **assumed**: we chose it. That is most of this machine.', '- **strength computed** does not mean strong enough: some of our own sums give a short life. The part says what the sum covers.', '']
    L += ['## Claims of a published or computed size that were too generous', '', 'Checked by hand against `crew/PARTS.csv` as it stood then: 555 kinds claimed a published size, 235 of them are only assumed, 320 keep it. 10 claimed a computed size, 2 of them are only assumed.', '',
          *table(['parts', 'kinds', 'claimed', 'says now', 'why'], CORRECTED), '', 'Three kinds said less than they could: `box_ring_inner`, `box_ring_outer` and `rim_end_flange` of the generator were called assumed, but their size was chosen in `analysis/generator/stiff_drum.py`; they now say computed.', '']
    L += ['## Strength computed', '']; g = collections.OrderedDict()
    for k in F:
        if F[k]['load'] == 'computed': g.setdefault((K[k]['mod'], F[k]['size'].split('Strength: ')[-1]), []).append(fam(k))
    L += table(['subsystem', 'parts', 'what was computed'], [[m, ', '.join(sorted(set(v))), t] for (m, t), v in g.items()])
    L += ['', '## Load-carrying parts that are only sized by eye', '', 'Families, heaviest duty not sorted. Copies that differ only in a number are one name. Bolts, nuts and washers are counted at the end of each row, not named.', '']; g = collections.OrderedDict(); small = re.compile(r'(bolt|screw|nut|washer|rivet|stud)(_|$)')
    for k in F:
        if F[k]['load'] == 'by eye': a, b = g.setdefault(K[k]['mod'], (set(), set())); (b if small.search(K[k]['part']) else a).add(fam(k))
    L += table(['subsystem', 'families', 'names', 'and fastener families'], [[m, len(a), ', '.join(sorted(a)), len(b)] for m, (a, b) in g.items()])
    (HERE/'FACTS.md').write_text('\n'.join(L)+'\n'); print('wrote crew/FACTS.md')
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
