# Does the published bedplate of the 15 MW reference turbine hold as a shell?

**Question.** The IEA 15 MW reference turbine carries its rotor on a steel tube with 50 mm of wall, bent from the tower top (6.5 m wide) to the nose (2.2 m). Its design tool sizes this tube as a frame of beams. A beam cannot see that a thin bent tube flattens when it is bent. Does the tube still hold when that is counted?

**Answer, by our calculation: no.** Under the worst load with the usual factors the largest stress in the middle of the bend is 1,020 to 1,050 MPa. Allowed are 441 (485 MPa of yield stress over 1.1). The beam sum with the same loads gives about 600. Without any factor on the loads it is 820 to 840 MPa against 485.

**Still open.** Stress beyond the yield stress in places does not mean that the tube collapses. With yielding steel and large deflections it does not reach its design load in our calculation. Whether it collapses or our solver stops is open until the runs led by the way of the end are through on fine meshes. One coarse run shows a peak at 0.8 of the design load.

This is a study on a computer. Nobody has built this turbine, nobody outside our project has reviewed the study, and it is not peer reviewed. The tool does what its manual says, a sum with beams; this file asks what lies outside that sum. It is no finding against its authors.

## Numbers

Largest von Mises stress in the middle of the bend (0.3 to 0.7 of its length), MPa, with factors: wind x 1.35, weight x 1.1.

| wall and ends | steel | our loads | loads of OpenFAST | beam sum |
|---|---|---|---|---|
| **50 mm, stiff ring at both ends, finest mesh** | 53 t | **1,035** | **1,050** | 593 / 617 |
| the same without load factors | | 829 | 841 | 468 / 476 |
| 50 mm, ring at the tower only | 50 t | 1,280 | 1,335 | |
| 50 mm, no rings, foot free to go oval | 41 t | 3,047 | 3,084 | |
| 50 mm with three cross walls of 100 mm, manhole 0.9 m | 90 t | 620 | 629 | |
| 75 mm | 73 t | 722 | 732 | 408 |
| 100 mm | 92 t | 556 | 564 | 317 |
| 150 mm | 131 t | 376 | 382 | 226 |
| 200 mm | 169 t | 276 | 280 | 181 |

- **What does not depend on the loads:** for the same tilting moment the shell shows about 7 times the stress that bending alone gives in a beam (5.9 for yawing, 4.6 for torque). Stiff rings at both ends give the smallest of these factors. The ring at the nose is our assumption; the files do not mention one.
- **The nose is not free.** In a real machine something round holds it. The row without rings is an upper bound, not a claim.
- **Fatigue** with the curve C1 for machined steel: 0.02 years at 50 mm instead of 25. At 200 mm still 1.4 years. This uses the older load series.
- **Mass.** The files give 42.3 t, and repeating the tool's own sum gives the same to the last digit. Our tube without rings weighs 40.9 t, and the rings of the main model add the rest.

## What would overturn it

1. **A stiffener or cast ribs** inside the tube that the files do not mention. Three cross walls bring the stress from about 1,020 to 620: still too high, but near the beam sum.
2. **Much smaller loads.** At 50 mm the loads would have to fall to about 0.4 of ours. Ours and those of OpenFAST agree within 2 %.
3. **Another shape.** Centre line, widths and wall are read from the published files (`bedplate.py inputs`). If the tube is meant otherwise, the numbers change.
4. **A collapse run that carries the design load.** Then the right sentence is "yields, but does not collapse".
5. **An error of ours.** Two solvers (our own and CalculiX) differ by less than 1 % on the same mesh. Four meshes give 982, 1,008, 1,021 and 1,035, still rising slightly. Close to the rings the stress is higher still, but there it depends on the assumed rings, and we do not count it.

## What is assumed

- The end rings are 200 mm high and 300 mm wide: assumed, not published.
- Yield stress 485 MPa and all shapes are from the reference files. The factors 1.35 and 1.1 are from memory of the design standard.
- The curve C1 is read from an open paper that prints DNV-RP-C203 (strathprints 90630), not from the standard itself.
- No holes, no door, no weld seams: every one of them would make it worse.

## Run it

    ./all.sh quick                  a few minutes: inputs, three coarse meshes, table
    ./all.sh                        everything, best on a machine with 16 processors or more
    python bedplate.py check        repeats every stress and ratio from the kept nodes, about 40 seconds

It needs a copy of github.com/IEAWindSystems/IEA-15-240-RWT (commit 28ae083f), NGSolve and CalculiX. `inputs.json` holds what was read, `results_ref.json` all results, and `peaks/` the nodes that decide.
