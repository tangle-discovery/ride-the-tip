"""Inner corners of a solid that were left sharp: every edge where two faces meet at an angle and the metal is on the outside of the bend (a notch). There a sum of stress has no finite answer and cracks begin.
python analysis/strength/sharp_edges.py FILE.brep [least bend in degrees, 12]      Tangent joints (the edges of a rounding) have a bend of nothing and are not listed. Tried on a block with a step: the one inner edge is found, the outer ones are not (python ... test)"""
import sys, math, numpy as np
from build123d import *
from OCP.TopExp import TopExp_Explorer; from OCP.TopAbs import TopAbs_EDGE, TopAbs_REVERSED; from OCP.TopoDS import TopoDS; from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface; from OCP.BRep import BRep_Tool; from OCP.gp import gp_Pnt, gp_Vec
def look(s, least=12.):
    seen = {}; bad = 0
    for f in s.faces():
        S = BRepAdaptor_Surface(f.wrapped); fr = f.wrapped.Orientation() == TopAbs_REVERSED; X = TopExp_Explorer(f.wrapped, TopAbs_EDGE)
        while X.More():
            e = X.Current(); X.Next(); e_ = getattr(TopoDS, 'Edge_s', None) or TopoDS.Edge; e = e_(e)
            if BRep_Tool.Degenerated_s(e): continue
            C = BRepAdaptor_Curve(e); a, b = C.FirstParameter(), C.LastParameter(); r = BRep_Tool.CurveOnSurface_s(e, f.wrapped, 0., 0.); pc = r[0] if isinstance(r, tuple) else r
            if pc is None: bad += 1; continue
            q = []
            for t in (.1, .3, .5, .7, .9):
                w = a + (b - a) * t; P, T, U, V = gp_Pnt(), gp_Vec(), gp_Vec(), gp_Vec(); C.D1(w, P, T); uv = pc.Value(w); S.D1(uv.X(), uv.Y(), gp_Pnt(), U, V); n = U.Crossed(V)
                if n.Magnitude() < 1e-12 or T.Magnitude() < 1e-12: q.append(None); continue
                n = np.array((n.X(), n.Y(), n.Z())) / n.Magnitude() * (-1 if fr else 1); T = np.array((T.X(), T.Y(), T.Z())) / T.Magnitude() * (-1 if e.Orientation() == TopAbs_REVERSED else 1); q.append((np.array((P.X(), P.Y(), P.Z())), n, np.cross(n, T)))
            seen.setdefault(Edge(e), []).append(q)
    out = []
    for e, L in seen.items():
        if len(L) != 2: continue
        best = None
        for A, B in zip(*L):
            if A is None or B is None: bad += 1; continue
            g = math.degrees(math.acos(max(-1., min(1., float(A[1] @ B[1])))))
            if g > least and A[1] @ B[2] > 0 and (best is None or g > best[0]): best = g, A[0]
        if best: out.append((round(best[0]), round(e.length), [round(float(x) / 1e3, 2) for x in best[1]]))
    return sorted(out, key=lambda q: -q[0]), len(seen), bad
if __name__ == '__main__':
    if sys.argv[1] == 'test': o = look((Box(100, 100, 50) + Pos(20, 0, 50) * Box(60, 100, 50)).solids()[0]); print(o); assert len(o[0]) == 1 and o[0][0][0] == 90; sys.exit()
    s = max(import_brep(sys.argv[1]).solids(), key=lambda b: b.volume); o, n, bad = look(s, *[float(x) for x in sys.argv[2:3]]); print(f'{n} edges, {bad} points not read; {len(o)} inner corners left sharp: bend in degrees, length in mm, place in m')
    for q in o: print('  ', *q)
