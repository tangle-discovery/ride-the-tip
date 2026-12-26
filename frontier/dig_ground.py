#!/usr/bin/env python3
"""Row dig-ground-stands-stiffer: our tower's sway in sand by the usual rule, and in sand 2.4, 5 and 20 times as stiff.   usage: python frontier/dig_ground.py [--loads-only]
Prediction: dig-runs.md. Foundation model and beam: analysis/support/model.py. Usual rule: sideways spring per metre of pile = 22 MN/m3 x depth, first stiffness for dense sand.
Weld life at the sea bed: the load series come from a pile clamped at the sea bed. The part of the bending near the sway is scaled by how much more or less a tower with the new beat answers there (damping 4 % of critical at work, assumed); then the same rainflow and weld curve as analysis/support/strength.py."""
import sys, json; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent / 'analysis/support'), str(H.parent / 'analysis')]
import numpy as np; import model as S; from common.beam import *
J = H / 'dig_ground.json'; out = json.loads(J.read_text()) if J.exists() else {}; usual = S.k_soil
if '--loads-only' not in sys.argv:
    rows = []
    for name, law, k in [('usual rule', 'api', 1.), ('usual rule x 2.4', 'api', 2.4), ('usual rule x 5', 'api', 5.), ('usual rule x 20', 'api', 20.), ('usual rule x 1000', 'api', 1000.), ('published ground', 'published', 1.), ('published ground x 20', 'published', 20.), ('clamped at the sea bed', None, 0.)]:
        S.k_soil = lambda z, g=S.G_SOIL, law='published', k=k: (usual(z, g, law)[0] * k, usual(z, g, law)[1]); r = {}
        for dz in (3., 1.5): z, K, M, fx = S.beam_model(base='fixed' if law is None else 'soil', dz=dz, law=law or 'published'); F, V = modes(K, M, fx, 2); r[dz] = F[0]; v = V[:, 0]
        v = v / v[-6]; bed = int(np.argmin(abs(z + 30))); rows.append(dict(ground=name, hertz=float(r[1.5]), coarse_mesh=float(r[3.]), sea_bed_moves_per_top=float(v[6 * bed]), sea_bed_tilt_mrad_per_m=float(v[6 * bed + 4] * 1e3)))
    b = rows[0]['hertz']
    for q in rows: q['over_usual_pct'] = 100 * (q['hertz'] / b - 1); q['share_of_all_there_is_pct'] = 100 * (q['hertz'] - b) / (rows[-1]['hertz'] - b); q['below_slowest_blade_beat_pct'] = 100 * (1 - q['hertz'] / .25); q['above_full_speed_turn_pct'] = 100 * (q['hertz'] / .126 - 1); print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in q.items()}, flush=True)
    out['rows'] = rows; J.write_text(json.dumps(out, indent=1))
import strength as Q; from common.loads import Loads, rainflow
L = Loads(); fc = .172; res = {}; D, t, *_ = S.sec(-30.01); Z = np.pi / 32 * (D**4 - (D - 2 * t)**4) / D
for zeta in (.04, .02, .08):
    res[f'damping {zeta:.0%}'] = o = {}
    for q in out['rows']:
        if zeta != .04 and q['ground'] not in ('usual rule', 'usual rule x 20', 'clamped at the sea bed'): continue
        d = 0.
        for r in L.fatigue:
            x = r['d']['mudline_Nm']; f = np.fft.rfftfreq(len(x), r['d']['t_s'][1] - r['d']['t_s'][0]); G = lambda n: 1 / np.abs(1 - (f / n)**2 + 2j * zeta * f / n); y = np.fft.irfft(np.fft.rfft(x) * np.where(f < .35, G(q['hertz']) / G(fc), (q['hertz'] / fc)**2), len(x)); rg, _, n = rainflow(y); d += Q.dnv_D(rg / Z, n, t, True) * r['reps']
        o[q['ground']] = 25 / d / 3; print(f'damping {zeta:.0%}', q['ground'], 'sea bed weld life, factor 3: %.1f years' % (25 / d / 3), flush=True)
out['weld'] = dict(years=res, loads=L.src); J.write_text(json.dumps(out, indent=1))
