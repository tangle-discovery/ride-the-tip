"""How far are two bodies apart? Exact distance between two triangle surfaces, by trees of boxes, compiled (numba). Used by crew/fit.py. python crew/near.py tests itself."""
import numpy as np, numba as nb
LEAF = 6
@nb.njit(cache=True)
def tree(T):
    """T n x 3 x 3 -> order of the triangles, boxes, for each node: first child (second is +1) or -1, first triangle, count"""
    n = len(T); o = np.arange(n); c = np.empty((n, 3)); m = max(1, 4*(n//LEAF)+8); box = np.empty((m, 6), np.float32); kid = np.full(m, -1, np.int32); a = np.zeros(m, np.int32); k = np.zeros(m, np.int32); top = 1; k[0] = n
    for i in range(n):
        for x in range(3): c[i, x] = (T[i, 0, x]+T[i, 1, x]+T[i, 2, x])/3
    q = 0
    while q < top:
        s, e = a[q], a[q]+k[q]
        for x in range(3):
            lo, hi = np.inf, -np.inf
            for i in range(s, e):
                for v in range(3): w = T[o[i], v, x]; lo = min(lo, w); hi = max(hi, w)
            box[q, x] = np.nextafter(np.float32(lo), np.float32(-np.inf)); box[q, x+3] = np.nextafter(np.float32(hi), np.float32(np.inf))
        if k[q] > LEAF:
            w, ax = -1., 0
            for x in range(3):
                lo, hi = np.inf, -np.inf
                for i in range(s, e): lo = min(lo, c[o[i], x]); hi = max(hi, c[o[i], x])
                if hi-lo > w: w, ax = hi-lo, x
            sub = o[s:e]; sub[:] = sub[np.argsort(c[sub, ax])]; h = k[q]//2; kid[q] = top; a[top] = s; k[top] = h; a[top+1] = s+h; k[top+1] = k[q]-h; top += 2
        q += 1
    return o, box[:top], kid[:top], a[:top], k[:top]
@nb.njit(cache=True, inline='always')
def _seg(p, q, r, s):
    """squared distance of two segments"""
    ux, uy, uz = q[0]-p[0], q[1]-p[1], q[2]-p[2]; vx, vy, vz = s[0]-r[0], s[1]-r[1], s[2]-r[2]; wx, wy, wz = p[0]-r[0], p[1]-r[1], p[2]-r[2]
    a = ux*ux+uy*uy+uz*uz; b = ux*vx+uy*vy+uz*vz; c = vx*vx+vy*vy+vz*vz; d = ux*wx+uy*wy+uz*wz; e = vx*wx+vy*wy+vz*wz; D = a*c-b*b
    if a < 1e-14: S = 0.; t = min(max(e/c, 0.), 1.) if c > 1e-14 else 0.
    elif c < 1e-14: t = 0.; S = min(max(-d/a, 0.), 1.)
    else:
        S = min(max((b*e-c*d)/D, 0.), 1.) if D > 1e-12*a*c else 0.; t = (b*S+e)/c
        if t < 0: t = 0.; S = min(max(-d/a, 0.), 1.)
        elif t > 1: t = 1.; S = min(max((b-d)/a, 0.), 1.)
    x, y, z = wx+S*ux-t*vx, wy+S*uy-t*vy, wz+S*uz-t*vz; return x*x+y*y+z*z
@nb.njit(cache=True, inline='always')
def _plane(T, N):
    ax, ay, az = T[1, 0]-T[0, 0], T[1, 1]-T[0, 1], T[1, 2]-T[0, 2]; bx, by, bz = T[2, 0]-T[0, 0], T[2, 1]-T[0, 1], T[2, 2]-T[0, 2]
    N[0] = ay*bz-az*by; N[1] = az*bx-ax*bz; N[2] = ax*by-ay*bx; l = np.sqrt(N[0]**2+N[1]**2+N[2]**2)
    if l > 1e-9: N[0] /= l; N[1] /= l; N[2] /= l
    return l > 1e-9
@nb.njit(cache=True, inline='always')
def _over(x, y, z, T, N):
    """does the foot of the point on the plane lie in the triangle?"""
    for e in range(3):
        f = (e+1) % 3; ex, ey, ez = T[f, 0]-T[e, 0], T[f, 1]-T[e, 1], T[f, 2]-T[e, 2]; px, py, pz = x-T[e, 0], y-T[e, 1], z-T[e, 2]
        if N[0]*(ey*pz-ez*py)+N[1]*(ez*px-ex*pz)+N[2]*(ex*py-ey*px) < 0: return False
    return True
@nb.njit(cache=True)
def tritri(A, B, N, M, best):
    """squared distance of two triangles, 0 when they cross"""
    for X, Y, K in ((A, B, M), (B, A, N)):                       # corners and edges of X against the face Y
        if not _plane(Y, K): continue
        d0 = K[0]*(X[0, 0]-Y[0, 0])+K[1]*(X[0, 1]-Y[0, 1])+K[2]*(X[0, 2]-Y[0, 2]); d1 = K[0]*(X[1, 0]-Y[0, 0])+K[1]*(X[1, 1]-Y[0, 1])+K[2]*(X[1, 2]-Y[0, 2]); d2 = K[0]*(X[2, 0]-Y[0, 0])+K[1]*(X[2, 1]-Y[0, 1])+K[2]*(X[2, 2]-Y[0, 2]); d = (d0, d1, d2)
        lo = min(abs(d0), abs(d1), abs(d2)); same = (d0 > 0) == (d1 > 0) and (d1 > 0) == (d2 > 0)
        if same and lo*lo >= best: return best
        for v in range(3):
            if d[v]*d[v] < best and _over(X[v, 0], X[v, 1], X[v, 2], Y, K): best = d[v]*d[v]
            w = (v+1) % 3
            if (d[v] > 0) != (d[w] > 0):
                t = d[v]/(d[v]-d[w])
                if _over(X[v, 0]+t*(X[w, 0]-X[v, 0]), X[v, 1]+t*(X[w, 1]-X[v, 1]), X[v, 2]+t*(X[w, 2]-X[v, 2]), Y, K): return 0.
    for e in range(3):
        for f in range(3): best = min(best, _seg(A[e], A[(e+1) % 3], B[f], B[(f+1) % 3]))
    return best
@nb.njit(cache=True, inline='always')
def _bound(a, b, R, t):
    """a lower bound of the squared distance of box a and the turned box b; from both sides"""
    s = 0.; u = 0.; w0 = 0.; w1 = 0.; w2 = 0.
    for i in range(3):
        m = t[i]; h = 0.
        for j in range(3): m += R[i, j]*(b[j]+b[j+3])/2; h += abs(R[i, j])*(b[j+3]-b[j])/2
        d = max(a[i]-(m+h), (m-h)-a[i+3], 0.); s += d*d; e = (a[i]+a[i+3])/2-t[i]; w0 += R[i, 0]*e; w1 += R[i, 1]*e; w2 += R[i, 2]*e
    for j in range(3):
        m = w0 if j == 0 else w1 if j == 1 else w2; h = 0.
        for i in range(3): h += abs(R[i, j])*(a[i+3]-a[i])/2
        d = max(b[j]-(m+h), (m-h)-b[j+3], 0.); u += d*d
    return max(s, u)
@nb.njit(cache=True)
def inside(T, box, kid, a, k, p):
    """is the point inside the closed surface? a ray in a crooked direction, crossings counted with their sign"""
    D = (.5377, .2718, .7981); st = np.empty(128, np.int32); st[0] = 0; n = 1; w = 0
    while n:
        n -= 1; q = st[n]; lo, hi = 0., 1e30
        for x in range(3):
            u, v = (box[q, x]-p[x])/D[x], (box[q, x+3]-p[x])/D[x]; lo = max(lo, u); hi = min(hi, v)
        if lo > hi: continue
        if kid[q] >= 0: st[n] = kid[q]; st[n+1] = kid[q]+1; n += 2; continue
        for i in range(a[q], a[q]+k[q]):
            t = T[i]; e1x, e1y, e1z = t[1, 0]-t[0, 0], t[1, 1]-t[0, 1], t[1, 2]-t[0, 2]; e2x, e2y, e2z = t[2, 0]-t[0, 0], t[2, 1]-t[0, 1], t[2, 2]-t[0, 2]; hx, hy, hz = D[1]*e2z-D[2]*e2y, D[2]*e2x-D[0]*e2z, D[0]*e2y-D[1]*e2x; det = e1x*hx+e1y*hy+e1z*hz
            if abs(det) < 1e-12: continue
            sx, sy, sz = p[0]-t[0, 0], p[1]-t[0, 1], p[2]-t[0, 2]; u = (sx*hx+sy*hy+sz*hz)/det
            if u < 0 or u > 1: continue
            qx, qy, qz = sy*e1z-sz*e1y, sz*e1x-sx*e1z, sx*e1y-sy*e1x; v = (D[0]*qx+D[1]*qy+D[2]*qz)/det
            if v < 0 or u+v > 1: continue
            if (e2x*qx+e2y*qy+e2z*qz)/det > 0: w += 1 if det > 0 else -1
    return w != 0
@nb.njit(cache=True)
def apart(TA, bA, kA, aA, cA, TB, bB, kB, aB, cB, R, t, far):
    """(distance, up to far; whether one lies wholly in the other)"""
    best = far*far; st = np.empty((512, 2), np.int32); st[0, 0] = 0; st[0, 1] = 0; n = 1; Q = np.empty((LEAF, 3, 3)); A = np.empty((3, 3)); N = np.empty(3); M = np.empty(3)
    while n:
        n -= 1; p, q = st[n, 0], st[n, 1]
        if _bound(bA[p], bB[q], R, t) >= best: continue
        if kA[p] < 0 and kB[q] < 0:
            for j in range(cB[q]):
                for v in range(3):
                    for x in range(3): Q[j, v, x] = R[x, 0]*TB[aB[q]+j, v, 0]+R[x, 1]*TB[aB[q]+j, v, 1]+R[x, 2]*TB[aB[q]+j, v, 2]+t[x]
            for i in range(aA[p], aA[p]+cA[p]):
                A[:] = TA[i]
                for j in range(cB[q]):
                    best = tritri(A, Q[j], N, M, best)
                    if best < 1e-4: return np.sqrt(best), False
            continue
        if kB[q] < 0 or (kA[p] >= 0 and cA[p] >= cB[q]): st[n, 0] = kA[p]; st[n, 1] = q; st[n+1, 0] = kA[p]+1; st[n+1, 1] = q
        else: st[n, 0] = p; st[n, 1] = kB[q]; st[n+1, 0] = p; st[n+1, 1] = kB[q]+1
        n += 2
    v = np.empty(3)
    for x in range(3): v[x] = R[x, 0]*TB[0, 0, 0]+R[x, 1]*TB[0, 0, 1]+R[x, 2]*TB[0, 0, 2]+t[x]
    if inside(TA, bA, kA, aA, cA, v): return np.sqrt(best), True
    for x in range(3): v[x] = R[0, x]*(TA[0, 0, 0]-t[0])+R[1, x]*(TA[0, 0, 1]-t[1])+R[2, x]*(TA[0, 0, 2]-t[2])
    return np.sqrt(best), inside(TB, bB, kB, aB, cB, v)
@nb.njit(cache=True, parallel=True)
def many(T, box, kid, a, k, ft, fn, I, J, R, t, far):
    """ft, fn: where the triangles and the nodes of each body begin"""
    n = len(I); d = np.empty(n, np.float32); c = np.zeros(n, np.bool_)
    for x in nb.prange(n):
        i, j = I[x], J[x]; p, q = slice(fn[i], fn[i+1]), slice(fn[j], fn[j+1])
        d[x], c[x] = apart(T[ft[i]:ft[i+1]], box[p], kid[p], a[p], k[p], T[ft[j]:ft[j+1]], box[q], kid[q], a[q], k[q], R[x], t[x], far)
    return d, c
class Set:
    """bodies as [(V, F)], or as prepare() gives them"""
    def __init__(s, bodies):
        P = [prepare(*b) if len(b) == 2 else b for b in bodies]; s.ft = np.r_[0, np.cumsum([len(p[0]) for p in P])]; s.fn = np.r_[0, np.cumsum([len(p[1]) for p in P])]; s.T, s.box, s.kid, s.a, s.k = [np.concatenate([p[x] for p in P]) for x in range(5)]
    def ask(s, I, J, R, t, far): return many(s.T, s.box, s.kid, s.a, s.k, s.ft, s.fn, np.asarray(I, np.int64), np.asarray(J, np.int64), np.ascontiguousarray(R, np.float64), np.ascontiguousarray(t, np.float64), float(far))
def prepare(V, F): T = V[F].astype(np.float32); o, box, kid, a, k = tree(T); return T[o], box, kid, a, k
if __name__ == '__main__':
    import trimesh, manifold3d as m3
    r = np.random.default_rng(int((__import__("sys").argv+[3])[1])); S = [trimesh.creation.box((40, 60, 9)), trimesh.creation.cylinder(12, 80, sections=24), trimesh.creation.icosphere(2, 25), trimesh.creation.annulus(20, 30, 15), trimesh.creation.box((4, 5, 6))]; W = Set([(m.vertices, m.faces) for m in S]); n = 3000
    I, J = r.integers(0, 5, n), r.integers(0, 5, n); R = np.array([trimesh.transformations.random_rotation_matrix(r.random(3))[:3, :3] for _ in range(n)]); t = r.normal(0, 28, (n, 3)); t[:200] *= .1; d, c = W.ask(I, J, R, t, 5.); bad = 0
    X = [m3.Manifold(m3.Mesh64(np.asarray(m.vertices, float), np.asarray(m.faces, np.uint64))) for m in S]
    for x in range(n):
        q = X[J[x]].transform(np.c_[R[x], t[x]]); v = (X[I[x]] ^ q).volume(); g = X[I[x]].min_gap(q, 5.) if v < 1e-6 else 0.
        if (v > 1e-3 and not (d[x] < .011 or c[x])) or (v < 1e-3 and (c[x] or abs(g-d[x]) > .02) and not (v > 0 and d[x] < .02)): bad += 1; print('  ', I[x], J[x], f'shared volume {v:.4g}, gap there {g:.4f}, here {d[x]:.4f} {c[x]}')
    print(n, 'random places,', int((d < .011).sum()), 'touch,', int(c.sum()), 'one in the other; disagree with the other kernel:', bad); raise SystemExit(bool(bad))
