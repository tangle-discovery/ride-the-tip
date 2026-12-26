"""From a solved case to the few numbers that are kept: python post.py CASE_DIR results/NAME.json
Reads the forces history and the pressure, wall shear and y+ on the blade that the solver wrote every 50 iterations, puts them back on the mesh's own grid [along the blade, round the section]
and averages the last written ones (a stalled blade does not settle to one number, so the swing is kept too)."""
import json, math, pathlib, sys, re, numpy as np
from scipy.spatial import cKDTree
def history(c, q):
    """rows time, x, y, z totals of the forces function, all restarts joined"""
    R = {}
    for f in sorted(c.glob(f'postProcessing/forces/*/{q}.dat'), key=lambda f: float(f.parent.name)):
        for l in open(f):
            if l[0] != '#': v = [float(x) for x in re.sub(r'[()]', ' ', l).split()]; R[v[0]] = v
    return np.array([R[k] for k in sorted(R)])
def faces(X):
    """area vector and centre of each quad, the way OpenFOAM forms them (four triangles about the mean point). X[k, i, 3], closed in i"""
    Y = np.concatenate([X, X[:, :1]], 1); a, b, c, d = Y[:-1, :-1], Y[1:, :-1], Y[1:, 1:], Y[:-1, 1:]; m = (a+b+c+d)/4; S = 0; C = 0; W = 0
    tri = [np.cross(q-p, m-p)/2 for p, q in ((a, b), (b, c), (c, d), (d, a))]; S = sum(tri); u = S/np.linalg.norm(S, axis=-1, keepdims=True)
    for (p, q), t in zip(((a, b), (b, c), (c, d), (d, a)), tri): w = np.linalg.norm(t, axis=-1, keepdims=True); C = C+w*(p+q+m)/3; W = W+w
    return S, C/W
def raw(f): return np.loadtxt(f, comments='#', ndmin=2)
def match(tree, C, A):
    """which grid face each written face is: the nearest centre; the few strongly twisted ones at the root's trailing edge, where two written centres have the same nearest, are shared out by least total distance"""
    from scipy.optimize import linear_sum_assignment
    assert len(A) == len(C), 'another number of faces'; at = tree.query(A)[1]; u, n = np.unique(at, return_counts=True); two = u[n > 1]
    if len(two): q = np.flatnonzero(np.isin(at, two)); free = np.r_[two, np.setdiff1d(np.arange(len(C)), at)]; at[q] = free[linear_sum_assignment(np.linalg.norm(A[q][:, None]-C[free][None], axis=2))[1]]
    d = np.linalg.norm(A-C[at], axis=1); assert len(set(at)) == len(at) and len(two) < .02*len(C), 'faces do not match the grid'; return at
def load(case, last=None):
    c = pathlib.Path(case); M = json.load(open(c/'mesh.json')); Q = json.load(open(c/'case.json')); X = np.load(c/'skin.npz')['X']; S, C = faces(X); shape = C.shape[:2]
    T = sorted((d for d in c.glob('postProcessing/surf/*') if (d/'p_blade.raw').exists() or list(d.glob('*blade*.raw'))), key=lambda d: float(d.name)); T = T[-(last or 1):]; tree = None; acc = {}
    for d in T:
        for n in ('p', 'wallShearStress', 'yPlus'):
            f = next(iter([*d.glob(f'{n}_blade.raw'), *d.glob(f'blade_{n}.raw')])); A = raw(f)
            if tree is None:
                tree = cKDTree(C.reshape(-1, 3)); at = match(tree, C.reshape(-1, 3), A[:, :3])
            v = np.zeros((shape[0]*shape[1], A.shape[1]-3)); v[at] = A[:, 3:]; acc.setdefault(n, []).append(v.reshape(*shape, -1))
    rho = Q['rho']; p = rho*np.mean(acc['p'], 0)[..., 0]; tau = -rho*np.mean(acc['wallShearStress'], 0); yp = np.array(acc['yPlus'])[..., 0].mean(0)      # OpenFOAM's wallShearStress points against the pull on the wall
    s = np.sign((S*C)[..., 0].sum()) or 1.                          # area vectors must point into the blade
    mid = C.mean(1, keepdims=True); s = -np.sign((S*(C-mid)).sum()); S = S*s
    return dict(M=M, Q=Q, X=X, S=S, C=C, p=p, tau=tau, yplus=yp, times=[float(d.name) for d in T], case=c)
def loads(D):
    A = np.linalg.norm(D['S'], axis=-1, keepdims=True); fp = D['p'][..., None]*D['S']; fv = D['tau']*A; f = fp+fv; C = D['C']; r = np.array(D['M']['r'])[:D['M']['Kb']+1]; dr = np.diff(r); rm = (r[1:]+r[:-1])/2
    mx = lambda F: (C[..., 1]*F[..., 2]-C[..., 2]*F[..., 1]); ph = np.arctan2(C[..., 1], C[..., 2]); th = lambda F: F[..., 1]*np.cos(ph)-F[..., 2]*np.sin(ph)
    return dict(r=rm, dr=dr, fx=f[..., 0].sum(1)/dr, ft=-th(f).sum(1)/dr, fx_p=fp[..., 0].sum(1)/dr, ft_p=-th(fp).sum(1)/dr, thrust=f[..., 0].sum(), torque=mx(f).sum(), torque_p=mx(fp).sum(), F=f, Fp=fp)
def main(case, out):
    c = pathlib.Path(case); m, f = history(c, 'moment'), history(c, 'force'); it = m[-1, 0]; W = m[:, 0] > max(it-200, it*.6); n = json.load(open(c/'mesh.json'))['n']
    D = load(case, last=4); L = loads(D); M, Q = D['M'], D['Q']; T, F = n*m[:, 1], n*f[:, 1]; q = lambda a: float(f'{a:.5g}'); lst = lambda a, k=5: [float(f'{x:.{k}g}') for x in np.asarray(a).ravel()]
    prev = m[:, 0] > max(it-400, it*.4); prev &= ~W; yp = D['yplus'][D['C'][..., 2]*0+np.hypot(D['C'][..., 1], D['C'][..., 2]) < .965*M['R']]; tipy = D['yplus'][np.hypot(D['C'][..., 1], D['C'][..., 2]) >= .965*M['R']]
    res = {}
    for l in open(c/'log.simple'):
        g = re.match(r'(\w+):  Solving for (\w+), Initial residual = (\S+),', l)
        if g: res[g[2]] = float(g[3])
    R = dict(solver=json.load(open(c/'solver.json')), rotor=M['rotor'], level=M['level'], cells=M['cells'], U=Q['U'], rpm=Q['rpm'], rho=Q['rho'], nu=Q['nu'], pitch=M.get('tip_pitch', M.get('pitch')), cone=M.get('cone', 0 if M['rotor'] == 'phase6' else None), bent=M['bent'], iterations=int(it), averaged_over=int(W.sum()*5),
        torque=q(T[W].mean()), torque_swing=q(np.ptp(T[W])/2), torque_drift=q(T[W].mean()-T[prev].mean()) if prev.any() else None, thrust=q(F[W].mean()), thrust_swing=q(np.ptp(F[W])/2), power=q(T[W].mean()*Q['omega']), torque_pressure=q(n*m[W, 4].mean()), torque_friction=q(n*m[W, 7].mean()),
        check=dict(torque_from_surface=q(n*L['torque']), thrust_from_surface=q(n*L['thrust']), note='the same sums from the written surface, without the flat tip'), residuals={k: float(f'{v:.2g}') for k, v in res.items()},
        yplus=dict(median=q(np.median(yp)), p95=q(np.percentile(yp, 95)), max=q(yp.max()), last_3_percent_median=q(np.median(tipy)) if tipy.size else None),
        r=lst(L['r']), normal=lst(L['fx']), driving=lst(L['ft']), normal_pressure=lst(L['fx_p']), driving_pressure=lst(L['ft_p']), history=dict(iteration=lst(m[::10, 0]), torque=lst(T[::10], 4), thrust=lst(F[::10], 4)))
    if M['rotor'] == 'phase6': R['sections'] = coefficients(D, L); R.update(thrust_five_stations=R['sections'].pop('thrust5'), root_flap_moment=q(flap(D, L)))
    # pressure round five sections, for the plots
    cut = {}
    for x in ((.30, .47, .63, .80, .95) if M['rotor'] == 'phase6' else (.25, .45, .65, .85, .95)):
        k = int(np.argmin(abs(L['r']/M['R']-x))); g = section(D, k); cut[str(x)] = dict(r=q(L['r'][k]), xc=lst(g['xc'], 4), cp=lst(g['cp'], 4))
    R['cp'] = cut; out = pathlib.Path(out); out.parent.mkdir(exist_ok=True); json.dump(R, open(out, 'w')); np.savez_compressed(out.with_suffix('.skin.npz'), X=D['X'].astype('f4'), p=D['p'].astype('f4'), tau=D['tau'].astype('f4'), yplus=D['yplus'].astype('f4'))
    print({k: v for k, v in R.items() if k not in ('r', 'normal', 'driving', 'normal_pressure', 'driving_pressure', 'history', 'cp', 'sections')}); print({k: v for k, v in R.get('sections', {}).items()})
def section(D, k):
    """one strip of cells: chord line from the middle of the trailing edge to the furthest point, pressure coefficient with the local wind-and-spin pressure"""
    C = D['C'][k]; Q = D['Q']; ph = np.arctan2(C[:, 1], C[:, 2]); r = np.hypot(C[:, 1], C[:, 2]).mean(); P = np.c_[C[:, 0], r*ph]; lv = D['M']; nT = {'quick': 4, 'coarse': 6, 'fine': 8, 'extra': 10}[lv['level']]; te = P[:nT].mean(0); le = P[np.argmax(np.linalg.norm(P-te, axis=1))]; c = np.linalg.norm(te-le); t = (te-le)/c
    q0 = .5*Q['rho']*(Q['U']**2+(Q['omega']*r)**2); return dict(xc=(P-le)@t, cp=D['p'][k]/q0, t=t, c=c, r=r, q0=q0)
def coefficients(D, L):
    """normal and tangential coefficient at the five stations as the experiment forms them: pressure only, against the chord line, divided by the stagnation pressure measured there"""
    R = D['M']['R']; out = {}; th = 0; st = (.30, .47, .63, .80, .95); edge = [.25, .385, .55, .715, .875, 1.]
    for j, x in enumerate(st):
        row = []
        for k in (int(np.searchsorted(L['r'], x*R))-1, int(np.searchsorted(L['r'], x*R))):
            g = section(D, k); f = np.array([L['fx_p'][k], -L['ft_p'][k]]); qs = D['p'][k].max(); n = np.array([g['t'][1], -g['t'][0]]); row.append([f@n/(qs*g['c']), -f@g['t']/(qs*g['c']), qs, g['q0'], L['fx_p'][k]])
        w = (x*R-L['r'][k-1])/(L['r'][k]-L['r'][k-1]); v = np.array(row[0])*(1-w)+np.array(row[1])*w; out[f'{x:.2f}'] = dict(cn=float(f'{v[0]:.4g}'), ct=float(f'{v[1]:.4g}'), stagnation_pressure=float(f'{v[2]:.4g}'), wind_and_spin_pressure=float(f'{v[3]:.4g}')); th += 2*v[4]*(edge[j+1]-edge[j])*R
    out['thrust5'] = float(f'{th:.5g}'); return out
def flap(D, L):
    """bending moment at the strain gauge, 0.432 m from the axis, about the line of the tip chord (3 degrees)"""
    a = math.radians(D['M']['tip_pitch']); F = L['F']; C = D['C']; n = F[..., 0]*math.cos(a)+F[..., 1]*math.sin(a); return (n*(C[..., 2]-.432)).sum()
if __name__ == '__main__': main(*sys.argv[1:3])
