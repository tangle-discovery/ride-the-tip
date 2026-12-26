"""The air behind our rotor, from the solved field of a settled run: python flow/wake.py STATE.npz -> flow/results/NAME.wake.npz (speed along the wind, averaged once round, over the free wind; axes in rotor radii) and flow/wake.png
STATE.npz is what carry.py keeps of a run. It is large and stays outside the repository, so check.py does not need it. The mesh is made again, in the same order of cells."""
import json, math, pathlib, sys, numpy as np
import mesh
HERE = pathlib.Path(__file__).resolve().parent; XB, RB = np.linspace(-1, 4, 51), np.linspace(0, 1.8, 37)
def mean(state):
    Z = np.load(state); I, C = json.loads(str(Z['mesh'])), json.loads(str(Z['case'])); assert str(Z['sound']), 'not a sound run'; assert I['rotor'] == 'ours' and not I['bent']
    pts, cells, _, J, _ = mesh.build('ours', I['level'], pitch=I['pitch'], cone=I['cone'], bent=None); assert len(cells) == I['cells'] and np.allclose(J['r'], I['r']), 'another mesh'
    p = pts[cells]; c = p.mean(1); v = np.zeros(len(cells))
    for a, b, d, e in ((0, 1, 3, 4), (1, 2, 3, 6), (1, 3, 4, 6), (1, 4, 5, 6), (3, 4, 6, 7)): v += np.abs(np.einsum('ij,ij->i', np.cross(p[:, b]-p[:, a], p[:, d]-p[:, a]), p[:, e]-p[:, a]))/6
    R = I['R']; x, r = c[:, 0]/R, np.hypot(c[:, 1], c[:, 2])/R; u = Z['U'][:, 0].astype(float)/C['U']; h = lambda w: np.histogram2d(x, r, (XB, RB), weights=w)[0]; V = h(v)
    with np.errstate(invalid='ignore'): u = h(v*u)/V
    empty = np.isnan(u); q = np.arange(len(u))
    for j in range(u.shape[1]):
        if (g := ~empty[:, j]).any(): u[:, j] = np.interp(q, q[g], u[g, j])      # far from the rotor a cell is longer than a square of the picture: straight line between the cells
    g = ~np.isnan(u).any(0); q = np.arange(u.shape[1])
    for i in range(len(u)): u[i] = np.interp(q, q[g], u[i, g])      # the same outside the tip, across the wind
    print('squares with no cell centre in them, filled along the wind:', f'{empty.mean():.0%}'); return I, C, u
def main(state):
    I, C, u = mean(state); J = json.load(open(HERE/f"results/ours_{C['U']:g}_{I['level']}.json")); assert J['cells'] == I['cells']; name = f"ours_{C['U']:g}_{I['level']}"
    rm = (RB[1:]+RB[:-1])/2; k = rm < 1; line = u[:, k]@rm[k]/rm[k].sum(); xm = (XB[1:]+XB[:-1])/2; ct = J['thrust']/(.5*C['rho']*C['U']**2*math.pi*I['R']**2); a = (1-math.sqrt(1-ct))/2
    np.savez_compressed(HERE/f'results/{name}.wake.npz', x=XB, r=RB, u=u.astype('f4'), ct=ct); print(f'{name}: thrust coefficient {ct:.3f}; the simple momentum rule then says {1-a:.2f} of the wind at the rotor and {1-2*a:.2f} far behind'); print('mean over the disc:', '  '.join(f'{x:+.1f} R {np.interp(x, xm, line):.2f}' for x in (-.9, -.5, .5, 1, 2, 3, 3.9)))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 4.6)); q = np.concatenate([u[:, ::-1], u], 1); m = ax.pcolormesh(XB, np.r_[-RB[::-1], RB[1:]], q.T, cmap='Blues_r', vmin=.2, vmax=1.1, shading='flat'); s = math.sin(math.radians(4.)); ax.plot([-s, 0, -s], [1, 0, -1], color='#f47230', lw=2.5); ax.set_aspect('equal'); ax.set_xlabel('rotor radii along the wind'); ax.set_ylabel('rotor radii from the axis')
    fig.colorbar(m, ax=ax, shrink=.8, label='speed along the wind, 1 = free wind'); ax.set_title(f"Air behind our rotor at {C['U']:g} m/s, averaged once round\nsolved on {I['cells']/1e6:.1f} million cells; not measured, no tower, no nacelle", loc='left', fontsize=10); fig.tight_layout(); fig.savefig(HERE/'wake.png', dpi=150)
if __name__ == '__main__': main(sys.argv[1])
