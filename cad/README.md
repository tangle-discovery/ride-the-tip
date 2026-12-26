# The CAD

The whole machine as parametric solids (build123d, Python 3.12). `params.py` holds every main dimension with its source: published, computed or assumed.

| you want | file |
|---|---|
| the machine in a CAD program | `out/machine.step.zip` (81 MB unzipped) |
| one part | `out/step/<part>.step`, zipped when over 0.3 MB |
| something to print | `out/print/`: STL with the scale in the name, 3MF of the front bearing |
| flat parts to cut | `out/dxf/`, millimetres |
| drawings | `../drawings/` |
| parts list, mass | `../parts.csv`, `out/mass.md` |
| which parts overlap, and what was not checked | `out/interference.md` |
| the page model | `out/machine.glb`, `out/exterior.glb`, node names in `out/nodes.md` |

## Make it again
```
python build.py                                  # everything but the interference check
python build.py --only step                      # one stage: glb csv drawings tolerances dxf step print assembly clash
python build.py --set rotor_diameter=200000      # another size, millimetres; overwrites out/
python build.py --scale-check                    # does it still build at other sizes
```
Needs `build123d ezdxf trimesh shapely`. Solids are kept in `.cache` until a source file or a parameter changes; that folder is not in git.

## What this is not
Shapes that fit together, not a checked design. Wall thicknesses marked assumed in `params.py` have had no strength check, the hub casting among them.
Changing the size rescales the shapes; nobody has checked the strength at the new size.
