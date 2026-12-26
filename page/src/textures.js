// Two textures painted once on the graphics card at start: layered noise, and a patch of wind sea.
import * as THREE from 'three'
const VS = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`
const NOISE = /* glsl */`
precision highp float; varying vec2 vUv;
float h(vec2 p, float s){ p = mod(p, s); vec3 q = fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q += dot(q, q.yzx + 33.33); return fract((q.x+q.y)*q.z); }
float n(vec2 p, float s){ vec2 i = floor(p), f = fract(p); f = f*f*f*(f*(f*6.-15.)+10.); return mix(mix(h(i,s),h(i+vec2(1,0),s),f.x), mix(h(i+vec2(0,1),s),h(i+vec2(1,1),s),f.x), f.y); }
float fbm(vec2 u, float s, float o){ float a=.5, v=0., t=0.; for(int i=0;i<7;i++){ v += a*n(u*s + o, s); t += a; a *= .53; s *= 2.; } return v/t; }
float worley(vec2 u, float s){ vec2 p=u*s, i=floor(p), f=fract(p); float d=9.; for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++){ vec2 g=vec2(x,y); vec2 o=vec2(h(i+g,s),h(i+g+7.,s)); d=min(d,length(g+o-f)); } return d; }
void main(){
  float bill = 1. - (worley(vUv,6.)*.55 + worley(vUv,13.)*.3 + worley(vUv,27.)*.15);
  float a = fbm(vUv, 4., 0.), b = fbm(vUv, 8., 13.);
  float foam = 1.-smoothstep(.0,.62,worley(vUv + .02*vec2(a,b), 18.)); foam = foam*.55 + .45*(1.-smoothstep(0.,.6,worley(vUv+.013*b, 41.)));
  gl_FragColor = vec4(a*.62 + bill*.38, b, foam, h(gl_FragCoord.xy, 4096.));
}`
// Integer wave vectors make the patch repeat. Slope variance is spread evenly per octave (the k^-4 tail).
const SEA = /* glsl */`
precision highp float; varying vec2 vUv;
float r(float n){ return fract(sin(n*91.345)*47453.5453); }
void main(){ vec2 s = vec2(0.); float hgt = 0.;
  for (int i=0;i<150;i++){ float f=float(i), oct = f/150.*5.6; float k = 2.6*exp2(oct); float a = (r(f+.5)+r(f+7.7)-1.)*1.5; vec2 kv = floor(k*vec2(cos(a), sin(a)) + .5);
    if (dot(kv,kv)<.5) continue; float K=length(kv), ph = 6.28318*(dot(kv,vUv) + r(f+3.1)); float A = .1155; // slope amplitude; sum of A^2/2 over 150 = 1
    float c = cos(ph); s += -A*(kv/K)*sin(ph + .35*c); hgt += A*c/K; }
  gl_FragColor = vec4(s/7. + .5, hgt*1.1 + .5, dot(s,s)/12.);
}`
export function paintTextures(renderer) {
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), scene = new THREE.Scene(), geo = new THREE.PlaneGeometry(2, 2)
  const paint = (fs, n) => {
    const rt = new THREE.WebGLRenderTarget(n, n, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping })
    rt.texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy())
    const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, depthTest: false, depthWrite: false, toneMapped: false })); m.frustumCulled = false
    scene.clear(); scene.add(m); renderer.setRenderTarget(rt); renderer.render(scene, cam); renderer.setRenderTarget(null); m.material.dispose(); return rt.texture
  }
  return { noise: paint(NOISE, 512), sea: paint(SEA, 256) }
}
