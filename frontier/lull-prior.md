# The lull before the gust: what was known before us

Written 24 December 2026, after the first runs of `lull-prediction.md`. Page numbers are pages of the PDF, counted from 1.
"Seen in a search only" means we read an excerpt in a search result, not the document.

## In short

**Mostly known.** That the standard's gust has an arbitrary shape was in print in 1998. That the average big gust has no drop before it was derived and
checked on a mast in 1999. That the wind which loads a pitch-controlled blade hardest *does* begin with a drop, once the wind is above the rated speed,
was worked out from measured winds in 2010. We did not find these three facts put together, and we did not find anyone who had asked:

1. how much of the **tower base** peak comes from the first drop (ours: about 16 %),
2. which **gust length** is worst for a rotor and tower of this size (ours: 14 to 25 s, not 10.5 s),
3. why the length was set to **10.5 s**, and in the second edition to 14 s for the fifty-year gust.

So the page may say: the drop is an old suspect, and we measured its share for one tower. It may not say that we found the drop.

## What each source says

| Question | Answer | Who, when, page | How sure |
|---|---|---|---|
| Is the shape founded on measurements? | "The form, amplitude and time period specified for these discrete events remain rather arbitrary and largely unvalidated." | Quarton, Wind Energy 1 (1998), quoted by Bierbooms, Dragt and Cleijne 1999; Bierbooms' thesis, p. 37 | read, as a quotation |
| On which measurement? | "The gust shape is mainly based on a single gust measurement." Which one is not said, and no reference is given. | Bierbooms, thesis, TU Delft 2009, p. 13 (also p. 5) | read |
| Who revised it? | Stork, Butterfield, Holley, Madsen and Jensen, for the second edition, with extreme wind data asked from many countries. | J. Wind Eng. Ind. Aerodyn. 74-76 (1998), 443-454 | seen in a search only |
| Does the average big gust begin with a drop? | No. "The gust has a rather sharp peak, in contradiction to the gust shape given in standards." Checked at Cabauw at 40 and 80 m. | Bierbooms, Dragt and Cleijne, Wind Energy 2 (1999), 137-150; thesis, p. 47 | read |
| And over the sea, higher up? | No. Up to 1,000 gusts at 116 m, raw and smoothed over 3 and 10 s: "the resemblance to the theoretical mean gust shape is very close". In the figure neither the theoretical curve nor the thick of the records dips before the peak. | Bos, thesis, TU Delft 2017, p. 60 (figure 2.25) and 61 | read, figure looked at |
| And single gusts? | "Looking at each gust individually, they appear to be completely random." | Bos 2017, p. 58 | read |
| **Which wind loads a pitch-controlled machine hardest?** | Below rated speed a peak without a drop. Above it **a drop, then a jump**: "the extreme gust shape changes from a gust with extreme amplitude to a gust with extreme rise time as soon [as] the pitch becomes active." | de Wit, MSc thesis, TU Delft 2010, p. 105 and 106 (figure 10.1) | read, figure looked at |
| Why? | "a negative wind gust (below mean wind speed) causes the loads to increase", because thrust falls with wind speed above rated. | de Wit 2010, p. 64, after Branlard 2009; also p. 107 | read; Branlard not opened |
| Can the controller save it? | Yes if the rise is slow. A jump of 16 m/s in 4.6 s: "The gust duration is now large compared with the integral time constant of the controller, so, as expected, the controller can deal with the gust." The constant was 2.4 s. Blade only, 2 MW, 80 m rotor. | Bierbooms, Wind Energy 8 (2005), 17-34; thesis, p. 60 and 63 | read |
| Does the worst gust depend on the machine? | "In general the mean gust shape will be different for other wind turbines, mean wind speeds and/or type of response considered (e.g. tower base moment instead of blade root moment)." He worked the blade root only. | Bierbooms 2007, J. Phys. Conf. Ser. 75, 012058; thesis, p. 72 | read |
| Is a gust that fills the whole disc still right for big rotors? | "this model has become less and less physical as turbine diameters have grown". Uniform gusts "are losing their connection to reality and may lead to gross overdimensioning". | Bos 2017, p. 51; Bos, Bierbooms and van Bussel 2014, J. Phys. Conf. Ser. 524, 012107, p. 1 | read |

### The figure nearest to our question

De Wit took ten-minute wind records from three masts (Horns Rev at 50 m, about 284 days; Oak Creek; Toboel), blew them through a small model of the
NREL 5 MW machine (126 m rotor, tower top free to move, the same wind over the whole disc) and averaged the 30 seconds either side of each worst blade
root moment. At 6 to 11 m/s the average is a peak. From 12 to 13 m/s upwards it is a slide to about two standard deviations below the mean a few seconds
before the worst moment, then a jump. He adds that this is what Nielsen, Larsen, Mann and others had predicted (Risø report of 2003 or 2004, figure 47; not
opened). His rated speed is 11.4 m/s. Ours is 10.6 and our gust starts at 11, so we stand on the side where the drop counts.

He gives no tower numbers, though his model carries the tower top. He also says that the very largest loads come just *below* the wind speed where the blades begin
to pitch, from gusts with a high peak and no drop (p. 8 and 107).

### 10.5 seconds and 14 seconds

- Third edition (2005): one gust, 10.5 s, height 3.3 standard deviations before the reduction for rotor width. Read in de Wit 2010, p. 55, and in the source code of
  NREL's program IECWind (`T=10.5`, version 5, "to reflect those of Edition 3").
- Second edition (1999): two gusts, 4.8 standard deviations for one year and 6.4 for fifty. Read in Bierbooms and Veldkamp 2024, Wind Energy 27, 1319-1339, p. 6 and 18.
  That they lasted 10.5 s and 14 s, and that the third edition dropped the fifty-year one, is said by Shirzadeh, Hangan and Crawford 2020, Wind Energy Science 5, 1755
  (seen in a search only; the host is closed to us). Version 4 of IECWind, which would show it, is not in the copies we found.
- The rule book of Germanischer Lloyd (2005) kept both heights. De Wit draws both at 10.5 s (p. 56, figure 4.1), so by then the 14 seconds had gone there too, if his drawing is right.
- Height today: 3.3 "is not a 50-year gust but the worst gust that is supposed to coincide with operation events such as starts and stops; in fact, it is even smaller than
  the previously defined 1-year gust" (Bierbooms and Veldkamp 2024, p. 6).
- **Reason for either length: not found.** None of the texts above gives one.

### What the standard does now

Its fourth edition (2019) keeps the gust, but "already allows the use of random turbulence fields instead of the EOG" (Bierbooms and Veldkamp 2024, p. 2). Larsen's
way of finding the height does carry one reduction for rotor width and another for how fast the gust rises (same paper, p. 3). So the link between size and time was
seen when the *height* was worked out. We found no text that carries it over to the *length*.
Bierbooms expected in 2009 that with loads extrapolated from turbulence "the Extreme Operating Gust (EOG) will become obsolete" (thesis, p. 113).
Bos wrote in 2017 that such gust models "are in dire need of replacement" (p. 182).

### Real gusts that are wide

- Høvsøre, Denmark, ten years: wide rises in wind speed, not turbulence, carry the largest swings. Those that cross rated speed "can lead to high thrust on the rotor, resulting in
  extreme tower-base fore-aft loads that exceed the extreme turbulence load case". Hannesdóttir, Kelly and Dimitrov 2019, Wind Energy Science 4, 325 (abstract read, 10 MW machine).
- At three sites such rises last "on average around 200 s", much longer than the standard assumes for its rising gust. Hannesdóttir and Kelly 2019, Wind Energy Science 4, 385 (abstract read).
- Lidar on the nacelle of a 5 MW, 115 m machine: one gust shown, force on the rotor followed; the shape is not discussed. Bos, Giyanani and Bierbooms 2016, Remote Sensing 8, 758.
- **Not found:** an average measured gust over a whole rotor, from several masts or a lidar, that says whether such gusts begin with a drop. Everything above is one point in the air.

## What this does to our own claims

- "The drop is in the formula, not in the average gust" stands, and is not ours: 1999.
- But the drop is **not** a mere accident of the formula either. Above rated speed it is the shape that nature picks out when it loads a blade hardest (de Wit, by model). The sentence
  "real gusts do not begin with a drop" would be wrong. Better: *the average big gust has no drop. The average gust that hurts does.*
- To compare with de Wit: run our machine in turbulence at 12 to 14 m/s, collect the largest tower base moments, and average the rotor-wide wind for 30 s before each. If a drop
  shows there too, about how long before? That would answer for the tower what he answered for the blade, and it needs no formula from the standard.
- A slip in our prediction: trough and peak of the formula are 0.266 of the length apart, not 0.30. At 10.5 s that is 2.8 s, at 14 s 3.7 s.

## How far we looked

Read in full or in the parts named: Bierbooms 2009 (which reprints his papers of 1999, 2005, 2006 and 2007), Bos 2017, Bos and others 2014 and 2016, de Wit 2010, Bierbooms and Veldkamp 2024,
source of IECWind. Some thirty searches for the origin of the shape, the 10.5 s and the 14 s, for gust length against tower period, and for measured rotor-wide gusts.

Could not open: both editions of the standard; Stork and others 1998; NREL's paper on the wind models of the standard; Risø reports 1133 (mean gust shapes), 1111 and 1437; Larsen and Hansen 2008;
Branlard 2009; Shirzadeh 2020; the NASA handbook of 1978 (TP-1359), whose table of contents has a section "Significance of Gust Duration" and is the most likely place for an older reason.
One European project report on gusts lies open on a university server but forbids any use without consent, so it was not used.

## Found after our runs, and it changes what we may say (24 December, 04:15 UTC)
| who | what they say | page | read |
|---|---|---|---|
| D. S. Zalkind, M. M. Nicotra, L. Y. Pao, *Constrained power reference control for wind turbines*, Wind Energy 2022, preprint arXiv 2107.10213 of 2021 | "Peak generator speeds and blade loads often occur during lulls in the wind that are followed by increasing wind speeds; we refer to this type of event [...] as a 'negative gust.'" | PDF p. 11, also p. 3 and figure 2 on p. 4 | read |
| the same | their remedy: a lowest pitch angle that follows a wind estimate averaged over 40 s, so "that there is some memory of the mean wind speed, so that when problematic wind lulls occur, the minimum pitch value is still high enough to avoid large rotor thrusts" | PDF p. 8 | read |
| US patent 8,527,453 (2013), with EP 2 251 543 A1, on foretelling gusts | gust loads "may define design loads for the wind turbine. This is due to the decrease in wind speed, before the high increase in wind speed." | not known | **only in a search result**; the patent hosts are closed to us |

So the reason, and that it also happens in plain turbulence, were in print before us: for blade loads and rotor speed. What we have not found in print is the size of the drop's share at the *tower*, how it changes with
the *size* of the machine, and how long the lull warns.
