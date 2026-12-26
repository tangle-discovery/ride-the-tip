"""Which main bearings, how far apart: life, load at the end of the bedplate, tonnes, overhang.   python bearing_table.py   -> results_bearing_table.json
Places from the owner of the bearings: the front bearing can go forward inside the shaft while the rotor stays (0.67 m, estimate); 2.6 m also needs the rear one 0.63 m further back, with nose flange and bedplate face. Basic life ISO 281 (constants from memory)."""
import sys, json; sys.path[:0] = [__import__('os').path.dirname(__file__), __import__('os').path.dirname(__file__) + '/..']
from base import *
B = script('bearings/bearings'); (mr, xr), (mg, xg), (ms, xs) = (turning()[k] for k in ('rotor', 'gen_rotor', 'shaft')); F0, R0 = (float(along(geo.centres(q))[0]) for q in ('bearing.carb_outer', 'bearing.srb_outer')); END = 6.88
L = json.loads((HERE.parent / 'bearings/results_larger_rollers.json').read_text())['data']['cases']; big = {k: next(v for q, v in L.items() if q.startswith(k)) for k in ('2.9 m, 260 x 650', '3.1 m, 300 x 700')}
SETS = {'drawn': (*[c * 1e6 for c in L['drawn']['published']['C']], np.radians(6.9), L['drawn']['total'], 'drawn, computed rating'), 'largest in a catalogue (SKF C 39/1700, 248/1800)': (24e6, 20.3e6, np.radians(6.9), 6.4, 'from search extracts; bore too small for our nose'), **{'to order, ' + k: (*[c * 1e6 for c in v['published']['C']], np.radians(10), v['total'], 'computed, no maker has confirmed it') for k, v in big.items()}}
PLACES = {'1.2 m, as drawn': (F0, R0), '1.87 m, front moved forward': (F0 - .67, R0), '1.97 m, also a thinner cover': (F0 - .67, R0 + .10), '2.6 m, also rear and bedplate moved back': (F0 - .67, F0 - .67 + 2.6)}
def go(light=0.):
    """light: kg taken from the hub"""
    o = {}; W = [(mr - light, xr), (mg, xg), (ms, xs), *standing().values()]; ct = np.cos(np.radians(6)); acc = {}
    for r in series().runs:
        d = r['d']; My, Mz = hub_moments(d)
        for p, (a, b) in PLACES.items():
            B.W.clear(); B.W.update(rotor=(mr - light, a - xr), gen_rotor=(mg, a - xg), lss=(ms, a - xs)); F1, F2, Fa, *_ = B.reactions(d['thrust_N'], My, Mz, b - a); q = acc.setdefault(p, dict(hi=[0, 0], M=0., D={k: [0., 0.] for k in SETS})); q['hi'] = [max(x, float(np.abs(y).max())) for x, y in zip(q['hi'], (F1, F2))]
            at = END + max(0., b - R0 - .10); Mw = sum(m * G * ct * (at - x) for m, x in W); q['M'] = max(q['M'], *[float(np.hypot(My * GF - Mw * w, Mz * GF).max()) for w in (1., GW)])
            if r['dlc'] != 'DLC1.2': continue
            n = d['omega_rad_s'] / 2 / np.pi * r['hours'] * 3600 / len(F1)
            for k, (C1, C2, al, *_x) in SETS.items():
                for j, P in enumerate((F1 / C1, B.Peq(dict(alpha=al), F2, Fa) / C2)): q['D'][k][j] += float((n * P**(10 / 3)).sum()) / 1e6
    for p, q in acc.items():
        a, b = PLACES[p]; o[p] = dict(spacing=b - a, overhang=a, largest_load=q['hi'], bedplate_moment=q['M'], life={k: [25 / x for x in v] for k, v in q['D'].items()}, pair={k: float(sum((1 / (25 / x))**1.5 for x in v)**(-1 / 1.5)) for k, v in q['D'].items()})      # pair: both must live, Weibull slope 1.5
    return o
if __name__ == '__main__':
    r = dict(head_as_drawn=go(), hub_17_t_lighter=go(17e3), sets={k: dict(C=v[:2], tonnes=v[3], note=v[4]) for k, v in SETS.items()}); (HERE / 'results_bearing_table.json').write_text(json.dumps(r, indent=1))
    for w in ('head_as_drawn', 'hub_17_t_lighter'):
        for p, q in r[w].items(): print(w, '|', p, '| loads', [round(x / 1e6) for x in q['largest_load']], '| bedplate %.0f' % (q['bedplate_moment'] / 1e6), '|', '; '.join(f'{k[:16]} {v[0]:.1f}/{v[1]:.1f}, pair {q["pair"][k]:.1f}' for k, v in q['life'].items()))
