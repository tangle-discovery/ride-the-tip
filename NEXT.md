# For the next version

Nothing here has been built. This version was frozen on 25 December (shapes: commit 816d626 of our own history). What follows did not make it into the machine or is not solved. Faults of the machine as it is drawn stand on the page under "What we know is not right".
Drawings and tables that belong to a line lie in `next/`. "By our sum" means calculated, not tested. Class numbers of welds are mostly from memory.

## Running
- Running: the blades shake by themselves above 21 to 23 m/s (OpenFAST, twisting blades). First cure to try: 7.0 rpm from 21 m/s on, same torque, costs 0.1 to 0.3 % of a year's energy. 11 runs were prepared, none finished.
- Running: tower walls for a 1,700 t head hold at 0.94 at most with stiff blades (0.96 with the fast stop forced); not released, because the four stops with twisting blades were lost. 
- Running: moment about the blade's own axis in extreme turbulence, stops and storm, 49 runs ready,  known so far 0.85 MNm without the shaking, 4.6 with it, one wind each.
- Running: load series of our own heavier machine, then all lives again (today's belong to the published machine): `RECORD=1 FARM=1 run/run.sh two`, after a short rehearsal; weigh the frozen solids first, then make the sums over parts in run/published.mjs again.

## Flow
- Flow: third mesh of our blade at 10 m/s, for an estimate of the error (16 processors, a few hours); it starts from the second mesh's solution Other winds after that.

## Strength
- Strength, bedplate: NOT SOLVED, no life may be given. The ring round the bore of the upper cross wall stands 26 degrees off the wall and has no rounding at its foot on either side: 295 to 374 N/mm2 at the bore edge where 200 are allowed, on every mesh. Make it square to the wall (about 850 outside, 320 long, not calculated in the drawn casting) with roundings on both sides. Corner behind the joint: 183 N/mm2 on the finer of two meshes, third missing.
- Strength, sharp inner corners in the drawn solids (`python analysis/strength/sharp_edges.py FILE.brep`): bedplate a full circle at r 1,560 and two pieces of 2.1 m at s 8,530, stud holes round the starboard opening; hub (c4) 8 corners, near the blade bores and at the front opening. Give each a radius, then one whole run and three meshes at the worst places. Cross wall to tube, starboard, did not settle either (153, then 161 N/mm2).
- Strength, hub without the plate: the casting c4 with carriers for the pitch drives was never calculated as drawn; the earlier life rested on a welded plate that cannot be built. Pitch gearbox, its carrier and the friction of the pitch bearing (0.003, assumed) are open.
- Strength, main bearings of the new head: 20 years in front, 33 behind, 13 as a pair, under the 25 wanted (loads of the published machine, weights estimated, constants from memory; `analysis/strength/bearing_new_head.py`). Rear one 0.73 m further back gives 38, 68, 26, and moves nose, joint and bedplate.
- Strength, stator foot: rib ends on the inner tube do not last (0.6 to 1.0 years at class 56, by the generator owner's sum). Proposal: first 60 mm of each rib turned from the forging with a radius, weld out in the rib; then the last solid run of the frame, `frame_solid.py`, with that shape.
- Strength, untested reasons: foot joint stud, hub stud, blade root sleeve, blade web foam and skins, rotor lock pin have no sum of mine with the part taken out. Numbers exist for the door frame (2.03 with, 3.17 without, stress only), the shaft step (0.45 against 104 years) and the root stud (139 years tight, 3.6 days slack).

## Generator
- Generator, air gap: 12 mm instead of 10 (stator 2 mm smaller), because the rotor can touch at 10. The field run that says how much more current it takes (about 4 percent by hand) was never run: crew/checks/gap_field.py.
- Generator, coil: 80 turns of one flat strip instead of today's, against crowding of the current and the overheating of rings and cables; box bar 40 x 20, taped joints. Undrawn: next/generator_undrawn.patch (with small overlaps, plugs and a flange of the cold pipe).
- Generator, cooling: as drawn it cannot carry full load. Decided, not drawn: ceiling at r 4250, 20 mm air space, fins 3.2 and 2.6 mm apart, roof coolers two deep, 24 radial fans. By our sum full torque up to 25 C outside, 84 percent at 40 C: crew/checks/heat_road.py.
- Generator, foot: tube 110, foot 110, one forging s 6170 to 7096 with corners of 60 and 40 mm. The corners hold by calculation with a tube of 65; with 110 not run. About 16 t, 4.4 m across; nobody has asked a forge.
- Generator, rib ends on the tube: do not last (1.0 and 0.6 years at class 56, 2 and 3 mm off centre). Three shapes ready, none run: `python3 crew/checks/rib_root.py size=40 flange|turned|back`, two meshes (root=.4 and .25) within 3 percent. The flange's tapered end is in the last two only.
- Generator, front ring: web 30 at s 4413, 480 deep, flange 200 x 40, bridges at the joints of the blocks, against going oval (0.57 to 0.62 of the resistance by ring theory instead of 0.95 to 0.99). Not drawn. Whole sheet: next/generator_sheet.md.

## Pitch gearbox
- Pitch gearbox of the larger head: hand and wrench at its 24 screws are not shown (trials stopped part way); exchange at sea of a gearbox not shown for it either.

## Head
- Head, switch: the larger head stands in the source behind `CREW_BED=new` (crew/layout.py, HEAD_NEW), its hub corners behind `CREW_HUBR=1` (crew/hub.py, ROUND); always with an own CREW_DIR. Without both the old shape is drawn. Never drawn whole or fit-tested as one machine.
- Head, new hub: 31.9 m3 casting as one valid body with rounded hollow and four lifting lugs (crew/hub.py). Never calculated as drawn; feet of five struts still stand 15 cm3 in the casting; fittings half looked through.
- Head, bedplate casting: closed, two cross walls, round holes 110 and 150, grease lines through three holes (crew/yaw.py, crew/bearing.py `through`). Not strong enough at the bore of the upper wall (strength's line); ring there may turn square to the wall. The last hole (-1350, 1900) has not been drawn in the whole casting. Lamps, socket boxes and some cables still sit on the old walls.
- Head, pitch drives: a carrier on two cast seats for each drive, 16 M36 and 24 M20 into threads. Carrier box, tilt of the pinion and backlash not calculated; no maker's sheet for the gearbox could be opened; its brake must slip below 82 kN m.
- Head, change of a pitch gearbox: comes out free on the new hub alone, three bosses, 0 and 3 degrees (crew/checks/gearbox.py, five of six cases before the last narrowing of the let-off). Not claimed: rest of the machine not in it, hand and wrench at the 24 screws not shown.
- Head, ways out: person and stretcher found a way on a stand-in of the new bedplate with the lift-out handrail (crew/checks/way_out.md), not on the drawn casting. Descent by rope through the crane hatch: things on board, not worked out.

## Page
- Page, outside recount: ten headline numbers for somebody who did not make this machine to work out again; the list lies in git (next/recount.json).
- Page, reasons: about 6,630 kinds have no tested answer to "what if it were missing", 559 no proven reason for their shape. The texts stay in crew/facts and crew/say_*.jsonl; a tested one comes back by `proof` and `checked: true` on its rule.
- Page, order of assembly: 148 of 149 steps name what they bring, planned by an engine before 9; none for changing a blade.

## Tower
- Tower: thicker walls for a 1,700 t head, from 15 m up 46, 43, 40, 38, 38, 38, 38, 37, 34, 33 mm (analysis/strength/results_walls_1700.json): drawn and tested with tower and transition piece, 3 faults, all one smoke detector, moved since (bcbae51), not tested again as a whole. Sections 354, 284, 323, 255 t; lifting brackets 0.88, slings must even out the pull. Not in cad/params.py.
- Tower: eyes, shackles, slings and bracket welds for lifting not calculated; the free sea cable and its scour bed do not hold in the hand sums, no cure found. Facts marked "stale" (strength of flanges, studs, welds) still wait for the figures of the present table.

## Transition piece
- Transition piece: small overlaps left, 1.0 to 2.6 mm: coupling_plate/coupling_drive and coupling_diagram, power_box_lashing/power_box, inner_ladder_strut/cans 1 to 4, davit_drip_tray/davit_slew_drive, fog_driver/fog_horn. First tries in next/transition_all_cures.py: they end the overlap but leave strut, lashing and horn touching nothing; the motor of the slewing drive and the plate are not judged.

## Blade
- Blade: plate_gland and plate_blank (18) cannot be put in, one solid on both sides of the closing plate. Cure written, not drawn or tested: next/blade_nuts.py (nuts plate_gland_nut, plate_blank_nut). Commits 017fa43, 268997e, ddcbd29 of the blade never tested alone; strength of the split sleeve under the root nut not confirmed.

## What cost us time
- The processor, not ideas. Two CAD jobs, one render and two light looks at a time is what 16 GB and 2.5 cores carry. Loading a scene into Blender took longer than drawing it: load it in a light place (`SLOT_LOAD=1`), draw afterwards.
- Do not move tickets of the queue by hand unless `slotq.py` knows about it, and never hold a waiting job with SIGSTOP: a shell takes that for its end.
- A change in `crew/kit.py` made the cover draw its whole shell again. The store asks per function now; the cover keeps a store of its own.
- `quick.py`: `box=` goes by the origin of a part, not by its extent.
- build123d: `Vector(x, y, z)` with a whole number from numpy gives (0, 0, 0) and says nothing. Panels without end faces cut wrongly and say nothing either.
- Text falls back to another typeface when the font is not found.
- Sixteen gigabytes: a Blender scene of the opened machine needs 6 of them while it draws. Two scenes at once, or one scene and several exports, and the system kills the largest. That cost us the cutaway once.
- A camera near the water gets normals of its own for the ripple; they must point the same way as the winding of the faces, or the sea is black.

## Left for the next version by the rebuild part (25 December)
- **Second size, whole.** `./make.sh hub_height=130000` was run for four modules only (tower, transition, yaw, bearing: 60,390 pieces, none failed). The whole machine at another size, and whether its parts fit, is not tried.
- **Weights from the exact solids.** They come from triangles now. Trial on a whole build of 24 December: 5,910.05 t by triangles, 5,910.80 t by the solids; single thin parts of the blade are up to 11 % off. The change (`crew/build.py` writes the exact volume, `crew/parts_list.py` and `run/mass.py` use it) is tried and not in, because it moves the blade's inertia by 0.5 % and every load would have to be run again.
- **Overlaps.** `crew/fit.py` names what stands in each other. What lies below its bar (1 to 3.5 mm by the size of the parts) it only tells: `below_the_bar` in `fit.json`.
- **STEP files.** The second kernel (truck) cannot read some large round shapes, such as bearing rings; Open CASCADE, which wrote them, stands in there. Nobody has opened the files in a CAD program with a screen.
- Order of assembly: check the whole plan of `crew/order.json` on the finished shapes (many processors, some hours; the last run was lost when the rented machine ended), clear the 229 pieces in `crew/order_blocked.md`, plan `nac-12`, and pack the page with that order.
- Post page: at the start there is one pause of 1.1 to 1.5 s before the machine moves (a still picture stands meanwhile), measured on a graphics card in the first page of a fresh browser. The cause is not proven.
- Tower: buckles when the average wind rises from 11 to 15.5 m/s within 3 s (`validation/wind_rise.mjs`), not when it rises by 0.3 m/s each second. Cure not looked for: controller first (pitch earlier on a rise), then the wall 119 m up.
