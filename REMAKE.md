# Make it again, make it yours

This is a whole 15 MW offshore wind turbine, drawn by programs: more than 230,000 separate pieces, from the pile in the sea bed to the lamps in the nacelle.
Nothing here was modelled by hand with a mouse. Change one number, run one command, and the machine is drawn again around it.

You need no wind power knowledge. You need a computer with Linux, 16 GB of memory, 20 GB of free disk, and patience for the first run.

## 1. Install
| what | why | how |
|---|---|---|
| Python 3.12 with build123d 0.13, numpy, scipy, shapely, pillow | draws the solids | `python3.12 -m venv v && . v/bin/activate && pip install build123d==0.13 numpy scipy shapely pillow`; the word `python` must then mean this one |
| the system library libGL | build123d does not load without it | on Debian or Ubuntu `apt install libgl1`; a desktop has it |
| Node 20 or newer, with npm | packs the web page; npm fetches four packages the first time, so that step needs the network | nodejs.org |
| git, bash | the clone; the comparison of the solids with the commit | |
| Blender 4.2 | takes the picture; without it you get everything but the picture | blender.org, and put `blender` on your path |
| Rust (cargo) | only for `python step/check.py`, which opens the STEP files with a second CAD kernel; fetches its packages the first time | rustup.rs |
| numba, manifold3d | only for the tests of fit and order (`crew/fit.py`, `crew/order_check.py`) | `pip install numba manifold3d` |

The typeface of the letters and all data lie in the repository. Nothing else is fetched, and nothing outside this folder is written, except what npm, cargo and Blender keep for themselves.

## 2. Look before you build
- `page/index.html` opens in any browser. No network. One file, but for the solved wind on the blade in `page/wind.js`: whoever passes the page on passes both. `node crew/page_files.mjs` says whether they are there and of one build.
- A whole build is the final one (`FINAL=1`): it stops at the page when `run/published.json` or the order's results are missing or of other shapes. `./make.sh rehearsal` builds before they are there.
- `step/` holds the solids for your CAD program: one file a subsystem, and `machine.step.gz` with the large parts of all of them. Unpack them with `gunzip`. The smallest parts are left out there to keep the files small; `step/README.md` says which.
- `crew/PARTS.csv` is the parts list: what each part is for, material, how many, box, mass, and whether its main size is published, calculated or assumed.

## 3. Draw it yourself
```
./make.sh modules=bearing                  # one subsystem, to see that it works
./make.sh                                  # everything: solids, parts list, page, picture
./make.sh step                             # and the STEP files with every part, in build/step
```
**Tried from a clean clone** in an empty folder with an empty home, on 24 December 2026, on a rented Linux machine: everything was drawn from the programs alone, 231,507 pieces, none failed, then assembly, parts list, page and picture. With 16 processors (`JOBS=8`) it took 29 minutes, 20 of them for the solids. The first run ended with a fault all the same: five kinds of part lacked one of their four explanations.
With the usual two jobs at a time expect a few hours for the first run (an estimate; not measured). After that only what you change is drawn again.
What it draws goes to `build/`. Stop it when you like: finished parts are kept, and the next run goes on from there. A run ends with `done` only if nothing failed; otherwise it names what did.

## 4. Change one size
```
./make.sh hub_height=130000                # millimetres; all of it goes to build/hub_height-130000, the published machine stays
```
The names are the first column of `python cad/params.py`. You can also change a number in `cad/params.py` itself and run `./make.sh`.
To see beforehand what will follow, without drawing: `python crew/follow.py hub_height=130000`. (Written, but never run to its end.)

To change one part instead, open the file of its subsystem in `crew/`. Each part is one line: name, material, a function that draws it, where it goes, what it is for, what holds it. Then
```
export CREW_DIR=$PWD/build
python crew/build.py yaw closed only=drive_    # draws just the parts whose names begin so, into build/mod/yaw/try_closed
```

## 5. What follows a size, and what does not yet
One other size has been drawn as solids: `hub_height=130000`, first tower, transition piece, yaw system and main bearing, 60,390 pieces, none failed. That says that the programs can draw it, not that it stands or that its parts clear one another. The rest is what we read in the programs:
- **`hub_height` follows**: tower wall, platforms, ladders, lift, cables, and everything above the tower moves with it. The foot (door, stairs, entry floor) stays where it is.
- **`rotor_diameter` and `rated_power_MW` follow only in part.** The large parts in `cad/` scale. The details in `crew/` are drawn for this one size: gratings, cabinets, pipes, brackets, most bolts. They stay as they are and will no longer fit.
- **Not in `cad/params.py`, so not on the command line:** the number of yaw drives (`DRV` in `crew/yaw.py`, a list of angles; take two out and drives, pinions and holes go with them), the diameters and plate thicknesses of the tower (`TOWER_OD`, `TOWER_T` in `cad/params.py`, lists you change there).
- **The simulation in the page** has its own numbers (`machine.json`, `data/`). It does not know what you changed in `cad/params.py`.

## 6. How it is made
`cad/params.py` holds the main sizes with their sources. `crew/layout.py` says where each subsystem sits and where one ends and the next begins. Twelve files in `crew/` draw one subsystem each. `crew/kit.py` draws bolts, pipes and clamps for all of them.
`crew/build.py` turns a file into meshes, `crew/assemble.py` puts them together, `crew/clash.py` was the first search for parts that go into each other; `crew/fit.py all` now cuts every piece of the whole machine with its neighbours, `crew/export.py` writes STEP.

## 7. What it is not
The outer shape, the blade, the tower wall and the main generator sizes are the published ones of the IEA 15 MW reference turbine. That is a design on paper, not a turbine you can visit.
Everything smaller is our own design. Strength was calculated for a handful of parts (`analysis/`), and only at the published size. A machine of another size is a drawing, and nobody has checked that its parts clear one another. It is not a checked design.
