"""Quick look without blender and without a place in the queue: one thread, a few seconds, 300 MB. python ~/scratch/crew/quick.py OUT.png FOLDER[,FOLDER2] AZ EL DIST [TX TY TZ] [WIDTH 900] [clip=NEAR] [only=a,b] [hide=a,b] [box=x0,x1,y0,y1,z0,z1] [lens=50]
Several views in one job: put // between them, each with its own full arguments. Same arguments as crew/preview.py: metres, world (hub centre -12.031 0 150; nacelle floor z 145.716). Sun with shadows, sky light, dark corners; colours of coats.json."""
import os, sys; [os.environ.setdefault(k, '1') for k in ('NUMBA_NUM_THREADS', 'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS')]; os.nice(5)
import json, math, pathlib, numpy as np, numba as nb
from PIL import Image
CREW = pathlib.Path(os.path.expanduser('~/machine/crew'))
@nb.njit(cache=True)
def raster(V, F, C, zb, ib, persp, near):
    """V: x, y in pixels, depth. writes nearest triangle's running number"""
    H, W = zb.shape; base = C
    for t in range(len(F)):
        a, b, c = V[F[t, 0]], V[F[t, 1]], V[F[t, 2]]
        if persp and (a[2] < near or b[2] < near or c[2] < near): continue
        x0 = max(int(min(a[0], b[0], c[0])), 0); x1 = min(int(max(a[0], b[0], c[0]))+1, W-1); y0 = max(int(min(a[1], b[1], c[1])), 0); y1 = min(int(max(a[1], b[1], c[1]))+1, H-1)
        if x0 > x1 or y0 > y1: continue
        d = (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(d) < 1e-9: continue
        za, zb_, zc = (1/a[2], 1/b[2], 1/c[2]) if persp else (a[2], b[2], c[2])
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                px, py = x+.5, y+.5; u = ((px-a[0])*(c[1]-a[1])-(c[0]-a[0])*(py-a[1]))/d; v = ((b[0]-a[0])*(py-a[1])-(px-a[0])*(b[1]-a[1]))/d
                if u < 0 or v < 0 or u+v > 1: continue
                z = za+u*(zb_-za)+v*(zc-za)
                if persp: z = 1/z
                if z < zb[y, x]: zb[y, x] = z; ib[y, x] = base+t
@nb.njit(cache=True)
def light(zb, ib, N, col, met, R, U, Fw, E, f, S, sm, A, lo, sc, bias):
    H, W = zb.shape; out = np.zeros((H, W, 3), np.float32); n_ = sm.shape[0]
    for y in range(H):
        for x in range(W):
            i = ib[y, x]
            if i < 0:
                out[y, x, 0] = .4+.2*y/H; out[y, x, 1] = .46+.16*y/H; out[y, x, 2] = .53+.12*y/H; continue
            z = zb[y, x]; d = Fw+R*((x+.5-W/2)/f)-U*((y+.5-H/2)/f); p = E+d*z; n = N[i].copy(); d = d/math.sqrt(d[0]**2+d[1]**2+d[2]**2)
            if n[0]*d[0]+n[1]*d[1]+n[2]*d[2] > 0: n = -n
            q = A@(p+n*bias); u, v = (q[0]-lo[0])*sc, (q[1]-lo[1])*sc; vis = 0.
            for a in range(-1, 2):
                for b in range(-1, 2):
                    k, l = int(v)+a, int(u)+b
                    if not (0 <= k < n_ and 0 <= l < n_) or sm[k, l] > q[2]-bias: vis += 1.
            vis /= 9; dif = max(0., n[0]*S[0]+n[1]*S[1]+n[2]*S[2]); occ = 0.; m = 0
            for a in range(10):
                for r_ in (1., 2.7):
                    t = a*.6283+r_; rr = r_*max(3., min(40., .12*f/z)); k, l = int(y+rr*math.sin(t)), int(x+rr*math.cos(t)); m += 1
                    if 0 <= k < H and 0 <= l < W and ib[k, l] >= 0:
                        e = E+(Fw+R*((l+.5-W/2)/f)-U*((k+.5-H/2)/f))*zb[k, l]-p; g = math.sqrt(e[0]**2+e[1]**2+e[2]**2)+1e-6; c = (e[0]*n[0]+e[1]*n[1]+e[2]*n[2])/g
                        if c > .1: occ += c/(1+(g/.35)**2)
            ao = max(.15, 1-3*occ/m); dn = d[0]*n[0]+d[1]*n[1]+d[2]*n[2]; r = d-2*dn*n; sp = max(0., r[0]*S[0]+r[1]*S[1]+r[2]*S[2]); sky = .5+.5*n[2]; env = .25+.75*max(0., .5+.5*r[2])**1.5
            for j in range(3): out[y, x, j] = col[i, j]*(2.4*dif*vis*(1-.4*met[i])+(.35+.55*sky)*ao*(1-.45*met[i]))+met[i]*col[i, j]*env*ao*.9+(.04+.5*met[i]*col[i, j])*vis*sp**24
    return out
def main(a):
    kw = dict(x.split('=') for x in a if '=' in x); a = [x for x in a if '=' not in x]; out, D = a[0], a[1].split(','); az, el, dist = map(float, a[2:5]); T = np.array(list(map(float, a[5:8])) or [-6, 0, 149.6]); W = int(a[8]) if len(a) > 8 else 900; ss = 2; w = W*ss; h = int(W*.66)*ss
    only = tuple(kw['only'].split(',')) if 'only' in kw else (); hide = tuple(kw['hide'].split(',')) if 'hide' in kw else (); bx = list(map(float, kw['box'].split(','))) if 'box' in kw else None
    CO = json.loads((CREW/'coats.json').read_text()); Vs, Fs, cs, ms = [], [], [], []; nt = 0; n = 0; pcs = 0
    A_, E_ = math.radians(az), math.radians(el); k = np.array([math.cos(A_)*math.cos(E_), math.sin(A_)*math.cos(E_), math.sin(E_)]); eye = T+dist*k; Fw = -k; R = np.cross(Fw, [0, 0, 1.]); R /= np.linalg.norm(R); U = np.cross(R, Fw); f = w*float(kw.get('lens', 50))/36; near = float(kw.get('clip', max(.05, dist*.02)))
    for d in map(pathlib.Path, D):
        for r in json.loads((d/'parts.json').read_text()):
            if only and not r['name'].startswith(only) or hide and r['name'].startswith(hide): continue
            z = np.load(d/(r['name']+'.npz')); V, F, c = z['V'].astype(np.float32), z['F'], z['cut']; cc, me, ro = CO.get(r['material'], ((.5, .5, .5), 0, .5)); cc = r.get('colour') or cc; fc = np.tile(np.array(cc, np.float32), (len(F), 1)); fc[c == 1] = (.6, .05, .02); fm = np.where(c == 1, 0, me*.9).astype(np.float32); ra = np.linalg.norm(V, axis=1).max()
            for m in r['matrices']:
                m = np.array(m, np.float32)
                if bx and not all(bx[2*i] <= m[i, 3] <= bx[2*i+1] for i in range(3)): continue
                p = m[:3, 3].astype(float)-eye; zz = p@Fw
                if zz < -ra or abs(p@R)-ra > max(zz+ra, 0)*.5*w/f*1.6+ra or abs(p@U)-ra > max(zz+ra, 0)*.5*h/f*1.8+ra: continue
                if ra*f/max(zz-ra, .05) < 1.2: continue                 # smaller than a pixel or so
                nt += len(F)
                if nt > 9e6: print('too much for one look (9 million triangles, 4 GB): box=, only= or a smaller view'); sys.exit(1)
                Vs.append(V@m[:3, :3].T+m[:3, 3]); Fs.append(F+n); cs.append(fc); ms.append(fm); n += len(V); pcs += 1
    V, F, col, met = np.vstack(Vs), np.vstack(Fs), np.vstack(cs), np.concatenate(ms); print(pcs, 'objects', len(F), 'triangles'); X = (V-eye.astype(np.float32)); zz = X@Fw.astype(np.float32); P = np.stack([w/2+f*(X@R.astype(np.float32))/np.maximum(zz, 1e-3), h/2-f*(X@U.astype(np.float32))/np.maximum(zz, 1e-3), zz], 1).astype(np.float64)
    zb = np.full((h, w), 1e9); ib = np.full((h, w), -1, np.int32); raster(P, F, 0, zb, ib, True, near)
    t = V[F].astype(np.float64); N = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    b = math.radians(az+55); S = np.array([math.cos(b)*.62, math.sin(b)*.62, .78]); S /= np.linalg.norm(S); r1 = np.cross(S, [0, 0, 1.]); r1 /= np.linalg.norm(r1); A = np.array([r1, np.cross(S, r1), -S]); g = 2400; L = V@A.T.astype(np.float32); vis = zb < 1e8; yy, xx = np.nonzero(vis); yy, xx = yy[::7], xx[::7]; pt = eye+(Fw+((xx+.5-w/2)/f)[:, None]*R-((yy+.5-h/2)/f)[:, None]*U)*zb[yy, xx][:, None]; q = pt@A.T; lo = q.min(0)-.3; sc = g/(max(np.ptp(q[:, 0]), np.ptp(q[:, 1]))+.6)
    sm = np.full((g, g), 1e9); ii = np.full((g, g), -1, np.int32); raster(np.stack([(L[:, 0]-lo[0])*sc, (L[:, 1]-lo[1])*sc, L[:, 2]], 1).astype(np.float64), F, 0, sm, ii, False, 0.)
    im = light(zb, ib, N, col.astype(np.float64), met.astype(np.float64), R, U, Fw, eye, f, S, sm, A.astype(np.float64), lo, float(sc), float(2.5/sc)); im = im.reshape(h//ss, ss, w//ss, ss, 3).mean((1, 3)); im = im*.62; im = im/(1+.35*im); Image.fromarray((np.clip(im, 0, 1)**(1/2.2)*255).astype(np.uint8)).save(out)
jobs = [[]]
for x in sys.argv[1:]:
    if x == '//': jobs.append([])
    else: jobs[-1].append(x)
if len(jobs) == 1: main(jobs[0])
else:
    for q in jobs:
        try: main(q)
        except (Exception, SystemExit) as e: print('view failed:', q[0] if q else '', e)
