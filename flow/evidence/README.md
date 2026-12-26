# What the numbers rest on

One folder per job on the rented machines: force histories (`0/`, `150/`: the iteration a stage began), mesh and case settings, the solver's friction stamp, a line per stage, the reduced result. Solver logs, meshes and fields are not here.

- `d1`, `d1p`, `e1`: published rotor, the runs that count, a plain-start twin, and the repeat with the tighter pressure solving.
- `c2-phase6`: published rotor with the older, thicker first cell. Not used for any figure except to show how little the first cell matters at 7 m/s.
- `c2-ours`, `d2`, `d3`: our blade, runs that **broke up**. Their forces mean nothing.
- `diag-1`, `diag-2`, `diag-3`: the tests that found the causes. Not results.
- `solver_friction_test.txt`: wall friction of the lid-driven box, as shipped and mended. `split_test.txt`: undivided and divided solving; it was made with the unmended solver and shows only whether a run holds together.
- `tools/`: the scripts that sent the jobs and read them.
- `d1-phase6_7_extra*`: the finest mesh of the published rotor. `-4` is the one that ran through; refused, see its `residuals.txt` and `where_it_moves.txt`.
- `d4`, `d5`: our blade with the pressure solved tightly.
- `geometry.txt`: the shape against today's drawing, the trailing edge, the tip and the cells beyond it.
- `reversed.txt`: where along our blade the air has left the skin, from the stored friction (`tools/reversed.py`).
- `d5-ours_10_fine` left nothing: the rented machine was switched off while it ran.
