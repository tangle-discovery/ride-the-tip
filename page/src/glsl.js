// Shader pieces shared by the sky, the sea and the haze, so all three agree about the light.
export const SKY = /* glsl */`
uniform vec3 uSun; uniform float uStorm; uniform float uTime; uniform sampler2D uNoise; uniform vec2 uCloud; uniform float uDusk;
const vec3 SUNC = vec3(1.0,.80,.56);
vec3 sunColour(){ return mix(mix(vec3(1.0,.83,.62)*9.0, vec3(1.0,.42,.16)*4.2, uDusk), vec3(1.0,.72,.45)*1.1, uStorm); }
vec3 skyBase(vec3 d){
  float h = max(d.z, 0.0), mu = dot(d, uSun), m = max(mu, 0.0);
  float az = .5 + .5*dot(normalize(d.xy + 1e-5), normalize(uSun.xy));
  vec3 zen = mix(vec3(.055,.15,.36), vec3(.030,.055,.15), uDusk), hor = mix(mix(vec3(.46,.60,.74), vec3(.86,.73,.57), az*az), mix(vec3(.17,.20,.31), vec3(1.25,.47,.17), pow(az,3.)), uDusk);
  vec3 c = mix(zen, hor, exp(-h*mix(5.2,6.5,uDusk)));
  c = mix(c, mix(vec3(.16,.31,.52), vec3(.10,.12,.24), uDusk), .45*exp(-pow((h-.35)*2.6,2.)));
  c += SUNC*(.30*pow(m,10.) + .55*pow(m,90.))*(1.-.5*uDusk);
  vec3 sz = vec3(.060,.072,.085), sh = mix(vec3(.155,.18,.19), vec3(.60,.50,.34), pow(az,5.)*.9);
  vec3 s = mix(sz, sh, exp(-h*9.)); s += vec3(.10,.115,.115)*exp(-pow((h-.22)*3.4,2.));
  return mix(c, s, uStorm);
}
float cloudD(vec2 p, float lod){
  vec4 a = textureLod(uNoise, p*.11 + uCloud, lod), b = textureLod(uNoise, p*.43 + uCloud*2.1, lod+.4), e = textureLod(uNoise, p*1.9 - uCloud*1.3, lod+.8);
  float f = a.r*.60 + b.g*.27 + e.r*.13;
  float cov = mix(mix(.560,.50,uDusk), .30, uStorm);
  return smoothstep(cov, cov + mix(.17,.30,uStorm), f);
}
vec3 skyFull(vec3 d, float lod){
  vec3 c = skyBase(d);
  if (d.z > .004) {
    vec2 p = d.xy/(d.z + .085)*1.15; p += (textureLod(uNoise, p*.017 + .3, 2.).rg - .5)*2.6*smoothstep(1.5, 7., length(p)); // the far field bends, so that no row repeats
    vec2 ls = normalize(uSun.xy)*.16;
    float L = lod + clamp(length(p)*.12 - .2, 0., 4.);
    float n = cloudD(p, L), n2 = cloudD(p + ls, L + .6);
    float dt = textureLod(uNoise, p*1.27 + uCloud*1.7, L).g*.6 + textureLod(uNoise, p*3.1 + uCloud*2.3, L+.4).r*.4 - .5; float lit = clamp(.55 + (n - n2)*1.5 - n*.28 + dt*1.5*n, 0., 1.4), m = max(dot(d,uSun),0.);
    vec3 warm = mix(vec3(1.42,1.30,1.16), vec3(1.55,.62,.30), uDusk), shade = mix(vec3(.46,.53,.63), vec3(.12,.12,.19), uDusk);
    vec3 cc = mix(shade, warm, lit); cc += SUNC*pow(m,14.)*(1.-n*.7)*1.2;
    vec3 st = mix(vec3(.055,.065,.078), vec3(.21,.235,.245), clamp(1.25 - n*1.05 + (n-n2)*1.4 + dt*1.3, 0., 1.)); st += vec3(.42,.28,.13)*pow(m,8.)*.35;
    cc = mix(cc, st, uStorm);
    float fade = smoothstep(.0, .17, d.z);
    c = mix(c, mix(skyBase(normalize(vec3(d.xy,.02))), cc, fade), n*mix(.92,.96,uStorm)*smoothstep(.01,.15,d.z));
  }
  return c;
}
vec3 haze(vec3 c, vec3 d, float dist){ // d points from the eye to the thing
  float vis = mix(24000., 2600., uStorm*uStorm);
  return mix(c, skyBase(normalize(vec3(d.xy, .012))), 1. - exp(-dist/vis));
}
`
export const WINDTEX = /* glsl */`
uniform highp sampler3D uWind; uniform vec4 uWindA; // adv, x0, lenX, meanU
vec3 windAt(vec3 p){ // the field sampled from t.wind on a grid that drifts with the mean wind
  vec3 q = vec3((p.x - uWindA.x)/uWindA.z, p.y/360.+.5, p.z/300.);
  q.y = clamp(q.y, .02, .98); q.z = clamp(q.z, .03, .97);
  vec3 w = textureLod(uWind, vec3(q.z, q.y, q.x), 0.).rgb; return vec3(w.x*64., (w.y-.5)*32., (w.z-.5)*32.);
}
`
