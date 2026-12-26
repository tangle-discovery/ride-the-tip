#!/usr/bin/env python3
"""What the tuned damper is worth in life of the tower's ring welds, summed over the year; and the wall that would do the same.
usage: damper_life.py [run/damper.json]
Running: 6, 10, 14, 18, 22 m/s, each with waves along the wind, 45 degrees off and square to it (cycles at points of the wall from run/damper.py). Factor 3 on the damage, as analysis/support/strength.py.
Weld: DNV curve D in air, slopes 3 and 5, thickness 25 mm (constants from memory). All wind comes from one side, which is the safe side. Idling is added below in words: its ranges are too small to count.
How often the waves come from where: two answers.
  us   the archetype site 'East Coast' that comes with the reference turbine (Documentation/ArchetypeOffshoreSites-DistributionParameters.xlsx, after Stewart et al. 2016): wind Weibull 9.77 m/s, 2.12; angle between wind and waves von Mises for each wind. The sea of the runs is this site's expected one in both answers
  5pc  Rayleigh wind with a mean of 10 m/s, as analysis/lifting; waves along 60 %, 45 degrees 35 %, square 5 % (assumed; that less than 5 % lie above 60 degrees in the middle of the North Sea was read second hand)"""
import sys, json, pathlib; import numpy as np
H = pathlib.Path(__file__).resolve().parent; J = json.loads((pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else H/'damper.json').read_text())['runs']; ROWS = np.array(json.loads((H/'machine_drawn.json').read_text())['support']['rows']); YEARS = 25; SEC = 3.156e7
BINS = {6: (3, 8), 10: (8, 12), 14: (12, 16), 18: (16, 20), 22: (20, 25)}; MISES = {6: (-.49838, .58403), 10: (-.33865, 1.18602), 14: (-.1814, 1.94313), 18: (-.084, 2.43926), 22: (.0948, 2.3006)}
def share(U, site):
    a, b = BINS[U]; F = (lambda v: 1-np.exp(-(v/9.76747)**2.11978)) if site == 'us' else (lambda v: 1-np.exp(-np.pi/4*(v/10)**2)); w = F(b)-F(a)
    if site != 'us': return dict(along=.6*w, slant=.35*w, cross=.05*w)
    t = np.arange(-180, 180, .5); m, k = MISES[U]; f = np.exp(k*np.cos(np.radians(t)-m)); f /= f.sum(); s = np.degrees(np.arcsin(abs(np.sin(np.radians(t))))); return dict(along=w*f[s < 22.5].sum(), slant=w*f[(s >= 22.5) & (s < 67.5)].sum(), cross=w*f[s >= 67.5].sum())
def section(z, thicker=1.):
    q = ROWS[ROWS[:, 0] <= z+.001][-1]; return q[4]/2.1e11/(q[1]/2)*thicker, q[2]*thicker
def damage(cycles, z, thicker=1.):
    W, t = section(z, thicker); c = np.array(cycles); s = np.maximum(c[:, 0]/W*max(t/25, 1)**.2, 1e-6); n = np.where(s > 52.63, 10**12.164/s**3, 10**15.606/s**5); return 3*SEC*(c[:, 1]/n).sum()
def year(where, z, var, site, point, thicker=1.): return sum(f*damage(J[f'y{U:02d}{d}-1-{var}']['cycles_a_second'][where][str(point)], z, thicker) for U in BINS for d, f in share(U, site).items())
out = {}
for where, z in (('foot', 15.), ('102 m', 102.)):
    for site in ('us', '5pc'):
        L = {v: {p: 1/year(where, z, v, site, p) for p in range(0, 180, 30)} for v in ('gone', 'drawn')}; g, d = (min(L[v].values()) for v in ('gone', 'drawn')); lo, hi = .5, 3.
        for _ in range(40): m = (lo+hi)/2; (lo, hi) = (lo, m) if max(year(where, z, 'gone', site, p, m) for p in range(0, 180, 30)) < 1/d else (m, hi)
        out[f'{where}, {site}'] = dict(life_years={v: {str(p): round(float(x), 1) for p, x in q.items()} for v, q in L.items()}, wall_factor_for_the_same_life=round(hi, 4), wall_mm=round(float(section(z)[1]), 1)); print(where, site, 'years at points round the wall, 0 = lee side, 90 = side'); [print('  ', v, ' '.join(f'{p}: {x:.1f}' for p, x in q.items())) for v, q in L.items()]; print(f'   the wall without the damper needs {100*(hi-1):.1f} % more for the same life')
T = ROWS[ROWS[:, 0] >= 15]; mass = np.trapezoid(T[:, 3], T[:, 0])/1e3; print(f'tower shell and what hangs on it in the rows: {mass:.0f} t')
for site in ('us', '5pc'): a, b = (out[f'{w}, {site}']['wall_factor_for_the_same_life']-1 for w in ('foot', '102 m')); print(site, f'wall instead of damper, straight line between the two heights: about {np.trapezoid(T[:, 3]*np.interp(T[:, 0], [15, 102], [a, b]), T[:, 0])/1e3:.0f} t'); out[f'tonnes of wall instead, {site}'] = round(float(np.trapezoid(T[:, 3]*np.interp(T[:, 0], [15, 102], [a, b]), T[:, 0])/1e3), 1)
(H/'damper_life.json').write_text(json.dumps(out, indent=1)+'\n')
