#!/usr/bin/env python3
"""Blade section properties straight from the published layup, by thin-wall integration.

Independent of PreComp and SONATA (the two codes behind the published numbers): the shell and webs are cut into
strips, each ply sits at its own depth, EA/EI/mass come from strip sums, GJ from multi-cell Bredt-Batho shear flow.
Section axes: x towards the suction side (flap), y towards the trailing edge (edge), origin on the reference axis."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from common import *

G0 = {}
def _load():
    if G0: return G0
    y = ontology(); b = y['components']['blade']; st = b['structure']
    G0['mat'] = {m['name']: dict(rho=m['rho'], E=(m['E'][0] if isinstance(m['E'], list) else m['E']),
                 G=(m['G'][0] if isinstance(m['G'], list) else m['G'])) for m in y['materials']}
    G0['anch'] = {a['name']: a for a in st['anchors']}
    G0['layers'] = st['layers']; G0['shape'] = b['outer_shape']; G0['zmax'] = b['reference_axis']['z']['values'][-1]
    ax = b['reference_axis']; G0['axis'] = ax
    G0['af'] = [np.array(a, float) for a in reference()['airfoils']]
    G0['ep'] = b['structure']['elastic_properties']
    return G0
def gv(d, eta): return float(np.interp(eta, d['grid'], d['values']))

def outline(eta):
    """Closed contour, metres, TE suction side -> LE -> TE pressure side. Column 0 = x (suction +), 1 = y (TE +)."""
    g = _load(); f = eta * 49; i = min(int(f), 48); w = f - i
    def one(a):
        a = a[1:]                                                 # first row is the aerodynamic-centre marker, not a point
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(a, axis=0).T))]
        le = np.argmin(a[:, 0]); 
        if a[:le, 1].mean() < a[le:, 1].mean(): a, s = a[::-1], (s[-1] - s)[::-1]; le = np.argmin(a[:, 0])
        q = np.r_[np.linspace(0, s[le], 401), np.linspace(s[le], s[-1], 401)[1:]]
        return np.c_[np.interp(q, s, a[:, 0]), np.interp(q, s, a[:, 1])]
    a = (1 - w) * one(g['af'][i]) + w * one(g['af'][i + 1])
    c = gv(g['shape']['chord'], eta); off = gv(g['shape']['section_offset_y'], eta)
    return np.c_[a[:, 1] * c, a[:, 0] * c - off]

def anchor(eta, ref):
    a = _load()['anch'][ref['anchor']['name']]; return gv(a[ref['anchor']['handle']], eta)

def section(eta, n=1600):
    g = _load(); P = outline(eta)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; L = s[-1]; s /= L
    q = np.linspace(0, 1, n + 1); Q = np.c_[np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])]
    # breakpoints by layer are honoured by fractional strip coverage
    d = np.diff(Q, axis=0); ds = np.hypot(*d.T); M = 0.5 * (Q[1:] + Q[:-1]); t = d / ds[:, None]
    nrm = np.c_[t[:, 1], -t[:, 0]]                                   # candidate inward normal
    cen = M.mean(0)
    if ((cen - M) * nrm).sum(1).mean() < 0: nrm = -nrm
    ang = np.unwrap(np.arctan2(t[:, 1], t[:, 0])); k = np.gradient(ang) / ds     # curvature for the offset strip length
    k = np.abs(np.clip(k, -1 / 0.12, 1 / 0.12))
    strips = []; Gt = np.zeros(n); depth = np.zeros(n); tw = {}
    def add(x, E, rho, area, th, tang): strips.append((x, E, rho, area, th, tang))
    for l in g['layers']:
        th = gv(l['thickness'], eta); m = g['mat'][l['material']]
        if th <= 0: continue
        if 'web' in l: tw.setdefault(l['web'], []).append((l['name'], th, m)); continue
        a, b = anchor(eta, l['start_nd_arc']), anchor(eta, l['end_nd_arc'])
        cov = np.clip((np.minimum(q[1:], b) - np.maximum(q[:-1], a)) * n, 0, 1)
        if cov.sum() == 0: continue
        dep = depth + th / 2; area = cov * ds * th * np.clip(1 - dep * k, 0.05, 1)
        # near a sharp trailing edge the two walls would overlap: limit the depth to the local half thickness
        add(M + nrm * dep[:, None], m['E'], m['rho'], area, th, t); Gt += cov * th * m['G']; depth += cov * th
    webs = {}
    for w, ls in tw.items():
        a, b = [gv(g['anch'][w][h], eta) for h in ('start_nd_arc', 'end_nd_arc')]
        pa = np.array([np.interp(a, q, Q[:, i]) for i in (0, 1)]); pb = np.array([np.interp(b, q, Q[:, i]) for i in (0, 1)])
        h = np.hypot(*(pb - pa)); u = (pb - pa) / h; ta, tb = np.interp(a, .5*(q[1:]+q[:-1]), depth), np.interp(b, .5*(q[1:]+q[:-1]), depth)
        nn = 100; z = ta + (np.arange(nn) + .5) / nn * (h - ta - tb); X = pa + z[:, None] * u
        for _, th, m in ls: add(X, m['E'], m['rho'], np.full(nn, (h - ta - tb) / nn * th), th, np.tile(u, (nn, 1)))
        webs[w] = dict(a=a, b=b, pa=pa, pb=pb, h=h, Gt=sum(th * m['G'] for _, th, m in ls))
    X = np.concatenate([s_[0] for s_ in strips]); A = np.concatenate([s_[3] for s_ in strips])
    E = np.concatenate([np.full(len(s_[3]), s_[1]) for s_ in strips]); R = np.concatenate([np.full(len(s_[3]), s_[2]) for s_ in strips])
    T = np.concatenate([s_[5] for s_ in strips]); 
    EA = (E * A).sum(); ec = (E * A) @ X / EA; mass = (R * A).sum(); mc = (R * A) @ X / mass
    D = X - ec; W = E * A
    EIf, EIe, EIfe = W @ D[:, 0]**2, W @ D[:, 1]**2, W @ (D[:, 0] * D[:, 1])
    D = X - mc; W = R * A; If, Ie = W @ D[:, 0]**2, W @ D[:, 1]**2
    # shear stiffness by projection, with the plate-like shear factor left in the strip G t
    ts = np.linspace(0, 1, n + 1); GAf = (Gt * ds * t[:, 0]**2).sum(); GAe = (Gt * ds * t[:, 1]**2).sum()
    for w in webs.values(): u = (w['pb'] - w['pa']) / w['h']; GAf += w['Gt'] * w['h'] * u[0]**2; GAe += w['Gt'] * w['h'] * u[1]**2
    # torsion: cells separated by webs, ordered from the trailing edge
    ws = sorted(webs.values(), key=lambda w: w['a']); m_ = .5 * (q[1:] + q[:-1])
    cells = len(ws) + 1; F = np.zeros((cells, cells)); Ar = np.zeros(cells)
    def poly(p): return 0.5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], 1)) - np.dot(p[:, 1], np.roll(p[:, 0], 1)))
    mid = Q[:-1] + nrm * (depth / 2)[:, None]
    fl = ds / np.maximum(Gt, 1)
    edges = [(0, 1)] + [(w['a'], w['b']) for w in ws] + [(.5, .5)]
    for i in range(cells):
        a0, b0 = edges[i]; a1, b1 = edges[i + 1]
        on = ((m_ >= a0) & (m_ < a1)) | ((m_ > b1) & (m_ <= b0)) if i < cells - 1 else (m_ >= a0) & (m_ <= b0)
        F[i, i] += fl[on].sum()
        pts = np.r_[mid[(m_ >= a0) & (m_ < a1)], mid[(m_ > b1) & (m_ <= b0)]] if i < cells - 1 else mid[on]
        Ar[i] = poly(pts)
        for j, k_ in ((i - 1, i - 1), (i, i + 1)):
            if 0 <= j < len(ws):
                f = ws[j]['h'] / ws[j]['Gt']; F[i, i] += f
                if 0 <= k_ < cells: F[i, k_] -= f
    qf = np.linalg.solve(F, 2 * Ar); GJ = 2 * Ar @ qf
    return dict(eta=eta, r=eta * g['zmax'], mass=mass, EA=EA, EIflap=EIf, EIedge=EIe, EIfe=EIfe, GJ=GJ, GAf=GAf, GAe=GAe,
                ec=ec, mc=mc, If=If, Ie=Ie, twist=gv(g['shape']['twist'], eta), chord=gv(g['shape']['chord'], eta),
                thick=np.ptp(P[:, 0]), webs=webs, zc=ec)

def published(eta):
    """The two published sets: ElastoDyn deck (PreComp) and the SONATA 6x6 matrices of the ontology."""
    e = reference()['elastic']['rows']; e = np.array(e); f = lambda c: float(np.interp(eta, e[:, 0], e[:, c]))
    ep = _load()['ep']; K = lambda k: np.array(ep['stiffness_matrix'][k]); x = ep['stiffness_matrix']['grid']; I = lambda v: float(np.interp(eta, x, v))
    EA = K('K33')
    return dict(ed=dict(mass=f(3), EIflap=f(4), EIedge=f(5)),
                so=dict(mass=I(ep['inertia_matrix']['mass']), EIflap=I(K('K55') - K('K35')**2 / EA), EIedge=I(K('K44') - K('K34')**2 / EA),
                        GJ=I(K('K66')), EA=I(EA)))

def hand(eta):
    """Pocket-calculator version: two carbon caps, the triax shell as a thin ellipse, trailing-edge glass. No webs, no foam."""
    g = _load(); s = section(eta); L = {l['name']: gv(l['thickness'], eta) for l in g['layers']}; m = g['mat']
    c, h = s['chord'], s['thick']; bcap = 0.9; tc = L['Spar_Cap_SS']; ts = L['Shell_skin'] + L['Shell_skin_inner']
    flap = 2 * m['CarbonUD']['E'] * bcap * tc * (h * 0.47 - ts / 2 - tc / 2)**2 + m['glass_triax']['E'] * ts * np.pi / 4 * (h / 2 - ts / 2)**2 * (1.5 * c + h / 2)
    ute = L['TE_reinforcement_SS']; a_te = 2 * 0.75 * ute * m['glass_uni']['E']; a_sh = 2 * c * ts * m['glass_triax']['E']; a_cap = 2 * bcap * tc * m['CarbonUD']['E']
    y = np.array([0.95 * c, 0.5 * c, 0.33 * c]); a = np.array([a_te, a_sh, a_cap]); yc = a @ y / a.sum()
    edge = a @ (y - yc)**2 + m['glass_triax']['E'] * ts * np.pi / 4 * (c / 2 - ts / 2)**2 * (1.5 * h + c / 2) + a_cap * bcap**2 / 12
    return dict(EIflap=flap, EIedge=edge)

if __name__ == '__main__':
    R = Results('blade', 'section.py'); rows = []
    print(' eta   chord |  mass own/ED/SONATA | flap own/ED/SON (e9) | edge own/ED/SON (e9) | GJ own/SON')
    for e in (0, .05, .1, .15, .2, .3, .4, .5, .6, .7, .8, .9, .95):
        s, p = section(e), published(e); h = hand(e); a, b = p['ed'], p['so']
        print(f"{e:4.2f} {s['chord']:6.2f} | {s['mass']:6.0f} {a['mass']:6.0f} {b['mass']:6.0f} | {s['EIflap']/1e9:7.3f} {a['EIflap']/1e9:7.3f} {b['EIflap']/1e9:7.3f} (hand {h['EIflap']/1e9:6.2f}) | "
              f"{s['EIedge']/1e9:7.3f} {a['EIedge']/1e9:7.3f} {b['EIedge']/1e9:7.3f} (hand {h['EIedge']/1e9:6.2f}) | {s['GJ']/1e9:7.3f} {b['GJ']/1e9:7.3f}")
        rows.append(dict(eta=e, own={k: s[k] for k in ('mass', 'EIflap', 'EIedge', 'GJ', 'EA')}, hand=h, **p))
    x = np.linspace(0, 1, 201); m = [section(e)['mass'] for e in x]; Z = _load()['zmax']
    M = np.trapezoid(m, x) * Z; Mp = np.trapezoid([published(e)['ed']['mass'] for e in x], x) * Z; Ms = np.trapezoid([published(e)['so']['mass'] for e in x], x) * Z
    fine = [section(.3, n)['EIedge'] for n in (400, 1600, 6400)]
    print('blade mass own, ElastoDyn, SONATA', M, Mp, Ms, 'EIedge strips 400/1600/6400', fine)
    R.data.update(stations=rows, mass=dict(own=M, elastodyn=Mp, sonata=Ms), refine_EIedge=fine)
    R.save()
