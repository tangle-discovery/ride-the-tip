// Sky, sea, light and haze. World axes are the contract's: x downwind, y left, z up, metres.
import * as THREE from 'three'
import { L } from './layout.js'
import { SKY, WINDTEX } from './glsl.js'

export function makeWorld(scene, renderer, tex, tier) {
  const U = {
    uSun: { value: new THREE.Vector3(-.945, -.150, .290).normalize() }, uStorm: { value: 0 }, uDusk: { value: 0 }, uTime: { value: 0 }, uNoise: { value: tex.noise }, uSeaT: { value: tex.sea }, uCloud: { value: new THREE.Vector2(.31, .12) },
    uWind: { value: null }, uWindA: { value: new THREE.Vector4(0, 0, 960, 10) },
    uElev: { value: null }, uU10: { value: 9 }, uHs: { value: 1.5 }, uUnder: { value: 0 }, uPile: { value: 1 }, uLand: { value: 0 }, uShadowRotor: { value: new THREE.Vector4() }
  }
  // sky: a triangle at the far plane
  const sky = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    uniforms: Object.assign({ uRot: { value: new THREE.Matrix3() }, uTan: { value: new THREE.Vector4() } }, U), depthTest: false, depthWrite: false,
    vertexShader: `uniform mat3 uRot; uniform vec4 uTan; varying vec3 vD; void main(){ vD = uRot*vec3((position.xy+uTan.zw)*uTan.xy, -1.); gl_Position = vec4(position.xy, 1., 1.); }`,
    fragmentShader: `${SKY} uniform float uUnder; varying vec3 vD;
      void main(){ vec3 d = normalize(vD); vec3 c;
        if (uUnder > .5) { float up = d.z*.5+.5; c = mix(vec3(.004,.022,.028), vec3(.05,.17,.17), pow(up,2.2)); }
        else { c = skyFull(d, 0.); float m = dot(d,uSun); c += sunColour()*(smoothstep(.99985,.99995,m)*6.*(1.-uStorm) + pow(max(m,0.),900.)*.5*(1.-.8*uStorm)); }
        gl_FragColor = vec4(c,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` }))
  sky.frustumCulled = false; sky.renderOrder = -10; scene.add(sky)

  // sea: rings around the eye, fine near, coarse far
  const NR = tier.seaRings, NA = tier.seaSegs, pos = new Float32Array((NR + 1) * NA * 3), idx = []
  for (let i = 0; i <= NR; i++) for (let j = 0; j < NA; j++) { const a = (j + .5 * (i & 1)) / NA * Math.PI * 2, k = (i * NA + j) * 3; pos[k] = Math.cos(a); pos[k + 1] = Math.sin(a); pos[k + 2] = i ? 1.2 * Math.exp((i - 1) / (NR - 1) * Math.log(60000 / 1.2)) : 0 }
  for (let i = 0; i < NR; i++) for (let j = 0; j < NA; j++) { const a = i * NA + j, b = i * NA + (j + 1) % NA, c = a + NA, d = b + NA; if (i & 1) idx.push(a, c, d, a, d, b); else idx.push(a, c, b, b, c, d) }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(idx)
  const EN = 512, elev = new Float32Array(EN), et = new THREE.DataTexture(elev, EN, 1, THREE.RedFormat, THREE.FloatType); et.needsUpdate = true; U.uElev.value = et
  const sea = new THREE.Mesh(g, new THREE.ShaderMaterial({
    uniforms: U, side: THREE.DoubleSide,
    vertexShader: /* glsl */`
      uniform highp sampler2D uElev; uniform float uLand; varying vec3 vP; varying float vSx; varying float vE;
      float el(float x){ float f = clamp((x+600.)/1200.,0.,1.)*511.; int i = int(f); return mix(texelFetch(uElev, ivec2(i,0),0).r, texelFetch(uElev, ivec2(min(i+1,511),0),0).r, fract(f)); }
      void main(){ vec3 p = vec3(cameraPosition.xy + position.xy*position.z, 0.);
        float warp = 16.*sin(p.y/83.) + 9.*sin(p.y/37.+p.x/190.) - 9.*sin(p.x/190.); float x = p.x + warp;
        float fade = (1.-smoothstep(380.,900.,length(p.xy)))*(1.-smoothstep(500.,598.,abs(x))); float amp = fade*(.72+.28*cos(p.y/61.+p.x/140.));
        float e = el(x); p.z = e*amp; if (uLand > .5) p.z = 15.; vE = p.z; vSx = (el(x+2.4)-el(x-2.4))/4.8*amp; vP = p; gl_Position = projectionMatrix*viewMatrix*vec4(p,1.); }`,
    fragmentShader: /* glsl */`
      ${SKY} ${WINDTEX} uniform sampler2D uSeaT; uniform float uU10, uHs, uUnder, uPile, uLand; varying vec3 vP; varying float vSx; varying float vE;
      vec3 tile(vec2 p){ vec4 t = texture2D(uSeaT, p); return vec3((t.rg-.5)*7., t.a*12.); }
      void main(){
        vec3 V = cameraPosition - vP; float dist = length(V); V /= dist;
        if (uUnder > .5) { vec3 sl = tile(vP.xy/47.+uTime*.02)*.10 + tile(vP.yx/13.-uTime*.05)*.10; float up = abs(V.z); float win = smoothstep(.62,.72,up + sl.x*.6);
          vec3 c = mix(vec3(.018,.10,.105), vec3(.30,.55,.50), win*(.7+.6*sl.y)); c = mix(c, vec3(.03,.12,.125), 1.-exp(-dist/26.)); gl_FragColor = vec4(max(c,0.),1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
          return; }
        vec2 p = vP.xy; float t = uTime;
        float gu = 1.; float edge = 1.-smoothstep(170.,420.,abs(p.y)); 
        if (p.x > -640. && p.x < 320.) gu = mix(1., windAt(vec3(p,12.)).x/max(uWindA.w*.72,1.), edge*smoothstep(-640.,-460.,p.x)*(1.-smoothstep(140.,310.,p.x)));
        if (uLand > .5) { // fields: strips of grass, stubble and turned earth, hedges between them, a gravel yard at the tower; gusts comb the grass
          vec2 f = mat2(.94,.34,-.34,.94)*p + 26.*(texture2D(uNoise, p*.0007).rg-.5), sz = vec2(260.,170.), id = floor(f/sz), u = fract(f/sz); float h1 = fract(sin(dot(id,vec2(12.9,78.2)))*437.5), h2 = fract(h1*91.7);
          vec3 al = h1 < .5 ? mix(vec3(.060,.105,.028), vec3(.105,.150,.042), h2) : h1 < .8 ? mix(vec3(.23,.185,.085), vec3(.30,.25,.12), h2) : vec3(.115,.082,.055);
          float n1 = texture2D(uNoise, p*.012).g, n2 = texture2D(uNoise, p*.13).r, far = smoothstep(2500.,300.,dist); al *= .72 + .4*n1 + .35*(n2-.5)*far; al *= 1. + .10*sin(f.y*1.1)*smoothstep(420.,120.,dist)*step(.5,h1);
          al *= 1. + .55*clamp(gu-.8,-.4,.8)*step(h1,.8); vec2 e = min(u,1.-u)*sz; float hedge = smoothstep(3.2,1.6,min(e.x,e.y) + 2.*(n2-.5)); al = mix(al, vec3(.022,.042,.016), hedge*.9);
          float yard = smoothstep(17.,15.,length(p)+3.*(n1-.5)), road = smoothstep(3.4,2.6,abs(p.y+22.*sin(p.x*.006)))*step(0.,p.x); al = mix(al, vec3(.33,.31,.28)*(.8+.4*n2), max(yard, road));
          float sh = max(uSun.z,0.)*.55 + .25*max(dot(normalize(vec3((n2-.5)*.5,(n1-.5)*.5,1.)),uSun),0.); vec3 c = al*(sunColour()*sh*.30*(1.-.8*uStorm) + mix(vec3(.55,.68,.85), vec3(.40,.44,.47), uStorm)*(1.-.45*uDusk)*.95);
          gl_FragColor = vec4(haze(c, -V, dist),1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
          return; }
        float paw = clamp(.35 + 1.9*(gu-.72), .25, 2.6);
        float mss = .003 + .00512*uU10; vec3 s = vec3(0.); float a; vec3 q;
        float amp = sqrt(mss*.5);
        // three patch sizes, each crossing itself at an angle so the repeat never lines up
        float A1 = amp*.50, A2 = amp*.62*sqrt(paw), A3 = amp*.62*paw;
        mat2 R1 = mat2(.956,.292,-.292,.956), R2 = mat2(.921,-.389,.389,.921);
        q = tile((R1*p - vec2(8.6,0.)*t)/353.); s += vec3(q.xy*A1, q.z*A1*A1);
        q = tile((R2*p - vec2(7.4,0.)*t)/229.+.37); s += vec3(q.xy*A1, q.z*A1*A1);
        q = tile((R2*p - vec2(3.6,0.)*t)/61.); s += vec3(q.xy*A2, q.z*A2*A2);
        q = tile((R1*p - vec2(3.0,0.)*t)/39.+.21); s += vec3(q.xy*A2, q.z*A2*A2);
        q = tile((R1*p - vec2(1.5,0.)*t)/9.7); s += vec3(q.xy*A3, q.z*A3*A3);
        q = tile((R2*p - vec2(1.2,0.)*t)/6.1+.6); s += vec3(q.xy*A3, q.z*A3*A3);
        float var = max(s.z*.55 - dot(s.xy,s.xy)*.55, 0.) + .0009 + .10*mss*paw; // slopes too small for this pixel become roughness
        s.x += vSx;
        vec3 n = normalize(vec3(-s.xy, 1.)); float nv = max(dot(n,V), .02); float sg = sqrt(var);
        float F = .02 + .98*pow(1.-nv, 5.*exp(-2.69*sg))/(1.+22.7*pow(sg,1.5));
        vec3 R = reflect(-V, n); R.z = abs(R.z) + sg*.35; R = normalize(R);
        vec3 refl = skyBase(R); { vec2 cp = R.xy/(R.z+.055)*1.15; float cn = cloudD(cp, 4.2); refl = mix(refl, mix(mix(vec3(.62,.62,.64),vec3(.45,.24,.20),uDusk), vec3(.13,.148,.155), uStorm), cn*.62*smoothstep(0.,.2,R.z)); }
        vec3 deep = mix(vec3(.010,.066,.084), vec3(.020,.052,.050), uStorm)*(1.-.62*uDusk);
        float crest = clamp((vE/max(uHs,.4)) + .35 + .5*dot(s.xy, normalize(uSun.xy)), 0., 1.6);
        deep += vec3(.014,.085,.078)*crest*(.35+.65*pow(max(dot(-V.xy, normalize(uSun.xy)),0.),2.))*(1.-.45*uStorm)*(1.-.5*uDusk);
        vec3 c = mix(deep, refl, F);
        // sun glitter from the slope statistics
        vec3 H = normalize(V + uSun); vec2 hs = -H.xy/H.z - s.xy; float P = exp(-dot(hs,hs)/(2.*var))/(6.283*var);
        float Fs = .02 + .98*pow(1.-max(dot(V,H),0.),5.);
        c += sunColour()*min(Fs*P/(4.*max(nv,.08)*pow(H.z,4.)), 14.)*(1.-.85*uStorm)*.55;
        // whitecaps: the share of white water follows 3.84e-6 U^3.41
        float W = clamp(3.84e-6*pow(max(uU10*mix(1.,gu,.6),.1), 3.41), 0., .30);
        vec2 fp = p - vec2(1.6,0.)*t; float big = texture2D(uNoise, fp*vec2(.0042,.0085)).g, md = texture2D(uNoise, fp*vec2(.017,.031)+.3).r;
        float fine = texture2D(uNoise, p*vec2(.055,.075) - vec2(.02,0.)*t).b*.6 + texture2D(uNoise, p*.21).b*.4;
        float th = big*.55 + md*.45 + s.x*.10 + vE/max(uHs,.5)*.10; float lim = mix(.77, .505, pow(W/.30,.42));
        float cap = smoothstep(lim, lim+.045, th); float wake = smoothstep(lim-.07, lim+.03, th)*.35;
        float foam = cap*(.45+.85*fine) + wake*smoothstep(.25,.8,fine);
        float streaks = smoothstep(.52,.74,texture2D(uNoise, p*vec2(.0026,.041)+vec2(-.004*t,.2)).g)*smoothstep(15.,27.,uU10)*(.35+.5*fine); foam += streaks*.55;
        float d0 = length(p)-5.; foam += uPile*smoothstep(5.+uHs, 0., d0)*(.25+.75*fine)*(.5+.5*sin(d0*1.7-t*2.2))*step(0.,d0);
        float lx = length(p - vec2(max(p.x,0.),0.)); foam += uPile*step(0.,p.x)*exp(-p.x/60.)*smoothstep(8.+p.x*.08,1.,abs(p.y))*fine*.35;
        vec3 fc = mix(mix(vec3(.80,.86,.88), vec3(.42,.32,.32), uDusk), vec3(.36,.39,.40), uStorm); c = mix(c, fc, clamp(foam,0.,.92));
        c = haze(c, -V, dist);
        gl_FragColor = vec4(c,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` }))
  sea.frustumCulled = false; scene.add(sea)

  const sun = new THREE.DirectionalLight(0xffffff, 3); sun.castShadow = tier.shadows
  sun.shadow.mapSize.set(tier.shadowMap, tier.shadowMap); sun.shadow.bias = -.0006; sun.shadow.normalBias = .05
  scene.add(sun, sun.target)
  scene.fog = new THREE.FogExp2(0x99aabb, .00004)

  // image-based light, taken from the same sky
  const pm = new THREE.PMREMGenerator(renderer), envScene = new THREE.Scene()
  const dome = new THREE.Mesh(new THREE.SphereGeometry(50, 32, 20), new THREE.ShaderMaterial({ uniforms: U, side: THREE.BackSide, vertexShader: `varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader: `${SKY} varying vec3 vD; void main(){ vec3 d = normalize(vD); vec3 c = d.z > 0. ? skyFull(d, 2.) : mix(skyBase(normalize(vec3(d.xy,.02)))*.75, mix(vec3(.03,.10,.12),vec3(.035,.055,.055),uStorm), smoothstep(0.,.22,-d.z)); gl_FragColor = vec4(c,1.); }` }))
  envScene.add(dome)
  let env = null, envKey = ''
  const fogC = new THREE.Color(), calm = new THREE.Color(1.0, .90, .76), duskC = new THREE.Color(1.0, .50, .24), stormC = new THREE.Color(1.0, .86, .70)
  const w = {
    U, sky, sea, sun, elev, et, visibility: 1,
    relight() { const k = U.uStorm.value.toFixed(1) + U.uDusk.value.toFixed(1); if (k === envKey) return; envKey = k; const old = env; env = pm.fromScene(envScene, 0, 1, 100); scene.environment = env.texture; if (old) old.dispose() },
    update(cam, t, sim, focus, span) {
      const s = U.uStorm.value, d = U.uDusk.value
      U.uTime.value = t; const su = sky.material.uniforms, pe = cam.projectionMatrix.elements; su.uRot.value.setFromMatrix4(cam.matrixWorld); su.uTan.value.set(1 / pe[0], 1 / pe[5], pe[8], pe[9])
      elev.set(sim.b.subarray(L.elev, L.elev + 512))
      et.needsUpdate = true
      sun.color.copy(calm).lerp(duskC, d).lerp(stormC, s); sun.intensity = (5.4 - 2.8 * d) * (1 - .86 * s)
      sun.target.position.copy(focus); sun.position.copy(focus).addScaledVector(U.uSun.value, 400)
      const c = sun.shadow.camera; if (c.right !== span) { c.left = c.bottom = -span; c.right = c.top = span; c.near = 10; c.far = 900; c.updateProjectionMatrix(); sun.shadow.normalBias = span / tier.shadowMap * (span > 60 ? 3 : 1.6) }
      fogC.setRGB(.60, .65, .68).lerp(calm, .1); fogC.multiplyScalar(1 - .72 * s); fogC.lerp(duskC, .25 * d); scene.fog.color.copy(fogC); scene.fog.density = .00003 + .00042 * s * s
      scene.environmentIntensity = .95
    }
  }
  return w
}
