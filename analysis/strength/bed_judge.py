"""Judges the bedplates and hubs of our own proposal that the farm brought back: largest stress of the time series (wind x 1.35, weight x 1.1) and fatigue at the worst nodes, and the calm places of the full one.   python bed_judge.py PATTERN [write]"""
import sys, json, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(__file__)) + '/..']
import numpy as np, castings as C; from base import *
WH = sys.argv[1].split('_')[0]; H, F = C.loads_of(WH); T = .12 if WH == 'bedplate' else .15; OUT = HERE / f'results_{WH}_ours.json'; o = json.loads(OUT.read_text()) if OUT.exists() else {}; full = [C.history(WH, r['d'])[:, ::6] for r in series().fatigue[::4]]
for p in sorted(C.FARM.glob(sys.argv[1] + '.npz'), key=lambda p: p.stat().st_mtime):
    d = np.load(p); at_ = float(d['at'])
    if WH == 'bedplate' and at_ != C.AT: C.AT = at_; H, F = C.loads_of(WH); full = [C.history(WH, r['d'])[:, ::6] for r in series().fatigue[::4]]
    far = np.nonzero(d['far'] & ((d['X'][:, 0] < 3.6) if WH == 'hub' else True))[0]; Q = d['Q'][:, far]; X = d['X'][far]; b = sum(C.vm(q.astype(float)) * w for q, w in zip(Q, [C.SIZE[WH][str(a).rstrip('123')] * (1 if WH == 'hub' or str(a) != 'Mz' else 3) for a in d['names']])); k = np.argsort(-b)[:25000 if WH == 'hub' else 9000]; v, w = C.envelope(Q[:, k], H); i = int(np.argmax(v)); s = np.sort(v)[::-1]
    g = k[np.argsort(-v)[:18000 if WH == 'hub' else 6000]]; sw = np.zeros(len(g))
    for a in range(0, len(g), 1250): P = np.einsum('cns,ks->cnk', Q[:, g[a:a+1250]], C.VOIGT, optimize=True); P = P.reshape(len(P), -1); sw[a:a+1250] = np.max([np.ptp(h.T @ P, axis=0) for h in full], 0).reshape(-1, len(C.DIRS)).max(1)
    L = []
    pick = []                                                            # the eight worst swings that lie at least 0.4 m apart: three neighbours in one corner once hid the worst place
    for n in g[np.argsort(-sw)]:
        if all(np.linalg.norm(X[n] - X[q]) > .4 for q in pick): pick.append(n)
        if len(pick) > 11: break
    if WH == 'bedplate':                                                 # places that must be told whatever else is worse: corner ahead of the stator disc's ring, ring of the joint, inner corner behind it
        A0 = np.array(json.loads((C.HERE / 'fe_meta.json').read_text())['shaft']); s_ = (X[k] - A0[:3, 3]) @ A0[:3, 0]
        for z0, z1 in ((6.9, 7.1), (7.5, 7.9), (8.05, 8.45)):
            z = np.nonzero((s_ > z0) & (s_ < z1))[0]; print(f'    s {z0} to {z1}: {len(z)} nodes at home', flush=True)
            if len(z): pick.append(k[z[np.argmax(v[z])]])
    def steel(n): return WH == 'bedplate' and 'nosesteel' in d and float((X[n] - np.array(json.loads((C.HERE / 'fe_meta.json').read_text())['shaft'])[:3, 3]) @ np.array(json.loads((C.HERE / 'fe_meta.json').read_text())['shaft'])[:3, 0]) < float(d['nosesteel'])
    def life_(n): C.STEEL = ('B1 air', 3.) if steel(n) else None; o_ = C.life(WH, Q[:, n].astype(float), T); C.STEEL = None; return o_
    if any(steel(n) for n in pick): print(f"    ahead of s {float(d['nosesteel'])}: forged steel, curve B1, factor 3 on life", flush=True)
    for n in pick: L.append((life_(n), X[n]))
    (dmg, need), at = max(L, key=lambda q: q[0][0]); spots = []; C.SKIN = GOOD; g_ = [life_(n) for n in pick]; C.SKIN = {}; good = max(g_); few = [(round(q[0][1], 2), np.round(q[1], 1).tolist()) for q in L if q[0][0] > 1]
    for j in np.argsort(-v):
        if all(np.linalg.norm(X[k[j]] - q[1]) > .6 for q in spots): spots.append((v[j] / 1e6, X[k[j]]))
        if len(spots) > 4: break
    if WH == 'hub': z = X[k][:, 0]; print('    by zone MPa:', {n: (round(float(v[w].max()) / 1e6), X[k[w]][np.argmax(v[w])].round(2).tolist()) for n, w in dict(nose=z < -3.4, front=(z >= -3.4) & (z < -.5), middle=(z >= -.5) & (z < 1.2), back=(z >= 1.2) & (z < 3.4), shaft=z >= 3.4).items() if w.any()}, flush=True)
    if WH == 'hub': print('    life in years, as cast (stress may be):', '; '.join(f'{25/max(a[0][0], 1e-12):.3g} ({a[0][1]:.2f}) at {a[1].round(2).tolist()}' for a in L), flush=True)
    if WH == 'bedplate':                                                 # every place on its own line, so that the next weak spot is seen in the same round: greatest load, then life
        A_ = np.array(json.loads((C.HERE / 'fe_meta.json').read_text())['shaft']); sr = lambda x: (lambda d: (d @ A_[:3, 0], np.linalg.norm(d - (d @ A_[:3, 0]) * A_[:3, 0])))(np.asarray(x, float) - A_[:3, 3]); far_ = []
        for j in np.argsort(-v):
            if all(np.linalg.norm(X[k[j]] - X[k[m]]) > .6 for m in far_): far_.append(j)
            if len(far_) > 15: break
        print('    greatest load, N/mm2 at [x y z] (s, r):', '; '.join(f'{v[j]/1e6:.0f} at {X[k[j]].round(2).tolist()} (%.2f, %.2f)' % sr(X[k[j]]) for j in far_), flush=True)
        print('    life in years, as cast | ground best iron:', '; '.join(f'{25/max(a[0][0], 1e-12):.3g} | {25/max(g2[0], 1e-12):.3g} at {a[1].round(2).tolist()} (%.2f, %.2f)' % sr(a[1]) for a, g2 in zip(L, g_)), flush=True)
    o[p.stem] = dict(tonnes=float(d['mass']) / 1e3, stress=float(v[i]), allowed=200e6, at=X[k[i]].round(2).tolist(), hundredth=float(s[len(s) // 100]), life=25 / max(dmg, 1e-12), stress_may_be=float(need), life_good=25 / max(good[0], 1e-12), stress_may_be_good=float(good[1]), needs_good=few, load_factor=LIFE_LOAD, fatigue_at=at.round(2).tolist(), nodes=int(d['nodes'])); print(f"{p.stem:34s} {o[p.stem]['tonnes']:.0f} t  {v[i]/1e6:.0f} MPa  life {o[p.stem]['life']:.3g} a, stress may be {need:.2f} of it; ground, best iron: life {25/max(good[0],1e-12):.3g} a, may be {good[1]:.2f}; as cast too weak at {len(few)} of {len(pick)} places; at", at.round(2), ' hot', [(round(a), q.round(1).tolist()) for a, q in spots], flush=True)
if 'write' in sys.argv: OUT.write_text(json.dumps(o, indent=1))
