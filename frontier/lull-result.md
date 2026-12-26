# The lull before the gust: the result

Six questions, each with its prediction committed before its runs (`lull-prediction.md`; commits 01fcbb9, 9439c48, a3193af, 20d68a5). What was known before us, with
pages: `lull-prior.md`. The short of it: that the standard's gust has an arbitrary shape is in print since 1998, that the average big gust has no drop since 1999, that the gust which loads a
pitch-controlled *blade* hardest above rated wind does begin with one since 2010, and that peak blade loads and rotor speeds often come in a lull followed by rising wind since 2021, with a remedy. That last paper
(Zalkind, Nicotra and Pao) we found only after our runs. The mechanism is theirs and others', not ours. We looked at the *tower*, at the *length*, at the *size of the machine* and at how long the lull *warns*, and found no
earlier figures for those four.

The machine: the published 15 MW design, its published controller, blades that twist. The gust: the design standard's extreme operating gust at 11 m/s, 4.06 m/s from trough to peak, 10.5 s long.

## 1. What does the drop do?
**It makes a sixth of the tower's highest load, and little of the blade's.** (`validation/lull_11.json`)

| gust | tip bend | blade root | tower foot |
|---|---|---|---|
| as the standard has it | 15.64 m (+0 %) | 69.7 MNm (+0 %) | 400 MNm (+0 %) |
| first drop filled in | 15.08 m (-4 %) | 65.7 MNm (-6 %) | 331 MNm (-17 %) |
| second drop filled in | 15.64 m (+0 %) | 69.7 MNm (+0 %) | 401 MNm (+0 %) |
| 6 s long | 15.31 m (-2 %) | 66.4 MNm (-5 %) | 329 MNm (-18 %) |
| 8 s long | 15.4 m (-2 %) | 68 MNm (-2 %) | 366 MNm (-9 %) |
| 10 s long | 15.54 m (-1 %) | 69.1 MNm (-1 %) | 392 MNm (-2 %) |
| 12 s long | 15.83 m (+1 %) | 71.5 MNm (+3 %) | 410 MNm (+2 %) |
| 14 s long | 16.19 m (+4 %) | 73 MNm (+5 %) | 411 MNm (+3 %) |
| 17 s long | 16.56 m (+6 %) | 74.6 MNm (+7 %) | 397 MNm (-1 %) |
| 20 s long | 16.48 m (+5 %) | 74.4 MNm (+7 %) | 373 MNm (-7 %) |
| 25 s long | 16.32 m (+4 %) | 74.3 MNm (+7 %) | 369 MNm (-8 %) |
| 40 s long | 15.79 m (+1 %) | 70.9 MNm (+2 %) | 340 MNm (-15 %) |
| wind model's shape, standard's peak | 14.19 m (-9 %) | 60.8 MNm (-13 %) | 268 MNm (-33 %) |
| wind model's 50-year gust | 14.08 m (-10 %) | 60.6 MNm (-13 %) | 290 MNm (-28 %) |

In the second code (OpenFAST with ROSCO, whose simple blade cannot twist), against our core with its twist switched off. Change against the standard's gust, `validation/lull_openfast.json`:

| gust | tower foot, OpenFAST / ours | blade root | tip bend |
|---|---|---|---|
| first drop filled in | -15 / -16 % | -5 / -5 % | -7 / -3 % |
| 25 s long | -5 / -4 % | +13 / +9 % | **+16 / +5 %** |
| the wind model's 50-year gust | -40 / -31 % | -15 / -14 % | -12 / -14 % |

The two codes agree on every sign and on the size of the drop's share. They differ on how much a long gust adds to the tip. OpenFAST was run from one position of the rotor, ours from two and the worst taken;
that may be the reason, and we have not checked it.

| foretold | came out |
|---|---|
| tower 10 to 20 % lower without the first drop | 17 %: hit |
| tip 4 to 10 % lower | 4 % in ours, 7 % in OpenFAST: at the edge |
| second drop: under 1 % | 0: hit |
| harshest length for the tip 6 to 10 s | 17 to 20 s: **miss** |
| harshest length for the tower 9 to 12 s | 12 to 14 s, but 10.5 s is within 3 % of it: half a hit |
| 25 s long: tip 10 to 20 % lower, tower 25 % lower | tip 4 % **higher**, tower 8 % lower: **miss** |
| the wind model's own 50-year gust within 10 % at the tip, 10 to 20 % lower at the tower | 10 and 28 % lower: the standard's gust is harsher than I thought |

## 2. Is it so for every machine?
**No. On small machines the drop does nothing. It matters from about 170 m of rotor on, most near 200 to 290 m.** The same design at eight sizes, nothing redesigned (`validation/lull_size.json`):

| rotor | tower sways in | gust, trough to peak | the drop's share of the highest tower load | foretold | |
|---|---|---|---|---|---|
| 73 m | 3.33 s | 5.46 m/s | -2 % | none | hit |
| 97 m | 3.52 s | 5.2 m/s | 3 % | (not foretold) |  |
| 121 m | 3.83 s | 4.97 m/s | -2 % | none, or it helps a little | hit |
| 169 m | 4.56 s | 4.56 m/s | 8 % | 5 to 12 % | hit |
| 206 m | 5.17 s | 4.3 m/s | 16 % | 12 to 18 % | hit |
| 242 m | 5.8 s | 4.06 m/s | 17 % | 17 % (known) | hit |
| 290 m | 6.66 s | 3.78 m/s | 14 % | 12 to 18 % | hit |
| 363 m | 8 s | 3.43 m/s | 9 % | 5 to 12 % | hit |

The gust has the same 10.5 s for all of them. A small machine's controller and tower are quick compared with it; this one's are not.
My table of predictions had the sway times of the small ones wrong (it said 1.7 to 2.9 s): the water stays 30 m deep, so a small tower on its pile is softer than scale says. The shares were hit all the same, by
a reason I had only half right, as the next two runs show.

## 3. Is it the tower's sway?
**Only together with the controller.** The big rotor again, on towers made stiffer or softer:

| the tower sways in | the drop's share of the highest tower load | of the highest tip bend |
|---|---|---|
| 1.63 s | 11 % | 11 % |
| 2.31 s | 8 % | 11 % |
| 2.84 s | 6 % | 11 % |
| 4.04 s | 14 % | 12 % |
| 4.86 s | 17 % | 8 % |
| 5.8 s | 17 % | 3 % |
| 7.02 s | 8 % | -1 % |
| 8.99 s | -5 % | -3 % |
| 11.43 s | 3 % | 0 % |

The hump at 5 to 6 s of sway is where the hand sum has it. But for stiff towers the hand sum gives nothing, or less than nothing, and the machine still loses 6 to 11 %: a **miss**. So I held the pitch still in both
gusts (`validation/lull_held.json`). On the stiff tower the drop then costs nothing (-1 %): guessed right. On the real tower it costs 5 % instead of 17, where I had expected at least 10: a **miss**.
What happens is this. The wind eases. The controller lays the blades flat to keep the power up, and the tower, relieved, leans into the wind. Then the gust meets flat blades on a tower that swings towards it. Take away either
and little is left.

At 8 m/s, where the controller holds the blades flat all the time and has nothing to undo, the drop costs 6 %; at 14 m/s, 12 % (`validation/lull_8.json`, `lull_14.json`; not foretold). The first figure is
close to the 5 % left when the pitch is held.

## 4. And if nobody writes the gust?
**Above rated wind, the worst push on the tower comes out of a lull, not in a gust.** Plain turbulence, no gust put in, still sea, six winds of ten minutes at each speed, the five worst moments of each
(`validation/worst_wind.json`). Wind averaged over the whole rotor, in its own standard deviations from its mean, 95 % band about twice the ± given:

| mean wind | rotor-wide wind at the worst moment | its lowest in the 30 s before | worst moments with the wind below its mean |
|---|---|---|---|
| 8 m/s | +1.1 ± 0.1 | +0.8 ± 0.1, 29 s before | 3 % |
| 12 m/s | -0.8 ± 0.1 | -1.0 ± 0.1, 6 s before | 93 % |
| 14 m/s | -1.1 ± 0.1 | -1.3 ± 0.1, 4 s before | 93 % |
| 18 m/s | -0.8 ± 0.2 | -1.2 ± 0.2, 6 s before | 70 % |

The reason is in the machine, not in the wind. Above rated wind the controller spills what it cannot use, so the push on the rotor is *greatest near rated wind, 10.7 m/s*, and falls as the wind rises. At a mean of 14 m/s
the way to the greatest push leads down.

| foretold | came out |
|---|---|
| 8 m/s: a peak 2 to 3 standard deviations high, no drop | a broad rise of only 1.1, no drop: the shape is right, the height a **miss** |
| 14 and 18 m/s: the wind is not above its mean at the worst moment | 1.1 and 0.8 *below* it: hit |
| 14 and 18 m/s: it sank to 1.5 to 3 below, 5 to 12 s before | 1.3 and 1.2 below, 4 and 6 s before: shallower and later, **miss** by a little |
| 12 m/s: a shallow drop, 0.5 to 2 | 1.0: hit, though it is no drop but a long lull; the wind had been that low for half a minute |
| blade root: the same, then a clear jump above the mean at the end, as de Wit found on a 126 m machine | the same, and **no jump**: -1.1 at 14 m/s: **miss** |

The last line contradicts nobody: de Wit averaged the wind at one mast point spread over his whole rotor, with another controller and much smaller blades. We say only that ours does not jump.

## 5. Is the lull warning enough?
**Barely. Whoever waits for the wind to reach its lowest has waited too long.** The page's third gust, 12 m/s from trough to peak, about three times the standard's, breaks the tower under the controller in four winds
of four. A hand that turns the blades to 8 degrees can save it, if it begins in time (`validation/lull_warning.json`):

| begun after the drop began | tower stands | foretold |
|---|---|---|
| 1 s | 4 of 4 | (known) |
| 2 s | 2 of 4 | 4 of 4: **miss** |
| 2.5 s, the wind at its lowest | 1 of 4 | |
| 3 s | 0 of 4 | 2 of 4: **miss** |
| 3.5, 4 and 5 s | 0 of 4 | none: hit |

The peak comes 5.3 s after the drop begins and the blades turn at 2 degrees a second at most. In three of the four winds the controller had by then laid them flat, so the hand must first undo what the controller did.
One caution: just before the tower breaks under the controller, 13 to 16 % of a blade is stalled. That is at the edge of where we trust the core (15 %, a limit we assumed ourselves).
I expected the lull itself to be just warning enough. It leaves about a second and a half to notice, to be sure, and to act. One blade angle and one gust were tried, in four winds.

## 6. What if the blades were slow to lie flat?
**Our rule for it failed, before it met a gust.** We let the blades fall back towards flat by no more than 0.2 degrees a second and left everything else alone. In dead steady wind of 11 m/s the machine then hunts: the
blades creep down, the rotor speeds up, the controller throws them out again at full rate, and round it goes, between 3 and 10 degrees every half minute. The prediction (8 to 14 % less load in the standard's gust, 1 to
3 % less power) cannot be scored, and the runs in turbulence were not made. The remedy that is in print is better thought out: the lowest angle follows a slow average of the wind, not the blade's own past
(Zalkind, Nicotra and Pao, p. 8). `validation/slow_to_flatten.mjs` is the failed rule.

## How far to trust it
- One controller, one machine, one mean wind for parts 1 to 3.
- "Nothing redesigned" is not how real small machines are built. A real 120 m machine has its own tower and its own controller.
- OpenFAST has checked part 1 only, four of its gusts, each from one position of the rotor.
- The standard was not open to us; its formula was taken from the code that writes such gusts and from texts that quote it.
- A gust that is the same over the whole rotor is itself a simplification that gets worse as rotors grow (Bos, Bierbooms and van Bussel 2014, in `lull-prior.md`).

## What would settle it
The same four runs with another controller and another large tower; and a measured record of the wind over a whole large rotor, from masts or lidar, in the half minute before the worst tower loads. We found none.
