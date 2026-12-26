"""Can gears that fit into the drawn housing of the pitch gearbox give the torque asked? python crew/checks/pitch_gear_sum.py    A sum by hand (25 Dec 2026), short form of ISO 6336 from memory; prints only.
The gearbox was drawn as an assumption: no maker's sheet has been opened. Nothing of its teeth is drawn; tooth numbers, module, face width and material below are CHOSEN here so that they fit into the housing (outside 424 mm, last stage 242 high), not taken from a real gearbox.
Hint only, from a search listing, makers' sheets not opened: slewing gearboxes of 88 kN m peak and 44 lasting weigh 405 kg, of 120 and 60 weigh 497 kg, with centring diameters of 365 and 395 mm. The drawn one has 500 mm and about one tonne.
Asked (strength owner, analysis/strength/results_pitch_torque.json, 25 Dec): greatest in ordinary running 66 kN m on the pinion's shaft (404 kN on its teeth); sized for 82 (505 kN), a reserve for stops, extreme turbulence and storm, which are not known. Lasting 19 for the flanks, 22 for the teeth; at most 2.8 million turns of the pinion in 25 years.
Not in the sum: bearings, planet pins, housing, the vibration above 21 m/s (263 kN m: then nothing here holds)."""
import math
KG, K, SH, SF, TURNS = 1.2, 1.3, 1500., 430., 2.8e6                    # uneven share of the planets; speed and load across the face; case hardened 18CrNiMo7-6: lasting limits of pitting and bending; turns of the pinion
S = [('last', 18, 26, 70, 4.8, 150., 4, 424, 242), ('middle', 18, 26, 70, 4.2, 100., 4, 392, 242), ('first', 18, 26, 70, 3.5, 60., 4, 352, 200)]          # sun, planets, ring; module; face width; number of planets; outside of the housing as drawn, room along the axis
def share(T, zs, zp, zr, m, b, n):
    d = m*zs; F = T/(1+zr/zs)/(d/2)*KG/n; u = zp/zs; return 189.8*2.5*.9*math.sqrt(F*K/(b*d)*(u+1)/u), F/(b*m)*K*4.2*.8          # flank, foot of the tooth, N/mm2
div = 1.; worst = 0
for nm, zs, zp, zr, m, b, n, D, L in S:
    assert (zs+zr) % n == 0 and zs+2*zp == zr and b < L; i = 1+zr/zs; g = lambda T: share(T*1e6/div, zs, zp, zr, m, b, n); N = TURNS*div*i*n*zr/(zs+zr)          # times a flank of the sun is loaded
    ZN = 1. if N < 5e7 else (5e7/N)**.0306; q = [g(82)[0]/(1.6*SH), g(82)[1]/(SF*2*2.5/1.4), g(19)[0]/(SH*ZN/1.1), g(22)[1]/(SF*2*.7/1.4)]; worst = max(worst, *q)          # .7: a planet is bent both ways
    print(f'{nm:6s} stage: ring {m*zr:.0f} in a housing of {D}, {(D-m*zr)/2:.0f} of metal round it; {82/div:5.1f} kN m; greatest: flank {q[0]:.2f}, foot {q[1]:.2f}; lasting: flank {q[2]:.2f}, foot {q[3]:.2f} ({N:.0e} loads)'); div *= i
s_ = (1.8/1.3)**.5; T_ = S[0][1:7]; print(f'last stage again with 1.8 instead of 1.3 for uneven load across its wide teeth (150 on a sun of 86; strength owner): flank {share(82e6, *T_)[0]*s_/(1.6*SH):.2f} at the greatest, {share(19e6, *T_)[0]*s_/(SH/1.1):.2f} lasting. So such a stage CAN FIT; it is not shown that a real gearbox does')
print(f'ratio {div:.0f}; 82 kN m on the pinion is {82e3/div:.0f} N m on the motor')
r, l = .069, .23; Tm = 2*math.pi*r*r*l*30e3; print(f'the drawn motor (rotor {2e3*r:.0f} x {1e3*l:.0f} mm) at an assumed 30 kPa gives about {Tm:.0f} N m, three times that when it brakes hard: {3*Tm*div/1e3:.0f} kN m on the pinion. Torque of the brake: not known, it has to slip below 82')
for F in (404e3, 505e3):                                                 # shaft: pinion's middle at -207.5, bearing in the nose about -634 of the blade axis, 200 thick there
    s = 32*F*(634-207.5)/math.pi/200**3; t = 16*F*162.5/math.pi/200**3; q = math.hypot(s, 1.732*t); worst = max(worst, q/520); print(f'shaft of the pinion at the bearing in the nose, {F/1e3:.0f} kN: bending {s:.0f}, torsion {t:.0f}, together {q:.0f} N/mm2; share once {q/520:.2f} (42CrMo4, 650 yield, from memory); lasting not summed')
print(f'greatest share {worst:.2f}'); raise SystemExit(worst > 1)
