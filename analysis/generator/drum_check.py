#!/usr/bin/env python3
"""Trying to break the drum result of pull.py. Second structural code: solid 3D elements in NGSolve, and the true worst shape found as an
eigenvalue problem  K u = ratio * K_magnet u  instead of an assumed load pattern. Then sensitivities, and the design tool's own check."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np; from common import *; from ngsolve import *; from netgen.occ import *; import ngsolve; ngsolve.SetNumThreads(2)
RIN, T, L, TD, RI, E, NU = 5.1373, .1273, 2.1695, .0818, 1.5, 200e9, .3; RMAG = 5.0789
def drum(td=TD, t=T, l=L, ri=RI, h=.45, order=3, km=1.19e7, nev=5, other_end=False, ring=None):
    """smallest eigenvalues mu of K u = mu * K_mag u; the magnets win when mu < 1. Returns magnetic over structural = 1/mu, with the shape's order round the ring"""
    ro = RIN + t; rim = Cylinder(Pnt(0, 0, 0), Z, r=ro, h=l) - Cylinder(Pnt(0, 0, -1), Z, r=RIN, h=l + 2); disc = Cylinder(Pnt(0, 0, -td), Z, r=ro, h=td) - Cylinder(Pnt(0, 0, -td - 1), Z, r=ri, h=td + 2); g = Glue([rim, disc])
    if other_end: g = Glue([rim, disc, Cylinder(Pnt(0, 0, l), Z, r=ro, h=td) - Cylinder(Pnt(0, 0, l - 1), Z, r=ri, h=td + 2)])
    if ring: g = Glue([rim, disc, Cylinder(Pnt(0, 0, l - ring[1]), Z, r=ro + ring[0], h=ring[1]) - Cylinder(Pnt(0, 0, 0), Z, r=ro, h=l + 1)])        # flange round the free edge, outward
    for f in g.faces:
        lo, hi = f.bounding_box; w = max(hi.x, hi.y)
        if abs(w - ri) < 1e-3: f.name = 'hub'
        elif abs(w - RIN) < 1e-3 and hi.z - lo.z > l * .9: f.name = 'gap'
    m = Mesh(OCCGeometry(g).GenerateMesh(maxh=h)).Curve(order); V = VectorH1(m, order=order, dirichlet='hub'); u, v = V.TnT(); eps = lambda w_: .5 * (Grad(w_) + Grad(w_).trans); lam, mu = E * NU / (1 + NU) / (1 - 2 * NU), E / 2 / (1 + NU); n = specialcf.normal(3)
    a = BilinearForm(V, symmetric=True); a += (2 * mu * InnerProduct(eps(u), eps(v)) + lam * Trace(eps(u)) * Trace(eps(v))) * dx; b = BilinearForm(V, symmetric=True, check_unused=False); b += km * RMAG / RIN * (u * n) * (v * n) * ds('gap')
    with TaskManager():
        a.Assemble(); b.Assemble(); inv = a.mat.Inverse(V.FreeDofs(), inverse='sparsecholesky'); vec = [a.mat.CreateColVector() for _ in range(nev)]
        for i, x_ in enumerate(vec): x_.SetRandom(i + 1)
        ev = None
        for it in range(14):                                             # subspace iteration
            w = []
            for x_ in vec: r = (b.mat * x_).Evaluate(); y_ = a.mat.CreateColVector(); y_.data = inv * r; w.append(y_)
            A = np.array([[InnerProduct(p, (a.mat * q).Evaluate()) for q in w] for p in w]); B = np.array([[InnerProduct(p, (b.mat * q).Evaluate()) for q in w] for p in w]); from scipy.linalg import eigh; val, X = eigh(B, A); idx = np.argsort(-val); val, X = val[idx], X[:, idx]; new = []
            for j in range(nev): y_ = a.mat.CreateColVector(); y_[:] = 0; [y_.__iadd__(float(X[i, j]) * w[i]) for i in range(nev)]; new.append(y_)
            vec = new
            if ev is not None and np.allclose(ev, val, rtol=1e-5): break
            ev = val
    gf = GridFunction(V); shapes = []
    for x_ in vec:
        gf.vec.data = x_; th = np.arange(24) * 2 * np.pi / 24; ur = [(lambda q: q[0] * np.cos(p) + q[1] * np.sin(p))(gf(m((RIN + t / 2) * np.cos(p), (RIN + t / 2) * np.sin(p), l * .97))) for p in th]; shapes.append(int(np.argmax(np.abs(np.fft.rfft(ur))[:8])))
    return dict(ratio=list(val), n=shapes, ne=m.ne, ndof=V.ndof)
def tool():
    """the design tool's own rotor formula (WISDEM PMSG_Outer): even pressure on a cylinder tied to one disc, breathing only"""
    q = 2.7544e5; R_ = RMAG; return q * R_**2 / (E * T), 2 * 5.0738 / 1000 * .085
if __name__ == '__main__':
    R = Results('generator', 'drum_check.py'); d = json.loads((AN / 'generator/results_pull.json').read_text())['data']['patterns']; out = {}
    for nm, k in dict(o2=dict(order=2, h=.6), o3=dict(order=3, h=.6), o3_fine=dict(order=3, h=.35), o4=dict(order=4, h=.6)).items(): out[nm] = drum(**k); print(nm, out[nm], flush=True)
    for nm, k in dict(hub_r2=dict(ri=2.), hub_r25=dict(ri=2.5), disc_150=dict(td=.15), disc_300=dict(td=.3), rim_plus_magnets=dict(t=T + .0584), both_ends=dict(other_end=True), edge_ring_400x100=dict(ring=(.4, .1)), edge_ring_and_disc_150=dict(ring=(.4, .1), td=.15)).items(): out[nm] = drum(order=3, h=.6, **k); print(nm, out[nm], flush=True)
    print('design tool breathing deflection without disc help [m], allowed [m]', tool()); R.data.update(out=out, tool=tool()); R.save()
