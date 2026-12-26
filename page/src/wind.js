// The wind made visible. The physics worker fills a grid that drifts with the mean wind from t.wind(), the field the blades feel,
// and thousands of streaks read their speed from it on the graphics card.
import * as THREE from 'three'
import { WINDTEX } from './glsl.js'
import { GRID } from './layout.js'
const { NX, NY, NZ, X0, LX } = GRID
export function makeWind(scene, world, sim, tier) {
  const tex = new THREE.Data3DTexture(sim.grid, NZ, NY, NX); let seen = 0, last = 0
  tex.format = THREE.RGBAFormat; tex.type = THREE.UnsignedByteType; tex.minFilter = tex.magFilter = THREE.LinearFilter; tex.wrapR = THREE.RepeatWrapping; tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping; tex.unpackAlignment = 1
  world.U.uWind.value = tex; const A = world.U.uWindA.value

  const mk = (n, box, near) => {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, -1, 1, 0, 1, 1, 0]), 3)); g.setIndex([0, 1, 2, 2, 1, 3])
    const s = new Float32Array(n * 4); let r = 1234.5; const R = () => (r = (r * 16807) % 2147483647) / 2147483647; for (let i = 0; i < n * 4; i++) s[i] = R()
    g.setAttribute('seed', new THREE.InstancedBufferAttribute(s, 4)); g.instanceCount = n
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({
      uniforms: { uWind: world.U.uWind, uWindA: world.U.uWindA, uStorm: world.U.uStorm, uDusk: world.U.uDusk, uC: { value: new THREE.Vector3() }, uBox: { value: new THREE.Vector3(...box) }, uDrift: { value: 0 }, uCamV: { value: new THREE.Vector3() }, uExp: { value: 1.2 }, uPx: { value: .001 }, uGain: { value: 1 }, uRotor: { value: new THREE.Vector4(-12, 150, 0, 1) }, uYaw: { value: new THREE.Vector2(1, 0) } },
      transparent: true, depthWrite: false, side: THREE.DoubleSide,
      vertexShader: /* glsl */`
        ${WINDTEX} attribute vec4 seed; uniform vec3 uC, uBox, uCamV; uniform float uDrift, uExp, uPx; uniform vec4 uRotor; uniform vec2 uYaw; varying float vA; varying float vG; varying vec2 vQ;
        void main(){
          vec3 p = seed.xyz*uBox; p.x += uDrift; p = uC + mod(p - uC + uBox*.5, uBox) - uBox*.5; vec3 e = abs(p-uC)/uBox*2.; float ed = 1.-smoothstep(.78,1.,max(e.x,max(e.y,e.z)));
          vec3 w = windAt(p); float mu = uWindA.w; 
          // inside the wake the air has given up momentum: speed falls by 2a behind the rotor, a at the disc
          float rr = length(p.yz - vec2(0.,uRotor.y)); float inr = 1.-smoothstep(112.*uRotor.w,126.*uRotor.w,rr); float a = uRotor.z*inr*(1.+ (p.x-uRotor.x)/sqrt(3600.+(p.x-uRotor.x)*(p.x-uRotor.x)));
          w.x *= 1.-a; float sw = inr*smoothstep(-2.,25.,p.x-uRotor.x)*uRotor.z*mu*18./max(rr,12.); w.yz += sw*vec2(p.z-uRotor.y, -p.y)/max(rr,1.);
          float sh = pow(clamp(p.z,2.,300.)/150., .11); float g = (w.x/(mu*sh*(1.-a)) - 1.)/.17; vG = g*step(3.,p.z); 
          vec3 v = w - uCamV; vec3 d = v*uExp; mat2 yw = mat2(uYaw.x,uYaw.y,-uYaw.y,uYaw.x); vec3 P = vec3(yw*p.xy,p.z); d.xy = yw*d.xy; vec3 q = P - d*(.5 - .5*position.x);
          vec4 c0 = projectionMatrix*viewMatrix*vec4(P,1.), c1 = projectionMatrix*viewMatrix*vec4(P-d,1.);
          vec4 c = projectionMatrix*viewMatrix*vec4(q,1.);
          vec2 s0 = c0.xy/max(c0.w,.01), s1 = c1.xy/max(c1.w,.01); vec2 dir = s0-s1; dir.x *= projectionMatrix[1][1]/projectionMatrix[0][0]; float L = length(dir); vec2 nn = L>1e-6 ? vec2(-dir.y,dir.x)/L : vec2(0.,1.); nn.x *= projectionMatrix[0][0]/projectionMatrix[1][1];
          float gg = clamp(vG,-1.6,3.2); float wid = ${near ? '.012' : '.30'}*(1.+.55*max(gg,0.)); float px = uPx*c.w; float ww = max(wid, px*1.0); 
          c.xy += nn*(position.y-.5)*2.*ww*projectionMatrix[1][1];
          float dc = distance(P, cameraPosition); 
          vA = ed*${near ? 'smoothstep(1.2,5.,dc)*.55*(.35+.65*smoothstep(-.6,1.4,gg))' : 'smoothstep(24.,95.,dc)*(.22+1.1*smoothstep(.2,1.6,gg))'}*min(1.,wid/ww*1.5+.5)*smoothstep(1.,6.,p.z)*(.55+.45*seed.w);
          if (c0.w < .3 || c1.w < .3) c = vec4(2.,2.,2.,1.);
          vQ = vec2(position.x*.5+.5, position.y*2.-1.); gl_Position = c; }`,
      fragmentShader: /* glsl */`
        varying float vA, vG; varying vec2 vQ; uniform float uGain, uStorm, uDusk;
        void main(){ float a = vA*uGain*pow(vQ.x,1.4)*(1.-vQ.y*vQ.y); if (a < .004) discard;
          vec3 c = mix(vec3(.80,.90,.95), vec3(1.6,1.12,.36), smoothstep(.35,1.5,vG)); c *= mix(1.15,.72,uStorm); gl_FragColor = vec4(c, a);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }` }))
    m.frustumCulled = false; m.renderOrder = 5; scene.add(m); return m
  }
  const far = mk(tier.streaks, [960, 340, 290], false), near = mk(tier.nearStreaks, [90, 60, 60], true)
  far.material.uniforms.uC.value.set(X0 + LX / 2, 0, 150)
  return {
    far, near,
    lean() { far.geometry.instanceCount = tier.streaks * .4 | 0; near.geometry.instanceCount = 60 },
    update(camPos, camV, exposure, pxAngle, a, gain) { const U = sim.options.U; A.set(sim.adv, X0, LX, U); if (seen !== sim.gridNew) { seen = sim.gridNew; tex.needsUpdate = true }
      const dx = sim.adv - last; last = sim.adv
      for (const m of [far, near]) { const u = m.material.uniforms; u.uDrift.value += dx > 0 && dx < 50 ? dx : 0; u.uExp.value = m === near ? .045 : exposure; u.uPx.value = pxAngle; u.uGain.value = gain; u.uRotor.value.set(-12 * sim.scale, 15 + 135 * sim.scale, sim.yaw ? 0 : a, sim.scale); u.uYaw.value.set(Math.cos(sim.yaw), Math.sin(sim.yaw)); if (m === near) { u.uC.value.copy(camPos); u.uCamV.value.copy(camV) } } }
  }
}
