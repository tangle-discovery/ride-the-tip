"""The shaft with the front bearing moved forward and larger bearings: proposals of the owner of the bearings against the shaft as drawn. Method of analysis/shaft/fatigue.py (press): solid of revolution bent by its two bearings, first Fourier wave, skin stress per newton,
then rainflow over the load series and curve C1 in air, design factor 1.   python shaft_variants.py [fine]   -> results_shaft_variants.json"""
import sys, json, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(__file__)) + '/..']
from base import *
S = script('shaft/fatigue'); (mr, xr), (mg, xg) = turning()['rotor'], turning()['gen_rotor']; H = .7 if 'fine' in sys.argv else 1.
# f0, f1 flange; step None or (place, bore ahead of it, radius); ri bore, ro outside, rf flange outside; r1 corner; b: [(middle, ring width, loaded length)]; tr ring thickness; held: ring of the hub studs
V = {'as drawn': dict(f0=3.87, f1=4.17, step=None, ri=1.4, ro=1.6, rf=2.05, r1=.15, b=[(4.97, .62, .50), (6.17, .60, .43)], tr=.0825, held=(1.49, 1.79)),
     'A 1.82 m: plain bore 1665': dict(f0=3.87, f1=4.17, step=None, ri=1.665, ro=1.865, rf=2.215, r1=.15, b=[(4.35, .72, .65), (6.17, .971, .70)], tr=.085, held=(1.70, 1.93)),
     'A 1.87 m: plain bore 1665': dict(f0=3.87, f1=4.17, step=None, ri=1.665, ro=1.865, rf=2.215, r1=.15, b=[(4.35, .72, .65), (6.22, .971, .70)], tr=.085, held=(1.70, 1.93)),
     'A 1.87 m, wall 240': dict(f0=3.87, f1=4.17, step=None, ri=1.665, ro=1.905, rf=2.255, r1=.15, b=[(4.35, .72, .65), (6.22, .971, .70)], tr=.085, held=(1.70, 1.93)),
     **{f'A 1.87 m, wall {w}, corner {a} x {b}': dict(f0=3.87, f1=4.17, step=None, ri=1.665, ro=1.665 + w / 1e3, rf=max(2.215, 1.665 + (w + b + 200) / 1e3), r1=a / 1e3, rb=b / 1e3, b=[(4.35, .72, .65), (6.22, .971, .70)], tr=.085, held=(1.70, 1.93)) for w, a, b in ((200, 500, 150), (220, 700, 150), (240, 700, 150), (240, 900, 200), (280, 700, 150), (200, 300, 300), (180, 1300, 300), (200, 1300, 300), (200, 1600, 350), (220, 1300, 300), (220, 1600, 350))},
     'B 1.76 m: step inside the flange': dict(f0=3.87, f1=4.17, step=(4.05, 1.4, .03), ri=1.665, ro=1.865, rf=2.05, r1=.15, b=[(4.42, .72, .65), (6.17, .971, .70)], tr=.085, held=(1.49, 1.79))}
def corner(f1, ro, a, b, n=48):
    """what fills the corner between tube and flange: a quarter of an ellipse, a along the shaft, b up the flange"""
    from netgen.occ import WorkPlane; w = WorkPlane().MoveTo(f1 - .01, ro - .01).LineTo(f1 + a, ro - .01)
    for k in np.linspace(0, np.pi / 2, n)[1 - 1:]: w.LineTo(float(f1 + a - a * np.sin(k)), float(ro + b - b * np.cos(k)))
    return w.LineTo(f1 - .01, ro + b).Close().Face()
def model(v, rings, h=1.):
    from netgen.occ import WorkPlane, OCCGeometry; from ngsolve import Mesh, H1, VectorH1, BilinearForm, LinearForm, GridFunction, CF, Grad, dx, ds, x, y, IfPos, InnerProduct
    f0, f1, ri, ro, rf, r1 = (v[k] for k in ('f0', 'f1', 'ri', 'ro', 'rf', 'r1')); end = v['b'][1][0] + v['b'][1][1] / 2 + .015; st = v['step']
    P = ([(f0, ri)] if not st else [(f0, st[1]), (st[0], st[1]), (st[0], ri)]) + [(end, ri), (end, ro), (f1, ro), (f1, rf), (f0, rf)]; w = WorkPlane().MoveTo(*P[0]); [w.LineTo(*p) for p in P[1:]]; f = w.Close().Face()
    def fil(sh, px, py, r, sx, sy): return sh + (WorkPlane().MoveTo(min(px, px + sx * r), min(py, py + sy * r)).Rectangle(r, r).Face() - WorkPlane().MoveTo(px + sx * r, py + sy * r).Circle(r).Face())
    rb = v.get('rb', r1); f = f + corner(f1, ro, r1, rb)
    if st: f = fil(f, st[0], ri, st[2], 1, -1)
    if rings:
        for c, b, _ in v['b']: a = c - b / 2 + (st[2] + .004 if st and abs(c - b / 2 - st[0]) < .05 else 0); f = f + WorkPlane().MoveTo(a, ri - v['tr']).Rectangle(c + b / 2 - a, v['tr']).Face()
    rp = ri - v['tr'] * rings
    for e in f.edges:
        c = e.center
        if abs(c.x - f0) < 1e-6: e.name = 'hub'
        elif abs(c.y - rp) < 1e-6: e.name = 'bore'
        elif c.x > f1 + 1e-4 and c.x < f1 + r1 and c.y > ro + 1e-6 and c.y < ro + rb: e.maxh = rb / 8 * h
        elif st and abs(c.x - st[0]) < st[2] and abs(c.y - ri) < st[2] and c.y < ri - 1e-5: e.maxh = st[2] / 6 * h
    m = Mesh(OCCGeometry(f, dim=2).GenerateMesh(maxh=.04 * h, grading=.25)).Curve(4); Q = VectorH1(m, order=4) * H1(m, order=4); (u, t), (p, q) = Q.TnT(); E, nu = 210e9, .3; la, mu = E * nu / (1 + nu) / (1 - 2 * nu), E / 2 / (1 + nu); r = y
    ep = lambda u, t: (CF((Grad(u)[1, 1], (u[1] + t) / r, Grad(u)[0, 0])), CF((-u[1] / r + Grad(t)[1] - t / r, Grad(t)[0] - u[0] / r, Grad(u)[1, 0] + Grad(u)[0, 1]))); (e, g), (e2, g2) = ep(u, t), ep(p, q); K = BilinearForm(Q); K += (2 * mu * InnerProduct(e, e2) + la * (e[0] + e[1] + e[2]) * (e2[0] + e2[1] + e2[2]) + mu * InnerProduct(g, g2)) * r * dx; a, b = v['held']; K += 1e13 * IfPos(y - a, 1, 0) * IfPos(b - y, 1, 0) * (u[0] * p[0] + u[1] * p[1] + t * q) * r * ds('hub'); K.Assemble(); inv = K.mat.Inverse(Q.FreeDofs(), inverse='sparsecholesky')
    an = np.linspace(.02, np.pi / 2 - .02, 60); free = lambda z: all(abs(z - c) > b / 2 + .01 for c, b, _ in v['b']) or not rings; sites = dict(corner=[(f1 + r1 - r1 * np.sin(k) * 1.004, ro + rb - rb * np.cos(k) * 1.004) for k in an], outside=[(z, ro - 1e-4) for z in np.linspace(f1 + r1 + .02, end - .02, 90)], bore=[(z, ri + 1e-4) for z in np.linspace((st[0] + st[2] if st else f0) + .02, end - .02, 90) if free(z)], under_the_rings=[(z, ri + 1e-3) for z in np.linspace((st[0] + st[2] if st else f0) + .02, end - .02, 90) if not free(z)])
    if st: sites['step'] = [(st[0] + st[2] - st[2] * np.sin(k) * 1.002, ri - st[2] + st[2] * np.cos(k) * 1.002) for k in an]
    o = {k: [] for k in sites if sites[k]}
    for c, _, l in v['b']:
        F = LinearForm(Q); F += IfPos(x - c + l / 2, 1, 0) * IfPos(c + l / 2 - x, 1, 0) / (np.pi * rp * l) * p[1] * r * ds('bore', bonus_intorder=8); F.Assemble(); G_ = GridFunction(Q); G_.vec.data = inv * F.vec; e, g = ep(*G_.components); tr = e[0] + e[1] + e[2]; sk = 2 * mu * e[2] + la * tr       # stress along the shaft
        ho = 2 * mu * e[0] + la * tr; sh = mu * g[2]; pr = (sk + ho) / 2 + IfPos(sk + ho, 1, -1) * ((sk - ho)**2 / 4 + sh**2)**.5                                          # largest principal stress in the section
        for k in o: o[k].append(np.array([(pr if k in ('corner', 'step') else sk)(m(*q_)) for q_ in sites[k]]))
    return {k: (sites[k], a1, a2) for k, (a1, a2) in o.items()}
if __name__ == '__main__':
    R = json.loads((HERE / 'results_shaft_variants.json').read_text()) if 'only' in ' '.join(sys.argv) else {}; pick = next((a[5:] for a in sys.argv if a.startswith('only=')), ''); ct = np.cos(np.radians(6)) * G
    for nm, v in V.items():
        if pick not in nm: continue
        s1, s2 = v['b'][0][0], v['b'][1][0]; sp = s2 - s1; W2 = -(mr * (s1 - xr) + mg * (s1 - xg)) * ct / sp; W1 = (mr + mg) * ct - W2; S.WR, S.WG, S.W1, S.W2, S.SB = (mr, s1 - xr), (mg, s1 - xg), W1, W2, sp; rec = R[nm] = dict(tonnes=float(np.pi * 7.85 * ((v['ro']**2 - v['ri']**2) * (s2 + v['b'][1][1] / 2 - v['f1']) + (v['rf']**2 - v['ri']**2) * (v['f1'] - v['f0'])) + (1 - np.pi / 4) * v['r1'] * v.get('rb', v['r1']) * 2 * np.pi * (v['ro'] + .22 * v.get('rb', v['r1'])) * 7.85), weight_forces=[W1, W2])
        for rings in (True, False):
            for site, (pts, a1, a2) in model(v, rings, H).items():
                best = None
                for j in {int(np.argmax(np.abs(a1 * W1 + a2 * W2))), int(np.argmax(np.abs(a1 - a2)))}:
                    c = (float(a1[j]), float(a2[j])); rg, h = spectrum('shaft_variant', lambda d: S.at_fillet(c)(d), 4, list(V).index(nm), rings, *c, W1, W2, H); u = 1 / need_factor(lambda k: max(damage(k * rg, n, 'C1 air') for n in h)); top = float(rg[np.nonzero(np.max(h, 0) > 0)[0][-1]])
                    if best is None or u > best['util']: best = dict(util=float(u), swing=top, at=[round(float(q), 3) for q in pts[j]], per_newton=c, weight_amplitude=abs(c[0] * W1 + c[1] * W2))
                rec[('rings lend stiffness' if rings else 'bare') + ', ' + site] = best; print(f'{nm:34s} {rec["tonnes"]:.0f} t  {"rings" if rings else "bare ":5s} {site:16s} util {best["util"]:.2f}  largest swing {best["swing"]/1e6:.0f} MPa  weight +-{best["weight_amplitude"]/1e6:.0f}  at', best['at'], flush=True)
    (HERE / 'results_shaft_variants.json').write_text(json.dumps(R, indent=1))
