# Blade: does our copy bend and ring like the published one?

Run: `python analysis/blade/section.py`, `beam_modes.py`, `shell_modes.py` (about a minute each).
We cut the published layup into sections, worked out stiffness and mass ourselves, and shook the result in two codes.

| | published | hand | our beam | shell (CalculiX) | gap |
|---|---|---|---|---|---|
| mass, t | 67.9 | | 66.7 | | -1.8 % |
| first flap, Hz | 0.508 | 0.552 | 0.512 | 0.512 | +0.7 % |
| first edge, Hz | 0.695 | 0.742 | 0.699 | 0.691 | +0.6 % |
| first twist, Hz | 4.08 | | 3.94 | 3.91 | -4.4 % |

At 7.56 turns a minute spin stiffens the blade: flap 0.537 Hz, edge 0.705 Hz. A finer mesh moves the frequencies by at most 0.2 %.
The hand figures treat the blade as a bar with averaged stiffness and are 7 to 9 % high.

## Where we miss
- Edge stiffness near the tip is 32 to 43 % below the reference's own section code (SONATA), though within 3 to 6 % of the
  table its load code uses. We suspect the glue in the trailing edge, which we leave out. Not proven. The first modes hardly
  feel the tip, so the table above does not show it.
- Twist stiffness is 10 to 30 % low on the outer blade.
- Our mass has no glue, no root studs and no lightning cable. A real blade is heavier.
- No buckling, no glue-line stress and no fatigue of the laminate was checked here.
