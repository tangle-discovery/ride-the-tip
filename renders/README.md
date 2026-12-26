# Pictures

Everything here is a **render** (Blender Cycles) of the machine's own solids, the ones `crew/` builds. None of it is a photograph, and the machine has not been built; every picture and film says so in a line of its own. The shades of paint and the two red bands on each blade are the picture's choice, after what is usual at sea; they are not part of the design. Which build a set shows is written in `build.txt`, one line a module.

Machine, sea and sky are all calculated; no photograph is in them. The sky is air and haze, with a few calculated clouds in the main picture; there the light of the sky is raised by 35 % against the model, which leaves it too dark when the sun is low (by eye, not measured). The cutaway has the same sun; the blue over its horizon is set by eye too.

**Added, not part of the machine:** sea, sky, the boat, the neighbouring turbines (copies of this one), the light of a hand lamp or studio in some close pictures, and what a surface looks like: paint, wear, dirt, weed, rust. The modules draw rust runs, slime and weed as thin plates; the pictures leave those plates out and paint the same things on the wall. Nothing else is taken away without being said in the table.

| picture | what it shows |
|---|---|
| `hero.png`, `wide.png` | the machine from the deck of a crew boat, eye 4 m over the water, 76 and 150 m from the foot; upright and wide. Bend, turn and pitch of the rotor are those computed for one moment of `run08` (8 m/s at the hub), and the waves have the height and period of that case; the wind near the water (6.3 m/s) and the share of white crests are our estimate for it. Foot and tower stand turned under the nacelle, as after a change of wind, so that landing and ladder show. The person on the platform is 1.80 m tall and there for size only |
| `cutaway.png` | the nacelle cut open along the shaft. The blade that would stand before the lens is left out; two large pale lamps out of the frame light the cut side; one technician for size |

The `.jpg` files are small copies of these for the first page, made by `page/shots.py`.

Other views (`evening`, `heli`, `landing`, `bearing`, `generator`, `yaw`, `pumps`, `flange`, `bladeroot`, `bladecut`, `exploded`) can be drawn with the same programs; they are not in this set.

## Films

60 frames a second. Turn, pitch, bending of blades and tower are read from `run/cases`, nothing of the machine is moved by hand; only the camera is; wind, sea state, events and passed limits in the captions come from the same files. The water has the height and period of the case but not the same single waves. In the emergency stop the tower passes its buckling load; the sum goes on as if it held, and the film says so from that moment. Gust and stop show the machine at rest as a pale outline, both true to scale; where a case leaves the range its model was checked for, a line says so. The assembly film follows `crew/order.json`: pieces whose way in has not been worked out only appear, and the caption says that too.

No film is kept here: the older ones showed an earlier build and were taken out, and none has been made of this one. The programs are here.

## Draw them again

The build has to stand on the farm first (`crew/farm.sh all`). Then:

    COMMIT=abc1234 renders/all.sh      everything, from that version only
    TRY=1 renders/all.sh               the whole way small and rough, touches nothing here
    renders/all.sh pictures heli yaw   some of it
    renders/draw.sh NAME 960 640 96    one, small, to look at
    renders/film.sh NAME 960 540 32 0:1920:40    every 40th frame of a film

| file | what it is |
|---|---|
| `pic.py`, `near.py` | the list of pictures, camera, what the lens sees; the scenes inside the machine |
| `film.py`, `film_side.py`, `motion.py`, `rig.py` | the films; the computed motion; how the machine hangs on it |
| `look.py`, `sky.py`, `heaps.py`, `common.py`, `boat.py` | surfaces; sky and light; single clouds, no longer used in the pictures; the sea; the boat |
| `lens.py` | from light to picture: lens, chip, colour |
| `stage.py`, `job.sh`, `draw.sh`, `many.sh`, `film.sh`, `lists/` | how the work is spread over the cards |
| `cut.py`, `hero.py`, `shots.py` | used by the strength sums, by the page and by `make.sh` |

A picture that comes out black is refused with an error, and so is a build in which a module could not be drawn cut open. `PARTIAL=1` lets an older drawing stand in for trials; `build.txt` then says so and `all.sh` will not use it.
