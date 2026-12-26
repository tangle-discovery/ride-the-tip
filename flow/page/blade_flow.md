# Files for the page

Written by `python flow/export.py results/NAME ...`. SI units. Nothing here is measured except the fields that say so.

**blade_flow.json** describes **blade_flow.bin**. `blocks` lists each array: `name`, `shape`, `offset` in bytes, `scale`, `note`. All arrays are little-endian int16; value = stored number * `scale`.

- `position` [stations, around, 3]: metres in the blade's own frame, before pitch, cone and bending. x towards the suction side, y towards the trailing edge, z from the root face to the tip. The points of a station close on themselves.
- `cp_TAG` [stations, around]: pressure over half the density times (wind squared + spin speed of the place squared).
- `cf_TAG` [stations, around, 2]: wall friction over the same pressure: towards the tip, and along the section line in the order of the points.
- `lines_TAG` [lines, line_points, 2]: limiting streamlines, what oil on the surface would draw, as places [station, point] in the grid. The second number wraps round at `around`. A line that ends early repeats its last place.

`standing` holds what must be said beside the picture, worked out from the stored results: `method_tested_on` (the measured rotor, its meshes, the misses, worst first), `ours` (for each wind the meshes, how far the finest is from its limit, the distance to other calculations), `limits` (sentences ready for the page).

`speeds` lists for each TAG the wind, spin, pitch, whether the blade was bent, the cells of the mesh, and torque, thrust and power of the whole rotor.

**section_pressure.json**: the published rotor (NREL Phase VI), not our blade. For each wind and station the measured holes on both sides and our solved line, both over the stagnation pressure of the section. `settled` says whether that run had come to rest; at 10 m/s it had not, so show it only as the case where the method fails (at 47 % of the radius the experiment is stalled and ours is not).
