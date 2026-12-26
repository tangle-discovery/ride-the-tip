#!/usr/bin/env python3
"""Tower walls for a head of 1,700 t. For every height and case the bending is taken back out of the shares of the stops at 1,308 and 1,550 t (evidence/stops_1308_1550.json, higher program), carried on in a straight line to the head asked for, and every can from 41 m up made thick enough for LIMIT: whole mm, no can thicker than the one below, no step over 10 %. The formula of ring_buckle.py, not the plain ratio of walls.
  python walls_1700.py [LIMIT] [HEAD_t] [mm mm ...]     with walls given (15 m to the top) it only judges them    -> results_walls_1700.json, laid out as results_studs_list.json. Not in it: blades that twist in OpenFAST, more than one wave seed in the gust. Computed, nothing was built."""
import sys, json; A = [float(a) for a in sys.argv[1:]]; sys.argv = sys.argv[:1]
from walls_list import *
LIMIT = A[0] if A else .92; HEAD = A[1] * 1e3 if len(A) > 1 else 1700e3; GIVEN = A[2:]; OLD = json.loads((HERE / 'results_studs_list.json').read_text()); W = OLD['walls']; t0 = np.array([q['mm'] for q in W]) / 1e3; EV = json.loads((HERE / 'evidence/stops_1308_1550.json').read_text())
def parts(M, t, i):
    z = tc.LO[i] + .1; D = float(np.interp(z, tc.R[:, 0], tc.R[:, 1])); add = STEEL_(t); up = (M + sum((tc.MU[j] + add[j] / (tc.HI[j] - tc.LO[j])) * (tc.HI[j] - max(tc.LO[j], z)) for j in range(tc.n) if tc.HI[j] > z)) * G * 1.1; c = 1.1 / rb.ec3(D, t[i], 25.)[1]; return c / WZ(D, t[i]), up / AREA(D, t[i]) * c
idx = [i for i in range(tc.n) if tc.LO[i] >= 15]; mom = {}
for i in idx:                                                            # design bending by case, N m
    a, b = parts(1308e3, t0, i); n = EV['heights'].index(round(tc.LO[i])); mom[i] = {k: (lambda m0, m1: m1 + (m1 - m0) * (HEAD - 1550e3) / 242e3)(*[(EV[h][k][n] - b) / a for h in ('1308', '1550')]) for k in EV['1308']}
def S(t, i): p = parts(HEAD, t, i); return max(p[0] * m + p[1] for m in mom[i].values())
own = lambda t, i: float(share(HEAD, t, i)[0]); t = t0.copy()
if GIVEN: t[idx] = np.array(GIVEN) / 1e3
for _ in range(0 if GIVEN else 3):
    for i in reversed(idx):
        while tc.LO[i] >= 41 and max(S(t, i), own(t, i)) > LIMIT: t[i] += .001
        t[i] = np.ceil(t[i] * 1e3 - 1e-6) / 1e3
        for j in range(i):
            if tc.LO[j] >= 15: t[j] = max(t[j], t[i])
    k = np.array(tc.LO) >= 15; t = np.where(k, np.maximum(t, even(np.where(k, t, t0))), t0)         # pile and transition piece stay as they are
if __name__ == '__main__':
    add = (STEEL_(t) - STEEL_(t0)).sum() / 1e3; hz = beat(HEAD, t); print(f'head {HEAD / 1e3:.0f} t, limit {LIMIT}: steel {add:+.0f} t, beat {hz:.4f} Hz, {100 * (hz / tb.P1 - 1):+.1f} % over one turn (old walls {100 * (beat(HEAD, t0) / tb.P1 - 1):+.1f} %)')
    for i in idx: print(f'{tc.LO[i]:5.0f} m  {1e3 * t0[i]:.1f} -> {1e3 * t[i]:.1f} mm   stops {S(t0, i):.2f} -> {S(t, i):.2f} ({max(mom[i], key=mom[i].get)}, bending {100 * (max(mom[i].values()) * parts(1308e3, t0, i)[0] / (max(EV['1308'][k][EV['heights'].index(round(tc.LO[i]))] for k in EV['1308']) - parts(1308e3, t0, i)[1]) - 1):+.0f} % on 1,308 t)   our model {own(t0, i):.2f} -> {own(t, i):.2f}')
    m = [(tc.LO[i], AREA((c[2] + c[3]) / 2, t[i]) * (c[1] - c[0]) * 7.85) for i, c in enumerate(tc.CAN) if tc.LO[i] >= 15]; print('cans, t:', [(round(a), round(b)) for a, b in m], 'sum', round(sum(b for _, b in m)))
    (HERE / 'results_walls_1700.json').write_text(json.dumps(dict(head_t=HEAD / 1e3, limit=LIMIT, bending='straight line through the stops at 1,308 and 1,550 t', what='walls of pile, transition piece and tower; proposal, not released; computed, nothing was built', walls=[dict(z=float(tc.LO[i]), top=float(tc.HI[i]), mm=round(float(1e3 * t[i]), 1), was_mm=round(float(1e3 * t0[i]), 1)) for i in range(tc.n)], steel_t=add, Hz=hz, margin=100 * (hz / tb.P1 - 1)), indent=1))
