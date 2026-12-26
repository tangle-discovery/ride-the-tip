# Does the lull before the gust do the damage?

Written 24 December 2026, before any of these runs. The question came out of the page: every gust a visitor meets there begins with a drop.

**The question.** The design standard's gust (IEC 61400-1, extreme operating gust) has one shape for every machine: the wind first drops, then rises
to a peak, drops again and returns, all in 10.5 seconds. Its height shrinks for a wide rotor, because a gust cannot fill a wide disc evenly.
Its length does not grow, though the same reasoning says a gust that fills 240 m takes longer to pass than one that fills 40 m. So:

1. How much of the harm to this machine comes from the drop at the start?
2. What gust length harms this machine most, and is 10.5 s near it by accident?
3. The wind model behind our turbulence has its own opinion of what a rotor-wide gust looks like: the average gust has the shape of the wind's own
   correlation in time (Bierbooms). For a 240 m disc that is slower and has no sharp drop. Take the one that comes once in 50 years at 11 m/s. Is it
   kinder or harsher than the standard's?

**Set-up, fixed now.** The published machine, published controller (our port), 11 m/s, shear 0.14, no turbulence, still sea, gust height 4.06 m/s (trough
to peak) as the standard gives for 242 m, class I B. Read: highest tip bend, blade root bending, tower base bending. Runs: whole shape; first drop filled in; second
drop filled in; both filled in; lengths 4 to 40 s at the same height; the wind model's own gust with the same peak, and with its 50-year peak.
Deciding runs again in OpenFAST with ROSCO: whole, first drop filled in, 25 s, and the wind model's 50-year gust.

**By hand.** Trough and peak are 0.30 of the length apart: 3.1 s at 10.5 s. The tower's own period is about 5.9 s, and half of that is 2.95 s. The drop lets
the tower swing towards the wind just in time for the peak to catch it going back. The rotor-wide wind at 11 m/s in class B has a standard deviation
of about 0.42 x 1.94 = 0.8 m/s. With one independent gust each 30 s and about 8 % of 50 years near 11 m/s, the highest is about 5.5 standard deviations,
4.4 m/s above the mean, against 3.0 for the standard's.

**What I expect.**

| | Tip bend, highest | Tower base, highest |
|---|---|---|
| First drop filled in | 4 to 10 % lower | 10 to 20 % lower |
| Second drop filled in | under 1 % | under 1 % |
| Harshest length | 6 to 10 s | 9 to 12 s, so 10.5 s is close to the worst for this tower |
| 25 s, same height | 10 to 20 % lower | about 25 % lower |
| The wind model's 50-year gust, higher but slower | within 10 % of the standard's | 10 to 20 % lower |

**What would change my mind about the page.** If filling the first drop changes little, "First it drops. Then it comes." is only weather and must not be
told as a cause.

---

# Second question: has the machine grown into the gust?

Written 24 December 2026, 03:20 UTC, after the runs above and before any run of the one below. By then we knew: at 242 m, filling the first drop takes 16 to 17 % off the
tower's peak in our code and 15 % in OpenFAST.

**The question.** The length of the standard's gust, 10.5 s, is the same for every machine. A tower's sway gets slower as machines grow. Is the drop at the start
harmful for every machine, or only for big ones?

**By hand** (`lull_by_hand.py`: a mass on a spring, 8 % damping, pushed by the gust's shape). The drop pulls the tower towards the wind; the peak comes 3.1 s later. A tower that sways in
2 to 3 s has swung back and forth by then: the drop does nothing for the peak, or even lowers it. From about 3.5 s of sway on it adds. It adds most, a fifth of the gust's part, near 5 to 6 s. Above
10 s it adds nothing again.

**What I expect from the whole machine**, scaled in size with nothing redesigned (sway period grows in step with size), 11 m/s, the gust as high as the standard gives for each width:

| size, rotor | tower sways in | the drop's share of the highest tower load |
|---|---|---|
| 0.3, 73 m | 1.7 s | none, within 3 % either way |
| 0.5, 121 m | 2.9 s | none, or it helps by a few per cent |
| 0.7, 169 m | 4.1 s | begins: 5 to 12 % |
| 0.85, 206 m | 4.9 s | 12 to 18 % |
| 1, 242 m | 5.8 s | known: 17 % |
| 1.2, 290 m | 7 s | 12 to 18 % |
| 1.5, 363 m | 8.7 s | 5 to 12 % |

**What would prove me wrong.** If the small machines lose as much as the big one when the drop is filled in, then the controller, not the tower's sway, makes the drop harmful, and the
idea that machines have grown into the gust is dead.

(Correction, 03:25 UTC, before any of these results: trough and peak of the formula are 0.266 of its length apart, not 0.30. At 10.5 s that is 2.8 s, not 3.1. Found by the
person who read the sources. It brings the beat still nearer to half this tower's sway of 5.8 s. The table above stands as written.)

---

# Third question: which wind comes before the worst load, if nobody writes the gust?

Written 24 December 2026, 03:28 UTC, before the runs. Asked because a 2010 thesis (de Wit, TU Delft; see `lull-prior.md`) averaged measured winds before each worst **blade root** load of a
126 m machine and found a plain peak below rated wind, and a drop followed by a jump above it. He gave no tower figures.

**The question.** Our machine in the wind model's own turbulence, no gust put in. Take the worst tower-foot moments. What did the wind over the whole rotor do in the 30 seconds before?

**By hand** (`worst_by_hand.py`: thrust answers a change of wind at once, then the controller takes it back and more within some 4 s; the tower is a spring; the average wind before a
peak of such a system is the correlation of wind and load). In units of the rotor-wide wind's own standard deviation, for a three-sigma load:

| mean wind | highest wind near the worst moment | lowest wind before it |
|---|---|---|
| 9 m/s | +3.0, at the moment itself | no drop |
| 12 m/s | stays below the mean | -2.9, 8 s before |
| 14 m/s | stays below the mean | -2.8, 8 s before |
| 18 m/s | about the mean | -2.2, 9 s before |

**What I expect from the whole machine.**
1. At 8 m/s: a peak, 2 to 3 standard deviations high, no drop before it.
2. At 14 and 18 m/s: **the worst push on the tower comes out of a lull, not in a gust.** The wind sinks to 1.5 to 3 standard deviations below its mean, 5 to 12 s before, and is on its way back up when
   the tower is bent most. It is not more than half a standard deviation above the mean at the worst moment.
3. At 12 m/s, close to rated: between the two, because above-rated and below-rated spells both occur; I expect a shallow drop, 0.5 to 2 standard deviations.
4. Blade root: the same change from peak to drop, but with a clear jump above the mean at the end, as de Wit found, because a blade answers faster than a tower.
5. Tip nearest the tower: like the blade root.

**What would prove me wrong.** A wind above the mean at the worst tower moment at 14 and 18 m/s.

---

# Fourth question: why does a very stiff tower still lose 6 to 11 %?

Written 24 December 2026, 03:40 UTC, after `validation/lull_size.json`, before the runs. The hand sum said the drop does nothing for a tower that sways in 1.6 to 2.8 s. The big rotor on such a tower
still loses 6 to 11 % of its highest load when the drop is filled in. That part of the second prediction is a miss.

**Guess.** The controller. In the drop it turns the blades flat to the wind to hold the power, and the gust then meets flat blades. **Test:** hold the pitch where it stood before the gust, and give both gusts
again, on the stiff tower and on the real one. If the guess is right, the stiff tower loses nothing (within 3 %) with the pitch held, and the real one keeps most of its 17 %, at least 10 %.

---

# Fifth question: the lull does the harm. Is it also warning enough?

Written 24 December 2026, 04:05 UTC, before the runs. In round three of the page a gust of 12 m/s, about three times the standard's, breaks the tower under the controller in four winds of four. Hands that began two
seconds before the drop, at the drop, or one second after it, and turned the blades to 8 degrees, saved it every time (`page/tries.json`). A hand can only begin one second after the drop because the drop is what it saw.
**How late may it begin?** The wind is lowest 2.5 s after the drop begins and highest at 5.3 s; the blades turn at 2 degrees a second at most, so each second lost costs two degrees.

**What I expect**, blades to 8 degrees, the same four winds: begun 2 s after the drop: 4 of 4 saved. 3 s, when the wind has already turned: 2 of 4. 4 s: none. So the lull itself is just about warning enough, with no
laser looking ahead, and the last moment is near the bottom of the lull.

---

# Sixth question: what if the blades were slow to lie flat?

Written 24 December 2026, 04:20 UTC, before the runs and before searching who has tried it. If the harm of the lull comes from the controller laying the blades flat, then a controller that opens them as fast as ever but
lets them fall back only slowly should take most of the harm away. It pays in power, because after each gust it goes on spilling for a while.

**The change.** One rule beside the published controller, nothing else touched: the blades may turn towards flat by no more than 0.2 degrees a second (they do about 1 in the lull of the standard's gust, and 2 at most).
Turning away stays as fast as it was.

**What I expect**
| | tower's highest load | power |
|---|---|---|
| the standard's gust at 11 m/s | 8 to 14 % lower | |
| the page's 12 m/s gust, four winds | tower stands in 1 or 2 of 4, instead of none | |
| plain turbulence, 8 m/s | no change | under 0.5 % less |
| 10 m/s | 0 to 5 % lower | 1 to 2 % less |
| 12 m/s | 5 to 10 % lower | 2 to 4 % less |
| 14 m/s | 5 to 12 % lower | 1 to 3 % less |
| 18 m/s | 5 to 10 % lower | under 1 % less |

Highest load in turbulence: the mean over the wind samples of each sample's highest. Same wind samples with and without the rule. Over a year I expect it to cost 1 to 1.5 % of the energy, which is more than most owners
would pay for a load that the tower already carries. That is a guess about owners, not a result.
