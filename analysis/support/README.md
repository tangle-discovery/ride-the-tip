# Tower, pile and soil

Run: `python analysis/support/frequencies.py`, then `strength.py` (reads `analysis/loads`; `ring_moment.mjs` gives it the moments at the 106 m ring).

## How fast it sways
| first sway, Hz | our beam | hand | shell (CalculiX) | published |
|---|---|---|---|---|
| tower alone, held at its foot | 0.228 | | | 0.20, rotor turning in 3 m/s |
| held at the sea bed | 0.1746 | 0.1737 | 0.1756 | |
| published soil springs | 0.1646 | | 0.1696 | |
| dense sand by the API rule | 0.1545 | | | |

The rotor passes at most 0.126 times a second and the blades at least 0.25, so 0.165 sits between, 31 % above the first.
Dense sand would cut that to 23 %.

**A gap we cannot explain:** the published 0.20 Hz is 12 % below our tower alone and 15 % above our tower held at the sea bed. It is given to two figures and
with the rotor turning. We could not open the report that would say what was held.

## How strong it is
| | value | hand | earlier loads |
|---|---|---|---|
| highest tower base moment, MN m | 299 | | 325, then 336 |
| highest moment at the 106 m ring, MN m, straight from the core | 96 | | |
| buckling, share of what is allowed, weakest can (106 m up) | 0.84 | | 0.78, then 0.98 |
| stress at which a perfect can folds, MPa | 909 (meshes 947, 913, 909) | 960 | |
| tower base weld life, years | 22 | | 30, then 25 |
| **pile weld at the sea bed, years** | **3.0** | | 6.8, then 5.9 |
| tower base bolts, years | 814 | | 1067, then 872 |
| pile tilt at the sea bed, degrees | 0.09 | | 0.11, then 0.11 |

**Weak:** the pile weld. The reference says plainly that fatigue was not part of its design, so this is no surprise. A thicker can at the sea bed or a ground
weld is the usual cure. Its life halved with the last loads. We put that down to the waves: the sea bed moment now has them in full,
before it had a third of them. The two changes were not run apart.

**The upper cans hold.** We first said they were close to buckling (0.98), from a wind that repeated itself and a rule of thrust times arm. With the last loads and the moment taken from the core at the ring itself they
use 0.84 of what is allowed. The hardest case for them is the rotor stopped in a 50 m/s storm, 96 MN m at the ring; the hardest running case, 24 m/s with extreme turbulence, brings 95. One wind sample each.

**When does it really buckle?** Without safety factors the weakest can folds at 183 MN m, 106 m up. In a sudden gust that happens when the foot
carries 638 MN m; under a steady push, 562. A tower that is swinging back carries more at the foot for the same load up there. The strength is the code's lower
bound, so a real wall probably holds more (`gust_buckling.py`).

## What to distrust
- The weld curves (DNV class D, design factor 3) are from memory. The standard's site is closed to us. A tenth in stress is a third in life.
- Three ten-minute winds per wind speed. Taken one wind at a time the pile weld lasts 2.85 to 3.2 years. No wave fatigue with a parked rotor, no corrosion pits, no driving damage.
- The published soil springs ask up to 5.5 times what dense sand can give near the surface. The pile tilt in sand is 0.20 degrees, against a common limit of 0.5.
- The buckling line carries load and material factors (1.35 and 1.1). Only the foot and the ring at 106 m come straight from the core; the cans between are thrust times arm.
- The base bolts assume flat, perfect flanges. At the worst load the joint opens slightly: the pull per bolt reaches 721 kN and it opens from 672.
