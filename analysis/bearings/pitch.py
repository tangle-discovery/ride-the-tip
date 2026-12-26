#!/usr/bin/env python3
"""Pitch bearing drawn in cad/params.py (our choice, the reference gives none): ball load at the extreme blade moment and the pressure under it."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'cad'))
import numpy as np; from scipy.special import ellipk, ellipe; from scipy.optimize import brentq
from common import *; from common.loads import Loads
EP = 210e9 / (1 - .09)                                                   # E/(1-nu^2), two steel bodies: 1/E* = 2/EP
def point(Q, d, f, Dp):
    """Hertz ellipse of a ball in a groove of radius f d: peak pressure"""
    A, B = .5 * (2 / d - 1 / f / d), .5 * (2 / d + 2 * np.cos(np.pi / 4) / (Dp - d)); r = B / A
    def g(e2): b = 1 - e2; K, E = ellipk(e2), ellipe(e2); return (E / b - K) / (K - E) - r
    e2 = brentq(g, 1e-9, 1 - 1e-9); k = np.sqrt(1 - e2); E = ellipe(e2); a = (3 * Q * E / (2 * np.pi * (A + B) * (EP / 2) * k**2))**(1/3); return 1.5 * Q / np.pi / a / (k * a), a, k * a
if __name__ == '__main__':
    import params; g = lambda k: params.BASE[k][0]; R = Results('bearings', 'pitch.py'); Lo = Loads(); M, f = Lo.extreme(lambda d: np.hypot(d['flap1_Nm'], d['edge1_Nm'])); M *= 1.35
    d, Z, D = g('pb_ball') / 1e3, int(g('pb_balls')) * 2, g('pb_pcd') / 1e3; Q = 4.37 * M / D / Z / np.sin(np.pi / 4); p, a, b = point(Q, d, .53, D); lim = brentq(lambda q: point(q, d, .53, D)[0] - 4.2e9, 1e3, 1e8); print('ball load %.0f kN, pressure %.2f GPa, contact %.1f x %.1f mm, 4.2 GPa at %.0f kN' % (Q/1e3, p/1e9, 2e3*a, 2e3*b, lim/1e3))
    R.computed('pitch_ball', 'Pitch bearing: load on the worst ball at 1.35 x the extreme blade moment', Q, 'N', f'hand: 4.37 M / (D Z sin 45), rigid rings, even sharing between rows; {f}'); R.computed('pitch_pressure', 'Pitch bearing: contact pressure under that ball', p, 'Pa', f'ISO 76 static limit for ball bearings is 4.2 GPa. Margin in load {lim/Q:.2f}; real rings bend and overload a few balls, so this is thin. Groove radius 0.53 of the ball assumed')
    R.data.update(M=M, Q=Q, p=p, Qlim=lim, margin=lim / Q); R.save()
