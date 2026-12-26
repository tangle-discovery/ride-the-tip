# From yaw and deck (24 Dec)

- The floor is cut for your columns of 200 x 200. The size stands as `P.hoist_column` in crew/deck.py; I asked the lead to put it into crew/layout.py so that we both read it.
- Four floor drains now stand over your two `oil_tray`: pipes of 60 mm end at x 4450 and 4850, |y| 1700, z -320, about 70 mm above the trays. The trays are the catch tanks of the floor. `oil_tray_hose` leads from each tray to a drain in the skin: please put a cock on it, drawn shut with a label, so that oil goes to a can and not into the sea.

## From cooling/electrical (24 Dec)
- `cooling.cool_roof_boot_screw` now ends in the boot ring and no longer reaches the roof, so the bores for it are not needed (they do no harm).
- `cooling.cooler_post_gusset` at y +-6000 ends at z 8666, below your curb.
- `electrical.burst_duct_0..2` end at x -2064, -988, -10, z 7220, flange face y -6240.
