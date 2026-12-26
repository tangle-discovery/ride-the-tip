"""Seat of the stator disc on the planned nose: bolts and fitted pins. Hand sums, factors and steel values from memory (EN 1993-1-8). Loads at s 7,096 from the strength owner: weight 2.99 MN, tilting 4.2 MN m (x 1.1); turning 19.8 MN m x 1.35 from the load series, or 3 x rated torque x 1.35 in a short circuit (3 x is an assumption)
python crew/checks/disc_seat.py"""
import json, math, pathlib
pi = math.pi; A = pathlib.Path(__file__).resolve().parents[2]/'analysis/generator'
T = next(c['value'] for c in json.loads((A/'results_magnetics.json').read_text())['claims'] if c['id'].endswith('.torque_target')); T = T/1e6 if T > 1e5 else T
AS = {42: 1121., 48: 1473., 56: 2030., 64: 2676.}; HEX = {42: 65, 48: 75, 56: 85, 64: 95}
W, M = 2.99*1.1, 4.2*1.1; run, short = 19.8*1.35, 3*T*1.35
print(f'rated torque {T:.1f} MN m; at the seat with factors: weight {W:.2f} MN, tilting {M:.1f} MN m, turning {run:.1f}, short circuit {short:.1f} MN m')
for R in (1.5, 1.575):
    for d, n in ((48, 72), (56, 60), (56, 72), (64, 60)):
        Fp = .7*1000*AS[d]/1e6; pull = 4*M/(n*2*R); cl = n*Fp-0; hold = cl*.3/1.25*1.; need = lambda t: t/R+W
        print(f'r {R*1e3:.0f}: {n} M{d} 10.9, {2*pi*R*1e3/n:.0f} apart (nut {HEX[d]} wide): preload {Fp:.2f} MN, pull from tilting {pull:.3f} a bolt; friction 0.3 holds {hold:.0f} MN, used {need(run)/hold:.2f} turning, {need(short)/hold:.2f} short circuit')
    for d, n in ((60, 24), (60, 36), (70, 36)):
        f = lambda t: (t/R+W)*1.3/n
        print(f'r {R*1e3:.0f}: {n} pins of {d}, 42CrMo4 900, alone: shear {f(run)/(.6*900*pi/4*d*d/1.25/1e6):.2f} turning, {f(short)/(.6*900*pi/4*d*d/1.25/1e6):.2f} short circuit; pressure over 75 of the disc {f(short)*1e6/d/75:.0f} N/mm2, over 85 of the ring {f(short)*1e6/d/85:.0f}')
print('72 fitted bolts M56 10.9, shank 60 reamed through disc and ring together, shear plane in the shank, 1.3 for uneven sharing, friction not counted:')
for R in (1.5, 1.576):
    f = lambda t: (t/R+W)*1.3/72; v = .5*1000*pi/4*60**2/1.25/1e6
    print(f'  r {R*1e3:.0f}: turning {f(run)/v:.2f}, short circuit {f(short)/v:.2f}, the same with 1.1 for an accident {f(short*1.1/1.35)/v:.2f}; pressure on the disc over 75 {f(short)*1e6/60/75:.0f} N/mm2; free iron between holes {2*pi*R*1e3/72-60:.0f}')
print(f'flat for the washer (105) behind: the corner R 120 on the cone (r 1403 at s 7,190) ends at about r {1403+120}, so bolt circle from r {1403+120+53}; edge 1.2 x 60 = 72, so ring out to r {1403+120+53+72}')
