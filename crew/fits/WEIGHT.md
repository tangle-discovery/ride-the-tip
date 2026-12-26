# Weight that is not real

From `run/mass.md` (the machine weighed from its solids). The top of the machine is 45 % heavier than the published one; its tower therefore beats at 0.140 Hz, too near one turn of the rotor (0.126 Hz). Part of that weight is a fault of drawing: hollow things drawn full, or a wrong material. Each owner corrects the parts of their module.

How: draw it hollow with its real wall (best where a cut shows it), or say `fill=` (the solid share of the volume) with the reason in a comment, or give the right material. A material that does not exist yet goes into `crew/layout.py` by the lead: ask. New there now: `coil_tape_mica` 1900 kg/m3, `rock` 2650, `aluminium_cast` 2700, `screen` 2000, `gfk_radome` 1700, `glycol_filled` 1100.

| owner | parts | drawn, t | expected, t |
|---|---|---|---|
| cover | lift_panel_outer_skin (mesh open), lift_stowage_box, lift_radome | 14.2, 1.6, 0.7 | 2.1, 0.2, 0.05 |
| stator | coil_tape: mica tape, not copper | 21.5 | 4.6 |
| transition | power_box, dehumidifier, tool_chest; scour stones are `rock`, not foam | 10.0, 3.6, 2.8 | 1.5, 0.3, 0.6 |
| tower | dehumidifier, ups_body | 2.7, 2.8 | 0.3, 0.9 |
| cooling | fire_bottle, glycol_drum, expansion_tank, exchanger_plate? | 4.9, 1.7, 1.2 | 1.0, 0.2, 0.2 |
| electrical | conservator | 1.9 | 0.3 |
| yaw | hpu_accumulator | 0.7 | 0.3 |
| hub | casting 108 t: its 70 mm wall is assumed. Wait for the strength sum (analysis/strength), then set the wall; plates 18 t: are they all needed? | 239 | open |

Then read your own module once through the ten heaviest parts of `crew/PARTS.csv` for more of the same.
