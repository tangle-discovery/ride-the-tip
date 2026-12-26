"""One structured hexahedral mesh for one blade in its periodic sector, written straight as an OpenFOAM polyMesh.
Every layer of the mesh lies on a cylinder about the axis of rotation. On each cylinder: a ring of cells round the blade section (O), which grows from the wall into the rectangle
round it, blocks of cells between that rectangle and the two periodic sides, and blocks upstream and downstream. Outboard of the tip the hole left by the blade is filled with a ring of cells growing inwards from the thin ones of the wall and a block in its middle, so the tip is a flat end, as drawn.
  python mesh.py CASE_DIR --rotor phase6|ours --level quick|coarse|fine|extra [--pitch deg] [--cone deg] [--bent file.json] [--disc]"""
import argparse, json, math, pathlib, sys, numpy as np
import shapes

DISC = dict(r_hub=5.3, Ro=1.10, back=(4.8, .04), ns=44, Ko=.6)      # --disc: only the disc that turns in front of the tower, all blades: hub radius of the spinner, outer radius in rotor radii, rear face x = a+b(r-r_hub) that clears generator, nacelle and tower, cells beside the ring, stations outboard

LEVEL = {   # nT cells across the trailing edge, nS along each face, na sides, J wall to rectangle, Kb along the blade, Ko outboard, Hu/Hd up/downstream, ns beside, Ji inwards from the wall line outboard of the tip, cell size r against 'fine' in all three directions; only the first cell at the wall is the same on every mesh
 'quick':  dict(nT=4, nS=44, na=22, J=42, Kb=38, Ko=20, Hu=13, Hd=16, ns=6, Ji=9, r=1.90),
 'coarse': dict(nT=6, nS=60, na=30, J=56, Kb=52, Ko=27, Hu=17, Hd=22, ns=9, Ji=11, r=1.38),
 'fine':   dict(nT=8, nS=83, na=40, J=77, Kb=72, Ko=36, Hu=24, Hd=30, ns=13, Ji=13, r=1.00),
 'extra':  dict(nT=10, nS=115, na=56, J=106, Kb=99, Ko=50, Hu=33, Hd=41, ns=18, Ji=15, r=.725)}
ROTOR = {   # n blades; outer radius, up- and downstream length in rotor radii; half height of the ring's rectangle; viscosity and relative speed for the first cell
 'phase6': dict(n=2, Ro=math.sqrt(24.4*36.6/math.pi)/5.029, up=4., down=8., half=.5, nu=1.46e-5, V=lambda r: math.hypot(7.5398*r, 10.)),
 'ours':   dict(n=3, Ro=10., up=6., down=10., half=.42, nu=1.48e-5, V=lambda r: math.hypot(.75*r, 9.))}

def stretch(n, a, b, L=1.):
    """n cells over L, first a, last b (Vinokur): returns n+1 places"""
    A, B = math.sqrt(b/a), L/(n*math.sqrt(a*b)); u = np.linspace(0, 1, n+1)
    if abs(B-1) < 1e-3: s = u*(1+2*(B-1)*(u-.5)*(1-u))
    elif B > 1:
        d = 1.; lo, hi = 1e-6, 200.
        for _ in range(200):
            d = (lo+hi)/2; lo, hi = (d, hi) if math.sinh(min(d, 700))/d < B else (lo, d)
        s = .5*(1+np.tanh(d*(u-.5))/math.tanh(d/2))
    else:
        lo, hi = 1e-6, math.pi-1e-6
        for _ in range(200):
            d = (lo+hi)/2; lo, hi = (d, hi) if math.sin(d)/d > B else (lo, d)
        s = .5*(1+np.tan(d*(u-.5))/math.tan(d/2))
    return L*s/(A+(1-A)*s)
def geometric(n, h, L):
    """n cells over L, the first h, each larger than the one before by one factor"""
    lo, hi = 1+1e-9, 4.
    for _ in range(200): g = (lo+hi)/2; lo, hi = (g, hi) if h*(g**n-1)/(g-1) < L else (lo, g)
    return h*(g**np.arange(n+1)-1)/(g-1), g

def radii(S, lv, ro, disc=False):
    R, rh = S['R'], S['r_hub']; f = lv['r']; dt = 6e-5*R*f*(1.5 if ro == 'ours' else 3.); mid = 1.3*(R-rh)/lv['Kb']
    a = stretch(lv['Kb'], .45*mid, dt, R-rh)+rh
    if ro == 'ours':                                                   # where the blunt trailing edge narrows quickly, cells on its small radius would slide past each other along the blade (their middles shift by length^2/12 times the change of 1/radius per metre,
        P = S['P']; w = np.linalg.norm(P[:, shapes.NC]-P[:, shapes.NC+2*shapes.NF], axis=1); rp = np.hypot(P[..., 1], P[..., 2])[:, 0]; x = np.linspace(rh, R, 4000)      # in cell heights): stations go where that change is, in one pattern for every mesh. Our first runs broke up at r = 82 m on this
        k = 2/np.interp(x, rp, w); n = int(1.5/(x[1]-x[0])); k = np.convolve(np.pad(k, 4*n, mode='edge'), np.hanning(4*n+1)/np.hanning(4*n+1).sum(), 'same')[4*n:-4*n]; need = np.sqrt(np.abs(np.gradient(k, x))/12/1.4)*(x < .97*R)
        f_ = LEVEL['fine']; b = stretch(f_['Kb'], .45*1.3*(R-rh)/f_['Kb'], 6e-5*R*1.5, R-rh)+rh; old = np.gradient(np.interp(x, b, np.arange(len(b))), x); new = np.sqrt(old**2+need**2); more = np.trapezoid(new, x)/np.trapezoid(old, x); Kb = 2*round(lv['Kb']*more/2)
        own = np.gradient(np.interp(x, a, np.arange(len(a))), x)*new/old; c = np.r_[0, np.cumsum((own[1:]+own[:-1])/2*np.diff(x))]; a = np.interp(np.linspace(0, c[-1], Kb+1), c, x); a[0], a[-1] = rh, R; dt = a[-1]-a[-2]
    far = ((DISC['Ro'] if disc else ROTOR[ro]['Ro'])-1)*R; Ko = lv['Ko']
    if ro == 'ours' and not disc:                                      # outboard the stations spread no faster than on the published rotor's mesh of the same level
        q = ROTOR['phase6']; g0 = geometric(lv['Ko'], 6e-5*5.029*f*3., (q['Ro']-1)*5.029)[1]
        while geometric(Ko, dt, far)[1] > g0: Ko += 1
    o, g = geometric(Ko, dt, far); return np.r_[a, R+o[1:]], len(a)-1, g

def sections(S, r, Kb):
    """cuts the surface with cylinders of radius r: arc r*phi and x of every surface line. Outboard of the tip the last section goes on, straight out"""
    P = S['P']; rr = np.hypot(P[..., 1], P[..., 2]); ph = np.arctan2(P[..., 1], P[..., 2]); out = np.zeros((len(r), P.shape[1], 2))
    for i in range(P.shape[1]):
        q = np.minimum(r, S['R']); out[:, i, 0] = np.interp(q, rr[:, i], ph[:, i])*q; out[:, i, 1] = np.interp(q, rr[:, i], P[:, i, 0])
    m = out[Kb].mean(0)
    for k in range(Kb+1, len(r)): out[k] = out[Kb]
    return out
def wall_points(sec, lv):
    """nT cells round the trailing edge, nS along the suction side, nT round the nose, nS back"""
    nT, nS = lv['nT'], lv['nS']; NC, NF = shapes.NC, shapes.NF; f = lv['r']; out = []
    arc = lambda q: np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; at = lambda q, d, u: np.c_[np.interp(u, d, q[:, 0]), np.interp(u, d, q[:, 1])]
    for p in sec:
        cap = np.r_[p[NC+2*NF:-1], p[:NC+1]]; ss, ps = p[NC:NC+NF+1], p[NC+NF:NC+2*NF+1]; dc, ds, dp = arc(cap), arc(ss), arc(ps); hc = dc[-1]/nT; hn = .0032*f*ds[-1]
        nose = nT//2; w = at(cap, dc, np.linspace(0, dc[-1], nT+1)); h1 = min(max(hc, .0006*f*ds[-1]), .012*f*ds[-1])
        a = stretch(nS, h1, hn, ds[-1]-nose*hn); b = stretch(nS, hn, h1, dp[-1]-nose*hn)+nose*hn
        out.append(np.r_[w[:-1], at(ss, ds, a), at(ps[:nose+1], dp[:nose+1], [])[:0], at(ss, ds, ds[-1]-hn*np.arange(nose-1, 0, -1)), at(ps, dp, hn*np.arange(nose)), at(ps, dp, b)][:2*(nT+nS)+1])
    return np.array(out)                                              # [K, N+1, 2]; the first point is the pressure end of the cap and equals the last

def blow_up(W, r, lv, S, Kb):
    """outboard of the tip nothing has to be thin: the section's line opens into a rounded box that widens with the distance, or the far field would be made of needles"""
    nT, nS = lv['nT'], lv['nS']; u = np.linspace(-1, 1, nT+1); v = np.linspace(1, -1, nS+1); q = np.concatenate([np.c_[1+.12*(1-u*u), .6*u], np.c_[v, .6+.15*(1-v*v)][1:], np.c_[-1-.12*(1-u*u), -.6*u][1:], np.c_[-v, -.6-.15*(1-v*v)][1:]]); T = W[Kb]; m = T[:-1].mean(0); c = np.ptp(T[:, 0])
    for k in range(Kb+1, len(r)):
        d = r[k]-S['R']; u = min(d/(.25*S['R']), 1); w = u*u*(3-2*u); a = .5*c+.035*d; W[k] = m+(1-w)*(T-m)*(a/(.5*c))+w*a*q
    return W
def ring(W, sec, r, lv, ro, S, disc=False):
    """from the wall to the rectangle. Lines leave the wall at right angles, are carried outwards by a marching front, and then an elliptic smoother joins them to the rectangle"""
    R0 = ROTOR[ro]; nT, nS, na = lv['nT'], lv['nS'], lv['na']; N = 2*(nT+nS); nb = N//2-na; K = len(r); W = W[:, :N]
    full = np.pi/R0['n']*r; lo = lambda a, b: (a**-6.+b**-6.)**(-1/6); cs = float(np.interp(.96*S['R'], r, np.ptp(W[..., 0], axis=1))); ct = float(np.interp(S['R'], r, np.ptp(W[..., 0], axis=1))); H0 = min(R0['half']*S['R'], 11*cs); H = np.interp(r/S['R'], [.72, 1.], [H0, min(H0, 24*ct)])*np.maximum(1, r/S['R']); halfw = lo(.86*full, 1.6*H); H = lo(H, 2.*halfw[0]+.6*(halfw-halfw[0])); xc = W[..., 1].mean(1); c = np.maximum(np.ptp(W[..., 0], axis=1), np.ptp(W[..., 1], axis=1))
    if disc: H = DISC['back'][0]+DISC['back'][1]*(r-r[0])-xc; halfw = lo(.8*full, 1.6*H)
    # rectangle: side +y (na cells, middle at the trailing edge), side +x (nb), side -y (na), side -x (nb)
    ta = np.linspace(-1, 1, na+1); ta = .45*ta+.55*np.sinh(2.4*ta)/math.sinh(2.4); Q = np.zeros((K, N, 2)); i0 = nT//2-na//2
    tb = np.linspace(-1, 1, nb+1); tbk = .4*tb+.6*np.sinh(2.6*tb)/math.sinh(2.6)
    side = [np.stack([np.ones(na), ta[:-1]], 1), np.stack([-tbk[:-1], np.ones(nb)], 1), np.stack([-np.ones(na), -ta[:-1]], 1), np.stack([tbk[:-1], -np.ones(nb)], 1)]
    sq = np.roll(np.concatenate(side), i0, 0); Q[..., 0] = sq[None, :, 0]*halfw[:, None]; Q[..., 1] = xc[:, None]+sq[None, :, 1]*H[:, None]
    gap = np.minimum(halfw-np.abs(W[..., 0]).max(1), H-np.abs(W[..., 1]-xc[:, None]).max(1)); D0 = np.minimum(.42*c, .3*gap)
    M1, M2 = 26, 40; d, _ = geometric(M1, .0012, 1.); P = W.copy(); G = [P.copy()]; roll = lambda a, s: np.roll(a, s, 1)
    def normal(P, passes):
        t = roll(P, -1)-roll(P, 1); t0, t1 = P-roll(P, 1), roll(P, -1)-P; t = t0/np.linalg.norm(t0, axis=2, keepdims=True)+t1/np.linalg.norm(t1, axis=2, keepdims=True); n = np.stack([t[..., 1], -t[..., 0]], 2)
        n = n*np.sign((n*(P-P.mean(1, keepdims=True))).sum((1, 2)))[:, None, None]
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        for _ in range(passes): n = n+.5*(.5*(roll(n, 1)+roll(n, -1))-n); n /= np.linalg.norm(n, axis=2, keepdims=True)
        return n
    for j in range(M1):
        step = (d[j+1]-d[j])*D0[:, None, None]; sub = 4
        for _ in range(sub):
            P = P+step/sub*normal(P, 2+j); s = np.linalg.norm(P-roll(P, 1), axis=2); sp = roll(s, -1); nu = np.clip(.45*(d[j+1]*D0[:, None]/(.5*(s+sp)+1e-12))/4, 0, .45)*min(1, j/6)       # points slide along the front towards even spacing once the front is further out than they are apart
            t = roll(P, -1)-roll(P, 1); t /= np.linalg.norm(t, axis=2, keepdims=True); P = P+(.35*nu*(sp-s))[..., None]*t+ (.12*nu)[..., None]*(.5*(roll(P, 1)+roll(P, -1))-P)
        G.append(P.copy())
    h0 = (d[-1]-d[-2])*D0; L = np.linalg.norm(Q-P, axis=2)
    U = np.array([geometric(M2, h0[k], L[k].mean())[0]/L[k].mean() for k in range(K)])                                      # [K, M2+1]
    flat = np.clip(2.2-np.maximum(halfw/H, H/halfw), 0, 1)[:, None, None]; n = normal(P, 40); X = np.zeros((K, N, M2+1, 2))
    for j in range(M2+1):
        u = U[:, j][:, None, None]; m = .7*L[..., None]*n; h00, h10, h01 = 2*u**3-3*u**2+1, u**3-2*u**2+u, 3*u**2-2*u**3; w = np.clip(1-u*1.2, 0, 1)*flat
        X[:, :, j] = (P*(1-u)+Q*u)*(1-w*.6)+w*.6*(h00*P+h10*m+h01*Q)
    X[:, :, -1] = Q; X = np.concatenate([np.stack(G[18:-1], 2), X], 2); X = smooth(X, 3000)
    G = np.concatenate([np.stack(G[:18], 2), X], 2)                     # [K, N, M1+M2+1, 2]
    return G, Q, xc, halfw, H, full, i0, nb
def smooth(X, sweeps):
    """Winslow's equations with control functions taken from the starting mesh (its spacing along the lines), point by point with over-relaxation, cylinder by cylinder; stops when nothing moves by more than 1e-5 of the rectangle"""
    xe = (X[:, :, 2:]-X[:, :, :-2])/2; xee = X[:, :, 2:]-2*X[:, :, 1:-1]+X[:, :, :-2]; psi = -(xe*xee).sum(3)/np.maximum((xe*xe).sum(3), 1e-30); psi = np.clip(psi.mean(1), -.9, .9)
    def along(p):                                                     # how the spacing changes from point to point on a closed line
        a = np.linalg.norm(np.roll(p, -1, 1)-p, axis=2); b = np.roll(a, 1, 1); return -(a-b)/((a+b)/2)
    M = X.shape[2]; t = np.linspace(0, 1, M)[None, None]; phi = np.clip(along(X[:, :, 0])[..., None]*(1-t)+along(X[:, :, -1])[..., None]*t, -.8, .8)
    try: from numba import njit
    except ImportError: njit = lambda f: f
    @njit
    def run(X, psi, phi, sweeps):
        K, N, M, _ = X.shape; far = 0
        for k in range(K):
            size = np.abs(X[k, :, M-1]).max()
            for it in range(sweeps):
                big = 0.; w = .9 if it < 60 else 1.35
                for i in range(N):
                    p, m = (i+1) % N, (i-1) % N
                    for j in range(1, M-1):
                        e0, e1 = (X[k, i, j+1, 0]-X[k, i, j-1, 0])/2, (X[k, i, j+1, 1]-X[k, i, j-1, 1])/2; f0, f1 = (X[k, p, j, 0]-X[k, m, j, 0])/2, (X[k, p, j, 1]-X[k, m, j, 1])/2
                        a, g, b = e0*e0+e1*e1, f0*f0+f1*f1, e0*f0+e1*f1; q = psi[k, j-1]; o = phi[k, i, j]
                        for d in range(2):
                            c = (X[k, p, j+1, d]-X[k, p, j-1, d]-X[k, m, j+1, d]+X[k, m, j-1, d])/4
                            n = (a*((1+o/2)*X[k, p, j, d]+(1-o/2)*X[k, m, j, d])+g*((1+q/2)*X[k, i, j+1, d]+(1-q/2)*X[k, i, j-1, d])-2*b*c)/(2*(a+g)); h = w*(n-X[k, i, j, d]); X[k, i, j, d] += h; big = max(big, abs(h))
                if big < 1e-5*size: break
            far = max(far, it)
        return far
    print('smoother: at most', run(X, psi, phi, sweeps)+1, 'sweeps'); return X
def layers(G, r, c, S, lv, ro, Kb):
    """puts the cells along every line. The first 62 % of them follow one and the same profile everywhere on the blade, y+ near 1 at 75 % of the span and 3 % of the chord there in height, and only the rest adapts to the length
    of the line. If the thickness of neighbouring layers changed differently along the blade, the centres of cells 0.04 mm thick and 0.6 m long would slide past each other, and the solver would see faces at 89 degrees"""
    from scipy.interpolate import CubicSpline
    K, N, M, _ = G.shape; J = lv['J']; R0 = ROTOR[ro]; out = np.zeros((K, N, J+1, 2)); k0 = int(np.argmin(abs(r-.75*S['R']))); V = R0['V'](r[k0]); Re = V*c[k0]/R0['nu']; ut = V*math.sqrt(.5*.058*Re**-.2*1.35)
    h = 2*R0['nu']/ut; Jb = round(.62*J); base, g = geometric(Jb, h, .03*c[k0]); h1 = np.full(K, h); q = 1.; long, step, hf = False, 0, h; print(f'wall layers: first {h*1000:.4f} mm, growth {g:.3f}, {Jb} of {J} within {base[-1]:.4f} m')
    for k in range(K):
        d = np.concatenate([np.zeros((N, 1)), np.cumsum(np.linalg.norm(np.diff(G[k], axis=1), axis=2), 1)], 1); L = d[:, -1]
        if k > Kb: q = min(q*1.6, q+.35*(r[k]-r[k-1])/base[-1], max(q, .3*L.min()/base[-1]))                            # outboard of the tip there is no wall: the layers thicken, by no more than 1.6 from station to station and 0.35 of the distance between them
        long = max(long, k > Kb and r[k]-r[k-1] > 1400*h*q); step = step+1 if long else 0                                # further out no cell may be more than 1400 times as long as thick, what the mesh of the published rotor keeps by itself: ours, with
        w = min(1., step/6)                                                                                              # ten radii of far field, had 150,000, and the solver broke up there. Within six stations the layers go over into one even growth over the whole line
        h1[k] = h*q; e = (base[-1]-base[-2])*q*g; LL = np.geomspace(L.min()*.999, L.max()*1.001, 12); tab = np.array([stretch(J-Jb, e, .085*l*lv['r']**.9, l-q*base[-1]) for l in LL])
        for i in range(N):
            u = np.interp(np.log(L[i]), np.log(LL), np.arange(12)); m = min(int(u), 10); t = tab[m]*(1-u+m)+tab[m+1]*(u-m); s = np.r_[base[:-1]*q, q*base[-1]+t*(L[i]-q*base[-1])/t[-1]]; s[-1] = L[i]
            if long and i == 0: hf = max(h*q, min((r[k]-r[k-1])/1400, 2.2*hf, .4*L.min()/J))
            if long: s[1:] = np.exp((1-w)*np.log(s[1:])+w*np.log(geometric(J, hf, L[i])[0][1:])); s[-1] = L[i]
            out[k, i] = CubicSpline(d[i], G[k, i])(s); out[k, i, 0] = G[k, i, 0]; out[k, i, -1] = G[k, i, -1]
        if long: h1[k] = np.linalg.norm(out[k, :, 1]-out[k, :, 0], axis=1).min()
    return out, h1
def fill(loop, nT, nS, Ji, h):
    """inside of the section line: Ji cells inwards from every point of it, the first h, and in the middle a block of nT cells across and nS along. Returns ring points [N, Ji+1, 2], block [nS+1, nT+1, 2] and the line's index for every point on the block's rim"""
    N = 2*(nT+nS); I = lambda i: i % N; rim = np.full((nS+1, nT+1), -1)
    for m in range(nS+1): rim[m, nT] = I(nT+m); rim[m, 0] = I(-m)
    for t in range(nT+1): rim[0, t] = t; rim[nS, t] = I(nT+nS+(nT-t))
    a, b = loop[rim[:, 0]], loop[rim[:, nT]]; e0, e1 = loop[rim[0]], loop[rim[nS]]; mid = (a+b)/2; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]; w0, w1 = np.linalg.norm(b[0]-a[0]), np.linalg.norm(b[-1]-a[-1]); cut = .22; v = np.linspace(0, 1, nT+1)
    z = np.interp(s, [0, s[-1]], [cut*w0, s[-1]-cut*w1]); at = lambda q: np.stack([np.interp(z, s, q[:, d]) for d in range(2)], 1); A, B = at(a), at(b); u = cut+(1-2*cut)*v; X = A[:, None]*(1-u)[None, :, None]+B[:, None]*u[None, :, None]
    f0, f1 = e0-(a[0]+(b[0]-a[0])*v[:, None]), e1-(a[-1]+(b[-1]-a[-1])*v[:, None]); X = X+np.exp(-(z/w0))[:, None, None]*f0*.6+np.exp(-((s[-1]-z)/w1))[:, None, None]*f1*.6
    inner = np.zeros((N, 2)); on = rim >= 0; inner[rim[on]] = X[on]; Y = np.zeros((N, Ji+1, 2))
    for i in range(N): L = np.linalg.norm(inner[i]-loop[i]); g, _ = geometric(Ji, min(h, .9*L/Ji), L); Y[i] = loop[i]+(inner[i]-loop[i])*(g/L)[:, None]
    Y[:, -1] = inner; return Y, X, rim

def build(ro, level, disc=False, **kw):
    S = shapes.phase6(**kw) if ro == 'phase6' else shapes.ours(**kw); lv = dict(LEVEL[level])
    if disc: S['r_hub'] = DISC['r_hub']; lv.update(ns=round(DISC['ns']/lv['r']**.5), Ko=round(lv['Ko']*DISC['Ko']))
    nT, nS, na, J = (lv[k] for k in ('nT', 'nS', 'na', 'J')); R0 = ROTOR[ro]
    r, Kb, grow = radii(S, lv, ro, disc); K = len(r); sec = sections(S, r, Kb); W = blow_up(wall_points(sec, lv), r, lv, S, Kb); N = 2*(nT+nS); c = np.hypot(np.ptp(W[..., 0], axis=1), np.ptp(W[..., 1], axis=1))
    G, Q, xc, hw, H, full, i0, nb = ring(W, sec, r, lv, ro, S, disc); G, h1 = layers(G, r, c, S, lv, ro, Kb)
    pts, ids = [], 0
    def new(xy, k):                                                    # (r*phi, x) on cylinder k -> space
        nonlocal ids
        xy = np.asarray(xy).reshape(-1, 2); f = xy[:, 0]/r[k]; pts.append(np.c_[xy[:, 1], r[k]*np.sin(f), r[k]*np.cos(f)]); a = np.arange(ids, ids+len(xy)); ids += len(xy); return a
    O = np.zeros((K, N, J+1), int); Hs = {}; F = np.zeros((K, nS+1, nT+1), int); Ji = lv['Ji']; FO = np.zeros((K, N, Ji+1), int)
    nu_, nd, ns = lv['Hu'], lv['Hd'], lv['ns']; U = np.zeros((K, nu_+1, nb+2*ns+1), int); D = np.zeros((K, nd+1, nb+2*ns+1), int); SP, SM = np.zeros((K, na+1, ns+1), int), np.zeros((K, na+1, ns+1), int); right, left = [(i0+m) % N for m in range(na+1)], [(i0+na+nb+na-m) % N for m in range(na+1)]; iD = [(i0+na+m) % N for m in range(nb+1)]; iU = [(i0-m) % N for m in range(nb+1)]      # both run from +y to -y
    for k in range(K):
        O[k] = new(G[k], k).reshape(N, J+1)
        f = stretch(ns, .7/ns, 1/ns, 1.) if full[k]-hw[k] > 0 else None
        for tab, idx, sg in ((SP, right, 1), (SM, left, -1)):          # all points of a row keep the x of the ring's side, so the two periodic sides fit
            q = Q[k, idx]; tab[k, :, 0] = O[k, idx, J]; tab[k, :, 1:] = new(np.stack([q[:, None, 0]+sg*(full[k]-hw[k])*f[None, 1:], np.repeat(q[:, None, 1], ns, 1)], 2), k).reshape(na+1, ns)
        wide = lambda q: np.r_[np.c_[hw[k]+(full[k]-hw[k])*f[:0:-1], np.full(ns, q[0, 1])], q, np.c_[-hw[k]-(full[k]-hw[k])*f[1:], np.full(ns, q[0, 1])]]
        for tab, n_, idx, far, sg in ((U, nu_, iU, -R0['up']*S['R'], -1), (D, nd, iD, R0['down']*S['R'], 1)):
            e = 0 if sg < 0 else na; tab[k, 0] = np.r_[SP[k, e, :0:-1], O[k, idx, J], SM[k, e, 1:]]; q = wide(Q[k, idx]); edge = q[0, 1]; first = .08*H[Kb//2]*lv['r']*max(1, r[k]/S['R']); s, _ = geometric(n_, first, abs(far-edge)); X = np.stack([np.repeat(q[None, :, 0], n_, 0), np.repeat((edge+sg*s[1:])[:, None], nb+2*ns+1, 1)], 2); tab[k, 1:] = new(X, k).reshape(n_, nb+2*ns+1)
        if k >= Kb:
            Y, X, rim = fill(G[k, :, 0], nT, nS, Ji, h1[k]); FO[k, :, 0] = O[k, :, 0]; FO[k, :, 1:] = new(Y[:, 1:], k).reshape(N, Ji); F[k] = np.where(rim >= 0, FO[k, rim % N, Ji], -1); m = rim < 0; F[k][m] = new(X[m], k)
    pts = np.concatenate(pts)
    def hexes(A):                                                      # A[k, i, j] point numbers -> cells with 8 corners
        c0 = lambda di, dj, dk: A[dk:A.shape[0]-1+dk, di:A.shape[1]-1+di, dj:A.shape[2]-1+dj].reshape(-1); return np.stack([c0(0, 0, 0), c0(1, 0, 0), c0(1, 1, 0), c0(0, 1, 0), c0(0, 0, 1), c0(1, 0, 1), c0(1, 1, 1), c0(0, 1, 1)], 1)
    Oc = np.concatenate([O, O[:, :1]], 1); Fo = np.concatenate([FO, FO[:, :1]], 1); C = [hexes(Oc), hexes(U), hexes(D), hexes(F[Kb:]), hexes(SP), hexes(SM), hexes(Fo[Kb:])]
    for i, cc in enumerate(C):                                         # corners in right-handed order
        p = pts[cc[:, :5]] if len(cc) else pts[:0]; v = np.einsum('ij,ij->i', np.cross(p[:, 1]-p[:, 0], p[:, 3]-p[:, 0]), p[:, 4]-p[:, 0]); s = np.median(np.sign(v)); C[i] = cc if s > 0 else cc[:, [4, 5, 6, 7, 0, 1, 2, 3]]
    cells = np.concatenate(C); q4 = lambda a: np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], 2).reshape(-1, 4)
    per1 = np.concatenate([q4(SP[:, :, -1]), q4(U[:, :, 0]), q4(D[:, :, 0])]); per2 = np.concatenate([q4(SM[:, :, -1]), q4(U[:, :, -1]), q4(D[:, :, -1])])
    patches = dict(blade=q4(Oc[:Kb+1, :, 0]), tip=np.concatenate([q4(F[Kb]), q4(Fo[Kb])]), hub=np.concatenate([q4(Oc[0]), q4(U[0]), q4(D[0]), q4(SP[0]), q4(SM[0])]), outer=np.concatenate([q4(Oc[-1]), q4(U[-1]), q4(D[-1]), q4(F[-1]), q4(Fo[-1]), q4(SP[-1]), q4(SM[-1])]), inlet=q4(U[:, -1]), outlet=q4(D[:, -1]), side1=per1, side2=per2)
    if disc: return wheel(pts, [C[0], *C[3:]], SP, SM, dict(blade=patches['blade'], tip=patches['tip'], hub=np.concatenate([q4(Oc[0]), q4(SP[0]), q4(SM[0])]), shell=np.concatenate([q4(U[:, 0]), q4(D[:, 0]), q4(Oc[-1]), q4(F[-1]), q4(Fo[-1]), q4(SP[-1]), q4(SM[-1])])), R0['n'], dict(rotor=ro, level=level, disc=True, R=S['R'], r_hub=S['r_hub'], n=R0['n'], r=r.tolist(), Kb=Kb, N=N, front=(xc-H).tolist(), back=(xc+H).tolist(), chord=c[:Kb+1].tolist(), pitch=kw.get('pitch', 0.), cone=kw.get('cone'), bent=kw.get('bent') is not None), pts[O[:Kb+1, :, 0]])
    info = dict(rotor=ro, level=level, cells=len(cells), R=S['R'], r_hub=S['r_hub'], n=R0['n'], first_cell_m=[float(h1[0]), float(h1[Kb//2]), float(h1[Kb])], growth_outboard=grow, r=r.tolist(), Kb=Kb, N=N, chord=c[:Kb+1].tolist(), **{k: v for k, v in kw.items() if k != 'bent'}, bent=kw.get('bent') is not None); skin = pts[O[:Kb+1, :, 0]]
    return pts, cells, patches, info, skin

def wheel(pts, C, SP, SM, patches, n, info, skin):
    """all n blades: the sector turned n times, neighbours sharing the points of the plane between them"""
    cells = np.concatenate(C); used = np.zeros(len(pts), bool); used[np.unique(cells)] = True; P, cc, pp = [], [], {}; own = used.copy(); a, b = SM[:, :, -1].ravel(), SP[:, :, -1].ravel(); own[a] = False; ids = []; base = 0
    for s in range(n): t = np.full(len(pts), -1); m = np.flatnonzero(own); t[m] = base+np.arange(len(m)); base += len(m); ids.append(t); f = 2*math.pi*s/n; q = pts[m]; P.append(np.c_[q[:, 0], q[:, 1]*math.cos(f)+q[:, 2]*math.sin(f), q[:, 2]*math.cos(f)-q[:, 1]*math.sin(f)])
    for s in range(n): ids[s][a] = ids[s-1][b]                         # the -y side of a sector is the +y side of the one before it
    for s in range(n):
        cc.append(ids[s][cells])
        for k, q in patches.items(): pp.setdefault(k+(str(s+1) if k in ('blade', 'tip') else ''), []).append(ids[s][q])
    cells = np.concatenate(cc); assert cells.min() >= 0; info['cells'] = len(cells); return np.concatenate(P), cells, {k: np.concatenate(v) for k, v in pp.items()}, info, skin

HEAD = 'FoamFile\n{{\n version 2.0;\n format ascii;\n class {};\n location "constant/polyMesh";\n object {};\n}}\n'
def write(case, pts, cells, patches, info, skin):
    d = pathlib.Path(case)/'constant/polyMesh'; d.mkdir(parents=True, exist_ok=True); nc = len(cells)
    fc = np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [0, 4, 7, 3], [1, 2, 6, 5]]); F = cells[:, fc].reshape(-1, 4); own = np.repeat(np.arange(nc), 6)       # faces point out of their cell
    key = np.sort(F, 1); o = np.lexsort(key.T[::-1]); ks = key[o]; same = np.all(ks[1:] == ks[:-1], 1); first = np.flatnonzero(same); a, b = o[first], o[first+1]; assert not np.any(same[1:] & same[:-1]), 'a face with three cells'
    sw = own[a] > own[b]; a, b = np.where(sw, b, a), np.where(sw, a, b); q = np.lexsort((own[b], own[a])); a, b = a[q], b[q]; faces, owner, neigh = [F[a]], [own[a]], own[b]
    inner = np.zeros(len(F), bool); inner[a] = inner[b] = True; rest = np.flatnonzero(~inner); lut = {tuple(k): i for k, i in zip(key[rest].tolist(), rest.tolist())}; B, start = [], len(a)
    for n, pf in patches.items():
        idx = np.array([lut.pop(tuple(sorted(f))) for f in pf.tolist()]); f = F[idx]
        if n in ('side1', 'side2'):                                   # the two sides must list their faces, and each face its first corner, alike
            s = np.argmax(f == pf[:, :1], 1); f = np.take_along_axis(f, (s[:, None]+np.arange(4)) % 4, 1)
        faces.append(f); owner.append(own[idx]); B.append((n, len(idx), start)); start += len(idx)
    assert not lut, f'{len(lut)} faces of the outside belong to no patch'
    faces, owner = np.concatenate(faces), np.concatenate(owner)
    def lst(name, cls, n, body, note=''):
        h = HEAD.format(cls, name).replace('object', f'{note}object'); (d/name).write_text(h+f'{n}\n(\n'+body+'\n)\n')
    note = f'note "nPoints:{len(pts)} nCells:{nc} nFaces:{len(faces)} nInternalFaces:{len(neigh)}";\n '
    import io
    def txt(fmt, A): b = io.StringIO(); np.savetxt(b, A, fmt=fmt); return b.getvalue().rstrip()
    lst('points', 'vectorField', len(pts), txt('(%.12g %.12g %.12g)', pts)); lst('faces', 'faceList', len(faces), txt('4(%d %d %d %d)', faces)); lst('owner', 'labelList', len(owner), txt('%d', owner), note); lst('neighbour', 'labelList', len(neigh), txt('%d', neigh), note)
    kind = dict(blade='wall', tip='wall'); s = ''
    for n, m, st in B:
        x = f' type cyclic; neighbourPatch {"side2" if n == "side1" else "side1"}; transform rotational; rotationAxis (1 0 0); rotationCentre (0 0 0); matchTolerance 1e-3;' if n[:4] == 'side' else f' type {kind.get(n.rstrip('123'), "patch")};'
        s += f' {n}\n {{{x} nFaces {m}; startFace {st}; }}\n'
    lst('boundary', 'polyBoundaryMesh', len(B), s)
    json.dump(info, open(pathlib.Path(case)/'mesh.json', 'w')); np.savez_compressed(pathlib.Path(case)/'skin.npz', X=skin)
def parts(info, ranks):
    """which process gets which cell. A line of cells from the wall outwards always stays whole: a cut between layers 0.02 mm thick makes the split solver diverge where the whole one converges.
    Stations along the blade are shared out first, then pieces of the way round the section. Cell order as in build()"""
    lv = LEVEL[info['level']]; K = len(info['r'])-1; Kb, N = info['Kb'], info['N']; nT, nS, na, J, Ji, disc = lv['nT'], lv['nS'], lv['na'], lv['J'], lv['Ji'], info.get('disc'); Ko = K-Kb; ns = round(DISC['ns']/lv['r']**.5) if disc else lv['ns']; nb = N//2-na; i0 = nT//2-na//2; g = lambda *n: np.indices(n).reshape(len(n), -1)
    A = []; k, i, _ = g(K, N, J); A.append((k, i))
    if not disc:
        for n_, start, sg in ((lv['Hu'], i0, -1), (lv['Hd'], i0+na, 1)): k, _, j = g(K, n_, nb+2*ns); A.append((k, start+sg*(np.clip(j-ns, 0, nb-1)+(sg < 0))))
    k, m, t = g(Ko, nS, nT); A.append((k+Kb, np.where(t >= nT/2, nT+m, -1-m)))
    k, m, _ = g(K, na, ns); A.append((k, i0+m)); A.append((k, i0+na+nb+na-1-m)); k, i, _ = g(Ko, N, Ji); A.append((k+Kb, i)); k = np.concatenate([a[0] for a in A]); th = np.concatenate([a[1] % N for a in A])
    if disc: s = np.repeat(np.arange(info['n']), len(k)); k, th = np.tile(k, info['n']), np.tile(th, info['n']); pr = ranks//info['n']; assert pr*info['n'] == ranks, 'the disc needs a multiple of its blades'; one = split(k[:len(k)//info['n']], th[:len(k)//info['n']], pr, K, N); return np.concatenate([one+q*pr for q in range(info['n'])])
    return split(k, th, ranks, K, N)
def split(k, th, ranks, K, N):
    nk = max((d for d in range(1, ranks+1) if ranks % d == 0 and d <= K//4), key=lambda d: -abs(math.log((K/d)/(N/(ranks/d))*1.6))); nt = ranks//nk; w = np.bincount(k, minlength=K); a = np.minimum((np.cumsum(w)-w/2)/w.sum()*nk, nk-1e-9).astype(int)[k]; out = np.zeros(len(k), int)
    for q in range(nk):
        m = a == q; w = np.bincount(th[m], minlength=N); out[m] = q*nt+np.minimum((np.cumsum(w)-w/2)/w.sum()*nt, nt-1e-9).astype(int)[th[m]]
    return out
def quality(pts, cells, name=''):
    """volume of every cell from its 8 corners (all must be positive)"""
    p = pts[cells]; v = np.full(len(cells), np.inf)
    for a, b, c, e in ((0, 1, 3, 4), (1, 2, 0, 5), (2, 3, 1, 6), (3, 0, 2, 7), (4, 7, 5, 0), (5, 4, 6, 1), (6, 5, 7, 2), (7, 6, 4, 3)): v = np.minimum(v, np.einsum('ij,ij->i', np.cross(p[:, b]-p[:, a], p[:, c]-p[:, a]), p[:, e]-p[:, a]))
    return v
if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('case'); A.add_argument('--rotor', default='ours'); A.add_argument('--level', default='coarse'); A.add_argument('--pitch', type=float); A.add_argument('--cone', type=float); A.add_argument('--bent'); A.add_argument('--disc', action='store_true'); a = A.parse_args(); kw = {}
    if a.rotor == 'phase6': kw = dict(tip_pitch=a.pitch if a.pitch is not None else 3.)
    else: kw = dict(pitch=a.pitch or 0., cone=a.cone, bent=json.load(open(a.bent))['rows'] if a.bent else None)
    pts, cells, patches, info, skin = build(a.rotor, a.level, disc=a.disc, **kw); v = quality(pts, cells); info['bad_corners'] = int((v <= 0).sum()); write(a.case, pts, cells, patches, info, skin)
    print({k: v_ for k, v_ in info.items() if k not in ('r', 'chord', 'front', 'back')}, {k: len(q) for k, q in patches.items()})
