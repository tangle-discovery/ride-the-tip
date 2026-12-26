"""Does a mount of the turning tool hold once the steel may yield beside the eye and the foot? The elastic sum (mount_hold.py) leaves lumps of a few cubic centimetres above the allowed stress. Same solid, mesh and loads as there, same sum with yielding as for the rotor lock: analysis/strength/stator_plastic.py, unchanged.
crew/checks/lock_hold.sh plastic     on the farm, never here: python crew/checks/mount_plastic.py [size=34]
WHAT COUNTS AS HOLDING, written before the first run and not to be changed after it: rules 1, 3 and 4 of stator_plastic.py, at 1.1 times the push of the cylinder with its load factors (the push follows from the weight of one blade by statics, so there is no uncertain sharing as with the four pins):
1 balance is found, and from 1.0 to 1.1 of the push the mount gives at most three times as much for a MN as in the first step;
3 plastic strain at most 2.5 % in all but the worst 10 cm3 of each steel and at most 5 % in any element;
4 the two meshes agree: strain of rule 3 within a quarter of the larger or 0.3 points, movement within a tenth.
Rule 2, the narrowing of the pin's bore, belongs to the lock alone. Both ends of the stroke. Nothing here has been built."""
import sys, json, pathlib; H = pathlib.Path(__file__).resolve(); R = H.parents[2]; size = float(next((a[5:] for a in sys.argv if a.startswith('size=')), 34)); STEPS = (.6, .8, .9, 1., 1.1)
f = R/'analysis/strength/stator_plastic.py'; sys.argv = [str(f), 'mount', str(size)]; src = f.read_text(); assert src.rstrip().endswith('\nmain()'); G = {'__name__': 'plastic', '__file__': str(f)}; exec(compile(src.rstrip()[:-len('main()')], str(f), 'exec'), G)
sys.path.insert(0, str(H.parent)); import mount_hold as M; M.LH.size = size; (R/'analysis/work').mkdir(exist_ok=True)
def model():
    np = G['np']; X, T, fix, L, m, P = M.model(); c = X[T[:, :4]].mean(1); z = np.zeros(len(T), int); z[c[:, 0] > m.D1/1e3+.001] = 1; return X, T, fix, dict(zip(('drawn in', 'drawn out'), L)), z, m
G['model'] = model; G['STEPS'] = STEPS; G['main'](); W = R/'analysis/work'; out = json.loads(next(p for p in (W/f'fe/plastic_mount_{size:.0f}.json', W/f'plastic_mount_{size:.0f}.json') if p.exists()).read_text())
for nm, r in out.items():
    ok = len(r) == len(STEPS) and r[-1]['balance']; q = dict(balance=ok)
    if ok: g = (r[4]['moves_mm']-r[3]['moves_mm'])/.1/(r[0]['moves_mm']/.6); st = [v for v in r[4].values() if isinstance(v, dict)]; q.update(softer=round(g, 2), strain_10cm3=max(v['pct_10cm3'] for v in st), strain_element=max(v['strain_pct'] for v in st), moves_mm=r[4]['moves_mm']); q['holds'] = g <= 3 and q['strain_10cm3'] <= 2.5 and q['strain_element'] <= 5
    else: q['holds'] = False
    print('RULE at 1.1 of the push,', nm, q, flush=True); out[nm] = dict(rule=q, steps=r)
J = H.with_name('mount_plastic.json'); d = json.loads(J.read_text()) if J.exists() else {}; d[f'{size:.0f}'] = out; J.write_text(json.dumps(d, indent=1)+'\n')
