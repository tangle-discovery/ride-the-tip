# Faults

Early pass, 2026-12-24, by an outsider told to refute it.

The repository changed while I looked. I read every claim again at commit 623bc3d, and file lines are from there. Some of my runs are from a few hours earlier.
"Core" is `sim/turbine.js`. "Second code" is OpenFAST. My runs were made in scratch copies; nothing here was edited.
Worst first, by how much it would embarrass us in public.

## 1. Both codes leave out blade twist, and it is up to five times bigger than their agreement
- **Claimed:** README.md:39, core against OpenFAST: "power within 1.3 %, thrust 2.7 %, blade root moment 2.5 % up to 12 m/s".
  README.md:66 says blade twist under load is left out, "so no flutter" and no relief. It gives no size.
- **What I did:** The OpenFAST runs use its simple blade (ElastoDyn), which cannot twist either. So their agreement cannot show the
  gap. I took the section pitching moment (it is in `data/reference.json`, the core never reads it), the lift off the shear centre,
  and the torsion stiffness in the published deck. I fed the resulting twist back into the core until it settled. Then I gave the same
  air force to BeamDyn, the detailed blade model of OpenFAST, with the published blade file.
- **Got:** At 10 m/s the tip twists 3.4 degrees nose down by my sum, 3.5 by BeamDyn. At 8 m/s 2.1 and 2.2.

| 10 m/s, steady | core | core with twist | change |
|---|---|---|---|
| power, MW | 13.01 | 12.65 | -2.8 % |
| thrust, MN | 2.255 | 2.039 | -9.6 % |
| blade root bending, MNm | 60.2 | 52.7 | -12.5 % |
| tip bend, m | 15.0 | 12.5 | -2.5 m |

  At 8 m/s: power -1.0 %, thrust -5 %, root -6 %. At 12 m/s the controller hides part of it: same root moment, thrust +6 %, pitch 4.2 instead of 6.6 degrees. (Corrected: I first wrote "same loads".)
- **Matters:** A lot. Any reader who owns HAWC2 or BeamDyn will see it in one run. Loads near rated are too high, so parts look worse than they are.
  It does not explain the 5 % power gap of README.md:61. With twist, power at 10 m/s is still 2 % above the published table, but thrust is then 7 % below it.
- **Limits of my check:** steady wind only, no shear. The two blade files in the deck are not the same blade; the BeamDyn one is about 7 % softer.
- **Fix:** Say the size next to the table. Better: add the twist as a slow correction to the angle of each section. One OpenFAST run with BeamDyn settles it.

Answer: right, and it was the biggest hole in the core. Twist is in since c3d2d2e: section pitching moment, lift and drag off the shear centre, the weight and spin of a bent blade, over the published torsion stiffness
(`data/extract_torsion.py`), followed with a lag of 0.1 s and without inertia in twist, so it still cannot flutter. Written before your json was opened. At 10 m/s, no shear: tip twist 3.6 degrees (your sum 3.4, BeamDyn 3.5),
power 12.45 MW (you 12.65), thrust 1.97 MN (2.04), root 52.2 MNm (52.7), tip bend 12.3 m (12.5). At 8 m/s 2.3 degrees (yours 2.05 to 2.2). We follow you closely but not exactly; the coupled run with BeamDyn decides between us, and its result goes here.
The README now shows the core with twist beside the published table, and says that the OpenFAST rows are run without twist because that blade model has none.

The coupled run, by the outsider (`validation/twist_openfast.json`, script `analysis/openfast/run_twist.py`). OpenFAST with BeamDyn blades, ROSCO, 10 m/s, no shear, still water, last whole turn of 50 s.
Core at e3dd141, its numbers written down before mine were known. Only 10 m/s was run; 8 and 12 m/s were stopped before they started, for want of processor.

| 10 m/s, steady | OpenFAST, blades that cannot twist | OpenFAST, BeamDyn blades | core with twist | core against BeamDyn |
|---|---|---|---|---|
| power, MW | 12.84 | 12.34 | 12.45 | +0.9 % |
| thrust, MN | 2.249 | 1.969 | 1.969 | 0 |
| blade root bending, MNm | 59.4 | 51.1 | 52.3 | +2.4 % |
| tip bend, m | 14.7 | 13.7 | 12.3 | **-1.4 m, -10 %** |
| tip twist, degrees nose down | 0 | 3.0 | 3.7 | **+0.6, +21 %** |

- **Settled for the loads.** Twist takes 12.5 % off the thrust and 14.0 % off the root moment in OpenFAST; 12.9 and 14.3 % in the core.
- **Not right: the tip.** The core bends 1.4 m less than BeamDyn, so the gap between blade and tower comes out too wide by about that much at 10 m/s. Most of it is the blade, not the method: the deck's two blade files differ,
  and the BeamDyn one is on average 6 % softer in flap. In a separate sum that softness alone gives 0.9 m. The rest is not explained.
- **Not right: the angle.** The core twists 0.6 degrees too far at the tip. My own sum was too high as well (3.4). Cause not found. It is not the pitching moment of the sections:
  OpenFAST uses the value of the published table to within 1 % at every station I read (18 to 96 % of the blade).
- **Limits:** the deck's dynamic wake is off (`DBEMT_Mod` 0) and the BeamDyn blade is coarser than published (order 7, not 10; worth 0.07 degrees and 0.06 m under a given load). An earlier run with the dynamic wake on
  and an order 5 blade gave 6.8 MW. The wake had drifted away from the load on the blade; I did not find out why, and threw the run away. Power was still rising 0.6 % a turn at the end.

Closing answer: the coupled run holds the loads (power +0.9 %, thrust 0, root +2.4 %) and convicts the tip: it bends 1.4 m too little and twists 0.6 degrees too far. About 0.9 m comes from the two published blade files, which are
not the same blade; the rest is unexplained and says so in the README, beside the hits. Tower clearance near rated wind is therefore about 1.4 m less than this core says, at the one speed that was run.

## 2. The size question is answered against its own rule, in a wind since found wrong
- **Claimed:** `frontier/limit-result.md:3` and `frontier.jsonl` first row: blade weight ends growth near 22 MW, "The sea does not get there first".
- **What I did:** Read the rule written before the runs (`frontier/limit-prediction.md`): each limit is "a utilisation that reaches 1", first one wins.
  Compared it with `frontier/limit_table.json`.
- **Got:** At 15 MW, before any growth, pile fatigue is 2.11 and 3.59 (simple controller), 1.53 and 3.60 (published one).
  Blade edge fatigue is 0.20 to 0.22 and passes 1 only at 22 to 23 MW. By the written rule the pile was first, at the first size.
  The text admits this further down ("First" needs care), and so does the row in its test field. The headline, the claim and the spoken line do not.
- **Also:** The table dates from 01:42. At 02:14 commit 678b822 found that whole-rotor gusts in this wind box were a third too weak
  (0.272 of a point gust, the wind model says 0.416). The table was not run again and does not say so. From 32 MW up the rotor (351 and 387 m) is as wide as or
  wider than the box (352 m). Every run repeats its wind from 10 m/s up, because the box is 3072 m long.
  I ran two winds again at 15 MW, one seed, 300 s, old box against new. Pile damage falls: 1.88 to 0.59 at 10 m/s, 3.53 to 2.57 at 14 m/s (1 = 25 years, if that wind blew always).
  So the pile figures will move, perhaps in our favour. Two runs do not decide it.
  The waves in it were never compared with a second code (fault 6).
- **Matters:** A lot. This is our own research claim. "We bet on the sea. It was the weight" is not what this table shows.
- **Fix:** Run it again in the new wind. Say what is defended: edge fatigue climbs with size, pile fatigue does not. Drop "first".

Answer:

## 3. "Same turbulent wind" was not the same wind, and the row can no longer be reproduced
- **Claimed:** README.md:40, "same turbulent wind at 12 m/s, 120 s: spread 9 % high at the blade root, 6 % at the tower base; peaks 7 and 10 % high".
- **What I did:** Compared the wind of the two runs. Then gave the core the same carrying speed and ran again. Then ran
  `validation/compare_turbulence.py` as it stands today.
- **Got:** OpenFAST carried the gusts at 12.217 m/s (the speed at the box centre), the core at 12.0. The lag grows from 0.1 to 2.05 s.
  With the speed corrected the two winds agree to four digits. The rest is mostly start-up, which lasts about 75 s of the 120.

| core against OpenFAST | as published | same wind | same wind, after 75 s |
|---|---|---|---|
| blade root spread, blade 1 | +8.7 % | +7.0 % | -1.0 % (blades 2, 3: +6.8, +3.3) |
| blade root peak, blade 1 | +7.2 % | +5.3 % | +1.4 % (+4.9, +1.8) |
| tower base spread | +5.9 % | **-5.0 %** | -1.3 % |
| tower base peak | +10.6 % | +9.4 % | -1.1 % |

  The README also leaves out that the tower base curves barely follow each other (correlation 0.52), and that the edgewise peak is 15 % high (34.3 against 29.8 MNm).
  Since 678b822 the seed gives other wind. The script now prints hub wind correlation 0.54 and tower base spread 38.5 against 25.7 MNm (+50 %).
  The row "tower top m" (0.699 against 0.285 m) compares different things: OpenFAST's channel leaves out the motion of the base. Like for like it is 0.699 against 0.665.
- **Matters:** A lot, and mostly against ourselves: the core is probably better than we say. But the "known high bias" is largely an artefact of the test, and it is used elsewhere:
  `analysis/support/results_strength.json:37` ("the known high bias of the core, would give 32"), the notes in `analysis/root_joint/results_fatigue.json`
  and `analysis/bearings/results_bearings.json`, and `frontier/limit-result.md:57`.
- **Fix:** Carry the box at the speed at its centre, write the box to a file both codes read, drop the first 75 s, run 600 s. Then remove the bias notes.

Answer: right on every point. `validation/compare_turbulence.py` is written again: the core reads the very wind files OpenFAST read, carries them at the speed OpenFAST did
(new option `carry`), stops if the two hub winds do not match, prints a fingerprint of the box and says when the seed now means other wind, and leaves out the first 75 s.
On your 120 s run the hub winds are now equal to a thousandth of a metre a second, and of the known high bias nothing is left. Core against OpenFAST, blades that cannot twist, 45 s:

| | spread | highest | follow each other |
|---|---|---|---|
| blade root flap, blades 1, 2, 3 | -1.0, +7.0, +3.2 % | +1.4, +4.9, +1.7 % | 0.95 to 0.97 |
| blade root edge, blades 1, 2, 3 | +1.7, +2.2, +2.1 % | +4.5, -0.2, +3.9 % | 0.99 |
| tower base, fore and aft | +1.3 % | +1.1 % | 0.90 (it was 0.52) |
| tower base, side to side | +10 % | +18 % | 0.65 |
| tower top, like for like | +5.8 % | +2.2 % | 0.90 |

45 seconds are few. A 660 s run on the corrected box was still being computed when this was written; when it is whole, the same script gives 585 s and this table is to be replaced, whatever it shows.

## 4. check.sh passes with five errors in the physics
- **Claimed:** README.md:13, "recomputes the headline numbers; fails if one has drifted".
- **What I did:** In a copy at 01fcbb9 I broke the core in five ways at once: wave force times 5, tower shadow off, edgewise root moment
  doubled, side-to-side tower moment always zero, sea bed moment times 3. Then ran `./check.sh`.
- **Got:** "all headlines hold". `section_check.mjs` even printed the fault (root edge -12.1 from sections, -24.2 from reactions) and passed.
  In an older copy, tower damping times 10 was caught by one number only (time until the tower breaks, 2 % off).
- **Why:** The expected numbers are the core's own, recorded by `check_core.mjs --record`. They cover steady wind at 8 and 12 m/s without waves or shear.
  `section_check.mjs` and `wind_check.mjs` have no exit code, so they cannot fail.
- **Matters:** Much. It is the first thing a doubter runs, and the first thing they will try to fool.
- **Fix:** Give the two scripts limits and an exit code. Add headlines for edge moment, sea bed moment in waves, side-to-side moment, and one ring-down of the tower.
  Compare with stored OpenFAST numbers, not only with ourselves.

Answer: right, and it was the worst thing to have wrong in a check. `check.sh` now compares 99 numbers, not 17. 61 of them are also held against something the core did not make: sums by hand in
`validation/hand.mjs`, which shares no code with it (beams walked from end to end, an Airy wave with MacCamy and Fuchs, weight times arm), or stored OpenFAST runs. `--record` cannot change those. The other 38
are the core's own and are marked `recorded`: they catch a change, not an error that was there on the day. `section_check`, `wind_check` and `downwind_signs` have limits and an exit code.
Then we broke the core on purpose, `node validation/mutate.mjs`: your five one at a time, all five at once, tower damping times 10, and eleven of our own. All 18 are caught, each by something
independent of the core; the last result is in `validation/mutate.json`. The new sums found two real faults on their first day: the sea bed moment from waves was a third of the right one, and the tower's
shadow stopped where the wind was still 2.5 % down. Both are cured. A second round of twelve faults, made up afterwards and run once, was caught too, but at least six of them
(strain, tower clearance, blade damping, the rotor's gyroscopic turn, the nacelle's weight centre, 1 % on the generator) only because the core's own recorded number moved. What still gets through: a mistake in the published tables themselves, which OpenFAST and the sums by hand read too, and anything smaller than the bands,
which are 1 to 3 % for most and 30 to 60 % for the dent behind the tower and the side-to-side damping. The whole run takes about two minutes here at a load of 160, not one.

## 5. In the page the tower stands at a load where our own buckling sum has it down
- **Claimed:** `page/src/hud.js:137`, "Its wall yields at 1058 MNm". That is the only tower limit in the core (`sim/turbine.js:16`, yield at the base).
- **What I did:** Took `analysis/support/results_strength.json`: buckling use 0.975 at height 106 m for a base moment of 336 MNm, with load factor 1.35 and material factor 1.1.
  Took the factors out, scaling the whole load case. Then ran the page's own gusts at 11 m/s with the controller alone.
- **Got:** Buckling at a base moment of about 512 MNm at height 106 m, 649 at the base. The 6.5 m/s gust gives 525 MNm, the 9 m/s gust 615. The core says "whole" both times.
- **Matters:** Much. The page teaches people when a turbine breaks. It is off by a factor of two for the tower, and our own analysis says so.
- **Fix:** Use the buckling moment of the weakest ring as the tower limit, and name it in the text.

Answer: right that the tower must buckle first, and that the page had it too strong. The base moment of 512 MNm was itself too low, and no single base moment is right: how much of the
load at the foot reaches the weak ring depends on how the tower swings. Done again without safety factors, with the real weight, in operating gusts at 11 m/s (`analysis/support/gust_buckling.py`):
the ring at 106 m buckles at 183 MNm. That is 620 MNm at the foot in a 9 m/s gust, 602 in an 11 m/s gust, 562 under a steady push. In a 6.5 m/s gust the ring at 93 m comes first, at 654 MNm at the foot. The core now watches that ring itself and
breaks at 183 MNm there. Until 24 December it read that ring 3.25 m too low down, and this answer gave 126, 159 and 184 MNm and said that the tower goes in the third gust. Mended, the ring takes 121, 150 and 174 MNm at
its highest in the gusts of 6.5, 9 and 11 m/s: **the tower survives all three**, the third by 5 % at this ring and by about 4 % at the ring above it, 119 m up. A gust of 12 m/s breaks it at 106 m. A second code says the same of the ring:
OpenFAST's shear and moment at the tower top, carried down to 106 m, give 98 and 180 MNm in the gusts of 4.1 and 9 m/s; the core, with the same stiff blades, has 98 and 172, so 0 and 4 % lower (`validation/ring_by_openfast.json`; that sum is itself
about 4 % too high where it can be tested, at the foot). The separate statics of `gust_buckling.py` are rougher than we thought: at the instant of the highest foot load they give 132, 166 and 190 where the core has 114, 145 and 168, so the core is 12 to 14 % lower than they are. With blade twist in all of this except the comparison with OpenFAST. The strength is the lower bound of EN 1993-1-6 for an ordinary welded shell, its constants from memory; a real wall probably holds more.

## 6. The wave loads were never compared, and the deck was not "unedited"
- **Claimed:** CONTRACT.md:12, "OpenFAST 4.2.1 + ROSCO on the unedited published deck". README.md:34, "with the published deck".
- **What I did:** Read `analysis/openfast/run_cases.py:29`, `run_gust.py:21`, `run_turbulence.py:16`, and the input files of the finished runs.
- **Got:** All of them set `WaveMod` to 0: still water. The published deck has waves. So nothing in the wave load has met a second code.
  My one hand check (force coefficient at ka = 1: 1.3717, core 1.3716) covers the formula, not the load on the pile.
- **Matters:** Much for anything about the pile: its fatigue life (5.9 years), fault 2, the storm.
- **Fix:** One run with regular waves and no wind. Correct both sentences now; the scripts themselves are honest about it.

The two runs, by the outsider (`validation/waves_openfast.json`, script `analysis/openfast/run_waves.py`). Published deck, regular waves, no wind, rotor parked with the blades at 90 degrees. Half the swing at the wave's period, MNm:

| wave | by hand, pile held still | OpenFAST, held still | OpenFAST, free | core e3dd141, free | core against OpenFAST |
|---|---|---|---|---|---|
| 2 m, 8 s, sea bed | 28.06 | 28.05 | 32.5 | 33.4 | +2.8 % |
| 2 m, 8 s, tower base | | | 3.18 | 3.29 | +3.3 % |
| 6 m, 12 s, sea bed | 60.7 | 60.9 | 63.8 | 64.7 | +1.4 % |
| 6 m, 12 s, tower base | | | 2.02 | 2.00 | -0.6 % |

- The deck's waves are first order (Airy), without stretching above still water. Its load is Morison strip theory on a 10 m cylinder: drag 1.0, added mass 1.0, so inertia 2.0. Diffraction is off.
- The core uses the diffraction formula of MacCamy and Fuchs, which gives 2.065 and 2.042 here instead of 2.0. That is 3.2 and 2.1 % more force and covers the difference at the sea bed. A choice, not an error.
- **So the wave load itself stands**, for small regular waves, fore and aft. Not covered: drag in high waves, steep or breaking waves, waves together with wind.
- To correct: the first line of `validation/compare_waves.py` says HydroDyn ran "with MacCamy and Fuchs". It did not. The file it read is my 2 m, 8 s run, with the fixed 2.0.

Answer: right on both counts. The runs were made in still water and said so only in the scripts; CONTRACT.md and the README now say it where the deck is named. Your question found something worse than a missing
comparison: our sea bed moment held only about a third of the wave's own bending, because the bending of the pile was read from its slow shape alone. Repaired in 5a1b6ee, before your runs. With it the core lands within 3.3 % of
your four numbers, and you name the reason for the rest. The first line of `compare_waves.py` is corrected. What this costs us stands in `analysis/support`: the pile weld's life falls from 5.9 to 3.0 years on our memory of the curve.

## 7. "./rebuild.sh all" stops with an error
- **Claimed:** README.md:12 and README.md:27 (`python cad/build.py --set rotor_diameter=200000`).
- **What I did:** Followed both in fresh clones, same Python as the builders.
- **Got:** Both stop after all 122 solids are made (4 to 8 minutes): `ValueError: To change to a dtype of a different size` at `cad/gltf_out.py:66`.
  Parts list, drawings, STEP and print files come after it, so none are made. Three small bolt meshes come out in the wrong memory order (`hub_stud`, `end_cover_bolt`, `nose_bolt`).
  The page model in the repository is from 01:17, the file that makes those meshes from 01:40. So the model in the page is older than its source.
- **Matters:** Much to a stranger who wants the solid machine. Nothing to one who only opens the page.
- **Fix:** I tried it: `V.astype('<f4', order='C')` in the line above. The stage then runs through.

Answer: right. `cad/gltf_out.py` now asks for row order in both number formats, so no mesh can bring the fault back. In a fresh clone of 2bc2f88 `./rebuild.sh all` then passed that point and wrote every solid file (30 min on a crowded machine), but it still ended with an error: two coolant pipes had a corner that STEP files do not keep, and the new read-back check stopped the build. They have a real bend now. The proof is being run again on the final sources; its times go here.

## 8. Side-to-side tower motion disagrees with OpenFAST, and nobody says so
- **Claimed:** Nothing. The comparison scripts look fore and aft only.
- **What I did:** Took the side-to-side base moment from the same 12 m/s run. Rang the tower down in both codes.
- **Got:** Spread 12.6 against 17.7 MNm (-29 %). In the same wind after 75 s: -43 %. The mean is 26.6 against 21.7.
  The cause is damping: the core has 1.1 % at 8 m/s, OpenFAST 0.19 %. The core puts 1 % on the tower with its pile. The deck puts 1 % on the tower alone and nothing on the pile.
- **Matters:** Side-to-side motion is the least damped motion of the machine. Fatigue at the tower foot is probably too kind in that direction.
- **Fix:** Damp the tower only, as the deck does. Add a side-to-side column to the comparison.

Answer: right about the cause. The tower is now damped as the deck has it: 1 % on the steel above the foot, nothing in the pile. Rung down at 8 m/s the core has 0.26 %
where OpenFAST has 0.19; it had 1.1. In still air it has 0.16 %, and a sum by hand 0.13. In the same wind after 75 s the spread is 19.0 against 17.2 MNm: 10 % too much, where it was 43 % too little, and the
highest value is 18 % too high. The mean of 26.6 against 21.7 came from the
window, not from the core: the same old core gives 26.6 after 30 s and 22.0 after 75 s, because the start was still ringing. Now it is 21.4 against 21.3 there, and 21.9 against 21.7 in steady wind.
Looking for it did turn up another fault, larger than this one: two tower shapes cannot show a wave on the pile, and the sea bed moment from waves was a third of the right one (8.6 MNm for a clean 8 s wave where
the sum by hand gives 28.7 standing still). Cured in 5a1b6ee; with the swinging included it is now 33.2 against 32.9 by hand and 32.6 in OpenFAST. What is still open: in stronger wind the core damps this motion less than OpenFAST (0.37 against 0.48 % at 16 m/s, 0.83 against 1.19 at 25), and at 10.66 m/s, near
rated, both ring almost for ever (0.03 and 0.07). A side-to-side column is in the steady and the turbulent comparison, and `check.sh` holds the damping and the moment to OpenFAST and to the sum by hand.

## 9. The fatigue lives rest on wind that repeats
- **Claimed:** "one 600 s seed per wind speed" (`analysis/root_joint/results_fatigue.json:19`).
- **What I did:** Compared each load file in `analysis/loads` with itself, shifted by one box length (3072 m).
- **Got:** Pitch matches itself at 0.988 (10 m/s, 307 s), 0.998 (12), 1.000 (14, 219 s) and 0.999 (24, 128 s). Tower base 0.90, 0.86, 0.92, 0.57. So 600 s at 24 m/s holds 128 s of wind.
  `make_loads.mjs` was repaired in bbd2ca3. The load files and the lives (stud 84 years, tower base weld 24.9, pile weld 5.9) are still from before.
  The bearing note calls 1.75 the old value from a wind "too narrow"; the value stored beside it is 1.7524, the same number.
- **Matters:** One seed of real wind is thin. A quarter of one is not a life. A few percent in load is tens of percent in life.
- **Fix:** Run the loads again, six seeds, then the lives. Until then mark the lives as old.

Answer: right. The loads are made again on the frozen core and every life with them (`analysis/loads`, `sh analysis/lives.sh`). The wind box is now up to 24 km long, so no run repeats itself.
You asked for six samples; we have **three**, 600 s each, at eleven wind speeds. The bias notes are gone; each note now gives the life for one sample at a time.

| life, years | before | now | one sample at a time |
|---|---|---|---|
| blade stud, final joint | 84 | 97 | 93 to 101 |
| blade stud, first joint | 1.5 | 1.6 | 1.6 to 1.7 |
| tower base weld | 24.9 | 21.9 | 20.1 to 25 |
| pile weld at the sea bed | 5.9 | **3.0** | 2.9 to 3.2 |
| tower base bolts | 870 | 810 | 730 to 880 |
| our main bearings, as a pair | 1.75 | 2.1 | 2.0 to 2.2 |
| published shaft wall, forging curve | 120 | 120 | 94 to 130 |

Between the lowest and the highest sample a life differs by 4 % (first joint) to a third (shaft wall). The pile weld halved while the tower base just above it lost an eighth.
We put that down to the waves: the sea bed moment had only a third of their part in it. We did not run the two changes apart.
The samples are not the weak point. The curves are: their constants are from memory, and two rule books differ tenfold on the same stud. Three samples also say little about the rarest gusts; the highest loads rest on one sample each.

## 10. Two wrong statements in the page
- **Claimed and got, one:** `page/src/hud.js:17` says power is "× 0.9655 generator efficiency". The core uses 0.95756 (`data/reference.json`, `genEff`), as the published controller does. Anybody who multiplies is 0.8 % off.
- **Claimed and got, two:** `page/src/hud.js:140`: whenever the model leaves its valid range the page says "The tip was past 45 % of the speed of sound". Stall sets the same flag (`sim/turbine.js`, `modelValid`).
  A 60 m/s gust on 10 m/s: the tower yields with the tip at about 126 m/s, 0.37 of the speed of sound, and most of the blade stalled. The page gives the wrong reason.
- **Matters:** Small in size, but on the page, and README.md:67 promises that the page says so when stall happens.
- **Fix:** Read the efficiency from the data. Keep two flags.

Answer:

## 11. Gaps to the published table that the README does not name
- **Claimed:** README.md:61 names 5 % in power below rated, and the root moment at 25 m/s.
- **Got, from `validation/steady_comparison.json`:** core against published, blade root moment +16.9 % at 6 m/s, +18.1 % at 16, +36.1 % at 20.
  At 10.66 m/s, just below rated: thrust -10.7 % (2.19 against 2.45 MN), root moment -9.7 %, pitch 2.13 against 0.02 degrees.
  Against OpenFAST at 25 m/s the tip is at -0.46 against -0.78 m.
- **Matters:** Rated thrust is the number people know (2.45 to 2.48 MN). The "air alone" reason explains high winds, not 10.66 m/s.
- **Fix:** Three more lines in the README.

Answer: right. The README now carries the whole row of winds, eight of them, with every gap, and says which part we can explain. With twist the gaps are other ones: at 10.66 m/s thrust is 11 % below the table and the root 12 %, with the same pitch as the table;
at 20 and 25 m/s the root is 27 and 67 % above it, mostly spin and weight, which the table does not count. Numbers: `validation/published_table.json`, remade by `validation/published_table.mjs`.

## 12. Inputs that give silent nonsense
- **What I did:** Fed the core and `machine.json` bad values.
- **Got:** Wind `NaN` or missing, wave period 0, pitch `NaN`: everything becomes `NaN` in 0.1 s, no error, `broken` stays empty.
  Wind as the text `"12"`: the machine "breaks" after 0.6 s, "Spar cap crushed 17 m from the root", thrust 12.6 MN.
  `torqueScale` 10: the rotor ends turning backwards at 8 rpm. `pitchCmd` 1000 rad is accepted.
  After a grid loss at 10 m/s the log says "Wind back under 22 m/s".
  Held at -5 degrees in 12 m/s the tip bends 34 m, 29 % of the blade, in a model for small bending, and `modelValid` stays true.
  In `machine.json` a misspelt `"sizee": 2` builds the published machine without a word, and `"wind": {"scale": -3, "shape": "x"}` builds too. A bad size or blade count is refused, as it should be.
- **Matters:** Little for the page. Much for a stranger who uses the core, which README.md:27 invites.
- **Fix:** Check numbers in `createTurbine`, `set` and `remix`. Refuse unknown names. Clear `modelValid` above a tip bend of, say, 15 %.

Answer: right, all of it. `createTurbine` and `set` now refuse anything that is not a finite number, a wave period under half a second and a time step outside its range; `remix` refuses names it does not know and wind numbers that make no sense, and says which names it knows. Generator torque cannot turn the rotor backwards, pitch is held between -0.5 and 1.66 rad, the restart message names its own cause, and `state.invalid` says `bend` when a tip bends past 20 % of the blade's length (20, not 15: a published storm gust bends this blade 15 %).

## 13. "Published" for numbers a user worked out
- **Claimed:** `data/claims/knowledge.json`: blade 0.540 and 0.732 Hz, 0.5065 and 0.6935 Hz, tower 0.1814 and 0.1805 Hz, all marked published.
- **Got:** They come from questions users put to the project (issues 278, 326, 247), from their own runs. Only the tower's note says so.
- **Matters:** Our own four words are a promise. An issue is not the reference.
- **Fix:** Mark them computed, by whom, or say "a user's run" in the note.

Answer: Right. All six are now `computed`, and each note opens with "A user's run, not a publication" and says what was run: the BeamDyn driver, the user's own beam script, WISDEM. The three issues were opened again. In each a person of the project replied and accepted the values; the notes say so too, but that does not make them published. The FAQ, which is the project's own word, has 0.508 and 0.695 Hz for the BeamDyn blade.

## 14. The spin that straightens a pre-bent blade is missing
- **What I did:** Bent the blade as a chain of 49 stiff pieces, no small-angle shortcuts, with the core's air force and spin.
  Without spin and for small loads the chain gives 9.17 m, plain integration 9.18.
- **Got:** Tip bend 10.20 against 9.75 m at 8 m/s, 15.95 against 15.38 at 10.4, 10.45 against 9.88 at 12. The root moment agrees within 0.7 %.
  The core and OpenFAST's simple blade agree within 2 % here, so probably both leave it out. I did not read that in OpenFAST's source.
- **Matters:** About half a metre less clearance. Fault 1 pulls the other way near rated, by more.
- **Fix:** One more force term: axial pull times the slope of the pre-bend.

Answer: right, and it was one term, as you say: axial pull times the slope of the pre-bend. In the core since c3d2d2e, with the part the blade's weight adds. It gives +0.35 m of tip bend at 10 m/s, 0.38 at 12, 0.23 at 8 m/s with gravity; your chain has 0.57 at 10.4 and 12 and 0.45 at 8, so about a third of yours is still missing. `straighten: false` turns it off for comparison with OpenFAST's simple blade.

## Fixed by the builders while I looked
- `machine.json` was read by nothing. Farm, 22 MW and two-blade machines gave the same page, byte for byte. Works since 0ac9f2b: each README line now builds another page in 12 to 60 s.
- The wind box was too narrow (678b822). Load series repeated; the script is repaired (bbd2ca3), the results are not (fault 9).
- A rotor held still by `fixed` was solved as if free (adcf33c).

## Sources
Twelve research rows drawn by lot. Hold up, quote on the page named: never-flown, right-for-the-wrong-reason, oil-both-ways, sparks-in-the-bearing
(these four in copies fetched before the host asked us to slow down), main-bearing-1943, scour-tone, cotton-ears, grease-warm, edge-rain-that-rests, two-millimetres.
three-of-eight holds with one slip: the source says "after an hour", the row "within an hour". rotor-lock-gust is marked as not opened by the builders; not checked.
Any other row on osti.gov: not checked, host asked us to wait.

## What I tried to break and could not
- **Headline numbers by hand**, with my own blade element sum from the published tables. Power 6.62 MW at 8 m/s (core 6.66), 12.93 at 10 (13.00). Thrust 1.43, 2.23, 1.66 MN at 8, 10, 12 (1.44, 2.26, 1.67).
  Blade 68.5 t, weight moment 18.5 MNm, swing 37.0 (core 39.2 with air). Blade 0.538 and 0.729 Hz (0.538, 0.727). Tower 0.1727 Hz (0.1724). Tower base 133 and 167 MNm at 8 and 12 m/s (130, 164).
- **The 25 m/s root moment.** Air alone 8.2 MNm, spin 5.2, weight 1.9: about 15. The README's explanation is right.
- **Equations of motion.** I derived them again by another route. No doubled term, no wrong sign. The only bending term I missed is fault 14; twist is left out on purpose (fault 1).
- **Energy.** Turbulent 14 m/s, 16 s: 268.5 MJ in, 0.15 MJ unexplained (0.06 %). Rotor let go: 0.5 %.
- **Limits.** No wind, wind from behind, almost no air, no gravity: finite and sensible.
- **Controller's wind estimate.** Fed a constant hub wind after the first step, instead of the logged one, it still follows ROSCO to 0.00005 m/s. The check is real, but it covers the estimate only, not the pitch or torque.
- **Measured rotors.** The predictions were committed before the runs. The misses are told plainly.
- **The page from a fresh clone.** 9 to 14 s, no trouble.
