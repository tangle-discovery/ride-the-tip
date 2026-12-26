# Three old joints put to this machine

Rows: `the-repair-that-cut-it` and `five-per-cent-after-nine-years` in `archive.jsonl`, `edge-insert-that-passed` in `edge.jsonl`.

## Expected, written before any run (24 December 2026, 02:23 UTC)

**A stiff patch on the blade.** Spar cap at 15 m from the root: 42.6 mm of carbon between two glass skins of 18 mm. A patch of glass, 10 mm thick and 1 m long, bonded on the outside.
I expect the skin right at a blunt edge (averaged over the first millimetre) to work at about 1.6 times the strain further away, at a 1:20 taper about 1.10 times and at a 1:100 taper about 1.03 times. With glass wearing by the tenth power of strain that is a life about a hundredth, two fifths and three quarters of the sound skin's. The carbon, 18 mm below, should hardly notice: under 1.1 times. I also expect the glue at a blunt edge to peel long before the skin wears.

**Glued-in root bolts.** Steel insert 68 mm across and 620 mm deep in a glass wall. I expect the plain insert to pull hardest at its deep end, not at the face, because there the soft glass is fully loaded and the stiff steel stops: peak shear 10 to 15 times the mean. Tapered from that end: 3 to 5 times.
One stud gone: the next one takes 1.25 to 1.35 times its share of the outside load. Three in a row: 1.6 to 1.8 times.
The source's 304 of 362 kN is a loss of hold beside broken neighbours, not an overload, so the two should multiply, not compare.

**One passed pull.** The source's report gives four inserts that held 54 kN and were pulled again: they let go at 8, 25, 75 and 80 kN. If strength only scatters from one insert to the next, a second pull can never fail below the first. Two of four did. So I expect scatter alone, and ordinary wear, to be ruled out, and the verdict to be "cannot say" on why. I expect the pull to say something about a still day and little about 25 years, and the other inserts in the same blade to say more about a given insert than its own pull does.

## What came out

Scripts: `joints_blade_moments.mjs` (share of the root bending left at the patch), `joints_patch.py`, `joints_insert.py`, `joints_proof.py`; numbers in the `.json` beside each.
All figures that rest on loads are from the series of 24 December, 03:52, three wind samples a speed. When the load series is made again: `python frontier/joints_patch.py --loads-only`, `python frontier/joints_insert.py --loads-only`, `python frontier/joints_proof.py`.

**The patch.** Stretch in the first millimetre of good skin at the patch edge, over that of the skin further off.

| patch end | by hand | 2D solid model | life of that line of skin | glue pulled apart, largest gust |
|---|---|---|---|---|
| square | 2.13 | 2.07 (2.10, 2.08 on coarser meshes) | 1/3,000 | 57 MPa |
| 1:20, 1 mm cloths | | 1.40 | 1/36 | 13 |
| 1:20, 0.25 mm cloths | | 1.29 | 1/15 | 5 |
| 1:20, sanded to nothing | 1.34 | 1.26 | 1/12 | 2 |
| 1:100, 1 mm cloths | | 1.27 | 1/13 | 11 |
| 1:100, sanded to nothing | 1.09 | 1.07 | 1/2 | 1 |
| no patch, grinder slip 2 mm deep | | 1.82 | 1/680 | |
| 1:20 in cloths and the slip | | 2.09 | 1/3,300 | 5 |
| square and the slip | | 2.50 | 1/28,000 | 34 |
| square, carbon patch | | 3.25 | 1/760,000 | 91 |

*Wrong:* a square end was guessed at 1.6 and a 1:20 at 1.10. Both are worse. The guess forgot that glass is soft in shear, so the pull from the patch stays near the surface. *Not foreseen:* the thickness of the last cloth matters more than the length of the taper.
*Right:* the carbon hardly notices, and a square edge should lift before the skin wears.
At a square corner a straight-line sum has no largest value, so nothing is read there: every figure is a mean over 1 mm of depth. Over 0.5 mm the square end reads 2.4 to 2.5, over 2 mm 1.7. The order of the table does not change.
A patch on a cap free to bend instead of held flat reads 1.83 square and 1.32 for the 1:20 in cloths.

**The inserts.** Peak shear over mean shear in the glue, averaged over 5 mm, always at the deep end.

| deep end of the insert | shear lag | solid model |
|---|---|---|
| flat | 15.9 (17.2 closed form) | 21.0 |
| bored hollow, 2 mm edge | 13.7 | 17.6 |
| bored hollow, 0.5 mm edge | 12.5 | 16.0 |
| tapered outside to a 20 mm tip (our drawing) | 11.9 | 16.7 |
| tapered outside to a 4 mm tip | 17.5, not to be trusted for so small a tip | 13.7 |

*Wrong:* a taper was guessed to bring the peak down to 3 to 5. It hardly helps, because the steel left at the tip is still as stiff as the glass around it. A taper earns its keep only if it ends in almost nothing.
**This touches our own drawing.** At the design pull of 495 kN the mean shear is 3.7 MPa, so the glue at the tip of our insert sees about 60 MPa in this straight-line sum, more than such glues bear. It would crack locally there. A thinner tip or a softer glue there is worth a look. (Done since, in `analysis/root_joint`: a hollow, thinning tail and softer glue.)

| studs gone | next place hands over, rough day / largest gust | by hand | gap in the wall, largest gust | life of the next stud |
|---|---|---|---|---|
| none | 1 / 1 | 1 | 0 | 148 years |
| one | 1.32 / 1.26 | 1.29 | 0.15 mm | 138 |
| three in a row | 1.73 / 1.56 | 1.88 | 0.48 mm | 36 |

*Right* for one stud; a little under the guess for three. On the loads used first it was 123 years, beside 84 in `analysis/root_joint`: the wall here takes a little load past the stud, and stud life goes with the fifth power.

**One passed pull.** As expected: scatter and slow wear are both ruled out by the source's own numbers, and we cannot say why. *Not foreseen:* how much a pull at one and a half times the design load buys. With the bad blade's scatter and a slope of 10, the chance of letting go within 25 years is 52% unpulled, 27% after a pull at design load, and nothing in this sum after one at 150%.

## Second part: craft. What I expect, written before any of these was run

Rows go in `craft.jsonl`; scripts are `craft_*.py` and `craft_*.mjs`.

**Bolts tightened twice.** Source: Nijgh, TU Delft 2016 (building-steel plates, not a tower). His fit gives how far a painted joint sinks in half an hour: 7 microns plus 1.7% of the paint. Our tower foot is 200 bolts of M72 through 338 mm of flange, stretched by about 1 mm. I expect settling alone to cost it 1 to 3%, against 5 to 20% for a short building bolt, so our long bolts hardly notice paint. What should matter more is that the bolts are pulled one after another and the flange is still closing: with a gap of 1 mm to close I expect the first bolts pulled to lose 10 to 30% by the end of the first round, and less than a third of that after the second.

**Leave the rotor free.** Source: Putnam 1948, who guessed 10% off the worst blade load if the blades may turn. I expect 5 to 15% off the largest flapwise root moment in a 50 m/s storm with feathered blades, and that the shaft lock then carries a torque of the same size as the generator's full torque. If the free rotor is worse, say so.

**Turn it and it sheds its ice.** Source: Putnam 1948. Ice cracks near 1 MPa, which is a stretch of about 0.01%. I expect the weight of the blade alone to stretch and squeeze the front edge by more than that over the inner three quarters of the blade, once a turn, at any speed, so that motoring at a crawl works as well as running. I expect the last tenth of the blade to flex too little: the ice stays at the tip, where it does most harm. Spin alone should be far too weak to pull a skin of ice off.

**A bare tower in a quiet wind.** Source: Livanos, TU Delft 2018, and a wind tunnel paper on towers standing in groups on the quay. I expect our bare tower on its pile to swing in step with its own whirls at 7 to 12 m/s, a wind a crew would call good for lifting, by a tenth to a half of its width, and the nacelle to cut that by more than five.

**The dull spot.** Sources: two reviews that give the sound, one blade test that used the tap. A tap on a shell with no glue behind should last two to four times as long and lose its high notes. I expect the thick spar cap to hide an unglued line as wide as a hand: the tap finds thin places only.

## Second part: what came out

Scripts `craft_bolts.py`, `craft_storm.mjs`, `craft_ice.py` with `craft_ice.mjs`, `craft_bare_tower.mjs`, `craft_tap.py`. All runs of the turbine model were made again on the core of 03:16 (the file hashes are in the json files); the changes of that night moved nothing here by more than a few per cent.

| row | expected | found |
|---|---|---|
| Bolts twice: paint | 1 to 3% lost on our long bolts | 0.5 to 1.7%; a short building bolt 2.9 to 9.9%. *Right.* |
| Bolts twice: neighbours | 10 to 30% after one round with a 1 mm gap, under a third of that after two | 8% with no gap at all or with 1 mm, 19% with 2 mm; under 1% after two. *Gap overrated:* the squeeze under the neighbours does most of it. |
| Rotor free in a storm | 5 to 15% off the blade | nothing: 30.0 locked, 30.4 free. *Wrong.* All the relief comes from the pitch (82 with the flat side to the wind). |
| Torque on the lock | about the generator's full torque | up to 55 MN m, 2.8 times it. *Too low.* |
| Ice | cracks over the inner three quarters, stays at the tip | clear ice cracks over the inner 70 to 80%. *Right*, but white ice only over 30 to 40%. |
| Bare tower | in step at 7 to 12 m/s | 17 m/s. *Wrong:* this tower is stouter than we thought. The swing, half its width, and the help from the nacelle, 17 times, were at or beyond the guess. |
| Tap | two to four times as long; the spar cap hides a hand's width | the hammer rests 1.9 times as long at the front edge near 40 m, 4.8 times far out; the same at the cap. *Right* for the blow, and the thick rear edge hardly differs. How the skin moves under the hammer is not in this sum and may still differ at the cap. |

Three things went wrong on the way and were put right. The tap model first compared a bad place with a free thin plate instead of a glued one. The flange was first too stiff between bolts because its give in shear had been left out. The storm was first summed by taking the worse of two locked positions against one free run, which made the lock look bad for having had two throws.

*Dropped for want of a source we could open:* ropes round a bare tower (patents only), the wrinkle seen by light, the smell or colour of grease, the cold start, the looped blade root, the tip brakes at Gedser (one sentence in a 1977 report, too little for a row). The bad air inside a pile is already in the knowledge notes.
