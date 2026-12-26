"""Load series, rainflow counting and Miner damage.
Input format (written by common/make_loads.mjs, or put in validation/loads/ by anybody else):
  index.json : {"from": "...", "columns": [...], "runs": [{"file": "x.csv", "dlc": "DLC1.2", "U": 12, "seconds": 600}, ...]}
  x.csv      : header row with the column names, SI units, equal time steps
Only DLC1.2 runs count for fatigue; they are weighted by the wind-speed distribution. All others are for extremes."""
import json, os, re; from types import SimpleNamespace; from pathlib import Path; import numpy as np
from . import ROOT, WORK, AN
YEARS, VAVE = 25, 10.0                                                   # design life; IEC class I mean wind at hub height, k = 2
class Loads:
    def __init__(s, d=None):
        for q in [d, os.environ.get('LOADS_DIR'), ROOT / 'validation/loads', AN / 'loads']:
            if q and (Path(q) / 'index.json').exists(): s.dir = Path(q); break
        else: raise SystemExit('no load series: run  node analysis/common/make_loads.mjs analysis/loads')
        s.index = json.loads((s.dir / 'index.json').read_text()); s.src = s.index['from']; s.runs = []
        for r in s.index['runs']:
            f = s.dir / r['file']; c = np.genfromtxt(f, delimiter=',', names=True); s.runs.append(dict(r, **{'d': {n: np.nan_to_num(c[n]) for n in c.dtype.names}}))
        fat = [r for r in s.runs if r['dlc'] == 'DLC1.2']; us = sorted({r['U'] for r in fat}); e = [3.] + [(a + b) / 2 for a, b in zip(us, us[1:])] + [25.]
        cdf = lambda u: 1 - np.exp(-np.pi / 4 * (u / VAVE)**2)
        for r in fat: i = us.index(r['U']); r['hours'] = (cdf(e[i+1]) - cdf(e[i])) * 8766 * YEARS / sum(q['U'] == r['U'] for q in fat); r['reps'] = r['hours'] * 3600 / r['seconds']
        s.fatigue = fat
    def each(s):
        """the same series one seed at a time, each standing for the whole 25 years: how much the answer moves shows how far to trust it"""
        k = lambda r: re.search(r'_s(\d+)', r['file'])[1]; seeds = sorted({k(r) for r in s.fatigue}); return [SimpleNamespace(fatigue=[dict(r, hours=r['hours'] * len(seeds), reps=r['reps'] * len(seeds)) for r in s.fatigue if k(r) == q]) for q in seeds]
    def extreme(s, fn): return max(((float(np.max(np.abs(fn(r['d'])))), r['file']) for r in s.runs), key=lambda q: q[0])

def spread(v, f='.3g'):
    """note on seed scatter"""
    return f'One wind seed at a time: {min(v):{f}} to {max(v):{f}}. ' if len(v) > 1 else 'One wind seed only. '
def turning(x):
    x = np.asarray(x, float); x = x[np.r_[True, np.diff(x) != 0]]
    if len(x) < 3: return x
    d = np.diff(x); return x[np.r_[True, d[1:] * d[:-1] < 0, True]]
def rainflow(x):
    """ASTM E1049-85 rainflow: arrays (range, mean, count 0.5 or 1)."""
    out = []; st = []
    for p in turning(x):
        st.append(p)
        while len(st) >= 3:
            X, Y = abs(st[-1] - st[-2]), abs(st[-2] - st[-3])
            if X < Y: break
            if len(st) == 3: out.append((Y, .5 * (st[0] + st[1]), .5)); st.pop(0)
            else: out.append((Y, .5 * (st[-2] + st[-3]), 1.)); del st[-3:-1]
    out += [(abs(b - a), .5 * (a + b), .5) for a, b in zip(st, st[1:])]
    return np.array(out).reshape(-1, 3).T
def del_eq(r, n, m, N): return (np.sum(n * r**m) / N)**(1 / m)
def sn_damage(r, n, sc, m1=3., m2=5., Nc=5e6, cutoff=False):
    """Two-slope S-N curve through sc at Nc."""
    r = np.maximum(r, 1e-9); N = np.where(r >= sc, Nc * (sc / r)**m1, Nc * (sc / r)**m2); return float(np.sum(n / N))
if __name__ == '__main__':
    # ASTM E1049-85 section 5.4.4, Fig. 6: history -2 1 -3 5 -1 3 -4 4 -2 -> ranges 3:0.5 4:1.5 6:0.5 8:1 9:0.5
    r, m, n = rainflow([-2, 1, -3, 5, -1, 3, -4, 4, -2]); got = {k: float(n[r == k].sum()) for k in sorted(set(r))}
    want = {3.: .5, 4.: 1.5, 6.: .5, 8.: 1., 9.: .5}; print('rainflow', got); assert got == want
    t = np.arange(0, 1000, .01); r, m, n = rainflow(10 * np.sin(2 * np.pi * t)); D = sn_damage(r, n, 20., 3., 5., 1000.); print('1000 sine cycles at the 1000-cycle strength: damage', D); assert abs(D - 1) < 2e-2
    print('damage-equivalent of a sine', del_eq(r, n, 4, 1000)); print('known answers reproduced')
