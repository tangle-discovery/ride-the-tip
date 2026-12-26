"""Years of a ring weld in tower and pile when the tower swings sideways as a head of 1,700 t on the new walls does near the beat: the true two-slope curve (C1, ring weld ground flush, factor 3, loads x 1.11) over all swings of the stored 25 years, in twelve directions round the tower.     python side_swing.py HEIGHT ...
Added to the stored series, in every wind and all the time (harsh): sideways swing larger by 1.24, so that it reaches the larger of the two values of the run at 18 m/s (122 mm rms at the top); and once a turn 77 mm to each side, sum of a blade 0.5 % too heavy and blade angles 0.3 degrees wrong. From top movement to bending by hand: weights of head and tower in the first shape at 0.1338 Hz. Computed, nothing was built."""
import sys, json, pathlib; Z = [float(a) for a in sys.argv[1:]]; sys.argv = sys.argv[:1]; H_ = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(H_), str(H_.parent), str(H_.parent/'support')]
import numpy as np, tower_curve as tc, standing_line as S; from base import series, damage, LIFE_LOAD; from common.loads import rainflow
WL = {q['z']: q['mm'] for q in json.loads((H_/'results_walls_1700.json').read_text())['walls']}; K = lambda z: 1.2e6*(145-z)+.3e6*.55*(145-z); N = 12
def years(z, f, amp):
    q = max(z, -30.); D = float(np.interp(z, tc.R[:, 0], tc.R[:, 1])); t = WL[max(k for k in WL if k <= z)]/1e3; c = 'C1' + (' air' if z > 5 else ' sea, protected'); w = tc.WZ(D, t); m = S.bend_z(max(q, 15.)); r_ = K(q)/K(15.); d_ = np.zeros(N)
    for r in series().fatigue:
        d = r['d']; a, b, _ = m(d); a = d['mudline_Nm'] if q <= -30 else a; b = (b-b.mean())*(r_ if q < 15 else 1.)*f+amp*K(q)*np.sin(d['azimuth_rad'])
        for i in range(N): g, _, n = rainflow(a*np.cos(np.pi*i/N)+b*np.sin(np.pi*i/N)); d_[i] += r['reps']*damage(LIFE_LOAD*g/w, n, c, t, 3.)
    return D, t, 25/d_
if __name__ == '__main__':
    p = H_/'results_side_swing.json'; o = json.loads(p.read_text()) if p.exists() else {}
    for z in Z:
        for nm, f, a in (('stored', 1., 0.), ('sideways', 1.24, .077)): D, t, y = years(z, f, a); i = int(np.argmin(y)); o.setdefault(f'{z:.1f}', dict(D=D, mm=t*1e3))[nm] = dict(years=round(float(y[i]), 1), direction_deg_from_wind=180*i/N, in_line=round(float(y[0]), 1)); print(z, f'D {D:.2f} wall {t*1e3:.0f}', nm, o[f'{z:.1f}'][nm], flush=True)
    p.write_text(json.dumps(o, indent=1)+'\n')
