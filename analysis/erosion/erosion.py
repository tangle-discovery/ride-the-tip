#!/usr/bin/env python3
"""Rain erosion of the leading edge: drop impact pressure, years until the coating starts to fail, what it costs in energy, and what
slowing down in heavy rain buys. Life model: Springer (1976) incubation, damage per drop ~ pressure^5.7, drops met ~ speed, so speed^6.7.
Sandia SAND2020-10219C uses the same 6.7 (slide 6) and gives the field figure we calibrate on (slide 4: US fleet repaired after 10 to 15 years)."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np; from common import *
RHOW, CW = 998., 1481.; RHOC, CC = 1150., 1700.                          # water; polyurethane coating (assumed, typical handbook density and sound speed)
S1, S2 = 'https://www.osti.gov/servlets/purl/1822650', 'https://www.osti.gov/servlets/purl/2004117'
def pressure(v): return RHOW * CW * v / (1 + RHOW * CW / RHOC / CC)
def drops(I):
    """Best (1950) drop sizes for rain rate I [mm/h]: diameters [mm], number per m3 in each class"""
    d = np.linspace(.1, 7, 140); D = 1.3 * I**.232; W = 67 * I**.846      # liquid water, mm3 per m3
    f = 2.25 / D * (d / D)**1.25 * np.exp(-(d / D)**2.25) * (d[1] - d[0]); return d, W * f / (np.pi / 6 * d**3)
def damage_rate(v, I, S):
    """incubation damage per second at impact speed v: sum over drops of (hits per area) / (hits per area to the end of incubation)"""
    d, n = drops(I); hits = n * v; N = 7e-6 * (S / pressure(v))**5.7 * 4 / np.pi / (d * 1e-3)**2; return np.sum(hits / N)
# rain, assumed: 8 % of the time, rates log-normal with median 0.7 mm/h and spread 0.95; adds up to the yearly total printed below
FR, MED, SPR = .08, .7, .95; EDGES = np.geomspace(.05, 60, 40); IM = np.sqrt(EDGES[1:] * EDGES[:-1])
from scipy.stats import norm
PR = np.diff(norm.cdf(np.log(EDGES / MED) / SPR)); MMY = FR * 8766 * np.sum(PR * IM)
def yearly(tip, S, cap=None, thr=1e9, r=1.):
    """damage in a year; tip(U) in m/s; cap: tip speed limit used while rain is above thr"""
    U = np.arange(3.25, 25, .5); w = (np.exp(-np.pi / 4 * ((U - .25) / 10)**2) - np.exp(-np.pi / 4 * ((U + .25) / 10)**2)) * 8766 * 3600; D = 0
    for I, p in zip(IM, PR):
        v = tip(U) if cap is None or I < thr else np.minimum(tip(U), cap); v = np.hypot(v * r, .7 * U); D += FR * p * np.sum(w * np.array([damage_rate(x, I, S) for x in v]))
    return D
if __name__ == '__main__':
    R = Results('erosion', 'erosion.py'); rp = rotor(); Uc, Pc, Vt = rp['Wind [m/s]'], rp['Power [MW]'], rp['Tip Speed [m/s]']; tip = lambda U: np.interp(U, Uc, Vt); vm = Vt.max()
    print('published highest tip speed %.1f m/s; rain %.0f mm a year; share of rain time above 5 mm/h %.3f' % (vm, MMY, PR[IM > 5].sum())); p95 = pressure(95.)
    # calibration: the coating strength that gives 10 / 15 years on the US fleet with 80 m/s tips, same shape of speed curve, same rain
    ref = lambda q: (lambda U: tip(U) * q / vm); life = {}; S0 = 1e9; y80 = 1 / yearly(ref(80.), S0)
    for nm, yrs, v in (('10y', 10, 80.), ('15y', 15, 80.), ('10y_84', 10, 84.), ('15y_76', 15, 76.)): S = S0 * (yrs * yearly(ref(v), S0))**(1 / 5.7); life[nm] = dict(S=S, years=1 / yearly(tip, S)); print(nm, 'strength %.0f MPa' % (S / 1e6), 'life at our tip %.2f y' % life[nm]['years'], 'hand (speed ratio)^6.7: %.2f' % (yrs * (v / vm)**6.7))
    S = life['10y']['S']; S15 = life['15y']['S']; need25 = S * (25 / life['10y']['years'])**(1 / 5.7)
    span = {r: 1 / yearly(tip, S, r=r) for r in (1., .9, .8, .7, .6, .5)}; print('years by radius', {k: round(float(v), 1) for k, v in span.items()})
    # rain mode: tip speed held to a cap while rain is above a threshold; torque limit kept, so power falls with speed above rated and by the off-optimum Cp below
    U = np.arange(3.25, 25, .5); w = np.exp(-np.pi / 4 * ((U - .25) / 10)**2) - np.exp(-np.pi / 4 * ((U + .25) / 10)**2); P = np.interp(U, Uc, Pc); aep = np.sum(w * P) * 8766 / 1e3; mode = {}
    for cap, thr in ((80., 2.), (70., 2.), (70., 5.), (60., 5.)):
        q = np.minimum(1, cap / tip(U)); Pq = np.where(P > .99 * P.max(), P * q, P * np.maximum(1 - 1.2 * (1 - q)**2, 0)); Pq = np.minimum(Pq, P.max() * q); lost = FR * PR[IM > thr].sum() * np.sum(w * (P - Pq)) / np.sum(w * P)
        mode[f'{cap:.0f} m/s above {thr:.0f} mm/h'] = dict(gain=yearly(tip, S) / yearly(tip, S, cap, thr), lost=100 * lost)
    print('energy %.1f GWh a year without losses; rain modes' % aep, mode)
    # what worn edges cost: strip estimate for the outer 30 %, against the Sandia table
    lam = 9.; r = np.linspace(.7, 1, 61); loss = lambda dcd, cl, dcl: np.trapezoid(2 * r * (lam * r * dcd / cl + .15 * dcl), r); cp4 = loss(.012, 1.2, .1); cp3 = loss(.006, 1.2, .05); e = {}
    for V in (8.5, 10.):
        ww = np.exp(-np.pi / 4 * ((U - .25) / V)**2) - np.exp(-np.pi / 4 * ((U + .25) / V)**2)
        for nm, c in (('cat3', cp3), ('cat4', cp4)): avail = .5 * 1.225 * np.pi * 120.97**2 * U**3 * .457 / 1e6; Pn = np.where(P < .99 * P.max(), P * (1 - c), np.minimum(P, np.maximum(avail * (1 - c), 0))); e[f'{nm}_{V}'] = 100 * np.sum(ww * (P - Pn)) / np.sum(ww * P)
    print('Cp loss cat3 %.3f cat4 %.3f' % (cp3, cp4), 'energy loss %', e)
    R.computed('pressure', 'Pressure under a rain drop hitting the tip at 95 m/s', p95, 'Pa', f'water hammer against a polyurethane coat; {RHOW*CW*95/1e6:.0f} MPa against a rigid wall. Coat density and sound speed assumed')
    R.claim('field', 'Years before a US onshore turbine needs its leading edges repaired', '10 to 15', 'years', 'published', S1 + ' slide 4', 'opened; an assumption of that study, not a survey')
    R.computed('life', 'Years until the tip coating starts to fail at our tip speed', life['10y']['years'], 'years', f'{life["15y"]["years"]:.1f} from the 15-year field figure; {life["10y_84"]["years"]:.1f} to {life["15y_76"]["years"]:.1f} if the fleet tip speed is 84 or 76 instead of 80 m/s (assumed; the slide shows it only as a plot). Hand (80/{vm:.0f})^6.7 gives {10*(80/vm)**6.7:.1f}. Same coat and same rain assumed; a modern shield lasts longer')
    R.computed('strength_25', 'Coating strength needed for 25 years over what the field figure implies', need25 / S, 'x', 'strength enters to the power 5.7, so a small gain in strength is a large gain in life'); R.computed('reach', 'Radius inside which the coat outlasts 25 years', float(np.interp(-25, [-v for v in list(span.values())[::-1]], list(span.keys())[::-1])) if span[.5] > 25 else .5, 'r/R', 'erosion is a problem of the outer third')
    k = '70 m/s above 2 mm/h'; R.computed('rain_mode', 'Life gained by slowing the tip to 70 m/s in rain above 2 mm/h', mode[k]['gain'], 'x', f'costs {mode[k]["lost"]:.2f} % of the energy; rain statistics assumed (rain 8 % of the time, {MMY:.0f} mm a year), a site record would settle it. Only {mode["70 m/s above 5 mm/h"]["gain"]:.2f} x if limited to rain above 5 mm/h: in this model steady light rain does most of the damage. Tests that show big drops hurting more than the model says would raise the gain')
    R.claim('aep_published', 'Energy lost with category 4 edges at 10 m/s mean wind', 1.6, '%', 'published', S1 + ' slide 9', '1.9 at 8.5 m/s; category 3: 0.8 and 1.1; simulated for a small research turbine, not measured'); R.computed('aep', 'The same for this turbine, strip estimate', e['cat4_10.0'], '%', f'{e["cat4_8.5"]:.1f} at 8.5 m/s; category 3: {e["cat3_10.0"]:.1f} and {e["cat3_8.5"]:.1f}. Added drag 0.012 and lift loss 10 % on the outer 30 % assumed; {aep*e["cat4_10.0"]/100:.1f} GWh a year')
    R.data.update(life=life, span=span, modes=mode, aep=aep, loss=e, cp=[cp3, cp4], rain_mm=MMY); R.save()
