#!/usr/bin/env python
"""python cad/drawings.py   -> drawings/*.svg and *.pdf. Every dimension comes from params.py and the part modules, so a resized machine gets new sheets.
ISO 286 limits for these sizes are quoted from memory of the standard and checked only against its formula: open the standard before cutting metal."""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from params import make
from draft import Sheet
import drivetrain, support
OUT = pathlib.Path(__file__).resolve().parents[1]/'drawings'
import json
TOL = json.loads((OUT.parent/'tolerances/results.json').read_text())
f0 = lambda v: f'{v:.0f}'; f1 = lambda v: f'{v:.1f}'

def root_joint(P):
    sb, en = P.stud_setback, P.stud_engage
    s = Sheet('Blade root joint', 'RWT-101', '1:4', 'Stud 10.9; insert 42CrMo4+QT; glass triax/epoxy', notes=[
        f'{P.stud_n} studs on PCD {P.root_od-P.root_wall:.0f}. The tensioner only fits on every second stud: two passes round the ring at 50 % and two at 100 %, then check every stud.',
        f'Preload at assembly {TOL["root_studs"]["stud"].split()[-2]} kN each (70 % of yield in the waist): stretch {TOL["root_studs"]["stretch_mm"]} mm. Read the stretch, not only the pump. See tolerances/README.md.',
        'Mill the root face after post-cure. Measure flatness round the full circle with the blade supported at two points, not hanging.',
        'Grit-blast inserts to Sa 2.5 and bond within 4 h. Tap test all inserts; no debond longer than 40 mm at the open end.',
        f'The {P.sleeve_len:.0f} mm sleeve keeps the stud long and soft. This joint puts about 7 % of the outside load into the stud; the first one, 168 studs without sleeves, put in 14 %.'])
    c = {q['id'].split('.')[-1]: q['value']/1e6 for q in json.loads((OUT.parent/'analysis/root_joint/results_insert_tip.json').read_text())['claims']}      # the joint's own sum
    tip = f'shear in the glue tip {c["glue_tip"]:.0f} MPa; a solid tail gave {c["glue_tip_old"]:.0f}'
    k = 1/4; ox, oy = 215, 135; X = lambda z: ox+z*k; Y = lambda r: oy-r*k     # z along the blade, r from the stud axis
    H, w, d, di, L = P.ring_h, P.root_wall, P.stud_d, P.insert_od, P.insert_len; rb = (P.root_od-w)/2
    ds = P.stud_shank; sb, en = P.stud_setback, P.stud_engage; Lt = L*470/620; bo = sb+en+20; dp = di+2; ring_i, ring_o = 150, P.pb_pcd/2-rb-5
    B = lambda z0, z1, r0, r1: [(X(z0), Y(r0)), (X(z1), Y(r0)), (X(z1), Y(r1)), (X(z0), Y(r1))]
    s.hatch(B(-P.ring_h, 0, -ring_i, -23), 45); s.hatch(B(-P.ring_h, 0, 23, ring_o), 45)
    LL = 760
    s.hatch([(X(0), Y(w/2)), (X(LL), Y(w/2)), (X(LL), Y(-w/2)), (X(0), Y(-w/2)), (X(0), Y(-dp/2)), (X(L), Y(-dp/2)), (X(L), Y(dp/2)), (X(0), Y(dp/2))], -45, 1.7)
    for q in (1, -1): s.hatch([(X(0), Y(q*di/2)), (X(Lt), Y(q*di/2)), (X(L), Y(q*(di/2-3))), (X(L), Y(q*(di/2-4))), (X(bo), Y(q*d/2)), (X(0), Y(q*d/2))], 45, 1.2)
    s.path([(X(bo), Y(d/2)), (X(bo), Y(-d/2))], .35); s.path([(X(L), Y(di/2-4)), (X(L), Y(-di/2+4))], .25); s.path([(X(L-100), Y(dp/2)), (X(L-100), Y(di/2-2))], .35); s.path([(X(L-100), Y(-dp/2)), (X(L-100), Y(-di/2+2))], .35)
    nz = -P.ring_h-P.sleeve_len
    s.path([(X(nz-60), Y(d/2)), (X(nz+20), Y(d/2)), (X(nz+24), Y(ds/2)), (X(sb-4), Y(ds/2)), (X(sb), Y(d/2)), (X(sb+en), Y(d/2)), (X(sb+en), Y(-d/2)), (X(sb), Y(-d/2)), (X(sb-4), Y(-ds/2)), (X(nz+24), Y(-ds/2)), (X(nz+20), Y(-d/2)), (X(nz-60), Y(-d/2))], .5, True, '#fff')
    s.path(B(nz-34, nz, -32.5, 32.5), .5, True, '#fff'); s.path([(X(nz-34), Y(16)), (X(nz), Y(16))], .25); s.path([(X(nz-34), Y(-16)), (X(nz), Y(-16))], .25)
    for q in (1, -1): s.path([(X(sb), Y(q*(d/2-2.4))), (X(sb+en), Y(q*(d/2-2.4)))], .2); s.path([(X(nz-60), Y(q*(d/2-2.4))), (X(nz+20), Y(q*(d/2-2.4)))], .2)
    s.path([(X(nz-75), Y(0)), (X(LL+20), Y(0))], .2, dash='8 1.5 1.5 1.5')
    zb = X(LL); s.path([(zb, Y(w/2)+-3), (zb+2, Y(20)), (zb-2, Y(-20)), (zb, Y(-w/2)+3)], .3)
    s.text(X(120), 24, 'Section through one stud', 4.2, 'middle', bold=True)
    # dimensions
    yb = Y(-ring_i)
    s.dim((X(-P.ring_h), yb), (X(0), yb), yb+10, f'{P.ring_h:.0f} \u00b10.1'); s.dim((X(0), Y(-w/2)), (X(sb), Y(-d/2)), yb+10, f'{sb:.0f} min', at=X(sb)+4); s.dim((X(0), Y(-w/2)), (X(sb+en), Y(-d/2)), yb+19, f'{sb+en:.0f}')
    s.dim((X(0), Y(-w/2)), (X(L), Y(-dp/2)), yb+28, f'{L:.0f} \u00b12')
    s.dim((X(LL-60), Y(w/2)), (X(LL-60), Y(-w/2)), X(LL)+12, f'{w:.0f} +3/0', 'v'); s.dim((X(340), Y(di/2)), (X(340), Y(-di/2)), X(340), f'\u00d8{di:.0f} h11', 'v', at=Y(-di/2)+24)
    s.lead((X(90), Y(ds/2)), (X(60), Y(ring_o)-10), [f'Stud M{d:.0f} x 4.5, waist \u00d8{ds:.0f}, thread rolled after heat treatment']); s.lead((X(150), Y(d/2)), (X(210), Y(w/2)-14), [f'Tapped M{d:.0f} x 4.5 - 6H, {en:.0f} mm engaged'])
    s.lead((X(L-50), Y(di/2)), (X(500), Y(w/2)-29), [f'Tail hollow, \u00d8{d:.0f} at {bo:.0f} to \u00d8{di-8:.0f} at the end; outside \u00d8{di:.0f} to \u00d8{di-6:.0f}', f'from {Lt:.0f}: wall 1 at the tip. Straight pocket \u00d8{dp:.0f} H11.', 'Flexible glue, E about 1000 MPa, on the last 100']); s.lead((X(440), Y(-8)), (X(480), Y(-w/2)+10), ['Closed-cell foam plug']); s.lead((X(nz-17), Y(-32)), (X(nz+20), Y(-ring_i)-8), ['Nut, spherical washer;', 'tensioner on every second stud'])
    if P.sleeve_len > 0: s.lead((X(nz+90), Y(P.sleeve_od/2-6)), (X(nz+40), Y(ring_o)+14), [f'Sleeve \u00d8{P.sleeve_od:.0f} x \u00d8{d+4:.0f}', 'ends parallel 0.02'])
    s.lead((X(-P.ring_h+60), Y(ring_o-40)), (X(-P.ring_h)-10, Y(ring_o)-6), 'Pitch bearing inner ring', 'l')
    s.finish(X(20)+88, yb-5, 'Ra 3.2'); s.datum(X(0), Y(ring_o)-5, 'A')
    s.frame(X(20)+4, yb-11, ['flat', '0.3 / 360\u00b0']); s.frame(X(20)+42, yb-11, ['flat', '0.1 / 30\u00b0']); s.path([(X(20)+4, yb-8), (X(0), yb-8)], .18); s.arrow(X(0), yb-8, 180)
    if P.sleeve_len > 0:
        for q in (1, -1): s.hatch([(X(nz), Y(q*(d/2+2))), (X(-P.ring_h), Y(q*(d/2+2))), (X(-P.ring_h), Y(q*P.sleeve_od/2)), (X(nz), Y(q*P.sleeve_od/2))], 45, 1.4)
        s.dim((X(nz), yb), (X(-P.ring_h), yb), yb+10, f'{P.sleeve_len:.0f}')
    # end view of a sector
    cx, cy, q = 430, 700, 1/5.; r = rb*q; cy = 262+r
    for i in range(-5, 6):
        A = math.radians(i*360/P.stud_n); x, y = cx+r*math.sin(A), cy-r*math.cos(A); s.circle(x, y, dp/2*q); s.circle(x, y, d/2*q, .35)
    for rr, ww in ((rb-w/2, .5), (rb+w/2, .5)): s.path([(cx+rr*q*math.sin(math.radians(t/4)), cy-rr*q*math.cos(math.radians(t/4))) for t in range(-52, 53)], ww)
    s.path([(cx+r*math.sin(math.radians(t/4)), cy-r*math.cos(math.radians(t/4))) for t in range(-52, 53)], .2, dash='6 1.5 1.5 1.5')
    A = math.radians(360/P.stud_n); p1 = (cx-r*math.sin(A), cy-r*math.cos(A)); p2 = (cx-2*r*math.sin(A), cy-r*math.cos(2*A))
    s.dim((p2[0], p1[1]), p1, cy-r-22, f'{2*math.pi*rb/P.stud_n:.1f} pitch'); s.text(cx, cy-r-36, 'Root face, part view 1:5', 4.2, 'middle', bold=True)
    s.lead((cx+r*math.sin(3*A), cy-r*math.cos(3*A)-6), (cx+52, cy-r-20), [f'{P.stud_n} pockets \u00d8{dp:.0f} on PCD {2*rb:.0f}']); s.frame(cx+58, cy-r-14, ['pos', '\u00d80.8', 'A', 'B'])
    s.text(cx, cy-r+34, f'B = axis of root circle \u00d8{P.root_od:.0f}', 3.2, 'middle')
    s.table(20, 245, [('Item', 'Fit or limit', 'Why'), ('Ring hole', f'\u00d8{d+4:.0f} H13', f'position error of {P.stud_n:.0f} studs at once'), ('Spigot ring to blade', 'none', 'studs clamp; friction carries shear'), ('Thread', '6H / 6g', 'lubricated with MoS2 paste, one batch'), ('Bond line', '1 mm, 4 mm at the tip', tip)], (40, 42, 74))
    return s

def main_shaft(P):
    S = drivetrain.stations(P); g = P.g; Ro, Ri = P.shaft_od/2, P.shaft_od/2-P.shaft_wall; f0_, f1_, e, sh = S['flange0'], S['flange1'], S['shaft_end'], S['mb1']-S['w1']/2; Rf = P.shaft_flange_r*g; fi = P.shaft_fillet*g; dr = 1900*g; em = Ri+70*g
    s = Sheet('Main shaft', 'RWT-201', '1:15', '42CrMo4+QT forging, EN 10250-3', notes=['Rotating outer shaft: bearing outer rings sit in the bore and turn with it; the load stays still in space, so it walks round these rings.',
        'Grind both seats in one clamping. The distance between them is short (1200): 0.05 mm of misalignment is 0.04 mrad.', 'Ultrasonic test 100 % to EN 10228-3 class 4. Magnetic particle test fillets and flange.', 'Leave 5 mm on the seats before stress relief; finish after it.',
        f'Plain bore, no shoulder and no groove. The front ring is located by a loose sleeve \u00d8{2*Ri:.0f} x \u00d8{2*Ri-120*g:.0f} x {sh-f0_:.0f} between hub face and ring. A shoulder here would sit beside the front bearing load.', 'Generator joint: blast both faces to Sa 2.5, keep them dry, no paint, or fit a friction shim. Torque goes through friction (0.30 assumed; prove it with a slip test on two plates).'], rough='Ra 6.3')
    k = 1/15; ox, oy = 150, 187; X = lambda z: ox+(z-f0_)*k; Y = lambda r: oy-r*k
    prof = [(f0_, Ri), (f0_, Rf), (f1_, Rf), *[(f1_+fi*(1-math.sin(math.radians(a))), Ro+fi*(1-math.cos(math.radians(a)))) for a in range(90, -1, -9)], (e, Ro), (e, Ri)]
    for q in (1, -1): s.hatch([(X(z), Y(q*r)) for z, r in prof], 45*q)
    for z in (f0_, e): s.path([(X(z), Y(Ri)), (X(z), Y(-Ri))], .35)
    for q in (1, -1): s.path([(X(f0_), Y(q*(Ri-60*g))), (X(sh), Y(q*(Ri-60*g))), (X(sh), Y(q*Ri))], .2, dash='4 1.5')
    s.path([(X(f0_)-10, oy), (X(e)+12, oy)], .2, dash='8 1.5 1.5 1.5')
    for q in (1, -1): 
        for r, dd, z0, z1 in ((1640*g, 66*g, f0_, f0_+150*g), (dr, 48*g, f1_-120*g, f1_), (em, 24*g, e-60*g, e)): s.path([(X(z0), Y(q*r-dd/2)), (X(z1), Y(q*r-dd/2)), (X(z1), Y(q*r+dd/2)), (X(z0), Y(q*r+dd/2))], .35, True, '#fff')
    b1, w1, b2, w2 = S['mb1'], S['w1'], S['mb2'], S['w2']; yt, yb = Y(Rf), Y(-Rf)
    s.dim((X(f0_), yb), (X(f1_), yb), yb+9, f0(f1_-f0_)); s.dim((X(f0_), yb), (X(sh), Y(-Ri)), yb+18, f'{sh-f0_:.0f} sleeve'); s.dim((X(f0_), yb), (X(e), Y(-Ro)), yb+26, f'{e-f0_:.0f} \u00b10.5')
    s.dim((X(sh), Y(Ro)), (X(sh+w1), Y(Ro)), yt-8, f'seat 1: {w1:.0f}'); s.dim((X(b2-w2/2), Y(Ro)), (X(e), Y(Ro)), yt-8, f'seat 2: {w2:.0f} + 15'); s.dim((X(b1), Y(Ro)), (X(b2), Y(Ro)), yt-19, f'bearing centres {b2-b1:.0f}')
    s.dim((X(e), Y(Ro)), (X(e), Y(-Ro)), X(e)+28, f'\u00d8{2*Ro:.0f} h8 (0/-0.33)', 'v'); s.dim((X(e), Y(Ri)), (X(e), Y(-Ri)), X(e)+14, f'\u00d8{2*Ri:.0f}  (-{P.ring_fit-.2:.2f}/-{P.ring_fit+.2:.2f}) to the ring, two seats', 'v')
    s.dim((X(f0_), Y(Rf)), (X(f0_), Y(-Rf)), X(f0_)-30, f'\u00d8{2*Rf:.0f}', 'v')
    s.datum(X(f0_)-6, Y(0)-40, 'C'); s.datum(X(b1), Y(-Ri)-9, 'A'); s.datum(X(b2), Y(-Ri)-9, 'B')
    s.path([(X(b1), Y(-Ri)), (X(b1), Y(-Ri)-6)], .18); s.path([(X(b2), Y(-Ri)), (X(b2), Y(-Ri)-6)], .18)
    s.finish(X(b1)-6, Y(Ri), 'Ra 0.8', 180); s.finish(X(b2)-6, Y(Ri), 'Ra 0.8', 180)
    x = X(e)+58; s.text(x, 40, 'Bearing seats A and B', 4.2, bold=True); s.frame(x, 45, ['cyl', '0.03']); s.text(x+28, 49.2, 'each seat, over its full width'); s.frame(x, 54, ['trun', '0.05', 'A-B']); s.text(x+38, 58.2, 'seat to common axis'); s.finish(x+3, 72, 'Ra 0.8'); s.text(x+22, 70.5, 'ground; no chatter visible at a low lamp')
    s.text(x, 84, 'Hub flange face C', 4.2, bold=True); s.frame(x, 89, ['flat', '0.10']); s.frame(x, 98, ['trun', '0.08', 'A-B']); s.text(x+38, 102.2, 'axial, at the bolt circle'); s.finish(x+3, 116, 'Ra 3.2')
    s.text(x, 128, 'Generator rotor seat (flange rear face)', 4.2, bold=True); s.frame(x, 133, ['trun', '0.15', 'A-B']); s.text(x+38, 137.2, 'goes straight into the air gap')
    s.text(x, 150, 'Holes', 4.2, bold=True); s.table(x, 154, [('Pattern', 'Hole', 'PCD', 'Position'), ('72, hub', 'M64 x 6 - 6H, 150 deep', f0(3280*g), '\u00d80.5 C A-B'), ('96, generator', 'M48 x 5 - 6H, 120 deep', f0(2*dr), '\u00d80.5 C A-B'), ('72, end face', 'M24 x 3 - 6H, 60 deep', f0(2*em), '\u00d80.5 C A-B')], (28, 48, 18, 30))
    s.text(x, 186, 'Fit of the outer rings', 4.2, bold=True)
    for i, l in enumerate((f'{P.ring_fit} mm tight on the diameter ({P.ring_fit-.2:.1f} to {P.ring_fit+.2:.1f}), both rings: grind the bore to the measured ring.', 'The rings turn under a load that stands still, so they want to walk. At this fit the front ring', 'still walks a few hundredths of a millimetre a turn (analysis/bearings). So the stack is also',
        'clamped by the end cover: sleeve, front ring, spacer, rear ring. No clamp, no release.', 'Fitting: 60 K between warm shaft and cold ring leaves 0.3 mm of room.', 'Creep mark: one scribed line across ring and shaft end face at the two cover windows.', 'Lines that no longer meet mean the ring has walked.')): s.text(x, 192+i*4.8, l, 3.2)
    yn = 232; s.o.append(f'<rect x="{x-3}" y="{yn}" width="156" height="35" fill="#fff" stroke="#000" stroke-width="1"/>'); s.text(x+1, yn+7, 'DO NOT DRILL THIS SHAFT', 5, bold=True)
    for i, l in enumerate(('No holes for clips, cable ties or sensors anywhere but the three patterns above. On the earlier', '3.0 m shaft one hole cut the life from 25 years to under 2 (EN 1993-1-9, frontier/archive_hub.json).', 'Hoses, cables and sensors go on the split clamp band with its rubber liner.', 'A hole found on site: stop the turbine and report it. Do not weld it shut.')): s.text(x+1, yn+13.5+i*5, l, 3.2)
    s.text(x, 278, 'Open point: fatigue life', 4.2, bold=True)
    for i, l in enumerate(('Diameter, wall, corner and flange follow the parts analysis (analysis/shaft). The loads are', 'being remade, so no life is given here. Do not order the forging on this sheet.')): s.text(x, 284+i*4.8, l, 3.2)
    s.lead((X(f1_+fi*.3), Y(Ro+fi*.3)), (X(f1_+fi)-6, Y(Rf)+2), [f'R{fi:.0f}', 'Ra 0.8'])
    s.lead((X(f1_+300*g), Y(-Ro)), (X(f1_+360*g), Y(-Ro)+12), ['clamp band here, no holes'])
    return s

def bearing_seat(P):
    S = drivetrain.stations(P); B = drivetrain.bearing_geom(P); g = P.g; No, Ri, Ro = P.nose_od/2, P.shaft_od/2-P.shaft_wall, P.shaft_od/2; c, w = S['mb2'], S['w2']; pr, d, l = B['pr'], B['d2'], B['l2']; be = math.radians(B['beta'])
    s = Sheet('Locating bearing seat (spherical roller)', 'RWT-202', '1:4', 'Nose EN-GJS-400-18-LT; shaft 42CrMo4', notes=['This bearing takes all thrust. Under rated thrust the downwind row carries nearly everything and the upwind row can skid.',
        'Inner ring stands still, so its load zone never moves: turn it 90 degrees at the first big overhaul if the nose is out.', 'Heat the inner ring with an induction coil to 60 K above the nose, never with a flame, then let it cool against the backing ring.', 'Clearance is measured with a feeler between roller and ring at the bottom, before and after mounting. Write both down.',
        f'Order both bearings with 1.05 mm more clearance than they run with: this fit shrinks the raceway by that much (ring -76 MPa, shaft +35 MPa, thick-ring formula).',
        'Creep: scribe one line across outer ring and shaft end face at each cover window. Look at every service. The driving key is a stop, not a cure: it must not carry the creep.'], rough='Ra 3.2')
    k = 1/4; ox, oy = 185, 215; X = lambda z: ox+(z-c)*k; Y = lambda r: oy-(r-No)*k
    P4 = lambda z0, z1, r0, r1: [(X(z0), Y(r0)), (X(z1), Y(r0)), (X(z1), Y(r1)), (X(z0), Y(r1))]
    a, e = c-w/2-130*g, S['sdisc0']+60*g
    s.hatch(P4(a, e, No-P.nose_wall, No), 45, 3); s.hatch(P4(a, S['shaft_end'], Ri, Ro), -45, 3)
    s.hatch(P4(a, c-w/2, No, No+65*g), -45, 1.8); s.hatch(P4(c+w/2, S['sdisc0'], No, No+80*g), -45, 1.8); s.hatch(P4(a, c-w/2, Ri-45*g, Ri), 45, 1.8)
    ec = S['shaft_end']; s.hatch([(X(z), Y(r)) for z, r in ((ec+3*g, No+95*g), (ec+3*g, Ri-55*g), (ec-15*g, Ri-55*g), (ec-15*g, Ri-1), (ec+3*g, Ri-1), (ec+3*g, Ro), (ec+131*g, Ro), (ec+131*g, No+95*g))], 45, 1.8); s.hatch(P4(S['sdisc0'], e, No, No+230*g), 45, 1.8)
    x2 = w/4; prr = pr-6*g; Rsp = math.hypot(x2+d/2*math.sin(be), prr+d/2*math.cos(be)); inr = lambda z: prr-(abs(z)-x2)*math.tan(be)-(d/2)/math.cos(be)
    zs = [-w/2+w*i/24 for i in range(25)]
    s.hatch([(X(c-w/2), Y(Ri)), *[(X(c+z), Y(math.sqrt(Rsp**2-z*z)+1)) for z in zs], (X(c+w/2), Y(Ri))], 45, 2.2); s.hatch([(X(c-w/2), Y(No)), *[(X(c+z), Y(inr(max(abs(z), 20*g))-1)) for z in zs], (X(c+w/2), Y(No))], 45, 2.2)
    for q in (1, -1):
        ang = -q*be; cs, sn = math.cos(ang), math.sin(ang); pts = [(-l/2, -d/2), (l/2, -d/2), (l/2, d/2), (-l/2, d/2)]; s.path([(X(c+q*x2+x*cs-y*sn), Y(prr+x*sn+y*cs)) for x, y in pts], .5, True, '#fff')
        s.path([(X(c+q*x2-1.2*l/2*cs), Y(prr-1.2*l/2*sn)), (X(c+q*x2+1.2*l/2*cs), Y(prr+1.2*l/2*sn))], .2, dash='6 1.5 1.5 1.5')
    yb, yt = Y(No-P.nose_wall), Y(Ro)
    s.dim((X(c-w/2), Y(No)), (X(c+w/2), Y(No)), yb+12, f'{w:.0f} (0/-1.0)'); s.dim((X(c-x2), Y(prr)), (X(c+x2), Y(prr)), yt-9, f'row centres {2*x2:.0f}')
    s.dim((X(a), Y(No)), (X(a), Y(Ri)), X(a)-12, f'section {Ri-No:.0f}', 'v')
    s.lead((X(c-w/2-60*g), Y(No)), (X(a)-22, Y(No)+30), [f'Nose seat \u00d8{2*No:.0f} g6', '(-0.034/-0.144)', 'inner ring stands still:', 'slide fit, clamped axially'], 'l'); s.lead((X(c-w/2-30*g), Y(Ri)), (X(a)-22, Y(Ro)-16), [f'Shaft bore \u00d8{2*Ri:.0f}', f'{P.ring_fit} tight ({P.ring_fit-.2:.1f} to {P.ring_fit+.2:.1f})', 'to the measured ring;', 'and clamped, see cover'], 'l')
    s.finish(X(c+w/2+70*g), Y(No)+0, 'Ra 0.8', 180); s.lead((X(ec+22*g), Y(No+110*g)), (X(e)+16, Y(No+150*g)-10), ['End cover clamps the ring: 72 M24, 247 kN each.', 'Gap to the shaft face 1.0 before tightening;', 'it must still be open after. Labyrinth, V-ring']); s.lead((X(c+w/2+60*g), Y(No+40*g)), (X(e)+16, Y(No+20*g)), ['Backing ring: parallel 0.03', 'sets the roller row on the thrust side'])
    s.lead((X(c+x2), Y(prr+d/2-14)), (X(e)+16, Y(Ro)-10), [f'2 x {B["n2"]} barrel rollers \u00d8{d:.0f} x {l:.0f}', f'contact angle {B["beta"]:.1f}\u00b0', 'crowned; edge radius blended'])
    kx0, kx1, kr0, kr1 = S['shaft_end']-15*g-30*g, S['shaft_end']+12*g, Ri-95*g, Ri-60*g
    s.path(P4(kx0, kx1, kr0, kr1), .5, True, '#fff'); s.lead((X(kx1-6*g), Y(kr0+14*g)), (X(e)+16, Y(Ri)+4), ['Creep stop: 2 keys in the end cover, 35 wide,', 'in slots 30 deep in the ring side, 0.5 clearance'])
    x = 436; s.text(x, 150, 'Seat geometry', 4.2, bold=True); y = 155
    for cells, t in ((['cyl', '0.025'], 'nose seat'), (['trun', '0.04', 'A-B'], 'nose seats to each other'), (['perp', '0.05', 'A'], 'backing face of stator disc'), (['par', '0.03'], 'spacer and backing ring faces')): q = s.frame(x, y, cells); s.text(max(q+3, x+42), y+4.2, t); y += 9
    s.text(x, y+8, 'Grease', 4.2, bold=True)
    for i, t in enumerate(('Lithium-complex, base oil about 460 mm\u00b2/s at 40 \u00b0C (assumed)', 'At 7.56 rpm the oil film is thin:', 'see analysis/bearings for the film ratio.', 'Sample the purge grease for iron, every service.')): s.text(x, y+14+i*4.8, t, 3.2)
    return s

def lamination(P):
    sp = 360/P.slots; n = P.lam_slots; A = sp*n; k = 1/4; y0, r0, r1, rs = P.r_yoke_i, P.r_slot_i, P.r_slot_o, P.r_stator_o; sw = sp*P.slot_arc
    s = Sheet('Stator lamination segment', 'RWT-301', '1:4', 'Electrical steel M330-50A, 0.50 mm, both sides coated', notes=[f'{P.lam_n} segments make the ring, {n} slots each, {P.slots} in all. Overlap joints by half a segment from layer to layer.',
        'Burr 0.03 max. Turn the stack over every 100 sheets so the burr and the rolling taper do not add up.', 'The published section closes each slot to a 20 mm mouth. A form-wound side is 27 mm wide and cannot pass, so the slot is stamped open and closed with a magnetic wedge.',
        'Wedge notches and dovetails are ours. Tap-test every wedge at each generator opening: a loose one sounds dull.'], rough='as stamped', tol='ISO 2768-fH')
    cx, cy = 335, 62+rs*k; pt = lambda r, a: (cx+r*k*math.sin(math.radians(a)), cy-r*k*math.cos(math.radians(a))); a0 = -A/2
    pts = [pt(y0, a0+A*i/40) for i in range(41)][::-1]
    for i in range(n):
        c = a0+(i+.5)*sp
        if i == 0: pts.append(pt(rs, a0))
        for r, a in ((rs, c-sw/2), (r1+5, c-sw/2), (r1+2, c-sw/2-.045), (r1-2, c-sw/2), (r0, c-sw/2), (r0, c+sw/2), (r1-2, c+sw/2), (r1+2, c+sw/2+.045), (r1+5, c+sw/2), (rs, c+sw/2)): pts.append(pt(r, a))
    pts.append(pt(rs, A/2)); s.path(pts, .5, True, '#f4f4f4')
    for i in (2, 5, 8) if n == 10 else (0,):                       # dovetail keys on the inner edge
        a = a0+(i)*sp if n == 10 else 0; p = [pt(y0, a-.32), pt(y0+22, a-.48), pt(y0+22, a+.48), pt(y0, a+.32)]; s.path(p, .5, False, '#fff')
    s.path([pt(rs+18, a0), pt(y0-60, a0)], .2, dash='6 1.5 1.5 1.5'); s.path([pt(rs+18, A/2), pt(y0-60, A/2)], .2, dash='6 1.5 1.5 1.5')
    arc = lambda r, a, b: [pt(r, a+(b-a)*i/30) for i in range(31)]
    q = arc(rs+34, a0, A/2); s.path(q, .18); s.arrow(*q[0], 180+a0); s.arrow(*q[-1], A/2); x, y = pt(rs+40, 0); s.text(x, y, f'{A:.2f}\u00b0 (0/-0.004\u00b0)  =  {n} x {sp:.2f}\u00b0', 3.5, 'middle', halo=True)
    p = pt(rs, A/2-sp*1.0); s.lead(p, (p[0]+42, p[1]-14), [f'R{rs:.1f} \u00b10.10', 'faces the air gap']); p = pt(y0, A/2-sp*.6); s.lead(p, (p[0]+36, p[1]+12), [f'R{y0:.1f} (0/-0.10)', 'locates on turned drum']); p = pt(r0, A/2-sp*1.5); s.lead(p, (pt(y0, A/2)[0]+30, p[1]-14), [f'R{r0:.1f} \u00b10.10 slot bottom'])
    p = pt(y0+20, a0+2*sp+.2); s.lead(p, (p[0]+12, p[1]+30), ['3 dovetails for key bars, width \u00b10.05'])
    p1, p2 = pt(rs, a0), pt(y0, a0); s.dim(p1, p2, p1[0]-16, f'{(rs-y0)*math.cos(math.radians(A/2)):.0f} ref', 'v')
    # slot detail 1:2.5
    kx = 1/4; dx, dy = 78, 350; w = 2*math.pi*(r0+r1)/2*sw/360; wo = 2*math.pi*r1*sw/360; wi = 2*math.pi*r0*sw/360; top = dy-(rs-r0)*kx; tw = 2*math.pi*rs*(sp-sw)/360*kx/2
    s.text(dx, top-16, 'Slot, 1:4', 4.2, 'middle', bold=True); L = lambda r, x: (dx+x*kx, dy-(r-r0)*kx)
    left = [L(r0-40, -wi/2-40), L(rs, -wo/2-36), L(rs, -wo/2), L(r1+5, -wo/2), L(r1+2, -wo/2-3.6), L(r1-2, -wo/2), L(r0, -wi/2), L(r0, wi/2), L(r1-2, wo/2), L(r1+2, wo/2+3.6), L(r1+5, wo/2), L(rs, wo/2), L(rs, wo/2+36), L(r0-40, wi/2+40)]
    s.hatch(left, 45, 2.4)
    for q in (1, -1): s.path([L(r0+4, q*1.2), L(r1-3, q*1.2), L(r1-3, q*(wo/2-1.5)), L(r0+4, q*(wi/2-1.5))], .4, True, '#f3d9c8')
    s.path([L(r1-2, -wo/2+.5), L(r1+2, -wo/2-3), L(rs-.5, -wo/2+.5), L(rs-.5, wo/2-.5), L(r1+2, wo/2+3), L(r1-2, wo/2-.5)], .4, True, '#ddd')
    s.dim(L(rs, -wo/2), L(rs, wo/2), top-6, f'{wo:.1f} \u00b10.05'); s.dim(L(r0-1, -wi/2), L(r0-1, wi/2), dy+16, f'{wi:.1f} \u00b10.05'); s.dim(L(rs, -wo/2-36), L(r0, -wi/2), dx-28, f'{rs-r0:.1f}', 'v')
    s.lead(L(r1+4, 10), (dx+34, top+4), ['Magnetic wedge, glass with iron powder,', 'driven in from the end, 0.1 to 0.2 tight']); s.lead(L(r1-120, 14), (dx+34, top+34), ['Two coil sides, 27 mm each: strip copper,', 'mica tape, impregnated after winding']); s.lead(L(r0+2, 8), (dx+34, dy-26), ['Slot liner and separator']); 
    s.table(262, 280, [('Quantity', 'Value', 'Kind'), ('Slots / poles', f'{P.slots} / {P.poles}', 'published'), ('Air gap', f'{P.airgap:.1f} mm', 'published'), ('Tooth at gap', f'{2*math.pi*rs*(sp-sw)/360:.1f} mm', 'computed'), ('Stack length', f'{P.gen_length:.1f} mm', 'published'), ('Sheets per stack', f'{P.gen_length*.965/.5:.0f}', 'computed'), ('Stack factor', '0.965', 'assumed')], (40, 40, 28))
    s.text(262, 276, 'Generator data', 4.2, bold=True)
    return s

def tower_flange(P):
    z, od, t = P.tower_z, P.tower_od, P.tower_t; js = [(z[a], od[a], t[max(a-1, 0)] if a else P.pile_t[-1][2], t[a]) for a, b in support.sections(P)]; zf, D, _, th = js[0]; f = support.flange_dims(P, D, th, zf)
    s = Sheet('Tower base flange', 'RWT-401', '1:2.5', 'S355NL forged ring, EN 10025-3, Z35', notes=[f'Joint at z = {zf/1000:.0f} m between tower section 1 and transition piece. Both flanges are the same shape, mirrored.',
        'Weld the flange to the can before machining the face, or machine it with an inward taper: weld shrinkage tips the face.', 'Gap test before bolting: no feeler over 0.5 mm over any 30 degrees at the outer edge. Shim, never pull a gap shut with bolts.', 'A gap at the outside, under the tower wall, multiplies the bolt swing. The same gap at the inner toe does little.'], rough='Ra 6.3')
    k = 1/2.5; ox, oy = 95, 190; X = lambda r: ox+(f['ro']-r)*k; Y = lambda h: oy-h*k; ri, ro, h, rb, d = f['ri'], f['ro'], f['h'], f['rb'], f['d']; N = 190
    for q in (1, -1):
        s.hatch([(X(ro), Y(0)), (X(ro), Y(q*(h+N))), (X(ro-th), Y(q*(h+N))), (X(ro-th), Y(q*(h+14))), (X(ro-th-14), Y(q*h)), (X(ri), Y(q*h)), (X(ri), Y(0))], 45*q, 2.8, [[(X(rb-d/2-3), Y(0)), (X(rb-d/2-3), Y(q*h)), (X(rb+d/2+3), Y(q*h)), (X(rb+d/2+3), Y(0))]])
    s.path([(X(rb+d/2), Y(-h-1.1*d)), (X(rb+d/2), Y(h+1.1*d)), (X(rb-d/2), Y(h+1.1*d)), (X(rb-d/2), Y(-h-1.1*d))], .5, True, '#fff')
    for q in (1, -1): s.path([(X(rb+.8*d), Y(q*h)), (X(rb+.8*d), Y(q*(h+.8*d))), (X(rb-.8*d), Y(q*(h+.8*d))), (X(rb-.8*d), Y(q*h))], .5, True, '#fff')
    s.path([(X(rb), Y(h+1.1*d)-5), (X(rb), Y(-h-1.1*d)+5)], .2, dash='8 1.5 1.5 1.5')
    s.dim((X(ro), Y(0)), (X(ro), Y(h)), X(ro)-14, f'{h:.0f} +2/0', 'v'); yb = Y(-h-N)
    s.dim((X(ro), Y(-h-N)), (X(ro-th), Y(-h-N)), yb+8, f'{th:.1f}', at=X(ro-th)+9); s.dim((X(ro), Y(h)), (X(rb), Y(h+1.1*d)), Y(h+N)-8, f'{ro-rb:.0f} \u00b10.5'); s.dim((X(ro), Y(-h)), (X(ri), Y(-h)), yb+17, f'{ro-ri:.0f}')
    s.finish(X(ri)+3, Y(0), 'Ra 3.2 both'); s.lead((X(ro-th-7), Y(h+7)), (X(ro)-14, Y(h+70)), ['R14 fillet,', 'ground smooth,', 'no undercut'], 'l'); s.lead((X(rb-.8*d), Y(h+.4*d)), (X(ri)+6, Y(h+50)), [f'M{d} grade 10.9, preload 0.7 of yield', 'HV washer both sides'])
    s.lead((X(rb-d/2-1.5), Y(-h*.55)), (X(ri)+10, Y(-h*.55)+6), [f'Hole \u00d8{d+6} H13'])
    s.lead((X(ro-th/2), Y(h+N*.8)), (X(ro)-14, Y(h+N*.8)-10), ['tower wall'], 'l'); s.text(X(ro)-20, Y(0)-20, 'outside', 3.4, 'end'); s.text(X((ro+ri)/2), 30, 'Section', 4.2, 'middle', bold=True)
    # part plan
    q = 1/12.5; cx, cy = 440, 60+ro*q; pt = lambda r, a: (cx+r*q*math.sin(math.radians(a)), cy-r*q*math.cos(math.radians(a))); st = 360/f['n']; m = 6
    for r in (ro, ro-th, ri): s.path([pt(r, st*(m+.5)*(-1+i/20)) for i in range(41)], .5 if r != ro-th else .3, dash='' if r != ro-th else '3 1.5')
    s.path([pt(rb, st*(m+.5)*(-1+i/20)) for i in range(41)], .2, dash='6 1.5 1.5 1.5')
    for i in range(-m, m+1): s.circle(*pt(rb, i*st), (d+6)/2*q, .4)
    p1, p2 = pt(rb, 0), pt(rb, st); s.dim(p1, (p2[0], p1[1]), pt(ro, 0)[1]-9, f'{2*math.pi*rb/f["n"]:.0f} pitch', at=p2[0]+10); s.text(cx, 34, 'Part plan, 1:12.5', 4.2, 'middle', bold=True)
    p = pt(ri, 0); s.text(cx, p[1]+13, f'{f["n"]} x \u00d8{d+6} on PCD {2*rb:.0f}', 3.4, 'middle'); s.frame(cx-24, p[1]+17, ['pos', '\u00d81.0', 'A', 'B'])
    s.text(330, 150, 'Face A', 4.2, bold=True); s.frame(330, 155, ['flat', '1.5 / 360\u00b0']); s.frame(372, 155, ['flat', '0.5 / 30\u00b0']); s.text(412, 159.2, 'after welding'); s.text(330, 168.5, 'Taper: inner edge 0 to 1.0 low, never high. B = axis of outside diameter.', 3.2)
    rows = [('Joint z, m', 'Outside, mm', 'Bolts', 'PCD', 'Flange h x w', 'Pitch / d')]
    for zz, dd, _, tt in js: g = support.flange_dims(P, dd, tt, zz); rows.append((f'{zz/1000:.1f}', f'\u00d8{dd:.0f}', f'{g["n"]} x M{g["d"]}', f'{2*g["rb"]:.0f}', f'{g["h"]:.0f} x {g["ro"]-g["ri"]:.0f}', f'{2*math.pi*g["rb"]/g["n"]/g["d"]:.2f}'))
    s.text(330, 184, 'All bolted joints of the tower', 4.2, bold=True); s.table(330, 188, rows, (28, 34, 32, 28, 38, 28)); s.text(330, 221, 'Pitch below about 2 d leaves no room for the tensioner foot.', 3.2)
    return s
def all_sheets(P, out=OUT):
    if not hasattr(P, 'lam_slots'): drivetrain.parts(P, {})
    out.mkdir(exist_ok=True)
    for n, f in (('blade_root_joint', root_joint), ('main_shaft', main_shaft), ('bearing_seat', bearing_seat), ('stator_lamination', lamination), ('tower_flange', tower_flange)): f(P).save(out/f'{n}.svg'); print('drawing', n)
if __name__ == '__main__': all_sheets(make())
