# Prediction: a full-size machine in the open air

Written before the core was run on this machine and before the measured plots were opened.

**Machine.** NASA/DOE MOD-0, Plum Brook, Ohio, with the steel-spar blades: 38.4 m, two blades, rotor behind the tower, 31 rpm, rated
100 kW, NACA 23024 from root to tip, no twist. Tested September 1978 to February 1979; the data are 7 hours of running.
Source: NASA TM-81588 (OSTI 6779875). Section data, chords and pitch setting: NASA CP-2185 (OSTI 6296674), pages 22 to 24.

**Measured, against wind speed on the nacelle:** alternator power (Fig. 7); flatwise (Fig. 9) and edgewise (Fig. 10) bending moment 1.14 m
from the axis (station 45), each as steady = half of (max + min) and cyclic = half of (max - min) within one turn, with bars from
the 16th to the 84th percentile.

## What I already knew

- I have read the report's words. They say: measured power beat NASA's own PROP code near cut-in and near rated; flatwise cyclic load
  agreed well with NASA's MOSTAB code; edgewise cyclic load came out slightly below a design figure made for a heavier-moment blade.
- I have seen Table III: edgewise swing at station 159, 66 to 77 kN m peak to peak, during start-up.
- I have seen power plots for the older aluminium blades. I have not opened Figs 7, 9 or 10, nor Fig. 9 of CP-2185, which repeats the power.

## By hand (`mod0_hand.mjs`; the core is not used)

| | |
|---|---|
| Edgewise cyclic from weight alone: 1639 kg x g x (7.24 - 1.14 m) | **98 kN m** (72 thousand lb-ft) |
| Edgewise steady at 100 kW | 16 kN m |
| Flatwise from spin (pulls the coned blade upwind) | -83 kN m (-75 with NASA's single "effective" 3.8 deg) |
| Flatwise steady at 8 m/s, axial induction guessed at 0.3 | about +130 kN m, tip pushed downwind |
| Flatwise cyclic without a tower wake: weight 8 + shear 11 | 19 kN m |
| Tower wake at NASA's blockage 0.35 adds | 21 kN m |

The core has no wake behind the tower, so it should show about half the real flatwise swing. Two routes say so: the sums above give
0.48; NASA's own statement that cutting blockage from 0.64 to 0.35 cut the load by a third gives 0.40.

## Expected, and what counts as a hit

Scored at each measured wind speed between cut-in and the point where measured median power passes 90 kW. Above that the machine
feathers its blades; those points are shown with the core's pitch set to hold 100 kW, and are not scored.

| Quantity | Hit if | Expected |
|---|---|---|
| Edgewise cyclic | mean of core / measured within 0.90 to 1.10 | hit; the measurement a little higher, because nacelle yawing and the wake add to weight |
| Edgewise steady, against measured power at the same wind (needs no anemometer) | within 20 % where power is above 40 kW | hit |
| Power | core inside the measured bar at two thirds of the points, and mean gap within 15 kW | hit, core on the low side by 5 to 15 kW |
| Flatwise steady | core inside the bar or within 25 %, at two thirds of the points | hit, less sure than the others: it is the difference of two large numbers |
| Flatwise cyclic, core as it is | within 25 % | **miss**: core / measured about 0.45, between 0.3 and 0.6 |
| Flatwise cyclic, separate run with NASA's wake 0.35 added in the test script | within 25 % | 0.7 to 1.1; gusts are not in the run, so low is likelier than high |
| Scatter in power at a given wind | | half-width of the bar 10 to 25 kW in the middle of the range |

If edgewise cyclic misses, the machine data or the core's weight terms are wrong and nothing else here should be trusted.

## The wind reading

The wind is from an anemometer on top of the nacelle, close to the rotor (4.6 m upwind of it in a 1983 report on the same machine), so
at the rotor, not on a mast. The averaging time is not stated for these runs. Two things are known to be wrong with it:

- It stands in the air the rotor is already slowing. On the axis, one quarter of a radius upwind, simple vortex theory gives about
  0.77 of the free wind at axial induction 0.3; the bare root and the nacelle push the other way.
- In 1977 NASA compared it with a mast 198 m away (TM-73824, Fig. 20, two-minute means): the nacelle read about a fifth to a third
  *more* than the mast. Taken at face value the mast would put this rotor past Betz's limit (90 kW at 14 mph needs a power
  coefficient of 0.60), so the mast cannot be the free wind either.

So the sign of the error is not known. I take the nacelle reading as the free wind, as NASA did for its own prediction. Power goes with
the cube: a 10 % error in wind is about 30 % in power, 20 kW at 70 kW. This alone is wider than the band. A gust seen at one point
but not over the whole disc, about 0.6 m/s (assumed), gives about 18 kW of scatter at 7 m/s.

## Assumed because no source gave it

Wind shear 0.15; air density 1.225; joint between extension and blade at station 154, scaled off the drawing; mass along the blade (a straight
fall fixed by the published weight and centre of gravity); shaft level; hub 30.5 m up; rotor 4 m behind the tower axis; steady wind.
Blades are rigid: the report gives wall thickness but no diameter, stiffness or frequency. NASA's section curves are "half rough", its own
mean of smooth and rough; its drawn drag starts to climb at 10 deg, before lift peaks at 13, which looks early.
`mod0.mjs vary` moves each of these alone, including wind by 10 %, pitch by 1 deg, drag by 0.003, a drag rise held back to stall, and a
bending blade with stiffness taken from the drawing. Nothing will be adjusted to fit.

## Order of work

1. This file, the hand sums and the script are committed. 2. The core is run and its numbers are committed. 3. Only then are Figs 7, 9 and
10 opened, read off, and compared.

The rotor stands behind the tower, which the core was not built for. Three plain cases on an invented blade
(`downwind_signs.mjs`) came out as expected: weight, spin, and even wind. The first hand sum for weight was 6 % off at 2 rpm; it had left
out the slow turn's own pull, which was then added. The core was not changed.
