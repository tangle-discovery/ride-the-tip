# Tolerance stacks
`python tolerances/stack.py` writes this file. Loads marked assumed are placeholders for the load runs in `validation/`.

## 1. The generator air gap: 10 mm on a 10.1 m ring
The published gap is 10.0 mm, one part in a thousand of the diameter: hold a hand-width ring to a tenth of a millimetre and you have the same job.

| always lost | mm | kind |
|---|---|---|
| magnetic pull shrinks the rotor rim | 0.28 | computed: mean pressure 272 kPa at 1.17 T |
| magnetic pull swells the stator | 0.33 | computed: yoke at half stiffness, 45 mm drum |
| stator grows, 40 K hotter than the rim | 2.43 | computed: temperature difference assumed |
| **total, before any error** | **3.05** | |

| varies (half band) | mm | why |
|---|---|---|
| rim bore radius after boring, IT8 | 0.27 | assumed; IT8 = 25(0.004D + 2.1) um = 1.08 mm on the 10.27 m bore; the ISO 286 rule stretched beyond its 3.15 m limit |
| magnet height and its glue line | 0.20 | assumed; sintered block ground +-0.1, bond +-0.1 |
| stator segment stack, outside radius | 0.50 | assumed; 24 segments located on keys, turned drum |
| segment-to-segment step | 0.25 | assumed; lamination stamping and key fit |
| rotor rim ovality after welding and transport | 0.96 | assumed; bored in one setting, then moved; x1.60 by magnetic pull |
| rotor spigot run-out to the bearing seats | 0.20 | assumed; drawing: 0.15 total at the spigot, so 0.15 at worst here; x1.35 by magnetic pull |
| stator disc run-out to the nose seats | 0.27 | assumed; spider turned on its own bore; x1.35 by magnetic pull |
| bearing running clearance, radial | 0.47 | assumed; half of a 0.7 mm diametral clearance; x1.35 by magnetic pull |
| temperature difference band, 15 K | 0.91 | assumed; fan failure or a cold gust moves it further |
| bearing deflection under 40 MN m | 0.50 | computed; Palmgren line contact; x1.35 by magnetic pull |
| tilt of the rotor at its edge | 0.98 | computed; 0.62 mrad over 1.16 m; x1.35 by magnetic pull |

* Typical smallest gap round the ring: **6.01 mm**. One machine-moment in a thousand: **4.08 mm**. Everything wrong at once: **1.4 mm**.
* The magnets make every error of position bigger, because they pull hardest where the gap is smallest: an oval rotor 1.60 times, a tilted or shifted one 1.35 times. Computed for the boxed rotor drum (`analysis/generator/stiff_drum.py`, ratios 0.37 and 0.26); the factor for tilt is used for plain shift too, and the stator is held rigid. With the first drum we drew these ratios were above 1: the rotor would have pulled itself onto the stator, and no tolerance would have saved it.
* In the hand: you start with a little finger's width and end with a few bank cards.
* The largest single thief is heat: the stator sits inside, runs warm and grows; the rotor is outside in the wind and does not. Each 10 K of difference costs 0.61 mm. A cold gust on a hot machine closes the gap.
* What to do with it: monitor gap at four clock positions, trip on stator-to-rim temperature difference, not on stator temperature alone.

## 2. The blade-root studs: 200 x M42
Preload 670 kN each stretches a stud by **2.09 mm**, about 2.8 bank cards laid flat. That stretch is the whole joint.

| takes preload away | kN | note |
|---|---|---|
| tensioner scatter | 40 | assumed: hydraulic tensioner with stretch check |
| settling of four faces and thread | 7 | 26 um in all; assumed, VDI 2230 order of magnitude |
| laminate creep over life | 34 | assumed |
| ring held off by flatness error | 2 | 0.3 mm in 3 waves |

* Outside load per stud at 131 MN m: 514 kN; clamp needed to keep the faces shut: 476 kN; left in the worst case: **587 kN**, margin 1.23. One stud in a thousand: 598 kN.
* While the joint stays shut a stud feels 7% of the load: 8.55 MPa for a 30 MN m swing. Once it opens it feels all of it: 115.58 MPa. That is why studs break after the preload is gone, not because the load rose.
* A 0.1 mm step under one nut, a hair, throws away 32 kN of 670 if it settles later.
* Flatness: 0.3 mm over the 5.2 m face is three sheets of paper across a room. It costs 2 kN per stud at the crests.
