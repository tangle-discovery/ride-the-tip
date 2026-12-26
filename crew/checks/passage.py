"""Can a person go from the nacelle into the hub, and a stretcher be drawn through? crew/slot python crew/checks/passage.py [dy=0] [turn=60] [swing=0] [to=3400] [show=30] [json=FILE]
Bodies are pushed along the shaft through every closed solid of all modules, rotor locked with a blade straight down: 60 degrees on from the drawing. As drawn (turn=0, a blade straight up) an arm of the hub star bars the way, and that is so on purpose. The way stays free up to 18 degrees to either side (turn 42 and 78 tried), not at 21, and not with a blade level (30 and 90):
  person     round, 700 mm (600 mm if that does not go), axis y 0, z -541 in the shaft frame, from s 7350 to s 3400
  stretcher  500 wide, 400 high, on the floor, the same way
  gearbox    round, 624 mm on a sledge 35 mm high, the same way: a pitch gearbox without motor and brake
Every edge of every triangle and every triangle's middle is tested against the body, so a thin rod across the way is found. A part that a push of the hand moves would have to stand in PUSH with its reason: none does.
Prints for each body what it strikes, and the narrowest part beside it. swing=46: the arm of the hub star (hub.hub_star_arm with its spring pin and sleeve) nearest the way is swung away from it by that many degrees about its hinge at r 172. to: how far forward the body goes (s in mm). The turning tool is tested too if it is drawn (tools/mod/turner). json: writes gap_mm beside a ball of 600 mm that rolls on the grating (the grating itself not counted), verdict and nearest part.
Ends with 1 if the 700 mm body, the stretcher or the gearbox strikes anything."""
import sys, json, os, pathlib, math
import numpy as np
MOD = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew')))/'mod'; opt = dict(x.split('=') for x in sys.argv[1:] if '=' in x); DY = float(opt.get('dy', 0)); TURN = math.radians(float(opt.get('turn', 60))); SHOW = int(opt.get('show', 30))
c, s = math.cos(math.radians(6)), math.sin(math.radians(6)); O = np.array([-12031.3, 0, 150000.]); AX = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]); S0, S1 = float(opt.get('to', 3400)), 7350.; SWING = math.radians(float(opt.get('swing', 0))); TOP = -890.; PUSH = {}
def far_round(P, Q, y, z): # least distance of the edges P..Q (y, z only) from the point
    d = Q-P; l = (d*d).sum(1); t = np.clip(-(((P-[y, z])*d).sum(1))/np.maximum(l, 1e-9), 0, 1); w = P+t[:, None]*d-[y, z]; return np.hypot(w[:, 0], w[:, 1])
def in_poly(T, y, z):      # is the point inside the triangle seen along the shaft
    a, b, e = T[:, 0], T[:, 1], T[:, 2]; f = lambda u, v: (v[:, 0]-u[:, 0])*(z-u[:, 1])-(v[:, 1]-u[:, 1])*(y-u[:, 0]); p, q, r = f(a, b), f(b, e), f(e, a); return ((p > 0) & (q > 0) & (r > 0)) | ((p < 0) & (q < 0) & (r < 0))
def cut(T):                # triangles cut to S0..S1 along the shaft: list of polygons' edges as (P, Q) in y, z
    P, Q = [], []; keep = (T[:, :, 0].max(1) > S0) & (T[:, :, 0].min(1) < S1); T = T[keep]; whole = (T[:, :, 0].min(1) >= S0) & (T[:, :, 0].max(1) <= S1)
    for i in range(3): P.append(T[whole][:, i, 1:]); Q.append(T[whole][:, (i+1) % 3, 1:])
    tri = [T[whole][:, :, 1:]]
    for t in T[~whole]:
        for lim, sg in ((S0, 1), (S1, -1)):
            o = []
            for u, v in zip(t, np.roll(t, -1, 0)):
                du, dv = sg*(u[0]-lim), sg*(v[0]-lim)
                if du >= 0: o.append(u)
                if du*dv < 0: o.append(u+(v-u)*du/(du-dv))
            t = np.array(o)
            if len(t) < 3: break
        if len(t) < 3: continue
        P.append(t[:, 1:]); Q.append(np.roll(t, -1, 0)[:, 1:]); tri += [np.array([[t[0, 1:], t[i, 1:], t[i+1, 1:]]]) for i in range(1, len(t)-1)]
    return (np.concatenate(P), np.concatenate(Q), np.concatenate(tri)) if sum(map(len, P)) else None
def box_gap(P, Q, y0, y1, z0, z1): # least distance of the edges from the box, 0 if one goes in; by points every 5 mm
    best = np.full(len(P), 1e9); n = int(min(400, max(2, np.hypot(*(Q-P).T).max()/5)))
    for t in np.linspace(0, 1, n): w = P+(Q-P)*t; best = np.minimum(best, np.hypot(np.maximum(0, np.maximum(y0-w[:, 0], w[:, 0]-y1)), np.maximum(0, np.maximum(z0-w[:, 1], w[:, 1]-z1))))
    return best
def swung(W, n):            # an arm of the hub star, rotor already turned: if it hangs within 50 degrees of straight down, it goes SWING further away from there
    a = math.atan2(W[:, 1].mean(), W[:, 2].mean())+TURN; a = math.radians(60+120*round((math.degrees(a)-60)/120))-TURN; off = (a % (2*math.pi))-math.pi
    if abs(off) > math.radians(50): return
    k = SWING*(1 if off >= 0 else -1); hy, hz = 172*math.sin(a), 172*math.cos(a); y, z = W[:, 1]-hy, W[:, 2]-hz; W[:, 1], W[:, 2] = hy+y*math.cos(k)+z*math.sin(k), hz+z*math.cos(k)-y*math.sin(k); print(f'{n}: arm at {math.degrees(a) % 360:.0f} degrees swung by {math.degrees(k):.0f}')
rows = []; HOME = {q.name: q for q in MOD.iterdir() if (q/'closed/parts.json').exists() and q.name not in ('tower', 'transition', 'blade')}; TOOL = MOD.parent/'tools/mod/turner'
if (TOOL/'closed/parts.json').exists(): HOME['turner'] = TOOL
for m in sorted(HOME):
    for q in json.loads((HOME[m]/'closed/parts.json').read_text()):
        d = np.load(HOME[m]/'closed'/(q['name']+'.npz')); V, F = d['V'].astype(float)*1000, d['F'].astype(int); fr = q['frame'] if isinstance(q['frame'], list) else [q['frame']]*len(q['matrices'])
        for A, f in zip(q['matrices'], fr):
            A = np.array(A, float).reshape(-1, 4)[:3]; W = (V@A[:, :3].T+A[:, 3]*1000-O)@AX.T
            if f == 'rotor' or f.startswith('pitch'): y, z = W[:, 1].copy(), W[:, 2].copy(); W[:, 1], W[:, 2] = y*math.cos(TURN)-z*math.sin(TURN), y*math.sin(TURN)+z*math.cos(TURN)
            if SWING and q['name'] in ('hub_star_arm', 'hub_star_home_pin', 'hub_star_pin_sleeve'): swung(W, q['name'])
            if W[:, 0].max() < S0 or W[:, 0].min() > S1: continue
            if W[:, 1].min() > 460 or W[:, 1].max() < -460 or W[:, 2].min() > -80 or W[:, 2].max() < TOP-20: continue
            e = cut(W[F])
            if e: rows.append((f'{m}.{q["name"]}', *e))
print(len(rows), 'pieces near the way'); bad = 0
def tell(name, R): # R: (gap, part)
    best = {}
    for g, n in R: best[n] = min(best.get(n, 1e9), g)
    hit = sorted((g, n) for n, g in best.items() if g <= 0); near = sorted((g, n) for n, g in best.items() if g > 0)[:4]
    print(f'{name}: '+(f'STRIKES {len(hit)}: '+', '.join(f'{n} ({-g:.0f})' for g, n in hit[:SHOW]) if hit else 'goes through')+'; nearest: '+', '.join(f'{n} {g:.0f} mm' for g, n in near)); return bool(hit)
def rnd(r, z): return [((-1. if in_poly(T, DY, z).any() else 1)*0+(float(far_round(P, Q, DY, z).min())-r if not in_poly(T, DY, z).any() else -r), n) for n, P, Q, T in rows]
def bx(w, z0, z1): return [(-1. if in_poly(T, DY, (z0+z1)/2).any() else (lambda g: g if g > 0 else -1.)(float(box_gap(P, Q, DY-w/2, DY+w/2, z0, z1).min())), n) for n, P, Q, T in rows]
b7 = tell('person 700', rnd(350, TOP+351)); bad += b7
if b7: tell('person 600', rnd(300, TOP+301))
bad += tell('stretcher 500 x 400', bx(500, TOP+1, TOP+401)); bad += tell('gearbox 624 on a sledge', rnd(312, TOP+35+313))
if 'json' in opt:
    g, n = min((g, n) for g, n in rnd(300, TOP+301) if 'grating' not in n); pathlib.Path(opt['json']).write_text(json.dumps({'gap_mm': round(max(g, 0), 1), 'verdict': 'free' if g > 0 else 'blocked', 'nearest': n, 'turn': float(opt.get('turn', 60)), 'swing': float(opt.get('swing', 0)), 'to': S0}))
lo, hi = 0., 600.
while hi-lo > 2: r = (lo+hi)/2; lo, hi = (r, hi) if min(g for g, n in rnd(r, TOP+1+r)) > 0 else (lo, r)
print(f'widest round body that goes through on the floor: {2*lo:.0f} mm'); sys.exit(bool(bad))
