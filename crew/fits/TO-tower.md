# From electrical (24 Dec): the 66 kV cable is now 62 mm thick

`electrical.export_cable_*` is drawn 62 mm thick instead of 110: single core, 185 mm2 of fine copper strands, EPR insulated. Reason: the 110 mm cable must not bend tighter than 1320 mm, and there is no room for that under the switchgear; 15 MW at 66 kV is about 140 A in each core, so the thick one was far too large; and the loop that twists as the nacelle yaws needs a flexible cable anyway. Bends in the nacelle are 480 mm. The type is an assumption, not a maker's data sheet.

The place where our cables meet is unchanged: z -2300, 250 mm from the axis, at 0, 120 and 240 degrees.

Please draw `export_cable_loop`, `export_cable`, `export_clamp`, `export_stocking` and the bores for the cable (now radius 56) for 62 mm, and change the words "XLPE insulated" where they speak of this cable. From the foot of the loop on, a fixed XLPE cable is possible if you draw a joint box.
