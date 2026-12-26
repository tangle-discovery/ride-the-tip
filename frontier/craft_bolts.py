#!/usr/bin/env python3
"""Row pull-them-twice: what does a second round of tensioning give back on our tower foot, 200 bolts of M72?   usage: python frontier/craft_bolts.py
Prediction: old-joints.md. Source: Nijgh, TU Delft 2016 (building-steel plates). His eq. 4.2: a joint sinks 7.03 + 0.017 x (all paint in it) microns in half an hour.
A settling   that sinking on four bolts: short and long building bolts of his tests, our tower bolt, our blade stud.
B the ring   bolts pulled one after another round a flange that starts with a wavy gap. Two shells pressed edge to edge (a half plane loaded on its edge, E t q / 4) plus two flanges bending and shearing (E I q^4 / 2, softened by shear: they are as deep as the bolts are far apart),
             200 bolts as springs with a fixed nut, contact that can only push. One round, two, three.
C what it costs   bolt life of analysis/support/strength.py with less pull than drawn.
Assumed, not from a source: paint thickness, the gap (0.5 to 2 mm deep over 30 degrees), contact stiffness from a 30 degree pressure cone, and that a joint pulled a second time sinks a third as much as the first (his 2 to 7 % against 1 to 20 %)."""
import sys, json; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent / 'analysis/support'), str(H.parent / 'analysis')]
import numpy as np
E = 2.1e5                                                                        # N, mm from here on
def bolt(d, As, grip, F, washer=0.):
    """spring of the bolt (half the thread in each nut stretches too), spring of the steel it squeezes, stretch at full pull"""
    A = np.pi * d * d / 4; kb = E / ((grip - d) / A + 2 * d / As) if grip > 2 * d else E / (grip / As + .8 * d / As); dw, dh, t = 1.6 * d, 1.08 * d, np.tan(np.radians(30))
    kc = E * np.pi * dh * t / 2 / np.log((dw + dh) * (dw + t * grip - dh) / ((dw - dh) * (dw + t * grip + dh))); return dict(F=F, kb=kb, kc=kc, stretch_mm=F / kb)
B = dict(his_short=bolt(20, 245, 48, .7 * 1000 * 245), his_long=bolt(20, 245, 148, .7 * 1000 * 245), tower=bolt(72, 3460, 2 * 2.35 * 72, .7 * 1000 * 3460), blade_stud=dict(F=669.8e3, kb=3.25e5, kc=4.22e6, stretch_mm=669.8 / 325))
sink = lambda paint_um: (7.03 + .017 * paint_um) / 1e3
def settling():
    return {k: dict(stretch_mm=b['stretch_mm'], **{f'lost_pct_paint_{p}um': 100 * sink(p) * b['kb'] * b['kc'] / (b['kb'] + b['kc']) / b['F'] for p in (0, 200, 500, 1000)}) for k, b in B.items()}
N, RB, T, W, HF = 200, 5000 - 39.5 - 2.05 * 72, 39.5, 5.1 * 72, 2.35 * 72; pitch = 2 * np.pi * RB / N
def ring_stiffness():
    n = np.fft.fftfreq(N, 1 / N); q = np.abs(n) / RB; EI = E * W * HF**3 / 12; GA = E / 2.6 * W * HF / 1.2; k = (E * T * q / 4 + EI * q**4 / (1 + EI * q * q / GA) / 2) * pitch; c = np.fft.ifft(k).real; return np.array([np.roll(c, i) for i in range(N)])      # N per mm of closing, bolt to bolt
S = ring_stiffness(); kb, kc, F0 = B['tower']['kb'], B['tower']['kc'], B['tower']['F']
def solve(nut, gap, w=None, on=None):
    """nut: how far each nut has been drawn down (nan: not yet fitted). Returns closing w and bolt pull; contact found by trial"""
    has = ~np.isnan(nut); on = np.zeros(N, bool) if on is None else on.copy(); d = np.where(has, nut, 0.)
    for it in range(60):
        K = S + np.diag(kb * has + kc * on); w = np.linalg.solve(K + 1e-3 * np.eye(N), kb * has * d + kc * on * gap); new = w > gap
        if (new == on).all(): break
        on = new
    return w, np.where(has, kb * (d - w), 0.), on
def order(kind):
    if kind == 'round the ring': return list(range(N))
    q = N // 4; a = [j for k in range(q) for j in (k, k + 2 * q, k + q, k + 3 * q)]; return a          # four tools a quarter turn apart, walking the same way
def tighten(depth, kind, rounds, paint=200, settle=True):
    x = (np.arange(N) * 360 / N + 180) % 360 - 180; gap = np.where(abs(x - 40) < 15, depth * .5 * (1 + np.cos(np.pi * (x - 40) / 15)), 0.); nut = np.full(N, np.nan); on = None; sunk = np.zeros(N); out = []
    for r in range(rounds):
        for i in order(kind):
            a = 0. if np.isnan(nut[i]) else nut[i]; nut[i] = a; _, f0, on = solve(nut - sunk, gap, on=on); nut[i] = a + 1.; _, f1, on1 = solve(nut - sunk, gap, on=on)
            for _ in range(6):                                                    # the pull is a bent line in the nut's travel because contact comes and goes
                g = (f1[i] - f0[i]) / (nut[i] - a); step = (F0 - f1[i]) / g; a, f0 = nut[i], f1; nut[i] += step; _, f1, on1 = solve(nut - sunk, gap, on=on1)
                if abs(f1[i] / F0 - 1) < 1e-4 or abs(nut[i] - a) < 1e-9: break
            on = on1
        if settle: sunk = sunk + sink(paint) * (1 if r == 0 else 1 / 3)
        _, f, on = solve(nut - sunk, gap, on=on); f = f / F0; out.append(dict(round=r + 1, least=float(f.min()), at_bolt=int(f.argmin()), mean=float(f.mean()), least_in_gap=float(f[abs(x - 40) < 15].min()),  bolts_below_90pct=int((f < .9).sum()), bolts_below_70pct=int((f < .7).sum())))
    return out
def life():
    """tower foot bolts with less pull than drawn: the sum of strength.py (Schmidt/Neuper, category 50), flat flanges, rerun for each pull"""
    import strength as Q; from common.loads import Loads, rainflow, sn_damage
    n, d, As = 200, .072, 3460e-6; Fv = .7 * 1000e6 * As; b = 2.05 * d + .0395 / 2; a = 5 - .0395 - 2.05 * d - (5 - 5.1 * d); Nw = 9.81 * (Q.RNA['m'] + 853463); sc = 50e6 * (30 / 72)**.25 / 1.15; Lo = Loads(); o = {}
    M = [(np.hypot(r['d']['tower_fa_Nm'], r['d']['tower_ss_Nm']) * np.sign(r['d']['tower_fa_Nm']), r['reps']) for r in Lo.fatigue]
    for k in (1., .95, .9, .8, .7, .6, .5):
        q = 0.
        for x, reps in M: rg, _, nn = rainflow(Q.bolt((4 * x / 9.96 - Nw) / n, k * Fv, a, b, .15)[0] / As); q += sn_damage(rg, nn, sc * .4**(1 / 3), 3., 5., 5e6) * reps
        o[f'{k:.2f}'] = 25 / q; print('pull', k, 'life %.0f years' % (25 / q), flush=True)
    return dict(years=o, loads=Lo.src)
if __name__ == '__main__':
    J = H / 'craft_bolts.json'; out = json.loads(J.read_text()) if J.exists() else {}
    if '--life' in sys.argv: out['life'] = life(); J.write_text(json.dumps(out, indent=1, default=float)); sys.exit()
    out.update(bolts=B, settling=settling(), ring=[], checks={}); t = solve(np.full(N, F0 / kb + F0 / kc), np.zeros(N)); out['checks']['all drawn alike, flat flange: pull / wanted'] = float(t[1].mean() / F0)
    for depth in (0., 1., 2.):
        for kind in ('round the ring', 'four tools')[:1 + (depth == 2)]: r = tighten(depth, kind, 3); out['ring'].append(dict(gap_mm=depth, how=kind, rounds=r)); print(depth, kind, [(round(q['least'], 3), q['at_bolt'], round(q['least_in_gap'], 3), round(q['mean'], 3), q['bolts_below_90pct'], q['bolts_below_70pct']) for q in r], flush=True); J.write_text(json.dumps(out, indent=1, default=float))
