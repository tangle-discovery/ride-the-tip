# The machine as one crew builds it

Fifteen thousand pieces and more, twelve builders at once, one file each. `layout.py` holds the numbers, this page the rules. Nobody edits another builder's file, nor anything in `cad/`: what is there keeps its published or calculated dimensions, and the page, the drawings and the checks stand on it.

## Who owns what
| file `crew/` | subsystem | space (frame, mm) | pieces to aim at |
|---|---|---|---|
| `hub.py` | hub casting's fittings, pitch bearings, drives, cabinets, spinner with its frame | rotor: s -5600..3870, inside r 5190; blade_axis z -2300..0 inside r 2990. The strip r 2480..2720, z -780..0 is the blade's (stud ends, nuts) | 1,800 |
| `blade.py` | blade root and blade | blade: z 0..117000 and the strip above | 2,000 a blade |
| `bearing.py` | shaft, main bearings, seals, nose, slip ring, grease station | nacelle_shaft and rotor: s 3870..7100, r 0..2050; nose bore r < 935 | 1,000 |
| `genrotor.py` | generator rotor: rim, magnets with keepers, ribs, brake disc | rotor: s 3700..6830, r 1760..5570, never below r 5078.7 between s 4325 and 6655 (the air gap is 10 mm and stays empty) | 2,500 |
| `stator.py` | segments, windings, end connections, ring buses, water cooling, frame, brakes, rotor lock, seal | stator: s 4325..7180, r 1100..5068.7; behind s 6660 out to r 5550 | 3,000 |
| `yaw.py` | bedplate, main frame, yaw bearing, gear, drives, brakes, hydraulics | nacelle: z -130..1270 and zones `hydraulics`, `yaw_lube`, `bedplate_in` | 2,000 |
| `electrical.py` | converter, transformer, switchgear, control, cable trays | nacelle: zones `transformer`, `converters`, `switchgear`, `control`, `main_trays` | 2,000 |
| `cooling.py` | coolers, pumps, pipes, valves, air handling, fire bottles | nacelle: zones `pump_skids`, `pipe_racks`, `air_handling`, `fire_bottles`, `coolers` | 1,500 |
| `deck.py` | floor, upper decks, crane, stairs, ladders, rails, hatches, lamps, workshop | nacelle: floor 1270..1330, deck beams 5200..5460, zones `crane`, `stairs`, `workshop` | 2,000 |
| `cover.py` | nacelle cover with ribs, flanges and mounts, roof with hoist platform, mast, lights | nacelle: from 350 mm inside the cover's skin outwards, z -712..13000 | 1,800 |
| `tower.py` | tower inside and out: flanges, bolts, lift, ladder, cables, platforms, damper | world: z 15000..144386, r < 5100 | 4,000 |
| `transition.py` | transition piece, boat landing, davit, platform with grating, pile top | world: z -8000..15000, r < 7700 | 1,800 |
| `../renders/boat.py` | service vessel | its own frame | 700 |

The picture-maker owns `renders/look.py`, `renders/shots.py`. `build.py`, `assemble.py`, `clash.py` belong to the lead and the fitter.

## Fixed points
Hub centre: world (-12031, 0, 150000), nacelle (-12031, 0, 5614). Shaft falls 6 degrees towards the rear. Tower top flange: world z 144386, z = 0 in the frames nacelle and tower_top. Main floor z 1330, upper decks z 5460, roof about z 10200. Frame `rotor` turns, `stator` and `nacelle_shaft` stand. `python crew/where.py [begin of name]` prints the box of every part that exists, in the frame nacelle or its own; run it before you place anything.
Ports are in `layout.PORTS`, zones in `layout.ZONES`. Walkways that stay free: floor |y| 2700..4300 (rails at y about 2400), upper decks 900 wide along their inner edge.

## The file
```python
from layout import P, S, FLOOR, MEZZ
from lib import Part, rev, tube, cyl, box, around
from build123d import *
import kit                                  # bolts, pipes, clamps, trays, plates: never draw a bolt yourself
REPLACES = []                               # names in cad/ that you draw better: keep their main dimensions
OPEN = {}                                   # see build.py: how parts look in the opened machine
COAT = {}                                   # colours that differ from the material's
BARE = {}                                   # {name: "planes"} or a function(face): faces that stay bare, machined metal on a painted part
def parts(P, N):
    out = []; add = lambda *a, **q: out.append(Part(*a, group='hub', **q))
    add('pitch_motor_bolt', 'zinc_flake', 'blade_axis', lambda: kit.bolt(16, 50), at=[...Location...], what='holds the motor to its gearbox', held_by='torque 210 Nm, assumed')
    return out
```
Build: `crew/slot python crew/build.py hub both`. Look: `crew/slot blender -b -P crew/preview.py -- ~/scratch/crew/hub.png ~/scratch/crew/mod/hub/open,~/scratch/crew/mod/base/open 60 25 9 -12 0 150`, then open the picture and judge it.

**Processor and memory are short: two CAD jobs and one render at a time for the whole crew.** `crew/slot` sees to it, first come, first served; everything heavy goes through it, nothing round it. So test one part, not the module: `crew/slot python crew/build.py hub closed only=pitch_motor,seal_` builds just those parts into `mod/hub/try_closed`. The whole module at most once in 15 minutes; parts that have not changed come from a store. Previews 560 px, your own module, with `only=` or `box=`; put two views into one picture rather than two renders. Never keep more than one job waiting. While you wait, write the next parts.

## Rules
1. Rough but complete within 10 minutes, built and committed; then denser every round. At least 14 kinds of separately named part from the start, 25 to 60 in the end.
2. Every part is a closed solid that does a job, and says in `what` which. No plain cylinder, no blank box: a cabinet has a door with a gap, hinges, latch, louvres, sign, gland plate, plinth. No pipe without clamps, no flange without bolts, no hole without what goes in it, no cable that ends in the air, no part that floats: it touches what holds it.
3. The middle is full: three or four layers deep, seen through each other. Any cut must convince: hollow what is hollow, wall thickness right, and behind the wall what is really there.
4. Build a repeated part once, place it many times (`at=[...]`). A solid under 400 faces; the mesh of your whole module under 500,000 triangles without counting copies; build under 3 minutes. Heavy unions are slow: rather many parts than one union.
5. Vary what repeats, as in life: hoses hang a little differently, valve levers stand open or shut, a bundle is not parallel to the millimetre.
6. True scale. Sizes from standards you know (M sizes, DN pipes, 19-inch racks, 600 mm trays). Never state a published fact you have not got: say calculated or assumed. No maker's names, no names of people.
7. Stay in your space. Leave 20 mm to neighbours, 5 mm to what you do not touch. What holds you may be touched.
8. Commit every 10 minutes, only your own file: `git add crew/hub.py && git commit -m "..." -- crew/hub.py`. Never `git add -A`, stash, reset or push.
9. Read `crew/LOOK.md` as soon as it is there: what real machines look like.
10. Last commit 07:50 UTC. The box closes at 08:05.

# Joining it: one whole machine

Finish the section you have begun, then your joints. Each pipe ends in a port, each cable in a connector or gland, everything is held by something, nothing floats, nothing passes through anything else. Where two sections disagree, the real machine decides; talk to the neighbour, not to the lead. A joint counts as done when both sides have built it and one preview of both modules together (`box=` round the joint) shows it closed.

| joint | builders | what must meet | who draws the fastening |
|---|---|---|---|
| blade on hub | hub, blade | face z = 0 (blade_axis), 200 studs through the moving pitch ring, nuts below | blade |
| lightning, blade to hub | hub, blade | lug at (0, 2350, 60) | hub |
| hub on shaft | hub, bearing | flange s 3870..4170, 72 studs | hub |
| slip ring plugs | hub, bearing | six plugs D60 on r 420 at s 4060 | hub the plugs, bearing the sockets |
| spinner to drum | hub, genrotor | gap s 3640..3700 with a seal strip | hub |
| rotor disc on shaft | genrotor, bearing | face s 4170, 96 studs | genrotor |
| air gap | genrotor, stator | r 5068.7 to 5078.7 empty | nobody |
| brake disc in its calipers, lock pins in their holes | genrotor, stator | s 6730..6830, 3 mm each side; lock pins at the radius and angle of `rotor_lock` | stator pins, genrotor bushings |
| stator frame on nose | stator, bearing | s 6760, 72 bolts | stator |
| nose on bedplate | bearing, yaw | s 6880, 84 bolts | yaw |
| grease lines | bearing, yaw | 8 tubes through the starboard door of the bedplate | bearing |
| generator to converter | stator, electrical | terminal box, six cables with glands | electrical |
| stator water | stator, cooling | four flanges DN100 at s 7110 | cooling |
| brake pressure | yaw, stator | four lines D16 at (6990, 3600, -3400) in the stator frame | yaw up to it, stator from it |
| converter and transformer water | electrical, cooling | flanges at x 3000 and x 2650 | cooling |
| hub power | electrical, bearing | six cables D30 on r 500, 30 degrees apart, upper half, handed over at s 6990; electrical brings them from the control cabinets through the port door of the bedplate, bearing lays them through the nose to the slip ring | bearing |
| export and auxiliary cables | electrical, yaw, tower | (tower_top) z -2300, r 250 and r 420; yaw holds them in guides inside the bedplate | electrical |
| nacelle on tower | yaw, tower | flange z 0, 144 M48 | yaw |
| lightning over the yaw joint | yaw, tower | z -60 | yaw brushes, tower strap |
| decks on the frame | deck, yaw | main floor on the girders, columns with foot plates on them | deck |
| machines on the decks | electrical, cooling, deck | feet or rails on beams, not on grating alone | owner of the machine |
| trays and pipes under the upper decks | electrical, cooling, deck | hung from the cross beams, underside z 5230 | owner of the pipe |
| cover on frame, posts and pipes through the roof | cover, yaw, cooling | mounts on z 1270; a collar and seal at every opening | cover |
| cover to drum, cover to tower | cover, stator, tower | brush strips, 100 mm gap at the tower | cover |
| tower on transition piece | tower, transition | z 15000, 200 M72 | tower |
| cables at the foot | tower, transition | z 15000, r 1400 at 170, 180, 190 degrees | transition |
| vessel at the landing | boat, transition | fender tubes, x 6480, y +-1000 | nobody |

No more workbench pictures: what leaves the crew is taken by the picture-makers. `preview.py` is for our own eyes only.
Timetable: sections 06:10, joints 06:50, then only faults from the attacker's list. Last whole build 07:20, last commit 07:50.

**Looking without Blender:** `crew/slot python crew/quick.py OUT.png FOLDER,... ` with the arguments of `preview.py`: one thread, seconds, shadows, no materials. One at a time, a place of its own. The Blender place belongs to the two picture-makers; builders use `quick.py`.

**The processor budget** (measured 05:53): the box gives all of us together two cores for work, whatever we start. Until 07:20 that is about 170 minutes of one core. So each builder has two whole builds and two small tests. A test before the first whole build is a waste: the whole build lists what fails and keeps the rest, and what stands is not built again. Break off jobs you no longer need.

**New times** (measured pace, 06:01): first whole builds of all modules by 06:40; joints by 07:15; last whole build of a module submitted by 07:15, finished 07:30; last commit 07:50. Whoever waits: read your own file for joints with neighbours (ends of cables, pipes, feet), do not start private viewers side by side.

## main bearing, planned, not drawn
**State, 24 December, evening.** Hub casting, shaft, bearing places and the joint of the generator disc are RELEASED in `analysis/CHANGES.md` (table 2) and stand in the source, in work, not tested. They are drawn only with `CREW_BED=new`, set for every module and with a `CREW_DIR` of its own; without it today's shapes are drawn, because the new shaft and nose end where today's stator disc and bedplate stand. OPEN: bedplate, nose between s 6711 and 7096 and behind 7190, joint of nose and bedplate, bore of the stator disc. When they are released the switch and the old shapes go in one commit. `crew/one_machine.py` reports a set drawn half with it and half without. The paragraph below speaks of the wall of 220, which is withdrawn.

Provisional, 24 December, 18:55Z. Rear bearing at 6220, spacing 1.87 m; shaft after the last table of the strength owner (`analysis/strength/shaft_variants.py`, wall 220, corner 1600 x 350, second mesh done): the corner behind the flange is at 0.95 to 1.00, so it holds without any reserve. Under the inner edge of the front ring (s about 4710) the bore is at about 0.8 by hand, with a relieved edge on the ring: bending swings by about 32 MPa, times about 2.9 for a pressed seat (factor from memory, to be looked up) is 93, against 110 to 120 allowed. The edge belongs to the shape: a radius, or a slope of about 1 : 20 over the last 10 mm of the ring's outside. The 1.48 written here before came from a perfectly sharp corner in the model and is no real stress. All owners change at the same time, on a word from the lead. Until then draw today's shape. Worked out on paper, not drawn, not tested. s and r in mm.

| what | today | planned | owner |
|---|---|---|---|
| bearing set | pitch diameter 2500, rollers 135 | pitch diameter 2900, rollers 260 x 650 in front, two rows 260 x 350 behind at 10 degrees; built to order, rating computed by us, no maker has confirmed it | bearing |
| rings, bore r / outside r / width front, rear | 1100 / 1400 / 620, 600 | 1235 / 1665 / 720, 971 | bearing |
| middle of front, rear bearing; spacing | 4970, 6170; 1200 | 4350, 6220; 1870 | bearing |
| ring ends in front, behind | 4660, 6470 | 3990, 6706 | bearing |
| shaft, bore r / outside r | 1400 / 1600 | **1665 / 1945** (wall 280, about 101 t; wall 220 lasts 11 to 14 years and is withdrawn), plain bore without a step, end s 6720 | bearing |
| shaft flange | s 3870 to 4170, r 2050 | same s, **r 2500**; behind it a taper, quarter of an ellipse 1600 along the shaft and 350 up the flange, to s 5770. Clamp band and front cable ties move behind it | bearing |
| hub studs, circle; dowels | 72 M64 on r 1640; r 1760 | **72 M72 on r 1780**; dowels outside it, about r 1900 | hub, bearing |
| hub back wall, r 1690 to 1900 | main box, cable tray, ring cables, rail plates | keep clear for the studs, their nuts and the tensioner | hub |
| generator disc, studs / bore | 96 M48 on r 1900 / 1760 | **96 M56 on r 2400, one every 3.75 degrees, first at 0 / r 2310**: it passes over the taper (r 2295 at the flange) from behind. 8 dowels of 40 on r 2400 at 1.875 + 45k; 8 jacking screws on r 2400 at 16.875 + 45i | genrotor, bearing |
| stator tube, inside r; inner ends of the ribs | 1650; 1690 | about 1995; 2060 (was 1935; 2000 for the shaft of r 1885; moved by the same 60, not yet agreed) | stator |
| stator disc, inside about r 2000 | s 6680 to 6760, bore r 1100 | 236 further back, bore r 1235; about 150 if a thin end cover proves possible. PROPOSED with the smooth nose: rear face at s 7096 (100 further back still), bore about r 1360; not yet shown to fit or to hold. The outer part with lock, brake and turning tool stays | stator |
| rotor lock holes in the brake disc, r 5044 | 40, one every 9 degrees | 36, one every 10 degrees, one at 0: every blade locks exactly level and exactly plumb; the two pins at 90 and 270 always meet holes together | genrotor |
| segments of the brake disc | 10, joints at 4.5 + 36k; 100 M36 | 12, joints at 5 + 30k, because a joint at 40.5 would cut the hole at 40; 108 M36, one every 3.33 degrees, and their threads in the rim | genrotor |
| turning tool | stroke 9 degrees, eye 15 to 24 degrees from its mount | stroke 10 degrees, eye 16 to 26, 1 degree outside the near hole; cylinders about 60 longer, stroke 741 to 822; about 50 of air to the calipers at 45 and 225. Mounts and calipers stay | stator |
| nose, outside r / bore r / front end | 1100 / 1000 / 4565 | 1235 / 1000 / 3895 | bearing |
| nose flange, face of the bedplate | s 6760, 6880 | **PROPOSED, draw nothing yet.** The flange 6996 to 7116 with 84 M56 at r 2050 is withdrawn (bent about ten times too much), and so is the rule that the nose may widen only from the stator disc on: behind the disc the wall then turned by 45 degrees and reached about 640 N/mm2, where about 170 is allowed. Now: one smooth, thicker cone behind the inner ring of the rear bearing (s 6706). Outside r at s: 1235 up to 6690, 1256 at 6800, 1284 at 6916, 1312 at 7000, 1353 at 7096, 1403 at 7190, 1476 at 7300, 1662 at 7500, 1871 at 7700. Inside r: 1000 up to 7090, 1047 at 7300, 1152 at 7500, 1300 at 7700. Seat of the stator disc: ring s 7096 to 7190, out to r 1540, corners R 110 in front and R 120 behind. Joint face s 7900, ring r 1310 to 1980, 300 thick; behind it the tube, r 1560 to 1760, straight for 330, then widening over 1500. Studs M64 on r 1420 (60) and r 1840 (72). Peak 188 on the turned skin and 166 at the joint in a fast model; solid model, life and studs still to be shown | bearing, yaw, stator |
| way for people | bore r 1000 | the same; walkway and rails start 670 further forward | bearing |
| front earthing | track in the shaft's sleeve, s 4295 to 4365 | track in the bore of the hub's back wall (r 1330), s 3720 to 3790, brushes on arms at the nose's front end; the rear track stays on the outside of the shaft, r 1885, s 5960 | hub, bearing |
| cables through the bore, slip ring plugs | s 4060 and 4530 to 7000 | places on the slip ring stay; the nose reaches over them 670 further forward | electrical, bearing |

**In question since 24 December, evening:** the nose as in the table (r 1235 up to the stator disc) is overloaded behind the disc, about 640 N/mm2 against about 170. Being calculated instead: joint face to the bedplate at s 7900; nose r 1235 up to s 6690, then a smooth cone (1256 at 6800, 1284 at 6916, 1312 at 7000, 1353 at 7096, 1403 at 7190, 1871 at 7700); inner part of the stator disc 100 further back than in the table (s 7016 to 7096), ring on the nose behind it to 7190. Proposed for the seat: bolt circle r 1576, ring out to r 1650, 72 fitted bolts M56 10.9 with nuts behind (crew/checks/disc_seat.py). Outer part of the disc with lock, brake and turning tool stays. Draw nothing of it, and nothing of the three rows nose, nose flange, stator disc.

## Generator disc and magnet bolts, planned, not drawn: what was measured for the five M16 a module

Measured by the order's owner on the drawn rotor without panels, socket 33 mm wide, straight outwards, bolt up to 40 mm beside the middle of the pole; s along the shaft from the hub centre.
- No row at s 4980-5090, 5680-5785, 6360-6480 (stiffening rings, all poles).
- Avoid s 4410-4480, 5225-5265, 5400-5440, 5570-5615, 5920-5960, 6095-6135, 6265-6310 (some poles). Between these, rows are free on 196 of 200 poles.
- Four poles have a drum_rib on their middle, at 82.8, 172.8, 262.8, 352.8 degrees (from +y): turn poles against ribs by half a pole, or two rows beside the rib.
- On the middle line 115 of 200 poles are closed by a fin: bolts stand in the gap of two fins. Not tested: swing of the wrench, wall of a real socket.
- Dowels brake disc to rim: 70 H7/h6, reamed through both together, once the segments are bolted on; vent 6 mm, M20 to pull. One of twelve seal carrier parts comes off first.
- Lock pin 160 mm in 30CrNiMo8, sized with 700/900. Bushes of the lock holes: wall 20 (outside 201), edge towards the housing relieved 0.3 mm over 30 mm; bush in the housing 0.2 over 30 at its front edge. Dust holes at r 4930 beside a bush are left out or moved. Free length disc to housing 20 is a wish, 34 is what is drawn.
- The last 8 modules must be reached too: turn the poles against the ribs, or the four drum_ribs move.
