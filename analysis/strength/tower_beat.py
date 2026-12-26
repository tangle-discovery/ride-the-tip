#!/usr/bin/env python3
"""What brings the first beat of the tower, with soil, at least 10 % above one turn of the rotor (7.56 rpm, 0.126 Hz)? Beam and soil springs of analysis/support/model.py with the masses and walls of run/machine_drawn.json.
The rotor is rigid here; run/campbell.py, with bending blades, gives the machine as drawn 0.140 Hz clamped, so every result is scaled by 0.140 over this model's own clamped value.   python tower_beat.py -> results_tower_beat.json"""
import sys, json; from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parent), str(HERE.parent / 'support')]
import numpy as np, model as m; from common.beam import modes; from common import Results
D_ = json.loads((HERE.parents[1] / 'run/machine_drawn.json').read_text()); ROW = np.array([r for r in D_['support']['rows']], float); P1 = 7.56 / 60
G_ = {'top': D_['groups']['rotor and nacelle together']}; M0 = sum(g['kg'] for g in G_.values()); C0 = sum(g['kg'] * np.array(g['centre']) for g in G_.values()) / M0 - [0, 0, 144.386]; J0 = sum(g['pitch_at_tower_top'] for g in G_.values())
FAULTS = dict(top=(1.6 - .2 + .7 - .05 + 21.5 - 4.6 + 4.9 - 1. + 1.7 - .2 + 1.2 - .2 + 1.9 - .3 + .7 - .3) * 1e3, tower=(2.7 + 2.8 - 1.2) * 1e3, tp=(10 + 3.6 + 2.8 - 2.4) * 1e3)     # crew/fits/WEIGHT.md, drawn less expected; the 12 t of lift_panel_outer_skin are already out of run/machine_drawn.json
def first(base='soil', less_top=0., less_hub=0., wall=lambda z: 1., clean=False, law='published'):
    """first bending beat, Hz, and steel added, t. wall(z): factor on the plate, grown inwards"""
    add = [0.]; lz = {}
    def sec(z):
        j = int(np.clip(np.searchsorted(ROW[:, 0], z, 'right') - 1, 0, len(ROW) - 1)); D, t = (np.interp(z, ROW[:, 0], ROW[:, 1])), ROW[j, 2] / 1e3; mu, EI = ROW[j, 3], ROW[j, 4]; k = wall(z); A = lambda q: np.pi / 4 * (D**2 - (D - 2 * q)**2); I = lambda q: np.pi / 64 * (D**4 - (D - 2 * q)**4); extra = 7850 * (A(k * t) - A(t)); lz[round(z, 3)] = extra
        if clean: mu = mu - (FAULTS['tower'] / 13 if 15 <= z < 28 else FAULTS['tp'] / 25 if -10 <= z < 15 else 0)
        return D, t * k, (mu + extra) / (m.RHO * m.OUTFIT), EI / m.E * I(k * t) / I(t)
    old = m.sec, m.RNA; m.sec = sec; dm = (FAULTS['top'] if clean else 0) + less_top; hc = np.array([-12.03, 0, 150 - 144.386]); M = M0 - dm - less_hub; c = (C0 * (M0 - dm) - less_hub * hc) / M; J = J0 * (M0 - dm) / M0 - less_hub * (hc @ hc); m.RNA = dict(m=M, c=c, I=np.array([J * 1.39, J, J * .93]))
    try:
        z, K, Mm, fx = m.beam_model(base=base, law=law); i = 6 * int(np.argmin(abs(z - 15))); Mm[i:i+3, i:i+3] -= np.eye(3) * 1e5; Mm[i+3:i+6, i+3:i+6] -= np.diag([1.25e6, 1.25e6, 2.5e6]); f = modes(K, Mm, fx, 4)[0][0]
    finally: m.sec, m.RNA = old
    zz = np.linspace(-75, 144.3, 4000); return float(f), float(np.trapezoid([(lambda D, t, k: 7850 * np.pi / 4 * ((D - 2*t)**2 - (D - 2*k*t)**2))(np.interp(q, ROW[:, 0], ROW[:, 1]), ROW[int(np.clip(np.searchsorted(ROW[:, 0], q, 'right') - 1, 0, len(ROW) - 1)), 2] / 1e3, wall(q)) for q in zz], zz) / 1e3)
if __name__ == '__main__':
    R = Results('strength', 'tower_beat.py'); f0 = first('fixed')[0]; cal = .1405 / f0; assert .85 < cal < 1.1, f'the clamped beat {f0:.4f} is far from 0.1405: do not scale over that'; print(f'drawn, clamped: {f0:.4f} here, 0.1405 with bending blades: factor {cal:.4f}'); o = {}; print(f'top: {M0/1e3:.0f} t, centre {C0.round(2)}')
    def say(n, **k): f, t = first(**k); f *= cal; o[n] = dict(Hz=f, margin=100 * (f / P1 - 1), steel_t=t); print(f'{n:58s} {f:.4f} Hz  {100*(f/P1-1):5.1f} %  steel {t:+.0f} t', flush=True); return f
    say('drawn, soil'); say('weight faults gone', clean=True); hub = 40e3; say('and hub 40 t lighter', clean=True, less_hub=hub)
    b = lambda lo, hi, k: (lambda z: k if lo <= z < hi else 1.)
    for h, hn in ((0., ''), (hub, ', hub 40 t lighter')):
        for n, lo, hi in (('pile -60 to 5 m', -60, 5), ('pile -45 to 5 m', -45, 5), ('transition piece and tower foot 5 to 41 m', 5, 41), ('tower 15 to 67 m', 15, 67), ('pile to tower foot -45 to 41 m', -45, 41), ('all, -60 to 67 m', -60, 67)):
            f = lambda k: first(clean=True, less_hub=h, wall=b(lo, hi, k)); k0, k1 = 1., 3.
            if f(k1)[0] * cal < 1.1 * P1: say(f'{n} x 3{hn}: not enough', clean=True, less_hub=h, wall=b(lo, hi, 3.)); continue
            for _ in range(12): q = (k0 + k1) / 2; k0, k1 = (k0, q) if f(q)[0] * cal > 1.1 * P1 else (q, k1)
            say(f'{n} x {k1:.2f}{hn}', clean=True, less_hub=h, wall=b(lo, hi, k1)); o[list(o)[-1]]['factor'] = k1
    say('sand after API, faults gone', clean=True, law='api'); R.data.update(cases=o, factor=cal, clamped=f0); R.save()
