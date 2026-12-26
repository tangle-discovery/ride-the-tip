#!/usr/bin/env python3
"""Does the rotor drum hold its shape against its own magnets? CalculiX shell drum (rim + end disc, published sizes) loaded with
radial patterns cos(n a); its stiffness per pattern against the negative magnetic stiffness found in machine.py."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np; from common import *; from common import ccx
RM, T, L, TD, RI, E = 5.201, .1273, 2.1695, .0818, 1.5, 205e9; K0 = 100 / 5.0738
def drum(n, nth=48, nz=6, nr=8):
    X = []; id_ = {}; prof = [(RI + (RM - RI) * i / 2 / nr, 0.) for i in range(2 * nr + 1)] + [(RM, L * i / 2 / nz) for i in range(1, 2 * nz + 1)]
    for i, (r, z) in enumerate(prof):
        for j in range(2 * nth):
            if i % 2 and j % 2: continue
            id_[i, j] = len(X) + 1; a = np.pi * j / nth; X.append((r * np.cos(a), r * np.sin(a), z))
    q = lambda a, b: id_[a, b % (2 * nth)]; m = len(prof); o = ['*NODE, NSET=ALL'] + [f'{i+1}, {p[0]:.8f}, {p[1]:.8f}, {p[2]:.6f}' for i, p in enumerate(X)]; e = 0
    for nm, a, b in (('DISC', 0, 2 * nr), ('RIM', 2 * nr, m - 1)):
        o.append(f'*ELEMENT, TYPE=S8R, ELSET={nm}')
        for i in range(a, b, 2):
            for j in range(0, 2 * nth, 2): e += 1; o.append(f'{e}, ' + ', '.join(map(str, [q(i, j), q(i, j+2), q(i+2, j+2), q(i+2, j), q(i, j+1), q(i+1, j+2), q(i+2, j+1), q(i+1, j)])))
    o += ['*MATERIAL, NAME=ST', '*ELASTIC', f'{E}, .3', '*SHELL SECTION, ELSET=RIM, MATERIAL=ST', f'{T}', '*SHELL SECTION, ELSET=DISC, MATERIAL=ST', f'{TD}', '*NSET, NSET=HUB', ccx.lines([q(0, j) for j in range(2 * nth)]), '*BOUNDARY', 'HUB, 1, 6', '*STEP', '*STATIC', '*CLOAD']
    F = {}                                                               # consistent nodal forces of 1 kPa cos(n a): -1/12 at corners, 1/3 at midsides
    for i in range(2 * nr, m - 1, 2):
        for j in range(0, 2 * nth, 2):
            A = L / nz * 2 * np.pi * RM / nth
            for (a, b), w in zip([(i, j), (i, j+2), (i+2, j+2), (i+2, j), (i, j+1), (i+1, j+2), (i+2, j+1), (i+1, j)], [-1/12] * 4 + [1/3] * 4): F[a, b % (2*nth)] = F.get((a, b % (2*nth)), 0) + w * A * 1e3
    for (i, j), f in F.items(): a = np.pi * j / nth; p = f * np.cos(n * a); o += [f'{q(i, j)}, 1, {p*np.cos(a):.8g}', f'{q(i, j)}, 2, {p*np.sin(a):.8g}']
    U = ccx.frd_fields(ccx.run(f'drum_{n}_{nth}', '\n'.join(o + ['*NODE FILE, OUTPUT=2D', 'U', '*END STEP']) + '\n'))[0]
    wk = nm = 0
    for (i, j), f in F.items(): a = np.pi * j / nth; u = U[id_[i, j]]; ur = u[0] * np.cos(a) + u[1] * np.sin(a); wk += f * np.cos(n * a) * ur; nm += f / 1e3 * ur**2
    end = max(abs(U[id_[m - 1, j]][0] * np.cos(np.pi*j/nth) + U[id_[m - 1, j]][1] * np.sin(np.pi*j/nth)) for j in range(2 * nth))
    return wk / nm, end / 1e3                                            # work-averaged stiffness [N/m3], free-end movement per Pa
if __name__ == '__main__':
    R = Results('generator', 'pull.py'); d = json.loads((AN / 'generator/results_machine.json').read_text())['data']; km, p0 = d['kA'], d['pull'][0]; ge = .0101 + .0584
    hand = 2 * p0 * K0 / np.tanh(K0 * ge); print('magnetic negative stiffness: FE %.3g, travelling-wave formula %.3g N/m3' % (km, hand)); out = {}
    for n in range(5): k, u = drum(n); out[n] = dict(k=k, ratio=km / k, gain=1 / (1 - km / k) if k > km else None, end_mm=u * p0 * 1e3); print(n, out[n])
    k2, _ = drum(2, 72, 10, 12); print('finer n=2', k2, out[2]['k']); w = max(out, key=lambda n: out[n]['ratio'])
    ring = (4 - 1)**2 * E / (1 - .09) * T**3 / 12 / RM**4; print('a bare ring with no end disc, n=2', ring)
    R.computed('pull_gradient', 'Growth of magnetic pull with gap closure', km, 'N/m3', f'travelling-wave formula 2 p k coth(k h) gives {hand:.3g}; the one-dimensional B^2/(mu0 g) gives {d["k_hand"]:.3g}, 28 % low because leakage between neighbouring poles changes too')
    R.computed('drum_ratio', 'Magnetic over structural stiffness of the rotor drum, worst pattern', out[w]['ratio'], '-', f'pattern n = {w}; 1 means the drum snaps onto the stator; finer mesh changes the n=2 stiffness by {100*(k2/out[2]["k"]-1):+.1f} %; stator, bearings and shaft held rigid')
    R.computed('drum_open_ring', 'Same ratio for the rim without its end disc, oval pattern, hand formula', km / ring, '-', 'above 1: the magnetised rim cannot stand round the stator without the disc or a brace')
    R.data.update(patterns=out, hand_gradient=hand, k_open_ring=ring); R.save()
