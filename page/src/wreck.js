// What follows a failure. The physics stops at the instant of breaking; these motions are drawn, and the page says so.
import * as THREE from 'three'
import { GEOM } from '../../sim/turbine.js'
import { BL } from './blade.js'
export function makeWreck(app) { // the wall buckles where the last section of tower begins, so that section and all it carries go over
  const { mach, group, blades } = app, w = { active: false, spin: 0, t: 0 }; let om = 0, frag = null, vel = new THREE.Vector3(), ang = new THREE.Vector3(), q = new THREE.Quaternion(), what = '', b = 0, fall = 0, zb = 0, m = new THREE.Matrix4()
  const pivot = new THREE.Group(); pivot.position.z = GEOM.towerBase; app.scene.add(pivot)
  w.start = br => { const s = app.sim.state; w.active = w.fallen = true; w.t = 0; om = s.omega; what = br.part; fall = 0; app.expose = 0
    if (/^tower/.test(what)) { const up = /(\d+) m/.exec(br.why); zb = up && app.crew && app.sim.scale === 1 ? +up[1] : 0; pivot.position.z = zb || GEOM.towerBase; app.scene.updateMatrixWorld(); if (!zb) pivot.attach(mach.tower); pivot.attach(mach.top); if (zb) app.crew.U.uFallZ.value = zb }
    else { const n = /Blade (\d)/.exec(br.why); b = n ? n[1] - 1 : s.rootFlap.map(Math.abs).reduce((m, x, i, a) => x > a[m] ? i : m, 0); const cut = what === 'blade spar' ? Math.max(4, Math.min(110, s.strainAt || 20)) : 62; w.cut = cut; const u = group[b].userData; u.range.set(0, cut); u.inner.visible = u.webs.visible = true
      frag = blades.mkBlade(b); frag.userData.range.set(cut, 999); frag.userData.inner.visible = frag.userData.webs.visible = true; const holder = new THREE.Group(); mach.roots[b].updateWorldMatrix(true, false); const c = new THREE.Vector3(0, 0, (cut + BL) / 2 - 8).applyMatrix4(mach.roots[b].matrixWorld); holder.position.copy(c); app.scene.add(holder); app.scene.updateMatrixWorld(); mach.roots[b].add(frag); frag.updateMatrixWorld(); holder.updateMatrixWorld(); holder.attach(frag); frag = holder
      const ax = new THREE.Vector3(1, 0, 0).transformDirection(mach.shaft.matrixWorld), hub = mach.shaft.getWorldPosition(new THREE.Vector3()); vel.copy(ax).cross(c.clone().sub(hub)).multiplyScalar(om); vel.x += what === 'blade spar' ? 9 : -3; ang.copy(ax).multiplyScalar(om * .9); ang.y += .35 }
    app.sound.thud() }
  w.update = dt => { if (!w.active || dt <= 0) return; w.t += dt; om *= Math.exp(-dt / (what === 'blade on tower' ? 2.2 : 6)); w.spin += om * dt
    if (/^tower/.test(what)) { fall += dt * (.03 + .09 * Math.sin(Math.min(1.5, pivot.rotation.y + .04)) * 9); pivot.rotation.y = Math.min(1.62, pivot.rotation.y + fall * dt * .55); if (zb) { pivot.updateMatrixWorld(); app.crew.U.uFall.value.copy(pivot.matrixWorld).multiply(m.makeTranslation(0, 0, -zb)) } }
    else if (frag && frag.position.z > -60) { const wet = frag.position.z < 2; vel.z -= 9.81 * dt * (wet ? -.2 : 1); vel.multiplyScalar(Math.exp(-dt * (wet ? 3.5 : .10))); frag.position.addScaledVector(vel, dt); const a = ang.length(); q.setFromAxisAngle(ang.clone().normalize(), a * dt); frag.quaternion.premultiply(q); if (wet) { ang.multiplyScalar(Math.exp(-3 * dt)); frag.position.z -= dt * 2.2 } } }
  w.camera = (cam, dt) => {}
  w.clear = () => { if (!w.active) return; w.active = w.fallen = false; w.spin = 0; if (frag) { app.scene.remove(frag); frag = null } if (/^tower/.test(what)) { pivot.rotation.set(0, 0, 0); app.scene.updateMatrixWorld(); if (app.crew) app.crew.U.uFallZ.value = 1e6; app.scene.add(mach.tower); mach.tower.position.set(0, 0, 15 * (1 - app.sim.scale)); mach.tower.rotation.set(0, 0, 0); app.scene.add(mach.top); pivot.rotation.set(0, 0, 0) } for (const g of group) { g.userData.range.set(0, 999); g.userData.inner.visible = g.userData.webs.visible = false } }
  return w
}
