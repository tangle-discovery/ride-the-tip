# What others have published for this machine

The IEA 15 MW was never built, so most numbers here are one computer model against another. The single measurement is of a 1:70 scale model. Every value names the model version it came from, because the deck has changed since 2020 and the old values are still quoted.

"Second-hand" means the value was read in another paper or page that quotes it, not in the original.

## Blade alone, first modes (Hz)

| Source | Code, model | Flap 1 | Edge 1 | Flap 2 | Edge 2 | Torsion 1 |
|---|---|---|---|---|---|---|
| Project FAQ [1] | BeamDyn properties, current files | 0.508 | 0.695 | | | 4.085 |
| Issue 326, Dec 2026 [2] | BeamDyn driver, v1.1.18, clamped, at rest | 0.5065 | 0.6935 | 1.4807 | 2.1412 | 4.0873 |
| Issue 326 [2] | Independent 3D shell model, v1.1.18, 68.26 t | 0.5074 | 0.6704 | 1.4413 | 2.0449 | 3.7520 |
| Issue 278, Oct 2025 [3] | Beam elements on the ElastoDyn blade file | 0.540 | 0.732 | | | |
| Frontiers 2025 [4] | Geometrically exact beam | 0.523 | 0.665 | 1.475 | 2.124 | 4.072 |
| HAWC2, 2020, second-hand in [4] | early model | 0.521 | 0.619 | 1.559 | 1.933 | 4.475 |
| HAWC2, 2023, second-hand in [4] | not stated | 0.512 | 0.692 | 1.509 | 2.120 | 4.314 |
| 3D shell, 2022, second-hand in [4] | not stated | 0.555 | 0.642 | 1.598 | 1.925 | 3.911 |
| 3D shell, 2023, second-hand in [4] | not stated | 0.465 | 0.547 | 1.452 | 1.671 | 4.295 |
| 2020 definition report, second-hand in [2][3][4] | v1.0 | 0.555 | 0.642 | | | |

How to read it:

- **There are two blades in the deck.** The ElastoDyn file gives about 0.54 and 0.73 Hz. The BeamDyn file gives about 0.507 and 0.694 Hz. The FAQ says the two were made at different times with different tools and that their mass and stiffness do not match [1]. A project collaborator answered the 0.540 / 0.732 calculation with "Our calculation of natural frequency values matches yours" [3]. A contributor confirmed the BeamDyn pair as the expected values for v1.1.18 [2].
- So 0.54 / 0.73 is right for the ElastoDyn blade, and should be compared with 0.540 / 0.732. Comparing it with 0.555 / 0.642 mixes two designs.
- First edge has moved most, from 0.642 to about 0.69 or 0.73 Hz. The v1.1 release notes record a corrected trailing-edge reinforcement [5], which would act on edge stiffness. That this is the cause is our inference.

## Tower and support structure, first modes (Hz)

| Source | Model | Fore-aft 1 | Side-side 1 | Fore-aft 2 | Side-side 2 |
|---|---|---|---|---|---|
| Issue 247, Jan 2025 [6] | WISDEM, tower on monopile | 0.1814 | 0.1805 | 0.979 | 0.893 |
| arXiv 2607.16962 [7], Table 1 | OpenFAST, fixed at mudline | 0.179 | 0.175 | 1.225 | 1.276 |
| same [7] | OpenSeesPy, fixed at mudline | 0.179 | 0.179 | 1.257 | 1.279 |
| 2020 report, second-hand in [6] | tower on monopile | 0.17 | | | |

A project collaborator called 0.18 Hz more accurate than the report's 0.17 Hz and the difference within the likely margin of error [6]. The second modes differ between sources by about a quarter; the wording in [7] leaves it unclear whether its table is the tower alone or the tower on its pile, so use its second modes with care.

**The floating version is a different tower.** Never compare it with the monopile:

| Source | Model | Fore-aft | Side-side |
|---|---|---|---|
| OC7 [8], p. 8 | **Measured**, hammer test on a 1:70 model, full-scale values | 0.41 | 0.42 |
| Meng 2024 [9], Table 1 | HAWCStab2 / HAWC2, spar floater, standstill | 0.437 / 0.434 | 0.465 / 0.462 |

OC7 reports the median of the participating models within 2 % of the measurement [8].

## Thrust at rated wind

| Source | Model | Thrust |
|---|---|---|
| Deck spreadsheet [10] | WISDEM, ideal steady state, 10.659 m/s | 2.457 MN |
| Project FAQ errata [1] | design thrust coefficient 0.799 | 2.483 MN |
| Frontiers 2025, swept blade paper [11], Table 2 | flexible straight blade, vortex wake, fixed 7.55 rpm, 10.59 m/s | 2.19 MN mean, at 14.62 MW |
| COFLEX 2025 [12], p. 7 | peak thrust limit taken from the 2020 report | 2.75 MN |

The 2.75 to 2.8 MN figure is still quoted. The project calls the report's ~2.8 MN curve an error, with 2.483 MN the correct value [1]. The same page explains that the plotted quantity was the whole load on the shaft, weight and inertia included, and not the pure push of the air. **Anyone comparing thrust must say which of the two they mean.** The 2.19 MN is lower partly because that rotor has no controller and makes less than rated power.

## Tip deflection near rated wind

| Source | Model | Out-of-plane tip displacement |
|---|---|---|
| COFLEX 2025 [12], p. 12-13 | HAWCStab2, steady, reference operating strategy, largest value | 13.6 m |
| same [12], p. 20 | HAWC2, for the case limited to 13.6 m | 14.1 m |

Their quantity is the distance of the tip from the rotor plane, positive downwind (p. 7). It is not elastic bending alone: cone and prebend shift it. Convert before comparing.

## Rotor coefficients, rigid blades

Schulz et al. 2026 [13], Table 1: no tilt, no cone, tip speed ratio 9.

| Code | Thrust coefficient | Power coefficient |
|---|---|---|
| Blade element momentum | 0.800 | 0.483 |
| OpenFAST free vortex wake | 0.830 | 0.535 |
| panMARE panel method | 0.816 | 0.510 |

Three respected methods, one rigid rotor, and a 10 % spread in power coefficient.

The IEA code comparison at 7.5 m/s and 5.33 rpm gives axial induction at 80 % radius of 0.32 for rigid blades and 0.27 for flexible ones, and angle of attack 7.5 and 6.0 degrees [14]. The bending of the blade is not a correction. It changes the aerodynamics.

A stability comparison of the same machine found thrust spread by 7 to 23 % among codes for the full model, while the first four modes of the isolated blade agreed within about 5 % [15].

## Power curve

Steady values from the deck spreadsheet [10]. The project notes that they come from WISDEM with idealised steady operation, and that a time-domain code will not reproduce them exactly [1].

| Wind (m/s) | Power (MW) | Pitch (deg) | Thrust (MN) |
|---|---|---|---|
| 6.966 | 4.18 | | 1.063 |
| 7.970 | 6.267 | | 1.385 |
| 9.027 | 9.106 | | 1.777 |
| 10.21 | 13.17 | | 2.273 |
| 11.17 | 15.0 | 3.75 | 1.958 |
| 12.26 | 15.0 | 6.76 | 1.632 |
| 15.47 | 15.0 | 12.19 | 1.205 |
| 20.03 | 15.0 | 17.77 | 0.930 |
| 25.0 | 15.0 | 22.83 | 0.774 |

Pitch is left blank where it was not noted. The stability comparison uses 13.95 degrees at 17 m/s and 22.69 at 25 m/s [15].

## Not opened

- The 2020 definition report. Its values here are second-hand.
- The 2020 HAWC2 / OpenFAST comparison paper on iopscience.iop.org: HTTP 403. Left alone.
- Papers on mdpi.com: HTTP 403. Search excerpts gave 0.509 Hz flap in Bladed and 0.176 Hz for tower and monopile. They are not used in the tables.

## Sources

1. https://github.com/IEAWindSystems/IEA-15-240-RWT/wiki/Frequently-Asked-Questions-(FAQ)
2. https://github.com/IEAWindSystems/IEA-15-240-RWT/issues/326
3. https://github.com/IEAWindSystems/IEA-15-240-RWT/issues/278
4. https://www.frontiersin.org/journals/energy-research/articles/10.3389/fenrg.2025.1571567/full Table 2
5. IEA-15-240-RWT repository, ReleaseNotes.md, commit 28ae083
6. https://github.com/IEAWindSystems/IEA-15-240-RWT/issues/247
7. https://arxiv.org/abs/2607.16962 p. 22
8. https://www.osti.gov/pages/servlets/purl/3376224
9. https://backend.orbit.dtu.dk/ws/portalfiles/portal/364118504/Meng_2024_J._Phys._Conf._Ser._2767_062012.pdf
10. IEA-15-240-RWT repository, Documentation/IEA-15-240-RWT_tabular.xlsx, commit 28ae083
11. https://www.frontiersin.org/journals/energy-research/articles/10.3389/fenrg.2025.1591837/full
12. https://pure.tudelft.nl/ws/portalfiles/portal/248792274/wes-10-1303-2025.pdf
13. https://www.osti.gov/pages/servlets/purl/3015696
14. https://www.osti.gov/pages/servlets/purl/17273318
15. https://www.osti.gov/servlets/purl/17273317
