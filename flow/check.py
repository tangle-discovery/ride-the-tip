"""Recomputes the headline numbers from the stored pressure and wall shear and lays them beside what was measured and published. No solver, under a minute.
  python flow/check.py               the stored results; fails if a sum does not come out again or if headline.json has drifted
  python flow/check.py OTHER_DIR     also lays a repeat of the runs (run.sh) beside the stored ones
  python flow/check.py --write       writes headline.json anew"""
import csv, json, math, pathlib, re, sys, numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RES = HERE/'results'; sys.path.insert(0, str(HERE)); from post import faces
def surface(name, d=RES):
    """torque and thrust of the whole rotor from the stored skin; the flat tip, a few parts in 10^4, is not in it"""
    J = json.load(open(d/f'{name}.json')); Z = np.load(d/f'{name}.skin.npz'); X = Z['X'].astype(float); S, C = faces(X); S *= -np.sign((S*(C-C.mean(1, keepdims=True))).sum()); A = np.linalg.norm(S, axis=-1, keepdims=True)
    f = Z['p'].astype(float)[..., None]*S+Z['tau'].astype(float)*A; n = 2 if J['rotor'] == 'phase6' else 3; return J, n*(C[..., 1]*f[..., 2]-C[..., 2]*f[..., 1]).sum(), n*f[..., 0].sum()
UP, LO = (0, .005, .01, .02, .04, .06, .1, .2, .36, .56, .68, .8, 1.), (.005, .01, .02, .06, .14, .28, .44, .68, .92)      # places of the pressure holes, as fractions of the chord
def holes(d):
    """measured circles to holes: [suction side], [pressure side] as (x/c, cp); two circles at one place are parted by their pressure"""
    out = ([], []); X, P = d['xc'], d['cp']
    for x, c in zip(X, P):
        pair = [q for y, q in zip(X, P) if abs(y-x) < .003]; near = lambda S: min(S, key=lambda t: abs(t-x)); u, l = near(UP), near(LO)
        k = (c > min(pair)) if len(pair) > 1 else abs(l-x) < abs(u-x); out[k].append(((u, l)[k], c))
    return out
def pressures(J, U, x):
    """our pressure at the holes of one station, over the stagnation pressure of the section as in the experiment: rows (side, x/c, measured, ours)"""
    D = json.load(open(HERE/'data/phase6_pressures.json'))['pressures'].get(str(int(U)))
    if not D or not isinstance(J['cp'], dict): return []
    g = J['cp'][str(float(x))]; xc = np.array(g['xc']); xc = xc/xc.max(); cp = np.array(g['cp']); cp = cp/cp.max(); n = {'quick': 4, 'coarse': 6, 'fine': 8, 'extra': 10}[J['level']]; i = int(xc.argmin()); a, b = (xc[n:i+1], cp[n:i+1]), (xc[i:], cp[i:]); a = [q[::-1] for q in a]
    sides = (a, b) if np.interp(.2, *a) < np.interp(.2, *b) else (b, a); out = []
    for k in (0, 1):
        for t, c in holes(D[x])[k]: out.append((k, t, c, float(np.interp(t, *sides[k])) if t < 1 else float(cp[:n].mean())))
    return out
def settling(name):
    """the rule of campaign.py, worked out again from the force history in evidence/: the mean of torque and of thrust over the last 150 iterations against the 150 before, both within 0.3 %. The history is that of the job whose reduced result is byte for byte the stored one"""
    mine = (RES/f'{name}.json').read_bytes(); job = [f.parent for f in sorted((HERE/'evidence').glob(f'*/{name}.json')) if f.read_bytes() == mine]
    if not job: return None
    out = [job[0].name]
    for q in ('moment', 'force'):
        R = {}
        for f in sorted((job[0]/name).glob(f'*/{q}.dat'), key=lambda f: float(f.parent.name)): R.update((float(l.split()[0]), float(re.sub(r'[()]', ' ', l).split()[1])) for l in open(f) if l[0] != '#')
        t = max(R); a, b = ([v for k, v in R.items() if t-150*(i+1) < k <= t-150*i] for i in (0, 1)); assert len(b) >= 30, f'{name}: the history is too short'; out.append(100*(sum(a)/len(a)/(sum(b)/len(b))-1))
    return out
def verdict(best):
    """what PREDICTION.md, written before the runs, asks of each quantity; finest settled mesh"""
    M = json.load(open(HERE/'data/phase6_measured.json')); pc = lambda a, b: 100*(a/b-1); print('\nThe verdict, by the bands of PREDICTION.md')
    L = best.get('phase6_7')
    if L:
        lv = [l for l in ('quick', 'coarse', 'fine', 'extra') if l in L]; J, k = L[lv[-1]], L[lv[-2]]; i = M['torque']['wind'].index(7); T = next(float(r['mean']) for r in csv.DictReader(open(HERE.parent/'data/measured/phase6/measured.csv')) if r['quantity'] == 'thrust' and float(r['wind_m_s']) == 7)
        for w, o, t, before, band in [('torque', J['torque'], M['torque']['value'][i], k['torque'], 15), ('thrust', J['thrust'], T, k['thrust'], 10)]+[(f'cn at {x}', J['sections'][x]['cn'], M[f'cn_{x}']['value'][i], k['sections'][x]['cn'], 10) for x in ('0.30', '0.63', '0.95')]:
            m, st = pc(o, t), pc(o, before); print(f'  published rotor, 7 m/s   {w:12}{m:+6.1f} %, band {band} %: {"inside" if abs(m) <= band else "OUTSIDE"}   last mesh step {st:+.1f} %, half the band {band/2:g} %: {"resolved" if abs(st) < band/2 else "NOT RESOLVED"}')
        for x in ('0.30', '0.63', '0.95'): d = J['sections'][x]['ct']-M[f'ct_{x}']['value'][i]; st = J['sections'][x]['ct']-k['sections'][x]['ct']; print(f'  published rotor, 7 m/s   ct at {x}  {d:+.3f}, band 0.02: {"inside" if abs(d) <= .02 else "OUTSIDE"}   last mesh step {st:+.3f}, half the band 0.01: {"resolved" if abs(st) < .01 else "NOT RESOLVED"}')
        print(f'  published rotor, 7 m/s   root bending {pc(J["root_flap_moment"], M["root_flap_moment"]["value"][i]):+.1f} %: no band was written for it, it is the worst miss and its cause is not known\n  published rotor, 10 and 15 m/s: not settled, so neither met nor missed')
    L = best.get('ours_10')
    if L:
        lv = [l for l in ('quick', 'coarse', 'fine', 'extra') if l in L]; J = L[lv[-1]]; c = next(c for c in json.load(open(HERE/'data/core.json'))['cases'] if c['U'] == 10); p = pc(J['power'], c['published']['aero_power_MW']*1e6); t = pc(J['thrust'], c['published']['thrust_MN']*1e6); P, T = pc(J['torque'], c['torque']), pc(J['thrust'], c['thrust'])
        r = np.array(J['r']); g = np.linspace(.40, .95, 56)*r.max(); n = 100*(np.interp(g, r, J['normal'])/np.interp(g, c['r'], c['normal'])-1); d = 100*(np.interp(g, r, J['driving'])/np.interp(g, c['r'], c['driving'])-1); yes = lambda ok: 'as expected' if ok else 'NOT AS EXPECTED'
        print(f'  our blade, 10 m/s, {len(lv)} mesh{"es" if len(lv) > 1 else ": nothing below counts yet"} (expectations against other calculations, not measurements; nobody has built it)')
        for w, v, e, ok in (('power, published table', p, '2 to 12 % lower', -12 <= p <= -2), ('thrust, published table', t, 'within 6 %', abs(t) <= 6), ('power, our own core', P, 'within 10 %', abs(P) <= 10), ('thrust, our own core', T, 'within 8 %', abs(T) <= 8), ('thrust along the blade, 40 to 95 %, worst place', n[abs(n).argmax()], 'within 8 %', abs(n).max() <= 8), ('drive along the blade, 40 to 95 %, worst place', d[abs(d).argmax()], 'within 8 %', abs(d).max() <= 8)): print(f'    {w:50}{v:+6.1f} %   expected {e}: {yes(ok)}')
    print('  our blade at other wind speeds: not run; one speed is the limit of this work')
def finest_error(q, h):
    """three meshes: order of convergence and the error of the finest by Richardson with a safety factor of 1.25; without a clean order the full spread is the error"""
    d1, d2 = q[1]-q[0], q[2]-q[1]; r = h[1]/h[2]
    if d1*d2 <= 0 or abs(d2) >= abs(d1): return None, 100*(max(q)-min(q))/abs(q[2])
    p = min(math.log(d1/d2)/math.log(r), 2.); return p, 100*1.25*abs(d2/q[2])/(r**p-1)
def old_runs(M):
    """10 and 15 m/s on the published rotor: stopped at 800 iterations before they had settled, on an earlier mesh; shown with their misses, not counted as results"""
    R = {}
    for f in sorted((RES/'unsettled').glob('*.json')): J, Q, T = surface(f.stem, RES/'unsettled'); assert abs(Q-J['torque']) < .02*J['torque']+J['torque_swing'] and J['solver']['sound']; R[J['U'], J['cells']] = J
    if R: print('\nNOT SETTLED, so not results: the published rotor at 10 and 15 m/s, two meshes, against MEASURED')
    for (U, c), J in sorted(R.items()):
        i = M['torque']['wind'].index(int(U)); m = lambda k: M[k]['value'][i]; r = [(J['torque'], m('torque')), (J['root_flap_moment'], m('root_flap_moment'))]
        print(f'  {U:g} m/s {c/1e6:.2f}M   torque {r[0][0]:.4g} against {r[0][1]:.4g} ({100*(r[0][0]/r[0][1]-1):+.1f} %), still swinging by {100*J["torque_swing"]/J["torque"]:.1f} %   root bending {r[1][0]:.4g} against {r[1][1]:.4g} ({100*(r[1][0]/r[1][1]-1):+.1f} %)   '+'   '.join(f"cn {x} {J['sections'][x]['cn']-m('cn_'+x):+.2f}" for x in ('0.30', '0.63', '0.95')))
def main():
    a = [x for x in sys.argv[1:] if x != '--write']; other = pathlib.Path(a[0]) if a else None; bad = 0; H = {}; rows = []; levels = ('quick', 'coarse', 'fine', 'extra')
    M = json.load(open(HERE/'data/phase6_measured.json')); wind = M['torque']['wind']; thrust = {float(r['wind_m_s']): float(r['mean']) for r in csv.DictReader(open(HERE.parent/'data/measured/phase6/measured.csv')) if r['quantity'] == 'thrust'}
    core = {c['U']: c for c in json.load(open(HERE/'data/core.json'))['cases']}; best = {}; still = []
    print(f'{"run":26}{"cells":>9}{"torque":>12}{"again":>12}{"thrust":>12}{"again":>12}   y+ median')
    for f in sorted(RES.glob('*_*.json')):
        if not f.with_suffix('.skin.npz').exists(): continue
        J, Q, T = surface(f.stem)
        if not J.get('solver', {}).get('sound') or abs(J['solver']['standing']+.2256) > .001: print(f'{f.stem:26} REFUSED: nothing shows that it was solved with the mended solver'); bad += 1; continue
        e = max(abs(Q/J['torque']-1), abs(T/J['thrust']-1)); ok = e < .02; bad += not ok; H[f.stem] = dict(torque=J['torque'], thrust=J['thrust'], cells=J['cells']); print(f'{f.stem:26}{J["cells"]:9d}{J["torque"]:12.5g}{Q:12.5g}{J["thrust"]:12.5g}{T:12.5g}   {J["yplus"]["median"]:.2f}', '' if ok else ' <-- does not come out again')
        w = settling(f.stem); calm = w and max(abs(w[1]), abs(w[2])) < .3; still.append(f'  {f.stem:18}'+(f'torque {w[1]:+.2f} %, thrust {w[2]:+.2f} %   from evidence/{w[0]}'+('' if calm else '   <-- NOT SETTLED: belongs in results/unsettled') if w else 'REFUSED: no force history in evidence/ belongs to it')); bad += not calm
        if not calm: continue
        b, lv = f.stem.rsplit('_', 1); best.setdefault(b, {})[lv] = J
    print('\nSettled? The last 150 iterations against the 150 before; the rule, written before the runs that count: both within 0.3 %'); print(*still, sep='\n')
    pc = lambda a, b: 100*(a/b-1)
    for b, L in best.items():
        lv = [l for l in levels if l in L]; J = L[lv[-1]]; k = L[lv[-2]] if len(lv) > 1 else None; mesh = {q: pc(J[q], k[q]) if k else None for q in ('torque', 'thrust')}
        def row(against, what, ours, theirs, m=None, coef=False): rows.append((abs(ours-theirs)/.02*15 if coef else abs(pc(ours, theirs)), b, lv[-1], against, what, ours, theirs, m, coef))
        if J['rotor'] == 'phase6':
            i = wind.index(int(J['U'])); row('measured', 'torque', J['torque'], M['torque']['value'][i], mesh['torque'])
            row('measured', 'root bending moment', J['root_flap_moment'], M['root_flap_moment']['value'][i], pc(J['root_flap_moment'], k['root_flap_moment']) if k else None)
            if J['U'] in thrust: row('measured (5 stations)', 'thrust', J['thrust'], thrust[J['U']], mesh['thrust']); row('measured (5 stations)', 'thrust, summed as they did', J['thrust_five_stations'], thrust[J['U']])
            for x in ('0.30', '0.63', '0.95'): row('measured', f'cn at {x}', J['sections'][x]['cn'], M[f'cn_{x}']['value'][i], pc(J['sections'][x]['cn'], k['sections'][x]['cn']) if k else None); row('measured', f'ct at {x}', J['sections'][x]['ct'], M[f'ct_{x}']['value'][i], None, True)
        elif not J['bent'] and J['U'] in core:
            c = core[J['U']]; row('published table', 'aerodynamic power', J['power'], c['published']['aero_power_MW']*1e6, mesh['torque']); row('published table', 'thrust', J['thrust'], c['published']['thrust_MN']*1e6, mesh['thrust']); row('our core, rigid', 'power', J['power'], c['torque']*J['rpm']*math.pi/30, mesh['torque']); row('our core, rigid', 'thrust', J['thrust'], c['thrust'], mesh['thrust'])
    for title, sel in (('Against MEASURED values, worst first (tangential coefficients: difference, 0.02 ranks with 15 %)', 'phase6'), ('Our blade against other calculations, worst first', 'ours')):
        print('\n'+title)
        for _, b, l, ag, w, o, t, m, c in sorted((r for r in rows if r[1].startswith(sel)), key=lambda r: -r[0]): print(f'  {b:18}{l:8}{ag:23}{w:28}{o:11.4g}{t:11.4g}  '+(f'{o-t:+.3f}' if c else f'{pc(o, t):+6.1f} %')+(f'   last mesh step {m:+.1f} %' if m is not None else ''))
    print('\nThe meshes: torque and thrust on each, and the step to it from the one before')
    for b, L in best.items():
        lv = [l for l in levels if l in L]; print(f'  {b:18}'+'   '.join(f"{l} {L[l]['cells']/1e6:.2f}M {L[l]['torque']:.5g} {L[l]['thrust']:.5g}"+(f" ({pc(L[l]['torque'], L[p]['torque']):+.1f} %, {pc(L[l]['thrust'], L[p]['thrust']):+.1f} %)" if p else '') for p, l in zip([None, *lv], lv)))
    print('\nThe three finest meshes: spread, and the estimated error of the finest')
    for b, L in best.items():
        lv = [l for l in levels if l in L][-3:]
        if len(lv) < 3: print(f'  {b:18}fewer than three meshes: no estimate'); continue
        for q in ('torque', 'thrust'):
            v = [L[l][q] for l in lv]; p, e = finest_error(v, [L[l]['cells']**(-1/3) for l in lv]); print(f'  {b:18}{q:8}spread {100*(max(v)-min(v))/v[-1]:5.1f} %   error of the finest about {e:4.1f} %   '+(f'order {p:.1f}' if p else 'no clean order: the spread is taken'))
    print('\nPressure round the sections against the MEASURED holes (rms difference of the coefficient; behind 2 % of the chord, and all holes)')
    for b, L in best.items():
        for l in [l for l in levels if l in L]:
            t = []
            for x in ('0.30', '0.47', '0.63', '0.80', '0.95') if b.startswith('phase6') else ():
                P = pressures(L[l], L[l]['U'], x); d = np.array([o-m for _, _, m, o in P]); back = np.array([z > .02 for _, z, _, _ in P])
                if P: t.append(f'{x}: {np.sqrt((d[back]**2).mean()):.2f} {np.sqrt((d**2).mean()):.2f}')
            if t: print(f'  {b:12}{l:8}'+'   '.join(t))
    verdict(best); old_runs(M); hf = HERE/'headline.json'
    if '--write' in sys.argv: json.dump(H, open(hf, 'w'), indent=1)
    elif hf.exists():
        old = json.load(open(hf)); drift = [n for n in old if n not in H or abs(H[n]['torque']/old[n]['torque']-1) > 1e-3 or abs(H[n]['thrust']/old[n]['thrust']-1) > 1e-3]; bad += len(drift); print('\nheadline.json:', 'as stored' if not drift else f'DRIFTED {drift}')
    if other:
        print('\nThe repeat beside the stored runs')
        for n in H:
            if (other/f'{n}.json').exists(): J = json.load(open(other/f'{n}.json')); d = [pc(J[q], H[n][q]) for q in ('torque', 'thrust')]; far = max(map(abs, d)) > 3; bad += far; print(f'  {n:26} torque {d[0]:+.2f} %, thrust {d[1]:+.2f} %', '<-- more than 3 %' if far else '')
    sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
