# Ride the tip

**[Run it in your browser](https://disco.tangle.tools/posts/9130abdec3c0316bf1c53ad6034f32d8)**

**[Fly around it and into it](https://disco.tangle.tools/posts/2ec322796d6cfb217388b8ee01947520)**: the same turbine with a person in it. The person is a separate piece of code in [`fly/`](fly) that you can put into any three.js scene.

A whole 15 MW offshore wind turbine, from the pile in the sea bed to the lamps in the nacelle: about 235,000 separate pieces of about 6,700 kinds, all drawn by programs, each with a name and a purpose. (Copies are counted. Going by their names, about 71,000 are bolts, studs, nuts, screws, washers, rivets and clips; 19,000 are grease, marks, growth and stones.)
Open it, cut it, take it apart in the order it is built, follow the water or the current, touch a part and it tells you why it is shaped like that and how it fails. Then ride the tip of its bending 117 m blade into a gust.

**Open `page/index.html`.** One file, no network; only the solved wind on the blade lies beside it, in `page/wind.js`, and is loaded when its button is touched. The pieces on the page come from the same solids as the pictures and the STEP files, drawn with fewer triangles.

**By our own sums this machine isn't strong enough.** We first checked 129 kinds of part that carry load, and 47 failed. Many were then redrawn, and three kinds were taken out. Counted again at the published sizes, 16 fail, 96 hold, 12 were sized by eye and 2 have no sum for their present shape. The hub is the worst we could check, at about 6 times what it can bear. The iron bedplate stood at 22 times before its last change and hasn't been computed since. [`analysis/RECOUNT.md`](analysis/RECOUNT.md) has every part, worst first.

[![The whole turbine from a boat near its foot: a computer rendering, never built](renders/hero.jpg)](renders/hero.png)

[![The same turbine from further off: a computer rendering](renders/wide.jpg)](renders/wide.png)

[![The nacelle cut open: a computer rendering](renders/cutaway.jpg)](renders/cutaway.png)

| | |
|---|---|
| see it | `renders/`: the whole machine at sea and the nacelle cut open, drawn from these solids; none of it is a photograph |
| take the parts | `step/` one file a subsystem and one with the large parts of all; some small parts are missing, `step/README.md` says how many and what a second CAD kernel found in the files. `crew/PARTS.csv` counts, materials, masses |
| change a size, get another machine | `./make.sh hub_height=130000`, explained in `REMAKE.md` |
| read what the parts say | `crew/say_a.jsonl`, `crew/say_b.jsonl`: what each does, how it is made, how it fails, what people learned, with the source or the words "our guess" |

On a phone the page draws under 350,000 triangles for the whole machine and about 495,000 when it is cut open and seen close up. That was counted, not timed: nobody has run it on a real phone yet. If pictures come slowly, the page draws less by itself.

The outer shape, the blade, the outside of the tower and the main sizes of the generator are published (the walls of the tower and of the pile are our own calculation, not the published ones): the IEA 15 MW offshore reference turbine, a design made so that people can compare on the same machine. It is a design on paper, not a turbine
you can visit. **Everything smaller is our own drawing**, sized by common sense and a few calculations, and the parts list says so part by part. Nobody has built it, and most of it has not been checked for strength.
**Some parts still run into each other.** `crew/fit.py` cut every piece with every neighbour once, on the finished shapes: 230,016 pieces (fewer than the parts list counts, because solids of one part that share a corner are one piece here), 0 floating, **49 kinds of undeclared overlap**, listed in `crew/FIT.md` and not mended. The deepest are `foot_gusset` in `lifting_trunnion`, 20.4 mm in 2 places, and `hub_casting` in `hub_lifting_lug`, 15.8 mm in 6; both pairs are one casting, but go deeper than was declared. 3 positions could not be cut. What is meant, such as a rib cast into its wall, stands with its reason in `crew/fits/`. Another 5,950 kinds of pairs share something thinner than 1.15 to 3.5 mm, depending on the size of the parts; that is counted but not called a fault.
**The simulation belongs to an older, heavier drawing.** The runs in `run/` were made with the solids of the morning of 24 December: 1,373 t on top of the tower. The finished shapes weigh about 1,290 t there, and their tower is heavier, 1,119 t against 1,011 t, because its walls were made thicker. No run was made with the finished shapes, so no load in `run/` is theirs.

**The order of assembly is planned, not tested in this version.** The planner went through 229,343 pieces of the finished shapes. For 229 it found no way out (`crew/order_blocked.md` names each), and about 32,500 that are welded, glued or soft it could not judge. One step, `nac-12`, it could not plan. The check that tries these ways again, independently, ran for one small step only. The page still shows the plan made on 24 December, on slightly older shapes.

## Rebuild and check
```
./make.sh                        # everything from the drawing programs: solids, assembly, parts list, page, one picture (hours; REMAKE.md says what to install)
./rebuild.sh                     # the page alone, from the pieces already packed (Node 20+, Python 3; a minute)
./check.sh                       # recomputes the headline numbers of the simulation; fails if one has drifted
python crew/one_machine.py       # do solids, parts list, STEP, weights, page, pictures, order and simulation come from the same programs?
python step/check.py             # opens the STEP files with a second CAD kernel and measures parts against the parts list
python crew/no_secrets.py        # keys, names, addresses: files, what is packed inside them, and the whole history
```

## Make another machine: start here
Two ways, and they do different things.

**The solids:** `./make.sh hub_height=130000` draws the machine again round a changed size and writes meshes, pictures, page and STEP files (`REMAKE.md`; it also says what does not follow yet).

**The page and its physics:** edit `machine.json`, then run `node page/build.mjs`. The numbers and the motion are then those of the new machine. What is drawn are the pieces of the 15 MW machine, scaled as a whole; with other than three blades the crew's hub is left out and a simple nose drawn.

| change | what happens |
|---|---|
| `"size": 0.11, "onLand": true` | a 27 m farm machine, 180 kW, 68 rpm, no sea |
| `"size": 1.211` | 22 MW, 293 m rotor |
| `"blades": 2` | a two-blade rotor; its controller is retuned to it |
| `"wind": {"scale": 7.5, "shape": 2.0}` | your own coast: put in the Weibull numbers of your nearest mast |

`validation/remix_check.mjs` runs five such machines and fails if one does not start, hold its rating and stay whole.
Deeper: every property of blade, tower and
controller is in `data/reference.json`; `sim/turbine.js` accepts any machine described the same way.
What a changed machine cannot promise is printed with it (`weak` in `sim/remix.js`): the laminate, for one, is scaled and not designed again.

## How far to trust it
The figures in this file are held against their result files by `node validation/readme_check.mjs`, which `./check.sh` asks: a figure that has moved is a fault there.

Two kinds of comparison, and they are worth very different things.

**Against another computer model** (OpenFAST 4.2.1, published deck, same controller, still water). Agreement shows the equations were
solved alike. It does not show that they are right. That deck's simple blade cannot twist, so blade twist is switched off here for these rows.

| | this core against OpenFAST | file |
|---|---|---|
| steady wind, 6 to 25 m/s, nothing tuned | power within 1.6 %, thrust 3.1 %, tower base 3.9 %; blade root moment 2.6 % up to 12 m/s, **9 % high at 25** | `validation/steady_comparison.json` |
| same turbulent wind at 12 m/s, 120 s | worst first: tower top sideways, spread 13 % and peak **20 % high**; tower base sideways, 9 and 17 % high. In the wind's direction the spread is within 6 % at the blade root, equal at the tower base and 8 % low at the sea bed, the peaks within 5 % | `validation/turbulence_comparison.json` |
| one gust, 4.1 and 9 m/s | rotor speed within 0.2 rpm (lowest dip 0.4), tip bend 9 and **12 % high**, blade root 1 and 8 % high, tower base 6 and 11 % low | `validation/gust_comparison.json` |
| the controller's guess at the wind, fed the same inputs | within 0.0001 m/s | `validation/estimator_check.mjs` |

**Against measured rotors.** One is a full-size machine in the open air; the other two are wind-tunnel models. The expected results were committed
before the runs, and nothing was tuned. Full account: `validation/measured/README.md`.

| | measured | this core | |
|---|---|---|---|
| NASA MOD-0, 38 m, full size, 1978-79: edgewise swing from blade weight | 97 to 99 kN m | 98.1 | hit |
| the same: power, 3.5 to 7.2 m/s | 6 to 71 kW | 11 kW lower on average | hit; inside the measured bar at 3 points of 3 |
| the same: flatwise swing, rotor behind the tower | 30 to 40 kN m | **13 to 17** | **miss**, foretold at 0.45 and found at 0.45: no wake behind the tower in the core. With NASA's own wake figure added in a separate run, 0.95 |
| the same: steady flatwise load | -20 to +18 kN m | 5 kN m higher on average | hit at 6 points of 8, probably two errors cancelling |
| the same: steady edgewise load | 25 to 35 kN m | **0 to 12** | **miss**, not foretold; points to the zero of one strain gauge, not proved |
| the same: highest power, blades not feathered | held 100 kW | **85** | **short**; mainly the drag curve as NASA printed it |
| NREL/NASA 10 m, two blades, 7 m/s: torque | 801 N m (655 to 946) | 776 | hit |
| the same: thrust | 1149 N (1132 to 1166) | 1220 | 6 % high, outside the measured bar |
| the same, 15 m/s, most of the blade stalled: torque | 1164 N m (999 to 1329) | **6** | **miss**; 10 to 40 % was predicted |
| the same: thrust | 2279 N (2157 to 2401) | **1474** | **miss** |
| Oldenburg 1.8 m, blades pitched in 0.07 s: thrust overshoot, load falling / rising | 0.63 / 0.43 | 0.62 / 0.41 | hit |
| the same: root bending overshoot | 0.54 / 0.28 | 0.59 / **0.40** | hit / **miss** |
| the same: time to recover, root bending | 0.100 / 0.225 s | 0.117 / 0.221 | hit |

So: trust it while the air stays attached, and trust its answer to a quick turn of the blade in time and roughly in size. Do not trust
it in deep stall. `state.modelValid` turns false when stall takes more than 15 % of a blade, each metre weighed by its lever arm;
that limit is a judgement, because nothing was measured between 0 and 91 %. One full-size machine has been compared, 38 m across;
nothing near 240 m has. That test also found a fault in the core, since repaired: a rotor held at fixed speed fed energy into bending blades.

**Against the published table**, steady wind, the core as the page runs it (`validation/published_table.json`). The table
comes from the project's design tool under "idealized steady-state conditions", its own words; whether its blade bends or twists, its files do not say.

| wind | power | thrust | blade root bending | pitch, ours / table | tip twist |
|---|---|---|---|---|---|
| 6 m/s | +4 % | -3 % | +8 % | 1.5 / 1.6 | 1.7 degrees |
| 8 m/s | +3 % | -4 % | -1 % | 0 / 0 | 2.3 |
| 10 m/s | 0 | **-10 %** | **-10 %** | 0 / 0 | 3.6 |
| 10.66 m/s, just under rated | -1 % | **-11 %** | **-12 %** | 0 / 0 | 4.2 |
| 12 m/s | 0 | +2 % | +3 % | 4.3 / 6.1 | 4.1 |
| 16 m/s | 0 | +2 % | **+12 %** | 10.9 / 12.9 | 4.3 |
| 20 m/s | 0 | +4 % | **+27 %** | 15.7 / 17.7 | 4.3 |
| 25 m/s | 0 | +6 % | **+67 %** | 20.8 / 22.8 | 4.3 |

**Blades that twist, against OpenFAST with its detailed blade model** (BeamDyn, run by an outsider told to refute us, 10 m/s, `validation/twist_openfast.json`). Twist takes 12 to 14 % off thrust and root bending in both codes.

| 10 m/s | OpenFAST, twisting blades | this core | |
|---|---|---|---|
| power | 12.35 MW | 12.45 | +1 % |
| thrust | 1.97 MN | 1.97 | 0 |
| blade root bending | 51.1 MNm | 52.2 | +2 % |
| tip bend | 13.7 m | 12.3 | **1.4 m too little** |
| tip twist, nose down | 3.0 degrees | 3.6 | **0.6 too much** |

The loads hold. The tip does not: our blade passes the tower about 1.4 m too far away at 10 m/s. Some 0.9 m of that is the data, because the project publishes two blade files and the one BeamDyn reads is 6 % softer; the rest we
cannot explain. Only 10 m/s was run.

What we can say about the gaps. **Twist:** the tip turns 3 to 4 degrees nose down under load. Switch that off in our core and thrust at 10 m/s is 3 % above the table instead of
10 % below; above rated it is also why our controller holds 2 degrees less pitch. **Spin and weight:** at the root in high wind the table counts the air alone; at 25 m/s the blade's own
spin and weight, leaning 4 degrees into the wind, add about 7 MNm to its 8 (`validation/root_moment_gap.mjs`). **Not explained:** 3 to 4 % more power in light wind, in both codes.

**Does a finer model answer differently?** 100 s of turbulent wind and waves at 12 m/s: a quarter of the time step moves no load or bend by more than 1.4 %; twice the blade stations moves no load by more than
0.2 % and the tip twist by 2.6 % (`validation/refinement.json`).

## Two questions we put to it ourselves
Each with its prediction committed before the runs, and its misses beside its hits.

**Does the calm before the gust do harm?** The design standard's gust opens with a drop in the wind. Fill that drop in, and the published tower's highest load falls by 17 % (OpenFAST: 15 %), the blade's by 6 %. **On the machine as we draw it, with its heavier head, it does nothing: 364 MNm with the drop, 365 without** (one gust at 11 m/s, no turbulence; `validation/lull_drawn.json`). On the same design
half as wide the drop does nothing. It takes the controller, which lays the blades flat in the lull, together with the tower, which leans into the wind. And with no gust put in at all: in plain turbulence at 14 m/s the wind
over the rotor was *below* its mean in 93 % of the tower's 30 worst moments. That lulls before a rise load the *blades* hardest was in print before us (Zalkind, Nicotra and Pao 2021, with a remedy); the tower's share and the effect of size we did not find. With pages: `frontier/lull-prior.md`. The result: `frontier/lull-result.md`.

**What stops this machine from growing?** `frontier/limit-result.md`. Its runs were made before the fault mentioned above was repaired; the second set was stopped half way and not evaluated.

## What is left out, and what it would change
- **Flutter.** The blade twists under load, but quasi-steadily: twist follows air, weight and spin with a lag of a tenth of a second. It cannot shake in twist, however it is abused.
- **Stall in motion.** Past stall the section data fail badly; the page says so when it happens.
- Drivetrain twist, yaw motion, breaking waves, soil that gives. The pile is clamped at the sea bed, as in the published deck.
- Fatigue constants for steel are from memory until the standard can be opened. Lives that use them say so.

## Where things are
`sim/` physics, used by the page and by every check. `analysis/` parts, by hand and in a second code. `validation/` comparisons,
hits and misses. `cad/` main dimensions of the solid machine, `crew/` everything drawn on top of them, one file a subsystem;
`drawings/`, `parts.csv`, `tolerances/` belong to the first, thin machine in `cad/`. `knowledge.md`, `frontier.jsonl` what people
found out, who, and how. `faults.md` what somebody told to
refute this found. `decisions.jsonl` what was chosen over what, and why. `making/moments.md` how it went. `CONTRACT.md` frames, units and API.

## Licences and sources
Machine data: IEAWindSystems/IEA-15-240-RWT, Apache-2.0 (`data/LICENSE-IEA-15-240-RWT`, commit in `data/reference.json`).
Controller: written from ROSCO 2.10, Apache-2.0 (`data/LICENSE-ROSCO`). Typeface: Archivo, SIL Open Font License.
Drawing library in the page: three.js, MIT. Every number on the page carries one of four words, published, measured, computed or
assumed, and where it comes from (`data/claims/`).
