# Does it hold? The strength of every part that carries load

> **The table below is out of date.** It was counted before many parts were redrawn. At the published sizes 16 kinds fail, not 47: see [`RECOUNT.md`](RECOUNT.md).

This follows the force from the blade to the sea bed and asks of each kind of part how much of what it may bear it has to bear. 1.00 is the limit; above it the part fails the sum. Nothing here has been built or tested: these are our own sums on our own drawing, and no engineer has signed them.

- `load_path.json` has every kind: its parts, load, source, calculation, utilisation and verdict.
- `CHANGES.md` says what each failing part needs, worst first. Many parts fail. The drawing has not been changed yet.
- `check.py` computes all of it again from the parts as they are drawn now, and stops with an error when a verdict changed or a part belongs to nobody.

## Read this before you trust a number

- **The loads are for a lighter machine.** They come from our simulation (`analysis/loads`, 25 years of wind in 11-minute pieces and the storm cases) with 946 t on top of the tower, the published weight. As drawn, the top weighs 1373 t (`run/mass.md`). The weight itself is counted as drawn; the swaying of the heavier machine is not simulated again.
- **Only the largest parts are solved as solid bodies**: hub, bedplate, tower top (`strength/fe_castings.py`). The tower door has none, and its factor is assumed. All others are formulas of the standards on cross sections cut from the drawn parts.
- **Standards are quoted from memory** unless the line says where they were read. The fatigue curves of the sea-bed weld were read in two open papers that print them (strathprints 90630 and 92837).
- **Fatigue counts one wind direction**, straight on, for all 25 years. The real wind turns, so this is on the safe side for tower and pile. Waves are in the loads of tower and pile, but not breaking waves, and not the years of waves on a parked machine.
- **Bearings, gears and brakes are bought parts.** We compute the load they see and a rating life by hand; a maker would know better.
- What is sized by eye is listed under the table with the reason. Parts that carry nothing but themselves (cables, labels, lamps, seals, their screws) are listed by name in `strength/idle.json`; they were looked through by family, not one by one.

## All kinds, worst first

<!-- table by analysis/strength/run_all.py -->

47 kinds fail, 65 hold, 13 are sized by eye, 4 wait for their calculation. 5746 part names: 2381 carry nothing but themselves, 0 nobody has looked at yet.

| kind | parts | utilisation | verdict | what limits it | calculation |
|---|---|---|---|---|---|
| Bedplate casting with its doors and windows | `yaw.bedplate` ... | 21.70 | **fails** | von Mises stress away from the held faces: 4340 MPa in dlc12_U22_s3 | `strength/line.py` |
| Hub casting | `hub.hub_casting` ... | 6.84 | **fails** | fatigue, share of the stress for 25 years: 727 MPa in dlc13_U12; fatigue life 5.39e-07 years | `strength/line.py` |
| Anodes against rust, cage and inside | `transition.anode_*` ... | 6.49 | **fails** | metal used up: 2.4 t drawn, 15.8 t needed: 156 bars of 101 kg | `strength/outside_line.py` |
| Portal of the roof coolers: legs, beam, posts, bolts | `cooling.cooler_leg*` ... | 5.33 | **fails** | bending of a leg: 129 kN of wind, 646 kN m in each of 2 legs, 72 in each of 5 posts | `strength/nacelle_line.py` |
| Ring plate and gussets under the brackets of the main girders | `yaw.yaw_drive_ring` ... | 4.90 | **fails** | bending beside the bedplate foot: 1736 kN on an arm of 0.29 m: 1593 MPa | `strength/nacelle_line.py` |
| Steel frame behind the rear wall of the cover | `cover.*rear_frame_*` | 3.72 | **fails** | bending of a post: posts 80 x 80 over 7.8 m, 1.73 m apart: 43 kN m | `strength/nacelle_line.py` |
| Yaw gear: teeth of ring and pinions | `yaw.yaw_gear_tooth*` ... | 3.34 | **fails** | bending of a tooth: 1937 of 581 kN on each of 10 pinions, module 28 | `strength/turning_line.py` |
| Rear main bearing, takes the thrust | `bearing.srb_*` | 2.97 | **fails** | rating needed over rating drawn: life 0.66 years of 25, rating 34 MN, needed 102 | `strength/line.py` |
| Anchor points and fall-arrest rails for people | `cover.*anchor_plate` ... | 2.89 | **fails** | yaw.lifeline_post: pull with 1.5 for prying | `strength/people_line.py` |
| Bends of the power cables | `electrical.generator_cable_*` ... | 2.75 | **fails** | export_cable 110 mm at 4.4 diameters: generator_cable 260 mm drawn, 540 wanted; lv_cable 280 mm drawn, 420 wanted; export_cable 480 mm drawn, 1320 wanted; sea_cable 3300 mm drawn, 2400 wanted | `strength/outside_line.py` |
| Front main bearing | `bearing.carb_*` | 2.74 | **fails** | rating needed over rating drawn: life 0.87 years of 25, rating 39 MN, needed 107 | `strength/line.py` |
| Bushes in the blade for the lifting yoke | `blade.lifting_*` | 2.49 | **fails** | laminate crushed by the bush: 609 kN on a bush of 72 x 26 mm: 332 MPa | `strength/danger_line.py` |
| Doors and hatches in the wind: tower door, gallery door, roof and belly hatch | `tower.door_leaf*` ... | 2.36 | **fails** | locks of the roof hatch: 11.0 kN on the tower door, 18.3 kN lifting one roof lid | `strength/danger_line.py` |
| Yaw brakes: calipers, pistons, linings, disc | `yaw.caliper_upper*` ... | 2.17 | **fails** | holding the nacelle: 84 MN m against 19 of 18 brakes, 0.5 bearing, 19 of the drives | `strength/turning_line.py` |
| Stairs, walkways and small platforms | `deck.stair_*` ... | 2.15 | **fails** | bending of yaw.inner_deck_beam: 8 kinds measured | `strength/people_line.py` |
| Main girders of the nacelle floor, with splices and cross beams | `yaw.girder_*` ... | 2.14 | **fails** | friction of the splice bolts: 121 MPa at the bracket; 159 t on the frame | `strength/nacelle_line.py` |
| Helicopter hoist platform: trusses, columns, beams, gratings | `cover.lift_hoist_truss_*` ... | 2.12 | **fails** | buckling of a column: 453 kN on 48 m2 reaching 5.5 m past the columns | `strength/nacelle_line.py` |
| Door opening and its frame | `tower.door_frame` ... | 2.06 | **fails** | fatigue at the frame, share of the stress for 25 years: life 1.7 years with factor 3 if the door faces the wind; the frame replaces 38% of the steel cut out | `strength/standing_line.py` |
| Nose that carries both bearings | `bearing.nose` | 2.03 | **fails** | fatigue, share of the stress for 25 years: 348 MPa at s = 6.72 m | `strength/line.py` |
| Main shaft under the front bearing | `bearing.main_shaft` | 2.01 | **fails** | fatigue, share of the stress for 25 years: largest swing 223 MPa; life 1.7 years on the plate curve, 6.74e+03 on the forging curve | `strength/line.py` |
| Rotor lock pins, their housings and bushings | `stator.lock_pin` ... | 1.69 | **fails** | shear and bending of a pin: 2.69 MN on each of 2 pins of 120 mm | `strength/turning_line.py` |
| Yaw drives: flange bolts and the joints of the housing | `yaw.drive_flange*` ... | 1.66 | **fails** | flange bolts M24, shear: 1937 kN on the pinion, 398 kN m | `strength/danger_line.py` |
| Floors inside the tower: beams, shoes, bolts, plates | `tower.tower_floor_beam*` ... | 1.60 | **fails** | bending of a floor beam: beam of 9.7 m at 21 m carries a strip of 1.15 m | `strength/outside_line.py` |
| Pitch gear: teeth of ring and pinion, pinion shaft | `hub.pitch_gear_tooth` ... | 1.56 | **fails** | tooth bending: 421 kN on a tooth of module 20, 2 drives | `strength/line.py` |
| Bolts of the stator on the nose flange | `stator.flange_bolt` ... | 1.55 | **fails** | friction: 27.0 of 17.5 MN m on 72 M42 | `strength/turning_line.py` |
| Ring weld of the pile at the sea bed | `transition.girth_weld_*` | 1.54 | **fails** | fatigue, share of the stress for 25 years: life 3 years with factor 3; ground flush 13; plate for 25 years 97 mm as welded, 65 mm ground flush | `strength/standing_line.py` |
| Brackets that carry the girders on the foot of the bedplate | `yaw.frame_bracket` | 1.51 | **fails** | bending of a bracket both ways: 1736 kN down and 102 kN fore and aft on the worst of 4 plates of 40 mm | `strength/nacelle_line.py` |
| Converter cabinets on their bases | `electrical.conv_base` ... | 1.45 | **fails** | sliding, no bolt is drawn: 632 kg pushed with 1.6 kN; needs 4 M16 8.8 | `strength/nacelle_line.py` |
| Switchgear 66 kV on its base frames | `electrical.gis_base_frame` ... | 1.45 | **fails** | sliding, no bolt is drawn: 603 kg pushed with 1.5 kN; needs 4 M16 8.8 | `strength/nacelle_line.py` |
| Control and distribution cabinets, battery racks | `electrical.ctrl_base` ... | 1.45 | **fails** | sliding, no bolt is drawn: 432 kg pushed with 1.1 kN; needs 4 M16 8.8 | `strength/nacelle_line.py` |
| Rack of the fire bottles | `cooling.fire_rack_*` ... | 1.45 | **fails** | sliding, no bolt is drawn: 975 kg pushed with 2.5 kN; needs 4 M16 8.8 | `strength/nacelle_line.py` |
| Air dryer on its plinth | `cooling.dry_plinth` ... | 1.45 | **fails** | sliding, no bolt is drawn: 1110 kg pushed with 2.8 kN; needs 4 M16 8.8 | `strength/nacelle_line.py` |
| Hydraulic unit of the brakes on its tray | `yaw.hpu_tray_foot` ... | 1.45 | **fails** | sliding, no bolt is drawn: 802 kg pushed with 2.0 kN; needs 4 M16 8.8 | `strength/nacelle_line.py` |
| Tower wall | `tower.tower_shell*` ... | 1.45 | **fails** | buckling of the shell: 280 of 193 MPa at 120 m in the gust with the grid lost (U24_loss_5.25s); 0.85 at 107 m in extreme turbulence | `strength/standing_line.py` |
| Service winch 2 t: rope, sheave arm, bolts, hook | `deck.winch_*` ... | 1.38 | **fails** | bending of the arm: rope 13 mm, single fall over the sheave | `strength/nacelle_line.py` |
| Studs of the nose on the bedplate | `bearing.nose_bolt` ... | 1.36 | **fails** | tension: 84 M56 on r 1.43 m: 1993 kN each, preload 1421; life 75.6 years | `strength/line.py` |
| Rack, crates, drums, pump units in the nacelle | `deck.rack_*` ... | 1.24 | **fails** | rack tipping over: 0.26 g sideways; the rack has no bolts in the floor | `strength/danger_line.py` |
| Ring flange at 106 m and its studs | `tower.tower_stud_3` ... | 1.21 | **fails** | tension of the stud: 144 M56: stud 1775 of 1462 kN in the gust with the grid lost (U24_loss_5.25s); life 295 years | `strength/standing_line.py` |
| Swinging damper: rods, bracket and bolts | `tower.damper_*` | 1.17 | **fails** | bending of a rod at the bearing, 50 mm off: 32 t on 6 rods | `strength/outside_line.py` |
| Studs of the hub on the shaft flange | `hub.hub_stud` ... | 1.14 | **fails** | fatigue, share of the stress for 25 years: 72 M64 on r 1.64 m: 1650 kN each, preload 1876; life 13.2 years | `strength/line.py` |
| Ring welds of the tower | `tower.tower_weld_outside*` ... | 1.13 | **fails** | fatigue, share of the stress for 25 years: life 15 years with factor 3, at 104 m | `strength/standing_line.py` |
| Glued on the blade: serrations, fins, edge shells | `blade.serration*` ... | 1.11 | **fails** | serration, peeling: 609 N of air on a tooth plate of 498 x 388 mm | `strength/danger_line.py` |
| Studs between transition piece and pile | `transition.tp_stud*` ... | 1.10 | **fails** | tension of the stud: 208 M72: stud 2730 of 2491 kN in the gust with the grid lost (U24_loss_5.25s); life 754 years | `strength/standing_line.py` |
| Ring flange at 15 m and its studs | `tower.tower_stud_0` ... | 1.09 | **fails** | tension of the stud: 200 M72: stud 2728 of 2491 kN in the gust with the grid lost (U24_loss_5.25s); life 917 years | `strength/standing_line.py` |
| Ring flange at 67 m and its studs | `tower.tower_stud_2` ... | 1.09 | **fails** | tension of the stud: 168 M64: stud 2096 of 1930 kN in the gust with the grid lost (U24_loss_5.25s); life 812 years | `strength/standing_line.py` |
| Ring flange at 41 m and its studs | `tower.tower_stud_1` ... | 1.04 | **fails** | tension of the stud: 180 M72: stud 2603 of 2491 kN in the gust with the grid lost (U24_loss_5.25s); life 1.6e+03 years | `strength/standing_line.py` |
| Yaw bearing: balls and raceways | `yaw.yaw_ball_?*` ... | 1.02 | **fails** | pressure on the worst ball: 579 of 567 kN on one of 320 balls of 90 mm | `strength/turning_line.py` |
| Service lift: ropes, head beam, car frame | `tower.lift_rope` ... | 0.96 | holds | hoisting rope alone, factor 8: 730 kg on a rope of 10 mm | `strength/outside_line.py` |
| Lifting lugs of the cover halves | `cover.*lifting_lug` ... | 0.96 | holds | tear-out of the eye: 34.7 t, 330 kN on a lug of 24 mm | `strength/nacelle_line.py` |
| Studs of the pitch bearing into the hub | `hub.pitch_hub_bolt` ... | 0.91 | holds | tension: 120 M42 on r 2.87 m: 733 kN each, preload 784; life 105 years | `strength/line.py` |
| Columns of the upper deck and their feet | `deck.deck_column*` ... | 0.88 | holds | buckling with sway: 61 kN down and 5.7 kN sideways on each of 10 | `strength/nacelle_line.py` |
| Wall of the transition piece | `transition.transition_piece_can_*` | 0.88 | holds | buckling of the shell: 194 of 221 MPa at 12 m in the gust with the grid lost (U24_loss_5.25s); 0.70 at 6 m in extreme turbulence | `strength/standing_line.py` |
| Bolts of the joint between the rim segments | `genrotor.rim_joint_bolt` ... | 0.88 | holds | friction: 83 kN on each of 14 M30 of a joint | `strength/turning_line.py` |
| Glue of the root inserts | `blade.root_insert*` ... | 0.87 | holds | glue shear: 17.4 MPa | `strength/line.py` |
| Cabinets, boxes and covers turning with the hub | `hub.hub_cabinet_*` ... | 0.85 | holds | rubber of the mounts in pull: cabinet 278 kg on 4 rubber mounts | `strength/danger_line.py` |
| Blade shell and spar caps | `blade.shell_*` ... | 0.83 | holds | strain: 0.254 % at 31 m from the root in dlc13_U12 | `strength/line.py` |
| Decks inside the transition piece: beams, hangers, plates | `transition.deck_beam` ... | 0.82 | holds | bending of a deck2_beam of 9.6 m: 6 beams | `strength/outside_line.py` |
| Bolts of the bedplate foot into the yaw ring | `yaw.foot_bolt*` ... | 0.81 | holds | friction: 132 M48 on r 2.95 m: 840 kN each, preload 1029; life 3.59e+03 years | `strength/turning_line.py` |
| Pitch bearing: balls and raceways | `hub.pitch_ball*` ... | 0.78 | holds | load on the worst ball: 551 kN on one of 260 balls | `strength/line.py` |
| Transformer: skid, rubber mounts | `electrical.tank_skid` ... | 0.78 | holds | tipping, no bolt is drawn: 26747 kg pushed with 68.4 kN; needs 4 M16 8.8 | `strength/nacelle_line.py` |
| Lifting points of hub, bedplate, generator | `hub.hub_lifting_lug` ... | 0.77 | holds | lug of the hub, tear-out: hub 1118, bedplate 464, rotor 430, stator 553 kN on one point | `strength/rest_line.py` |
| Blade root studs, 200 a blade, with nuts and sleeves | `blade.root_stud*` ... | 0.76 | holds | fatigue, share of the stress for 25 years: life 97 years | `strength/line.py` |
| Rotor brake: feet, cheeks and bridge bolts of the calipers | `stator.caliper_*` ... | 0.74 | holds | foot bolts M20, slip: 241 kN clamping, 261 kN along the disc on each caliper | `strength/danger_line.py` |
| Auxiliary transformer on its mounts | `electrical.aux_mount` ... | 0.72 | holds | sliding, no bolt is drawn: 793 kg pushed with 2.0 kN; needs 4 M16 8.8 | `strength/nacelle_line.py` |
| Bolts of the yaw ring into the tower top | `yaw.yaw_ring_bolt*` ... | 0.69 | holds | friction: 144 M48 on r 3.19 m: 706 kN each, preload 1029; life 7.7e+03 years | `strength/turning_line.py` |
| Guard rails, posts and gates | `deck.rail_*` ... | 0.69 | holds | bending of deck.rail_post: five kinds of post measured, the others are the same tubes | `strength/people_line.py` |
| Davit crane 1 t: column, slewing ring bolts, boom, ram pin, rope | `transition.davit_column*` ... | 0.66 | holds | rope, factor 5: 28 kN at 3 m; 16 slewing bolts M20 on r 0.31 m | `strength/outside_line.py` |
| Chain hoist 500 kg and its trolley | `deck.chain_*` ... | 0.65 | holds | the beam in the transition piece tilting sideways: span 6.64 m, 15.4 of 23.9 kN m | `strength/nacelle_line.py` |
| Runway of the 5 t crane, hangers, splice, end stops | `deck.crane_beam` ... | 0.63 | holds | lower flange under a wheel: 6084 kg on spans of 6.2 m and 1.4 m overhang | `strength/nacelle_line.py` |
| Boat landing: fender tubes, stubs, flanges and their bolts | `transition.fender_tube_*` ... | 0.61 | holds | pull on a flange bolt: 473 kN between stubs 4.0 m apart | `strength/outside_line.py` |
| Carrier ring of the yaw brakes and its bolts | `yaw.caliper_carrier` ... | 0.60 | holds | pull on the bridge bolts: 54 M30 on r 2.85 m carry 123 kN each | `strength/turning_line.py` |
| Studs of the generator disc on the main shaft | `genrotor.disc_stud` ... | 0.59 | holds | friction: 26.7 of 45 MN m on 96 M48 | `strength/turning_line.py` |
| Ladders: stiles, rungs, brackets, struts | `deck.ladder_*` ... | 0.55 | holds | bending of deck.ladder_rung: five kinds measured | `strength/people_line.py` |
| Hoist of the crane: rope, hook block, pins, trolley | `deck.hoist_rope*` ... | 0.54 | holds | axle of a trolley wheel: rope 14 mm in 4 falls | `strength/nacelle_line.py` |
| Lantern, camera and radome posts, bollard | `transition.lantern_*` ... | 0.54 | bollard holds, joint not covered | covers the bollard and the posts; the bolts of the lantern posts are not covered. bollard, weld at the wall: gust of 70 m/s | `strength/danger_line.py` |
| Stator segments on the drum: key bars, key bolts, tie rods, pressure plates | `stator.lam_packet*` ... | 0.53 | holds | shear and pull of the key bolts: 17 kN shear and 41 kN pull on each of 624 M16 | `strength/turning_line.py` |
| Rim of the generator rotor with rings, fins and end flange | `genrotor.rim_segment` ... | 0.50 | holds | stiffness against the pull: the magnets take 37% of the stiffness | `strength/turning_line.py` |
| Yaw drives: output shaft, flange bolts, drive ring | `yaw.drive_output_shaft` ... | 0.46 | holds | shear of the flange bolts: 581 kN at the pinion | `strength/turning_line.py` |
| Lock pin of a blade for work in the hub | `hub.pitch_lock_pin` ... | 0.41 | holds | shear and bending of the pin: 135 kN on a 62 mm pin | `strength/line.py` |
| Hatch leaves people may stand on | `deck.hatch_leaf*` ... | 0.40 | holds | hatch of the tower, man in the middle: plate 6 mm | `strength/rest_line.py` |
| Pipes, fire main and cable ladders over people: hangers, rods, clamps | `cooling.rack_*` ... | 0.39 | holds | arm of a tray hanger: pipes 0.6 t on 18 rods, trays 1.1 t on 14 hangers | `strength/danger_line.py` |
| Masts for wind sensors, lights and lightning | `cover.*mast_tube` ... | 0.39 | holds | bending at the foot: tube 114 mm, 8.1 kN m, stays not counted | `strength/nacelle_line.py` |
| Mounts of the nacelle cover | `cover.mount_*` ... | 0.37 | rubber holds, joint not covered | covers the rubber only; fork bolts, foot bolts and foot studs are not covered. rubber in shear and pressure: 685 kN of wind on 34 mounts, 32 kN on the worst | `strength/nacelle_line.py` |
| Spinner: posts, cross beams, stringers, skin | `hub.spinner_*` | 0.36 | holds | post: 36.6 kN on each of 9 posts | `strength/rest_line.py` |
| Pipes and vessels under pressure: glycol, fire gas, brake oil | `cooling.skid_*` ... | 0.36 | holds | fire main: walls 7.4, 4.7 and 10.1 mm, twice the volume over the skin | `strength/danger_line.py` |
| Hanger of the three 66 kV cables under the bedplate and their clamps | `yaw.export_hanger*` ... | 0.36 | holds | bending of the plate: 1752 kg, 23 kN on 4 M16 | `strength/outside_line.py` |
| Magnet poles: base plates, keeper bars, pole bolts | `genrotor.pole_bolt` ... | 0.30 | withdrawn | WITHDRAWN: the sum spread the load over 516 bolts, but 228 of 400 modules have none; new sum by hand in crew/checks/rotor_screws.py. Before: pull and shear of a pole bolt: 50 kN pull and 10 kN shear on each of 516 M20 | `strength/turning_line.py` |
| Rotor brake: calipers, their feet and bolts, disc | `stator.caliper_body` ... | 0.29 | holds | shear of the foot bolts: 10 calipers of 228 kN hold 11.4 MN m, 58% of rated torque | `strength/turning_line.py` |
| Pitch drives: pinion shaft, flange bolts | `hub.pitch_pinion` ... | 0.28 | holds | flange bolts M20: 397 kN on a tooth, 60 kN m on a shaft | `strength/rest_line.py` |
| End cover, its bolts, sleeves and spacers that clamp the outer rings | `bearing.shaft_end_cover*` ... | 0.26 | holds | opening of the stack: 72 M24 hold 17.8 MN against 4.3 MN | `strength/line.py` |
| Fire bottles in their rack: straps and foot bolts | `cooling.fire_strap*` ... | 0.25 | holds | post of the rack: 11 bottles, 383 N sideways each | `strength/danger_line.py` |
| Bolts from rim to front disc | `genrotor.disc_rim_screw` ... | 0.24 | holds | friction: 26.7 of 110 MN m on 120 M24 and 144 M30 | `strength/turning_line.py` |
| Front disc and box of the generator rotor | `genrotor.disc_plate` ... | 0.24 | holds | fatigue of the disc welds, share of the stress: 19 MPa; weight swings +-4 MPa every turn | `strength/turning_line.py` |
| Portals of the crane: beams, posts, ties, braces, feet and corbels | `deck.portal_*` ... | 0.24 | post holds, joint not covered | covers buckling of a post only; portal bolts and foot bolts are not covered. buckling of a post: 98 kN on one portal, 5.2 kN sideways at a post | `strength/nacelle_line.py` |
| Upper deck: beams, joists, gratings, seats | `deck.deck_edge_beam` ... | 0.22 | holds | bending of a joist: span 2.20 m between columns | `strength/nacelle_line.py` |
| Panels, ribs and joints of the nacelle cover | `cover.*panel_outer_skin*` ... | 0.22 | holds | foam in shear: ribs 1.15 m apart, skins 6.8 mm on 29 mm foam | `strength/nacelle_line.py` |
| Anode cage: ring tubes, stand-offs, pads on the pile | `transition.anode_ring_*` ... | 0.22 | holds | weld at the pad: 4.9 t, 153 kN of wave on 48 stand-offs | `strength/danger_line.py` |
| Outriggers and cantilevers that carry floor edge, cover and deck columns | `yaw.outrigger_*` ... | 0.20 | holds | pull on the end bolts: 133 kN on each of 14 | `strength/nacelle_line.py` |
| Nacelle floor: joists, edge beam, rim, plates | `yaw.floor_joist*` ... | 0.17 | holds | bending of a joist: joist of 2.19 m, 3.4 kN m | `strength/nacelle_line.py` |
| Cable clamps in a short circuit and under the weight of the cables | `electrical.export_cleat*` ... | 0.16 | holds | export cleat in the nacelle, 2 M12: 6.1 kN per metre between 66 kV cables; clamps 1.50 m apart in the tower, 2.6 m in the nacelle | `strength/danger_line.py` |
| Cable tubes outside with clamps, brackets and bolts | `transition.jtube_lower` ... | 0.15 | holds | bending, free foot of 6.5 m: 50 kN on a clamp | `strength/outside_line.py` |
| Outside platform: beams, braces, rim, gratings | `transition.platform_*` ... | 0.14 | holds | bending of a beam: 48 kN on a beam of 24 | `strength/outside_line.py` |
| Hang-offs of the sea cables | `transition.hangoff_*` ... | 0.13 | holds | armour wires: 29 kN on 36 wires | `strength/outside_line.py` |
| Panels of the spinner and their screws | `hub.spinner_panel*` ... | 0.10 | holds | edge of the panel: 213 kN on a panel with 80 screws | `strength/danger_line.py` |
| Stator disc, drum, ribs and hub tube | `stator.stator_disc` ... | 0.10 | holds | yielding at the hub tube: 33 MPa in the 80 mm disc | `strength/turning_line.py` |
| Wedges and packing that hold the windings in the slots | `stator.slot_*` ... | 0.09 | holds | wedge pushed out of the slot: 7226 N per metre of slot at three times 8967 ampere turns | `strength/rest_line.py` |
| Plate and hatch that close the blade root, a man standing on them | `blade.closing_*` ... | 0.09 | holds | latch of the hatch: 5.1 kN on a lid held by 4 latches | `strength/danger_line.py` |
| Lock ring, spacers and backing ring that hold the inner rings on the nose | `bearing.inner_locknut*` ... | 0.08 | holds | pressure in the groove: 1.7 MN backwards on a 20 mm deep groove (depth assumed) | `strength/line.py` |
| Plate across the boss with ribs, lugs and bolts: carries the pitch drives | `hub.pitch_web_*` ... | 0.07 | holds | shear of a lug bolt: 44 M30: 16 kN each | `strength/line.py` |
| Tubes for the sea cables inside the pile, with ties and flange | `transition.inner_tube*` | 0.05 | holds | weld at the flange: 91 kN on one tube | `strength/rest_line.py` |
| Air coolers hanging in the stator drum | `stator.air_cooler_*` | 0.02 | holds | pull in a strap, two of four carrying: 181 kg on 4 straps of 300 mm2 | `strength/danger_line.py` |
| Cooling pump skids on their mounts | `cooling.skid_side_channel` ... | 0.01 | holds | bolts of the feet: 4103 kg, 10 kN sideways on 48 M12 | `strength/nacelle_line.py` |
| Pile wall down to the sea bed | `transition.pile_can_*` | | not computed yet | could not be computed: FileNotFoundError: [Errno 2] No such file or directory: 'BUILD/mod/transition/ | |
| Pile held by the ground, sideways and down | `transition.pile_can_*` | | not computed yet | could not be computed: FileNotFoundError: [Errno 2] No such file or directory: 'BUILD/mod/transition/ | |
| Top flange of the tower with the wall below it | `tower.tower_top_flange` | | not computed yet | could not be computed: FileNotFoundError: [Errno 2] No such file or directory: './analysis/strength/fe | |
| Trunnions on which the transition piece is lifted | `transition.trunnion*` | | not computed yet | could not be computed: FileNotFoundError: [Errno 2] No such file or directory: 'BUILD/mod/transition/ | |

### Sized by eye

| kind | parts | why there is no sum |
|---|---|---|
| Yaw lock pins | `yaw.yaw_lock_pin` ... | two pins of 80 mm bear about 14 MN m by shear; the wind allowed for that work is not settled |
| Lightning path: receptors, cables, brushes | `blade.lightning_*` ... | cable 50 mm2 and more as IEC 61400-24 asks, from memory; the pull between bends is not computed |
| Hatches, doors, collars, filters, guards, drip trays | `cover.*hatch_*` ... | small, held by many screws; hinges and dogs are not computed |
| Bell mouth, feet and seals of the cable tubes | `transition.jtube_bellmouth` ... | scour and the hanging cable at the sea bed are not known |
| Slip ring, cage pieces, clamp band and brushes | `bearing.slip_*` ... | light; nothing passes through them |
| Guards and rails round the switchgear, hoops over the yaw drives, rest of the davit, tie-downs | `electrical.cage_*` ... | same tubes and screws as the kinds that are computed, over shorter spans |
| Accumulators, breaker tubes | `electrical.interrupter_*` ... | bought with their own certificate; the accumulators are drawn full of steel, so no wall can be read |
| Gears and bearings inside the yaw drives | `yaw.drive_*` | bought unit: its maker computes it; output shaft, pinion and flange are computed here |
| Pads, pistons and lines of the yaw brakes | `yaw.caliper_*` ... | bought units; the friction they give, and the bolts that hold them, are computed |
| Bus bars and windings in a short circuit | `electrical.bus_*` ... | the short-circuit current of the generator is not known here; the cable clamps are computed with an assumed one |
| Small brackets, ladders and trays of cables | `cooling.front_*` ... | light, on many bolts; the hangers over people are computed |
| Cabinets standing on the floors of tower and transition piece | `transition.power_box*` ... | feet and lashings are drawn, their sums are not made; several are drawn as full blocks and weigh too much (crew/fits/WEIGHT.md) |
| Boards, horn and loudspeakers outside | `transition.board_*` ... | light, flat on the wall or on posts that are computed |

<!-- end of table -->
