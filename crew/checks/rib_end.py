"""The end of a stator rib on the inner tube: which shape and which stress it takes for 25 years.     python crew/checks/rib_end.py     (one processor, under a minute)
Starts from the solid of crew/checks/foot_forged.py with the tube as drawn, 65 mm thick: the worst place is the front edge of the tube (s 6170 to 6184), where rib and tube end together and the rib pulls on a free edge. Stress for one unit of load from there, loads and changes counted as in foot_life.py.
share: the stress at the new shape over the stress as drawn. It is an INPUT here, not a result; how far 110 mm brings it down has to come from the solid.
ways, classes agreed with the strength owner on 25 December: the end of a rib welded on the skin of the tube, at the tube's edge, 50, bad case 36 (56 away from the edge; ground to a radius of 150 or more 80 to 90, a radius of 40 does not earn it); first piece of the rib turned from the forging: the skin is plain steel in a radius, 125, and its stress has to come from the solid on two meshes (the 1.3 here only ranks shapes until then); the weld out in the rib across its 30 mm, full depth, run-off plates cut off, ground flush, all tested: 90, with 80 beside it.
Size factor and shear as in foot_life.py, for a tube of 110 mm; with 65 mm and share 1 the script must repeat foot_life.json, else it stops. All classes FROM MEMORY until a source stands here. Nothing here has been built."""
import sys, json, pathlib; H = pathlib.Path(__file__).resolve(); sys.path.insert(0, str(H.parent)); import foot_life as L; from foot_life import *
ME = pathlib.Path(__file__).resolve()          # H comes from foot_life and points there
def main():
    m, c = head(); arm = c[2]-15.; runs = [hub_moments(r['d']) for r in series().runs]; mom = max(float(np.hypot(a, b).max()) for a, b in runs); fat = []; q = lambda x: x-x.mean()
    for r in series().fatigue: d = r['d']; My, Mz = hub_moments(d); fat.append((r['reps'], np.stack([My, Mz])/mom, (q(d['tower_fa_Nm'])-q(My))/arm/m-q(d['thrust_N'])/m, (q(d['tower_ss_Nm'])-q(d['torque_Nm']))/arm/m, d['azimuth_rad'], d['torque_Nm']/(2*np.pi*1.995**2)/1e6))
    U = {w: v for (n, w), v in units().items() if n == 'forged, radius 60, with the disc joint, radius 40'}; edge = np.linspace(0, 300, 3001); mid = (edge[1:]+edge[:-1])/2; S = np.zeros(3000); res = dict(tube_mm=dict(solid=65, new=110), places={}, repeats_foot_life={}, years={}, needed_share={}); old = json.loads(ME.with_name('foot_life.json').read_text())['joints']
    for z in fat: rg, _, n = rainflow(z[5]/.065); S += np.histogram(rg, edge, weights=n)[0]*z[0]
    for w in ('tube at a rib', 'rib at the tube'):
        kp, ka, kx, t = U[w]; res['places'][w] = dict(per_mm=round(kp/1e3, 1), thick_mm=round(t*1e3))
        for off in (.002, .003):
            N = np.zeros((8, 3000))
            for reps, u, ax, ay, az, _ in fat:
                for i in range(8): a = np.pi*i/4; rg, _, k = rainflow(kp*(off*(u[0]*np.cos(a)+u[1]*np.sin(a))+.0005*np.cos(az-a))+kx*ax+ka*ay*np.sin(a)); N[i] += np.histogram(rg, edge, weights=k)[0]*reps
            def years(cl, sh, tw=t if t < .05 else .11, tt=.11):      # shear of the torque in the tube beside it; size factor by the plate that cracks
                s5 = cl*.4**(1/3)*(25/max(tw*1e3, 25))**.2/GM; shear = float((S/(2e6*(80/GM/(mid*.065/tt))**5)).sum()); x = mid*sh; k = np.where(x >= s5, 5e6*(s5/x)**3, 5e6*(s5/x)**5); return min(25/(max(float((h/k).sum()) for h in N)+shear), 9999.)
            j = f'{off*1e3:.0f} mm, class 56'; was, now = old[f'forged, radius 60, with the disc joint, radius 40: {w}'][j], round(years(56, 1., t, .065), 1); res['repeats_foot_life'][f'{w}, {j}'] = [was, now]; assert abs(was-now) < .06*was+.06, (was, now)
            for cl, f in ((36, 1.), (50, 1.), (56, 1.), (80, 1.), (90, 1.), (125, 1.3)):
                nm = f'{w}, {off*1e3:.0f} mm, class {cl}'+(' with 1.3 for the radius' if f > 1 else ''); res['years'][nm] = {str(s): round(years(cl, s*f), 1) for s in (1., .6, .5, .4, .35)}
                a, b = .01, 4.
                for _ in range(40): g = (a*b)**.5; a, b = (g, b) if years(cl, g*f) > 25 else (a, g)
                res['needed_share'][nm] = round(a, 2); print(nm, res['years'][nm], 'needs share', round(a, 2), flush=True)
    ME.with_suffix('.json').write_text(json.dumps(res, indent=1)+'\n')
if __name__ == '__main__': main()
