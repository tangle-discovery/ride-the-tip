"""The yaw joint as decided on 24 December 2026, before it is drawn: ball circle 3,030, two rows of 100 mm balls, 144 M48 on r 3,150 from below into the outer ring, 144 studs M48 on r 2,880 up into the foot.   python yaw_joint.py [write]
Heights above the tower flange [mm]: rows 121.5 and 238.5; outer ring 40 to 305, inner ring 55 to 330; thread 40 to 130, hole to 140; brake disc 0 to 40; tower flange 170 deep below it. Loads of the head as weighed when this runs. By hand, but the rings, which are solids (pitch_ring.py)."""
import sys, json; import numpy as np, pathlib; HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
from base import *; import pitch_ring as P, turning_line as TL
def main(fe=True):
    M, W, V, Mz, f = yaw_ring(); o = dict(moment=M, weight=W, side=V, yawing=Mz, load_case=f); R, n, d = 3.030, 160, .100; rows = 2; k = n * rows; s45 = np.sin(np.pi / 4); L = TL.ball_limit(d); press = (2 * M / R + W) / k / s45; lift = (2 * M / R - W) / k / s45; o['balls'] = dict(press=press, lift=lift, limit=L, share=press / L, with_175=press / L * 160 / 175)
    m, c = head(); hz = axis()[0][2] - TOP; Wm = m * G * c[0]; rg, H = spectrum('yaw_ring', lambda q: (hub_moments(q)[0] + q['thrust_N'] * hz + Wm, q['torque_Nm'], 0.), 4, Wm)
    for nm, r, N, grip_ in (('tower bolts from below', 3.150, 144, 210.), ('foot studs', 2.880, 144, 190.)):
        F = ring_bolts(M, -W / GW * .9, N, r); q = o[nm] = {}
        for t, sc in (('by torque, preload as aimed', 1.), ('by torque and angle, a tenth lower', .9), ('by torque alone, a quarter lower', .75)):
            slip = np.hypot(Mz / r, V) / (.3 * (N * preload(48) * sc + W / GW * .9) / GM2); q[t] = dict(friction=float(slip))
        p = phi(.048, grip_ / 1e3 if grip_ > 5 else grip_); life, u = bolt_life(p * 2 * rg / (N * r), H, 48); q.update(pull=F, tension=F / ft(48), fatigue=float(u), life=float(life))
    A = np.pi * .048 * (.130 - .040) * .75; o['thread of 90 mm in the ring'] = .9 * 1000e6 * 1470e-6 / 1.25 / (A * 800e6 / 3**.5 / 1.25)      # the stud at its full strength against shear of the ring's thread, 42CrMo4 800 MPa at 100 to 160 mm, from memory
    FU = 900e6; pull = o['tower bolts from below']['pull']; Aw = np.pi / 4 * (.092**2 - .052**2); o['pressure under the washer on the flange'] = max(pull, preload(48)) / Aw / (1.5 * 335e6 if False else 470e6)
    be = 2 * np.pi * 3.150 / 144; o['net steel between the holes of the flange'] = 1 - 52 / (be * 1e3)
    if fe:
        P.Q = press; P.Q = lift; P.RP = R; P.L = np.pi * R / n; P.BOX = dict(outer=(3.320, .040, .305), inner=(2.830, .055, .330))
        for w, hole in (('outer', (3.150, .024, .140)), ('inner', None)): P.HOLE = hole; q = P.ring(w, [.1215, .2385]); o[f'{w} ring as a solid, lifted side'] = q
        P.HOLE = (3.150, .024, .140); P.Q = press; q = P.ring('outer', [.1215, .2385]); o['outer ring as a solid, load of the pressed side turned upwards (safe side)'] = q
    print(json.dumps(o, indent=1, default=float)); return o
if __name__ == '__main__': o = main(); 'write' in sys.argv and (HERE / 'results_yaw_joint.json').write_text(json.dumps(o, indent=1, default=float))
