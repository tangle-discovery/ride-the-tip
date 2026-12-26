# Generator: field, heat, and a drum that is too soft

Run any file in this folder with `python analysis/generator/<file>.py`; `drum_check.py` and `stiff_drum.py` take several minutes.

## Field and losses
| | value | hand | code 1 (NGSolve) | code 2 (our own) | published |
|---|---|---|---|---|---|
| field in the gap, T | 1.17 | 1.30 | 1.174, finer mesh 1.174 | | |
| torque at rated current, MN m | 19.7 | | 19.69, finer 19.69 | 19.72 | 19.8 needed |
| power factor, current on the torque axis | 0.60 | 0.54 | 0.598 | 0.603 | 0.85 assumed |
| efficiency | 0.960 | | | | 0.957 |

- The hand field is 10 % high because it lets no flux leak between neighbouring poles. The hand power factor is 10 % low because it ignores saturation.
- **Power factor is the weak point.** The slot is 447 mm deep and leaks. Our best is 0.67, with the current pushed 15 degrees ahead.
  The converter then has to carry 23 MVA; at the assumed 0.85 it would carry 17.6.
- The efficiency match is partly built in: the iron and magnet loss factors are the reference's own.
  Losses in kW: iron 342, copper 169, stray 68 and friction 30 (both assumed), magnets 17.
- Magnets survive a short circuit: 0.72 T left against a danger line of -0.09 T, for an assumed 45SH grade. The reference names no grade.

## Heat
The hottest copper reaches 189 C with moderate air cooling (50 W/m2K; hand 183). It needs 125 W/m2K to stay at 130 C.
Still air gives 5 to 10, so fans and ducts are not optional, and the reference shows none. The air figure is assumed.
If the slot held only the copper the published optimiser asks for, the winding would pass 500 C. The large slot in the published drawing is what saves it.

## The drum
Drawn as published, with one disc at one end, this rotor drum is softer than the pull of its own magnets: 2.1 to 2.8 times too soft
to stay round and square, in two codes. The design tool's open source checks that the drum does not swell. It works out the force on an off-centre
rotor and then multiplies its effect by zero. We could not read the design report, which may describe a stiffener.

The number is magnet pull over steel stiffness. Above 1 the gap closes by itself.

| published drum | oval | tipping |
|---|---|---|
| shells (CalculiX) | 2.8 | 2.1 |
| solids (NGSolve), finer mesh the same | 2.8 | 2.2 |
| with the simplest pull formula | 2.1 | 1.7 |
| disc clamped out to 2.5 m radius | 2.7 | 0.6 |
| flat ring 400 x 100 mm on the open edge | 1.2 | 2.2 |
| disc 300 mm thick, not 82 | 0.5 | under 0.22 |
| a second disc at the other end | 0.02 | 0.02 |

The pull grows by 11.9 and 12.0 million N/m3 for each metre of gap closed (two field codes); a wave formula says 12.4, the simplest one 9.0.

**Our own drum** had the same fault: 1.9 tipping, 1.1 oval. It is now a box (two plates 500 mm apart, joined by 16 webs), with a 100 mm brake ring and a flange on the open edge:

| our drum | oval | tipping | steel, t |
|---|---|---|---|
| first drawing, shells / solids | 1.07 / 1.02 | 1.88 / 1.85 | 129 |
| now, shells (finer mesh) | 0.37 (0.37) | 0.26 (0.26) | 143 |
| now, solids | 0.34 | 0.27 | |

Fourteen tonnes buy steel nearly three times stronger than the pull. The box starts at 2.56 m radius because the hub casting is in the way inside that.
Neither code has the magnets' own stiffness in it, or the bolts between drum and shaft.

## Our open slots cost three per cent
The published slot narrows to a 20 mm mouth. Our coils are 27 mm wide and cannot pass, so we draw the slot open and close it with a wedge of glass and iron powder. The machine does not stay quite the same (`wedges.py`, one code, same current):

| slot | field, T | torque, MN m | power factor | cogging, MN m |
|---|---|---|---|---|
| published tooth tips | 1.174 | 19.7 | 0.60 | 0.53 |
| open, plain glass wedge | 1.117 | 19.5 | 0.62 | 0.27 |
| open, magnetic wedge, permeability 3 | 1.152 | 19.1 | 0.59 | 0.18 |
| open, magnetic wedge, permeability 6 | 1.169 | 18.4 | 0.56 | not run |

The magnetic wedge gives the field back but leaks part of it from tooth to tooth, so it makes less torque than plain glass. To hold 19.8 MN m our machine needs some 3 % more current than the published one, and 7 % more heat goes into the copper.
It runs smoother for it. Cogging is from a coarse mesh and four rotor positions: trust the order, not the digits.

## What to distrust
- Stator, bearings and shaft are held rigid in the drum sums. That flatters the drum.
- The tool version we read (November 2026) is newer than the one the design was made with. The same zero stands in release 3.0.0 of December 2020.
- Insulation, end windings and cooling air are ours. The wedges' permeability of 3 is assumed.
- Cogging (2.6 % of torque, peak to peak) is for perfect geometry. Real machines show more.
