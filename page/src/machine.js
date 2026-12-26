// Everything that is not blade: tower, yellow transition piece, pile, sea bed, housing, hub.
import * as THREE from 'three'
import { GEOM } from '../../sim/turbine.js'
import { surface } from './surface.js'


export function makeMachine(scene, shape, tex, tier) {
  const lean = { value: new THREE.Vector2() }, add = (g, m, p = scene) => { const q = new THREE.Mesh(g, m); q.castShadow = q.receiveShadow = true; p.add(q); return q }
  const paint = surface(tex, { color: 0xd4d8d5, rough: .42, grime: .16, scale: .05, lean, kind: 'tower' }), yellow = surface(tex, { color: 0xf2b705, rough: .40, grime: .22, scale: .09, bump: .004, lean, kind: 'sea' })
  // housing and hub live in frames that follow the tower top, the shaft tilt and the rotor
  const top = new THREE.Group(), shaft = new THREE.Group(), rotor = new THREE.Group(); scene.add(top); top.add(shaft); shaft.add(rotor)
  const c0 = Math.cos(GEOM.tilt), s0 = Math.sin(GEOM.tilt); shaft.position.set(-GEOM.overhang * c0, 0, GEOM.twr2shft + GEOM.overhang * s0); shaft.rotation.y = GEOM.tilt
  const roots = [0, 1, 2, 3, 4].map(b => { const az = new THREE.Group(), cone = new THREE.Group(), pitch = new THREE.Group(); az.rotation.x = b * 2 * Math.PI / 3; cone.rotation.y = -GEOM.cone; pitch.position.z = GEOM.hubRad; rotor.add(az); az.add(cone); cone.add(pitch); return pitch })
  // the published hub has three openings; with another number of blades a plain closed one is drawn, and the page says so
  const plain = new THREE.Group(); rotor.add(plain); plain.visible = false
  { const g = new THREE.LatheGeometry([[.05, -6.2], [1.7, -5.8], [3.3, -4.6], [4.4, -2.6], [4.75, 0], [4.7, 2.4], [.05, 2.6]].map(p => new THREE.Vector2(...p)), 48); g.rotateZ(-Math.PI / 2); add(g, surface(tex, { color: 0xdfe2df, rough: .36, grime: .15, scale: .13 }), plain) }
  // sea bed: sand ripples, scour and the rock laid against it
  const bed = new THREE.Group(); scene.add(bed); bed.visible = false
  { const n = 96, P = [], I = [], R = 90; for (let i = 0; i <= n; i++) for (let j = 0; j < 96; j++) { const rr = 5 + (R - 5) * Math.pow(i / n, 1.8), a = j / 96 * 2 * Math.PI, s = -1.1 * Math.exp(-(rr - 5) / 5.5) + .10 * Math.sin(rr * 1.1 * Math.cos(a) + Math.sin(rr * .3 + a * 5)) * Math.min(1, (rr - 5) / 14); P.push(rr * Math.cos(a), rr * Math.sin(a), -30 + s) } for (let i = 0; i < n; i++) for (let j = 0; j < 96; j++) { const a = i * 96 + j, b = i * 96 + (j + 1) % 96; I.push(a, a + 96, b, b, a + 96, b + 96) } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals()
    add(g, surface(tex, { color: 0x9c8a63, rough: .95, grime: .3, scale: .12, bump: .05 }), bed).castShadow = false
    const rk = new THREE.IcosahedronGeometry(.42, 1), pr = rk.attributes.position, v = new THREE.Vector3(); for (let i = 0; i < pr.count; i++) { v.fromBufferAttribute(pr, i); const k = .72 + .5 * Math.abs(Math.sin(v.x * 9.1 + v.y * 7.3 + v.z * 5.7)); pr.setXYZ(i, v.x * k, v.y * k * .8, v.z * k * .7) } rk.computeVertexNormals()
    const N = tier.rocks, im = new THREE.InstancedMesh(rk, surface(tex, { color: 0x6d6a60, rough: .92, grime: .5, scale: .9, bump: .02 }), N), M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), E3 = new THREE.Euler(), S = new THREE.Vector3(); let sd = 99; const rnd = () => (sd = sd * 16807 % 2147483647) / 2147483647
    for (let i = 0; i < N; i++) { const rr = 5.1 + 9.5 * Math.pow(rnd(), .8), a = rnd() * 6.283; E3.set(rnd() * 6, rnd() * 6, rnd() * 6); S.setScalar(.5 + rnd() * .9); im.setMatrixAt(i, M4.compose(v.set(rr * Math.cos(a), rr * Math.sin(a), -30 - Math.exp(-(rr - 5) / 5.5) + rnd() * .45 * (1 - (rr - 5) / 11)), Q.setFromEuler(E3), S)) } im.receiveShadow = im.castShadow = true; im.frustumCulled = false; bed.add(im) }
  return { top, shaft, rotor, roots, bed, lean, paint, yellow,
    update(sim) { const s = sim.state, z = sim.scale; lean.value.set(s.towerTop[0], s.towerTop[1]); top.scale.setScalar(z); top.position.set(s.towerTop[0], s.towerTop[1], 15 + (GEOM.towerTop - 15) * z); top.rotation.set(sim.rx, sim.ry, 0)
      const B = sim.B; if (B !== this.B) { this.B = B; roots.forEach((r, b) => { r.parent.parent.rotation.x = b * 2 * Math.PI / B; r.parent.parent.visible = b < B }); plain.visible = B !== 3; }
      if (this.ground) this.ground.visible = !sim.land
      if (this.tower && this.tower.scale.x !== z) { this.tower.scale.setScalar(z); this.tower.position.z = 15 * (1 - z); this.ground.scale.set(z, z, 1) } } }
}
