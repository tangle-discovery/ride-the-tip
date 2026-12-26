#!/usr/bin/env python3
"""A second way to the strength of the weakest tower ring (106 m): not the formula but the shell itself bent until it gives way. Large displacements, yielding steel, and a dent all round of the depth that fabrication class B allows
(the shape a circumferential weld leaves after Rotter and Teng). Half of the ring by symmetry; the weight above presses first, then the top is tilted step by step; the moment goes through a peak.
  python ring_buckle.py D t L N dent_factor n_around threads   -> one line; all of them: python ring_buckle.py  gathers them in results_ring_buckle.json"""
import sys; from pathlib import Path; HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parent), str(HERE.parent / 'support')]
import numpy as np
E, NU, FY = 2.0e11, .3, 345e6
def ec3(D, t, Q=25.):
    """EN 1993-1-6 annex D written out once more, apart from analysis/support: dent = sqrt(r t) / Q, alpha, plastic limit, reduction. From memory"""
    r = (D - t) / 2; dent = np.sqrt(r * t) / Q; al = .62 / (1 + 1.91 * (dent / t)**1.44); cr = .605 * E * t / r; la = np.sqrt(FY / cr); lp = np.sqrt(al / (1 - .6))
    return dent, al * cr if la >= lp else FY * (1 - .6 * (la - .2) / (lp - .2)) if la > .2 else FY
def moment(D, t, N, Q=25.): dent, s = ec3(D, t, Q); A = np.pi / 4 * (D**2 - (D - 2 * t)**2); W = np.pi / 32 * (D**4 - (D - 2 * t)**4) / D; return (s - N / A) * W
def fe(D, t, L, N, Q=25., n=60, threads=2, turn=.006):
    from common import ccx; r = (D - t) / 2; lam = np.pi * np.sqrt(r * t) / (3 * (1 - NU**2))**.25; dent = np.sqrt(r * t) / Q if Q else 0.; zc = L / 2; fine = lam / 5
    z = [0.]                                                             # element edges: fine where the dent is
    while z[-1] < L: d = abs(z[-1] - zc); z.append(z[-1] + (fine if d < 2.2 * lam else min(fine * (1 + (d - 2.2 * lam) / lam), .5)))
    z = np.array(z) * L / z[-1]; Z = np.empty(2 * len(z) - 1); Z[::2] = z; Z[1::2] = (z[1:] + z[:-1]) / 2; th = np.linspace(0, np.pi, 2 * n + 1); id_ = {}; X = []
    for i, zz in enumerate(Z):
        x = abs(zz - zc); w = dent * np.exp(-np.pi * x / lam) * (np.cos(np.pi * x / lam) + np.sin(np.pi * x / lam))
        for j, a in enumerate(th):
            if i % 2 and j % 2: continue
            id_[i, j] = len(X) + 1; X.append(((r - w) * np.cos(a), (r - w) * np.sin(a), zz))
    m, k = len(Z), len(th); o = ['*NODE, NSET=ALL'] + [f'{i+1}, {p[0]:.8f}, {p[1]:.8f}, {p[2]:.7f}' for i, p in enumerate(X)] + ['*ELEMENT, TYPE=S8R, ELSET=S']; e = 0
    for i in range(0, m - 1, 2):
        for j in range(0, k - 1, 2): e += 1; o.append(f'{e}, ' + ', '.join(str(id_[q]) for q in ((i, j), (i, j+2), (i+2, j+2), (i+2, j), (i, j+1), (i+1, j+2), (i+2, j+1), (i+1, j))))
    bot, top = [id_[0, j] for j in range(k)], [id_[m - 1, j] for j in range(k)]; sym = [id_[i, j] for i in range(m) for j in (0, k - 1) if (i, j) in id_]; A = 2 * np.pi * r * t; press = N * L / (E * A)
    o += ['*NSET, NSET=BOT', ccx.lines(bot), '*NSET, NSET=TOP', ccx.lines(top), '*NSET, NSET=SYM', ccx.lines(sym), '*MATERIAL, NAME=ST', '*ELASTIC', f'{E}, {NU}', '*PLASTIC', f'{FY}, 0.', f'{FY*1.05}, .05', '*SHELL SECTION, ELSET=S, MATERIAL=ST', f'{t}']
    fix = ['*BOUNDARY', 'BOT, 1, 3', 'TOP, 1, 2', 'SYM, 2, 2']; o += fix; steps = 24
    for s in range(steps + 1):
        a = turn * s / steps; o += ['*STEP, NLGEOM, INC=200', '*STATIC', f'{.5 if s else 1.}, 1., 1e-6, 1.', '*BOUNDARY'] + [f'{q}, 3, 3, {-press - a * X[q-1][0]:.9g}' for q in top] + ['*NODE FILE', 'RF', '*NODE PRINT, NSET=BOT', 'RF', '*END STEP']
    name = f'ring_{D*1000:.0f}_{t*1e4:.0f}_{Q:.0f}_{n}_{N/1e5:.0f}'
    import os; os.environ['OMP_NUM_THREADS'] = str(threads); b = ccx.run(name, '\n'.join(o) + '\n', timeout=3400); return b, X, bot, press
def read(b, X):
    """moment and axial force of the whole ring after every step from the .dat file"""
    from common.ccx import WORK; f = next((WORK).glob(f'**/{Path(b).name}*.dat'), None) or next(Path(b).parent.glob('*.dat')); M = []; F = []; m = f_ = None
    for l in f.read_text().split('\n'):
        if 'forces' in l:
            if m is not None: M.append(2 * m); F.append(2 * f_)
            m = f_ = 0.; continue
        w = l.split()
        if len(w) == 4 and m is not None: i = int(w[0]) - 1; R = float(w[3]); f_ += R; m += -R * X[i][0] if i < len(X) else 0
    if m is not None: M.append(2 * m); F.append(2 * f_)
    return np.array(M), np.array(F)
if __name__ == '__main__':
    th = [q for q in sys.argv[1:] if q.startswith('threads=')]; a = [q for q in sys.argv[1:] if not q.startswith('threads=')] + [th[0][8:]] * bool(th)
    if len(a) == 7:                                                      # one shell
        D, t, L, N, Q, n, th = map(float, a); f = moment(D, t, N, Q or 1e9); b, X, bot, p = fe(D, t, L, N, Q, int(n), int(th)); M, F = read(b, X); out = HERE.parent / 'work/fe'; out.mkdir(exist_ok=True, parents=True)
        np.savez(out / f'ring_{t*1e4:.0f}_{Q:.0f}_{n:.0f}.npz', M=M, F=F, D=D, t=t, L=L, N=N, Q=Q, n=n, formula=f); print('formula', f / 1e6, 'MNm', (abs(M) / 1e6).round(1), 'push MN', (F / 1e6).round(1), 'PEAK', abs(M).max() / 1e6)
    else:                                                                # gather what came back
        from common import Results; R = Results('strength', 'ring_buckle.py'); o = []
        for f in sorted((HERE.parent / 'work/fe').glob('ring_*.npz')): d = np.load(f); o.append({k: float(d[k]) for k in 'D t L N Q n formula'.split()} | dict(peak=float(abs(d['M']).max()), curve=[round(float(q) / 1e6, 2) for q in abs(d['M'])])); print({k: v for k, v in o[-1].items() if k != 'curve'})
        R.data.update(runs=o); R.save()
