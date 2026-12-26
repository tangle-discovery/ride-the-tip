"""The assembly film: from the sea bed to the last blade, in the order of crew/order.json. Which piece comes when, and from where, is read there: the ways are planned by a program; which of them passed the check on the solids says crew/order.json. Nothing here has been built.
    blender -b -P renders/assembly.py -- FOLDER W H SAMPLES PART OF [first:last:step]      draws its share of the frames (renders/film.sh assembly)
    python renders/assembly.py                                                           prints the times and what the order does not say yet
A step lasts longer the more pieces it has. On land a bench is shown alone in a dark hall, every piece where it sits in the finished machine; at sea the finished bodies come together over the water. Twins (blades 2 and 3 on land) are left out and said so.
A piece whose way was not found ("blocked") or is not judged ("soft": paint, weld metal, sealant) does not travel: it appears where it belongs. What is under water or in the ground is seen as if both were clear."""
import collections, json, math, os, pathlib, re, subprocess, sys, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; FPS = 60; TWINS = ('blade2', 'blade3'); LONG = 110.; HEAD = .9      # seconds a bench is looked at before the first piece comes
def order(): return json.loads((HERE.parent/'crew/order.json').read_text())
def numbers(t):
    out = []
    for q in t.split(','): a, *b = map(int, q.split('-')); b = b[0] if b else a; out += range(a, b+1) if b >= a else range(a, b-1, -1)
    return out
def body(O, b):
    """{kind: numbers of its bodies, or None for all} of a finished bench: the pieces of its steps and of every bench joined to it, from the table `great` of the order"""
    if b in _B: return _B[b]
    g = O['great']; K = {}
    def add(k, q): K[k] = None if q is None or k in K and K[k] is None else K.get(k, set()) | set(q)
    for s in O['steps']:
        if s['bench'] == b: [add(k, None if q == '*' else numbers(q)) for k, q in g['pieces'].get(s['id'], {}).items()]; [add(k, q) for j in joined(O, s) for k, q in body(O, j['bench']).items()]
    _B[b] = K; return K
_B = {}
def joined(O, s):
    """what is joined in a step: [{bench, way}]. No way: none has been worked out yet"""
    if s['joins']: return s['joins']
    w = {q['id']: q['way'] for q in O['great']['steps']}; return [dict(bench=b, way=w.get(s['id'])) for b in O['great']['joins'].get(s['id'], ())]
def runs(O, s):
    """the pieces of a step in their order; those the planner has no way for come last and only appear: [[kind, numbers or None for all, way, extra]]"""
    R = [[r[0], numbers(r[1]) if r[0][0] != '@' else r[1], r[2], r[3]] for r in s['runs']]; have = collections.defaultdict(set); [have[r[0]].update(r[1]) for r in R if r[0][0] != '@']; n = O['great']['count']
    for k, q in O['great']['pieces'].get(s['id'], {}).items():
        if q == '*' and k not in have: R.append([k, None, [], {'blocked': 1}])
        elif q != '*' and (m := [i for i in numbers(q) if i not in have[k]]): R.append([k, m, [], {'blocked': 1}])
    return R
def content(O, b): return set(body(O, b))
def checked():
    """have the ways of the great bodies passed the check on the solids? Only crew/order_great.json may say so"""
    f = HERE.parent/'crew/order_great.json'; q = json.loads(f.read_text()) if f.exists() else {}
    return q.get('whole') is True and all(k in q and not q[k] for k in ('shares', 'blocked', 'missing', 'twice', 'stale'))
def remark(O, s):
    way = any(j.get('way') for j in joined(O, s))
    return '   (the way in is not worked out yet)' if not s['runs'] and not way else '   (way planned, not checked yet)' if way and any(q['id'] == s['id'] for q in O['great']['steps']) and not checked() else ''
def missing(O):
    """benches that are joined to something but have no pieces in the order: the film would leave them out"""
    return sorted({j['bench'] for s in O['steps'] for j in joined(O, s) if not content(O, j['bench'])})
def plan(O):
    """[(bench, step, begins, ends)] and the length in seconds"""
    P = []; t = 0.; last = None; seen = set()
    for s in O['steps']:
        R = runs(O, s); J = joined(O, s)
        if s['bench'] in TWINS or not (R or any(content(O, j['bench']) for j in J)): continue      # a join of a bench that has no pieces yet would be words over an empty sea
        if s['bench'] != last: last = s['bench']; t += HEAD if last in seen or last == 'sea' else .1; seen.add(last)      # an empty hall is not worth a look
        n = sum(len(r[1]) if r[1] else O['great']['count'].get(r[0], 1) for r in R if r[0][0] != '@'); d = (.55+.28*math.log10(1+n) if s['bench'] != 'sea' else 2.4+.4*math.log10(1+n))+(1.6 if J else 0.); P.append((s['bench'], s, t, t+d)); t += d
    k = min(1., (LONG-2.5)/t); return [(b, s, x*k, y*k) for b, s, x, y in P], t*k+2.5      # a longer order is told faster
if __name__ == '__main__' and '--' not in sys.argv:
    O = order(); P, T = plan(O); none = [s['id'] for _, s, *_ in P if not s['runs'] and runs(O, s)]; print('%d steps, %.0f s; pieces that only appear, no way worked out: %d steps (%s)' % (len(P), T, len(none), ' '.join(none))); [print('%6.1f %5.1f  %-9s %s' % (a, b-a, s['id'], s['title'])) for _, s, a, b in P]
    lost = missing(O)
    if lost: print('NOT WHOLE: joined, but without pieces in crew/order.json:', ' '.join(lost), file=sys.stderr)
    if lost and len(sys.argv) > 1 and not os.environ.get('PARTIAL'): sys.exit('the film would lack them. PARTIAL=1 draws it all the same, for trials only')
    if len(sys.argv) > 1: print(len(range(*([int(x) for x in sys.argv[2].split(':')] if len(sys.argv) > 2 else [0, round(T*FPS), 1]))))
    sys.exit()
import bpy; sys.path.insert(0, str(HERE)); import pic, look, common, near, rig; from look import Matrix, Vector
def solids(me, n):
    """number of the closed body each face belongs to, in the order in which they stand in the mesh; None when the count is not the one of the parts list"""
    if n < 2: return None
    V = np.empty(3*len(me.vertices), np.float32); me.vertices.foreach_get('co', V); _, w = np.unique(V.reshape(-1, 3).round(6), axis=0, return_inverse=True); w = w.ravel(); me.calc_loop_triangles(); F = np.empty(3*len(me.loop_triangles), np.int64); me.loop_triangles.foreach_get('vertices', F); F = w[F].reshape(-1, 3); m = w.max()+1
    L = np.arange(m)                                     # every corner takes the smallest number among its neighbours until nothing changes
    while True:
        k = L[F].min(1); N_ = L.copy(); [np.minimum.at(N_, F[:, i], k) for i in range(3)]; N_ = N_[N_]
        if (N_ == L).all(): break
        L = N_
    c = m; f = L[F[:, 0]]; u, first = np.unique(f, return_index=True)
    if len(u) != n: return None
    rank = np.empty(c, int); rank[u[np.argsort(first)]] = np.arange(n); t = np.empty(len(me.loop_triangles), np.int64); me.loop_triangles.foreach_get('polygon_index', t); out = np.zeros(len(me.polygons), int); out[t] = rank[f]; return out
def ease(x): x = min(1., max(0., x)); return 1-(1-x)**3
def bench(O, b, steps, res, d):
    """what stands on a bench as Blender objects, and when and from where each comes: [(objects, matrices at rest, begins, lasts, way in the site's frame, soft)]"""
    c = pic.camera(d, res); look.PX = max(.0008, d['far_']*36./d['lens']/res[0]); look.NEAR = False; look.room((.020, .022, .026)) if b != 'sea' else None; want = content(O, b)
    P = {f"{p['group']}.{p['name']}": p for p in json.loads((pic.NOW/'closed'/'parts.json').read_text())}; G_ = pic.machine(d, res, c, lambda p: f"{p['group']}.{p['name']}" in want, least=.8, margin=1.); G_ = rig.thin(G_, look.PX); H = collections.defaultdict(dict)
    for g, L in G_.items():
        for o in L: q = o.name.split('.'); H[f'{g}.{q[0]}'][int(q[1])] = o
    M = []; done = set(); reach = d['size_']*1.1
    def group(kind, num, a, dt, way, extra, unit=None):
        if kind not in H: return
        n = P[kind].get('solids', 1); by = collections.defaultdict(list); num = num if num is not None else range(n*(max(H[kind])+1)); [by[i//n].append(i % n) for i in num]
        for cp, ss in by.items():
            o = H[kind].get(cp)
            if o is None: continue
            if len(set(ss)) < n:                          # only some bodies of this copy come now: they get a mesh of their own
                f = o.data.get('_split'); f = solids(o.data, n) if f is None else f
                if f is None:
                    if (kind, cp) in done: continue
                else:
                    import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); keep = np.isin(f, ss); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(~keep)[0]], context='FACES'); me = bpy.data.meshes.new(o.data.name+'_s'); bm.to_mesh(me); bm.free(); [me.materials.append(m) for m in o.data.materials]; k = o.copy(); k.data = me; bpy.context.scene.collection.objects.link(k); o.hide_render = True; o = k
            done.add((kind, cp)); m = o.matrix_world.copy(); R = np.array(P[kind]['matrices'][cp])[:3, :3] if P[kind].get('matrices') else np.eye(3); M.append([o, m, a, dt, [(Vector(R @ np.array(w[:3])).normalized(), w[3]/1000 if w[3] else 0., len(w) > 4) for w in way], bool(extra.get('soft') or extra.get('blocked')) or not way])
    for s, a, e in steps:
        t0 = a; J = joined(O, s)
        if J:
            for j in J:
                for kind, q in body(O, j['bench']).items():
                    only = None if q is None or kind not in P else {i//P[kind].get('solids', 1) for i in q}
                    for cp, o in H.get(kind, {}).items():
                        if (kind, cp) not in done and (only is None or cp in only): done.add((kind, cp)); w = j.get('way') or [[0, 0, 1, 0]]; M.append([o, o.matrix_world.copy(), a, 1.5, [(Vector(x[:3]).normalized(), x[3]/1000 if x[3] else 0., False) for x in w], bool(j.get('blocked')) or not j.get('way')])
            t0 = a+1.6
        R_ = runs(O, s); unit = {}; k = 0; n = max(1, sum(1 for r in R_ if 'unit' not in r[3])); go = min(.55, (e-t0)*.6)
        for r in R_:
            if r[0] == '@unit': unit[int(r[1])] = (t0+(e-t0-go)*k/n, r[2], r[3]); k += 1
        k = 0
        for r in R_:
            if r[0] == '@unit': k += 1; continue
            if 'unit' in r[3] and int(r[3]['unit']) in unit: a_, w, x = unit[int(r[3]['unit'])]; group(r[0], r[1], a_, go, [[*q[:3], q[3]] for q in w] , {**x, 'world': 1}); continue
            group(r[0], r[1], t0+(e-t0-go)*k/n, go, r[2], r[3]); k += 1
    lone = [o for k in H for cp, o in H[k].items() if (k, cp) not in done]; print(b, len(M), 'moves;', len(lone), 'pieces of other benches or without a step, not shown', flush=True)
    for o in lone: o.hide_render = True
    return c, M, reach
def stand(M, t, reach):
    """everything where it is at the time t"""
    for q in M:
        o, m, a, dt, way, still = q[:6]
        if t < a: hid = True
        else: hid = False
        if o.hide_render != hid: o.hide_render = hid
        if hid or len(q) > 6 and q[6]: continue           # it sits already
        u = 1. if still else ease((t-a)/dt); L = [w[1] or reach for w in way if not w[2]]; left = sum(L)*(1-u); p = Vector((0, 0, 0))
        for w, l in zip([w for w in way if not w[2]], L): s = min(left, l); p += w[0]*s; left -= s
        o.matrix_world = Matrix.Translation(p) @ m
        if u >= 1. and len(q) < 7: q.append(True)
def views(O, P):
    """a camera for every bench: far enough for the whole of it, from the side from which most can be seen"""
    B = pic.boxes(pic.NOW/'closed'); parts = {f"{p['group']}.{p['name']}": p for p in json.loads((pic.NOW/'closed'/'parts.json').read_text())}; out = {}
    for b in dict.fromkeys(p[0] for p in P):
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for k, num in body(O, b).items():
            p = parts.get(k)
            if not p or p['name'] not in B: continue
            q = np.array(B[p['name']]).reshape(2, 3); C = np.array([[q[i & 1][0], q[i >> 1 & 1][1], q[i >> 2 & 1][2], 1.] for i in range(8)])
            for m in p['matrices'] if num is None else [p['matrices'][i] for i in sorted({i//p.get('solids', 1) for i in num}) if i < len(p['matrices'])]: X = (C @ np.array(m).T)[:, :3]; lo, hi = np.minimum(lo, X.min(0)), np.maximum(hi, X.max(0))
        s = float(np.linalg.norm(hi-lo)); c = (lo+hi)/2; w = math.hypot(*(hi-lo)[:2]); h = hi[2]-lo[2]; far = max((h*.91+w*.35)/2/.185, w/2/.40)+w*.3; out[b] = dict(look=(c[0], c[1], c[2]-.05*h), size_=min(s, 60.) if b != 'sea' else 90., s=s, far=far)      # .40 by .225: half the picture of a 45 mm lens
    return out
def main(a):
    D, W, H, spp, part, of = pathlib.Path(a[0]).resolve(), *map(int, a[1:6]); O = order(); P, T = plan(O); n = round(T*FPS); r = [int(x) for x in a[6].split(':')] if len(a) > 6 else [0, n, 1]; F = list(range(*r)); mine = [i for k, i in enumerate(F) if k*of//max(1, len(F)) == part]; [(D/x).mkdir(parents=True, exist_ok=True) for x in ('sea', 'light')]
    import film; V = views(O, P); res = (W, H); t0 = time.time(); segs = []                    # one bench after the other, as in the order
    for b, s, x, y in P:
        if not segs or segs[-1][0] != b: segs.append([b, segs[-1][2] if segs else 0., y, []])
        segs[-1][2] = y; segs[-1][3].append((s, x, y))
    segs[-1][2] = T+1
    for si, (b, x, y, steps) in enumerate(segs):
        todo = [i for i in mine if x <= i/FPS < y and not (D/f'{i:05d}.png').exists()]
        if not todo: continue
        common.clear(); look._m.clear(); common._m.clear(); v = V[b]; L = v['look']; S = v['s']; sea = b == 'sea'; lens = 45. if not sea else 30.; R = (v['far'] if not sea else 330.); up = .42 if not sea else .10
        eye = lambda t: (lambda q: (L[0]+R*math.cos(q)*math.cos(up), L[1]+R*math.sin(q)*math.cos(up), (L[2]+R*math.sin(up)) if not sea else 26.))(math.radians(122+10*(t-x)/max(1., y-x)))
        aim = tuple(L) if not sea else (0., 0., 62.); d = dict(cam=eye((x+y)/2), look=aim, lens=lens, far_=R, whole=True, size_=v['size_'], az=0., pitch=0., ev=.7 if not sea else -3.6, sky='clear' if sea else None); c, M, reach = bench(O, b, [(s_, p, q) for b_, s_, p, q in P if b_ == b], res, d)      # with what was put on this bench on an earlier visit
        pano = None
        if sea: _, pano, w = pic.light(d, 'assembly', plate=False)
        else: near.studio({'cam': d['cam'], 'look': aim}, S*.75, 1., floor=L[2]-S*.55)
        cams, text = {}, {}
        for i in todo:
            t = i/FPS; c.location = eye(t); c.rotation_euler = (Vector(aim)-c.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update(); q = c.data; cams[i] = dict(matrix=[list(k) for k in c.matrix_world], lens=q.lens, sensor=q.sensor_width, shift=(0., 0.)); s = ([k for k in steps if k[1] <= t] or steps[:1])[-1][0]
            text[str(i)] = [f"{O['benches'].get(b, b).split(':')[0].capitalize()}: {s['title']}", s['fixed'][:110]+remark(O, s), 'order of assembly of a design, nothing has been built   (computer picture)']
        pl = D/f'plan_{part}_{si}.json'; pl.write_text(json.dumps(dict(frames=todo, time={str(i): i/FPS for i in todo}, cam=cams, res=res, sea=(1.0, 6.) if sea else None, step=1.5, least=0., text=text, font=film.font(), lens={'ev': -3.6 if sea else .7, 'grain': .5}))); side = subprocess.Popen([os.environ.get('SIDE_PYTHON', 'python'), str(HERE/'film_side.py'), str(D), str(pl)], env={k: q for k, q in os.environ.items() if not k.startswith('PYTHON')}, start_new_session=True); water = None
        for k, i in enumerate(todo):
            t = i/FPS; c.location = eye(t); c.rotation_euler = (Vector(aim)-c.location).to_track_quat('-Z', 'Y').to_euler(); stand(M, t, reach)
            if sea: water = film.water(D, i, side, water)
            if k == 0 and sea: pic.air(pano, w)
            bpy.context.view_layer.update(); film.draw(D/'light'/f'{i}', res, spp)
            if k in (0, 5) or k % 100 == 0: print('%s frame %d, %d of %d, %.1f s each' % (b, i, k+1, len(todo), (time.time()-t0)/(k+1)), flush=True)
        while side.poll() is None and any((D/'light'/f'{i}.npy').exists() for i in todo): time.sleep(.3)
        film.end(side)
    lost = [i for i in mine if not (D/f'{i:05d}.png').exists()]
    if lost: raise RuntimeError(f'share {part}: {len(lost)} frames are missing, the first {lost[0]}')
    print('share %d done: %d frames, %.0f s' % (part, len(mine), time.time()-t0))
if __name__ == '__main__': main(sys.argv[sys.argv.index('--')+1:])
