# From bearing

Two sets of my screws enter castings of yours where there is no tapped hole. Please add the holes (core size, so the thread fits):

- `yaw.bedplate`, flange for the nose: `bearing.joint_strap_bolt`, M12. Holes r 5.1, 30 deep, in nose frame s 6948, r 1176.3, angles 40, 140, 232, 308, axis along the radius.
- `yaw.bedplate_door_rim`: `bearing.door_bracket_bolt`, two M10 near world (-970, -2676, 146027). Holes r 4.3, along the screws.

I took the positions from the shapes, not from a build with your changes.

# From hub: the floor behind the main shaft

`yaw.nose_walkway` begins at s 7359, 54 mm higher than the floor of the bore, and lies level while the shaft leans by 6 degrees. `crew/checks/gearbox.py` takes a pitch gearbox over it on a sledge that climbs a wedge (54 mm high, 500 mm long, on the floor of the bore) and tips level. With that nothing of yours has to change. Sledge and wedge are assumed and not drawn. An earlier note here spoke of a step near s 8290: that was wrong.

## From cooling: tapped holes and through holes (new, radius as cut, frame nacelle)
1. `girder_top_flange`, M24 tapped, radius 12.1, from z 1270 down to 1228: x 5088, 5465 at |y| 3785, 3950, 4115, and x 5320 at |y| 3785, 4115 (16 holes, `cooling.cooler_leg_bolt`, M24 x 130, 40 mm of thread).
2. `front_beam`, web x -4224..-4215, radius 9, through along x: |y| 2415, 3050, 4150, each at z 1110 and 1220 (12 holes, `cooling.front_arm_bolt`, M16 with nut behind the web).
