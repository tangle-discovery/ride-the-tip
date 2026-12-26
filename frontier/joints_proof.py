#!/usr/bin/env python3
"""An insert has held its design pull once. What does that prove?   usage: python frontier/joints_proof.py
Row: edge-insert-that-passed. Prediction: old-joints.md. Pulls from the source (SAND2019-9175R, p. 2 and Table 1): four blades of 30 inserts, 32 mm across, design pull 54 kN, then 81 kN; one blade was pulled to 145.
In the bad blade 10 of 30 gave way below design. Four that had held 54 were pulled again and gave way at 75, 8, 25 and 80 kN.
Three simple stories are tried against those numbers; then the question is asked of our own insert with our own loads."""
import sys, json; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent / 'analysis/root_joint'), str(H.parent / 'analysis')]
import numpy as np; from math import comb; from scipy.optimize import minimize, brentq; from scipy.stats import beta
from joint_fe import V2, PCD; from common.loads import Loads, rainflow
P1, AGAIN, D_INS = 54., (75., 8., 25., 80.), 32.; out = {}
# 0 is it the insert or the blade?
out['blade_or_insert'] = dict(chance_all_ten_in_one_blade_if_every_insert_had_the_same_odds=comb(30, 10) * 4 / comb(120, 10), good_blades_held_81_or_more=90, their_failures_upper_95pct=float(beta.ppf(.95, 1, 90)),
    bad_blade_passed_then_let_go_below_150pct=[4, 20], that_share_95pct=[float(beta.ppf(.025, 4, 17)), float(beta.ppf(.975, 5, 16))])   # at least 4 of the 20 to 22 that held once; the source lists only those it examined
# 1 plain scatter: every insert has one strength, a pull leaves it alone. Weibull, fitted to the first pulls of the bad blade (two known, the rest only "below 54" or "held 54")
def fit(low, held):
    F = lambda x, k, s: 1 - np.exp(-(x / s)**k); f = lambda x, k, s: k / s * (x / s)**(k - 1) * np.exp(-(x / s)**k)
    q = minimize(lambda p: -(sum(np.log(f(x, *np.exp(p))) for x in (20., 30.)) + (low - 2) * np.log(F(P1, *np.exp(p))) - held * (P1 / np.exp(p[1]))**np.exp(p[0]) - 0), [np.log(2), np.log(90)], method='Nelder-Mead'); return [float(v) for v in np.exp(q.x)]
A, B = fit(10, 20), fit(8, 22); out['scatter'] = dict(shape_and_scale_kN={'ten first failures': A, 'eight, if #10 and #14 are counted in the ten': B}, chance_second_pull_below_first_if_the_pull_does_no_harm=0., seen='2 of 4')
# 2 ordinary wear in one pull: a crack that creeps under load, speed ~ load^n. An insert that just survives the pull is weakened, but only those within a hair of the limit
def creep(n, k, s, to):
    """share of the survivors whose strength is now below `to`. Strength^(n-2) falls by what the pull costs, and the pull costs P^(n-2) x h with h = hold time over the time a just-breaking load needs (1: half used up)"""
    h = 1.; R0 = lambda left: (left**(n - 2) + P1**(n - 2) * h)**(1 / (n - 2)); G = lambda x: np.exp(-(x / s)**k); a = max(P1, R0(0.)); return float((G(a) - G(max(a, R0(to)))) / G(a))
out['creeping_crack'] = {f'n={n}': {f'left below {t:g} kN': creep(n, *A, t) for t in (8., 25., 54.)} for n in (6, 10, 20)}; q8 = {n: creep(n, *A, 25.) for n in (6, 10, 20)}; out['creeping_crack']['chance_two_of_twenty_below_25'] = {f'n={n}': float(1 - (1 - p)**20 - 20 * p * (1 - p)**19) for n, p in q8.items()}
# 3 a crack that runs and stops: how much good glue is left, by strength alone (whole band yields) and by reach (stiff glue, load = full x tanh(length/reach))
TAU = 20.; band = lambda P, d: P * 1e3 / (np.pi * d * TAU); ins = json.loads((H / 'joints_insert.json').read_text()) if (H / 'joints_insert.json').exists() else {}
out['crack_that_stops'] = dict(glue_MPa_assumed=TAU, good_glue_needed_mm={f'{P:g} kN': band(P, D_INS) for P in (8, 25, 54, 81)}, in_reaches_at_least={f'{P:g} kN': float(np.arctanh(P / P1)) for P in (8, 25)}, note='in an even, long glue line the load that drives a crack does not depend on how far it has run, so once it starts it does not stop: half-broken inserts need an uneven bond')
# 4 our own insert: strength needed to last 25 years against the strength a design pull proves
Lo = Loads(); N, R_ = V2['n'], PCD / 2e3; F1 = 2 * Lo.extreme(lambda d: np.hypot(d['flap1_Nm'], d['edge1_Nm']))[0] / (N * R_) / 1e3; design = 1.35 * F1; cyc = []
for i in range(12):
    a = np.pi * i / 12; cyc.append([(r['reps'], *rainflow(2 * (r['d']['flap1_Nm'] * np.cos(a) + r['d']['edge1_Nm'] * np.sin(a)) / (N * R_) / 1e3)) for r in Lo.fatigue])
def damage(R, m, years=25.): return years / 25 * max(sum(k * np.sum(n * (rg / 2 / np.maximum(R - np.abs(mn), 1e-3))**m) for k, rg, mn, n in c) for c in cyc)     # straight Goodman line to the static strength R
need = {m: brentq(lambda R: np.log(damage(R, m)), 200, 20000) for m in (8, 10, 14)}; one = {m: brentq(lambda R: np.log(damage(R, m, 1.)), 150, 20000) for m in (8, 10, 14)}
o = out['our_insert'] = dict(largest_outside_pull_kN=F1, design_pull_kN=design, assumed='all of the outside pull goes through the glue (the pressed face takes part of it, so this is the hard side); glue wears by a power m of the swing, 10 as for the published resins, 8 and 14 tried', strength_needed_for_25_years_kN={str(m): v for m, v in need.items()}, over_design_pull={str(m): v / design for m, v in need.items()}, one_year_over_design_pull={str(m): v / design for m, v in one.items()}, scatter={})
for nm, (k, s) in (('as in the bad blade, ten first failures', A), ('as in the bad blade, eight', B)):
    G = lambda x: np.exp(-(x * P1 / s)**k); o['scatter'][nm] = dict(weaker_than_design=1 - G(1.), **{f'm={m}': dict(lets_go_in_25_years_unpulled=1 - G(v / design), after_a_design_pull=1 - G(max(1, v / design)) / G(1.), after_a_150pct_pull=1 - G(max(1.5, v / design)) / G(1.5)) for m, v in need.items()})
o['good_blade'] = dict(held_over_design_pull=145 / 54, note='all 30 inserts of one good blade held this, after the blade had been through its fatigue and breaking tests')
out['loads'] = Lo.src; (H / 'joints_proof.json').write_text(json.dumps(out, indent=1, default=float) + '\n'); print(json.dumps(out, indent=1, default=float))
