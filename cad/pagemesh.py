"""Light stand-ins for parts that appear hundreds of times, for the page model only. The STEP files keep the real shapes."""
import math
import numpy as np
import drivetrain, support

def prisms(segs, axis='Z'):
    """segs: (a0, a1, radius, sides, end cap at a0, end cap at a1). Round things get smooth side normals, hexagons flat ones"""
    V, F, N = [], [], []; b = 0
    for a0, a1, r, n, c0, c1 in segs:
        t = 2*math.pi*np.arange(n)/n; ring = np.c_[np.cos(t), np.sin(t)]
        if n == 6:
            for i in range(n):
                p, q = ring[i], ring[(i+1) % n]; m = (p+q)/np.linalg.norm(p+q)
                V += [(*p*r, a0), (*q*r, a0), (*q*r, a1), (*p*r, a1)]; N += [(*m, 0)]*4; F += [(b, b+1, b+2), (b, b+2, b+3)]; b += 4
        else:
            V += [(*p*r, a0) for p in ring]+[(*p*r, a1) for p in ring]; N += [(*p, 0) for p in ring]*2
            for i in range(n): j = (i+1) % n; F += [(b+i, b+j, b+n+j), (b+i, b+n+j, b+n+i)]
            b += 2*n
        for a, s, on in ((a0, -1, c0), (a1, 1, c1)):
            if on: V += [(*p*r, a) for p in ring]; N += [(0, 0, s)]*n; F += [(b, b+i, b+i+1) if s > 0 else (b, b+i+1, b+i) for i in range(1, n-1)]; b += n
    V, N = np.array(V, float), np.array(N, float)
    if axis == 'X': V, N = V[:, [2, 0, 1]], N[:, [2, 0, 1]]
    return V, np.array(F), N, None

def bolt(d, l0, l1, nut0, nut1, axis):
    h = .8*d; s = []
    if nut0: s += [(l0-1.1*d, l0-h, d/2, 8, True, False), (l0-h, l0, .92*d, 6, True, False)]
    if nut1: s += [(l1, l1+h, .92*d, 6, False, True), (l1+h, l1+1.1*d, d/2, 8, False, True)]
    return prisms([(l0, l1, d/2, 8, False, False)]+s, axis)

def table(P):
    S = drivetrain.stations(P); g, k = P.g, P.k; z0 = -P.pb_h; nut = -(P.ring_h+P.sleeve_len); d = P.stud_d; t = {}
    t['root_stud'] = lambda: prisms([(nut-1.5*d, nut-.8*d, d/2, 8, True, False), (nut-.8*d, nut, .885*d, 6, True, False), (nut, P.stud_setback+P.stud_engage, P.stud_shank/2, 8, False, True)])
    t['root_insert'] = lambda: prisms([(0, P.insert_len, P.insert_od/2, 10, True, True)])
    t['root_sleeve'] = lambda: prisms([(nut, -P.ring_h, P.sleeve_od/2, 12, True, False)])
    t['pitch_hub_bolt'] = lambda: bolt(d, z0-300*k, -60*k, False, True, 'Z')
    t['hub_stud'] = lambda: bolt(64*g, S['flange0']-190*g, S['flange0']+145*g, True, False, 'X')
    t['disc_stud'] = lambda: bolt(48*g, S['flange1'], S['disc1'], False, True, 'X')
    t['end_cover_bolt'] = lambda: prisms([(S['shaft_end']-55*g, S['shaft_end']+131*g, 12*g, 6, False, False), (S['shaft_end']+131*g, S['shaft_end']+146*g, 18*g, 6, False, True)], 'X')
    t['nose_bolt'] = lambda: bolt(56*g, S['nflange0']+10*g, S['nflange1']+150*g, False, True, 'X')
    J = [(P.tower_z[a], support.flange_dims(P, P.tower_od[a], P.tower_t[a], P.tower_z[a])) for a, b in support.sections(P)]
    up = [q for q in P.pile_t if q[0] >= P.mp_flange_z-1]; J.append((P.mp_flange_z, support.flange_dims(P, P.pile_od, up[0][2], P.tower_z[0]-2000)))
    for nm, (zf, f) in zip([f'tower_bolt_{i}' for i in range(len(J)-1)]+['tp_bolt'], J): t[nm] = lambda zf=zf, f=f: bolt(f['d'], zf-f['h'], zf+f['h'], True, True, 'Z')
    return t
