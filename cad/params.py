"""Every main dimension of the machine, in millimetres, with where it came from.

    from params import make
    P = make()                                   # the reference machine
    P = make(rotor_diameter=200000, hub_height=130000, pole_pairs=80)

kind is one of: published (the reference repository or its CAD), computed (from other entries here), assumed (our design choice).
Anything not listed in SOURCES by name is an assumed local detail dimension in the module that draws it.
"""
from __future__ import annotations
import json, math, pathlib
from types import SimpleNamespace
HERE = pathlib.Path(__file__).parent
REPO = 'https://github.com/IEAWindSystems/IEA-15-240-RWT/blob/28ae083f6e4d2e2e4ea35ac9100fcab104940484/'
YAML, XLSX = REPO+'WT_Ontology/IEA-15-240-RWT.yaml', REPO+'Documentation/IEA-15-240-RWT_tabular.xlsx'
GEN = REPO+'CAD/Generator_detail.zip (sectioned here)'
OPT = REPO+'WISDEM/optimize_generator.py'
D0 = 241350.64632

# name: (value, unit, kind, source, note)
BASE = {
 'rotor_diameter': (D0, 'mm', 'published', YAML+' assembly.rotor_diameter', ''),
 'hub_height':     (150000., 'mm', 'published', YAML+' assembly.hub_height', ''),
 'rated_power_MW': (15., 'MW', 'published', YAML, ''),
 'tip_speed':      (95., 'm/s', 'published', XLSX+' Overview', ''),
 'pole_pairs':     (100, '-', 'published', OPT+' p=100; 200 magnets counted in Generator_detail.STEP', ''),
 'hub_diameter':   (7940., 'mm', 'published', YAML+' hub.diameter', 'blade root face sits at half of this from the rotor axis'),
 'cone':           (4., 'deg', 'published', YAML, ''), 'tilt': (6., 'deg', 'published', YAML, ''),
 'overhang':       (12031.3, 'mm', 'published', YAML+' drivetrain.outer_shape.overhang', 'horizontal, yaw axis to rotor apex; the OpenFAST deck uses 12097.6 along the shaft'),
 'tt_hub':         (5614., 'mm', 'published', YAML+' distance_tt_hub', ''),
 'hub_mb':         (1000., 'mm', 'published', YAML+' distance_hub_mb', 'hub flange to first main bearing centre'),
 'mb_mb':          (1200., 'mm', 'published', YAML+' distance_mb_mb', ''),
 'shaft_od':       (3200., 'mm', 'computed', 'analysis/shaft (parts analysis)', 'published 3000 with a 100 mm wall; the front bearing presses beside the old shoulder and the shaft cracked early there on every curve tried'), 'shaft_wall': (200., 'mm', 'computed', 'analysis/shaft (parts analysis)', 'published 100; bore stays 2800'),
 'shaft_flange_r': (2050., 'mm', 'computed', 'analysis/shaft (parts analysis)', 'was 1900; room for the R150 corner and the larger disc bolts'), 'shaft_flange_t': (300., 'mm', 'computed', 'analysis/shaft (parts analysis)', 'the extra 100 grows towards the hub'), 'shaft_fillet': (150., 'mm', 'computed', 'analysis/shaft (parts analysis)', 'was 40'),
 'nose_od':        (2200., 'mm', 'published', YAML+' nose', ''), 'nose_wall': (100., 'mm', 'published', YAML+' nose', ''),
 # generator, read from the reference CAD
 'r_rotor_o':      (5264.6, 'mm', 'published', GEN, ''), 'r_rotor_i': (5137.3, 'mm', 'published', GEN, ''),
 'r_magnet_i':     (5078.7, 'mm', 'published', GEN, ''), 'r_stator_o': (5068.7, 'mm', 'published', GEN, 'air gap = 10.0 mm'),
 'r_slot_o':       (5059.8, 'mm', 'published', GEN, ''), 'r_slot_i': (4613.2, 'mm', 'published', GEN, ''), 'r_yoke_i': (4520.1, 'mm', 'published', GEN, ''),
 'gen_length':     (2169.5, 'mm', 'published', GEN, 'yaml says 2150 rounded'), 'magnet_arc': (0.80, '-', 'published', GEN, '1.44 deg of a 1.80 deg pole pitch'),
 'slot_arc':       (0.652/1.5, '-', 'published', GEN, 'slot width over slot pitch'), 'slot_open_arc': (0.231/1.5, '-', 'published', GEN, ''),
 'slots_per_10_poles': (12, '-', 'published', GEN+'; '+OPT+' S=240', '240 slots with 200 poles: 0.4 slots per pole per phase, tooth coils'),
 'rotor_disc_t':   (40., 'mm', 'computed', 'analysis/generator (parts analysis)', 'published 81.8 as a single plate: too soft for its magnets. Now a box: this plate, 100 thick inside r 2560, a second skin and webs'), 'stator_disc_t': (80., 'mm', 'published', GEN, ''),
 'gen_centre_s':   (5490., 'mm', 'assumed', 'cad/params.py', 'reference centre is 5540 from hub centre; moved 50 upwind because the reference leaves no room for end windings'),
 # blade root joint
 'root_od':        (5200., 'mm', 'published', YAML+' chord at root', ''), 'root_wall': (100., 'mm', 'published', YAML+' two 50 mm triax skins at root', ''),
 'ring_fit':       (1.5, 'mm', 'computed', 'analysis/bearings (parts analysis)', 'tightness of both outer rings on the diameter, band 1.3 to 1.7. The solids are drawn at nominal size, so this shows in the drawings only'),
 'drum_box':       (500., 'mm', 'computed', 'analysis/generator (parts analysis)', 'depth of the box at the closed end of the rotor'), 'drum_skin_t': (25., 'mm', 'computed', 'analysis/generator (parts analysis)', ''), 'drum_disc_in_t': (100., 'mm', 'computed', 'analysis/generator (parts analysis)', 'disc inside the box radius; at 40 the rotor tips twice as easily'), 'drum_box_ri': (2560., 'mm', 'computed', 'analysis/generator (parts analysis)', 'inside this radius the hub casting is in the way'),
 'brake_t':        (100., 'mm', 'computed', 'analysis/generator (parts analysis)', 'was 40; the brake disc also stiffens the open edge'), 'rim_flange_r': (5570., 'mm', 'computed', 'analysis/generator (parts analysis)', 'outward flange on the open edge'), 'rim_flange_t': (60., 'mm', 'computed', 'analysis/generator (parts analysis)', ''),
 'stud_n':         (200, '-', 'computed', 'analysis/root_joint (parts analysis)', 'spacing 80 mm; the first joint, 168 without sleeves, lasted 1.7 to 2.5 years on EN 1993-1-9 category 50'), 'stud_d': (42., 'mm', 'assumed', 'tolerances/stack.py', 'M42 grade 10.9; reference only assumes a 30 mm fastener at 675 MPa'),
 'insert_od':      (68., 'mm', 'assumed', 'tolerances/stack.py', 'bonded steel insert in a 70 mm straight pocket; leaves 15 mm of laminate each side'), 'insert_len': (620., 'mm', 'assumed', 'tolerances/stack.py', ''),
 'stud_shank':     (36., 'mm', 'computed', 'analysis/root_joint (parts analysis)', 'waist, below the thread root'), 'stud_setback': (40., 'mm', 'computed', 'analysis/root_joint (parts analysis)', 'first thread sits this far inside the insert; a deep set-back made the joint worse'), 'stud_engage': (120., 'mm', 'computed', 'analysis/root_joint (parts analysis)', ''),
 'sleeve_len':     (250., 'mm', 'computed', 'analysis/root_joint (parts analysis)', 'sleeve under the nut: a longer stud is a softer stud'), 'sleeve_od': (72., 'mm', 'assumed', 'analysis/root_joint', ''), 'preload_kN': (670., 'kN', 'computed', 'analysis/root_joint (parts analysis)', '70 % of yield in the waist'),
 # pitch bearing
 'pb_h':           (360., 'mm', 'assumed', 'cad/hub.py', 'double-row four-point ball slewing ring'), 'pb_ball': (100., 'mm', 'assumed', 'cad/hub.py', ''),
 'pb_balls':       (130, '-', 'assumed', 'cad/hub.py', 'per row'), 'pb_pcd': (5440., 'mm', 'assumed', 'cad/hub.py', ''),
 'hub_wall':       (70., 'mm', 'assumed', 'cad/hub.py', 'EN-GJS-400-18-LT'), 
 # support structure
 'water_depth':    (30000., 'mm', 'published', XLSX+' Tower Properties', ''), 'embedment': (45000., 'mm', 'published', XLSX, ''),
 'tower_base_z':   (15000., 'mm', 'published', XLSX, ''),
 'mp_flange_z':    (5000., 'mm', 'assumed', 'cad/support.py', 'reference runs the pile to +15 m with a 100 t lump; we split it here with a bolted transition piece'),
}
TOWER_OD = [10000,10000,9926,9443,8833,8151,7390,6909,6748,6572,6500]      # at 11 breakpoints, published
TOWER_T  = [45.5,42.4,39.,36.,33.,32.,32.,32.,31.,30.]  # ten 13 m zones, mm: computed (table 1 in analysis/CHANGES.md: buckling and 25 years of the ground ring welds); published are 39.5 36.5 33.8 32.2 30.7 29.1 27.2 24.0 20.8 24.0. Outside as published, the walls grow inwards
TOWER_Z  = [15,28,41,54,67,80,93,106,119,132,144.386]                       # metres, published
PILE_T   = [(-75,-45,55.341),(-45,-42,55.341),(-42,-39,56.),(-39,-36,61.),(-36,-33,67.),(-33,-30,73.),(-30,-26.5,73.),(-26.5,-23.5,150.),(-23.5,-20,72.),(-20,-15,66.),(-15,-10,60.),(-10,-5,55.),(-5,0,51.),(0,5,53.),(5,10,48.2),(10,15,47.)]      # published below -42 m, computed above it (same table); the can of 150 mm holds the two cable holes
DOOR_T   = (20.2, 60.)                                                       # the lowest can of the tower, flange to 20.2 m in one piece round the door: 60 mm, computed
FLANGES  = {5: (72,208,4850.,4632.8), 15: (72,200,4845.,4632.8), 41: (72,180,4825.,4595.8), 67: (64,168,4290.,4090.1), 106: (64,144,3336.,3168.9)}      # height, m: studs M, how many, radius of their circle, radius of the bore; computed, table 1 in analysis/CHANGES.md

def bearing_geom(P):
    """the roller sets of both main bearings, mm and degrees: the one source for the drawings (cad, crew) and for analysis/bearings.
    The two rows of the rear bearing stand w2/4 beside its middle, square to a sphere round that middle, so their contact angle follows from the place: 6.88 degrees."""
    g = P.g; bore, od = P.nose_od, P.shaft_od-2*P.shaft_wall; pr = (bore+od)/4; w2 = 600*g
    return dict(bore=bore/2, od=od/2, pr=pr, d1=135*g, l1=500*g, n1=49, d2=135*g, l2=215*g, n2=49, w1=620*g, w2=w2, beta=math.degrees(math.atan2(w2/4, pr-6*g)))

def make(**kw):
    v = {k: x[0] for k, x in BASE.items()}
    bad = set(kw)-set(v)
    if bad: raise KeyError(f'unknown parameters {bad}; choose from {sorted(v)}')
    v.update(kw); P = SimpleNamespace(**v); P.overrides = dict(kw)
    k = P.k = P.rotor_diameter/D0                 # rotor scale
    if abs(k-1) > 1e-9:
        for n in ('hub_diameter','root_od','root_wall','pb_pcd','overhang','tt_hub','pb_h','hub_wall','pb_ball'):
            if n not in kw: setattr(P, n, v[n]*k)
        if 'stud_n' not in kw: P.stud_n = max(24, 4*round(P.stud_n*k/4))
        P.rated_power_MW = kw.get('rated_power_MW', 15*k*k)      # same specific rating
    P.hub_r = P.hub_diameter/2; P.ring_h = P.pb_h-40*k          # height of the moving pitch ring at the studs
    P.blade_len = P.rotor_diameter/2/math.cos(math.radians(P.cone)) - P.hub_r
    P.omega = P.tip_speed/(P.rotor_diameter/2000)
    P.torque = P.rated_power_MW*1e6/0.957/P.omega
    T0 = 15e6/0.957/(95/(D0/2000))
    if abs(k-1) > 1e-9 or 'rated_power_MW' in kw:                # torque ~ radius^2 * length: keep the shape of the machine
        g = (P.torque/T0)**(1/3)
        for n in ('r_rotor_o','r_rotor_i','r_stator_o','r_slot_o','r_slot_i','r_yoke_i','gen_length','rotor_disc_t','stator_disc_t',
                  'shaft_od','shaft_wall','nose_od','nose_wall','hub_mb','mb_mb'):
            if n not in kw: setattr(P, n, v[n]*g)
        if 'r_magnet_i' not in kw: P.r_magnet_i = P.r_stator_o + max(10*g, 5)
        P.gen_centre_s = P.hub_r + (v['gen_centre_s']-3970)*g
        P.g = g
    else: P.g = 1.
    P.poles = 2*int(P.pole_pairs); P.slots = int(round(P.poles*P.slots_per_10_poles/10/3))*3
    P.airgap = P.r_magnet_i-P.r_stator_o
    P.tt_z = P.hub_height-P.tt_hub                              # tower top
    top0 = TOWER_Z[-1]*1000; f = (P.tt_z-P.tower_base_z)/(top0-P.tower_base_z)
    P.tower_z = [P.tower_base_z+(z*1000-P.tower_base_z)*f for z in TOWER_Z]
    P.tower_od = [d*max(k, .6) for d in TOWER_OD]; P.tower_t = [t*max(k, .6) for t in TOWER_T]
    P.pile_t = [(a*1000, b*1000, t*max(k, .6)) for a, b, t in PILE_T]
    P.pile_od = P.tower_od[0]
    return P

def table():
    for k, (val, u, kind, src, note) in BASE.items(): yield dict(id=k, value=val, unit=u, kind=kind, source=src, note=note)
if __name__ == '__main__':
    for r in table(): print(f"{r['id']:20}{r['value']!s:>12} {r['unit']:4} {r['kind']:10} {r['note']}")
