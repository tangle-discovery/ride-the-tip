# Parts list, totals

Written by `python crew/parts_list.py` from the last whole build of each module (the newest 01:24 UTC; modules with a build of their own: bearing, blade, cooling, cover, deck, electrical, genrotor, hub, stator, tower, transition, yaw); the rows are in `PARTS.csv`. Pieces are closed solids, copies counted, three blades.
Mass is volume of the mesh times density. It is calculated, and it is only as good as the wall thicknesses, many of which are assumed.

| subsystem | kinds | pieces | mass, t | heaviest | main size published / computed / assumed, kinds |
|---|---|---|---|---|---|
| hub | 490 | 20,256 | 226.4 | hub_casting 108.0 t, pitch_ring_moving 32.7 t, pitch_ring_fixed 25.2 t | 0 / 11 / 479 |
| blade | 811 | 11,514 | 218.6 | shell_ss 33.3 t, shell_ps 33.1 t, inner_skin_aft_ps 14.5 t | 278 / 15 / 518 |
| bearing | 388 | 4,826 | 98.1 | main_shaft 50.7 t, nose 13.5 t, srb_outer 3.6 t | 1 / 1 / 386 |
| genrotor | 261 | 26,278 | 167.4 | rim_segment 23.4 t, disc_plate 17.9 t, rim_segment_b 11.7 t | 1 / 8 / 252 |
| stator | 251 | 51,257 | 307.5 | lam_packet 145.5 t, coil_copper 59.0 t, stator_disc 31.5 t | 3 / 0 / 248 |
| yaw | 532 | 14,484 | 151.7 | bedplate 57.7 t, yaw_ring_fixed 9.9 t, yaw_ring_moving 7.6 t | 0 / 25 / 507 |
| electrical | 677 | 14,811 | 41.0 | hv_disc 5.5 t, core_packet_4 3.1 t, lv_winding 2.8 t | 0 / 17 / 660 |
| cooling | 615 | 13,692 | 19.6 | cooler_leg 1.1 t, cooler_post 0.8 t, fire_bottle 0.8 t | 0 / 9 / 606 |
| deck | 689 | 8,044 | 21.3 | crane_beam 1.1 t, floor_grating_4 0.8 t, floor_plate_5 0.8 t | 0 / 6 / 683 |
| cover | 571 | 23,920 | 38.4 | lift_panel_inner_skin 2.3 t, lift_panel_outer_skin 2.1 t, panel_inner_skin 2.0 t | 0 / 0 / 571 |
| tower | 637 | 26,127 | 1,119.0 | tower_shell 593.9 t, tower_shell_window_2 138.1 t, tower_shell_window_0 129.3 t | 0 / 11 / 626 |
| transition | 732 | 19,623 | 3,505.5 | scour_filter 992.4 t, scour_stone_4 314.7 t, scour_stone_2 215.1 t | 1 / 35 / 696 |
| **all** | **6654** | **234,832** | **5,914** | | 284 / 138 / 6232 |

## To look at

- slip_socket: mesh not closed: mass unsure
- pair_jumper: mesh not closed: mass unsure
