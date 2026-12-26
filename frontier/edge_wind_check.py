#!/usr/bin/env python3
"""Does the wind of edge_wind.mjs have the fault that sim/wind.js had: a field too narrow, so that gusts which cover the whole rotor come out too weak?
Same spectrum, same three coherences, same clipping of negative spectral values as in edge_wind.mjs, no random numbers.
For each wind: standard deviation of the disc mean over that at one point, as the formulas want it (as validation/disc_gust.py does) and as the periodic field of 512 m gives it.
usage: python frontier/edge_wind_check.py"""
import numpy as np
L, T, m, dy = 340.2, 819.2, 64, 8.
coh = dict(iec=lambda r, f, U: np.exp(-12 * np.hypot(f * r / U, .12 * r / L)), neutral=lambda r, f, U: np.exp(-17.5 * ((f * r / U)**1.16 + (.05 * r / L)**1.16)), stable=lambda r, f, U: np.exp(-4 * ((f * r / U)**.81 + (.05 * r / L)**.81)))
y = np.arange(-112, 113, 16.); Y, Z = np.meshgrid(y, y); k = Y**2 + Z**2 < 120**2; Y, Z = Y[k], Z[k]; d = np.hypot(Y[:, None] - Y, Z[:, None] - Z)
a = np.minimum(np.arange(m), m - np.arange(m)) * dy; D = np.hypot(a[:, None], a); iy, iz = ((Y + 256) / dy).astype(int), ((Z + 256) / dy).astype(int); worst = 0
for U in (8, 12, 18):
    n = np.arange(1, 1024); S = 4 * L / U / (1 + 6 * n / T * L / U)**(5 / 3); pick = np.unique(np.geomspace(1, 1023, 80).astype(int)); q = {}
    for name, c in coh.items():
        want, have, point = [], [], []
        for i in pick: s = np.maximum(0, np.fft.fft2(c(D, i / T, U)).real); g = np.fft.ifft2(s).real; want.append(c(d, i / T, U).mean()); point.append(g[0, 0]); have.append(g[(iy[:, None] - iy) % m, (iz[:, None] - iz) % m].mean())
        w, h, p = (float((S * np.interp(n, pick, v)).sum()) for v in (want, have, point)); w, h = np.sqrt(w / S.sum()), np.sqrt(h / p); q[name] = w; worst = max(worst, abs(h / w - 1)); print(f'{U:2d} m/s {name:8s} whole-rotor gust over point gust: wanted {w:.3f}, box {h:.3f}; strength at a point {np.sqrt(p / S.sum()):.3f} of the wanted')
    print(f'        stable over standard: {q["stable"] / q["iec"]:.2f}, neutral over standard: {q["neutral"] / q["iec"]:.2f}')
print(f'largest miss {100 * worst:.1f} %: the field is wide enough' if worst < .02 else f'largest miss {100 * worst:.0f} %: the field is too narrow')
