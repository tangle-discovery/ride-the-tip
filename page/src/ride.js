// Where the visitor is. s runs 0 (the wind) to 11 (the sea bed); every stop is a place on the load path.
import * as THREE from 'three'
import { S } from './stations.js'
import { BL } from './sections.js'
import { tipView } from './view.js'
const ease = x => x * x * (3 - 2 * x)
export function makeRide(app) {
  const { cam, blades, mach, group } = app, r = { yaw: 0, tilt: 0, zoom: 1, exposure: 1.2, windGain: 1, focus: new THREE.Vector3(0, 0, 120), span: 170, orbit: { a: -2.25, e: .10, d: 330 }, cutR: BL }
  const A = { p: new THREE.Vector3(), q: new THREE.Quaternion(), f: 70, n: .1 }, B = { p: new THREE.Vector3(), q: new THREE.Quaternion(), f: 70, n: .1 }
  const p = new THREE.Vector3(), l = new THREE.Vector3(), u = new THREE.Vector3(), m = new THREE.Matrix4(), t1 = new THREE.Vector3(), qy = new THREE.Quaternion(), e = new THREE.Euler(0, 0, 0, 'YXZ'), Z = new THREE.Vector3(0, 0, 1)
  const portrait = () => innerWidth < innerHeight
  const set = (o, f, n) => { m.lookAt(p, l, u); o.p.copy(p); o.q.setFromRotationMatrix(m); o.f = f; o.n = n }
  const local = (obj, px, py, pz, lx, ly, lz, ux, uy, uz, o, f, n) => { if (portrait()) f = 2 * Math.atan(Math.tan(f * Math.PI / 360) * 1.4) * 180 / Math.PI; p.set(px, py, pz).applyMatrix4(obj.matrixWorld); l.set(lx, ly, lz).applyMatrix4(obj.matrixWorld); u.set(ux, uy, uz).transformDirection(obj.matrixWorld); set(o, f, n) }
  function bladeCam(s, o) { // s 1..3: tip, then the cut runs down the blade ahead of the eye
    const root = mach.roots[0]
    const v = tipView(app.sim, innerWidth, innerHeight), t = Math.min(1, (s - 1) * 2.6)
    if (s <= 1.0001 || t < 1) { p.set(...v.p); l.set(v.p[0] + v.F[0], v.p[1] + v.F[1], v.p[2] + v.F[2]); u.set(...v.U); set(o, v.fov, .15); if (t <= 0) return }
    const k = s - 1, rc = r.cutR, back = 4.6 + 2.6 * Math.sin(Math.min(1, k) * 1.57), out = Math.max(0, 1 - k * 3)
    blades.at(0, rc, 1.1 - k * .9, -1.0 - 1.35 * out, p); p.z += back; blades.at(0, Math.max(rc - 9, -.6), .2, .15, l); u.set(-1, 0, 0); p.applyMatrix4(root.matrixWorld); l.applyMatrix4(root.matrixWorld); u.transformDirection(root.matrixWorld); if (t >= 1) set(o, portrait() ? 74 : 56, .05); else { set(B, portrait() ? 74 : 56, .05); const k = ease(t); o.p.lerp(B.p, k); o.q.slerp(B.q, k); o.f += (B.f - o.f) * k; o.n = .05 }
  }
  const at = {
    3: o => local(mach.roots[0], 1.3, .2, 1.75, -.15, 2.75, .12, 0, 0, 1, o, 56, .03),
    0: o => { const b = r.orbit, ce = Math.cos(b.e), z = r.z0, k = Math.pow(z, .8), d = b.d * k; p.set(d * Math.cos(b.a) * ce, d * Math.sin(b.a) * ce, Math.max(app.sim.land ? 19 : 3.5, 15 + 103 * z + d * Math.sin(b.e) - 60 * k)); l.set(-6 * z, 0, 15 + (portrait() ? 81 : 107) * z); u.copy(Z); set(o, portrait() ? 62 : 50, 1) },
    4: o => portrait() ? local(mach.roots[0], -3.0, 4.6, 2.5, .1, 2.2, -.25, 0, -.2, 1, o, 50, .03) : local(mach.roots[0], -3.0, 4.6, 2.5, -.9, .9, .7, 0, -.2, 1, o, 60, .03),
    5: o => portrait() ? local(mach.shaft, -9.2, -5.4, 3.0, .3, -.4, 0, 0, 0, 1, o, 50, .1) : local(mach.shaft, -4.6, -9.0, 3.6, .2, 0, 0, 0, 0, 1, o, 54, .1),
    6: o => local(mach.shaft, 3.7, -4.6, 1.9, 5.35, 0, .15, 0, 0, 1, o, 44, .03),
    7: o => local(mach.shaft, 4.6, -1.25, 5.45, 5.35, 0, 4.98, 0, 0, 1, o, 46, .02),
    8: o => local(mach.top, 6.8, -8.5, 3.0, 0, 0, .8, 0, 0, 1, o, 50, .05),
    9: o => { p.set(-15.5, -9.5, 18.2); l.set(0, .5, 34); u.copy(Z); set(o, portrait() ? 78 : 66, .1) },
    10: o => { p.set(17, -11, 5.4); l.set(0, 0, 5.8); u.copy(Z); set(o, portrait() ? 66 : 52, .1) },
    11: o => { p.set(15, -12, -25.6); l.set(0, 1, -26.6); u.copy(Z); set(o, portrait() ? 70 : 58, .1) }
  }
  const spec = (i, o) => i >= 1 && i <= 2 ? bladeCam(i, o) : at[i](o)
  r.z0 = app.sim.scale; r.hold = false
  r.bed = () => app.s > 10.45
  r.update = (dtReal, dt) => {
    if (app.look.on) { const L = app.look, ud = group[0].userData; L.camera(cam, dtReal); if (!app.wreck.active) { ud.range.y = 999; ud.inner.visible = ud.webs.visible = blades.capM.visible = false } r.under = cam.position.z < -.3; app.world.U.uUnder.value = r.under ? 1 : 0; mach.bed.visible = L.dist < 160 && L.at.z < 20 && !app.sim.land && !L.hall; r.exposure = L.dist > 150 ? 2.0 : L.dist > 40 ? 1.2 : .3; r.windGain = r.under || L.still > .02 ? 0 : .8; if (r.under) app.scene.fog.density = L.deep ? .016 : .042; r.focus.copy(L.at); r.span = Math.pow(1.25, Math.ceil(Math.log(Math.max(2, Math.min(170, L.dist * .62))) / Math.log(1.25))); return }
    if (!r.hold) r.z0 += (app.sim.scale - r.z0) * Math.min(1, dtReal * 2.5 + (app.byHand ? 1 : 0))
    const s = app.s, i = Math.min(S.length - 2, Math.floor(s)), f = s - i, k = ease(f)
    // the cut blade
    const cut = s > 1.06 && s < 4.6 && !app.wreck.active, c = Math.min(1, Math.max(0, s - 1)), c2 = Math.min(1, Math.max(0, s - 2)); r.cutR = BL - (BL - 40) * ease(c) * (c < 1 ? 1 : 1) - 39.55 * ease(c2)
    const ud = group[0].userData; if (!app.wreck.active) { ud.range.y = cut ? r.cutR : 999; ud.inner.visible = ud.webs.visible = cut || false; blades.capM.visible = cut; if (cut) blades.cutAt(r.cutR) }
    if (s >= 1 && s <= 2) bladeCam(s, A); else if (s > 2 && s < 3) { bladeCam(s, A); at[3](B); const j = ease(f); A.p.lerp(B.p, j); A.q.slerp(B.q, j); A.f += (B.f - A.f) * j; A.n += (B.n - A.n) * j } else { spec(i, A); if (f > 0) { spec(i + 1, B); A.p.lerp(B.p, k); A.q.slerp(B.q, k); A.f += (B.f - A.f) * k; A.n += (B.n - A.n) * k } }
    cam.position.copy(A.p); cam.quaternion.copy(A.q)
    if (s > 1.2) { e.set(r.tilt, r.yaw, 0); cam.quaternion.multiply(qy.setFromEuler(e)) }
    app.wreck.camera(cam, dtReal)
    cam.fov = A.f * r.zoom; cam.near = A.n
    const h = app.hud.free(), tip = Math.max(0, 1 - Math.abs(s - 1) * 3), v = tipView(app.sim, innerWidth, innerHeight), W = innerWidth, H = innerHeight; cam.setViewOffset(W, H, -(v.sx * W / 2 * tip + h[0] * (1 - tip)), v.sy * H / 2 * tip - h[1] * (1 - tip), W, H)
    // never dip through the water unless going there
    const under = cam.position.z < -.3 && s > 10; if (s <= 10 && cam.position.z < 2.5) cam.position.z = 2.5
    app.world.U.uUnder.value = under ? 1 : 0; mach.bed.visible = s > 10.2; const w = 1 - Math.min(1, Math.max(0, (s - .3) / .5)); r.exposure = 1.3 + .9 * w; r.windGain = under ? 0 : s < .5 ? 1.0 : s < 1.6 ? 1.0 : s < 3.6 ? .5 : .28
    if (under) { app.scene.fog.density = .042 }
    r.under = under
    if (s < 1.6) { r.focus.set(-10, 0, 15 + 125 * app.sim.scale); r.span = 165 * Math.max(.1, app.sim.scale) } else if (s < 3.7) { t1.set(0, 0, Math.max(4, r.cutR - 6)).applyMatrix4(mach.roots[0].matrixWorld); r.focus.copy(t1); r.span = 14 } else if (s < 8.7) { mach.shaft.getWorldPosition(r.focus); r.span = 18 } else { r.focus.set(0, 0, s < 9.6 ? 30 : s < 10.5 ? 6 : -27); r.span = 24 }
  }
  r.at = at; r.local = local // page/shoot.py tries other places to stand
  return r
}
