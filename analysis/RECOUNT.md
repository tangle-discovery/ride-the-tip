# The strength sums again, at the published sizes

Counted on 25 December 2026. The list in [`README.md`](README.md) and `load_path.json` was counted at 12:53 UTC on 24 December. After that many parts were redrawn, and the list was published without being counted again. That was our mistake: it said 47 kinds fail.

**At the published sizes 16 kinds fail, 96 hold, 12 were sized by eye, 2 have no sum for their present shape, and 3 are no longer in the machine.** 1.00 is the limit. Nothing here has been built, and no engineer has signed these sums. The limits listed in [`README.md`](README.md) under "Read this before you trust a number" hold for this list too.

## What still fails

- **The parts that set each other's size:** the hub (6.4 times its limit), the rear main bearing (3.0), the main shaft (2.7), the front main bearing (2.5) and the nose that carries both bearings (1.9). Replacements were being worked out when the work ended, and they did not hold yet. The published machine has the old ones.
- **The main shaft depends on one choice.** On the fatigue curve for plate it lasts 0.6 years, on the one for forgings about 1,100. We list the worse one.
- **Six kinds are over by 4 % or less:** the hub studs and five flange joints.
- **The bedplate is not known.** Its earlier casting came out at 22 times what it can bear. The present one weighs 57.7 t instead of 56.1 t and has not been computed. We would not expect it to hold.

## How far to trust the recount

- Five old sizes were put back to see if the old results came out again. They did, within 1.7 %. So a kind that is within 2 % of the limit could tip either way: the anodes (0.999) and the winch (0.98) are that close.
- Five sums read the wrong size or an old one. They are marked *by hand* with the reason.
- The tower wall holds in our own model (0.98). OpenFAST gave 1.04 for buckling in the worst gust where our model gave 0.75. That disagreement is still open.
- `strength/run_all.py` finds 9 more kinds that were not in the first list; 8 hold and one has no parts to check. They are not counted above.
- `run_all.py` could not finish in the first published version, because `strength/fixes.py` gave one name twice. That is repaired. It still stops at parts whose finite element runs are older than their drawing, and says which.

## Every kind

| kind | on 24 December | now | | what decides it |
|---|---|---|---|---|
| Hub casting | 6.84 fails | 6.39 | **fails** | 662 MPa in dlc13_U12; fatigue life 9.95e-07 years |
| Rear main bearing, takes the thrust | 2.97 fails | 2.96 | **fails** | life 0.67 years of 25, rating 35 MN, needed 102 |
| Main shaft under the front bearing | 2.01 fails | 2.71 | **fails** | largest swing 236 MPa; life 0.61 years on the plate curve, 1.13e+03 on the forging curve |
| Front main bearing | 2.74 fails | 2.50 | **fails** | life 1.2 years of 25, rating 39 MN, needed 98 |
| Nose that carries both bearings | 2.03 fails | 1.93 | **fails** | 321 MPa at s = 6.72 m |
| Bends of the power cables | 2.75 fails | 1.55 | **fails** | generator_cable 540 mm drawn, 540 wanted; lv_cable 420 mm drawn, 420 wanted; export_cable 480 mm drawn, 744 wanted; sea_cable 4000 mm drawn, 2400 wanted |
| Control and distribution cabinets, battery racks | 1.45 fails | 1.45 | **fails** | 432 kg pushed with 1.1 kN; needs 4 M16 8.8 |
| Door opening and its frame | 2.06 fails | 1.40 | **fails** | *by hand:* our stored finite element result for a 60 mm wall with this same frame, on the coarse mesh |
| Studs of the nose on the bedplate | 1.36 fails | 1.26 | **fails** | 84 M56 on r 1.43 m: 1847 kN each, preload 1421; life 106 years |
| Anchor points and fall-arrest rails for people | 2.89 fails | 1.11 | **fails** | pull with 1.5 for prying |
| Ring flange at 67 m and its studs | 1.09 fails | 1.04 | **fails** | 168 M64: stud 2006 of 1930 kN in the gust with the grid lost (U24_loss_5.25s); life 1.05e+03 years |
| Ring flange at 15 m and its studs | 1.09 fails | 1.03 | **fails** | 200 M72: stud 2570 of 2491 kN in the gust with the grid lost (U24_loss_5.25s); life 971 years |
| Ring flange at 106 m and its studs | 1.21 fails | 1.03 | **fails** | 144 M64: stud 1992 of 1930 kN in the gust with the grid lost (U24_loss_5.25s); life 1.75e+03 years |
| Studs between transition piece and pile | 1.10 fails | 1.03 | **fails** | 208 M72: stud 2570 of 2491 kN in the gust with the grid lost (U24_loss_5.25s); life 809 years |
| Ring flange at 41 m and its studs | 1.04 fails | 1.03 | **fails** | 180 M72: stud 2558 of 2491 kN in the gust with the grid lost (U24_loss_5.25s); life 1.85e+03 years |
| Studs of the hub on the shaft flange | 1.14 fails | 1.02 | **fails** | 72 M64 on r 1.64 m: 1498 kN each, preload 1876; life 22.7 years |
| Bedplate casting with its doors and windows | 21.70 fails |  | not computed | the casting is drawn differently now (57.7 t against 56.1 t) and its finite element run has not been repeated |
| Top flange of the tower with the wall below it |  not computed |  | not computed | no finite element run for the present shape |
| Anodes against rust, cage and inside | 6.49 fails | 1.00 | holds | 7.1 t drawn, 7.1 t needed: 70 bars of 101 kg |
| Service winch 2 t: rope, sheave arm, bolts, hook | 1.38 fails | 0.98 | holds | rope 13 mm, single fall over the sheave |
| Tower wall | 1.45 fails | 0.98 | holds | 213 of 218 MPa at 82 m in the gust with the grid lost (U24_loss_5.25s); 0.68 at 82 m in extreme turbulence |
| Yaw brakes: calipers, pistons, linings, disc | 2.17 fails | 0.97 | holds | 85 MN m against 67 of 32 brakes, 0.5 bearing, 19 of the drives |
| Helicopter hoist platform: trusses, columns, beams, gratings | 2.12 fails | 0.97 | holds | 444 kN on 47 m2 reaching 5.5 m past the columns |
| Service lift: ropes, head beam, car frame | 0.96 holds | 0.96 | holds | 730 kg on a rope of 10 mm |
| Floors inside the tower: beams, shoes, bolts, plates | 1.60 fails | 0.90 | holds | beam of 7.3 m at 89 m carries a strip of 1.15 m |
| Ring welds of the tower | 1.13 fails | 0.90 | holds | *by hand:* welds ground flush, as the parts list says; as laid it would be 1.14 |
| Ring weld of the pile at the sea bed | 1.54 fails | 0.90 | holds | life 43 years with factor 3, weld ground flush as drawn; ground flush 43; plate for 25 years 97 mm as welded, 65 mm ground flush |
| Steel frame behind the rear wall of the cover | 3.72 fails | 0.88 | holds | posts of 179 cm3 over 8.7 m between their feet, each with 1.80 m of wall: 56 kN m |
| Glued on the blade: serrations, fins, edge shells | 1.11 fails | 0.88 | holds | *by hand:* the code assumed 60 mm of overlap; the drawn tape is 70 mm wide |
| Studs of the pitch bearing into the hub | 0.91 holds | 0.87 | holds | 120 M42 on r 2.87 m: 705 kN each, preload 784; life 139 years |
| Portal of the roof coolers: legs, beam, posts, bolts | 5.33 fails | 0.87 | holds | 129 kN of wind, 196 kN m in each of 2 legs, 72 in each of 5 posts |
| Yaw gear: teeth of ring and pinions | 3.34 fails | 0.87 | holds | 504 of 581 kN on each of 10 pinions, module 28 |
| Bolts of the stator on the nose flange | 1.55 fails | 0.85 | holds | 27.1 of 31.7 MN m on 72 M56 |
| Cabinets, boxes and covers turning with the hub | 0.85 holds | 0.85 | holds | cabinet 278 kg on 4 rubber mounts |
| Glue of the root inserts | 0.87 holds | 0.83 | holds | 16.7 MPa |
| Columns of the upper deck and their feet | 0.88 holds | 0.83 | holds | 59 kN down and 5.4 kN sideways on each of 10 |
| Pitch gear: teeth of ring and pinion, pinion shaft | 1.56 fails | 0.83 | holds | 409 kN on a tooth of module 25, 2 drives |
| Bolts of the joint between the rim segments | 0.88 holds | 0.83 | holds | 78 kN on each of 14 M30 of a joint |
| Blade shell and spar caps | 0.83 holds | 0.81 | holds | 0.250 % at 31 m from the root in dlc13_U12 |
| Yaw bearing: balls and raceways | 1.02 fails | 0.80 | holds | 560 of 703 kN; 320 balls of 100 mm press, 320 hold against lifting |
| Transformer: skid, rubber mounts | 0.78 holds | 0.78 | holds | 26735 kg pushed with 68.4 kN; needs 4 M16 8.8 |
| Lifting points of hub, bedplate, generator | 0.77 holds | 0.78 | holds | hub 1124, bedplate 477, rotor 215, stator 553 kN on one point |
| Bolts of the bedplate foot into the yaw ring | 0.81 holds | 0.77 | holds | 144 M48 on r 2.88 m: 745 kN each, preload 1029; life 8.4e+03 years |
| Carrier ring of the yaw brakes and its bolts | 0.60 holds | 0.77 | holds | 96 M36 on r 2.78 m carry 252 kN each |
| Pitch bearing: balls and raceways | 0.78 holds | 0.75 | holds | 530 kN on one of 260 balls |
| Stairs, walkways and small platforms | 2.15 fails | 0.75 | holds | *by hand:* the gallery is no longer in the machine and was taken out of the sum |
| Rotor brake: feet, cheeks and bridge bolts of the calipers | 0.74 holds | 0.74 | holds | 241 kN clamping, 261 kN along the disc on each caliper |
| Wall of the transition piece | 0.88 holds | 0.73 | holds | 170 of 232 MPa at 12 m in the gust with the grid lost (U24_loss_5.25s); 0.59 at 6 m in extreme turbulence |
| Main girders of the nacelle floor, with splices and cross beams | 2.14 fails | 0.72 | holds | 109 MPa at the bracket; 142 t on the frame |
| Auxiliary transformer on its mounts | 0.72 holds | 0.72 | holds | 728 kg pushed with 1.9 kN; needs 4 M16 8.8 |
| Blade root studs, 200 a blade, with nuts and sleeves | 0.76 holds | 0.71 | holds | life 139 years |
| Brackets that carry the girders on the foot of the bedplate | 1.51 fails | 0.71 | holds | 1612 kN down and 91 kN sideways 0.48 m outside the lug, on the worst of 4; 10 M42 10.9 |
| Pile wall down to the sea bed |  not computed | 0.71 | holds | 169 of 238 MPa at -4 m in the gust with the grid lost (U24_loss_5.25s); 0.61 at -4 m in extreme turbulence |
| Bolts of the yaw ring into the tower top | 0.69 holds | 0.71 | holds | 144 M48 on r 3.15 m: 675 kN each, preload 1029; life 1.57e+04 years |
| Guard rails, posts and gates | 0.69 holds | 0.69 | holds | five kinds of post measured, the others are the same tubes |
| Ladders: stiles, rungs, brackets, struts | 0.55 holds | 0.69 | holds | five kinds measured |
| Bushes in the blade for the lifting yoke | 2.49 fails | 0.67 | holds | 603 kN on a bush of 94 x 72 mm: 89 MPa |
| Davit crane 1 t: column, slewing ring bolts, boom, ram pin, rope | 0.66 holds | 0.66 | holds | 28 kN at 3 m; 16 slewing bolts M20 on r 0.33 m |
| Chain hoist 500 kg and its trolley | 0.65 holds | 0.65 | holds | span 6.64 m, 15.4 of 23.9 kN m |
| Boat landing: fender tubes, stubs, flanges and their bolts | 0.61 holds | 0.61 | holds | 473 kN between stubs 4.0 m apart |
| Studs of the generator disc on the main shaft | 0.59 holds | 0.59 | holds | 26.7 of 45 MN m on 96 M48 |
| Runway of the 5 t crane, hangers, splice, end stops | 0.63 holds | 0.58 | holds | 5670 kg on spans of 6.2 m and 1.4 m overhang |
| Pile held by the ground, sideways and down |  not computed | 0.56 | holds | 0.10 of 0.5 degrees; 48 MN on 85 MN of outside friction |
| Hoist of the crane: rope, hook block, pins, trolley | 0.54 holds | 0.54 | holds | rope 19 mm in 4 falls |
| Lantern, camera and radome posts, bollard | 0.54 holds | 0.54 | holds | gust of 70 m/s |
| Portals of the crane: beams, posts, ties, braces, feet and corbels | 0.24 holds | 0.53 | holds | 98 kN on one portal, 4.9 kN sideways at a post |
| Stator segments on the drum: key bars, key bolts, tie rods, pressure plates | 0.53 holds | 0.53 | holds | 17 kN shear and 41 kN pull on each of 624 M16 |
| Lifting lugs of the cover halves | 0.96 holds | 0.53 | holds | 19.0 t, 181 kN on a lug of 24 mm |
| Masts for wind sensors, lights and lightning | 0.39 holds | 0.51 | holds | tube 114 mm, 8.1 kN m, stays not counted |
| Rim of the generator rotor with rings, fins and end flange | 0.50 holds | 0.50 | holds | the magnets take 37% of the stiffness |
| Trunnions on which the transition piece is lifted |  not computed | 0.49 | holds | 187 t, 1031 kN on a trunnion |
| Rotor lock pins, their housings and bushings | 1.69 fails | 0.45 | holds | 1.68 MN on one of 4 pins of 160 mm; one pin alone 1.43, one pin with people in the hub of the complete rotor 0.23 |
| Pitch drives: pinion shaft, flange bolts | 0.28 holds | 0.42 | holds | 387 kN on a tooth, 58 kN m on a shaft |
| Ring plate and gussets under the brackets of the main girders | 4.90 fails | 0.42 | holds | 504 kN on a pinion 0.20 m below the plate: 136 MPa, gussets not counted |
| Lock pin of a blade for work in the hub | 0.41 holds | 0.41 | holds | 135 kN on a 62 mm pin |
| Hatch leaves people may stand on | 0.40 holds | 0.40 | holds | plate 6 mm |
| Panels, ribs and joints of the nacelle cover | 0.22 holds | 0.40 | holds | ribs 1.60 m apart, skins 7.0 mm on 30 mm foam |
| Decks inside the transition piece: beams, hangers, plates | 0.82 holds | 0.39 | holds | *by hand:* the sum measured the gap between two light beams and missed the four heavy ones between them |
| Yaw drives: output shaft, flange bolts, drive ring | 0.46 holds | 0.38 | holds | 504 kN at the pinion |
| Mounts of the nacelle cover | 0.37 holds | 0.37 | holds | 685 kN of wind on 34 mounts, 32 kN on the worst |
| Pipes and vessels under pressure: glycol, fire gas, brake oil | 0.36 holds | 0.36 | holds | walls 7.4, 4.7 and 10.1 mm, twice the volume over the skin |
| Spinner: posts, cross beams, stringers, skin | 0.36 holds | 0.36 | holds | 36.6 kN on each of 9 posts |
| Rack, crates, drums, pump units in the nacelle | 1.24 fails | 0.36 | holds | 0.26 g sideways; the rack has bolts in the floor |
| Outriggers and cantilevers that carry floor edge, cover and deck columns | 0.20 holds | 0.33 | holds | 218 kN on each of 7 |
| Hanger of the three 66 kV cables under the bedplate and their clamps | 0.36 holds | 0.33 | holds | 2014 kg, 27 kN on 6 M16 |
| Pipes, fire main and cable ladders over people: hangers, rods, clamps | 0.39 holds | 0.30 | holds | pipes 0.6 t on 18 rods, trays 0.7 t on 14 hangers |
| Rotor brake: calipers, their feet and bolts, disc | 0.29 holds | 0.29 | holds | 10 calipers of 228 kN hold 11.4 MN m, 58% of rated torque |
| End cover, its bolts, sleeves and spacers that clamp the outer rings | 0.26 holds | 0.26 | holds | 72 M24 hold 17.8 MN against 4.2 MN |
| Fire bottles in their rack: straps and foot bolts | 0.25 holds | 0.25 | holds | 11 bottles, 383 N sideways each |
| Yaw drives: flange bolts and the joints of the housing | 1.66 fails | 0.25 | holds | 504 kN on the pinion, 103 kN m |
| Bolts from rim to front disc | 0.24 holds | 0.24 | holds | 26.7 of 110 MN m on 120 M24 and 144 M30 |
| Doors and hatches in the wind: tower door, gallery door, roof and belly hatch | 2.36 fails | 0.24 | holds | 11.0 kN on the tower door, 18.3 kN lifting one roof lid |
| Anode cage: ring tubes, stand-offs, pads on the pile | 0.22 holds | 0.23 | holds | 9.6 t, 157 kN of wave on 48 stand-offs |
| Upper deck: beams, joists, gratings, seats | 0.22 holds | 0.22 | holds | span 2.20 m between columns |
| Front disc and box of the generator rotor | 0.24 holds | 0.21 | holds | 18 MPa; weight swings +-4 MPa every turn |
| Cable clamps in a short circuit and under the weight of the cables | 0.16 holds | 0.16 | holds | 6.1 kN per metre between 66 kV cables; clamps 1.50 m apart in the tower, 2.6 m in the nacelle |
| Nacelle floor: joists, edge beam, rim, plates | 0.17 holds | 0.16 | holds | joist of 2.17 m, 3.3 kN m |
| Panels of the spinner and their screws | 0.10 holds | 0.14 | holds | 196 kN on a panel with 53 screws |
| Outside platform: beams, braces, rim, gratings | 0.14 holds | 0.14 | holds | 48 kN on a beam of 24 |
| Magnet poles: base plates, keeper bars, pole bolts | 0.30 holds | 0.13 | holds | 14 kN pull and 3 kN shear on each of 1800 M16 |
| Hang-offs of the sea cables | 0.13 holds | 0.11 | holds | 26 kN on 36 wires |
| Stator disc, drum, ribs and hub tube | 0.10 holds | 0.10 | holds | 33 MPa in the 80 mm disc |
| Wedges and packing that hold the windings in the slots | 0.09 holds | 0.09 | holds | 7226 N per metre of slot at three times 8967 ampere turns |
| Plate and hatch that close the blade root, a man standing on them | 0.09 holds | 0.09 | holds | 5.1 kN on a lid held by 4 latches |
| Lock ring, spacers and backing ring that hold the inner rings on the nose | 0.08 holds | 0.08 | holds | 1.7 MN backwards on a 20 mm deep groove (depth assumed) |
| Plate across the boss with ribs, lugs and bolts: carries the pitch drives | 0.07 holds | 0.07 | holds | 44 M30: 16 kN each |
| Hydraulic unit of the brakes on its tray | 1.45 fails | 0.04 | holds | 966 kg, 2 kN sideways on 1 M16 |
| Air coolers hanging in the stator drum | 0.02 holds | 0.02 | holds | 181 kg on 4 straps of 300 mm2 |
| Tubes for the sea cables inside the pile, with ties and flange | 0.05 holds | 0.02 | holds | 43 kN on one tube |
| Air dryer on its plinth | 1.45 fails | 0.01 | holds | 1112 kg, 3 kN sideways on 4 M16 |
| Converter cabinets on their bases | 1.45 fails | 0.007 | holds | 631 kg, 2 kN sideways on 4 M16 |
| Cooling pump skids on their mounts | 0.007 holds | 0.007 | holds | 4093 kg, 10 kN sideways on 48 M12 |
| Switchgear 66 kV on its base frames | 1.45 fails | 0.006 | holds | 604 kg, 2 kN sideways on 4 M16 |
| Rack of the fire bottles | 1.45 fails | 0.003 | holds | 975 kg, 2 kN sideways on 12 M16 |
| Yaw lock pins |  by eye |  | by eye |  |
| Lightning path: receptors, cables, brushes |  by eye |  | by eye |  |
| Hatches, doors, collars, filters, guards, drip trays |  by eye |  | by eye |  |
| Slip ring, cage pieces, clamp band and brushes |  by eye |  | by eye |  |
| Guards and rails round the switchgear, hoops over the yaw drives, rest of the davit, tie-downs |  by eye |  | by eye |  |
| Accumulators, breaker tubes |  by eye |  | by eye |  |
| Gears and bearings inside the yaw drives |  by eye |  | by eye |  |
| Pads, pistons and lines of the yaw brakes |  by eye |  | by eye |  |
| Bus bars and windings in a short circuit |  by eye |  | by eye |  |
| Small brackets, ladders and trays of cables |  by eye |  | by eye |  |
| Cabinets standing on the floors of tower and transition piece |  by eye |  | by eye |  |
| Boards, horn and loudspeakers outside |  by eye |  | by eye |  |
| Cable tubes outside with clamps, brackets and bolts | 0.15 holds |  | gone | no longer in the machine |
| Swinging damper: rods, bracket and bolts | 1.17 fails |  | gone | no longer in the machine |
| Bell mouth, feet and seals of the cable tubes |  by eye |  | gone | no longer in the machine |
