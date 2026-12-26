"""The solved flow on the blade, small enough for the page: python export.py results/ours_10_coarse ... -> flow/page/blade_flow.bin, blade_flow.json, section_pressure.json (format: flow/page/blade_flow.md)
Points are in the blade's own frame (metres; z from the root face to the tip, x towards the suction side, y towards the trailing edge), before pitch, cone and bending, so that they lie on the blade the page already draws."""
import json, math, pathlib, sys, numpy as np
HERE = pathlib.Path(__file__).resolve().parent; NZ, NA, LINES, PTS = 72, 96, 150, 28
def corner(F):
    """cell values [K, N] -> values on the mesh's corner points [K+1, N]: mean of the cells that touch"""
    G = np.concatenate([F[:1], F, F[-1:]]); G = (G[1:]+G[:-1])/2; return (G+np.roll(G, 1, 1))/2
def back(X, pitch, cone, hub):
    """rotor frame -> blade frame"""
    c = math.radians(cone); x, y, z = X[..., 0], X[..., 1], X[..., 2]; a, zz = x*math.cos(c)+z*math.sin(c), z*math.cos(c)-x*math.sin(c); p = math.radians(pitch); return np.stack([a*math.cos(p)-y*math.sin(p), a*math.sin(p)+y*math.cos(p), zz-hub], -1)
def field(name):
    J = json.load(open(HERE/f'results/{name}.json')); S = np.load(HERE/f'results/{name}.skin.npz'); X, p, tau = (S[k].astype(float) for k in ('X', 'p', 'tau')); K, N = p.shape; om = J['rpm']*math.pi/30
    cone = 4. if J['cone'] is None else J['cone']; B = back(X, J['pitch'], cone, 3.97); r = np.hypot(X[..., 1], X[..., 2]); q = .5*J['rho']*(J['U']**2+(om*r)**2); cp = corner(p)/q
    t = np.stack([corner(tau[..., k]) for k in range(3)], -1); e = np.roll(X, -1, 1)-np.roll(X, 1, 1); s = np.gradient(X, axis=0); n = np.cross(e, s); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    e /= np.linalg.norm(e, axis=-1, keepdims=True); s = np.cross(n, e); s *= np.sign((s*np.gradient(X, axis=0)).sum(-1, keepdims=True)); cf = np.stack([(t*s).sum(-1), (t*e).sum(-1)], -1)/q[..., None]      # towards the tip, and along the section line
    return J, B, cp, cf
def grid(B):
    """the page's grid: NZ stations, closer at the tip; NA points round each, thinned out of the mesh's own points, so that nothing is invented between them"""
    N = B.shape[1]; z = B[..., 2].mean(1); u = np.linspace(0, 1, NZ); want = z[-1]*(1-(1-u)**1.35); k = np.interp(want, z, np.arange(len(z))); d = np.linalg.norm(np.roll(B, -1, 1)-B, axis=2).mean(0)**.45; a = np.r_[0, np.cumsum(d)]; i = np.interp(np.linspace(0, a[-1], NA, endpoint=False), a, np.arange(N+1)); return k, i
def take(F, k, i):
    F = np.concatenate([F, F[:, :1]], 1); k0 = np.minimum(k.astype(int), F.shape[0]-2); i0 = i.astype(int); a, b = (k-k0)[:, None], (i-i0)[None]; a, b = (a[..., None], b[..., None]) if F.ndim == 3 else (a, b); g = lambda x, y: F[np.ix_(x, y)]; return g(k0, i0)*(1-a)*(1-b)+g(k0+1, i0)*a*(1-b)+g(k0, i0+1)*(1-a)*b+g(k0+1, i0+1)*a*b
def lines(B, cf):
    """skin-friction lines (what oil on the surface would draw), walked on the export grid in grid steps from evenly spread starting points; [LINES, PTS, (station, point)]"""
    K, N = cf.shape[:2]; ds = np.linalg.norm(np.gradient(B, axis=0), axis=2); da = np.linalg.norm(np.roll(B, -1, 1)-np.roll(B, 1, 1), axis=2)/2; V = np.stack([cf[..., 0]/ds, cf[..., 1]/da], -1); V = np.concatenate([V, V[:, :1]], 1); rng = np.random.default_rng(3); out = []
    def at(p): k = min(max(p[0], 0), K-1-1e-6); i = p[1] % N; k0, i0 = int(k), int(i); a, b = k-k0, i-i0; return V[k0, i0]*(1-a)*(1-b)+V[k0+1, i0]*a*(1-b)+V[k0, i0+1]*(1-a)*b+V[k0+1, i0+1]*a*b
    for n in range(LINES):
        p = np.array([(n+.5)/LINES*(K-1.5)+.2, rng.uniform(0, N)]); L = [p.copy()]
        for _ in range((PTS-1)*4):
            v = at(p); m = np.hypot(*v)
            if m == 0: break
            h = .22*v/m; v = at(p+h/2); p = p+.22*v/max(np.hypot(*v), 1e-30); p[0] = min(max(p[0], 0), K-1); L.append(p.copy())
        L = np.array(L)[::4]; L = np.r_[L, np.repeat(L[-1:], PTS-len(L), 0)]; out.append(L)
    out = np.array(out); out[..., 1] %= N; return out
def main(names):
    F = [field(n) for n in names]; k, i = grid(F[0][1]); P = take(F[0][1], k, i); parts, off, H = [], 0, dict(format=1, stations=NZ, around=NA, lines=LINES, line_points=PTS, blocks=[], speeds=[])
    def put(name, A, scale, note):
        nonlocal off
        A = np.clip(np.round(np.asarray(A)/scale), -32767, 32767).astype('<i2'); parts.append(A.tobytes()); H['blocks'].append(dict(name=name, type='int16', shape=list(A.shape), offset=off, scale=scale, note=note)); off += A.nbytes
    put('position', P, .004, 'metres = value*scale; x suction side, y trailing edge, z from the root face')
    for J, B, cp, cf in F:
        kk, ii = grid(B); c, f = take(cp, kk, ii), take(cf, kk, ii); tag = f'{J["U"]:g}{"_bent" if J["bent"] else ""}'; H['speeds'].append(dict(tag=tag, wind=J['U'], rpm=J['rpm'], pitch_deg=J['pitch'], bent=J['bent'], mesh_cells=J['cells'], torque_Nm=J['torque'], thrust_N=J['thrust'], power_W=J['power']))
        put(f'cp_{tag}', c, .0005, 'pressure over half rho (wind squared + spin speed squared) of the place'); put(f'cf_{tag}', f, 2e-6, 'skin friction over the same: [towards the tip, along the section line]'); put(f'lines_{tag}', lines(P, f), .005, 'skin-friction lines, places in [station, point] of the grid; a line that meets another or a standstill repeats its last place')
    H['standing'] = standing(names); d = HERE/'page'; d.mkdir(exist_ok=True); (d/'blade_flow.bin').write_bytes(b''.join(parts)); json.dump(H, open(d/'blade_flow.json', 'w'), indent=1); print('bytes', off, [(s['tag']) for s in H['speeds']], 'cp', [float(take(f[2], k, i).min().round(2)) for f in F])
def standing(names):
    """what a reader must be told beside the picture, worked out from the stored results: the meshes, the method's misses against the measured rotor (worst first), our blade against other calculations, the limits"""
    import csv; from check import finest_error, settling; LV = ('quick', 'coarse', 'fine', 'extra'); pc = lambda a, b: round(100*(a/b-1), 1); D = json.load(open(HERE/'data/phase6_measured.json')); i = D['torque']['wind'].index(7)
    def meshes(b):
        L = [json.load(open(f)) for l in LV if (f := HERE/f'results/{b}_{l}.json').exists() and max(map(abs, settling(f.stem)[1:])) < .3]; o = dict(cells=[j['cells'] for j in L], torque_Nm=[j['torque'] for j in L], thrust_N=[j['thrust'] for j in L])
        if len(L) > 2: o['finest_off_its_limit_percent'] = {q: round(finest_error([j[q] for j in L[-3:]], [j['cells']**(-1/3) for j in L[-3:]])[1], 1) for q in ('torque', 'thrust')}
        return L, o
    L, tested = meshes('phase6_7'); J = L[-1]; T = next(float(r['mean']) for r in csv.DictReader(open(HERE.parent/'data/measured/phase6/measured.csv')) if r['quantity'] == 'thrust' and float(r['wind_m_s']) == 7)
    rows = [('bending at the blade root', J['root_flap_moment'], D['root_flap_moment']['value'][i], 'N m'), ('force across the blade at 95 % of the radius', J['sections']['0.95']['cn'], D['cn_0.95']['value'][i], ''), ('torque', J['torque'], D['torque']['value'][i], 'N m'), ('thrust, summed as the experiment did', J['thrust_five_stations'], T, 'N'), ('force across the blade at 63 %', J['sections']['0.63']['cn'], D['cn_0.63']['value'][i], ''), ('force across the blade at 30 %', J['sections']['0.30']['cn'], D['cn_0.30']['value'][i], '')]
    out = dict(method_tested_on=dict(rotor='NREL Phase VI, 10 m across, measured in a wind tunnel, 7 m/s', meshes=tested, misses=sorted((dict(what=w, solved=o, measured=m, unit=u, miss_percent=pc(o, m)) for w, o, m, u in rows), key=lambda r: -abs(r['miss_percent'])), note='The bending measured at the root (1447 N m) does not agree with the forces measured along the same blade, which summed give 1719. Why is not known. The reasons for the other misses are not tested.'), ours={})
    core = {c['U']: c for c in json.load(open(HERE/'data/core.json'))['cases']}
    for n in names:
        b = n.rsplit('_', 1)[0]; L, o = meshes(b); J = json.load(open(HERE/f'results/{n}.json')); c = core.get(J['U']); assert L and L[-1]['cells'] == J['cells'], f'{n} is not the finest settled mesh'
        if c and not J['bent']: o['against_other_calculations_percent'] = {'power, published table': pc(J['power'], c['published']['aero_power_MW']*1e6), 'thrust, published table': pc(J['thrust'], c['published']['thrust_MN']*1e6), 'power, our own core': pc(J['torque'], c['torque']), 'thrust, our own core': pc(J['thrust'], c['thrust'])}
        out['ours'][f'{J["U"]:g}'] = o
    winds = sorted({float(k) for k in out['ours']}); out['limits'] = [f"Solved at {' and '.join(f'{u:g}' for u in winds)} m/s only.", 'Nobody has built or measured this rotor.', 'Steady wind, a stiff blade, no tower.', 'The method fails where the flow breaks away from the blade: on the measured rotor at 10 and 15 m/s it never settled.']; return out
def sections():
    """flow/page/section_pressure.json: pressure round five sections of the published rotor, measured holes and our finest stored mesh"""
    from check import holes; D = json.load(open(HERE/'data/phase6_pressures.json'))['pressures']; out = dict(what='pressure over the stagnation pressure of the section; suction is negative; x = place along the chord, 0 nose, 1 trailing edge', measured_from='osti.gov 1762093, figures 8 and 9, read off the scan', winds={})
    for u in D:
        have = [(s, f) for s, d in ((False, 'results/unsettled'), (True, 'results')) for l in ('quick', 'coarse', 'fine', 'extra') if (f := HERE/f'{d}/phase6_{u}_{l}.json').exists()]
        if not have: continue
        J = json.load(open(have[-1][1])); W = out['winds'][u] = dict(cells=J['cells'], settled=have[-1][0], stations={})
        for x, d in D[u].items():
            g = J['cp'][str(float(x))]; c = max(g['xc']); m = max(g['cp']); up, lo = holes(d); W['stations'][x] = dict(measured_suction=up, measured_pressure=lo, solved=[[round(a/c, 4), round(b/m, 3)] for a, b in zip(g['xc'], g['cp'])])
    if out['winds']: (HERE/'page').mkdir(exist_ok=True); json.dump(out, open(HERE/'page/section_pressure.json', 'w'), separators=(',', ':'))
if __name__ == '__main__': sections(); main([pathlib.Path(a).name.replace('.json', '') for a in sys.argv[1:]])
