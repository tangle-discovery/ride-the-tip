#!/usr/bin/env python3
"""Trying to break the magnetic side of the drum result: two field codes, no load and rated load, and the hand formulas side by side."""
from power_factor import *
if __name__ == '__main__':
    Rz = Results('generator', 'pull_check.py'); d0 = json.loads((AN / 'generator/results_magnetics.json').read_text())['data']; ni, sg = d0['NI'], d0['sign']; out = {}
    m = Machine(); m.solve(); d, _ = m.dqangle(); B2 = Integrate(Norm(m.B())**2, m.mesh, definedon=m.mesh.Materials('gap')) / Integrate(1, m.mesh, definedon=m.mesh.Materials('gap'))
    for nm, (k, an) in dict(no_load=(0, 0), rated=(ni, d + sg * np.pi / 2), rated_15deg=(ni, d + sg * (np.pi / 2 + np.pi / 12))).items():
        p = []; 
        for dg in (-.001, .001): c = Machine(dg=dg); c.solve(k, an); p.append(float(c.pull()))
        out['ngsolve_' + nm] = dict(p=np.mean(p), k=(p[1] - p[0]) / .002); print(nm, out['ngsolve_' + nm], flush=True)
    p = [P1(.6, dg).solve(0, 0).pull() for dg in (-.001, .001)]; out['own_no_load'] = dict(p=np.mean(p), k=(p[1] - p[0]) / .002); print('own code', out['own_no_load'])
    ge = .0101 + .0584 / MUR; H = dict(mean_square=B2 / MU0 / ge, peak=1.2**2 / MU0 / .066, air_gap_only=B2 / MU0 / .0101); K0 = 100 / 5.0738; p0 = out['ngsolve_no_load']['p']; H['wave'] = 2 * p0 * K0 / np.tanh(K0 * (.0101 + .0584)); print('hand', H, 'effective gap', ge, 'rms B', np.sqrt(B2)); Rz.data.update(out=out, hand=H, ge=ge, Brms=float(np.sqrt(B2))); Rz.save()
