#!/usr/bin/env python3
"""Which wall does every can of the tower need for 25 years, by the way its welds are made and by what is fixed to it; what the choices weigh and what they do to the tower's beat.
   python analysis/strength/tower_options.py      -> results_tower_options.json. The buckling floor (gusts, stop, storm) comes from tower_floor.json when it is there: [[lo, hi, mm], ...]"""
import subprocess; from standing_line import *
CANS = [(z, z1) for z, z1 in ((15., 28.), (28., 41.), (41., 54.), (54., 67.), (67., 80.), (80., 93.), (93., 106.), (106., 119.), (119., 132.), (132., 144.4))]
WAYS = {'ring welds as laid (class 90), nothing welded on or drilled': ('D air', 1.), 'ring welds ground flush (C1, class 112), nothing welded on or drilled': ('C1 air', 1.), 'as today: ladder lugs of 80 mm welded on (class 71)': ('D air', 90 / 71)}
def need(z, curve, more):
    """smallest wall at a height, mm"""
    D = wall(z)[0]; rg, H = spectrum(f'tower_{z:.0f}', bend_z(z), 4); W = lambda t: np.pi / 32 * (D**4 - (D - 2 * t)**4) / D; lo, hi = .010, .120
    for _ in range(22): t = (lo + hi) / 2; bad = max(damage(more * rg / W(t), n, curve, t, 3.) for n in H) > 1; lo, hi = (t, hi) if bad else (lo, t)
    return hi * 1e3
if __name__ == '__main__':
    fl = HERE / 'tower_floor.json'; fl = json.loads(fl.read_text()) if fl.exists() else []; out = {}; jobs = [dict(name='as drawn', walls=[])]
    for name, (c, more) in WAYS.items():
        t = [max(need(z, c, more) for z in (a + .6, b - .6)) for a, b in CANS]; w = [[a, b, max([int(np.ceil(v)), *[f[2] for f in fl if f[0] < b - .1 and f[1] > a + .1]])] for (a, b), v in zip(CANS, t)]; out[name] = dict(fatigue_needs_mm=[round(v, 1) for v in t], walls=w); jobs.append(dict(name=name, walls=w)); print(name, [round(v, 1) for v in t], flush=True)
    for heavier in (0, 57000):
        for l in subprocess.run(['node', str(HERE / 'tower_beat.mjs'), json.dumps([{**j, 'head': heavier} for j in jobs])], capture_output=True, text=True, check=True).stdout.splitlines(): r = json.loads(l); out.setdefault(r['name'], {})[f'head_{heavier // 1000}_t_heavier'] = r; print(heavier, r)
    json.dump(dict(cans=CANS, buckling_floor=fl, ways=out), open(HERE / 'results_tower_options.json', 'w'), indent=1)
