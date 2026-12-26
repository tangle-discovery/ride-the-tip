# Pieces no order can bring to their place

Written by `python crew/order.py`; the shapes it saw are those of the build at that moment. Nothing here has been built.

Engine 9. Counts of an older engine are not comparable: up to 8 a piece thinner than the depth let pass was taken as free where it was struck.

A piece is here if, taken out of its bench last-in first-out, it found no free way: not straight along its own axes, its flat faces, its principal axes, the axes of the bench or outwards from the shaft or tower; not on two or three straight legs; not together with the pieces it locks. Turning and tilting on the way are not tried by the planner. Tolerances: narrowest strike that counts 1.6 mm (pieces to 300 mm), 4.0 (to 5 m), 5.0 (larger), deeper than 0.5 / 2.0 / 2.5 mm; pieces that only share space already where they stand are not listed here.
The way named is the one with the fewest pieces in it. Often it is enough to change ONE of the two: split a closed ring, open a slot to the side, make the hole or hatch larger, shorten the piece, move it off the neighbour. After a change: build, then `. ~/shop/env.sh; nice -n 10 python crew/order_check.py about=<module>`.
Benches looked at so far: pile, tp, landing, t1, t2, t3, t4, tower, blade1, blade2, blade3, hub, pb1, pb2, pb3, rotor, gen, stator, bed, yring, trafo, conv, gis, ctrl, skidp, skids, air, coolers, nac, sea. Missing ones follow.

## blade: 18 pieces, 6 kinds; 3 finished bodies

- **1 x the body round `shell_ss`** (blade1-3; 466 pieces built together before), nearest way [0.99, 0.0, -0.1]: `inner_skin_aft_ss` strikes `receptor_block_39m_out1` (1), `core_board_aft_ss_23` strikes `receptor_block_39m_out1` (1), `core_board_aft_ss_37` strikes `receptor_block_56m_out1` (1)
- **1 x the body round `shell_ss`** (blade2-3; 464 pieces built together before), nearest way [0.99, 0.0, -0.1]: `shell_ss` strikes `root_insert` (1), `shell_ss` strikes `root_insert_plug` (1), `inner_skin_aft_ss` strikes `receptor_block_39m_out2` (1), `inner_skin_forward_ss` strikes `root_insert` (1), `inner_skin_forward_ss` strikes `root_insert_plug` (1), `core_board_aft_ss_23` strikes `receptor_block_39m_out2` (1), `core_board_aft_ss_37` strikes `receptor_block_56m_out2` (1)
- **1 x the body round `shell_ss`** (blade3-3; 466 pieces built together before), nearest way [0.99, 0.0, -0.1]: `inner_skin_aft_ss` strikes `receptor_block_39m_out3` (1), `core_board_aft_ss_23` strikes `receptor_block_39m_out3` (1), `core_board_aft_ss_37` strikes `receptor_block_56m_out3` (1)
- 5 x `plate_blank` (blade1-4), nearest way [0.03, 0.0, 1.0], stopped by `closing_plate` (5); it comes furthest along [0.03, 0.0, 1.0]: 1.8 mm of its own length of 55, then `blade.closing_plate`
- 5 x `plate_blank` (blade2-4), nearest way [-0.12, -0.86, -0.49], stopped by `closing_plate` (5); it comes furthest along [-0.12, -0.86, -0.49]: 1.8 mm of its own length of 55, then `blade.closing_plate`
- 5 x `plate_blank` (blade3-4), nearest way [-0.12, 0.86, -0.49], stopped by `closing_plate` (5); it comes furthest along [-0.12, 0.86, -0.49]: 1.8 mm of its own length of 55, then `blade.closing_plate`
- 1 x `plate_gland` (blade1-4), nearest way [0.03, 0.0, 1.0], stopped by `closing_plate` (1); it comes furthest along [0.03, 0.0, 1.0]: 1.8 mm of its own length of 63, then `blade.closing_plate`
- 1 x `plate_gland` (blade2-4), nearest way [-0.12, -0.86, -0.49], stopped by `closing_plate` (1); it comes furthest along [-0.12, -0.86, -0.49]: 1.8 mm of its own length of 63, then `blade.closing_plate`
- 1 x `plate_gland` (blade3-4), nearest way [-0.12, 0.86, -0.49], stopped by `closing_plate` (1); it comes furthest along [-0.12, 0.86, -0.49]: 1.8 mm of its own length of 63, then `blade.closing_plate`

## yaw: 1 pieces, 1 kinds; 1 finished bodies

- **1 x the body round `drive_nose`** (bed-3; 291 pieces built together before), nearest way [0.0, 0.0, 1.0]: `drive_flange_bolt` strikes `parting_line` (4), `drive_flange_bolt` strikes `flank_rib` (4), `drive_flange_bolt` strikes `bedplate` (2), `drive_flange_bolt` strikes `cast_pad` (2), `drive_nose` strikes `bedplate` (1), `drive_nose` strikes `parting_line` (1), `drive_nose` strikes `flank_rib` (1)
- 1 x `inner_gate` (bed-1a), nearest way [0.0, 0.0, 1.0], stopped by `inner_handrail` (1); it comes furthest along [0.0, 0.0, -1.0]: 259.3 mm of its own length of 60, then `yaw.inner_handrail`

## tower: 165 pieces, 45 kinds; 0 finished bodies

- 9 x `floor_hanger` (t2-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_flange_2_lower` (9); it comes furthest along [0.0, 0.0, -1.0]: 470.6 mm of its own length of 1067, then `tower.floor_rod`
- 8 x `floor_rod_nut` (t2-4), nearest way [-0.77, 0.63, 0.13], stopped by `floor_rod` (8), `tower_shell` (4); it comes furthest along [0.05, 0.25, -0.97]: 2915.8 mm of its own length of 24, then `tower.floor_rod_coupler`
- 8 x `floor_rod_fork` (t2-4), nearest way [-0.05, -0.25, 0.97], stopped by `tower_flange_2_lower` (8), `floor_rod_eye` (1); it comes furthest along [0.05, 0.25, -0.97]: 909.3 mm of its own length of 238, then `tower.tower_tread_plate`
- 8 x `floor_rod_coupler` (t2-4), nearest way [-0.05, -0.25, 0.97], stopped by `tower_flange_2_lower` (8); it comes furthest along [-0.05, -0.25, 0.97]: 2999.6 mm of its own length of 150, then ``
- 8 x `floor_rod` (t2-4), nearest way [0.04, -0.25, 0.97], stopped by `tower_flange_2_lower` (8); it comes furthest along [0.04, -0.25, 0.97]: 222.7 mm of its own length of 3089, then `tower.tower_flange_2_lower`
- 7 x `floor_rod_eye` (t2-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_flange_2_lower` (7); it comes furthest along [-1.0, 0.0, 0.0]: 1534.4 mm of its own length of 255, then `tower.tower_flange_2_lower`
- 7 x `tower_kick_plate` (t2-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_flange_2_lower` (7); it comes furthest along [0.0, 0.0, 1.0]: 951.8 mm of its own length of 110, then `tower.tower_flange_2_lower`
- 7 x `floor_hanger` (t4-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_top_flange` (7); it comes furthest along [-0.39, 0.92, 0.0]: 11.0 mm of its own length of 264, then `tower.tower_tread_plate_top`
- 6 x `floor_hanger` (t3-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_flange_3_lower` (6); it comes furthest along [-0.36, 0.93, 0.0]: 11.0 mm of its own length of 261, then `tower.tower_tread_plate`
- 6 x `tower_kick_plate_front` (t4-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_top_flange` (6); it comes furthest along [0.0, 0.0, 1.0]: 2085.9 mm of its own length of 110, then `tower.tower_top_flange`
- 6 x `cable_rack_rail` (tower-8), nearest way [0.0, 0.0, 1.0], stopped by `cable_rack_bolt_nut` (6), `cable_rack_rail` (6), `cable_rack_bolt` (6), `tower_shell` (4); it comes furthest along [0.0, 0.0, -1.0]: 2368.3 mm of its own length of 2431, then `tower.cable_rack_bolt_nut`
- 4 x `floor_rod_fork` (t3-4), nearest way [-0.03, -0.1, 0.99], stopped by `tower_flange_3_lower` (4), `floor_rod_eye` (2); it comes furthest along [-0.03, -0.1, 0.99]: 42.5 mm of its own length of 238, then `tower.tower_flange_3_lower`
- 4 x `floor_rod_fork_front` (t3-4), nearest way [-0.03, 0.1, 0.99], stopped by `tower_flange_3_lower` (4); it comes furthest along [-0.03, 0.1, 0.99]: 42.5 mm of its own length of 238, then `tower.tower_flange_3_lower`
- 4 x `floor_hanger_front` (t3-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_flange_3_lower` (4); it comes furthest along [-0.7, -0.72, 0.0]: 13.2 mm of its own length of 269, then `tower.tower_tread_plate_front`
- 4 x `tower_kick_plate` (t3-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_flange_3_lower` (4); it comes furthest along [0.0, 0.0, 1.0]: 951.8 mm of its own length of 110, then `tower.tower_flange_3_lower`
- 4 x `tower_kick_plate_front` (t3-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_flange_3_lower` (4); it comes furthest along [0.0, 0.0, 1.0]: 951.8 mm of its own length of 110, then `tower.tower_flange_3_lower`
- 4 x `floor_rod` (t3-4), nearest way [0.03, -0.1, 0.99], stopped by `tower_flange_3_lower` (4); it comes furthest along [0.03, -0.1, 0.99]: 221.9 mm of its own length of 5261, then `tower.tower_flange_3_lower`
- 4 x `floor_rod_front` (t3-4), nearest way [-0.12, 0.0, 0.99], stopped by `tower_flange_3_lower` (4); it comes furthest along [-0.12, 0.0, 0.99]: 221.9 mm of its own length of 5268, then `tower.tower_flange_3_lower`
- 4 x `floor_rod_eye` (t4-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_top_flange` (4); it comes furthest along [0.0, 0.0, -1.0]: 25.3 mm of its own length of 98, then `tower.floor_rod_fork`
- 4 x `floor_rod_fork` (t4-4), nearest way [-0.02, -0.09, 1.0], stopped by `tower_top_flange` (4); it comes furthest along [-0.02, -0.09, 1.0]: 42.5 mm of its own length of 238, then `tower.tower_top_flange`
- 4 x `floor_rod_fork_front` (t4-4), nearest way [-0.02, 0.09, 1.0], stopped by `tower_top_flange` (4), `floor_rod_eye_front` (2); it comes furthest along [-0.02, 0.09, 1.0]: 42.5 mm of its own length of 238, then `tower.tower_top_flange`
- 4 x `tower_kick_plate` (t4-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_top_flange` (4); it comes furthest along [0.0, 0.0, 1.0]: 2085.9 mm of its own length of 110, then `tower.tower_top_flange`
- 4 x `floor_rod` (t4-4), nearest way [0.02, -0.09, 1.0], stopped by `tower_top_flange` (4); it comes furthest along [0.02, -0.09, 1.0]: 221.9 mm of its own length of 4472, then `tower.tower_top_flange`
- 4 x `floor_rod_front` (t4-4), nearest way [-0.1, 0.02, 0.99], stopped by `tower_top_flange` (4); it comes furthest along [-0.1, 0.02, 0.99]: 221.6 mm of its own length of 4478, then `tower.tower_top_flange`
- 3 x `floor_rod_coupler` (t3-4), nearest way [0.12, 0.0, 0.99], stopped by `tower_flange_3_lower` (3), `floor_rod_coupler` (1); it comes furthest along [0.12, 0.0, 0.99]: 2999.6 mm of its own length of 150, then ``
- 3 x `air_duct_hanger` (tower-8), nearest way [1.0, -0.08, -0.0], stopped by `air_duct_length_1` (2), `air_duct` (1), `tower_stud_1` (1), `tower_joint_coat_1_above` (1); it comes furthest along [0.0, 0.0, 1.0]: 2.9 mm of its own length of 125, then `tower.flange_bore_bolt`
- 2 x `tower_tread_plate` (t2-4), nearest way [0.0, 1.0, 0.0], stopped by `tower_shell` (2); it comes furthest along [0.0, 1.0, 0.0]: 54.6 mm of its own length of 375, then `tower.tower_shell`
- 2 x `floor_rod_coupler_front` (t3-4), nearest way [-0.12, 0.0, 0.99], stopped by `tower_flange_3_lower` (2); it comes furthest along [-0.12, 0.0, 0.99]: 2999.6 mm of its own length of 150, then ``
- 2 x `floor_rod_eye_front` (t4-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_top_flange` (2); it comes furthest along [0.0, 0.0, -1.0]: 24.2 mm of its own length of 98, then `tower.floor_rod_fork_front`
- 2 x `tower_tread_plate_top_front` (t4-4), nearest way [0.0, 1.0, 0.0], stopped by `tower_shell_window_2` (2); it comes furthest along [0.0, 1.0, 0.0]: 48.3 mm of its own length of 662, then `tower.tower_shell_window_2`
- 2 x `floor_hanger_front` (t4-4), nearest way [0.0, 0.0, 1.0], stopped by `tower_top_flange` (2); it comes furthest along [0.0, 0.0, -1.0]: 2075.7 mm of its own length of 2098, then `tower.tower_tread_plate_top_front`
- 2 x `lift_door_window` (tower-8), nearest way [0.0, 0.0, 1.0], stopped by `tower_tread_plate_top` (2), `lift_door_frame` (2); it comes furthest along [-0.16, -0.99, 0.0]: 774.9 mm of its own length of 66, then `tower.lift_back_panel`
- 2 x `lift_door_frame` (tower-8), nearest way [0.0, 0.0, 1.0], stopped by `tower_tread_plate_top` (2); it comes furthest along [0.0, 0.0, 1.0]: 2999.6 mm of its own length of 2070, then ``
- 2 x `air_duct_length_1` (tower-8), nearest way [0.95, 0.31, -0.02], stopped by `tower_flange_2_upper` (1), `tower_weld_outside` (1), `condensation_gutter_1` (1), `tower_flange_2_lower` (1); it comes furthest along [1.0, -0.1, -0.02]: 2999.6 mm of its own length of 206, then ``
- 1 x `cable_rack_bracket` (t2-4), nearest way [-0.91, -0.42, 0.02], stopped by `tower_shell` (1); it comes furthest along [0.0, 0.0, -1.0]: 1957.8 mm of its own length of 104, then `tower.cable_rack_bracket`
- 1 x `tower_kick_plate` (t3-3), nearest way [0.0, 0.0, 1.0], stopped by `tower_shell` (1); it comes furthest along [0.0, 0.0, 1.0]: 1793.0 mm of its own length of 110, then `tower.tower_shell`
- 1 x `first_aid` (t3-4), nearest way [-0.99, -0.1, 0.0], stopped by `tower_shell_window_1` (1); it comes furthest along [-1.0, 0.0, 0.0]: 639.8 mm of its own length of 272, then `tower.tower_shell_window_1`
- 1 x `aux_tray_bracket` (t3-4), nearest way [-0.62, -0.79, 0.02], stopped by `tower_shell_window_1` (1); it comes furthest along [-0.01, -0.01, -1.0]: 1756.0 mm of its own length of 46, then `tower.aux_tray_bracket`
- 1 x `cable_rack_bracket` (t3-4), nearest way [-0.91, -0.42, 0.02], stopped by `tower_shell_window_1` (1); it comes furthest along [0.0, 0.0, -1.0]: 2557.6 mm of its own length of 102, then `tower.cable_rack_bracket`
- 1 x `tower_tread_plate_front` (t3-4), nearest way [0.0, 1.0, 0.0], stopped by `tower_shell_window_1` (1); it comes furthest along [0.0, 1.0, 0.0]: 50.5 mm of its own length of 719, then `tower.tower_shell_window_1`
- 1 x `tower_cross_beam` (t3-4), nearest way [0.0, 1.0, 0.0], stopped by `tower_shell_window_1` (1); it comes furthest along [0.0, 0.0, -1.0]: 2999.6 mm of its own length of 160, then ``
- 1 x `tower_floor_beam_front` (t4-4), nearest way [1.0, 0.0, 0.0], stopped by `tower_shell_window_2` (1); it comes furthest along [0.0, 0.0, -1.0]: 2999.6 mm of its own length of 160, then ``
- 1 x `tower_stud_3` (tower-7), nearest way [0.26, -0.97, 0.0], stopped by `tower_weld_inside_window_1` (1), `tower_flange_3_lower` (1), `tower_weld_outside_window_1` (1), `tower_flange_3_upper` (1); it comes furthest along [0.0, 0.0, -1.0]: 966.1 mm of its own length of 479, then `tower.tower_kick_plate`
- 1 x `air_duct_strut` (tower-8), nearest way [-0.1, -1.0, 0.0], stopped by `air_duct` (1), `tower_shell` (1); it comes furthest along [-0.02, 0.0, -1.0]: 1550.5 mm of its own length of 100, then `tower.condensation_gutter_0`
- 1 x `air_duct` (tower-8), nearest way [-0.02, 0.0, -1.0], stopped by `tower_tread_plate` (1), `air_duct` (1), `air_duct_strut` (1), `air_duct_collar` (1); it comes furthest along [1.0, -0.1, -0.02]: 2999.6 mm of its own length of 206, then ``

## cooling: 15 pieces, 9 kinds; 0 finished bodies

- 4 x `fire_selector_valve` (nac-8), nearest way [0.0, 0.0, 1.0], stopped by `fire_selector_drive` (4); it comes furthest along [0.0, 0.0, 1.0]: 0.4 mm of its own length of 6, then `cooling.fire_selector_drive`
- 2 x `duct_flange_460x500` (nac-8), nearest way [0.0, 0.0, 1.0], stopped by `intake_duct_shell` (2); it comes furthest along [0.0, 1.0, 0.0]: 223.8 mm of its own length of 30, then `cooling.duct_flange_460x500`
- 2 x `cool_flange_76` (nac-8), nearest way [0.0, 0.0, 1.0], stopped by `transformer_cold` (1), `cool_flange_bolt_m16x109` (1), `electrical.oil_bearer_b` (1), `cover.joint_sealant` (1); it comes furthest along [0.0, 0.0, -1.0]: 46.1 mm of its own length of 44, then `cooling.cool_flange_76`
- 2 x `converter_pipe_foot` (nac-8), nearest way [0.0, 0.0, 1.0], stopped by `cool_strut_foot` (2), `cool_strut_bolt` (2), `cool_strut_186` (2), `axial_casing` (1); it comes furthest along [0.0, 0.0, -1.0]: 1.8 mm of its own length of 8, then `cooling.skid_beam_y`
- 1 x `cabin_fan_plate` (air-1), nearest way [1.0, 0.0, 0.0], stopped by `dry_panel_right` (1); it comes furthest along [1.0, 0.0, 0.0]: 89.4 mm of its own length of 107, then `cooling.dry_panel_right`
- 1 x `converter_cold` (nac-8), nearest way [1.0, 0.0, 0.0], stopped by `skid_beam_y` (1), `skid_water_hot` (1); it comes furthest along [1.0, 0.0, 0.0]: 143.2 mm of its own length of 394, then `cooling.skid_water_hot`
- 1 x `transformer_cold` (nac-8), nearest way [0.0, 1.0, 0.0], stopped by `skid_flow_meter` (1), `yaw.stair_rail` (1), `cool_clamp_76` (1), `expansion_tank` (1); it comes furthest along [-0.99, -0.0, 0.1]: 783.3 mm of its own length of 582, then `electrical.tank`
- 1 x `leg_conduit_port` (nac-10), nearest way [0.0, 0.0, 1.0], stopped by `cool_clip_20` (1); it comes furthest along [0.0, 0.0, 1.0]: 2.6 mm of its own length of 6612, then `cooling.cool_clip_20`
- 1 x `leg_conduit_starboard` (nac-10), nearest way [0.0, 0.0, 1.0], stopped by `cool_clip_20` (1); it comes furthest along [0.0, 0.0, 1.0]: 2.6 mm of its own length of 6612, then `cooling.cool_clip_20`

## genrotor: 14 pieces, 4 kinds; 0 finished bodies

- 4 x `brake_disc_washer` (gen-6), nearest way [0.1, -0.29, 0.95], stopped by `brake_disc_bolt` (4); it comes furthest along [-0.99, 0.0, 0.1]: 48.0 mm of its own length of 8, then `genrotor.rim_segment`
- 4 x `brake_joint_bolt` (gen-6), nearest way [0.99, 0.0, -0.1], stopped by `stator.lock_housing` (4); it comes furthest along [-0.99, 0.0, 0.1]: 47.2 mm of its own length of 133, then `stator.end_lashing`
- 3 x `brake_disc_segment_x` (gen-6), nearest way [-0.1, 0.0, -0.99], stopped by `brake_joint_bolt` (2), `brake_disc_washer` (2), `brake_disc_bolt` (2); it comes furthest along [0.1, 0.0, 0.99]: 2.9 mm of its own length of 1059, then `genrotor.brake_joint_bolt`
- 3 x `brake_disc_segment` (gen-6), nearest way [0.09, 0.5, 0.86], stopped by `brake_joint_bolt` (2), `brake_disc_washer` (2), `brake_disc_bolt` (2); it comes furthest along [-0.05, 0.87, -0.5]: 2.9 mm of its own length of 2615, then `genrotor.brake_joint_bolt`

## hub: 12 pieces, 4 kinds; 0 finished bodies

- 3 x `pitch_web_plate_1` (hub-3), nearest way [0.03, 0.0, 1.0], stopped by `hub_casting` (3), `hub_lifting_lug` (3); it comes furthest along [0.03, 0.0, 1.0]: 34.1 mm of its own length of 30, then `hub.hub_casting`. **a bolt rises 50 to 55 mm, then the casting; it is 108 long. Studs in the lugs with the nut on top, or lugs further from the wall**
- 3 x `pitch_web_plate_2` (hub-3), nearest way [-1.0, 0.0, 0.03], stopped by `pitch_drive_flange` (3), `hub_casting` (3), `pitch_gear_shaft` (3), `pitch_gear_stage_1` (3); it comes furthest along [-1.0, 0.0, 0.03]: 4.0 mm of its own length of 2865, then `hub.pitch_web_bolt`. **a bolt rises 50 to 55 mm, then the casting; it is 108 long. Studs in the lugs with the nut on top, or lugs further from the wall**
- 3 x `pitch_web_plate_3` (hub-3), nearest way [0.03, 0.0, 1.0], stopped by `hub_casting` (3), `hub_lifting_lug` (3); it comes furthest along [-1.0, 0.0, 0.03]: 158.9 mm of its own length of 2871, then `hub.hub_casting`. **a bolt rises 50 to 55 mm, then the casting; it is 108 long. Studs in the lugs with the nut on top, or lugs further from the wall**
- 3 x `pitch_web_washer` (hub-3), nearest way [-0.91, -0.42, 0.03], stopped by `pitch_web_bolt` (3); it comes furthest along [-0.03, 0.0, -1.0]: 31.9 mm of its own length of 5, then `hub.hub_web_lug`

## stator: 2 pieces, 1 kinds; 0 finished bodies

- 2 x `seal_carrier` (nac-11b), nearest way [0.1, 0.0, 0.99], stopped by `seal_arm_bolt` (2), `speed_sensor` (1), `cover.lift_front_seal` (1), `lock_housing` (1); it comes furthest along [-0.99, 0.0, 0.1]: 2.2 mm of its own length of 75, then `stator.speed_sensor`

## electrical: 1 pieces, 1 kinds; 0 finished bodies

- 1 x `conv_roof_ring` (nac-8), nearest way [0.0, 0.0, 1.0], stopped by `dist_roof` (1); it comes furthest along [0.0, -1.0, 0.0]: 126.0 mm of its own length of 60, then `electrical.dist_frame`

## cover: 1 pieces, 1 kinds; 0 finished bodies

- 1 x `front_lip_cut` (nac-11b), nearest way [0.0, 0.0, -1.0], stopped by `lift_front_lip_bolt` (1); it comes furthest along [0.0, 1.0, 0.0]: 2.9 mm of its own length of 1271, then `cover.lift_front_lip_bolt`
