"""The films. Every motion of the machine in them was computed: run/cases gives turn, pitch, bending of blades and tower (renders/motion.py, renders/rig.py); the water is a wind sea of the same height and period as in that case, but not the same waves; the boat rides on that water.
    blender -b -P renders/film.py -- NAME FOLDER W H SAMPLES PART OF [first:last:step]      draws its share of the frames; what is there is not drawn again
From this computer: renders/film.sh NAME     (four jobs, one card each, then the join)"""
import bpy, json, math, os, pathlib, re, subprocess, sys, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import pic, look, common, sky, rig, motion; from look import Vector, Matrix
def ease(x): x = min(1., max(0., x)); return x*x*x*(x*(6*x-15)+10)
def track(keys, t):
    """soft way through (time, values...)"""
    k = [q for q in keys if q[0] <= t] or [keys[0]]; a = k[-1]; r = [q for q in keys if q[0] > t]; b = r[0] if r else a; u = 0 if a is b else ease((t-a[0])/(b[0]-a[0])); return [p+(q-p)*u for p, q in zip(a[1:], b[1:])]
# case: run/cases; t0: seconds into it at the first frame; speed: how many times faster than life; cam, look, lens: tracks over the seconds of the film
# case: run/cases; the start is counted from an event of that case ("after") or in seconds of it (t0); wind and sea are the case's own; text: {U} is its wind
# 'boat' is not in the final set (renders/all.sh): the way of its boat was chosen by hand, only its lift and tilt follow the water
FILMS = {
 'running': dict(case='run12', t0=92., seconds=24., cam=[(0, -470, -250, 6.), (24, -455, -275, 6.)], look=[(0, 0, 0, 122.)], lens=[(0, 27.), (24, 27.)], sky='bank', text='Running in {U} m/s of wind'),
 'start': dict(case='start', t0=4., seconds=27.5, speed=4., cam=[(0, -430, 250, 14.), (27.5, -430, 250, 14.)], look=[(0, 0, 0, 122.)], lens=[(0, 25.)], sky='clear', text='Start, four times faster than life'),
 'gust': dict(case='gust', after=('gust', -6.), seconds=26., cam=[(0, 60, 1400, 60.)], look=[(0, 60, 0, 146.)], lens=[(0, 106.)], ghost=True, trace=('wind_hub', 'Wind at the hub', 'm/s'), sky='clear', text='Extreme gust of the design standard'),
 'stop': dict(case='stop', after=('grid', -4.), seconds=32., cam=[(0, 60, 1400, 60.)], look=[(0, 60, 0, 146.)], lens=[(0, 106.)], ghost=True, trace=('tower_106m', 'Bending in the tower, 106 m up', 'MNm'), sky='clear', text='Emergency stop in {U} m/s of wind'),
 'boat': dict(case='run08', t0=60., seconds=16., rider=True, sky='evening', sea=(1.4, 8.5), text='From the crew boat, {U} m/s of wind'),
 'inside': dict(case='run12', t0=92., seconds=12., open='all', without=('cover', 'cooling', 'electrical', 'deck', 'blade', 'hub', 'genrotor'), still=True, cam=[(0, *pic.on_shaft(2.4, 6.5, 32)), (12, *pic.on_shaft(3.4, 4.6, 38))], look=[(0, *pic.on_shaft(5.5, .9, 40))], lens=[(0, 35.)], fstop=5.6, focus=pic.on_shaft(5.5, 1.3, 38), sky='bank', text='Main bearings, turning', note='The turning shaft, generator rotor and hub are left out to show the rollers')}
def film(name):
    """the film with what its case says filled in"""
    d = dict(FILMS[name])
    if os.environ.get('VIEW') == 'near': d.update(ghost=False, trace=None, cam=[(0, 215, 330, 34.)], look=[(0, 0, 0, 118.)], lens=[(0, 25.)])      # for CROP: from below in front, where the shaded blades are large
    case = motion.Case(d['case']); q = case.d
    if 'after' in d: w, s = d['after']; t = [e['t'] for e in q['events'] if w in e['text'].lower()]; d['t0'] = max(0., (t[0] if t else 30.)+s) if t else sys.exit(f"{name}: the case {d['case']} has no event '{w}'")
    d.setdefault('sea', (q['Hs'], q['Tp'])); d['U'] = q['U']; d['text'] = d['text'].format(U='%g' % q['U']); last = d['t0']+d['seconds']*d.get('speed', 1.)
    if last > case.end: sys.exit(f'{name}: the case ends at {case.end} s, the film needs {last} s')
    d['high'] = q['U'] > 20 or max(case.get('wind_hub', t) for t in np.arange(d['t0'], last, .25)) > 20
    return d, case
HIGH = 'In high wind, above about 20 m/s, it is not shown to run well yet'      # said over the whole of any film in which the wind at the hub passes 20 m/s: the blades' own vibration there is not settled
def words(d, case, t, v=1.):
    """what is written: one short line, large (the film, or an event for six seconds, or a limit from the moment it is passed), and under it the numbers of the moment, small; a note above"""
    q = case.d; A = case.at(t); E = {}
    for e in q['events']: E[e['t']] = min(E.get(e['t'], e['text']), e['text'], key=len)
    ev = [x for u, x in E.items() if u <= t < u+6*v]; over = [o for o in q.get('over', []) if o['t'] <= t]; big = ev[-1][0].upper()+ev[-1][1:] if ev else d['text']
    if over: big = 'The tower as drawn buckles here in our sums' if 'tower' in over[0]['what'] and 'buckle' in over[0]['what'] else f"Limit passed in our sums: {over[0]['what']}"
    if over and 'buckles' in big and t >= over[0]['t']+6*v: big = 'After the buckling: the sums go on as if the tower stood'      # "here" is a moment
    return [big, '%.1f turns a minute    blades at %.0f\N{DEGREE SIGN}    %.1f MW    tip bent %.1f m' % (abs(A['rpm']), A['pitch_deg'], max(0., A['power']), max(A['tips'], key=abs))]
def note(d, case, t):
    """small lines above. The case may say when its model was outside the range it holds for ("outside": [[from, to], ...], seconds): then that line stands only in those moments, else over the whole film"""
    q = case.d; o = q.get('outside_model_pct') or 0; spans = q.get('outside'); in_ = [k for k, (a, b) in enumerate(spans or ()) if a <= t <= b]; now = bool(in_) if spans is not None else o >= 5; why = [q['outside_why'][in_[0]]] if in_ and q.get('outside_why') else q.get('outside_because', [])
    return [x for x in (d.get('note'), HIGH if d.get('high') else None, 'Pale outline: the machine at rest. True to scale, nothing exaggerated' if d.get('ghost') else None, 'Computed motion, computer picture. Nothing has been built', (f'The model is outside the range it was checked for here ({", ".join(why)})' if spans is not None else f'For {o:.0f} % of this case the model is outside the range it was checked for ({", ".join(why)})') if now else None) if x]
def trace(d, case, T, n):
    """one channel of the case over the whole film, for the small curve that runs along"""
    if not d.get('trace'): return None
    k, label, unit = d['trace']; X = [T(i) for i in range(0, n+1, 6)]; return dict(x=X, y=[case.get(k, t) for t in X], label=label, unit=unit, mark=next((o['t'] for o in case.d.get('over', []) if X[0] <= o['t'] <= X[-1]), None))
class Ghost:
    """the outline of blades and tower as they stand without load, thin pale lines in the scene, so that what bends away from them can be seen. The rotor turns and the blades pitch as computed, the tower stands still"""
    def __init__(s, R, c, res):
        import collections; s.R = R; W = pic.NOW/'closed'; J = {p['name']: p for p in json.loads((W/'parts.json').read_text())}; f = Vector((0, 0, 150.))-c.location; s.w = 1.0*f.length*c.data.sensor_width/c.data.lens/res[0]; m = bpy.data.materials.new('ghost'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (.85, .95, 1., 1.); e.inputs[1].default_value = 11.; o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0], o.inputs[0]); s.m = m; s.e = {}
        A, B = (np.load(W/f'{n}.npz')['V'].astype(float) for n in ('shell_ss', 'shell_ps')); V = np.concatenate([A, B]); P = J['shell_ss']; le, te = [], []
        for z in np.linspace(4., V[:, 2].max()-.6, 60): k = V[np.abs(V[:, 2]-z) < .9]; le.append(k[k[:, 1].argmin()]); te.append(k[k[:, 1].argmax()])
        line = np.array(le+[V[V[:, 2].argmax()]]+te[::-1]); fr = P['frame'] if isinstance(P['frame'], list) else [P['frame']]*len(P['matrices'])
        for M, k in zip(P['matrices'], fr): s.e[k[-1]] = s.line(line, np.array(M))
        q = np.load(W/'tower_shell.npz')['V'].astype(float); g = np.array(J['tower_shell']['matrices'][0]); q = q@g[:3, :3].T+g[:3, 3]; d = np.array([-f.y, f.x])/math.hypot(f.x, f.y); Z = np.linspace(q[:, 2].min()+1, q[:, 2].max()-.5, 30); h = q[:, 2].round(1); U = np.unique(h); r = np.hypot(q[:, 0], q[:, 1]); r = np.array([r[h == z].max() for z in U]); k = r > .97*np.interp(U, U[[0, -1]], r[[0, -1]]); r = np.interp(Z, U[k], r[k])+.02      # the wall has points only where its rings meet, and inner ones at the openings
        for sg in (1, -1): s.line(np.array([[sg*a*d[0], sg*a*d[1], z] for a, z in zip(r, Z)]), np.eye(4))
    def line(s, P, M):
        u = bpy.data.curves.new('ghost', 'CURVE'); u.dimensions = '3D'; u.bevel_depth = s.w; u.bevel_resolution = 1; l = u.splines.new('POLY'); l.points.add(len(P)-1); X = P@M[:3, :3].T+M[:3, 3]; l.points.foreach_set('co', np.c_[X, np.ones(len(X))].astype(np.float32).ravel()); u.materials.append(s.m); o = bpy.data.objects.new('ghost', u); bpy.context.scene.collection.objects.link(o); o.cycles.use_motion_blur = False
        for a in ('diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow'): setattr(o, 'visible_'+a, False)
        return o
    def pose(s, q):
        R = s.R.R; turn = R @ Matrix.Rotation(q['azimuth'], 4, 'X') @ R.inverted()
        for k, o in s.e.items(): B = s.R.axis[k]; o.matrix_world = turn @ B @ Matrix.Rotation(-q['pitch'], 4, 'Z') @ B.inverted()
FPS = 60
def state(d, t):
    c = dict(cam=track(d['cam'], t), look=track(d['look'], t), lens=track(d['lens'], t)[0]); return c
def rider(boat, d, t, at):
    """the eye of somebody on the foredeck: carried by the boat, head held a little steadier than the deck"""
    M = boat(t); eye = M @ Vector((9.2, -.55, 4.35)); up = track([(0, 12., 1.), (4., 14., 1.), (10., 66., 1.), (16., 74., 1.)], t)[0]; h = math.atan2(M[1][0], M[0][0]); a = math.radians(up); f = Vector((math.cos(h)*math.cos(a), math.sin(h)*math.cos(a), math.sin(a))); roll = .55*math.asin(max(-1, min(1, M[2][1]))); return dict(cam=tuple(eye), look=tuple(eye+f*50), lens=track([(0, 24.), (16, 22.)], t)[0], roll=math.degrees(roll))
came = [0.]
def end(side):
    """the process beside this one and its workers: a worker left alive keeps the output open and the job never ends"""
    import signal
    try: os.killpg(side.pid, signal.SIGKILL)
    except ProcessLookupError: pass
    side.wait()
def font():
    f = next((str(p) for p in pathlib.Path(sys.prefix).parent.rglob('DejaVuSans.ttf')), None) or next((str(p) for r in ('/usr/share/fonts', str(pathlib.Path(bpy.utils.system_resource('DATAFILES'))/'fonts')) for p in sorted(pathlib.Path(r).rglob('*')) if p.name in ('DejaVuSans.ttf', 'Inter.woff2')), None)
    return f if f and f.endswith('ttf') else None
def water(D, i, side, sea):
    """the water of frame i, as soon as the process beside this one has made it"""
    f = D/'sea'/f'{i}.npz'; w0 = time.time()
    while not f.exists():
        if side.poll() is not None or time.time()-w0 > 900: raise SystemExit('no water came')
        time.sleep(.05)
    came[0] = time.time(); s = dict(np.load(f)); s.setdefault('N', None); s['ny'], s['nx'] = int(s['ny']), int(s['nx']); f.unlink(); X = s['V']; rr = np.hypot(X[:, 0], X[:, 1])-5.; s['fold'] = np.minimum(s['fold'], .66-.28*np.minimum(1., 1.1*np.exp(-np.maximum(rr, 0)/1.6)))
    if sea is None or len(sea.data.vertices) != len(X):
        if sea: bpy.data.objects.remove(sea)
        s['foot'] = np.ones(len(X)); common.QUICK = True; common.WIND = .35; common.DEEP = ((.0010, .0021, .0012), (.0034, .0075, .0052)); sea = common.sea_object(s); sea.cycles.use_motion_blur = False
    else:
        me = sea.data; me.vertices.foreach_set('co', X.ravel()); [me.attributes[k].data.foreach_set('value', s[k]) for k in ('fold', 'left', 'height')]
        if s['N'] is not None: me.attributes['nv'].data.foreach_set('vector', np.asarray(s['N'], np.float32).ravel())
        me.update()
    return sea
INSIDE_ = re.compile(r'^(\w+__)?(root_(insert|stud|nut|washer|sleeve|seal)|tower_stud|magnet|keeper)')      # bolts and magnets inside closed bodies
def main(a):
    name, D, W, H, spp, part, of = a[0], pathlib.Path(a[1]).resolve(), *map(int, a[2:7]); d, case = film(name); res = (W, H); n = int(round(d['seconds']*FPS)); r = [int(x) for x in a[7].split(':')] if len(a) > 7 else [0, n, 1]; frames = [i for k, i in enumerate(range(*r)) if k*of//max(1, len(range(*r))) == part]; [(D/x).mkdir(parents=True, exist_ok=True) for x in ('sea', 'light')]; common.clear(); S = bpy.context.scene; v = d.get('speed', 1.); T = lambda i: d['t0']+v*i/FPS
    boat_at = None
    if d.get('rider'):                                   # the boat rides on the same water that is drawn: its middle, bow and side points give lift, pitch and roll
        f = D/'boat.json'
        if not f.exists():
            s = common.film_sea(*d['sea'], d['U']); K = []; h = math.pi+.12
            for k in range(int(d['seconds']*10)+4):
                t = k/10; s.move(t); go = 45.-(2.*min(t, 5.)+(35.-20.)*.0); go = track([(0, 46.), (5., 36.), (13.4, 20.4), (16., 20.2)], t)[0]; x, y = go*math.cos(.12), go*math.sin(.12)-.2; c, q = math.cos(h), math.sin(h); X = np.array([[x+u*c-w*q, y+u*q+w*c] for u in (-8, -4, 0, 4, 8) for w in (-3, 0, 3)]); z = s.at(X[:, 0], X[:, 1], np.full(len(X), 2.))[0][2].reshape(5, 3); K.append([t, x, y, float(z.mean()), float(np.polyfit([-8, -4, 0, 4, 8], z.mean(1), 1)[0]), float(np.polyfit([-3, 0, 3], z.mean(0), 1)[0])])
            K = np.array(K); w = np.exp(-.5*(np.arange(-12, 13)/5.)**2); w /= w.sum(); K[:, 3:] = np.stack([np.convolve(np.pad(K[:, j], 12, 'edge'), w, 'valid') for j in (3, 4, 5)], 1); f.with_suffix(f'.{part}').write_text(json.dumps(K.tolist())); os.replace(f.with_suffix(f'.{part}'), f)      # sixteen tonnes and more do not follow every ripple
        K = np.array(json.loads(f.read_text())); boat_at = lambda t: (lambda q: Matrix.Translation((q[0], q[1], q[2])) @ Matrix.Rotation(math.pi+.12, 4, 'Z') @ Matrix.Rotation(-q[3], 4, 'Y') @ Matrix.Rotation(q[4], 4, 'X'))([float(np.interp(t, K[:, 0], K[:, j])) for j in range(1, 6)])
    see = (lambda t: rider(boat_at, d, t, None)) if boat_at else (lambda t: state(d, t)); q0 = {**d, **see(0.), 'az': 0., 'pitch': 0.}
    c = pic.camera(q0, res); f = Vector(d.get('focus') or q0['look']); dist = (f-c.location).length; look.PX = max(.004, min(1., dist*36./q0['lens']/W)); look.NEAR = d.get('open') is not None; op = d.get('open'); hide = ('bearing', 'stator', 'electrical', 'yaw', 'deck') if not op else ()
    if d.get('rider'): look.PX = .02
    G_ = pic.machine({**q0, 'az': 0., 'pitch': 0.}, res, c, lambda p: pic.skin(p) and p.get('group') not in hide and (op or not INSIDE_.match(p['name'])) and not (op and p.get('group') == 'transition') and not (d.get('still') and p.get('group') == 'bearing' and set([p['frame']] if isinstance(p['frame'], str) else p['frame']) == {'rotor'}), least=.9, margin=1. if not d.get('rider') else 1.); _, pano, w = pic.light(d, name, plate=False); Fj = pic.NOW/('open' if op else 'closed')/'frames.json'; K_ = rig.cage(G_, json.loads(Fj.read_text())); G_ = G_ if op else rig.join(rig.seen(rig.thin(G_, look.PX), max(.10, .8*look.PX), ('blade', 'transition') if d.get('rider') else ('blade',))); R = rig.Rig(G_, Fj, case, K_)
    root = None
    if d.get('boat'): import boat; root, wk = boat.boat(S.collection, wake=False, joined=True, drops=False); root.location = (*d['boat'][:2], 0); root.rotation_euler[2] = math.radians(d['boat'][2])
    if d.get('rider'): import boat; root, wk = boat.boat(S.collection, wake=False, joined=True, drops=False)
    if op == 'all': pic.lamps(12*d.get('lamp', 1.))
    def place(t):
        s = see(t); c.location = s['cam']; c.rotation_euler = (Vector(s['look'])-Vector(s['cam'])).to_track_quat('-Z', 'Y').to_euler()
        if s.get('roll'): c.rotation_euler = (c.rotation_euler.to_matrix() @ Matrix.Rotation(math.radians(s['roll']), 3, 'Z')).to_euler()
        c.data.lens = s['lens']
        if root and boat_at: root.matrix_world = boat_at(t)
        bpy.context.view_layer.update()
    cams = {}; text = {}
    for i in frames:
        place(i/FPS); q = c.data; cams[i] = dict(matrix=[list(r) for r in c.matrix_world], lens=q.lens, sensor=q.sensor_width, shift=(0., 0.)); text[i] = words(d, case, T(i), v)
    font_ = font()
    P = dict(frames=frames, U=d['U'], caps=.0004*(d['U']/12.)**3, time={str(i): T(i) if not boat_at else i/FPS for i in frames}, cam=cams, res=res, sea=d.get('sea'), step=1.8, text={str(k): x for k, x in text.items()}, note={str(i): note(d, case, T(i)) for i in frames}, trace=trace(d, case, T, round(d['seconds']*FPS)), now={str(i): T(i) for i in frames}, font=font_, lens={'ev': -3.6, 'grain': .6, **d.get('develop', {})}); plan = D/f'plan_{part}.json'; plan.write_text(json.dumps(P)); side = subprocess.Popen([os.environ.get('SIDE_PYTHON', 'python'), str(HERE/'film_side.py'), str(D), str(plan)], env={k: x for k, x in os.environ.items() if not k.startswith('PYTHON')}, start_new_session=True)
    pale = Ghost(R, c, res) if d.get('ghost') else None
    sea = None; first = True; t0 = time.time(); drawn = 0; spent = np.zeros(4)
    for i in frames:
        if (D/f'{i:05d}.png').exists() or (D/'light'/f'{i}.npy').exists(): continue
        C = [time.time()]; place(i/FPS); shut = v/FPS/2; at_ = R.pose(T(i), shut); pale and pale.pose(at_); C.append(time.time()); w1 = C[-1]
        if d.get('sea'):
            sea = water(D, i, side, sea); w1 = came[0]
        if first: pic.air(pano, w); first = False
        t = time.time(); draw(D/'light'/f'{i}', res, spp); drawn += 1; e = time.time(); spent = spent+np.array([C[1]-C[0], w1-C[1], t-w1, e-t])
        if drawn in (1, 3, 10) or drawn % 50 == 0: print('frame %d, %d of %d: %.1f s each; of this pose %.1f, waiting for water %.1f, loading water %.1f, drawing %.1f' % (i, drawn, len(frames), (e-t0)/drawn, *(spent/drawn)), flush=True)
    if os.environ.get('CROP'):                           # why does a patch look wrong? the last moment again, one thing changed at a time; CROP=x,y,width,height; small .ppm files
        X, Y, w_, h_ = map(int, os.environ['CROP'].split(',')); C_ = S.cycles; t_ = T(frames[-1])
        def patch(what): R.pose(t_, shut); draw(D/'patch', res, spp); L = np.load(D/'patch.npy')[Y:Y+h_, X:X+w_].astype(np.float32)*2**-3.6; q = np.uint8(np.clip(L/(L+.6)*1.5, 0, 1)**(1/2.2)*255); (D.parent/f'patch-{what}.ppm').write_bytes(b'P6 %d %d 255\n' % (w_, h_)+q.tobytes()); print('patch', what, 'mean light %.3f' % L.mean(), flush=True)
        guide = C_.denoising_prefilter; patch('0-as-it-is'); C_.samples = spp*8; C_.adaptive_threshold = .002; patch('1-many-samples'); C_.samples = spp; C_.adaptive_threshold = .02
        C_.use_light_tree = False; patch('2-no-light-tree'); C_.use_light_tree = True; C_.use_adaptive_sampling = False; patch('3-even-samples'); C_.use_adaptive_sampling = True
        C_.denoising_prefilter = 'ACCURATE'; patch('4-accurate-guides'); C_.use_light_tree = False; patch('5-accurate-guides-no-tree'); C_.use_light_tree = True; C_.denoising_prefilter = guide
    if os.environ.get('TIMING'):                         # what does a frame cost? the same moment again with one thing after the other left out
        def clock(what):
            [(R.pose(T(frames[-1])+.02*k, shut), draw(D/f'timing{k}', res, spp)) for k in (0, 1)]; t = time.time(); [(R.pose(T(frames[-1])+.02*k, shut), draw(D/f'timing{k}', res, spp)) for k in (2, 3)]; print('timing, %-34s %.1f s a frame' % (what, (time.time()-t)/2), flush=True)
        C_ = S.cycles; clock('all, water at rest'); C_.use_denoising = False; clock('without noise removal'); C_.use_denoising = True; S.render.use_motion_blur = False; clock('without motion blur'); S.render.use_motion_blur = True
        for g, L in G_.items():
            [setattr(o, 'hide_render', True) for o in L]; clock('without '+g)
        if sea: sea.hide_render = True; clock('without water too')
    while side.poll() is None and any((D/'light'/f'{i}.npy').exists() for i in frames): time.sleep(.5)
    end(side)
    lost = [i for i in frames if not (D/f'{i:05d}.png').exists()]
    if lost: raise RuntimeError(f'share {part}: {len(lost)} frames are missing, the first {lost[0]}')
    print('share %d done: %d frames, %.0f s' % (part, len(frames), time.time()-t0), flush=True)
def draw(p, res, spp):
    S = bpy.context.scene
    if not S.get('ready'):                               # settings once; what does not move stays on the card
        # ACCURATE guides: with FAST ones the noise of low sun on the blades' shaded sides was taken for detail and stayed as speckle
        S['ready'] = 1; import types; op, common.bpy = common.bpy, types.SimpleNamespace(context=bpy.context, ops=types.SimpleNamespace(render=types.SimpleNamespace(render=lambda **k: None)), data=bpy.data); keep, common.keep = common.keep, lambda *a: None; common.render(p, res, spp); common.bpy, common.keep = op, keep; S.render.use_persistent_data = True; S.cycles.denoising_prefilter = 'ACCURATE'; S.cycles.denoising_use_gpu = True; S.cycles.adaptive_threshold = .02
    f = p.parent/f'part_{p.name}.exr'; S.render.filepath = str(f); bpy.ops.render.render(write_still=True); common.keep(f); os.replace(f.with_suffix('.npy'), p.with_suffix('.npy'))
if __name__ == '__main__': main(sys.argv[sys.argv.index('--')+1:])
