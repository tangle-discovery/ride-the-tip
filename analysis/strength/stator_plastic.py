"""Does the stator disc hold the push of one rotor lock pin, and of one mount of the turning tool, once the steel may yield where it must? The solids, loads and steels of crew/checks/lock_hold.py and stator_feet.py (all welds full), small strains,
von Mises with a slope of E/100 after yielding (EN 1993-1-5, annex C, from memory; it allows a largest strain of 5 %). Yield by thickness over 1.1; loads with their factors. A rare load with people in the hub, not a fatigue load.
python stator_plastic.py lock|mount SIZE [threads=2]      on the farm only.   Nothing here was built.
python stator_plastic.py beam SIZE      a square bar bent past yielding, against the exact answer for this steel: (M/My) = .99 (1.5 - .5/k^2) + .01 k, k the curvature over the one at first yielding

WHAT COUNTS AS HOLDING (rotor lock; written before the first run and not to be changed after it)
Loads carry their factors already. Steel: the lower yield of its thickness divided by 1.1 (S690 690 and 650, S355 325). The push of the hardest pressed pin goes up to 3.0 MN (worst of the elastic sums: 1.81 with four pins, 2.36 with one not in, 2.78 in the harshest reading), either way round. At 3.0 MN all of these, for both ways and on both meshes:
1 no collapse: balance is found, and from 2.78 to 3.0 MN the housing gives at most three times as much for a MN as in the first, nearly elastic step;
2 the pin stays guided: the bore, bushing left out, gets nowhere narrower than by 0.6 mm, the whole play of the pin across its diameter (bushing 160.6, pin 160);
3 plastic strain: at most 2.5 % in all but the worst 10 cm3 of each steel, and at most 5 % in any element. 5 % is the largest strain EN 1993-1-5 annex C allows for plates in tension; I know it from memory and have not the text here. The half of it is my own margin, because the welds are drawn full and without faults and S690 stretches less than S355;
4 the meshes agree: strain of rule 3 (10 cm3) within a quarter of the larger or within 0.3 points, movement within a tenth.
One of them missed is: does not hold, or not shown.
Added before the first run, for the reader and no part of the rule: the plastic strain under the same loads without their factors (weight and wind x 1; 1.36, 1.76, 2.18 MN for four pins, one not in, and the harshest reading), because the lock is used again at every blade exchange. The steel keeps its 1.1.

SECOND PAIR (written before it ran, 24 December). The first pair, plastic_lock_28.json and _40.json, MISSED rule 4: movement 22 and 25 % apart. Cause, found with lock_where.py at an elastic load: the elements far from the lock were 4 times SIZE, up to 160 mm in an 80 mm disc.
Largest movement at 3.76 MN: near 40 / far 160 7.48 mm; 40/60 9.61; 28/112 9.42; 28/60 9.68; 20/60 9.72. Not the joint of housing and disc, which the solid joins over its whole face (0.14 m2 at the plane between them).
So the pair that judges is SIZE 28 and 20, both with far=60, same shape, same rule as above word for word: plastic_lock_28far60.json and plastic_lock_20far60.json. There will be no third pair: if one of the rules is missed again, the housing gets a thicker plate or ribs.
cycles=N: loads to 1.76 MN and back to nothing N times (one pin not in, without load factors) and prints how much plastic strain each round adds. For this the slope after yielding is taken as kinematic (the yield surface moves and does not grow), else the sum would harden itself quiet; a straight slope cannot show creep under a mean load for ever, so quiet here is not a proof for years. It judges nothing."""
import sys, json, math, time, pathlib; HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path[:0] = [str(HERE), str(HERE.parent), str(ROOT / 'crew/checks'), str(ROOT / 'crew'), str(ROOT / 'cad'), str(ROOT)]
import numpy as np; WHICH, SIZE = sys.argv[1], float(sys.argv[2]); THR = int(next((a[8:] for a in sys.argv if a.startswith('threads=')), 2)); EXTRA = [a for a in sys.argv[3:] if a.startswith(('through', 'far='))]; CYC = int(next((a[7:] for a in sys.argv if a.startswith('cycles=')), 0)); sys.argv = ['x', f'size={SIZE}', *EXTRA]
import tet10, fe_castings as F; E, NU = 210e9, .3; STEPS = (1.76 / 3.76, 0.) * CYC if CYC else tuple(a / 3.76 for a in (1.36, 1.76, 1.81, 2.18, 2.36, 2.78, 3.0, 3.76)) if WHICH == 'lock' else (.9, 1.2, 1.4, 1.5) if WHICH == 'beam' else (.4, .6, .8, .9, 1., 1.1, 1.25, 1.5)      # lock: shares of the 3.76 MN the solids are loaded with; the last one only to know
def beam():
    import gmsh; b, l = .1, 1.; gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.model.occ.addBox(0, -b/2, -b/2, l, b, b); gmsh.model.occ.synchronize(); gmsh.option.setNumber('Mesh.MeshSizeMax', SIZE/1e3); gmsh.option.setNumber('Mesh.MeshSizeMin', SIZE/1e3); gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2)
    t, X, _ = gmsh.model.mesh.getNodes(); X = X.reshape(-1, 3); new = np.zeros(int(t.max())+1, int); new[t] = np.arange(len(t)); et, _, en = gmsh.model.mesh.getElements(3); T = new[en[list(et).index(11)].reshape(-1, 10)][:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]; st, _, sn = gmsh.model.mesh.getElements(2); S = new[sn[list(st).index(9)].reshape(-1, 6)]; gmsh.finalize(); tet10.sound(X, T); C, _ = F.faces(X, S)
    My = 325e6 / 1.1 * b**3 / 6; return X, T, np.nonzero(X[:, 0] < 1e-6)[0], {'moment, share of first yielding': F.press(X, S, C[:, 0] > l - 1e-6, lambda x: np.outer(x[:, 2] * My / (b**4 / 12), [1, 0, 0]))}, np.zeros(len(T), int), None
def bent(X, u, a):
    """curvature of the middle half of the bar, over the one at first yielding, and the exact one"""
    q = (np.abs(X[:, 0] - .5) < .25); w = u.reshape(-1, 3)[q]; x, y, z = X[q].T; M = np.c_[np.ones(q.sum()), x, x*x, z, z*z, y*y]; c = np.linalg.lstsq(M, w[:, 2], rcond=None)[0][2] * 2; k = abs(c) / (325e6 / 1.1 / E / .05); lo, hi = 0., 200.
    for _ in range(80): m = (lo + hi) / 2; f = m if m < 1 else .99 * (1.5 - .5 / m**2) + .01 * m; lo, hi = (m, hi) if f < a else (lo, m)
    return dict(curvature=round(float(k), 3), exact=round(lo, 3), off_pct=round(100 * (k / lo - 1), 1))
def bore(X, u, m):
    """how much narrower the bore of the lock pin gets at its narrowest diameter, and how far its axis leans, in four slices along it [mm, mm over the length]"""
    y, z = X[:, 1], X[:, 2] - m.RLK / 1e3; q = (np.abs(np.hypot(y, z) - .0962) < .0005) & (X[:, 0] > m.B1 / 1e3 + .019) & (X[:, 0] < m.B1 / 1e3 + .239); a = np.arctan2(z, y); U = u.reshape(-1, 3); o = []; x0, x1 = X[q, 0].min(), X[q, 0].max()
    for i in range(4):
        k = q & (X[:, 0] >= x0 + (x1 - x0) * i / 4 - 1e-6) & (X[:, 0] <= x0 + (x1 - x0) * (i + 1) / 4 + 1e-6); t = a[k]; r = U[k, 1] * np.cos(t) + U[k, 2] * np.sin(t); c = np.linalg.lstsq(np.c_[np.ones(k.sum()), np.cos(t), np.sin(t), np.cos(2*t), np.sin(2*t)], r, rcond=None)[0]; o.append((-2 * (c[0] - np.hypot(c[3], c[4])) * 1e3, U[k].mean(0)[1:] * 1e3, int(k.sum())))
    return dict(narrower_mm=round(float(max(a[0] for a in o)), 3), leans_mm=round(float(np.linalg.norm(o[-1][1] - o[0][1]) * 4 / 3), 3), nodes=min(a[2] for a in o))
def model():
    if WHICH == 'beam': return beam()
    if WHICH == 'lock':
        import lock_hold as K; s, m = K.body(); X, T, S = K.mesh(s, m.D1); tet10.sound(X, T); C, n = F.faces(X, S); r = np.hypot(C[:, 1], C[:, 2] - m.RLK / 1e3); L = {}
        for w in (1, -1):
            pick = (np.abs(r - .0962) < .0015) & (n[:, 1] * w < -.5) & (np.abs(n[:, 0]) < .3) & (C[:, 0] > m.B1 / 1e3); Q = S[pick]; a = np.linalg.norm(np.cross(X[Q[:, 1]] - X[Q[:, 0]], X[Q[:, 2]] - X[Q[:, 0]]), axis=1) / 2; xs = C[pick, 0]; x0 = (a * xs).sum() / a.sum(); I = (a * (xs - x0)**2).sum(); e = (m.B0 + m.B1) / 2e3 - x0
            L[f'3.76 MN on the pin, side {w:+d}'] = F.press(X, S, pick, lambda x: np.outer(1 / a.sum() + (x[:, 0] - x0) * e / I, [0, w * 3.76e6, 0]))
    else:
        import stator_feet as K; s, m = K.body('mount'); X, T, S = K.mesh(s, SIZE, THR, m.D1); tet10.sound(X, T); C, n = F.faces(X, S); L = {}
        for ang, P, nm in ((15, 1.40e6, 'drawn in, 1.40 MN'), (24, 2.19e6, 'drawn out, 2.19 MN')):
            r = np.hypot(C[:, 1], C[:, 2] - 4.78); pick = (np.abs(r - .0555) < .001) & (np.abs(n[:, 0]) < .3); d = np.array([0, 4.8 * math.sin(math.radians(ang)), 4.8 * math.cos(math.radians(ang)) - 4.78]); d /= np.linalg.norm(d); Q = S[pick]; a = np.linalg.norm(np.cross(X[Q[:, 1]] - X[Q[:, 0]], X[Q[:, 2]] - X[Q[:, 0]]), axis=1) / 2; L[nm] = F.press(X, S, pick, lambda x: np.tile(-P * d / a.sum(), (len(x), 1)))
    for k, l in L.items(): print('load', k, l.sum(0).round(-3).tolist(), flush=True)
    an = np.degrees(np.arctan2(X[:, 1], X[:, 2])); fix = np.nonzero((np.abs(np.abs(an) - 45) < .02) | ((X[:, 0] < m.S['mb2'] / 1e3 + .001) & (np.hypot(X[:, 1], X[:, 2]) < 1.692)))[0]
    c = X[T[:, :4]].mean(1); D0, D1 = m.D0 / 1e3, m.D1 / 1e3; h = np.hypot(c[:, 1], c[:, 2]); z = np.zeros(len(T), int); z[c[:, 0] > D1 + .001] = 1           # 0 disc and all else S355, 1 what stands behind the disc S690, 2 ribs and tongues S690 above 50 mm
    if WHICH == 'lock':
        i = np.zeros(len(T), bool)
        for y0, y1 in m.LW: i |= (c[:, 1] > y0 / 1e3 - .003) & (c[:, 1] < y1 / 1e3 + .003)
        z[i & (((c[:, 0] < D0) & (h > 3.79) & (h < 4.474)) | ((c[:, 0] >= D0) & (c[:, 0] <= D1) & (c[:, 2] > 3.965) & (c[:, 2] < 4.512)))] = 2
    return X, T, fix, L, z, m
def main():
    t0 = time.time(); X, T, fix, L, zone, m = model(); import ngsolve as ng; from scipy.sparse import coo_matrix, csr_matrix; ng.SetNumThreads(THR);      # ngsolve only after the mesh: loaded before, it makes gmsh crash
    fy = np.array([325., 690., 650.])[zone] * 1e6 / 1.1; n = 3 * len(X); print(len(X), 'nodes,', f'{time.time()-t0:.0f} s', flush=True)
    A = csr_matrix((n, n))
    for q in np.array_split(np.arange(len(T)), max(1, len(T) // 40000)): K = tet10.stiffness(X[T[q]], E, NU); d = (3 * T[q][:, :, None] + np.arange(3)).reshape(len(q), 30); A = A + coo_matrix((K.ravel(), (np.repeat(d, 30, 1).ravel(), np.tile(d, (1, 30)).ravel())), (n, n)).tocsr()
    free = np.ones(n, bool); free[(3 * fix[:, None] + np.arange(3)).ravel()] = False; ix = np.nonzero(free)[0]; B = A[ix][:, ix].tocoo(); S = ng.la.SparseMatrixd.CreateFromCOO(B.row.tolist(), B.col.tolist(), B.data.tolist(), len(ix), len(ix)); del A, B
    with ng.TaskManager(): inv = S.Inverse(inverse='sparsecholesky')
    print(f'factored, {time.time()-t0:.0f} s', flush=True); f_, u_ = S.CreateColVector(), S.CreateRowVector()
    def back(r): f_.FV().NumPy()[:] = r[ix]; u_.data = inv * f_; o = np.zeros(n); o[ix] = u_.FV().NumPy(); return o
    G = [tet10.dN(X[T], l) for l in tet10.GAUSS]; vol = sum(d for _, d in G) / 24; mu, kap = E / 2 / (1 + NU), E / 3 / (1 - 2 * NU); Hh = E / 100 / (1 - .01); dof = (3 * T[:, :, None] + np.arange(3)).reshape(-1)
    def inner(u, ep, pe):
        """inner forces, with new plastic strains and their sum, for a displacement"""
        U = u.reshape(-1, 3)[T]; R = np.zeros((len(T), 10, 3)); e2, p2 = np.empty_like(ep), np.empty_like(pe)
        for k, (D, d) in enumerate(G):
            g = np.einsum('eai,eaj->eij', D, U); e = (g + g.transpose(0, 2, 1)) / 2; tr = np.trace(e, axis1=1, axis2=2)[:, None, None] * np.eye(3); s = 2 * mu * (e - tr / 3 - ep[k]); x = s - 2 / 3 * Hh * ep[k] if CYC else s; q = np.sqrt(1.5 * np.einsum('eij,eij->e', x, x)); dp = np.maximum(q - fy - (0 if CYC else Hh * pe[k]), 0) / (3 * mu + Hh); N = 1.5 * x / np.maximum(q, 1.)[:, None, None]
            s = s - 2 * mu * dp[:, None, None] * N; e2[k] = ep[k] + dp[:, None, None] * N; p2[k] = pe[k] + dp; R += np.einsum('e,eij,eaj->eai', d / 24, s + kap * tr, D)
        return np.bincount(dof, R.ravel(), minlength=n), e2, p2
    out = {}
    for nm, P in L.items():
        P = P.ravel(); u = np.zeros(n); ep = np.zeros((4, len(T), 3, 3)); pe = np.zeros((4, len(T))); full = np.linalg.norm(P[ix]); rows = out[nm] = []; u1 = back(P)
        for i, a in enumerate(STEPS):
            u = u + (a - (STEPS[i-1] if i else 0)) * u1; H = []; ok = False
            for it in range(400):                                        # stiffness of the unyielded body throughout, steps mixed after Anderson
                fi, e2, p2 = inner(u, ep, pe); r = a * P - fi; r[~free] = 0; err = np.linalg.norm(r) / full / max(a, .3)
                if err < 2e-3: ok = True; break
                g = back(r); H.append((u.copy(), g)); H = H[-9:]; u = u + g
                if len(H) > 1: dU = np.array([H[j+1][0] - H[j][0] for j in range(len(H) - 1)]).T; dG = np.array([H[j+1][1] - H[j][1] for j in range(len(H) - 1)]).T; w = np.linalg.lstsq(dG, g, rcond=1e-8)[0]; u = u - (dU + dG) @ w
            m_ = p2.mean(0); mv = float(np.linalg.norm(u.reshape(-1, 3), axis=1).max() * 1e3); o = dict(load=round(a, 4), **({'MN': round(a * 3.76, 2)} if WHICH == 'lock' else {}), balance=bool(ok), left=round(float(err), 5), rounds=it + 1, moves_mm=round(mv, 3))
            for k, z in enumerate(('disc, S355', 'behind the disc, S690', 'ribs, S690')):
                q = zone == k
                if q.any(): j = np.nonzero(q)[0][np.argmax(m_[q])]; o[z] = dict(strain_pct=round(float(m_[j]) * 100, 2), at=X[T[j, :4]].mean(0).round(2).tolist(), pct_10cm3=round(float((lambda w, v: w[min(np.searchsorted(np.cumsum(v), 10e-6), len(w) - 1)])(m_[q][np.argsort(-m_[q])], vol[q][np.argsort(-m_[q])])) * 100, 2), **{f'cm3_over_{c}pct': round(float(vol[q & (m_ > c / 100)].sum() * 1e6)) for c in (.2, 1, 5)})
            if WHICH == 'beam': o.update(bent(X, u, a))
            if WHICH == 'lock': o.update(bore(X, u, m))
            if CYC: d_ = m_ - pe.mean(0); q = np.argsort(-d_); o.update(adds_pct=round(float(d_.max()) * 100, 4), adds_10cm3_pct=round(float(d_[q][min(np.searchsorted(np.cumsum(vol[q]), 10e-6), len(q) - 1)]) * 100, 4), yielding_cm3=round(float(vol[d_ > 1e-5].sum() * 1e6), 1))
            rows.append(o); print(nm, json.dumps(o), f'{time.time()-t0:.0f} s', flush=True)
            if not ok: print('   no balance found at this load', flush=True); break
            ep, pe = e2, p2
        if WHICH == 'lock' and not CYC and len(rows) > 6: g = lambda i, j: (rows[j]['moves_mm'] - (rows[i]['moves_mm'] if i >= 0 else 0)) / (rows[j]['MN'] - (rows[i]['MN'] if i >= 0 else 0)); r = rows[6]; st = [r[z] for z in r if isinstance(r[z], dict)]; print('RULE at 3.0 MN,', nm, ': balance', r['balance'], '; gives', round(g(5, 6) / g(-1, 2), 2), 'times as much for a MN as up to 1.81 (3); narrower', r['narrower_mm'], '(0.6); strain 10 cm3', max(z['pct_10cm3'] for z in st), '(2.5), element', max(z['strain_pct'] for z in st), '(5)', flush=True)
    (HERE.parent / ('work/fe' if (HERE.parent / 'work/fe').exists() else 'work') / f'plastic_{WHICH}_{SIZE:.0f}{"".join(EXTRA).replace("=", "")}{f"cycles{CYC}" if CYC else ""}.json').write_text(json.dumps(out, indent=1)); print('ALL DONE', flush=True)
main()
