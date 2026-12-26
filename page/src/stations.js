// The journey. One order only: the order in which the force passes through the machine.
export const S = [
  { id: 'wind', name: 'The wind', next: 'to the tip', text: 'Every streak is the same air the blades feel. Bright ones are fast. Behind the rotor the air has given up part of its speed, and the dark patches on the water are gusts on their way.' },
  { id: 'tip', name: 'The tip', next: 'into the blade', text: 'The blade bends under you as each gust arrives. Pull it back before the next one lands.' },
  { id: 'spar', name: 'Inside the blade', next: 'to the root', text: 'The blade is cut open and you float in the cut. Two slabs of carbon carry nearly all the bending. Orange is being stretched, blue is being squeezed. The white rings are a metre apart at rest; stretch is drawn 100 times too large, bending 4 times. Touch any layer to see it close.' },
  { id: 'studs', name: 'Root studs', next: 'to the pitch bearing', text: 'Here a glass tube becomes a steel machine. Everything the blade collects has to leave through this ring of bolts.' },
  { id: 'pitch', name: 'Pitch bearing', next: 'into the hub', text: 'The whole blade turns on this ring to spill or catch the wind. It moves a few degrees back and forth, day and night, under full load.' },
  { id: 'hub', name: 'The hub', next: 'to the main bearings', text: 'Three blades pull against each other in one iron casting. What does not cancel goes down the shaft.' },
  { id: 'main', name: 'Main bearings', next: 'to the generator', text: 'They hold the rotor up, take its thrust, and let only the torque through.' },
  { id: 'gen', name: 'The air gap', next: 'to the yaw bearing', text: 'Torque crosses here without anything touching. That is the aim: we have not yet shown that the gap stays open. Magnets sweep past copper across a gap of ten millimetres.' },
  { id: 'yaw', name: 'Yaw bearing', next: 'down the tower', text: 'The nacelle sits on this ring and turns with the wind. From here on the load is a push at the top of a very long lever.' },
  { id: 'tower', name: 'Tower base', next: 'to the waterline', text: 'The rotor pushes 135 metres above your head. The wall that answers it is up to {{tower.foot}} millimetres thick.' },
  { id: 'water', name: 'The waterline', next: 'to the sea bed', text: 'Now the waves join in. Salt, air and movement meet here, so this is where steel is eaten.' },
  { id: 'bed', name: 'The sea bed', next: 'back to the wind', text: 'The force ends in sand. The pile goes another 45 metres down, and the soil pushes back on its sides.' }
]
