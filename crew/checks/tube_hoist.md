# Lifting points for a pitch gearbox inside the bedplate: proposal

Nothing here is drawn or calculated. It is the load case for the strength owner, to be run with the new bedplate. Frame: nacelle, mm.

**Load.** 953 kg from the meshes + 250 kg estimated (planet wheels, oil, yoke) = 1,203 kg = 11.8 kN. Factors as in `analysis/strength/gearbox_hoist.py`: 1.25 for hand hoists, 1.5 on the load: **22.1 kN**. While the load is handed from one hoist to the next a chain may pull up to 45 degrees off plumb: **31 kN along that chain**. Each point carries this alone; two points never share it by assumption. Use is rare, taken as 100 lifts in 25 years; no fatigue from lifting, but the bosses sit in a casting that is loaded by wind all the time, so the detail there matters.

**Points.** Cast boss inside the wall, eye screwed in, none within 200 mm of a manhole or the opening.

| point | x, y | z of the inner skin | carries |
|---|---|---|---|
| A | -3,400, 0 | about 6,880 | lifts the load off the sledge on the walkway |
| B | -2,700, 0 | about 6,750 | plumb over the upper manhole, lets it down |
| C | -700, 0 | about 6,030 | plumb over the lower manhole, takes over from B under the upper wall, lets it down below the lower wall |
| D | about -350, -1,900 | inside, under the lower wall, height to be found | holds the end that is still inside while the load goes through the opening |
| E | about -450, -3,550 | outside, on the rail below | draws the load out |

**Way.** Middle of the load and lean of its axis, from the movement test (opening 900 x 1,200, manholes 1,100, 50 mm free): (-3,780, 0, 4,377) level; (-2,540, 0, 4,600) 14 degrees; (-960, 40, 2,970) 50 degrees; (-120, 110, 2,320) 41 degrees; turning to starboard at (-380, -2,050, 2,040); (-410, -3,110, 2,370); outside at (-180, -3,660, 2,200). The test moves the body only. Whether chains from these points can hold it in each of these places is not tested.

**From the opening to the crane.** The crane beam runs on y 0 only; the nearest place where hook, block and rope reach the hanging gearbox is x 3,600, y 0, free by 177 mm. Between the two a rail is needed: underside z 4,100, load hanging plumb with its middle at z 2,750, along (-550, -3,850), (-600, -3,350), (400, -3,150), (1,350, -2,850), (2,350, -2,100), (2,950, -1,100), (3,500, -50). Narrowest 50 mm, at x 2,500 beside a drive hoop and under `electrical.bridge_beam`. Same load: 22.1 kN at any place of the rail. That leaves about 450 mm for trolley and hoist together. Where the rail is held is open.
