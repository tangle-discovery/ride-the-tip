# Generator, final shape: one sheet before the frame is drawn
State 24 December, 23:55. Nothing here has been built. "Agreed" only where both the generator's and the strength's owner said so (G and S). Nothing here is for the page yet. S: please correct your lines.

| Item | Number | Reason | Weight | State |
|---|---|---|---|---|
| Inner tube | r 1995 to 2105 (110), front end s 6170 | pull of the magnets, shift and tilt: 0.476 | tube, foot, forgings about +6.0 t, reckoned with foot 140; to be summed again with 110 | agreed, subject to S's last solid run |
| Foot | 110, to r about 2125, radius 60 | the same; 140 brings nothing for the oval | as above | agreed, same condition |
| Forging at the foot | one piece with the root of the disc, radii 40 both faces, welds at s 6570 (tube) and r 2200 (disc) | life of the corner weld | as above | shape agreed; life with tube 110 open, forged-hold-231001 runs |
| Front ring | web 30 at s 4413, 480 deep from the drum at r 4455, flange 200 x 40 (inside r 3935) towards the stator disc, welded to the drum all round; four holes of 80 for leads near r 4360, small ones for lamps, a drain; no large air holes; ribs stay ending at s 4905 | going oval: 0.62 with the bridges below, limit 0.65 (ring theory on the solid) | ring and bridges about +4.5 t (S), to be weighed from the solids | agreed, subject to S's last solid run. Moves rail, front floor beam, gratings, lamps behind s 4620 |
| Man-holes of the generator disc | ring covers their outer 70 mm | follows from the ring | 0 | way through to be checked by the order's owner |
| Bridges on the rotor's end flange | flange stays at r 5720; at each of the 8 butts one plate on the rear face, 25 thick, r 5553 to 5718, four M30 10.9 each side, two by two at r 5590 and 5680, 60 and 150 from the joint | the pieces only butt; without bridges 0.68, over the limit; 251 kN by friction against about 120 (S, by hand) | in the 4.5 t | agreed; fits by the drawing, not drawn |
| Drum | 43 thick, r 4455 to 4498 (now 4475 to 4518); hoops and gussets move in with it by 20 | 20 mm behind the iron and gap 12 | about -0.1 t | thickness and first 18 agreed by S, the last 2 by G |
| Behind the iron | 20 mm instead of 1.8 | all 24 ducts must reach a window | 0 | G; S accepts if the drum keeps its thickness |
| Bars of the blocks | 13 feet a bar, 80 long, 36 wide below the iron (neck in the iron stays 24), 20 high, M16 thread at least 20 deep in full steel; each in its own pocket of the drum, 36 H9, 5 deep, corners radius 6 or more, foot 4 in it, never on the ground | the shear goes through them; friction does not hold; open between the feet for the air | about +0.3 t, to be weighed | agreed by S for width 36 by hand: 65 N/mm2 on the side, 104 with 2.5 mm in, short circuit of 3 times rated (assumed). Neck of 24 where it enters the iron: G asks S to look at it |
| Shims | at each of the 13 bolts, up to 75 long, clear of the ducts | friction, setting out | small | agreed; some bolts stand at a duct and must move |
| Setting out | front and rear apart, centred for the average at 10 m/s, not at standstill | weight, tilt, wind | 0 | amounts from S after the last solid run |
| Air gap | 12; the stator gives the 2 mm: iron, bars and drum go 2 further in, tooth tips r 5066.7, rotor unchanged | rotor could touch at 10 | about -0.1 t | 12 decided by the lead; the side chosen by G, S may object |
| Heat between iron and rim | gap closes 1.6 to 1.9 mm, 2.4 at worst (gap 12) | crew/checks/gap_heat.py | | cooling not drawn yet |
| Coil | 80 turns of one strip 16.5 x 4.8 | current crowding 1.5 instead of 10 times the plain loss | up to about +1 t, to be weighed | decided, in crew/stator.py |
| Straps in series | none | one pair alone gives 3.4 kV | 0 | decided |
| Bar in the terminal box | 40 x 20, joints taped after bolting | 40 x 8 would reach 333 C, this one 92 | small | decided, not drawn |
| Ceiling for the warm air | sheet between the ribs at r about 4250, front ring to stator disc, coolers set in | without it the fans only stir the air inside the stator | 0.3 t aluminium, 0.6 t steel | decided by the lead, not drawn |
| Air coolers | fins 0.5 thick, 3.2 apart (now 1.2 and 9.6) | as drawn the copper reaches about 218 C | +0.13 t | decided by the lead, not drawn |
| Fans | 24 radial wheels, each 2,400 m3/h at 480 Pa, about 14 kW in all | an axial fan would probably stall | about the same | decided by the lead, not drawn; maker's curve still to be read |
| Roof coolers | two deep, fins 0.3 thick and 2.6 apart | one deep: 171 C, 73 percent of torque at 40 C | about +1.7 t with liquid; supports not checked | decided by the lead, not drawn |
| Rating | torque kept; full torque up to 25 C outside, 84 percent at 40 C; 14.8 MW at the terminals instead of 15.0 | heat sum with gap 12: 158 C by the second way at full torque and 40 C, limit used 140 | | decided by the lead as a stated limit; cooling not drawn, so not proven |

## Before "shape fixed": the end of a rib on the inner tube (open, 25 December)
- As drawn it fails: the worst place is the front edge of the tube, s 6170 to 6184, where rib and tube end together. 0.6 to 1.0 years (class 56, tube 65, 3 and 2 mm). For 25 years with tube 110 its stress must fall to 0.41 (2 mm) or 0.34 (3 mm) of today's. 0.55 to 0.6 by thickness alone is NOT enough (crew/checks/rib_end.py).
- Proposed: one forging from s 6170 to 7096. The first 60 mm of each rib turned and milled from it, radius 40 both sides to the tube, weld out in the rib at r 2165, full depth and ground. The flange of the rib ends 250 mm above the tube, tapered (a blunt end is class 50 to 56 again); not calculated yet. The weld at s 6570 falls away.
- With plain steel in that radius (class 125, 1.3 for the radius assumed) the share may be 0.71 (2 mm) or 0.59 (3 mm): thickness alone may just do. Weld in the rib: class 90, 80 beside it, full depth, run-off plates cut off, ground flush, edges ground, all tested (agreed with the strength owner, from memory). Rib end on the skin of the tube: 50, bad case 36. The 1.3 only ranks shapes; the stress in the radius counts from two meshes within 3 percent.
- Not shown yet. The sum on the solid is ready (crew/checks/rib_root.py: plates with flange against turned roots), not run. LIMIT: nobody has asked a forge. Finished piece about 16 t (hand sum), 4.4 m across, 0.93 m long; a plain blank ring with 7 to 10 mm to turn off is about 63 t, less if it is forged nearer to its shape. A search listing names ring mills for 10 to 11 m and 80 to 95 t; the pages could not be opened, so it stays not known.
- If 3 mm comes out short: the rib starts 100 to 150 mm behind the front edge of the tube, tube unchanged. By hand first.

## Shape fixed, 25 December, 00:05: tube, foot, forgings, front ring, drum, bars, gap
These do not change any more through the heat: gap 12, 20 mm behind the iron, drum r 4455 to 4498, ring web 30 at s 4413 from r 4455 to 3975 with flange 200 x 40 to r 3935, 13 feet a bar 80 x 36 x 20 in pockets 5 deep, tube and foot 110. What may still change is only fins, wheels, water and sheet metal.
What hangs on the frame for the cooling:
- Ceiling at r 4250, sheet of 1.5 to 2 mm: hung under the hoops of the drum on brackets that CLAMP the hoop's flange, no holes in it. Behind, clamped the same way to the flanges of the ribs. No holes in ribs, no welds.
- Front edge: 24 tapped M8, 20 deep, in the web of the front ring at r 4250, near the middle of its depth. Rear edge: 24 tapped M8, 20 deep, in the stator disc at r 4250.
- The twelve air coolers keep their present hangers under the drum; new fins make each about 11 kg heavier.
- The second row of roof coolers stands on the portal on the nacelle roof, nothing of it hangs on the generator. Its posts and beams are not checked for the 1.7 t.

Weight of the head: 1,688 t with tube and foot, 1,700 is the end. Ring and bridges 4.5, cooling and bars 2.3 to 2.6, copper up to 1: about 1,695 to 1,696, before stronger supports on the roof and before anything for a gap of 12.
Sums: crew/checks/heat_road.py, gap_heat.py, slot_eddy.py, power_road.py; strength: analysis/strength.
