// The coil: the path of air each tip has touched, carried away downwind and written with the load at the moment it passed.
import * as THREE from 'three'
const N = 900, DT = .085
export function makeTrail(scene, world) {
  const G = [], pos = [0, 1, 2, 3, 4].map(() => new Float32Array(N * 2 * 4)), aux = [0, 1, 2, 3, 4].map(() => new Float32Array(N * 2 * 4)); let head = 0, acc = 0, now = 0, drift = 0, count = 0
  const U = { uDrift: { value: 0 }, uNow: { value: 0 }, uA: { value: .3 }, uGain: { value: 0 }, uLife: { value: 8 }, uDusk: world.U.uDusk, uHead: { value: 0 } }
  const mat = new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.NormalBlending,
    vertexShader: `attribute vec4 pos; attribute vec4 aux; uniform float uDrift, uNow, uA; varying float vAge, vM, vE;
      void main(){ vAge = uNow - pos.w; vM = aux.x; vE = aux.w; float gone = (uDrift - aux.y); vec3 p = pos.xyz; float x = gone*(1.-uA); x -= gone*uA*(1.-exp(-gone/120.)); p.x += x; float w = .22 + 1.5*clamp(vM,0.,1.4)*min(1.,vAge*2.); 
        p.x += (aux.w-.5)*2.*w; if (pos.w <= 0.) p = vec3(0.,0.,-1e4); gl_Position = projectionMatrix*viewMatrix*vec4(p,1.); }`,
    fragmentShader: `uniform float uGain, uLife, uDusk; varying float vAge, vM, vE; void main(){ float a = exp(-vAge/uLife)*uGain; a *= smoothstep(0.,.12,vE)*smoothstep(1.,.88,vE); if (a < .004 || vAge < .03) discard;
      vec3 lo = vec3(.10,.42,.60), mi = vec3(1.0,.62,.12), hi = vec3(1.5,.16,.05); float m = clamp(vM,0.,1.5); vec3 c = m<.7 ? mix(lo,mi,smoothstep(.25,.7,m)) : mix(mi,hi,smoothstep(.7,1.15,m)); float rim = pow(abs(vE-.5)*2., 5.); c *= .9 + 1.1*rim + uDusk*.8; gl_FragColor = vec4(c, a*(.62+.38*rim));
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` })
  const idx = new Uint32Array((N - 1) * 6)
  for (let b = 0; b < 5; b++) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 2 * 3), 3)); g.setAttribute('pos', new THREE.BufferAttribute(pos[b], 4)); g.setAttribute('aux', new THREE.BufferAttribute(aux[b], 4)); const I = []; for (let i = 0; i < N; i++) { const a = i * 2, c = ((i + 1) % N) * 2; I.push(a, a + 1, c, a + 1, c + 1, c) } g.setIndex(I); const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.renderOrder = 4; scene.add(m); G.push(g) }
  const put = (b, i, x, y, z, t, m, d) => { for (let e = 0; e < 2; e++) { const k = (i * 2 + e) * 4; pos[b][k] = x; pos[b][k + 1] = y; pos[b][k + 2] = z; pos[b][k + 3] = t; aux[b][k] = m; aux[b][k + 1] = d; aux[b][k + 3] = e } }
  return { U, clear() { for (const p of pos) p.fill(0); head = 0; count = 0 },
    // fill the last minute at once from the present state, so the coil is there when first asked for
    update(dt, sim, a, app) {
      const s = sim.state; now += dt; drift += dt * sim.options.U; U.uNow.value = now + 100; U.uDrift.value = drift; U.uA.value = a
      const want = app.expose ? 1 : app.look && app.look.on && (app.look.dist < 260 || app.look.still > .02) ? 0 : app.s < .5 ? .30 : app.s < 1.5 ? .16 : .0; U.uGain.value += (want - U.uGain.value) * Math.min(1, dt * 2); U.uLife.value = app.expose ? 60 : 5
      if (dt <= 0 || app.wreck.active) return; acc += dt
      const step = acc >= DT; if (step) { acc %= DT; head = (head + 1) % N; count++ }
      for (let b = 0; b < sim.B; b++) { const m = Math.abs(s.rootFlap[b]) / 6.0e7; put(b, head, sim.world(b, 49, 0), sim.world(b, 49, 1), sim.world(b, 49, 2), now + 100, m, drift); if (step || count < 2) { const n = (head + 1) % N; put(b, n, 0, 0, 0, 0, 0, 0) } G[b].attributes.pos.needsUpdate = G[b].attributes.aux.needsUpdate = true }
    } }
}
