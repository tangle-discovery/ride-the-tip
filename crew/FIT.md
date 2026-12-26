# What still stands in something else

The whole machine as frozen (shapes: commit 816d626), one clean build, tested once on 25 December 2026 by `python crew/fit.py all`. Every piece was cut with every neighbour. Nothing in this list was mended.

- **230,016 pieces** compared, 2,541,657 pairs of neighbours. `PARTS.csv` counts 234,832 closed solids; here solids of one part that share a corner are one piece.
- **0 pieces floating**: every one hangs, through pieces that touch, on what stands on the sea bed. Touching is enough for this test; it does not ask whether a joint holds.
- **49 kinds of overlap that nobody declared, or that go deeper than declared**: the table below, 748 places.
- 125 more kinds are meant, such as a rib cast into its wall. Each stands with its reason and the greatest depth allowed in `crew/fits/`.
- **5,950 kinds of pairs share something thinner than the bar.** The bar is 1.15 to 3.5 mm, by the size of the two parts. They are not called faults, and nobody has looked at them one by one; 3,406 of them share 0.1 cm3 or more.
- 3 positions could not be cut, so nothing is known about them. The test did not write down which.

The two deepest are pairs of one casting that were declared with a smaller depth: foot gusset and lifting trunnion up to 20 mm, lifting lug and hub up to 5 mm. The declarations were not widened to let them pass.

Depth is the mean thickness of the shared body, twice its volume divided by its surface; at one point it can be deeper. Volume is for one place.

| depth, mm | shared, cm3 | places | part | stands in |
|---|---|---|---|---|
| 20.4 | 579.10 | 2 | `yaw.foot_gusset`, gusset inside, between foot flange and tube | `yaw.lifting_trunnion`, trunnion: the casting hangs from these when it is turned and lifted |
| 15.8 | 972.14 | 6 | `hub.hub_casting`, spheroidal graphite iron hub, spherical body with three pitch bosses | `hub.hub_lifting_lug`, lifting lug on the casting: always lift on four of the six. The shackles, for a pin of about 130 mm, are brought along for the lift |
| 4.4 | 1.90 | 1 | `yaw.ylube_hose`, yaw grease: feed hoses down to the distributors under the floor | `yaw.ylube_waste_drum_lid`, yaw grease: its lid |
| 3.9 | 2.57 | 2 | `transition.earth_lead`, earth lead from the hang-off to the bar | `transition.hangoff_base`, base of the hang-off, two halves round the cable |
| 3.6 | 4.03 | 2 | `cooling.exchanger_column`, column at the back of the exchanger | `cooling.exchanger_guide_bar`, lower bar that guides the plates |
| 3.3 | 1.99 | 3 | `blade.lightning_cable_root`, lightning cable, root end: leaves the web, runs along the wall and through the closing plate | `blade.walkway_grate`, walkway panel of moulded glass grating |
| 3.3 | 0.96 | 4 | `cooling.cool_thermowell`, pocket for a temperature sensor | `cooling.pump_suction_pipe`, suction pipe of the glycol pump |
| 3.2 | 2.49 | 1 | `hub.hub_chain_hoist`, hand chain hoist for 1.5 t with 3 m of lift. Three are needed, brought along for the work: one goes to the eye of a jib, two stay on the rail | `hub.hub_lift_yoke`, lifting yoke: screwed to the gearbox where the motor was, with room for two hooks side by side |
| 3.2 | 1.28 | 27 | `blade.line_eye`, eye bolt for the safety line | `blade.safety_line`, steel safety line: a person clips on at the hatch |
| 3.1 | 0.95 | 1 | `stator.line_post`, posts that carry the clamps | `stator.terminal_box`, terminal box, open sheet-metal body; the ring buses come in through both sides |
| 3.0 | 0.91 | 4 | `genrotor.feed_cable`, feed from the signal box through the disc to the cable round the bore | `genrotor.feed_gland`, gland of the feed cable |
| 3.0 | 3.25 | 48 | `transition.ladder_stile_fouled`, foot of the ladder, grown over | `transition.rung_weld`, weld bead where the rung comes through the stile |
| 3.0 | 1.02 | 4 | `electrical.generator_cleat`, cable clamps, stacked in two layers | another of its kind |
| 3.0 | 1.02 | 32 | `electrical.lv_cleat`, cable clamps, stacked | another of its kind |
| 2.6 | 0.84 | 2 | `tower.loop_saddle_nut`, nuts of the rod | `tower.tower_floor_beam`, floor beam I 160 or I 220 across the tower; touches no wall |
| 2.5 | 3.62 | 11 | `tower.tower_shell_window_1`, 6 rolled cans of the tower wall, 32 to 32 mm plate, about 2.6 m wide, the lowest one 5 m; the outside is published, the walls are computed | `tower.wall_magnet`, pot magnet on the wall: holds without weld or hole, and is never the only hold of a heavy thing |
| 2.5 | 3.63 | 10 | `tower.tower_shell_window_2`, 11 rolled cans of the tower wall, 30 to 32 mm plate, about 2.6 m wide, the lowest one 5 m; the outside is published, the walls are computed | `tower.wall_magnet`, pot magnet on the wall: holds without weld or hole, and is never the only hold of a heavy thing |
| 2.5 | 2.40 | 1 | `cooling.air_lifting_eye`, lifting eye | `cooling.air_panel_roof`, pressed panel over sound insulation |
| 2.5 | 3.61 | 1 | `tower.tower_shell`, 29 rolled cans of the tower wall, 32 to 46 mm plate, about 2.6 m wide, the lowest one 5 m; the outside is published, the walls are computed | `tower.wall_magnet`, pot magnet on the wall: holds without weld or hole, and is never the only hold of a heavy thing |
| 2.5 | 1.71 | 3 | `deck.board_rack`, rack for the screwdrivers | `deck.screwdriver_grip`, screwdriver |
| 2.5 | 1.71 | 3 | `deck.board_rack`, rack for the screwdrivers | `deck.screwdriver_grip_b`, screwdriver |
| 2.4 | 1.63 | 4 | `cooling.air_lifting_eye`, lifting eye | `cooling.air_panel_filter_roof`, pressed panel over sound insulation |
| 2.4 | 0.30 | 4 | `deck.ladder_top`, angle that ties the ladder to the curb of the roof hatch | `deck.small_bolt` |
| 2.4 | 0.45 | 16 | `tower.cabinet_body`, cabinet body, sheet on a frame | `tower.cabinet_eye`, lifting eye |
| 2.4 | 0.30 | 4 | `deck.ladder_top_2`, angle that ties the ladder to the curb of the roof hatch | `deck.small_bolt` |
| 2.4 | 0.94 | 7 | `deck.cage_bar_c`, upright bar of the ladder cage | `deck.cage_bolt`, bolt of the cage |
| 2.4 | 2.70 | 6 | `hub.hub_link_cable_1`, cable from cabinet to cabinet | `hub.pitch_field_gland`, cable gland |
| 2.3 | 0.88 | 1 | `tower.tool_bag`, tool bag | `tower.tower_floor_screw`, holds the floor plate on its beam |
| 2.3 | 0.88 | 1 | `tower.lift_cable_bucket`, bucket that takes the supply cable of the lift | `tower.tower_floor_screw`, holds the floor plate on its beam |
| 2.3 | 0.50 | 1 | `tower.camera_cable`, cable of the camera: down the post of the hood, a loop at the hinge, then through the door leaf | `tower.camera_cable_plug`, plug where the cable of the camera goes through the door leaf |
| 2.3 | 0.85 | 3 | `tower.tower_floor_screw_front`, holds the floor plate on its beam | `tower.yaw_opening_cover_front`, ribbed plate that closes the ladder opening for the bolt wrench, parked beside it |
| 2.3 | 0.36 | 1 | `cooling.cool_clip_20`, pipe clip | `cooling.cooler_leg_knee`, knee plate between leg and beam |
| 2.0 | 0.14 | 4 | `electrical.lockout_board`, lock-out board: hooks for padlocks and tags | `electrical.padlock`, padlocks |
| 1.9 | 0.36 | 6 | `deck.chain_eye`, eye for the safety chain | `deck.safety_chain`, chain link |
| 1.8 | 0.14 | 6 | `hub.pitch_oil_stick`, dipstick with ring | another of its kind |
| 1.7 | 0.15 | 8 | `deck.grating_clip` | another of its kind |
| 1.7 | 0.15 | 376 | `deck.grating_clip_deck`, saddle clip with M8, holds a grating panel down | another of its kind |
| 1.5 | 0.08 | 8 | `electrical.choke_fan`, fans over the chokes | another of its kind |
| 1.5 | 0.12 | 24 | `electrical.tray_joint`, splice of the ladder | another of its kind |
| 1.4 | 0.18 | 1 | `electrical.door_pocket`, pocket for the circuit diagrams on the inside of the door | `electrical.door_strut`, stiffening strap |
| 1.4 | 0.10 | 1 | `transition.coupling_drive`, motor drive of the switch: opens and closes from the relay cabinet or from outside the room | `transition.coupling_plate`, data plate |
| 1.4 | 0.07 | 28 | `stator.conduit_clip`, clips of the conduits | another of its kind |
| 1.3 | 0.05 | 37 | `tower.floor_buffer_arm`, arm under a floor beam that holds a rubber block against the wall | `tower.floor_buffer_wire`, wire from the plate to the arm: the second hold of the block |
| 1.3 | 0.27 | 6 | `hub.spinner_hatch_hinge`, hinge of the crew hatch | `hub.spinner_hatch_screw`, M8 of the hatch frame |
| 1.3 | 0.05 | 3 | `tower.floor_buffer_arm_front`, arm under a floor beam that holds a rubber block against the wall | `tower.floor_buffer_wire_front`, wire from the plate to the arm: the second hold of the block |
| 1.3 | 0.31 | 14 | `tower.bonding_bar_bolt`, bolt: cable lug on the earth bar | `tower.bonding_lead`, earth lead with its lug, down to the shell and to the piece below |
| 1.2 | 0.06 | 4 | `deck.screwdriver_blade`, blade | `deck.screwdriver_grip_b`, screwdriver |
| 1.2 | 0.06 | 3 | `deck.screwdriver_blade`, blade | `deck.screwdriver_grip`, screwdriver |
| 1.2 | 0.95 | 3 | `hub.hub_anchor_plate`, doubler plate of the anchor point | `hub.hub_tread_pad`, anti-slip pad |
