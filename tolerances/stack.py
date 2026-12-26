#!/usr/bin/env python3
"""Tolerance stacks that decide whether the machine works: (1) generator air gap, (2) blade-root studs.
python tolerances/stack.py   -> tolerances/results.json, tolerances/README.md
Every input has a kind; the ones marked assumed are ours to defend. Loads are parameters, not results, until the load runs replace them."""
import json, math, pathlib, sys
import numpy as np
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent/'cad'))
from params import make
P = make(); rng = np.random.default_rng(15); N = 400_000
E, NU, AL, MU0 = 205e9, .3, 12e-6, 4e-7*math.pi
def tri(n): return rng.triangular(-1, 0, 1, n)
def norm(n): return np.clip(rng.normal(0, 1/3, n), -1.3, 1.3)        # tolerance band = 3 sigma
def phase(n): return np.cos(rng.uniform(0, 2*np.pi, n))               # an offset has a direction; the gap is read at one clock position
# ---------------------------------------------------------------- 1. air gap
g0 = P.airgap; R = P.r_stator_o/1000; Rr = (P.r_rotor_o+P.r_rotor_i)/2000; tr = (P.r_rotor_o-P.r_rotor_i)/1000
B1 = 1.17                                                             # T, no-load fundamental, analysis/generator/magnetics.py
pm = B1**2/2/(2*MU0)                                                  # mean radial magnetic pressure, pull inwards on the rotor
d_rotor = pm*Rr**2/(E*tr)*1e3                                         # hoop shrink of the rim, mm
ys = dict(iron=(P.r_slot_i-P.r_yoke_i)/1000, drum=.045); d_stator = pm*R*4.55/(E*ys['drum']+.5*E*ys['iron'])*1e3   # hoop growth of yoke and drum; laminations at half stiffness (joints)
dT, dTb = 40., 15.                                                    # stator iron hotter than the wind-cooled rim, K
therm = AL*dT*R*1e3; thermb = AL*dTb*R*1e3
M, Mb = 40e6, 20e6                                                    # moment at the main bearings in a hard gust, N m (assumed; replaced by the load runs)
span = P.mb_mb/1000; F = M/span                                       # each bearing
Q = 4.6*F/49/1e3; palm = 2*3.84e-5*(Q*1e3)**.9/500**.8                # Palmgren line contact, two contacts, CARB roller 500 mm, load zone factor 4.6
arm = (P.gen_length/2+abs(P.gen_centre_s-(P.hub_r+P.hub_mb+P.mb_mb/2)))/1000
tilt = 2*palm/(P.mb_mb); d_tilt = tilt*arm*1e3; 
fixed = [('magnetic pull shrinks the rotor rim', d_rotor, 'computed', f'mean pressure {pm/1e3:.0f} kPa at {B1} T'), ('magnetic pull swells the stator', d_stator, 'computed', 'yoke at half stiffness, 45 mm drum'),
         (f'stator grows, {dT:.0f} K hotter than the rim', therm, 'computed', 'temperature difference assumed')]
# name, half band in mm, how it is distributed, kind, why
var = [('rim bore radius after boring, IT8', .27, 'norm', 'assumed', 'IT8 = 25(0.004D + 2.1) um = 1.08 mm on the 10.27 m bore; the ISO 286 rule stretched beyond its 3.15 m limit'),
       ('magnet height and its glue line', .20, 'norm', 'assumed', 'sintered block ground +-0.1, bond +-0.1'),
       ('stator segment stack, outside radius', .50, 'norm', 'assumed', '24 segments located on keys, turned drum'),
       ('segment-to-segment step', .25, 'tri', 'assumed', 'lamination stamping and key fit'),
       ('rotor rim ovality after welding and transport', .60, 'phase', 'assumed', 'bored in one setting, then moved'),
       ('rotor spigot run-out to the bearing seats', .15, 'phase', 'assumed', 'drawing: 0.15 total at the spigot, so 0.15 at worst here'),
       ('stator disc run-out to the nose seats', .20, 'phase', 'assumed', 'spider turned on its own bore'),
       ('bearing running clearance, radial', .35, 'phase', 'assumed', 'half of a 0.7 mm diametral clearance'),
       ('temperature difference band, 15 K', thermb, 'norm', 'assumed', 'fan failure or a cold gust moves it further'),
       (f'bearing deflection under {M/1e6:.0f} MN m', palm, 'phase', 'computed', 'Palmgren line contact'),
       ('tilt of the rotor at its edge', d_tilt, 'phase', 'computed', f'{tilt*1e3:.2f} mrad over {arm:.2f} m')]
# the magnets pull hardest where the gap is smallest, so every offset and every oval grows by 1/(1 - ratio of magnetic to elastic stiffness) until steel and magnet balance
_d = json.loads((H.parent/'analysis/generator/results_stiff_drum.json').read_text())['data']['out']; _r = [max(_d[q]['ratio'][n] for q in ('new', 'new_fine')) for n in ('1', '2')]; A1, A2 = (1/(1-x) for x in _r)
var = [(a, b*(A2 if 'ovality' in a else A1), k, c, w+f'; x{A2 if "ovality" in a else A1:.2f} by magnetic pull') if k == 'phase' else (a, b, k, c, w) for a, b, k, c, w in var]
f = sum(x[1] for x in fixed); worst = g0-f-sum(v[1] for v in var)
S = np.zeros(N)
for _, b, k, *_ in var: S += b*{'norm': norm, 'tri': tri, 'phase': phase}[k](N)*(1 if k != 'phase' else 1)
gap = g0-f+S; rss = math.sqrt(sum((v[1]/3 if v[2] == 'norm' else v[1]/math.sqrt(6) if v[2] == 'tri' else v[1]/math.sqrt(2))**2 for v in var))
# smallest gap anywhere round the circle: the direction terms add as vectors
vec = np.zeros(N, complex); sc = np.zeros(N)
for _, b, k, *_ in var:
    if k == 'phase': vec += b*rng.uniform(.3, 1, N)*np.exp(1j*rng.uniform(0, 2*np.pi, N))
    else: sc += b*(norm(N) if k == 'norm' else tri(N))
mn = g0-f+sc-abs(vec); touch = float((mn <= 0).mean())
gapres = dict(nominal_mm=g0, always_lost_mm=round(f, 2), mean_mm=round(float(gap.mean()), 2), rss_sigma_mm=round(rss, 2), worst_case_mm=round(worst, 2), smallest_round_the_ring_median_mm=round(float(np.median(mn)), 2), smallest_round_the_ring_1_in_1000_mm=round(float(np.quantile(mn, .001)), 2), fraction_below_4mm=float((mn < 4).mean()), fraction_touching=touch,
   fixed=[dict(what=a, mm=round(b, 2), kind=c, note=d) for a, b, c, d in fixed], variable=[dict(what=a, half_band_mm=round(b, 2), shape=k, kind=c, note=d) for a, b, k, c, d in var])
# ---------------------------------------------------------------- 2. root studs
d, n = P.stud_d, P.stud_n; p_ = 4.5; As = math.pi/4*(d-.9382*p_)**2; dr = P.stud_shank; Ar = math.pi/4*dr**2; Rp = 940.; Fv = P.preload_kN
Lc = P.ring_h+P.sleeve_len; L = Lc+P.stud_setback+.5*d+.5*d   # ring, sleeve, set-back of the thread
ks = E*Ar*1e-6/(L*1e-3)/1e6                                           # kN/mm
Pit = math.pi*(P.root_od-P.root_wall)/n; Aring = Pit*150-math.pi/4*46**2; kr = E*Aring*1e-6/(Lc*1e-3)/1e6
Ains = math.pi/4*(P.insert_od**2-d**2); El = 28.7e9; Alam = Pit*P.root_wall-math.pi/4*P.insert_od**2
kf = 1/(1/kr+1/((E*Ains+El*Alam)*1e-6/((P.stud_setback+P.stud_engage/2)*1e-3)/1e6))
phi = .6*ks/(ks+kf)                                                   # load introduced part-way up the joint: factor 0.6
stretch = Fv/ks
flat, waves = .30, 3                                                  # mm out of flat over the circle, in 3 waves (blade face milled after cure; bearing ring follows)
Rb = (P.root_od-P.root_wall)/2000; Iring = 150e-3*(P.pb_h/1000)**3/12  # bearing ring bent axially as a curved beam between lobes
q = E*Iring*((waves**2-1)**2)/Rb**4*(flat/2/1000)                     # N/m line load that flattens the wave (ring of high torsional stiffness: upper bound)
Fflat = q*Pit/1000/1e3
seat = 4*.004+.010; relax = .05
Fx_an, M_fat = 514., 30e6                                             # kN per stud at 1.35 x the extreme moment, from analysis/root_joint (200 studs); N m, a moment range, assumed
Dbc = (P.root_od-P.root_wall)/1000; M_ult = Fx_an*1e3*200*5.1/4*P.k**3; Fext = 4*M_ult/(n*Dbc)/1e3      # the moment behind it, 131 MN m; grows with the cube of size
items = [('tensioner scatter', .06*Fv, 'norm', 'assumed: hydraulic tensioner with stretch check'), ('settling of four faces and thread', seat*ks*kf/(ks+kf), 'tri', '26 um in all; assumed, VDI 2230 order of magnitude'), ('laminate creep over life', relax*Fv, 'tri', 'assumed'), ('ring held off by flatness error', Fflat, 'phase', f'{flat} mm in {waves} waves')]
always = items[1][1]*.6+items[2][1]*.6
low_w = Fv-sum(i[1] for i in items); low = Fv-always+items[0][1]*norm(N)+.4*(items[1][1]+items[2][1])*tri(N)-abs(Fflat*phase(N))
need = (1-phi)*Fext
one = lambda x: round(float(x), 2)
# an untreated steel shim of flatness: stretch lost if a stud sees a local step
root = dict(stud=f'M{d:.0f} x {n}, preload {Fv:.0f} kN', stretch_mm=one(stretch), stud_stiffness_kN_per_mm=one(ks), joint_stiffness_kN_per_mm=one(kf), load_factor=round(float(phi), 3), outside_load_per_stud_kN=one(Fext), clamp_needed_kN=one(need), preload_worst_kN=one(low_w), preload_1_in_1000_kN=one(np.quantile(low, .001)),
   margin_worst=one(low_w/need), moment_that_opens_joint_MNm=one(np.quantile(low, .001)*1e3/(1-phi)*n*Dbc/4/1e6), stud_stress_swing_MPa=one(phi*4*M_fat/(n*Dbc)/Ar), swing_if_joint_open_MPa=one(4*M_fat/(n*Dbc)/Ar),
   loss_per_0p1mm_step_kN=one(.1*ks), items=[dict(what=a, kN=one(b), shape=c, note=d_) for a, b, c, d_ in items])
res = dict(air_gap=gapres, root_studs=root, loads=dict(hub_moment_MNm=M/1e6, hub_moment_kind='assumed', root_moment_extreme_factored_MNm=round(M_ult/1e6, 1), root_moment_extreme_kind='computed, analysis/root_joint', root_moment_range_MNm=M_fat/1e6, root_moment_range_kind='assumed'))
(H/'results.json').write_text(json.dumps(res, indent=1))
md = f"""# Tolerance stacks
`python tolerances/stack.py` writes this file. Loads marked assumed are placeholders for the load runs in `validation/`.

## 1. The generator air gap: {g0:.0f} mm on a 10.1 m ring
The published gap is {g0:.1f} mm, one part in a thousand of the diameter: hold a hand-width ring to a tenth of a millimetre and you have the same job.

| always lost | mm | kind |
|---|---|---|
""" + ''.join(f'| {a} | {b:.2f} | {c}: {d_} |\n' for a, b, c, d_ in fixed) + f"""| **total, before any error** | **{f:.2f}** | |

| varies (half band) | mm | why |
|---|---|---|
""" + ''.join(f'| {a} | {b:.2f} | {c}; {w} |\n' for a, b, k, c, w in var) + f"""
* Typical smallest gap round the ring: **{gapres['smallest_round_the_ring_median_mm']} mm**. One machine-moment in a thousand: **{gapres['smallest_round_the_ring_1_in_1000_mm']} mm**. Everything wrong at once: **{worst:.1f} mm**{' (it touches)' if worst <= 0 else ''}.
* The magnets make every error of position bigger, because they pull hardest where the gap is smallest: an oval rotor {A2:.2f} times, a tilted or shifted one {A1:.2f} times. Computed for the boxed rotor drum (`analysis/generator/stiff_drum.py`, ratios {_r[1]:.2f} and {_r[0]:.2f}); the factor for tilt is used for plain shift too, and the stator is held rigid. With the first drum we drew these ratios were above 1: the rotor would have pulled itself onto the stator, and no tolerance would have saved it.
* In the hand: you start with a little finger's width and end with {'a few bank cards' if gapres['smallest_round_the_ring_1_in_1000_mm'] > 2 else 'a couple of coins'}.
* The largest single thief is heat: the stator sits inside, runs warm and grows; the rotor is outside in the wind and does not. Each 10 K of difference costs {AL*10*R*1e3:.2f} mm. A cold gust on a hot machine closes the gap.
* What to do with it: monitor gap at four clock positions, trip on stator-to-rim temperature difference, not on stator temperature alone.

## 2. The blade-root studs: {n} x M{d:.0f}
Preload {Fv:.0f} kN each stretches a stud by **{stretch:.2f} mm**, about {stretch/.76:.1f} bank cards laid flat. That stretch is the whole joint.

| takes preload away | kN | note |
|---|---|---|
""" + ''.join(f'| {a} | {b:.0f} | {c} |\n' for a, b, k, c in items) + f"""
* Outside load per stud at {M_ult/1e6:.0f} MN m: {Fext:.0f} kN; clamp needed to keep the faces shut: {need:.0f} kN; left in the worst case: **{low_w:.0f} kN**, margin {low_w/need:.2f}. One stud in a thousand: {root['preload_1_in_1000_kN']:.0f} kN.
* While the joint stays shut a stud feels {phi*100:.0f}% of the load: {root['stud_stress_swing_MPa']} MPa for a {M_fat/1e6:.0f} MN m swing. Once it opens it feels all of it: {root['swing_if_joint_open_MPa']} MPa. That is why studs break after the preload is gone, not because the load rose.
* A 0.1 mm step under one nut, a hair, throws away {root['loss_per_0p1mm_step_kN']:.0f} kN of {Fv:.0f} if it settles later.
* Flatness: {flat} mm over the 5.2 m face is three sheets of paper across a room. It costs {Fflat:.0f} kN per stud at the crests.
"""
(H/'README.md').write_text(md)
if __name__ == '__main__': print(md)
