"""The turning tool ALONE as a hold of the rotor while people are in the hub: all four cylinders pinned to the brake disc, their oil shut in by the check valves, no pump.
Sizes from crew/turner.py and crew/stator.py. Factors for people's work: weight x 1.35, wind x 1.5, material 1.1, bolts and pins 1.25 (EN 1990 and EN 1993 as for a structure, from memory; a rule book for lifting people doubles the usual coefficient of a lifting tool, that is not applied here, because the lock pins are a second hold).
Oil against its rated pressure without factors on the load: the rating carries its own (test at 1.5 x, assumed).      python turner_hold.py [write]"""
import json, math, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent; pi = math.pi
S0, RF, RC, RL, SD = 6948., 4780., 4800., 5044., 6759.8; BORE, OD, ROD, PIN, P0 = 180., 230., 110., 110., 1060.; SPAN, OUT_, IN_ = 879., 26, 16; RATED = 70.       # mm, MPa
OIL, E, GM, GM2 = 1400., 210e3, 1.1, 1.25                               # bulk modulus of the oil with a little air [MPa, from memory]
A1, A2 = pi / 4 * BORE**2, pi / 4 * (BORE**2 - ROD**2)
MOUNT = 1.0e6                                                           # N/mm, stiffness of mount, pins and shoe in a row [assumed, 0.5 to 2 tried]
def geo(t): c = math.hypot(RC * math.sin(t), RC * math.cos(t) - RF); return c, RF * RC * math.sin(t) / c
def stiff(c, push, mount):
    """of one cylinder with its oil shut in [N/mm]; eye to eye c. Only the side that is pressed counts"""
    front = c - P0; L1, L2 = front - 80 - 190, 1128 - front; a, L = (A1, L1) if push else (A2, L2); return 1 / (L / (OIL * a) + (c - 200) / (E * pi / 4 * ROD**2) + 1 / mount)
def share(M, way, mount=MOUNT):
    """forces [N] in one pushing and one pulling cylinder at rest for a moment M [N mm]. way 1: the drawn-out pair pushes, the drawn-in pair pulls; -1 the other way"""
    o = {p: geo(math.radians(OUT_ if (p == 'push') == (way > 0) else IN_)) for p in ('push', 'pull')}; k = {p: stiff(o[p][0], p == 'push', mount) for p in o}; s = 2 * sum(k[p] * o[p][1]**2 for p in o); return {p: M * k[p] * o[p][1] / s for p in o}, {p: o[p][0] for p in o}
def buckling(P, c):
    """rod in the cylinder, pinned at both eyes, bent out by 3 mm at the gland (play and sag, assumed), against first yield of a rod of 650 MPa; critical force by power iteration"""
    n = 400; H = c / n; x = [i * H for i in range(n + 1)]; body = 1190.; I = [pi / 64 * (OD**4 - BORE**4) if u < min(body, c - 118) else pi / 64 * ROD**4 for u in x]; w = [math.sin(pi * i / n) for i in range(n + 1)]
    for _ in range(40):
        k = [a / (E * i) for a, i in zip(w, I)]; g = [0.]; v = [0.]
        for i in range(1, n + 1): g.append(g[-1] + (k[i-1] + k[i]) / 2 * H)
        for i in range(1, n + 1): v.append(v[-1] + (g[i-1] + g[i]) / 2 * H)
        v = [v[n] * i / n - a for i, a in enumerate(v)]; m = max(v); w = [a / m for a in v]
    cr = 1 / m; e = 3. + c / 1000; return cr, (P / (pi / 4 * ROD**2) + P * e / (1 - P / cr) / (pi * ROD**3 / 32)) / (650 / GM) if P < cr else 99.
FOOT, SCREWS, FYFOOT = 530., 6, 690.                                                    # as drawn
def parts(P, F, c, push):
    """used share of every part of one cylinder's path. P with factors, F without [N]"""
    fu, fyp, s690, weld = 900., 650., 690., 470. / .9 / GM2; r = {}; ps = (50, 90)
    r['oil against 700 bar'] = F / (A1 if push else A2) / RATED; p = P / (A1 if push else A2); r['cylinder wall'] = math.sqrt(3) * p * OD**2 / (OD**2 - BORE**2) / (s690 / GM)
    if push: r['rod in buckling'] = buckling(P, c)[1]
    else: r['rod in pull'] = P / (pi / 4 * (ROD - 6)**2) / (fyp / GM)     # 6 mm for grooves and thread at the piston
    r['eye of the rod, 90 mm'] = (P / 2 / ((98 - 55.4) * 90)) / (355 / GM)      # net section beside the pin; steel of the eye assumed S355
    r['eye pin, bending and shear'] = math.hypot(P / 8 * (90 + 4 * 3 + 2 * 50) / (pi * PIN**3 / 32) / (1.5 * fyp / GM), P / 2 / (pi * PIN**2 / 4) / (.6 * fu / GM2))
    b, h, t = FOOT, 123., 35.; lever = RF - 4466.5; ax = S0 - SD; J = t * (2*b*(h/2)**2 + 2*b**3/12 + 2*h*(b/2)**2 + 2*h**3/12); I = t * (2*b**3/12 + 2*h*(b/2)**2)
    tau = P * lever * math.hypot(b, h) / 2 / J + P / (2 * (b + h) * t); s = P * ax * b / 2 / I + .21 * P * ax / (b * h * h / 6); r['weld of the mount on the stator disc'] = math.hypot(s, tau * math.sqrt(3)) / weld
    left = 1 - 44 / 117.; Jf = left * b * h * (b*b + h*h) / 12; r['foot of the mount between its slots'] = math.hypot((P * lever * math.hypot(b, h) / 2 / Jf + P / (left * b * h)) * math.sqrt(3), P * (S0 - 6792) * 6 / (left * h * b * b)) / (FYFOOT / GM)
    V = P * (RL - RC); q = V / SPAN; Q = math.hypot(P / 2, q + .1 * P); W = pi * 160**3 / 32; r['shoe pin in the disc'] = math.hypot(Q * (50 + 8 + 15) / W / (1.5 * fyp / GM), Q / (pi * 160**2 / 4) / (.6 * fu / GM2))
    z = shoe(P); k = max(z, key=z.get); r['beam of the shoe, ' + k] = z[k]; r['plates of the shoe under the eye'] = math.hypot(P / 2 * 115 / (50 * 210**2 / 6), math.sqrt(3) * P / 2 / (50 * 210)) / (s690 / GM); r['four M10 of a check valve'] = P / (A1 if push else A2) * pi * 10**2 / 4 / 58 / (.9 * 800 / GM2)
    r['edge of the lock hole in the brake disc'] = Q / 160 / 100 / (1.5 * 345 / GM); r['six M16 of a pin cylinder'] = P * (S0 - 6779.8) / SPAN / SCREWS / 157 / (.9 * 1000 / GM2) * 1.15; return r                      # 1.15 for prying: the flange of 24 mm is strong enough not to yield first (T-stub, EN 1993-1-8), so the bolts govern
def shoe(P):
    """the beam of the shoe (S690, s 6920 to 7080, a box between the pins), section by section. The eye hangs 244 mm further in than the pins and 168 mm behind the brake disc: the pins answer with a couple along the radius and one along the shaft, and each brings its own from the disc (220 mm). Plate and blocks in front of the beam are not counted"""
    rad, ax = P * (RL - RC) / SPAN, P * (S0 - 6779.8) / SPAN; o = {}
    for nm, x, h, hi, wi in (('at the far pin', 0., 285., 161., 160.), ('box, far end', 140., 290., 220., 80.), ('box, near end', SPAN - 140, 326., 231., 80.), ('at the near pin', SPAN, 340., 161., 160.)):
        Mi, Mo = rad * x, abs(ax * x - P / 2 * 220); Wi = (160 * h**3 - wi * hi**3) / 6 / h; Wo = (h * 160**3 - hi * wi**3) / 6 / 160; o[nm] = (Mi / Wi + Mo / Wo + P / 2 / (160 * h - wi * hi)) / (690 / GM)
    return o
def case(Mk, Md, way, mount=MOUNT):
    a, c = share(Md, way, mount); b, _ = share(Mk, way, mount); return {p: dict(force=a[p] / 1e6, bar=b[p] / (A1 if p == 'push' else A2) * 10, used=parts(a[p], b[p], c[p], p == 'push')) for p in a}
W1, WIND = 72809 * 9.81 * 30.17 / 1e6, 3.1711                           # MN m: one blade level, wind on one blade at 12 m/s x 1.2 (crew/turner.py)
def main():
    out = {}
    for nm, w, v in (('27.2 MNm', W1, WIND), ('15.4 MNm', W1 / 2, WIND), ('3.5 MNm', 0., WIND)):
        for way in (1, -1):
            worst = (0, '', '')
            for mount in (.5e6, 1e6, 2e6):                              # nobody knows this stiffness well: the worst of three counts
                for p, d in case((w + v) * 1e9, (1.35 * w + 1.5 * v) * 1e9, way, mount).items():
                    if mount == 1e6: print(f"{nm} {'drawn-out pair pushes' if way > 0 else 'drawn-out pair pulls '} {p}: {d['force']:.2f} MN, {d['bar']:.0f} bar without factors ", {k: round(a, 2) for k, a in d['used'].items()})
                    k = max(d['used'], key=d['used'].get); worst = max(worst, (d['used'][k], k, p))
            out[f"{nm} {'out pushes' if way > 0 else 'out pulls'}"] = dict(share=round(worst[0], 2), part=worst[1], side=worst[2]); print('   ->', worst)
    return out
if __name__ == '__main__':
    for a in sys.argv[1:]:
        if a.startswith('foot='): FOOT = float(a[5:])
        if a.startswith('screws='): SCREWS = int(a[7:])
        if a.startswith('steel='): FYFOOT = float(a[6:])
    o = main()
    if 'write' in sys.argv: (HERE / 'results_turner_hold.json').write_text(json.dumps(o, indent=1))
