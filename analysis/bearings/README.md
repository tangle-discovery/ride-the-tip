# Main bearings, pitch bearing, and a ring that walks

**The two main bearings we drew last 1.3 years together, with the published weights.** The pair fails when either one does, so it lasts shorter than each alone (4.3 in front, 1.7 behind).
The constants of ISO 281 in this sum are from memory, and no maker's figure stands behind any rating here.

Run: `python analysis/bearings/bearings.py`, `larger_rollers.py`, `contact_fe.py`, `pitch.py`, `creep.py`.

## From published numbers only
The rotor hangs 6.4 m in front of the first bearing and the two bearings stand 1.2 m apart. Weight alone presses 17.7 MN on the front one and pulls 13.7 MN
on the rear one. In our runs the highest loads are 57 and 53 MN. For 25 years the bearings would need ratings of
66 and 77 MN. The largest one we found listed has 18.7 (read in a search result, `"opened": false`). The rollers needed would be
longer together than the space between the bearings.

**The reference names no bearing, so nobody can say how long it lasts.** What follows is about the roller sets we drew.

## Our roller sets
| | front | rear | both |
|---|---|---|---|
| rating, MN | 39.1 | 34.5 | |
| life, years | 4.3 | 1.7 | **1.3** |
| before, with the blades 4.4 m ahead of the front bearing instead of 7.1 | 6.2 | 2.1 | 1.7 |
| before that, with 10 degrees for the contact angle of the rear one | 6.2 | 3.0 | 2.1 |
| earlier loads, 10 degrees | 5.44, then 5.41 | 2.37, then 2.35 | 1.77, then 1.75 |
| life under weight alone, no wind | 4.4 | 7.0 | |
| contact pressure, GPa | 1.31 (hand; at 1.23 it agreed with CalculiX within 1 %) | 1.47 | |

The sum used 10 degrees for the contact angle until 24 December; the rollers drawn stand at 6.88. Both now read one number, `bearing_geom` in `cad/params.py`. A flatter angle
bears the thrust worse.

They do not last. Better steel does not cure it. A longer shaft helps the front one, but at this flat angle the thrust alone wears the rear one: even 8.4 m gives it only 14 years. Larger rollers standing steeper come first.

This rule (ISO 281) counts only one way to die, tired steel. Real main bearings mostly die earlier of others: rollers that slip, an oil film too thin at eight turns a minute,
dirt. We know those from search results only and have not opened the papers.

The rear bearing also takes the thrust. For 30 % of the time thrust is large enough to unload one of its two rows.

## Larger rollers within the published 1.2 m: a study, not drawn
`larger_rollers.py`, picture `larger_rollers.png`. Years are for the published weights and, after the stroke, for the weights drawn on 24 December.

| pitch diameter, rollers, angle behind | rating, MN | needed, MN | years front, rear, both | rings and rollers, t | rear ring ends |
|---|---|---|---|---|---|
| drawn: 2.5 m, 135 mm, 6.9 deg | 39 / 35 | 67 / 78 | 4.2, 1.7, 1.3 / 0.5 both | 17.7 | 6470 |
| 2.9 m, 260 x 600 and 2 x 300, 10 deg | 68 / 67 | 67 / 71 | 26, 21, 13 / 4.1 | 33.6 | +161 mm |
| 2.9 m, 260 x 650 and 2 x 350, 10 deg | 72 / 75 | 67 / 71 | 32, 31, 17 / 5.6 | 37.2 | +186 mm |
| 3.1 m, 300 x 700 and 2 x 350, 10 deg | 85 / 84 | 67 / 71 | 57, 45, 27 / 9.0 | 44.5 | +207 mm |

They fit between each other, 300 to 400 mm stay free between the rings (590 today). They do not fit between today's shaft and nose, nor in front of today's stator disc. Twelve degrees instead of ten gains
the rear bearing 2 to 5 years and costs 55 to 60 mm more length. With the weights drawn now none of them reaches 25 years.

What must move for the third row (2.9 m, 650 and 350 long, 10 degrees); the figures are read off today's drawing and the sketch, nothing of it has been drawn or tested:

| part | today | then |
|---|---|---|
| nose, outside / way through | 2200 (published) / 2000 | 2470 / 2000 with a wall of 235; 2.5 times stronger in bending than today, 1.25 times stronger than 2200 with the way narrowed to 1700 |
| shaft bore and outside behind s 4600 | 2800 / 3200 | 3330 / 3730; in front of s 4320 as today, with a cone between, so hub studs, flange and generator disc stay |
| front ring edge, locknut, front edge of the nose, front seals | 4660, 4575, 4565 | 50 mm forward |
| rear ring edge, shaft end, end cover | 6470, 6485, 6486 to 6616 | 186 mm back |
| stator disc, nose flange, face of the bedplate | 6680, 6760, 6880 | 186 mm back; about 100 with a cover of 80 mm and 30 mm of air behind it |
| space between the rings: spacers, grease distributors, inner seals, probes | 590 | 354: the distributors do not fit as they stand |
| stator tube, ribs, earthing brushes, speed pickups | r 1650 | about 265 mm outwards |
| stator bolts, nose studs, nose flange | r 1290, 1430, 1520 | about 135 mm outwards; bedplate face and its openings with them |
| seals, wear sleeves, end cover bolts | | new diameters |

Weight, by hand from the sections: rings and rollers +20 t, shaft +9, nose +18 (13 of these also with the 250 mm wall that was planned), cover, tube and flange +3: about +50 t, all of it between the two bearings or behind them.
A nose of 2.2 m can stay if the inner rings sit on a sleeve of 135 mm. The sleeve weighs about 16 t and does not help the nose.

## Pitch bearing
Worst ball 551 kN, 3.87 GPa against a limit of 4.2. The rings are held rigid, which hides overloaded balls. Thin.

## The ring that walks
The outer ring sits in the bore of the shaft. As the load travels round, the ring can creep along the bore a little each turn. We let it, in finite elements with friction.

| tightness on the diameter, mm | 0.24 | 0.45 | 0.85 | 1.4 | 2.0 |
|---|---|---|---|---|---|
| walk per turn, mm, shaft 3.0 m, weight alone | 1.43 | 1.02 | 0.68 | 0.22 | 0.02 |
| shaft 3.0 m, mean load in wind | 1.97 | 1.38 | 1.03 | 0.54 | 0.12 |
| shaft 3.2 m, weight alone | 0.39 | 0.28 | 0.11 | 0.03 | 0.01 |
| shaft 3.2 m, mean load in wind | 0.52 | 0.41 | 0.22 | 0.07 | 0.03 |

Our first drawing had 0.24 to 0.45 mm. A hand estimate without friction asks for 0.85 mm, and there the ring still walks. A millimetre a turn is some eighty kilometres in 25 years:
it would grind the seat away. We now draw a 3.2 m shaft, 1.5 mm of tightness **and** a clamp, because no tightness brings the walk to exactly nothing.
Holding the ring still takes 0.82 MN m under the mean load; the clamp we draw holds 5.9 by hand (friction 0.12 assumed). A single strong gust was not run.
Checks: a ring half a millimetre loose must walk pi times that, 1.57 mm; the model gives 1.64 mm. The pressure of a plain press fit agrees with the textbook. A finer mesh gives 1.02 mm where the
table's second column, first row, has 1.02. Friction 0.15 is assumed; at 0.45 mm of tightness friction 0.10 gives 1.25 and 0.20 gives 0.81.

## What to distrust
- The place of the blades' centre of mass, 7.13 m ahead of the front bearing, is that of our drawn blades. 1.94 MN m of their weight is already in the blade moments of the runs and is taken out. The weights as drawn are heavier; for them see `analysis/strength`.
- Ratings assume 49 rollers a row in steel of today's catalogue class. A maker's data sheet would replace all of it.
- Three ten-minute winds per wind speed. One wind at a time our pair lasts 1.2 to 1.3 years.
- Lubrication and dirt can cut the lives to a quarter (factor 0.23 to 0.77, constants of ISO 281 from memory).
