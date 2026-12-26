# From yaw and deck

- `crew/fit.py`, the line where `used` was only set when an entry is wrong: solved by you, thank you.
- `crew/say_a.jsonl` and `crew/say_b.jsonl` say "18 brakes" and "Eighteen brakes": there are now 32 calipers with six pistons above and six below the disc.
- New kinds in yaw: `bedplate_lug`, `frame_bracket_bolt`, `girder_splice_nut_low`, `hpu_anchor_bolt`, `lifeline_bolt`, `back_pipe_nozzle_bolt_0` to `_4`. New in deck: `grating_clip_deck`, `plate_screw_deck` (the plain names are those of the landings). One hard hat fewer. The coil ties are rubber now.
- Parts whose holes differ from place to place become `<name>_b`, `<name>_c` ... (`crew/crew_holes.py`, a new helper of yaw and deck). They take over the rules in `COAT`, `BARE`, `FINE` and `OPEN`.
- For the owner of analysis/strength, `turning_line.py`: 32 calipers, 6 pistons of 116 mm a side; the drive flange has 28 screws M24 10.9 on r 255, where the program counts 16. `nacelle_line.py`: the frame brackets stand on `bedplate_lug`, web 60 mm between flanges 200 x 25. There is no tie plate: a yaw drive stands between the two brackets of a pair, so the flanges take the sideways load. The lower splice has 32 M24 a side.
- No published number of brake calipers for a 15 MW machine was found. The 32 follow from 160 bar and friction 0.4, both assumed.

- Please put `P.hoist_column = (6290, 3950, 200)` (x, |y|, side of the cover's hoist columns) into `crew/layout.py`, and let `crew/cover.py` draw its columns from it: `crew/deck.py` reads it already and cuts the floor 18 mm wider; until then it uses these same numbers.
- New in deck, for how heavy parts leave the nacelle: `davit_*`, `load_trolley*`; for a crew that must stay: `stay_box*`, `sleeping_bag`, `water_can`, `ration_box`, `stay_lamp`, `radio_battery`, `heat_pack`, `toilet_bag`, `stay_sign_*`; `floor_drain_pipe`, `floor_drain_screw`, `rack_foot_bolt`. Dropped in yaw: `back_pipe_0` to `_2` with their clamps, unions, bends, nozzles and tails.
- `cover.oil_tray` is now said to be the catch tank of the floor drains. Its hose must not lead straight to the open: see TO-cover.md.

- For every module: a solid kept with `lru_cache` and handed to a cut can be damaged by it. The kernel set the tolerance of my shared bedplate tube to 6380 mm when it cut `bedplate_lug` with it; the bedplate, drawn after that, came out as a scrap of 0.5 m3 with two faces, and the build only said "need at least one array to concatenate". Which part is spoilt depends on the order of drawing, so it looks like a difference between machines. In crew/yaw.py the tube is now copied for each use, and the bedplate checks its own volume. `kit.part` keeps solids in the same way.

- New in yaw on 24 Dec, late: `yaw_ring_plug_0`, `yaw_ring_plug_1`, `yaw_ring_plug_pin`, `foot_bolt_plug` (one of the 132 foot bolts), `brake_ring_pipe_return`, `brake_ring_tee_return`, `brake_ring_clamp_half`, `brake_ring_clamp_screw`, each brake kind with its `_lifted` twin. `brake_ring_pipe` is now 32 pieces instead of one ring. Nothing dropped.

# From hub and blade

- `crew/say_a.jsonl` line 23 says 240 teeth, line 124 "Fifteen teeth against two hundred and forty" and "Sixteen turns": the pitch gear is now module 25, 13 teeth on the pinion, 190 on the ring, 14.6 turns.
- `analysis/strength/line.py` line 24 counts the ring as 720/3 teeth of module 20 with a pinion radius of 150 mm: please make it module 25, 190 teeth, pinion radius 162.5 mm. `analysis/strength/fe_castings.py` line 14 reads `hub.pitch_web_plate`, now four pieces `hub.pitch_web_plate_1` to `_4`.
- `renders/cut.py` still names `pitch_web_plate`; the rule in `crew/hub.py` covers the new names.
- Triangles: a drilled hole costs about 250 to 400 triangles in `build.py` (angle .2 on every part over 300 mm). The hub has holes for all its bolts now and is far over 500 thousand. A coarser angle on round faces under 15 mm radius would bring most of it back.

## From cover
1. `kit.hinge`: the countersunk screws lie in the leaves without holes. crew/cover.py has its own `hinge()` with holes; it could replace the one in the kit.
2. Names that left the cover: `panel_edge_screw`, `panel_number`, `front_ring_bolt`. New: `panel_spacer`, `main_joint_spacer`, `rear_nut`, `rear_spacer`, `lifting_packing`, `lifting_shackle_pin`, `lifting_bolt_<length>`, `hoist_rail_bar`, `hoist_rail_bar2..`, `mount_pad`, `wall_cable_post`. Please look at the globs in crew/say_*.jsonl, `REPLACES`, `COAT` and `BARE`.

# From cooling and electrical

- Triangles: `crew/build.py` calls a part bent only when more than a fifth of its faces are torus faces. Below that each bend of a pipe gets 2016 triangles instead of 480. Judging each torus face by itself would save about 80 thousand triangles in electrical (52 thousand in `control_bundle_3` alone) and 72 thousand in cooling (measured with the coarser step on those faces). The kernel also calls many bends REVOLUTION instead of TORUS: `control_bundle_3` has 56 torus and 83 revolution faces of 299 and so just misses the fifth. Counting both kinds would be the smallest change.
- `crew/say_b.jsonl` line 103 names `skid_earth_strap`, which no longer exists.
- The point above about `crew/bore.py` is solved: the cuts and a version number are now arguments of a `functools.partial`, which the fingerprint reads.
- `analysis/strength/nacelle_line.py`, kind `cooler_portal`, counts the legs as standing free. They now have back stays, `cooling.cooler_back_stay_*` (tube 168 x 8).

## From hub and blade, second round
- Gone from `blade`: `glue_lump_*`, `edge_wear_*`, `rain_ring_screw`, `drain_plug`. `receptor_block` is now one kind a station (`receptor_block_39m`, ...). In `hub`: `spinner_front_pad` is now `hub_cast_pad_front`, `pitch_web_plate` is `pitch_web_plate_1..4` with `pitch_web_strap*`.
- New: `cap_bond_*` and `hover_mark_*` in `blade`; `hub_jib_*`, `hub_rail_*`, `hub_trolley`, `hub_chain_hoist`, `hub_cast_pad_rail`, `hub_cable_star_screw`, `hub_cable_star_bolt` in `hub`. The order has to place them.
- `hub_cable_star` has a new shape and carries the tube of the slip ring. Its fatigue is not calculated.

## From cooling/electrical, specialist rows
- say_b.jsonl lines 35 and 172 speak of SF6 or insulating gas: our switchgear now has dry air under pressure and vacuum contacts, no SF6 (row 30).
- `burst_chute` is gone, `burst_duct` takes its place. New families, for the lists: oil_*, brake_resistor_*, chopper_*, safety_*, earth_switch_*, gen_disconnector*, key*, air_sensor/alarm, surge_protector, insulation_monitor, hub_cable_comb_*, fire_upper_*, fire_nozzle_pipe_*, intake_flap_*.

## From bearing, specialist rows
- `crew/say_a.jsonl` line 101: `cable_hoop` is gone. Line 102: `nose_step` is gone. Line 157: `current_transformer*` of the stator is now `surge_arrester`.
- New kinds without a story yet: `gap_*`, `way_*`, `harness_*`, `slip_hanger`, `slip_guard`, `lock_key`; to come: the turning tool for the blades (a tool, not a part of the machine).

## From cover (24 Dec, end)
- say_b.jsonl still names kinds of the cover that are gone: panel_edge_screw (line 175), sea_light_body/_lens (177), front_ring_bolt (186), fog_horn (299). The lights and the horn of the transition piece stay.
- New kinds without a text there: intake_damper_*, exhaust_damper_*, roof_vent_duct, roof_vent_flap, roof_vent_motor, relief_*, oil_tray_cock, oil_tray_label, identification_roof, wall_cable_post, *_spacer, lifting_shackle_pin, lifting_packing, mount_pad, hoist_rail_bar*.
- say_b.jsonl:213 and facts/4_electrical.jsonl:107 still name `burst_chute`; its successors are `burst_duct_0..2`.

## From hub and blade, third round
- New in `hub`: `hub_star_arm` (three, each swings by 46 degrees), `hub_star_fork`, `hub_star_hinge`, `hub_star_pin`, `hub_star_screw`, `hub_star_flag`, `hub_star_home_pin`, `hub_star_pin_sleeve`, `hub_star_switch`, `hub_star_wire_1..7`, `hub_star_wire_clip`, `hub_safety_*`, `hub_trunk_bar`, `hub_trunk_bar_clamp`, `hub_jib_eye`, `hub_lift_yoke`. The order has to place them.
- `pitch_drive_flange` lies on the hub side of its plate now, with bolts from the hub side, so that a gearbox lifts straight out.
- `root_sleeve` in `blade` is two pieces of 125 mm on each stud. The strength owner still has to confirm it.
- Not calculated: fatigue of the star with one arm swung out, the sledge for a gearbox in the bore, the weld between bar and uprights of the lifting yoke.
