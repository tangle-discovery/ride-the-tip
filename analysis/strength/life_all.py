"""The life of a casting at every node that could be the worst, not at a chosen few.   python life_all.py PATTERN [write]
Screen: the largest swing of 25 directions over a quarter of the load series, raised for its pulling mean as the curve does. Every node above 0.85 of the largest is counted in full; forty taken by chance from those between 0.6 and 0.85 are counted too and must all live longer."""
import sys, json, os, time; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(__file__)) + '/..']
import numpy as np, castings as C; from base import *; from multiprocessing import Pool
WH = sys.argv[1].split('_')[0]; T = .12 if WH == 'bedplate' else .15; OUT = HERE / f'results_{WH}_ours.json'; M = .00035 * 370 + .08
def one(q): return C.life(WH, q, T)
if __name__ == '__main__':
    hs = [C.history(WH, r['d'])[:, ::6] for r in series().fatigue[::4]]; o = json.loads(OUT.read_text())
    for p in sorted(C.FARM.glob(sys.argv[1] + '.npz')):
        t0 = time.time(); d = np.load(p); C.AT = float(d['at']) if WH == 'bedplate' else None; hs = [C.history(WH, r['d'])[:, ::6] for r in series().fatigue[::4]]; far = np.nonzero(d['far'] & ((d['X'][:, 0] < 3.6) if WH == 'hub' else True))[0]; Q = d['Q'][:, far]; X = d['X'][far]; sw = np.zeros(len(far))
        for a in range(0, len(far), 1500):
            P = np.einsum('cns,ks->cnk', Q[:, a:a+1500], C.VOIGT, optimize=True); sh = P.shape[1:]; P = P.reshape(len(P), -1)
            for h in hs: y = h.T @ P; hi, lo = y.max(0), y.min(0); r = hi - lo; sw[a:a+1500] = np.maximum(sw[a:a+1500], (r * (1 + M * np.clip((hi + lo) / np.maximum(r, 1), 0, 4)) / (1 + M)).reshape(sh).max(1))
        g = np.nonzero(sw > .85 * sw.max())[0]; lo = np.nonzero((sw > .6 * sw.max()) & (sw <= .85 * sw.max()))[0]; lo = np.random.default_rng(1).permutation(lo)[:40]
        with Pool(2) as pool: L = pool.map(one, [Q[:, n].astype(float) for n in np.r_[g, lo]], chunksize=8)
        dm = np.array([q[0] for q in L]); i = int(np.argmax(dm)); n = np.r_[g, lo][i]; low = 25 / dm[len(g):].max() if len(lo) else np.nan
        o.setdefault(p.stem, {}).update(life_all=25 / dm[i], life_all_at=X[n].round(2).tolist(), stress_may_be_all=float(L[i][1]), counted=int(len(g)), of=int(len(far)), others_live=float(low)); print(f'{p.stem:34s} life {25/dm[i]:.3g} a at {X[n].round(2)}, stress may be {L[i][1]:.2f}; {len(g)} of {len(far)} nodes counted, below the screen at least {low:.3g} a, weakest saved node {sw.min()/sw.max():.2f} of the worst; {time.time()-t0:.0f} s', flush=True)
    if 'write' in sys.argv: q = json.loads(OUT.read_text()); [q.setdefault(k, {}).update({a: b for a, b in v.items() if a in ('life_all', 'life_all_at', 'stress_may_be_all', 'counted', 'of', 'others_live')}) for k, v in o.items()]; OUT.write_text(json.dumps(q, indent=1))
