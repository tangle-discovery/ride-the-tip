# How this repository fits together

## The experience
**Ride the tip.** The visitor sits on the blade tip of a 15 MW turbine. Sea to sky every 7.9 s at 95 m/s, the blade bending
beneath them as a gust they can see coming arrives. Then the storm, and the visitor may take the pitch lever from the controller.
Everything else (inside the blade, the drivetrain, the root bolts, the sea bed) is reached by *travelling along the load path* from
the tip: tip > blade > root studs > pitch bearing > hub > main bearings > generator > bedplate > yaw > tower > monopile > soil.
There is no menu of parts; the visitor follows the force. The knowledge is met where the load passes.

## Truth
- One physics core, `sim/turbine.js`: dependency-free ES module, runs identically in Node (validation, check.sh) and in the page.
- Second code: OpenFAST 4.2.1 + ROSCO on the published deck, with two things changed for the wind comparisons: the sea is still (`WaveMod` 0) and the wind
  is ours. That deck's simple blade model (ElastoDyn) cannot twist; the runs with its detailed one (BeamDyn) are named as such. `analysis/openfast/`.
- Source of numbers: `data/reference.json`, `data/rotor_performance.json` (from the reference repository, commit pinned within).
- Every number shown is tagged published / measured / computed / assumed. Tags live in `data/claims/*.json`, one file per area:
  `[{"id","label","value","unit","kind","source","note"}]`. kind is one of those four words. `source` is a URL with page or table,
  or `script + inputs`. An assumed value's `note` says why and what would settle it.
- Never write tested, validated or solved without the file that shows it. Never fill a gap with a plausible number or citation:
  if a page could not be opened, say so. A source known only from a search snippet is marked `"opened": false`.

## Frames and units
SI everywhere inside. World: x downwind, y to the left looking downwind, z up, origin at mean sea level on the tower axis.
Water depth 30 m, mudline z=-30, pile toe z=-75, tower base z=15, tower top z=144.386, hub height 150.
Blade frame: z root to tip (0..117 m), x towards the suction side/downwind (flap), y along the chord to the trailing edge (edge).
Rotor turns clockwise seen from upwind. Azimuth 0 = blade 1 up. Pitch positive to feather. CAD files in millimetres.

## `sim/turbine.js` API (the page may rely on this)
```js
import {createTurbine} from '../sim/turbine.js'
const t = createTurbine(ref, {U:10, TI:0.14, shear:0.14, Hs:1.5, Tp:7, seed:1, mode:'auto'})
t.step(dt)          // advances physics with fixed internal steps
t.set({U,TI,shear,Hs,Tp,yawError,mode,pitchCmd,torqueScale,gridLost,gust})
                    // mode 'auto'|'manual'|'feather'; pitchCmd in rad in manual; gust:{A,T} starts an IEC extreme operating gust
t.wind(x,y,z,time)  // [u,v,w] m/s: the same field the blades feel, for drawing
t.state             // time, azimuth, omega, pitch[3], pitchRate, torque, power, thrust, windHub, towerTop:[x,y], towerBaseM,
                    // rootFlap[3], rootEdge[3], tip:[{flap,edge,speed,clearance}], teeterless; broken: null | {part, why, value, limit}
t.bladeShape(b)     // [{r, x, y, z, twist}] deflected, blade frame, 50 stations
t.elevation(x,time) // wave surface
t.log               // events in plain words
```

## Ownership (do not edit another owner's files; send the lead a message instead)
| area | folders |
|---|---|
| measured test | `data/measured`, `validation/measured` |
| lead | `sim/`, `validation/`, `data/reference.json`, `CONTRACT.md`, `check.sh`, `README.md` |
| cad | `cad/`, `drawings/`, `parts.csv`, `tolerances/`, `data/claims/cad.json` |
| page | `page/`, `data/claims/page.json` |
| parts analysis | `analysis/` except `analysis/openfast/`, `data/claims/analysis.json` |
| knowledge | `knowledge.md`, `knowledge/`, `build.json`, `data/claims/knowledge.json` |
| archive research | `frontier/archive*` |
| edge research | `frontier/edge*`, `frontier/limit-prior.md` |
| lead | `frontier.jsonl`, `frontier/limit*` otherwise |
Everybody appends to `decisions.jsonl` (`{"when","area","choice","alternatives","why"}`) and `making/moments.md` (one line each).

## House rules
- `. ~/shop/env.sh` first. Reference repository: `~/ref/IEA-15-240-RWT` (read only). 8 cores are shared: use 2 threads each.
- Checks finish in about a minute unless a longer run is needed for a trustworthy answer. Split independent work.
- Never print environment variables. No secrets, emails, personal names or account names in any file or message.
- Commit only your own paths, often: `git commit -m "..." -- your/paths`. Retry if the index is locked. Never push.
- Do not spawn further agents.
