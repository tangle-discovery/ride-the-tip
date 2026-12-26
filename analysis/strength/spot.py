"""Settles the stress at the spots that decide a casting: the whole one is solved and judged, a ball is cut out round its worst places, held on its cut faces by the displacements of the whole, and solved on three meshes. Settled when the stress moves less than 3 % between the last two.
python spot.py hub|bedplate ARGS OF fe_castings.py [ball=500] [steps=45,25,14] [places=2] [at=x:y:z,x:y:z] [round_in=80: radius of the cast corners, in the balls only] [iron=S: only places behind s = S] [ballsmooth=5: corner behind the joint in pieces of 5 mm in the balls]      on the farm
python spot.py test      here, seconds: a bar with a round notch, ball against whole"""
import sys, re, json, subprocess, pathlib; HERE = pathlib.Path(__file__).resolve().parent; ARGV = sys.argv[1:]; sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np, fe_castings as F, tet10; from scipy.spatial import cKDTree
_solve = tet10.solve
def _call(a, k): return _solve(*a, **k)
def apart(*a, **k):
    """every solve in a process of its own: once ngsolve is loaded, gmsh can not mesh any more"""
    import multiprocessing as mp, concurrent.futures as cf
    with cf.ProcessPoolExecutor(1, mp_context=mp.get_context('fork')) as x: return x.submit(_call, a, k).result()
tet10.solve = apart
def bary(P, x): return np.linalg.solve(np.stack([P[:, k] - P[:, 0] for k in (1, 2, 3)], 2), (x - P[:, 0])[:, :, None])[:, :, 0]
def carry(X, T, U, x):
    """displacements of the whole at the points x, the element each lies in, and how far inside it"""
    c = X[T[:, :4]].mean(1); _, near = cKDTree(c).query(x, 60); best = np.full(len(x), -9.); el = near[:, 0].copy(); L = np.zeros((len(x), 4))
    for k in range(60): e = near[:, k]; b = bary(X[T[e, :4]], x); l = np.c_[1 - b.sum(1), b]; m = l.min(1); w = m > best; best[w] = m[w]; el[w] = e[w]; L[w] = l[w]
    N = np.concatenate([L * (2 * L - 1), np.stack([4 * L[:, i] * L[:, j] for i, j in tet10.IJ], 1)], 1); return np.array([np.einsum('pa,pai->pi', N, u[T[el]]) for u in U]), el, best
def rounded(b, p, R, rad):
    """inner corners of the ball's solid that run nearer to its middle than .6 R, rounded with rad: castings have no sharp ones, and no mesh settles in one. The edge must not end on another that stays sharp near the middle; says what it did"""
    from build123d import Solid, Plane; c = np.array(p) * 1e3; L = []
    def inner(e):
        q = e.position_at(.5); o = Solid.make_sphere(4, Plane(origin=tuple(q))); v = b & o; v = sum(a.volume for a in v) if isinstance(v, (list, tuple)) else v.volume if v else 0; return v / o.volume > .56
    for e in b.edges():
        P = np.array([tuple(e.position_at(t)) for t in np.linspace(0, 1, 15)]); d = np.linalg.norm(P - c, axis=1)
        if d.min() < .6 * R and d[1:-1].min() < R - 5 and abs(d - R).max() > 2 and e.length > 5 and inner(e): L.append(e)
    print(f'  {len(L)} inner edges near the place, lengths', [round(e.length) for e in L], flush=True)
    if not L: return b
    for k in (rad, .75 * rad, .5 * rad):
        try: f = b.fillet(k, L)
        except Exception as x: print('  radius', k, 'refused', repr(x)[:80], flush=True); continue
        if f.is_valid and abs(f.volume / b.volume - 1) < .1: print(f'  rounded with {k:.0f}, {(f.volume / b.volume - 1) * 100:+.2f} % of volume', flush=True); return f
    raise RuntimeError('no radius taken')
def ball(g, p, R, h, size=110.):
    from build123d import Solid, Plane, Compound; b = g['solid'] & Solid.make_sphere(R, Plane(origin=tuple(float(a) * 1e3 for a in p))); L = [q for a in (b if isinstance(b, (list, tuple)) else [b]) for q in a.solids() if q.volume > 1e3]
    if g.get('round'): L = [rounded(max(L, key=lambda q: q.volume), p, R, g['round'])]
    X, T, S = F.mesh(L[0] if len(L) == 1 else Compound(L), size, g['threads'], f'{h}:{max(90, 3 * h)}:' + ':'.join(f'{float(a) * 1e3:.0f}' for a in p)); tet10.sound(X, T); on = np.abs(np.linalg.norm(X - p, axis=1) - R / 1e3) < .0015; on |= (X[:, 2] < g['floor'] + .0015) if g.get('floor') is not None else False; cut = np.unique(S[on[S[:, :3]].all(1)]); W, _, out = carry(g['X'], g['T'], g['U'], X[cut]); el = carry(g['X'], g['T'], g['U'][:1], X[T[:, :4]].mean(1))[1]; print(f'  ball {R:.0f}, elements of {h}: {len(X)} nodes, {len(cut)} on the cut, farthest outside the whole {-out.min():.2f} of an element', flush=True)
    U, Q = tet10.solve(X, T, cut, [np.zeros_like(X)] * len(g['U']), g['E'], g['nu'], g['threads'], None if g['soft'] is None else g['soft'][el], given=W); k = np.unique(S); k = k[np.linalg.norm(X[k] - p, axis=1) < .55 * R / 1e3]; return X, T, np.asarray(Q, np.float32), k
def judge(tag):
    r = subprocess.run([sys.executable, str(HERE / 'head_there.py'), 'judge', tag], capture_output=True, text=True); print(r.stdout[-6000:], r.stderr[-1500:], flush=True); num = r'(-?[\d.]+(?:e[+-]?\d+)?)'; at = r'\[' + ', '.join([num] * 3) + r'\]'
    l = next((l for l in r.stdout.splitlines() if 'life in years' in l), ''); return sorted((float(m[0]), tuple(float(a) for a in m[-3:])) for m in re.findall(num + r' (?:\([\d.]+\)|\| [\d.e+]+) at ' + at, l)), [float(a) for a in re.findall(r'stress may be ([\d.]+) of it', r.stdout)]
def stored(f, threads):
    """a whole run of before, from TAG_moved.npz: from=FILE [brep=FILE of the drawn solid]"""
    d = np.load(f); g = {k: d[k] if d[k].ndim else d[k].item() for k in d.files}; g['names'] = [str(a) for a in g['names']]; return dict(g, U=list(g['U'].astype(float)), soft=g.get('soft'), solid=None, threads=threads)
def main():
    q = dict(a.split('=') for a in ARGV[1:] if '=' in a); R = float(q.pop('ball', 500)); H = [float(a) for a in q.pop('steps', '45,25,14').split(',')]; n = int(q.pop('places', 2)); iron = float(q.pop('iron', 0)); sm = q.pop('ballsmooth', ''); spots = q.pop('at', ''); rad = float(q.pop('round_in', 0)); low = 'low' in q; q.pop('low', 0); src, brep = q.pop('from', ''), q.pop('brep', ''); assert not src or brep, 'from= needs brep='; g = stored(src, int(q.get('threads', 2))) if src else F.go(ARGV[0], q); L, _ = judge(g['tag']); assert L, 'the whole one was not judged'; tree = cKDTree(g['X'][g['S']])
    if brep: from build123d import import_brep; g['solid'] = import_brep(brep)      # the balls are cut out of the casting as it is drawn
    if sm: g['solid'] = F.solid(ARGV[0], dict(q, smooth=sm))[0]            # the balls are cut out of the shape with its true curve, the whole keeps the coarse one
    if ARGV[0] == 'bedplate': g['floor'] = float(g['X'][:, 2].min())           # the underside of the foot is held in the whole, so it moves in the ball as it does there; else a ball at the foot would hang free
    g['round'] = rad                                                        # radius for the inner corners inside each ball
    if spots: L = [(0., tuple(float(a) for a in p.split(':'))) for p in spots.split(',')]; n = len(L)      # places given by hand, x:y:z in metres
    if iron: N = np.array(json.loads((HERE / 'fe_meta.json').read_text())['shaft']); L = [l for l in L if (np.array(l[1]) - N[:3, 3]) @ N[:3, 0] > iron]
    for i, (life, p) in enumerate(L[:n]):
        p = np.array(p) if brep and spots else g['X'][g['S']][tree.query(np.array(p))[1]]; print(f'PLACE {i + 1}: {life:.3g} years in the whole one, at {p.round(3).tolist()}', flush=True); got = []
        for h in H:
            try: X, T, Q, k = ball(g, p, R, h)
            except Exception as e: print('  FAILED:', repr(e)[:300], flush=True); continue
            far = (F.casting_only(X[k], float(q['ring'][5:])) & (X[k][:, 0] < 3.52)) if q.get('ring', '').startswith('drawn') else X[k][:, 2] > g['floor'] + .06 if low and p[2] < g['floor'] + .5 else g['far'][g['S']][tree.query(X[k])[1]]
            tag = f"{g['tag']}_spot{i + 1}_{h:.0f}"; np.savez_compressed(F.OUT / f'{tag}.npz', X=X[k].astype(np.float32), S=np.zeros((0, 6), np.int32), far=far, Q=Q[:, k], names=g['names'], **({'nosesteel': float(q['joint'].split(':')[0]) / 1e3} if q.get('nosesteel') else {}), oval=[], at=g['at'], mass=g['mass'], nodes=len(X), tets=len(T), size=h, move=[0.]); a, may = judge(tag); got.append((h, a[0] if a else None, may[0] if may else None))
        s = [1 / a[2] for a in got if a[2]]; d = s[-1] / s[-2] - 1 if len(s) > 1 else 9.; print(f'PLACE {i + 1}, element size, (life, spot), stress may be:', got, f'; stress moves by {100 * d:+.1f} % between the last two' if len(s) > 1 else '', '; SETTLED' if len(s) == len(H) and abs(d) < .03 else '; NOT SETTLED', flush=True)
def test():
    from build123d import Solid, Plane; s = Solid.make_box(1200, 200, 200) - Solid.make_cylinder(50, 400, Plane(origin=(600, -100, 200), z_dir=(0, 1, 0))); top = np.array([.6, .1, .15])
    def peak(X, Q): return float(F.vm(Q[0][np.linalg.norm(X - top, axis=1) < .06].astype(float)).max() / 1e6)
    def whole(h): X, T, S = F.mesh(s, h, 2, f'{h / 4}:90:600:100:150'); tet10.sound(X, T); C, n = F.faces(X, S); L = F.press(X, S, C[:, 0] > 1.2 - 1e-6, lambda x: np.outer(np.ones(len(x)), [0, 0, 1e6])); U, Q = tet10.solve(X, T, np.nonzero(X[:, 0] < 1e-6)[0], [L]); return X, T, U, peak(X, Q)
    X, T, U, a = whole(60.); fine = whole(24.)[3]; print(f'whole: coarse {a:.1f}, fine {fine:.1f}', flush=True); g = dict(solid=s, X=X, T=T, U=U, soft=None, E=169e9, nu=.275, threads=2)
    for h in (20., 10., 6.): Y, _, Q, k = ball(g, top, 180., h, 40.); v = peak(Y, Q); print(f'ball, elements of {h}: {v:.1f}, {100 * (v / fine - 1):+.1f} % of the fine whole', flush=True)
if __name__ == '__main__': test() if ARGV[0] == 'test' else main()
