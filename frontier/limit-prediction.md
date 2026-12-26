# What stops this machine from growing, and is it what everybody says?

Written before any scaled machine was run. The commit that adds this file precedes the script and its results.
The search for earlier answers was still under way when this was written (`limit-prior.md`); nothing here claims to be new.

## Question
Scale the IEA 15 MW machine by a length factor s with nothing redesigned: blade, hub and tower sizes x s, wall and laminate
thickness x s, same materials, same tip speed, same water depth (30 m), same wind and sea. Which limit is reached first?

The usual answer: blade mass. Power grows as s^2, mass as s^3, so gravity bending of the blade edge ends it.

## Limits, each as a utilisation that reaches 1
- **A, edgewise fatigue**: 25-year Miner sum at the worst blade section, gravity and wind together.
- **B, spar strain**: worst gust strain against the spar's compressive strain, with safety factors.
- **C, tower clearance**: worst deflection with load factor against the free distance.
- **D, support fatigue**: 25-year Miner sum of the pile weld at the mudline, wind and waves together.
- **E, tip erosion**: years to the end of incubation at the leading edge of the tip.
Safety factors, fatigue curves, wind and sea climates are fixed for all s and are listed with the results.

## Prediction
1. **D comes first, not A.** Every frequency in the rotor falls as 1/s together, but the sea does not scale. The first tower
   frequency, 0.172 Hz in this model, slides towards the wave peak near 0.1 Hz. I expect about 0.14 Hz at s = 1.26, and the
   mudline damage to pass 1 somewhere between s = 1.0 and s = 1.25 (15 to 23 MW).
2. **A rises steadily and arrives second**, beyond s = 1.4 (29 MW). Edgewise strain range should grow nearly as s; utilisation
   in strain about 0.6 at s = 1.
3. **B and C hardly move** (within 15% over s = 1 to 1.6): at constant tip speed, aerodynamic strain and deflection ratio do
   not depend on size. They may fall slightly, because gusts smaller than the rotor average out.
4. **E does not depend on size at all**, and is already short of 25 years at s = 1. If so, the limit everybody has already
   met is set by tip speed, not by size.

## What would prove this wrong
A reaching 1 before D; or D falling with s because the thicker, wider pile gains more than the waves take; or B or C moving
more than 15%. A model without soil flexibility, blade torsion or flutter cannot speak for those limits, and will say so.
