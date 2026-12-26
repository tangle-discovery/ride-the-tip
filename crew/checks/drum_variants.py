"""python crew/checks/drum_variants.py   (about 90 s a shape)
weight against stiffness of the generator drum: variants of analysis/generator/stiff_drum.py, plus rings in the middle of the rim (drawn, but not in that model)"""
import sys, pathlib; A = pathlib.Path(__file__).resolve().parents[2]/'analysis'; sys.path[:0] = [str(A/'generator'), str(A)]
import numpy as np, stiff_drum as D
class V(D.Drum):
    def __init__(s, rings=None, **k):
        super().__init__(**k)
        if rings:
            d, t, which = rings
            for q in which: s.surf('RING', t, [(D.RM, s.zz[q]), (D.RM+.064+d, s.zz[q])])
N = D.NEW
# printed on 24 December, ratio = pull of the magnets over stiffness, oval (2) and tipping (1); below 1 it holds, today's 0.373 is the limit to respect
#   today 143.3 t 0.373 0.255 | rim 100: 125.7 0.399 | rim 85: 116.0 0.412 | rim 85 + three rings of 250: 121.0 0.396 | thinner disc and skin: 135.3 0.393 | brake disc 70: 139.3 0.437
#   rim 100 + box 700 deep: 128.8 0.356 | rim 85 + box 700: 119.1 0.368 | end flange 150 further out: rim 100 128.2 0.328, rim 85 118.5 0.337, rim 70 108.8 0.348 0.270
W = dict(N, out=[.45, .06])
for nm, k in dict(base=N, t100=dict(N, t=.1), t100out=dict(W, t=.1), t85out=dict(W, t=.085), t70out=dict(W, t=.07)).items():
    d = V(tag='var_'+nm, **k); print(nm, 'steel %.1f t' % d.mass(), {n: round(float(d.ratio(n)), 3) for n in (2, 1)}, flush=True)
