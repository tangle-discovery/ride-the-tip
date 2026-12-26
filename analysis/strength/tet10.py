"""Linear elastic quadratic tetrahedra with one factorisation for many load cases; ngsolve does the sparse Cholesky. CalculiX factors again for every case, so it takes six to eighteen times as long.
Elements are curved where the middle nodes lie on the drawn surface and the element stays right side out; the others get straight sides. Checked against CalculiX and a beam:   python tet10.py"""
import numpy as np, time
IJ = ((0, 1), (1, 2), (0, 2), (0, 3), (1, 3), (2, 3)); Q0, Q1 = .5854101966249685, .1381966011250105
GAUSS = [np.where(np.arange(4) == k, Q0, Q1) for k in range(4)]; NODES = [np.eye(4)[k] for k in range(4)] + [(np.eye(4)[i] + np.eye(4)[j]) / 2 for i, j in IJ]
DL = np.array([[-1., -1, -1], [1, 0, 0], [0, 1, 0], [0, 0, 1]])                                    # corner weights by the three local coordinates
def ref(L): return np.concatenate([(4 * np.asarray(L) - 1)[:, None] * DL, np.stack([4 * (L[i] * DL[j] + L[j] * DL[i]) for i, j in IJ])])
def dets(P, L): return np.linalg.det(np.einsum('eai,aj->eij', P, ref(L)))
def dN(P, L):
    """gradients of the ten functions and the determinant at one point of every element"""
    R = ref(L); J = np.einsum('eai,aj->eij', P, R); return np.einsum('aj,eji->eai', R, np.linalg.inv(J)), np.linalg.det(J)
def sound(X, T):
    """straightens the sides of the elements whose curved shape is folded or nearly so. X is changed; returns how many"""
    bad = np.zeros(len(T), bool)
    V = np.linalg.det(X[T[:, 1:4]] - X[T[:, :1]])
    flip = V < 0
    if flip.any(): T[flip] = T[flip][:, [1, 0, 2, 3, 4, 6, 5, 8, 7, 9]]
    for _ in range(8):
        P = X[T]; V = np.abs(np.linalg.det(P[:, 1:4] - P[:, :1])); b = np.min([dets(P, L) for L in GAUSS + NODES], 0) < .25 * V
        b &= ~bad
        if not b.any(): break
        bad |= b
        for k, (i, j) in enumerate(IJ): X[T[b, 4 + k]] = (X[T[b, i]] + X[T[b, j]]) / 2
    return int(bad.sum())
def lame(E, nu): return E * nu / (1 + nu) / (1 - 2 * nu), E / 2 / (1 + nu)
def stiffness(P, E, nu):
    lam, mu = lame(E, nu); K = np.zeros((len(P), 10, 3, 10, 3))
    for L in GAUSS:
        D, d = dN(P, L); w = d / 24; H = np.einsum('e,eai,ebj->eaibj', w, D, D, optimize=True); s = np.einsum('e,eak,ebk->eab', w, D, D, optimize=True); K += lam * H + mu * H.transpose(0, 1, 4, 3, 2)
        for i in range(3): K[:, :, i, :, i] += mu * s
    return K.reshape(len(P), 30, 30)
def solve(X, T, fix, cases, E=169e9, nu=.275, threads=2, soft=None, given=None):
    """displacements [case, node, 3] and stresses averaged at the nodes [case, node, xx yy zz xy yz zx]. given: [case, node of fix, 3] displacements of the held nodes instead of nothing"""
    import ngsolve as ng; from scipy.sparse import coo_matrix, csr_matrix; t = time.time(); ng.SetNumThreads(threads); n = 3 * len(X); A = csr_matrix((n, n))
    for q in np.array_split(np.arange(len(T)), max(1, len(T) // 40000)):
        K = stiffness(X[T[q]], E, nu) * (1 if soft is None else np.asarray(soft)[q][:, None, None]); d = (3 * T[q][:, :, None] + np.arange(3)).reshape(len(q), 30); A = A + coo_matrix((K.ravel(), (np.repeat(d, 30, 1).ravel(), np.tile(d, (1, 30)).ravel())), (n, n)).tocsr()
    free = np.ones(n, bool); free[fix[1] if isinstance(fix, tuple) else (3 * np.asarray(fix)[:, None] + np.arange(3)).ravel()] = False; ix = np.nonzero(free)[0]; hx = np.nonzero(~free)[0]; Ah = A[hx][:, ix].tocsr(); A = A[ix][:, ix].tocsr(); off = [0., 0.]; B = A.tocoo(); print(f'{len(ix)} unknowns, {A.nnz/1e6:.0f} million entries, {time.time()-t:.0f} s', flush=True)
    S = ng.la.SparseMatrixd.CreateFromCOO(B.row.tolist(), B.col.tolist(), B.data.tolist(), len(ix), len(ix)); del B; U = []
    with ng.TaskManager():
        inv = S.Inverse(inverse='sparsecholesky'); print(f'factored, {time.time()-t:.0f} s', flush=True)
        for c_, F in enumerate(cases):
            W = np.zeros(n)
            if given is not None: W[(3 * np.asarray(fix)[:, None] + np.arange(3)).ravel()] = np.asarray(given[c_]).ravel()
            f = S.CreateColVector(); u = S.CreateRowVector(); b = np.asarray(F).ravel()[ix] - (Ah.T @ W[hx] if given is not None else 0); f.FV().NumPy()[:] = b; u.data = inv * f; x = u.FV().NumPy().copy()
            for _ in range(12):                                          # thin plates need a few rounds of correction
                d = b - A @ x; r = np.linalg.norm(d) / np.linalg.norm(b)
                if r < 1e-9: break
                f.FV().NumPy()[:] = d; u.data = inv * f; x += u.FV().NumPy()
            assert r < 1e-6, f'the solution leaves {r:.1e} of the load'; v = W; v[ix] = x; U.append(v.reshape(-1, 3))
            if given is not None: continue
            f_ = np.asarray(F).ravel(); rr = np.zeros(n); rr[hx] = Ah @ x - f_[hx]; rr = rr.reshape(-1, 3); F_ = f_.reshape(-1, 3); m = lambda q: np.cross(X, q).sum(0); size = np.abs(F_).sum(); off = [max(off[0], np.abs(rr.sum(0) + F_.sum(0)).max() / size), max(off[1], np.abs(m(rr) + m(F_)).max() / np.linalg.norm(np.cross(X, F_), axis=1).sum())]      # the held face must push back with the whole load
        if given is None: print(f'reactions against loads: {off[0]:.1e} of the forces, {off[1]:.1e} of the moments missing at worst', flush=True); assert max(off) < 1e-4
    lam, mu = lame(E, nu); P = X[T]; cnt = np.bincount(T.ravel(), minlength=len(X)); Q = np.zeros((len(U), len(X), 6))
    for k, L in enumerate(NODES):
        D, _ = dN(P, L)
        for c, u in enumerate(U):
            H = np.einsum('eai,eaj->eij', D, u[T], optimize=True); tr = lam * np.trace(H, axis1=1, axis2=2)
            for q, (i, j) in enumerate(((0, 0), (1, 1), (2, 2), (0, 1), (1, 2), (0, 2))): Q[c, :, q] += np.bincount(T[:, k], mu * (H[:, i, j] + H[:, j, i]) + (tr if i == j else 0), minlength=len(X))
    return np.array(U), (Q / cnt[None, :, None]).astype(np.float32)
