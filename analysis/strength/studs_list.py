#!/usr/bin/env python3
"""Studs of the ring flanges, door ring and lamp hole for the walls of walls_list.py: same moments as the walls (stop, gust with the grid lost, extreme turbulence, storm at the given seas), loads of the life sums x 1.11.
Schmidt and Neuper for L-flanges, EN 1993-1-8 studs 10.9, preload 0.7 fub, category 50 with size factor (formulas from memory). The head as taken in the wall list presses with 0.9 of its weight. Nothing was built.
  python studs_list.py HEAD_t STORM.jsonl ...  -> results_studs_list.json"""
import sys, json; GIVEN = sys.argv[1:]; sys.argv = sys.argv[:1]
import walls_list as wl; from walls_list import *; import standing_line as sl; from base import AS, preload, ft, script, series, need_factor
AS[80] = 4344.; F_ = script('support/strength'); HEAD = float(GIVEN[0]) * 1e3; line = {}
for f in GIVEN[1:]:
    for l in open(f): j = json.loads(l); line.setdefault((j['Hs'], j['Tp']), []).append(j)
base = dict(tc.TAB); assert any(k[0] < 12 for k in line), 'give the storm runs of the design sea'
SEAS = [('design', lambda h: h < 12)] + ([('ceiling', lambda h: True)] if any(k[0] >= 12 for k in line) else [])      # no figure for a sea that was not run
def storms(keep):
    s = [v for k, v in line.items() if keep(k[0])]; tc.TAB = {**base, **({('storm', 'drawn', 'storm'): {(50 + i / 100, None): dict(M=[tw.top_half([q['M'][n] for q in v]) for n in range(10)], seabed=tw.top_half([q['seabed'] for q in v]), n=len(v)) for i, v in enumerate(s)}} if s else {})}
W_ = json.loads((HERE / 'results_walls_list.json').read_text())['design']['wall_mm']; T_ = np.array(W_) / 1e3; ADD = STEEL_(T_)
at = lambda z: int(np.clip(np.searchsorted(tc.LO, z, 'right') - 1, 0, tc.n - 1))
press = lambda z: .9 * G * (HEAD + sum((tc.MU[j] + ADD[j] / (tc.HI[j] - tc.LO[j])) * (tc.HI[j] - max(tc.LO[j], z)) for j in range(tc.n) if tc.HI[j] > z))
def flange(z, wz, n, d, rb, ri, pre=.7):
    D = float(np.interp(z, tc.R[:, 0], tc.R[:, 1])); t = T_[at(wz)]; rm = (D - t) / 2; b, a = rm - rb, rb - ri; N = press(z); Fv = preload(d) * pre / .7; lam = (.7 * a + b) / (.7 * a); o = {}
    for name, keep in SEAS:
        storms(keep); m, k = extreme(z, 'now'); Z = (4 * m / (2 * rm) - N) / n; o[name] = dict(stud=float(F_.bolt(Z, Fv, a, b, .15)[0]) / ft(d), prying=float(Z * lam / ft(d)), case=k)
    zz = max(z, 15.); q = sl.bend_z(zz) if z >= 15 else (lambda r: (r['tower_fa_Nm'] * 1.08, r['tower_ss_Nm'] * 1.08, 0.)); from common.loads import rainflow, sn_damage; sc = 50e6 * (30 / d)**.25 / 1.15 * .4**(1 / 3); u = 0
    for an in (0, .785, 1.571, 2.356):
        rr = []
        for r in series().fatigue: x = q(r['d']); y = (x[0] * np.cos(an) + x[1] * np.sin(an)) * LIFE_LOAD; g, _, c = rainflow(F_.bolt((4 * y / (2 * rm) - N) / n, Fv, a, b, .15)[0] / (AS[d] * 1e-6)); rr.append((g, c * r['reps']))
        g, c = (np.concatenate([q_[i] for q_ in rr]) for i in (0, 1)); u = max(u, 1 / need_factor(lambda k: sn_damage(k * g, c, sc)))
    return dict(z=z, n=n, d=d, preload_kN=round(Fv / 1e3), rb=round(rb * 1e3, 1), ri=round(ri * 1e3, 1), pitch=round(2e3 * np.pi * rb / n, 1), a=round(a * 1e3), b=round(b * 1e3), fatigue=round(u, 3), used=round(max(o['design']['stud'], o['design']['prying'], u), 3), case=o['design']['case'], **(dict(ceiling=round(max(o['ceiling']['stud'], o['ceiling']['prying']), 3), case_ceiling=o['ceiling']['case']) if 'ceiling' in o else {}))
RINGS = [(5., 6., 208, 72, 4.850, 4.6328), (15., 16., 200, 72, 4.845, 4.6328), (41., 42., 180, 72, 4.825, 4.5958), (67., 68., 168, 64, 4.290, 4.0901), (106., 107., 144, 64, 3.336, 3.1689)]; PRE = .6      # height, wall at, number, thread, circle, bore of the flange, preload / fub
HOLE_CAN, DOOR = .150, .060
def life(z, k, t, curve, D):
    rg, H = swings(z); f = lambda c: max(damage(c * LIFE_LOAD * k * rg / WZ(D, t), h, curve, t, 3.) for h in H); return round(1 / need_factor(f), 3), round(25 / f(1.), 1)
if __name__ == '__main__':
    final = T_.copy(); final[at(-25.)] = HOLE_CAN; out = {'head_t': HEAD / 1e3, 'seas': {str(k): len(v) for k, v in line.items()}, 'walls': [], 'studs': [], 'steel_t': round(float(STEEL_(final).sum() / 1e3)), 'Hz': beat(HEAD, final)}; out['margin'] = round(100 * (out['Hz'] / tb.P1 - 1), 1)
    print(f"steel over the weighed walls {out['steel_t']:+} t, beat {out['Hz']:.4f} Hz, {out['margin']:+} %")
    for i in range(tc.n):
        r = dict(z=float(tc.LO[i]), top=float(tc.HI[i]), mm=round(1e3 * final[i], 1), life_mm=round(1e3 * life_wall(i, 'flush'), 1))
        for name, keep in SEAS: storms(keep); u, k = share(HEAD, final, i); r[name] = round(float(u), 3); r[name + '_case'] = k
        out['walls'].append(r); print(r)
    for z, wz, n, d, rb, ri in RINGS: r = {k: (float(v) if isinstance(v, np.floating) else v) for k, v in flange(z, wz, n, d, rb, ri, PRE).items()}; out['studs'].append(r); print(r)
    c = json.loads((HERE / 'results_door.json').read_text()); q = c['cure']; e = c['cure_coarser_mesh']; i = at(17.5); t2 = final.copy(); t2[i] = DOOR; o = out['door'] = dict(ring_mm=1e3 * DOOR, frame=[q['f'], q['i'], q['o']])
    for m, g in (('fine', q), ('coarse', e)): o['weld_' + m] = life(16., g['hot'], DOOR, 'C1 air', 10.); o['inner_edge_' + m] = life(16., g['inner_edge'], DOOR, 'C1 air', 10.)
    for name, keep in SEAS: storms(keep); o['static_' + name] = round(1.15 * float(share(HEAD, t2, i)[0]), 3)
    print('door', o); j = at(79.4); D = float(np.interp(79.4, tc.R[:, 0], tc.R[:, 1])); out['lamp_hole'] = dict(z=79.4, share_life=life(79.4, 1., final[j], 'D air', D), harsher=life(79.4, 3., final[j], 'C1 air', D)); print('lamp hole', out['lamp_hole'])
    out['cable_hole_years'] = round(float(hole(HOLE_CAN)), 1); print('sea-cable hole', out['cable_hole_years'], 'years'); (HERE / 'results_studs_list.json').write_text(json.dumps(out, indent=1))
