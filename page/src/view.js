// The rider's eye: just beyond the tip and a little upwind of it, looking back down the blade to the hub. Used by both painters.
const T0 = 6 * Math.PI / 180, C0 = 4 * Math.PI / 180, c0 = Math.cos(T0), s0 = Math.sin(T0), cc = Math.cos(C0), sc = Math.sin(C0)
export const V = { p: [0, 0, 0], F: [0, 0, 0], U: [0, 0, 0], R: [0, 0, 0], n: [0, 0, 0], er: [0, 0, 0], et: [0, 0, 0], ez: [0, 0, 0], ex: [0, 0, 0], ey: [0, 0, 0], root: [0, 0, 0], hub: [0, 0, 0], fov: 70, sx: 0, sy: 0, f: 1, cx: 0, cy: 0, lift: 0, W: 1, H: 1, az: 0, yaw: 0, over: false }
const spin = (o, rx, ry) => { const a = o[0], b = o[1], c = o[2]; o[0] = a + ry * c; o[1] = b - rx * c; o[2] = c - ry * a + rx * b }
export function rotorAxes(sim, az, V) { const s = Math.sin(az), c = Math.cos(az), { n, er, et, ez, ex, ey } = V
  n[0] = c0; n[1] = 0; n[2] = -s0; er[0] = c * s0; er[1] = -s; er[2] = c * c0; et[0] = s * s0; et[1] = c; et[2] = s * c0 // et: towards the trailing edge
  spin(n, sim.rx, sim.ry); spin(er, sim.rx, sim.ry); spin(et, sim.rx, sim.ry)
  for (let i = 0; i < 3; i++) { ez[i] = cc * er[i] - sc * n[i]; ex[i] = cc * n[i] + sc * er[i]; ey[i] = et[i] } }
// Where the rider sits, in metres from a point that follows half of the tip's bending (so the tip is seen to move): back = beyond the tip,
// up = upwind, side = towards the trailing edge. yaw turns the head. On a tall screen the head lies over, so the blade runs up the screen and the wind blows from left to right.
export const CAM = { tall: { back: 17, up: 4.4, side: 23, yaw: -28, fov: 80, sx: 0, sy: .08, over: true }, wide: { back: 12, up: 6.3, side: 13.5, yaw: -21, fov: 68, sx: 0, sy: -.04, over: false } }
const HOLD = 10 // m downwind of the cone line where the tip usually is
export function tipView(sim, W, H) {
  const az = sim.state.azimuth, z = sim.scale; rotorAxes(sim, az, V); const C = CAM[W < H ? 'tall' : 'wide'], yaw = C.yaw * Math.PI / 180, cy = Math.cos(yaw), sy = Math.sin(yaw); let q = 0
  for (let i = 0; i < 3; i++) { V.root[i] = sim.world(0, 0, i); V.hub[i] = V.root[i] - 3.97 * z * V.ez[i]; q += (sim.world(0, 49, i) - V.hub[i]) * V.ex[i] } const x = (HOLD + .5 * (q / z - HOLD)) * z
  for (let i = 0; i < 3; i++) { V.p[i] = V.hub[i] + 120.97 * z * V.ez[i] + x * V.ex[i] + z * (C.back * V.er[i] - C.up * V.n[i] + C.side * V.et[i]); V.F[i] = V.et[i] * sy - V.er[i] * cy; const r = V.et[i] * cy + V.er[i] * sy; V.U[i] = C.over ? r : -V.n[i]; V.R[i] = C.over ? V.n[i] : r }
  V.over = C.over; V.yaw = yaw; V.fov = C.fov; V.sx = C.sx; V.sy = C.sy + V.lift; V.W = W; V.H = H; V.f = H / 2 / Math.tan(V.fov * Math.PI / 360); V.cx = W / 2 * (1 + V.sx); V.cy = H / 2 * (1 - V.sy); V.az = az; return V }
// project a world point: writes x, y, depth
export function project(x, y, z, o) { const a = x - V.p[0], b = y - V.p[1], c = z - V.p[2], d = a * V.F[0] + b * V.F[1] + c * V.F[2], k = V.f / d; o[0] = V.cx + k * (a * V.R[0] + b * V.R[1] + c * V.R[2]); o[1] = V.cy - k * (a * V.U[0] + b * V.U[1] + c * V.U[2]); o[2] = d; return d > .4 }
