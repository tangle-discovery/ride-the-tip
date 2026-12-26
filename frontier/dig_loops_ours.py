#!/usr/bin/env python3
"""Second half of the row dig-loops-before-the-blades: checks by another road, and our own tower with nacelle and hub on and no blades.   usage: python frontier/dig_loops_ours.py   (after dig_loops.py)
check   the loops of dig_loops.py come from a long simulated record. Here the same shares are drawn straight from chance: the two counter-turning circles are four random numbers, and after t seconds they keep exp(-t / memory) of what they were.
twist   does a nose-heavy nacelle tie sideways sway to fore-and-aft sway in the plain straight-line equations of the tower (analysis/support/model.py)?
ours    beat, difference between the two directions, and the ten-minute average distance from rest as a share of the tower radius, for seas of 1 to 2 m."""
import sys, json; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / 'analysis/support'), str(H.parent / 'analysis')]
import numpy as np; from scipy.special import h1vp; import dig_loops as D; import model as S; from common.beam import *
def chance(mem, t=120., n=400000, seed=3):
    r = np.random.default_rng(seed); g = lambda: r.standard_normal((2, n)) + 1j * r.standard_normal((2, n)); k = np.exp(-t / mem); a = g(); b = k * a + np.sqrt(1 - k * k) * g(); th = lambda z: np.angle(z[0] * z[1].conj()) / 2; d = np.abs((th(b) - th(a) + np.pi / 2) % np.pi - np.pi / 2); w = lambda z: np.abs(z[0]) - np.abs(z[1]); s = lambda z: np.sqrt((np.abs(z)**2).sum(0))
    return dict(axis_turn_deg_median=float(np.degrees(np.median(d))), axis_turned_over_30deg_pct=float(100 * np.mean(d > np.pi / 6)), travels_other_way_pct=float(100 * np.mean(w(a) * w(b) < 0)), size_changed_by_half_or_more_pct=float(100 * np.mean(np.abs(np.log(s(b) / s(a))) > np.log(1.5))))
RAD = float(np.trapezoid(S.TD, S.TZ) / (S.TZ[-1] - S.TZ[0]) / 2)      # the authors divide by the mean tower radius
def tower(base):
    """nacelle and hub of sim/turbine.js, no blades"""
    mn, cn, mh, ch = 644857 + 28249, np.array([-5.125, 0, 4.315]), 69131, np.array([-12.098 * np.cos(np.radians(6)), 0, 4.349 + 12.098 * np.sin(np.radians(6))]); m = mn + mh; c = (mn * cn + mh * ch) / m
    # full mass block about the tower top, with the nose-up cross term that ties sideways sway to twist (model.py leaves that term out)
    X = lambda c: np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]]); own = np.diag([1e7 + 1.84e6, 1e7, 1e7]); B = np.zeros((6, 6)); B[:3, :3] = m * np.eye(3); B[:3, 3:] = -m * X(c); B[3:, :3] = m * X(c); B[3:, 3:] = own - mn * X(cn) @ X(cn) - mh * X(ch) @ X(ch)
    S.RNA = dict(m=1e-3, c=np.zeros(3), I=np.full(3, 1e-3)); z, K, M, fx = S.beam_model(base=base); M[-6:, -6:] += B; F, V = modes(K, M, fx, 4); o = {}
    for i in (0, 1):
        v = V[:, i]; top = v[-6:]; ax = int(abs(top[1]) > abs(top[0])); v = v / top[ax]; o['side to side' if ax else 'fore and aft'] = dict(hertz=float(F[i]), other_direction_per_unit=float(v[-6 + 1 - ax]), twist_rad_per_m=float(v[-1]), phi=v[ax::6], z=z, M=float(v @ M @ v))
    return o, m, c
def push(md, f, depth=30., dz=.5):
    """newtons of push on the mode per metre of wave height above still water, inertia of the water on the pile with the MacCamy-Fuchs factor"""
    g = 9.81; out = np.zeros(len(f)); zz = np.arange(-depth + dz / 2, 0, dz); ph = np.interp(zz, md['z'], md['phi'])
    ff = np.linspace(.05, 1., 300); val = []
    for q in ff:
        w = 2 * np.pi * q; k = w * w / g
        for _ in range(60): k = .5 * k + .5 * w * w / (g * np.tanh(k * depth))
        C = 4 / (np.pi * (5 * k)**2 * abs(h1vp(1, 5 * k))); val.append(1025 * np.pi * 25 * C * w * w * np.sum(np.cosh(k * (zz + depth)) / np.sinh(k * depth) * ph) * dz)
    return np.interp(f, ff, val, left=0., right=val[-1])
if __name__ == '__main__':
    J = H / 'dig_loops.json'; out = json.loads(J.read_text()); out['chance'] = {f'{z:.1%}': chance(1 / (2 * np.pi * .23 * z)) for z in (.003, .01)}; print(out['chance'])
    out['ours'] = {}
    for base in ('fixed', 'soil'):
        o, m, c = tower(base); a, b = o['fore and aft'], o['side to side']; q = dict(mean_radius_m=RAD, top_mass_t=m / 1e3, nose_heavy_m=float(-c[0]), split_pct=100 * (b['hertz'] / a['hertz'] - 1), **{k: {n: v[n] for n in ('hertz', 'other_direction_per_unit', 'twist_rad_per_m')} for k, v in o.items()}, sway=[]); out['ours'][base] = q; print(base, {k: v for k, v in q.items() if k != 'sway'}); f = np.fft.rfftfreq(D.N, D.DT)
        for Hs, Tp in ((.75, 4.), (1., 5.), (1.5, 5.5), (2., 6.)):
            for zeta in (.003, .01):
                Sp = D.sea(f, Tp); u = Hs / 4 / np.sqrt(np.sum(Sp) / (D.N * D.DT)) * np.sqrt(D.N / 2 / D.DT); k = a['M'] * (2 * np.pi * a['hertz'])**2; P = push(a, f) * u / k; d10 = []
                for s in range(3): x, y = D.run(a['hertz'], zeta, split=q['split_pct'] / 100, Tp=Tp, wind=0., seed=s, force=lambda _: P); r = np.hypot(x, y); n = int(600 / D.DT); d10 += list(r[:len(r) // n * n].reshape(-1, n).mean(1) / RAD * 100)
                q['sway'].append(dict(Hs=Hs, Tp=Tp, zeta=zeta, d10_median_pct=float(np.median(d10)), d10_low=float(np.percentile(d10, 10)), d10_high=float(np.percentile(d10, 90)))); print(q['sway'][-1], flush=True)
        c5 = D.case(seeds=4, f0=a['hertz'], zeta=.003, split=q['split_pct'] / 100, Tp=5., spread=10, wind=.1); q['loops'] = c5; print({k: round(v) for k, v in c5['two_minutes'].items()})
    J.write_text(json.dumps(out, indent=1, default=float))
