#!/usr/bin/env python3
"""Second code for the contact pressure: CalculiX plane-strain roller pressed on the inner ring, against the Hertz line formula."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).parent))
import numpy as np; from common import *; from common import ccx; from bearings import CARB, hertz, EP
def model(q, n):
    """q = line load N/m (full); quarter symmetry about x=0. Flat raceway with the equivalent roller radius. n = elements across the half contact width"""
    b = CARB; R = 1 / (2 / b['D'] + 1 / (b['Dpw'] / 2 - b['D'] / 2)); p0 = np.sqrt(q * EP / np.pi / R); a = np.sqrt(4 * q * R / np.pi / EP); H = 12 * a
    xs = list(np.linspace(0, 1.5 * a, int(1.5 * n) + 1)); h = a / n
    while xs[-1] < H: h *= 1.2; xs.append(min(xs[-1] + h, H))
    ys = [0.]; h = a / n
    while ys[-1] < H: ys.append(min(ys[-1] + h, H)); h *= 1.15 if ys[-1] > .8 * a else 1
    X = []; E = []; nx, ny = len(xs), len(ys)
    for body in (0, 1):                                                  # 0 lower block, 1 upper body with parabolic face y = x^2/2R
        for y in ys:
            for x in xs: X.append((x, -y if body == 0 else x * x / 2 / R * (1 - y / H) + y))
        o = body * nx * ny
        for j in range(ny - 1):
            for i in range(nx - 1):
                q4 = [o + j * nx + i, o + j * nx + i + 1, o + (j + 1) * nx + i + 1, o + (j + 1) * nx + i]; E.append([v + 1 for v in (q4 if body else q4[::-1])])
    o = ['*NODE, NSET=ALL'] + [f'{i+1}, {x*1e3:.9f}, {y*1e3:.9f}, 0' for i, (x, y) in enumerate(X)]; ne = (nx - 1) * (ny - 1)
    o += ['*ELEMENT, TYPE=CPE4, ELSET=ALL'] + [f'{i+1}, ' + ', '.join(map(str, e)) for i, e in enumerate(E)]
    top = [nx * ny + (ny - 1) * nx + i + 1 for i in range(nx)]; bot = [(ny - 1) * nx + i + 1 for i in range(nx)]; sym = [i + 1 for i, (x, _) in enumerate(X) if x < 1e-12]
    lowsurf = [f'{i+1}, S{3}' for i in range(nx - 1)]; upsurf = [f'{ne+i+1}, S1' for i in range(nx - 1)]
    o += ['*NSET, NSET=BOT', ccx.lines(bot), '*NSET, NSET=TOP', ccx.lines(top), '*NSET, NSET=SYM', ccx.lines(sym), '*MATERIAL, NAME=ST', '*ELASTIC', '210000., .3', '*SOLID SECTION, ELSET=ALL, MATERIAL=ST', '1.',
          '*SURFACE, NAME=LOW, TYPE=ELEMENT'] + lowsurf + ['*SURFACE, NAME=UP, TYPE=ELEMENT'] + upsurf
    o += ['*SURFACE INTERACTION, NAME=C', '*SURFACE BEHAVIOR, PRESSURE-OVERCLOSURE=LINEAR', '1.E9', '*CONTACT PAIR, INTERACTION=C, TYPE=SURFACE TO SURFACE', 'UP, LOW']
    lead = top[0]; o += ['*EQUATION'] + sum([['2', f'{t}, 2, 1., {lead}, 2, -1.'] for t in top[1:]], [])
    o += ['*BOUNDARY', 'BOT, 1, 2', 'SYM, 1, 1', '*STEP, INC=200', '*STATIC', '.1, 1., 1e-6, .25', '*CLOAD', f'{lead}, 2, {-q/2/1e3:.6f}', '*EL PRINT, ELSET=ALL', 'S', '*NODE FILE', 'U', '*CONTACT FILE', 'CDIS, CSTR', '*END STEP']
    b_ = ccx.run(f'contact_{n}', '\n'.join(o) + '\n'); f = ccx.frd_fields(b_, 'CONTACT')[-1]
    return max(v[3] for v in f.values()) * 1e6, p0, a, ne * 2
if __name__ == '__main__':
    R = Results('bearings', 'contact_fe.py'); Q = json.loads((AN / 'bearings/results_bearings.json').read_text())['data']['Q'][0]; out = []
    for n in (10, 20): p, p0, a, ne = model(Q / CARB['L'], n); out.append((n, ne, p, p0)); print(f'{n} elements over half width {a*1e3:.2f} mm ({ne}): FE {p/1e9:.3f} GPa, Hertz {p0/1e9:.3f} GPa')
    R.computed('hertz_front_fe', 'Contact pressure, front bearing, CalculiX contact model', out[-1][2], 'Pa', f'Hertz {p0/1e9:.3f} GPa; coarser mesh {out[0][2]/1e9:.3f} GPa'); R.data['mesh'] = out; R.save()
