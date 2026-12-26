# Rain on the leading edge

Run: `python analysis/erosion/erosion.py`. Every figure below hangs on one field number and on assumed rain (772 mm a year).

The tip moves at 95 m/s. A drop that meets it pushes with about 80 MPa for a moment (water hammer on a polyurethane coat; 141 MPa on a
rigid wall). We did not compute the coat's strength. We took a field figure, repairs needed after 10 to 15 years on US land
turbines ([study, opened](https://www.osti.gov/servlets/purl/1822650)), and carried it to our tip speed.

| | value | against |
|---|---|---|
| years until the tip coat starts to fail | 3.2 (4.8 from the 15-year figure) | hand rule, speed to the power 6.7: 3.2 |
| radius inside which the coat lasts 25 years | 0.74 of the blade | |
| coat strength needed for 25 years | 1.43 times today's | |
| energy lost with badly worn edges, 10 m/s site | 1.4 % | published for a small turbine: 1.6 % |
| the same at 8.5 m/s | 1.9 % | 1.9 % |

Slowing the tip to 70 m/s in rain above 2 mm/h gives 1.35 times the life for 0.23 % of the energy. Limited to rain above 5 mm/h it
gives only 1.07: most of the damage is done by ordinary rain.

## What to distrust
- The field figure is an assumption made by that study, not a survey, and the fleet's tip speed (80 m/s) is ours.
  With 84 m/s and 10 years the life reads 4.4 years; with 76 m/s and 15 years, 3.4.
- Rain is assumed. One year of drop sizes from the site would settle it.
- The energy loss uses assumed drag and lift changes on the outer 30 %. It agrees with the published run partly because both start
  from similar roughness.
- No salt, sunlight, hail or bad workmanship. All of them shorten the life.
