The machines of the trial runs for the emergency stop (24 December), so that these runs can be made again. Put NAME.json in the place of `run/machine_drawn.json` and NAME.rings.json in the place of `analysis/strength/ring_limits.json`.

| name | walls of the tower | head, t | mark | runs |
|---|---|---|---|---|
| 1308 | table 1 | 1,308 | a90b318e3b60 | stop1308 (`run/stop_check.mjs`, all winds) |
| 1550 | table 1 | 1,550 | 24844c075b08 | stop1550 (the same) |
| 1700_table1 | table 1 | 1,700 | 061de5ed570a | t1700 (gust at 20 to 24 m/s, turbulence at 24) |
| 1700_new | `analysis/strength/results_walls_1700.json` | 1,700 | 1f1c72593136 | w1700 (`SET=size`), fast1516 (`STOP_PITCH='[[0,2],[2,0.5]]'`), w1700t16, w1700bend |

Walls and head weight were put in by `run/trial_walls.py`, not drawn. Each stop: `python run/openfast.py DECK OPENFAST LIBDISCON OUT NAME` with the names of `node run/stop_check.mjs codes`.
