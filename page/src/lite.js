// The painter for devices without a real graphics card: the same ride, the same physics, in plain 2D canvas.
// Behind the blade turns a panorama rendered once from the full scene; the blades, tower and wind are drawn live.
import { V, tipView, project } from './view.js'
import { PAINT, paint, bladeRings, poseBlade } from './loft.js'
export function makeLite(canvas, sim, sec) {
  let c = canvas.getContext('2d', { alpha: false }); const pano = new Image(), panoL = new Image(); let W = 0, H = 0, ok = false; pano.onload = () => { ok = true }; pano.src = PANO; let landed = false
  const rs = [0, 2, 5, 9, 14, 20, 27, 34, 42, 50, 58, 66, 73, 80, 86, 92, 97, 99, 102, 105, 107.5, 109.5, 111, 112.5, 114, 115.3, 116.3, 116.8, 117], far = [0, 4, 12, 24, 40, 58, 78, 96, 99, 105, 111, 117], G0 = bladeRings(sec, rs, 25), G1 = [0, 1, 2, 3].map(() => bladeRings(sec, far, 9))
  const mk = (n, m) => ({ P: new Float32Array(n * m * 3), n, m }), tw = mk(12, 30), tp = mk(4, 20), nac = mk(7, 24), hub = mk(7, 24), o = [0, 0, 0], o2 = [0, 0, 0]
  const band = r => r >= 111 || (r >= 99 && r < 105)
  const pal = (i, k) => band(rs[i]) ? PAINT.red : (k > 10 && k < 14 && rs[i] > 80) ? PAINT.worn : PAINT.gel, palF = i => band(far[i]) ? PAINT.red : PAINT.gel
  const ring = (g, i, x, y, z, ax, bx, r, box) => { for (let k = 0; k < g.m; k++) { const a = k / g.m * 6.28318, ca = Math.cos(a), sa = Math.sin(a), e = box ? r * Math.pow(ca ** 6 + sa ** 6, -1 / 6) : r, u = ca * e, v = sa * e, q = (i * g.m + k) * 3; g.P[q] = x + u * ax[0] + v * bx[0]; g.P[q + 1] = y + u * ax[1] + v * bx[1]; g.P[q + 2] = z + u * ax[2] + v * bx[2] } }
  const EX = [1, 0, 0], EY = [0, 1, 0], up = [0, 0, 1], RN = 170, GN = 170, seeds = new Float32Array((RN + GN) * 3); let r = 77; for (let i = 0; i < (RN + GN) * 3; i++) { r = r * 16807 % 2147483647; seeds[i] = r / 2147483647 }
  const D = [10, 10, 9.93, 9.44, 8.83, 8.15, 7.39, 6.91, 6.75, 6.57, 6.5, 6.5], NAC = [[-9.4, 5.35], [-8.6, 5.55], [-5.2, 5.55], [-5, 4.7], [4, 5.0], [11.5, 4.6], [12, .1]], HUB = [[-6.2, .1], [-5.8, 1.7], [-4.6, 3.3], [-2.6, 4.5], [0, 4.85], [2.4, 4.8], [2.6, .1]]
  // where the pile enters the sea: broken water round it and a wake drawn out downwind, so that it stands in the water of the panorama
  const loop = (r, dx, s) => { c.beginPath(); let n = 0; for (let k = 0; k <= 28; k++) { const a = k / 28 * 6.28318; if (!project(dx + Math.cos(a) * r * s, Math.sin(a) * r, 0, o)) continue; n++ ? c.lineTo(o[0], o[1]) : c.moveTo(o[0], o[1]) } c.closePath() }
  const foot = (z, li) => { if (!project(0, 0, 0, o) || o[2] < 20) return; const g = 150 * li | 0; c.fillStyle = `rgba(${g},${g + 28},${g + 34},.045)`; for (let i = 0; i < 12; i++) { loop((14 - i * .75) * z, (11 - i) * z, 2 - i * .09); c.fill() } }
  return { get ok() { return ok }, get back() { return sim.land && panoL.width ? panoL : pano }, V,
    // where the graphics processor is itself imitated in software, a canvas painted by the main processor is quicker: swap it in place
    soft() { const n = canvas.cloneNode(); canvas.replaceWith(n); canvas = n; c = n.getContext('2d', { alpha: false, willReadFrequently: true }) },
    size(w, h) { W = canvas.width = w; H = canvas.height = h },
    draw(storm) {
      const st = sim.state, z = sim.scale, v = tipView(sim, W, H), back = sim.land && panoL.width ? panoL : pano, pw = back.width, ph = back.height, TT = 1.25; c.setTransform(1, 0, 0, 1, 0, 0)
      // the panorama is a cylinder about the shaft, so a turning rotor only slides it sideways (or up the screen when the head lies over)
      if (ok) { let l = -v.cx, e = W - v.cx; if (v.over) { c.setTransform(0, -1, 1, 0, v.cx, v.cy); l = v.cy - H; e = v.cy } else c.setTransform(1, 0, 0, 1, v.cx, v.cy); const step = Math.max(8, (e - l) / 44)
        for (let x = l; x < e; x += step) { const a0 = Math.atan(x / v.f), a1 = Math.atan((x + step) / v.f), hh = 2 * TT * Math.hypot(v.f, x + step / 2); let u = (v.az + v.yaw + a0) / 6.2831853; u = (u - Math.floor(u)) * pw; const du = (a1 - a0) / 6.2831853 * pw, w1 = Math.min(du, pw - u)
          c.drawImage(back, u, 0, Math.max(1, w1), ph, x, -hh / 2, step * w1 / du + 1, hh); if (w1 < du) c.drawImage(back, 0, 0, du - w1, ph, x + step * w1 / du, -hh / 2, step * (1 - w1 / du) + 1, hh) } c.setTransform(1, 0, 0, 1, 0, 0) }
      storm = Math.max(0, storm - .36) * 1.4; if (storm > .02) { c.fillStyle = `rgba(22,32,38,${(storm * .5).toFixed(2)})`; c.fillRect(0, 0, W, H) }
      const li = 1 - .4 * storm, tx = st.towerTop[0], ty = st.towerTop[1], hz = 15 + 129.386 * z
      if (sim.land && !landed) { landed = true; panoL.src = DISCO ? pano.src : PANO_LAND }
      if (!sim.land) { foot(z, li); for (let i = 0; i < 4; i++) ring(tp, i, 0, 0, [-.2, 5, 14.8, 15][i], EX, EY, 5 * z); paint(c, tp.P, 4, 20, PAINT.yellow, li) }
      for (let i = 0; i < 12; i++) { const f = i / 11, k = Math.pow((f * 129.4 + 45) / 174.4, 1.9); ring(tw, i, tx * k, ty * k, 15 + (hz - 15) * f, EX, EY, D[i] / 2 * z) } paint(c, tw.P, 12, 30, PAINT.gel, li)
      const n = v.n, h = v.hub; for (let i = 0; i < 7; i++) { const x = (12.1 + NAC[i][0]) * z; ring(nac, i, h[0] + x * n[0], h[1] + x * n[1], h[2] + x * n[2], EY, up, NAC[i][1] * .93 * z, true) } paint(c, nac.P, 7, 24, PAINT.steel, li)
      for (let b = 1; b < sim.B; b++) { const g = G1[b - 1]; poseBlade(sim, g, b, st.pitch[b], (i, k) => sim.shape(b, i, k), v.az); paint(c, g.P, far.length, g.m, palF, li, true, 1) }
      for (let i = 0; i < 7; i++) { const x = HUB[i][0] * z; ring(hub, i, h[0] + x * n[0], h[1] + x * n[1], h[2] + x * n[2], EY, up, HUB[i][1] * z) } paint(c, hub.P, 7, 24, PAINT.gel, li)
      // wind: streaks carried by the mean wind, bright where t.wind is fast
      const adv = sim.adv, U = sim.options.U, B = [260, 260, 200]; c.lineCap = 'round'
      const front = sim.gust.A ? U * (st.time - sim.gust.t0) : 999, body = U * 10.5, some = front > -260 && front - body < 60 ? GN : 0 // more streaks are sown where the gust is, so its edge can be seen; each is still coloured by the wind the blade will feel there
      for (let i = 0; i < RN + some; i++) { let x = seeds[3 * i] * B[0] + adv, y = seeds[3 * i + 1] * B[1], q = seeds[3 * i + 2] * B[2] + 40; if (i >= RN) { x = front - seeds[3 * i] * body; y = v.p[1] + v.F[1] * 60 + (seeds[3 * i + 1] - .5) * 190; q = v.p[2] + v.F[2] * 60 + (seeds[3 * i + 2] - .5) * 190; if (q < 4) continue } else { const px = v.p[0] + v.F[0] * 60 - 40, py = v.p[1] + v.F[1] * 60; x = px + ((x - px + B[0] / 2) % B[0] + B[0]) % B[0] - B[0] / 2; y = py + ((y - py + B[1] / 2) % B[1] + B[1]) % B[1] - B[1] / 2 }
        const cy = Math.cos(sim.yaw), sy = Math.sin(sim.yaw), X = x * cy - y * sy, Y = x * sy + y * cy; if (!project(X, Y, q, o) || o[2] < 6 || !project(X - U * 1.1 * cy, Y - U * 1.1 * sy, q, o2)) continue; const g = sim.windU(x, y, q) / U - 1, a = Math.min(.85, Math.max(.10, .22 + g * 2.6)); c.strokeStyle = g > .12 ? `rgba(255,226,150,${a.toFixed(2)})` : `rgba(235,246,250,${a.toFixed(2)})`; c.lineWidth = Math.max(.8, Math.min(5, v.f * .16 / o[2])) * (g > .12 ? 1.6 : 1); c.beginPath(); c.moveTo(o[0], o[1]); c.lineTo(o2[0], o2[1]); c.stroke() }
      poseBlade(sim, G0, 0, st.pitch[0], (i, k) => sim.shape(0, i, k), v.az); paint(c, G0.P, rs.length, G0.m, pal, li)
    } }
}
