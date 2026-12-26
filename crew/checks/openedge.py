import sys, json, pathlib, numpy as np
D = pathlib.Path(sys.argv[1]); R = json.load(open(D/'parts.json')); bad = []; T = 0
for r in R:
    q = np.load(D/f"{r['name']}.npz"); V, F = q['V'].astype(float)*1000, q['F']; T += len(F); u, i = np.unique(np.round(V, 1), axis=0, return_inverse=True); G = i.reshape(-1)[F]; G = G[(G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2])]; e = np.sort(np.concatenate([G[:, :2], G[:, 1:], G[:, ::2]]), axis=1); c = np.unique(e, axis=0, return_counts=True); n = int((c[1] % 2).sum())
    if n: bad.append((r['name'], n, np.round(u[c[0][c[1] % 2 > 0][0][0]]).tolist()))
print(len(R), 'meshes', T, 'triangles; with open edges:', len(bad)); [print('  ', b) for b in bad[:25]]
