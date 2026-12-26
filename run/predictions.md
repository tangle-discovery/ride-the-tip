# Written before the runs

Committed before any case of `run/cases.mjs` and before any OpenFAST run of `run/openfast.py`. The masses (`mass.md`) and the beats (`campbell.md`) were known already; they are not predictions.
Nothing is changed here afterwards. How it came out is in `README.md`.

## The machine in the pictures, whole cases
1. Start from standstill in 12 m/s: power within 100 to 200 s; the blades go past stall while the rotor stands and turns slowly, so the core will call itself not valid there.
2. Normal running: mean power within 1 % of the published machine at 8, 12 and 18 m/s, because weight does not change the mean air load. Tower-foot swing larger than on the published machine, by 10 to 30 %, because the tower's own beat falls from 0.171 to 0.140 Hz, nearer to one turn (0.126 Hz) and to the waves.
3. Blade root edgewise swing 4 to 5 % larger (weight x arm).
4. Operating gust at 11 m/s: the tower foot peaks between 300 and 400 MNm; nothing breaks.
5. Emergency stop with the grid gone at 12 m/s: rotor speed peaks 10 to 20 % over rated, less than on the published machine because the rotor is 11 % heavier to turn; the tower swings back past upright and its foot sees a moment into the wind above 100 MNm.
6. Storm, parked, 50 m/s and 9 m waves: the highest sea-bed moment of all cases; blade loads below those in the gust.
7. Closest pass of a blade to the tower: in the gust case, above 5 m by the core.

## This core against OpenFAST, both with the drawn weights and stiffness, blades that cannot twist
Turbulent wind and waves together at 12 m/s, after the start is forgotten:
8. Means of power, thrust, blade root within 3 %. Spread of the blade root within 5 %, of the tower foot within 10 %, of the sea-bed moment within 10 %; peaks within 10 %.
9. The worst miss will be sideways at the tower foot (little damping, so small differences last): 15 to 40 %.

Emergency stop with grid loss, same steady wind, same waves:
10. Highest rotor speed within 0.15 rpm. Lowest tower-foot moment (the swing back) within 15 %. Blade root lowest within 15 %.

## Added before the longer runs (24 December, second round)
Known when this was written, so not predictions: the seven cases once each on a first weighing, in which the emergency stop pushed the tower ring at 106 m past its 183 MNm; and the ring in six winds on the published machine (140 to 154 MNm). The parts are being repaired since, so the final weights differ from those.

Ten more winds and seas (seeds 101 to 110) for three machines: as drawn, drawn weights on published stiffness, published.
11. Emergency stop with grid loss: the drawn machine passes 183 MNm at the ring in at least 3 of 10 winds, the published one in at most 1. Drawn weights on published stiffness come within 5 % of the drawn machine: it is the weight, not the wall.
12. Normal running and storm: no limit passed in any wind, on any of the three.
13. Swing of the tower foot (standard deviation, middle of ten winds) on the drawn machine 10 to 30 % over the published one at 12 m/s.
14. From wind to wind the highest tower-foot moment of ten minutes varies by less than 15 % either side of the middle.

OpenFAST with BeamDyn blades (they bend and twist), drawn weights and stiffness, against this core with its own quick twist, three winds of ten minutes at 12 m/s:
15. Means of power within 3 %, thrust within 4 %, blade root within 5 %; mean tip twist within 0.5 degrees.
16. Peaks of the blade root within 12 %, of the tower foot fore-aft within 12 %. The worst miss is again sideways at the tower foot.
17. BeamDyn with the wake that takes time (DBEMT_Mod 2) drifts away as in `analysis/openfast/run_twist.py`: mean power more than 10 % low.

A fault found in the core by the comparison with OpenFAST (24 December): the edgewise root moment in the emergency stop came out two to three times too high (64 against 21 MNm). The reading of the blade root left out the push of the blade's mass when the rotor itself speeds up or slows down, and the part of it from the nod of the tower top. In a stop the three roots together read up to 178 MNm where the hub they turn takes only 4. The motion is not touched, only the reading (and the blade strain and the breaking check that use it). Written before the mended core was run:
18. The three edgewise roots together then equal what turns hub and generator, within 1 MNm at every step of the stop; the highest edge moment of the stop comes within 10 % of OpenFAST's; the flap peaks in all cases move by less than 3 %; the edge peaks at 12 m/s (now 6 to 8 % high with stiff blades) come within 4 %.

Written before the two runs with a new start (24 December). OpenFAST started with the tower upright sideways, though the generator's torque leans it 0.2 m; it swung about that lean for minutes (hardly any damping), and this core swings from its own start the other way. So the sideways miss was mostly two different starts, not two different answers.
19. With OpenFAST started leaning, the sideways peaks at the tower foot in turbulence at 12 m/s come within 15 % (17 % low before, spread 34 % low), the two follow each other better than 0.5 (−0.31 before), and in the stop the sideways peak comes within 20 % (33 % low before).

Asked for by the strength work, written before the runs: the published machine at 24 m/s, 600 s, one wind of extreme and one of normal turbulence, OpenFAST with ElastoDyn blades against this core with blades that cannot twist, `analysis/openfast/run_hub.py`.
20. The bending moment at the hub, added up from the three blade roots: mean within 8 %, highest within 15 %, the two follow each other better than 0.85. The core is the higher one. OpenFAST's own shaft moment lies 5 to 12 % above the sum from the roots, because of the 4 m from the axis to the roots.

The stop with two rates in both codes (blades out at 2 degrees a second for 2 s, then 0.5), first weighing, written before the runs:
21. The blade angles of the two codes stay within 0.5 degrees. Highest rotor speed within 0.15 rpm, tower foot swing back within 10 %, blade root within 8 %, with blades that cannot twist and with BeamDyn. The swing back of the foot is 25 to 40 % smaller than at 2 degrees a second all the way, in both codes.

Does the tuned damper in the tower's top earn its place (31 t, `run/damper.py`)? OpenFAST, drawn machine of the first weighing, waves square to the wind, damper tuned to 0.1415 Hz with 7 % of its own damping. Written before the runs. Compared with the same 31 t as dead weight; ranges are the fatigue ranges with slope 4.
22. With room without end: sideways range at the tower foot 35 to 55 % smaller when idling at 10 m/s, 20 to 40 % when running at 12 m/s, 10 to 30 % in the storm; fore-aft less than 5 % in all of them. In the emergency stop the first swing back changes by less than 5 %, the sideways range falls by 20 to 40 %.
23. The mass swings further than its 330 mm in the storm (over 1 m) and in the stop, and near it when idling (0.3 to 0.6 m). With the stops most of the gain in the storm is lost and at least two thirds of it stays when idling.
24. As drawn (rods of 8.6 m, 0.17 Hz) it does less than a third of what the tuned one does: it is out of tune with the 0.141 Hz of this tower.
25. Leaving the 31 t out raises the beat by 1 % and changes the ranges by less than 5 % in either direction.

The first set for the damper (65 runs) is thrown away for the parked cases: the tower started upright there, swung fore-aft for many minutes, and the damper was credited with ending that swing (98 % less fore-aft range when idling). The second set starts from the mean lean. Seen in the first set and so no prediction: sideways, tuned with 330 mm 39 % less when idling at 10 m/s, 60 % less at 12 m/s, nothing in the storm; as drawn 27 and 48 % less, far more than prediction 24 allowed.
26. Second set: the sideways gains stay within 8 points of the first set. Fore-aft the tuned damper gains less than 25 % when idling and less than 15 % in the storm. With 0.9 m of room the gain sideways grows by 5 to 15 points when idling at 18 m/s and stays under 10 % in the storm.

The stop in the second damper set is run again: its run for the lean had itself been stopped at 120 s, so the stops started from the lean of a parked machine; and one sea is too few. Now the lean of the machine at power, three seas. Written before the runs, with the one sea of the second set known.
27. Fore-aft at the foot the range and the highest moment again change by less than 3 % with any damper. Sideways the range at the foot falls by 20 to 45 % with the damper as drawn and with the tuned one, and the two differ by less than 10 points. The 330 mm are passed in every sea.

Running at 12 m/s with the waves along the wind and 30 degrees off, three seas each, because waves square to the wind are rare. Written before the runs.
28. Waves along the wind: any damper takes less than 12 % off the fore-aft range at the foot and at 102 m; the sideways range without a damper is less than half of the one with waves from the side (74 MNm at the foot without the 31 t). At 30 degrees the sideways range lies between the two, and the damper as drawn takes 40 to 60 % off it.

Asked for before the damper's verdict is final. Written before the runs (`run/damper.py`, cases y.., even.., odd..). Life: curve D in air with two slopes, factor 3 (as `analysis/support/strength.py`), summed over 6 to 22 m/s, Rayleigh wind with a mean of 10 m/s, all wind from one side. Waves with the wind 60 % of the time, 45 degrees off 35 %, square to it 5 % (assumed; only the 5 % above 60 degrees has a source, read second hand).
29. Tower foot without the damper: the worst point of the wall lies fore-aft or 30 degrees from it, not at the side. At the side its life is over 100 years with factor 3. With the damper as drawn the life of the worst point grows by less than a quarter.
30. At 102 m the worst point is fore-aft too, and below 25 years with factor 3 on the walls of the first weighing, with the damper or without it.
31. Rotor out of balance (one blade 0.5 % heavier, two blades 0.3 degrees off in pitch), beat 5 % above one turn: without a damper the sideways range at the foot is at least 1.5 times that of the balanced rotor; with the beat 8 % above, at least 1.25 times. The tuned damper brings both back to the balanced machine without a damper or below; the one as drawn does half of that.

The moment that turns the nacelle on the tower, taken at the yaw bearing with every force in it (`run/yaw.mjs`), drawn machine of the first weighing. Written before the runs; known: the sum of blade roots gave 62.7 MNm once in 24 m/s with extreme turbulence, published machine.
32. The whole moment at the yaw bearing in that same run lies within 10 % of 62.7. With three more seeds and 8 degrees of yaw error either way the highest at 24 m/s reaches 65 to 85 MNm; the yaw error itself moves the middle of the highest values by less than 15 %.
33. One blade stuck while the two others feather after a loss of grid: 40 to 80 MNm at 24 m/s, which with the factor 1.1 of a fault stays below the extreme turbulence with 1.35.
34. Parked in 50 m/s with 8 degrees of yaw error: below 40 MNm.
35. OpenFAST's yaw bearing moment in the same wind: highest within 15 %, spread within 10 %.

Why the blade root swings 10 to 13 % less in this core than in OpenFAST at 24 m/s (11.4 against 12.8 MNm, published machine). Already known from `validation/hub_moments.json`: with blades that cannot twist the core has 12.2, so about 7 of the 11 % are the twist, which OpenFAST's simple blade does not have. Written before the runs (`validation/root_swing.py`):
36. OpenFAST with blades that twist (BeamDyn) swings 5 to 10 % less than with its simple blade at 24 m/s, 4 to 8 % less at 18 m/s, and this core comes within 5 % of it at both. Unsteady air on the profile is worth 1 to 4 %, the lag of the wake less than 3 %. Wind and pitch angle are the same in both (sd within 1 % and 6 %).

Changed before any of the runs for the year came back: the split of wave directions. The archetype site that comes with the reference turbine gives it from measured data (East Coast of the USA): at 10 m/s the waves lie within 22 degrees of square to the wind in 20 % of the time, at 18 m/s in 9 %, far more than the 5 % assumed above. The sum is made with both. Expected with that site: at the foot the side of the wall still lives longer than the lee side, by less than twice.

Also changed before the runs for the year: their sea is now the expected one of that same site. Its waves are lower but shorter than our assumed ones (14 m/s: 2.2 m and 7.5 s against 2.6 m and 9.8 s), so they beat almost in time with the tower (7.0 s). Expected: more swing sideways than with our sea, although the waves are lower.

Written before the trial of the whole chain (first weighing): one case with the waves 45 degrees off the wind, 12 m/s, blades that cannot twist, OpenFAST beside this core.
37. Sea bed sideways: spread within 20 %, highest within 20 %; fore-aft as in the case with waves along the wind, within 10 %. Sideways the two follow each other better than with waves along, because the waves now drive it: over 0.5.
The damper's cases for the year, the rotor out of balance, the other wave directions and the stop again (27 to 31), the blade root one effect at a time (36) and OpenFAST's yaw moment (35) were never run: the work was brought to its end on 24 December, and the damper goes. Of 32 to 34 only two winds came back.

Written before the first run of the four cases that OpenFAST had not seen yet (8 and 18 m/s in turbulence, the operating gust, the storm), weights of today's solids, blades that cannot twist.
38. 8 m/s: mean power within 3 %, mean root moment within 4 %, highest tower-foot moment within 10 %.
39. 18 m/s: means within 4 %, spread of the blade root 2 to 8 % smaller in this core (at 24 m/s it is about 5 % smaller), highest root moment within 10 %.
40. Gust of 4.1 m/s on 11 m/s: highest tower-foot moment 3 to 12 % lower in this core, rotor speed within 0.1 rpm.
41. Storm, parked: the worst of the four. Highest sea-bed moment within 20 %, tower foot within 25 %; the speed at which the free rotor drifts differs by more than a third, and the blade roots by up to 30 %.

The stop with two programs (below 10 degrees 2 degrees a second for 2 s, then 0.5; above 0.5 all the way) on the new walls of the tower, as asked by the strength work. Known: the strength work finds at most 0.94 in the cases it ran. Written before the runs at every wind (`run/stop_check.mjs`).
42. In turbulence the highest share lies between 0.80 and 1.02, at 13 to 16 m/s, where the blades stand near the switch, and in one or two of 110 runs it may pass 1. Rotor speed at most 9.6 rpm, highest in the gust. The gap to the tower stays over 12 m.
43. OpenFAST against this core in the same stops: rotor speed within 0.1 rpm, worst share within 8 %, and both agree on which cases hold.

The first check of the two-program stop (24 December, farm job stopw1) is withdrawn for this core: `run/stop_check.mjs` ran with `protect: false`, which lets go of the generator but never gives the order to turn the blades out, so the usual controller went on moving them. Its shares and rotor speeds for this core meant nothing; the OpenFAST side was not touched by the fault. With the order given, the same stop at 8 m/s gives 7.28 rpm against 7.34 in OpenFAST (a short run, loss at 3 s). The script now stops with an error when the blades do not stand where the program wants them 20 s after the loss. 42 and 43 are scored on the repeat; what OpenFAST showed in ten runs was known by then.
Written before the repeat (all winds, three moments of the gust and two winds of turbulence in both codes, head 1,308 t and 1,550 t).
44. The two codes come within 0.3 rpm and 12 % of the share in even wind and in the gust. This core then also passes 1 in the gust near 24 m/s, or comes within 0.05 of it.
45. OpenFAST passes 1 at 20 to 24 m/s in the gust, for one or two of the three moments, and in no even wind. With the head of 1,550 t the worst share is 0 to 0.05 higher.

36 is scored: at 18 m/s the twisting blade swings 8.4 % less (said 4 to 8 %) and this core lies 6 % above it (said within 5 %); at 24 m/s the twisting blade swings 30 % MORE than the one that cannot twist, not 5 to 10 % less, and 51 % more than this core. A plain miss. Unsteady air 1 to 2 % and pitch and wind as said; the lag of the wake 6 to 7 %, not under 3 %.
Written before the runs that ask why (farm job bend24b; published machine, 24 m/s, one wind, 240 s; the deck has blade damping of 0.084 to 0.3 % of stiffness (mu 0.00084 to 0.00299 s) and its solver the strongest numerical damping there is, rhoinf 0). What means what:
- The root swings in a wind without turbulence and grows or holds by itself, at one frequency that is one of the blade's own (computed: flapwise 0.54, edgewise 0.73, second flapwise 1.60, second edgewise 2.28 Hz; twist worked out from the sections afterwards), and pitch and rotor speed do not lead at that frequency: the blade feeds itself. If it is still there with half the time step, and more structural damping makes it smaller: real in that program, not a fault of the numbers.
- It goes or changes by more than a tenth with half the step or with rhoinf 0.9, while the structural damping hardly matters: a fault of the numbers, and 24 m/s says nothing.
- Pitch or rotor speed swings with the root at a low frequency, under 0.2 Hz: the controller hunts.
- The even wind is quiet and only turbulence shows it: a weakly damped blade driven by the wind, or a chain of stalls; then the spectrum says which.
- 21, 23 and 25 m/s show where it starts.
46. My guess: it feeds itself, edgewise, near 0.7 Hz, starts between 21 and 24 m/s, stays with half the step, falls by more than half with three times the structural damping. This core cannot show it: its twist follows the load at once and has no motion of its own. The drawn blade does the same, a little later or weaker, because it is stiffer edgewise by nothing much.
Changed before the runs: more structural damping cannot be tried. In short trials the blade solver stops within 0.3 s at 1.3, 1.5, 2 and 3 times the published damping, at 3 times also with half the step; at the published value and at half of it it runs. So the published value lies close to where that solver fails, which already speaks for a fault of the numbers. Half the damping is run instead: a blade that really feeds itself must swing more with it; a fault that comes from the damping term must swing less.

Found when the repeat came home (24 December, 22:35 UTC): in this core the gust met the hub 1.6 to 1.95 s earlier than in OpenFAST, because `run/stop_check.mjs` and `run/pair.mjs` set it off 1.1 s early instead of 12.1 m / wind speed late. So 2.6, 5.25 and 7.9 s into the gust meant another moment here than there, and this core never ran the loss at the top of the gust. Withdrawn: this core's gust rows of the jobs stopw1, stop1308 and stop1550. OpenFAST's rows, the even winds and the turbulence are not touched: even winds agree within 4 %, turbulence within 7 %, on the worst share.
Written before this core's gust runs are made again:
47. Lost at the top of the gust, this core comes within 8 % of OpenFAST's share at every wind and passes 0.95 at 22 and 24 m/s with the head of 1,308 t; so the failure at 93 m is one of the design, not of one program.

47 is scored: with the gust at the right moment the codes agree. Over 33 gust stops this core's worst share lies 2 to 9 % under OpenFAST's, rotor speed within 0.17 rpm but for one (0.84 at 14 m/s, 2.6 s). Lost at the top of the gust at 24 m/s 0.95 against 1.04, at 22 m/s 0.93 against 1.02: a little more than the 8 % said, and 22 m/s does not pass 0.95. **Missed by a little**; the sense of it holds: the failure is the design's. New: with a head of 1,550 t and blades that twist this core gives 1.04 at 14 m/s, more than at 24 (1.01): the blades then stand near the switch of the pitch program.
48. (Before the runs, this core, twisting blades, heads of 1,550 and 1,700 t, 13 to 15 m/s with each of the two pitch programs forced.) At 14 m/s the fast program (2 degrees a second at first) gives 0.10 to 0.20 more share than the slow one, and the blades stand within 1 degree of the switch in at least one moment of loss, so a sensor one degree off decides which of the two she gets.
49. (The strength owner's, before the run: walls of `analysis/strength/results_walls_1700.json`, head 1,700 t, put in by calculation.) Worst share from 41 m up 0.85, 0.90, 0.90, 0.90, 0.92, 0.90, 0.91, 0.89; nothing over 0.95. Mine: OpenFAST's gust comes out 0.01 to 0.03 higher than that at 80 to 106 m, because its fine moments of loss find a worse one than 5.25 s and the stiffer tower swings back harder.
48 is scored. In this core with twisting blades, head 1,550 t (1,700 t in brackets): the fast program gives 0.18 to 0.26 more share than the slow one at 14 m/s (said 0.10 to 0.20: **more than said**). The blades stand at 7.4 to 7.5 degrees at 14 m/s and at 8.9 to 9.0 at 15 m/s, so it is 15 m/s, not 14, where a degree decides. Worst with the switch at 9, 10 and 11 degrees: 1.07 (1.11) in all three, at 15 m/s with the fast program; the slow one there gives 0.89 (0.93).
50. (Before the runs. Swing of the tower top once a turn, 12 m/s, one blade 0.5 % heavier and blades 0.3 degrees apart, both assumed as in run/damper.py; pile made softer until the beat is that of the strength owner's sum with soil.) Sideways 40 to 90 mm to each side in steady wind with the new walls and 1,700 t, 10 to 25 % less than today's machine at its 5.2 %; rigid pile about half of it. Fore-aft under a third of the sideways figure. In turbulence the once-a-turn part stays under a third of the whole sideways swing.
51. (Before the runs: the walls for 1,700 t, 15 and 16 m/s, the fast program forced in both codes, as a sensor reading low would do.) OpenFAST 0.88 to 0.95 at 93 m, 16 m/s a little worse than 15; this core 3 to 9 % lower with stiff blades.
50 is scored. Once a turn, to each side, 12 m/s steady, pile made softer for soil, new walls and 1,700 t (today's machine in brackets): heavy blade alone 38 mm sideways (53), blades 0.3 degrees apart alone 32 mm (46), fore-aft 49 mm (53). Sideways the two at their worst phase add to 70 mm (99); in the phase that was run they nearly cancel, 6 mm (8). So 40 to 90 mm: hit at the worst phase. 10 to 25 % less than today: 29 % less, **a little more than said**. Clamped pile about half: hit for both faults. Fore-aft under a third of sideways: **missed**, it is nearly as large. In turbulence the once-a-turn part sideways stays under a third of the whole swing: hit, 26 mm at most against 82 to 122 mm standard deviation at 18 m/s. A free swing of the model gives 0.1346 Hz for the new walls, not the 0.1338 aimed at, so its sideways figures are about 9 % too small; today's 0.1328 against 0.1325.

42 to 45 are scored on the jobs stop1308, stop1550 and gust2 (table-1 walls, heads of 1,308 t and 1,550 t; the gust rows of this core from gust2).
42: highest share in turbulence 0.85 (1,308 t) and 0.95 (1,550 t) with twisting blades, both at 16 m/s, none of 110 runs over 1: hit. Rotor speed at most 9.56 rpm in this core but 10.03 in OpenFAST, in turbulence and not in the gust: **missed**. Gap to the tower at least 16.6 m in this core, 11.9 m in OpenFAST: **missed by a little**.
43: even wind within 0.08 rpm and 3 %: hit. Gust within 0.17 rpm but for one case (0.84) and 9 %, turbulence within 0.50 rpm and 10 %: **missed**. They do not agree on which cases hold: OpenFAST passes 1 in the gust where this core stays at 0.95.
44: share hit (3 % in even wind, 9 % in the gust), rotor speed hit but for that one case; this core comes to 0.95 to 0.97 near 24 m/s, within 0.05 of 1: hit.
45: with 1,308 t OpenFAST passes 1 at 22 and 24 m/s, at 20 m/s it reaches 0.98, in one of the three moments; even wind at most 0.76: hit but for 20 m/s. With 1,550 t the worst is 1.11, 0.07 higher and not 0 to 0.05, and it passes 1 at 14 m/s and from 18 m/s up: **missed**.

51 is scored (jobs fast1516 and fast1516b, new walls, 1,700 t, fast program forced, ten gust stops). OpenFAST at 93 m 0.91 to 0.92 at 15 m/s and 0.94 to 0.96 at 16 m/s: 16 a little worse, hit; the highest, 0.96, is **0.01 above the range said** and above the aim of 0.95. This core with stiff blades 0.86 and 0.89, 6 to 7 % lower: hit. With twisting blades this core gives 0.89 and 0.90. Accepted as it stands: **aim of 0.95 missed by 0.01**, under the limit of 1, in a case that needs a pitch sensor reading low, the gust, and the grid lost at its worst moment, all at once. One gust and one wave record: a limit of this check.

46 is scored (job bend24c, one wind seed, 40 to 240 s). The blades do feed themselves: hit. Sd of the flapwise root moment at 24 m/s 17.8 MNm; with half the step 18.2, with less numerical damping 17.8, with half the structural damping 18.2: no fault of the numbers. **Not at 0.7 Hz**: 1.17 Hz with all three blades together, which grows above about 7.8 rpm, and 1.66 and 1.91 Hz running round from blade to blade, which grows in even wind too (e-fold in about 36 s) and levels off near 8 MNm. The controller does not hunt: pitch stands still in even wind. It starts between 21 and 23 m/s: hit. Three times the damping could not be run (the solver stops). The drawn blade does the same, 17.3 MNm at 1.09 Hz, but with the published twist stiffness. This core shows none of it (11.1 MNm); the likely reason is that its twist has no mass of its own.
Fatigue swing of the flapwise root moment, OpenFAST with twisting blades over this core, slope 4 / slope 10: 1.17 / 1.16 at 21 m/s, 2.45 / 2.21 at 23, 2.85 / 2.71 at 24, 3.09 / 2.80 at 25; highest moment 0.93, 1.64, 1.94, 2.35. **So loads x 1.11 are not enough from 21 m/s up.** Below 0.95 Hz the fatigue swings, both ways, are 0.88 to 1.06.

49 is scored for blades that cannot twist (job w1700, 61 OpenFAST runs, none failed; the program as it really switches). Highest share at 15, 28, 41 ... 132 m: 0.85 0.86 0.88 0.92 0.92 0.92 0.94 0.92 0.88 0.88. Nothing over 0.95: hit. 0.02 to 0.03 above the strength owner's figures from 41 to 106 m, as said (0.01 to 0.03), below them at 119 and 132 m. The worst is 23 m/s, lost 4.6 s into the gust, not 5.25 s. Four stops with twisting blades follow in the job w1700bend.
52. (Before the runs, job w1700t16: the same walls and head, the grid lost in turbulence at 16 m/s, six seeds, blades that cannot twist.) Highest share in OpenFAST 0.88 to 0.90, at 132 m (the lead's guess and mine).
53. (Before the runs, job w1700bend: 14 m/s lost 4.85, 5.1, 5.35 s into the gust and 22 m/s at 5.1 s, blades that twist.) OpenFAST 0.88 to 0.93, 3 to 8 % above this core (0.85 at most).

52 is scored: the six seeds give 0.76 to 0.90 in OpenFAST, the highest at 132 m: hit. This core with stiff blades 0.77 to 0.84, with twisting ones (blades at 8.3 to 12.3 degrees at the loss, so both pitch programs) 0.81 to 0.89.
