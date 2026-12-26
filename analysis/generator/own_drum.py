#!/usr/bin/env python3
"""The rotor drum of OUR machine (cad/drivetrain.py): longer rim, disc with 16 inspection holes bolted to the shaft flange, brake ring on the
open edge. How soft is it against its magnets, and what stiffens it? Solid elements (NGSolve), true worst shapes. Same method as drum_check.py."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np; from scipy.linalg import eigh; from common import *; from ngsolve import *; from netgen.occ import *; import ngsolve; ngsolve.SetNumThreads(2)
RIN, L, E, NU, KM = 5.1373, 2.478, 200e9, .3, 1.19e7; ACT = (.153, 2.323); RMAG, RCL, RBI = 5.0789, 1.9, 1.545; RHO = 7850
def cyl(z, h, ro, ri=0): c = Cylinder(Pnt(0, 0, z), Z, r=ro, h=h); return c - Cylinder(Pnt(0, 0, z - .1), Z, r=ri, h=h + .2) if ri else c
def shape(td=.0818, t=.1273, holes=.43, brake=(.04, 4.64), out=None, ribs=None, mid=None, box=None):
    """ribs = (number, thickness, depth at the shaft flange, depth at the rim), on the hub side of the disc; out = (depth, thickness) of an outward edge flange; mid = same, at mid length"""
    ro = RIN + t; rb = []; body = cyl(0, L, ro, RIN) + cyl(-td, td, ro, RBI)
    if brake: body += cyl(L, brake[0], ro, brake[1])
    if out: body += cyl(L - out[1], out[1], ro + out[0], ro - .01)
    if mid: body += cyl(1.24 - mid[1] / 2, mid[1], ro + mid[0], ro - .01)
    if ribs:
        n, w, d0, d1 = ribs
        for i in range(n):
            wp = WorkPlane(Axes((0, -w / 2, -td + .01), n=Y, h=X)); f = wp.MoveTo(RCL + .02, 0.).LineTo(ro - .03, 0.).LineTo(ro - .03, d1 + .01).LineTo(RCL + .02, d0 + .01).Close().Face(); r = f.Extrude(w); rb.append(r.Rotate(Axis((0, 0, 0), Z), 360 / n * (i + .5)))
    if box:                                                              # box = (hub-side skin, depth, web thickness, webs): closed ring box in place of the plain disc
        tk, dp, tw, nw = box; body += cyl(-td - dp, tk, ro, RCL + .02) + cyl(-td - dp, dp + .01, RCL + .02 + 1.5 * tw, RCL + .02) + cyl(-td - dp, dp + .01, ro, ro - 2 * tw)
        for i in range(nw): body += Box(Pnt(RCL + .03, -tw / 2, -td - dp + .5 * tk), Pnt(ro - tw, tw / 2, -td + .01)).Rotate(Axis((0, 0, 0), Z), 360 / nw * (i + .5))
    if holes:
        for i in range(16): a = 2 * np.pi * i / 16; body -= Cylinder(Pnt(3.55 * np.cos(a), 3.55 * np.sin(a), -td - 1), Z, r=holes, h=td + 1.002)
    for r_ in rb: body += r_
    return body, rb
def proposal(td=.04, tin=.1, skin=.025, dp=.5, tw=.015, nw=16, brake=.1, out=(.3, .06), rc=2.05, rb=2.56, t=.1273):
    """the stiffened drum of stiff_drum.py as a solid; coil-side face of the disc at z = 0"""
    ro = RIN + t; b = cyl(0, L, ro, RIN) + cyl(-td, td, ro, rb - .01) + cyl(-tin, tin, rb, 1.76) + cyl(L, brake, ro, 4.64) + cyl(L - out[1], out[1], RM + .064 + out[0], ro - .01)
    b += cyl(-dp, skin, ro, rb) + cyl(-dp, dp - .01, rb + 1.5 * tw, rb) + cyl(-dp, dp - .01, ro, ro - 2 * tw)
    for i in range(nw): b += Box(Pnt(rb + .01, -tw / 2, -dp + .5 * skin), Pnt(ro - tw, tw / 2, -.5 * td)).Rotate(Axis((0, 0, 0), Z), 360 / nw * (i + .5))
    for i in range(16): a = 2 * np.pi * i / 16; b -= Cylinder(Pnt(3.55 * np.cos(a), 3.55 * np.sin(a), -1), Z, r=.43, h=1.002)
    return b
RM = 5.201
def solve(h=.6, order=3, nev=6, km=KM, **k):
    new = k.pop('new', None); RCL = 2.05 if new is not None else 1.9; (b_, rb), td = ((proposal(**new), []), new.get('tin', .1)) if new is not None else (shape(**k), k.get('td', .0818))
    b_ = Glue([b_ * cyl(-td - 1, 20, RCL), b_ - cyl(-td - 1, 20, RCL)]); mass = b_.mass * RHO / 1e3
    for f in b_.faces:
        lo, hi = f.bounding_box; w = max(hi.x, hi.y)
        if abs(lo.z + td) < 1e-6 and abs(hi.z + td) < 1e-6 and w < RCL + 1e-3: f.name = 'hub'
        elif abs(w - RIN) < 1e-3 and hi.z - lo.z > L * .8: f.name = 'gap'
    m = Mesh(OCCGeometry(b_).GenerateMesh(maxh=h, grading=.6)).Curve(order); V = VectorH1(m, order=order, dirichlet='hub'); u, v = V.TnT(); eps = lambda q: .5 * (Grad(q) + Grad(q).trans); lam, mu = E * NU / (1 + NU) / (1 - 2 * NU), E / 2 / (1 + NU); n = specialcf.normal(3)
    a = BilinearForm(V, symmetric=True); a += (2 * mu * InnerProduct(eps(u), eps(v)) + lam * Trace(eps(u)) * Trace(eps(v))) * dx; b = BilinearForm(V, symmetric=True, check_unused=False); b += km * RMAG / RIN * IfPos(z - ACT[0], 1, 0) * IfPos(ACT[1] - z, 1, 0) * (u * n) * (v * n) * ds('gap')
    with TaskManager():
        a.Assemble(); b.Assemble(); inv = a.mat.Inverse(V.FreeDofs(), inverse='sparsecholesky'); vec = [a.mat.CreateColVector() for _ in range(nev)]; ev = None
        for i, x_ in enumerate(vec): x_.SetRandom(i + 1)
        for it in range(16):
            w = []
            for x_ in vec: r = a.mat.CreateColVector(); r.data = b.mat * x_; y_ = a.mat.CreateColVector(); y_.data = inv * r; w.append(y_)
            t1 = a.mat.CreateColVector(); A = np.zeros((nev, nev)); B = np.zeros((nev, nev))
            for j in range(nev):
                t1.data = a.mat * w[j]; A[:, j] = [InnerProduct(p, t1) for p in w]; t1.data = b.mat * w[j]; B[:, j] = [InnerProduct(p, t1) for p in w]
            val, X = eigh((B + B.T) / 2, (A + A.T) / 2); idx = np.argsort(-val); val, X = val[idx], X[:, idx]; new = []
            for j in range(nev):
                y_ = a.mat.CreateColVector(); y_[:] = 0
                for i in range(nev): y_.data += float(X[i, j]) * w[i]
                new.append(y_)
            vec = new
            if ev is not None and np.allclose(ev[:4], val[:4], rtol=1e-4): break
            ev = val
    gf = GridFunction(V); sh = []
    for x_ in vec: gf.vec.data = x_; th = (np.arange(24) + .3) * 2 * np.pi / 24; ur = [(lambda q: q[0] * np.cos(p) + q[1] * np.sin(p))(gf(m((RIN + .06) * np.cos(p), (RIN + .06) * np.sin(p), 2.3))) for p in th]; sh.append(int(np.argmax(np.abs(np.fft.rfft(ur))[:9])))
    return dict(ratio=[float(q) for q in val], n=sh, steel_t=mass, ne=m.ne, ndof=V.ndof)
if __name__ == '__main__':
    todo = json.loads(sys.argv[1]) if len(sys.argv) > 1 else dict(today={}, new2=dict(new={}, h=.45, order=2), new3=dict(new={}, h=.45, order=3)); out = {}
    for nm, k in todo.items(): r = out[nm] = solve(**dict(k)); print(nm, k, [round(q, 3) for q in r['ratio']], r['n'], 'steel %.1f t' % r['steel_t'], r['ne'], r['ndof'], flush=True)
    if len(sys.argv) == 1: R = Results('generator', 'own_drum.py'); R.data.update(out=out); R.save()
