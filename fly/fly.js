// A small person with a jet pack for any three.js scene: fly round a machine, slow down by yourself near it, look at anything.
// makeFly({ THREE, scene, dom, up, size, distance, wind, ground, from, look }) -> { on, enter(), leave(), frame(cam, dt), person, speed }
//   distance(p, out)  metres from p to the nearest solid; writes the way out of it into `out`. This one number does most of the work: it sets the
//                     speed (metres away in open air, centimetres beside a bolt), the camera's distance and keeps the person outside the walls.
//   wind(p, out)      metres a second at p. ground: the lowest height. size: the person's height in the scene's own unit.
export function makeFly({ THREE, scene, dom, size = 1.8, distance, wind, ground = 2, from, look, reach = 600, onTap }) {
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Z = V(0, 0, 1), F = V(), R = V(), want = V(), out = V(), air = V(), eye = V(), at = V(), t = V(), m = new THREE.Matrix4(), q = new THREE.Quaternion()
  const f = { on: false, p: from.clone(), v: V(), yaw: 0, pitch: 0, near: 1, speed: 0, first: false, thrust: 0 }, keys = new Set(), stick = { x: 0, y: 0, z: 0, id: null }
  // ---- the person: about 1.8 units tall, feet at -0.9
  const person = f.person = new THREE.Group(), M = (c, r = .7, k = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: k }), suit = M(0xe2611c), dark = M(0x23282c, .55), pack = M(0xd9dde0, .35, .3), skin = M(0x11181d, .12, .2), glow = new THREE.MeshBasicMaterial({ color: 0xffc27a, transparent: true, opacity: .85, blending: THREE.AdditiveBlending, depthWrite: false })
  const add = (g, mt, x, y, z, parent = person) => { const o = new THREE.Mesh(g, mt); o.position.set(x, y, z); o.castShadow = true; parent.add(o); return o }
  const cap = (r, l) => new THREE.CapsuleGeometry(r, l, 5, 14).rotateX(Math.PI / 2)
  add(cap(.17, .36), suit, 0, 0, .22); add(cap(.155, .1), suit, 0, 0, -.06); add(new THREE.SphereGeometry(.135, 22, 16), M(0xf2f2ee, .3), 0, 0, .66); add(new THREE.SphereGeometry(.118, 20, 14), skin, .045, 0, .655)
  const limb = (x, y, z, r, l) => { const j = new THREE.Group(); j.position.set(x, y, z); person.add(j); add(cap(r, l), suit, 0, 0, -l / 2 - r * .4, j); return j }
  const arms = [1, -1].map(s => { const a = limb(0, .23 * s, .42, .058, .24), b = new THREE.Group(); b.position.z = -.33; a.add(b); add(cap(.05, .2), suit, 0, 0, -.12, b); add(new THREE.SphereGeometry(.056, 12, 10), dark, 0, 0, -.28, b); a.rotation.x = .28 * s; b.rotation.y = -.7; return a })
  const legs = [1, -1].map(s => { const a = limb(0, .095 * s, -.14, .085, .28), b = new THREE.Group(); b.position.z = -.4; a.add(b); add(cap(.068, .26), suit, 0, 0, -.15, b); add(cap(.062, .12).rotateY(Math.PI / 2), dark, .05, 0, -.36, b); a.userData.shin = b; return a })
  add(new THREE.BoxGeometry(.17, .34, .44), pack, -.235, 0, .26); const jets = [1, -1].map(s => { add(new THREE.CylinderGeometry(.075, .06, .5, 16).rotateX(Math.PI / 2), dark, -.25, .2 * s, .2); return add(new THREE.ConeGeometry(.055, .62, 14, 1, true).rotateX(-Math.PI / 2), glow, -.25, .2 * s, -.36) })
  for (const j of jets) j.castShadow = false; person.scale.setScalar(size / 1.8); person.visible = false; scene.add(person)
  // ---- keys, mouse, one thumb to move and one to look
  const map = { KeyW: 'f', ArrowUp: 'f', KeyS: 'b', ArrowDown: 'b', KeyA: 'l', ArrowLeft: 'l', KeyD: 'r', ArrowRight: 'r', Space: 'u', KeyE: 'u', KeyQ: 'd', KeyC: 'd', ShiftLeft: 'fast', ShiftRight: 'fast' }, stop = e => { e.preventDefault(); e.stopImmediatePropagation() }
  addEventListener('keydown', e => { if (!f.on || e.metaKey || e.ctrlKey || e.target.matches('input,textarea,select')) return; const k = map[e.code]; if (k) { keys.add(k); stop(e) } else if (e.code === 'KeyV') { f.first = !f.first; stop(e) } }, true)
  addEventListener('keyup', e => { keys.delete(map[e.code]) }, true); addEventListener('blur', () => keys.clear())
  const P = new Map(), turn = (dx, dy, k) => { f.yaw -= dx * k; f.pitch = Math.max(-1.45, Math.min(1.45, f.pitch - dy * k)) }
  dom.addEventListener('pointerdown', e => { if (!f.on) return; stop(e); try { dom.setPointerCapture(e.pointerId) } catch {} const left = e.pointerType === 'touch' && e.clientX < innerWidth * .45 && stick.id === null; P.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, move: 0, left, t: performance.now() }); if (left) stick.id = e.pointerId }, true)
  dom.addEventListener('pointermove', e => { const a = P.get(e.pointerId); if (!f.on || !a) return; stop(e); const dx = e.clientX - a.x, dy = e.clientY - a.y; a.x = e.clientX; a.y = e.clientY; a.move += Math.abs(dx) + Math.abs(dy); if (a.left) { stick.x = Math.max(-1, Math.min(1, (a.x - a.x0) / 55)); stick.y = Math.max(-1, Math.min(1, (a.y0 - a.y) / 55)) } else if (a.move > 4) turn(dx, dy, e.pointerType === 'touch' ? .0062 : .0042) }, true)
  const lift = e => { const a = P.get(e.pointerId); if (!a) return; P.delete(e.pointerId); if (a.left) { stick.id = null; stick.x = stick.y = 0 } if (f.on) { stop(e); if (e.type === 'pointerup' && a.move < 9 && performance.now() - a.t < 500 && onTap) onTap(e.clientX, e.clientY, e.pointerType === 'touch') } }
  dom.addEventListener('pointerup', lift, true); dom.addEventListener('pointercancel', lift, true); dom.addEventListener('wheel', e => { if (!f.on) return; stop(e); f.gain = Math.max(.25, Math.min(4, (f.gain || 1) * Math.exp(-e.deltaY * .001))) }, { capture: true, passive: false })
  f.press = (k, v) => v ? keys.add(k) : keys.delete(k)
  f.face = p => { t.copy(p).sub(f.p); f.yaw = Math.atan2(t.y, t.x); f.pitch = Math.atan2(t.z, Math.hypot(t.x, t.y)) }; if (look) f.face(look)
  f.enter = () => { f.on = true; person.visible = true; keys.clear(); fresh = true }; f.leave = () => { f.on = false; person.visible = false; keys.clear() }
  let fresh = true, time = 0, back = 6
  f.frame = (cam, dt) => { if (!f.on) return; dt = Math.min(dt, .1); time += dt
    const cp = Math.cos(f.pitch), has = k => keys.has(k) ? 1 : 0; F.set(Math.cos(f.yaw) * cp, Math.sin(f.yaw) * cp, Math.sin(f.pitch)); R.set(Math.sin(f.yaw), -Math.cos(f.yaw), 0)
    const near = f.near = Math.max(0, distance(f.p, out)), top = Math.max(.9, Math.min(70, .35 + near * 1.15)) * size / 1.8 * (has('fast') ? 2.6 : 1) * (f.gain || 1) // the nearer, the slower
    want.copy(F).multiplyScalar(has('f') - has('b') + stick.y).addScaledVector(R, has('r') - has('l') + stick.x).addScaledVector(Z, has('u') - has('d')); const push = Math.min(1, want.length()); if (push) want.setLength(top * push)
    if (wind) { wind(f.p, air); want.addScaledVector(air, .1 * Math.min(1, near / 30)) } // the pack holds against the wind, and gives a little
    f.v.lerp(want, 1 - Math.exp(-dt * (push ? 3.2 : 2.4))); f.p.addScaledVector(f.v, dt); f.thrust += (push - f.thrust) * (1 - Math.exp(-dt * 7)); f.speed = f.v.length()
    const skinD = .55 * size, d = distance(f.p, out); if (d < skinD) { f.p.addScaledVector(out, skinD - d); const n = f.v.dot(out); if (n < 0) f.v.addScaledVector(out, -n) } if (f.p.z < ground + size) { f.p.z = ground + size; f.v.z = Math.max(0, f.v.z) } if (f.p.length() > reach) f.p.setLength(reach)
    // the body leans into its flight; feet and jets hang behind
    const lean = Math.min(1.1, f.speed / Math.max(4, top) * 1.0), bob = Math.sin(time * 1.9) * .035 * size * (1 - lean); q.setFromAxisAngle(Z, f.yaw); person.quaternion.slerp(q.multiply(new THREE.Quaternion().setFromAxisAngle(t.set(0, 1, 0), lean * .95 - f.pitch * lean * .5)), fresh ? 1 : 1 - Math.exp(-dt * 7)); person.position.copy(f.p); person.position.z += bob
    legs.forEach((l, i) => { l.rotation.y = .12 + lean * .25 + Math.sin(time * 1.5 + i * 2) * .06; l.userData.shin.rotation.y = .35 + lean * .3 }); arms.forEach((a, i) => { a.rotation.y = -.25 + lean * .9 + Math.sin(time * 1.3 + i) * .04 }); const fl = .35 + f.thrust * .9 + Math.sin(time * 61) * .08; for (const j of jets) j.scale.set(1, 1, fl)
    // the camera: behind the shoulder, closer beside a wall, never inside one
    const b = Math.max(2.1, Math.min(7.5, 1.9 + near * .32)) * size / 1.8; back += (b - back) * (fresh ? 1 : 1 - Math.exp(-dt * 3)); at.copy(f.p).addScaledVector(Z, .5 * size).addScaledVector(R, .32 * size * Math.min(1, 3 / back)); let k = f.first ? 0 : back; eye.copy(at).addScaledVector(F, -k)
    for (let i = 0; i < 5 && k; i++) { const e = distance(eye, out); if (e > .25 * size) break; k *= .72; eye.copy(at).addScaledVector(F, -k) } eye.z = Math.max(eye.z, ground); person.visible = k > .7 * size
    cam.position.copy(eye); m.lookAt(eye, t.copy(eye).add(F), Z); cam.quaternion.setFromRotationMatrix(m); cam.near = Math.max(.03, Math.min(1.2, .04 + near * .02)); fresh = false }
  return f
}
// Distances to simple solids, for `distance`: enough to steer by, since the eye sees the real parts.
export const capsule = (THREE => { const ab = [0, 0, 0]; return (p, a, b, r, out) => { for (let i = 0; i < 3; i++) ab[i] = b.getComponent(i) - a.getComponent(i); let k = ((p.x - a.x) * ab[0] + (p.y - a.y) * ab[1] + (p.z - a.z) * ab[2]) / (ab[0] ** 2 + ab[1] ** 2 + ab[2] ** 2); k = Math.max(0, Math.min(1, k)); out.set(p.x - a.x - k * ab[0], p.y - a.y - k * ab[1], p.z - a.z - k * ab[2]); const l = out.length() || 1e-6; out.multiplyScalar(1 / l); return l - (typeof r === 'function' ? r(k) : r) } })()
