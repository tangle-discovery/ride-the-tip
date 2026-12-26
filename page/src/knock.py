#!/usr/bin/env python3
"""The blow of a hammer on the blade, for page/src/knock.js.   usage: python page/src/knock.py   writes page/src/knock.json
The sum is frontier/craft_tap.py (row the-dull-spot): a 100 g hammer at 1 m/s on the published skins, glued, and over a hand's width (100 mm) of missing glue. That script keeps how long the hammer rests;
here the same steps also keep the force from moment to moment, which is what the page plays. The rest times must come out as in frontier/craft_tap.json, or nothing is written.
Limit: this is the blow only, not the blade answering. The same steps say the spot under the hammer does move differently over missing glue, under the 86 to 97 mm beam too (up to half, at equal loudness) and more so under
the thinner beam far out; whether an ear would catch that is not settled here, and thin-plate bending is a poor guide for a beam as thick as the gap is wide. So the page says 'the blow is the same', and only offers it where the beam is that thick."""
import sys, json; from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / 'frontier'), str(R / 'analysis/blade'), str(R / 'analysis')]
import numpy as np, craft_tap as ct
from section import _load, gv
RATE = 48000
def knock(h, Ex, Ey, rho, w=0., E3=10e9, dt=2.5e-7, T=5e-3):
    kh = 4 / 3 * E3 / .91 * np.sqrt(ct.RN); n = int(T / dt); x = p = 0.; v = ct.V0; F = np.zeros(n); z = 8 * np.sqrt(np.sqrt(Ex * Ey) * h**3 / 12 / .91 * rho * h)
    if w: om, mm = ct.modes(h, Ex, Ey, rho, w); q, u = np.zeros(len(om)), np.zeros(len(om)); o2, c = om**2 * dt, 1 - .02 * om * dt
    for i in range(n):
        d = x - p; f = kh * d**1.5 if d > 0 else 0.; F[i] = f; v -= f / ct.M * dt; x += v * dt
        if w: u = u * c - o2 * q + f / mm * dt; q += u * dt; p = q.sum()
        else: p += f / z * dt
        if v < 0 and x < -1.5e-3: break
    on = (F > .02 * F.max()).nonzero()[0]; m = int(2e-3 * RATE); return (on.max() - on.min()) * dt * 1e3, np.array([F[int(i / RATE / dt):int((i + 1) / RATE / dt)].mean() for i in range(m)])
if __name__ == '__main__':
    g = _load(); mat = {m['name']: m for m in __import__('common').ontology()['materials']}; L = {l['name']: l for l in g['layers']}; th = lambda n, e: gv(L[n]['thickness'], e) if n in L else 0.; E = lambda m, i: m['E'][i] if isinstance(m['E'], list) else m['E']
    was = {(p['eta'], p['place']): p for p in json.loads((R / 'frontier/craft_tap.json').read_text())['places']}; out = dict(rate=RATE, eta=[], skin=[], beam=[])
    for e in (.3, .6):
        skin = th('Shell_skin', e) + th('Shell_skin_inner', e); G, C = mat['glass_triax'], mat['CarbonUD']; out['eta'].append(e)
        for key, nm, h, m in (('skin', 'front edge', skin + th('LE_reinforcement', e), G), ('beam', 'spar cap over the web', th('Spar_Cap_SS', e) + skin, C)):
            k = E(m, 0), E(m, 1), m['rho']; o = dict(mm=round(h * 1e3, 1)); old = was[e, nm]
            for tag, hh, w, ref in (('glued', 2 * h + .008, 0., 'sound'), ('missing', h, .1, 'unglued_100mm')):
                ms, y = knock(hh, *k, w); assert abs(ms - old[ref]['rest_ms']) < .01 * old[ref]['rest_ms'], (nm, e, tag, ms, old[ref]['rest_ms']); y = y / y.max(); y = y[:np.nonzero(y > .002)[0].max() + 2]; o[tag] = dict(ms=round(ms, 3), force=[round(float(v), 3) for v in y])
            a, b = (np.pad(np.array(o[t]['force']), (0, 200 - len(o[t]['force']))) for t in ('glued', 'missing')); print(e, nm, '%.1f mm: hammer rests %.3f and %.3f ms, %.2f times as long; the two blows differ by at most %.3f of their peak' % (h * 1e3, o['glued']['ms'], o['missing']['ms'], o['missing']['ms'] / o['glued']['ms'], abs(a - b).max()), flush=True); out[key].append(o)
    p = Path(__file__).with_name('knock.json'); p.write_text(json.dumps(out, separators=(',', ':'))); print(p.name, p.stat().st_size, 'bytes')
