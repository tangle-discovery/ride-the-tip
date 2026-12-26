# What stops this machine from growing: the result

**Read this first.** These runs were made before a fault in the core was repaired (a rotor held at fixed speed fed energy into bending blades; `faults.md`). A second set on the repaired core was begun and stopped to free the computer for the solid machine. What there is of it was not evaluated. So the sizes below stand on the old core.

**The main prediction was wrong.** I wrote down, before any run, that the sea would end this design first by wearing out the pile.
It does not. The usual answer holds: as the machine grows, the blade's own weight, bending it edgewise one way and back in every
turn, is what ends it. The prediction is left as it was in `limit-prediction.md` (committed in e4ad8f0, before the script and the runs).

## What was run
The published machine at five sizes, nothing redesigned: every length and wall times s, same material, same tip speed, same
30 m of water, same wind and waves. For each size: 11 wind speeds of 300 s for fatigue, 6 in extreme turbulence for strain and
clearance, and two wind samples. `limit_run.mjs` runs one size; `limit_table.py` writes the tables below.
A fatigue figure of 1 means 25 years are used up, with safety factors.

<!-- table -->
**With the simplified controller** (two wind samples each)

| MW | rotor m | tower note Hz | blade edge fatigue | pile fatigue | worst strain | closest pass / free, m |
|---|---|---|---|---|---|---|
| 15 | 242 | 0.172 | 0.20, 0.20 | 2.11, 3.59 | 0.0034 | 11 / 18 |
| 20 | 278 | 0.155 | 0.54, 0.65 | 1.07, 1.40 | 0.0032 | 15 / 21 |
| 25 | 315 | 0.141 | 1.82, 1.76 | 2.21, 1.13 | 0.0030 | 18 / 24 |
| 32 | 351 | 0.129 | 4.43, 5.37 | 1.51, 1.05 | 0.0031 | 20 / 27 |
| 38 | 387 | 0.118 | 7.52, 11.83 | 1.71, 1.03 | 0.0031 | 22 / 29 |

Edge fatigue passes 1 at 22 and 22 MW.

**With the published controller** (two wind samples each)

| MW | rotor m | tower note Hz | blade edge fatigue | pile fatigue | worst strain | closest pass / free, m |
|---|---|---|---|---|---|---|
| 15 | 242 | 0.172 | 0.22, 0.21 | 1.53, 3.60 | 0.0034 | 13 / 18 |
| 20 | 278 | 0.155 | 0.57, 0.65 | 1.29, 1.46 | 0.0032 | 15 / 21 |
| 25 | 315 | 0.141 | 1.36, 1.83 | 0.77, 0.92 | 0.0030 | 18 / 24 |

Edge fatigue passes 1 at 23 and 22 MW.
<!-- end -->

## Prediction against outcome
| written before | what came out |
|---|---|
| 1. The pile reaches 1 first, between 15 and 23 MW, because the falling tower frequency meets the waves | **Wrong.** Pile fatigue does not grow with size. With the published controller it falls, from 1.5 and 3.6 at 15 MW to 0.8 and 0.9 at 25 MW. Switching the waves off changes it by 14 % at 15 MW and 1 % at 25 MW (simplified controller): wind wears this pile, not the sea |
| 2. Blade edge fatigue rises steadily and arrives second, beyond 29 MW | **Half right.** It rises steadily, but it is first, and it passes 1 at 22 to 23 MW |
| 3. Strain and clearance hardly move | **Right for strain** (within 12 %). Clearance grows, almost in step with size, as the hand rule says |
| 4. Tip erosion does not depend on size | Not run. It follows from equal tip speed and was not a test |

## Why I was wrong
I looked at frequencies and forgot strength. The tower's note does slide towards the waves, from 0.172 to 0.118 Hz. But the pile's
wall and diameter grow too, so its resistance to bending grows as s cubed, while the wave force on it grows more slowly. A wide pile also
scatters short waves instead of being pushed by them. At this depth the sea never catches up.

## How far to trust it
- **The crossing near 22 MW is soft.** It hangs on a fatigue slope of 10 for glass and on safety factors taken from memory. With
  damage rising this steeply, though, a factor of 2 in damage moves the crossing by only about 2 MW.
- **"First" needs care.** By our figure the pile is already above 1 at 15 MW, before any growth. What we can defend is the trend: edge
  fatigue climbs six- to ninefold from 15 to 25 MW, pile fatigue does not climb.
- **Pile numbers are not lives.** Two wind samples of the same machine differ by up to a factor of 2.4, and the steel curve is
  from memory until the standard can be opened. That this figure exceeds 1 at 15 MW says our curve, factors or loads are harsh, not that the published pile fails.
- This core reads 9 % high on blade root flap spread and 6 % high at the tower base against OpenFAST in the same wind.
- The ground is rigid here. Real soil lowers the tower's note and would bring it closer to the waves. That could still rescue part of the prediction.
- Left out: blade twist, so no flutter; buckling. The team that designed the 22 MW machine names buckling, not fatigue, for tower and pile.
- The first runs used a simplified controller. When that was replaced by the published one, the sizes that decide the crossing were run again. Both sets are shown.

## Has somebody answered this already?
In parts. `limit-prior.md` lists what was opened, with pages. The effect of gravity is old knowledge. A scaling study of 2010 puts edge stress ahead of flap
stress from about 8.5 MW for a glass blade; a 2012 thesis that redesigned each size puts tower clearance first. We found no
published ranking of limits for this machine beyond 15 MW. That is what we did not find, not proof that there is none: theses and
journals behind blocked hosts were not searched.

## What would settle it
The same table with a redesigned blade at each size, soil under the pile, and the fatigue curves from the standards themselves.
