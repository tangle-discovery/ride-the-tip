"""Tower + monopile geometry, soil springs and rotor-nacelle mass, shared by the beam and shell models."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from common import *; from common.beam import *
E, G, RHO, OUTFIT, FY = 200e9, 79.3e9, 7800., 1.07, 345e6             # published material and outfitting factor
TZ = [15, 28, 41, 54, 67, 80, 93, 106, 119, 132, 144.386]
TD = [10, 10, 9.926, 9.443, 8.833, 8.151, 7.390, 6.909, 6.748, 6.572, 6.5]
TT = [.039496, .036456, .033779, .032192, .030708, .029101, .027213, .024009, .020826, .023998]
PZ = [-75, -30, -25, -20, -15, -10, -5, 0, 5, 10, 15]; PT = [.055341, .055341, .053449, .051509, .049527, .047517, .045517, .043527, .042242, .041058]
RNA = dict(m=945769.7, c=np.array([-7.321, -.0998, 4.598]), I=np.array([3.785e8, 2.719e8, 2.528e8]))   # inertias about the tower top
G_SOIL, NU_SOIL = 140e6, .4                                              # published (WISDEM modelling options, HAWC2 soil file)
SRC_SOIL = SRC + ' HAWC2/IEA-15-240-RWT-Monopile/scripts/make_soil_file.py'
def wall(z):
    if z >= 15: i = min(np.searchsorted(TZ, z, 'right') - 1, 9); return np.interp(z, TZ, TD), TT[i]
    i = min(np.searchsorted(PZ, z, 'right') - 1, 9); return 10., PT[i]
def k_soil(z, g=G_SOIL, law='published'):
    """lateral, axial soil stiffness per metre of pile [N/m/m]"""
    h = np.maximum(-30 - z, 0); r = 5.
    if law == 'api': return 22e6 * h, 4 * 60e6 * r / (1 - NU_SOIL) * 0 + 3e8 + 0 * h     # API RP 2GEO initial modulus, dense sand below water table
    return 32 * (1 - NU_SOIL) * g * r / (7 - 8 * NU_SOIL) * (1 + .55 * (2 - NU_SOIL) * h / r), 4 * g * r / (1 - NU_SOIL) * (1 + .6 * (1 - NU_SOIL) * h / r)
def sec(z):
    D, t = wall(z); Do, Di = D, D - 2 * t; A = np.pi / 4 * (Do**2 - Di**2); I = np.pi / 64 * (Do**4 - Di**4); return D, t, A, I
def beam_model(base='soil', dz=3.0, g=G_SOIL, law='published', water=True, P=None, skin=False):
    z0 = -30. if base == 'fixed' else -75.; brk = [z for z in PZ[:-1] + TZ if z >= z0]
    z = np.unique(np.concatenate([np.linspace(a, b, max(1, round((b - a) / dz)) + 1) for a, b in zip(brk, brk[1:])]).round(6)); n = len(z)
    X = np.c_[np.zeros((n, 2)), z]
    def prop(e):
        zm = .5 * (z[e] + z[e+1]); D, t, A, I = sec(zm); As = A / 2 * 1.06; m = RHO * OUTFIT * A; Im = RHO * OUTFIT * I; mw = 0
        if water and zm < 0: Di = D - 2 * t; mw = 1025 * np.pi / 4 * ((D**2 if zm > -30 else 0) + Di**2) if zm > -30 else 0    # added mass Ca=1 and trapped water
        M6 = np.diag([m + mw, m + mw, m, Im, Im, 2 * Im]); return np.diag([G * As, G * As, E * A, E * I, E * I, G * 2 * I]), M6
    N = None
    if P: N = np.array([-(P + 9.81 * sum(sec(.5*(z[i]+z[i+1]))[2] * RHO * OUTFIT * (z[i+1] - z[i]) for i in range(e, n - 1))) for e in range(n - 1)])
    K, M, Kg = assemble(X, prop, N); T = 6 * (n - 1)
    m, c = RNA['m'], RNA['c']; Mr = np.zeros((6, 6)); S = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
    Mr[:3, :3] = m * np.eye(3); Mr[:3, 3:] = -m * S; Mr[3:, :3] = m * S; Mr[3:, 3:] = np.diag(RNA['I']) ; M[T:, T:] += Mr
    i15 = int(np.argmin(abs(z - 15))); M[6*i15:6*i15+3, 6*i15:6*i15+3] += np.eye(3) * 1e5; M[6*i15+3:6*i15+6, 6*i15+3:6*i15+6] += np.diag([1.25e6, 1.25e6, 2.5e6])
    fixed = np.arange(6)
    if base != 'fixed':
        fixed = np.array([5]); 
        xg, wg = gauss(3)
        for e in range(n - 1):
            if z[e+1] > -30 + 1e-9: break
            L = z[e+1] - z[e]
            for x, w in zip(xg, wg):
                s = (x + 1) / 2; h = np.array([1-3*s*s+2*s**3, L*(s-2*s*s+s**3), 3*s*s-2*s**3, L*(s**3-s*s)]); dh = np.array([(-6*s+6*s*s)/L, 1-4*s+3*s*s, (6*s-6*s*s)/L, 3*s*s-2*s]); kx, kz = k_soil(z[e] + s * L, g, law); o = 6 * e
                for idx, sg in (([0, 4, 6, 10], [1, 1, 1, 1]), ([1, 3, 7, 9], [1, -1, 1, -1])):
                    v = h * sg; K[np.ix_([o + i for i in idx], [o + i for i in idx])] += kx * w * L / 2 * np.outer(v, v)
                    if skin: v = dh * sg; K[np.ix_([o + i for i in idx], [o + i for i in idx])] += kz * 5.**2 / 2 * w * L / 2 * np.outer(v, v)   # wall friction resists tilting of the pile
                v = np.array([1 - s, s]); K[np.ix_([o+2, o+8], [o+2, o+8])] += kz * w * L / 2 * np.outer(v, v)
    return z, K + (Kg if P else 0), M, fixed
