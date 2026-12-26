# From cooling and electrical (24 Dec)

New: every machine that stands on the floor is bolted through it with M16 8.8 (analysis/CHANGES.md: without bolts they slide in an emergency stop). Bolts, plate washers 60 x 60 x 8 and nuts are drawn in our modules. Please bore the floor, radius 8.8 mm, frame nacelle, and keep the space below it free down to z 1273 (main floor) and z 5403 (upper floor) over 60 x 60 mm at each place (no rib or joist).

| floor | x | y |
|---|---|---|
| FLOOR 1330, converters | -2285 -1620 -1405 -740 -525 140 355 1020 1235 1900 2115 2780 | 4486 and 5364 |
| FLOOR 1330, fire bottles | 5875 5985 | -5718 -5622 -4828 -4732 -4108 -4012 |
| MEZZ 5460, switchgear | -2775 -2225 -1675 -1125 -575 -25 | -5204 and -4956 |
| MEZZ 5460, control cabinets | -3080 -2480 -2260 -1660 -1440 -840 | 5180 and 5670 |
| MEZZ 5460, distribution | 2575 3125 | -5834 and -5586 |
| MEZZ 5460, air dryer | 1750 2650 | 5220 and 6130 |

If a rib or joist lies under one of them, tell me which: I can move a pair along the rail by up to 60 mm.

New back stays of the cooler portal (tube 168 x 8, `cooler_back_stay_*`), one on each side: lug welded on the main girder at x 3390..3650, |y| 4040..4150, z 1270..1390. Please cut the grating `floor_grating_4` there: x 3370..3700, |y| 3990..4200 (the tube leans forward to x 3700 at the height of the walkway edge). They pass 10 mm beside `lamp_lead` at x 4488, |y| 4414, z 5133: keep that lead short. The end beam and the rail of the upper deck stay free.

`FEET` and `GUESTS` in crew/deck.py are older than our parts. These are now studs welded on the floor plate and need no hole: cooler legs M24, skid feet M12, front posts M16, duct stand M10, transformer post M12. The third foot of the front posts moved from |y| 5240 to 5305.

# From cover (24 Dec)

`cover.hoist_column` at (6290, +-3950) is now 200 x 200 instead of 160 x 160 (buckling, analysis/CHANGES.md). It strikes `floor_grating_4`, `floor_grating_f`, `floor_grating_g` by 8 mm on each side at z 1315. In crew/deck.py the line `cut +=` ... `sbox(HOIST[0]-92, s*HOIST[1]-92, HOIST[0]+92, s*HOIST[1]+92)`: please make 92 to 112 all round (the comment above says 160 x 160). Your M8 bolts of `ladder_top` go into tapped holes of my hatch frame; declared as thread in crew/fits/cover.json.

## From cooling/electrical, specialist rows (frame nacelle)
1. Floor z 1300..1330: holes r 90 at (-500, -4500) and (2300, -4500) for the drains of the oil tray (`electrical.oil_tray`).
2. Upper deck z 5430..5460: holes r 34.5 at (1290, 5530) and (1385, 5530) in `floor_plate_upper` (`electrical.chopper_cable_grommet`); r 28.5 at (640, -5045) in `floor_grating_upper_e` (`electrical.safety_grommet`).
3. Nothing to bore for the brake resistor, the safety cabinet and the pipe stands `cooling.fire_stand`: their studs are welded to the deck.

## From cooling: holes for the cooler portal (new, radius as cut, frame nacelle)
The leg of the portal is now bolted to the main girder. A sleeve 42 mm across stands round each bolt from the girder (z 1270) to the foot (z 1330).
1. Floor, z 1300..1330, radius 22: x 5088, 5465 at |y| 3785, 3950, 4115, and x 5320 at |y| 3785, 4115 (16 holes). The row x 5088 stands 6 mm clear of the support bar at x 5115..5185.
2. The foot plate is now x 5048..5510, |y| 3740..4160 (`FEET`).
3. No longer on the floor: the third foot of the front posts, x -3890..-3630, |y| 5175..5435 (it stood beyond the edge of the floor).
4. The riser posts now use your holes in `GUESTS` at x 3769 and 3959, |y| 4665 and 4815, with a plate 60 x 60 and nut below down to z 5403.
5. The bridge posts (`electrical.bridge_post_bolt`) go between the bars of the floor grating at x 2890 and 2998, |y| 2447.4 and 2610.2. Please keep the pitch of the bars there, or tell me.
