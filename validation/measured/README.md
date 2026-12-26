# The core against machines that were measured

One full-size machine in the open air and two wind-tunnel models, run through the unedited core `sim/turbine.js`. Expected results and acceptance
bands were committed first: `PREDICTION.md` (1c2c711) for the models, `PREDICTION-mod0.md` (6e57cad) for the full-size machine. Both also say what was
already known. Nothing in the core was tuned.

**In short.** On the full-size machine the core gets the weight load within 1 % and power about 11 kW low against a rating of 100. It gives less than half
the real flatwise swing, because it has no wake behind a tower; that was foretold, and matters only for a rotor that runs behind its tower. Steady edgewise load is
a plain miss, not foretold and not settled. On the models, with the flow attached, steady loads are within 6 %. The dynamic wake, never fitted to anything, has about the
right timing and somewhat too much overshoot. Once most of the blade is stalled the core fails badly: torque nearly zero where 1164 N m was measured.
The full-size test also found a fault in the core, since repaired (below).

## MOD-0: full size, open air
NASA/DOE, Plum Brook, Ohio, 1978-79. 38.4 m, two untwisted steel-spar blades, rotor behind a truss tower, 31 rpm, rated 100 kW. Bending moments are at a gauge
1.14 m from the axis. The core's numbers were committed (16d55df) before the measured plots were opened. Scored from 3.5 to 7.2 m/s, where measured power passes 90 kW.

| | band | expected | core / measured, or gap | verdict |
|---|---|---|---|---|
| edgewise cyclic (blade weight) | 0.90 to 1.10 | hit, core a little low | **1.01**; by hand 98.1 kN m, core 98.1, measured 97 to 99 | hit |
| power | inside the bar at two thirds, mean gap within 15 kW | hit, core 5 to 15 kW low | 3 of 3 in the bar, **-11 kW** | hit |
| flatwise steady | in bar or 25 %, two thirds of points | hit, unsure | 6 of 8 in the bar, mean gap +5 kN m | hit, but see below |
| flatwise cyclic | 25 % | **miss at 0.45** | **0.45** (0.42 to 0.47) | miss, as foretold |
| the same, NASA's wake added in a separate run | 25 % | 0.7 to 1.1 | 0.95, 9 of 9 in the bar | hit |
| edgewise steady, from measured power | 20 % | hit | **0.27 to 0.44** | **miss, not foretold** |
| half-width of the power bar | | 10 to 25 kW | 14 to 18 kW | as expected |

Fig. 7 of the main report has no bars. Those used here are from NASA CP-2185, Fig. 9, for the same blades; a fourth point, at cut-in, has a bar that runs off the plot and is not counted.

### The miss on steady edgewise load
Averaged over a turn, weight cancels, so this load should be the shaft torque shared by two blades: 4 to 15 kN m here. NASA measured 25 to 35. If that were all driving
torque, the rotor would make more than twice the power that was measured. What their own numbers say (`mod0_results.json`, `edgewise_gap`):

- **The gap does not grow with power.** From 2 to 7 m/s, no power to 89 kW, it stays at 22.6 kN m (18.6 to 24.0). If anything it shrinks: -0.20 +- 0.07 per kN m of torque.
- **It is not flatwise load leaking into the gauge.** The flatwise moment moves by 55 kN m over the same points and the gap hardly follows (-0.04 +- 0.02).
- **It is not a lopsided cycle.** With the tower wake and a bending blade, half of (max + min) moves by 4 kN m in the core, not 22, and the gap is there at 2 m/s, with hardly any wake.
- **It differs between the two test series.** At the same wind and the same 100 kW, the gauge reads 32 with the stiff tower and 40 with the firm one, though the
  report found that the tower made no difference.
- **The second gauge does not show it.** A blade whose mass trails the gauge line would load the edge steadily as it spins. That needs a mean offset of 0.18 m, and would then
  give 20 kN m at the next gauge, 4 m out. The chart recording there (Fig. 5, about 30 rpm) is centred on zero within about 3 kN m.

This points to the zero of that one gauge. It is not proof: the report does not say how the gauges were zeroed, the power during the chart recording is not given, and the
chart may have been centred by hand. NASA's own load code (the line in Fig. 10) also falls 23 to 26 kN m short from 4 to 7 m/s. It stays a miss.

### Why the core never reaches rated power
The core peaks at 85 kW near 8.5 m/s. The machine made 94 kW at 7.3 m/s and held 100 from 8.2. The scored range stops short of this, so the table does not show it.
**The main cause is the drag curve we took from NASA's figure**, not the wind reading and not the momentum equations (`mod0_peak.mjs`):

- An error in the wind reading slides the curve sideways. It cannot raise its top. Air at 0 C adds 5 kW.
- A separate textbook solver, sharing no code, with the same input gives 90 kW. The core is 1 to 6 kW below it from 5 to 10 m/s; wind shear and the bare tube, which only the core has, explain part.
- NASA's own momentum code, run for this rotor with "half rough" sections, peaks at 118 kW (CP-2185, Fig. 9). With the drag as printed, the textbook solver follows
  that curve within about 1 kW up to 7 m/s, then falls away: 96 against 118 kW at 9.7 m/s.
- The printed drag climbs from 10 deg, before lift peaks at 13. Held low until the drop in lift at 15.5, the core gives 95 kW at 8 m/s and peaks at 113. So NASA's code can hardly have used the curve as printed.

We keep the printed curve, since swapping it now would be tuning. Even with the drag held low the core passes 100 kW near 8.3 m/s and is still well short of 94 kW at 7.3. A blade set 1 deg toward feather would also pass 100 kW, but only at 9 m/s. Below 7 m/s the drag rise hardly acts, and the 11 kW
shortfall there is something else: NASA's momentum code is nearly as low as ours. Wind reading and a section smoother than "half rough" are both open.

### Two cautions
**Flatwise steady is less clean than the table.** With the wake added, as it should be, only 3 of 8 points are in the bar and the core is 12 kN m low. The hit without the wake is
probably two errors cancelling.

**One wind error would fit three of these at once.** *Found after seeing the data, so it is a suggestion, not a result.* With the wake and 10 % more wind than the nacelle anemometer
read, the mean power gap is -1 kW, flatwise steady is in the bar at 6 of 8 points, and flatwise cyclic at 9 of 9 (`mod0_after.json`). The rotor slows the air the anemometer stands in,
so a low reading is plausible. But NASA's 1977 comparison with a mast 198 m away found the nacelle reading higher, not lower. The averaging time is not stated. We
took the reading as the free wind, as NASA did. A 10 % error moves power by 11 to 15 kW at 5 to 7 m/s, as much as the whole gap.

### What each assumed input moves, alone (`mod0_vary.json`, at 7 m/s)
| change | power, kW | flatwise steady | flatwise cyclic | edgewise cyclic |
|---|---|---|---|---|
| as run | 67 | 39 | 17.3 | 98.1 |
| wind 10 % less / more | 52 / 79 | 27 / 50 | 16.9 / 17.0 | same |
| shear 0 / 0.3 (assumed 0.15) | 69 / 67 | 42 / 38 | 7.7 / 26.3 | same |
| pitch +1 / -1 deg | 67 / 65 | 29 / 49 | 17.6 / 16.5 | same |
| drag +0.003 / -0.003 | 64 / 71 | same | same | same |
| drag held low until stall | 72 | same | same | same |
| air 3 % denser | 70 | 43 | 17.6 | same |
| shaft tilted 8.5 deg | 66 | 53 | 16.9 | 97.2 |
| one cone of 3.8 deg, no bend | 67 | 46 | 16.2 | same |
| tower blockage 0.35 / 0.64 | 65 / 63 | 18 / -2 | 39.1 / 58.4 | same |
| blades and tower may bend, spar size from the drawing | 67 | 33 | 16.6 | 105 |
| the same with blockage 0.35 | 65 | 17 | 39.5 | 105 |

Of these, only the wake lifts the flatwise swing from 17 to the measured 40. The edgewise swing depends on almost nothing but the published weight and centre of gravity, and it could have
failed: NASA's design values (1565 kg at 8.3 m) give 110 kN m by hand. Letting the blade bend raises it 7 %, still inside the band; the report gives no
stiffness, so the scored runs are rigid. At the second gauge the hand sum is 60 kN m and the chart shows 64 to 66. (Table III of the report prints 90 to 105 thousand lb-ft
there as 66 to 77 kN m. That conversion is upside down; it should be 122 to 142, peak to peak.)

### The fault this test found in the core
With the rotor speed held and the blades free to bend, the core solved for a rotor that could speed up and then threw that acceleration away. This fed energy into the blades. On MOD-0 at
7 m/s the flatwise moment ran away; the reference machine changed by 0.2 % or less in the one case tried. The core was repaired (adcf33c). No scored run is affected: all use rigid blades,
and the scored numbers agree to every printed digit before and after the repair.

The fault also shifted loads quietly where nothing ran away. On a plain invented blade spinning in still air, the tip should move 0.265 m by a beam sum that shares nothing with the core: the old core
gave 0.229, the repaired one 0.265. Our first sign check had passed the wrong value, because it only asked for the right direction; it now asks for the number.

| largest flatwise moment, kN m, by seconds | 0-2 | 2-4 | 4-6 | 6-8 | 8-10 |
|---|---|---|---|---|---|
| before | 705 | 5709 | 24668 | 31725 | 31921 |
| repaired core | 112 | 58 | 54 | 50 | 52 |

### Checks
By hand and in the core: weight 98.1 and 98.1 kN m, spin -82.5 and -82.2, flatwise swing from weight 7.73 and 7.72. Half the time step changes nothing; twice the stations moves power by
0.7 kW and flatwise steady by 0.8 kN m. With the rotor behind the tower the signs were tried first on three plain cases (`downwind_signs.mjs`): all as expected, after one correction to our
own hand sum. Our hand guess for flatwise steady at 8 m/s, +130 kN m, was poor: it assumed an axial induction of 0.3, and the core gives 55.

Not tested: gusts, start-up, yaw, and running above rated, where the machine feathers to hold 100 kW and the core, never reaching 100, has no pitch to compare.

## A. NREL/NASA Ames Phase VI: 10 m, two blades, steady wind
| | measured (bar) | core | gap | verdict |
|---|---|---|---|---|
| torque, 7 m/s | 801 N m (655 to 946) | 776 | -3 % | hit |
| thrust, 7 m/s | 1149 N (1132 to 1166) | 1220 | +6 % | hit on the 10 % band, but outside the measured bar |
| torque, 15 m/s | 1164 N m (999 to 1329) | 6 | -99 % | **miss** |
| thrust, 15 m/s | 2279 N (2157 to 2401) | 1474 | -35 % | **miss** |

The miss at 15 m/s was predicted, but as 10 to 40 % on torque. The real failure is far larger.

**Why it fails.** At 15 m/s, 91 % of the blade, weighed by lever arm, is past stall in the core (83 % by plain length). The section data come from a still, two-dimensional tunnel test. On a
rotating blade the flow holds on longer and lifts more, and the core has no model of that. Two checks point to the section data, not the equations:
- Given the same input as OpenFAST (its deck, with section data adjusted for rotation), the core agrees within 2 to 5 % from 7 to 15 m/s and
  within 7 % at 20 m/s, always lower (`controls.json`). That is agreement between codes, not a measurement.
- Changing only the section data removes most of the miss, as the next table shows.

**Would a rotational stall-delay correction repair it?** Mostly, at 15 m/s. Neither set below was fitted by us, and neither replaces the baseline.

| gap to measurement | torque 7 | thrust 7 | torque 15 | thrust 15 |
|---|---|---|---|---|
| baseline: tunnel data as measured | -3 % | +6 % | -99 % | -35 % |
| the deck's inboard data "adjusted for post stall" | +3 % | +12 % | -10 % | -2 % |
| lift correction of Snel and others (1993) | -1 % | +8 % | -16 % | -10 % |

The deck's set would pass at 15 m/s but fail thrust at 7. We do not know which measurements it was adjusted to; if they came from this rotor
family, its agreement proves little. The Snel form and its constant 3 are from memory: no source that states them could be opened.

**Dynamic stall** (the lag when the angle changes fast) is also missing from the core, but barely enters here: steady wind, no yaw. This case
shows the missing stall *delay*. It says nothing on dynamic stall, which neither case tests.

**Tunnel walls.** The rotor fills 8.9 % of the tunnel. A simple correction, 1.4 % more wind at 7 m/s, moves torque to 797 N m and thrust to
1235 N. It does not help at 15 m/s.

**Thrust.** The source does not say how it was measured. If it was integrated from pressure taps at a few stations, as we believe, it is not quite the same
quantity as the core's full-span thrust.

### How much stall can the core carry?
`state.stalled` is the share of the blade past its section's first lift peak, each metre weighed by its lever arm to the root, worst blade, one-second
mean. Measured values here exist **only at 7 and 15 m/s**, so the edge is not measured, only bracketed. Between them, the two corrected section sets
serve as a computed stand-in.

| wind | stalled share | gap to measured, torque / thrust | gap to deck set (computed) | gap to Snel set (computed) |
|---|---|---|---|---|
| 7 | 0 | -3 / +6 % | -6 / -5 % | -2 / -2 % |
| 8 | 0 | none | -12 / -9 % | -5 / -5 % |
| 8.5 | 0 | none | -14 / -10 % | -7 / -6 % |
| 8.75 | 0.14 | none | -15 / -10 % | -8 / -7 % |
| 9 | 0.18 | none | -16 / -11 % | -10 / -8 % |
| 10 | 0.37 | none | -21 / -13 % | -24 / -14 % |
| 11 | 0.49 | none | -26 / -16 % | -32 / -18 % |
| 13 | 0.84 | none | -55 / -26 % | -55 / -24 % |
| 15 | 0.91 | -99 / -35 % | -99 / -34 % | -99 / -28 % |

**Limit in the core: 0.15, tagged assumed.** Measurement supports the core at a share of 0 and refutes it at 0.91. On this rotor the share jumps from 0 to
0.14 within a quarter of a metre per second and reaches 0.18 a quarter later, where the milder correction is 10 % off on torque; the limit falls between
those two. By the deck set, torque is more than 10 % off even before any section counts as stalled. The Phase VI runs between 7 and
15 m/s would settle it. The figure is for one small rotor in steady wind; applying it to the 15 MW machine is a judgement.

*Changed since the first version:* the share was counted by plain length (0.26 at 8.75 m/s, 0.83 at 15) with a limit of 0.2. Weighing by lever arm was
the core's own change, made because the thick inner part of the 15 MW blade is nearly always stalled and carries little. No load changed.

## B. Oldenburg 1.8 m rotor: three blades, pitch stepped in 0.07 s
Definitions of overshoot, recovery time and t63 are in `PREDICTION.md`. "Falling" is pitch -0.9 to 5.0 deg; "rising" is the step back.

| | measured | core | gap | verdict |
|---|---|---|---|---|
| thrust, high / low load | 50.1 / 26.5 N | 48.5 / 24.9 | -3 / -6 % | hit, hit |
| root flap moment, high / low | 8.96 / 4.33 N m | 8.50 / 4.12 | -5 / -5 % | hit, hit |
| torque, high / low | 2.84 / 1.82 N m | 2.81 / 1.84 | -1 / +1 % | hit, hit |
| thrust overshoot, falling / rising | 0.63 / 0.43 | 0.62 / 0.41 | 0.00 / -0.03 | hit, hit |
| flap overshoot, falling / rising | 0.54 / 0.28 | 0.59 / 0.40 | +0.05 / +0.12 | hit, **miss** |
| thrust recovery, falling / rising | 0.092 / 0.179 s | 0.117 / 0.212 | +28 / +19 % | hit, hit |
| flap recovery, falling / rising | 0.101 / 0.225 s | 0.117 / 0.221 | +16 / -2 % | hit, hit |
| axial induction, 7 radii, 2 states | 0.14 to 0.38 | | within 0.045 | 14 of 14 |
| induction t63, 7 radii, 2 steps | 0.11 to 0.22 s | | within 33 % | 14 of 14 |

No uncertainty is published with the strain-gauge loads.

**Read these hits with care.**
- **The induction band was generous.** The measured 95 % interval is about 0.007; only 2 of 14 core values fall inside it. The typical (rms) gap is 0.025.
- **The overshoot is probably too large in the core.** The thrust hits are weaker evidence than they look: the thrust signal carries a lasting 5 to 6 Hz
  oscillation, which can raise the measured peak. The experimenters' second route, loads rebuilt from measured velocities, gives lower overshoot than the core everywhere: thrust 0.48 / 0.27, flap 0.42 / 0.24,
  and less again with their unsteady-section model. That points to section lag, which the core leaves out, but we have not shown it.
- **Torque overshoot is too high**: 1.24 / 0.96 measured, 1.71 / 1.59 in the core. No band had been set, so it is not scored.
- **Our own forecast was off.** We expected an overshoot near 0.30 both ways and 0.20 s recovery with the load falling. Core and measurement both gave roughly double the
  overshoot and half the time in that direction.
- **Induction convention.** Compared as the ring average (blade value times the loss factor). As the value at the blade, 13 of 14 pass, and r/R 0.9
  at high load does not. The data description does not say which applies. At r/R 0.25 and 0.95, not scored, gaps reach 0.07.

**Could the test have failed?** Yes (`controls.json`). With an instant wake the overshoot vanishes (0.01). Of the eight scored
overshoots and recovery times, the core as built misses one, with wake times halved four, with them doubled seven. The built values were not chosen
from this comparison and stay as they were.

## Numerical checks
Halving the time step moves nothing that matters (15 m/s torque 6.28 to 6.30 N m; overshoots under 0.002). Doubling the blade stations moves Oldenburg overshoots
by up to 0.03 and low-load thrust and flap by up to 4 %. That exceeds the tenth-of-a-band limit we set, so it is reported here; no verdict changes.
The core before and after its controller was replaced (eee8f1d, 3383e4b) gives identical results to every printed digit.

## What this does not test
Natural frequencies, turbulence, yaw, the controller, waves, and anything close to 15 MW: the full-size machine is 38 m across, the reference machine 240 m. All scored runs hold speed and pitch and use rigid blades.

## Run it
`node validation/measured/run.mjs` writes `results.json` and `series.json` (about 50 s of processor time). `controls.mjs` writes `controls.json`, `stall.mjs` writes `stall.json`.

MOD-0: `mod0_hand.mjs` (hand sums), `mod0.mjs base`, `check`, `vary`, `after` and `fault` (the core), `mod0_compare.mjs` (scores, writes `mod0_results.json`), `mod0_peak.mjs` (why it stops at 85 kW). The slowest, `vary`, takes some minutes.
