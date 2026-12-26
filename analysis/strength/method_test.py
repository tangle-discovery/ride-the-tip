"""How much each assumption of our life sum for castings costs, at the governing node of a case that is already solved: factor on the allowed stress, and on the life, when that one assumption is taken away.
python method_test.py TAG [TAG ...]      -> results_method_test.json (adds to it)"""
import sys, json, math, pathlib; import numpy as np; HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import castings as C; from base import need_factor, series
def curve(t=.15, Rz=200., Rm=370., gm=1.25, surv=2 / 3, qual=.85, thick=.15):
    a, b = np.log10(Rz), np.log10(Rm); Fk = 1 / (1 - .22 * a**.64 * b + .45 * a**.53); M = .00035 * Rm + .08; m = 5.5 / Fk**2 + 6; sw = (.27 * Rm + 100) / Fk / (1 + M); return 2 * sw * qual * (max(t, .025) / .025)**-thick * surv / gm * 1e6, 10**(6.8 - 3.6 / m), m, 2 * m - 1, M
def D(rg, me, n, f=1., mean='own', **k):
    s0, N0, m1, m2, M = curve(**k); rg = f * rg
    if mean == 'own': rg = rg * (1 + M * np.clip(f * me / np.maximum(rg / 2, 1.), 0, 4)) / (1 + M)
    if mean == 'none': rg = rg / (1 + M)
    if mean == 'signed': rg = rg * (1 + M * np.clip(f * me / np.maximum(rg / 2, 1.), -1, 4)) / (1 + M)
    s = np.maximum(rg / s0, 1e-9); return float(np.sum(n / (N0 * np.where(s > 1, s**-m1, s**-m2))))
WAYS = {'as we count': {}, 'survival: mean curve instead of 97.7 % (2/3)': dict(surv=1.), 'partial factor 1.15 instead of 1.25': dict(gm=1.15), 'partial factor 1.0': dict(gm=1.), 'casting quality best class instead of one below (0.85)': dict(qual=1.), 'no thickness effect (150 mm)': dict(thick=0.), 'turned skin, Rz 20 instead of 200': dict(Rz=20.), 'stronger iron, Rm 480 instead of 370': dict(Rm=480.), 'mean stress: a pressing mean helps': dict(mean='signed'), 'mean stress left out': dict(mean='none'), 'mean stress: every cycle up from zero': dict(mean='zero')}
def test(tag):
    from common.loads import rainflow
    d = np.load(C.FARM / f'{tag}.npz'); which = tag.split('_')[0]; C.AT = float(d['at']) if 'at' in d.files else None; Q, X, far = d['Q'], d['X'], d['far']; k = np.where(far)[0]; H, _ = C.loads_of(which); b = sum(C.vm(q[k].astype(float)) * h for q, h in zip(Q, np.abs(H).max(1))); k = k[np.argsort(-b)[:5000]]
    v, _w = C.envelope(Q[:, k], H); sw = C.swings(which, Q[:, k]); seen = []
    for i in np.argsort(-sw):
        if all(np.linalg.norm(X[k[i]] - X[k[j]]) > .5 for j in seen): seen.append(i)
        if len(seen) == 4: break
    hs = [(C.history(which, r['d']), r['reps']) for r in series().fatigue]; best = None
    for i in seen:
        P = Q[:, k[i]].astype(float) @ C.VOIGT.T; s_ = np.max([np.ptp(P.T @ h[:, ::7], axis=1) for h, _ in hs[::4]], 0)
        for c in np.argsort(-s_)[:3]:
            rg = [(*rainflow(P[:, c] @ h), w) for h, w in hs]; a, me, n = np.concatenate([q[0] for q in rg]), np.concatenate([q[1] for q in rg]), np.concatenate([q[2] * q[3] for q in rg]); x = D(a, me, n)
            if best is None or x > best[0]: best = (x, a, me, n, X[k[i]])
    D0, a, me, n, at = best; f0 = need_factor(lambda f: D(a, me, n, f)); big = a > .3 * a.max(); o = dict(mass=float(d['mass']), size=float(d['size']), stress_MPa=float(v.max() / 1e6), share_ultimate=float(v.max() / (220e6 / 1.1)), life=25 / D0, stress_may_be=f0, at=at.round(2).tolist(), swing_max_MPa=float(a.max() / 1e6), mean_of_large_MPa=float(np.average(me[big], weights=n[big]) / 1e6), ways={})
    for nm, w in WAYS.items(): f = need_factor(lambda f: D(a, me, n, f, **w)); o['ways'][nm] = dict(stress=f / f0, life=D0 / D(a, me, n, **w))
    print(f"{tag}: {o['mass']/1e3:.0f} t, {o['stress_MPa']:.0f} MPa, {o['share_ultimate']:.2f} of the design strength, life {o['life']:.3g} a, stress may be {f0:.2f}, swing {o['swing_max_MPa']:.0f}, mean {o['mean_of_large_MPa']:.0f}", flush=True); return o
if __name__ == '__main__':
    p = HERE / 'results_method_test.json'; R = json.loads(p.read_text()) if p.exists() else {}
    for t in sys.argv[1:]:
        try: R[t] = test(t)
        except Exception as e: print(t, repr(e)[:200]); continue
        p.write_text(json.dumps(R, indent=1))
    for nm, w in R[sys.argv[-1]]['ways'].items(): print(f"  {nm:58s} stress x {w['stress']:.2f}  life x {w['life']:.3g}")
