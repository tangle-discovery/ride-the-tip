# Load cases for tower, transition piece and pile

**Not run yet as a whole.** `run/run.sh` runs cases 1, 3 to 5, 6 to 10 in this core (`load_set.mjs`; the storm there is the decided one of 10.1 m, with 16.5 m as a ceiling). Nothing here has been built.
Site: the reference turbine's own metocean file, US East Coast (`Documentation/ArchetypeOffshoreSites-DistributionParameters.xlsx`): wind Weibull 9.77 m/s and 2.12, the expected sea for each wind, the angle between wind and waves for each wind. The head keeps the class of the machine, IB, mean 10 m/s Rayleigh (the class stands in the reference files). The tower must pass both: the same runs, counted once with each distribution of the wind.

| no. | case | winds, m/s | waves | seeds | runs |
|---|---|---|---|---|---|
| 1 | running, normal turbulence, fatigue | 4 to 24 in steps of 2 | the site's height and period; 0, 45, 90 degrees to the wind | 6 along, 3 each for the others | 132 |
| 2 | the same with the higher seas that go with that wind (9 in 10 lie below) | 10, 14, 18 | 0 and 90 degrees | 3 | 18 |
| 3 | idling, fatigue | 3, 10, 26, 32 | 0, 45, 90 degrees | 3 | 36 |
| 4 | running, extreme turbulence | 10 to 24 in steps of 2 | along | 6 | 48 |
| 5 | running in the severe sea (DLC 1.6) | 10, 12, 14, 18, 24 | height of the one-year storm, as a stand-in; along and square | 3 | 30 |
| 6 | emergency stop, the pitch program of the strength owner | 11.4, 13, 18, 24 | along and square | 6 | 48 |
| 7 | one blade stuck, grid lost | 12, 18, 24 | along | 3 | 9 |
| 8 | storm of fifty years, parked, yaw error -8, 0, 8 degrees | 50 | sea A: 16.5 m, periods 14.4 and 18.5 s; sea B: 9.1 m, 16.3 s; along | 6 | 54 |
| 9 | the same storm, sea A, waves square to the wind | 50 | 14.4 s | 6 | 6 |
| 10 | storm of one year, one blade stuck in working position | 40 | 9.7 m, 11.3 s | 3 | 3 |
| 11 | grid lost in the storm, wind from any side, every 30 degrees | 50 | sea B | 2 | 24, in OpenFAST only |
| 12 | highest single wave, 23.4 m, breaking | 50 | on the pile, slowly passing, with its slam | - | needs a program of its own |

384 runs in this core, each 600 s kept after 60 s, and 24 in OpenFAST. Twelve of the core's runs are repeated in OpenFAST (cases 1, 6, 8, waves along and square).
Time: one core run took about one minute of one processor when measured (65 s of machine time in 5.7 s), so about 7 processor hours, or 15 to 25 minutes on 32 processors. OpenFAST: at most 0.8 processor hours a run, so 36 runs in about 1.5 hours on 32. Queue not counted. Kept results: cycles and peaks only, a few MB.

## What has to exist first
- Waves from any side in the core: done (`waveDir`). Not yet compared with OpenFAST.
- One script for the set, which keeps cycles at points round the wall, as `run/damper.py` does. Not written.
- Case 2: height from the site's gamma distribution for each wind. Not read out yet.
- Case 12: neither code here handles a breaking wave.

## The storm sea
`run/storm_sea.py` makes `storm_sea.json`. The file of the site gives 16.7 m and 18.5 s for fifty years, from buoys in mostly deep water. No design sea for the monopile in 30 m was found in the reference files: its pile was sized with one sea of 4.52 m and 9.45 s.

| way to the depth of 30 m | 50 years | 1 year |
|---|---|---|
| depth-limited spectrum (TMA, 1985) | 9.1 m, 16.3 s | 7.7 m, 10.2 s |
| most a saturated spectrum holds (Vincent, 1982) | 10.1 m | 6.2 m |
| height at most 0.55 of the depth | **16.5 m, 18.5 s** | **9.7 m, 11.3 s** |

The ways differ by almost two. The harder one counts until a source settles it. It is a ceiling, measured in water of 5 to 9 m, and not a forecast for this place: the truth probably lies between. Our old 9 m agrees with the spectra in height, but its 13 s is shorter than theirs.
Highest single wave: 1.86 x 16.5 would be 31 m, more than can stand. It breaks at **23.4 m** (0.78 of the depth; Miche gives 23.7 m for 18.5 s).
None of the papers could be opened from here. The formulas are from memory, their constants 0.142, 0.78 and 0.55 confirmed in search extracts. Tide and surge are missing: each metre more water allows 0.78 m more wave.
A wave of 23.4 m in 30 m of water stands far more above the still water than below it. By a rough share of 0.8 its crest reaches 19 m, above the working platform, whose top is drawn at 14.4 m. That is not checked anywhere yet.
