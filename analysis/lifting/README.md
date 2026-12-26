# Putting it up

Run: `python analysis/lifting/lifting.py`. Simple statics on published masses. Deck 25 m above the sea and 5 % rigging are assumed.

| lift | hook load, t | hook above deck, m |
|---|---|---|
| tower in one piece | 896 | 131 |
| half the tower | 450 | |
| nacelle, generator and hub together | 779 | 141 |
| generator alone | 387 | 141 |
| one blade and its yoke | 131 | 137 |

A common ship crane lifts 700 t to 125 m (encyclopaedia page, opened). It fails both ways: too weak for the nacelle and 16 m too short for anything
at hub height. A 2200 t crane with a 130 m boom is also too short. The largest we found, 3200 t to 162.5 m, is not ruled out, but
we know it only from a search result (`"opened": false`; the maker's page is closed to us).

**Wind on the blade.** Its flat side is 477 m2. In 10 m/s of wind it hangs 3 degrees out; with the wind along the chord that
takes 21 m/s. So the blade is held edge to the wind. The wind pushes 21 m outboard of the point it hangs from, which turns it with
1.3 MN m at 10 m/s: about 100 kN on a tag line.
On 40 m of rope it swings once in 12.7 s, as slow as a long swell, so a floating ship would feed the swing.

## What to distrust
- The 3 degree limit, the gust factor 1.3 and the 60 t yoke are assumed. A yoke maker's data sheet would settle all three.
- 21 m/s is an upper bound: only drag is counted, and a blade a few degrees off makes lift.
- No crane chart was read, so "not ruled out" means just that. Motions of the ship are not modelled.
