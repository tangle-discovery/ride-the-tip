"""Shape of the nose end and of the tube of the bedplate behind it, as a body of revolution under a tilting moment (first harmonic: everything goes round with the cosine). Solved in the cross-section, seconds a shape. The joint counts as closed and glued, openings and cross walls are not there, the tube is held at its rear end.
A shape is two lines, outside and inside, of points (s, r, corner radius) [mm].      python nose_shape.py     tries SHAPES"""
import math, sys, json, pathlib; import numpy as np; HERE = pathlib.Path(__file__).resolve().parent
MU = 110.7; S0 = 6300.; NSEG = 10                                       # straight pieces for a corner
def rounded(P):
    """points of a line with its corners rounded"""
    o = [np.array(P[0][:2], float)]
    for a, b, c in zip(P, P[1:], P[2:]):
        a, q, c, r = np.array(a[:2], float), np.array(b[:2], float), np.array(c[:2], float), (b[2] if len(b) > 2 else 0); u, v = (a - q) / np.linalg.norm(a - q), (c - q) / np.linalg.norm(c - q); al = math.acos(np.clip(u @ v, -1, 1))
        if not r or al > math.pi - .01: o.append(q); continue
        t = r / math.tan(al / 2); w = (u + v) / np.linalg.norm(u + v); m = q + w * r / math.sin(al / 2); p0, p1 = q + u * t, q + v * t; a0, a1 = (math.atan2(*(p - m)[::-1]) for p in (p0, p1)); d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi; o += [m + r * np.array([math.cos(a0 + d * k / NSEG), math.sin(a0 + d * k / NSEG)]) for k in range(NSEG + 1)]
    return o + [np.array(P[-1][:2], float)]
def solve(out, inn, M=MU, h=25., E=169e9, nu=.275, at=()):
    """at: places (s, r) inside the body, their six stresses (s, r, round, s-r, r-round, s-round; N/mm2, on the side pulled most) go into solve.at"""
    from netgen.geom2d import SplineGeometry; import ngsolve as ng
    A, B = rounded(out), rounded(inn); L = [p / 1e3 for p in A + B[::-1]]; L = [p for i, p in enumerate(L) if np.linalg.norm(p - L[i - 1]) > 1e-6]; g = SplineGeometry(); k = [g.AppendPoint(*map(float, p)) for p in L]; se = A[-1][0] / 1e3
    for i in range(len(L)):
        a, b = L[i], L[(i + 1) % len(L)]; bc = 'load' if max(abs(a[0] - S0 / 1e3), abs(b[0] - S0 / 1e3)) < 1e-6 else 'fix' if min(a[0], b[0]) > se - 1e-6 else 'free'; g.Append(['line', k[i], k[(i + 1) % len(L)]], bc=bc, leftdomain=0, rightdomain=1)
    m = ng.Mesh(g.GenerateMesh(maxh=h / 1e3)); V = ng.VectorH1(m, order=3, dim=3, dirichlet='fix') if False else ng.H1(m, order=3, dim=3, dirichlet='fix'); u, v = V.TnT(); r = ng.y; mu, la = E / 2 / (1 + nu), E * nu / (1 + nu) / (1 - 2 * nu)
    def eps(w): D = ng.Grad(w); return (D[0, 0], D[1, 1], (w[1] + w[2]) / r, D[0, 1] + D[1, 0], D[2, 1] - (w[1] + w[2]) / r, D[2, 0] - w[0] / r)       # w = (along, out, round); s, r, round, s-r, r-round, s-round
    def sig(e): t = la * (e[0] + e[1] + e[2]); return (t + 2 * mu * e[0], t + 2 * mu * e[1], t + 2 * mu * e[2], mu * e[3], mu * e[4], mu * e[5])
    K = ng.BilinearForm(V, symmetric=True); K += sum(a * b for a, b in zip(sig(eps(u)), eps(v))) * r * ng.dx; ro, ri = A[0][1] / 1e3, B[0][1] / 1e3; I = math.pi / 4 * (ro**4 - ri**4); f = ng.LinearForm(V); f += -M * 1e6 / I * r * v[0] * r * ng.ds('load'); K.Assemble(); f.Assemble(); w = ng.GridFunction(V); w.vec.data = K.mat.Inverse(V.FreeDofs(), inverse='sparsecholesky') * f.vec; S = sig(eps(w)); vm = ng.sqrt(S[0]**2 + S[1]**2 + S[2]**2 - S[0] * S[1] - S[1] * S[2] - S[2] * S[0] + 3 * S[3]**2)
    solve.at = {q: [round(float(c(m(q[0] / 1e3, q[1] / 1e3))) / 1e6, 1) for c in S] for q in at}; o = []
    for X in (A, B):                                                      # along both skins, a hair inside
        q = []
        for a, b in zip(X, X[1:]):
            n = max(2, int(np.linalg.norm(b - a) / 8)); d = (b - a) / max(np.linalg.norm(b - a), 1e-9); nn = np.array([d[1], -d[0]]) * (1 if X is A else -1)
            for t in np.linspace(.02, .98, n):
                p = (a + (b - a) * t + nn * .3) / 1e3
                try: q.append((float(p[0]), float(p[1]), float(vm(m(*p))) / 1e6))
                except Exception: pass
        o.append(np.array(q))
    vol = math.pi * sum((a[1] + b[1]) / 3 * (a[0] * b[1] - b[0] * a[1]) for a, b in zip(L, L[1:] + L[:1])); return o, abs(vol) * 7100
def show(name, out, inn, **k):
    (a, b), t = solve(out, inn, **k); c = []
    for q, w in ((a, 'outside'), (b, 'inside')):
        q = q[(q[:, 0] > S0 / 1e3 + .25) & (q[:, 0] < out[-1][0] / 1e3 - .4)]; s = []
        for i in np.argsort(-q[:, 2]):
            if all(abs(q[i, 0] - z[0]) > .15 for z in s): s.append(q[i])
            if len(s) == 3: break
        c += [w] + ['%.0f at s %.2f r %.2f' % (z[2], z[0], z[1]) for z in s]
    print(f'{name:14s} {t/1e3:5.1f} t ', '; '.join(c), flush=True); return max(a[(a[:, 0] > S0 / 1e3 + .25)][:, 2].max(), b[(b[:, 0] > S0 / 1e3 + .25)][:, 2].max())
def joint(face=7600, re=1980, ri=1310, tn=190, tb=200, ni=1500, no=1760, bi=1540, bo=1720, hold=330, run=1300, t0=1400, s0=6996, inner=7050, rc=70, front=(), end=2000):
    """today's plan: the nose may widen from the stator disc on"""
    e = face + tb; O = [(S0, 1235), *front, (s0, 1235, rc), (s0, t0), (face - tn, no, 50), (face - tn, re), (e, re), (e, bo, 60), (e + hold, bo, 300), (e + hold + run, 2200, 300), (e + hold + run + end, 2200)]; I = [(S0, 1000), (inner, 1000, 100), (face - tn, ni, 50), (face - tn, ri), (e, ri), (e, bi, 60), (e + hold, bi, 300), (e + hold + run, 2050, 300), (e + hold + run + end, 2050)]; return O, I
def cone(face=7900, s1=7090, inner=7300, big=1200, bigi=800, ri=1310, re=1990, no=1900, tn=190, tb=300, bi=1560, bo=1760, co=80, coo=25, hold=330, run=1500, rw=1500, end=2000, seat=(7096, 7190, 1650, 110, 120), long=0, front=(), bore=1000, fine=0):
    """our shape: straight up to the end of the bearing's inner ring (s 6706), then one smooth cone; inside it runs straight into the ring, because the studs only screw into it. seat: ring for the stator disc, (front face, rear face, outside r, corner in front, corner behind)"""
    e = face + tb; O = [(S0, 1235), (s1, 1235, big), (face - tn, no, 80), (face - tn, re), (e, re), (e, bo, coo), (e + hold, bo, rw), (e + hold + run, 2200, rw), (e + hold + run + end, 2200)]
    I = [(S0, bore), (inner, bore, bigi), (face - tn, ri, 60), (e, ri), (e, bi, co), (e + hold, bi, rw), (e + hold + run, 2050, rw), (e + hold + run + end, 2050)]
    if front: O[1:2] = [tuple(p) for p in front]                          # several corners (s, r, radius) in place of the one at s1, so that the seat stays straight to s 6706
    if long:                                                             # the inner corner behind the joint as a quarter of an ellipse, co high (the nuts leave no more) and so long along the tube
        i = I.index((e, bi, co)); I[i:i+1] = [(e, ri + .5 * (bi - co - ri))] + [(e + long * (1 - math.cos(q)), bi - co + co * math.sin(q)) for q in np.linspace(0, math.pi / 2, 8)]
        if fine:                                                          # the same ellipse in pieces of `fine` mm, growing away from the flange: where it leaves the flange its radius is only co x co / long, and 8 straight pieces make corners there that no mesh settles
            q = np.linspace(0, math.pi / 2, 900); x, y = long * (1 - np.cos(q)), co * np.sin(q); d = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; g = [0.]
            while g[-1] < d[-1]: g.append(g[-1] + fine * (1 + g[-1] / 60))
            g = np.array(g) * d[-1] / g[-1]; I[i + 1:i + 9] = list(zip(e + np.interp(g, d, x), bi - co + np.interp(g, d, y)))
    if seat:
        s0, s9, rs, rf, rb = seat; A = [tuple(map(float, p)) for p in rounded(O)]; q = [p for p in A if p[0] < face - tn]; r = lambda s: float(np.interp(s, [p[0] for p in q], [p[1] for p in q])); O = [p for p in A if p[0] < s0 - .8 * rf - 5] + [(s0, r(s0), rf), (s0, rs), (s9, rs), (s9, r(s9), rb)] + [p for p in A if p[0] > s9 + 1.3 * rb + 40]
    return O, I
def outline(**k):
    """nose, joint ring and the first bit of tube as one closed line (r, s), for the solid model"""
    # hold: the widening is drawn by the bent tube. With 330 its rounding already began in here, 6.7 mm out of the tube's skin, and the thin lens between the two let no mesher through
    k = {**dict(face=7900, tb=300, co=80, bo=1760, bi=1560, hold=2500), **k}; O, I = cone(**k); e = k['face'] + k['tb'] + max(k['co'], k.get('long', 0)); f = lambda L, r: [(float(p[1]), float(p[0])) for p in rounded(L) if p[0] <= e + 1] + [(float(r), e + 25.)]
    def thin(L, d=14.):                                                  # no edge shorter than d, corners of the shape kept: a shorter one kills the mesher
        o = [L[0]]
        for i, q in enumerate(L[1:-1], 1):
            a, c = np.subtract(q, o[-1]), np.subtract(L[i + 1], q); sharp = abs(a[0] * c[1] - a[1] * c[0]) > .8 * np.linalg.norm(a) * np.linalg.norm(c)
            if np.linalg.norm(a) >= d: o.append(q)
            elif sharp: o[-1] = q
        return o + [L[-1]]
    return thin(f(O, k['bo'])) + thin(f(I, k['bi']), .7 * k['fine'] if k.get('fine') else 14.)[::-1]
if __name__ == '__main__':
    if sys.argv[1:] == ['ours']: show('ours', *cone()); show('ours, fine', *cone(), h=15); sys.exit()
    show('7600', *joint()); show('7600 fine', *joint(), h=12); show('7900', *joint(face=7900)); show('8300', *joint(face=8300, inner=7050)); show('8300 thick', *joint(face=8300, inner=7300, no=1800, ni=1460))
