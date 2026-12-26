#!/usr/bin/env python3
"""Friction of a ball slewing bearing under a bending moment M, by our own sum over the balls: contact 45 degrees, rigid rings, every ball resists with mu x its load at the radius of the ball circle.
Checks the shape of the guideline's formula mu/2 (4.4 M + ...), not the value of mu.   python analysis/strength/pitch_friction.py"""
import numpy as np
f = np.linspace(0, 2 * np.pi, 2001)[:-1]; s = np.sin(np.pi / 4)
for name, power in (('load grows in a straight line', 1.), ('ball in a groove, power 1.5', 1.5)):
    q = np.abs(np.cos(f))**power; top = 1 / (np.mean(q * np.abs(np.cos(f))) * s / 2); print(f'{name}: largest ball {top * s:.2f} M/(D Z sin a), known 4.37; friction {np.mean(q) * top / 2:.2f} mu M, guideline 2.20')
