# What the machine in the pictures weighs

Written by `python run/mass.py` from the solids (volume x density x fill; how, is said in that file). Nothing here has been built, so nothing here was put on a scale.
Published: `IEA-15-240-RWT_tabular.xlsx`, commit 28ae083. The modules were built between 2026-12-24 10:04 and 2026-12-24 10:31 UTC.

## Top of the tower, part by part, worst difference first

| part | drawn, t | published, t | difference | why |
|---|---|---|---|---|
| hub | 239 | 69 | +170 | Like with like: the published row holds shell, pitch system and spinner too. See the next table. |
| stator | 330 | 238 | +92 | 17 t of it are a fault of the weighing, tape weighed as copper (see below). Meant: the slots are full of copper, 59 t, because the coil of the published optimiser would run at 500 degrees (analysis/generator/thermal.py). |
| bedplate, floors, crane, yaw system | 169 | 119 | +49 | The published figure holds 48.7 t for a platform: a square cast plate 13 m wide and 40 mm thick, a rule of thumb. It has no crane. Ours: frame and yaw system 144 t, floors, crane and stairs 25 t |
| generator rotor with brake disc | 191 | 155 | +36 | Real and meant: the boxed drum of analysis/generator (the published drum is softer than the pull of its magnets) adds about 14 t, and the brake ring is thicker |
| cooling | 35 | 9 | +26 | Extra: pipes, skids, coolers and fire bottles are drawn; the published figure is a rule of thumb. |
| cover | 43 | 21 | +23 | Extra: ribs, flanges, hatches, lift-off roof and its hoist are drawn; the published figure is a box of 20 mm glass laminate |
| shaft and main bearings with nose | 98 | 88 | +10 | Real and meant: the shaft is 3.2 m wide with a 200 mm wall, made so after our fatigue sum (analysis/shaft), in which the published wall lasts long on one fatigue curve and less than a year on others; 51 t against 15.7. Three quarters of the two published bearing rows is housing (the tool multiplies the bearing by 3.96); here the shaft itself is the housing |
| transformer, converters, cables | 46 | 43 | +3 | Drawn piece by piece |

## The hub, like with like

Drawn: the hub alone, weighed from the solids of 2026-12-24 13:15 UTC, 222 t. The row above and every load in `run/` still use 239 t, the hub of 2026-12-24 10:19 UTC.
Published: one figure, 69.0 t (`Hub_System`). The source of the tool that made it (WISDEM, `drivetrainse/hub.py`) adds shell, pitch system and spinner; no other row holds any of the three. The split is ours, worked out from the published weight and inertia together with that source: computed, not published.

| | drawn, t | published, t (split: computed) | |
|---|---|---|---|
| shell: casting, ribs, studs, cover, ladders | 118 | about 22 | The tool sizes the shell for the torque alone, which gives about 13 mm of cast iron on a ball of 7.9 m. It checks no blade bending, no openings, no casting limit. Our wall is 70 mm, and unless `cad/params.py` names a strength sum for hub_wall it is assumed: **neither figure is a design**. For the owner of `crew/hub.py`: compute the wall, then set it |
| pitch system: bearings 61, stiffening plates 19, drives, brakes, locks, bolts 14 | 94 | about 45 | The tool takes a share of the blades' weight and of the bending at the blade root. It names no parts, so whether it means the stiffening plates cannot be told |
| spinner | 10 | 1 to 4 | The tool: a ball skin of 2 to 10 mm and ten brackets. Ours: sandwich panels, rings, stringers, collars |
| together | 222 | 69 | |

Hub parts whose mesh does not close: none in this build.

## The moving groups

| | drawn | published | |
|---|---|---|---|
| hub about the shaft, million kg m2 | 3.48 | 0.97 | +259 % |
| generator rotor and shaft about the shaft, million kg m2 | 4.70 | 1.84 | +156 % |
| rotor and nacelle together, t | 1373 | 948 | +45 % |
| transition piece and pile, sea bed to 15 m, t | 695 | 561 | +24 % |
| nacelle without rotor, about the yaw axis, million kg m2 | 40.8 | 32.9 | +24 % |
| tower with everything in it, from 15 m up, t | 1023 | 853 | +20 % |
| everything that turns, about the shaft, million kg m2 | 390 | 352 | +11 % |
| one blade, t | 73.9 | 68.5 | +8 % |
| one blade about the shaft, million kg m2 | 124 | 117 | +6 % |
| pile in the sea bed, t | 610 | 649 | -6 % |
| one blade, weight x arm from the shaft, million kg m | 2.26 | 2.16 | +5 % |

Centre of rotor and nacelle: -7.18 m from the tower axis towards the wind (published -7.32), 4.88 m over the tower top (4.60). Centre of the hub group on the shaft: -0.12 m from the rotor apex.
What turns: hub 239 t, generator rotor 191 t, shaft and inner rings 68 t, blades 3 x 73.9 t. The roller cages (about 1 t) are counted with the nacelle.
The published pile and tower carry 7 % on top of their steel for what is not drawn there; ours has the things themselves instead. That is why the bare pile in the sea bed is 6 % lighter here: no fault.

## Faults in the drawing, for their owners

Weights in the core are as drawn, these included. 27 t of that sits on top of the tower. Together the lines below are about 45 t too much. The expected weights are our judgement (assumed).

| part | file | drawn, t | expected, t | what is wrong |
|---|---|---|---|---|
| lift_panel_outer_skin | `crew/cover.py` | 14.2 by its mesh | 2.1 | **the mesh does not close, so its weight is not known**; what `crew/parts_list.py` prints for it means nothing. Used here: its surface x 7 mm, the wall its builder draws |
| coil_tape, 230 of them | `crew/stator.py` | 21.5 | 4.6 | mica tape and resin weighed as copper (material copper_insulated, 8900). |
| power_box, 1 of them | `crew/transition.py` | 10.0 | 1.5 | socket box, drawn as a full block of steel |
| fire_bottle, 11 of them | `crew/cooling.py` | 4.9 | 1.0 | gas bottle, drawn full of steel |
| dehumidifier, 1 of them | `crew/transition.py` | 3.6 | 0.3 | cabinet, full block of steel |
| dehumidifier, 1 of them | `crew/tower.py` | 2.7 | 0.3 | cabinet, full block of steel |
| tool_chest, 1 of them | `crew/transition.py` | 2.8 | 0.6 | chest with drawers, full block of steel |
| ups_body, 1 of them | `crew/tower.py` | 2.8 | 0.9 | battery cabinet, full block of steel |
| conservator, 1 of them | `crew/electrical.py` | 1.9 | 0.3 | oil vessel of the transformer, drawn full of steel |
| glycol_drum, 1 of them | `crew/cooling.py` | 1.7 | 0.2 | drum of glycol, drawn full of steel |
| lift_stowage_box, 1 of them | `crew/cover.py` | 1.6 | 0.2 | box, full block of steel |
| expansion_tank, 4 of them | `crew/cooling.py` | 1.2 | 0.2 | tank, full block of steel |
| lift_radome, 1 of them | `crew/cover.py` | 0.7 | 0.0 | plastic dome of the radar, weighed as steel |
| hpu_accumulator, 3 of them | `crew/yaw.py` | 0.7 | 0.3 | pressure vessel, drawn full of steel |
| scour_stone_1 to 6 | `crew/transition.py` | 6.8 | 139 | rock weighed as foam (130 kg/m3). Lies on the sea bed, so the machine does not feel it |
| cap planks, blade | `crew/blade.py` | | | the carbon ends 7 m before the tip and flapwise stiffness between 5 and 31 m is down to 0.81 of the published one (table below): the cap or the skins are drawn thinner there than the published layup |

## Blade, metre by metre

Stiffness from the cut layers x published modulus. Twisting stiffness: published, not computed.

| from the root, m | kg/m drawn | published | flapwise stiffness, drawn / published | edgewise |
|---|---|---|---|---|
| 0 | 7078 | 3189 | 1.34 | 1.34 |
| 2 | 2880 | 2848 | 0.98 | 0.99 |
| 7 | 2068 | 2126 | 0.89 | 0.92 |
| 14 | 1354 | 1375 | 0.83 | 0.93 |
| 21 | 763 | 758 | 0.82 | 0.94 |
| 29 | 553 | 539 | 0.84 | 0.98 |
| 38 | 513 | 482 | 0.91 | 1.00 |
| 48 | 481 | 451 | 0.96 | 0.99 |
| 60 | 413 | 401 | 0.94 | 0.91 |
| 72 | 334 | 317 | 0.94 | 0.92 |
| 84 | 235 | 222 | 0.90 | 1.07 |
| 96 | 123 | 112 | 0.85 | 1.17 |
| 105 | 66 | 53 | 0.63 | 1.19 |
| 112 | 29 | 27 | 0.22 | 1.05 |

The first metre holds the steel studs, inserts and sleeves: real, and not in the published table. Near the tip edge strips, serrations, receptors and paint add a fifth: real extras.
Centre line of the weight, measured from the pitch axis (x towards the side the blade bends to, y towards the trailing edge), m: at 10 m +0.21, +0.17; at 30 m +0.39, +0.90; at 50 m +0.21, +0.77; at 70 m -0.45, +0.51; at 90 m -1.64, +0.24; at 110 m -3.28, +0.18. The core puts the weight on the line where the lift acts.

## Tower and pile, metre by metre

| height over the sea, m | kg/m drawn | published | stiffness, drawn / published |
|---|---|---|---|
| -75 | 13571 | 14430 | 1.00 |
| -30 | 14524 | 14430 | 1.00 |
| -25 | 13886 | 13939 | 1.00 |
| -20 | 13413 | 13436 | 1.00 |
| -15 | 12964 | 12922 | 1.00 |
| -10 | 15451 | 12400 | 1.00 |
| -5 | 15039 | 11880 | 1.00 |
| 0 | 17654 | 11363 | 1.04 |
| 5 | 17602 | 11029 | 1.04 |
| 10 | 18516 | 10721 | 1.02 |
| 15 | 14341 | 10315 | 1.01 |
| 28 | 9928 | 9488 | 1.00 |
| 41 | 9661 | 8547 | 1.01 |
| 54 | 8029 | 7686 | 0.99 |
| 67 | 7672 | 6813 | 1.01 |
| 80 | 5785 | 5907 | 0.99 |
| 93 | 5688 | 5082 | 0.99 |
| 106 | 4849 | 4283 | 1.02 |
| 119 | 4609 | 3625 | 1.00 |
| 132 | 8496 | 4097 | 1.01 |

The top 12 m hold the swinging damper (31 t of steel plates). The core carries it as dead weight; what it would take out of the tower's swing is not counted.
Between -10 and 15 m: flanges, platforms, boat landing, cable tubes, growth. Those are real extras.
