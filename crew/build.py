"""Build one builder's file into triangle meshes: crew/slot python crew/build.py NAME [closed|open|both]   (NAME 'base' = the parts of cad/ that no builder has replaced)
    closed/light/ holds the same parts with few triangles, for the browser; LIGHT=1 makes them for parts that came from the store without
    ... build.py NAME closed only=pump,valve_   builds just the parts whose names begin so, into mod/NAME/try_closed: for quick tests
Writes ~/scratch/crew/mod/NAME/{closed,open}/ with parts.json; the old version is swapped out only when the new one is complete.
A builder's file crew/NAME.py has
    parts(P, N) -> [Part, ...]         records of cad/lib.py, closed solids, millimetres, in one of the frames
    REPLACES = ['radiator', ...]       names of parts in cad/ that this file draws better
    OPEN = {'part name': rule}         how it looks when the machine is opened. Without a rule a part stays whole, and in the frames rotor and stator copies that lie in the opened quarter are left out
        'whole' | 'drop' | 'turn' (quarter 0..90 deg cut out, for turning rings) | 'stat' (0..75) | (a0, a1) any sector, degrees from up towards +y | 'cover' (port side above the floor away)
        | 'boss' (downwind half of the upper blade's boss: x > 0, z > -1400 in its blade_axis frame) | 'half' (copies that lie in there are left out, the rest whole) | [rule, rule] several cuts
        | ('box', x0, x1, y0, y1, z0, z1) cut away, in the part's own frame | 'ring' (upper pitch bearing: half of it)
    BARE = {'part name': 'planes'}     faces left bare and machined on a painted part: all flat ones, or a function(face) -> bool
    FINE = {'part name': 1.5}          largest distance of the mesh from the true shape, mm, where the usual (5 mm above 5 m, 2 above .3 m) is too coarse
    COAT = {'part name': (r, g, b)}    colour if not the material's own"""
import sys, os, json, math, time, shutil, hashlib, pathlib, importlib, traceback, warnings; warnings.filterwarnings('ignore')
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parent/'cad'), str(HERE), str(HERE.parent/'renders')]; os.environ['CAD_THREADS'] = os.environ['OMP_NUM_THREADS'] = '1'
import numpy as np
from build123d import *
import layout; from layout import P
from assembly import all_parts, nodes, frames, world_loc
import cut as C
WORK = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))); MOD = WORK/'mod'; BUILDERS = ('hub', 'blade', 'bearing', 'genrotor', 'stator', 'yaw', 'electrical', 'cooling', 'deck', 'cover', 'tower', 'transition')
AZ = 83.
def load(name):
    """crew/NAME.py, whatever cad/ has under the same name"""
    import importlib.util as u
    if f'crew_{name}' in sys.modules: return sys.modules[f'crew_{name}']
    f = HERE/f'{name}.py'
    if not f.exists(): raise ModuleNotFoundError(name)
    q = u.spec_from_file_location(f'crew_{name}', f); m = u.module_from_spec(q); sys.modules[f'crew_{name}'] = m; q.loader.exec_module(m); return m
def solids(s): return s.solids() if hasattr(s, 'solids') else [s]
import ruled
def mesh(s, planes, bare=None, fine=None):
    """triangles of a solid; planes in the part's own frame. The third array: 0 skin, 1 section, 2 face the builder calls machined"""
    V, F, c = [], [], []; n = 0
    test = (lambda f: False) if bare is None else (lambda f: f.geom_type == GeomType.PLANE) if bare == 'planes' else bare
    fs = s.faces(); w = s.wrapped; bb = s.bounding_box(); d = max(bb.size); bent = sum(f.geom_type == GeomType.TORUS for f in fs) > .2*len(fs); ang = .42 if bent else .2 if d > 300 else .3      # bends of pipes: the kernel spends thirty times too many triangles there
    C.BRepTools.Clean_s(w); C.BRepMesh_IncrementalMesh(w, fine or (2.5 if d > 5000 else 2. if d > 300 else .5), False, ang, True)
    for f in fs:
        l = C.TopLoc_Location(); t = C.BRep_Tool.Triangulation_s(f.wrapped, l)
        if t is None: continue
        T = l.Transformation(); v = np.array([(p.X(), p.Y(), p.Z()) for p in (t.Node(i).Transformed(T) for i in range(1, t.NbNodes()+1))]); q = np.array([t.Triangle(i).Get() for i in range(1, t.NbTriangles()+1)])-1
        if f.wrapped.Orientation() == C.TopAbs_Orientation.TopAbs_REVERSED: q = q[:, ::-1]
        try: q = ruled.strip(f.wrapped, t, v, q)               # long ruled faces: straight strips instead of the kernel's slivers
        except Exception as e: print('ruled:', str(e)[:80])
        V.append(v); F.append(q+n); c.append(np.full(len(q), 2 if test(f) else 0, np.uint8)); n += len(v)
    V, F, c = np.vstack(V), np.vstack(F), np.concatenate(c)
    for o, m in planes: c[(np.abs((V-np.array(o))@np.array(m)) < .05)[F].all(1)] = 1
    return V, F, c
CACHE = WORK/'cache'; SOLIDS = WORK/'solids'; BASEKEY = None
def fingerprint(x, seen=None, deep=0):
    """hash of what a shape function depends on: its code, closure, defaults, the globals it names. None if something in it cannot be read"""
    import types, functools
    seen = {} if seen is None else seen
    if deep > 60: raise ValueError
    if x is Ellipsis: return '...'
    if x is None or isinstance(x, (int, float, str, bool, bytes, complex, np.generic)): return repr(x)
    if isinstance(x, (list, tuple, set, frozenset)): return type(x).__name__+'('+','.join(fingerprint(v, seen, deep+1) for v in (sorted(x, key=repr) if isinstance(x, (set, frozenset)) else x))+')'
    if isinstance(x, dict): return '{'+','.join(fingerprint(k, seen, deep+1)+':'+fingerprint(v, seen, deep+1) for k, v in x.items())+'}'
    if isinstance(x, np.ndarray): return hashlib.sha1(x.tobytes()).hexdigest()
    if isinstance(x, Location): return repr(C.M(x).round(6).tolist())
    if isinstance(x, Vector): return repr(tuple(round(v, 6) for v in x))
    if isinstance(x, types.ModuleType): return x.__name__
    if isinstance(x, functools.partial): return fingerprint((x.func, x.args, x.keywords), seen, deep+1)
    if isinstance(x, types.SimpleNamespace): return 'P' if x is P else fingerprint(vars(x), seen, deep+1)
    if hasattr(x, '__wrapped__') and not isinstance(x, types.FunctionType): x = x.__wrapped__
    if isinstance(x, type) or isinstance(x, types.BuiltinFunctionType) or getattr(x, '__module__', '') and not str(getattr(x, '__module__', '')).startswith('crew_') and x.__module__ != 'kit' and isinstance(x, types.FunctionType): return f'{x.__module__}.{x.__qualname__}'
    if isinstance(x, types.FunctionType):
        if id(x) in seen: return f'@{seen[id(x)]}'
        seen[id(x)] = len(seen); return 'fn('+code(x.__code__, x.__globals__, seen, deep)+fingerprint([c.cell_contents for c in x.__closure__ or ()], seen, deep+1)+fingerprint(x.__defaults__, seen, deep+1)+fingerprint(x.__kwdefaults__, seen, deep+1)+')'
    raise ValueError(type(x).__name__)
def code(c, g, seen, deep):
    import types, builtins
    s = c.co_code.hex()+repr(c.co_varnames); s += ''.join(code(k, g, seen, deep+1) if isinstance(k, types.CodeType) else fingerprint(k, seen, deep+1) for k in c.co_consts)
    import kit
    return s+''.join(n+'='+(fingerprint(g[n], seen, deep+1) if n in g else fingerprint(getattr(kit, n), seen, deep+1) if hasattr(kit, n) else '?') for n in c.co_names if n in g or not hasattr(builtins, n))
def key(p, rule, bare, L):
    global BASEKEY
    if BASEKEY is None: BASEKEY = hashlib.sha1(b''.join(f.read_bytes() for f in (HERE.parent/'cad/lib.py', HERE.parent/'cad/params.py') if f.exists())+repr(sorted(P.overrides.items())).encode()).hexdigest()
    try: return hashlib.sha1((BASEKEY+p.name+fingerprint(p.shape)+fingerprint(p.holes)+fingerprint(rule)+fingerprint(bare)+(repr(C.M(L).round(3).tolist()) if rule is not None else '')).encode()).hexdigest()
    except Exception: return None
def keep_solid(p, s, name):
    """the solid itself, one version of each part, for crew/export.py: it need not draw it again"""
    from OCP.BinTools import BinTools, BinTools_FormatVersion as FV; from OCP.Message import Message_ProgressRange
    try:
        k = key(p, None, None, None) if name != 'base' else None; f = SOLIDS/name/f'{p.name}.{k}.bin'
        if k is None or f.exists(): return
        f.parent.mkdir(parents=True, exist_ok=True); old = [q for q in f.parent.glob(f'{p.name}.*.bin')]; t = f.with_suffix(f'.{os.getpid()}'); BinTools.Write_s(s.wrapped, str(t), False, False, FV.BinTools_FormatVersion_CURRENT, Message_ProgressRange()); os.replace(t, f); [q.unlink(missing_ok=True) for q in old]
    except Exception as e: print('solid not kept:', p.name, repr(e)[:120], flush=True)
# taken now, when the source is read, and not when the solids are written: an edit in between must not get the credit. `common`: what every module is drawn with (crew/one_machine.py, which also compares)
import one_machine; PRINT = one_machine.here(); _c = PRINT['base']['common']
def slack(s):
    """largest tolerance in a solid, mm. Sound parts have under .03; a cut can spoil a solid kept for several parts, which then stays closed but is a scrap (24 December: the bedplate, 6 m)"""
    from OCP.TopAbs import TopAbs_ShapeEnum; from OCP.ShapeAnalysis import ShapeAnalysis_ShapeTolerance
    return ShapeAnalysis_ShapeTolerance().Tolerance(s.wrapped, 1, TopAbs_ShapeEnum.TopAbs_SHAPE)
def light(s):
    """few triangles for the browser: the same solid, coarser facets"""
    w = s.wrapped; d = max(s.bounding_box().size); C.BRepTools.Clean_s(w); C.BRepMesh_IncrementalMesh(w, 15. if d > 20000 else 3. if d > 3000 else 4. if d > 600 else 2. if d > 100 else .8, False, .75 if d < 300 else .5, True)
    V, F, n = [], [], 0
    for f in s.faces():
        l = C.TopLoc_Location(); t = C.BRep_Tool.Triangulation_s(f.wrapped, l)
        if t is None: continue
        T = l.Transformation(); v = np.array([(p.X(), p.Y(), p.Z()) for p in (t.Node(i).Transformed(T) for i in range(1, t.NbNodes()+1))]); q = np.array([t.Triangle(i).Get() for i in range(1, t.NbTriangles()+1)])-1
        if f.wrapped.Orientation() == C.TopAbs_Orientation.TopAbs_REVERSED: q = q[:, ::-1]
        V.append(v); F.append(q+n); n += len(v)
    return np.vstack(V), np.vstack(F)
def run(name, how, only=()):
    N = nodes(P); N0 = dict(N); replaced = set(); coat = {}; rules = {}; bare = {}; fine = {}
    if name == 'base':
        N, ps, _ = all_parts(P)
        for b in BUILDERS:
            try: replaced |= set(getattr(load(b), 'REPLACES', ()))
            except ModuleNotFoundError: pass
            except Exception as e: print('base: cannot read', b, e)
        ps = [p for p in ps if p.name not in replaced]; rules = {**{k: 'drop' for k in ('nacelle_cover_upper',)}, **{k: v for k, v in C.CUT.items() if k != 'nacelle_cover_upper'}, 'stator_frame': 'stat', 'spinner': 'turn', 'hub_casting': 'aft', 'pitch_ring_fixed': 'ring', 'pitch_web_plate': 'whole', 'transformer_tank': 'tank'}
        group = lambda p: owner(p.name, p.node)
    else:
        all_parts(P)                                         # some modules leave marks on P that others use
        m = load(name); ps = m.parts(P, N); rules = getattr(m, 'OPEN', {}); coat = getattr(m, 'COAT', {}); bare = getattr(m, 'BARE', {}); fine = getattr(m, 'FINE', {}); group = lambda p: name
        names = [p.name for p in ps]; d = {n for n in names if names.count(n) > 1}; assert not d, f'names used twice: {d}'
    import lib; un = {p.material: p.name for p in ps if p.material not in lib.MATERIALS}; assert not un, f'material not in the table (cad/lib.py, crew/layout.py), first part with it: {un}'
    if only: ps = [p for p in ps if p.name.startswith(only)]
    if how == 'open': N['rotor'].loc = N['rotor'].loc*Location((0, 0, 0), (AZ, 0, 0))
    out = MOD/name/(('try_' if only else '')+how+'.new'); shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True); S = world_loc(N, 'nacelle_shaft'); Na = world_loc(N, 'nacelle'); res = []; tri = pieces = 0; bad = []
    ang = lambda l: math.degrees(math.atan2(*(lambda q: (q.Y, q.Z))((S.inverse()*l*Location((0, 0, 1000))).position)))
    up = min((1, 2, 3), key=lambda b: abs(ang(world_loc(N, f'blade_axis_{b}'))-37))
    # the two threads a job may use work better as two processes: the kernel hardly gains from threads
    order = {p.name: i for i, p in enumerate(ps)}; part2 = out/'second.json'; child = 0
    if len(ps) > 12: sys.stdout.flush(); child = os.fork(); ps_ = ps[1::2] if child == 0 else ps[0::2]
    else: child = -1; ps_ = ps
    for p in ps_:
        if name == 'base' and how == 'open' and p.name.startswith(C.HIDDEN) and not p.name.startswith(('spar_cap', 'web_')): continue
        t0 = time.time()
        try:
            s = None; fr = frames(p); W = [(k, world_loc(N, k)*l) for k, _ in fr for l in p.at]; n = len(W); ns = None
            h = rules.get(p.name, None) if how == 'open' else None; jobs = [(p.name, W, None)]
            if h == 'drop': continue
            half = h == 'half'
            if h in ('whole', 'half'): h = None; keep = True
            else: keep = False
            if h is not None:
                i = [k for k, _ in W].index(f'blade_axis_{up}') if W[0][0].startswith('blade_axis') else 0
                same = W[0][0].startswith(('blade', 'pitch')) or len(W) > 1; jobs = [(p.name+'_open', W[i:i+1], h)]+([(p.name, W[:i]+W[i+1:], None)] if same and len(W) > 1 else [])
            for nm, W_, h in jobs:
                lt = None; kk = key(p, h, bare.get(p.name) if p.name not in fine else (bare.get(p.name), fine[p.name]), W_[0][1].inverse()*S if h is not None else None) if name != 'base' or True else None; cf = CACHE/name/f'{p.name}.{kk}.npz' if kk else None; hit = None
                if cf is not None and cf.exists():
                    try:
                        hit = np.load(cf); V, F, c, ns = hit['V'], hit['F'], hit['c'], int(hit['ns']); lt = (hit['LV'], hit['LF']) if 'LV' in hit else None
                        if lt is None and h is None and os.environ.get('LIGHT'): hit = None
                    except Exception: hit = None
                if hit is None:
                    if s is None:
                        s = p.full()
                        if (tol := slack(s)) > .2: raise ValueError(f'spoiled solid: tolerance {tol:.1f} mm. Did a cut change a solid that other parts share? Copy it before cutting')
                        if not solids(s) or not all(q_.volume > 0 for q_ in solids(s)): bad.append((p.name, 'not a closed solid'))
                        else: keep_solid(p, s, name)
                    ns = len(solids(s))
                q, pl = s, []
                if h is not None and hit is None:
                    PL = []
                    for h_ in (h if isinstance(h, list) else [h]):
                        if h_ == 'boss': (c, pl), at = C.box(0, 9000, -9000, 9000, -1400, 9000), world_loc(N, f'blade_axis_{up}')
                        elif h_ == 'cover': (c, pl), at = C.box(-9000, 9000, 0, 9000, 1480, 14000), Na
                        elif h_ == 'tank': (c, pl), at = C.box(*C.TANK), W_[0][1]
                        elif h_ == 'aft': (c, pl), at = C.wedge(0., 90., 2990.), S; pl = pl+[((2990., 0, 0), (1, 0, 0))]
                        elif h_ == 'ring': (c, pl), at = C.box(0, 9000, -9000, 9000, -9000, 9000), W_[0][1]
                        elif h_[0] == 'box': (c, pl), at = C.box(*h_[1:]), W_[0][1]
                        elif isinstance(h_, str) and h_ not in ('turn', 'stat'): raise ValueError(f'unknown cutting rule {h_[:60]!r}: is a description standing where the rule belongs?')
                        else: (c, pl), at = C.wedge(*({'turn': (0., 90.), 'stat': (0., 75.)}.get(h_, h_) if isinstance(h_, str) else h_)), S
                        L = W_[0][1].inverse()*at; A = C.M(L); q = q-c.moved(L); q = q if hasattr(q, 'wrapped') else Compound(list(q)); pl = [(A[:3, :3]@np.array(o)+A[:3, 3], A[:3, :3]@np.array(m_)) for o, m_ in pl]; PL += pl
                    pl = PL
                    if not hasattr(q, 'wrapped'): q = Compound(list(q))
                    if not solids(q): continue
                if hit is None:
                    V, F, c = mesh(q, pl, bare.get(p.name), fine.get(p.name))
                    lt = light(q) if h is None else None
                    if cf is not None: cf.parent.mkdir(parents=True, exist_ok=True); [o.unlink(missing_ok=True) for o in cf.parent.glob(p.name+'.*.npz') if time.time()-o.stat().st_mtime > 1500]; tmp = cf.with_name(f'{os.getpid()}.tmp.npz'); np.savez(tmp, V=V, F=F, c=c, ns=ns, **({} if lt is None else dict(LV=lt[0], LF=lt[1]))); os.replace(tmp, cf)
                if len(F) == 0: continue
                if how == 'open' and h is None and not keep and p.node in ('rotor', 'stator') and len(W_) > 1:
                    a = (0., 90.) if p.node == 'rotor' else (0., 75.); W_ = [(k, l) for k, l in W_ if not C.inside(V@C.M(S.inverse()*l)[:3, :3].T+C.M(S.inverse()*l)[:3, 3], *a)]
                if how == 'open' and p.name == 'pitch_hub_bolt': A = world_loc(N, f'blade_axis_{up}').inverse(); W_ = [(k, l) for k, l in W_ if k != f'blade_axis_{up}' or (A*l).position.X < 40]
                if half and how == 'open':
                    A = world_loc(N, f'blade_axis_{up}').inverse(); m0 = Vector(*((V.min(0)+V.max(0))/2).tolist()); near = lambda l: (lambda v: v.X > 40 and v.Z > -1400 and math.hypot(v.X, v.Y) < 3700)((A*l*Location(m0)).position); W_ = [(k, l) for k, l in W_ if not near(l)]
                if not W_: continue
                if lt is not None and how == 'closed': (out/'light').mkdir(exist_ok=True); np.savez_compressed(out/'light'/f'{nm}.npz', V=(lt[0]/1000).astype(np.float32), F=lt[1].astype(np.int32))
                np.savez_compressed(out/f'{nm}.npz', V=(V/1000).astype(np.float32), F=F.astype(np.int32), cut=c); mm = [C.M(l) for _, l in W_]
                for m_ in mm: m_[:3, 3] /= 1000
                res.append(dict(name=nm, part=p.name, material=p.material, frame=[k for k, _ in W_], matrices=[x.round(9).tolist() for x in mm], group=group(p), colour=coat.get(p.name), solids=ns, what=p.what, fill=p.fill, kind=p.kind)); tri += len(F)
            pieces += n*(ns or 0)
        except Exception as e: bad.append((p.name, repr(e)[:160])); print('FAILED', p.name, repr(e)[:300], flush=True); continue
        if time.time()-t0 > 5: print(f'slow: {p.name} {time.time()-t0:.0f} s', flush=True)
    if child == 0: part2.write_text(json.dumps([res, tri, pieces, bad])); sys.stdout.flush(); os._exit(0)
    if child > 0:
        _, st = os.waitpid(child, 0); assert st == 0 and part2.exists(), f'second process ended with {st}'
        r2, t2, n2, b2 = json.loads(part2.read_text()); part2.unlink(); res += r2; tri += t2; pieces += n2; bad += b2
    res.sort(key=lambda r: order[r['part']]); (out/'parts.json').write_text(json.dumps(res)); (out/'sum.json').write_text(json.dumps(dict(name=name, kinds=len(ps), pieces=pieces, triangles=tri, bad=bad, **PRINT.get(name, dict(common=_c)))))
    w_ = ('try_' if only else '')+how; fin = MOD/name/w_; old = MOD/name/(w_+'.old'); shutil.rmtree(old, ignore_errors=True)
    if fin.exists(): fin.rename(old)
    out.rename(fin); print(f'{name} {how}: {len(ps)} kinds, {pieces} pieces, {tri/1e3:.0f} thousand triangles, {len(bad)} bad {bad[:6]}')
    return len(bad)
OWNER = [('hub', ('hub_', 'spinner', 'pitch_')), ('blade', ('root_', 'shell_', 'core_', 'te_', 'le_', 'inner_skin', 'spar_', 'web_')), ('bearing', ('main_shaft', 'front_sleeve', 'shaft_', 'end_cover', 'nose', 'inner_', 'outer_spacer', 'carb_', 'srb_', 'slip_ring', 'hub_cable')),
         ('genrotor', ('gen_rotor', 'magnet_', 'brake_disc', 'disc_stud')), ('stator', ('stator_', 'coil_', 'slot_', 'gen_seal', 'brake_', 'rotor_lock', 'generator_terminal')), ('yaw', ('yaw_ring', 'yaw_', 'bedplate', 'rear_frame')), ('electrical', ('transformer', 'converter', 'busbar', 'generator_cable', 'cable_tray', 'warning')),
         ('cooling', ('radiator', 'cool', 'exchanger', 'skid')), ('deck', ('floor', 'service_crane', 'crane', 'handrail', 'roof_ladder', 'work_lamp')), ('cover', ('nacelle_cover', 'met_mast', 'wind_', 'aviation')), ('tower', ('tower_', 'power_cable')), ('transition', ('transition', 'monopile', 'tp_', 'external', 'platform', 'boat_landing'))]
def owner(n, node):
    if n == 'hub_cable': return 'bearing'
    if n == 'yaw_deck': return 'tower'
    if n in ('tower_door',): return 'tower'
    return next((g for g, pre in OWNER if n.startswith(pre)), node)
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if '=' not in x]; only = tuple(','.join(x[5:] for x in sys.argv[1:] if x.startswith('only=')).split(',')) if any(x.startswith('only=') for x in sys.argv) else ()
    n = a[0]; h = a[1] if len(a) > 1 else 'both'
    late = os.environ.get('CREW_CLOSED_ONLY') or os.path.exists(os.path.expanduser('~/scratch/crew/closed_only'))      # near the end of a shift: page, parts list and STEP need the closed machine only
    sys.exit(1 if sum([run(n, k, only) for k in (('closed',) if h == 'both' and late else ('closed', 'open') if h == 'both' else (h,))]) else 0)      # a part that could not be drawn is a failure, not a remark
