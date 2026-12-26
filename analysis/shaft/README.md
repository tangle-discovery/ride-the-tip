# Main shaft: does it crack?

Run: `python analysis/shaft/fatigue.py` (reads `analysis/loads`: the wind on the PUBLISHED machine, blades that do not shake, above 21 m/s not proven; series of 24 December, 17:13). The shaft turns through a load that stands still, so every turn bends it once each way,
eighty million times in 25 years. Published: 3.0 m outside, wall 100 mm. The corners are ours.

**The corner we drew first fails on every curve.** The front bearing ring stood against an inside step with a 6 mm corner. The bearing presses on the
thin wall right beside it, and the stress in the corner is 4.6 times the simple bending figure. It lasts 0.45 years on the kindest curve.
A gentler corner does not save it. The step had to go: a plain bore and a loose sleeve now place the ring.

**The published plain wall depends on whose curve you believe.** Years:

| | forging, bent both ways | DNV class B1, factor 3 | Eurocode 160 | Eurocode 125 |
|---|---|---|---|---|
| wall under the front bearing | 104 | 0.38 | 0.45 | 0.21 |
| the same by hand, moment over section | no limit | 8.5 | 5.6 | 2.1 |
| our proposal, 3.2 m outside | thousands | 2.9 | 2.1 | 0.9 |
| its corner at the hub flange, R150 | no limit | 430 | 510 | 95 |

The hand figure misses that the bearing also dents the thin wall: the stress is 2.2 times larger. The forging curve is for clean steel bent evenly
both ways, which this is. The other two are for plates in structures, with their hidden stresses and a large safety factor. The gap between them is
hundreds of times in life, so the choice of curve decides the verdict, not the mesh.

**What we propose:** 3.2 m outside (18 t more), plain bore, 150 mm corner at the flange, flange 300 mm thick.

## Checks
- A finer mesh changes the corner factor from 4.6 to 4.5. If the bearing ring lent no stiffness it would be 8.4.
- An earlier estimate with Eurocode curves on the hand stress gave 3.5 to 9 years for this wall. With our loads the same sum gives 2.1 to 5.6.

## What to distrust
- **Every fatigue constant is from memory.** The standards are closed to us. The forging curve assumes 700 MPa steel, a machined skin and a factor of 1.35.
- Only the first wave of the bearing pressure round the shaft is in the model. The going-oval part is left out.
- Tightening the bearing ring puts steady tension in the wall. Not counted. No rust, no fretting under the ring. Fretting could halve the strength there.
- Three ten-minute winds per wind speed; one at a time the published wall gives 84 to 120 years on the forging curve.
