// One blade shape, lofted from the reference sections, bent on the graphics card by the physics' own bladeShape().
import * as THREE from 'three'
import { BL, NC } from './sections.js'
export { BL }
const inward = (pts, k) => { const a = pts[Math.max(0, k - 1)], b = pts[Math.min(pts.length - 1, k + 1)], dx = b.q - a.q, dy = b.n - a.n, l = Math.hypot(dx, dy) || 1; return [dy / l, -dx / l] } // sections run anticlockwise seen from the tip side

const HEAD = /* glsl */`
attribute vec4 aS; varying vec3 vWc; varying vec4 vS; varying vec3 vL; varying float vRr;
uniform highp sampler2D uShape; uniform int uB; uniform float uL; uniform vec4 uPart0, uPart1, uPart2; varying float vHalf, vGoes; // the lower half, the webs and the upper half on their way
vec4 shp(float r){ float f = clamp(r/uL,0.,1.)*49.; int i = min(int(f), 48); return mix(texelFetch(uShape, ivec2(i,uB),0), texelFetch(uShape, ivec2(i+1,uB),0), f-float(i)); }
`
const BODY = /* glsl */`
  vec4 b0 = shp(position.z), bA = shp(position.z-2.4), bB = shp(position.z+2.4); vec2 bT = (bB.xy-bA.xy)/max(bB.w-bA.w,.1);
  float bs = sin(b0.z), bc = cos(b0.z); vS = aS; vL = position; vRr = position.z; vec4 go = aS.w > 2.5 ? uPart1 : aS.x < .5 ? uPart2 : uPart0; vHalf = aS.w > 2.5 || (uPart0 == uPart2) ? 0. : aS.x < .5 ? 1. : 0.; vGoes = go.w;
`
export const NORMAL_V = `${BODY} vec3 objectNormal = vec3(normal.x*bs + normal.y*bc, normal.x*bc - normal.y*bs, normal.z); objectNormal = normalize(vec3(objectNormal.xy, objectNormal.z - dot(objectNormal.xy, bT)));`
const POS_V = `vec3 transformed = vec3(b0.x + position.x*bs + position.y*bc, b0.y + position.x*bc - position.y*bs, position.z) + go.xyz; vWc = (modelMatrix*vec4(transformed,1.)).xyz;`
const DISC = `if (vGoes < .5 || (vHalf > .001 && vHalf < .999)) discard; if (vRr > uRange.y || vRr < uRange.x || dot(vWc, uCut.xyz) > uCut.w) discard;`

export function makeBlades(sec, twist, tex, tier) {
  const NR = tier.bladeRings, rs = []
  for (let i = 0; i <= NR; i++) { const u = i / NR; rs.push(BL * (u < .97 ? u * .985 / .97 : 1 - .015 * Math.pow((1 - u) / .03, 2))) }
  const data = new Float32Array(50 * 5 * 4), shapeTex = new THREE.DataTexture(data, 50, 5, THREE.RGBAFormat, THREE.FloatType); shapeTex.needsUpdate = true
  const rows = [0, 1, 2, 3, 4].map(() => Array.from({ length: 50 }, () => ({ r: 0, x: 0, y: 0, z: 0, twist: 0 })))

  const loft = (off) => {
    const P = [], N = [], S = [], I = [], M = 2 * NC + 1
    for (const r of rs) { const p = sec.at(r); for (let k = 0; k < M; k++) { const q = p[k]; let o = 0, kind = 0; const nn = inward(p, k); if (off) { const l = sec.lay(r, q.arc); o = Math.min((l.skin * 2 + l.core), Math.abs(q.n) * .8 + .0005); kind = l.kind } P.push(q.q + nn[0] * o, q.n + nn[1] * o, r); N.push(-nn[0], -nn[1], 0); S.push(q.arc, q.x, q.le, kind) } }
    for (let i = 0; i < NR; i++) for (let k = 0; k < M - 1; k++) { const a = i * M + k, b = a + 1, c = a + M, d = c + 1; off ? I.push(a, c, b, b, c, d) : I.push(a, b, c, b, d, c) }
    if (!off) for (let i = 0; i < NR; i++) { const a = i * M, b = a + M - 1; I.push(a, a + M, b, b, a + M, b + M) }
    if (off) for (let i = 0; i < N.length; i++) N[i] = -N[i]
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('aS', new THREE.Float32BufferAttribute(S, 4)); g.setIndex(I)
    // spanwise taper tilts the surface a little
    const n = g.attributes.normal.array, pos = g.attributes.position.array
    for (let i = 1; i < NR; i++) for (let k = 0; k < M; k++) { const o = (i * M + k) * 3, a = o - M * 3, b = o + M * 3, dz = pos[b + 2] - pos[a + 2]; const sl = ((pos[b] - pos[a]) * n[o] + (pos[b + 1] - pos[a + 1]) * n[o + 1]) / dz; n[o + 2] = -sl; const l = Math.hypot(n[o], n[o + 1], n[o + 2]); n[o] /= l; n[o + 1] /= l; n[o + 2] /= l }
    return g
  }
  const outer = loft(false), inner = loft(true)
  // the two blades the rider only sees from afar share the same points through a coarser index: a twelfth of the triangles
  const lean = (() => { const M = 2 * NC + 1, I = [], g = new THREE.BufferGeometry(); for (const k in outer.attributes) g.setAttribute(k, outer.attributes[k]); const R = [], K = []; for (let i = 0; i < NR; i += 3) R.push(i); R.push(NR); for (let k = 0; k < M; k += 4) K.push(k); if (K[K.length - 1] !== M - 1) K.push(M - 1)
    for (let i = 0; i < R.length - 1; i++) for (let k = 0; k < K.length - 1; k++) { const a = R[i] * M + K[k], b = R[i] * M + K[k + 1], c = R[i + 1] * M + K[k], d = R[i + 1] * M + K[k + 1]; I.push(a, b, c, b, d, c) } g.setIndex(I); return g })()
  // shear webs: two sandwich plates from cap to cap
  const web = () => { const P = [], N = [], S = [], I = []; for (const w of ['web0', 'web1']) for (const sgn of [-1, 1]) { const base = P.length / 3; let n = 0
    for (let i = 0; i < rs.length; i++) { const r = rs[i]; if (r < 11 || r > 113) continue; const p = sec.at(r), f = a => { let k = 0; while (k < p.length - 2 && p[k + 1].arc > a) k++; const u = (p[k].arc - a) / (p[k].arc - p[k + 1].arc); return [p[k].q + u * (p[k + 1].q - p[k].q), p[k].n + u * (p[k + 1].n - p[k].n)] }
      const a = f(sec.g(w, r, 0)), b = f(sec.g(w, r, 1)), th = .5 * (.02 + .02 * (1 - r / BL)), sk = sec.g('cap', r) + .004
      P.push(a[0] + sgn * th, a[1] - sk, r, b[0] + sgn * th, b[1] + sk, r); N.push(sgn, 0, 0, sgn, 0, 0); S.push(0, 0, 9, 3, 1, 0, 9, 3); n++ }
    for (let i = 0; i < n - 1; i++) { const a = base + 2 * i; I.push(a, a + 1, a + 2, a + 1, a + 3, a + 2) } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('aS', new THREE.Float32BufferAttribute(S, 4)); g.setIndex(I); return g }
  const webs = web()

  const shared = { uShape: { value: shapeTex }, uL: { value: BL }, uNoise: { value: tex.noise }, uWet: { value: 0 }, uErode: { value: 1 }, uLoad: { value: 0 }, uCut: { value: new THREE.Vector4(0, 0, 1, 1e6) }, uLit: { value: -1 } }
  const parts = [0, 1, 2, 3, 4].map(() => Object.fromEntries([0, 1, 2].map(i => ['uPart' + i, { value: new THREE.Vector4(0, 0, 0, 1) }])))
  const patch = (m, b, range, frag) => { const u = Object.assign({ uB: { value: b }, uRange: { value: range } }, parts[b], shared); m.onBeforeCompile = s => { Object.assign(s.uniforms, u)
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + HEAD).replace('#include <beginnormal_vertex>', frag ? NORMAL_V : '').replace('#include <begin_vertex>', (frag ? '' : BODY) + POS_V)
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vS; varying vec3 vL, vWc; varying float vRr, vHalf, vGoes; uniform vec4 uCut; uniform vec2 uRange; uniform sampler2D uNoise; uniform float uWet, uErode, uLoad; uniform highp int uB; uniform int uLit; float gH;').replace('#include <clipping_planes_fragment>', DISC)
    if (frag) frag(s) }; m.customProgramCacheKey = () => frag ? frag.name : 'depth'; return m }
  const skin = function skin(s) {
    s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', /* glsl */`
      float r = vRr, le = vS.z, side = vS.x < .5 ? 1. : -1.;
      vec2 uvm = vec2(r, le); vec4 n1 = texture2D(uNoise, uvm*.31), n2 = texture2D(uNoise, uvm*vec2(1.7,1.3)), n3 = texture2D(uNoise, uvm*7.3);
      vec3 col = vec3(.735,.755,.745)*(.96+.07*n1.r); float ro = .30 + .10*n2.g; float me = 0.; gH = 0.;
      float band = step(111.,r) + step(99.,r)*step(r,105.); col = mix(col, vec3(.60,.030,.022)*(.92+.14*n2.r), clamp(band,0.,1.));
      // rain runs chordwise off the nose and carries dirt with it
      float run = texture2D(uNoise, vec2(r*2.3, le*.045)).g; col *= 1. - .20*smoothstep(.50,.74,run)*smoothstep(2.2,.1,abs(le));
      float salt = smoothstep(.56,.80, n2.r*.55+n3.g*.45)*.35; col = mix(col, vec3(.80,.81,.80), salt*.5); ro += salt*.35;
      // leading edge: rain at 95 m/s has opened the coat; loss grows steeply with speed
      float sp = clamp((r-62.)/55.,0.,1.); float w = .030 + .11*sp*sp; float er = smoothstep(w, w*.15, abs(le) + (n3.r-.5)*.05 + (n2.g-.5)*.10)*pow(sp,2.2)*uErode;
      float pit = smoothstep(.40,.72, er*.95 + (n3.b-.35)*.55 - .12); float deep = smoothstep(.70,1.05, er*1.05 + (n2.r-.5)*.5);
      col = mix(col, vec3(.54,.50,.41)*(.8+.4*n3.r), pit*.85); col = mix(col, vec3(.20,.17,.115)*(.6+.8*n3.g), deep*.9); ro = mix(ro,.92,max(pit,deep)); gH -= pit*.0016 + deep*.0022*(1.+n3.g);
      // edge of the polyurethane protection shell
      float lw = .19; float seam = smoothstep(.006,.0015,abs(abs(le)-lw))*step(78.,r); col *= 1.-.45*seam; if (abs(le)<lw && r>78.) { col = mix(col, col*vec3(1.0,.965,.86), .6); ro += .06; }
      float bond = smoothstep(.005,.001,abs(vS.y-.985)); col *= 1.-.25*bond;
      // lightning receptors, copper-tungsten in a sealant ring
      { float x = vL.x, z; for (int i=0;i<3;i++){ z = i==0?115.4: i==1? 96.: 70.; float d = length(vec2(r-z, x-.05)); float k = smoothstep(.034,.031,d); col = mix(col, vec3(.50,.40,.32), k); me = max(me,k); ro = mix(ro,.34,k); float g = smoothstep(.050,.046,d)-k; col *= 1.-.65*max(g,0.); col *= 1.-.35*smoothstep(.45,.0,x-.05)*step(.05,x)*smoothstep(.03,.0,abs(r-z)+.02*n2.g); } }
      col *= 1.-.35*smoothstep(3.5,.3,r)*n1.g; // hands and grease near the root
      ro = mix(ro, .13, uWet*(.5+.5*smoothstep(.35,.6,n1.g))); gH += (n3.g-.5)*.00018;
      if (uB == uLit) col = mix(col, vec3(1.,.70,.08), .55); /* the one that is spoken of */
      diffuseColor.rgb = col;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp(ro,.06,1.);').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = me;')
      .replace('#include <normal_fragment_maps>', /* glsl */`{ vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition); float lod = length(sx)+length(sy); float k = 1.-smoothstep(.01,.08,lod); vec3 R1 = cross(sy, normal), R2 = cross(normal, sx); float det = dot(sx, R1); vec3 gr = sign(det)*(dFdx(gH)*R1 + dFdy(gH)*R2); normal = normalize(mix(normal, normalize(abs(det)*normal - gr*1.4), k)); }`)
  }
  const guts = function guts(s) {
    s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', /* glsl */`
      vec4 n1 = texture2D(uNoise, vec2(vRr*.23, vS.z*.5)), n2 = texture2D(uNoise, vec2(vRr*2.9, vS.x*31.)); vec3 col; float ro;
      float weave = .5+.5*sin(vRr*420.)*sin(vS.z*420.); float fw = fwidth(vRr*420.); weave = mix(weave,.5,smoothstep(1.,3.,fw));
      if (vS.w > 2.5) { col = vec3(.50,.50,.36)*(.85+.25*n1.r); ro = .55; }
      else { float cap = smoothstep(.45,.55,vS.w)*(1.-smoothstep(1.45,1.55,vS.w)); col = mix(vec3(.46,.47,.33)*(.8+.35*n1.r)*(.92+.16*weave), vec3(.030,.031,.033)*(1.+.9*step(.6,n2.g)), cap); ro = mix(.42,.36,cap); }
      float line = smoothstep(.03,.0,abs(fract(vRr/2.)-.5)*2.)*.0; col *= 1.-line; diffuseColor.rgb = col;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = ro;')
  }
  const depthPatch = (b, range) => patch(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }), b, range, null)
  const mkBlade = b => { const range = new THREE.Vector2(0, 999), grp = new THREE.Group(); const m = new THREE.Mesh(b ? lean : outer, patch(new THREE.MeshPhysicalMaterial({ clearcoat: .25, clearcoatRoughness: .18, side: THREE.DoubleSide }), b, range, skin)); m.customDepthMaterial = depthPatch(b, range); m.castShadow = m.receiveShadow = true
    const i = new THREE.Mesh(inner, patch(new THREE.MeshStandardMaterial({ side: THREE.DoubleSide }), b, range, guts)), w = new THREE.Mesh(webs, patch(new THREE.MeshStandardMaterial({ side: THREE.DoubleSide }), b, range, guts)); i.receiveShadow = w.receiveShadow = true; i.visible = w.visible = false
    for (const x of [m, i, w]) { x.frustumCulled = false; grp.add(x) } grp.userData = { range, outer: m, inner: i, webs: w }; return grp }

  // the cut face: rebuilt as the cut travels, drawn from the layup table
  const K = 2 * NC + 1, capG = new THREE.BufferGeometry(), cp = new Float32Array((K * 4 + 16) * 3), cc = new Float32Array(cp.length), cn = new Float32Array(cp.length), cs = new Float32Array((K * 4 + 16) * 4), ci = []
  for (let k = 0; k < K - 1; k++) for (let l = 0; l < 3; l++) { const a = (k * 4 + l), b = a + 1, c = a + 4, d = a + 5; ci.push(a, b, c, b, d, c) }
  for (let w = 0; w < 2; w++) for (let q = 0; q < 1; q++) { const a = K * 4 + w * 8; ci.push(a, a + 1, a + 2, a + 1, a + 3, a + 2, a + 4, a + 5, a + 6, a + 5, a + 7, a + 6) }
  for (let i = 2; i < cn.length; i += 3) cn[i] = 1
  capG.setAttribute('position', new THREE.BufferAttribute(cp, 3)); capG.setAttribute('normal', new THREE.BufferAttribute(cn, 3)); capG.setAttribute('color', new THREE.BufferAttribute(cc, 3)); capG.setAttribute('aS', new THREE.BufferAttribute(cs, 4)); capG.setIndex(ci)
  const face = function face(s) { s.fragmentShader = s.fragmentShader.replace('#include <roughnessmap_fragment>', 'float roughnessFactor = .5; { float g = texture2D(uNoise, vL.xy*vec2(9.,31.)).g; float g2 = texture2D(uNoise, vL.xy*2.3).a; diffuseColor.rgb *= .78+.44*g; roughnessFactor += .3*(g-.5); }') }
  const capM = new THREE.Mesh(capG, patch(new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide }), 0, new THREE.Vector2(-9, 999), face)); capM.frustumCulled = false; capM.visible = false
  const C = { skin: [.36, .40, .26], foam: [.62, .50, .27], cap: [.022, .023, .026], uni: [.45, .47, .36] }
  function cutAt(r) {
    const p = sec.at(r)
    for (let k = 0; k < K; k++) { const q = p[k], l = sec.lay(r, q.arc), nn = inward(p, k), mx = Math.abs(q.n) * .85 + .001, d = [0, l.skin, l.skin + l.core, 2 * l.skin + l.core], col = l.kind === 1 ? C.cap : l.kind === 2 ? C.uni : C.foam
      for (let j = 0; j < 4; j++) { const o = (k * 4 + j) * 3, t = Math.min(d[j], mx); cp[o] = q.q + nn[0] * t; cp[o + 1] = q.n + nn[1] * t; cp[o + 2] = r; const c = l.core < .004 ? C.skin : col; cc[o] = c[0]; cc[o + 1] = c[1]; cc[o + 2] = c[2] } }
    for (let w = 0; w < 2; w++) { const nm = w ? 'web1' : 'web0', f = a => { let k = 0; while (k < p.length - 2 && p[k + 1].arc > a) k++; const u = (p[k].arc - a) / (p[k].arc - p[k + 1].arc); return [p[k].q + u * (p[k + 1].q - p[k].q), p[k].n + u * (p[k + 1].n - p[k].n)] }, a = f(sec.g(nm, r, 0)), b = f(sec.g(nm, r, 1)), th = r < 11 ? 0 : .5 * (.02 + .02 * (1 - r / BL)), sk = sec.g('cap', r) + .003
      const o0 = (K * 4 + w * 8), put = (i, x, y, c) => { const o = (o0 + i) * 3; cp[o] = x; cp[o + 1] = y; cp[o + 2] = r; cc[o] = c[0]; cc[o + 1] = c[1]; cc[o + 2] = c[2] }
      put(0, a[0] - th, a[1] - sk, C.foam); put(1, a[0] + th, a[1] - sk, C.foam); put(2, b[0] - th, b[1] + sk, C.foam); put(3, b[0] + th, b[1] + sk, C.foam)
      for (let i = 4; i < 8; i++) put(i, a[0], a[1], C.foam) }
    capG.attributes.position.needsUpdate = capG.attributes.color.needsUpdate = true
  }
  return { sec, rows, outer, parts, mkBlade, capM, cutAt, shared,
    update(sim, still = 0) { let o = 0; const k = 1 - still, g = sim.geo; for (let b = 0; b < 5; b++) for (let i = 0; i < 50; i++) { const q = rows[b][i]; q.x = g.pre[i] + (sim.shape(b, i, 0) - g.pre[i]) * k; q.y = g.swp[i] + (sim.shape(b, i, 1) - g.swp[i]) * k; q.twist = twist[i] + sim.turn(b, i) * k; q.r = i * BL / 49; data[o++] = q.x; data[o++] = q.y; data[o++] = q.twist; data[o++] = q.r } shapeTex.needsUpdate = true },
    // a point of the skin in the pitched blade frame, on the CPU, for the camera
    at(b, r, q, n, out) { const f = Math.min(48.999, Math.max(0, r / BL * 49)), i = f | 0, u = f - i, A = rows[b][i], B = rows[b][i + 1], tw = A.twist + u * (B.twist - A.twist), s = Math.sin(tw), c = Math.cos(tw); out.set(A.x + u * (B.x - A.x) + q * s + n * c, A.y + u * (B.y - A.y) + q * c - n * s, r); return out } }
}
