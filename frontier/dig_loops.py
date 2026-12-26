#!/usr/bin/env python3
"""Row dig-loops-before-the-blades: do chance pushes alone, in two directions and with no twist, draw loops that change as the measured ones do?   usage: python frontier/dig_loops.py
Prediction: dig-runs.md. Two springs at right angles, one mass; the push is a random sea with spread directions plus an even hiss for the wind. Everything is linear, so the size of the sea does not change the shape of the loops, only how big they are.
Yardstick: the one stretch of 150 s printed by the authors (dig_loops_figure.json). From tops and bottoms of the distance curve: long half axis a, short half axis b. Then, in the same way for the printed stretch and for every stretch of a long run,
 fall   largest factor by which the size sqrt(a^2 + b^2) drops within 10 s;  rise  the same upward;  span  largest size over smallest;  round  smallest and largest b/a."""
import sys, json; from pathlib import Path
import numpy as np; from scipy.signal import find_peaks
H = Path(__file__).resolve().parent; DT, N, WIN = .125, 2**19, 150.
def marks(ta, a, tb, b, t0, t1):
    """the yardstick on a one-second grid, after a running median of three so that a single odd top cannot decide"""
    m3 = lambda y: np.r_[y[0], np.median(np.c_[y[:-2], y[1:-1], y[2:]], 1), y[-1]]; t = np.arange(t0 + 1, t1 - 1, 1.); A = np.interp(t, ta, m3(a)); B = np.minimum(np.interp(t, tb, m3(b)), A); return t, A, B
def scores(A, B):
    """rows = stretches"""
    s = np.log(np.sqrt(A**2 + B**2)); r = B / A; return dict(fall=np.exp((s[:, :-10] - s[:, 10:]).max(1)), rise=np.exp((s[:, 10:] - s[:, :-10]).max(1)), span=np.exp(s.max(1) - s.min(1)), flattest=r.min(1), roundest=r.max(1))
F = json.loads((H / 'dig_loops_figure.json').read_text()); tp, bt = np.array(F['tops']), np.array(F['bottoms']); _, A0, B0 = marks(tp[:, 0], tp[:, 1], bt[:, 0], bt[:, 1], 0, 150); SEEN = {k: float(v[0]) for k, v in scores(A0[None], B0[None]).items()}
def sea(f, Tp, gam=3.3): fp = 1 / Tp; f = np.maximum(f, 1e-6); sg = np.where(f <= fp, .07, .09); return f**-5 * np.exp(-1.25 * (fp / f)**4) * gam**np.exp(-(f - fp)**2 / (2 * sg**2 * fp**2)) * (f > .3 * fp)
def run(f0, zeta, split=0., Tp=5., spread=10, wind=.1, seed=0, head=40., force=None):
    """x stiffer than y by `split` in beat. wind = share of the push near f0 that is an even hiss, the same both ways. Returns x, y (arbitrary size unless force(f) gives newtons per root hertz)"""
    f = np.fft.rfftfreq(N, DT); r = np.random.default_rng(seed); g = lambda: (r.standard_normal(len(f)) + 1j * r.standard_normal(len(f))) / np.sqrt(2); f1 = f0 * np.sqrt(1 + split)
    S = sea(f, Tp); S0 = np.interp(f0, f, S); c2 = .5 * (1 + spread * (spread - 1) / (spread + 1) / (spread + 2)); u, v = g(), g(); h = np.radians(head); w = np.sqrt(wind * S0)       # cos^2s spreading: share c2 of the power along the heading, the rest across
    p, q = np.sqrt(S * c2 * (1 - wind)) * u, np.sqrt(S * (1 - c2) * (1 - wind)) * v; X, Y = p * np.cos(h) - q * np.sin(h) + w * g(), p * np.sin(h) + q * np.cos(h) + w * g()
    if force is not None: X, Y = X * force(f), Y * force(f)
    G = lambda n: 1 / (1 - (f / n)**2 + 2j * zeta * f / n); band = (f > .1) & (f < 1.); return np.fft.irfft(X * G(f1) * band, N), np.fft.irfft(Y * G(f0) * band, N)      # the authors keep 0.1 to 1 Hz
def stretches(x, y):
    D = np.hypot(x, y); t = np.arange(N) * DT; p, q = find_peaks(D)[0], find_peaks(-D)[0]; tt, A, B = marks(t[p], D[p], t[q], D[q], 0, t[-1]); L = int(WIN) - 2; n = len(tt) // int(WIN); cut = lambda z: z[:n * int(WIN)].reshape(n, int(WIN))[:, :L]; return cut(A), cut(B)
def turning(x, y, f0):
    """how the loop changes in two minutes: turn of its long axis, change of direction of travel, size. Two counter-turning circles make any ellipse"""
    Z = np.fft.fft(x + 1j * y); f = np.fft.fftfreq(N, DT); P, M = np.fft.ifft(Z * (f > 0)), np.fft.ifft(Z * (f < 0)); k = int(120 / DT); e = int(20 / DT); th = np.angle(P * M) / 2; r = np.abs(P) - np.abs(M); s = np.hypot(np.abs(P), np.abs(M)); a, b = slice(0, -k, e), slice(k, None, e)
    d = np.abs((th[b] - th[a] + np.pi / 2) % np.pi - np.pi / 2); ln = np.abs(np.log(s[b] / s[a])); return dict(axis_turn_deg_median=float(np.degrees(np.median(d))), axis_turned_over_30deg_pct=float(100 * np.mean(d > np.pi / 6)), travels_other_way_pct=float(100 * np.mean(r[a] * r[b] < 0)), size_changed_by_half_or_more_pct=float(100 * np.mean(ln > np.log(1.5))))
def case(seeds=6, **k):
    q = {m: [] for m in SEEN}; tr = []
    for s in range(seeds): x, y = run(seed=s, **k); A, B = stretches(x, y); [q[m].append(v) for m, v in scores(A, B).items()]; tr.append(turning(x, y, k['f0']))
    q = {m: np.concatenate(v) for m, v in q.items()}; big = {m: q[m] >= SEEN[m] for m in ('fall', 'rise', 'span', 'roundest')}; big['flattest'] = q['flattest'] <= SEEN['flattest']
    return dict(k, stretches=len(q['fall']), median={m: float(np.median(v)) for m, v in q.items()}, as_much_as_printed_pct={m: float(100 * v.mean()) for m, v in big.items()}, fall_and_rise_and_shape_pct=float(100 * np.mean(big['fall'] & big['rise'] & big['span'] & (q['roundest'] > .8) & (q['flattest'] < .15))), two_minutes={m: float(np.mean([t[m] for t in tr])) for m in tr[0]})
if __name__ == '__main__':
    out = dict(printed_stretch=SEEN, cases=[], checks={}); print('printed', {k: round(v, 2) for k, v in SEEN.items()}); J = H / 'dig_loops.json'
    x, y = run(.23, .01, Tp=5., spread=10, wind=1., seed=1); c = np.fft.irfft(np.abs(np.fft.rfft(x))**2, N); lag = np.arange(N) * DT; k = np.arange(int(20 / DT), int(60 / DT)); env = [np.abs(c[i:i + 35]).max() / c[0] for i in k]; out['checks'] = dict(memory_by_hand_s=1 / (2 * np.pi * .23 * .01), memory_from_run_s=float(-1 / np.polyfit(lag[k], np.log(env), 1)[0])); print(out['checks'])
    B = dict(f0=.23, zeta=.003, split=0., Tp=5., spread=10, wind=.1)
    for ch in ({}, dict(zeta=.01), dict(zeta=.02), dict(zeta=.03), dict(zeta=.05), dict(split=.01), dict(split=.02), dict(split=.05), dict(Tp=4.), dict(Tp=7.), dict(spread=2), dict(spread=50), dict(wind=1.), dict(wind=0.), dict(zeta=.01, split=.02)):
        c = case(**{**B, **ch}); out['cases'].append(c); print(ch or 'base', 'median', {k: round(v, 2) for k, v in c['median'].items()}, '| % as much as printed', {k: round(v, 2) for k, v in c['as_much_as_printed_pct'].items()}, 'all', round(c['fall_and_rise_and_shape_pct'], 2), '|', {k: round(v) for k, v in c['two_minutes'].items()}, flush=True); J.write_text(json.dumps(out, indent=1))
