"""Pulling frame for the sea cables: stands on the working deck (z 9.3 m) over one hatch, pulls a cable up through its tube, then goes round by half a turn over the other hatch. A TOOL: it leaves when both cables hang in their clamps,
so it is not one of the machine's modules. Drawn into its own folder, never into mod/ of the machine:   python crew/puller_test.py   (draws; on the farm it also tests it against the machine: crew/puller_farm.sh)
PULLER_SIDE=1 (tube at x +1300, as drawn) or -1. Frame of the drawing: origin on the axis of the tube, on the floor of the working deck; u towards the middle of the tower, z up.
Drawn at the end of the pull: the cable stands 8 m above its clamp. Winch and pulley sit on one frame, so the rope pulls inside the frame and the deck feels only the pull of the cable and the weight.
Rope and cable are running bodies: they bend while they move, so only the place drawn is judged.
Not drawn: pump and hoses of the winch, guard for its driver, guard rail of the hatch. The winch drum holds 200 m of rope (assumed).
The hatches 500 x 500 mm, their guard rail and the two beams HEB 240 under the feet of the frame are drawn in transition.py; the test leaves out the lids, which lie beside the hatches while a cable is pulled.
Millimetres; every size is ours. Nothing has been built."""
import math, os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cad")] if __name__ == "__main__" else []      # run alone it prints its sums
from build123d import *
from lib import Part
import kit as K
REPLACES = []; OPEN = {}; COAT = {}
SIDE = int(os.environ.get('PULLER_SIDE', 1)); XJ, YJ, ZD = 1300., -900., 9300.
PULL, LIMIT = 40., 50.                                                    # kN: pull by hand estimate (weight and friction assumed); the winch gives way at 1.25 times that
CLAMP, FREE = 4138., 8000.                                                # upper face of the lower armour clamp; cable wanted above it
ZE = CLAMP+FREE-ZD                                                        # end of the cable
UP, RP, RR = 200., 200., 10.                                              # pulley: axis beside the tube, radius to the middle of the rope; rope 20 mm
ZP = ZE+1000.                                                             # height of the pulley's axis
UD, ZW, RB, RF = 700., 420., 200., 340.                                   # drum: axis, barrel, flange; rope lies on it up to r 290
RH = 120.                                                                 # pulling head
BORE = 280.                                                               # narrowest way it needs: hangoff_body and hangoff_base as drawn
S1, S2, LV = 290., -320., 300.                                            # legs
def L(x=0, y=0, z=0, rx=0, ry=0, rz=0): return Location((x, y, z), (rx, ry, rz))
def along(p, q, a, t):
    """square tube from p to q"""; p, q = Vector(*p), Vector(*q); return K.box((q-p).length, a, a, t).moved(Plane(origin=p, x_dir=q-p, z_dir=Vector(0, 0, 1) if abs((q-p).Y) > 1 else Vector(0, 1, 0)).location)
def ybeam(u, z, h, b, tw, tf, l): return K.ibeam(l, h, b, tw, tf).moved(L(u, -l/2, z, 0, 0, 90))
def bore(v0, v1, r, u, z): return K.rod((u, v0, z), (u, v1, z), r)
def frame():
    zt = ZP-250.                                                          # top of the cross heads: the pulley turns over them
    s = None; q = [K.ibeam(1990, 120, 80, 6, 10).moved(L(-900, v, 70)) for v in (LV, -LV)]+[ybeam(u, 70, 120, 80, 6, 10, 2*LV-4) for u in (-860, 1060)]
    q += [K.box(zt-120-129.5+1, 80, 80, 6).moved(L(u, v, 129.5, 0, -90, 0)) for u in (S1, S2) for v in (LV, -LV)]
    q += [ybeam(u, zt-60, 120, 80, 6, 10, 2*LV+80) for u in (S1, S2)]
    q += [K.cube(S2-50, S1+90, v-10, v+10, zt-.5, ZP+90) for v in (55, -55)]                             # two plates that carry the pin
    q += [along((S2+20, v, 190), (S1-20, v, 1500), 50, 4) for v in (LV, -LV)]+[along((S2+20, v, zt-160), (S1-20, v, 1560), 50, 4) for v in (LV, -LV)]
    q += [along((u, -LV+30, z), (u, LV-30, z), 50, 4) for u in (S1, S2) for z in (1530,)]
    for a in q: s = a if s is None else s+a
    s = s-bore(-90, 90, 30.2, UP, ZP)
    s = s-[K.cyl(11, 60, 100, UD+a, v+b) for a in (-130, 130) for v in (LV, -LV) for b in (-24, 24)]
    return K._one(s)
def side_plate():
    """one bearing plate with its foot; v = 0 in the middle of the skid"""
    s = K.cube(UD-170, UD+170, -10, 10, 144, ZW+110)+K.cube(UD-170, UD+170, -40, 40, 130.1, 146)
    return K._one(s-bore(-20, 20, 40.2, UD, ZW)-[K.cyl(11, 40, 120, UD+a, b) for a in (-130, 130) for b in (-24, 24)])
def rope():
    return K.pipe([(UP+RP, 0, ZW), (UP+RP, 0, ZP+RP), (UP-RP, 0, ZP+RP), (UP-RP, 0, ZE+470)], 2*RR, RP-.05)
def parts(P_, N):
    out = []; B = L(SIDE*XJ, YJ, ZD, 0, 0, 180 if SIDE > 0 else 0)
    def add(name, mat, shape, what, held='', at=None): out.append(Part(name, mat, 'world', shape, at=[B*l for l in at] if at else [B], what=what, held_by=held, group='puller'))
    add('puller_pad', 'rubber', lambda: K.cube(-50, 50, -40, 40, .1, 9.9), 'rubber pad under the frame, over a deck beam', 'the frame stands on it by its weight and by the pull', [L(u, v) for u in (XJ-700, XJ-2100) for v in (LV, -LV)])
    add('puller_frame', 'steel_yellow', frame, 'frame that carries pulley and winch, welded; goes in through the open top')
    add('puller_winch_plate', 'steel_yellow', side_plate, 'bearing plate of the winch', 'four M20 each', [L(0, v) for v in (LV, -LV)])
    BO = [L(UD+a, v+b, 146) for a in (-130, 130) for v in (LV, -LV) for b in (-24, 24)]
    add('puller_winch_bolt', 'zinc_flake', lambda: K.bolt(20, 60), 'M20 of the winch', 'nut', BO); add('puller_winch_nut', 'zinc_flake', lambda: K.nut(20).moved(L(0, 0, -42.1)), 'nut M20 of the winch', '', BO)
    def drum(): return K.rev([(0, -330), (40, -330), (40, -235), (90, -235), (RF, -235), (RF, -215), (RB, -215), (RB, 215), (RF, 215), (RF, 235), (90, 235), (40, 235), (40, 420), (0, 420)]).moved(L(UD, 0, ZW, -90))
    add('puller_drum', 'steel_machined', drum, 'drum of the winch with its shaft')
    add('puller_rope_pack', 'steel_bare', lambda: K.tube(290, RB+.1, 429).moved(L(UD, -214.5, ZW, -90)), 'rope on the drum, 200 m, drawn as one body')
    add('puller_motor', 'paint_dark', lambda: K._one(K.rev([(40.3, 0), (150, 0), (150, 25), (110, 25), (110, 150), (0, 150), (0, 111), (40.3, 111)]).moved(L(UD, LV+10.1, ZW, -90))), 'hydraulic motor of the winch, with its brake', 'on the bearing plate')
    add('puller_limiter', 'paint_red', lambda: K.cube(UD-60, UD+60, LV+45, LV+145, ZW+110.1-.0, ZW+190), f'load limiter: a valve that lets the winch give way at {LIMIT:.0f} kN on the rope', 'on the motor')
    add('puller_sheave', 'steel_machined', lambda: K.rev([(30.3, -44), (60, -44), (60, -22), (228, -22), (228, -14), (190, -RR-.2), (190, RR+.2), (228, 14), (228, 22), (60, 22), (60, 44), (30.3, 44)]).moved(L(UP, 0, ZP, -90)), 'pulley 400 mm')
    add('puller_pin', 'steel_ground', lambda: K.rev([(0, -85), (30, -85), (30, 65.2), (42, 65.2), (42, 80), (0, 80)]).moved(L(UP, 0, ZP, -90)), 'pin of the pulley: measures the pull', 'collar and split pin')
    add('puller_pin_clip', 'steel_machined', lambda: K.tube(42, 30.1, 12).moved(L(UP, -77.2, ZP, -90)), 'collar that keeps the pin', 'split pin')
    add('puller_rope', 'steel_bare', rope, 'steel rope 20 mm: a running body, drawn where it stands at the end of the pull')
    def head(): return K._one(K.rev([(80.2, ZE-420), (RH-12, ZE-420), (RH, ZE-400), (RH, ZE), (45, ZE+90), (0, ZE+90), (0, ZE+.2), (80.2, ZE+.2)])+K.cube(-40, 40, -18, 18, ZE+80, ZE+200)-bore(-30, 30, 20.2, 0, ZE+155))
    add('puller_head', 'steel_machined', head, f'pulling head {2*RH:.0f} mm, clamped on the armour of the cable; its size is ours, no maker\'s figure was found')
    add('puller_swivel', 'steel_machined', lambda: K._one(K.cyl(48, 260, ZE+110)-K.cube(-60, 60, -18.5, 18.5, ZE+100, ZE+215)-bore(-60, 60, 20.2, 0, ZE+155)), 'swivel: lets the rope untwist')
    add('puller_swivel_pin', 'steel_ground', lambda: bore(-47, 47, 20, 0, ZE+155), 'pin between head and swivel')
    add('puller_socket', 'steel_machined', lambda: K.rev([(0, ZE+370.1), (40, ZE+370.1), (40, ZE+440), (22, ZE+560), (RR+.1, ZE+560), (RR+.1, ZE+469.9), (0, ZE+469.9)]), 'socket on the end of the rope', 'screwed into the swivel')
    add('puller_cable', 'cable_black', lambda: K.cyl(80, ZE-(4044.6-ZD), 4044.6-ZD), 'sea cable 160 mm: a running body, drawn where it stands at the end of the pull')
    return out
def strength(weight):
    """kN, m, MPa. The rope stands at the limiter's pull; g = 1.5 on it. S355, 1.1 on the material; bolts and pins 1.25 (from memory)"""
    F, g = LIMIT, 1.5; m = 1e-3; r = {}; a, b = (XJ-700)*m, (XJ-2100)*m; G = weight*9.81e-3; r['deck, kN on the two beams together, pull and weight, no factor'] = (F+G, None)
    Ra = F*(0-b)/(a-b); r['  of it from the pull: beam at |x| = 700'] = (Ra, None); r['  of it from the pull: beam at |x| = 2100'] = (F-Ra, None); r['frame and pin of the pulley, kN'] = (2*F, None)
    s1, s2 = S1*m, S2*m; R1 = 2*F*(UP*m-s2)/(s1-s2); R2 = 2*F-R1; M = max(abs((F-Ra)*(s2-b)), abs((F-Ra)*(s1-b)-R2*(s1-s2)))
    W = (80*120**3-74*100**3)/12/60; r['skid, bending'] = (g*M/2*1e6/W, 355/1.1); r['leg, press'] = (g*R1/2*1e3/(80**2-68**2), 355/1.1)
    A = 80**2-68**2; I = (80**4-68**4)/12; l = ZP-370; Pe = math.pi**2*210e3*I/l**2/1e3; r['leg against buckling, held at foot and head only'] = (g*R1/2, Pe/1.1)
    r['cross head, bending'] = (g*R1/2*(LV-55)*1e3/W, 355/1.1); h = 340.; r['pin plate, bending'] = (g*F*(UP-S2)*(S1-UP)/(S1-S2)*1e3/(20*(h**3-60.4**3)/12/(h/2)), 355/1.1)
    r['pin plate, pressure of the pin'] = (g*F*1e3/60/20, 1.5*355/1.1); r['pin, bending'] = (g*2*F/4*110*1e3/(math.pi*60**3/32), 1.5*600/1.25); r['pin, shear'] = (g*F*1e3/(math.pi*30**2), .6*800/1.25)
    r['rope 20 mm, kN with factor 5 against breaking 250 (from memory)'] = (F, 250/5); T = F*.3; r['winch shaft, twist'] = (g*T*1e6/(math.pi*80**3/16), 600/3**.5/1.1)
    r['winch foot, pull on the worst pair of M20 8.8, kN a bolt'] = (g*(F/2+F/2*(UD-UP-RP)*m/.26*2)/4, .9*.8*245/1.25)
    return r
if __name__ == '__main__':
    import sys; w = float(sys.argv[1]) if len(sys.argv) > 1 else 1500.
    print(f'pull {PULL:.0f} kN (estimate), limiter {LIMIT:.0f} kN, weight {w:.0f} kg; pulley axis at z {(ZD+ZP)/1e3:.2f} m, top of the frame {(ZD+ZP+90)/1e3:.2f}, end of the cable {(ZD+ZE)/1e3:.2f}; largest head through {BORE:.0f} mm with 10 mm of air: {BORE-20:.0f} mm')
    for k, (a, b) in strength(w).items(): print(f'{k:66s} {a:8.1f}'+(f' of {b:7.1f}  {a/b:.0%}' if b else ''))
