"""Few, straight triangles for ruled faces. The kernel fills a long, slightly twisted face between two curves with thousands of slivers, and still strays from the true surface by three times
the tolerance asked for. Straight strips from one curve to the other need the corners on the two curves only. The corners on the edges stay the kernel's own, so the solid stays closed."""
import numpy as np
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_BSplineSurface
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

def strip(f, tri, v, q):
    """f: face, tri: its triangulation, v: its corners, q: the kernel's triangles, from 0, turned the right way. Returns better triangles, or q itself where the face is not a simple ruled one"""
    if len(q) < 24: return q
    a = BRepAdaptor_Surface(f)
    if a.GetType() != GeomAbs_BSplineSurface: return q
    b = a.BSpline()
    if not ((b.UDegree() == 1 and b.NbUKnots() == 2) or (b.VDegree() == 1 and b.NbVKnots() == 2)): return q
    E, x = [], TopExp_Explorer(f, TopAbs_EDGE)
    while x.More():
        l = TopLoc_Location(); p = BRep_Tool.PolygonOnTriangulation_s(TopoDS.Edge(x.Current()), tri, l)
        if p is None: return q
        E.append([p.Node(i)-1 for i in range(1, p.NbNodes()+1)]); x.Next()
    c = [e for e in E if len(e) > 2]; s = [e for e in E if len(e) == 2]
    if len(E) != 4 or len(c) != 2 or len(s) != 2: return q
    same = lambda i, j: i == j or np.abs(v[i]-v[j]).max() < 1e-6
    A, B = c; ends = [(e[0], e[1]) for e in s]; join = lambda i, j: any(same(i, m) and same(j, n) or same(i, n) and same(j, m) for m, n in ends)
    if not join(A[0], B[0]): B = B[::-1]
    if not (join(A[0], B[0]) and join(A[-1], B[-1])): return q
    ta, tb = (np.r_[0, np.cumsum(np.linalg.norm(np.diff(v[e], axis=0), axis=1))] for e in (A, B)); ta, tb = ta/ta[-1], tb/tb[-1]; i = j = 0; T = []
    while i < len(A)-1 or j < len(B)-1:                       # the next corner is the one that comes first along its own curve
        if j == len(B)-1 or (i < len(A)-1 and ta[i+1]+ta[i] <= tb[j+1]+tb[j]): T.append((A[i], A[i+1], B[j])); i += 1
        else: T.append((A[i], B[j+1], B[j])); j += 1
    T = np.array(T); n = lambda t: np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]).sum(0)
    return T if n(T)@n(q) > 0 else T[:, ::-1]
