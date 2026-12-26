# The whole machine running, with the weights in the pictures

The machine in the pictures weighs more than the published one it is drawn after. Here every solid is weighed, the simulation runs with those weights, and a second code runs the same machine.
Nothing here has been built. Every load below is computed.

| file | what it holds |
|---|---|
| `mass.md` | what each group weighs beside the published figure, and the faults in the drawing, by part |
| `campbell.md` | the machine's own beats against the speed of the rotor |
| `cases.md` | highest loads in seven cases against what the parts can carry, and the same cases in ten more winds for three machines |
| `two_codes.md` | (not made: only the final run writes it) the same machine, wind and water in OpenFAST, worst miss first |
| `energy.json` | the energy of a year with all its inputs |
| `published.md` | the weighed machine beside the published figures, and the core beside a real turbine that was measured (MOD-0), worst miss first |
| `stop_check.md` | (not made: only the final run writes it) the emergency stop at every wind she runs in, ring by ring, in both codes |
| `strength_loads/` | (not made: only the final run writes it) load series for `analysis/`, on the weighed machine and in the sea of the site |
| `predictions.md` | what was expected, committed before the runs; scored below |

## What came out

**State, frozen 25 December: every number here belongs to one weighing, the solids of 10:04 to 10:31 UTC on 24 December, head 1,373 t (mark ff512dea9957). Solids drawn later weigh something else and were not run. The final run described below was never made.**

1. **In an emergency stop with the grid gone, the tower of the machine in the pictures is overloaded.** At the ring 106 m up the highest load is 197 MNm in the middle one of ten winds and seas (188 to 208). Its wall of 24 mm carries 174 under the weight that stands on it, so the limit is passed in all ten.
   With the drawn weights on the published stiffness the load is 194: the cause is the weight on top, which hangs on the windward side, the side to which the tower swings back.
   **The weakest ring is not that one but the next, 119 m up** (20.8 mm). Nobody watched it when the ten winds were run. In the one stop that was run again it carries 179 MNm and holds 131.
   On the published machine the ring at 106 m stays under its 183 in all ten winds, but in that same one stop its ring at 119 m reaches 141 of 140: it has no margin either.
   Since then every ring is judged, each against its own wall and the weight on it. `cases.md` and the ten winds below are older than that and were not made again.
2. Nothing passes a limit in normal running, in the gust without a grid loss, or in the storm. These loads carry no safety factors; `cases.md` says which would be asked for.
3. The tower's own beat is 0.141 Hz, 12 % above one turn at full speed (0.126 Hz). On the published machine it is 0.171.
4. A fault of the core, found and mended on 24 December: on the published machine the moment at the tower foot was read 1.25 m too low down and at the 106 m ring 3.25 m too low, so they came out about 1 % too high at the foot and, at the ring, 4 % in a stop and 9 to 11 % in gusts. The motion was right, and the drawn machine was never touched by it. Against OpenFAST the steady foot moment is now 0.5 to 0.7 % off, the peak in the gusts of 4.1 and 9 m/s 5.5 and 11.1 % low (it read 4.5 and 10.2; `validation/gust_comparison.json`). The quick check in `validation/check_core.mjs` starts the gust after 20 s of settling instead of 80 and therefore reads 6.3. The mended ring agrees with OpenFAST within 4 % (`validation/ring_by_openfast.json`).
5. A second fault, found by the emergency stop in both codes and mended the same day: the core's blade root and blade sections did not feel the blade's own mass when the rotor speeds up or slows down, or when the tower top nods. The edgewise root peak in the stop read 64 MNm where OpenFAST has 21; it now reads 21. In normal running at 12 m/s the edgewise range that counts for fatigue read 7 to 11 % too high, the flapwise up to 6 % (one wind). The motion, the tower and the sea bed were never touched. `validation/check_core.mjs freewheel` now watches it by a sum by hand. All tests against measured rotors were run again before and after: the same hits and the same misses.
6. Sideways, most of the disagreement with OpenFAST was the two starts, which hardly any damping wipes out. OpenFAST now starts leaning as the generator's torque holds it, and the drawn machine in this core starts bent by the mean wind instead of by the first gust. In the one wind run again, the sideways peak at the tower foot is then 3 % high and the spread 8 % high. At the sea bed the peak stays 31 % low: OpenFAST rings there in the tower's second beat (1.1 Hz, 19 of its 22 MNm of spread), this core much less. Which of the two is right is not known.

## The predictions, scored

| | expected | came out | |
|---|---|---|---|
| 1 | power 100 to 200 s after the start; outside the core's range at first | first power 62 s, 95 % of full power at 99 s; 3 % of the time outside | miss: sooner |
| 2 | mean power within 1 % of the published machine | within 0.4 % at 8, 12 and 18 m/s | hit |
| 2, 13 | tower-foot swing 10 to 30 % larger than on the published machine | the same within 5 % at 8, 12 and 18 m/s | **miss**: the beat came nearer to one turn and the swing did not grow |
| 3 | edgewise swing of the blade root 4 to 5 % larger | 4.2 to 4.7 % | hit |
| 4 | gust: tower foot 300 to 400 MNm, nothing breaks | 311 to 363 in ten winds; nothing breaks | hit |
| 5 | stop: rotor peaks 10 to 20 % over rated, less than the published one; tower foot over 100 MNm into the wind | 12 to 16 % over in ten winds, 8.60 against 8.66 rpm; 400 MNm into the wind | hit, but four times the 100 that was named, and the tower buckles, which was not foreseen |
| 6 | storm: highest sea-bed moment of all cases | 318 MNm; the stop has 503, the gust 507 | **miss** |
| 7 | closest pass of the tower in the gust, over 5 m | 16.1 m in the gust in the seven cases; over all winds 15.9 m, at 12 m/s | hit in the seven cases, miss over all winds |
| 11 | stop: drawn machine passes the ring limit in 3 or more of 10 winds, published in 1 or none; the weight is the cause, within 5 % | 10 of 10, 0 of 10, 1.5 % | hit |
| 12 | no limit passed in normal running and storm | none | hit |
| 14 | highest tower-foot moment within 15 % either side of the middle | within 12 % at 12 m/s; 24 % at 8, 18 % at 18 | **miss** except at 12 m/s |
| 8 | blades that cannot twist, three winds at 12 m/s: means within 3 %, spread of the root within 5 %, of foot and sea bed within 10 %, peaks within 10 % | means of power and flap within 1.5 %, edge 3 %; spreads 3 %, 1 %, 1 %; peaks within 3 % in the mean of three, 9 % in one | hit; thrust was not compared |
| 9 | worst miss sideways at the tower foot, 15 to 40 % | 17 % in the peak, 34 % in the spread; at the sea bed 36 and 41 % | hit in size; the sea bed is worse than the foot |
| 10 | stop: rotor speed within 0.15 rpm, swing back of the tower foot within 15 %, lowest flap within 15 % | 0.07 rpm, 6 %, 11 % | hit |
| 15 | blades that twist (BeamDyn): power within 3 %, thrust 4 %, root 5 %, mean twist within 0.5 degrees | 0.3 %, not compared, 4 %, 0.3 degrees | hit; thrust was not compared |
| 16 | the same: peaks of root and tower foot within 12 %, the worst miss sideways | 6 % and 0 %; sideways 31 % at the foot, 53 % at the sea bed. But the spread of the tip twist is further off still, 64 % too small | peaks hit, worst miss named wrongly |
| 17 | BeamDyn with the slow wake drifts away, power more than 10 % low | 33 % low | hit; that run says nothing about the machine |
| 18 | mended blade root: three roots equal the push on the hub within 1 MNm; edge peak of the stop within 10 %; at 12 m/s within 4 % | 1.7 MNm apart at worst; 2 %; 1 % (4 % with BeamDyn) | first part **miss**, partly because the roots sit 4 m out from the axis, the rest hit |
| 19 | OpenFAST starts leaning sideways: peak at the tower foot in turbulence within 15 %, following each other better than 0.5, peak in the stop within 20 % | 14 %, 0.32, 19 % (one wind) | peaks hit, the following **missed**: the core itself started bent by the gust of the first instant |
| 20 | published machine at 24 m/s, two winds: hub moment from the three roots, mean within 8 %, highest within 15 %, following better than 0.85, the core higher; OpenFAST's own shaft moment 5 to 12 % above that sum | mean 4 and 5 % low, highest 5 and 4 % low, 0.90 and 0.93; the shaft moment 6 and 4 % above in the highest | hit in size; **missed**: the core is the lower one, and the lever counts for less in one wind (`validation/hub_moments.json`) |
| 21 | stop at 2 degrees a second for 2 s, then 0.5, in both codes: blade angle within 0.5 degrees, rotor speed 0.15 rpm, swing back of the tower foot 10 %, blade root 8 %; that swing 25 to 40 % smaller than at 2 degrees all the way | 0.25 degrees; 0.02 rpm; 5 and 4 %; 4 %. The swing is 48 % smaller in both codes with stiff blades, 41 and 38 % with BeamDyn | agreement hit; the gain **missed**: larger than expected. One even wind of 13 m/s |

Rows 8 to 10 and 15 to 18 belong to the first weighing, with the core as mended on 24 December. `two_codes.md` was to come from the final run and is not there. The tables behind these rows are kept in `first_weighing/`: `ten_cases` (rows 8 to 10, 15 to 18), `new_start_openfast_only` and `new_start` (row 19; in the second the core too starts from the mean lean), `two_rate_stop` (row 21).

## One command

    run/run.sh                 weigh, beats, cases, other winds, tables, check
    FARM=1 run/run.sh two      the same on another computer, with OpenFAST; needs DECK, OPENFAST and LIBDISCON (see the file)
    node run/check.mjs         works the headline numbers out again in under a minute and stops with 1 when one has moved

**`check.mjs` stops with a fault on the files that lie here now:** they are from before the ring-by-ring record it asks for. `table.mjs` stops for the same reason. `check.mjs` also stops when a module was built again after it was weighed, or when cases, beats and OpenFAST runs belong to different weighings.

## The final run (prepared, not made)

The whole chain was never tried from end to end; parts of it were. `stop_check.md`, `two_codes.md` and `strength_loads/` come only from it.

    RECORD=1 FARM=1 run/run.sh two

From the solids as they lie there: it weighs them, writes what each tower ring carries, sends everything else to the other computer, brings it back, checks it, lays the new load series beside those `analysis/` uses (they are taken with `python analysis/strength/take_loads.py run/strength_loads write`, then `sh analysis/lives.sh`), and reads every number of the page out of the new files.
It refuses solids that are older than the program that draws them (`ALLOW_OLD=1` weighs them all the same) and tower walls that differ from `cad/params.py`.
`SHARE=5 SEEDS=101 JOBS=8` in front tries the whole chain with few runs; such a trial is not a result.
Of the seven cases, OpenFAST runs six: the two programs do not start a rotor from standstill in the same way.

## Why the head weighed 1,373 t and at a later weighing 1,308 t (the finished drawing: about 1,290 t, crew/PARTS-totals.md)

Both are right: they are two builds. Every load in `run/` still rests on the first weighing, solids of 10:04 to 10:31 UTC on 24 December. The solids of 20:38 UTC weigh 1,307.8 t, and the separate sum in `analysis/strength/head_mass.py` gives 1,307.8 t for them too. Where the 65 t went: stator 25 (mica tape had been weighed as copper, 17; laminations 6), cooling 16 (bottles, tanks and drums had been full blocks of steel), hub 14 (spinner lighter, plates of the pitch bearings redrawn), cover 5, electrical 5, deck 4, blades 3; the yaw system grew by 7.

## The damper

A swinging weight of 31 t in the top of the tower was drawn, tried in OpenFAST and taken out. First weighing, three seas each, waves square to the wind; equal range of the sideways moment at the tower foot, without it / with it as drawn, MNm: running at 12 m/s 74 / 34, idling at 10 m/s 32 / 20, idling at 18 m/s 42 / 35, storm 136 / 135. So it did much while the machine ran or idled with waves from the side, and nothing in the storm. It struck its stops in every case. What it is worth over a whole year was never run.

## The sea

Everything runs in the sea of the site that comes with the reference turbine (US East Coast). The storm of fifty years has waves of 10.1 m (`storm_sea.py`: what a formula lets into 30 m of water, from memory); 16.5 m is run beside it as a ceiling (`load_set.md`). Breaking waves are not calculated.

## The switch

`MACHINE=drawn` (default), `MACHINE=published`, or `MACHINE=weights` (drawn weights on the published stiffness). In a program:

    import { machine } from '../sim/drawn.js'
    createTurbine(machine(ref, drawn), options)      // drawn = run/machine_drawn.json
    createTurbine(ref, options)                      // the published machine, unchanged to the last digit

What is exchanged: weight per metre of blade, tower, transition piece and pile; hub, nacelle and their centres; inertia about the shaft and the yaw axis; bending stiffness of blade and tower from the drawn laminate and wall; what each tower ring carries, from the same wall. Nothing about tower or pile is copied from `cad/params.py`; the weighing only refuses solids whose walls differ from it by more than 3 %.
What stays published: stiffness of the blade in twist, shapes of the aerofoils, damping, generator curve, controller. The controller was not tuned again for the heavier machine.
The drawn machine starts already bent by its own weight and the mean wind. Dropped upright, its heavier top would swing the tower to its limit in the first four seconds, and that would come from the way the run was started, not from the machine.

## Tower rings and the emergency stop

What each of the ten tower rings carries is read from `analysis/strength/ring_limits.json` (`python analysis/strength/tower_walls.py limits`, run again after every weighing). A file whose walls differ from the weighed ones by more than 3 % is refused. `check.mjs` lays the core's own sum beside it. `cases.md` gives every ring without factors and with them.
How the blades turn out when the grid is lost is `stop_pitch` in `settings.json`: `[[seconds after the loss, degrees a second], ...]`. `STOP_PITCH='[[0,1]]' run/run.sh` tries another. Results of two programs are never gathered together. **Chosen on 24 December, with the walls of table 1 in `analysis/CHANGES.md`: blades that stand below 10 degrees when the grid goes turn at 2 degrees a second for 2 s and then at 0.5; blades further out turn at 0.5 from the start.** OpenFAST stops by the same program (`stop_program.c`). `stop_check.md` tries it at every wind.

One wind and sea (13 m/s, seed 101, first weighing, old walls), so only a first look:

| blades turn out at, degrees a second | rotor, rpm | ring 106 m, MNm (carries 174) | ring 119 m (carries 131) | ring 119 m, share used with factors |
|---|---|---|---|---|
| 2 | 8.67 | 208 | 179 | 1.89 |
| 2, from 2 s on 0.5 | 8.81 | 158 | 147 | 1.59 |
| 1 | 9.10 | 165 | 152 | 1.64 |
| 0.5 | 9.68 | 150 | 141 | 1.53 |

None of these four programs saves the ring at 119 m with its old wall: it needs the thicker one. The published over-speed trip stands at 9.07 rpm.

## Records for the page and for films

`cases/NAME.json.gz` holds a whole case at 5 or 10 steps a second. `film/NAME.json.gz` holds the part worth watching at 60 steps a second (the whole start-up, the gust, the stop, one minute of normal running at 12 m/s and of the storm).
Both carry speeds, pitch, power, loads, blade and tower shapes, blade twist, the gap between blade tip and tower, and the waves as a sum of plain waves, so the surface can be drawn anywhere. How to read them is written in each file under `about`. `load` in `cases.mjs` reads them.
OpenFAST and the core step in different ways; the records are the core's.

## What this proves, and what it does not

- Agreement with OpenFAST shows that two programs solve much the same equations alike. It does not show that the equations are right.
- The real test of the core is against rotors that were measured: `validation/measured/`. It covers one full-size machine of 38 m and two wind-tunnel models. It covers no machine of this size, no waves, and none of the cases here.
- Break limits are off in these runs: when a limit is passed the time is written down and the run goes on. After that moment the numbers describe a machine that would already be damaged.

## Not covered

- Soil: the pile is clamped at the sea bed. `campbell.md` says how much a real bed would lower the tower's beat.
- Twist of the blade follows the load at once and has no beat of its own. **That hides something:** in OpenFAST with blades that twist (BeamDyn) the three blades shake together at 1.1 to 1.2 a second above 21 to 23 m/s, and the shaking feeds itself. The flapwise fatigue load of the root is then 1.2 times ours at 21 m/s, 2.2 to 2.5 at 23, 2.7 to 2.9 at 24, 2.8 to 3.1 at 25 (one wind each, wake without delay). It is there with the published blade too, with a finer time step, and in a steady wind. **Not solved.** At 24 m/s the bending of the root swings through a fatigue load 2.7 to 2.9 times ours, and no life above 21 m/s is proven. Whether it stays when the wake answers with a delay, and whether turning at 7.0 rpm from 21 m/s on cures it, was not run.
- Fatigue with the drawn weights. The fatigue sums in `analysis/` are for the published weights.
- Other faults: blade stuck in pitch, one blade failing to turn, short circuit, yaw error, ice. In the seven cases waves come from the direction of the wind; the load set for the tower has them from the side too.
- Breaking waves.
- The definition report of the reference machine could not be opened. Published figures are from its data files.
- Output below rated power is a hand sum: `run/generator_losses.json` holds the losses of the drawn generator at seven points (`crew/checks/part_load.json`), 14.8 MW at the terminals at full torque. Pumps, converter and transformer are not taken off, and its cooling is not proven. It is used only when `page/rating.json` says `drawn`; until then runs and page show 15 MW, with the published efficiency. Full torque holds up to 25 C outside, 84 % of it at 40 C: that limit is in no simulation.
- Energy in a year: `energy.json` (`node run/energy.mjs`), 64.4 GWh at the reference site with the published efficiency, 62.9 with those losses; ready to run 95 % of the time (assumed), no other turbine near. Everything that goes in and rows to add up again stand in the file. Figures of 67.9 and 66.4 told on 24 December had no down time in them.
