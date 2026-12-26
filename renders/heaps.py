"""Fair-weather heaps for renders/sky.py: each cloud is grown, not painted. Towers stand on a flat base, every head carries smaller heads, those carry smaller ones, down to
some twenty metres; the finest knobs come from the material. The grid holds the distance to the surface (0 = 60 m outside, 1 = 60 m inside), written as OpenVDB with Blender's own library.
Runs inside Blender. Lengths here are metres, the sky's scene has 100 m to the unit."""
import bpy, math, pathlib, numpy as np
WIDE = 60.
KINDS_ = (('big', 1000., 1000., 0.), ('tower', 620., 980., 0.), ('broad', 1150., 620., 0.), ('mid', 560., 460., 0.), ('mid2', 640., 380., .25), ('small', 260., 190., .1), ('small2', 210., 120., .4), ('old', 480., 170., 1.), ('old2', 330., 110., 1.), ('bank', 1700., 760., .1))      # name, half width, height, age: 0 still growing, 1 falling apart
def soft_noise(rng, shape, cell):
    """smooth noise about 0, its lumps `cell` voxels wide"""
    from numpy import interp
    n = [int(s/cell)+3 for s in shape]; a = rng.normal(size=n).astype(np.float32)
    for ax, s in enumerate(shape):
        t = np.arange(s)/cell+.5; i = t.astype(int); f = t-i; f = (f*f*(3-2*f)).astype(np.float32); sh = [1, 1, 1]; sh[ax] = s; f = f.reshape(sh); a = np.take(a, i, ax)*(1-f)+np.take(a, i+1, ax)*f
    return a
def grow(seed, R, H, age, v):
    """distance field of one heap in metres, positive inside, and the lower corner of its grid"""
    rng = np.random.default_rng(seed); B = []; n = int(5+R/110); squash = rng.uniform(.55, .8); lead = rng.uniform(-.35, .35, 2)*R
    for _ in range(n):                                   # towers: the tallest near the middle of growth, low shoulders round it
        a, q = rng.uniform(0, 2*np.pi), rng.uniform(0, 1)**.6; x, y = q*R*.78*math.cos(a), q*R*.78*squash*math.sin(a); far = min(1., math.hypot(x-lead[0], y-lead[1])/R); h = H*max(.16, (1-far**1.3))*rng.uniform(.6, 1.); r = min(rng.uniform(.17, .30)*R, .62*h+40.); z = .15*r
        while z < max(h-r, .2*r): s = 1-.42*z/H; B.append((x, y, z, r*s, 0)); x += rng.normal(0, .16*r); y += rng.normal(0, .16*r); z += r*rng.uniform(.5, .8)
    out = list(B)
    for lev, k in ((1, 13), (2, 11), (3, 9)):
        C = []
        for x, y, z, r, _ in B:
            if r < 2.6*v*2: continue
            m = rng.poisson(k); u = rng.uniform(-.25, 1., m); a = rng.uniform(0, 2*np.pi, m); s = np.sqrt(1-np.clip(u, -1, 1)**2); q = r*np.clip(rng.lognormal(math.log(.34), .38, m), .15, .7); C += [(x+r*.88*c1, y+r*.88*c2, z+r*.88*c3, q_, lev) for c1, c2, c3, q_ in zip(s*np.cos(a), s*np.sin(a), u, q)]
        out += C; B = C
    S = np.array(out); lo = (S[:, :3]-S[:, 3:4]).min(0)-WIDE-v; hi = (S[:, :3]+S[:, 3:4]).max(0)+WIDE+v; lo[2] = -WIDE-v; N = np.ceil((hi-lo)/v).astype(int); f = np.full(N, -WIDE, np.float32)
    for x, y, z, r, _ in out:
        c = (np.array([x, y, z])-lo)/v; q = (r+WIDE)/v; i0 = np.maximum(0, np.floor(c-q).astype(int)); i1 = np.minimum(N, np.ceil(c+q).astype(int)+1)
        if (i1 <= i0).any(): continue
        g = [((np.arange(a, b)-w)*v)**2 for a, b, w in zip(i0, i1, c)]; d = r-np.sqrt(g[0][:, None, None]+g[1][None, :, None]+g[2][None, None, :]); w = f[i0[0]:i1[0], i0[1]:i1[1], i0[2]:i1[2]]; np.maximum(w, d.astype(np.float32), out=w)
    f = stirred(rng, f, v, .6 if age else 1.)
    zz = (lo[2]+np.arange(N[2])*v).astype(np.float32)[None, None, :]; base = 22.*soft_noise(rng, (N[0], N[1], 1), 260/v)+14.*soft_noise(rng, (N[0], N[1], 1), 110/v)+9.*soft_noise(rng, (N[0], N[1], 1), 45/v); f = np.minimum(f, zz-base)      # condensation level: one height for all, hardly uneven
    if age: f = f-age*np.maximum(0., 34.+70.*soft_noise(rng, N, 230/v)+45.*soft_noise(rng, N, 90/v))      # it dries from outside: holes, rags
    return np.clip(whole(f)/WIDE*.5+.5, 0, 1), lo
def stirred(rng, f, v, much=1.):
    """air stirs the balls out of their round shape: every place takes the cloud from some way beside it, large eddies far, small ones less; then the dry air eats tongues into it"""
    N = f.shape; at = [np.arange(n, dtype=np.float32).reshape([-1 if i == j else 1 for j in range(3)]) for i, n in enumerate(N)]; q = []
    for ax in range(3):
        d = sum(a*soft_noise(rng, N, max(1.6, L/v)) for L, a in ((420., 62.), (190., 40.), (90., 24.), (42., 12.), (21., 6.)))*much*(.6 if ax == 2 else 1.)/v; q.append(np.clip(at[ax]+d, 0, N[ax]-1.001)); del d
    i = [a.astype(np.int32) for a in q]; w = [a-b for a, b in zip(q, i)]; out = np.zeros(N, np.float32)
    for c in range(8): b = [c & 1, c >> 1 & 1, c >> 2 & 1]; out += f[i[0]+b[0], i[1]+b[1], i[2]+b[2]]*np.prod([w[k] if b[k] else 1-w[k] for k in range(3)], axis=0)
    e = sum(a*soft_noise(rng, N, max(1.6, L/v)) for L, a in ((160., 15.), (75., 12.), (36., 9.), (18., 6.))); return out-np.maximum(0., 4.+e)*much
def whole(f):
    """leaves out the puffs that hang beside the cloud, joined to it by nothing"""
    m = f > -14.; k = np.zeros_like(m); s = np.unravel_index(int(np.argmax(np.where(np.arange(f.shape[2]) < f.shape[2]//2, f, -99.))), f.shape); k[s] = True; n = 0
    while True:                                          # grows from the thickest place through all that hangs together
        for _ in range(12):
            g = k.copy()
            for ax in range(3): a = [slice(None)]*3; b = [slice(None)]*3; a[ax] = slice(1, None); b[ax] = slice(None, -1); g[tuple(a)] |= k[tuple(b)]; g[tuple(b)] |= k[tuple(a)]
            k = g & m
        c = int(k.sum())
        if c == n: break
        n = c
    far = k.copy()
    for _ in range(3):
        g = far.copy()
        for ax in range(3): a = [slice(None)]*3; b = [slice(None)]*3; a[ax] = slice(1, None); b[ax] = slice(None, -1); g[tuple(a)] |= far[tuple(b)]; g[tuple(b)] |= far[tuple(a)]
        far = g
    return np.where(far, f, -WIDE)
def library(folder):
    import pyopenvdb as vdb; folder = pathlib.Path(folder); folder.mkdir(parents=True, exist_ok=True); L = {}
    for i, (name, R, H, age) in enumerate(KINDS_):
        p = folder/f'heap-{name}.vdb'; v = max(5., R/110.)
        if not p.exists(): f, lo = grow(70+i, R, H, age, v); g = vdb.FloatGrid(0.); g.copyFromArray(f, tolerance=1e-3); g.name = 'inside'; T = vdb.createLinearTransform(voxelSize=v/100.); T.translate(tuple(lo/100.)); g.transform = T; vdb.write(str(p), grids=[g]); print('heap', name, f.shape, 'filled %.2f' % (f > .5).mean(), flush=True)
        L[name] = p
    return L
def field(w):
    """where they stand: (kind, x, y, turn, scale) in metres. Those the main picture looks at are put there one by one, w['set'] = (kind, azimuth, distance, scale, turn); the rest of the sky is strewn: groups, few large, many small"""
    out = [(k, d*math.cos(math.radians(a)), d*math.sin(math.radians(a)), math.radians(t), s) for k, a, d, s, t in w['set']]; rng = np.random.default_rng(int(w['seed'])); a0, a1, near = w['clear']; names = [k[0] for k in KINDS_]; p = np.array([.05, .05, .07, .12, .14, .19, .16, .10, .08, .04])
    for _ in range(int(w['groups'])):
        d = math.sqrt(rng.uniform(5.**2, 95.**2))*1e3; a = rng.uniform(0, 360); m = 1+rng.poisson(3.2); wide = rng.uniform(1.5, 5.)*1e3; big = rng.lognormal(0., .28)
        for _ in range(m):
            x, y = d*math.cos(math.radians(a))+rng.normal(0, wide), d*math.sin(math.radians(a))+rng.normal(0, wide*.6); q = math.hypot(x, y); b = math.degrees(math.atan2(y, x))
            if q < 3500 or a0-4 < b < a1+4 and q < near: continue
            out.append((str(rng.choice(names, p=p/p.sum())), x, y, rng.uniform(0, 6.28), float(np.clip(big*rng.lognormal(0., .22), .5, 1.7))))
    for i, (dt, ds) in w.get('turn', {}).items(): k, x, y, t, s = out[i]; out[i] = (k, x, y, t+dt, s*ds)      # one of the strewn heaps shows the main picture an ugly side
    return out
def place(w, folder):
    """volume objects with a slot for the material; returns them"""
    L = library(folder); D = {}; O = []
    for i, (k, x, y, t, s) in enumerate(field(w)):
        if k not in D: bpy.ops.object.volume_import(filepath=str(L[k])); o = bpy.context.object; D[k] = o.data; o.data.render.clipping = .004; bpy.data.objects.remove(o)
        o = bpy.data.objects.new(f'heap{i}', D[k]); o.location = (x/100, y/100, w['base']/100-(x*x+y*y)/(2*6371e3*1.17)/100); o.rotation_euler[2] = t; o.scale = (s, s, s); bpy.context.scene.collection.objects.link(o); O.append((o, k))
    print(len(O), 'heaps of', len(D), 'kinds'); return O, D
