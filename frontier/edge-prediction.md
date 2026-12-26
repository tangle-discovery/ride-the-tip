# Four disputes put to this machine: what each side predicts

Written before any of the four was run. The commit that adds this file precedes the scripts and their results.
Rules set in advance. Runs come in pairs with the same random numbers. A difference counts only if the mean of the paired
differences exceeds the 95 % band of Student's t for that number of seeds; otherwise the answer is "cannot tell".
Known bias: this core spreads the blade root flap moment about 9 % more than OpenFAST in the same wind.

## edge-wind-aloft
Correction first. The committed row speaks of two separate studies. The second one (reference 182 of the thesis) is an earlier
paper by the same author with colleagues, so this is one group's two results, not two camps.
Three winds with the same point spectrum (IEC Kaimal) and the same variance at the hub: the standard's likeness between points,
and the author's own fits to neutral and to stable air (thesis Table 4.3; lateral fit used for vertical too, because no vertical fit exists).
*"The recipe is unsafe"* predicts, at equal hub variance, more tower-base fore-aft fatigue load in the fitted winds, because the rotor
feels gusts whole; and more so in stable than in neutral air. *"The recipe is on the safe side"* predicts that once the wind is given the
turbulence really measured (8 % in neutral air in the thesis, against about 16 to 20 % in the standard's class B at 8 to 18 m/s) every fatigue load falls below the standard's.
My own guess: at equal variance the tower rises 5 to 20 % in stable air and hardly at all in neutral air, the yaw and tilt moments on the
hub fall, the blade root moves less than 5 %; at measured turbulence everything falls by far more than that. If so, both results hold and
the quarrel is about turbulence intensity, not about likeness.

## edge-pitch-thin-oil
Correction first. The row asks for the share of motion between 15 and 30 degrees. That band belongs to a bearing 80 mm across. What
carries over is ball travel against contact width and ball spacing, and on a pitch bearing 5.4 m across the same band is roughly 1.5 to 3 degrees.
The bearing is our own drawing (100 mm balls, 130 a row), not the reference's, which names none.
*"Thick oil"* predicts that the oil film between ball and race is what protects, so a thick oil must lift the film to the height of the
roughness at the speeds this controller really pitches at. If the film stays far below the roughness with either oil, that argument has nothing to act on.
*"Thin oil"* predicts that the starvation number (Wandel et al., equation 1) stays below 0.65 for most pitch reversals with the thin
oil and above it with the thick one. My own guess: the film loses, with either oil. But the number grows with the size of the contact, so
I expect the thin oil to pass 0.65 as well in many reversals, and the honest result to be that the rule does not carry over to this size.

## edge-main-bearing-paper-life
*"Right sum, wrong loads"* (fatigue) predicts that harm per hour goes as speed times load to the 10/3, so the worst hours are the windy ones
at full speed, and windy sites lose bearings first. *"Wrong sum"* (wear) predicts that harm belongs to hours when the film is thinner than
the roughness, or when rollers carry too little load to be turned, so the worst hours are light wind at the lowest speed, and idling.
The row says fatigue peaks near rated wind. My guess now: it climbs all the way to cut-out, because the moments that load a short pair of
bearings grow with turbulence. If the two rankings of the hours run opposite, failures by site can separate the sides without opening a bearing.
If the film is thin at every speed this machine runs at, wear cannot be told from fatigue by wind speed, and the test fails.
Roller set is ours, so only rankings and ratios are used, never years.

## edge-rain-that-rests
Worked by hand while writing this, so not a prediction: if a pause only lets dents heal, one pause can give back at most the harm done
before it. The rig paused after 0.2 or 0.5 of the normal life, so one pause can lengthen life to 1.2 or 1.5 at most. The paper reports about
4.8 and 3.8, and no difference between one pause and five. Healing alone therefore cannot be the reason, and the row's own proposal, one
recovery time fitted to both gains, has no solution. The row's physics must be rewritten.
What remains open and is run: *"dents heal"* predicts a gain that depends on how rain is spaced, *"the first rest changes the skin for good"*
(the paper's second explanation, like overloading a metal) predicts one fixed factor whatever the weather. For the tip of this machine, with
rain counted at a coastal Dutch site, I expect tens of seconds or more between hits on one spot, against about a second of relaxation. If so,
a blade at sea is always rested, both ideas give a constant factor over the rig, and only the size of the factor matters: about four.

## Rerun of the stopped rotor on the new core
Correction first. `tip.edge` in the core is measured in the plane of the rotor. With the blade feathered that is the flapwise direction, so the
"edge" swings in the committed row were mislabelled. The rerun reads the amplitude of each bending mode directly.
Prediction: still alive at 28 degrees and dead at 0, 15 and 90, because a feathered idling rotor does not use the new controller.
Which mode carries the motion, flap or edge, I do not know.
