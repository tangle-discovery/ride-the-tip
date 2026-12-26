"""How much the heat takes from the air gap at rated power: stator against rotor rim, by hand, on top of heat_road.py.     python crew/checks/gap_heat.py     (seconds)
STATOR. Its bore side at r 5069 moves out with the drum (r 4500) or, where the 24 blocks touch and push each other, with their yoke (r 4566), and with the teeth, which grow along their own length. Both ways are given; the truth lies between.
ROTOR. Rim between the air of the gap, its magnets' own heat and the wind outside. ASSUMED: film in the gap 45 W/m2K, outside 40 W/m2K on the plain rim (fins and panels counted in; 20 and 100 beside it), steel 11.5e-6 per K, copper and iron warm together.
CHANGES in time: three lumps (copper with iron, drum with the iron, rim), steady flow of heat from heat_road.py. Gust: outside air 20 K colder at once. Fans out: the air's share of the heat stays in the iron until the load is off, 10 minutes assumed. Nothing here has been built."""
import json, math, pathlib, numpy as np, heat_road as H
AL = 11.5e-6; CASE = dict(ed=2, cu=80*16.5*4.83, win=6, slit=20., rows=2, fan=(1100., 2.2), pitch=3.2, thick=.5); AR = 2*math.pi*5.13*H.LEN; HI, QM = 45., H.MA['losses']['magnets']
def rim(tair, out, ho): return (HI*tair+ho*out+QM/AR)/(HI+ho)
def state(out, ho=40., load=1., **more):
    q = H.solve(raw=True, out_air=out, share=load, **{**CASE, **more}); T, r = q['T'][:q['M']], q['r']; w = q['area']; tooth = float((T*w)[r > H.RS].sum()/w[r > H.RS].sum()); yoke = float((T*w)[r <= H.RS].sum()/w[r <= H.RS].sum()); drum = (float(q['Ta'][0])+q['tair'])/2; R = rim(q['tair'], out, ho)
    return dict(copper=float(q['T'][q['M']:].max()), tooth=tooth, yoke=yoke, drum=drum, rim=R, gap_air=float(q['tair']))
def closes(s, base=20.):
    """mm the gap gets smaller against everything at base, C: with the drum, with the yoke"""
    t = (s['tooth']-base)*(5068.7-4613.2); rot = (s['rim']-base)*5078.8; return [round(AL*(b+t-rot), 2) for b in ((s['drum']-base)*4500+(s['yoke']-base)*113, (s['yoke']-base)*4613.2)]
def main():
    o = {}
    for out in (40., 20., -10.):
        for ho in (20., 40., 100.):
            s = state(out, ho); o[f'rated, outside {out:.0f} C, film outside {ho:.0f}'] = dict({k: round(v) for k, v in s.items()}, gap_smaller_mm=closes(s))
    s = state(40., slit=1.8, fold=14, fan=(250., 1.8), rows=1, pitch=9.6, thick=1.2, load=.3); o['as drawn but coil of 80 turns, 0.3 of the torque, outside 40 C'] = dict({k: round(v) for k, v in s.items()}, gap_smaller_mm=closes(s))
    # in time
    ci = 150e3*460+64e3*385; cr = (41e3+24e3)*460; print('heat stores MJ/K: stator', round(ci/1e6), 'rim', round(cr/1e6))
    for nm, o0, o1, start in (('start cold at -10 C to rated', -10., -10., 'cold'), ('start cold at 20 C to rated', 20., 20., 'cold'), ('gust: outside 20 K colder at once, from 20 C', 20., 0., 'warm')):
        e, a = state(o1), state(o0); Tr = a['rim'] if start == 'warm' else o0; x = 1. if start == 'warm' else 0.; Q = 8.0e5; tau = ci*(e['yoke']*.25+e['tooth']*.75-o1)/Q; b0 = {k: (a[k] if start == 'warm' else o0) for k in ('tooth', 'yoke', 'drum', 'gap_air')}; worst = (-9, 0)
        s = dict(b0)
        for i in range(2000):
            dt = 60.; f = dt/tau
            for k in ('tooth', 'yoke', 'drum', 'gap_air'): s[k] += (e[k]-s[k])*f
            Tr += dt*AR*(HI*(s['gap_air']-Tr)+40.*(o1-Tr)+QM/AR)/cr; c = max(closes(dict(s, rim=Tr)))
            if c > worst[0]: worst = (c, i/60)
        o[nm] = dict(most_the_gap_closes_mm=worst[0], after_hours=round(worst[1], 1), stator_time_constant_h=round(tau/3600, 1))
    s = state(40.); rise = 5.2e5*600/ci; s = {k: v+(rise if k in ('tooth', 'yoke', 'drum') else 0) for k, v in s.items()}; o['fans out for 10 minutes at full load, outside 40 C'] = dict(stator_K_hotter=round(rise, 1), gap_smaller_mm=closes(s))
    # wider gap: more current for the same torque, wave formula: torque at the same current -2 percent at 11 mm, -4 at 12
    for g_ in (10., 11., 12.):
        H.GAP[0] = g_; lo, hi = .3, 1.3
        for _ in range(10): x = (lo+hi)/2; lo, hi = (x, hi) if H.solve(**dict(CASE, share=x))['hottest_copper_C'] < 129 else (lo, x)
        q = H.solve(**CASE); o[f'gap {g_:.0f}'] = dict(current_more_than_gap_10=round(H.more(), 3), kW=q['kW'], hottest_copper_C_slices=q['hottest_copper_C'], hottest_copper_C_plus_11=q['hottest_copper_C']+11, torque_share_at_40_C=round(lo, 2))
    o = {'state': 'gap 12 but for the last lines; cooling not drawn yet', **o}
    for k, v in o.items(): print(k, json.dumps(v))
    pathlib.Path(__file__).with_suffix('.json').write_text(json.dumps(o, indent=1)+'\n')
if __name__ == '__main__': main()
