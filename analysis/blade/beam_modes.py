#!/usr/bin/env python3
"""Blade natural frequencies, still and rotating, from a beam FE written here (common/beam.py), for three property sets:
own layup integration, the ElastoDyn deck, and the SONATA matrices. Published to compare: 0.508286/0.694685/4.084712 Hz."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from common import *; from common.beam import *; import section as S

HUB = 3.97; g = S._load(); Z = g['zmax']
PUB = dict(flap=0.508286, edge=0.694685, torsion=4.084712)
WIKI = 'https://github.com/IEAWindSystems/IEA-15-240-RWT/wiki/Frequently-Asked-Questions-(FAQ) "What are the values of structural damping?"'

def props_at(eta, kind):
    s = S.section(eta, 800); th = np.radians(s['twist'])
    if kind == 'own':
        return (section_C(s['EIflap'], s['EIedge'], s['GJ'], s['EA'], s['GAf'], s['GAe'], s['ec'], th),
                section_M(s['mass'], s['If'], s['Ie'], s['mc'], th))
    if kind == 'elastodyn':
        p = S.published(eta)['ed']
        return (section_C(p['EIflap'], p['EIedge'], s['GJ'], s['EA'], s['GAf'], s['GAe'], (0, 0), th),
                section_M(p['mass'], s['If'], s['Ie'], (0, 0), th))
    ep = g['ep']; k, m = ep['stiffness_matrix'], ep['inertia_matrix']; I = lambda d, n: float(np.interp(eta, d['grid'], d[n]))
    C = np.zeros((6, 6))
    for i in range(6):
        for j in range(i, 6): C[i, j] = C[j, i] = I(k, f'K{i+1}{j+1}')
    # SONATA: x suction, y trailing edge. "K44 is edge": its axis 4 is the moment about x, as rx here.
    M = section_M(I(m, 'mass'), I(m, 'i_flap'), I(m, 'i_edge'), (I(m, 'cm_x'), I(m, 'cm_y')), 0)
    R = np.array([[np.cos(th), np.sin(th), 0], [-np.sin(th), np.cos(th), 0], [0, 0, 1]]); Q = np.kron(np.eye(2), R)
    return Q.T @ C @ Q, Q.T @ M @ Q

_c = {}
def frequencies(kind, ne=48, rpm=0.0, pitch=0.0, n=8, straight=False):
    eta = np.linspace(0, 1, ne + 1); X = np.zeros((ne + 1, 3)); X[:, 2] = eta * Z
    pb = np.interp(eta, g['axis']['x']['grid'], g['axis']['x']['values'])     # prebend: upwind, away from +x suction/downwind
    if not straight: X[:, 0] = pb
    P = []
    for e in range(ne):
        q = (e + .5) / ne; key = (kind, round(q, 6))
        if key not in _c: _c[key] = props_at(q, kind)
        P.append(_c[key])
    om = rpm * 2 * np.pi / 60; m = np.array([p[1][0, 0] for p in P]); dz = Z / ne; zc = (np.arange(ne) + .5) * dz + HUB
    f = m * om**2 * zc * dz; N = np.r_[np.cumsum(f[::-1])[::-1][1:], 0] + f / 2
    K, M, G = assemble(X, lambda e: P[e], N)
    # centrifugal softening for motion in the rotor plane and along the span; rotor plane = y at zero pitch
    c_, s_ = np.cos(pitch), np.sin(pitch); u = np.array([s_, c_, 0]); W = np.outer(u, u); W[2, 2] = 1
    A = np.kron(np.eye(2 * 0 + (ne + 1)), np.block([[W, np.zeros((3, 3))], [np.zeros((3, 6))]]))
    Ks = K + G - om**2 * 0.5 * (A @ M @ A + (A @ M @ A).T)
    F, V = modes(Ks, M, np.arange(6), n)
    out = []
    for i in range(n):
        v = V[:, i].reshape(-1, 6); amp = np.r_[np.abs(v[-1, 0]), np.abs(v[-1, 1]), 2 * np.abs(v[-1, 5])]
        out.append((F[i], ('flap', 'edge', 'torsion')[int(np.argmax(amp))]))
    return out
def pick(o, k, i=0): return [f for f, n in o if n == k][i]

if __name__ == '__main__':
    R = Results('blade', 'beam_modes.py'); T = {}
    for kind in ('own', 'elastodyn', 'sonata'):
        o = frequencies(kind, n=10); T[kind] = [(round(f, 4), n) for f, n in o]; print(kind, T[kind])
        r = frequencies(kind, rpm=7.56, n=10); T[kind + '_7.56rpm'] = [(round(f, 4), n) for f, n in r]
    print('7.56 rpm own', T['own_7.56rpm'])
    # a case with a known answer: uniform cantilever, first bending = 3.5160/(2 pi) sqrt(EI/m)/L^2
    C = np.diag([1e14, 1e14, 1e13, 1e10, 1e10, 1e10]); M6 = np.diag([500, 500, 500, 1e-3, 1e-3, 1e-3]); X = np.c_[np.zeros((21, 2)), np.linspace(0, 100, 21)]
    f0 = modes(*assemble(X, lambda e: (C, M6))[:2], np.arange(6), 2)[0][0]; ex = 3.51602 / 2 / np.pi * np.sqrt(1e10 / 500) / 1e4
    print('uniform cantilever', f0, 'exact', ex); assert abs(f0 / ex - 1) < 1e-3
    conv = {ne: [pick(frequencies('own', ne), k) for k in ('flap', 'edge')] for ne in (12, 24, 48, 96)}; print('mesh', conv)
    # hand: Rayleigh quotient with the shape y = (r/R)^2.4 on the published ElastoDyn table
    a = np.array(reference()['elastic']['rows']); x = a[:, 0]; n_ = 2.4
    def ray(col): return np.sqrt(np.trapezoid(a[:, col] * (n_*(n_-1)*np.maximum(x, 1e-9)**(n_-2) / Z**2)**2, x) / np.trapezoid(a[:, 3] * x**(2*n_), x)) / 2 / np.pi
    hand = dict(flap=ray(4), edge=ray(5)); print('hand Rayleigh', hand)
    s = T['own']; so = T['sonata']
    for k in ('flap', 'edge', 'torsion'):
        R.claim(f'freq_{k}_published', f'Blade first {k} frequency, reference FAQ', PUB[k], 'Hz', 'published', WIKI)
        R.computed(f'freq_{k}_own', f'Blade first {k} frequency, own layup integration + own beam FE', pick(s, k), 'Hz', f'published {PUB[k]:.3f} Hz; gap {100*(pick(s,k)/PUB[k]-1):+.1f} %')
    for k in ('flap', 'edge'):
        d = pick(T['own_7.56rpm'], k)
        R.computed(f'freq_{k}_rated', f'Blade first {k} frequency at 7.56 rpm', d, 'Hz', f'centrifugal stiffening from {pick(s,k):.3f} Hz at standstill; no gyroscopic coupling')
    R.data.update(sets=T, mesh=conv, hand=hand, published=PUB)
    M = json.loads((AN / 'blade/results_section.json').read_text())['data']['mass']
    R.claim('mass_published', 'Blade mass, ElastoDyn deck / tabular file', 67921, 'kg', 'published', SRC + ' Documentation/IEA-15-240-RWT_tabular.xlsx Overview')
    R.claim('mass_own', 'Blade mass integrated from the published layup', M['own'], 'kg', 'computed', 'analysis/blade/section.py + WT_Ontology/IEA-15-240-RWT.yaml', 'no adhesive, root studs, paint beyond gelcoat, or lightning system: a real blade is heavier')
    R.save()
