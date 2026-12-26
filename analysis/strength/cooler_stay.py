"""Back stays of the cooler portal: force and buckling of one tube on each leg. Wind and moment from kind 'cooler_portal' in nacelle_line.py (129 kN, 646 kN m at the foot of each of 2 legs, leg 6.99 m)."""
import math
M, H = 646., 6.99; F = M/H; foot, head = (3.520, 4.095, 1.390), (5.300, 4.680, 8.270); L = math.dist(foot, head); N = F*L/(head[0]-foot[0])
def strut(D, t, L, fy=355., E=210e3, a=.21, g=1.1):
    """EN 1993-1-1 6.3.1, hot finished tube, curve a; pinned both ends; kN"""
    d = D-2*t; A = math.pi/4*(D*D-d*d); I = math.pi/64*(D**4-d**4); l = L*1e3/math.sqrt(I/A)/(math.pi*math.sqrt(E/fy)); p = .5*(1+a*(l-.2)+l*l); return A*fy/g/(p+math.sqrt(p*p-l*l))/1e3
print(f'push at the head of a leg {F:.0f} kN, stay {L:.2f} m, {N:.0f} kN along it (push or pull)')
for D, t, n in ((114.3, 8, 2), (168.3, 8, 1)): R = n*strut(D, t, L); print(f'{n} x tube {D} x {t}: bears {R:.0f} kN, used {N/R:.2f}')
v = N*1e3/2/1810/(.6*800/1.25); print(f'pin bolt M48 8.8, two shear planes: used {v:.2f}')
b = N*1e3/((160-49)*25*355/1.0); print(f'tongue 160 x 25 beside the hole: used {b:.2f}')
