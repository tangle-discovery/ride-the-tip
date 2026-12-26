#!/usr/bin/env python3
"""At what tower base moment does the wall buckle in an operating gust, with no safety factors? The physics core gives thrust, sway and base moment
through the gust; statics with the inertia of machine and tower gives the moment at every height; EN 1993-1-6 class B gives the strength of each can."""
import shutil, subprocess, tempfile; from strength import *
JS = '''import {createTurbine} from '%s/sim/turbine.js'; import fs from 'fs'
const ref = JSON.parse(fs.readFileSync('%s/data/reference.json')), out = []; ref.geom = {...ref.geom, towerWallLimit: null}      // do not stop at the limit we are here to find
for (const [U, A] of %s) { const t = createTurbine(ref, {U, TI: 0, shear: 0.14, Hs: 0, Tp: 7, seed: 1, mode: 'auto'}), r = []; for (let i = 0; i < 2000; i++) t.step(0.02)
  t.set({gust: {A, T: 10.5}}); for (let i = 0; i < 900; i++) { t.step(0.02); const s = t.state; r.push([s.time, s.thrust, s.towerTop[0], s.towerBaseFA, s.towerWallM]) } out.push({U, A, r}) }
fs.writeFileSync(process.argv[2], JSON.stringify(out))'''
zz = np.linspace(15, 144.386, 200); area = np.array([sec(q)[2] for q in zz]); mu = area * RHO * OUTFIT; phi = ((zz + 30) / 174.4)**1.6      # tower mass per metre; first sway shape, near enough for the tower's own inertia
def weight(z): m = zz >= z; return 9.81 * (RNA['m'] + np.trapezoid(mu[m], zz[m]))
def strength(shape):
    """per can: moment there at the characteristic resistance under its real weight, and the base moment that brings it, shape(z) = M(z)/M(base)"""
    out = []
    for z in TZ[:10]: D, t, A, I = sec(z + .01); rk = ec3(D, t, 13)[1]; M = (rk - weight(z) / A) * 2 * I / D; out.append((M / shape(z), z, M))
    return min(out)
if __name__ == '__main__':
    R = Results('support', 'gust_buckling.py'); f = Path(tempfile.mkdtemp()); (f / 'g.mjs').write_text(JS % (ROOT, ROOT, '[[11, 6.5], [11, 9], [11, 11]]')); subprocess.run(['node', str(f / 'g.mjs'), str(f / 'o.json')], check=True); out = []
    for c in json.loads((f / 'o.json').read_text()):
        t, T, u, M, Mw = np.array(c['r']).T; a = np.gradient(np.gradient(u, t), t); i = int(np.argmax(M)); m = lambda z: T[i] * (150 - z) - RNA['m'] * a[i] * (144.386 + RNA['c'][2] - z) - np.trapezoid(np.where(zz > z, mu * phi * a[i] * (zz - z), 0), zz); left = M[i] - m(15.)
        lim, z, Mz = strength(lambda q: (m(q) + left) / M[i]); out.append(dict(U=c['U'], A=c['A'], peak=M[i], thrust=T[i], acc=a[i], left=left, share106=(m(106.) + left) / M[i], limit=lim, z=z, M_can=Mz, ring=m(106.) + left, core_ring=Mw.max(), core_ring_then=Mw[i])); print({k: round(float(v) / (1e6 if abs(v) > 1e4 else 1), 3) for k, v in out[-1].items()})
    shutil.rmtree(f); still = strength(lambda q: (150 - q) / 135); print('steady push at the hub', still); o = out[0]; w = min(out, key=lambda q: q['limit'] / q['peak'])          # the gust that leaves the least margin names the weakest ring; in the mildest one the ring at 93 m comes first
    R.computed('buckling_moment', 'Tower base moment at which the wall buckles in an operating gust, no safety factors', o['limit'], 'N m', f"at z = {o['z']:.0f} m; {out[1]['limit']/1e6:.0f} and {out[2]['limit']/1e6:.0f} for gusts of 9 and 11 instead of 6.5 m/s, {still[0]/1e6:.0f} for a steady push at the hub. Strength is the code's lower bound for a class B shell, so a real wall probably holds more")
    R.computed('buckling_moment_can', 'Bending moment that buckles the weakest can', w['M_can'], 'N m', f"at z = {w['z']:.0f} m under the real weight above it; does not depend on the wind. The core's own moment at that ring in the three gusts: {', '.join(f'{q["core_ring"]/1e6:.0f}' for q in out)}; statics here: {', '.join(f'{q["ring"]/1e6:.0f}' for q in out)} MN m. Moments add up to the core's base moment within {max(abs(q['left']) for q in out)/1e6:.0f} MN m"); R.data.update(out=out, steady=still); R.save()
