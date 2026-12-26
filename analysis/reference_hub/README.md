# Why does the published hub of the 15 MW reference turbine weigh only 21 t?

**Answer, by our reading of the tool:** it is a rough sizing for a reference model, not a hub drawn to carry blades. That is a fair use: the reference needs a mass and a place for it, not a casting drawing. It only means that 21 t is no yardstick for a real hub.

**How the tool gets there.** WISDEM (`drivetrainse/hub.py`) takes a closed sphere of 7.94 m and one load: the twist when the rotor is stopped from full speed in 5 s. The wall must keep that twist under the yield stress of cast iron, 265 MPa, divided by 3 for corners and by 2 as a factor. To the sphere it adds one flange. The holes for the blades, the bending at the blade roots and fatigue are not in this sum.

**Check.** `python hub.py` repeats it from the published inputs:

| | our repeat | published |
|---|---|---|
| twist of the stop | 55.25 MN m | |
| wall | 12.69 mm | |
| mass | 21.56 t | 21.44 t |

The factor 2 and the 5 s are the tool's defaults. The published files do not name them; the mass that comes back speaks for them.

**What blades would do to that wall, by hand:** the largest flap moment of one blade root in our load runs, 85.9 MN m, times 1.35, gives a plain stress of about 430 MPa round the root. That is more than the yield stress, without any hole or corner, and a sphere this thin would buckle near 110 MPa (formula from memory).

**What we did not do.** We did not solve the 13 mm sphere as a solid. Our own drawn hub, another shape, was solved with walls of 70, 100 and 140 mm.

**What would overturn it:** another version of the tool or other inputs behind the published number that happen to give the same mass, or a drawing of the reference hub with walls that the table does not show.

This is a study on a computer. Nobody has built this turbine, nobody outside our project has reviewed the study, and it is no finding against the authors of the tool.

Sources: github.com/IEAWindSystems/IEA-15-240-RWT (commit 28ae083f): `WT_Ontology/IEA-15-240-RWT.yaml`, `Documentation/IEA-15-240-RWT_tabular.xlsx`; github.com/WISDEM/WISDEM: `wisdem/drivetrainse/hub.py`.
