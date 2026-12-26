#!/usr/bin/env python3
"""Generator magnetics: nonlinear 2D field of the published cross-section (Generator_detail.STEP) in NGSolve.
12 slots and 10 poles repeat 20 times round the machine, so 18 degrees are solved with periodic edges."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from common import *
from ngsolve import *; from netgen.occ import *
import ngsolve; ngsolve.SetNumThreads(2)
D2R = np.pi / 180; MU0 = 4e-7 * np.pi
# radii and angles measured in the reference repository's CAD/Generator_detail.zip
R = dict(yi=4.5201, si=4.6132, so=5.0598, op=5.0648, st=5.0688, mi=5.0789, mo=5.1373, ro=5.2646)
LEN, P2, SLOTS, NSEC = 2.1695, 200, 240, 20; BR, MUR = 1.279, 1.06; TAU = 360 / P2
SLOTA = (.566, 1.218); OPENA = (.776, 1.007); MIDA = .892; MAGA = .8 * TAU; SP = 360 / SLOTS
OM = 7.56 * 2 * np.pi / 60; F_E = 100 * 7.56 / 60; TRATED = 15e6 / .957 / OM; KF = .65; RHOCU = 2.52e-8
# lamination: EN 10106 M400-50A guaranteed points 1.53/1.63/1.73 T at 2500/5000/10000 A/m, low end typical
BH = np.array([[0, 0], [.2, 45], [.5, 70], [.8, 100], [1.0, 135], [1.2, 230], [1.35, 520], [1.45, 1200], [1.53, 2500], [1.63, 5000], [1.73, 10000], [1.85, 22000], [2.0, 60000], [2.3, 298000], [3.5, 1253000]])

def sector(r1, r2, a1, a2):
    n = 2; p = lambda r, a: Pnt(r * np.cos(a * D2R), r * np.sin(a * D2R), 0); m = .5 * (a1 + a2)
    w = Wire([Segment(p(r1, a1), p(r2, a1)), ArcOfCircle(p(r2, a1), p(r2, m), p(r2, a2)), Segment(p(r2, a2), p(r1, a2)), ArcOfCircle(p(r1, a2), p(r1, m), p(r1, a1))])
    return Face(w)
def geometry(rot=0., h=1.0, dg=0.0, wedge=False):
    """dg closes the gap uniformly (the rotor grows inwards) for the magnetic-stiffness check. wedge: our open slots, the mouth as wide as the slot and
    filled by a wedge, in place of the published tooth tips"""
    A = 18.; g = {k: v - (dg if k in ('mi', 'mo', 'ro') else 0) for k, v in R.items()}; W = sector(g['yi'], g['ro'], 0, A); parts = []
    gm = .5 * (g['st'] + g['mi']); mats = {}
    st = sector(g['yi'], g['st'], 0, A); cut = []
    for k in range(12):
        o = k * SP; 
        for nm, a, b in ((f'cu{k}l', SLOTA[0], MIDA), (f'cu{k}r', MIDA, SLOTA[1])):
            f = sector(g['si'], g['so'], o + a, o + b); f.faces.name = nm; f.faces.maxh = .02 * h; cut.append(f)
        t = sector(g['so'], g['op'], o + SLOTA[0] + .1, o + SLOTA[1] - .1); f = sector(g['so'], g['st'], o + (SLOTA if wedge else OPENA)[0], o + (SLOTA if wedge else OPENA)[1]); f.faces.name = 'wedge' if wedge else 'air'; f.faces.maxh = .004 * h; cut.append(f)
    for c in cut: st = st - c
    st.faces.name = 'fe'; st.faces.maxh = .02 * h
    d = (g['mi'] - g['st']) / 3; ag = [sector(g['st'] + i * d, g['st'] + (i + 1) * d, 0, A) for i in range(3)]
    for i, f in enumerate(ag): f.faces.name = 'gap' if i == 1 else 'air'; f.faces.maxh = .004 * h
    ry = sector(g['mo'], g['ro'], 0, A); ry.faces.name = 'fe'; ry.faces.maxh = .02 * h
    rg = sector(g['mi'], g['mo'], 0, A); ms = []; dom = sector(g['mi'], g['mo'], 0, A)
    for j in range(-2, 12):
        c = rot + (j + .5) * TAU; a, b = c - MAGA / 2, c + MAGA / 2; a, b = max(a, 0), min(b, A)
        if b - a < 1e-6: continue
        f = sector(g['mi'], g['mo'], a, b); f.faces.name = 'mag' + ('N' if j % 2 == 0 else 'S'); f.faces.maxh = .012 * h; ms.append(f); rg = rg - f
    if rg.faces: rg.faces.name = 'air'; rg.faces.maxh = .012 * h
    G = Glue([st] + cut + ag + [ry, rg] + ms)
    tr = Rotation(Axis((0, 0, 0), Z), A)
    lo, hi = [], []
    for e in G.edges:
        s, t = e.start, e.end; a1, a2 = np.arctan2(s.y, s.x) / D2R, np.arctan2(t.y, t.x) / D2R; r1, r2 = np.hypot(s.x, s.y), np.hypot(t.x, t.y)
        if abs(a1) < 1e-6 and abs(a2) < 1e-6: lo.append((min(r1, r2), e))
        elif abs(a1 - A) < 1e-6 and abs(a2 - A) < 1e-6: hi.append((min(r1, r2), e))
        elif abs(r1 - r2) < 1e-7 and (abs(r1 - g['yi']) < 1e-6 or abs(r1 - g['ro']) < 1e-6): e.name = 'outer'
    lo.sort(key=lambda q: q[0]); hi.sort(key=lambda q: q[0]); assert len(lo) == len(hi), (len(lo), len(hi))
    for (_, a), (_, b) in zip(lo, hi): a.Identify(b, f'per', IdentificationType.PERIODIC, tr)
    return Mesh(OCCGeometry(G, dim=2).GenerateMesh(maxh=.05 * h, grading=.4)).Curve(3), g

def phases(ni, elec):
    """slot-half name -> ampere-turns. Tooth k (between slots k-1 and k) carries one coil; elec = current angle [rad]."""
    J = {}; 
    for k in range(12):
        th = k * 150.; best = min(((ph, sg) for ph in range(3) for sg in (1, -1)), key=lambda q: abs((th - 15 - (120 * q[0] + (0 if q[1] > 0 else 180)) + 180) % 360 - 180))
        i = best[1] * ni * np.cos(elec - best[0] * 2 * np.pi / 3)
        J[f'cu{k}r'] = J.get(f'cu{k}r', 0) - i; J[f'cu{(k+1)%12}l'] = J.get(f'cu{(k+1)%12}l', 0) + i     # coil round the tooth between slot k and k+1
    return J
class Machine:
    def __init__(s, rot=0., h=1.0, order=3, dg=0., wedge=None):
        """wedge: relative permeability of the slot wedge, None = published tooth tips"""
        s.wedge = wedge; s.mesh, s.g = geometry(rot, h, dg, wedge is not None); s.rot = rot; s.fes = Periodic(H1(s.mesh, order=order, dirichlet='outer')); s.A = GridFunction(s.fes)
        from scipy.interpolate import PchipInterpolator
        pc = PchipInterpolator(BH[:, 0], BH[:, 1]); bb = np.linspace(0, 3.5, 176); hh = pc(bb); w = np.r_[0, np.cumsum(.5 * (hh[1:] + hh[:-1]) * np.diff(bb))]
        s.bh = BSpline(2, [0] + list(bb) , list(hh)); s.W = s.bh.Integrate(); s.area = Integrate(1, s.mesh, definedon=s.mesh.Materials('cu0l'))
        s.r = sqrt(x * x + y * y)
    def B(s): return CF((grad(s.A)[1], -grad(s.A)[0]))
    def solve(s, ni=0., elec=0., br=BR, frozen=None):
        A, v = s.fes.TnT(); b = CF((grad(A)[1], -grad(A)[0])); nb = sqrt(b * b + 1e-12); J = phases(ni, elec); a = BilinearForm(s.fes)
        fe, mg = s.mesh.Materials('fe'), s.mesh.Materials('mag.*'); M = s.mesh.MaterialCF({'magN': 1., 'magS': -1.}, 0) * br * CF((x, y)) / s.r
        Jc = s.mesh.MaterialCF({k: q / s.area for k, q in J.items()}, 0)
        a += SymbolicEnergy(s.W(nb), definedon=fe); a += SymbolicEnergy(.5 / MU0 * b * b, definedon=s.mesh.Materials('air|gap|cu.*'))
        if s.wedge: a += SymbolicEnergy(.5 / MU0 / s.wedge * b * b, definedon=s.mesh.Materials('wedge'))
        a += SymbolicEnergy(.5 / (MU0 * MUR) * (b - M) * (b - M), definedon=mg); a += SymbolicEnergy(-Jc * A)
        with TaskManager():
            r, w = s.A.vec.CreateVector(), s.A.vec.CreateVector(); e0 = a.Energy(s.A.vec)
            for it in range(40):
                a.Apply(s.A.vec, r); a.AssembleLinearization(s.A.vec); w.data = a.mat.Inverse(s.fes.FreeDofs(), inverse='sparsecholesky') * r; dec = InnerProduct(w, r); t = 1.; old = s.A.vec.CreateVector(); old.data = s.A.vec
                while True:
                    s.A.vec.data = old - t * w; e = a.Energy(s.A.vec)
                    if e <= e0 + 1e-10 * abs(e0) or t < 1e-3: break
                    t *= .5
                e0 = e
                if abs(dec) < 1e-9 * max(1, abs(e0)): break
        s.J = J; return s
    def torque(s):
        b = s.B(); er = CF((x, y)) / s.r; et = CF((-y, x)) / s.r; d = (s.g['mi'] - s.g['st']) / 3
        return -LEN / MU0 / d * NSEC * Integrate(s.r * (b * er) * (b * et), s.mesh, definedon=s.mesh.Materials('gap'), order=8)
    def pull(s):
        b = s.B(); er = CF((x, y)) / s.r; et = CF((-y, x)) / s.r; G = s.mesh.Materials('gap'); return Integrate(((b * er)**2 - (b * et)**2) / 2 / MU0, s.mesh, definedon=G) / Integrate(1, s.mesh, definedon=G)
    def gapwave(s, n=1440):
        rm = .5 * (s.g['st'] + s.g['mi']); a = (np.arange(n) + .5) * 18 / n * D2R; b = s.B(); br = np.array([(lambda v: v[0] * np.cos(t) + v[1] * np.sin(t))(b(s.mesh(rm * np.cos(t), rm * np.sin(t)))) for t in a]); return a, br
    def harmonic(s):
        a, br = s.gapwave(); c = 2 / len(a) * np.sum(br * np.exp(-1j * 100 * a)); return abs(c), np.angle(c), np.sqrt(np.mean(br**2)), np.abs(br).max()
    def linkage(s):
        """flux linkage per turn of each phase for the whole machine, all coils in series [Wb]"""
        L = np.zeros(3)
        for k in range(12):
            th = k * 150.; ph, sg = min(((ph, sg) for ph in range(3) for sg in (1, -1)), key=lambda q: abs((th - 15 - (120 * q[0] + (0 if q[1] > 0 else 180)) + 180) % 360 - 180))
            m = lambda n: Integrate(s.A, s.mesh, definedon=s.mesh.Materials(n)) / s.area
            L[ph] += sg * (m(f'cu{(k+1)%12}l') - m(f'cu{k}r')) * LEN * NSEC
        return L
    def dqangle(s):
        """electrical angle at which the phase current is aligned with the magnet flux (d-axis), from open-circuit linkage"""
        L = s.linkage(); a = np.array([0, 2, 4]) * np.pi / 3; return np.angle(np.sum(L * np.exp(1j * a))), 2 / 3 * abs(np.sum(L * np.exp(1j * a)))

def hand():
    g = R['mi'] - R['st']; ge = g + (R['mo'] - R['mi']) / MUR; bso = R['st'] * (OPENA[1] - OPENA[0]) * D2R; ts = SP * D2R * R['st']; u = bso / 2 / ge
    gam = 4 / np.pi * (u * np.arctan(u) - np.log(np.sqrt(1 + u * u))); kc = ts / (ts - gam * ge); Bp = BR * (R['mo'] - R['mi']) / MUR / (kc * ge); B1 = 4 / np.pi * np.sin(np.pi / 2 * .8) * Bp
    kw = .9330; rg = .5 * (R['st'] + R['mi'])
    # torque from the fundamental shear stress: T = 2 pi r^2 L * kw * B1 * A_rms / sqrt(2); solve for coil ampere-turns
    Arms = TRATED / (2 * np.pi * rg**2 * LEN) * np.sqrt(2) / kw / B1; ni = Arms * np.sqrt(2) * 2 * np.pi * rg / (2 * SLOTS)
    return dict(carter=kc, Bplateau=Bp, B1=B1, A_rms=Arms, NI_peak=ni, shear=TRATED / (2 * np.pi * rg**2 * LEN))

if __name__ == '__main__':
    Rz = Results('generator', 'magnetics.py'); H = hand(); print('hand', H)
    m = Machine(); m.solve(); B1, ph, Brms, Bmax = m.harmonic(); d, lam = m.dqangle(); print('open circuit: B1 %.3f  Brms %.3f  peak %.3f T, elements %d, d-axis %.1f deg, linkage/turn %.2f Wb' % (B1, Brms, Bmax, m.mesh.ne, d / D2R, lam))
    ni = H['NI_peak']; tq = []
    for sg in (1, -1):
        m.solve(ni, d + sg * np.pi / 2); tq.append(m.torque())
    sg = 1 if tq[0] > tq[1] else -1; print('torque at hand NI', [t / 1e6 for t in tq], 'needed', TRATED / 1e6, 'emf formula 1.5 p lam NI', 1.5 * 100 * lam * ni / 1e6)
    m.solve(ni, d + sg * np.pi / 2); t1 = abs(m.torque())
    for _ in range(4): ni *= TRATED / t1; m.solve(ni, d + sg * np.pi / 2); t1 = abs(m.torque())
    Acu = m.area; Jrms = ni / np.sqrt(2) / (Acu * KF); B = Norm(m.B()); smp = [];
    def bmax(r0, a): v = m.B()(m.mesh(r0 * np.cos(a * D2R), r0 * np.sin(a * D2R))); return float(np.hypot(*v))
    teeth = [np.mean([bmax(q, k * SP + (SLOTA[1] + SLOTA[0] + SP) / 2 % SP) for q in (4.75, 4.85, 4.95)]) for k in range(12)]; Bt = max(teeth)
    Bys = max(bmax(.5 * (R['yi'] + R['si']), k * SP + .892) for k in range(12)); Byr = max(bmax(.5 * (R['mo'] + R['ro']), k * .1) for k in range(1, 180))
    print('rated: NI peak %.0f A, J %.2f A/mm2, tooth %.2f, stator yoke %.2f, rotor yoke %.2f T' % (ni, Jrms / 1e6, Bt, Bys, Byr))
    fine = Machine(h=.6, order=3); fine.solve(ni, d + sg * np.pi / 2); tf = abs(fine.torque()); fine.solve(); B1f = fine.harmonic()[0]; print('finer mesh', fine.mesh.ne, 'torque', tf / 1e6, 'vs', t1 / 1e6, 'B1', B1f, B1)
    Rz.claim('torque_target', 'Torque the generator must hold at 7.56 rpm (15 MW / 0.957 / speed)', TRATED, 'N m', 'published', SRC + ' assembly.rated_power, drivetrain.generator.rpm_efficiency')
    Rz.computed('B1_open', 'Air-gap flux density, fundamental, no load', B1, 'T', f'hand {H["B1"]:.3f} T with Carter factor {H["carter"]:.3f}; finer mesh {B1f:.3f}')
    Rz.computed('NI_rated', 'Peak ampere-turns per coil at rated torque', ni, 'A', f'hand {H["NI_peak"]:.0f} A; 0.65 slot fill assumed by the reference')
    Rz.computed('J_rated', 'Copper current density at rated torque', Jrms / 1e6, 'A/mm2 rms', 'reference design window 3 to 6 A/mm2')
    Rz.computed('B_tooth', 'Highest tooth flux density at rated load', Bt, 'T'); Rz.computed('shear_stress', 'Air-gap shear stress at rated torque', H['shear'], 'Pa', 'reference optimiser starts from 60 kPa')
    Rz.data.update(hand=H, B1=B1, Brms=Brms, Bpeak=Bmax, linkage=lam, d_axis=d, sign=sg, NI=ni, J=Jrms, Acu=Acu, B_tooth=Bt, B_yoke_s=Bys, B_yoke_r=Byr, torque=dict(coarse=t1, fine=tf, ne=[m.mesh.ne, fine.mesh.ne]), Trated=TRATED); Rz.save()
