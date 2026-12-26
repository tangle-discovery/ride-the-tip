#!/usr/bin/env python3
"""Row dig-pile-runs-away: our pile's weight against the grip of the ground, depth by depth, and a fall through a weak layer.   usage: python frontier/dig_pile.py
Prediction: dig-runs.md. Pile: 10 m wide, walls as published, 90 m up to the tower foot, driven 45 m. Grip on both faces and push on the steel ring at the toe.
Ground, from general knowledge of the common rules (API RP 2GEO), the standard itself was not opened: grip = a share of the overburden pressure, capped; toe = a multiple of it, capped.
  dense sand  .46, cap 96 kPa; toe 40 times, cap 10 MPa     loose silt  .20, cap 48 kPa; toe 8 times, cap 1.9 MPa.  Overburden 10 kPa per metre for dense, 8 for loose."""
import sys, json; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent / 'analysis/support'), str(H.parent / 'analysis')]
import numpy as np; from model import PZ, PT, RHO; G = 9.81; SEA = 1025.
z = np.linspace(-75, 15, 9001); t = np.array([PT[min(np.searchsorted(PZ, q, 'right') - 1, 9)] for q in z]); A = np.pi * (10 - t) * t; M = float(np.trapezoid(A * 7850, z)); HAM = 1e6; OD, TW = 10., PT[0]; TOE = float(np.pi * (OD - TW) * TW); FACE = np.pi * (OD + OD - 2 * TW)      # square metres of face per metre, inside and out
def weight(d, ham): wet = d + 30; k = z + 75 < wet; return M * G - float(np.trapezoid(A[k], z[k])) * SEA * G + ham * G * (1 if ham else 0)      # hammer stays in air
SOIL = dict(dense=(.46, 96e3, 40., 10e6, 10e3), loose=(.20, 48e3, 8., 1.9e6, 8e3))
def grip(d, soil, weak=None):
    """friction in newtons down to depth d, and the toe; weak = (from, to, share kept)"""
    b, fc, q, qc, g = SOIL[soil]; x = np.linspace(0, d, 400); f = np.minimum(b * g * x, fc); T = min(q * g * d, qc)
    if weak: s = np.where((x >= weak[0]) & (x < weak[1]), weak[2], 1.); f = f * s; T = T * (weak[2] if weak[0] <= d < weak[1] else 1.)
    return float(np.trapezoid(f, x)) * FACE, T * TOE
def needs(d, ham): return weight(d, ham) / (FACE * d)
def rest(soil, ham, weak=None, d0=.05):
    """depth where the pile stops sinking by itself when let down gently"""
    d = d0
    while d < 45 and weight(d, ham) > sum(grip(d, soil, weak)): d += .05
    return d
def fall(d0, soil, ham, weak, drag=.01):
    """from rest at depth d0: weight less grip and a little drag of the water along 30 m of pile"""
    d, v, tm, top, dt = d0, 0., 0., 0., .002; m = M + ham
    while d < 45 and tm < 120:
        a = (weight(d, ham) - sum(grip(d, soil, weak)) - .5 * SEA * drag * FACE * 30 * v * v) / m; v += a * dt
        if v <= 0: break
        d += v * dt; tm += dt; top = max(top, v)
    return dict(start=d0, stop=round(d, 1), ran=round(d - d0, 1), seconds=round(tm, 1), top_speed=round(top, 1))
if __name__ == '__main__':
    out = dict(pile_t=M / 1e3, toe_m2=TOE, face_m2_per_m=FACE, needs=[], rest={}, falls=[]); print('pile %.0f t, toe ring %.2f m2' % (M / 1e3, TOE))
    for d in (5, 10, 15, 20, 30, 45):
        q = dict(depth=d, weight_alone_MN=weight(d, 0) / 1e6, weight_hammer_MN=weight(d, HAM) / 1e6, grip_needed_alone_kPa=needs(d, 0) / 1e3, grip_needed_hammer_kPa=needs(d, HAM) / 1e3)
        for s in SOIL: a, b = grip(d, s); q[s] = dict(friction_MN=a / 1e6, toe_MN=b / 1e6, mean_grip_kPa=a / FACE / d / 1e3)
        out['needs'].append(q); print({k: (round(v, 1) if not isinstance(v, dict) else {i: round(j, 1) for i, j in v.items()}) for k, v in q.items()})
    for s in SOIL:
        for h in (0., HAM): out['rest'][f'{s}, {"with hammer" if h else "alone"}'] = rest(s, h)
    print('comes to rest by itself at', out['rest'])
    for soil in SOIL:
        for ham in (0., HAM):
            for keep in (.5, .3, .1): w = (10, 30, keep); d0 = max(10., rest(soil, ham)); q = dict(soil=soil, hammer=bool(ham), layer_keeps=keep, still_rests_at=rest(soil, ham, w), **fall(d0, soil, ham, w)); out['falls'].append(q); print(q)
    # check: a free fall with no ground
    save = dict(SOIL); SOIL['dense'] = (0., 1., 0., 1., 1.); q = fall(10., 'dense', 0., None, drag=0.); SOIL.update(save); out['check_no_ground'] = dict(q, by_hand=float(np.sqrt(2 * 35 * (weight(27, 0) / M)))); print('no ground', out['check_no_ground'])
    (H / 'dig_pile.json').write_text(json.dumps(out, indent=1, default=float))
