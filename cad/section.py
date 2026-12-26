"""Exact cut through the machine on the vertical shaft plane (y=0 of the nacelle), drawn from the solids.
python cad/section.py OUT.png x0 x1 z0 z1   (nacelle frame, metres)"""
import sys, warnings; warnings.filterwarnings('ignore')
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.path import Path; from matplotlib.patches import PathPatch
from build123d import *
from params import make
from assembly import all_parts, frames, world_loc
from lib import MATERIALS
def cut(P, N, ps, win=None):
    """yield (name, material, [(outer, inners)]) in the x-z plane, metres, origin at the tower top"""
    inv = world_loc(N, 'nacelle').inverse(); big = 40000
    for p in ps:
        for fr, nm in frames(p):
            L = inv*world_loc(N, fr); fs = []
            bb = p.solid().bounding_box(); half = max(abs(v) for v in (*bb.min, *bb.max))*1.8
            for l in p.at:
                M = L*l; T = M.inverse(); o = T*Location((0, 0, 0)); pl = Plane(origin=o.position, x_dir=(T*Location((1, 0, 0))).position-o.position, z_dir=(T*Location((0, 1, 0))).position-o.position)
                c = (M*Location(tuple(bb.center()))).position; r = bb.diagonal/2
                if abs(c.Y) > r: continue
                if win and (c.X+r < win[0]*1000 or c.X-r > win[1]*1000 or c.Z+r < win[2]*1000 or c.Z-r > win[3]*1000): continue
                try: s = p.solid().intersect(pl*Rectangle(2*big, 2*big))
                except Exception: s = None
                if s is None: continue
                for f in (s.faces() if hasattr(s, 'faces') else [q for z in s for q in z.faces()]):
                    def pts(w):
                        out = []
                        for e in w.order_edges() if hasattr(w, 'order_edges') else w.edges():
                            for t in np.linspace(0, 1, 2 if e.geom_type == GeomType.LINE else 14): out.append(e.position_at(t))
                        return np.array([(lambda q: (q.X/1000, q.Z/1000))((M*Location(tuple(v))).position) for v in out])
                    fs.append((pts(f.outer_wire()), [pts(w) for w in f.inner_wires()]))
            if fs: yield nm, p.material, fs
def draw(ax, cuts, lw=.4):
    for nm, mat, fs in cuts:
        for o, inn in fs:
            V = np.concatenate([o]+inn); C = np.concatenate([[Path.MOVETO]+[Path.LINETO]*(len(w)-1) for w in [o]+inn])
            ax.add_patch(PathPatch(Path(V, C), fc=np.clip(MATERIALS[mat][1], .12, 1), ec='k', lw=lw))
if __name__ == '__main__':
    w = [float(v) for v in sys.argv[2:6]]; P = make(); N, ps, b = all_parts(P); ps = [p for p in ps if p.group != 'blade' or p.name in ('root_insert', 'root_stud')]
    f, ax = plt.subplots(figsize=(14, 14*(w[3]-w[2])/(w[1]-w[0]))); ax.set_position([.03, .03, .96, .96]); draw(ax, cut(P, N, ps, w)); ax.set_xlim(*w[:2]); ax.set_ylim(*w[2:]); ax.set_aspect('equal'); f.savefig(sys.argv[1], dpi=95)
