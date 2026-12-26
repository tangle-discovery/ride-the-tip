"""The swept test of pieces on their solids, and the reader of the pieces. Used by order_check.py (which explains the method) and order.py. Kept in a file of its own so that its compiled form stays valid when the others change."""
import os, sys, json, time, pathlib, fnmatch, collections, hashlib, pickle, math, re
for _k in ('OMP_NUM_THREADS', 'NUMBA_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ.setdefault(_k, '1')
CACHE = pathlib.Path(os.environ.get('ORDER_DIR', os.path.expanduser('~/scratch/order'))); os.environ.setdefault('NUMBA_CACHE_DIR', str(CACHE/'numba'))
import numpy as np, numba as nb
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); OUT = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))); MOD = OUT/'mod'; TOOLS = OUT/'tools/mod'      # tools that come and go again are drawn apart from the machine
# ---- tolerances, mm. A mesh is off a round face by TOL (small, over 300 mm, over 5 m)
TOL = (.5, 2., 2.5)
PATCH = (1.6, 4., 5.)          # narrowest patch that can be told, by the larger of the two pieces: rays stand PATCH/2 apart, three in a row must strike. Always found: from 1.5 x PATCH
EPS = (.5, 2., 2.5)            # how deep along the way it must be struck
RAYS = 250_000                 # rays for one pair at most; where two pieces face each other over more than 1 m the rays stand wider: 10 m x 10 m 20 mm apart, narrowest patch 40 mm
BITE = (.08, .4)               # a screw of diameter D may bite .08 D + .4 mm sideways: M16 1.7, M48 4.2, M72 6.2 (thread depth .61 x pitch: 1.2, 3.1, 3.7, and the facets)
VERSION = 9                    # of the engine; answers of another one are not used
INF = 1e9
T0 = time.time(); say = lambda *a: print(f'{time.time()-T0:5.0f} s', *a, flush=True)
J = lambda f: nb.njit(cache=True, fastmath=False)(f)

# ======================================================================== the engine
@J
def _tri(V, F, k, M, s, P):
    """corners of triangle k as the rays see them"""
    for c in range(3):
        v = F[k, c]; x, y, z = V[v, 0], V[v, 1], V[v, 2]
        for q in range(3): P[c, q] = M[q, 0]*x+M[q, 1]*y+M[q, 2]*z+s[q]
@J
def _rays(V, F, M, s, leaf, use, u0, v0, h, nu, nv, near, far, want, who, ray, zz, sg, n, full):
    """the triangles of the leaves in use on the grid of rays. full = 0: lowest and highest material on every ray. full = 1: for the wanted rays every place where one goes in (+1) or out (-1).
    Half-open edges, both triangles at an edge cut it at the same number: no ray slips through or is struck twice"""
    P = np.empty((3, 3)); c_ = 0; u1 = u0+h*(nu-1); v1 = v0+h*(nv-1)
    for l in range(len(use)):
        if not use[l]: continue
        for k in range(leaf[l], leaf[l+1]):
            _tri(V, F, k, M, s, P); y0, y1, y2 = P[0, 1], P[1, 1], P[2, 1]; lo = min(y0, y1, y2); hi = max(y0, y1, y2)
            if hi < v0 or lo > v1: continue
            x0, x1, x2 = P[0, 0], P[1, 0], P[2, 0]
            if max(x0, x1, x2) < u0 or min(x0, x1, x2) > u1: continue
            r0 = max(0, math.ceil((lo-v0)/h)); r1 = min(nv-1, math.ceil((hi-v0)/h)-1)
            if r1 < r0: continue
            z0, z1, z2 = P[0, 2], P[1, 2], P[2, 2]; A = (x1-x0)*(y2-y0)-(y1-y0)*(x2-x0)
            if A == 0: continue
            gx = ((z1-z0)*(y2-y0)-(z2-z0)*(y1-y0))/A; gy = ((z2-z0)*(x1-x0)-(z1-z0)*(x2-x0))/A; zl = min(z0, z1, z2); zh = max(z0, z1, z2); e = 1 if A < 0 else -1
            for r in range(r0, r1+1):
                y = v0+r*h; xa = 1e30; xb = -1e30
                for p in range(3):
                    q = p+1 if p < 2 else 0; a, b = p, q
                    if P[p, 1] > P[q, 1] or (P[p, 1] == P[q, 1] and F[k, p] > F[k, q]): a, b = q, p
                    if P[a, 1] <= y < P[b, 1]:
                        x = P[a, 0]+(y-P[a, 1])/(P[b, 1]-P[a, 1])*(P[b, 0]-P[a, 0]); xa = min(xa, x); xb = max(xb, x)
                if xb < xa: continue
                c0 = max(0, math.ceil((xa-u0)/h)); c1 = min(nu-1, math.ceil((xb-u0)/h)-1); m = r*nu
                if full == 0:
                    z = z0+gx*(u0+c0*h-x0)+gy*(y-y0); g = gx*h
                    for i in range(c0, c1+1):
                        t = np.float32(min(max(z+g*(i-c0), zl), zh))
                        if t < near[m+i]: near[m+i] = t
                        if t > far[m+i]: far[m+i] = t
                    c_ += max(0, c1-c0+1)
                else:
                    for i in range(c0, c1+1):
                        if not want[m+i]: continue
                        if n < len(ray): z = z0+gx*(u0+i*h-x0)+gy*(y-y0); ray[n] = (m+i)*2+who; zz[n] = min(max(z, zl), zh); sg[n] = e
                        n += 1
    return n if full else c_
@J
def _patch(H, nu, nv, k):
    """is there a k by k block of struck rays"""
    if nu < k or nv < k: return False
    # largest square ending here
    S = np.zeros(nu, np.int32)
    for r in range(nv):
        d = 0
        for i in range(nu):
            t = S[i]
            if H[r*nu+i]: S[i] = 1+min(d, S[i], S[i-1] if i else 0)
            else: S[i] = 0
            if S[i] >= k: return True
            d = t
    return False
@J
def _left(A, na, B, nb_, eps, L, swap):
    """B without what it shares with A: is it still struck when A moves by L (swap: when B moves)"""
    for y in range(nb_):
        lo = B[y, 0]; x = 0
        while lo < B[y, 1]:
            hi = B[y, 1]; nx = 1e30                          # next stretch of B that lies outside A
            for x in range(na):
                if A[x, 0] <= lo < A[x, 1]: nx = A[x, 1]
            if nx < 1e30: lo = nx; continue
            for x in range(na):
                if lo < A[x, 0] < hi: hi = A[x, 0]
            whole = lo == B[y, 0] and hi == B[y, 1]          # nothing was cut off it: it counts however thin it is. A sheet or a bead thinner than eps was once called shared space 27 mm away from its neighbour
            for x in range(na):
                if not swap and hi > A[x, 0]+eps and lo < A[x, 1]+L-eps and (whole or hi-lo > eps): return True
                if swap and A[x, 1] > lo+eps and A[x, 0] < hi+L-eps and (whole or hi-lo > eps): return True
            lo = hi
    return False
@J
def _boxes(lc, lh, M, s, lo, hi):
    for l in range(len(lc)):
        for q in range(3): c = M[q, 0]*lc[l, 0]+M[q, 1]*lc[l, 1]+M[q, 2]*lc[l, 2]+s[q]; e = abs(M[q, 0])*lh[l, 0]+abs(M[q, 1])*lh[l, 1]+abs(M[q, 2])*lh[l, 2]; lo[l, q] = c-e; hi[l, q] = c+e
@J
def pair(Vi, Fi, li, ci, hi_, Vj, Fj, lj_, cj, hj_, R, t, d, L, w, eps, rest_ok, info):
    """piece i moves along d (its own frame) by L; j stands at R, t in the frame of i. 0 free, 1 only where they share space already, 2 struck. info: rays struck, area, place across the way, how far off, ray distance.
    li, ci, hi_: the leaves of i, bundles of up to 24 neighbouring triangles with their boxes; only leaves that can meet are looked at"""
    a = 0 if abs(d[0]) <= abs(d[1]) and abs(d[0]) <= abs(d[2]) else (1 if abs(d[1]) <= abs(d[2]) else 2); e = np.zeros(3); e[a] = 1.; u = e-d*d[a]; u /= math.sqrt(u[0]**2+u[1]**2+u[2]**2); v = np.array([d[1]*u[2]-d[2]*u[1], d[2]*u[0]-d[0]*u[2], d[0]*u[1]-d[1]*u[0]])
    B = np.empty((3, 3)); B[0] = u; B[1] = v; B[2] = d; M = np.empty((3, 3)); s = np.empty(3); O = np.zeros(3)
    for q in range(3):
        s[q] = B[q, 0]*t[0]+B[q, 1]*t[1]+B[q, 2]*t[2]
        for p in range(3): M[q, p] = B[q, 0]*R[0, p]+B[q, 1]*R[1, p]+B[q, 2]*R[2, p]
    ni, nj = len(ci), len(cj); al = np.empty((ni, 3)); ah = np.empty((ni, 3)); bl = np.empty((nj, 3)); bh = np.empty((nj, 3)); _boxes(ci, hi_, B, O, al, ah); _boxes(cj, hj_, M, s, bl, bh); lo = np.full(3, 1e30); hi = np.full(3, -1e30)
    for l in range(ni):
        for q in range(3): lo[q] = min(lo[q], al[l, q]); hi[q] = max(hi[q], ah[l, q])
    ui = np.zeros(ni, np.uint8); uj = np.zeros(nj, np.uint8); ua = va = 1e30; ub = vb = -1e30
    for y in range(nj):
        if bh[y, 0] <= lo[0] or bl[y, 0] >= hi[0] or bh[y, 1] <= lo[1] or bl[y, 1] >= hi[1] or bh[y, 2] <= lo[2]+eps or bl[y, 2] >= hi[2]+L-eps: continue
        for x in range(ni):
            if bh[y, 0] <= al[x, 0] or bl[y, 0] >= ah[x, 0] or bh[y, 1] <= al[x, 1] or bl[y, 1] >= ah[x, 1] or bh[y, 2] <= al[x, 2]+eps: continue
            ui[x] = 1; uj[y] = 1; ua = min(ua, max(al[x, 0], bl[y, 0])); ub = max(ub, min(ah[x, 0], bh[y, 0])); va = min(va, max(al[x, 1], bl[y, 1])); vb = max(vb, min(ah[x, 1], bh[y, 1]))
    if ub-ua <= w or vb-va <= w: return 0
    h = max(w/2, math.sqrt((ub-ua)*(vb-va)/RAYS)); u0 = ua+h*.3171; v0 = va+h*.4537; nu = int((ub-u0)/h)+1; nv = int((vb-v0)/h)+1
    if nu < 3 or nv < 3: return 0
    if L < INF:                                          # a leg that ends: all of both that lies over these rays counts
        for x in range(ni): ui[x] = ah[x, 0] >= ua and al[x, 0] <= ub and ah[x, 1] >= va and al[x, 1] <= vb
        for y in range(nj): uj[y] = bh[y, 0] >= ua and bl[y, 0] <= ub and bh[y, 1] >= va and bl[y, 1] <= vb
    N = nu*nv; an = np.full(N, np.float32(np.inf), np.float32); af = np.full(N, np.float32(-np.inf), np.float32); bn = an.copy(); bf = af.copy(); w0 = np.empty(0, np.uint8); r_ = np.empty(0, np.int64); z_ = np.empty(0); s_ = np.empty(0, np.int8)
    if _rays(Vi, Fi, B, O, li, ui, u0, v0, h, nu, nv, an, af, w0, 0, r_, z_, s_, 0, 0) == 0: return 0
    if _rays(Vj, Fj, M, s, lj_, uj, u0, v0, h, nu, nv, bn, bf, w0, 0, r_, z_, s_, 0, 0) == 0: return 0
    H = np.zeros(N, np.uint8); c = 0
    for m in range(N):
        if bf[m] > an[m]+eps and bn[m] < af[m]+L-eps: H[m] = 1; c += 1
    if c < 9 or not _patch(H, nu, nv, 3): return 0
    if not rest_ok and L >= INF: _where(H, bn, bf, an, info, u0, v0, h, nu); return 2
    # rays on which all of j lies ahead of all of i: struck for certain, and nothing is shared
    K = np.zeros(N, np.uint8); k = 0
    for m in range(N):
        if H[m] and bn[m] >= af[m]-.05 and bn[m] < af[m]+L-eps and bf[m]-bn[m] > eps: K[m] = 1; k += 1
    if k >= 9 and _patch(K, nu, nv, 3): _where(K, bn, bf, an, info, u0, v0, h, nu); return 2
    # the full lists: needed for a leg that ends, and to know what is shared at the start
    for x in range(ni): ui[x] = ah[x, 0] >= ua and al[x, 0] <= ub and ah[x, 1] >= va and al[x, 1] <= vb
    for y in range(nj): uj[y] = bh[y, 0] >= ua and bl[y, 0] <= ub and bh[y, 1] >= va and bl[y, 1] <= vb
    cap = c*10+64; ray = np.empty(cap, np.int64); zz = np.empty(cap); sg = np.empty(cap, np.int8)
    while True:
        n = _rays(Vi, Fi, B, O, li, ui, u0, v0, h, nu, nv, an, af, H, 0, ray, zz, sg, 0, 1); n = _rays(Vj, Fj, M, s, lj_, uj, u0, v0, h, nu, nv, bn, bf, H, 1, ray, zz, sg, n, 1)
        if n <= len(ray): break
        ray = np.empty(n, np.int64); zz = np.empty(n); sg = np.empty(n, np.int8)
    st_ = np.zeros(2*N+2, np.int32)
    for p in range(n): st_[ray[p]+2] += 1
    for p in range(2, 2*N+2): st_[p] += st_[p-1]
    z = np.empty(n); g = np.empty(n, np.int8)
    for p in range(n): q = st_[ray[p]+1]; st_[ray[p]+1] = q+1; z[q] = zz[p]; g[q] = sg[p]
    K[:] = 0; IA = np.empty((64, 2)); IB = np.empty((64, 2)); hit = 0
    for m in range(N):
        if not H[m]: continue
        na = nb_ = 0
        for side in range(2):
            p, q = st_[2*m+side], st_[2*m+side+1]; X = IA if side == 0 else IB; wn = 0; st = 0.; cnt = 0
            for x in range(p+1, q):                      # few on each ray: sorted by moving up
                zx, gx = z[x], g[x]; y = x-1
                while y >= p and z[y] > zx: z[y+1] = z[y]; g[y+1] = g[y]; y -= 1
                z[y+1] = zx; g[y+1] = gx
            for x in range(p, q):
                old = wn; wn += g[x]
                if old == 0 and wn != 0: st = z[x]
                elif old != 0 and wn == 0 and cnt < 64: X[cnt, 0] = st; X[cnt, 1] = z[x]; cnt += 1
            if q > p and (wn != 0 or cnt == 0): X[0, 0] = z[p]; X[0, 1] = z[q-1]; cnt = 1
            if side == 0: na = cnt
            else: nb_ = cnt
        st = False
        for x in range(na):
            for y_ in range(nb_):
                if IB[y_, 1] > IA[x, 0]+eps and IB[y_, 0] < IA[x, 1]+L-eps: st = True
        if st:
            hit += 1; K[m] = 1
            if rest_ok:                        # would it still be struck if one of the two were cut back by what they share?
                if _left(IA, na, IB, nb_, eps, L, False): K[m] |= 2
                if _left(IB, nb_, IA, na, eps, L, True): K[m] |= 4
    if hit < 9: return 0
    for m in range(N): H[m] = K[m] > 0
    if not _patch(H, nu, nv, 3): return 0
    if rest_ok:
        for q in (2, 4):
            for m in range(N): H[m] = K[m] & q
            if not _patch(H, nu, nv, 3): return 1
    _where(H, bn, bf, an, info, u0, v0, h, nu); return 2
@J
def _where(H, bn, bf, an, info, u0, v0, h, nu):
    k = 0; su = sv = 0.; g = 1e30
    for m in range(len(H)):
        if H[m]: k += 1; su += u0+(m % nu)*h; sv += v0+(m//nu)*h; g = min(g, max(0., bn[m]-an[m]))
    info[0] = k; info[1] = k*h*h; info[2] = su/max(k, 1); info[3] = sv/max(k, 1); info[4] = g; info[5] = h
# ---- turning: rays are circles round the axis z of the frame the points are given in
@J
def _arcs(V, F, r0, z0, h, nr, nz, who, ray, th, sg, n, inside):
    """where the circles (radius r, height z) go in and out of a body, and for each circle whether the body covers the angle -pi (for circles that never cross its skin)"""
    for k in range(F.shape[0]):
        a, b, c = F[k, 0], F[k, 1], F[k, 2]; lo = min(V[a, 2], V[b, 2], V[c, 2]); hi = max(V[a, 2], V[b, 2], V[c, 2]); s0 = max(0, math.ceil((lo-z0)/h)); s1 = min(nz-1, math.ceil((hi-z0)/h)-1)
        for s in range(s0, s1+1):
            z = z0+s*h; P = np.empty((2, 2)); np_ = 0; up = 0
            for p, q in ((a, b), (b, c), (c, a)):
                w = 1
                if V[p, 2] > V[q, 2] or (V[p, 2] == V[q, 2] and p > q): p, q = q, p; w = 0
                if V[p, 2] <= z < V[q, 2] and np_ < 2:
                    f = (z-V[p, 2])/(V[q, 2]-V[p, 2]); P[np_, 0] = V[p, 0]+f*(V[q, 0]-V[p, 0]); P[np_, 1] = V[p, 1]+f*(V[q, 1]-V[p, 1]); 
                    if np_ == 0: up = w
                    np_ += 1
            if np_ < 2: continue
            # walk so that the material lies on the left
            if up: x0, y0, x1, y1 = P[1, 0], P[1, 1], P[0, 0], P[0, 1]
            else: x0, y0, x1, y1 = P[0, 0], P[0, 1], P[1, 0], P[1, 1]
            # half line at angle -pi: y = 0, x < 0; what crosses it outside radius r tells whether (r, -pi) is inside
            if (y0 <= 0 < y1) or (y1 <= 0 < y0):
                xc = x0+(0-y0)/(y1-y0)*(x1-x0)
                if xc < 0:
                    g = 1 if y1 < y0 else -1
                    for i in range(0, min(nr, math.ceil((-xc-r0)/h))):
                        if r0+i*h < -xc: inside[s*nr+i] += g
            dx, dy = x1-x0, y1-y0; dd = dx*dx+dy*dy
            if dd == 0: continue
            f = -(x0*dx+y0*dy)/dd; ra, rb = math.hypot(x0, y0), math.hypot(x1, y1); rm = ra if f <= 0 else rb if f >= 1 else math.hypot(x0+f*dx, y0+f*dy); rx = max(ra, rb)
            for i in range(max(0, math.ceil((rm-r0)/h)), min(nr-1, math.ceil((rx-r0)/h)-1)+1):
                r = r0+i*h; bb = x0*dx+y0*dy; D = math.sqrt(max(0., bb*bb-dd*(ra*ra-r*r)))
                for e in (-1, 1):              # inwards to the nearest point, then outwards; half open, so that a corner shared by two walls counts once
                    if not (rm < r <= (ra if e < 0 else rb)): continue
                    f = min(1., max(0., (-bb+e*D)/dd))
                    x, y = x0+f*dx, y0+f*dy
                    if n < len(ray): ray[n] = (s*nr+i)*2+who; th[n] = math.atan2(y, x); sg[n] = e
                    n += 1
    return n
@J
def turn_pair(Vi, Fi, Vj, Fj, phi, w, eps, rest_ok, info):
    """both in the frame of the axis (z). i turns by phi (radians, sign gives the sense; 2 pi or more: right round). 0 free, 1 shares space already, 2 struck"""
    P = 2*math.pi; rl = np.empty(4); zl = np.empty(4)
    for k, V in enumerate((Vi, Vj)):
        r = np.sqrt(V[:, 0]**2+V[:, 1]**2); rl[2*k] = 0.; rl[2*k+1] = r.max(); zl[2*k] = V[:, 2].min(); zl[2*k+1] = V[:, 2].max()
    ra, rb, za, zb = max(rl[0], rl[2]), min(rl[1], rl[3]), max(zl[0], zl[2]), min(zl[1], zl[3])
    if rb-ra <= w or zb-za <= w: return 0
    h = max(w/2, math.sqrt((rb-ra)*(zb-za)/RAYS)); r0 = ra+h*.3171; z0 = za+h*.4537; nr = int((rb-r0)/h)+1; nz = int((zb-z0)/h)+1
    if nr < 3 or nz < 3: return 0
    N = nr*nz; ia = np.zeros(N, np.int16); ib = np.zeros(N, np.int16); cap = 200000
    while True:
        ray = np.empty(cap, np.int64); th = np.empty(cap); sg = np.empty(cap, np.int8); ia[:] = 0; ib[:] = 0
        n = _arcs(Vi, Fi, r0, z0, h, nr, nz, 0, ray, th, sg, 0, ia); n = _arcs(Vj, Fj, r0, z0, h, nr, nz, 1, ray, th, sg, n, ib)
        if n <= cap: break
        cap = n
    o = np.argsort(ray[:n]); start = np.zeros(2*N+1, np.int64)
    for q in range(n): start[ray[q]+1] += 1
    start = np.cumsum(start); K = np.zeros(N, np.uint8); IA = np.empty((130, 2)); IB = np.empty((130, 2))
    for m in range(N):
        c0 = c1 = 0
        for side in range(2):
            p, q = start[2*m+side], start[2*m+side+1]; X = IA if side == 0 else IB; ins = (ia if side == 0 else ib)[m] != 0; cnt = 0
            if q == p:
                if ins: X[0, 0] = -math.pi; X[0, 1] = math.pi; cnt = 1
            else:
                z = th[o[p:q]]; g = sg[o[p:q]]; y = np.argsort(z); on = ins; st = -math.pi
                for x in range(len(y)):
                    if g[y[x]] > 0:
                        if not on: st = z[y[x]]; on = True
                    elif on:
                        if cnt < 128: X[cnt, 0] = st; X[cnt, 1] = z[y[x]]; cnt += 1
                        on = False
                if on and cnt < 128: X[cnt, 0] = st; X[cnt, 1] = math.pi; cnt += 1
            if side == 0: c0 = cnt
            else: c1 = cnt
        if c0 == 0 or c1 == 0: continue
        r = r0+(m % nr)*h; e = eps/max(r, eps); f = abs(phi); hit = False; sh = False
        for x in range(c0):
            for y_ in range(c1):
                a0, a1, b0, b1 = IA[x, 0], IA[x, 1], IB[y_, 0], IB[y_, 1]
                if phi < 0: a0, a1, b0, b1 = -a1, -a0, -b1, -b0
                for s in (-P, 0., P):
                    if min(a1, b1+s)-max(a0, b0+s) > e*.1: sh = True; hit = True
                    if b1+s > a0+e and b0+s < a1+f-e: hit = True
        if hit: K[m] = 2 if sh else 1
    H = np.zeros(N, np.uint8)
    for m in range(N): H[m] = K[m] > 0
    if not _patch(H, nr, nz, 3): return 0
    if rest_ok:
        for m in range(N): H[m] = K[m] == 1
        if not _patch(H, nr, nz, 3): return 1
    k = 0; sr = sz = 0.
    for m in range(N):
        if H[m]: k += 1; sr += r0+(m % nr)*h; sz += z0+(m//nr)*h
    info[0] = k; info[1] = k*h*h; info[2] = sr/max(k, 1); info[3] = sz/max(k, 1); info[4] = 0; info[5] = h; return 2
# ---- answers kept under a number made from shapes and position
@J
def _mix(h, x): h = (h ^ x)*np.uint64(0xff51afd7ed558ccd); h ^= h >> np.uint64(32); h *= np.uint64(0xc4ceb9fe1a85ec53); return h ^ (h >> np.uint64(29))
@J
def _get(K, X, h):
    m = np.uint64(len(K)-1); p = h & m
    while K[p] != 0:
        if K[p] == h: return X[p]
        p = (p+np.uint64(1)) & m
    return 255
@J
def _put(K, X, h, v):
    m = np.uint64(len(K)-1); p = h & m
    while K[p] != 0 and K[p] != h: p = (p+np.uint64(1)) & m
    new = K[p] == 0; K[p] = h; X[p] = v; return new
@J
def ask(i, d, L, off, near, S, G, find_all, rest_ok, out, codes, stat):
    """who stands in the way when piece i, shifted by off (world), goes along d (world) by L, among the pieces `near`. Returns how many are written to out; with find_all = 0 it stops at the first real block"""
    ib, R, T, C, rad, bc, bh, btol, bvo, bfo, V, F, sha, bite, K, X, lo_, ls, lc, lh = S; bi = ib[i]; Ri = R[i]; n = 0; dl = np.empty(3); info = np.zeros(6)
    for q in range(3): dl[q] = Ri[0, q]*d[0]+Ri[1, q]*d[1]+Ri[2, q]*d[2]
    # own box along d and across
    c0 = C[i, 0]+off[0]; c1 = C[i, 1]+off[1]; c2 = C[i, 2]+off[2]; ri = rad[i]
    a = 0 if abs(d[0]) <= abs(d[1]) and abs(d[0]) <= abs(d[2]) else (1 if abs(d[1]) <= abs(d[2]) else 2); e = np.zeros(3); e[a] = 1.; u = e-d*d[a]; u /= math.sqrt(u[0]**2+u[1]**2+u[2]**2); v = np.array([d[1]*u[2]-d[2]*u[1], d[2]*u[0]-d[0]*u[2], d[0]*u[1]-d[1]*u[0]])
    hu = hv = hw = 0.
    for q in range(3):
        hu += abs(u[0]*Ri[0, q]+u[1]*Ri[1, q]+u[2]*Ri[2, q])*bh[bi, q]; hv += abs(v[0]*Ri[0, q]+v[1]*Ri[1, q]+v[2]*Ri[2, q])*bh[bi, q]; hw += abs(dl[q])*bh[bi, q]
    for jj in range(len(near)):
        j = near[jj]
        if j == i or G[j]: continue
        x = C[j, 0]-c0; y = C[j, 1]-c1; z = C[j, 2]-c2; s = ri+rad[j]; al = x*d[0]+y*d[1]+z*d[2]
        if al < -s or al > L+s or x*x+y*y+z*z-al*al > s*s: continue
        bj = ib[j]; Rj = R[j]; gu = gv = gw = 0.
        for q in range(3): gu += abs(u[0]*Rj[0, q]+u[1]*Rj[1, q]+u[2]*Rj[2, q])*bh[bj, q]
        if abs(x*u[0]+y*u[1]+z*u[2]) >= hu+gu: continue
        for q in range(3): gv += abs(v[0]*Rj[0, q]+v[1]*Rj[1, q]+v[2]*Rj[2, q])*bh[bj, q]
        if abs(x*v[0]+y*v[1]+z*v[2]) >= hv+gv: continue
        for q in range(3): gw += abs(d[0]*Rj[0, q]+d[1]*Rj[1, q]+d[2]*Rj[2, q])*bh[bj, q]
        if al+gw <= -hw or al-gw >= hw+L: continue
        # position of j in the frame of i
        Rr = np.empty((3, 3)); tr = np.empty(3); dx, dy, dz = T[j, 0]-T[i, 0]-off[0], T[j, 1]-T[i, 1]-off[1], T[j, 2]-T[i, 2]-off[2]
        for p in range(3):
            tr[p] = Ri[0, p]*dx+Ri[1, p]*dy+Ri[2, p]*dz
            for q in range(3): Rr[p, q] = Ri[0, p]*Rj[0, q]+Ri[1, p]*Rj[1, q]+Ri[2, p]*Rj[2, q]
        t = max(btol[bi], btol[bj]); w = PATCH[t]; ep = EPS[t]; b = max(bite[bi], bite[bj])
        if b > w: w = b
        k = _mix(_mix(np.uint64(VERSION*4+rest_ok), sha[bi]), sha[bj])
        for p in range(3):
            k = _mix(k, np.uint64(np.int64(round(tr[p]*10)))); k = _mix(k, np.uint64(np.int64(round(dl[p]*5000))))
            for q in range(3): k = _mix(k, np.uint64(np.int64(round(Rr[p, q]*5000))))
        k = _mix(k, np.uint64(np.int64(round(min(L, INF)*10)))) | np.uint64(1); r = _get(K, X, k)
        if r == 255:
            r = pair(V[bvo[bi]:bvo[bi+1]], F[bfo[bi]:bfo[bi+1]], ls[lo_[bi]+bi:lo_[bi+1]+bi+1], lc[lo_[bi]:lo_[bi+1]], lh[lo_[bi]:lo_[bi+1]], V[bvo[bj]:bvo[bj+1]], F[bfo[bj]:bfo[bj+1]], ls[lo_[bj]+bj:lo_[bj+1]+bj+1], lc[lo_[bj]:lo_[bj+1]], lh[lo_[bj]:lo_[bj+1]], Rr, tr, dl, L, w, ep, rest_ok, info); stat[1] += _put(K, X, k, r); stat[2] += 1
        stat[0] += 1
        if r and n < len(out): out[n] = j; codes[n] = r; n += 1
        if r == 2 and not find_all:
            out[0] = j; codes[0] = 2; return 1
    return n
@J
def peel(todo, dirs, nd, wait, done, act, alive, S, G, L, stat):
    """take pieces out one after another, in the order given, each along the first of its directions that is free; again and again until nothing moves.
    wait[x, k]: the piece that stands in way k; the way is not asked again before that one has left. -> sequence, direction, pass, how many shared bodies were forgiven"""
    n = len(todo); seq = np.empty(n, np.int64); way = np.empty(n, np.int64); wave = np.empty(n, np.int64); soft = np.zeros(n, np.int64); m = 0; out = np.empty(64, np.int64); codes = np.empty(64, np.int64); off = np.zeros(3); w = 0; cur = act.copy()
    while m < n:
        w += 1; m0 = m; c = 0
        for j in cur:
            if alive[j]: cur[c] = j; c += 1
        cur = cur[:c]
        for x in range(n):
            if done[x]: continue
            i = todo[x]; best = -1; bs = 1 << 30
            for k in range(nd[x]):
                if wait[x, k] >= 0 and alive[wait[x, k]]: continue
                r = ask(i, dirs[x, k], L, off, cur, S, G, 0, 1, out, codes, stat)
                if r and codes[0] == 2: wait[x, k] = out[0]; continue
                wait[x, k] = -1
                if r < bs: bs = r; best = k
                if r == 0: break
            if best >= 0: done[x] = 1; alive[i] = 0; seq[m] = x; way[m] = best; wave[m] = w; soft[m] = bs; m += 1
            if stat[1] > 0.7*len(S[14]): return seq[:m], way[:m], wave[:m], soft[:m]
        if m == m0: break
    return seq[:m], way[:m], wave[:m], soft[:m]
@J
def run(I, D, Ls, act, alive, S, G, stat, soft):
    """replay: the pieces I leave one after another along known ways. Stops at the first that cannot; -> how many have left. soft: how many shared bodies were forgiven"""
    out = np.empty(64, np.int64); codes = np.empty(64, np.int64); off = np.zeros(3); cur = act.copy(); c = len(cur)
    for x in range(len(I)):
        if x % 100 == 99:
            c = 0
            for j in cur:
                if alive[j]: cur[c] = j; c += 1
            cur = cur[:c]
        i = I[x]; alive[i] = 0; r = ask(i, D[x], Ls[x], off, cur, S, G, 0, 1, out, codes, stat)
        if r and codes[0] == 2:
            alive[i] = 1
            for y in range(x): G[I[y]] = 0
            return x
        soft[x] = r; G[i] = 1
        if stat[1] > 0.7*len(S[14]): 
            for y in range(x+1): G[I[y]] = 0
            return x+1
    for x in range(len(I)): G[I[x]] = 0
    return len(I)
@J
def legs(i, D, lens, cur, S, G, stat, res, budget):
    """(at most `budget` new positions are computed) a way of two or three straight legs, the last one to the open: tried with two first, then three. D: directions, lens[a, :]: how far along each. -> number of legs, or 0; res: rows of (direction, length)"""
    out = np.empty(8, np.int64); codes = np.empty(8, np.int64); off = np.zeros(3); nd, nl = lens.shape; free = np.zeros((nd, nl), np.uint8); stop = stat[2]+budget
    for a in range(nd):
        for b in range(nl):
            r = ask(i, D[a], lens[a, b], off, cur, S, G, 0, 1, out, codes, stat)
            if r and codes[0] == 2: break
            free[a, b] = 1
    turn = lambda x, y: abs(D[x, 0]*D[y, 0]+D[x, 1]*D[y, 1]+D[x, 2]*D[y, 2]) < .99
    for b in range(nl):
        for a in range(nd):
            if not free[a, b]: continue
            for c in range(nd):
                if turn(a, c):
                    if stat[2] > stop: return 0
                    if ask(i, D[c], INF, D[a]*lens[a, b], cur, S, G, 0, 0, out, codes, stat) == 0: res[0, 0] = a; res[0, 1] = lens[a, b]; res[1, 0] = c; return 2
    for b in range(nl):
        for a in range(nd):
            if not free[a, b]: continue
            for c in range(nd):
                if not turn(a, c): continue
                for e in range(nl):
                    if stat[2] > stop: return 0
                    o1 = D[a]*lens[a, b]
                    if ask(i, D[c], lens[c, e], o1, cur, S, G, 0, 0, out, codes, stat): break
                    o2 = o1+D[c]*lens[c, e]
                    for f in range(nd):
                        if turn(c, f):
                            if ask(i, D[f], INF, o2, cur, S, G, 0, 0, out, codes, stat) == 0: res[0, 0] = a; res[0, 1] = lens[a, b]; res[1, 0] = c; res[1, 1] = lens[c, e]; res[2, 0] = f; return 3
    return 0
@J
def crowd(I, d, L, off, act, S, G, stat, by, codes, rest_ok):
    """a whole body of pieces I moves: which of the standing pieces stand in its way"""
    out = np.empty(256, np.int64); c = np.empty(256, np.int64); m = 0
    for x in range(len(I)):
        n = ask(I[x], d, L, off, act, S, G, 1, rest_ok, out, c, stat)
        for k in range(n):
            if m < len(by): by[m, 0] = I[x]; by[m, 1] = out[k]; codes[m] = c[k]; m += 1
    return m
# ======================================================================== the pieces
LOOSE = re.compile(r'(bolt|stud|screw|(?<![a-z])nut|rivet|nipple|dowel|insert|anchor|thread|(?<![a-z])plug|gland|setpin)')
NOT_LOOSE = re.compile(r'(nut_cap|nut_mark|bolt_cap|bolt_mark|_mark|_cap$|_cover|_box|_plate|_seat|_boss|_ring|_tool|_rack|_case|_crate|_drum|_chest|wire_anchor|paint)')
def loose(n): n = n.split('.')[-1]; return bool(LOOSE.search(n)) and not NOT_LOOSE.search(n)
def rank(n):
    """what leaves first when several could: marks and caps, nuts, washers, screws, then the rest by size"""
    n = n.split('.')[-1]
    if re.search(r'(mark|label|sign|sticker|letters|number|paint|cap$|_cap_)', n): return 0
    if re.search(r'(?<![a-z])nut', n): return 1
    if 'washer' in n: return 2
    return 3 if loose(n) else 4
# ---- what a straight or a two-legged way cannot judge. Asked only after no rigid way was found, except for what was never carried anywhere (PLACED)
PLACED = [(re.compile(r'^blade\.(shell_|inner_skin_|te_uni|le_uni|cap_plank_|core_board_|cap_edge_filler|web_(foot|skin|foam)_|cap_bond_mesh)'), 'cloth, foam and plank laid dry into the mould, takes its shape there and is set in resin'), (re.compile(r'\.(slime|weed|barnacle|mussel)'), 'grown on under water'), (re.compile(r'(^|_|\.)(weld|seam_weld)(_|$)|_weld$|_weld_|weld_bead'), 'weld metal, laid down in place'),
          (re.compile(r'(paint|_mark(_|$)|mark_|rust_|salt_run|gull_|scuff|streak|splash_coat|joint_coat|walk_line|_text|letters|sign_line|sign_print|sign_mark|tide_|scale_tick|scale_ten|zero_mark|sling_mark|_print$|band_(red|blue)|arrow)'), 'painted, printed or stuck on; dirt'),
          (re.compile(r'(grease(?!_(line|nipple|nozzle|union|pump|controller|block|plate|feed|inlet|nut|clamp|pin|pail|cartridge|gun|drain|station|ring_|waste))|_oil$|oil_seen|resin|glue|sealant|_film|sticker)'), 'filled in or smeared on: grease, oil, resin, glue')]
BENT = [(re.compile(r'(cable|phase_core|hose|rope(?!_(sheave|roller|guide|hook|point))|wire(?!_(duct|end|anchor))|cord|lead(?!_(standoff|lug|connector|cleat|support))|braid|loom|bundle|_tail|pigtail|chain|sling|webbing|stocking|curtain|conduit_cable|jumper|brake_line|grease_line|nozzle_tube|pump_tube|gas_line|gauge_line|hydraulic_drop|earth_strap|bond_strap|main_strap|strap$|lashing|^electrical\.(flap_line_|aux_supply_\d|oil_link$))'), 'soft: pulled, bent or coiled into place'),
        (re.compile(r'(seal(?!_(carrier|arm|screw|bolt|brush_holder|clamp|land|plate|retainer|spacer|wire|labyrinth|bar))|oring|vring|gasket|boot|rubber|_spring|bellows|buffer_ring|v_belt|wheel_belt)'), 'elastic: stretched or squeezed over'),
        (re.compile(r'(coil_|_tape(_|$)|winding|rope_turn|choke_turn|end_spreader|bag|mat(_|$)|blanket|insulation_mat|canvas)'), 'wound or pressed in, layer by layer; soft mats')]
STIFF = re.compile(r'(bolt|screw|(?<![a-z])nut|washer|clamp|clip|saddle|_rack|_tube(?!_\d)|tray|carrier|_post|_plate|_arm|_foot|frame|_box|housing|sheave|roller|_drum|_rod|bracket|holder|retainer|spacer|gland|label|_block|ladder|_lug|_rail|beam|cover|_bar|_guide|_ring$|_cap$|_hook|shell|_eye|_shoe|_end$|_clevis|_grip|spreader_plate|basket|_flange|_pin$|_drain|bucket|_weight|tie_rod|connector)')
# what a module's owner declares in crew/fits/ as poured together with a larger piece ("one casting": a is the rib, b the body) was never carried to it
CAST = [(q['a'], q['b']) for f in sorted((pathlib.Path(__file__).resolve().parent/'fits').glob('*.json')) for q in json.loads(f.read_text()) if q['kind'] == 'one casting' and q['a'] != q['b']]
def placed(n): return next((w for r, w in PLACED if r.search(n)), None) or next(('poured as one body with its neighbour, as its owner declares' for a, b in CAST if fnmatch.fnmatch(n, a) and not fnmatch.fnmatch(n, b)), None)
def soft(n):
    if n in ('hub.hub_manhole_edge', 'hub.hub_bore_edge'): return 'rubber edge guard: bent on by hand, pressed over the rim'
    if re.search(r'^blade\.edge_shell_\d+$', n): return 'soft polyurethane shell 3 to 5 mm thick, as its owner declares: opened a little by hand, laid round the leading edge and glued on in place'
    if n == 'bearing.grease_ring_dirt': return 'dirt that gathers in service, shown on the machine: nobody brings it'
    w = placed(n)
    if w: return w
    if n == 'yaw.yaw_brake_feed': return BENT[0][1]          # two hoses
    if n == 'tower.lift_guide_wire': return BENT[0][1]        # wire rope of 12 mm, 112 m long, let down from a drum; only its name sounds like a stiff guide
    if n == 'yaw.motor_cable_ring': return BENT[0][1]        # four cables laid in the round tray, not a ring
    if n in ('bearing.sensor_trunk_0', 'bearing.sensor_trunk_1', 'bearing.station_signal_nose', 'hub.hub_nose_box_supply'): return BENT[0][1]        # four single cables of 9 to 20 mm whose names do not say so; their owners call them cables and draw them of cable
    if re.search(r'^bearing\.(srb|carb)_(roller|cage)$', n): return 'rollers and cage are put in by the maker of the bearing with the inner ring swivelled out of the outer ring; the swivel of ring and rollers together is not tried here'
    if re.search(r'^stator\.water_hairpin', n): return 'tube that goes in with straight ends; they are bent towards the header when it is in. Its shape before that is not drawn'
    if STIFF.search(n.split('.')[-1]): return None
    return next((w for r, w in BENT if r.search(n)), None)
def normals(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(b-a, c-a); w = np.linalg.norm(n, axis=1); k = w > 1e-9; return n[k]/w[k, None], w[k]/2, ((a+b+c)/3)[k]
def own_dirs(V, F, screw):
    """ways a body suggests by itself, in its own frame: the axis of a screw; else its largest flat faces, its own axes, its principal axes"""
    n, w, m = normals(V, F); E = np.eye(3)
    if not len(w): return np.array([*E, *-E])
    m = m-np.average(m, axis=0, weights=w); ev, U = np.linalg.eigh((m*w[:, None]).T@m/w.sum()); U = U.T; snap = lambda u: next((e*np.sign(u@e) for e in E if abs(u@e) > .99999), u); X = []
    if screw: k = int(np.argmax([min(abs(ev[i]-ev[j]) for j in range(3) if j != i) for i in range(3)])); X.append(snap(U[k]))
    g = n*np.where(n[:, :1]+n[:, 1:2]*1e-3+n[:, 2:]*1e-6 < 0, -1, 1); q, inv = np.unique(np.round(g*50), axis=0, return_inverse=True); s = np.bincount(inv.ravel(), w)
    for k in np.argsort(-s)[:4]:
        if s[k] > .06*w.sum(): f = inv.ravel() == k; v = (g[f]*w[f, None]).sum(0); X.append(snap(v/np.linalg.norm(v)))
    X += [E[2], E[0], E[1], *[snap(u) for u in U[::-1]]]; Y = []
    for v in X:
        if all(abs(v@y) < .9995 for y in Y): Y.append(v)
    return np.array([y*q for y in Y[:7] for q in (1, -1)])
@J
def _split(c, o, most):
    """order of the triangles so that neighbours lie together, and where the bundles begin"""
    n = len(o); todo = [(0, n)]; cuts = [0]
    while len(todo):
        a, b = todo.pop()
        if b-a <= most: cuts.append(b); continue
        ax = 0; w = -1.
        for q in range(3):
            lo = 1e30; hi = -1e30
            for k in range(a, b): x = c[o[k], q]; lo = min(lo, x); hi = max(hi, x)
            if hi-lo > w: w = hi-lo; ax = q
        k = o[a:b].copy(); y = np.empty(b-a)
        for i in range(b-a): y[i] = c[k[i], ax]
        o[a:b] = k[np.argsort(y)]; m = (a+b)//2; todo.append((a, m)); todo.append((m, b))
    return np.sort(np.array(cuts))
def leaves(V, F, most=24):
    T = V[F]; o = np.arange(len(F)); cut = np.unique(_split(T.mean(1).astype(np.float64), o, most)) if len(F) > most else np.array([0, len(F)]); T = T[o].astype(np.float64); lo = np.minimum.reduceat(T.min(1), cut[:-1], 0); hi = np.maximum.reduceat(T.max(1), cut[:-1], 0)
    return F[o], cut.astype(np.int64), (lo+hi)/2, (hi-lo)/2+1e-6
class Asm:
    """all pieces: kind, place, shape. A piece is one closed solid of one copy: (kind, number), number = copy x solids + solid"""
    def __init__(s, bodies, inst, bits=22):
        # bodies: (kind, solid number, V, F); inst: (body, 4x4 mm, frame, piece number)
        s.kind = [b[0] for b in bodies]; nb_ = len(bodies); s.dirs = [b[5] if len(b) > 5 else None for b in bodies]; T = [b[4] if len(b) > 4 else leaves(b[2], b[3]) for b in bodies]; bodies = [(*b[:3], t[0]) for b, t in zip(bodies, T)]; s.leo = np.cumsum([0]+[len(t[2]) for t in T]); s.ls = np.concatenate([t[1] for t in T]); s.lc = np.concatenate([t[2] for t in T]); s.lh = np.concatenate([t[3] for t in T]); del T; s.V = np.concatenate([b[2] for b in bodies]).astype(np.float32); s.F = np.concatenate([b[3] for b in bodies]).astype(np.int32); s.vo = np.cumsum([0]+[len(b[2]) for b in bodies]); s.fo = np.cumsum([0]+[len(b[3]) for b in bodies])
        lo = np.array([b[2].min(0) for b in bodies]); hi = np.array([b[2].max(0) for b in bodies]); s.bc = (lo+hi)/2; s.bh = (hi-lo)/2; size = 2*s.bh.max(1); s.size = size; s.tol = np.where(size > 5000, 2, np.where(size > 300, 1, 0)).astype(np.int64)
        s.sha = np.array([int.from_bytes(hashlib.md5(np.round(b[2], 2).astype(np.float32).tobytes()+np.asarray(b[3], np.int32).tobytes()).digest()[:8], 'little') for b in bodies], np.uint64); s.loose = np.array([loose(k) for k in s.kind]); s.bite = np.zeros(nb_)
        for b in np.flatnonzero(s.loose): e = np.sort(2*s.bh[b]); d = (e[1] if e[2] > 1.5*e[1] else e[2])/(1. if re.search('stud|insert|dowel', s.kind[b]) else 1.75); s.bite[b] = BITE[0]*min(d, 100)+BITE[1]
        s.ib = np.array([i[0] for i in inst], np.int64); T = np.array([i[1] for i in inst], float); s.R = np.ascontiguousarray(T[:, :3, :3]); s.T = np.ascontiguousarray(T[:, :3, 3]); s.frame = np.array([i[2] for i in inst]); s.num = np.array([i[3] for i in inst], np.int64)
        s.C = np.einsum('nij,nj->ni', s.R, s.bc[s.ib])+s.T; s.rad = np.linalg.norm(s.bh, axis=1)[s.ib]; s.n = len(s.ib); kinds = sorted(set(s.kind)); kx = {k: i for i, k in enumerate(kinds)}; s.kinds = kinds; s.kx = kx; s.k = np.array([kx[k] for k in s.kind])[s.ib]
        o = np.lexsort((s.num, s.k)); s.start = np.searchsorted(s.k[o], np.arange(len(kinds)+1)); s.sorted = o; s.half = np.abs(s.R)@s.bh[s.ib][:, :, None]; s.half = s.half[:, :, 0]; s.lo, s.hi = s.C-s.half, s.C+s.half
        s.rank = np.array([rank(k) for k in kinds])[s.k]; s.K = np.zeros(1 << bits, np.uint64); s.X = np.zeros(1 << bits, np.uint8); s.stat = np.zeros(4, np.int64); s.G = np.zeros(s.n, np.uint8); s.files = set(); s.kg = None; s.tuple()
    def tuple(s): s.S = (s.ib, s.R, s.T, s.C, s.rad, s.bc, s.bh, s.tol, s.vo, s.fo, s.V, s.F, s.sha, s.bite, s.K, s.X, s.leo, s.ls, s.lc, s.lh)
    def pieces(s, kind): return s.sorted[s.start[s.kx[kind]]:s.start[s.kx[kind]+1]] if kind in s.kx else np.empty(0, np.int64)
    def name(s, i): return f'{s.kinds[s.k[i]]}#{s.num[i]}'
    def ways(s, i, extra=()):
        """directions to try for one piece, in the world"""
        b = s.ib[i]
        D = [s.R[i]@d for d in s.own(b)]; D = sorted(D[:2], key=lambda d: -d[2])+sorted(D[2:], key=lambda d: -round(d[2], 2)) if not s.loose[b] and s.size[b] > 300 else D
        for d in extra:
            if all(d@y < .9995 for y in D): D.append(np.asarray(d, float))
        return D
    def own(s, b):
        if s.dirs[b] is None: s.dirs[b] = own_dirs(s.V[s.vo[b]:s.vo[b+1]].astype(float), s.F[s.fo[b]:s.fo[b+1]], s.loose[b])
        return s.dirs[b]
    def grow(s):
        if s.stat[1] > .5*len(s.K): k = s.K != 0; a, b = s.K[k], s.X[k]; s.K = np.zeros(len(s.K)*2, np.uint64); s.X = np.zeros(len(s.K), np.uint8); fill(s.K, s.X, a, b); s.tuple()
    def know(s, tag):
        """answers of earlier runs"""
        s.tag = tag
        for f in sorted(CACHE.glob(f'answers{VERSION}_*.npz')):
            try: z = np.load(f); a, b = z['k'], z['x']
            except Exception: continue
            while s.stat[1]+len(a) > .5*len(s.K): t = s.stat[1]; s.stat[1] = len(s.K); s.grow(); s.stat[1] = t
            s.stat[1] += fill(s.K, s.X, a, b)
        s.known = int(s.stat[1]); s.old = np.sort(s.K[s.K != 0])
    def keep(s):
        if s.stat[2] == 0: return
        CACHE.mkdir(parents=True, exist_ok=True); k = s.K != 0; k[k] = ~np.isin(s.K[k], s.old) if len(s.old) else True; t = CACHE/f'{os.getpid()}.tmp.npz'; np.savez(t, k=s.K[k], x=s.X[k]); os.replace(t, CACHE/f'answers{VERSION}_{s.tag}_{os.getpid()}.npz')
    def ask(s, i, d, L=INF, off=(0, 0, 0), near=None, every=False, rest_ok=1):
        out = np.empty(400, np.int64); c = np.empty(400, np.int64); n = ask(i, np.asarray(d, float), float(L), np.asarray(off, float), near, s.S, s.G, int(every), rest_ok, out, c, s.stat); return out[:n], c[:n]
def pose(A, i): return A.R[i].copy(), A.T[i].copy(), A.C[i].copy()
def put(A, i, p): A.R[i], A.T[i], A.C[i] = p
def tilt(A, i, a, deg, near, first=False, coarse=1):
    """piece i turns by deg degrees about the axis a through the middle of its box: who is struck. -> pieces, codes (1 shares space already, 2 struck). coarse: rays that much wider apart, for a first look"""
    b = A.ib[i]; e = np.eye(3)[np.argmin(np.abs(a))]; u = np.cross(a, e); u /= np.linalg.norm(u); X = np.stack([u, np.cross(a, u), a]); c = A.C[i].copy(); D = A.C[near]-c; ha = np.abs(a@A.R[i])@A.bh[b]; hb = (np.abs(np.einsum('k,nkj->nj', a, A.R[near]))*A.bh[A.ib[near]]).sum(1); k = (np.linalg.norm(D, axis=1) < A.rad[i]+A.rad[near]) & (np.abs(D@a) < ha+hb) & (near != i) & (A.G[near] == 0)
    M = lambda q: ((A.V[A.vo[A.ib[q]]:A.vo[A.ib[q]+1]].astype(float)@A.R[q].T+A.T[q]-c)@X.T, A.F[A.fo[A.ib[q]]:A.fo[A.ib[q]+1]]); Vi, Fi = M(i); out = []; codes = []; info = np.zeros(6)
    for j in near[k]:
        t = max(A.tol[b], A.tol[A.ib[j]]); r = turn_pair(Vi, Fi, *M(j), math.radians(deg), PATCH[t]*coarse, EPS[t], 0, info)
        if r: out.append(j); codes.append(2 if r == 2 else 1)
        if first and out: break
    return np.array(out, np.int64), np.array(codes, np.int64)
@J
def ball(p, r, near, me, S):
    """is there free space all round: the first of the pieces near that comes closer than r to the point p, or -1"""
    ib, R, T, C, rad, bc, bh, tol, vo, fo, V, F, sha, bite, K, X, leo, ls, lc, lh = S; q = np.empty(3); P = np.empty((3, 3)); ab = np.empty(3); ac = np.empty(3); ap = np.empty(3)
    for j in near:
        if j == me: continue
        x = p[0]-C[j, 0]; y = p[1]-C[j, 1]; z = p[2]-C[j, 2]; g = rad[j]+r
        if x*x+y*y+z*z >= g*g: continue
        b = ib[j]; e = 0.
        for k in range(3): q[k] = R[j, 0, k]*(p[0]-T[j, 0])+R[j, 1, k]*(p[1]-T[j, 1])+R[j, 2, k]*(p[2]-T[j, 2]); e += max(0., abs(q[k]-bc[b, k])-bh[b, k])**2
        if e >= r*r: continue
        n = leo[b+1]-leo[b]
        for l in range(n):
            e = 0.
            for k in range(3): e += max(0., abs(q[k]-lc[leo[b]+l, k])-lh[leo[b]+l, k])**2
            if e >= r*r: continue
            for f in range(ls[leo[b]+b+l], ls[leo[b]+b+l+1]):
                for a in range(3):
                    for k in range(3): P[a, k] = V[vo[b]+F[fo[b]+f, a], k]-q[k]
                # nearest point of the triangle to the origin
                for k in range(3): ab[k] = P[1, k]-P[0, k]; ac[k] = P[2, k]-P[0, k]; ap[k] = -P[0, k]
                d1 = ab[0]*ap[0]+ab[1]*ap[1]+ab[2]*ap[2]; d2 = ac[0]*ap[0]+ac[1]*ap[1]+ac[2]*ap[2]; aa = ab[0]*ab[0]+ab[1]*ab[1]+ab[2]*ab[2]; cc = ac[0]*ac[0]+ac[1]*ac[1]+ac[2]*ac[2]; bb = ab[0]*ac[0]+ab[1]*ac[1]+ab[2]*ac[2]; D = aa*cc-bb*bb; best = 1e30
                if D > 1e-12*aa*cc:
                    v = (cc*d1-bb*d2)/D; w = (aa*d2-bb*d1)/D
                    if v >= 0 and w >= 0 and v+w <= 1:
                        best = 0.
                        for k in range(3): best += (P[0, k]+v*ab[k]+w*ac[k])**2
                if best > 1e29:
                    for a in range(3):
                        c = a+1 if a < 2 else 0; m = u = 0.
                        for k in range(3): h = P[c, k]-P[a, k]; m += h*h; u -= P[a, k]*h
                        u = min(1., max(0., u/m)) if m > 0 else 0.; e = 0.
                        for k in range(3): e += (P[a, k]+u*(P[c, k]-P[a, k]))**2
                        best = min(best, e)
                if best < r*r: return j
    return -1
HAND = 50.                     # a way may end in the room: where the piece, in any position, has this much space all round
CARRY = (800., 400., 50.)      # only for what is carried by hand: longest side, second side, mm; kg: up to 25 one person, up to 50 two. Above that the way goes to the open, on a crane
PERSON, CELL, ARM = 300., 50., 1000.   # the way out of the room: a ball of this radius (what is needed round a person who crawls or climbs), the step of the search, how far from the person's own ball a piece is fetched or handed over
OPENS = re.compile(r'^(tower\.(door_(leaf|seal|hinge|dog|handle|lock|sign|louvre)|hatch_(lid|handle|hinge|spring\w*)|gate_(leaf|mesh|hinge)|lift_door_(mesh|window|handle|roller))|transition\.(grating_hatch|load_gate\w*|rest_gate\w*|hatch_(lid|hinge|stay)|manhole_(lid|seal|dog|hinge|handle)|deck3_grating_hatch)|deck\.(yaw_hatch|hatch_(hinge|pull|leaf|rib\w*|leaf_hinge|bolt_)|gate_(leaf\w*|hinge|latch)|safety_chain)|cover\.(lift_roof_hatch_(lid|seal|hinge_\d+|handle_\d+|lock|spring|rod)|lift_service_door\w*|service_door(_seal)?_cut|belly_hatch_(leaf|seal|hinge_\d+|bolt\w*)|lift_deck_hatch_(lid|hardware)|lift_hoist_gate\w*)|hub\.(hub_hatch_(lid|rib|handle|hinge|clamp|wheel|bar|seal|guide)|spinner_hatch_(lid|seal|hinge|handle|lock)|hub_manhole_lid)|blade\.hatch_(lid|seal|latch|hinge|handle)|yaw\.(inner_gate|door_gate_stbd))$')      # doors, hatches and gates stand open while people carry: how the leaf swings is not tested here
@J
def volume(V, F):
    x = 0.; c = V[F[0, 0]].astype(np.float64)
    for f in F:
        a = V[f[0]]-c; b = V[f[1]]-c; e = V[f[2]]-c; x += a[0]*(b[1]*e[2]-b[2]*e[1])+a[1]*(b[2]*e[0]-b[0]*e[2])+a[2]*(b[0]*e[1]-b[1]*e[0])
    return abs(x)/6
def weigh(A, stuff):
    """kg of every body: volume x density x fill, as crew/parts_list.py does it"""
    import parts_list
    M = parts_list.materials(); w = lambda k: M.get(stuff[k][0], M['steel_painted']) if k in stuff else None; rho = {k: (m['density'] if isinstance(m := w(k), dict) else m[0])*stuff[k][1] for k in set(A.kind) if k in stuff}
    A.kg = np.array([volume(A.V[A.vo[b]:A.vo[b+1]], A.F[A.fo[b]:A.fo[b+1]])*1e-9*rho.get(A.kind[b], 7850.) for b in range(len(A.kind))])
def carried(A, i): b = A.ib[i]; e = np.sort(2*A.bh[b]); return bool(e[2] <= CARRY[0] and e[1] <= CARRY[1] and (A.kg is None or A.kg[b] <= CARRY[2]))
@J
def _mark(G, lo, h, P, S):
    """cells touched by the surface of the pieces P: points no more than h/2 apart on every triangle"""
    ib, R, T, C, rad, bc, bh, tol, vo, fo, V, F, sha, bite, K, X, leo, ls, lc, lh = S; n0, n1, n2 = G.shape; Q = np.empty((3, 3))
    for i in P:
        b = ib[i]
        for f in range(fo[b], fo[b+1]):
            for a in range(3):
                v = vo[b]+F[f, a]
                for k in range(3): Q[a, k] = (R[i, k, 0]*V[v, 0]+R[i, k, 1]*V[v, 1]+R[i, k, 2]*V[v, 2]+T[i, k]-lo[k])/h
            l = 0.
            for a in range(3):
                c = (a+1) % 3; l = max(l, (Q[a, 0]-Q[c, 0])**2+(Q[a, 1]-Q[c, 1])**2+(Q[a, 2]-Q[c, 2])**2)
            out = False
            for k in range(3): out |= max(Q[0, k], Q[1, k], Q[2, k]) < 0 or min(Q[0, k], Q[1, k], Q[2, k]) >= G.shape[k]
            if out: continue
            m = max(1, int(math.ceil(math.sqrt(l)*2)))
            for p in range(m+1):
                for q in range(m+1-p):
                    u = p/m; w = q/m; x = Q[0, 0]+u*(Q[1, 0]-Q[0, 0])+w*(Q[2, 0]-Q[0, 0]); y = Q[0, 1]+u*(Q[1, 1]-Q[0, 1])+w*(Q[2, 1]-Q[0, 1]); z = Q[0, 2]+u*(Q[1, 2]-Q[0, 2])+w*(Q[2, 2]-Q[0, 2])
                    if x >= 0 and y >= 0 and z >= 0 and x < n0 and y < n1 and z < n2: G[int(x), int(y), int(z)] = 0
@J
def _bins(lo, hi, o, s, n, at, L):
    """pieces by boxes of space of side s; called twice, first to count"""
    for i in range(len(lo)):
        a = np.empty(3, np.int64); b = np.empty(3, np.int64)
        for k in range(3): a[k] = max(0, int(math.floor((lo[i, k]-o[k])/s))); b[k] = min(n[k]-1, int(math.floor((hi[i, k]-o[k])/s)))
        for x in range(a[0], b[0]+1):
            for y in range(a[1], b[1]+1):
                for z in range(a[2], b[2]+1):
                    q = (x*n[1]+y)*n[2]+z
                    if len(L): L[at[q]] = i
                    at[q] += 1
@J
def _flood(E, lo, h, r, seeds, goal, c0, far, from_, s, n, at, L, P, S, st, stat):
    """cells whose middle has r+h/2 of space all round, joined by steps of h from the seeds on: on every such step a ball of radius r is free the whole way. E: distance of the marked cells in cells.
    goal: stops at the first cell marked there; far: not further than that from c0. st: 1 free and reached, 2 not free. -> the cell of the goal or -1"""
    n0, n1, n2 = E.shape; q = np.empty(1 << 16, np.int64); a = 0; b = 0; w = r+h/2; p = np.empty(3)
    D = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    def_ = len(seeds)
    while a < b or def_ > 0:
        if def_ > 0: def_ -= 1; c = seeds[def_]; last = -1; todo = 1; x = y = z = 0
        else: c = q[a]; a += 1; todo = 6; x = c//(n1*n2); y = c//n2 % n1; z = c % n2
        for t in range(todo):
            if todo == 1: e = c; i = c//(n1*n2); j = c//n2 % n1; k = c % n2; via = 6
            else:
                i = x+D[t][0]; j = y+D[t][1]; k = z+D[t][2]; via = t
                if i < 0 or j < 0 or k < 0 or i >= n0 or j >= n1 or k >= n2: continue
                e = (i*n1+j)*n2+k
            if st[i, j, k]: continue
            p[0] = lo[0]+(i+.5)*h; p[1] = lo[1]+(j+.5)*h; p[2] = lo[2]+(k+.5)*h
            if far > 0 and (p[0]-c0[0])**2+(p[1]-c0[1])**2+(p[2]-c0[2])**2 > far*far: continue
            d = E[i, j, k]*h
            if d+.867*h < w: ok = False
            elif d-1.167*h >= w: ok = True
            else:
                u = (int((p[0]-lo[0])/s)*n[1]+int((p[1]-lo[1])/s))*n[2]+int((p[2]-lo[2])/s); stat[0] += 1; ok = ball(p, w, P[L[at[u]:at[u+1]]], -1, S) < 0
            if not ok: st[i, j, k] = 2; continue
            st[i, j, k] = 1; from_[i, j, k] = via
            if goal[i, j, k] == 1: return e
            if b == len(q):
                if a > len(q)//2: q[:b-a] = q[a:b].copy(); b -= a; a = 0
                else: z_ = np.empty(2*len(q), np.int64); z_[:b] = q[:b]; q = z_
            q[b] = e; b += 1
    return -1
class Rooms:
    """the way out of the room, for what is carried by hand. A person and what he carries go where a ball goes that holds the piece in any position and is not smaller than PERSON. The search runs from the open in;
    between two neighbouring places the ball is free on the whole line, by the distance at both, so it is a swept way and no sample"""
    def __init__(s, A, stand, ends):
        s.A = A; opens = np.array([OPENS.search(k) is not None for k in A.kinds])[A.k]; s.open = stand[opens[stand]]; P = stand[~opens[stand]]; h = CELL; e = np.asarray(ends, float); no = ~np.array([k.startswith('blade.') for k in A.kinds])[A.k[P]]; Q = P[no] if no.any() else P
        lo = np.maximum(A.lo[Q].min(0)-1200, e.min(0)-16000); hi = np.minimum(A.hi[Q].max(0)+1200, e.max(0)+16000); s.lo = lo; n = np.ceil((hi-lo)/h).astype(int); s.n = n; k = ((A.hi[P] > lo-600) & (A.lo[P] < hi+600)).all(1); P = P[k]; s.P = P
        from scipy.ndimage import distance_transform_edt
        G = np.ones(n, np.uint8); _mark(G, lo, h, P, A.S); s.E = distance_transform_edt(G).astype(np.float32); del G
        s.s = 500.; s.m = np.ceil((hi-lo)/s.s).astype(np.int64)+1; at = np.zeros(int(np.prod(s.m))+1, np.int64); g = 480.+h/2; _bins(A.lo[P]-g, A.hi[P]+g, lo, s.s, s.m, at, np.empty(0, np.int64)); c = np.concatenate([[0], np.cumsum(at[:-1])]); L = np.empty(c[-1], np.int64); _bins(A.lo[P]-g, A.hi[P]+g, lo, s.s, s.m, c[:-1].copy(), L); s.at, s.L = c, L
        # the open: the upright edges of the space looked at, where no piece's own box reaches
        s.seeds = [(x*n[1]+y)*n[2]+z for x in (0, n[0]-1) for y in (0, n[1]-1) for z in range(n[2]) if not ((A.lo[stand]-400 < lo+(np.array([x, y, z])+.5)*h) & (A.hi[stand]+400 > lo+(np.array([x, y, z])+.5)*h)).all(1).any()] if len(P) else []
        s.out = {}; s.stat = np.zeros(1, np.int64)
    def go(s, r, seeds, goal, c0=np.zeros(3), far=0.): st = np.zeros(s.n, np.uint8); f = np.zeros(s.n, np.uint8); e = _flood(s.E, s.lo, CELL, float(r), np.asarray(seeds, np.int64), goal, c0, far, f, s.s, s.m, s.at, s.L, s.P, s.A.S, st, s.stat); return e, st, f
    def outside(s, r):
        if r not in s.out: _, st, f = s.go(r, s.seeds, np.zeros(s.n, np.uint8)); s.out[r] = (st, f)
        return s.out[r]
    def way(s, i, c, there=None):
        """piece i, with its middle at c in free space: is it carried out? -> None or (the middle of the ball on its way, corner by corner). The person goes past everything that stands when the step is finished.
        there: what stands at the moment this piece moves. Given, the hand between the piece and the person (ARM) goes past that and not past what is put in later"""
        r = float(s.A.rad[i])+10; R = PERSON if r <= PERSON else 50.*math.ceil(r/50); O_, f = s.outside(R); g = (c-s.lo)/CELL-.5; near = [np.floor(g).astype(int)+q for q in np.ndindex(2, 2, 2)]; near = sorted((q for q in near if (q >= 0).all() and (q < s.n).all()), key=lambda q: float(((q-g)**2).sum()))[:1]
        a = np.maximum(((c-ARM-s.lo)/CELL).astype(int)-1, 0); b = np.minimum(((c+ARM-s.lo)/CELL).astype(int)+2, s.n); w = tuple(slice(x, y) for x, y in zip(a, b)); E = s.E[w]; n = E.shape
        if not near: return None
        q = near[0]-a; seed = np.array([(q[0]*n[1]+q[1])*n[2]+q[2]]); lo = s.lo+a*CELL; o = np.zeros(1, np.int64); st = np.zeros(n, np.uint8); f2 = np.zeros(n, np.uint8)
        if there is not None:
            from scipy.ndimage import distance_transform_edt
            m = int(math.ceil(r/CELL))+3; G = np.ones([x+2*m for x in n], np.uint8); _mark(G, lo-m*CELL, CELL, there, s.A.S); E = np.full(n, 1e3, np.float32) if G.all() else distance_transform_edt(G)[m:-m, m:-m, m:-m].astype(np.float32).copy()
        e = _flood_in(E, lo, CELL, r, seed, O_[w].copy(), c, ARM, f2, s, st, s.P if there is None else there)
        if e < 0: return None
        p = np.array([e//(n[1]*n[2]), e//n[2] % n[1], e % n[2]]); one = s.trace(p, f2, lo)[::-1]; two = s.trace(p+a, f, s.lo); return np.array([c, *one, *two[1:]])
    def trace(s, p, f, lo):
        D = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]); p = p.copy(); T = [lo+(p+.5)*CELL]; last = -1
        while f[tuple(p)] != 6:
            d = int(f[tuple(p)]); p = p-D[d]; q = lo+(p+.5)*CELL
            if d == last: T[-1] = q
            else: T.append(q)
            last = d
        return T
    def through(s, T, r=PERSON):
        """doors and hatches that must stand open for this way"""
        A = s.A; out = set()
        for a, b in zip(T, T[1:]): out |= {A.kinds[A.k[j]] for j in s.open[((A.lo[s.open]-r < np.maximum(a, b)) & (A.hi[s.open]+r > np.minimum(a, b))).all(1)]}
        return sorted(out)
def _flood_in(E, lo, h, r, seed, goal, c0, far, f, s, st, P):
    """the same search in a small window: from the piece to the person"""
    P = P[(np.abs(s.A.C[P]-c0) < s.A.half[P]+far+r+h).all(1)]; m = np.array([1, 1, 1], np.int64); return _flood(E, lo, h, r, seed, goal, c0, far, f, 1e9, m, np.array([0, len(P)], np.int64), np.arange(len(P)), P, s.A.S, st, s.stat)
def in_room(A, i, off, near):
    """has the piece i, moved by off, free space round it? -> -1 or the piece that is too near"""
    return int(ball(A.C[i]+off, float(A.rad[i])+HAND, near, i, A.S))
def turned(a, deg): c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3)+s*K+(1-c)*K@K
def swing(A, i, a, o, deg, near, first=False):
    """piece i goes round the axis a through the point o by deg degrees, as a ball rolls round its race: who is struck on the whole arc. -> pieces, codes"""
    b = A.ib[i]; e = np.eye(3)[np.argmin(np.abs(a))]; u = np.cross(a, e); u /= np.linalg.norm(u); X = np.stack([u, np.cross(a, u), a]); D = A.C[near]-o; h = D@a; r = np.linalg.norm(D-h[:, None]*a, axis=1); q = A.C[i]-o; hi_ = q@a; ri = np.linalg.norm(q-hi_*a); g = A.rad[near]+A.rad[i]; ha = np.abs(a@A.R[i])@A.bh[b]; hb = (np.abs(np.einsum('k,nkj->nj', a, A.R[near]))*A.bh[A.ib[near]]).sum(1); k = (np.abs(h-hi_) < ha+hb) & (np.abs(r-ri) < g) & (near != i) & (A.G[near] == 0)
    if ri > A.rad[i]:        # a piece whose sphere lies outside the arc that the sphere of this one sweeps cannot be met: not asked
        s = 1 if deg >= 0 else -1; th = np.degrees(np.arctan2(D@X[1], D@X[0])-math.atan2(q@X[1], q@X[0]))*s % 360; w = np.degrees(np.arcsin(np.minimum(1, A.rad[near]/np.maximum(r, 1e-9))))+math.degrees(math.asin(A.rad[i]/ri))+.1; k &= (r <= A.rad[near]) | (th <= abs(deg)+w) | (th >= 360-w)
    M = lambda q: ((A.V[A.vo[A.ib[q]]:A.vo[A.ib[q]+1]].astype(float)@A.R[q].T+A.T[q]-o)@X.T, A.F[A.fo[A.ib[q]]:A.fo[A.ib[q]+1]]); Vi, Fi = M(i); out = []; codes = []; info = np.zeros(6)
    for j in near[k]:
        t = max(A.tol[b], A.tol[A.ib[j]]); c = turn_pair(Vi, Fi, *M(j), math.radians(deg), PATCH[t], EPS[t], 0, info)
        if c: out.append(j); codes.append(2 if c == 2 else 1)
        if first and out: break
    return np.array(out, np.int64), np.array(codes, np.int64)
def walk(A, i, way, near, every=False, coarse=1, part=False):
    """a way of several parts, directions in the world: (d, length) a straight leg, (axis, degrees, 'turn') a turn about the middle of the piece, (axis, degrees, 'round', x, y, z) round an axis through that point of the world. part: only the beginning of a way, that need not end in the room. -> pieces struck, pieces that share space with it already where it stands"""
    p = pose(A, i); bad = []; sh = []
    try:
        for q, w in enumerate(way):
            d = np.asarray(w[0], float)
            if len(w) > 3:
                o = np.asarray(w[3:6], float); r, c = swing(A, i, d, o, w[1], near, not every); Q = turned(d, w[1]); A.R[i] = Q@A.R[i]; A.T[i] = o+Q@(A.T[i]-o); A.C[i] = o+Q@(A.C[i]-o)
            elif len(w) > 2:
                r, c = tilt(A, i, d, w[1], near, not every, coarse); Q = turned(d, w[1]); A.R[i] = Q@A.R[i]; A.T[i] = A.C[i]+Q@(A.T[i]-A.C[i])
            else:
                r, c = A.ask(i, d, w[1], near=near, every=every, rest_ok=int(q == 0))
                if w[1] < INF: A.T[i] += d*w[1]; A.C[i] += d*w[1]
            if q == 0: bad += list(r[c == 2]); sh += list(r[c != 2])
            else: bad += list(r)
            if bad and not every: break
        if way and not part and len(way[-1]) == 2 and way[-1][1] < INF and not bad:      # the way ends in the room
            j = in_room(A, i, np.zeros(3), near) if carried(A, i) else i
            if j >= 0: bad.append(j)
    finally: put(A, i, p)
    return bad, sh
# steps with people in the hub while a blade is missing or loose. Their ways may be free: they are not called proven until the numbers say that the rotor is held and the way in is free
# steps whose drawing has an open question that its owner knows of: never called proven until the line is taken out
SETTLE = {'t4-4': 'The six brackets that should carry the 31 t of the damper have no real hold on the wall of the tower: their bolts end inside the plate of the bracket, and no weld is drawn. Its owner is to settle whether the damper stays and what then carries it. Until then nothing may hang on them.'}
if not (MOD/'tower/closed/damper_plate.npz').exists() and not list((MOD/'tower/closed').glob('damper_*.npz')): SETTLE.clear()      # the damper has gone
HUB_STEPS = [f'sea-{k}' for k in range(13, 19)]+[f'out-{k}' for k in range(1, 6)]
HOLD_FILE = HERE.parent/'analysis/strength/rotor_hold.json'       # the strength owner's: {"wind_m_s": number, "steps": {step: {"moment_MNm": number, "holds": {"pins": {"share": number}}}}}; its words are not read
WAY_FILE = HERE/'checks/hub_way.json'                             # the turning tool's owner's: {"steps": {step: {"gap_mm": smallest space beside a ball of 600 mm on the way in and out, rotor locked as in that step, "verdict": "free" | "blocked"}}}
LOCK_FILES = {s: HERE.parent/f'analysis/strength/plastic_lock_{s}far60.json' for s in (28, 20)}      # the first pair, 28 and 40, missed the rule: the movements of its two meshes differ by 22 and 25 percent, 10 are allowed; its files stay beside these. This pair has 60 mm at most far from the lock and is the last one, written down before its run. What analysis/strength/stator_plastic.py lock 28 and lock 20 write (elements in mm): the housing of a lock pin once its steel yields. {way of the push: [a row for each load: MN, balance, moves_mm, narrower_mm, and for each steel strain_pct and pct_10cm3]}
PUSH_FILE = HERE/'checks/lock_hold.json'                          # {elements: {"push_MN": {"3 pins": ..}}}: the push on the hardest pressed pin with one of the four not in, by crew/checks/lock_hold.py
PINS, WIND, TOP = 4, 12., 3.0                                    # people are in the hub only with four pins in and a mean wind up to 12 m/s with gusts a fifth higher; the housing is judged at 3.0 MN
def lock_missing():
    """What is not shown yet of the housings of the lock pins, in words; empty: they hold. The rule is the one written at the head of stator_plastic.py before its first run, worked out here from its numbers. Nothing typed by hand is read: no file, no number or a missed rule counts as not shown"""
    def rd(f):
        try: q = json.loads(f.read_text()); return q if isinstance(q, dict) else {}
        except Exception: return {}
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x); miss = []; R = {}
    for s, f in LOCK_FILES.items():
        D = rd(f)
        if len(D) < 2: miss.append(f'no sum with yielding steel for the housings of the lock pins yet, or not for both ways of the push (elements of {s} mm)'); continue
        for way, rows in D.items():
            try:
                at = lambda m: next(i for i, r in enumerate(rows) if abs(r['MN']-m) < .011)
                a, b, c = at(1.81), at(2.78), at(TOP); r = rows[c]; first = rows[a]['moves_mm']/rows[a]['MN']; last = (r['moves_mm']-rows[b]['moves_mm'])/(r['MN']-rows[b]['MN']); st = [v for v in r.values() if isinstance(v, dict)]; e10 = max(v['pct_10cm3'] for v in st); top = max(v['strain_pct'] for v in st)
                if not all(num(v) for v in (first, last, e10, top, r['narrower_mm'])) or first <= 0 or len(st) < 3: raise ValueError
                bad = [w for ok, w in ((all(q['balance'] is True for q in rows[:c+1]), 'it gives way'), (last <= 3*first, 'it gives more than three times as much at the end as at the beginning'), (r['narrower_mm'] < .6, f'the bore closes on the pin by {r["narrower_mm"]:.2f} mm'), (e10 <= 2.5 and top <= 5, f'the steel stretches by {e10:.1f} % and at worst {top:.1f} %')) if not ok]
                if bad: miss.append(f'the housing of a lock pin does not hold a push of {TOP} MN (elements of {s} mm, {way}): '+', '.join(bad))
                R[s, way] = (e10, r['moves_mm'])
            except Exception: miss.append(f'the sum with yielding steel is not complete (elements of {s} mm, {way})')
    if not miss:
        for way in {w for _, w in R}:
            q = [R.get((s, way)) for s in LOCK_FILES]
            if None in q: miss.append(f'only one mesh for this way of the push: {way}'); continue
            (e1, m1), (e2, m2) = q
            if abs(e1-e2) > max(.3, .25*max(e1, e2)) or abs(m1-m2) > .1*max(abs(m1), abs(m2)): miss.append(f'the two meshes of the housing do not agree ({way})')
    P = [v.get('push_MN') for v in rd(PUSH_FILE).values() if isinstance(v, dict) and isinstance(v.get('push_MN'), dict)]; P = [v for p in P for k, v in p.items() if k.startswith('3 pins')]
    if not P or not all(num(v) and 0 < v <= TOP for v in P): miss.append(f'no number shows that with one of the {PINS} pins out no other is pushed by more than {TOP} MN')
    return miss
def hub_held(step):
    """-> None when all numbers are there for this step, else what is missing. The four pins hold; the sum with three covers one that fails. The turning tool only turns, with nobody in the hub, and counts for nothing here"""
    def read(f):
        try: q = json.loads(f.read_text()); q = q if isinstance(q, dict) else {}
        except Exception: q = {}
        x = q.get('steps'); x = x.get(step) if isinstance(x, dict) else None; return q, x if isinstance(x, dict) else {}
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x); H, a = read(HOLD_FILE); _, b = read(WAY_FILE); miss = lock_missing(); hs = a.get('holds') if isinstance(a.get('holds'), dict) else {}; q = hs.get('pins') if isinstance(hs.get('pins'), dict) else {}
    if not (num(q.get('share')) and 0 < q['share'] < 1 and num(a.get('moment_MNm'))): miss.append('no number shows that the lock pins themselves hold the rotor in this step')      # the number is for two pins alone: harder on each pin than three
    if not (num(H.get('wind_m_s')) and H['wind_m_s'] >= WIND): miss.append(f'the load on the pins is not worked out for a mean wind of {WIND:.0f} m/s')
    if not (num(b.get('gap_mm')) and b['gap_mm'] >= 0 and b.get('verdict') == 'free'): miss.append('no free way into the hub and out of it is shown yet with the rotor locked as it stands in this step')
    return 'People work inside the hub: '+'; '.join(miss) if miss else None
def print_of(*more):
    """print of what a result depends on: the solids (parts lists, sizes and times of the meshes), the shaft, the declared fits, and the files named. A result with the same print is not computed again"""
    h = hashlib.md5()
    for d in sorted(MOD.iterdir()):
        if (d/'closed/parts.json').exists(): h.update((d/'closed/parts.json').read_bytes()); [h.update(f'{q.name} {(t := q.stat()).st_size} {int(t.st_mtime)}'.encode()) for q in sorted((d/'closed').glob('*.npz'))]
    for f in [OUT/'now/closed/frames.json', HOLD_FILE, WAY_FILE, PUSH_FILE, *LOCK_FILES.values(), *sorted((HERE/'fits').glob('*.json')), HERE/'order_engine.py', *more]: h.update(pathlib.Path(f).read_bytes() if pathlib.Path(f).exists() else b'-')
    return h.hexdigest()
def aside(files):
    """results that no longer count are moved to a folder of their own, named by the time; nothing is cleared"""
    import shutil; files = [f for f in files if f.exists()]
    if files: d = CACHE/time.strftime('old/%m%d-%H%M%S'); d.mkdir(parents=True, exist_ok=True); [shutil.move(str(f), str(d/f.name)) for f in files]
TIME_OUT = float(os.environ.get('STEP_LIMIT', 2700))      # seconds for one step; the longest that ended took 730. One that never ends must not hold up the verdict of the others
def many(tasks, jobs, what):
    """runs the command lines of tasks {name: arguments}, at most `jobs` at a time, each with its own log in ORDER_DIR/log; -> {name: exit code}"""
    import subprocess
    L = CACHE/'log'; L.mkdir(parents=True, exist_ok=True); wait = list(tasks.items()); on = {}; end = {}
    while wait or on:
        while wait and len(on) < jobs:
            n, a = wait.pop(0); f = open(L/f'{what}_{n}.log', 'w'); on[n] = (subprocess.Popen([sys.executable, *a], stdout=f, stderr=subprocess.STDOUT, env={**os.environ, 'NUMBA_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1'}), time.time())
        time.sleep(.5)
        for n, (p, t) in list(on.items()):
            if p.poll() is None and time.time()-t > TIME_OUT: p.kill(); p.wait(); say(what, n, f'STOPPED after {TIME_OUT:.0f} s without an answer: counts as not {what}ned' if what == 'plan' else f'STOPPED after {TIME_OUT:.0f} s without an answer: counts as not done')
            if p.poll() is not None:
                end[n] = p.returncode; del on[n]; r = [x for x in (L/f'{what}_{n}.log').read_text().splitlines() if x.strip()]; say(what, n, f'{time.time()-t:.0f} s', '' if p.returncode in (0, 1) and 'Traceback' not in '\n'.join(r) else 'FAILED '+(r[-1][:200] if r else ''), f'{len(end)} of {len(tasks)}')
    return end
# balls and rollers that go into their race through a hole: (what rolls, the plug of the hole)
RACES = [(r'^yaw\.yaw_ball_', r'^yaw\.yaw_ring_plug_\d'), (r'^hub\.pitch_ball', r'^hub\.pitch_ring_plug(_\d)?$'), (r'^transition\.slew_ball$', r'^transition\.slew_ring_plug$')]
ROW = 'last ball or spacer of a closed row: it goes through the filling hole only after the others have been pushed together. Measured here: the gaps of the row add up to more than that needs, and nothing but its two neighbours stands in its way. The pushing itself is not tried'
def last_of_row(A, i, way, near):
    """is this the piece that closes a full row, and may it go in as told in ROW? -> True or False"""
    rx = next((b for b, _ in RACES if re.search(b, A.kinds[A.k[i]])), None); turn = next((w for w in way if len(w) > 5), None)
    if rx is None or turn is None: return False
    a = np.asarray(turn[0], float); a = a/np.linalg.norm(a); o = np.asarray(turn[3:6], float); hit = np.array([re.search(rx, k) is not None for k in A.kinds])[A.k]; own = np.flatnonzero(hit & (A.frame == A.frame[i])); D = A.C[own]-o; own = own[np.abs(D@a-(A.C[i]-o)@a) < 30]
    here = near[np.isin(near, own)]
    if len(here) != len(own)-1 or len(own) < 6: return False             # one is gone already: no longer the last
    two = here[np.argsort(np.linalg.norm(A.C[here]-A.C[i], axis=1))[:2]]; need = 0.; gap = 1e9; half = lambda j, t: float(np.abs(t@A.R[j])@A.bh[A.ib[j]])
    for j in two:
        t = A.C[j]-A.C[i]; far = np.linalg.norm(t); t /= far; need += max(0., half(i, t)+half(j, t)-far)+1; lo, hi = 0., 20.
        while hi-lo > .05:
            l = (lo+hi)/2; r, c = A.ask(i, t, l, near=np.array([j])); lo, hi = (lo, l) if len(r) and c[0] == 2 else (l, hi)
        gap = min(gap, lo-TOL[0])                                     # it is called struck only when it is that deep
    return gap > 0 and gap*len(own) > need and not walk(A, i, way, near[~np.isin(near, two)])[0]
def crowd_(A, I, P, d, L=INF, off=None, rest_ok=1, both=False):
    """pairs (moving, standing) that meet when the body I leaves along d, by L, from off on"""
    d = np.asarray(d, float); off = np.zeros(3) if off is None else np.asarray(off, float); B = np.linalg.svd(np.eye(3)-np.outer(d, d))[0][:, :2].T; q = lambda X, o: np.stack([*((A.C[X]+o)@B.T).T, (A.C[X]+o)@d], 1); a, b = q(I, off), q(P, 0.); ra, rb = A.rad[I], A.rad[P]
    lo, hi = (a-ra[:, None]).min(0), (a+ra[:, None]).max(0); k = ((b[:, :2]+rb[:, None] > lo[:2]) & (b[:, :2]-rb[:, None] < hi[:2])).all(1) & (b[:, 2]+rb > lo[2]) & (b[:, 2]-rb < hi[2]+L); P = P[k]; b, rb = b[k], rb[k]
    if not len(P): return ([], []) if both else []
    lo, hi = (b-rb[:, None]).min(0), (b+rb[:, None]).max(0); k = ((a[:, :2]+ra[:, None] > lo[:2]) & (a[:, :2]-ra[:, None] < hi[:2])).all(1) & (a[:, 2]-ra < hi[2]); I = I[k]; by = np.empty((20000, 2), np.int64); c = np.empty(20000, np.int64); A.G[I] = 1
    m = min(crowd(I, d, float(L), off, P, A.S, A.G, A.stat, by, c, rest_ok), 20000); A.G[I] = 0; A.grow()
    if both: return by[:m][c[:m] == 2].tolist(), by[:m][c[:m] == 1].tolist()
    return by[:m][(c[:m] == 2) if rest_ok else (c[:m] > 0)].tolist()
# the rotor is locked for a blade in the lock hole nearest to "this blade level" (holes every 9 degrees): degrees round the shaft on from the drawing. Blade 1 exactly level, 2 and 3 three degrees off
LOCKED = {'sea-13': 90, 'sea-15': 330, 'sea-17': 210, 'out-5': 90} if (MOD/'genrotor/closed/brake_dowel.npz').exists() else {'sea-13': 90, 'sea-15': 333, 'sea-17': 207, 'out-5': 90}      # new disc: 36 holes; old: 40
def crowd_at(A, G, near, d, step):
    """like crowd_ (both), for a body that is fitted to the rotor while it stands turned: against the rotor as drawn (blade and rotor turn together), against all that does not turn at the angle of the lock"""
    deg = LOCKED.get(step)
    if deg is None: return crowd_(A, G, near, d, both=True)
    fr = np.asarray(A.frame)[near]; rot = np.array([str(f).startswith(('rotor', 'pitch_', 'blade_')) for f in fr], bool); by, sh = crowd_(A, G, near[rot], d, both=True) if rot.any() else ([], []); P = near[~rot]
    if len(P):
        S = np.array(json.loads((OUT/'now/closed/frames.json').read_text())['nacelle_shaft'], float); Q = turned(S[:3, 0], deg); o = S[:3, 3]*1000; keep = [pose(A, i) for i in G]
        for i in G: A.R[i] = Q@A.R[i]; A.T[i] = Q@(A.T[i]-o)+o; A.C[i] = Q@(A.C[i]-o)+o
        b, c = crowd_(A, G, P, Q@np.asarray(d, float), both=True)
        for i, p in zip(G, keep): put(A, i, p)
        by, sh = by+b, sh+c
    return by, sh
@J
def fill(K, X, a, b):
    n = 0
    for i in range(len(a)): n += _put(K, X, a[i], b[i])
    return n
def make(v, g, name): v = v.astype(np.float32); t = leaves(v, g.astype(np.int32)); return v, t[0], t, own_dirs(v.astype(float), t[0], loose(name))
# without one of these the machine has a hole and every way through it looks free
MAIN = {'hub': 'hub_casting spinner_panel_1 spinner_nose_shell pitch_ring_fixed pitch_ring_moving', 'blade': 'shell_ss shell_ps root_insert root_stud root_nut cable_lug', 'bearing': 'main_shaft nose srb_outer srb_inner carb_outer carb_inner nose_bolt', 'genrotor': 'rim_segment disc_ring box_ring_outer box_ring_inner rim_end_flange brake_disc_segment_x', 'stator': 'stator_disc stator_hub_tube drum_hoop seal_carrier flange_bolt',
        'yaw': 'bedplate yaw_ring_fixed yaw_ring_moving girder_web_outer girder_web_inner caliper_carrier yaw_drive_ring drive_nose yaw_pinion yaw_ring_bolt', 'electrical': 'control_bundle_3', 'cooling': 'filter_house_shell', 'deck': 'crane_beam deck_cross_beam yaw_hatch', 'cover': 'panel_outer_skin lift_panel_outer_skin tower_collar_plate', 'tower': 'tower_shell tower_top_flange tower_floor_beam tower_stud_0 tower_stud_1 tower_stud_2 tower_stud_3',
        'transition': 'pile_flange tp_flange_foot tp_stud '+' '.join(f'transition_piece_can_{i}' for i in range(1, 5))}
def cans(d):
    """the pile is a row of cans, as many as the design has plates and seams: not counted, but laid end to end. They must reach without a gap (5 mm for a weld) from the foot of the pile in cad/params.py to its flange. -> what is wrong"""
    if str(HERE.parent/'cad') not in sys.path: sys.path.append(str(HERE.parent/'cad'))
    import params
    try:
        L = {}
        for p in json.loads((d/'parts.json').read_text()):
            if re.fullmatch(r'pile_can_\d+|pile_flange', p['name']): z = np.load(d/(p['name']+'.npz'))['V'][:, 2].astype(float)*1000+np.array(p['matrices'][0], float)[2, 3]*1000; L[p['name']] = (z.min(), z.max())
        top = L.pop('pile_flange'); q = sorted(L.values()); foot = min(a for a, b, t in params.PILE_T)*1000
        if not q or abs(q[0][0]-foot) > 5: return [f'transition.pile_can: the pile does not reach down to its foot at {foot/1000:.1f} m']
        return [f'transition.pile_can: a gap in the pile at {a[1]/1000:.2f} m' for a, b in zip(q, [*q[1:], top]) if b[0]-a[1] > 5]
    except Exception as e: return [f'transition.pile_can: the cans of the pile cannot be read, {type(e).__name__} {str(e)[:60]}']
def gate(only=None, names=()):
    """stops the program, with the names, when a shape was lost while the solids were drawn ("bad" in sum.json), a module or a main part is absent, or a kind the caller needs is not built"""
    lost = []
    for m, w in MAIN.items():
        if only and m not in only: continue
        d = MOD/m/'closed'
        if not (d/'parts.json').exists() or not (d/'sum.json').exists(): lost.append(f'{m}: not drawn at all'); continue
        have = {p['name'] for p in json.loads((d/'parts.json').read_text())}; lost += [f'{m}.{b[0]}: could not be drawn, {str(b[1])[:90]}' for b in json.loads((d/'sum.json').read_text()).get('bad', [])]+[f'{m}.{n}: not built' for n in w.split() if n not in have]+[f'{n}: named in the order, not built' for n in names if n.startswith(m+'.') and n.split('.', 1)[1] not in have]
        if m == 'transition': lost += cans(d)
    b = MOD/'base/closed/sum.json'; lost += [f'base.{x[0]}: could not be drawn' for x in (json.loads(b.read_text()).get('bad', []) if b.exists() else [])]
    if lost: print(f'STOPPED, nothing was planned or checked: {len(lost)} shapes are missing in {MOD}\n  '+'\n  '.join(lost[:80]), flush=True); sys.exit(3)
def load(only=None, extra=()):
    """the closed solids of all modules, or of some, and further bodies (name, 0, V, F); bodies split once and kept in ORDER_DIR"""
    gate(only)
    import clash
    gone = {n for b in clash.BUILDERS if (MOD/b/'closed/parts.json').exists() for n in clash.replaces(b)}; B, I = [], []; (CACHE/'bodies3').mkdir(parents=True, exist_ok=True); lost = []; stuff = {}
    # tools drawn in modules of their own are no part of the machine. Read is only the turning tool; the pulling frame (puller) comes in with its steps, when the hatches of the working deck are drawn
    for d in [*sorted(MOD.iterdir()), *([TOOLS/'turner'] if (TOOLS/'turner').exists() and (not only or 'turner' in only) else [])]:
        f = d/'closed/parts.json'
        if not f.exists(): continue
        P = json.loads(f.read_text())
        if only and not (d.name in only or (d.name == 'base' and any(r['group'] in only for r in P))): continue
        cf = CACHE/'bodies3'/f'{d.name}.pkl'
        try: old = pickle.loads(cf.read_bytes())
        except Exception: old = {}
        new = {}; fresh = 0; stuff.update({f'{r["group"] if d.name == "base" else d.name}.{r["name"]}': (r['material'], r.get('fill', 1.) or 1.) for r in P})
        for r in P:
            if d.name == 'base' and r['name'] in gone: continue
            mod = r['group'] if d.name == 'base' else d.name; q = d/'closed'/(r['name']+'.npz')
            for t in range(3):
                try:
                    st = q.stat(); st = (st.st_mtime_ns, st.st_size, r['solids'])
                    if r['name'] in old and old[r['name']][0] == st: L = old[r['name']][1]
                    else: z = np.load(q); L = [make(v, g, f'{mod}.{r["name"]}') for v, g in clash.bodies(z['V'].astype(float)*1000, z['F'].astype(np.int64), r['solids'])]; fresh += 1
                    break
                except Exception: L = None; time.sleep(1)          # the module is just being swapped
            if L is None: lost.append(f'{mod}.{r["name"]}'); continue
            new[r['name']] = (st, L); A = np.array(r['matrices'], float); A[:, :3, 3] *= 1000; fr = r['frame'] if isinstance(r['frame'], list) else [r['frame']]*len(A)
            for b, (v, g, t, u) in enumerate(L): B.append((f'{mod}.{r["name"]}', b, v, g, t, u)); I += [(len(B)-1, A[c], fr[c], c*len(L)+b) for c in range(len(A))]
        if fresh or len(new) != len(old): t = cf.with_suffix(f'.{os.getpid()}'); t.write_bytes(pickle.dumps(new, 4)); os.replace(t, cf)
    if lost: say('files that could not be read:', *lost)
    for q in extra: B.append(q); I.append((len(B)-1, np.eye(4), 'tool', 0))
    A = Asm(B, I, 23); weigh(A, stuff); return A

