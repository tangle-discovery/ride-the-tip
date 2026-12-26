#!/usr/bin/env python3
"""What the crane has to lift, how high, and what wind the blade lift allows. Heights above still water; blade from the published chord."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np; from common import *
G = 9.81; HUB, TT, TB = 150., 144.386, 15.; DECK = 25.                   # deck height over water when jacked up: assumed
WIKI = 'https://en.wikipedia.org/wiki/Wind_turbine_installation_vessel'
if __name__ == '__main__':
    R = Results('lifting', 'lifting.py'); ref = reference(); a = np.array(ref['aero']['rows'], float); el = np.array(ref['elastic']['rows'], float); r, c = a[:, 0], a[:, 5]; mpl = np.interp(r / r[-1], el[:, 0], el[:, 3]); mb = np.trapezoid(mpl, r)
    rig = 1.05                                                           # slings, spreader, tool: 5 %, blade yoke separately, both assumed
    items = dict(tower_one_piece=(853.5, TT + 12), tower_heaviest_half=(None, TT + 12), generator=(368.8, HUB + 5.5 + 10), nacelle_with_generator=(673.0, HUB + 5.5 + 10), nacelle_with_hub=(673.0 + 69.0, HUB + 5.5 + 10), blade_level=(67.9, HUB + 12))
    tw = ontology()['components']['tower']; z = np.array(tw['outer_shape']['outer_diameter']['grid']) * (TT - TB) + TB; D = np.array(tw['outer_shape']['outer_diameter']['values']); t = np.array(tw['structure']['layers'][0]['thickness']['values']); m = np.pi * D * t * 7800 * 1.07; cum = np.r_[0, np.cumsum(.5 * (m[1:] + m[:-1]) * np.diff(z))]; print('tower mass from plate', cum[-1] / 1e3); half = np.interp(cum[-1] / 2, cum, z); items['tower_heaviest_half'] = (cum[-1] / 2e3, TT + 12)
    cranes = {'WTIV class on Wikipedia': (700, 125), 'Charybdis (boom 130 m)': (2200, 130), 'Voltaire': (3200, 162.5)}; rows = {}
    for k, (w, h) in items.items():
        w2 = w * rig + (60 if k == 'blade_level' else 0); hd = h - DECK; rows[k] = dict(mass_t=w, hook_load_t=w2, hook_height=h, above_deck=hd, ok={n: bool(q[1] >= hd and q[0] >= w2) for n, q in cranes.items()}); print(k, rows[k])
    # blade lift: level blade, wind square to it; section drag from a flat plate (wind on the chord) down to a wing (wind along the chord)
    A = np.trapezoid(c, r); rA = np.trapezoid(c * r, r) / A; rG = np.trapezoid(mpl * r, r) / mb; W = (mb + 60e3) * G; out = {}
    thick = np.interp(r / r[-1], [0, .05, .15, .25, .35, .5, .7, 1], [1, .95, .6, .42, .33, .27, .22, .21]); At = np.trapezoid(c * thick, r); print('blade %.1f t, side area %.0f m2 (edge-on %.0f), centre of area %.1f m, of mass %.1f m' % (mb / 1e3, A, At, rA, rG))
    for V in (8, 10, 12, 15):
        q = .5 * 1.225 * (1.3 * V)**2                                    # 3 s gust at the blade, factor 1.3 on the 10-minute mean (assumed)
        out[V] = dict(flat_kN=q * A * 1.3 / 1e3, edge_kN=q * At * .7 / 1e3, angle_flat=np.degrees(np.arctan(q * A * 1.3 / W)), angle_edge=np.degrees(np.arctan(q * At * .7 / W)), yaw_flat_kNm=q * A * 1.3 * (rA - rG) / 1e3)
        o = out[V]; o['tag_kN'] = abs(o['yaw_flat_kNm']) / 20 + o['flat_kN'] / 2; print(V, {k: round(float(v), 1) for k, v in o.items()})
    lim = lambda ar, cd, ang: np.sqrt(np.tan(np.radians(ang)) * W / (.5 * 1.225 * ar * cd)) / 1.3; vf, ve = lim(A, 1.3, 3.), lim(At, .7, 3.); hoist = 40.; T = 2 * np.pi * np.sqrt(hoist / G)
    print('mean wind for 3 deg pull: flat %.1f, edge-on %.1f m/s; pendulum %.1f s on %.0f m of rope' % (vf, ve, T, hoist))
    # hours a year below the limit at hub height
    P = lambda v: 100 * (1 - np.exp(-np.pi / 4 * (v / 10)**2)); f = json.loads((AN / 'support/results_frequencies.json').read_text())
    R.claim('crane_a', 'Hook capacity and height of a common jack-up class', '700 t at 125 m', '-', 'published', WIKI, 'opened; above deck'); R.claim('crane_b', 'Largest jack-up crane found', '3200 t at 162.5 m', '-', 'published', 'https://www.jandenul.com', 'opened: false; from a search result, the maker\'s page is blocked')
    n = rows['nacelle_with_hub']; g = rows['nacelle_with_generator']; tt = rows['tower_one_piece']
    R.computed('nacelle_lift', 'Heaviest high lift: nacelle with generator and hub', n['hook_load_t'], 't', f'published masses 673 + 69 t and 5 % rigging (assumed), hook {n["hook_height"]:.0f} m over water, {n["above_deck"]:.0f} m above a deck at {DECK:.0f} m (assumed). The 700 t, 125 m class cannot do it: too heavy and {n["above_deck"]-125:.0f} m too low')
    R.computed('generator_lift', 'Generator alone', rows['generator']['hook_load_t'], 't', f'light enough for the 700 t class, still {rows["generator"]["above_deck"]-125:.0f} m too high'); R.computed('tower_lift', 'Tower in one piece', tt['hook_load_t'], 't', f'hook {tt["above_deck"]:.0f} m above deck')
    R.computed('blade_lift', 'Blade with its yoke', rows['blade_level']['hook_load_t'], 't', 'yoke 60 t assumed; a maker\'s data sheet would settle it'); R.computed('wind_flat', 'Mean wind at which the blade hangs 3 degrees out, wind on its flat side', vf, 'm/s', f'{P(vf):.0f} % of the hours of a 10 m/s site; 3 degrees and gust factor 1.3 assumed'); R.computed('wind_edge', 'The same with the wind along the chord', ve, 'm/s', f'{P(ve):.0f} % of the hours; so the blade is held with its leading edge into the wind. Only drag is counted: a few degrees off and the blade makes lift, so this is an upper bound, not a permit')
    R.computed('pendulum', 'Swing period of the blade on 40 m of rope', T, 's', 'close to twice the tower period of 6 s and inside long swell'); R.data.update(items=rows, blade=out, area=[A, At, rA, rG], blade_mass=mb, tower_split=half, limits=[vf, ve]); R.save()
