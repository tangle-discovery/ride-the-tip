// What the physics worker writes each tick and the page reads: one flat buffer, passed back and forth, never reallocated. Room for five blades.
export const MB = 5
export const L = { time: 0, az: 1, omega: 2, pitchRate: 3, torque: 4, power: 5, thrust: 6, wind: 7, top: 8, baseM: 10, mudM: 11, strain: 12, strainAt: 13, minClear: 14, valid: 15, stopped: 16, ry: 17, rx: 18, adv: 19, U: 20, shear: 21, Hs: 22, gustT0: 23, gustA: 24, TI: 25, eYou: 26, eGhost: 27, pYou: 28, pGhost: 29, held: 30, tHeld: 31, windEst: 32, pitchFloor: 33, stalled: 34, B: 35, invalid: 36, twist: 37, tYou: 38, tGhost: 39, pitch: 40, flap: 45, edge: 50, tip: 55, g: 80, lock: 92, ring: 93, ringUse: 94, ringZ: 95, ringLim: 96, shape: 100, world: 600, gShape: 1350, elev: 1450, sec: 2048, turn: 2176, gTurn: 2426, size: 2480 }
export const INVALID = [null, 'sound', 'stall', 'bend']
export const G = { az: 0, pitch: 1, power: 2, flap: 3, stopped: 4, omega: 5, broken: 6, speed: 7, windEst: 8, top: 9, side: 10 }
export const GRID = { NX: 128, NY: 32, NZ: 24, X0: -640, LX: 960, DX: 7.5, WY: 360, HZ: 300 }
