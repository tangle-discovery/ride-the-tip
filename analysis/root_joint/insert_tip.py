#!/usr/bin/env python3
"""Shear in the glue at the deep end of the blade root insert. The glass ends its stretch there and the steel starts, so the glue has to hand the whole
pull over in a few centimetres. Axisymmetric solid of one insert (steel, 1 mm glue, glass) in NGSolve; the stud pulls along its thread, the glass is held
at the far end. Peaks are means over 5 mm of glue: at the very corner a linear sum has no finite answer. Same model as frontier/joints_insert.py, written again."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).parent))
import numpy as np, ngsolve as ng; from netgen.occ import MoveTo, OCCGeometry, Glue; from common import *; from joint_fe import V2, props, E_ST
ng.SetNumThreads(2); RC = props(V2)['RC']; RB, RI, TH = V2['d'] / 2, V2['insert_od'] / 2, (V2['setback'], V2['setback'] + V2['engage']); EZ = 28700.
def tensor(E1, E2, E3, n12, n13, n23, G): S = np.array([[1/E1, -n12/E1, -n13/E1], [-n12/E1, 1/E2, -n23/E2], [-n13/E1, -n23/E2, 1/E3]]); C = np.zeros((4, 4)); C[:3, :3] = np.linalg.inv(S); C[3, 3] = G; return C       # order r, z, hoop, rz
def solve(L=620., tip=None, edge=None, start=None, glue=4560., tg=1., wedge=None, soft=None, h=1., order=2):
    """tip: solid tail turned down outside to this radius (as first drawn, 10). edge: bore kept open and widened until only this wall is left at the end;
    start: where the widening or the taper begins; glue: its stiffness in MPa; tg: its thickness;
    wedge = (length, extra): the steel is turned down over this last length so that the glue gets this much thicker at the end; soft = (length, stiffness): a softer glue there"""
    zb = TH[1] + 20; start = start or (zb if edge else max(zb, .55 * L)); top = L + 300.
    out = [(RI, 0.), (RI, start), (tip, L)] if tip else [(RI, 0.), (RI, L)]; wl, ex = wedge or (0., 0.)
    if wl: out = [(RI, 0.), (RI, L - wl), (RI - ex, L)]
    inn = [(RB, 0.), (RB, start), (RI - ex - edge, L)] if edge else [(RB, 0.), (RB, zb), (0., zb), (0., L)]
    def face(p, nm):
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) < 0: p = p[::-1]
        w = MoveTo(*p[0]); [w := w.LineTo(*q) for q in p[1:]]; f = w.Close().Face(); f.faces.name = nm; return f
    go = [(a + tg, b) for a, b in out] if not wl else [(RI + tg, 0.), (RI + tg, L)]; e = go[-1][0]; gl = [face(out + go[::-1], 'glue')]
    if soft: zs = L - soft[0]; cut = MoveTo(0, zs).Rectangle(RC, soft[0]).Face(); g0 = gl[0]; gl = [g0 - cut, g0 * cut]; gl[0].faces.name = 'glue'; gl[1].faces.name = 'soft'
    F = [face(inn + out[::-1], 'steel'), *gl, face(go + [(e, top), (RC, top), (RC, 0.)], 'glass'), face([(0., L + 2), (e, L + 2), (e, top), (0., top)], 'glass')]; sh = Glue(F)
    for v in sh.vertices:
        if abs(v.p.y - L) < 3: v.maxh = h / 4
    for g in sh.edges:
        c = g.center; g.name = 'axis' if c.x < 1e-6 else 'top' if abs(c.y - top) < 1e-6 else 'side' if abs(c.x - RC) < 1e-6 else 'thread' if abs(c.x - RB) < 1e-6 and c.y < start else 'x'
        if c.y > start and c.y < L and c.x < RI + 2 and c.x > .1 and not abs(c.x - RB) < 1e-6: g.maxh = 2 * h
    m = ng.Mesh(OCCGeometry(sh, dim=2).GenerateMesh(maxh=10, grading=.3)); r, z = ng.x, ng.y
    D_ = dict(steel=tensor(E_ST, E_ST, E_ST, .3, .3, .3, E_ST / 2.6), glue=tensor(glue, glue, glue, .35, .35, .35, glue / 2.7), soft=tensor(*[soft[1] if soft else glue] * 3, .35, .35, .35, (soft[1] if soft else glue) / 2.7), glass=tensor(16700., EZ, 16600., .13, .3, .3, 3490.)); D = ng.CoefficientFunction([ng.CoefficientFunction(tuple(D_[q].ravel()), dims=(4, 4)) for q in m.GetMaterials()])
    V = ng.VectorH1(m, order=order, dirichletx='axis|side', dirichlety='top'); u, v = V.TnT(); ep = lambda w: ng.CoefficientFunction((ng.grad(w)[0, 0], ng.grad(w)[1, 1], w[0] / (r + 1e-9), ng.grad(w)[0, 1] + ng.grad(w)[1, 0])); a = ng.BilinearForm(V, symmetric=True); a += ng.InnerProduct(D * ep(u), ep(v)) * r * ng.dx
    on = ng.IfPos(z - TH[0], ng.IfPos(TH[1] - z, 1, 0), 0); f = ng.LinearForm(V); f += -1 / (2 * np.pi * RB * (TH[1] - TH[0])) * on * v[1] * r * ng.ds('thread', bonus_intorder=6); a.Assemble(); f.Assemble(); w = ng.GridFunction(V); w.vec.data = a.mat.Inverse(V.FreeDofs(), 'sparsecholesky') * f.vec
    s = D * ep(w); zz = np.arange(.05, L, .1); ro = np.interp(zz, [q[1] for q in out], [q[0] for q in out]); ro = ro + (np.interp(zz, [q[1] for q in go], [q[0] for q in go]) - ro) / 2; al = np.where(zz > start, np.arctan((RI - tip) / (L - start)), 0.) if tip else 0 * zz; S = np.array([s(m(x, y)) for x, y in zip(ro, zz)]); sn, c = np.sin(al), np.cos(al)
    tau = S[:, 3] * (c * c - sn * sn) + (S[:, 0] - S[:, 1]) * sn * c; pe = S[:, 0] * c * c + S[:, 1] * sn * sn + 2 * S[:, 3] * sn * c; A = lambda q: np.convolve(q, np.ones(50) / 50, 'valid'); t, p = np.abs(A(tau)), A(pe); i = int(t.argmax()); deep = zz[:len(t)] > TH[1] + 40
    st = [abs(s(m(x, y))[1]) for x, y in zip(np.interp(zz, [q[1] for q in inn if q[1] >= zb] or [0], [q[0] for q in inn if q[1] >= zb] or [0]) + .2 if edge else ro - 1.5, zz) if y > zb and y < L - 1]
    return dict(peak=float(t.max()), at=float(zz[i] + 2.5), deep=float(t[deep].max()), front=float(t[~deep].max()), peel=float(p[deep].max()), steel=float(max(st)), ne=m.ne)      # MPa per newton of pull
OLD, NEW = dict(tip=10.), dict(edge=1., wedge=(150., 3.), soft=(100., 1000.))      # first drawing; hollow thinning tail, glue 1 mm growing to 4, flexible glue for the last 100 mm
if __name__ == '__main__':
    F = 495e3; f_ = AN / 'root_joint/results_fatigue.json'; d = json.loads(f_.read_text())['data']; swing = 2 * d['DEL']['flap1_Nm']['10'] / (V2['n'] * 2.55); F = d['v2']['ext']
    todo = json.loads(sys.argv[1]) if len(sys.argv) > 1 else dict(old=OLD, new=NEW, new_fine=dict(NEW, h=.5), stiff_glue=dict(NEW, soft=None), edge_only=dict(edge=1.)); out = {}
    for nm, k in todo.items(): r = out[nm] = solve(**k); print(nm, k, 'at %.0f kN: deep end %.1f MPa (at %.0f mm), front %.1f, pulled apart %.1f, steel %.0f' % (F / 1e3, r['deep'] * F, r['at'], r['front'] * F, r['peel'] * F, r['steel'] * F), r['ne'], flush=True)
    if len(sys.argv) == 1:
        R = Results('root_joint', 'insert_tip.py'); o, n = out['old'], out['new']; lim = 'Linear sum: mean over 5 mm, the very corner has no finite answer. Such glues bear some 20 to 30 MPa (from memory)'
        R.computed('glue_tip_old', 'Shear in the glue at the deep tip of our first root insert, design load', o['deep'] * F * 1e6, 'Pa', f"at {F/1e3:.0f} kN of pull. A second model, written separately, gives the same (frontier/joints_insert.py). It would crack there. {lim}")
        R.computed('glue_tip', 'The same with a hollow, thinning tail and thicker, softer glue at its end', n['deep'] * F * 1e6, 'Pa', f"finer mesh {out['new_fine']['deep']*F:.0f} MPa; {out['stiff_glue']['deep']*F:.0f} without the soft glue. Pulled apart by {n['peel']*F:.0f} MPa at the same place. KNOWN WEAKNESS: whether a crack that starts there stops was not computed. {lim}")
        R.computed('glue_tip_swing', 'Swing of that shear in daily work, 25 years as 10 million equal swings', n['deep'] * swing * 1e6, 'Pa', 'flapwise bending, slope 10; no fatigue data for the glue in hand, a pull test of one insert would settle it'); R.data.update(out=out, F=F, swing=swing); R.save()
