"""The letters of the machine's own number: outlines from the one typeface that comes with the repository (crew/font: DejaVu Sans Bold, free to pass on, licence beside it).
For cover.py, tower.py and transition.py, so that A07 looks the same everywhere."""
import math
import numpy as np
from layout import FONT
from build123d import Text, Vector, GeomType

NUMBER = 'A07'          # the turbine's number, invented
WIDE = .74              # how narrow the number is drawn against the typeface: the nacelle has no room for more

def lettering(txt, w, h, points=4):
    """outlines of letters in the typeface of the repository (layout.FONT), every sign h high, the line squeezed to be w long, or with w = None as narrow as the number on the nacelle; centred, x to the right, y up: one list of rings a letter, the outer one first"""
    out = []; X = 0.; gap = .085*h
    for ch in txt:
        f = Text(ch, 1000., font_path=FONT).faces()[0]; rings = []
        for wire in [f.outer_wire(), *f.inner_wires()]:
            p = []
            for e in wire.order_edges():
                n = 1 if e.geom_type == GeomType.LINE else points
                q = [e.position_at(t/n) for t in range(n+1)]
                if p and (q[0]-Vector(*p[-1], 0)).length > (q[-1]-Vector(*p[-1], 0)).length: q = q[::-1]
                p += [(v.X, v.Y) for v in q[1 if p else 0:]]
            rings.append(np.array(p[:-1] if math.dist(p[0], p[-1]) < .01 else p))
        lo, hi = rings[0].min(0), rings[0].max(0); k = h/(hi[1]-lo[1]); out.append([np.c_[(r[:, 0]-lo[0])*k, (r[:, 1]-lo[1])*k-h/2] for r in rings])
    n = [o[0][:, 0].max() for o in out]; w = w or WIDE*sum(n)+gap*(len(txt)-1); c = (w-gap*(len(txt)-1))/sum(n); X = -w/2
    for o, m in zip(out, n):
        for r in o: r[:, 0] = X+r[:, 0]*c
        X += m*c+gap
    return out
