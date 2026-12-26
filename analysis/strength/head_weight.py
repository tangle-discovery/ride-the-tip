#!/usr/bin/env python3
"""One table of the head's weight: what was weighed on 24 December and everything open since, each marked drawn, calculated or guessed.
   python analysis/strength/head_weight.py    -> results_head_weight.json. Tonnes: (least, middle, most, how known, where from)"""
import json; from pathlib import Path
FLOOR = 3 * 3.1416 * (2.6**2 - .7**2) * 7.85e-3                          # t per mm of thickness, three floors
T = {
 'weighed from the solids, 24 December 22:55 (hub 231 t and first round of the bedplate, 184 t, in it)': (1672, 1682, 1697, 'drawn', 'CHANGES.md, table 2'),
 'stator: tube and foot of 110 in one forging': (5, 6, 7, 'calculated', 'frame_solid.py, notes of 24 December 23:12'),
 'stator: flat ring of 500 at the open end and bridges over the rim joints': (4, 4.5, 5, 'calculated', 'generator owner, final sheet'),
 'cooling of the end turns and copper bars': (2.3, 2.45, 2.6, 'calculated', 'generator owner, final sheet; not drawn yet'),
 'generator: ceiling for the warm air, thicker packs of fins, brackets': (.4, .6, .8, 'calculated', 'generator owner, final sheet 25 December: 0.3 t in aluminium or 0.6 in steel, fins 0.13; whether part of it is in the line above is not known'),
 'more copper': (0, .5, 1, 'guessed', 'generator owner: up to 1 t'),
 'bedplate as drawn with its radii, 184.8 t': (.8, .8, .9, 'drawn', 'head owner, 26.03 m3 at 7,100 kg/m3'),
 'hub: ring square to the hollow, corners rounded, 229.6 t': (-1.5, -1.4, -1.0, 'drawn', 'crew/hub.py CREW_HUBR=1, 31.89 m3 at 7,200 kg/m3 against 231 t; the first figure of 231.1 came from a faulty face in the solid'),
 'hub: six larger lifting lugs': (.7, .8, .9, 'drawn', 'about 150 kg each against 27'),
 'hub: carriers, seats and lugs for the pitch drives, floor of 15, instead of the old plate': (-9.7, -8.9, -5., 'calculated', 'head owner: 6.9 against 7.7 t a boss with a floor of 30; 15 thick saves 7.0, two ribs more about 0.3; not weighed again; most: if the carrier must be stronger, guessed'),
 'supports of the coolers on the roof': (0, 1, 2, 'guessed', 'to be made stronger, no sum yet'),
}
s = [round(sum(v[i] for v in T.values()), 1) for i in range(3)]; by = {k: round(sum(v[1] for v in list(T.values())[1:] if v[3] == k), 1) for k in ('drawn', 'calculated', 'guessed')}
choices = [dict(what='floor of the hub 15 instead of 30 thick', tonnes=round(-15 * FLOOR, 1), price='decided 25 December, in the table; two ribs under the jib'),
 dict(what='hub casting thinner away from its edges', tonnes=None, price='one more hub run at least; the hub has no valid life now'),
 dict(what='show walls and yaw joint at the weight it then has', tonnes=0, price='no iron; at 1,700 t the walls use 0.94 and the balls of the yaw joint 0.95, so there is little room; the first beat moves nearer to one turn')]
o = dict(limit=1700, least=s[0], middle=s[1], most=s[2], open_by_kind=by, items={k: dict(least=v[0], middle=v[1], most=v[2], known=v[3], source=v[4]) for k, v in T.items()}, choices=choices)
Path(__file__).with_name('results_head_weight.json').write_text(json.dumps(o, indent=1)); [print(f'{v[1]:8.1f}  {v[0]:7} to {v[2]:<6} {v[3]:11s}{k}') for k, v in T.items()]; print('sum', s, 'limit 1700; open items by kind', by); print(choices[0]['tonnes'], 't for a floor of 15')
