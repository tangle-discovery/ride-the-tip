"""Reduces the turning rotor to what a page, a film and Blender need: python turning_post.py WORK OUT
OUT/loads.json    thrust, torque and root bending of every blade at every step, with the blade's place in the turn (0 = up, 180 = in front of the tower), tower and nacelle loads
OUT/skin.npz      X [stations, points, 3] blade surface in the shaft's frame, blade 1 up; azimuth [frames] degrees; p [frames, 3 blades, cells along, cells round] pressure in Pa / 0.5 as int16; tau the same with 3 components, Pa / 0.002
OUT/vortex_NNN.npz  surface of constant Q in the world's frame: V float32 metres, F, w vorticity size at each point; OUT/cuts.npz  wind speed on the upright and the level plane"""
import json, math, pathlib, re, sys, numpy as np
from scipy.spatial import cKDTree
from post import faces, raw, match
def table(files):
    R = {}
    for f in sorted(files, key=lambda f: float(f.parent.name)):
        for l in open(f):
            if l[0] != '#': v = [float(x) for x in re.sub(r'[()]', ' ', l).split()]; R[v[0]] = v
    return np.array([R[k] for k in sorted(R)])
def ply(f):
    b = open(f, 'rb').read(); e = b.index(b'end_header')+11; h = b[:e].decode(); nv, nf = (int(re.search(fr'element {k} (\d+)', h)[1]) for k in ('vertex', 'face')); L = b[e:].decode().split('\n'); V = np.array([l.split() for l in L[:nv]], float) if nv else np.zeros((0, 3)); T = []
    for l in L[nv:nv+nf]: q = [int(x) for x in l.split()]; T += [(q[1], q[i], q[i+1]) for i in range(2, q[0])]
    return V, np.array(T, int).reshape(-1, 3), h
def main(work, out):
    W, O = pathlib.Path(work), pathlib.Path(out); O.mkdir(parents=True, exist_ok=True); C = json.load(open(W/'whole/case.json')); om, tilt, hub = C['omega'], math.radians(C['tilt_deg']), np.array(C['hub']); c, s = math.cos(tilt), math.sin(tilt); ax = np.array([c, 0, -s]); P = W/'whole/postProcessing'
    back = lambda q: np.stack([c*(q[..., 0]-hub[0])-s*(q[..., 2]-hub[2]), q[..., 1], s*(q[..., 0]-hub[0])+c*(q[..., 2]-hub[2])], -1)
    L = {}
    for n in ('blade1', 'blade2', 'blade3', 'tower', 'nacelle'):
        F, M = table((P/f'forces_{n}').glob('*/force.dat')), table((P/f'forces_{n}').glob('*/moment.dat')); L['time'] = F[:, 0].tolist(); f, m = F[:, 1:4], M[:, 1:4]
        if n[:5] == 'blade':
            b = int(n[5]); phi = math.radians(120)*(b-1)-om*F[:, 0]; fr, mr = f@np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), m@np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); L[n] = dict(azimuth=np.round(np.degrees(-phi) % 360, 3).tolist(), thrust=fr[:, 0].tolist(), torque=mr[:, 0].tolist(), out_of_plane_moment=(mr[:, 1]*np.cos(phi)-mr[:, 2]*np.sin(phi)).tolist())
        else: L[n] = dict(force=f.tolist(), moment_about_hub=m.tolist())
    json.dump(dict(case=C, **L), open(O/'loads.json', 'w')); X = np.load(W/'disc/skin.npz')['X']; S0, C0 = faces(X); sh = C0.shape[:2]; tree = cKDTree(C0.reshape(-1, 3)); T = sorted((P/'skin').glob('*'), key=lambda d: float(d.name)); A, pp, tt = [], [], []
    for d in T:
        t = float(d.name); row, tr = [], []
        for b in (1, 2, 3):
            a = raw(d/f'p_blade{b}.raw'); g = raw(d/f'wallShearStress_blade{b}.raw'); f = math.radians(120)*(b-1)-om*t; u = back(a[:, :3]); turn = lambda q: np.stack([q[..., 0], q[..., 1]*math.cos(f)-q[..., 2]*math.sin(f), q[..., 2]*math.cos(f)+q[..., 1]*math.sin(f)], -1); u = turn(u); at = match(tree, C0.reshape(-1, 3), u); v = np.zeros(len(at)); v[at] = a[:, 3]*C['rho']; row.append(v.reshape(sh)); q = turn(back(g[:, 3:]+hub)); w = np.zeros((len(at), 3)); w[at] = -q*C['rho']; tr.append(w.reshape(*sh, 3))
        A.append(math.degrees(om*t) % 360); pp.append(row); tt.append(tr)
    if T: np.savez_compressed(O/'skin.npz', X=X.astype('f4'), azimuth=np.array(A), p=np.clip(np.round(np.array(pp)/.5), -32767, 32767).astype('i2'), tau=np.clip(np.round(np.array(tt)/.002), -32767, 32767).astype('i2'))
    for i, d in enumerate(sorted((P/'vortices').glob('*'), key=lambda d: float(d.name))):
        f = next(iter(d.glob('*.ply')), None)
        if f: V, F, h = ply(f); np.savez_compressed(O/f'vortex_{i:03d}.npz', V=V[:, :3].astype('f4'), F=F.astype('i4'), w=V[:, 3:].astype('f4'), azimuth=math.degrees(om*float(d.name)) % 360, header=h)
    print('frames', len(T), 'steps', len(L['time']))
if __name__ == '__main__': main(*sys.argv[1:3])
