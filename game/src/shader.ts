import * as THREE from 'three';

export const LAYERS = 16;
/** Emissive quads are drawn together with the map, marked by these layer numbers. */
export const LAYER_GLOW = 32, LAYER_LAMP = 33, LAYER_EMERGENCY = 34;

export interface Shared {
  uTiles: { value: THREE.Texture | null };
  uLight: { value: THREE.Texture | null };
  uDecals: { value: THREE.Texture | null };
  uCells: { value: THREE.Texture | null };
  uLighter: { value: THREE.Vector4 };
  /** where the flame points; only the low preset reads it */
  uAim: { value: THREE.Vector3 };
  uTime: { value: number };
  /** battery lights: 0 while the building has power */
  uEmergency: { value: number };
  /** strength of the ceiling lamps */
  uLamps: { value: number };
}

const VERT_HEAD = /* glsl */ `
attribute vec2 aInfo;
attribute vec2 aLm;
#ifdef DECAL
attribute vec2 aUv;
varying vec2 vDecalUv;
#endif
uniform sampler2D uCells;
varying vec3 vCol;
varying vec3 vWorld;
varying vec3 vWn;
varying vec2 vLm;
flat varying float vLayer;
flat varying vec4 vCellA;
flat varying vec4 vCellB;
`;
const VERT_BODY = /* glsl */ `
vCol = aCol.rgb;
vWorld = (modelMatrix * vec4(position, 1.0)).xyz;
vWn = normal;
vLm = aLm;
vLayer = aInfo.y;
vCellA = texelFetch(uCells, ivec2(int(aInfo.x), 0), 0);
vCellB = texelFetch(uCells, ivec2(int(aInfo.x), 1), 0);
#ifdef DECAL
vDecalUv = aUv;
#endif
`;
const FRAG_HEAD = /* glsl */ `
precision highp sampler2DArray;
uniform sampler2DArray uTiles;
uniform sampler2DArray uLight;
uniform sampler2D uDecals;
uniform vec4 uLighter;
uniform float uTime, uEmergency, uLamps;
varying vec3 vCol;
varying vec3 vWorld;
varying vec3 vWn;
varying vec2 vLm;
flat varying float vLayer;
flat varying vec4 vCellA;   // lamp level, storey, 1 = cool white store, unused
flat varying vec4 vCellB;   // faint ambient colour
#ifdef DECAL
varying vec2 vDecalUv;
#endif
const float SCALE[16] = float[16](2.0, 2.4, 1.6, 3.0, 2.0, 2.0, 4.0, 2.4, 1.2, 1.0, 2.0, 1.2, 3.0, 1.0, 1.0, 2.0);
vec2 faceUv() {
  vec3 n = abs(vWn);
  return n.y > 0.7 ? vWorld.xz : n.x > n.z ? vec2(vWorld.z, -vWorld.y) : vec2(vWorld.x, -vWorld.y);
}
// Few flat bands. The darker side of every edge is hatched like ink on paper.
vec3 ink(vec3 light, vec2 uv) {
  float l = max(max(light.r, light.g), max(light.b, 1e-5));
  float x = pow(l, 0.42) * 5.0, b = floor(x), f = x - b;
  float w = fwidth(uv.x) + fwidth(uv.y);
  float line = abs(fract((uv.x + uv.y) * 14.0) - 0.5) * 2.0;
  float soft = clamp(w * 28.0, 0.06, 1.0);
  float hatch = smoothstep(line - soft, line + soft, (f - 0.18) * 2.6);
  hatch = mix(hatch, clamp((f - 0.18) * 2.6, 0.0, 1.0), clamp(w * 14.0 - 0.35, 0.0, 1.0));
  float q = pow((b + mix(hatch, 1.0, smoothstep(0.55, 0.6, f))) / 5.0, 1.0 / 0.42);
  return light * (mix(l, q, 0.8) / l);
}
`;

/** Lambert lights from three.js, baked light, tiling textures and ink bands in one opaque material. */
export function makeMapMaterial(shared: Shared, decal: boolean): THREE.MeshLambertMaterial {
  const m = new THREE.MeshLambertMaterial({ color: 0xffffff });
  m.defines = decal ? { DECAL: '' } : {};
  if (decal) { m.transparent = true; m.depthWrite = false; m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -2; }
  m.shadowSide = THREE.FrontSide;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, shared);
    s.vertexShader = 'attribute vec4 aCol;\n' + VERT_HEAD + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + VERT_BODY);
    s.fragmentShader = FRAG_HEAD + s.fragmentShader.replace('#include <opaque_fragment>', /* glsl */ `
      vec2 fuv = faceUv();
      vec3 albedo = pow(vCol, vec3(2.2));
      float alpha = 1.0;
      #ifdef DECAL
        vec4 dt = texture2D(uDecals, vDecalUv);
        albedo *= dt.rgb; alpha = dt.a;
        if (alpha < 0.02) discard;
      #else
        if (vLayer < 16.0) albedo *= texture(uTiles, vec3(fuv / SCALE[int(vLayer)], vLayer)).rgb;
      #endif
      vec4 lm = texture(uLight, vec3(vLm, vCellA.g * 255.0)); lm *= lm;
      float ao = lm.r;
      float lamp = vCellA.r;
      vec3 direct = reflectedLight.directDiffuse * PI * mix(1.0, ao, 0.7);
      direct /= 1.0 + max(direct.r, max(direct.g, direct.b)) * 0.22;   // keeps nearby walls from burning out
      vec3 baked = vec3(0.34, 0.5, 0.95) * lm.g * 1.9 + mix(vec3(1.0, 0.9, 0.74), vec3(0.93, 0.98, 1.0), vCellA.b) * lm.b * lamp * uLamps + vCellB.rgb * 0.05 * ao
        + mix(vec3(1.0, 0.2, 0.1), vec3(0.3, 0.72, 1.0), vCellA.b) * lm.a * uEmergency * (1.0 - lamp) * 1.1;
      vec3 light = ink(direct + baked, fuv);
      vec3 col = albedo * light;
      #ifdef DECAL
        // 1 follows the storey's power, 2 always on, 3 a failing sign, 4 a hologram
        if (vLayer > 3.5) {
          float fine = clamp(1.0 - fwidth(vWorld.y) * 24.0, 0.0, 1.0);
          col = albedo * 1.25; alpha *= 0.8 + 0.2 * fine * sin(vWorld.y * 110.0 - uTime * 3.0);
        } else if (vLayer > 2.5) col += albedo * max(lamp, step(0.0, sin(uTime * 2.3) + sin(uTime * 5.7 + 1.0) * 0.7 + 0.45) * 0.85 + 0.05) * 1.1;
        else if (vLayer > 1.5) col += albedo * 1.1;
        else if (vLayer > 0.5) col += albedo * lamp * 1.1;
      #else
        if (vLayer > 33.5) col = albedo * (light * 0.5 + uEmergency * (1.0 - lamp) * 2.4 + 0.012);
        else if (vLayer > 32.5) col = albedo * (light * 0.5 + lamp * 2.4 + 0.012);
        else if (vLayer > 31.5) col = albedo * 0.85;
      #endif
      #ifndef DECAL
        // polished floors and tiles: a hard-edged highlight from the flame and a cold sheen at grazing angles
        if (vLayer == 1.0 || vLayer == 8.0 || vLayer == 12.0 || vLayer == 15.0) {
          vec3 V = normalize(cameraPosition - vWorld), N = normalize(vWn), L = uLighter.xyz - vWorld;
          float dl = length(L), h = max(dot(N, normalize(V + L / dl)), 0.0), rough = texture(uTiles, vec3(fuv / SCALE[int(vLayer)], vLayer)).g;
          float g = smoothstep(0.988, 0.9905, h) * 0.45 + smoothstep(0.996, 0.9972, h) * 0.55;
          col += vec3(1.0, 0.7, 0.4) * g * rough * uLighter.w * 0.5 / (1.0 + dl * dl * 0.35) * ao;
          float fr = pow(1.0 - max(dot(N, V), 0.0), 4.0);
          col += (vec3(0.3, 0.45, 0.85) * lm.g * 0.7 + vec3(1.0, 0.9, 0.75) * lm.b * lamp * 0.35) * fr * rough;
        }
      #endif
      float fog = 1.0 - exp(-pow(length(vViewPosition) * 0.017, 1.6));
      col = mix(col, vec3(0.0035, 0.005, 0.009), fog);
      gl_FragColor = vec4(col / (1.0 + max(max(col.r, col.g), col.b) * 0.25), alpha);
    `).replace('#include <fog_fragment>', '');
  };
  m.customProgramCacheKey = () => (decal ? 'mall-decal' : 'mall-map');
  return m;
}

/** Cartoon glass: faint tint, diagonal streaks that only show up when light reaches them. */
export function makeGlassMaterial(shared: Shared): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    uniforms: { ...shared }, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    vertexShader: /* glsl */ `
      attribute vec2 aInfo; uniform sampler2D uCells; varying vec3 vW; varying vec3 vN; flat varying float vLamp;
      void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = normal; vLamp = texelFetch(uCells, ivec2(int(aInfo.x), 0), 0).r; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */ `
      uniform vec4 uLighter; varying vec3 vW; varying vec3 vN; flat varying float vLamp;
      void main() {
        vec3 v = normalize(cameraPosition - vW);
        float fr = pow(1.0 - abs(dot(v, normalize(vN))), 3.0);
        float s = (abs(vN.x) > 0.7 ? vW.z : vW.x) + vW.y * 0.6 - dot(cameraPosition.xz, vec2(0.35));
        float a = fract(s * 0.42);
        float streak = smoothstep(0.10, 0.11, a) - smoothstep(0.24, 0.25, a) + (smoothstep(0.29, 0.30, a) - smoothstep(0.34, 0.35, a)) * 0.7;
        float d = length(uLighter.xyz - vW);
        float glow = uLighter.w * 1.6 / (1.0 + d * d) + vLamp * 0.35 + 0.012;
        vec3 c = mix(vec3(0.5, 0.7, 0.85), vec3(1.0, 0.72, 0.4), clamp(uLighter.w / (1.0 + d), 0.0, 1.0));
        gl_FragColor = vec4(c * glow, 0.05 + fr * 0.3 + streak * clamp(glow, 0.0, 0.4) * 0.6);
        #include <colorspace_fragment>
      }`,
  });
}
