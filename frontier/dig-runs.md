# Six dug-up rows put to the model

Rows: `dig.jsonl`. Scripts: `dig_*.py`. First what I expect, written and committed before any run; what came out is added below.

## What I expect

**Loops before the blades.** The test I set: the paper of 2020 prints one stretch of two and a half minutes (its figure 4b: distance of the tower top from its place, against time). Read off by eye, the size of the swing is 7% of the tower radius for 45 seconds, falls below 3% within about ten seconds, and is over 9% one minute later; the shape goes from a line to nearly a circle and back. I take the top and bottom edge of that curve, and ask how often the same three things happen in a long run of a tower without twist, pushed at random by waves and wind in two directions.
A tower with 0.3% damping forgets a swing in about 230 s. So I expect random pushes to draw loops that turn, open and close, but slowly: over two minutes a typical change of about half the size. A fall by more than half in ten seconds, as printed, should be rare, under one stretch in a hundred. With 1% damping it should be commoner but still rare. A difference of 1 to 2% between the two directions should change the shape within a minute or two but not the total of the swing. If this is right, chance pushes explain that there are loops, and do not explain this example at the damping given. If the printed stretch turns out ordinary, twist is not needed.

**Stiffer ground.** The usual sand rule gives 0.1545 Hz. Times 2.4: 0.158. Times 5: 0.163. Times 20: 0.169, or 9 to 10% up, against 13% for ground that does not give at all. All stay well under the blades' slowest beat of 0.25 Hz. Weld life at the sea bed a little longer, by less than half.

**The pile that runs.** I expect the rough sum in the row to have left out the main thing in sand: the ring of steel at the toe, 1.7 square metres, which in dense sand can carry the whole pile by itself. So no run in dense sand below about five metres. With a layer from 10 to 30 m that keeps a tenth of its grip and its toe resistance, pile and hammer together should run through the whole layer and stop within a few metres below it, at a top speed of 5 to 10 m/s.

**The cone.** Under dead weight a squeeze near 0.2 MPa over 10 m of overlap, a stretch in the ring of a few tens of MPa, and 20 to 40 mm of sinking after full contact. With the largest bending one side opens at both lengths, and the ring stays under yield. It holds by friction once the friction is above 0.03; at 0.3 a crane would have to pull with nearly twice the weight.

**Sour water.** Half a millimetre a year takes 12.5 mm in 25 years, stress up by about 30%, and the weld's life falls to less than half. Free rusting shortens the life by a further half. A hole that triples the stress is worse than the welds everywhere on the pile.

**Teeth.** A strip glued flat to the lower face points 4 to 8 degrees off the line halfway between the faces: as much as the bent teeth of the test, or more. The angle of the air swings by 2 to 4 degrees in one turn, inside the range that was tested.

## What came out

Run on 24 December 2026. Turbine files as frozen at 03:16 (hash in `dig_teeth_angle.json`); loads: the series of 03:52, three wind samples a speed.

| row | expected | found |
|---|---|---|
| Loops | chance draws loops, but changing slowly; a fall like the printed one in under 1 stretch in 100 at 0.3% damping, and still rare at 1% | loops that turn about within two minutes in two cases of five, so chance is enough for loops. *Right* on that. *Wrong* on how rare: 2 to 5 stretches in 100 at 0.3%, 19 at 1%, 50 at 3% |
| Loops, two directions 1 to 5% apart | faster change of shape, not of size | *right* |
| Ground 2.4, 5, 20 times as stiff | 0.158, 0.163, 0.169 | 0.157, 0.159, 0.162. *Wrong* for the stiffer two: the pile's own steel gives, not only the ground |
| Weld at the sea bed, stiffer ground | a little longer life | no change we can trust: 8% longer at 4% damping, 26% longer at 2%, 3% shorter at 8% |
| Pile, dense sand | at rest by 5 m, no run below | at rest at 6.5 m, 10 m with the hammer. *A little off.* |
| Pile, layer with a tenth of its grip | runs right through it, stops a few metres below, 5 to 10 m/s | *right* in silt (stops 4 to 12 m below, 9 to 11 m/s); in dense sand it stops just short of the bottom, at 5 m/s |
| Cone | squeeze near 0.2 MPa, sinks 20 to 40 mm, one side opens, crane needs nearly twice the weight | 0.17 MPa, 14 to 48 mm, opens at both lengths, 1.7 to 1.9 times. *Right.* *Not foreseen:* how far it could still sink if the largest bending were to close it |
| Sour water | stress up 30%, weld's life under half, rusting halves it again, a hole always worse than the welds | stress up 29%, 37% at the water line; rusting cuts the life to about a third, more than we thought; a hole 4 to 21 times as bad. The thinning itself hardly shortens the reckoned life, because on this published design that life is short to begin with |
| Teeth | 4 to 8 degrees off, air swings 2 to 4 degrees a turn | 2.3 degrees off. *Wrong*, less than half the test's 6. Swings 1.2 to 2.1 in steady wind, 3.2 to 5.6 in gusts |

**How the loops were judged.** The authors print one stretch of 150 s as a curve of distance against time. A script read its tops and bottoms off the picture (`dig_loops_figure.json`). The same reading was then made of 2,600 stretches of each simulated case. The authors chose the stretch they printed, most likely for being lively, so a small share of stretches like it is no proof against chance. The check that shares no code with the run: two circles turning opposite ways, their sizes drawn at random, forgetting by exp(-t / memory). For an even push it gives 52, 40 and 36% where the run gives 53, 41 and 37.

**The ground and the load runs.** The load runs have the pile clamped at the sea bed (0.172 swings a second in the core). For another ground the bending near the sway was scaled by how much more or less a tower with that sway answers there. This is rough, and the spread with damping shows it.
