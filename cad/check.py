"""Validity, mass against the reference, and interference.  python cad/check.py [mass] [clash]"""
import sys, warnings, itertools, json; warnings.filterwarnings('ignore')
from build123d import *
import numpy as np
import lib
from assembly import frames, world_loc
REF = {'Blades': (203763, 'three blades'), 'Hub_System': (69006, 'hub, pitch system, spinner'), 'lss': (15734, 'main shaft'), 'mb1': (48092, 'upwind main bearing (CARB)'), 'mb2': (13479, 'downwind main bearing (SRB)'),
 'nose': (10876, 'nose'), 'generator_rotor': (130349, 'generator rotor'), 'generator_stator': (238490, 'generator stator'), 'brake': (24290, 'brake'), 'bedplate': (42274, 'bedplate'), 'yaw': (28187, 'yaw system'),
 'platform': (48672, 'platforms and frames'), 'cover': (20556, 'nacelle cover'), 'transformer': (30635, 'transformer'), 'converter': (11984, 'converter'), 'hvac': (9382, 'cooling'), 'Tower': (853463, 'tower'), 'Monopile': (1309948, 'monopile to +15 m'), 'Transition piece': (100000, 'transition piece allowance')}
WHY = json.loads((__import__('pathlib').Path(__file__).parent/'data/mass_notes.json').read_text()) if (__import__('pathlib').Path(__file__).parent/'data/mass_notes.json').exists() else {}
def volume(p, s=None):
    """adaptive integration: the kernel's default reads up to 4 % low on large curved skins"""
    from OCP.GProp import GProp_GProps; from OCP.BRepGProp import BRepGProp
    g = GProp_GProps(); BRepGProp.VolumeProperties_s((s or p.full()).wrapped, g, 1e-4, False, False); return g.Mass()
def masses(ps):
    f = lib.CACHE/'volume.json'; old = json.loads(f.read_text()) if f.exists() else {}; k = lambda p: f'{p.name}.{p.key}'; V = {k(p): old.get(k(p)) or volume(p) for p in ps}; f.write_text(json.dumps(V))
    return {p.name: V[k(p)]*1e-9*lib.MATERIALS[p.material][0]*p.fill*p.qty*len(frames(p)) for p in ps}
def table(ps, M):
    G = {}; own = 0
    for p in ps: G[p.ref_mass or 'none'] = G.get(p.ref_mass or 'none', 0)+M[p.name]
    rows = [(k, d, r, G.get(k, 0)) for k, (r, d) in REF.items()]
    return rows, G.get('none', 0)
def pairs(P, N, ps):
    """every pair of placed solids whose boxes meet. Repeated parts with over 30 copies are sampled: copies 0, 1, 2 and every n/8."""
    items = []
    for p in ps:
        fr, nm = frames(p)[0]; n = p.qty; idx = range(n) if n <= 30 else sorted({0, 1, 2, *range(0, n, max(1, n//8))}); W = world_loc(N, fr); s = p.full()
        for i in idx: bb = s.moved(W*p.at[i]).bounding_box(); items.append((nm, i, n, p, W*p.at[i], (*bb.min, *bb.max)))
    out = []
    for A, B in itertools.combinations(items, 2):
        if A[0] == B[0] and A[2] > 30 and abs(A[1]-B[1]) > 1: continue
        if all(A[5][k] < B[5][k+3]-.5 and B[5][k] < A[5][k+3]-.5 for k in range(3)): out.append((A, B))
    return items, out
LAYERS = ('shell_', 'core_', 'inner_skin_', 'te_uni', 'le_uni', 'spar_cap', 'web_')
def layer(p): return p.group == 'blade' and p.name.startswith(LAYERS)
def slices(p, zs):
    """the solid cut by planes across the span: one shapely polygon set per station"""
    from shapely.geometry import Polygon; from shapely.ops import unary_union
    s = p.solid(); bb = s.bounding_box(); out = []
    for z in zs:
        if not bb.min.Z+1 < z < bb.max.Z-1: out.append(None); continue
        f = s.intersect(Plane.XY.offset(z)*Rectangle(20000, 20000)); P_ = []
        for q in ([] if f is None else f.faces()):
            pts = []
            for e in q.outer_wire().order_edges(): pts += [e.position_at(t) for t in np.linspace(0, 1, 2 if e.length < 5 else 60)[:-1]]
            g = Polygon([(v.X, v.Y) for v in pts]); P_.append(g if g.is_valid else g.buffer(0))
        out.append(unary_union(P_) if P_ else None)
    return out
def blade_layers(P, ps, n=48, log=print):
    """layer against layer inside one blade, by slicing the solids at n stations and integrating the common area: an exact boolean of two lofts takes about a minute a pair.
    Returns {pair: (cm3, thickest overlap in mm)}"""
    L = P.blade_len; e = np.linspace(0, 1, n+1)**1.15; zs = (e[1:]+e[:-1])/2*L; dz = np.diff(e)*L; ls = [p for p in ps if layer(p)]; S = {p.name: slices(p, zs) for p in ls}; out = {}
    for A, B in itertools.combinations(ls, 2):
        v = 0; d = 0
        for a, b, h in zip(S[A.name], S[B.name], dz):
            if a is None or b is None or not a.intersects(b): continue
            c = a.intersection(b); v += c.area*h/1e3
            if c.area > 1: d = max(d, 2*c.area/c.length)
        if v > 1: out[A.name, B.name] = (v, d)
    return out
def layers_job(names):
    from params import make; from assembly import all_parts
    P = make(); N, ps, _ = all_parts(P); zs = stations(P)[0]; return {p.name: [None if g is None else g.wkb for g in slices(p, zs)] for p in ps if p.name in names}
def stations(P, n=48): e = np.linspace(0, 1, n+1)**1.15; return (e[1:]+e[:-1])/2*P.blade_len, np.diff(e)*P.blade_len
def blade_layers(P, ps, log=print):
    """layer against layer inside one blade: the solids are cut at 48 stations and the common area is integrated. Returns {pair: (cm3, thickest overlap in mm)}"""
    import multiprocessing as mp, shapely
    ls = [p for p in ps if layer(p)]; f = lib.CACHE/'layers.json'; old = json.loads(f.read_text()) if f.exists() else {}
    if old.get('key') == ls[0].key: return {tuple(k.split('|')): v for k, v in old['pairs'].items()}
    S = {}; dz = stations(P)[1]; nm = [p.name for p in ls]; t = __import__('time').time()
    with mp.get_context('spawn').Pool(2) as pool:
        for r in pool.imap_unordered(layers_job, [[n] for n in nm]): S.update({k: [None if g is None else shapely.from_wkb(g) for g in v] for k, v in r.items()}); log(f'  {len(S)}/{len(nm)} layers cut, {__import__("time").time()-t:.0f} s', flush=True)
    out = {}
    for A, B in itertools.combinations(nm, 2):
        v = 0; d = 0
        for a, b, h in zip(S[A], S[B], dz):
            if a is None or b is None or not a.intersects(b): continue
            c = a.intersection(b); v += c.area*h/1e3
            for g in getattr(c, 'geoms', [c]):
                if g.area > 1: d = max(d, 2*g.area/g.length)
        if v > 1: out[A, B] = (round(v), round(d, 2))
    f.write_text(json.dumps(dict(key=ls[0].key, pairs={'|'.join(k): v for k, v in out.items()}))); return out
AREAS = {'blade': ('blade',), 'hub': ('hub',), 'drivetrain': ('shaft', 'bearings', 'generator', 'brake'), 'nacelle': ('nacelle', 'cooling', 'electrical', 'yaw'), 'support': ('tower', 'foundation')}
def area(A, B): a, b = (next(k for k, v in AREAS.items() if X[3].group in v) for X in (A, B)); return a if a == b else 'between'
def pkey(A, B): return f'{A[0]}#{A[1]}#{A[3].key}|{B[0]}#{B[1]}#{B[3].key}'
ROOT = 4000.                                                      # mm: nothing but the blade itself reaches further out than this, and near() checks that
def near(p):
    """the part as the clash check sees it: of a blade skin only the first 4 m, because a boolean with all 117 m of it runs out of time"""
    if not layer(p): return p.full()
    return p._get('root', lambda: p.full().intersect(Location((0, 0, ROOT/2-500))*Box(9000, 9000, ROOT+1000)))
def far(A, B):
    """true if B reaches past the kept end of blade skin A"""
    import itertools as it
    b = B[5]; inv = A[4].inverse(); return layer(A[3]) and not layer(B[3]) and max((inv*Location(c)).position.Z for c in it.product(*((b[k], b[k+3]) for k in range(3)))) > ROOT-10
def exact_job(conn):
    """own process, because a boolean that hangs can only be ended from outside"""
    from params import make; from assembly import all_parts
    P = make(); N, ps, _ = all_parts(P); q = {p.name: p for p in ps}; put = lambda n, i: near(q[n]).moved(world_loc(N, frames(q[n])[0][0])*q[n].at[i])
    while True:
        a, i, b, j = conn.recv()
        try:
            c = put(a, i).intersect(put(b, j)); z = [] if c is None else c.solids() if hasattr(c, 'solids') else [s for x in c for s in x.solids()]; v = sum(s.volume for s in z)/1e3; w = None
            if z: m = max(z, key=lambda s: s.volume).bounding_box(); w = [round(t) for t in (*m.min, *m.max)]
            conn.send((v, w))
        except Exception as e: conn.send((None, repr(e)[:80]))
def close(t):
    """the mesher now and then leaves a small gap in a flat face with many holes: fill each open loop with a fan"""
    import trimesh, collections
    e = t.edges; n = collections.Counter(map(tuple, np.sort(e, axis=1))); nx = {int(a): int(b) for a, b in e if n[min(a, b), max(a, b)] == 1}; new = []
    while nx:
        a, b = nx.popitem(); loop = [a]
        while b != a and b in nx: loop.append(b); b = nx.pop(b)
        if b != a: return t
        new += [(loop[0], loop[i+1], loop[i]) for i in range(1, len(loop)-1)]
    return trimesh.Trimesh(t.vertices, np.vstack([t.faces, new]), process=False) if new else t
def as_manifold(p):
    import manifold3d as m3, trimesh
    s = near(p)
    try: V, F = s.tessellate(.5, .1)
    except AttributeError: return None                           # a face the mesher skips
    t = trimesh.Trimesh([(v.X, v.Y, v.Z) for v in V], F); t.merge_vertices(digits_vertex=4); t.update_faces(t.nondegenerate_faces()); t = close(t)
    try: m = m3.Manifold(m3.Mesh64(t.vertices.astype(np.float64), t.faces.astype(np.uint64)))
    except Exception: return None                                # mesh not closed
    return m if m.status() == m3.Error.NoError and abs(m.volume()/volume(p, s)-1) < .03 else None
def clash(P, N, ps, only=None, limit=60, retry=False, log=print):
    """Pairs whose boxes meet are first screened with meshes within 0.5 mm of the solids. A pair with over 2 cm3 in common there gets the exact boolean, with a time limit; if that runs out the mesh figure stands and is marked so."""
    import time, multiprocessing as mp
    t0 = time.time(); items, prs = pairs(P, N, ps); f = lib.CACHE/'clash.json'; res = json.loads(f.read_text()) if f.exists() else {}; M = {}; ctx = mp.get_context('spawn'); w = None; last = time.time()
    if retry: res = {k: v for k, v in res.items() if v[1] not in ('time', 'failed')}; limit = 600
    todo = [(A, B) for A, B in prs if not (layer(A[3]) and layer(B[3])) and pkey(A, B) not in res and (only is None or area(A, B) in only)]
    log(f'{len(items)} placed solids, {len(prs)} pairs whose boxes meet, {len(todo)} to do in {only or "all"}; {time.time()-t0:.0f} s', flush=True)
    beyond = [(A[0], B[0]) for A, B in todo if far(A, B) or far(B, A)]; assert not beyond, f'these reach past the kept root end of the blade: {beyond[:5]}'
    def man(X):
        n = X[3].name
        if n not in M: M[n] = as_manifold(X[3]); M[n] is None and log(f'  {n}: mesh not closed, goes straight to the exact check', flush=True)
        if M[n] is None: return None
        T = X[4].wrapped.Transformation(); return M[n].transform([[T.Value(r, c) for c in range(1, 5)] for r in range(1, 4)])
    for A, B in todo:
        a, b = man(A), man(B); v = None
        if a is not None and b is not None:
            c = a ^ b; v = abs(c.volume())/1e3
            if v < 2: res[pkey(A, B)] = [round(v, 1), 'mesh', None]; continue
        if w is None: here, there = ctx.Pipe(); w = ctx.Process(target=exact_job, args=(there,), daemon=True); w.start(); wait = limit+120
        here.send((A[3].name, A[1], B[3].name, B[1]))
        if here.poll(wait): e, box_ = here.recv(); res[pkey(A, B)] = [round(e, 1), 'exact', box_] if e is not None else [v and round(v, 1), 'failed', None]
        else: w.kill(); w = None; res[pkey(A, B)] = [v and round(v, 1), 'time', None]
        wait = limit
        if res[pkey(A, B)][1] != 'exact' or (res[pkey(A, B)][0] or 0) > 20: log(' ', A[0], A[1], 'x', B[0], B[1], res[pkey(A, B)], flush=True)
        if time.time()-last > 20: f.write_text(json.dumps(res)); last = time.time()
    if w: w.kill()
    f.write_text(json.dumps(res)); log(f'done, {time.time()-t0:.0f} s'); return prs
ONE_PIECE = {('pitch_ring_moving', 'pitch_gear_tooth'), ('yaw_ring_fixed', 'yaw_gear_tooth')}      # the tooth is cut from the ring; it is drawn apart so that the page can repeat it, with its foot sunk in
def report(P, N, ps, path, tol=20.):
    """what was checked, what was not, and every overlap left"""
    items, prs = pairs(P, N, ps); f = lib.CACHE/'clash.json'; res = json.loads(f.read_text()) if f.exists() else {}; many = sorted({(A[0], A[2]) for A in items if A[2] > 30}); st = {}; bad = {}
    for A, B in prs:
        if layer(A[3]) and layer(B[3]): continue
        s = st.setdefault(area(A, B), dict(all=0, mesh=0, exact=0, time=0, failed=0, open=0)); s['all'] += 1; r = res.get(pkey(A, B))
        s[r[1] if r else 'open'] += 1
        if r and (r[0] is None or r[0] > tol) and (A[3].name, B[3].name) not in ONE_PIECE: q = bad.setdefault((area(A, B), A[0], B[0]), [0, 0, r[1], r[2]]); q[1] += 1; q[0] = max(q[0], r[0] or 0); q[3] = r[2] or q[3]
    f = lib.CACHE/'layers.json'; ls = next(p for p in ps if layer(p)); old = json.loads(f.read_text()) if f.exists() else {}; lay = old['pairs'] if old.get('key') == ls.key else None
    n = sum(s['all'] for s in st.values()); o = sum(s['open'] for s in st.values()); u = sum(s['time']+s['failed'] for s in st.values())
    L = ['# Interference', '', f'Written by `cad/check.py`. **{n-o} of {n} pairs checked, {len(bad)} kinds of overlap over {tol:.0f} cm3 left'+(f', {o} pairs not checked' if o else '')+(f', {u} pairs without an exact answer' if u else '')+'.** '+('Blade layers against each other: '+(f'{sum(v[1] > 1 for v in lay.values())} pairs overlap by more than 1 mm.' if lay is not None else '**not checked**.')),
         '', '## How', '', 'All placed solids are taken in pairs, and a pair counts when its boxes meet. It is screened with meshes within 0.5 mm of the solids. Over 2 cm3 in common sends it to the exact boolean of the solids. Overlaps thinner than about 1 mm can pass the screen.', '',
         '| neighbourhood | pairs | clear by mesh | exact | exact ran out of time or failed | not checked |', '|---|---|---|---|---|---|']+[f'| {k} | {s["all"]} | {s["mesh"]} | {s["exact"]} | {s["time"]+s["failed"]} | {s["open"]} |' for k, s in st.items()]
    L += ['', '## Overlaps left', '']+([f'* {k}: `{a}` and `{b}`: '+(f'{v:.0f} cm3' if v else 'no figure')+{'time': ' by mesh only, the exact check ran out of time', 'failed': ', the exact check failed'}.get(h, '')+f', {c} pair{"s" if c > 1 else ""}'+(f', near x {(w[0]+w[3])/2e3:.2f} y {(w[1]+w[4])/2e3:.2f} z {(w[2]+w[5])/2e3:.2f} m' if w else '') for (k, a, b), (v, c, h, w) in sorted(bad.items(), key=lambda t: -t[1][0])] or ['None over the threshold.'])
    L += ['', '## Blade layers', '', 'Cut at 48 stations along one blade, common area integrated. A sample along the span, not an exact boolean. Overlap volume, and its thickest place.', '']
    L += ['Not checked for the present blade.'] if lay is None else [f'* `{k.split("|")[0]}` and `{k.split("|")[1]}`: {v[0]} cm3, {v[1]} mm' for k, v in sorted(lay.items(), key=lambda t: -t[1][1]) if v[1] > .2] or ['None thicker than 0.2 mm.']
    L += ['', '## Not covered', '', '* One blade set of three is checked against the rest; the rotor stands at one angle, the pitch at zero and the yaw at zero. Nothing is swept through its motion.', '* Repeated parts with over 30 copies are sampled, copies 0, 1, 2 and every eighth of the row: '+', '.join(f'`{a}` ({b})' for a, b in many)+'.', '* Fits are drawn at nominal size, so a press fit does not show as an overlap.', '* Gear teeth and their rings (`pitch_ring_moving`, `yaw_ring_fixed`) are one piece in steel but two in the CAD: each tooth foot is sunk 8 mm into its ring. Not counted above.']
    path.write_text('\n'.join(L)+'\n'); return bad
if __name__ == '__main__':
    from params import make; from assembly import all_parts
    P = make(); N, ps, _ = all_parts(P); a = sys.argv[1:] or ['mass']
    if 'mass' in a:
        rows, o = table(ps, masses(ps)); [print(f'{d:32s}{r/1000:9.1f}{m/1000:9.1f}{(m/r-1)*100:+7.0f}%') for k, d, r, m in rows]; print('not in the reference', round(o/1000, 1))
    if 'layers' in a: blade_layers(P, ps)
    if 'retry' in a: clash(P, N, ps, retry=True)                    # pairs that ran out of time or failed, ten minutes each
    elif any(x in (*AREAS, 'between') for x in a): clash(P, N, ps, only=[x for x in a if x in (*AREAS, 'between')])
    report(P, N, ps, lib.HERE/'out/interference.md' if hasattr(lib, 'HERE') else __import__('pathlib').Path(__file__).parent/'out/interference.md')
