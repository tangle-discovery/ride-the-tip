# Beats of the whole machine against rotor speed

Written by `python run/campbell.py`; how, stands at the top of that file. Computed, without air, pile clamped at the sea bed. Hz. Working range 5 to 7.56 rpm.

## The machine in the pictures

| rpm | 0 | 2 | 4 | 5 | 6 | 7 | 7.56 | 8.5 | 9.5 |
|---|---|---|---|---|---|---|---|---|---|
| **one a turn** | 0.000 | 0.033 | 0.067 | 0.083 | 0.100 | 0.117 | 0.126 | 0.142 | 0.158 |
| **three a turn** | 0.000 | 0.100 | 0.200 | 0.250 | 0.300 | 0.350 | 0.378 | 0.425 | 0.475 |
| **six a turn** | 0.000 | 0.200 | 0.400 | 0.500 | 0.600 | 0.700 | 0.756 | 0.850 | 0.950 |
| tower fore-aft | 0.141 | 0.141 | 0.141 | 0.141 | 0.141 | 0.141 | 0.141 | 0.141 | 0.141 |
| tower side to side | 0.143 | 0.143 | 0.143 | 0.143 | 0.143 | 0.143 | 0.143 | 0.143 | 0.143 |
| flap, backward | 0.471 | 0.446 | 0.420 | 0.407 | 0.396 | 0.385 | 0.380 | 0.371 | 0.362 |
| flap, all together | 0.493 | 0.495 | 0.501 | 0.506 | 0.511 | 0.517 | 0.521 | 0.528 | 1.480 |
| flap, forward |  | 0.513 | 0.551 | 0.571 | 0.594 | 0.615 | 0.627 | 0.649 | 0.672 |
| edge, backward |  | 0.649 | 0.618 | 0.602 | 0.585 | 0.571 | 0.563 | 0.549 | 0.534 |
| edge, forward | 0.678 | 0.717 | 0.751 | 0.768 | 0.786 | 0.804 | 0.814 | 0.831 | 0.850 |
| edge, all together | 1.388 | 1.390 | 1.394 | 1.397 | 1.400 | 1.404 | 1.407 | 1.411 | 1.416 |

Meetings inside the working range: flap, all together with 6 a turn at 5.06 rpm; flap, forward with 6 a turn at 5.93 rpm; edge, backward with 6 a turn at 5.87 rpm.

## The published machine

| rpm | 0 | 2 | 4 | 5 | 6 | 7 | 7.56 | 8.5 | 9.5 |
|---|---|---|---|---|---|---|---|---|---|
| **one a turn** | 0.000 | 0.033 | 0.067 | 0.083 | 0.100 | 0.117 | 0.126 | 0.142 | 0.158 |
| **three a turn** | 0.000 | 0.100 | 0.200 | 0.250 | 0.300 | 0.350 | 0.378 | 0.425 | 0.475 |
| **six a turn** | 0.000 | 0.200 | 0.400 | 0.500 | 0.600 | 0.700 | 0.756 | 0.850 | 0.950 |
| tower fore-aft | 0.171 | 0.171 | 0.171 | 0.171 | 0.171 | 0.171 | 0.171 | 0.171 | 0.170 |
| tower side to side | 0.174 | 0.174 | 0.174 | 0.174 | 0.174 | 0.174 | 0.174 | 0.174 | 0.174 |
| flap, backward | 0.520 | 0.497 | 0.470 | 0.458 | 0.446 | 0.435 | 0.429 | 0.420 | 0.410 |
| flap, all together | 0.552 | 0.554 | 0.559 | 0.563 | 0.568 | 0.574 | 0.577 | 0.583 | 0.591 |
| flap, forward |  | 0.565 | 0.601 | 0.621 | 0.644 | 0.664 | 0.676 | 0.697 | 0.719 |
| edge, backward | 2.295 | 0.697 | 0.666 | 0.651 | 0.632 | 0.618 | 0.610 | 0.596 | 0.581 |
| edge, forward | 0.725 | 0.765 | 0.799 | 0.817 | 0.835 | 0.852 | 0.863 | 0.880 | 0.898 |
| edge, all together | 1.504 | 1.506 | 1.510 | 1.512 | 1.515 | 1.519 | 1.521 | 1.525 | 1.530 |

Meetings inside the working range: flap, all together with 6 a turn at 5.66 rpm; flap, forward with 6 a turn at 6.55 rpm; edge, backward with 6 a turn at 6.28 rpm.

## What it says

- The machine in the pictures is heavier on top, and its tower beats at 0.141 Hz instead of 0.171. One turn at full speed is 0.126 Hz: the room between them shrinks from 35 to **12 %**. The usual rule asks for 5 to 10 % (from memory, no standard opened).
- Soil that gives lowers the beat by 5.7 % (analysis/support: 0.1746 to 0.1646 Hz on the published machine). Taken over to this one: 0.133 Hz, **5 %** above one turn. That is too little to be calm about: lose weight on top (`mass.md` says where) or stiffen the pile.
- Flapping beats meet three knocks a turn near full speed in the machine in the pictures. What that does to the loads was not tested by taking it away; the running cases have it in them. The edgewise beats meet only six knocks a turn, on the way up.
- Missing, because the core has no such parts: twist of the blade, twist of the shaft, yaw, soil.
