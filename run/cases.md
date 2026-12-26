# The cases: peaks beside what the parts can carry

Written by `node run/table.mjs` from `run/cases/peaks.json` (`run/cases.mjs`). Computed, nothing measured, nothing built. One wind and sea for each case here; other winds are further down.
Loads carry no load factor. Limits carry no safety factor. A certifying body would put about 1.35 on the first and take 10 to 30 % off the second.

| part | start | run08 | run12 | run18 | gust | stop | storm | limit | used | what happens there, and from where |
|---|---|---|---|---|---|---|---|---|---|---|
| tower wall 106 m up, its weakest ring, MNm | 115 | 72 | 68 | 92 | 109 | **201** | 132 | 183 | 110 % | buckles; analysis/support/gust_buckling.py |
| rotor speed, rpm | 7.92 | 6.94 | 8.05 | 8.28 | 8.20 | **8.92** | 0.63 | 9.07 | 98 % | published over-speed trip; not a strength |
| pitch bearing, worst ball, MNm | 71 | 58 | 77 | 65 | 76 | **92** | 39 | 161 | 57 % | 4.2 GPa, the usual limit for a ball at rest (from memory, ISO 76 not opened); analysis/bearings/pitch.py: 3.82 GPa at 121 MNm |
| blade root joint opens, MNm | 71 | 58 | 77 | 65 | 76 | **92** | 39 | 184 | 50 % | clamp of the worst stud gone; analysis/root_joint: 670 kN tight, 228 kN left at 121 MNm, drawn on in a straight line |
| tower foot, MNm | 222 | 164 | 249 | 141 | 356 | **402** | 232 | 1058 | 38 % | steel yields; analysis/support, as quoted in sim/turbine.js |
| blade spar, strain, per mille | 2.74 | 2.60 | **3.34** | 2.98 | 2.80 | 3.21 | 2.08 | 9.14 | 37 % | carbon crushes; published material table, Xc / E |
| pile at the sea bed, MNm | 342 | 278 | 393 | 312 | 488 | **508** | 318 | 1432 | 35 % | steel yields at 335 MPa (assumed grade S355 at this thickness), bending alone |
| blade past the tower, m | 16.44 | 16.54 | 16.26 | 17.01 | **16.08** | 17.14 | 18.43 | 0.00 |  | strikes. The core lets the tip pass about 1.4 m too far away (README.md, one wind speed compared) |

## What happens in each

**start**: From standstill to power in 12 m/s. The brake is off, the blades come out of the wind-vane position in steps (assumed: to 30 degrees at 2 a second, held there until 3 rpm, then the published controller), the generator takes hold at 5 rpm. Wind 12 m/s with 17 % turbulence, waves 2.12 m, 9.33 s; 300 s kept.
Mean power 11.1 MW, rotor 0.1 to 7.9 rpm, tip bend up to 17.5 m, tower top -0.92 to 0.87 m downwind and -0.52 to 0.31 m sideways. Outside what the core can be trusted in for 3 % of the time (stall).
Events: 41.15 s controller takes over; 61.55 s first power; 98.92 s at 95 % of full power.

**run08**: Normal running, 8 m/s. Wind 8 m/s with 20 % turbulence, waves 1.44 m, 8.48 s; 600 s kept.
Mean power 6.4 MW, rotor 4.4 to 6.9 rpm, tip bend up to 14.5 m, tower top -0.30 to 0.59 m downwind and -0.18 to -0.01 m sideways.

**run12**: Normal running, 12 m/s, just over rated. Wind 12 m/s with 17 % turbulence, waves 2.12 m, 9.33 s; 600 s kept.
Mean power 14.9 MW, rotor 6.6 to 8.0 rpm, tip bend up to 19.1 m, tower top -0.01 to 1.02 m downwind and -0.32 to -0.05 m sideways.

**run18**: Normal running, 18 m/s. Wind 18 m/s with 15 % turbulence, waves 3.65 m, 10.72 s; 600 s kept.
Mean power 15.0 MW, rotor 6.8 to 8.3 rpm, tip bend up to 11.4 m, tower top -0.37 to 0.43 m downwind and -0.58 to 0.17 m sideways.

**gust**: Extreme operating gust of the design standard on 11 m/s, with half the normal turbulence and waves. Wind 11 m/s with 9 % turbulence, waves 1.93 m, 9.12 s; 100 s kept.
Mean power 14.8 MW, rotor 7.0 to 8.2 rpm, tip bend up to 17.7 m, tower top -0.95 to 1.58 m downwind and -0.32 to -0.03 m sideways.
Events: 30 s gust of 4.1 m/s; 30 s Gust on its way.

**stop**: Emergency stop: in 13 m/s the grid goes, the generator lets go at once, the blades turn out of the wind at 2 degrees a second. Wind 13 m/s with 17 % turbulence, waves 2.34 m, 9.55 s; 150 s kept.
Mean power 2.9 MW, rotor -0.1 to 8.9 rpm, tip bend up to 13.8 m, tower top -2.19 to 0.72 m downwind and -0.34 to 0.31 m sideways. **Too much: tower wall 106 m up buckles at 36.05 s. The run goes on to show the whole load; a real machine would not.** Outside what the core can be trusted in for 41.4 % of the time (stall).
Events: 30 s grid lost; 30 s Grid lost: no torque to hold the rotor, blades to feather.

**storm**: Storm of fifty years, 50 m/s and 9 m waves: parked, blades out of the wind, rotor free to turn. Wind 50 m/s with 11 % turbulence, waves 9 m, 13 s; 600 s kept.
Mean power 0.0 MW, rotor -0.5 to 0.6 rpm, tip bend up to 1.4 m, tower top -1.17 to 0.21 m downwind and -1.05 to 1.15 m sideways. Outside what the core can be trusted in for 3.3 % of the time (stall).

## The same cases in other winds and seas

Highest value of each run: the middle one of all winds, and the range. Moments in MNm. The tower ring 106 m up buckles at 183.

| case | machine | winds | tower ring 106 m up | winds in which a limit is passed | tower foot | sea bed | blade root | rotor, rpm | swing of the tower foot (standard deviation) |
|---|---|---|---|---|---|---|---|---|---|
| run08 | in the pictures | 10 | 65 (60 to 71) | 0 | 169 (128 to 203) | 282 (235 to 332) | 62 (56 to 69) | 6.51 (5.86 to 7.63) | 30 (22 to 42) |
| run08 | its weights, published stiffness | 10 | 65 (61 to 70) | 0 | 170 (130 to 206) | 283 (235 to 335) | 64 (57 to 70) | 6.52 (5.86 to 7.63) | 31 (22 to 42) |
| run08 | published | 10 | 41 (34 to 48) | 0 | 197 (168 to 229) | 299 (263 to 354) | 63 (56 to 69) | 6.53 (5.86 to 7.64) | 31 (23 to 42) |
| run12 | in the pictures | 10 | 65 (59 to 70) | 0 | 243 (213 to 264) | 387 (355 to 432) | 77 (73 to 82) | 7.99 (7.82 to 8.16) | 35 (29 to 45) |
| run12 | its weights, published stiffness | 10 | 65 (59 to 68) | 0 | 246 (215 to 262) | 390 (357 to 421) | 77 (74 to 83) | 7.96 (7.83 to 8.14) | 35 (28 to 45) |
| run12 | published | 10 | 64 (54 to 68) | 0 | 274 (254 to 290) | 405 (388 to 430) | 77 (73 to 83) | 7.99 (7.85 to 8.16) | 36 (29 to 46) |
| run18 | in the pictures | 10 | 93 (84 to 105) | 0 | 144 (118 to 169) | 258 (250 to 296) | 66 (60 to 70) | 8.22 (8.08 to 8.34) | 23 (22 to 28) |
| run18 | its weights, published stiffness | 10 | 95 (86 to 104) | 0 | 144 (119 to 170) | 259 (248 to 304) | 67 (60 to 70) | 8.22 (8.09 to 8.34) | 23 (22 to 28) |
| run18 | published | 10 | 62 (54 to 71) | 0 | 174 (139 to 186) | 282 (268 to 329) | 65 (60 to 71) | 8.23 (8.09 to 8.36) | 23 (21 to 27) |
| gust | in the pictures | 10 | 105 (54 to 121) | 0 | 354 (311 to 363) | 507 (458 to 517) | 75 (70 to 78) | 8.07 (7.70 to 8.13) | 62 (29 to 84) |
| gust | its weights, published stiffness | 10 | 111 (55 to 123) | 0 | 358 (317 to 373) | 515 (464 to 527) | 76 (72 to 80) | 8.08 (7.68 to 8.14) | 65 (29 to 88) |
| gust | published | 10 | 98 (90 to 109) | 0 | 386 (354 to 403) | 525 (469 to 568) | 76 (69 to 78) | 8.13 (7.68 to 8.20) | 64 (26 to 84) |
| stop | in the pictures | 10 | 197 (188 to 208) | **10** (tower wall 106 m up buckles) | 389 (370 to 416) | 503 (439 to 520) | 90 (77 to 96) | 8.60 (8.44 to 8.76) | 114 (100 to 120) |
| stop | its weights, published stiffness | 10 | 194 (186 to 207) | **10** (tower wall 106 m up buckles) | 387 (364 to 413) | 497 (432 to 517) | 89 (72 to 94) | 8.60 (8.44 to 8.71) | 113 (99 to 120) |
| stop | published | 10 | 154 (146 to 167) | 0 | 304 (277 to 320) | 393 (330 to 414) | 92 (81 to 100) | 8.66 (8.45 to 8.82) | 105 (93 to 113) |
| storm | in the pictures | 10 | 137 (120 to 145) | 0 | 224 (203 to 272) | 318 (301 to 370) | 38 (33 to 45) | 0.61 (0.56 to 0.68) | 53 (38 to 63) |
| storm | its weights, published stiffness | 10 | 137 (123 to 142) | 0 | 226 (197 to 272) | 320 (302 to 375) | 38 (33 to 46) | 0.61 (0.56 to 0.67) | 54 (35 to 65) |
| storm | published | 10 | 105 (95 to 124) | 0 | 210 (166 to 239) | 326 (267 to 356) | 39 (34 to 45) | 0.62 (0.56 to 0.67) | 41 (33 to 61) |

