# Which limit arrives first beyond 15 MW? What others have already answered

Question: scale a three-bladed upwind turbine of this design beyond 15 MW. Which limit arrives first, and is it the one everybody names?

**Short answer from the literature: nobody I could open has published that ranking for this machine.** The nearest earlier answer is a 2012 Delft thesis that optimised 5, 10 and 20 MW turbines. It names blade-tower clearance first, with gravity edge loading as its partner, and says tower frequency is no problem. The published 22 MW reference design found something else on its tower and never checked blade fatigue at all.

Every row below was opened and read. Page is the PDF page.

| Who, when | Model | Limit they name | Number | Page | Address |
|---|---|---|---|---|---|
| Ashuri & Zaaijer 2010, *Size effect on wind turbine blade's design drivers* | 5 MW glass blade scaled linearly to 10, 15, 20 MW; ANSYS shell, steady wind | Gravity: edge (lead-lag) stress overtakes flap stress | Crossover "roughly at 82 meter blade length", 8.5 MW; authors say it could as well be 7 or 10 MW. Edge stress grew as R^2.30, flap as R^0.69, tip deflection as R^1.08 | 3-5 | <https://repository.tudelft.nl/file/File_f47a08c5-b443-4cd2-9e88-536d8291c79f> |
| Ashuri 2012, thesis, *Beyond Classical Upscaling* | 5, 10, 20 MW each re-optimised with loads, fatigue, clearance, frequency, stability; three blades, upwind, glass | Tip clearance first at 10 MW; clearance **and** root fatigue at 20 MW; tower fatigue | 10 MW blade: 7.9 m deflection against a 7.9 m limit. "no major technical barrier" to 20 MW. 1P, 3P and wave peak "do not appear to pose any design challenge" | 108-109, 176 | <https://repository.tudelft.nl/file/File_c0f3e856-44f9-4426-a904-16d522b1f509> |
| Ashuri et al. 2016, *Energy Conversion and Management* (author manuscript) | Same three machines | Clearance wants stiffness, edge loads want low mass: the conflict is the limit | Blade mass R^2.64 (not 3); root edge moment R^3.41 against flap R^2.62; tower side-side moment R^4.19; cost of energy rises with size | 12-17, 23, 25 | <https://repository.tudelft.nl/file/File_54cdab29-fa17-4369-8494-6528025ccaab> |
| Griffith & Richards 2014, SNL100-03 | 100 m, 13.2 MW blade, third redesign | "Buckling, gravitational loading and edge-wise fatigue life, flutter and blade tip deflection" | After redesign the edge life is 77 to 206 years and the *spar* at mid-span is the short one, 21 years. Tip clearance margin 0.56 m (4.1%). Buckling factor 2.05 against 2.042 | 27, 31 | <https://www.osti.gov/servlets/purl/1159116> |
| Qin et al. 2020, 25 MW downwind two-blade | 13.2 MW rotor scaled to 25 MW, then redesigned | Blade mass, and edgewise moments "more design driving than the flapwise moments" with size | In their own ranking of four drivers, flap mean moment came first, edge fatigue second. Not a full set of load cases | 3, 14-15 | <https://www.osti.gov/servlets/purl/1799055> |
| Zahle et al. 2024, IEA 22 MW definition | Carbon spar, 284 m rotor, optimised, then run in HAWC2 | Tip deflection and flap moment active; strain not active. Tower and pile set by **buckling**, with the frequency floor near | Blade deflection with safety factor 44.7 m against about 41 m static clearance: "insufficient tower clearance if PSFs are considered". Frequency floor 0.15 Hz, chosen to clear waves at 0.10-0.13 Hz and 1P at 0.12 Hz; result 0.16 Hz | 10, 22, 25, 38-39, 48, 54 | <https://www.osti.gov/servlets/purl/2337779> |
| Same project, slides, 2024 | Same | (what was left out) | "Fatigue at material level not evaluated". "Buckling capacity not evaluated" (blade) | 11 | <https://www.osti.gov/servlets/purl/2409185> |
| SUMR team, 50 MW, final report 2024 | 25-50 MW downwind | "escalating blade masses ... high gravity loads and tower-strike issues" | They leave the upwind layout to escape clearance | 13 | <https://www.osti.gov/servlets/purl/2375003> |
| Rietema 2019, Delft/NLR thesis | One 108 m, 15 MW-rated blade (not the IEA one), blade-resolved flow, nonlinear shell | Aeroelastic stability | "unstable for rated operating conditions" once large deflection is included; no validation data existed | 9 | <https://repository.tudelft.nl/file/File_9e77be24-75bc-4301-a099-85c12bf5871d> |
| Mehta, Zaaijer & von Terzi 2024 | Cost model of a whole farm around IEA 15 MW | **None of them.** Money: the optimum is nearly flat | Optimum 16 MW, 236 m. A wide range of sizes lies within 1% of the minimum cost | 12, 19 | <https://repository.tudelft.nl/file/File_831b951b-1f2a-49af-87f1-3d72db0539f1> |

## Where they disagree

1. **Clearance or gravity first.** Ashuri 2010 (scaled, no redesign) says gravity, already past at 8.5 MW. Ashuri 2012 (redesigned) says clearance. Both are right about their own method: a scaled blade cannot trade, an optimiser spends every spare metre of clearance.
2. **Is edge fatigue really the wall?** Sandia's baseline says yes. Three redesigns later the shortest life listed is the carbon spar at mid-span (21 years); the trailing edge has 77 years or more. The same project holds both answers.
3. **Tower frequency.** Ashuri (geared, 82 to 162 m hub, 2012) calls it no challenge. The 22 MW team needed a hard floor at 0.15 Hz and landed at 0.16 Hz.
4. **Whether physics decides at all.** Mehta finds cost flat across the sizes where the others see walls.

## Reasoning to test, not a finding (mine, by hand)

Scale every length by s at fixed tip speed, change nothing else:

- Tip deflection from wind grows as s, and so does the clearance. **Clearance does not arrive by scaling alone.** It arrives through shear, through gravity, or because a designer spent it.
- Gravity strain at the root edge grows as s. Cycles fall as 1/s. With a glass slope of 10, damage per year grows as about s^9: at 22 MW (s = 1.21) roughly 5.6 times. The answer hangs on the slope and on the margin the 15 MW blade starts with, which nobody I opened prints.
- Rotor speed and tower frequency both fall as 1/s, so 1P and 3P never catch the tower. **The sea does not scale.** Our own clamped support frequency is 0.175 Hz (`analysis/support/results_frequencies.json`). As 1/s it meets 0.15 Hz near s = 1.16 (20 MW) and 0.13 Hz near s = 1.34 (27 MW). Water depth is held, so the true curve must be computed.
- Rain does not scale either, but it only bites if tip speed rises. The published step from 15 to 22 MW raised it from 95 to 105 m/s (slides p. 6). That is a choice made to hold torque down, not a law.

So the candidate surprise is that **the wave band reaches the tower at about the same size as gravity reaches the trailing edge**, and that clearance is a budget rather than a wall. This would contradict Ashuri 2012 on tower frequency and qualify him on clearance.

## What would make the answer count

- Run s = 1.0, 1.21, 1.29, 1.41, 1.63, 1.83 (15, 22, 25, 30, 40, 50 MW), same seeds, box scaled two ways: with s, and held at real size.
- For each limit report its *utilisation at s = 1* and its *growth exponent*, then the s where it reaches 1. The order depends on both.
- Repeat with glass slope 8, 10, 12 and carbon 14. If the order changes, say so: that is the result.
- Hold tip speed at 95, then let it rise as published, and give the erosion clock its own line.
- Second code: OpenFAST on scaled decks at two sizes. Remember `sim/turbine.js` has no blade torsion, so **flutter cannot be ruled in or out by it**. Sandia found the flutter margin shrinking with each lighter blade (1.40 for the last).

## How far I looked

Five web searches and about 25 OpenAlex and OSTI catalogue queries, 24 December 2026, in English. Opened: the ten sources above, plus Velarde 2016 (10 MW monopile thesis; frequency is "a major design driver"; https://repository.tudelft.nl/file/File_2d0eeb68-7303-4d0f-9e0f-2866af822ca9) and Pao et al. 2024 (review; no ranking; https://www.osti.gov/servlets/purl/2361050).

**Not opened, so not counted:** UpWind 20 MW pre-design (ECN-E--11-017), Sieros et al. 2012, INNWIND deliverables, Kazacoks & Jamieson on hub loads, Canet et al. 2021, Veers et al. 2023, the 25 MW IFE design (2025), the 2026 Hannover thesis on 20 MW dynamic loads, Papi 2022, and the IEA 15 MW definition report itself. Their hosts are blocked here or answer with a challenge page. Any of them could hold an earlier ranking; the Hannover thesis and Sieros are the likeliest. Until they are read, say "we found no published ranking", never "nobody has done this".
