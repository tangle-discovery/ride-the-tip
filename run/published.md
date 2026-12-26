# Beside published figures, and beside a real wind turbine

Written by `node run/published.mjs gather` (`run/run.sh` calls it). Nothing here has been built.

## Beside a turbine that was built and measured

NASA/DOE MOD-0, 38 m, 100 kW, Ohio 1978-79. The same core with that machine put in, nothing tuned. It is far smaller than ours, stands on land and has two blades behind the tower, so it tests the program and not our machine. Miss: mean distance from the measured points, as a share of their mean size.

| worst first | core | measured | unit | points | miss | inside the bar of the measurement | why | how we know |
|---|---|---|---|---|---|---|---|---|
| edgewise moment, steady | 5.57 | 29.7 | kN m | 9 | 81 % | 0 of 9 | Not known. In words: our program gives about a fifth of what was measured. Suspected: the zero of that one gauge was off. The gap stays near 23 kN m whether the turbine makes power or not, and the NASA program falls short by as much | not proven; validation/measured/README.md |
| flatwise moment, steady | 2.84 | -2.36 | kN m | 8 | 67 % | 6 of 8 | Not known. With the wake of the tower put in it gets worse, 3 of 8 points inside the bar, so the hits without it are probably two errors that cancel | tested; suspected: air holds on longer to a turning blade than in the wind tunnel |
| flatwise moment, swing each turn | 15.4 | 34.1 | kN m | 9 | 55 % | 0 of 9 | The core has no wake behind the tower, which these blades pass through each turn | tested: with the wake put in, the miss falls from 55 to 6 % |
| power | 26.4 | 37.3 | kW | 8 | 29 % | 3 of 3 | Not known. The drag curve we read from the NASA figure is why our program never reaches 100 kW in stronger wind, but it hardly acts in the winds counted here. A code by NASA falls nearly as low | tested in validation/measured/mod0_peak.mjs: with less drag the top rises, these winds hardly move |
| flatwise moment, swing each turn, with the wake of the tower put in (NASA's figure for it) | 32.6 | 34.1 | kN m | 9 | 6 % | 9 of 9 | Not known what is left once the wake is in | not tested |
| edgewise moment, swing each turn | 98.1 | 97.6 | kN m | 9 | 1 % | 9 of 9 | The weight of the blade makes nearly all of it, and that is known well | sum by hand: 98.1 kN m from weight alone, 97 to 99 measured |

More on what is not settled: `validation/measured/README.md`. No measurement of a machine of 15 MW, or of one in the sea, is in this repository.

## Running in an even wind, beside the rotor table of the reference design

Their table is computed too, with blades that cannot twist; ours twist. What that does is tested wind by wind: the last column. The turbine of the table was never built.

| worst first | ours | published | unit | miss | why | how we know |
|---|---|---|---|---|---|---|
| blade root moment at 25 m/s | 13.7 | 8.10 | MNm | +68.6 % | Not known. The published value is small here: the difference is 5.6 MNm, 8 % of the greatest root moment in the table (65 MNm). It is neither our machine nor our program alone: OpenFAST, a second program, gives 13.5 for the published machine. Suspected, not proven: the table counts the moment about axes that turn with the blade. Counted so, OpenFAST comes to 9.9; the last 1.8 MNm are not explained | compared with OpenFAST on the published machine; and the same run with blades that cannot twist gives 14.9 MNm |
| blade root moment at 20 m/s | 20.2 | 15.7 | MNm | +28.4 % | Not known. The published value is small here: the difference is 4.5 MNm, 7 % of the greatest root moment in the table (65 MNm). It is neither our machine nor our program alone: OpenFAST, a second program, gives 20.4 for the published machine. Suspected, not proven: the table counts the moment about axes that turn with the blade. Counted so, OpenFAST comes to 17.4; the last 1.6 MNm are not explained | compared with OpenFAST on the published machine; and the same run with blades that cannot twist gives 21.5 MNm |
| blade root moment at 10.66 m/s | 56.6 | 65.4 | MNm | -13.5 % | Not known. The test does not decide it: without the twist ours already has full power at this wind and has turned its blades out by 2.29 degrees, the machine of the table has not | tested: the same run with blades that cannot twist gives 58.1 MNm |
| blade root moment at 16 m/s | 28.2 | 25.0 | MNm | +12.7 % | Not known. The published value is small here: the difference is 3.2 MNm, 5 % of the greatest root moment in the table (65 MNm). It is neither our machine nor our program alone: OpenFAST, a second program, gives 28.5 for the published machine. Suspected, not proven: the table counts the moment about axes that turn with the blade. Counted so, OpenFAST comes to 26.3; the last 1.3 MNm are not explained | compared with OpenFAST on the published machine; and the same run with blades that cannot twist gives 29.5 MNm |
| thrust at 10.66 m/s | 2.17 | 2.45 | MN | -11.4 % | Not known. The test does not decide it: without the twist ours already has full power at this wind and has turned its blades out by 2.29 degrees, the machine of the table has not | tested: the same run with blades that cannot twist gives 2.17 MN |
| blade root moment at 10 m/s | 51.7 | 58.2 | MNm | -11.0 % | Our blades twist under load and the table's cannot. That is only part of it: without the twist ours would be 4.6 % off to the other side, and why is not known | tested: the same run with blades that cannot twist gives 60.8 MNm |
| thrust at 10 m/s | 1.96 | 2.18 | MN | -10.2 % | Our blades twist under load and the table's cannot. That is only part of it: without the twist ours would be 3.9 % off to the other side, and why is not known | tested: the same run with blades that cannot twist gives 2.27 MN |
| blade root moment at 6 m/s | 23.1 | 21.3 | MNm | +8.4 % | Not known. The twist under load is not the cause: without it the miss would be larger | tested: the same run with blades that cannot twist gives 25.0 MNm |
| thrust at 25 m/s | 0.82 | 0.77 | MN | +6.2 % | In part because our blades twist under load: without the twist 62 % of the miss goes. The rest is not known | tested: the same run with blades that cannot twist gives 0.79 MN |
| power at 6 m/s | 2.73 | 2.61 | MW | +4.5 % | Not known. The twist under load is not the cause: without it the miss would be larger | tested: the same run with blades that cannot twist gives 2.77 MW |
| thrust at 8 m/s | 1.33 | 1.40 | MN | -4.5 % | Our blades twist under load and the table's cannot. That is only part of it: without the twist ours would be 3.6 % off to the other side, and why is not known | tested: the same run with blades that cannot twist gives 1.45 MN |
| thrust at 20 m/s | 0.97 | 0.93 | MN | +4.3 % | In part because our blades twist under load: without the twist 67 % of the miss goes. The rest is not known | tested: the same run with blades that cannot twist gives 0.94 MN |
| power at 8 m/s | 6.55 | 6.34 | MW | +3.3 % | Not known. The twist under load is not the cause: without it the miss would be larger | tested: the same run with blades that cannot twist gives 6.67 MW |
| thrust at 6 m/s | 0.77 | 0.79 | MN | -2.7 % | Our blades twist under load and the table's cannot. That is only part of it: without the twist ours would be 4.9 % off to the other side, and why is not known | tested: the same run with blades that cannot twist gives 0.83 MN |
| thrust at 16 m/s | 1.19 | 1.16 | MN | +2.4 % | Our blades twist under load and the table's cannot: without the twist 84 % of the miss goes | tested: the same run with blades that cannot twist gives 1.17 MN |
| blade root moment at 12 m/s | 43.4 | 43.0 | MNm | +1.0 % | Not known. The twist under load is not the cause: without it the miss would be larger | tested: the same run with blades that cannot twist gives 44.6 MNm |
| power at 10.66 m/s | 14.8 | 15.0 | MW | -1.0 % | Not known. The test does not decide it: without the twist ours already has full power at this wind and has turned its blades out by 2.29 degrees, the machine of the table has not | tested: the same run with blades that cannot twist gives 15.0 MW |
| blade root moment at 8 m/s | 36.9 | 37.2 | MNm | -0.9 % | Agrees, but because two differences cancel: without the twist under load ours would be 8.4 % off, and why is not known | tested: the same run with blades that cannot twist gives 40.3 MNm |
| rotor speed at 10 m/s | 7.06 | 7.12 | rpm | -0.8 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 7.18 rpm |
| rotor speed at 25 m/s | 7.56 | 7.52 | rpm | +0.6 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 7.56 rpm |
| rotor speed at 16 m/s | 7.56 | 7.52 | rpm | +0.6 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 7.56 rpm |
| rotor speed at 20 m/s | 7.56 | 7.52 | rpm | +0.6 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 7.56 rpm |
| rotor speed at 12 m/s | 7.56 | 7.52 | rpm | +0.6 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 7.56 rpm |
| thrust at 12 m/s | 1.69 | 1.70 | MN | -0.4 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 1.67 MN |
| power at 10 m/s | 12.4 | 12.4 | MW | +0.3 % | Agrees, but because two differences cancel: without the twist under load ours would be 5.3 % off, and why is not known | tested: the same run with blades that cannot twist gives 13.0 MW |
| rotor speed at 8 m/s | 5.70 | 5.70 | rpm | +0.1 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 5.74 rpm |
| rotor speed at 10.66 m/s | 7.52 | 7.52 | rpm | +0.1 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 7.56 rpm |
| power at 12 m/s | 15.0 | 15.0 | MW | -0.0 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 15.0 MW |
| power at 16 m/s | 15.0 | 15.0 | MW | -0.0 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 15.0 MW |
| power at 20 m/s | 15.0 | 15.0 | MW | -0.0 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 15.0 MW |
| power at 25 m/s | 15.0 | 15.0 | MW | +0.0 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 15.0 MW |
| rotor speed at 6 m/s | 5.00 | 5.00 | rpm | +0.0 % | Agrees within 1 % | tested: the same run with blades that cannot twist gives 5.00 rpm |

| blade angle, worst first | ours | published | off by | why | how we know |
|---|---|---|---|---|---|
| blade angle at 25 m/s | 20.7 | 22.8 | -2.1 degrees | Our blades twist under load and the table's cannot: without the twist 98 % of the miss goes | tested: the same run with blades that cannot twist gives 22.9 degrees |
| blade angle at 20 m/s | 15.7 | 17.7 | -2.1 degrees | Our blades twist under load and the table's cannot: without the twist 96 % of the miss goes | tested: the same run with blades that cannot twist gives 17.8 degrees |
| blade angle at 16 m/s | 11.0 | 12.9 | -1.9 degrees | Our blades twist under load and the table's cannot. That is only part of it: without the twist ours would be 0.16 degrees off to the other side, and why is not known | tested: the same run with blades that cannot twist gives 13.1 degrees |
| blade angle at 12 m/s | 4.5 | 6.1 | -1.6 degrees | Our blades twist under load and the table's cannot. That is only part of it: without the twist ours would be 0.45 degrees off to the other side, and why is not known | tested: the same run with blades that cannot twist gives 6.58 degrees |
| blade angle at 6 m/s | 1.5 | 1.6 | -0.2 degrees | Not known. The twist under load is not the cause: without it the miss would be larger | tested: the same run with blades that cannot twist gives 1.41 degrees |
| blade angle at 10.66 m/s | 0.0 | 0.0 | -0.0 degrees | Agrees within a sixth of a degree | tested: the same run with blades that cannot twist gives 2.29 degrees |
| blade angle at 8 m/s | 0.0 | 0.0 | +0.0 degrees | Agrees within a sixth of a degree | tested: the same run with blades that cannot twist gives 0.00 degrees |
| blade angle at 10 m/s | 0.0 | 0.0 | +0.0 degrees | Agrees within a sixth of a degree | tested: the same run with blades that cannot twist gives 0.00 degrees |

## What it weighs, beside the reference design

Here a miss is not an error of the simulation: the machine in the pictures is another one, and mostly heavier. Where a reason is not known, it says so.

| worst first | ours | published | unit | miss | why | how we know |
|---|---|---|---|---|---|---|
| cooling | 35.1 | 9.38 | t | +274.1 % | Two different kinds of figure: the published one is a rule of thumb, so many kg for each kW. Of ours, 6 t are a fault of the weighing: bottles and drums weighed as full steel | source opened: WISDEM drive_components.py, line 571; the fault: run/mass.md |
| hub about the shaft | 3.48 | 0.97 | million kg m2 | +258.8 % | The heavier hub | sum: the published hub, made as heavy as ours without changing its shape, has 3.36 of our 3.48 |
| hub | 239 | 69.0 | t | +245.9 % | Not the same kind of figure: the published one comes from a program that makes the shell just thick enough for torque and never looks at the bending of the blades. Ours has a 70 mm cast wall, 110 t with its ribs. The gear that turns the blades, 89 t, the nose, 21 t, and other large parts, 5 t, have no known reason; the last 14 t are small parts that our list of weights does not name one by one | source opened: WISDEM hub.py, lines 128 to 165; that the published 69 t came from this program is not shown. Ours: sum over the parts |
| generator rotor and shaft about the shaft | 4.70 | 1.84 | million kg m2 | +155.9 % | Not the weight alone: the published rotor at our weight would have 2.27. In ours the weight sits further out; why the published one sits further in is not known | sum |
| cover | 43.3 | 20.6 | t | +110.6 % | Two different kinds of figure: the published one is a plain box of glass laminate. In ours the hoist weighs 5 t and ribs and flanges 3 t; the rest of the 23 t is not traced | source opened: WISDEM drive_components.py, line 619; ours: sum over the parts |
| rotor and nacelle together | 1373 | 948 | t | +44.8 % | Hub 170 t, stator 92, bedplate and floors 49, generator rotor 36, cooling 26, cover 23, blades 16, shaft 10, electrics 3; the rows for each part say what is known | sum |
| bedplate, floors, crane, yaw system | 169 | 119 | t | +41.5 % | With floors, crane and stairs left out of both, ours is 144 t and the published 70. So the frame and the yaw system are twice as heavy; why is not known | sum; the published 49 t of floors are a rule of thumb, a plate 40 mm thick (WISDEM drive_components.py, line 652) |
| stator | 330 | 238 | t | +38.5 % | Of the 92 t more, 17 t are a fault of our weighing: tape and resin weighed as copper. The slots are full of copper, 59 t. For the rest no reason is known | sum over the parts; copper: analysis/generator/thermal.py, in which the winding would pass 500 degrees with the copper of the published optimiser |
| transition piece and pile, sea bed to 15 m | 695 | 561 | t | +24.0 % | Not the walls: they weigh 527 t in both. It is what is fixed to them: flanges, platforms, boat landing, cable tubes. 14 t of it are a fault of our weighing: cabinets weighed as full steel | sum over the parts, made again by the truth checker |
| nacelle without rotor, about the yaw axis | 40.8 | 32.9 | million kg m2 | +23.8 % | Not known: the parts are heavier, but how much each adds was not summed | not tested |
| generator rotor with brake disc | 191 | 155 | t | +23.3 % | The boxed drum adds about 14 t: the drum as published is too soft for the pull of its magnets. For the other 22 t no reason is known | computed in two programs, analysis/generator/README.md |
| tower with everything in it, from 15 m up | 1023 | 853 | t | +19.9 % | Not the wall: the bare shell weighs 802 t drawn, 803 published. It is what is fixed to it: flanges, floors, ladders, a swinging weight of 34 t | sum over the parts, made again by the truth checker |
| beat, tower side to side, against the published design in this same program | 0.143 | 0.174 | Hz | -17.8 % | The heavier head on the tower: with the published head 82 % of the difference goes, with the published blades too 86 %. The rest is what is fixed to tower and pile; the walls are the published ones | tested: published head 0.168 Hz, and published blades 0.170; published tower and pile alone 0.146 (run/campbell.py) |
| beat, tower fore-aft, against the published design in this same program | 0.141 | 0.171 | Hz | -17.5 % | The heavier head on the tower: with the published head 81 % of the difference goes, with the published blades too 87 %. The rest is what is fixed to tower and pile; the walls are the published ones | tested: published head 0.165 Hz, and published blades 0.167; published tower and pile alone 0.143 (run/campbell.py) |
| shaft and main bearings with nose | 98.5 | 88.2 | t | +11.7 % | The shaft was made thicker after our fatigue sum: 51 t against 15.7. That the published wall is too thin depends on the fatigue curve: 104 years on one, 0.2 to 0.4 on the others. The bearings are lighter in turn, because the published figure counts their housing | computed, analysis/shaft/results_fatigue.json, read when this file is written; curves from memory |
| everything that turns, about the shaft | 390 | 352 | million kg m2 | +10.6 % | Blades 22, generator 2.9, hub 2.5 of the 37 more. The last 10 are not traced | sum |
| one blade | 73.9 | 68.5 | t | +7.8 % | Bolts, sleeves, glue, cables and copper, 5.7 t a blade, are not in the published figure. Without them there is no excess. 88 % of the excess lies in the first 3 m, at the bolts | sum over the parts |
| transformer, converters, cables | 45.9 | 42.6 | t | +7.6 % | Half of it is a fault of our weighing: an oil vessel weighed as full steel. The other half is not known | run/mass.md |
| one blade about the shaft | 124 | 117 | million kg m2 | +6.2 % | More weight from 60 m outward makes 78 % of it; which parts of the blade carry it is not known | sum along the blade |
| pile in the sea bed | 610 | 649 | t | -6.0 % | The published figure adds 7 % to the steel for things not drawn. Without them it is 607 t against our 610 | sum |
| one blade, weight x arm from the shaft | 2.26 | 2.16 | million kg m | +4.8 % | More weight from 30 m outward makes most of it; which parts of the blade carry it is not known | sum along the blade |
