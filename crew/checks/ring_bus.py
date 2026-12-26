"""Current and heat on the road from the coils to the converter, by hand.     python crew/checks/ring_bus.py     (runs anywhere, a second)
As drawn in crew/stator.py and crew/electrical.py: two systems of three phases, 120 coil pairs, so 20 pairs a phase and system. Every pair has its own strap to the ring bus of its phase and one to the star ring: all 20 in parallel. The bar, 40 x 10 mm, is open at the terminal box, so each half of the ring ends there with the current of ten pairs; in the box a bar of 40 x 8 and one cable of 90 mm outside carry a whole phase. Two coils in a pair in series, twenty turns a coil (assumed in the source).
Field figures at rated torque, current on the torque axis, from analysis/generator/results_power_factor.json. Copper at 120 C. Heat leaves by free air and radiation at 13 W/m2K and through 3 mm of tape at 0.25 W/mK; air 40 C. These four are assumed, and so is the copper in the cable: 1,200 mm2. The heat itself makes copper resist more; not counted, so very high figures are too low. The ends of the bar are the hottest place, the far side is cool.
bigger: other bars at the connection as drawn. series: pairs of a phase in series, copper as drawn. The published design asks for 3,300 V between two phases at no load (WISDEM/optimize_generator.py, E_p). Nothing here has been built."""
import json, math, pathlib; H = pathlib.Path(__file__).resolve(); r = json.loads((H.parents[2]/'analysis/generator/results_power_factor.json').read_text())['data']; LAM0 = json.loads((H.parents[2]/'analysis/generator/results_magnetics.json').read_text())['data']['linkage']; r = r['sweep'][0]
RHO = 1.724e-8*(1+.00393*100); W = 2*math.pi*12.6
def bar(i, a, b): w = i*i*RHO/(a*b*1e-6); p = 2*(a+b+12)/1e3; q = w/p; return dict(A_per_mm2=round(i/a/b, 1), heat_W_per_m=round(w), copper_C=round(40+q/13+q*.003/.25))
def road(ser, a=40., b=10.):
    n = 20//ser; i = r['NI']/20/2**.5; v = lambda l: l/80*2*20*ser*W/2**.5*3**.5; ph = i*n
    return dict(volt_between_phases_no_load=round(v(LAM0)), volt_at_rated=round(v(r['linkage'])), MVA=round(3**.5*v(r['linkage'])*ph*2/1e6, 1), kA_a_phase=round(ph/1e3, 2), ring_bar={'size': f'{a:.0f} x {b:.0f}', 'kA': round(ph/2e3, 2), **bar(ph/2, a, b)}, box_bar={'kA': round(ph/1e3, 2), **bar(ph, 40., 8.)}, cable_A_per_mm2=round(ph/1200, 1))
out = {'as drawn': road(1), **{f'bigger, {b:.0f} thick': road(1, 40., b) for b in (20., 30., 40.)}, **{f'{s} pairs in series': road(s) for s in (2, 4)}}
for k, v in out.items(): print(k, v)
H.with_suffix('.json').write_text(json.dumps(out, indent=1)+'\n')
