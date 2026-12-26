"""One mount of the turning tool with a quarter of the stator disc, as one solid body (all welds full), under the push of its cylinder while the tool turns the rotor. Nobody is in the hub then: people go in only when the rotor stands on its lock pins.
crew/checks/lock_hold.sh mount     on the farm, never here: python crew/checks/mount_hold.py [size=34]     The shape and the cuts are those of analysis/strength/stator_feet.py.
Load: one blade level, 21.55 MN m, wind of 12 m/s on it with gusts a fifth higher, 3.2 MN m, x 1.35 and 1.5: no factor is lower than for people. Two cylinders push and two pull, all with the same oil; the pushing pair is the worst, at both ends of its stroke.
Steel by yield over 1.1: mount S690, stator disc S355 at 80 mm. Judged like the lock housing (lock_hold.py): by the volume of steel that sees more than a stress. Nothing here has been built."""
import sys, math, json, time, pathlib; H = pathlib.Path(__file__).resolve(); sys.path[:0] = [str(H.parents[2]/p) for p in ('analysis/strength', 'analysis', 'crew', 'cad', 'renders', '.')]
size = float(next((a[5:] for a in sys.argv if a.startswith('size=')), 34)); sys.argv = sys.argv[:1]
sys.path.insert(0, str(H.parent)); import numpy as np, stator_feet as K, fe_castings as F, tet10, lock_hold as LH; LH.size = size
def push():
    """MN on one pushing cylinder: moments of crew/turner.py at 700 bar, brought to the moment with its factors; the worst place of the stroke"""
    import turner; l = turner.loads(); return l['push']*(1.35*l['weight']+1.5*l['wind'])/min(l['turns'])
def model():
    """nodes, elements, held nodes, the two loads, the module of the stator, MN of push"""
    t = time.time(); P = push(); s, m = K.body('mount'); D1 = m.D1/1e3; X, T, S = LH.mesh(s, m.D1)      # straight elements, 30 round every bore: with the coarser mesh of stator_feet the load stood on six faces
    tet10.sound(X, T); C, n = F.faces(X, S); r = np.hypot(C[:, 1], C[:, 2]-4.78); L = []; print(len(X), 'nodes', round(time.time()-t), f's; {P:.2f} MN', flush=True)
    for ang in (15, 24):                                              # the rod presses on the half of the bore that it is pushed against, not on all of it
        d = np.array([0, 4.8*math.sin(math.radians(ang)), 4.8*math.cos(math.radians(ang))-4.78]); d /= -np.linalg.norm(d); pick = (np.abs(r-.0555) < .001) & (np.abs(n[:, 0]) < .3) & (n@d < -.5); Q = S[pick]; a = np.linalg.norm(np.cross(X[Q[:, 1]]-X[Q[:, 0]], X[Q[:, 2]]-X[Q[:, 0]]), axis=1)/2
        l = F.press(X, S, pick, lambda x: np.tile(P*1e6*d/a.sum(), (len(x), 1))); L.append(l); print('load N', l.sum(0).round(-3).tolist(), 'on', int(pick.sum()), 'faces')
    an = np.degrees(np.arctan2(X[:, 1], X[:, 2])); fix = np.nonzero((np.abs(np.abs(an)-45) < .02) | ((X[:, 0] < m.S['mb2']/1e3+.001) & (np.hypot(X[:, 1], X[:, 2]) < 1.692)))[0]; return X, T, fix, L, m, P
def main():
    t = time.time(); X, T, fix, L, m, P = model(); D1 = m.D1/1e3; U, Q = tet10.solve(X, T, fix, L, 210e9, .3, 2); c = X[T[:, :4]].mean(1)
    vol = np.abs(np.einsum('ij,ij->i', np.cross(X[T[:, 1]]-X[T[:, 0]], X[T[:, 2]]-X[T[:, 0]]), X[T[:, 3]]-X[T[:, 0]]))/6; o = dict(size=size, nodes=len(X), push_MN=round(P, 2))
    for q, u, nm in zip(np.asarray(Q), U, ('drawn in', 'drawn out')):
        ve = np.median(F.vm(q.astype(float))[T]/1e6, axis=1)
        for z, k, lim in (('mount, S690', c[:, 0] > D1+.001, 690/1.1), ('stator disc, S355', c[:, 0] <= D1+.001, 325/1.1)):
            w, V = ve[k], vol[k]; i = np.argsort(-w); cv = np.cumsum(V[i])*1e6; e = o[f'{nm}, {z}'] = dict(allowed=round(lim), highest=round(float(w[i[0]])), at=c[k][i[0]].round(3).tolist(), **{f'cm3_{v}': round(float(w[i][np.searchsorted(cv, v)])) for v in (10, 50, 200, 1000)}, over_cm3=round(float(V[w > lim].sum()*1e6)), cm3=round(float(V.sum()*1e6))); print(nm, z, e, flush=True)
            if z[0] == 'm':
                for b, j in (('foot', c[:, 2] < 4.52), ('block', (c[:, 2] >= 4.52) & (c[:, 2] < 4.65)), ('front cheek', (c[:, 2] >= 4.65) & (c[:, 0] < 6.95)), ('rear cheek', (c[:, 2] >= 4.65) & (c[:, 0] >= 6.95))): j = j & k; print(f'      {b:12s} {vol[j].sum()*1e6:6.0f} cm3, above the allowed {vol[j & (ve > lim)].sum()*1e6:5.0f}, highest', *((round(float(ve[j].max())), c[j][ve[j].argmax()].round(3).tolist()) if j.any() else ()))
    f = H.with_suffix('.json'); d = json.loads(f.read_text()) if f.exists() else {}; d[f'{size:.0f}'] = o; f.write_text(json.dumps(d, indent=1)); print(round(time.time()-t), 's')
if __name__ == '__main__': main()
