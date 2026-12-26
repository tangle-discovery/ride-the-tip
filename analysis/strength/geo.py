"""Dimensions read from the parts as they are built now: meshes and places in CREW_DIR/mod/*/closed. Metres, kilograms, world frame unless said otherwise.
A name is module.part, for example yaw.bedplate; globs are allowed. Nothing here is typed from memory."""
import json, os, re, fnmatch, functools, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; CREW = Path(os.environ.get('CREW_DIR', Path.home() / 'scratch/crew')); MOD = CREW / 'mod'
sys.path[:0] = [str(ROOT / 'crew'), str(ROOT / 'cad')]
TOP = 144.386                                             # tower top flange above the sea, m (cad/params.py: hub height less tt_hub); checked in tower_top()

@functools.lru_cache(None)
def materials():
    import parts_list; return parts_list.materials()
@functools.lru_cache(None)
def table():
    """every part of the machine: name -> record. Parts of cad/ that a builder draws again are left out, as in the parts list"""
    import parts_list as pl
    built = [d.name for d in sorted(MOD.iterdir()) if (d / 'closed/parts.json').exists()]
    gone = set().union(*[pl.replaces(b) for b in built if b != 'base']); T = {}; drawn = {r['name'] for b in built if b != 'base' for r in json.loads((MOD / b / 'closed/parts.json').read_text())}
    for m in sorted(built, key=lambda b: b == 'base'):
        for r in json.loads((MOD / m / 'closed/parts.json').read_text()):
            if m == 'base' and r['name'] in gone and r['name'] in drawn: continue      # a part a builder has promised to draw again counts as it was until he has
            r['module'] = r['group'] if m == 'base' else m; r['dir'] = MOD / m / 'closed'; k = f"{r['module']}.{r['name']}"
            if k in T: continue
            T[k] = r
    return T
def names(*globs):
    """names of parts that match any glob, in the order of the table; '-x' takes away"""
    T = table(); o = [n for n in T if any(fnmatch.fnmatchcase(n, g) for g in globs if g[0] != '-')]
    return [n for n in o if not any(fnmatch.fnmatchcase(n, g[1:]) for g in globs if g[0] == '-')]
def need(*globs):
    o = names(*globs)
    if not o: raise LookupError('no part matches ' + ' '.join(globs))
    return o
@functools.lru_cache(400)
def mesh(name):
    r = table()[name]; d = np.load(r['dir'] / (r['name'] + '.npz')); return d['V'].astype(float), d['F']
def places(*globs): return np.concatenate([np.array(table()[n]['matrices'], float).reshape(-1, 4, 4) for n in need(*globs)])
def count(*globs): return sum(table()[n].get('solids', 1) * len(table()[n]['matrices']) for n in need(*globs))
def copies(*globs): return sum(len(table()[n]['matrices']) for n in need(*globs))
def own(name):
    """size of the box in the part's own axes, m"""
    V = mesh(name)[0]; return V.max(0) - V.min(0)
def world(name, i=0):
    V, F = mesh(name); m = np.array(table()[name]['matrices'][i], float); return V @ m[:3, :3].T + m[:3, 3], F
def sig(*globs):
    """a short mark that changes when one of the parts is built anew with another shape or stands elsewhere"""
    import hashlib; h = hashlib.sha1()
    for n in need(*globs): r = table()[n]; h.update(f"{n}{_file(n)}{r['matrices']}{r['material']}".encode())
    return h.hexdigest()[:12]
@functools.lru_cache(None)
def _file(name): r = table()[name]; q = (r['dir'] / (r['name'] + '.npz')).stat(); return f'{q.st_size}.{q.st_mtime_ns}'
_KEEP = CREW / 'strength_cache/mass.json'; _M = None
def mass_cg(name):
    """mass of one copy and its centre in its own axes, kg, m. Kept in a file until the part is built anew"""
    global _M
    if _M is None:
        import atexit; _M = json.loads(_KEEP.read_text()) if _KEEP.exists() else {}; _M['new'] = 0
        def save():
            if _M.get('new'): _KEEP.parent.mkdir(parents=True, exist_ok=True); t = _KEEP.with_suffix(f'.{os.getpid()}'); t.write_text(json.dumps(_M)); os.replace(t, _KEEP)
        atexit.register(save)
    r = table()[name]; k = _file(name) + r['material']; q = _M.get(name)
    if not q or q[0] != k: m, g = _mass_cg(name); q = _M[name] = [k, float(m), [float(x) for x in g]]; _M['new'] = 1
    return q[1], np.array(q[2])
def _mass_cg(name):
    """mass of one copy and its centre in its own axes, kg, m"""
    r = table()[name]; V, F = mesh(name); c = (V.min(0) + V.max(0)) / 2; a, b, d = (V[F[:, i]] - c for i in range(3)); v = np.einsum('ij,ij->i', a, np.cross(b, d)) / 6; vol = v.sum()
    rho = materials()[r['material']][0] if r['material'] in materials() else 7850; g = c + (v[:, None] * (a + b + d) / 4).sum(0) / vol if abs(vol) > 1e-12 else c
    return abs(vol) * rho * (r.get('fill') or 1.), g
def mass(*globs):
    """total mass and centre in the world"""
    M, S = 0., np.zeros(3)
    for n in need(*globs):
        m, g = mass_cg(n)
        for q in np.array(table()[n]['matrices'], float).reshape(-1, 4, 4): M += m; S += m * (q[:3, :3] @ g + q[:3, 3])
    return M, S / M
def box(*globs):
    """box in the world of all copies"""
    B = [_box(n) for n in need(*globs)]; return np.min([q[0] for q in B], 0), np.max([q[1] for q in B], 0)
def _box(n):
    import hashlib; mass_cg(n); r = table()[n]; k = _file(n) + hashlib.sha1(json.dumps(r['matrices']).encode()).hexdigest()[:10]; q = _M.get('box ' + n)
    if not q or q[0] != k:
        lo, hi = np.full(3, 9e9), np.full(3, -9e9); V = mesh(n)[0]
        for m in np.array(r['matrices'], float).reshape(-1, 4, 4): W = V @ m[:3, :3].T + m[:3, 3]; lo = np.minimum(lo, W.min(0)); hi = np.maximum(hi, W.max(0))
        q = _M['box ' + n] = [k, lo.tolist(), hi.tolist()]; _M['new'] = 1
    return np.array(q[1]), np.array(q[2])
@functools.lru_cache(None)
def frame(name):
    """frame of the machine -> 4x4 to the world. nacelle and tower_top stand at the tower top; rotor, stator and nacelle_shaft share the tilted shaft axis"""
    f = json.loads((CREW / 'now/closed/frames.json').read_text()); return np.array(f[name], float)
class Section:
    """a plane cut through closed meshes: area, centre, second moments about the centre along two axes in the plane. By the line integral round the outline: no outline has to be sewn"""
    def __init__(s, parts, point, normal, up=None, E=None, keep=None):
        n = np.asarray(normal, float); n /= np.linalg.norm(n); p = np.asarray(point, float); up = np.asarray(up if up is not None else ([0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0]), float); v = up - n * (up @ n); v /= np.linalg.norm(v); u = np.cross(v, n); s.u, s.v, s.n, s.p = u, v, n, p; P0, P1, W = [], [], []
        for V, F, w in parts:
            h = (V - p) @ n; q = (V - p) @ np.c_[u, v]; h = np.where(np.abs(h) < 1e-9, 1e-9, h); t = h[F]; k = (t > 0).sum(1); T = F[(k == 1) | (k == 2)]
            if not len(T): continue
            h3 = h[T]; pos = h3 > 0; lone = np.where(pos.sum(1) == 1, pos.argmax(1), (~pos).argmax(1)); i = np.arange(len(T)); A, B, C = T[i, lone], T[i, (lone + 1) % 3], T[i, (lone + 2) % 3]
            cut = lambda a, b: q[a] + (q[b] - q[a]) * (h[a] / (h[a] - h[b]))[:, None]
            x, y = cut(A, B), cut(A, C); flip = h[A] > 0; a = np.where(flip[:, None], y, x); b = np.where(flip[:, None], x, y); P0.append(a); P1.append(b); W.append(np.full(len(a), w))
        if not P0: raise LookupError('the plane cuts nothing')
        a, b, w = np.concatenate(P0), np.concatenate(P1), np.concatenate(W)
        if keep is not None: k = keep((a + b) / 2); a, b, w = a[k], b[k], w[k]
        s.a, s.b, s.w = a, b, w; c = a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]; A = (w * c).sum() / 2; sg = np.sign(A); s.A = abs(A)
        s.c = np.array([(w * c * (a[:, i] + b[:, i])).sum() / 6 for i in (0, 1)]) / A; a, b = a - s.c, b - s.c; c = a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]
        s.Iuu = sg * (w * c * (a[:, 1]**2 + a[:, 1] * b[:, 1] + b[:, 1]**2)).sum() / 12          # bending that loads the top and bottom (along v)
        s.Ivv = sg * (w * c * (a[:, 0]**2 + a[:, 0] * b[:, 0] + b[:, 0]**2)).sum() / 12          # bending that loads the sides (along u)
        q = np.r_[a, b]; s.lo, s.hi = q.min(0), q.max(0); s.Wv = s.Iuu / max(s.hi[1], -s.lo[1]); s.Wu = s.Ivv / max(s.hi[0], -s.lo[0]); s.J = s.Iuu + s.Ivv; s.rmax = np.linalg.norm(q, axis=1).max()
        s.length = np.linalg.norm(a - b, axis=1).sum()                                          # outline; 2 A over it is the mean wall of a thin tube
    def __repr__(s): return f'A {s.A*1e6:.0f} mm2, W {s.Wv*1e9:.4g} / {s.Wu*1e9:.4g} mm3, height {1e3*(s.hi[1]-s.lo[1]):.0f}, width {1e3*(s.hi[0]-s.lo[0]):.0f}'
def cut(globs, point, normal, up=None, i=None, **k):
    """section of parts in the world. i: only that copy"""
    globs = [globs] if isinstance(globs, str) else globs; L = []
    for n in need(*globs):
        for j in (range(len(table()[n]['matrices'])) if i is None else [i]): L.append((*world(n, j), 1.))
    return Section(L, point, normal, up, **k)
def cut_own(name, axis, at=.5, up=None, solid=None):
    """section of one part square to its own axis x, y or z, at a share of its length"""
    V, F = mesh(name)
    if solid is not None: V, F = split(name)[solid]
    a = 'xyz'.index(axis); lo, hi = V.min(0), V.max(0); p = (lo + hi) / 2; p[a] = lo[a] + at * (hi[a] - lo[a]) + 1.23e-5; n = np.zeros(3); n[a] = 1; return Section([(V, F, 1.)], p, n, up)
@functools.lru_cache(200)
def split(name):
    """the separate solids of a mesh, by what hangs together: [(V, F)]"""
    V, F = mesh(name); from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    _, inv = np.unique(np.round(V, 6), axis=0, return_inverse=True); inv = inv.ravel(); G = inv[F]; k = inv.max() + 1; e = np.r_[G[:, :2], G[:, 1:]]; n, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(k, k)), directed=False); o = []
    for c in range(n): f = F[lab[G[:, 0]] == c]; u, j = np.unique(f, return_inverse=True); o.append((V[u], j.reshape(f.shape)))
    return o
def centres(*globs):
    """centre of the box of every single piece in the world: works for copies and for several solids in one mesh"""
    o = []
    for n in need(*globs):
        S = split(n) if table()[n].get('solids', 1) > 1 else [mesh(n)]
        for q in np.array(table()[n]['matrices'], float).reshape(-1, 4, 4):
            for V, _ in S: c = (V.min(0) + V.max(0)) / 2; o.append(q[:3, :3] @ c + q[:3, 3])
    return np.array(o)
def into(fr, X): m = np.linalg.inv(frame(fr)); return np.asarray(X) @ m[:3, :3].T + m[:3, 3]
def size_of(name):
    """thread of a bolt, mm: the number behind M in what its builder wrote, checked against the mesh (shank or head)"""
    w = table()[name].get('what', '') + ' ' + name; m = re.search(r'\bM(\d+)', w)
    if not m: raise LookupError(f'{name}: no thread size in its words')
    return int(m[1])
def crate(name): return {k: v for k, v in table()[name].items() if k not in ('matrices', 'dir')}
