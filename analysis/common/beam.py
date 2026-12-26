"""Small 3D beam FE used for blade and tower: straight 2-node elements (exact Hermite/linear, shear-flexible),
section offsets for elastic and mass centres, pretwist, geometric stiffness. Own code, numpy only."""
import numpy as np
from scipy.linalg import eigh

def gauss(n): return np.polynomial.legendre.leggauss(n)

def element(L, C, M6, N=0.0):
    """Local z along the beam. dof: ux uy uz rx ry rz at both ends.
    C: 6x6 section stiffness for (gx, gy, ez, kx, ky, kz) with kx=rx' (moment about x), ky=ry'.
    M6: 6x6 section mass. N: axial tension for the geometric stiffness.
    Bending-exact shape functions via static condensation of the flexibility: K = T^T F^-1 T."""
    xg, wg = gauss(4); x = (xg + 1) / 2 * L; w = wg * L / 2
    Ci = np.linalg.inv(C); F = np.zeros((6, 6))
    def eq(z):                                                       # internal force at z from end forces at z=L
        a = L - z; H = np.eye(6); H[3, 1] = -a; H[4, 0] = a; return H
    for z, wt in zip(x, w): H = eq(z); F += wt * H.T @ Ci @ H
    Kbb = np.linalg.inv(F); T = -eq(0)                               # force at end a balances end b
    K = np.zeros((12, 12)); K[6:, 6:] = Kbb; K[:6, 6:] = T @ Kbb; K[6:, :6] = K[:6, 6:].T; K[:6, :6] = T @ Kbb @ T.T
    # mass and geometric stiffness: cubic Hermite for bending, linear for the rest
    M = np.zeros((12, 12)); Kg = np.zeros((12, 12))
    for z, wt in zip(x, w):
        s = z / L; h1, h2, h3, h4 = 1-3*s*s+2*s**3, L*(s-2*s*s+s**3), 3*s*s-2*s**3, L*(s**3-s*s)
        d1, d2, d3, d4 = (-6*s+6*s*s)/L, 1-4*s+3*s*s, (6*s-6*s*s)/L, 3*s*s-2*s
        B = np.zeros((6, 12)); D = np.zeros((2, 12))
        B[0, [0, 4, 6, 10]] = h1, h2, h3, h4; B[1, [1, 3, 7, 9]] = h1, -h2, h3, -h4
        B[2, [2, 8]] = 1 - s, s; B[5, [5, 11]] = 1 - s, s
        B[3, [1, 3, 7, 9]] = -d1, d2, -d3, d4; B[4, [0, 4, 6, 10]] = d1, d2, d3, d4
        D[0], D[1] = B[4], -B[3]
        M += wt * B.T @ M6 @ B; Kg += wt * N * D.T @ D
    return K, M, Kg

def section_C(EIf, EIe, GJ, EA, GAf, GAe, ec, th):
    """x = flap direction, y = edge, z = span; ec = elastic centre (x,y); th = twist [rad] rotating x towards y."""
    C = np.diag([GAf, GAe, EA, EIe, EIf, GJ])                        # rx bends in y (edge), ry bends in x (flap)
    return shift(C, ec, th, stiff=True)
def section_M(m, If, Ie, mc, th):
    M = np.diag([m, m, m, Ie, If, If + Ie]); return shift(M, mc, th, stiff=False)
def shift(S, c, th, stiff):
    # strain at the centre from strain at the reference axis: ez_c = ez + y*rx - x*ry ; ux_c = ux - y*rz, uy_c = uy + x*rz, uz_c likewise
    T = np.eye(6); T[2, 3], T[2, 4] = c[1], -c[0]
    if not stiff: T[0, 5], T[1, 5] = -c[1], c[0]
    S = T.T @ S @ T
    R = np.array([[np.cos(th), np.sin(th), 0], [-np.sin(th), np.cos(th), 0], [0, 0, 1]]); Q = np.zeros((6, 6)); Q[:3, :3] = Q[3:, 3:] = R
    return Q.T @ S @ Q

def assemble(X, props, N=None):
    """X: node coordinates (n,3); props(e)->(C, M6) in axes (x', y', tangent)."""
    n = len(X); K = np.zeros((6*n, 6*n)); M = K.copy(); G = K.copy()
    for e in range(n - 1):
        d = X[e+1] - X[e]; L = np.linalg.norm(d); t = d / L; ex = np.array([1., 0, 0]) - t[0] * t; ex /= np.linalg.norm(ex); ey = np.cross(t, ex)
        R = np.vstack([ex, ey, t]); C, M6 = props(e); k, m, g = element(L, C, M6, 0 if N is None else N[e])
        Q = np.kron(np.eye(4), R); i = slice(6*e, 6*e+12)
        K[i, i] += Q.T @ k @ Q; M[i, i] += Q.T @ m @ Q; G[i, i] += Q.T @ g @ Q
    return K, M, G

def modes(K, M, fixed, n=8):
    free = np.setdiff1d(np.arange(len(K)), fixed); w, v = eigh(K[np.ix_(free, free)], M[np.ix_(free, free)], subset_by_index=[0, n-1])
    V = np.zeros((len(K), n)); V[free] = v; return np.sqrt(np.maximum(w, 0)) / 2 / np.pi, V
