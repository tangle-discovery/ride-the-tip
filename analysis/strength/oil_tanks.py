"""What carries the oil tanks under the transformer and the new cabinets on the upper deck, by hand formulas. python analysis/strength/oil_tanks.py
Sizes are those drawn in crew/electrical.py (oilcatch, chopper, safety), crew/yaw.py (outriggers) and crew/deck.py (grating 30 x 5 every 41 mm, supports 700 mm apart). Weights: crew meshes, rounded up. Nothing here has been built."""
import math
G = 9.81; RHO = 970.                                           # synthetic ester, kg/m3
def area(p): return abs(sum(p[i][0]*p[(i+1) % len(p)][1]-p[(i+1) % len(p)][0]*p[i][1] for i in range(len(p))))/2
def rim(p): return sum(math.dist(p[i-1], p[i]) for i in range(len(p)))
W = [(-4180, 1080), (-5580, 1080), (-5580, 420), (-4560, -160), (-3960, -160), (-3960, 360), (-4180, 360)]; M = [(-4180, 1080), (-5880, 1080), (-5880, 380), (-5600, 80), (-4900, -240), (-3960, -240), (-3960, 360), (-4180, 360)]
vol = {n: (area(p)-3*rim(p))*(l-6)/1e9 for n, p, l in (('west', W, 1340), ('middle', M, 1740), ('east', M, 1805))}; own = dict(west=300, middle=440, east=450)
F = {n: (vol[n]*RHO+own[n])*G for n in vol}                    # N, tank full
print('room for oil, m3:', {n: round(v, 2) for n, v in vol.items()}, 'together', round(sum(vol.values()), 2), '+ tray', round(3.972*1.72*.124, 2), '; needed 9.0')
print('full tanks, kN:', {n: round(f/1e3, 1) for n, f in F.items()})
q = max(F.values())/2; print(f'bearer: {q/1e3:.1f} kN a side on 4 M16 8.8, {q/4/157:.0f} N/mm2 in shear, allowed 0.6 x 800 / 1.25 = 384')
b = q/1200*60/(10**2/6); print(f'angle 120 x 120 x 10, bent by the load 60 mm out: {b:.0f} N/mm2 of 235')
Q = (F['middle']+F['east'])/2; m = Q*900; w = 250*20*785+14*785**2/6; print(f'outrigger at x 1000: {Q/1e3:.0f} kN at 0.9 m, {m/1e6:.0f} kNm, {m/w:.0f} N/mm2 in its flange')
d = [80+100*i for i in range(7)]; print(f'its M24 bolts: {m*d[-1]/sum(x*x for x in d)/2/1e3:.0f} kN in the highest, tightened to about 200')
fl = Q/2/1200*70/(20**2/6)*1.0; print(f'lower flange of the outrigger, bent across: {fl:.0f} N/mm2')
for n, kg, y in (('brake resistor', 340, 5245), ('safety cabinet with its cable', 130, 5045)):
    P = kg*G/4*1.5; a = min(abs(y-4750), abs(5450-y)); s = P*a*(700-a)/700/(2*5*30**2/6); print(f'{n}: {kg} kg, 1.5 times for shaking, a foot on two bars of the grating: {s:.0f} N/mm2 of 235')
