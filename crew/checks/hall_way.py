"""Ways of large pieces into the hub on its bench in the hall, tried on the closed solids by exact cutting every STEP mm: crew/slot python crew/checks/hall_way.py [boss=1,2,3] [what=drive,plate] [step=10] [write=1]
The way is that of REMOVAL; putting in is the same line backwards. Directions are written in the frame of the solids (the world, blade 1 up).
  drive  the whole pitch drive (motor, brake, gearbox, pinion) out of its seat into the hub, over to the middle of the man-hole and out through it, past everything that stands in the hub before the blades are fitted
  plate  the pieces of the stiffening plate, last one first, each with its own ribs, before the bearing is on
write=1 writes crew/checks/drive_way.json. Ends with 1 if anything is struck."""
import sys, json, re, pathlib, math, collections
import numpy as np, manifold3d as m3
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import gearbox as g
opt = dict(x.split('=') for x in sys.argv[1:] if '=' in x); STEP = float(opt.get('step', 10)); HERE = pathlib.Path(__file__).resolve().parent
def solid(p):
    V, F = p[2], p[3]; key = p[1]
    if key not in CACHE:
        U, i = np.unique(np.round(V, 3), axis=0, return_inverse=True); f = i.reshape(-1)[F]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; M = m3.Manifold(m3.Mesh(U.astype(np.float32), f.astype(np.uint32)))
        CACHE[key] = M if M.status() == m3.Error.NoError and M.volume() > 0 else None
    M = CACHE[key]; return None if M is None else M.transform(np.c_[p[4], p[5]])
CACHE = {}
DRIVE = re.compile(r'pitch_(pinion\w*|drive_(nose\w*|shaft\w*|flange|sticker|label|eye)|gear_(?!tooth)\w+|brake(?!_cable)\w*|motor(?!_cable)\w*|encoder_motor|oil(?!_hose)\w*|end_vent)$')
GONE = re.compile(r'(spinner\w*|hub_trolley|hub_chain_hoist|hub_lift_yoke|hub_nose_cover|hub_hatch\w*|hub_cover\w*|hub_manhole_lid|pitch_grease_film|pitch_drive_flange_(bolt|washer|nut))$')
LATER = re.compile(r'(pitch_(web_(bolt|washer|strap\w*|rim)|ring\w*|ball\w*|seal\w*|hub_\w+|grease\w*|waste\w*|drive\w*|gear\w*|motor\w*|brake\w*|pinion\w*|lube\w*|lock\w*|encoder\w*|limit\w*|oil\w*|end\w*|scale|pointer)|hub_(manhole\w*|grating\w*|jib\w*|link\w*|anchor\w*|walk\w*|guard\w*|web_label)|lightning\w*)$')
def sweep(name, body, legs, env, boxes, end):
    """legs: (vector, length). body moves; all of env within its box is cut with it"""
    at = np.zeros(3); hit = {}; bb = np.array(body.bounding_box()); n = 0
    for d, L in legs:
        for t in np.linspace(0, L, max(2, int(math.ceil(L/STEP))+1))[1:]:
            q = at+d*t; lo, hi = bb[:3]+q, bb[3:]+q; B = None; n += 1
            for i in np.flatnonzero((boxes[:, 0] < hi).all(1) & (boxes[:, 1] > lo).all(1)):
                B = B or body.translate(q); M = solid(env[i])
                if M is None: hit.setdefault(env[i][1]+' (not closed, not tested)', [0, 0]); continue
                v = (B ^ M).volume()/1000
                if v > .5: h = hit.setdefault(env[i][1], [0, q.round().tolist()]); h[0] = max(h[0], round(v, 1))
        at = at+d*L
    print(f'{name}: {n} steps: '+('free' if not hit else 'STRIKES '+', '.join(f'{k} ({v[0]} cm3 at {v[1]})' for k, v in sorted(hit.items(), key=lambda q: -q[1][0])[:14])), flush=True); return not hit
def main():
    A = [p for p in g.load_all() if p[0] == 'hub']; out = {}; bad = 0; B = next(q for q in A if q[1] == 'pitch_web_rim' and q[7][2] > 0 and abs(q[7][1]) < 50); print(len(A), 'pieces', flush=True)
    bx = [(lambda W: (W.min(0), W.max(0)))(p[2]@p[4].T+p[5]) for p in A]
    for k in [int(b)-1 for b in opt.get('boss', '1,2,3').split(',')]:
        Q = g.rx(-120*k); R, o = Q@B[4], Q@B[5]; loc = [(p[7]-o)@R for p in A]; W = lambda v: R@np.array(v, float); near = [abs(l[2]+1100) < 1400 and math.hypot(l[0], l[1]) < 3000 for l in loc]
        world = lambda legs: [[round(float(x), 6) for x in g.AX.T@d]+[round(float(L), 1)] for d, L in legs]
        if 'drive' in opt.get('what', 'drive,plate'):
            for side in (1, -1):
                c0 = np.array([-1914., side*1105.]); mine = [i for i, p in enumerate(A) if near[i] and DRIVE.match(p[1]) and np.hypot(*(loc[i][:2]-c0)) < 420]; body = m3.Manifold.batch_boolean([M for i in mine if (M := solid(A[i])) is not None], m3.OpType.Add); S = set(mine)
                env = [i for i, p in enumerate(A) if i not in S and not GONE.match(p[1]) and not (re.match(r'pitch_(motor|brake)_cable|pitch_oil_hose|pitch_end_gland', p[1]) and near[i])]
                dep = float(opt.get('depth', 1010)); r = np.hypot(*c0); legs = [(W([0, 0, -1]), dep), (W([-c0[0]/r, -c0[1]/r, 0]), r), (W([0, 0, 1]), 3600.)]
                ok = sweep(f'boss {k+1} drive y {side*1105:+d}, {len(mine)} pieces', body, legs, [A[i] for i in env], np.array([bx[i] for i in env]), None); bad += not ok; L = world(legs); L[-1][3] = 0
                out[f'blade_{k+1} y{side*1105:+d}'] = dict(free=bool(ok), kinds=sorted({A[i][1] for i in mine}), way=L)
        if 'plate' in opt.get('what', 'drive,plate'):
            CUT = (52, 139.5, 260, 322); here = [i for i in range(len(A)) if near[i] and A[i][1].startswith('pitch_web_rib')]; left = {}
            for j in range(4):
                a0, a1 = CUT[j], (CUT+(412,))[j+1]; left[j] = [i for i in range(len(A)) if near[i] and A[i][1] == f'pitch_web_plate_{j+1}']+[i for i in here if (math.degrees(math.atan2(*(A[i][2]@A[i][4].T+A[i][5]-o).mean(0)@R[:, [1, 0]]))-a0) % 360 < a1-a0]
            allp = {i for v in left.values() for i in v}
            for j in [int(x)-1 for x in opt.get('order', '4,3,2,1').split(',')]:
                mine = left.pop(j); body = m3.Manifold.batch_boolean([solid(A[i]) for i in mine], m3.OpType.Add); a = math.radians((CUT[j]+(CUT+(412,))[j+1])/2); u = W([-math.cos(a), -math.sin(a), 0]); z = W([0, 0, 1]); rest = {i for v in left.values() for i in v}
                env = [i for i, p in enumerate(A) if not (i in allp and i not in rest) and not GONE.match(p[1]) and not (near[i] and LATER.match(p[1]))]
                legs = [(z, 32.), (u, 260.), (z, 130.), (u, 160.), (z, 1500.)]; ok = sweep(f'boss {k+1} plate {j+1}, {len(mine)} pieces', body, legs, [A[i] for i in env], np.array([bx[i] for i in env]), None); bad += not ok; L = world(legs); L[-1][3] = 0
                out[f'blade_{k+1} pitch_web_plate_{j+1}'] = dict(free=bool(ok), order_of_removal='4,3,2,1'.split(',').index(str(j+1))+1, way=L)
    if opt.get('write'): (HERE/'drive_way.json').write_text(json.dumps(dict(about='crew/checks/hall_way.py: ways of the whole pitch drives and of the pieces of the stiffening plate out of the hub on its bench; [dx, dy, dz, length] in the frame of the solids, in the order of removal, 0 = to the open', ways=out), indent=1)+'\n')
    return bool(bad)
if __name__ == '__main__': sys.exit(main())
