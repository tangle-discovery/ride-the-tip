# The flow over the blade, in three dimensions

**What stands.** The published rotor at 7 m/s is solved on three meshes and is resolved by the rule written before the runs (`PREDICTION.md`): the last mesh step moves the torque by 1.7 %, and half the band is 7.5 %.
**Our own blade at 10 m/s** has settled on two meshes (0.43 and 1.11 million cells). The step between them moves the torque by 1.0 % and the thrust by 0.2 %. Two meshes do not tell how far the finer one still is from its limit, so we give no estimate of the error. The prediction had planned three.
**One wind speed, not several.** Our blade is solved at 10 m/s only. That is a limit we chose; nothing here says how the flow looks at other winds, least of all in stall.
**What failed.** At 10 and 15 m/s the published rotor never settled, and at 7 m/s its fourth and finest mesh (5.65 million cells) did not come to rest either; see "Where the method fails".

| published rotor, 7 m/s | 0.33 | 0.84 | 2.18 million cells | measured | miss |
|---|---|---|---|---|---|
| root bending moment, N m | 1679 | 1714 | 1732 | 1447 | **+19.7 %** |
| normal force coefficient at 95 % of the radius | 0.532 | 0.544 | 0.551 | 0.505 | +9.1 % |
| torque, N m | 736.0 | 760.4 | 773.6 | 798 | -3.1 % |
| thrust, summed as the experiment did, N | 1114 | 1141 | 1154 | 1149 | +0.4 % |
| normal force coefficient at 63 % | 0.818 | 0.850 | 0.868 | 0.864 | +0.5 % |

From these three meshes the torque of the finest is about 2.5 % from its limit and the thrust about 1.3 %. The bending moment had no band in the prediction; the miss is the largest we have, and finer meshes make it larger, not smaller (see "Where the measured values come from").

What we think of the larger misses. Only the sum in the first is calculated; the rest is not tested:
- Root bending, 1732 against 1447 N m: probably the measurement disagrees with itself. The experiment's own section forces, summed, give 1719, close to ours (see "Where the measured values come from"). Why its strain gauge shows less is not known.
- Normal force at 95 %, 0.551 against 0.505: probably the flow round the tip, where a steady solver with this turbulence model is weakest. Finer meshes make this miss larger, so it is not a lack of cells.
- Torque, 774 against 798 N m: part of it is the mesh (about 2.5 %); the rest may be that our flow is turbulent from the nose on and rubs more than the real, partly laminar one, as the prediction said beforehand.

Nobody has built our rotor. The published one is real and was measured.

`python flow/check.py` recomputes the numbers from the stored surface pressure and friction, tests from the stored force histories that each run had settled, prints every miss, worst first, and gives the verdict by the bands of `PREDICTION.md`. `flow/run.sh quick` solves again from a clean clone.

## Our blade at 10 m/s, against other calculations
Nothing here is measured. Both columns on the right come from simpler methods that cut the blade into strips, so a difference does not say who is right.

| our blade, 10 m/s | 0.43 | 1.11 million cells | compared with | difference | expected beforehand |
|---|---|---|---|---|---|
| thrust, MN | 2.044 | 2.048 | our own core, stiff blade: 2.234 | **-8.3 %** | within 8 %: missed |
| thrust, MN | 2.044 | 2.048 | published table: 2.182 | **-6.2 %** | within 6 %: missed |
| power at the rotor, MW | 12.97 | 13.10 | our own core, stiff blade: 13.57 | -3.4 % | within 10 %: met |
| power at the rotor, MW | 12.97 | 13.10 | published table: 12.95 | +1.1 % | 2 to 12 % lower: missed |

Along the blade the thrust differs from our core by at most 9.6 % between 40 and 95 % of the radius (expected 8 %), worst at the inner end; the driving force by at most 3.7 %. Further in the gap is large: at 20 % of the radius both forces are less than half of what the core gives (`our_blade.png`). In our solution the air has left the blade there: between 15 and 30 m the friction on roughly half of the downwind side points forward, at 36 m on about a fifth, from 42 m outwards nowhere (`evidence/reversed.txt`, the same on both meshes). That the strips miss this is our reading of the gap, not tested. That is also where this method is least to be trusted: inside about 20 m our two meshes disagree with each other. Our core also has 6 degrees of tilt and a tower, the solver has neither.

`wake.png` shows the air behind the rotor. Averaged over the disc it slows to 0.52 of the wind nearly four radii behind; the simple momentum rule gives 0.52 for this thrust.

## Where the method fails
**The finest mesh of the published rotor is not counted.** At 7 m/s on 5.65 million cells torque and thrust met the rule (they changed by 0.22 and 0.18 % after 1050 iterations), but the air itself did not come to rest: the pressure equation still began each step with an error of 0.17, on the three smaller meshes 0.0002 or less. A run with more than 0.1 there is refused, a rule older than every run that counts. The air moved behind the round root and in the wake behind the tip; between half and 90 % of the radius it hardly did (`evidence/d1-phase6_7_extra-4/`).
For what it is worth, and not as a result: its torque was 778 N m, its full thrust 1188 N, a little above the third mesh. We did not run it again. So the smallest three meshes carry the comparison, not the finest three of four as planned.

At 10 and 15 m/s part of the published blade is stalled. Our steady runs there were stopped after 800 iterations, on two meshes, with the forces still moving or swinging, and were not taken further. (On the smaller mesh at 15 m/s the average did meet the 0.3 % rule, while the torque swung by 5 %; we do not count it either.) They do not count as results. They are kept in `results/unsettled/` and drawn hollow or dashed, because they show what this method cannot do:

| published rotor, NOT settled | 0.33 | 0.84 million cells | measured | miss of the finer | still swinging by |
|---|---|---|---|---|---|
| torque at 15 m/s, N m | 784 | 909 | 1169 | **-22 %** | 9 % |
| torque at 10 m/s, N m | 1205 | 1574 | 1338 | **+18 %** | 0.8 %, and climbing |
| root bending moment at 10 m/s, N m | 2166 | 2452 | 2114 | +16 % | |
| root bending moment at 15 m/s, N m | 2587 | 2640 | 2747 | -4 % | |

**A total can hide this.** At 10 m/s the two meshes lie on either side of the measured torque, so a mesh in between could have hit it by luck. The pressures show the truth (`section_pressure.png`, lower row): at 47 % of the radius the measured suction is flat near the nose, about -1.8, the mark of stalled flow. Ours rises to a sharp peak there: our flow still clings to a blade that has stalled.

So this method may be used where the flow stays attached, as at 7 m/s, and not in stall. Our own rotor runs at one tip speed ratio below rated wind, away from stall over most of its length; its thick root is the exception.

## What is solved
OpenFOAM 2412, `simpleFoam`: steady, incompressible, turbulent from the nose on (k-omega SST), second-order upwind for momentum, first-order for the two turbulence quantities. One blade in its periodic sector, in a frame that turns with it out to 1.5 radii.
The same solver, schemes, constants and mesh program serve both rotors:

- **A. NREL/NASA Phase VI**, two blades, 10 m across, 72 rpm, measured in a wind tunnel. 7 m/s is the test of the method; 10 and 15 m/s were tried.
- **B. Our blade** (IEA 15 MW shape as drawn in this repository), rigid, at 10 m/s. There is no measurement of it.

## Meshes
Structured hexahedra from `mesh.py`, 0.33, 0.84 and 2.18 million cells for the published rotor (and 5.65, which failed), somewhat more for ours. From one to the next every direction is about 1.4 times finer. The first cell at the wall is the same on all: y+ has a median of 0.55 at 7 m/s.
A run goes on until torque and thrust, averaged over 150 iterations, change by less than 0.3 %; how much they still swing is stored beside them. Each mesh starts from the solution on the one before. That does not change the answer: on the 0.84 million mesh at 7 m/s, a run from uniform wind ends within 0.04 % of the same torque and 0.03 % of the same thrust (`data/start_test.json`).

## The solver was wrong, and is mended
The packaged OpenFOAM 2412 (conda-forge) overwrites one entry of a transposed tensor field in its turbulence libraries. Friction then comes out wrong in every flow with a z direction, while the run looks healthy: the same lid-driven box gave a friction of -0.2256 lying flat and -0.2381 standing up.
A small library puts it right, and both boxes give -0.2256. `lid.sh` makes this test before every run, its result is stored with each solution, and `check.py` refuses a solution without it. All numbers here come from the mended solver; what was run before was thrown away. The unsettled runs at 10 and 15 m/s used it too, but a mesh from before the last change at the wall (y+ median 0.9 to 1.7).

## What broke, and why
Every early run of our own blade broke up. Three causes were found, one after the other:

1. Between 78 and 87 m the blunt trailing edge narrows from 28 to 11 mm. Cells on its small radius were shifted against their neighbours along the blade by up to 50 times their height. The stations now sit closer there.
2. Beyond the tip the thin wall layers ran on into the far field, up to 150,000 times as long as thick. The mesh of the published rotor stays below about 1,400. Ours now does so too from half a metre beyond the tip outwards; nearer to the tip it goes up to 2,300.
3. Just behind the tip the pressure equation was solved too loosely, and the error grew there, 0.45 m beyond the tip. It is now solved five times more tightly, with one extra correction for slanted cells. Six runs side by side showed the place; it was not the wake of the thick root. This changes the way to a settled answer, not the answer: on the smallest mesh the published rotor at 7 m/s moves by 0.07 % in torque and 0.04 % in thrust (`data/pressure_test.json`). It takes nearly four times as long, so the published rotor, which never broke up, keeps the plain setting on all its meshes.

These numbers can be made again from the shapes (`evidence/geometry.txt`).

One more finding: when the mesh is shared out among processors, a cut between two of the thin wall layers makes the split solver break up where the undivided one converges. `mesh.py` therefore keeps every column of cells from the wall outwards on one processor.

## What it does not cover
- Laminar flow on the front of the blade: the solver has none, the real blade in clean air does.
- Stall: see above. A steady solution is not the real, unsteady flow.
- Any other wind speed for our blade, the blade bent by its load, and the comparison with other groups' solvers at 7.5 m/s: planned in `PREDICTION.md`, not run.
- Tower, nacelle, tilt, sheared or gusty wind. The rotor turning in front of its tower was prepared (`turning.py`, `turning.sh`) but never ran through: its one attempt broke up in the start. Nothing here says how the load dips when a blade passes the tower.
- What sticks out of the real blade: lightning receptors, vortex generators, leading-edge wear.
- Compressibility: the tip moves at about a quarter of the speed of sound.
- The trailing-edge corners are rounded, on our blade within the drawn shape; the sharp trailing edge of the published blade is opened to 0.3 % of the chord.
- The tip: ours ends flat, the drawn blade carries a rounded cap of 48 mm outside that. Our surface also runs straight between stations 0.65 and 0.33 m from the end and so cuts the corner of the outline at 0.59 m, by about 65 mm of chord at most, some 0.01 m2 in all.

## Where the measured values come from
- Torque, root bending moment and section forces: NREL/TP-500-29494 (osti.gov 783409), read from its vector figures by `read_measured.py`.
- Pressures at 22 holes round five sections, 7 and 10 m/s: figures 8 and 9 of report ECP-Q2-FY19 (osti.gov 1762093), read off the scan by `read_pressures.py`.
- Thrust: the experimenters call it a rough estimate, summed from five stations. We form the same five-station sum beside our full one.
- The root bending moment: our worst miss, and two measurements of the same experiment disagree about it. The experimenters' own sum over their five pressure stations (NREL/TP-500-29955, equation 16), made from their measured section forces, gives a thrust of 1151 N, where they published 1149, and a root moment of 1719 N m, where their strain gauge gave 1447 (`python flow/moment_check.py`; the stagnation pressures in that sum are ours). Ours is 1732.
  What the report says of the gauge: it sits at 0.432 m, measures about the line of the tip chord (we do the same), was calibrated with weights before the test and set to zero daily; how far the zero moved is not given. The moment includes the pull of the blade's own mass where the blade leans out of the plane of rotation. At no cone that share should be nothing; a lean of 1.15 degrees would account for the whole difference, but no such lean is reported. We therefore do not know the cause, and the miss stands first in the table.

## Files
`mesh.py`, `shapes.py`, `case.py`, `solve.sh`, `carry.py` make and solve a case; `campaign.py` lists all runs; `post.py` reduces them to `results/`; `check.py`, `plot.py`, `export.py` read those; `wake.py` draws the air behind our rotor. `campaign.py` still lists the runs that were planned and not made. `page/blade_flow.md` describes the files for the web page.
