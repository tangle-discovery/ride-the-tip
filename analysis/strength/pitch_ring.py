"""The rings of the pitch bearing as solids: a piece as wide as half the distance from ball to ball, straight, held in its length at both ends (as if every ball carried what the worst one does), pressed by the worst ball in both rows.
Sections from crew/hub.py: outer ring r 2725 to 2960, z -360 to -60; inner ring r 2450 (root of its teeth, assumed) to 2715, z -320 to 0; rows at z -130 and -246, balls of 100 mm, grooves of 51.5 mm radius.
Load: analysis/bearings pitch_ball (1.35 x the largest blade moment, rigid rings, even sharing). The stress right under a ball is judged by its Hertz pressure in analysis/bearings; here everything further from the middle of the contact than twice its half length counts (the hardened skin and what lies just under it is what the Hertz pressure judges).
      python pitch_ring.py [write] [rows=-100.8,-244.8] [up=20] [h=1]"""
import sys, json, pathlib; import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / 'bearings')]
Q = next(c['value'] for c in json.loads((HERE.parent / 'bearings/results_pitch.json').read_text())['claims'] if c['id'].endswith('pitch_ball'))
RP, RB, RG = 2.720, .050, .0515; L = np.pi * RP / 130; FY = 500e6       # 42CrMo4 quenched and tempered, 100 to 160 mm thick: 500 to 550 by source (extracts of data sheets), the lower taken; a thicker blank is weaker still; the hardened skin is stronger
BOX = dict(outer=(2.960, -.360, -.060), inner=(2.450, -.320, 0.)); GAP = .005; HOLE = None      # far side, bottom, top [m]; half the gap between the rings; HOLE: radius, half width, top of a blind bolt hole in the outer ring, right behind a ball
def contact(): import pitch; p, a, b = pitch.point(Q, 2 * RB, RG / 2 / RB, 2 * RP); return p, max(a, b), min(a, b)
def ring(which, rows, up=0., h=1.):
    from netgen.occ import Box, Cylinder, Pnt, Y, OCCGeometry; import ngsolve as ng
    p0, a, b = contact(); out = which == 'outer'; sg = 1 if out else -1; far_, bot, top = BOX[which]; top += up
    s = Box(Pnt(RP + GAP, 0, bot), Pnt(far_, L, top)) if out else Box(Pnt(far_, 0, bot), Pnt(RP - GAP, L, top))
    if out and HOLE: from netgen.occ import Z; s = s - Cylinder(Pnt(HOLE[0], 0, bot - .01), Z, HOLE[1], HOLE[2] - bot + .01)
    for z in rows: s = s - Cylinder(Pnt(RP, -1, z), Y, RG, 3)
    for f in s.faces:
        c = f.center
        if abs(c.y) < 1e-6 or abs(c.y - L) < 1e-6: f.name = 'ends'
        elif abs(c.z - (bot if out else top)) < 1e-6: f.name = 'fix'
        elif abs(c.x - RP) < .06 and min(abs(c.z - z) for z in rows) < .03 and abs(c.x - RP - sg * GAP) > 1e-6: f.name = 'groove'; f.maxh = .008 * h
        else: f.name = 'free'
    m = ng.Mesh(OCCGeometry(s).GenerateMesh(maxh=.022 * h)); m.Curve(3)
    V = ng.VectorH1(m, order=3, dirichlet='fix', dirichlety='ends|fix'); u, v = V.TnT(); E, nu = 210e9, .3; la, mu = E * nu / (1 + nu) / (1 - 2 * nu), E / 2 / (1 + nu)
    ep = lambda w: .5 * (ng.Grad(w) + ng.Grad(w).trans); sig = lambda w: 2 * mu * ep(w) + la * ng.Trace(ep(w)) * ng.Id(3)
    K = ng.BilinearForm(V, symmetric=True); K += ng.InnerProduct(sig(u), ep(v)) * ng.dx; pre = ng.Preconditioner(K, 'bddc')
    F = ng.LinearForm(V); d = np.array([1, 0, 1]) / np.sqrt(2) * sg; b = max(b, .008 * h)      # the contact is narrower than an element: spread to one element, the force stays
    for z in rows:                                                       # the ball sits over the end y = 0: half of it presses here
        t = ng.atan2((ng.z - z) * sg, (ng.x - RP) * sg) - np.pi / 4; q = 1 - (t * RG / a)**2 - (ng.y / b)**2; pr = ng.IfPos(q, q, 0) * ng.IfPos(RG + .002 - ng.sqrt((ng.z - z)**2 + (ng.x - RP)**2), 1, 0)      # only on the groove of this row
        c = Q / 2 / ng.Integrate(pr, m, ng.BND, definedon=m.Boundaries('groove'), order=16); F += c * pr * (v[0] * d[0] + v[2] * d[2]) * ng.ds('groove', bonus_intorder=12)
    with ng.TaskManager():
        K.Assemble(); F.Assemble(); g = ng.GridFunction(V); g.vec.data = ng.CGSolver(K.mat, pre.mat, maxiter=800, tol=1e-9) * F.vec
    S = sig(g); dev = S - ng.Trace(S) / 3 * ng.Id(3); mises = ng.sqrt(1.5 * ng.InnerProduct(dev, dev)); W = []
    for e in m.Elements(ng.VOL):
        P = np.array([m[v_].point for v_ in e.vertices]).mean(0); far = min(np.linalg.norm(P - np.array([RP + sg * RG / np.sqrt(2), 0, z + sg * RG / np.sqrt(2)])) for z in rows); W.append((float(mises(m(*P))), far, *P))
    W = np.array(W); q = W[W[:, 1] > 2 * a]; q = q[np.argsort(-q[:, 0])]
    edge = (max(rows) if out else min(rows)) + sg * RG / np.sqrt(2); lip = W[(W[:, 1] > a) & ((W[:, 4] - edge) * sg > 0)]; lip = lip[np.argsort(-lip[:, 0])]
    move = np.linalg.norm(g(m(RP + sg * .06, L / 2, top - .002 if out else bot + .002))); n = ng.specialcf.normal(3); push = float(ng.Integrate(ng.BoundaryFromVolumeCF((S * n)[0]), m, ng.BND, definedon=m.Boundaries('fix'), order=6)) * sg; assert abs(push / (len(rows) * Q / 2 / 2**.5) + 1) < .03, push      # what the seat gives back
    return dict(mises=float(q[2, 0]), at=q[2, 2:].round(3).tolist(), lip=float(lip[2, 0]), lip_at=lip[2, 2:].round(3).tolist(), lip_moves_mm=float(move) * 1e3, share=float(max(q[2, 0], lip[2, 0]) * 1.1 / FY), elements=int(m.ne))
if __name__ == '__main__':
    arg = dict(a.split('=') for a in sys.argv[1:] if '=' in a); rows = [float(z) / 1e3 for z in arg.get('rows', '-130,-246').split(',')]; up = float(arg.get('up', 0)) / 1e3; o = {}
    print('pressure, half length, half width of the contact', [float(f'{q:.4g}') for q in contact()])
    for w in ('outer', 'inner'):
        o[w] = ring(w, rows, up, float(arg.get('h', 1))); print(w, rows, up, {k: (round(v / 1e6) if k in ('mises', 'lip') else round(v, 3) if isinstance(v, float) else v) for k, v in o[w].items()}, flush=True)
    if 'write' in sys.argv: (HERE / 'results_pitch_ring.json').write_text(json.dumps(o, indent=1))
