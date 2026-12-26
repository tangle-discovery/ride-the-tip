"""Can a pitch gearbox leave the hub through the shaft? crew/slot python crew/checks/gearbox.py [boss=1,2,3] [step=10] [lean=3] [write=1]
The drawn gearbox (without motor, brake, cables and oil hoses, with the lifting yoke screwed on) is moved in small steps from its seat to the rear end of the bore, past every closed solid of all modules, rotor locked with the blade of its boss hanging down:
  1 lift     along its own axis out of the plate, 10 degrees off plumb, held in line by a hand line to the eye beside it
  2 hang     the line is let go, it hangs plumb under the jib, and is let down 120 mm so that its upper end passes below the rail beside it
  3 swing    the jib turns it over the man-hole
  4 hand     the first hoist of the rail above takes it over
  5 level    it is drawn along the rail and laid level with the second hoist, pinion towards the bore
  6 lower    down to the height of the sledge, before the main cables
  7 bore     along the shaft on the sledge, parallel to it; with a lean of 3 degrees the rail stands 82 mm to one side, and the load rides 28 mm to the other side until the chains are off (s 4300), so that they pass between the main cables
  8 out      out of the bore onto yaw.nose_walkway, until the yoke is out too. That floor begins 54 mm higher than the floor of the bore and lies level, while the shaft leans by 6 degrees: the sledge climbs a wedge and tips the gearbox level. Sledge (900 mm between its bearers, 35 mm high) and wedge (54 mm high, 500 mm long, laid on the floor of the bore) are assumed and not drawn
The gearbox is taken as a body of revolution as wide as its farthest point at each height, so the free room printed is a little too small, never too large. Surfaces are sampled every 8 mm. Chains are tested as rods of 40 mm.
The rim of the gearbox (radius 250) sits in the carrier with 0.2 mm of play; while it leaves that hole it is taken 8 mm smaller against the carrier: that it does not jam in the fit is NOT tested.
Not in the test: the sledge itself, slings, the people, the weight of what is moved (analysis/strength/gearbox_hoist.py), and the way from the end of the bore to the nacelle crane.
lean: degrees the blade hangs off the vertical; the lock of the rotor has a hole every 9 degrees, blades 2 and 3 stop 3 degrees off.
Ends with 1 if anything is struck. write=1 writes crew/checks/gearbox.json."""
import sys, json, os, pathlib, math, re, collections
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
MOD = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew')))/'mod'; HERE = pathlib.Path(__file__).resolve().parent
opt = dict(x.split('=') for x in sys.argv[1:] if '=' in x); STEP = float(opt.get('step', 10)); LEAN = float(opt.get('lean', 0)); BOSS = [int(b)-1 for b in opt.get('boss', '1,2,3').split(',')]
c, s = math.cos(math.radians(6)), math.sin(math.radians(6)); O = np.array([-12031.3, 0, 150000.]); AX = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]); U = AX@np.array([0, 0, 1.])     # U: straight up, seen from the shaft
FIT = dict(rim='hub.pitch_drive_flange', hole='hub.pitch_drive_carrier', radius=250.2, z=(-890., -850.), off=8.)          # the one declared close fit: only against the wall of this hole, and only in leg 1, is the rim taken `off` smaller
LOAD = re.compile(r'pitch_(gear_(?!tooth)\w+|drive_(nose|nose_rib|shaft_seal|flange|sticker)|pinion\w*)$')
OFF = re.compile(r'pitch_(drive_flange_(bolt|washer|nut)|motor\w*|brake\w*|encoder_motor|oil_hose_\d)$')     # taken off before, at this drive only (hoses: both of this boss)
CABLE = re.compile(r'pitch_(motor|brake)_cable_[ab]$'); TOOL = ('hub_trolley', 'hub_chain_hoist', 'hub_lift_yoke')          # unplugged and laid aside; used for the work
JIB = ('hub_jib_arm', 'hub_jib_lock'); ZE, RA, COL = -3400., 1199., -1450.; FLOOR = (7359., -836.); DROP = 120.; SHORT = 460.                                  # eye of the jib, its reach, its column; a 1.5 t hand chain hoist drawn together
ZR = 1604.5-45                                                                                                          # pin of a trolley above the axis
def rx(a): q = math.radians(a); return np.array([[1, 0, 0], [0, math.cos(q), -math.sin(q)], [0, math.sin(q), math.cos(q)]])
def load_all():
    out = []
    for m in sorted(q.name for q in MOD.iterdir() if (q/'closed/parts.json').exists()):
        if m in ('tower', 'transition', 'base'): continue
        for q in json.loads((MOD/m/'closed/parts.json').read_text()):
            fr = q['frame'] if isinstance(q['frame'], list) else [q['frame']]*len(q['matrices'])
            d = None; M = [np.array(A, float).reshape(-1, 4)[:3] for A in q['matrices']]
            d = np.load(MOD/m/'closed'/(q['name']+'.npz')); V, F = d['V'].astype(float)*1000, d['F'].astype(int)
            cb = (V.min(0)+V.max(0))/2; rb = np.linalg.norm(V-cb, axis=1).max()
            for A, f in zip(M, fr):
                ctr = AX@(A[:, :3]@cb+A[:, 3]*1000-O)
                if ctr[0]-rb > 9300 or ctr[0]+rb < -3400 or math.hypot(ctr[1], ctr[2])-rb > 4100: continue
                out.append((m, q['name'], V, F, AX@A[:, :3], AX@(A[:, 3]*1000-O), bool(re.match('rotor|pitch|blade', f)), ctr, rb))
    return out
def sample(T, h=8.):       # points on triangles, no farther apart than h
    e = np.linalg.norm(np.roll(T, -1, 1)-T, axis=2); k = e.argmax(1); i = np.arange(len(T)); a, b, d = T[i, k], T[i, (k+1) % 3], T[i, (k+2) % 3]; L = e[i, k]
    H = np.linalg.norm(np.cross(b-a, d-a), axis=1)/np.maximum(L, 1e-9); ns, nt = np.ceil(L/h).astype(int)+1, np.ceil(H/h*1.2).astype(int)+1; n = ns*nt
    j = np.repeat(i, n); w = np.arange(n.sum())-np.repeat(np.cumsum(n)-n, n); u, t = (w % ns[j])/np.maximum(ns[j]-1, 1), (w//ns[j])/np.maximum(nt[j]-1, 1)
    return a[j]*((1-u)*(1-t))[:, None]+b[j]*(u*(1-t))[:, None]+d[j]*t[:, None]
def main():
    ALL = load_all(); res = []; bad = 0
    B = next(q for q in ALL if q[1] == 'pitch_web_rim' and q[7][2] > 0 and abs(q[7][1]) < 50); Rb, ob = B[4], B[5]                    # frame of blade axis 1, blade up
    print(f'{len(ALL)} pieces in the hub, the bore and round them', flush=True)
    for k in BOSS:
        Q = rx(180-120*k+LEAN); D = rx(180+LEAN); yr = -ZR*math.sin(math.radians(LEAN)); RB, OB = D@Rb, D@ob; toB = lambda W: (W-OB)@RB; frB = lambda p: RB@np.asarray(p, float)+OB
        P = [(m, n, V, F, Q@A if rot else A, Q@t if rot else t, Q@ctr if rot else ctr, rb) for m, n, V, F, A, t, rot, ctr, rb in ALL]
        ctrB = {id(p): toB(p[6]) for p in P}; near = lambda p, y: abs(ctrB[id(p)][0]+1914) < 420 and abs(ctrB[id(p)][1]-y) < 420 and -2500 < ctrB[id(p)][2] < 0
        for side in (1, -1):
            y0 = side*1105.; x0 = -1914.; mine = [p for p in P if p[0] == 'hub' and LOAD.match(p[1]) and near(p, y0)]; fl = [p for p in mine if p[1] == 'pitch_drive_flange']; assert len(fl) == 1, 'one gearbox expected'; x0, y0 = ctrB[id(fl[0])][:2]
            ids = {id(p) for p in mine} | {id(p) for p in P if p[0] == 'hub' and ((OFF.match(p[1]) and (near(p, y0) or 'hose' in p[1] and ctrB[id(p)][2] < 0 and abs(ctrB[id(p)][2]) < 1500 and np.hypot(*ctrB[id(p)][:2]) < 2600)) or p[1] in TOOL or (p[1] in JIB and np.hypot(*ctrB[id(p)][:2]) < 3500 and -3700 < ctrB[id(p)][2] < -3000) or (CABLE.match(p[1]) and ctrB[id(p)][2] < 0 and near(p, y0) or CABLE.match(p[1]) and abs(ctrB[id(p)][2]+2200) < 500 and abs(ctrB[id(p)][1]-side*1600) < 500))}
            # how wide the gearbox is at each height (z of the blade axis), pinion apart
            zz = np.arange(-1950, 0, 4.); wide = np.zeros(len(zz)); pin = np.zeros(len(zz)); W0 = []
            for p in mine:
                S = toB(sample((p[2][p[3]])@p[4].T+p[5], 6)); i = np.clip(((S[:, 2]+1950)/4).astype(int), 0, len(zz)-1); np.maximum.at(pin if p[1] in ('pitch_pinion',) else wide, i, np.hypot(S[:, 0]-x0, S[:, 1]-y0))
            wide[(zz >= -1720) & (zz < -1700)] = np.maximum(wide[(zz >= -1720) & (zz < -1700)], 200); y_ = (zz >= -1890) & (zz < -1720); wide[y_] = np.maximum(wide[y_], 126.5)                                # the yoke
            u1 = -1950.; pad = 160; nr = 130                         # map of the distance to the body: height by radius, 4 mm cells
            def dmap(w): g = np.zeros((len(zz)+2*pad, nr), bool); g[pad:-pad] = np.arange(nr)[None]*4+2 < w[:, None]; gg = np.concatenate([g[:, ::-1], g], 1); return ((distance_transform_edt(~gg)-distance_transform_edt(gg))*4)[:, nr:]
            both = np.maximum(wide, pin); MB, MW = dmap(both), dmap(wide); rim = both.copy(); q_ = (zz > -888) & (zz < -806); rim[q_] = np.minimum(rim[q_], 250-FIT['off']); MR = dmap(rim); com = -940.; hook = -1850.
            # ---- the way: (place of the centre of mass, direction from pinion to motor, chains as (hook, top))
            e = RB@np.array([0, 0, -1.]); eye = lambda a: frB([COL+RA*math.cos(a), RA*math.sin(a), ZE]); a0 = math.atan2(y0, x0-COL)
            seat = frB([x0, y0, com]); arm = hook-com                      # arm < 0 : the hook lies |arm| towards the motor
            hk = lambda C, d: C-d*arm; legs = collections.OrderedDict()
            def turn(d0, d1, t): w = math.acos(np.clip(d0@d1, -1, 1)); return d0 if w < 1e-6 else (math.sin((1-t)*w)*d0+math.sin(t*w)*d1)/math.sin(w)
            def path(C0, d0, C1, d1): n = max(2, int(math.ceil((np.linalg.norm(C1-C0)+950*math.acos(np.clip(d0@d1, -1, 1)))/STEP))+1); return [(C0+(C1-C0)*t, turn(d0, d1, t)) for t in np.linspace(0, 1, n)]
            lift = hook-(ZE+SHORT*(U@e))                                # until the hoist is drawn together
            legs['1 lift'] = path(seat, e, seat+e*lift, e); H = eye(a0)-U*(SHORT+DROP); legs['2 hang'] = path(seat+e*lift, e, H+U*arm, U)
            n = int(abs(a0)*1500/STEP)+2; legs['3 swing'] = [(eye(a)-U*(SHORT+DROP)+U*arm, U) for a in np.linspace(a0, 0, n)]; C3 = legs['3 swing'][-1][0]
            C4 = C3+RB@np.array([100., 0, 0]); legs['4 hand'] = path(C3, U, C4, U); C5 = np.array([900., 0, -700]); lev = np.array([-1., 0, 0]); r_ = both.max(); zs = -890+35+r_+1
            legs['5 level'] = path(C4, U, C4+U*300, U)+path(C4+U*300, U, C5, U)+path(C5, U, C5, lev); ys = yr*zs/(ZR*math.cos(math.radians(LEAN))); C6 = np.array([900., ys, zs]); legs['6 lower'] = path(C5, lev, C6, lev); legs['7 bore'] = path(C6, lev, np.array([4300., ys, zs]), lev)+path(np.array([4300., ys, zs]), lev, np.array([5300., 0, zs]), lev)+path(np.array([5300., 0, zs]), lev, np.array([6300., 0, zs]), lev)
            def out(x):                                                 # the sledge stands on two bearers, the gearbox lies along the line through them
                f = lambda x: np.interp(x, [0, FLOOR[0]-500, FLOOR[0], FLOOR[0]+3000], [-890, -890, FLOOR[1], FLOOR[1]+3000*math.tan(math.radians(6))]); a, b = np.array([x-450, 0, f(x-450)]), np.array([x+450, 0, f(x+450)]); w = (b-a)/np.linalg.norm(b-a); return (a+b)/2+np.array([-w[2], 0, w[0]])*(35+r_+1), -w
            legs['8 out'] = [out(x) for x in np.arange(6300., 8341, STEP)]
            # only what lies near the way is sampled: beads along the gearbox, the chains and the turn of the jib
            bead = [C-d*q for w_ in legs.values() for C, d in w_[::max(1, int(120/STEP))] for q in (-900, -600, -300, 0, 300, 600, 900)]+[hk(C, d)+U*q for n_, w_ in legs.items() if n_[0] in '4567' for C, d in w_[::max(1, int(200/STEP))] for q in range(0, 2600, 250)]+[C+d*160+U*q for C, d in legs['7 bore'][::max(1, int(200/STEP))] for q in range(0, 2000, 250)]
            bead += [frB([COL+q*math.cos(a), q*math.sin(a), ZE-80]) for q in (300, 700, 1100) for a in np.arange(0, 6.3, .2)]; tree = cKDTree(np.array(bead)); FAR = 520.
            env = [p for p in P if id(p) not in ids]; dd = tree.query(np.array([p[6] for p in env]))[0]; env = [p for p, q in zip(env, dd) if q < p[7]+FAR]; pts, own = [], []
            for n_, p in enumerate(env):
                W = p[2][p[3]]@p[4].T+p[5]
                for _ in range(12):                                   # large triangles are halved until those far away can be left out
                    m = W.mean(1); rt = np.linalg.norm(W-m[:, None], axis=2).max(1); q = tree.query(m, distance_upper_bound=float(rt.max()+FAR+1))[0] < rt+FAR; W, rt = W[q], rt[q]; big = rt > 300
                    if not big.any(): break
                    T = W[big]; e_ = np.linalg.norm(np.roll(T, -1, 1)-T, axis=2).argmax(1); r_i = np.arange(len(T)); a, b, d_ = T[r_i, e_], T[r_i, (e_+1) % 3], T[r_i, (e_+2) % 3]; m = (a+b)/2; W = np.concatenate([W[~big], np.stack([a, m, d_], 1), np.stack([m, b, d_], 1)])
                if len(W): S = sample(W); S = S[np.unique(np.round(S/6).astype(np.int64)@np.array([1, 100003, 100003**2]), return_index=True)[1]]; pts.append(S.astype(np.float32)); own.append(np.full(len(S), n_, np.int32))
            pts, own = np.concatenate(pts), np.concatenate(own); tooth = np.array([p[1] in ('pitch_gear_tooth', 'pitch_grease_film') for p in env]); seat_ = np.array([p[1] == 'pitch_drive_carrier' for p in env])
            print(f'-- boss {k+1}, lean {LEAN:g}, drive at y {side*1105:+d}: centre of mass at z {com:.0f} of the blade axis, widest {2*r_:.0f} mm, lift {lift:.0f} mm; {len(pts)/1e6:.1f} million points of {len(env)} pieces', flush=True); row = dict(boss=k+1, lean_deg=LEAN, side=side, lift_mm=round(lift), legs={})
            for name, way in legs.items():
                C = np.array([q[0] for q in way]); lo, hi = C.min(0)-1250, C.max(0)+1250; sel = ((pts > lo) & (pts < hi)).all(1); S, o = pts[sel], own[sel]; best = {}; stop = None
                T = tooth[o]; K_ = seat_[o]; W_ = toB(S[K_]); K_[K_] = (np.abs(np.hypot(W_[:, 0]-x0, W_[:, 1]-y0)-FIT['radius']) < 2) & (W_[:, 2] > FIT['z'][0]-1) & (W_[:, 2] < FIT['z'][1]+1)
                for ci, (Cm, d) in enumerate(way):
                    if name == '1 lift' and ci == 0: continue          # in its seat the flange lies on the plate; crew/fit.py tests that place
                    v = S-Cm.astype(np.float32); u = v@d.astype(np.float32); q = np.abs(u) < 1300; v, u, oo, tt, kk = v[q], u[q], o[q], T[q], K_[q]; rr = np.sqrt(np.maximum(0, (v*v).sum(1)-u*u)); z = com-u; q = rr < 515; rr, z, oo, tt, kk = rr[q], z[q], oo[q], tt[q], kk[q]
                    iz = ((z-u1)/4).astype(int)+pad; q = (iz >= 0) & (iz < len(zz)+2*pad); iz, rr, oo, tt, kk = iz[q], (rr[q]/4).astype(int), oo[q], tt[q], kk[q]; g = MB[iz, rr]
                    if name == '1 lift': g = np.where(tt, MW[iz, rr], g)          # the pinion slides along the flanks of the ring, same section all the way
                    if name == '1 lift': g = np.where(kk, MR[iz, rr], g)          # the rim of the gearbox leaves its close fit in the carrier (radius 250 in 250.2): against the carrier it is taken 8 smaller, all else in full
                    if name == '7 bore' and stop: continue
                    if len(g):
                        for w in np.unique(oo[g < 60]):
                            m = g[oo == w].min(); nm = env[w][0]+'.'+env[w][1]
                            if m < best.get(nm, (1e9,))[0]: best[nm] = (float(m), ci, Cm.round().tolist())
                # chains
                for Cm, d in way[::max(1, int(40/STEP))]+way[-1:]:
                    ch = []
                    if name in ('1 lift',): ch = [(hk(Cm, d), eye(a0))]
                    elif name == '4 hand' or name[0] == '5': ch = [(hk(Cm, d), None)]
                    if name[0] in '567' and abs(d@U) < .9: ch = [(hk(Cm, d), None)]+([(Cm-d*160, None)] if Cm[0] < 3300 else [])
                    if name[0] == '7' and Cm[0] > 4200: ch = []
                    for h0, t0 in ch:
                        rail_ = t0 is None; off = 390. if rail_ and len(ch) == 2 and h0 is ch[1][0] else 150.; h0 = h0 if rail_ else h0+U*150          # off: from the axis of the load, or its yoke, to the hook, along the pull
                        t0 = np.array([(h0+U*(ZR-h0[2])/U[2])[0], yr, ZR*math.cos(math.radians(LEAN))]) if rail_ else t0; L = np.linalg.norm(t0-h0); h0 = h0+(t0-h0)/L*off if rail_ else h0; L = np.linalg.norm(t0-h0)
                        if L < 50: continue
                        w = (t0-h0)/L; v = S-h0.astype(np.float32); u = np.clip(v@w.astype(np.float32), 0, L-120 if rail_ else L-60); g = np.linalg.norm(v-u[:, None]*w.astype(np.float32), axis=1)-20
                        if not len(g): continue
                        i = g.argmin(); nm = 'chain at '+env[o[i]][0]+'.'+env[o[i]][1]
                        if g[i] < min(60, best.get(nm, (1e9,))[0]): best[nm] = (float(g[i]), -1, Cm.round().tolist())
                hit = sorted((v[0], n, v[2]) for n, v in best.items() if v[0] <= 0); free = sorted((v[0], n, v[2]) for n, v in best.items() if v[0] > 0)[:3]
                print(f'   {name:8s} {len(way):4d} steps: '+(f'STRIKES {len(hit)}: '+', '.join(f'{n} ({-g:.0f} mm at {p})' for g, n, p in hit[:14]) if hit else 'free')+'; nearest: '+(', '.join(f'{n} {g:.0f} mm' for g, n, p in free) or 'more than 60 mm'), flush=True); bad += len(hit)
                row['legs'][name] = dict(free_mm=0 if hit else round(free[0][0]) if free else 60, nearest=free[0][1] if free else 'more than 60 mm', strikes=[n for g, n, p in hit])
            # the arm of the jib, turning
            v = (pts-OB.astype(np.float32))@RB.astype(np.float32); ra_ = np.hypot(v[:, 0]-COL, v[:, 1]); q = (ra_ < 1250) & (ra_ > 100) & (v[:, 2] > ZE-190) & (v[:, 2] < ZE+80); az = np.degrees(np.arctan2(v[:, 1], v[:, 0]-COL))*side; q &= (az > -20) | (az < -160); H = sorted({env[w][0]+'.'+env[w][1] for w in np.unique(own[q])}); print('   jib arm  '+('STRIKES '+', '.join(H) if H else 'free over its whole turn'), flush=True); bad += len(H); row['jib_arm_strikes'] = H
            hz = lambda leg, i=-1: hk(*legs[leg][i])[2]; row['hook_above_axis_mm'] = {'taken over from the jib': round(hz('4 hand')), 'laid level': round(hz('5 level')), 'in the bore': round(hz('6 lower'))}; row['rail_chain_longest_mm'] = round((ZR-hz('4 hand'))/U[2]); row['jib_chain_longest_mm'] = round(SHORT+lift); print('   hooks above the shaft axis:', row['hook_above_axis_mm'], 'longest chain', row['jib_chain_longest_mm'], 'at the jib,', row['rail_chain_longest_mm'], 'at the rail', flush=True); res.append(row)
    print(f"let off: {FIT['rim']} in {FIT['hole']}, {FIT['off']:.0f} mm, in the hole of radius {FIT['radius']} between z {FIT['z'][0]:.0f} and {FIT['z'][1]:.0f} of the blade axis, leg 1 only; everything else in full"); print(('STRUCK: %d' % bad) if bad else f'free all the way, {len(res)} gearboxes')
    if opt.get('write'): (HERE/('gearbox.json' if opt['write'] == '1' else opt['write'])).write_text(json.dumps(dict(about='crew/checks/gearbox.py: a pitch gearbox moved from its seat out of the bore onto yaw.nose_walkway past all closed solids; free_mm is the least room on each leg, cut off at 60', struck=bad, drives=res), indent=1))
    return bool(bad)
if __name__ == '__main__': sys.exit(main())
