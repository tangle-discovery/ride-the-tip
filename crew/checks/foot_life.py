"""Life of the joint between the inner tube of the stator and its foot on the larger nose, on the load series of analysis/loads (the same as for the tower), 25 years.     python crew/checks/foot_life.py     (runs anywhere, about a minute)
Stress for one unit of load: foot_hold.json (weld in the corner, drawn out to the weld) and foot_forged.json (corner turned as a radius, weld out in the tube), the larger of both meshes and both ways to hold the foot. Loads, in step as the series give them, at eight places round the ring:
1 magnetic pull, because the rotor leaves the centre of the stator. How far: summed by hand in off_centre(); beside it 2, 3 and 4 mm at the largest hub moment of all runs, in proportion. The rotor also runs 0.5 mm out of round, once a turn (assumed)
2 the nacelle shakes: acceleration from tower base moment, thrust and torque. Along the shaft the stator pushes on the foot all round: by hand, a ring held stiff at r 1650 and free to turn at the tube, the bad case
3 torque of the generator: shear, its own damage added.
Curves of EN 1993-1-9, FROM MEMORY, the standard was not opened: slope 3 to 5 million changes, 5 beyond, no cut-off (safe side); size factor (25/thickness)^0.2; shear class 80 with slope 5; material factor 1.35, because a failure would drop the generator. Welds by class 63 at most, the ends of ribs by 36 to 56. The turned corner as plain steel by class 125. The stress at the weld already holds the shape of the joint, so such a class counts part of it twice: safe side.
The air gap is NOT here any more: an earlier sum in this script left 1.8 mm, with too little tilt and a stiff stator, and is withdrawn; analysis/strength/gap_sum.py holds. For the same reason the lines 'by hand' may be too good: read the lines 2, 3 and 4 mm.
Limits: the ring of the nose is taken as stiff; no faults in welds beyond what a class allows; stops, short circuits and the weight set down once are not in it. Nothing here has been built."""
import sys, json, pathlib; H = pathlib.Path(__file__).resolve(); R = H.parents[2]; sys.path[:0] = [str(R/'analysis/strength'), str(R/'analysis')]
import numpy as np; from base import *; from common.loads import rainflow
MASS, SPAN, GM = 307458., .345, 1.35; C1, C2, SEAT, COIL, DISC = 4.350, 6.220, 7.096, 5.49, 4.17      # m behind the hub centre: bearings, seat of the stator, middle of the coils, joint of the generator rotor
MAG = 1.35                                                       # every offset grows by the pull itself: tolerances/stack.py
def off_centre(My, Mz, play=.35e-3):
    """how far the generator rotor stands off the centre of the stator at the middle of the coils, m, two directions (up, sideways). play: radial, assumed in tolerances/stack.py. Rollers by Palmgren as there; nose as a forged tube 2470/2000 (it is thicker behind, not counted) with bending and shear, held at the seat of the stator; shaft 3890/3330 between the bearings. Bending of the generator's disc and of the stator's foot under their steady weight is not in it: it does not change and is set out with shims.
    Weights on the bearings from lock_hold.py three(): 16.6 MN on the front one, 8.8 MN upwards at the rear"""
    L = C2-C1; G_ = E/2/(1+NU); In, An = np.pi/4*(1.235**4-1), np.pi*(1.235**2-1); Is = np.pi/4*(1.945**4-1.665**4); F2 = np.stack([-8.8e6+My/L, Mz/L]); F1 = np.stack([16.6e6-My/L, -Mz/L]); o = []      # push of the shaft on the nose, down positive; a wind moment that lifts the nose of the shaft takes load off both
    def give(F, l, z): f = np.hypot(*F); q = 4.6*f/z/np.cos(np.radians(10 if z == 58 else 0)); return F/np.maximum(f, 1.)*(play+2*3.84e-5*q**.9/l**.8*1e-3)
    a1, a2 = SEAT-C1, SEAT-C2; bend = lambda F, a, x: F*np.where(x < a, x*x*(3*a-x), a*a*(3*x-a))/6/E/In+F*np.minimum(x, a)/(.53*An*G_)      # held at the seat, pushed at a, seen at x
    y1 = give(F1, 600., 29)+bend(F1, a1, a1)+bend(F2, a2, a1); y2 = give(F2, 300., 58)+bend(F1, a1, a2)+bend(F2, a2, a2); turn = (y1-y2)/L; extra = np.stack([My, Mz])/E/Is*L/3      # the shaft as a straight line between its bearings, and its own bend at the front one
    return y1-(turn+extra)*(COIL-C1)
def units():
    o = {}; ax = lambda t: MASS/(2*np.pi*1.65)*SPAN*6/t**2/1e6
    for f, what in (('foot_hold.json', None), ('foot_forged.json', 1)):
        p = H.with_name(f)
        if not p.exists(): continue
        for k, v in json.loads(p.read_text()).items():
            n = k.split(', ', 1)[1] if ', ' in k else 'as drawn'; t = v.get('foot_mm', 80.)/1e3+v.get('thicker_behind', 0)/1e3; tu = v.get('tube_mm', 65.)/1e3
            for h_ in ('whole seat', 'round the bolts'):
                a, b = v[h_]['weld_per_0.1_mm'], v[h_]['weld_per_0.1_m_s2']
                if not isinstance(a, dict): a, b = {'foot': a}, {'foot': b}
                for w in a:
                    if w == 'nodes there': continue
                    tw = t if w in ('foot', 'corner, plain steel') else .030 if w[:3] == 'rib' or w in ('weld in the rib above its root', 'end of the flange on the rib') else .080 if w in ('stator disc at the tube', 'weld in the stator disc') or 'disc, plain' in w else tu; q = o.setdefault((n, w), [0, 0, 0, tw]); q[0] = max(q[0], a[w]*1e4); q[1] = max(q[1], b[w]*10); q[2] = max(q[2], ax(t if tw != tu else tw)*(.5 if w == 'weld in the tube' else 1.))
    return o
def main():
    m, c = head(); arm = c[2]-15.; runs = [(r, *hub_moments(r['d'])) for r in series().runs]; mom = max(float(np.hypot(a, b).max()) for _, a, b in runs); D0 = [off_centre(a, b) for _, a, b in runs]; F0 = [off_centre(a*1.35, b*1.35) for _, a, b in runs]; res = dict(hub_moment_MNm=round(mom/1e6, 1))
    far = max(float(np.hypot(*d).max()) for d in D0)*1e3; farf = max(float(np.hypot(*d).max()) for d in F0)*1e3; swing = max(float(np.hypot(*(d-d.mean(1, keepdims=True))).max()) for d in D0)*1e3; still_ = off_centre(np.array([0.]), np.array([0.])); res['off_centre_mm'] = dict(no_wind=round(float(np.hypot(*still_)[0])*1e3, 2), largest=round(far, 2), largest_loads_x_135=round(farf, 2), with_own_pull=round(farf*MAG, 2), largest_swing_from_the_mean=round(swing, 2)); print('rotor off centre by hand, mm:', res['off_centre_mm'])
    fat = []
    for r in series().fatigue:
        d = r['d']; My, Mz = hub_moments(d); q = lambda x: x-x.mean(); fat.append((r['reps'], np.stack([My, Mz])/mom, off_centre(My, Mz)*MAG, (q(d['tower_fa_Nm'])-q(My))/arm/m-q(d['thrust_N'])/m, (q(d['tower_ss_Nm'])-q(d['torque_Nm']))/arm/m, d['azimuth_rad'], d['torque_Nm']/(2*np.pi*1.995**2*.065)/1e6))
    edge = np.linspace(0, 200, 2001); mid = (edge[1:]+edge[:-1])/2; S = np.zeros(2000)
    for z in fat: rg, _, n = rainflow(z[6]); S += np.histogram(rg, edge, weights=n)[0]*z[0]
    res['joints'] = {}
    for (n_, w), (kp, ka, kx, t) in units().items():
        o = res['joints'][f'{n_}: {w}'] = {}
        for nm, off in (('by hand', None), ('2 mm', .002), ('3 mm', .003), ('4 mm', .004)):
            N = np.zeros((8, 2000))
            for reps, u, dl, ax, ay, az, _ in fat:
                e = dl if off is None else u*off
                for i in range(8): a = np.pi*i/4; rg, _, k = rainflow(kp*(e[0]*np.cos(a)+e[1]*np.sin(a)+.0005*np.cos(az-a))+kx*ax+ka*ay*np.sin(a)); N[i] += np.histogram(rg, edge, weights=k)[0]*reps
            for cl in ((125,) if 'plain' in w else (36, 45, 50, 56, 63, 80, 90)):
                s5 = cl*.4**(1/3)*(25/max(t*1e3, 25))**.2/GM; k = np.where(mid >= s5, 5e6*(s5/mid)**3, 5e6*(s5/mid)**5); o[f'{nm}, class {cl}'] = round(min(25/(max(float((h/k).sum()) for h in N)+float((S/(2e6*(80/GM/mid)**5)).sum())), 9999.), 1)
        print(f'{n_}: {w}; per mm {kp/1e3:.1f}, per m/s2 {ka:.1f} and {kx:.1f} N/mm2; years', o, flush=True)
    H.with_suffix('.json').write_text(json.dumps(res, indent=1)+'\n')
if __name__ == '__main__': main()
