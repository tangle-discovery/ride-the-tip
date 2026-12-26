#!/usr/bin/env python3
"""Main bearings: loads from weight, thrust and rotor moments; roller loads; Hertz pressure; ISO 281 life; axial/radial ratio.
The constants of ISO 281 and ISO 76 are from memory; no maker's figure stands behind any rating here.
PUBLISHED: bearing positions (1.0 m behind the hub, 1.2 m apart), nose 2.2 m outside, shaft 2.8 m inside, masses, types CARB (front) and
SRB (rear, locating). From these follow the weight reactions.
OURS: the roller sets drawn into that 300 mm ring space, so every rating, contact pressure and life below belongs to OUR roller set.
The reference names no bearing, so nothing here is "the life of the reference bearing"."""
import json, sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np; from scipy.optimize import fsolve
from common import *; from common.loads import Loads, spread
G9 = 9.81; TILT = np.radians(6); 
# kg, metres ahead of the front bearing along the shaft. The hub hangs 4.356 m ahead; the blades, coned and bent to windward, 7.13 m (centre of mass of the drawn blades,
# analysis/strength; half their moment about the roots, found in the core with still air, gives 7.2 by hand). Until 24 December both hung at 4.356.
HUB, BLADES = (69014, 4.356), (203763, 7.13)
W = dict(rotor=(HUB[0] + BLADES[0], (HUB[0] * HUB[1] + BLADES[0] * BLADES[1]) / (HUB[0] + BLADES[0])), gen_rotor=(130300, -.575), lss=(15730, .10))
SPAN = 1.2; HUBARM = 3.97
# the roller sets as drawn: read from cad/params.py, the source of the drawings too (2.2 m bore, 2.8 m housing)
sys.path.append(str(Path(__file__).resolve().parents[2] / 'cad')); from params import make, bearing_geom; BG = bearing_geom(make())
SRB = dict(D=BG['d2'] / 1e3, L=BG['l2'] / 1e3, Z=BG['n2'], rows=2, alpha=np.radians(BG['beta']), Dpw=2 * BG['pr'] / 1e3, crown=.985, name='rear SRB')
CARB = dict(D=BG['d1'] / 1e3, L=BG['l1'] / 1e3, Z=BG['n1'], rows=1, alpha=0., Dpw=2 * BG['pr'] / 1e3, crown=.985, name='front CARB')
EP = 210e9 / (1 - .3**2) / 2                                             # contact modulus E' = E/2(1-nu^2)
STILL = float(np.mean([q['My'] for q in json.loads((AN / 'strength/still.json').read_text())['runs'] if q['gravity']]))      # N m, nose down: the part of the blades' weight that the flap moments already hold (analysis/strength/still.mjs)
def hub_moments(d):
    """tilting and yawing moment of air and motion at the hub centre, fixed axes; + tilts the rotor back. A root moment grows to the hub centre by the thrust arm of a blade, 75 m; the blades' own weight is taken out, because it is in W"""
    az = d['azimuth_rad']; f = [d['flap1_Nm'], d['flap2_Nm'], d['flap3_Nm']]; sc = 1 + HUBARM / 75.
    return (sum(q * np.cos(az + i * 2 * np.pi / 3) for i, q in enumerate(f)) - STILL) * sc, sum(q * np.sin(az + i * 2 * np.pi / 3) for i, q in enumerate(f)) * sc
def rating(b):
    """ISO 281 basic dynamic radial rating and ISO 76 static rating, from the roller geometry [N]"""
    D, L, Dp = b['D'] * 1e3, b['L'] * 1e3, b['Dpw'] * 1e3; g = D * np.cos(b['alpha']) / Dp
    fc = 207.9 * .83 * g**(2/9) * (1 - g)**(29/27) / (1 + g)**.25 * (1 + (1.04 * ((1 - g) / (1 + g))**(143/108))**4.5)**(-2/9)
    C = 1.15 * fc * (b['rows'] * L * np.cos(b['alpha']))**(7/9) * b['Z']**.75 * D**(29/27)
    return C, 44 * (1 - g) * b['rows'] * b['Z'] * L * D * np.cos(b['alpha']), fc
def reactions(T, My, Mz, SPAN=SPAN):
    """rotor thrust and moments at the hub centre (My tilts the rotor back, Mz yaws it) -> radial vectors at front, rear; axial"""
    c, s = np.cos(TILT), np.sin(TILT); Fz = -sum(m for m, _ in W.values()) * G9 * c; M = sum(m * a for m, a in W.values()) * G9 * c    # nose-down weight moment about the front bearing
    R2z = -(M - My) / SPAN; R1z = -Fz - R2z; R2y = Mz / SPAN; R1y = -R2y
    return np.hypot(R1y, R1z), np.hypot(R2y, R2z), np.abs(T + sum(m for m, _ in W.values()) * G9 * s), R1z, R2z      # 6 deg tilt sends the weight component the same way as thrust
def Peq(b, Fr, Fa):
    a = b['alpha']
    if a == 0: return Fr
    e = 1.5 * np.tan(a); return np.where(Fa <= e * Fr, Fr + .45 / np.tan(a) * Fa, .67 * Fr + .67 / np.tan(a) * Fa)
def rollers(b, Fr, Fa):
    """rigid rings, each roller line contact Q = K d^(10/9): returns largest roller load, and share of the axially loaded row"""
    ph = np.arange(b['Z']) * 2 * np.pi / b['Z']; K = 7.86e4 / 2**(10/9) * 1 * (b['L'] * 1e3)**(8/9) ; a = b['alpha']; sg = [1, -1] if b['rows'] == 2 else [0]     # N/mm^(10/9), two contacts in series
    def Qs(x): return [K * np.maximum(x[0] * np.cos(ph) * np.cos(a) + s * x[1] * np.sin(a), 0)**(10/9) for s in sg]
    def f(x):
        q = Qs(x); r = [sum((v * np.cos(ph)).sum() for v in q) * np.cos(a) - Fr]
        r.append(sum(s * v.sum() for s, v in zip(sg, q)) * np.sin(a) - Fa if b['rows'] == 2 else x[1]); return np.array(r) / max(Fr, 1)
    x = np.array([.3, .3 if b['rows'] == 2 else 0]); 
    for start in (.2, .5, 1., 2.):
        x, inf, ok, _ = fsolve(f, [start, start if b['rows'] == 2 else 0], full_output=True)
        if ok == 1 and np.abs(f(x)).max() < 1e-6: break
    else: raise RuntimeError('roller equilibrium')
    q = Qs(x); return max(v.max() for v in q), [v.sum() for v in q]
def hertz(b, Q): 
    ri = 1 / (1 / (b['D'] / 2) + 1 / (b['Dpw'] / 2 - b['D'] / 2)); w = Q / b['L']; return np.sqrt(w * EP / (np.pi * ri)), np.sqrt(4 * w * ri / (np.pi * EP))
def aiso(b, P, C0, rpm, nu, ec):
    n1 = 45000 * rpm**-.83 * (b['Dpw'] * 1e3)**-.5; k = nu / n1; Cu = C0 / 8.2 * (100 / (b['Dpw'] * 1e3))**.3; k_ = min(k, 4)
    c = (1.5859, 1.3993, .054381) if k_ < .4 else (1.5859, 1.2348, .19087) if k_ < 1 else (1.5859, 1.2348, .071739); t = 1 - (c[0] - c[1] / k_**c[2]) * (ec * Cu / P)**.4
    return min(50, .1 * max(t, 1e-3)**-9.185), k
if __name__ == '__main__':
    R = Results('bearings', 'bearings.py'); Lo = Loads(); res = {}
    Cs, C0s, fcs = rating(SRB); Cc, C0c, _ = rating(CARB); print('SRB C %.1f MN C0 %.1f MN fc %.1f | CARB C %.1f MN C0 %.1f' % (Cs/1e6, C0s/1e6, fcs, Cc/1e6, C0c/1e6))
    r = reactions(0, 0, 0); print('weight only: front %.2f MN rear %.2f MN' % (r[3]/1e6, r[4]/1e6)); hand1 = r[3], r[4]
    dam1 = dam2 = rev = 0; bins = []; hi = [0, 0]; frac = below = 0; hrs = 0
    for run in Lo.runs:
        d = run['d']; My, Mz = hub_moments(d)
        F1, F2, Fa, r1, r2 = reactions(d['thrust_N'], My, Mz); P1, P2 = F1, Peq(SRB, F2, Fa); n = np.maximum(np.abs(d['omega_rad_s']), 0) / 2 / np.pi
        if run in Lo.fatigue:
            h = run['hours'] * 3600; p1 = (np.sum(n * P1**(10/3)) / n.sum())**.3; p2 = (np.sum(n * P2**(10/3)) / n.sum())**.3; N = n.mean() * h
            dam1 += N / (1e6 * (Cc / p1)**(10/3)); dam2 += N / (1e6 * (Cs / p2)**(10/3)); rev += N; hrs += h / 3600; ratio = Fa / F2; frac += np.mean(ratio > 1.5 * np.tan(SRB['alpha'])) * h / 3600
            below += np.mean(r2 * hand1[1] < 0) * h / 3600
            bins.append(dict(U=run['U'], P1=p1, P2=p2, Fr2=F2.mean(), Fa=Fa.mean(), FaFr=float(np.median(ratio)), hours=run['hours'], My=My.mean(), Mystd=My.std()))
        hi = [max(hi[0], F1.max()), max(hi[1], F2.max())]
    for b in bins: print({k: round(float(v) / (1e6 if k[0] in 'PFM' and k != 'FaFr' else 1), 2) for k, v in b.items()})
    yr = 25; L1, L2 = yr / dam1, yr / dam2; e = 1.5 * np.tan(SRB['alpha']); P2m = (sum(b['hours'] * b['P2']**(10/3) for b in bins) / hrs)**.3; P1m = (sum(b['hours'] * b['P1']**(10/3) for b in bins) / hrs)**.3; Frm = sum(b['hours'] * b['Fr2'] for b in bins) / hrs; Fam = sum(b['hours'] * b['Fa'] for b in bins) / hrs
    system = (L1**-1.125 + L2**-1.125)**(-1/1.125)
    Q2, rows = rollers(SRB, Frm, Fam); Q1, _ = rollers(CARB, P1m, 0); handQ = 4.08 * P1m / CARB['Z']; pm2, a2 = hertz(SRB, Q2); pm1, a1 = hertz(CARB, Q1); X1, _ = rollers(CARB, hi[0], 0); X2, _ = rollers(SRB, hi[1], 2.7e6)
    print('Q CARB %.0f kN (hand 4.08F/Z %.0f), SRB %.0f kN; rows' % (Q1/1e3, handQ/1e3, Q2/1e3), [v/1e6 for v in rows], 'Hertz', pm1/1e9, pm2/1e9, 'extreme', hertz(CARB, X1)[0]/1e9, hertz(SRB, X2)[0]/1e9)
    lub = {ec: (aiso(CARB, P1m, C0c, 6.5, 200, ec), aiso(SRB, P2m, C0s, 6.5, 200, ec)) for ec in (.1, .3, .6)}; print('a_ISO (kappa) by cleanliness', lub)
    def lives(sp, Lo=Lo):
        """basic life of front and rear for a spacing"""
        D = [0., 0.]
        for run in Lo.fatigue:
            d = run['d']; My, Mz = hub_moments(d)
            F1, F2, Fa, *_ = reactions(d['thrust_N'], My, Mz, sp); n = d['omega_rad_s'] / 2 / np.pi * run['hours'] * 3600 / len(F1)
            for i, (P, C) in enumerate(((F1, Cc), (Peq(SRB, F2, Fa), Cs))): D[i] += np.sum(n * (P / C)**(10/3)) / 1e6
        return [yr / q for q in D]
    pair = lambda l: (l[0]**-1.125 + l[1]**-1.125)**(-1/1.125)
    spans = (1.2, 1.8, 2.4, 3.0, 3.6, 4.8, 6.0, 7.2, 8.4); one = {sp: lives(sp) for sp in spans}; sweep = {sp: pair(l) for sp, l in one.items()}; print('life of front, rear against spacing', one); print('pair', sweep)
    sp25 = float(np.interp(25, list(sweep.values()), spans)) if sweep[8.4] > 25 else None; least = [min(l) for l in one.values()]; span1 = float(np.interp(25, least, spans)) if least[-1] > 25 else None      # beyond the range np.interp gives its end value: that is no result
    seeds = [lives(1.2, L) for L in Lo.each()]; W0 = [yr / (rev * (abs(h) / C)**(10/3) / 1e6) for h, C in zip(hand1, (Cc, Cs))]; print('weight alone', W0, 'by seed', seeds)
    # capacity for 25 years at the published spacing, and what roller length that takes: C grows as (rows x length)^(7/9) in the same ring space
    need = [Cc * (25 / L1)**.3, Cs * (25 / L2)**.3]; grow = [(n / c)**(9/7) for n, c in zip(need, (Cc, Cs))]; length = [CARB['L'] * grow[0], SRB['L'] * 2 * grow[1]]; CAT = 18.7e6; print('needed C', need, 'roller length', length, 'in 1.2 m')
    src = 'Load series: ' + Lo.src
    old = lambda k: was('analysis.bearings.' + k)
    own = 'belongs to OUR roller set, not to the reference, which names no bearing. The constants of ISO 281 are from memory and no maker\'s figure stands behind the rating. '
    R.claim('front_weight', 'Front bearing radial load from weight alone', hand1[0], 'N', 'computed', 'analysis/bearings/bearings.py statics on published masses and positions', 'published masses and stations, centre of mass of the blades from the drawn blades: hub 69.0 t at 4.36 m and blades 203.8 t at 7.13 m ahead of the front bearing, generator rotor 130.3 t behind it, bearings 1.2 m apart')
    R.claim('rear_weight', 'Rear bearing radial load from weight alone, pulling down', abs(hand1[1]), 'N', 'computed', 'analysis/bearings/bearings.py statics on published masses and positions', 'same inputs')
    R.computed('front_max', 'Front bearing highest radial load in all runs', hi[0], 'N', old('front_max') + src); R.computed('rear_max', 'Rear bearing highest radial load in all runs', hi[1], 'N', old('rear_max') + src)
    R.computed('needed_front', 'Dynamic rating a front bearing needs for 25 years at the published spacing', need[0], 'N', old('needed_front') + f'loads x speed only; {need[0]/CAT:.1f} times the catalogue figure below. {length[0]*1e3:.0f} mm of roller in our ring space'); R.computed('needed_rear', 'Dynamic rating a rear bearing needs for 25 years at the published spacing', need[1], 'N', old('needed_rear') + f'{need[1]/CAT:.1f} times the catalogue figure; {length[1]*1e3:.0f} mm of roller over two rows. Both sets together need {sum(length):.2f} m of roller in a 1.2 m spacing: they do not fit')
    R.claim('catalogue', 'Largest-bore spherical roller bearing we found listed: 248/1800, bore 1.8 m', CAT, 'N', 'published', 'https://medias.schaeffler.com/medias/en!hp.ec.br.pr/248*248/1800-B-MB', 'opened: false. Read from a search result; the page refuses us. No listed bearing found at the published 2.2 m bore, so one would be made to order')
    R.computed('C_front', 'Rating of the front roller set we drew', Cc, 'N', own + 'ISO 281 formula; one row of 49 rollers 135 x 500 mm'); R.computed('C_rear', 'Rating of the rear roller set we drew', Cs, 'N', own + 'two rows of 49 rollers 135 x 215 mm, ' + f'{BG["beta"]:.2f} degrees')
    R.computed('L10_pair', 'Basic life of our two roller sets together', system, 'years', old('L10_pair') + 'Those hung the blades at the place of the hub, 4.36 m ahead of the front bearing instead of 7.13, and took 10 degrees for the contact angle instead of the 6.9 drawn, so they cannot be compared with this figure one to one. The number to quote: the pair fails when either one does, so it lasts shorter than each alone. ' + own + spread([pair(q) for q in seeds]) + f'Weight alone, no wind: {W0[0]:.0f} front, {W0[1]:.0f} rear')
    R.computed('L10_front', 'Basic life of the front roller set we drew', L1, 'years', old('L10_front') + own + src); R.computed('L10_rear', 'Basic life of the rear roller set we drew', L2, 'years', old('L10_rear') + own + src)
    print('25 years: each', span1, 'pair', sp25, '(None: not reached up to 8.4 m); at 8.4 m', one[8.4], sweep[8.4])
    if span1: R.computed('span_each', 'Spacing at which each of our two sets reaches 25 years', span1, 'm', old('span_each') + 'published spacing 1.2 m; bearing loads are moments divided by this length')
    if sp25: R.computed('span_pair', 'Spacing at which our two sets together reach 25 years', sp25, 'm', old('span_pair') + 'the pair fails when either one does')
    R.computed('fa_fr', 'Rear bearing mean axial over mean radial load', Fam / Frm, '-', f'limit e = {e:.2f} for a contact angle of {BG["beta"]:.1f} degrees; above it one roller row unloads'); R.computed('fa_fr_time', 'Operating time with axial/radial above e', 100 * frac / hrs, '%', src)
    R.computed('hertz_front', 'Contact pressure, our front set, life-equivalent load', pm1, 'Pa', f'most loaded roller {Q1/1e3:.0f} kN, hand 4.08 F/Z {handQ/1e3:.0f} kN'); R.computed('hertz_rear', 'Contact pressure, our rear set, mean load', pm2, 'Pa')
    R.computed('hertz_front_max', 'Contact pressure, our front set, highest load', hertz(CARB, X1)[0], 'Pa', 'ISO 76 static limit for rollers is 4 GPa')
    R.data.update(bins=bins, L=[L1, L2, system], rows=rows, reversal_hours=below, hours=hrs, a_iso={str(k): v for k, v in lub.items()}, half_width=[a1, a2], Q=[Q1, Q2], extreme=hi, equivalent=[P1m, P2m], sweep=sweep, each=one, needed=need, roller_length=length, weight_only=W0, by_seed=seeds); R.save()
