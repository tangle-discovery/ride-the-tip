# The solids, for a CAD program

Millimetres. Axes of the world: sea level, tower axis, x downwind, z up. So all files fit together when they are opened in one assembly.
Each kind of part is in a file once, with name and colour; its copies are references. `gunzip` the files that end in `.gz`.

**Which machine is this?** Every file carries the marks of the drawing programs it was made with (`NAME.json`, "marks"). `python crew/one_machine.py` says whether they are those of the newest commit, and whether pictures, page and parts list are too.

**What was checked?** The files were written by Open CASCADE and opened by truck, a CAD kernel written in Rust that shares no code with it. 144 parts of 12 files were chosen; of 114 it measured volume and box as in `crew/PARTS.csv`, 4 differ, 26 it could not turn into closed triangles, which says nothing about them (bearing.srb_outer, bearing.carb_outer, blade.shell_ss, blade.shell_ps, blade.inner_skin_aft_ps, blade.inner_skin_forward_ss, blade.inner_skin_aft_ss, blade.core_board_aft_ss_38, blade.core_board_aft_ps_53, blade.core_board_forward_ps_25, cooling.fire_bottle, cover.ustar_roof_rail_post_cut, cover.lift_hatch_lamp_lens, deck.portal_post, deck.portal_post_b, deck.portal_post_c, deck.portal_post_d, deck.crane_buffer, electrical.hv_connector, hub.hub_casting, hub.pitch_ring_fixed, stator.lock_bushing, tower.tower_nut_2_top, yaw.bedplate, yaw.yaw_ring_moving, yaw.back_tray_transit); of these Open CASCADE itself measured 26 as in the list; on 0 truck was wrong itself, shown by a sum on paper (`step/by_hand.json`). NOT PASSED: blade, cooling, deck, hub, transition. Nobody has looked at the files in a CAD program with a screen. Again: `python step/check.py`.

**Why five of the twelve files did not pass.** None failed because of a part that was found wrong. The check asks that truck itself reads at least two thirds of the chosen parts and that no part differs.

- Blade: truck read 4 of 12, too few. Deck: 7 of 12, too few. Every part it did read agrees, and Open CASCADE measured the others as in the list.
- Cooling, hub and transition: truck measured four parts differently. Open CASCADE then calculated their exact volume from these files, and each time it is the parts list that is right:

| part | truck, dm3 | parts list, dm3 | exact, Open CASCADE, dm3 | on paper, dm3 |
|---|---|---|---|---|
| cooling, `axial_wheel` | 2.343 | 2.416 | 2.418 | |
| hub, `pitch_ring_moving` | 1,425 | 1,390 | 1,389.7 | |
| hub, `spinner_rear_panel_1` | 165.5 | 188.2 | 188.2 | 188.3 |
| transition, `platform_rim` | 7.727 | 8.499 | 8.491 | 8.51 before its bolt holes |

Open CASCADE also wrote the files, so its word is not independent; the two sums on paper are (a shell of radii 5190 and 5150 over 59.8 degrees, 873 long, less two holes of 40; a channel of 4,320 mm2 along 14.9 degrees at radius 7,578). Why truck goes wrong on these four is not known. The check was not changed, so it still says NOT PASSED.

To keep the repository small some kinds of part are left out here: first those that need many bytes for little mass, such as stickers, paint marks, thin cables, films and gratings. The complete files: `./make.sh step` writes them to `build/step/` (it draws the machine first, see `REMAKE.md`), and `CREW_DIR=$PWD/build python crew/export.py whole` joins them into one.

| file | MB | MB unpacked | kinds inside | left out | copies inside | left out | share of the mass inside | largest part left out | build of | drawn |
|---|---|---|---|---|---|---|---|---|---|---|
| hub.step.gz | 11.8 | 57.9 | 383 | 107 | 12,588 | 1,998 | 99.9 % | spinner_joint_seal_3, 7.0 m long | 01:17 | 01:36 |
| blade.step.gz | 25.8 | 139.6 | 649 | 162 | 8,822 | 2,617 | 99.8 % | lightning_cable_root, 12.5 m long | 01:14 | 01:31 |
| bearing.step.gz | 7.0 | 39.4 | 221 | 167 | 1,949 | 1,208 | 99.8 % | station_signal_cable, 6.1 m long | 01:12 | 01:30 |
| genrotor.step.gz | 16.2 | 100.8 | 126 | 135 | 7,584 | 6,030 | 99.5 % | spinner_seal_strip, 14.7 m long | 01:12 | 01:32 |
| stator.step.gz | 7.8 | 49.1 | 68 | 183 | 4,718 | 4,872 | 87.9 % | cover_strip, 15.7 m long | 01:11 | 01:30 |
| yaw.step.gz | 8.4 | 44.8 | 331 | 201 | 6,380 | 1,476 | 99.2 % | back_tray_cable_grey, 9.4 m long | 01:21 | 01:30 |
| electrical.step.gz | 5.5 | 31.6 | 489 | 188 | 4,413 | 2,561 | 99.7 % | wire_clip_flap_port, 11.6 m long | 01:11 | 01:30 |
| cooling.step.gz | 5.0 | 29.8 | 451 | 164 | 8,557 | 1,755 | 99.1 % | fire_manifold, 1.6 m long | 01:11 | 01:30 |
| deck.step.gz | 6.5 | 38.7 | 434 | 255 | 3,457 | 953 | 89.3 % | floor_grating_4, 14.0 m long | 01:18 | 01:30 |
| cover.step.gz | 15.1 | 83.8 | 187 | 384 | 4,472 | 12,111 | 63.2 % | joint_sealant, 19.1 m long | 01:18 | 01:30 |
| tower.step.gz | 9.1 | 56.9 | 202 | 435 | 6,399 | 13,145 | 96.2 % | tower_floor_beam, 126.6 m long | 01:20 | 01:32 |
| transition.step.gz | 6.0 | 36.0 | 290 | 442 | 6,246 | 5,519 | 99.6 % | electrode_cable_outer, 29.6 m long | 01:24 | 01:30 |
| machine.step.gz | 37.4 | 211.9 | 433 | 6221 | 8,125 | 121,705 | | parts under 1 m are all left out | all of the above | 01:40 |

Length means the diagonal of the box around a part. Times are UTC, 25 December 2026. A copy may hold more than one solid, so the parts list counts more pieces than there are copies.
