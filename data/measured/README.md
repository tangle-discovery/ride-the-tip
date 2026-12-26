# Measured data used to test the core

One full-size machine in the open air (`mod0/`) and two wind-tunnel models. The two models are rebuilt from the downloads by
`python -I data/measured/extract.py DOWNLOAD_DIR`; nothing there was read from a plot. MOD-0 was read from printed plots; its errors are below.

## mod0/ : NASA/DOE MOD-0 with steel-spar blades, Plum Brook, Ohio, 1978-79
Two blades, 38.4 m, rotor behind a truss tower, 31 rpm, rated 100 kW, 7 hours of data. Reports of the United States government, opened at osti.gov.

| file | content | source (PDF page) |
|---|---|---|
| `power.csv` | alternator power against nacelle wind, up to rated; no bars in this figure | NASA TM-81588, OSTI 6779875, Fig. 7 (23) |
| `power_bars.csv` | five of the same power points with 16 and 84 percentiles; read by eye, about 1 kW and 0.05 m/s; the first bar runs off the plot (`nan`) | NASA CP-2185, OSTI 6296674, Fig. 9 (25) |
| `flatwise_steady.csv`, `flatwise_cyclic.csv` | flatwise moment 1.14 m from the axis, with 16 and 84 percentiles | TM-81588, Fig. 9 (24) |
| `edgewise_steady.csv`, `edgewise_cyclic.csv` | edgewise moment, same gauge | TM-81588, Fig. 10 (25) |
| `machine.json` | rotor, weights, tower, what is assumed and why; NACA 23024 "half rough" section curves | TM-81588, pages 7 to 18; section curves, chords and pitch from NASA CP-2185, OSTI 6296674 (22 to 24); tower blockage from NASA TM-73711, OSTI 7212981 (8) |

- `trace_loads.py` and `trace_section.py` read the plots at 400 to 420 dpi; the page scans are not copied here. One pixel is 0.2 to 0.3 kN m and
  0.013 m/s. The printed tick marks are themselves uneven by up to 1.0 kN m, 0.7 kW and 0.07 m/s, and that is the error to use.
- Steady is half of (maximum + minimum) in one turn, cyclic half of (maximum - minimum). The report counts the driving edgewise direction as
  negative, and flatwise is positive when the blade is pushed downwind; the second is our reading, from the way the load falls to about
  -40 kN m in a light wind.
- Wind is from an anemometer on the nacelle. The averaging time is not stated. `machine.json` lists what was assumed.
- The bars in CP-2185 are not labelled there; we take them to be the same 16 to 84 percentiles as in TM-81588.
- Lift is read to about 0.01 and drag to about 0.003. We do not know NASA's source for the two curves, and the drag
  curve as printed does not agree with the power NASA computed (`validation/measured/README.md`).

## phase6/ : NREL/NASA Ames Unsteady Aerodynamics Experiment, Phase VI, sequence S
Two blades, 10.06 m rotor, 24.4 x 36.6 m tunnel, upwind, no cone, tip pitch 3 deg, 72 rpm.

| file | content | source | licence |
|---|---|---|---|
| `measured.csv` | rotor torque (N m) and thrust (N) at 7 and 15 m/s: mean, low, high | `kynema-driver/NREL_Phase_VI_Turbine/reference_data/exp_torque.dat`, `exp_thrust.dat` in github.com/Exawind/exawind-benchmarks (now kynema/kynema-benchmarks), commit f97c5e54a4b2c71517e382f3c808e4477961596e | no licence file found in the repository; eight measured values and their bars are quoted, with source |
| `machine.json` | chord, twist, airfoil per station; S809 polars; blade mass and stiffness | github.com/OpenFAST/r-test, commit dd5feaaaa500ba7283140107806300d551cff0a7, `glue-codes/openfast/UAE_VI` | Apache-2.0 |

- We took the measured values from that benchmark repository, **not from the original test report** (NREL/TP-500-29955, 2001), which is on a
  host we cannot open. The benchmark page cites that report. Its text calls the bars "experimental error" in one place and "the standard deviation of the
  experimental measurements" in another. It does not say how torque and thrust were measured. A public forum
  answer, seen only as a search summary, says torque came from a shaft strain gauge and, separately, from pressure taps at a few stations.
- Speed 72 rpm and density 1.246 kg/m3 are from the same benchmark page. The deck uses 71.9 rpm.
- The page gives the rotor diameter as 10.529 m; the deck's tip radius is 5.029 m, so 10.058 m. We use the deck.
- Pitch 4.815 deg is the deck's value. With the deck's tip twist of -1.815 deg it is 3 deg at the tip.
- The polar `Mod_S809_Outboard` is headed "OSU data at Re=.75 Million, Clean roughness", with a Viterna extension (aspect ratio 11). The
  other S809 polars are the same data "Adjusted for Post Stall" at the radius in their name.

## oldenburg_1p8m/ : pitch steps on the MoWiTO 1.8 m model rotor
Three blades, open-jet tunnel with a 3 x 3 m nozzle, 480 rpm, 6.06 m/s, air density 1.20 kg/m3, turbulence about 0.3 %.
Source for everything here: Zenodo, doi 10.5281/zenodo.5552172 (2021), CC-BY-4.0. The nozzle size alone is from a search summary of the paper.

| file | content | original |
|---|---|---|
| `loads_strain_gauge.csv` | thrust (N), root flap moment (N m), torque (N m), averaged over 2 ms | `loads_SG_data.mat`, description table 4 |
| `loads_reconstructed.csv` | thrust and flap moment the experimenters rebuilt from the measured velocities and the supplied polars; `UA` adds their unsteady-section model. Part measured, part computed | `loads_LDA_data.mat`, table 5 |
| `axial_induction.csv` | axial induction at nine radii, averaged over 5 ms | `induction_data.mat`, table 2 |
| `axial_induction_ci95.json` | the 95 % interval given for each radius | same |
| `machine.json` | chord, twist, polars | `MoWiTO_for_simulations_2021.zip` |

- `pos` is the step from 5.0 to -0.9 deg (load rising); `neg` is the step back (load falling). The description does not say
  so; we read it from the thrust level.
- The polars supplied are **computed** (XFoil, extended by Viterna), not measured.
- The description gives no uncertainty for the strain-gauge loads and no gauge position. The paper (doi 10.5194/wes-6-1341-2021) is on a blocked host.
- Tilt and cone are zero, overhang 125 mm: read from the drawing and the CAD file in the zip.

## Looked at for a full-size machine
MOD-0 was complete enough, so the search stopped there: seven documents opened, three more downloaded and not read. What the others lacked:

| document (OSTI number) | what it lacked |
|---|---|
| MOD-0 free-yaw tests, 1983 (5936891) | another rotor (teetered, moving tips); no blade loads |
| MOD-0 operations and performance, 1977 (5252397) | older aluminium blade, twist and section tables not in it; used for the wind-reading comparison |
| MOD-0 and MOD-0A blade loads, 1977 (7212981) | older blade, geometry not in it; used for tower blockage |
| MOD-0A reports (5625708, 6314502) | searched by keyword only: design and blade material tests; nothing found that pairs section data with measured loads |
| two scans without a text layer (5025187, 6282160) and one long report (6005927) | not read once MOD-0 proved complete |
| NASA power study of 1982 (6763041) and three more | osti.gov answered "too many requests" after our downloads; not needed in the end |

## Wanted and not opened
| case | why it matters | what happened |
|---|---|---|
| Tjaereborg 2 MW, loads and wind 1988-93, data.dtu.dk 16701961 | full scale, open air, 60 m rotor, dynamic wake | the site answers with an empty browser check; its programming interface is refused |
| Phase VI raw channels, A2e archive (uae6) | 5 to 25 m/s, root flap moment | landing page opens; no way to the files without an account was found |
| DanAero NM80, 80 m rotor | full scale, pressures | report opened (osti.gov/etdeweb 990865); a text search found no chord or twist table |
