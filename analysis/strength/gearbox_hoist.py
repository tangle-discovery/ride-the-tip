"""Jib, rail and hoists in the hub that carry a pitch gearbox, one tonne, over people (crew/hub.py service()). The way itself is run by crew/checks/gearbox.py.
Sums with the drawn sections. Load: what crew/checks/gearbox.py moves (weighed from the meshes) with planets, oil and yoke that are not drawn added by estimate; dynamic factor 1.25 (hand hoist, EN 13155 region of values, from memory), load factor 1.5. Steel S235, 235 N/mm2, screws 8.8.
The 250 kg are a guess and decide the hoist. Factors, fatigue classes and the eye bolt are from memory. Nobody stands under the load, even with every sum below 1, and the rotor is locked before anything is loosened.
Alone: python analysis/strength/gearbox_hoist.py      writes results_gearbox_hoist.json. As a chapter of run_all: add 'gearbox_hoist' to CHAPTERS."""
import math, json
from pathlib import Path
E, G_, FY, FUB = 210e3, 81e3, 235., 800.; g = 9.81
DRAWN, EXTRA = 953., 250.                     # kg: gearbox without motor and brake from the meshes; planet wheels, oil, yoke: estimated
W = (DRAWN+EXTRA)*g; F = W*1.25*1.5           # N
TILT = math.radians(13)                       # the axis of the drive against the plumb line with the blade down
def ibeam(h, b, tw, tf, r):
    I = lambda *q: sum(q); hw = h-2*tf; A = 2*b*tf+hw*tw; Iy = (b*h**3-(b-tw)*hw**3)/12; Iz = (2*tf*b**3+hw*tw**3)/12; It = (2*b*tf**3+hw*tw**3)/3*1.15; Iw = Iz*(h-tf)**2/4; Wpl = b*tf*(h-tf)+tw*hw**2/4
    return dict(A=A, Iy=Iy, Iz=Iz, It=It, Iw=Iw, Wy=2*Iy/h, Wz=2*Iz/b, Wpl=Wpl)
def ltb(s, L, C1=1.35, alpha=.21):            # EN 1993-1-1, 6.3.2.2, curve a (rolled, h/b below 2): load in the middle, taken at the height of the shear centre although it hangs below it (safe side)
    k = math.pi**2*E*s['Iz']/L**2; M = C1*k*math.sqrt(s['Iw']/s['Iz']+G_*s['It']/k); l = math.sqrt(s['Wpl']*FY/M); p = .5*(1+alpha*(l-.2)+l*l); x = min(1, 1/(p+math.sqrt(p*p-l*l))); return M, x, x*s['Wpl']*FY/1.0
def sums(L=7340.):                              # L: free length of the rail, mm; as a chapter it is read from the drawn beam
    u, n = {}, {}; tube = lambda D, t: math.pi/32*(D**4-(D-2*t)**4)/D; arm = 1199.
    b, t = 140., 8.; Wb = (b**4-(b-2*t)**4)/(6*b); n['arm_MPa'] = F*(arm-97)/Wb; u['jib arm, box 140 x 140 x 8, bending'] = n['arm_MPa']/FY
    lever = 3400-1035.; side = W*1.25*math.sin(TILT)*1.5; M = F*math.cos(TILT)*arm+side*lever; n['column_MPa'] = M/tube(168, 10); u['jib column, tube 168 x 10, bending with the 13 degrees of lean'] = n['column_MPa']/FY
    n['column_bolt_N'] = M/(3*120); u['six M20 under the column'] = n['column_bolt_N']/(.9*FUB*245/1.25)
    n['socket_N'] = M/(2*280); u['two of the four legs of the foot, box 60 x 60 x 5'] = n['socket_N']/(1100*FY)
    n['plate_MPa'] = n['socket_N']*2*250/4/(360*30**2/6); u['plate of 30 mm between its ribs under the foot, ribs not counted'] = n['plate_MPa']/FY
    n['arm_eye_MPa'] = F/(20*2*21.5); u['eye of the arm, 20 mm'] = n['arm_eye_MPa']/FY
    s = ibeam(171, 180, 6, 9.5, 0); Mr = F*L/4+35.5*g*1.35*L**2/8/1000; Mcr, x, Mb = ltb(s, L); n.update(rail_kNm=Mr/1e6, rail_MPa=Mr/s['Wy'], rail_tilt_buckling_factor=x, rail_sag_mm=W*L**3/(48*E*s['Iy'])); Ms = W*1.25*math.sin(math.radians(3))*1.35*L/4; n['rail_side_MPa'] = Ms/(2*9.5*180**2/6); u['rail HEA 180 over 7.3 m, sideways buckling, with the pull across from 3 degrees of lean'] = Mr/Mb+n['rail_side_MPa']/FY
    i = ibeam(200, 100, 5.6, 8.5, 0); n['an_IPE_200_would_be_at'] = (F*L/4)/ltb(i, L)[2]
    n['flange_MPa'] = 6*(F/4)*43/(9.5**2*2*(43+30)); u['lower flange of the rail under four wheels'] = n['flange_MPa']/FY
    n['rail_bolt_N'] = F/4; u['four M20 at an end of the rail, all load at that end'] = F/4/(.6*FUB*245/1.25)
    # the rail also turns with the rotor, 25 years: its own weight bends it across the web once a turn
    # Constant swing, about 1e8 turns: under the limit for constant amplitude (0.737 of the detail class, EN 1993-1-9) it never cracks. Welds class 71, rolled steel 160, divided by 1.35
    weld, plain = .737*71/1.35, .737*160/1.35; q = 2*35.5*g/1000*L**2; n['rail_swing_middle_MPa'] = math.hypot(q/8/s['Wz'], q/8/s['Wy']); n['rail_swing_end_MPa'] = math.hypot(q/12/s['Wz'], q/12/s['Wy'])      # middle as if the ends could turn, ends as if they could not
    u['rail, own weight at every turn, fatigue in the middle'] = n['rail_swing_middle_MPa']/plain; u['rail, own weight at every turn, fatigue of the welds at the ends'] = n['rail_swing_end_MPa']/weld
    n['jib_swing_MPa'] = 2*(42.*g*620+130*g*1200)/tube(168, 10); u['jib, own weight at every turn, fatigue of the weld at its foot'] = n['jib_swing_MPa']/weld
    # screws of the rail, M20 8.8, tightened to 0.7 x 800 x 245 = 137 kN; a quarter of an outer pull reaches a tightened screw (assumed), class 50. Rear end: rail at r 1690, screws at r 1450, 120 mm further back
    PRE = .7*FUB*245; Mb_ = 35.5*g/1000*L**2/12; half = 35.5*g*L/2000; pull = (Mb_+half*120)/(2*100); n['rail_bolt_pull_own_weight_N'] = pull; n['rail_bolt_swing_MPa'] = 2*pull*.25/245; u['screws of the rail, own weight at every turn, fatigue, tightened'] = n['rail_bolt_swing_MPa']/(.737*50/1.35); n['rail_bolt_swing_if_loose_MPa'] = 2*pull/245
    n['rail_step_Nmm'] = F*250; u['step at the rear end of the rail, two plates of 16 mm, load beside it'] = n['rail_step_Nmm']/(2*16*200**2/6)/FY; n['rail_bolt_pull_load_N'] = F*250/(2*100); u['screws at the rear end, load beside it, against opening'] = n['rail_bolt_pull_load_N']/(.9*PRE)
    # yoke: bar 40 x 20 over 200 mm, both hooks can sit in its middle; its two uprights stand 66 mm inside the screws of the plate. Trolley: axle of 44 mm over 196 mm
    n['yoke_bar_MPa'] = F*200/4/(20*40**2/6); u['lifting yoke, bar'] = n['yoke_bar_MPa']/FY; n['yoke_plate_MPa'] = F/2*66/(150*20**2/6); n['yoke_weld_MPa'] = math.hypot(F/2/(2*80*5), F*200/8/(2*5*80**2/6))*math.sqrt(3); u['lifting yoke, weld between bar and uprights, two runs of 80 mm, throat 5 (throat assumed)'] = n['yoke_weld_MPa']/(360/(.8*1.25)); u['lifting yoke, plate between uprights and screws'] = n['yoke_plate_MPa']/FY; u['lifting yoke, four of its twelve M16'] = F/4/(.9*FUB*157/1.25)
    n['trolley_axle_MPa'] = F*196/4/(math.pi/32*44**3); u['trolley, axle'] = n['trolley_axle_MPa']/FY; n['trolley_axle_of_28_mm_MPa'] = F*196/4/(math.pi/32*28**3)
    n['socket_weld_MPa'] = n['socket_N']/(4*240); u['welds of the foot, 4 mm all round'] = n['socket_weld_MPa']/(360/(math.sqrt(3)*.8*1.25)); n['socket_weld_swing_MPa'] = 2*(42.*g*620+130*g*1200)/(2*280)/(4*240); u['welds of the foot, own weight at every turn, fatigue, class 36'] = n['socket_weld_swing_MPa']/(.737*36/1.35)
    n['guide_line_N'] = W*1.25*math.sin(TILT); u['eye bolt M24 for the guide line, pulled across'] = n['guide_line_N']/(.5*1800*g)          # DIN 580: 1800 kg straight, half across; from memory
    n['hold_back_on_rail_N'] = W*math.sin(math.radians(6)); u['hoist and trolley of 1.5 t'] = (DRAWN+EXTRA)/1500
    return u, n
def main():
    u, n = sums(); r = dict(rule='nobody stands under the load; rotor locked with the blade down before anything is loosened', load_kg_drawn=DRAWN, load_kg_estimated_for_planets_oil_yoke=EXTRA, load_kg=DRAWN+EXTRA, design_load_kN=round(F/1000, 1), use={k: round(v, 2) for k, v in u.items()}, numbers={k: round(v, 3) for k, v in n.items()}); (Path(__file__).parent/'results_gearbox_hoist.json').write_text(json.dumps(r, indent=1)); print(json.dumps(r, indent=1))
if __name__ == '__main__': main()
else:
    from base import kind, out                # not *: base has other values under E, FY
    @kind('gearbox_hoist', 'Jib, rail and hoists that carry a pitch gearbox through the hub', 'hub.hub_jib_* hub.hub_rail_* hub.hub_trolley hub.hub_chain_hoist hub.hub_lift_yoke', 'people and spare parts', 'gearbox of 1.2 t x 1.25 x 1.5', 'crew/checks/gearbox.py', 'EN 1993-1-1')
    def _():
        import geo; u, n = sums(float(max(geo.own('hub.hub_rail_beam')))*1e3); k = max(u, key=u.get); return out(u[k], k, f'{len(u)} places', **{a.replace(' ', '_').replace(',', ''): b for a, b in u.items()})
