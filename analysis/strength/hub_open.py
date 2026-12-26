#!/usr/bin/env python3
"""Hand sums of what is open at the hub (25 December): the plate under the drives that turn the blades, its lugs, the lifting lugs, and the cast seats that shall carry the drives instead.
   python analysis/strength/hub_open.py    -> results_hub_open.json. Newton, mm. Rough sums, no finite elements."""
import json, math; from pathlib import Path
F = 421e3; ARM = 652.; MARK = 200.                                      # force on one pinion: the first sum, pitching moment assumed as 1.6 % of the root moment, two drives a blade; see pitching() for what the simulation gives; middle of the pinion above the upper face of the plate, as drawn; greatest load allowed in cast iron and S355 here, N/mm2
M = F * ARM; T, W = 30., 1000.; plate = M / 2 / (W * T**2 / 6)         # half of the tilting moment to each side of the drive, over a strip ASSUMED 1 m wide; the ribs run towards the middle and do not help
lug = F * 2 * 2360 / 2855 / 36                                           # even share round the circle
def lifting(t_, w, t, d, h, m): V = m * 9.81e3 * 1.35 * 1.15 / 2; S = V / math.cos(math.radians(30)); H = S / 2; return dict(shape=t_, tonnes=m, sling_kN=round(S / 1e3), net=round(S / ((w - d) * t)), eye=round(S / ((d - 8) * t)), foot=round(V / (w * t) + H * h / (t * w * w / 6)))      # two of four lugs carry all, slings 30 degrees off upright
side, up, pull = F / 2, F * 660 / 1000, F * 500 / 1000 + F * math.tan(math.radians(20)) / 2; need = math.hypot(side, up) * 1.25 / .2 + pull; have = 6 * .9 * .7 * 1000 * 817
def floor(t, rib=16., deep=120., M=12e6 * 1.35, wide=300.):
    """the jib for a pitch gearbox (about 12 kN m) on one rib under the floor; 300 mm of the floor work with it, ASSUMED: stress at the free edge of the rib"""
    a, b = wide * t, rib * deep; y = (a * t / 2 + b * (t + deep / 2)) / (a + b); I = wide * t**3 / 12 + a * (y - t / 2)**2 + rib * deep**3 / 12 + b * (t + deep / 2 - y)**2; return round(M * (t + deep - y) / I)
def around():
    """shaft of the pinion, 200 thick at its bearing 427 from the middle of the pinion (head owner, from the drawing), and the flange of the gearbox: 24 M20 10.9 on a circle of 570, 643 below the middle of the pinion; friction 0.2, factor 1.25"""
    o = {}
    for k, v in pitching().items():
        if k == 'open': continue
        P, T = v['pinion_kN'] * 1e3, v['drive_torque_kNm'] * 1e6; b, t = P * 427 * 32 / math.pi / 200**3, T * 16 / math.pi / 200**3; hold = .2 / 1.25 * 24 * .9 * .7 * 1000 * 245
        o[k] = dict(shaft_bending=round(b), shaft_torsion=round(t), shaft_together=round(math.sqrt(b * b + 3 * t * t)), screw_pull_share=round(4 * P * 643 / (24 * 570) / (.9 * .7 * 1000 * 245), 2), flange_slips_share=round((P + T / 285) / hold, 2), flange_share_if_a_centring_takes_the_side_force=round(T / 285 / hold, 2))
    return o
def gearbox_threads(P=505e3):
    """24 M20 10.9 of the gearbox flange in threads of the carrier's top plate, S355 (assumed), 36.6 of thread less two turns; P on the teeth at 82 kN m, the design torque. Shear on the major diameter of the thread. 'as if': the whole outside pull added to the tightening, which the tightened joint does not let happen; a fifth of it is what a stiff joint gives the screw (assumed)"""
    A = math.pi * 20 * (2.5 / 2 + .6495 * 2.5 * math.tan(math.pi / 6)) / 2.5 * (36.6 - 5); F = .7 * 1000 * 245; Z = 4 * P * 643 / (24 * 570); R = 355 / math.sqrt(3) / 1.1; q = dict(tightening_kN=F / 1e3, pull_on_the_worst_screw_kN=Z / 1e3, shear_tightening_only=F / A, shear_with_a_fifth_of_the_pull=(F + .2 * Z) / A, shear_as_if_all_of_it=(F + Z) / A, allowed=R, screw_breaks_at_kN=245., thread_shears_off_at_kN=470 / math.sqrt(3) * A / 1e3)
    return {k: round(v) for k, v in q.items()} | dict(share=round((F + .2 * Z) / A / R, 2), share_as_if_all=round((F + Z) / A / R, 2), holds=bool((F + Z) / A < R), note='S355 and screw figures from memory')
def pitching():
    """moment that turns a blade about its own axis: BeamDyn blades that twist, ordinary running in turbulence of class B, one wind seed (running owner, 25 December; B1RootMzr in job bend24c). Bending of the root at the same instant and filtered the same way (24 m/s, drawn blade, blade 1, 120.1 s: 36.7 MN m; the first version took 83.4, which belongs to the vibration, and gave 502 kN). Friction of the bearing after NREL design guideline DG03, mu/2 (4.4 M + 2.2 Fa + Fr D), mu 0.003, ASSUMED (from memory), so it is shown doubled too. Load factor 1.35; one drive of the two takes a tenth more than half, ASSUMED"""
    out = {}
    J = json.loads(Path(__file__).with_name('results_pitch_torque.json').read_text()); runs = {n: v['same_instant'] for n, v in J.items() if isinstance(v, dict)}; q = runs.pop('with the vibration'); n0, s0 = max(runs.items(), key=lambda a: a[1]['with_friction_Nm'])      # moment, bending and side force of ONE instant
    for k, w, c in (('without the vibration above 21 m/s', n0, s0), ('with the vibration', q['run'], q)): mz, m, fr = c['moment_Nm'], c['bending_Nm'], c['side_N']; f = .0015 * (4.4 * m + fr * 5.44); t = 1.35 * (mz + f); out[k] = dict(run=w, blade=c['blade'], time_s=c['t_s'], bending_MNm=round(m / 1e6, 1), moment_kNm=round(mz / 1e3), friction_kNm=round(f / 1e3), pinion_kN=round(t / 2.36 / 2 * 1.1 / 1e3))
    # the shape of the formula is checked by our own sum over the balls (contact 45 degrees, load growing with power 1.5, all balls rolling): friction = mu x 1.72 M against 2.2 M here, so it lies on the safe side by a quarter; the VALUE of mu has no opened source: the guideline (NREL/TP-500-42362, 2009; NREL/TP-5000-89161, 2024) could not be opened from this computer
    f2 = .003 * (4.4 * s0['bending_Nm'] + s0['side_N'] * 5.44); out['without the vibration, friction doubled'] = dict(moment_kNm=round(s0['moment_Nm'] / 1e3), friction_kNm=round(f2 / 1e3), pinion_kN=round(1.35 * (s0['moment_Nm'] + f2) / 2.36 / 2 * 1.1 / 1e3))
    for v in out.values(): v['tooth_share'] = round(1.56 * (20 * 140) / (25 * 205) * v['pinion_kN'] / 421, 2); v['tooth_share_240_wide'] = round(v['tooth_share'] * 205 / 240, 2); v['drive_torque_kNm'] = round(v['pinion_kN'] * .1625, 1)      # teeth of module 25, 205 wide, scaled from the sum for module 20, 140 wide (table line 1.56 at 421 kN); torque at the pinion's shaft, pitch radius 162.5
    return dict(out, open='gust with the grid lost is running; turbulent stops, extreme turbulence and storm at standstill have no run with twisting blades')
o = dict(source='hand sums, analysis/strength/hub_open.py', mark=MARK,
    pitching_moment=pitching(),
    pitch_gearbox=dict(holds=None, needed_kNm=pitching()['without the vibration above 21 m/s']['drive_torque_kNm'], shaft_torsion=round(16 * pitching()['without the vibration above 21 m/s']['drive_torque_kNm'] * 1e6 / (math.pi * 160**3)), note='size drawn as an assumption; no maker sheet, no torque, no sum of its gears; shaft end of 160 without the notch of the spline and without bending'),
    pinion_shaft_and_flange=around(),
    gearbox_flange_threads_at_82_kNm=gearbox_threads(),
    pitch_drive_plate=dict(parts=['hub.pitch_web_plate_1', 'hub.pitch_web_plate_2', 'hub.pitch_web_plate_3', 'hub.pitch_web_plate_4'], tilting_moment_kNm=round(M / 1e6), stress=round(plate), allowed=MARK, share=round(plate / MARK, 2), holds=bool(plate < MARK), assumed='pitching moment 1.6 % of the root moment; strip of the plate 1 m wide', also='plate, lugs and bolts run into the ring of the new hub casting'),
    plate_lug=dict(even_share_kN=round(lug / 1e3, 1), note='share beside a drive not known; not cleared'),
    lifting_lug=[lifting('drawn', 286, 42, 88, 166, 231), lifting('new', 420, 140, 138, 190, 231), lifting('new', 420, 140, 138, 190, 347)],
    floor_rib_under_jib={f'{t} thick': floor(t) for t in (30, 20, 15)}, floor_two_ribs_15=round(floor(15, 32.)),
    drive_seat=dict(note='proposal: two cast seats a drive on the bore of the ring, six M36 10.9 each; carrier not calculated', kN=dict(round=round(side / 1e3), along=round(up / 1e3), pull=round(pull / 1e3)), clamp_needed_kN=round(need / 1e3), clamp_kN=round(have / 1e3), share=round(need / have, 2), share_at_the_simulated_moment={f'{n} M36 a seat': {k: round(need / have * 6 / n * v['pinion_kN'] * 1e3 / F, 2) for k, v in pitching().items() if k != 'open'} for n in (6, 8)}),
    hub_casting=dict(holds=None, life_smooth_skin=83, valid=False, why='calculated with sharp inner corners whose stress was not judged, and with a plate of 46 mm welded into the ring, which cannot be built; to be run again without the plate and with the corners rounded', see='results_sweep.txt'))
Path(__file__).with_name('results_hub_open.json').write_text(json.dumps(o, indent=1)); print(json.dumps(o, indent=1))
