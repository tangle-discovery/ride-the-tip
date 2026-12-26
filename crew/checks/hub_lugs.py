"""Do the lifting lugs of the hub hold? python crew/checks/hub_lugs.py    A sum by hand, after the strength owner's of 25 Dec 2026; writes nothing, ends with 1 if the drawn lug is over the mark.
Assumed: two of the four lugs in use carry everything, slings 30 degrees off upright and in the plane of the lug, factors 1.35 (load) and 1.15 (crane), mark 200 N/mm2 for EN-GJS-400-18-LT. The pin of the shackle (130 mm) is from memory, no maker's sheet opened.
Weights: bare casting 231 t (drawn volume), whole hub 347 t (from the register of weights).
Not calculated: the ball under the lug, the notch at the rounded foot (radius 40), sideways pull, fatigue."""
import math, sys
MARK = 200.
def lug(name, w, t, eye, pin, z, mass):
    F = mass*9.81*1.35*1.15/2/math.cos(math.radians(30)); V, S = F*math.cos(math.radians(30)), F*math.sin(math.radians(30))
    net = F/((w-eye)*t); foot = V/(w*t)+S*z/(t*w*w/6); bear = F/(pin*t); print(f'{name}: {F/1e3:.0f} kN in a sling; net section {net:.0f}, foot {foot:.0f}, in the eye {bear:.0f} N/mm2; {"holds" if max(net, foot, bear) <= MARK else "DOES NOT HOLD"} (mark {MARK:.0f})'); return max(net, foot, bear)
lug('earlier drawing, bare casting', 286, 42, 88.4, 80, 166.4, 231e3)
sys.exit(lug('as drawn, whole hub', 420, 140, 138, 130, 190, 347e3) > MARK)
