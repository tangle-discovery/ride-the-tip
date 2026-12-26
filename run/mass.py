#!/usr/bin/env python3
"""Weigh the machine that is in the pictures:  python run/mass.py    -> run/mass.md, run/machine_drawn.json        (numpy only; about a minute)
Reads the last whole build of every module (CREW_DIR/mod/*/closed: parts.json with material, fill and one matrix to the world for each copy; one mesh a kind, metres).
Volume, centre and second moments come from each closed mesh by the divergence theorem; mass = volume x density x fill, densities as in crew/parts_list.py.
Long pieces are cut into slices, so blade, tower and pile get a mass for each metre, and from the same cuts a bending stiffness: second moment of every load-carrying
layer times its modulus along the span (the published material table). Twisting stiffness is not computed: published.
A mesh lies a little inside the true round part, so round parts read up to a few per cent light."""
import os, sys, json, pathlib, time, fnmatch; import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [str(ROOT/'crew')]; import parts_list as PL, one_machine       # one_machine: which drawing programs the solids come from; crew/one_machine.py compares the marks
MOD = PL.MOD; TT, HUBZ, TILT, HUBRAD, OVERH = 144.386, 150., np.radians(6), 3.97, 12.0313   # tower top, hub height, shaft tilt, blade root radius, yaw axis to rotor apex (horizontal): CONTRACT.md, cad/params.py
MUD, FOOT, TOE = -30., 15., -75.
SH = np.array([np.cos(TILT), 0, -np.sin(TILT)]); APEX = np.array([-OVERH, 0, HUBZ]); G = 9.81
# modulus along the span, Pa: published material table (IEA-15-240-RWT.yaml, materials). gelcoat_white is what the drawing calls its triax skins
E = {'gelcoat_white': 28.7e9, 'glass_laminate': 28.7e9, 'carbon': 114.5e9, 'foam': 129.2e6, 'adhesive': 4.56e9}; E_UNI, E_BIAX = 44.6e9, 11.1e9; E_STEEL = 200e9
GROUND = 'scour_* sea_cable_tail* seabed* sea_bed*'     # lies on the sea bed: not carried by the pile
NOT_BLADE_STIFF = 'edge_shell* serration* te_strip tip_cap root_spoiler* vortex* closing_plate* walkway* lightning* '
def span_modulus(name, mat):
    if any(fnmatch.fnmatch(name, p) for p in NOT_BLADE_STIFF.split()): return 0.
    if '_uni' in name: return E_UNI
    if name.startswith('web_skin'): return E_BIAX
    if name == 'root_insert': return E_STEEL                             # the steel that stands where laminate was cut away
    return E.get(mat, 0.)
def solid(V, F):
    """volume, centre, second moments about the centre (integral of r r^T dV), and the sign that makes the volume positive"""
    o = (V.min(0)+V.max(0))/2; a, b, c = (V[F[:, i]]-o for i in range(3)); d = np.einsum('ij,ij->i', a, np.cross(b, c)); vol = d.sum()/6
    s = a+b+c; m1 = (d[:, None]*s).sum(0)/24; m2 = sum(np.einsum('i,ij,ik->jk', d, x, x) for x in (a, b, c, s))/120
    if abs(vol) < 1e-15: return 0., o, np.zeros((3, 3)), 1
    g = m1/vol; return abs(vol), o+g, (m2-vol*np.outer(g, g))*np.sign(vol), np.sign(vol)
OPEN = {}; UNKNOWN = {}
THIN = {'lift_panel_outer_skin': .007, 'spinner_panel_*': .040, 'spinner_nose_*': .040}      # wall of skins, as their builders draw it (crew/cover.py, crew/hub.py): used only when the mesh is open
def loose(V, F):
    """share of edges with a triangle on one side only, after points nearer than 0.01 mm are taken as one"""
    _, i = np.unique(np.round(V/1e-5).astype(np.int64), axis=0, return_inverse=True); G = i.ravel()[F]; G = G[(G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 2] != G[:, 0])]
    e = np.sort(np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]), 1); _, c = np.unique(e[:, 0]*(len(V)+1)+e[:, 1], return_counts=True); return float((c == 1).mean()) if len(c) else 1.
def whole(sub, name, V, F, v, c, q, rho=1000., number=1):
    """a mesh with a hole in it has no volume. A skin whose wall is known is weighed as its surface times that wall. Small things keep the volume found (written down in open_meshes). Anything else heavy stops the weighing"""
    a, b, d = (V[F[:, i]] for i in range(3)); n = np.cross(b-a, d-a); A = np.linalg.norm(n, axis=1); area = A.sum()/2
    if np.linalg.norm(n.sum(0)) < 2e-3*max(A.sum(), 1e-12) and loose(V, F) < .02: return v, c, q
    t = next((t for p, t in THIN.items() if fnmatch.fnmatch(name, p)), None); g = (a+b+d)/3; w = A/2/2*(t or .01); m = w.sum(); c2 = (w[:, None]*g).sum(0)/m; how = f'its surface x {t*1e3:.0f} mm, the wall its builder draws' if t else 'its surface x 5 mm, a guess; too light to matter'
    if not t and m*rho*number > 200: UNKNOWN[f'{sub}/{name}'] = round(m*rho*number)
    OPEN[f'{sub}/{name}'] = dict(kg_by_the_open_mesh=v*rho*number, kg_used=m*rho*number, how=how); return m, c2, np.einsum('i,ij,ik->jk', w, g-c2, g-c2)
def cut(V, F, z, sg):
    """area and moments of the section at height z: A, Sx, Sy, Ixx = int x^2, Iyy = int y^2, Ixy"""
    T = V[F]; up = T[:, :, 2] > z; k = up.sum(1); T, up = T[(k > 0) & (k < 3)], up[(k > 0) & (k < 3)]
    if not len(T): return np.zeros(6)
    P = np.empty((len(T), 2)); Q = np.empty((len(T), 2))
    for i in range(3):
        j = (i+1) % 3; out, inn = up[:, i] & ~up[:, j], ~up[:, i] & up[:, j]
        for m, R in ((out, P), (inn, Q)):
            a, b = T[m, i], T[m, j]; f = ((z-a[:, 2])/(b[:, 2]-a[:, 2]))[:, None]; R[m] = (a+f*(b-a))[:, :2]
    x0, y0, x1, y1 = *P.T, *Q.T; w = x0*y1-x1*y0
    r = np.array([w.sum()/2, (w*(x0+x1)).sum()/6, (w*(y0+y1)).sum()/6, (w*(x0*x0+x0*x1+x1*x1)).sum()/12, (w*(y0*y0+y0*y1+y1*y1)).sum()/12, (w*(2*x0*y0+x0*y1+x1*y0+2*x1*y1)).sum()/24])
    return r*np.sign(r[0] or 1)
class Sum:
    """mass, first and second moment about the world origin"""
    def __init__(s): s.m = 0.; s.s = np.zeros(3); s.q = np.zeros((3, 3))
    def add(s, m, c, q): s.m += m; s.s += m*c; s.q += q+m*np.outer(c, c)
    def __iadd__(s, o): s.m += o.m; s.s = s.s+o.s; s.q = s.q+o.q; return s
    @property
    def c(s): return s.s/s.m if s.m else s.s
    def inertia(s, at=None):
        at = s.c if at is None else np.asarray(at, float); q = s.q-np.outer(at, s.s)-np.outer(s.s, at)+s.m*np.outer(at, at); return np.trace(q)*np.eye(3)-q
    def axis(s, u, at): return float(u@s.inertia(at)@u)
def records():
    """every kind once, as crew/parts_list.py counts them"""
    built = [d.name for d in sorted(MOD.iterdir()) if (d/'closed/parts.json').exists()]; gone = set().union(*[PL.replaces(b) for b in built if b != 'base']); own = set()
    of = PL.MEM/'base.json'; of = {k: v['fill'] for k, v in json.loads(of.read_text())['parts'].items()} if of.exists() else {}
    for d in sorted(built, key=lambda b: b == 'base'):
        for r in json.loads((MOD/d/'closed/parts.json').read_text()):
            if d == 'base' and (r['name'] in gone or r['name'] in own): continue
            own.add(r['name']); r['fill'] = r.get('fill') or (of.get(r.get('part', r['name'])) if d == 'base' else None) or 1.; yield d, r
def group_of(sub, f):
    if f.startswith('blade_') and f[6:].isdigit(): return 'blade '+f[6:]
    if f.startswith(('blade_axis_', 'pitch_')): return 'hub'
    if f == 'rotor': return {'hub': 'hub', 'genrotor': 'generator rotor', 'bearing': 'shaft and inner bearing rings'}.get(sub, 'hub')
    if f in ('nacelle', 'stator', 'nacelle_shaft') or f.startswith('cage_'): return 'nacelle'
    if f == 'tower_top': return 'tower top, does not yaw'
    return 'world'
DZB, DZT = .5, .25
def main():
    from mass_describe import describe
    t0 = time.time(); MAT = PL.materials(); rho = lambda m: MAT.get(m, MAT['steel_painted'])[0]
    began = time.time(); stamp = {m.parent.parent.name: m.stat().st_mtime for m in MOD.glob('*/closed/parts.json')}
    old = [m.parent.parent.name for m in MOD.glob('*/closed/parts.json') if (ROOT/f'crew/{m.parent.parent.name}.py').exists() and (ROOT/f'crew/{m.parent.parent.name}.py').stat().st_mtime > m.stat().st_mtime]
    if old and not os.environ.get('ALLOW_OLD'): sys.exit('the program is newer than its solids: '+', '.join(sorted(old))+'. Build them first (./make.sh), or parts will be missing from the sum. ALLOW_OLD=1 weighs all the same')
    GR = {}; SUB = {}; PART = {}; when = {m.parent.parent.name: time.strftime('%Y-%m-%d %H:%M', time.gmtime(m.stat().st_mtime)) for m in MOD.glob('*/closed/parts.json')}; miss = []
    nb = int(round(117/DZB)); zb = (np.arange(nb)+.5)*DZB; mb = np.zeros((3, nb)); cb = np.zeros((3, nb, 2)); sec = np.zeros((nb, 6))   # E-weighted section of blade 1
    nt = int(round((TT-TOE)/DZT)); zt = TOE+(np.arange(nt)+.5)*(TT-TOE)/nt; h = zt[1]-zt[0]; mt = np.zeros(nt); st = np.zeros(nt); ground = Sum(); tall = {}
    for d, r in records():
        f = MOD/d/'closed'/f"{r['name']}.npz"
        if not f.exists(): miss.append(r['name']); continue
        z = np.load(f); V, F = z['V'].astype(float), z['F'].astype(np.int64); v, c, q, sg = solid(V, F); k = rho(r['material'])*r['fill']; v, c, q = whole(d, r['name'], V, F, v, c, q, k, len(r['matrices'])); n = r.get('part', r['name']); sub = r['group']
        for fr, M in zip(r['frame'], r['matrices']):
            M = np.array(M, float); R, t = M[:3, :3], M[:3, 3] ; g = group_of(sub, fr); cw = R@c+t; qw = k*R@q@R.T; m = k*v
            PART.setdefault((sub, n), [0., 0]); PART[sub, n][0] += m; PART[sub, n][1] += 1
            if g == 'world' and any(fnmatch.fnmatch(n, p) for p in GROUND.split()): ground.add(m, cw, qw); continue
            if g == 'world': g = 'tower and what is in it' if sub == 'tower' else 'transition piece and pile'
            GR.setdefault(g, Sum()).add(m, cw, qw); SUB.setdefault((sub, g), Sum()).add(m, cw, qw)
            if g.startswith('blade'):                                                # along the blade: position in the blade's own frame
                if g != 'blade 1': continue                                          # the other two are copies: checked below by weight
                b = 0; ax = SH_blade(b); L = np.eye(4); L[:3, :3] = ax[0]; L[:3, 3] = ax[1]; W = np.linalg.inv(L)@M
                Vl = V@W[:3, :3].T+W[:3, 3]; spread(Vl, F, m, zb, DZB, mb[b], cb[b]); e = span_modulus(n, r['material'])
                if e and (n == 'root_insert' or Vl[:, 2].max()-Vl[:, 2].min() > 3):
                    i0, i1 = np.searchsorted(zb, [Vl[:, 2].min(), Vl[:, 2].max()])
                    for i in range(i0, i1): sec[i] += e*r['fill']*cut(Vl, F, zb[i], sg)
            elif g.startswith(('tower and', 'transition')):
                Vw = V@R.T+t; spread(Vw, F, m, zt, h, mt)
                if carries(sub, n):
                    i0, i1 = np.searchsorted(zt, [Vw[:, 2].min(), Vw[:, 2].max()])
                    for i in range(i0, i1): s = cut(Vw, F, zt[i], sg); st[i] += E_STEEL*(s[3]+s[4])/2
    for b in (1, 2): f = GR[f'blade {b+1}'].m/GR['blade 1'].m; mb[b], cb[b] = mb[0]*f, cb[0]*f; assert abs(f-1) < 1e-4, 'the three blades are not alike'
    moved = [m for m, t in stamp.items() if not (MOD/m/'closed/parts.json').exists() or (MOD/m/'closed/parts.json').stat().st_mtime != t] + [f'{f.parent.parent.name} ({f.stem})' for f in MOD.glob('*/closed/*.npz') if f.stat().st_mtime > began]
    if moved: sys.exit('built anew while it was being weighed, so nothing is written: '+', '.join(sorted(moved)[:12]))
    if miss: sys.exit('no solid on file for: '+', '.join(miss[:12]))
    if UNKNOWN: sys.exit('open meshes too heavy to guess, kg by surface x 5 mm: '+json.dumps(UNKNOWN)+'. Their owners must close them, or name the wall in THIN')
    ref = json.loads((ROOT/'data/reference.json').read_text()); out = describe(ref, GR, SUB, mb, cb, sec, zb, mt, st, zt, ground); out['built'] = when; out['marks'] = one_machine.marks(MOD); out['meshes_missing'] = miss; out['open_meshes'] = OPEN; out['parts'] = {f'{a}/{b}': [round(m, 1), n] for (a, b), (m, n) in sorted(PART.items(), key=lambda q: -q[1][0])[:400]}      # the 400 heaviest kinds: run/mass.md and page/values.mjs read them
    from mass_describe import walls_agree; bad = walls_agree(out)
    if bad and not os.environ.get('ALLOW_OLD'): sys.exit('the solids do not have the walls of cad/params.py: '+'; '.join(bad)+'. Build tower and transition first')
    (HERE/'machine_drawn.json').write_text(json.dumps(out, separators=(',', ':'), default=float)+'\n')
    hub_alone(); from mass_describe import report; report(out); print(f'{time.time()-t0:.0f} s')
def hub_alone():
    """python run/mass.py hub: only the hub's group, from the solids that lie there now -> run/hub.json, and run/mass.md written again around it"""
    MAT = PL.materials(); j = MOD/'hub/closed/parts.json'; t = j.stat().st_mtime; S = {}; lost = 0.
    KIND = [('pitch bearings: rings and balls', 'pitch_ring_* pitch_ball'), ('stiffening plates of the pitch bearings', 'pitch_web*'), ('pitch drives, brakes, locks, bolts, cabinets', 'pitch_*'), ('spinner', 'spinner*'), ('casting with its ribs and lugs', 'hub_cast* hub_web*'), ('ladders, cabinets, studs, cover in the hub', '*')]
    for d, r in records():
        if r['group'] != 'hub': continue
        z = np.load(MOD/d/'closed'/f"{r['name']}.npz"); V, F = z['V'].astype(float), z['F'].astype(np.int64); v, c, q, _ = solid(V, F); k = MAT.get(r['material'], MAT['steel_painted'])[0]*r['fill']; n = len(r['matrices'])
        v, c, q = whole(d, r['name'], V, F, v, c, q, k, n); p = r.get('part', r['name']); g = next(a for a, b in KIND if any(fnmatch.fnmatch(p, x) for x in b.split())); S[g] = S.get(g, 0.)+v*k*n
    if j.stat().st_mtime != t: sys.exit('the hub was built anew while it was being weighed: nothing written')
    if UNKNOWN: sys.exit('open meshes too heavy to guess: '+json.dumps(UNKNOWN))
    (HERE/'hub.json').write_text(json.dumps(dict(what='the hub group weighed alone by python run/mass.py hub, kg', built=time.strftime('%Y-%m-%d %H:%M', time.gmtime(t)), kg=sum(S.values()), groups=S, open_meshes={k: v for k, v in OPEN.items() if k.startswith('hub/')}), indent=1, default=float)+'\n'); return S
_memo = {}
def SH_blade(b):
    """how blade b stands: its axes (z to the tip, x towards the side it bends to, y to the trailing edge) and the centre of its root"""
    if not _memo:
        for r in json.loads((MOD/'blade/closed/parts.json').read_text()):
            if r['name'] == 'shell_ss': _memo.update({int(f[6:])-1: (np.array(M)[:3, :3], np.array(M)[:3, 3]) for f, M in zip(r['frame'], r['matrices'])})
    return _memo[b]
def carries(sub, n): return n.startswith(('tower_shell', 'tower_flange', 'tower_top_flange', 'pile_can', 'monopile', 'transition_piece', 'tp_flange', 'pile_flange'))
def spread(V, F, m, zs, h, mm, cc=None):
    """mass into the bins along z, by the area of the cut; short pieces go to the bins they reach, evenly"""
    lo, hi = V[:, 2].min(), V[:, 2].max(); i0, i1 = np.clip([int((lo-zs[0]+h/2)/h), int((hi-zs[0]+h/2)/h)], 0, len(zs)-1)
    if hi-lo < 3*h or i1-i0 < 3:
        w = np.array([max(1e-9, min(hi, zs[i]+h/2)-max(lo, zs[i]-h/2)) for i in range(i0, i1+1)]); w = w/w.sum()*m; mm[i0:i1+1] += w
        if cc is not None: c = (V[F].mean(1)).mean(0); cc[i0:i1+1] += w[:, None]*c[:2]
        return
    ids = [i for i in range(i0, i1+1)]; A = np.array([cut(V, F, min(max(zs[i], lo+1e-6), hi-1e-6), 1) for i in ids]); part = np.array([min(hi, zs[i]+h/2)-max(lo, zs[i]-h/2) for i in ids]).clip(0); w = A[:, 0]*part
    if w.sum() <= 0: mm[ids] += m*part/part.sum(); return
    w *= m/w.sum(); mm[ids] += w
    if cc is not None: ok = A[:, 0] > 0; cc[np.array(ids)[ok]] += w[ok, None]*A[ok, 1:3]/A[ok, :1]
if __name__ == '__main__':
    sys.modules['mass'] = sys.modules['__main__']
    if sys.argv[1:] == ['hub']: S = hub_alone(); print(json.dumps({k: round(v) for k, v in S.items()}), round(sum(S.values()))); from mass_describe import report; report(json.loads((HERE/'machine_drawn.json').read_text()))
    else: main()
