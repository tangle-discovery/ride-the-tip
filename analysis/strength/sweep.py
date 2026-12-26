"""Life over the whole skin of a casting, not only at the places that swing most: a pulling mean stress shortens the life of iron too, and bed_judge.py picks by the swing alone (the hub's place with the largest swing, 98 N/mm2, lives 1,510 years, one with 87 lives 101).
Of the nodes a run brought home, one every GAP m with more than SHARE of the largest swing is judged by castings.life, on all processors.    python head_there.py sweep FILE.npz [proof=3] [gap=.12] [share=.5] [cpus=8]      on the farm; at home it is a heavy job"""
import sys, os, json, pathlib; HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]; A = dict(a.split('=') for a in sys.argv[2:] if '=' in a); f = pathlib.Path(sys.argv[1]); sys.argv = sys.argv[:1]
import numpy as np, castings as C; from multiprocessing import Pool; from base import *
WH = f.name.split('_')[0]; d = np.load(f)
if WH == 'bedplate': C.AT = float(d['at'])
H, F = C.loads_of(WH); T = .12 if WH == 'bedplate' else .15; N = np.array(json.loads((HERE / 'fe_meta.json').read_text())['shaft']); far = np.nonzero(d['far'] & ((d['X'][:, 0] < 3.6) if WH == 'hub' else True))[0]; X = d['X'][far].astype(float); Q = d['Q'][:, far]; s = (X - N[:3, 3]) @ N[:3, 0]; ST = s < float(d['nosesteel']) if 'nosesteel' in d else np.zeros(len(X), bool)
if 'proof' in A:                                                         # counter-proof: one spot of 0.15 m, not among those that swing most, gets a steady pull on top, the same in all directions, and no more swing; raised until that place, asked alone, lasts under 10 years. The sweep must then name it.
    # two tries before this proved nothing: three times the blades' pull left the place 100,000 years, 14.5 times raised its swing as well, to rank 3, so that a search by swing alone would have found it too
    b = C.vm(Q[[list(d['names']).index(f'Fpull{i}') for i in (1, 2, 3)]].astype(float)).sum(0) if WH == 'hub' else sum(v / v.max() for v in (C.vm(q[None].astype(float))[0] for q in Q)); BAD = int(np.argsort(-b)[len(b) // 20]); NEAR = np.linalg.norm(X - X[BAD], axis=1) < .15; H0 = C.history; C.history = lambda w, q: (lambda h: np.vstack([h, np.ones(h.shape[1])]))(H0(w, q)); k = float(A['proof']) * 1e6; Q = np.concatenate([Q, np.zeros_like(Q[:1])]).astype(np.float64)
    while True:
        Q[np.ix_([len(Q) - 1], np.nonzero(NEAR)[0], [0, 1, 2])] = k; bad_life = 25 / max(C.life(WH, Q[:, BAD], T)[0], 1e-12)
        if bad_life < 10 or k > 400e6: break
        k += 20e6
    if __name__ == '__main__': print(f'made bad on purpose: {X[BAD].round(3).tolist()}, steady pull of {k/1e6:.0f} N/mm2 added, {bad_life:.3g} years when asked alone', flush=True)
def one(n): C.STEEL = ('B1 air', 3.) if ST[n] else None; a, b = C.life(WH, Q[:, n].astype(float), T); return 25 / max(a, 1e-12), b, int(n)
if __name__ == '__main__':
    full = [C.history(WH, r['d'])[:, ::6] for r in series().fatigue[::4]]; sw = np.zeros(len(X))
    for a in range(0, len(X), 1250): P = np.einsum('cns,ks->cnk', Q[:, a:a+1250], C.VOIGT, optimize=True); P = P.reshape(len(P), -1); sw[a:a+1250] = np.max([np.ptp(h.T @ P, axis=0) for h in full], 0).reshape(-1, len(C.DIRS)).max(1)
    gap, share = float(A.get('gap', .12)), float(A.get('share', .5)); pick = []; cell = {}
    for n in np.argsort(-sw):
        if sw[n] < share * sw.max(): break
        c = tuple(np.floor(X[n] / gap).astype(int))
        if all(np.linalg.norm(X[n] - X[m]) > gap for i in range(-1, 2) for j in range(-1, 2) for k in range(-1, 2) for m in cell.get((c[0]+i, c[1]+j, c[2]+k), ())): cell.setdefault(c, []).append(n); pick.append(n)
    print(f.stem, len(X), 'nodes at home, judged', len(pick), f'down to a swing of {sw[pick[-1]]/1e6:.0f} of {sw.max()/1e6:.0f} N/mm2', flush=True)
    with Pool(int(A.get('cpus', 8))) as p: L = sorted(p.imap_unordered(one, pick, chunksize=2))
    seen = []
    for life, may, n in L:
        if all(np.linalg.norm(X[n] - X[m]) > .4 for _, _, m in seen): seen.append((life, may, n)); print(f"  {life:.3g} years, stress may be {may:.2f} of it, swing {sw[n]/1e6:.0f}, at {X[n].round(2).tolist()} s {s[n]:.2f}{' steel, B1, factor 3' if ST[n] else ''}", flush=True)
        if len(seen) > 14: break
    if 'proof' in A: r_ = [i for i, (_, _, n) in enumerate(L) if NEAR[n]]; print('the bad place is', f'number {r_[0] + 1} of the sweep, {L[r_[0]][0]:.3g} years, swing {sw[BAD]/1e6:.0f}, rank by swing {int((sw[pick] > sw[BAD]).sum()) + 1}' if r_ else f'MISSED (swing {sw[BAD]/1e6:.0f} of {sw.max()/1e6:.0f})', flush=True)
    print('under 25 years:', sum(l < 25 for l, _, _ in L), 'of', len(L), flush=True)
