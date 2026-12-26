// One shader for every solid part, so the graphics card compiles it once: physically based, grimy where grime gathers.
import * as THREE from 'three'
export const cutLight = { value: 1 }
export const KIND = { plain: 0, turned: 1, oiled: 2, magnet: 3, lamination: 4, copper: 5, tower: 6, sea: 7 }
const LOOKS = /* glsl */`
  if (uKind < .5) {}
  else if (uKind < 1.5) { float rr = length(vO.yz), tl = texture2D(uNoise, vec2(rr*9., vO.x*9.)).g; ro += (tl-.5)*.22; gH += (tl-.5)*.0004; }
  else if (uKind < 2.5) { float film = smoothstep(.35,.62,a.g+.3*b.r-.12); ro = mix(ro, .07, film*.8); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb*vec3(.86,.66,.34), film*.55); }
  else if (uKind < 3.5) { diffuseColor.rgb *= 1.-.55*smoothstep(.47,.49,abs(fract(vO.x*9.)-.5)); }
  else if (uKind < 4.5) { float lm = texture2D(uNoise, vec2(vO.x*37., .37)).g; diffuseColor.rgb *= .75+.5*lm; ro += (lm-.5)*.3; }
  else if (uKind < 5.5) { float tp = abs(fract((vO.x*14.)+(vO.y+vO.z)*2.)-.5); diffuseColor.rgb *= .80+.35*smoothstep(.40,.46,tp); }
  else if (uKind < 6.5) { float fl = 9.; fl = abs(fract((vO.z-28.)/13.+.5)-.5)*13.; diffuseColor.rgb *= 1.-.35*smoothstep(.05,.01,fl);
    float wr = abs(fract((vO.z-15.)/3.25+.5)-.5)*3.25; diffuseColor.rgb *= 1.-.10*smoothstep(.04,.01,wr);
    float an = atan(vO.y,vO.x), rn = texture2D(uNoise, vec2(an*3.1, vO.z*.006)).g; diffuseColor.rgb *= 1.-.16*smoothstep(.52,.75,rn); }
  else { float an = atan(vO.y,vO.x), zz = vO.z + (a.g-.5)*1.6; float g1 = smoothstep(2.6,-.3,zz);
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.035,.055,.022)*(.6+1.2*b.g), g1*.93); ro = mix(ro, .75, g1);
    float bar = smoothstep(1.2,.2,abs(zz-1.6))*smoothstep(.42,.75,c.g*.6+b.r*.5); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.55,.53,.46), bar*.8);
    float g2 = smoothstep(-1.,-6.,vO.z); diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(.10,.075,.04),vec3(.19,.12,.075),b.r)*(.7+.6*c.g), g2*.95); gH += g1*(b.r*.05+c.g*.02) + bar*.01;
    float rust = smoothstep(.66,.84, texture2D(uNoise, vec2(an*3.7, vO.z*.035)).g + .1*b.r)*(1.-g1); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.30,.11,.02), rust*.55); ro = mix(ro,.9,rust);
    ro = mix(ro, .18, smoothstep(4.5,1.,zz)*(1.-g2)*.6); }`
export function surface(tex, o) {
  const m = new THREE.MeshStandardMaterial({ color: o.color, roughness: o.rough ?? .5, metalness: o.metal ?? 0, side: THREE.DoubleSide }), cut = o.cut || [.36, .38, .39]
  const u = { uNoise: { value: tex.noise }, uScale: { value: o.scale ?? .3 }, uGrime: { value: o.grime ?? .25 }, uBump: { value: o.bump ?? 0 }, uKind: { value: KIND[o.kind] || 0 }, uCutL: cutLight, uCut: { value: new THREE.Vector3(...cut) }, uLean: o.lean || { value: new THREE.Vector2() } }
  m.onBeforeCompile = s => { Object.assign(s.uniforms, u)
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO, vON; uniform vec2 uLean;').replace('#include <begin_vertex>', `#include <begin_vertex>
      vO = position; vON = normal;
      #ifdef USE_INSTANCING
        vO = (instanceMatrix*vec4(position,1.)).xyz; vON = mat3(instanceMatrix)*normal;
      #endif
      vec3 lv = vec3(uLean*pow(clamp((vO.z+30.)/174.4,0.,1.1),1.9), 0.);
      #ifdef USE_INSTANCING
        lv = transpose(mat3(instanceMatrix))*lv;
      #endif
      transformed += lv;`)
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vO, vON; uniform sampler2D uNoise; uniform float uScale, uGrime, uBump, uKind, uCutL; uniform vec3 uCut; float gH;
      vec4 tri(vec3 p, vec3 n){ n = abs(n)+1e-4; n = pow(n, vec3(4.)); n /= n.x+n.y+n.z; return texture2D(uNoise,p.yz)*n.x + texture2D(uNoise,p.xz)*n.y + texture2D(uNoise,p.xy)*n.z; }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
      vec4 a = tri(vO*uScale, vON), b = tri(vO*uScale*vec3(5.3,5.3,4.1), vON), c = tri(vO*uScale*23., vON); float ro = roughness, me = metalness; gH = 0.;
      diffuseColor.rgb *= 1.-uGrime*(.75*smoothstep(.40,.72,a.r)+.35*(b.g-.4)); ro = clamp(ro + (b.g-.5)*.35*(.4+uGrime) , .05, 1.); gH += ((b.r-.5)*.6 + (c.g-.5)*.4)*uBump;
      ${LOOKS}`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp(ro,.05,1.);').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = me;')
      .replace('#include <normal_fragment_maps>', `{ vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition); vec3 R1 = cross(sy, normal), R2 = cross(normal, sx); float det = dot(sx, R1); vec3 gr = sign(det)*(dFdx(gH)*R1 + dFdy(gH)*R2); if (abs(det) > 1e-12) normal = normalize(abs(det)*normal - gr); }`)
      .replace('#include <opaque_fragment>', `if (!gl_FrontFacing) { float h = texture2D(uNoise, vO.xz*vec2(3.,19.)).g; outgoingLight = uCut*(.86+.28*h)*uCutL; }
      #include <opaque_fragment>`)
  }
  m.customProgramCacheKey = () => 'solid'; return m
}
