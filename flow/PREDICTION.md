# Written before the runs that count

No force from any run had been read when this was written; the solver had only been started once, for 40 steps on the smallest mesh, to measure its speed.
Nobody has built the rotor of part B. Part A is a real rotor that was measured.

## Method, the same for both rotors
OpenFOAM 2412 (`simpleFoam`): steady, incompressible, fully turbulent, k-omega SST, second-order upwind for momentum, whole domain in the rotating frame, one blade in its periodic sector.
Structured hexahedra from `mesh.py`, first cell at y+ near 1 except the last 3 % of the span. Two meshes, `coarse` and `fine`; if the machine gives too little time the pair becomes `quick` and `coarse`, and that will be said.

What was already known, so that the reader can judge how blind this is: the measured torque and thrust were on screen while the experiment was being chosen,
and so were the results of another group's solver (Nalu-Wind, SST, on much larger meshes: torque 773 and 1296 N m, thrust 1202 and 2358 N at 7 and 15 m/s).

**Nothing will be tuned to a measurement.** Model constants are the standard ones. If something is changed after a comparison has been seen (a mesh fault, a scheme), both results are published.

## A. NREL/NASA Phase VI, upwind, no cone, tip pitch 3 degrees, 72 rpm, 7, 10 and 15 m/s
Measured: `data/phase6_measured.json` (torque 798, 1338, 1169 N m), thrust at 7 and 15 m/s 1149 and 2279 N (`../data/measured/phase6`).
The thrust is not from a balance: NREL/TP-500-29955 (page 53) calls it a rough estimate, made from pressures at five stations with each held constant over its panel. So the same five-station sum will be made from our solution too, and shown beside the full integral.

| quantity | expected | accepted if |
|---|---|---|
| torque, 7 m/s | 0 to 12 % low (a turbulent boundary layer from the nose has more drag than the real, partly laminar one, and coarse meshes add more) | within 15 % |
| thrust, 7 m/s | within 8 % | within 10 % |
| torque, 10 m/s | the hardest: stall has begun on part of the span. Between 10 % low and 25 % high | within 20 % |
| torque, 15 m/s | anything from 40 % low to 25 % high; **a miss is likely** | within 20 % |
| thrust, 15 m/s | within 15 % | within 15 % |
| normal force coefficient at 0.30, 0.63, 0.95 R | within 10 % at 7 m/s; at 0.30 R at 10 and 15 m/s a miss of 20 % or more is likely | within 10 % at 7 m/s, 20 % at 10 and 15 |
| tangential force coefficient, same places | within 0.02 at 7 m/s; no trust in it at 15 m/s | within 0.02 |

Mesh: the change from the coarser to the finer mesh is expected to be under 8 % in torque at 7 m/s and may be larger than 15 % at 15 m/s. A result counts as resolved only where that change is smaller than half the band.

## B. Our blade, rigid and unbent, 4 degrees of cone, no tilt, no tower
Three speeds at least, two below rated on the published line (pitch 0, tip speed ratio 9) and one above rated with the published pitch. There is no measurement of this rotor.

| against | expected |
|---|---|
| published table (a blade-element code), power below rated | 2 to 12 % lower in the 3D solution |
| published table, thrust below rated | within 6 % |
| published table, power above rated at the published pitch | within 15 %; small pitch errors count for much here |
| our own core with bending and twisting switched off | power within 10 %, thrust within 8 % |
| spanwise load | agreement within 8 % from 40 to 95 % of the span; worst inboard of 30 %, where the thick root sections stall |
| other groups' solvers on the same rotor at 7.5 m/s without cone (Boorsma and others 2026, doi 10.1088/1742-6596/3224/4/042046, figure 1), if there is time for that run | inside their spread outboard of 40 m |

These are expectations, not acceptance bands: two calculations that agree do not prove each other.

## Added on 24 December 2026, before any converged result
The bands above are unchanged. A larger machine became available, so every speed now goes through four meshes of one recipe (about 0.33, 0.8, 2.2 and 5.6 million cells for one blade's sector); the three finest are the ones compared, the finest is judged. The turning frame now ends at 1.5 rotor radii instead of filling the whole domain,
because on our rotor's 10-radius domain the solver broke up in the far field. When this was written the only force values that had been looked at were those of unconverged starting iterations used to debug the mesh and the reducing script.

## Added on 24 December, 20:50 UTC: what will not be run
Written while the finest mesh of the published rotor and the second mesh of our blade were still running. The bands above are unchanged. Not run, or not taken to an end: the published rotor at 10 and 15 m/s on settled meshes (two meshes each stopped unsettled, shown as such); our blade at 6 and 12 m/s, bent at 10 m/s, and without cone at 7.5 m/s. The predictions for these stay open: neither met nor missed. Our blade is judged on three meshes instead of four.

## Added on 24 December, 21:30 UTC: the finest mesh of the published rotor
It ended at 21:07 and was refused by the rule of `campaign.py` that no equation may still start a step with an error above 0.1; the pressure stood at 0.17. The rule is not loosened and the run is not repeated. The three smaller meshes are compared and the third is judged. This was decided after its forces had been seen (torque 778 N m, inside the band like the others).
