# What the page costs

Measured on 24 December 2026 with `page/live.py [phone]` on the built page: headless Chromium
drawing through Vulkan on an RTX 4090. That is far stronger than any phone; the phone rows
have a phone's window and touch, not its speed. **No real phone has ever been timed.**

## Size

| | |
|---|---|
| `page/index.html`, one file, all that the first look needs | 7.0 MB |
| of it the packed machine (`page/src/machine.pack`) | 3.5 MB |
| `page/wind.js`, the solved wind on the blade: fetched only when "See the wind on it" is touched | 0.1 MB |

`node crew/pack_test.mjs` holds the shapes to 3.5 MB and the order to 0.9 MB.

## Opening

A still of the whole machine is in the HTML and paints with no script. The live machine moved after
2.1 s in the laptop window and 1.9 s in the phone window, with a longest hold of the main thread of 1.0 and 0.9 s.
When the farm was busy it was up to 4.7 s, with holds up to 2.6 s.

On a slow line (`page/slow.py`, 24 December: 1.6 Mbit/s, the processor slowed four times, a phone's window, drawing without a card):
words, picture and a line that counts the loading stand after 0.6 s; the buttons work after 38 s and the live machine turns after 47 s.
**That is a slowed computer, not a phone.**

## Drawing

Each view was left to settle as a visitor finds it. "One frame" is the time from the start of a frame
to the card having finished it.

| view, laptop 1440x900 | frames a second | one frame | triangles |
|---|---|---|---|
| whole machine | 60 | 4.7 ms | 272,888 |
| cut open | 60 | 9.5 ms | 2,020,678 |
| taken apart, on the way | 60 | 5.7 ms | 234,546 |
| running | 60 | 6.0 ms | 284,894 |
| its beat | 59 | 7.4 ms | 1,244,318 |

| view, phone 390x844 | frames a second | one frame | triangles |
|---|---|---|---|
| whole machine | 60 | 3.2 ms | 233,122 |
| cut open | 60 | 6.3 ms | 524,002 |
| taken apart, on the way | 60 | 3.4 ms | 193,158 |
| running | 60 | 4.2 ms | 216,578 |
| its beat | 60 | 7.3 ms | 600,612 |

At most 15 draw calls. Seen whole, uncut, the machine is held under 350,000 triangles.

Measured again on 24 December with the taking apart body by body, on the same card while the farm was crowded (load above 200, so
the page had lowered its own resolution on the laptop size; the frame rates there say little about the page):

| view | laptop, one frame | laptop, triangles | phone, frames a second | phone, one frame | phone, triangles |
|---|---|---|---|---|---|
| whole machine | 4.2 ms | 250,424 | 60 | 2.0 ms | 279,542 |
| taken apart, on the way | 4.4 ms | 187,578 | 60 | 2.9 ms | 194,056 |
| the machine house in pieces | 5.8 ms | 480,358 | 60 | 3.1 ms | 553,480 |
| running | 3.6 ms | 203,248 | 60 | 4.2 ms | 271,304 |

The "phone" is the phone's window on that same card, not a phone.
Cut open on a quick card the limit doubles, so the laptop row is what the page chose to spend, not what it needs.
These are from a quiet moment of the farm. In a busy one (load 245) the laptop window fell to 26 to 49 frames a second and gave up pixels, down to 604x378.

## How it steps down

1. The still stays until the live view is ready.
2. A 2D canvas painter with the same physics follows. A shader of known weight is timed, and the full
   scene is built, in slices, only if the device can carry it.
3. In the full scene a slow device loses pixels first, then shadows and wind lines, then the smallest pieces.
   The triangle limit is 340,000 on a small screen and 1,100,000 on a large one, before the shadows' own pass; detail comes back when frames are quick again.
4. Software drawing works but is slow: on a shared, overloaded box with no card one cut frame took minutes, and
   `page/check` six minutes where a card needs 34 to 54 s.

## Not known

- Any real phone or ordinary laptop card.
- The cost of the finished order: only the worked-out steps are in the pack.

## Known cuts

- The opening turbulence is a box 768 m long, so at 11 m/s the same turbulence returns every 70 s.
- Seen from the tip on land, the painter shows fields rendered at a smaller size than the sea (3072 against 5120 wide), to keep the file small.
- The 2D painter's sea and sky do not move by themselves; they turn with the rotor.
