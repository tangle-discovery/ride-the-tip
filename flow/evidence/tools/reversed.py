"""Does the air leave the blade? For each station of a stored result: the share of the blade's skin, behind the nose and ahead of the last 3 % of the chord, on which friction points from the trailing edge towards the nose. python flow/evidence/tools/reversed.py ours_10_coarse ..."""
import json, pathlib, sys, numpy as np
R = pathlib.Path(__file__).resolve().parents[2]/'results'
for n in sys.argv[1:]:
    Z = np.load(R/f'{n}.skin.npz'); X, t = Z['X'].astype(float), Z['tau'].astype(float); Y = np.concatenate([X, X[:, :1]], 1); C = (Y[:-1, :-1]+Y[1:, :-1]+Y[1:, 1:]+Y[:-1, 1:])/4; r = np.hypot(C[..., 1], C[..., 2]).mean(1); out = []
    nT = {'quick': 4, 'coarse': 6, 'fine': 8, 'extra': 10}[n.rsplit('_', 1)[1]]; ds = np.linalg.norm(np.roll(C, -1, 1)-C, axis=2)
    for k in range(len(C)):
        te = C[k, :nT].mean(0); le = C[k, np.argmax(np.linalg.norm(C[k]-te, axis=1))]; c = te-le; L = np.linalg.norm(c); c /= L; x = (C[k]-le)@c/L; ax = np.array([1., 0, 0]); up = (C[k]-(C[k, :nT].mean(0)+le)/2)@ax; side = up > np.median(up); m = (x > .05) & (x < .97); back = (t[k]@c) < 0
        out.append([100*(ds[k]*(m & s & back)).sum()/(ds[k]*(m & s)).sum() for s in (side, ~side)])
    out = np.array(out); print(n, 'share of skin with the friction pointing forward, %: radius m, downwind side, upwind side'); [print(f'  {q:5.0f} {np.interp(q, r, out[:, 0]):5.0f} {np.interp(q, r, out[:, 1]):5.0f}') for q in (6, 10, 15, 20, 24, 30, 36, 42, 48, 60, 80, 100, 115)]
