#!/usr/bin/env python3
"""The moment at the yaw bearing (OpenFAST's YawBrMzp) in the very winds of run/yaw.mjs, drawn machine.
usage: yaw_openfast.py DECK OPENFAST LIBDISCON OUT JOBS CASE ...     CASE as in run/yaw.mjs: etm-24--8-31, storm-50-8-5      -> OUT/yaw.json
The nacelle stands turned by the yaw error the other way round, which is the same to the rotor. Waves come along the wind; first 60 s dropped, 600 s kept, but the start differs from the core's."""
import sys, json, subprocess, pathlib; from concurrent.futures import ThreadPoolExecutor; import damper as D
deck, of, dll, out, jobs = sys.argv[1:6]; D.DECK, D.OF, D.DLL, D.OUT, D.SHORT = deck, str(pathlib.Path(of).resolve()), pathlib.Path(dll).resolve(), pathlib.Path(out).resolve(), 0; D.OUT.mkdir(parents=True, exist_ok=True)
D.MACHINE = json.loads(subprocess.check_output(['node', str(D.HERE/'pair.mjs'), 'give', 'turb-12-stiff', '10', str(D.OUT/'scrap')]))['machine']; todo = {}
for c in sys.argv[6:]:
    kind, rest = c.split('-', 1); U, rest = rest.split('-', 1); err, seed = rest.rsplit('-', 1); U = float(U); storm = kind == 'storm'; n = ('storm' if storm else 'etm' if kind == 'etm' else 'ntm')+c.replace('-', '_'); TI = .11 if storm else .28*(.072*8*(U/2-4)+10)/U if kind == 'etm' else D.IEC(U)
    D.CASES[n] = (U, TI, .11 if storm else .14, 9. if storm else D.Hs(U), 13. if storm else D.Tp(U), 660); D.WAVES[n] = 0; D.YAWED[n] = -float(err); w = D.OUT/f'wind-{n}-{seed}'; (w/'box.json').parent.mkdir(parents=True, exist_ok=True); g = json.loads(subprocess.check_output(['node', str(D.HERE.parent/'validation/export_wind.mjs'), str(w), seed, str(U), str(TI), '2048'])); (w/'box.json').write_text(json.dumps(g)); todo[c] = (n, int(seed), 'locked')
R = {}
with ThreadPoolExecutor(int(jobs)) as ex:
    for c, (_, r) in zip(todo, ex.map(D.one, todo.values())): R[c] = r if 'failed' in r else dict(r['yaw_bearing_MNm'], rpm=r['rpm'], seconds=r['seconds']); print(c, R[c], flush=True); (D.OUT/'yaw.json').write_text(json.dumps(R, indent=1)+'\n')
