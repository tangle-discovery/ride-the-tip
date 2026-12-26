## From cover (24 Dec)
1. `cooling.cooler_post_gusset` at the outer posts (x 5300, y +-6000, frame nacelle): the ribs are 170 high (z 8620..8790) and run into the curb of the roof opening and into the roof itself, which at y 6046, x 5490 has its inner side at z 8754 and the lower edge of the curb at about z 8735. Please keep these ribs below z 8720 (100 high) at y = +-6000. The other posts are free.
2. The bores for `cool_roof_boot_screw` are now in the roof: cover.py, `boots()`, copies the numbers of `risers()` (xr, sx, sy, the oval 228 x 143, eight screws from 22.5 degrees). If you move a boot, tell me or change those numbers.
3. Ribs and stringers of the cover now keep clear of the risers (x 4330..4850, |y| 4420..5140, above z 8900).
4. The opening of the roof round your posts is 230 x 170 mm; the curb has 214 x 154 inside.
# Bolt patterns of cooling and electrical (for whoever adds a bolt here)

A bolt goes into two pieces, or presses on them through nut and washer. Look with `python crew/fit.py about=cooling show=100` before a new kind is done.

| where | pattern | piece that takes the pull |
|---|---|---|
| floor or deck, heavy unit | `bolted(places on the floor, height of the foot)` in cooling.py, `base_bolt_*` in electrical.py: M16 through | plate 60 x 60 x 8 and nut below; hole from the deck builder |
| floor plate, light foot | stud welded on, `studnut(d, t)` and a bead `ring_at` / `weldring` in a countersink of the foot, radius d/2 + 3, 3.5 deep | the bead |
| grating, small foot | `gratebolt`, `duct_stand_bolt`, `cooler_step_stanchion_bolt`: between the bars | plate under two bars and nut |
| main girder | `cooler_leg_bolt`: sleeve from girder to foot, so that the floor carries nothing | thread 40 deep in the flange, hole from the yaw builder |
| foot wider than its beam | an ear (`cooler_beam_ear*`) or a seat (`front_arm_seat`) welded to the beam | nut, or thread at least one diameter deep |
| duct joint | `duct_bolts(frame, w, h, nut)`: head on the inner side of the flange | nut, or thread in the frame |
| thread in a neighbour | line in `DRILL` / `drills()`, radius of the thread = tapped | the drilled piece |

Traps met here: a foot whose holes lie outside the beam it stands on; a foot beyond the edge of the floor; a bolt head standing in an opening of the plinth; a name pattern in `DRILL` that also catches the bolt itself (`duct_flange_*` cut the head off `duct_flange_bolt`).
