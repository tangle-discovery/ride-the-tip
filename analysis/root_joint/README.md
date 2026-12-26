# The joint that holds the blade

Run: `python analysis/root_joint/joint_fe.py`, `fatigue.py` (reads `analysis/loads`) and `insert_tip.py`. The reference gives no root joint. This one is ours.

**What we got wrong first.** Our first joint had 168 studs M42 and lasted 2.2 years. The studs were
short and carried 14 % of every swing. So we made them longer and thinner in the waist, put a sleeve under the nut, and used more of them.

| | first joint | final joint |
|---|---|---|
| studs | 168 x M42 | 200 x M42, 36 mm waist, 250 mm sleeve |
| share of an outside load the stud feels | 0.145 | 0.072 (finer mesh 0.072) |
| stud life, category 50, years | 2.2 | 139 |
| on earlier loads | 1.53, then 1.52 | 85, then 84 |
| extra stress before life falls to 25 years | | 1.41 times |
| preload, kN | | 670 |
| clamp left at the worst load, kN | | 228 |
| life if the preload is lost | | 3.6 days |

The hand value for the share is 0.22, three times the finite element one. It assumes the load enters at the ends of the clamped stack; most of it
enters beside the joint face, where the clamped parts are stiff.

**Same stud, same load, two rule books.** The building code (EN 1993-1-9, category 50) gives the first joint 2.2 years. The bolt makers' guide
(VDI 2230) gives it 32. They differ by 1.8 in allowed stress, and at these small swings that is more than ten times in life. The guide
describes a good bolt in a test machine; the code describes the worst of many in a real flange. We designed to the code. With the guide we would have
kept a joint that the code condemns.

**The glue at the deep end.** The stretch of the glass has to stop where the steel begins, so the glue there hands over most of the pull in a few centimetres. In our first insert, a solid tail turned down to
20 mm, that made 60.2 MPa at the design load. Such glues bear 20 to 30. A colleague found it, and a second model agrees. The tail is now hollow and thins to 1 mm,
the glue grows from 1 to 4 mm, and the last 100 mm of it is a flexible kind: 17 MPa, finer mesh the same (`insert_tip.py`).
**This stays a known weakness.** It is a linear sum, a mean over 5 mm, because at the very corner such a sum has no finite answer. The glue is also pulled apart there by 14 MPa, and we did not ask whether a crack
that starts would stop.

## Still open
- The tensioning tool: its footprint (92 mm) and height (230 mm) are our assumptions, not a maker's. They force tensioning every second stud.
- Studs do not share evenly and they bend a little. Neither is modelled. The margin has to cover it.
- Both fatigue curves are from memory. A pull test of one insert in laminate would settle the glue and the share.
- Three ten-minute winds per wind speed. One wind at a time the final joint lasts 133 to 146 years.
