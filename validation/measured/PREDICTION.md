# Prediction, written before the core was run on either machine

Both machines are wind-tunnel models. The best full-scale case found (2 MW Tjaereborg, load time series 1988-93,
data.dtu.dk 16701961) could not be opened from here; it is in the wanted list.

What was already known when this was written, so the reader can judge how blind it is:
- Phase VI: the measured file was downloaded but not opened. From general knowledge the author already expected
  a torque near 800 N m and a thrust near 1150 N at 7 m/s. So case A is not a blind test.
- Oldenburg rotor: the data description was read, and it quotes thrust coefficients 0.90 and 0.48 for the two states.
  The load and induction series were not looked at; only names, array sizes, radii and time ranges. So the steady thrust is
  not blind; the transients, flap moment, torque and induction are.

Nothing in the core or in the inputs will be tuned to the measurements. Variations tried afterwards will be reported beside
the baseline, never instead of it.

## A. NREL/NASA Ames Phase VI, 10.06 m, two blades, sequence S (upwind, no cone, tip pitch 3 deg, 72 rpm)
Baseline input: deck geometry; pitch 4.815 deg at the 75 % reference, which is 3 deg at the tip; air density 1.246 kg/m3;
the Ohio State two-dimensional S809 data at Re 0.75 million, with a Viterna extension past stall (aspect ratio 11), on the
whole airfoil part of the blade. The deck also has inboard polars "adjusted for post stall" by radius. They carry a
rotational correction, so they are a variation, not the baseline.

| quantity | expected core against measured | accepted if |
|---|---|---|
| torque, 7 m/s | within 10 %, probably high | inside 10 % of the mean, or inside the measured bar |
| thrust, 7 m/s | within 10 %, probably high | same |
| torque, 15 m/s | **miss expected**: 10 to 40 % low | inside 15 %, or inside the bar |
| thrust, 15 m/s | **miss expected**: 10 to 25 % low | same |

Why a miss at 15 m/s: most of the blade is stalled, and rotation holds the flow on longer than in a two-dimensional tunnel.
The core has no model of that, and none of dynamic stall (the second matters little here: steady, unyawed flow).
Walls: the rotor fills 79.5 of 893 m2, 8.9 % of the tunnel. The one-dimensional closed-tunnel correction
(area ratio/4) CT/sqrt(1-CT) gives about 1.4 % on wind speed at 7 m/s, so about 3 % on thrust and 4 % on torque, and under 0.5 %
at 15 m/s. The core has no walls, so this alone would make it low.
Not verified: whether the measured thrust is integrated from five pressure stations (likely; the test report is on a blocked host).

## B. Oldenburg 1.8 m three-bladed rotor, fast pitch steps, 480 rpm, 6.06 m/s
Pitch goes between -0.9 deg (high load) and 5.0 deg (low load) in 0.07 s, half speed in the first and last 10 ms.
Baseline input: published layout; the polars supplied with the data (computed with XFoil, not measured); no tilt, no cone (read
from the supplied CAD); rigid blades; air density 1.20. Core wake: Oye's two filters, k = 0.6, textbook constants.

Definitions, applied alike to core and measurement after a 20 ms moving average:
before = mean over -0.5 to -0.1 s; after = mean over 1.5 to 2.5 s; step = after - before.
Overshoot = furthest excursion beyond "after" within 0 to 0.5 s, divided by the step size.
Recovery time = area of the excursion from 0.07 to 1.0 s divided by its value at the peak; also given in R/U (0.1485 s).
t63 of induction = time from 0 until 63 % of the change is made.

| quantity | expected | accepted if |
|---|---|---|
| steady thrust, both states | within 10 % | within 10 % |
| steady flap moment, both states | within 10 % | within 10 % |
| steady torque, both states | within 20 %; polars at Re near 100 000 are uncertain | within 20 % |
| thrust overshoot, both directions | 0.30 (0.2 to 0.4) | within 0.10 of measured |
| flap overshoot, both directions | 0.30 (0.2 to 0.4) | within 0.10 of measured |
| recovery time, load falling | 0.20 s, 1.4 R/U | within 35 % |
| recovery time, load rising | 0.27 s, 1.8 R/U | within 35 % |
| axial induction, both states, r/R 0.3 to 0.9 | within 0.05 | within 0.05 |
| induction t63, r/R 0.3 to 0.9 | 0.12 to 0.2 s | within 35 % |

Hand estimate behind the overshoot: at 75 % radius a frozen wake would make the angle of attack move 5.9 deg and a settled one
about 3.7, a 60 % overshoot; the fast filter (about 0.06 s) removes near half of it while the blade is still pitching.

Where a miss is likely: the root and tip stations of induction; the high-load state (thrust coefficient 0.90 is past
the range of simple momentum theory); a measured peak raised by blade vibration, which a rigid model cannot show.
Induction convention: the core's velocity is at the blade; times the Prandtl loss factor it is the ring average. The data
description does not say which it reports, and the paper is on a blocked host. The ring average is taken as the baseline because the
laser measures the flow in the rotor plane, away from the blade; both will be reported.
The flap moment is taken about the blade root at 90 mm radius; the gauge position is not given, so the moment about the shaft
axis will be shown too.

Numerical condition for both: halving the time step and doubling the radial stations must move no result by more than a tenth of
its acceptance band, or the shift is reported.
