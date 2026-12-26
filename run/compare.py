#!/usr/bin/env python3
"""One case, two codes: python run/compare.py OUT/CASE ...     (OUT is what run/openfast.py wrote)     -> run/two_codes.json, printed worst first"""
import sys, json, subprocess, pathlib; import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent/'validation')); from read_outb import read
f = HERE/'two_codes.json'; ALL = {}; LOST = []
for run in map(pathlib.Path, sys.argv[1:]):
    name = run.name; o_ = next(run.glob('*/*Monopile.outb'), None)
    if not o_ or 'terminated normally' not in (run/'log.txt').read_text(errors='replace'): LOST.append(name); print(name, 'DID NOT FINISH'); continue
    x = read(o_); T = float(x['Time'][-1]); r = json.loads(subprocess.check_output(['node', str(HERE/'pair.mjs'), 'core', name, str(T), str(run/'wind')])); o = np.array(r['rows']); t = o[:, 0]; c = lambda k, s=1.: np.interp(t, x['Time'], x[k])*s; H = 144.386-15
    bend = 'bend' in name; th = np.radians(x['BldPitch1']); cp, sp = np.cos(th), np.sin(th)
    if bend:       # BeamDyn speaks in axes that turn with the pitch: turned back into the rotor's
        for b in (1, 2, 3): x[f'RootMyc{b}'] = (x[f'B{b}RootMyr']*cp-x[f'B{b}RootMxr']*sp)/1e3; x[f'RootMxc{b}'] = (x[f'B{b}RootMxr']*cp+x[f'B{b}RootMyr']*sp)/1e3
        x['OoPDefl1'] = x['B1TipTDxr']*cp-x['B1TipTDyr']*sp; w = np.stack([x[f'B1TipRD{a}r'] for a in 'xyz'], 1); a = np.linalg.norm(w, axis=1)+1e-12; v = w/a[:, None]; al = 4*np.arctan(a/4); t0 = np.radians(-1.24239); e0 = np.array([np.sin(t0), np.cos(t0), 0])   # turn of the tip's chord line (Wiener-Milenkovic angles)
        q = e0*np.cos(al)[:, None]+np.cross(v, e0)*np.sin(al)[:, None]+v*(v@e0)[:, None]*(1-np.cos(al))[:, None]; x['twist'] = -np.degrees(np.arctan2(q[:, 0], q[:, 1])-t0)
    else: x['twist'] = np.zeros(len(x['Time']))
    of = np.array([t, c('Wind1VelX'), c('GenPwr', 1e-3), c('RotSpeed'), c('BldPitch1'), *[c(f'RootMyc{i}', 1e-3) for i in (1, 2, 3)], *[c(f'RootMxc{i}', 1e-3) for i in (1, 2, 3)], c('OoPDefl1'), c('TwrBsMyt', 1e-3), c('TwrBsMxt', 1e-3), c('YawBrTDxt')+c('PtfmSurge')+H*np.sin(np.radians(c('PtfmPitch'))), c('YawBrTDyt')+c('PtfmSway')-H*np.sin(np.radians(c('PtfmRoll'))), c('-ReactMYss', 1e-6), c('-ReactMXss', 1e-6), c('Wave1Elev'), c('twist')]).T
    kind = name.split('-')[0]; long = kind[:4] == 'turb' or kind == 'storm'; drop = float(__import__("os").environ.get("DROP", 75)) if long else 115.; m = t > drop
    for i in (16, 17):
        if kind == 'storm':                                  # nothing pushes sideways there, so no mean to go by: foot and sea bed must swing the same way in both codes
            if (np.corrcoef(of[m, i], of[m, i-4])[0, 1]*np.corrcoef(o[m, i], o[m, i-4])[0, 1]) < 0: of[:, i] *= -1
        elif o[(t > 40) & (t < 115), i].mean()*of[(t > 40) & (t < 115), i].mean() < 0: of[:, i] *= -1       # SubDyn's axes: thrust and torque bend the pile the same way in both, so the means carry the sign
    res = []
    for i, n in enumerate(r['names']):
        if not i: continue
        if (n == 'tip twist deg' and not bend) or (kind == 'storm' and n in ('power MW', 'pitch deg')): continue
        u, v = o[m, i], of[m, i]; sd = v.std() or 1; pk = max(abs(v).max(), 1e-9); q = dict(name=n, core=dict(mean=u.mean(), sd=u.std(), max=u.max(), min=u.min()), openfast=dict(mean=v.mean(), sd=v.std(), max=v.max(), min=v.min()), together=float(np.corrcoef(u, v)[0, 1]), spread_pct=100*(u.std()/sd-1), peak_pct=100*(abs(u).max()/pk-1), mean_off_pct_of_peak=100*(u.mean()-v.mean())/pk, worst_gap=float(abs(u-v).max())); res.append(q)
    k = np.where(m)[0][:2401:4]; ALL[name] = dict(mark=json.loads((run/'case.json').read_text())['mark'], stop_pitch=json.loads((run/'case.json').read_text()).get('stop_pitch'), seconds=T, dropped=drop, machine='drawn', blades='bend and twist, in both codes' if bend else 'cannot twist, in both codes', wind=float(np.corrcoef(o[m, 1], of[m, 1])[0, 1]) if long else None, water=float(np.corrcoef(o[m, 18], of[m, 18])[0, 1]), channels=res, series=dict(t=t[k].round(2).tolist(), names=r['names'][1:], core=o[k, 1:].round(3).tolist(), openfast=of[k, 1:].round(3).tolist()))
    print(name, 'wind together', ALL[name]['wind'], 'water together', ALL[name]['water'])
    for q in sorted(res, key=lambda q: -max(abs(q['spread_pct']), abs(q['peak_pct']))): a, b = q['core'], q['openfast']; print(f"{q['name']:24s} mean {a['mean']:8.2f} {b['mean']:8.2f}  spread {a['sd']:7.2f} {b['sd']:7.2f} {q['spread_pct']:+6.1f} %  highest {a['max']:8.2f} {b['max']:8.2f}  lowest {a['min']:8.2f} {b['min']:8.2f}  peak {q['peak_pct']:+6.1f} %  together {q['together']:.3f}")
f.write_text(json.dumps(ALL, default=float, separators=(',', ':'))+'\n')
L = ['# The same machine in two codes', '', 'Written by `python run/compare.py`. This core against OpenFAST 4.2.1 with ROSCO, both with the weights and stiffness of the machine in the pictures, same wind file, same water at the pile.',
     'Two codes that agree have solved the same equations alike. That is no proof that the equations are right: the test of that is `validation/measured/`.', '']
WHAT = dict(turb='Turbulent wind of 12 m/s and waves', turb8='Turbulent wind of 8 m/s and waves', turb18='Turbulent wind of 18 m/s and waves', gust='The operating gust of the standard on an even wind of 11 m/s, with waves', storm='Storm of 50 m/s and the waves of fifty years, parked, blades out of the wind', stop='Grid lost at 120 s in an even wind of 13 m/s, with waves')
SAY = lambda p: '; '.join(f"{v:g} degrees a second from {s:g} s" for s, v in p) if isinstance(p, list) else f"below {p['switch_deg']:g} degrees: {SAY(p['below'])}. Above: {SAY(p['above'])}"
G = {}
for n, c in ALL.items(): k = n.split('-'); G.setdefault((k[0], *k[2:]), []).append(c)
for k, cs in G.items():
    w = 'wake that takes time to answer' if k[-1] == 'wake' or (k[1] == 'stiff' and k[-1] != 'nowake') else 'wake that answers at once'; L += [f"## {WHAT[k[0]]}. {'Blades that bend and twist (BeamDyn)' if k[1] == 'bend' else 'Blades that cannot twist (ElastoDyn)'}, OpenFAST with a {w}{', waves 45 degrees off the wind' if k[-1] == 'slant' else ''}", '', (f"Blades turn out in both codes: {SAY(cs[0]['stop_pitch'])}. " if cs[0].get('stop_pitch') else '')+f"{len(cs)} seed{'s' if len(cs) > 1 else ''}, {cs[0]['seconds']-cs[0]['dropped']:.0f} s each after the start. "+(f"Hub wind together {min(c['wind'] for c in cs):.4f}, " if cs[0]['wind'] else '')+f"water together {min(c['water'] for c in cs):.4f} (1 is the same). Mean over the seeds; peaks with the range of the miss.", '', '| worst first | highest, core / OpenFAST | miss | lowest | mean | spread | follow each other |', '|---|---|---|---|---|---|---|']; R = []
    for j, q0 in enumerate(cs[0]['channels']):
        if q0['name'] in ('hub wind m/s', 'water m'): continue
        Q = [c['channels'][j] for c in cs]; f_ = lambda s, z: np.mean([q[s][z] for q in Q]); pk = [q['peak_pct'] for q in Q]; sp_ = 100*(f_('core', 'sd')/max(f_('openfast', 'sd'), 1e-9)-1); R.append((max(abs(np.mean(pk)), abs(sp_)), f"| {q0['name']} | {f_('core', 'max'):.2f} / {f_('openfast', 'max'):.2f} | {np.mean(pk):+.0f} %"+(f" ({min(pk):+.0f} to {max(pk):+.0f})" if len(pk) > 1 else '')+f" | {f_('core', 'min'):.2f} / {f_('openfast', 'min'):.2f} | {f_('core', 'mean'):.2f} / {f_('openfast', 'mean'):.2f} | {sp_:+.0f} % | {np.mean([q['together'] for q in Q]):.2f} |"))
    L += [r for _, r in sorted(R, reverse=True)]+['']
if LOST: L += ['OpenFAST did not finish these, so they are not compared: '+', '.join(LOST)+'.', '']
(HERE/'two_codes.md').write_text('\n'.join(L))
