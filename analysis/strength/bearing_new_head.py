"""Life of the two main bearings of the head that is being drawn (CHANGES.md: 29 rollers of 260 in each row, 650 long in front, two rows of 350 at 10 degrees behind, middles s 4350 and 6220), by both sums: with the weights the published machine has (as analysis/bearings) and with our own.
python analysis/strength/bearing_new_head.py  -> results_bearing_new_head.json       Loads: analysis/loads, the wind on the PUBLISHED machine, blades that do not shake. Basic life by ISO 281 with constants from memory; no maker has confirmed a rating.
Our weights: the turning parts as weighed, with the old casting of the hub taken out and the new one (229.6 t, middle on the hub centre) put in, 8.9 t off for the pitch plates. The shaft is taken 60 t heavier than the old one; it hangs between or beside the bearings and moves little."""
import sys, json, pathlib; H = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent), str(H.parent/'bearings')]
import numpy as np; from base import *; import larger_rollers as LR; B = LR.B
(mr, xr), (mg, xg), (ms, xs) = (turning()[k] for k in ('rotor', 'gen_rotor', 'shaft')); mo, co = geo.mass('hub.hub_casting'); xo = float(along(co)); C1, C2 = 4.35, 6.22; NEW = 229.6e3; OFF = 8.9e3
m2 = mr-mo+NEW-OFF; x2 = (mr*xr-mo*xo+NEW*0.-OFF*0.)/m2
def go(rotor, gen, lss, c1, c2, g):
    """each (kg, s in metres behind the hub centre along the shaft)"""
    keep = B.reactions; W = {k: (m, c1-s) for k, (m, s) in dict(rotor=rotor, gen_rotor=gen, lss=lss).items()}; LR.B.reactions = lambda T, My, Mz, SPAN=c2-c1: keep(T, My, Mz, c2-c1)
    try: o = LR.life(g, W, series())
    finally: LR.B.reactions = keep
    return {k: ([round(float(x), 2) for x in v] if isinstance(v, (list, tuple)) else round(float(v), 2)) for k, v in o.items()}
if __name__ == '__main__':
    S1 = LR.C1/1e3; pub = {k: (m, S1-a) for k, (m, a) in B.W.items()}; old = LR.pair(135, 500, 215, 2500, B.BG['beta'], 49, 1100, 1400, 620, 600); new = LR.pair(260, 650, 350, 2900, 10.); ours_old = ((mr, xr), (mg, xg), (ms, xs)); ours = ((m2, x2), (mg, xg), (ms+60e3, 5.2)); P = (pub['rotor'], pub['gen_rotor'], pub['lss']); r = {}
    heavy = ((m2+17e3, x2), (mg, xg), (ms+60e3, 5.2)); light = ((m2-17e3, x2), (mg, xg), (ms+60e3, 5.2))
    for n, a in {'drawn bearings 1.2 m apart, published weights (repeats results_bearings.json)': (*P, S1, LR.C2/1e3, old), 'drawn bearings 1.2 m apart, our old weights (compare load_path.json)': (*ours_old, S1, LR.C2/1e3, old), 'new bearings 1.87 m apart, published weights': (*P, C1, C2, new), 'new bearings 1.87 m apart, weights of the new head': (*ours, C1, C2, new), 'the same, turning parts 17 t heavier': (*heavy, C1, C2, new), 'the same, 17 t lighter': (*light, C1, C2, new), 'new bearings 2.6 m apart (rear one 0.73 further back), weights of the new head': (*ours, C1, 6.95, new), 'rollers 300 x 700 and 2 x 350 on 3.1 m, 1.87 m apart, weights of the new head': (*ours, C1, C2, LR.pair(300, 700, 350, 3100, 10.)), 'the same rollers, 2.6 m apart': (*ours, C1, 6.95, LR.pair(300, 700, 350, 3100, 10.))}.items(): r[n] = go(*a); print(n, r[n])
    r['weights, kg and metres behind the hub centre'] = dict(old=[list(map(float, q)) for q in ours_old], new=[list(map(float, q)) for q in ours], old_casting=[float(mo), xo]); print(r['weights, kg and metres behind the hub centre']); (H/'results_bearing_new_head.json').write_text(json.dumps(r, indent=1)+'\n')
