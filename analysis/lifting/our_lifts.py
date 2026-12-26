#!/usr/bin/env python3
"""The lifts at sea with the weights of OUR drawn machine, read from the parts list crew/PARTS.csv (run python crew/parts_list.py first), beside the published weights of lifting.py, which stay as they are.
python analysis/lifting/our_lifts.py    -> analysis/lifting/results_our_lifts.json. Three ways to bring the head up: whole; hub apart; generator apart as well. Which joints can be made at sea is the word of crew/order.py, not of this sum.
Joints at sea, after the owner of the order: the order plans the whole head only, and its tests are of clearance, in the harbour, on the lighter shapes; no ship's motion. Hub apart is the likelier way: hub to shaft is the last joint of the head and was tested; missing are guide pins for an axis tilted 6 degrees, a sum for the rotor held by its lock pins in this step, room for the stud tensioner, and people would stand inside a hub that hangs on a ship's crane. Generator apart is not shown: it needs a new order, and cover joint, hoses, cables and brake lines would become work at sea.
Every way needs the same height, about 140 m above the deck, so splitting saves weight and no height.
Assumed: 5 % rigging, clamp ring of 20 t on the tower, yoke of 60 t on a blade, deck 25 m above the water. A crane's capacity is taken at any reach, which flatters it: no crane chart was read. Computed, nothing was built."""
import csv, json, pathlib; R = pathlib.Path(__file__).resolve().parents[2]; RIG = 1.05; DECK = 25.; HUB, TOP = 150., 144.386
CRANES = {'common ship, 700 t to 125 m (page read)': (700., 125.), 'Charybdis, 2200 t to 130 m (boom length, taken from lifting.py)': (2200., 130.), 'Voltaire, 3200 t to 162.5 m (search result, page not read)': (3200., 162.5)}
GROUPS = dict(blades=('blade',), hub=('hub',), shaft_and_bearings=('bearing',), generator=('genrotor', 'stator'), yaw_and_bedplate=('yaw',), rest_of_nacelle=('deck', 'electrical', 'cooling', 'cover'), tower=('tower',))
def weights():
    w = {}
    for r in csv.DictReader(open(R/'crew/PARTS.csv', newline='')): w[r['subsystem']] = w.get(r['subsystem'], 0.)+float(r['mass_total_kg'])/1e3
    miss = [s for g in GROUPS.values() for s in g if s not in w]; assert not miss, f'not in the parts list: {miss}'; return {k: sum(w[s] for s in g) for k, g in GROUPS.items()}
def main():
    w = weights(); nac = w['yaw_and_bedplate']+w['rest_of_nacelle']; top, tow = HUB+5.5+10, TOP+12
    L = {'tower in one piece': (w['tower']+20, tow), 'whole: nacelle, generator, hub': (nac+w['shaft_and_bearings']+w['generator']+w['hub'], top),
         'hub apart: nacelle with shaft and generator': (nac+w['shaft_and_bearings']+w['generator'], top), 'hub apart: hub': (w['hub'], top),
         'generator apart: nacelle without shaft': (nac, top), 'generator apart: generator on its shaft': (w['shaft_and_bearings']+w['generator'], top), 'generator apart: hub': (w['hub'], top), 'one blade': (w['blades']/3+60/RIG, HUB+12)}
    o = {k: dict(piece_t=round(m, 1), on_the_hook_t=round(m*RIG, 1), hook_above_deck_m=round(h-DECK, 1), cranes={n: bool(c >= m*RIG and q >= h-DECK) for n, (c, q) in CRANES.items()}) for k, (m, h) in L.items()}
    (R/'analysis/lifting/results_our_lifts.json').write_text(json.dumps(dict(weights_t={k: round(v, 1) for k, v in w.items()}, lifts=o), indent=1)+'\n')
    for k, v in o.items(): print(f"{k:45s} {v['piece_t']:7.0f} t, on the hook {v['on_the_hook_t']:7.0f} t, {v['hook_above_deck_m']:.0f} m above deck; can: {[n.split(',')[0] for n, a in v['cranes'].items() if a]}")
if __name__ == '__main__': main()
