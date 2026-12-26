#!/usr/bin/env python3
"""Blade root studs: extreme load, preload margin, 25-year fatigue. Rainflow and Miner in common/loads.py (checked there on ASTM E1049).
The scatter between wind seeds is quoted beside each life."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).parent))
import numpy as np; from common import *; from common.loads import *
from joint_fe import V1, V2, props, PCD
MEM = "Curve constants from memory. "
RBC = PCD / 2e3; W = 66722 * 9.81; GF, GM = 1.35, 1.25          # IEC 61400-1 load factor for DLC 1.3; fatigue material factor, assumed 1.25
def cat(d, base=50., scale=1.): return base * scale * (30 / d)**.25                       # EN 1993-1-9 table 8.1 bolts in tension, category 50, size reduction
def life(Lo, phi, q, n_ang=12, sc=None, share=1.):
    """worst stud: damage in 25 years at n_ang places round the root"""
    dam = np.zeros(n_ang); sc = sc or cat(q['d']) / GM; s5 = sc * (2 / 5)**(1/3)
    for r in Lo.fatigue:
        f, e = r['d']['flap1_Nm'], r['d']['edge1_Nm']
        for i in range(n_ang):
            a = np.pi * i / n_ang; K = r['d'].setdefault('_rain', {}); a in K or K.update({a: rainflow(f * np.cos(a) + e * np.sin(a))}); rg, m, n = K[a]; s = phi * share * rg * 2 / (q['n'] * RBC) / props(q)['As']; dam[i] += sn_damage(s, n, s5, 3., 5., 5e6) * r['reps']
    return dam
def need(Lo, p, q, sc=None):
    """factor on stress that brings the life to exactly 25 years"""
    lo, hi = .05, 20.
    for _ in range(14): mid = np.sqrt(lo * hi); lo, hi = (mid, hi) if life(Lo, p, q, 6, sc, mid).max() < 1 else (lo, mid)
    return lo
if __name__ == '__main__':
    R = Results('root_joint', 'fatigue.py'); Lo = Loads(); fe = json.loads((AN / 'root_joint/results_joint_fe.json').read_text())['data']['cases']; VDI = .85 * (150 / 42 + 45) * 2      # VDI 2230 endurance range of a rolled thread, twice the amplitude; formula from memory
    M, f = Lo.extreme(lambda d: np.hypot(d['flap1_Nm'], d['edge1_Nm'])); Mx = M * GF; out = {}; Mfat = max(np.hypot(r['d']['flap1_Nm'], r['d']['edge1_Nm']).max() for r in Lo.fatigue)
    for nm, q, c in (('v1', V1, 'v1_back'), ('v1_raceway', V1, 'v1_raceway'), ('v2', V2, 'v2_back'), ('v2_raceway', V2, 'v2_raceway')):
        P_ = props(q); phi = fe[c]['phi']; Fx = 2 * Mx / (q['n'] * RBC); st = float(np.interp(Fx, fe[c]['loads'], fe[c]['stud'])); o = out[nm] = dict(phi=phi, ext=Fx, stud=st, waist_util=st / 940 / min(P_['Aw'], P_['As']), clamp_left=P_['Fp'] - (1 - phi) * Fx, clamp_left_loose=.9 * P_['Fp'] - (1 - phi) * Fx)
        for cn, sc in (('EN50', None), ('VDI', VDI / GM)): o[cn] = 25 / life(Lo, phi, q, sc=sc).max(); o[cn + '_seeds'] = [25 / life(L, phi, q, sc=sc).max() for L in Lo.each()]
        o['margin'] = need(Lo, phi, q); o['open'] = 25 / life(Lo, 1., q, 6).max()
        print(nm, clean(o), flush=True)
    S = {}
    for ch in ('flap1_Nm', 'edge1_Nm'): c = [(r['reps'], *rainflow(r['d'][ch])) for r in Lo.fatigue]; S[ch] = {m: (sum(k * np.sum(n * rg**m) for k, rg, _, n in c) / 1e7)**(1 / m) for m in (4, 10)}
    print('25-year damage-equivalent ranges at 1e7 cycles', S); a, b, br = out['v1'], out['v2'], out['v2_raceway']; src = 'Load series: ' + Lo.src + '. '; rng = lambda o, k: spread(o[k + '_seeds']) + MEM
    R.computed('extreme_moment', 'Highest blade root moment in the runs, before load factor', M, 'N m', was('analysis.root_joint.extreme_moment') + f'in {f}')
    R.computed('stud_life_v1', 'Stud life of our first joint (168 x M42), EN 1993-1-9 category 50', a['EN50'], 'years', was('analysis.root_joint.stud_life_v1') + src + rng(a, 'EN50') + 'Rejected'); R.computed('stud_life_v1_vdi', 'The same stud and load on VDI 2230', a['VDI'], 'years', was('analysis.root_joint.stud_life_v1_vdi') + rng(a, 'VDI') + 'The rule books differ by 1.8 in stress, which is tenfold in life')
    R.computed('stud_life', 'Stud life of the final joint (200 x M42, 36 mm waist, 250 mm sleeve), category 50', b['EN50'], 'years', was('analysis.root_joint.stud_life') + src + rng(b, 'EN50') + f'{br["EN50"]:.3g} if the ring takes the load at its ball rows'); R.computed('stud_margin', 'Extra stress the final studs stand before life falls to 25 years', b['margin'], 'x', was('analysis.root_joint.stud_margin') + f'{br["margin"]:.2f} held at the ball rows; covers uneven sharing and bending, which are not modelled')
    R.computed('stud_ext', 'Outside load on the worst stud at 1.35 x the extreme moment', b['ext'], 'N', f'preload {props(V2)["Fp"]/1e3:.0f} kN'); R.computed('stud_clamp', 'Clamp force left under that stud', b['clamp_left'], 'N', was('analysis.root_joint.stud_clamp') + f'{b["clamp_left_loose"]/1e3:.0f} kN after losing 10 % preload; at zero the joint opens'); R.computed('stud_util', 'Waist stress at that load over yield', b['waist_util'], '-', 'axial only')
    R.computed('stud_open_life', 'Stud life once preload is lost', b['open'] * 365, 'days', 'why the preload is checked and the studs retightened'); R.computed('del_flap_m10', 'Root flap damage-equivalent range, 25 years at 1e7 cycles, slope 10', S['flap1_Nm'][10], 'N m', was('analysis.root_joint.del_flap_m10')); R.computed('del_edge_m10', 'Root edge damage-equivalent range, 25 years at 1e7 cycles, slope 10', S['edge1_Nm'][10], 'N m', was('analysis.root_joint.del_edge_m10') + 'Mostly the blade\'s own weight, once a turn')
    R.data.update(out, DEL=S, extreme=M, Mfat=Mfat); R.save()
