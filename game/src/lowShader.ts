import * as THREE from 'three';
import type { Shared } from './shader';

/**
 * The low preset, written for weak phones. One draw straight to the screen: no light list, no shadow map, no
 * post-processing. Everything that is constant across a quad is worked out per vertex, so a pixel costs two texture
 * reads and a little arithmetic. Works in gamma space (square roots), which avoids every pow().
 */
const VERT = /* glsl */ `
attribute vec2 aInfo;
attribute vec2 aLm;
attribute vec4 aCol;
uniform sampler2D uCells;
uniform float uTime, uEmergency, uLamps;
varying vec3 vLm;
varying vec3 vWorld;
flat varying mediump vec3 vBase;
flat varying mediump vec3 vN;
flat varying mediump vec4 vLampC;   // lamp colour, share of the light that reaches this surface
flat varying mediump vec4 vEmerC;   // emergency colour, own glow
flat varying mediump vec3 vAmb;
#ifdef DECAL
attribute vec2 aUv;
varying vec2 vUvD;
flat varying mediump float vAlpha;
#else
varying vec2 vTile;
flat varying mediump vec2 vLayer;   // texture layer, 0 = plain colour
const float SCALE[16] = float[16](2.0, 2.4, 1.6, 3.0, 2.0, 2.0, 4.0, 2.4, 1.2, 1.0, 2.0, 1.2, 3.0, 1.0, 1.0, 2.0);
#endif
void main() {
  vec4 a = texelFetch(uCells, ivec2(int(aInfo.x), 0), 0), b = texelFetch(uCells, ivec2(int(aInfo.x), 1), 0);
  float lamp = a.r, layer = aInfo.y;
  vec4 w = modelMatrix * vec4(position, 1.0);
  vWorld = w.xyz; vN = normal; vBase = aCol.rgb;
  vLm = vec3(aLm, a.g * 255.0);
  vLampC = vec4(mix(vec3(1.0, 0.9, 0.74), vec3(0.93, 0.98, 1.0), a.b) * lamp * uLamps, 1.0);
  vEmerC = vec4(mix(vec3(1.0, 0.2, 0.1), vec3(0.3, 0.72, 1.0), a.b) * uEmergency * (1.0 - lamp) * 1.1, 0.0);
  vAmb = b.rgb * 0.05;
  #ifdef DECAL
    vUvD = aUv; vAlpha = 1.0;
    if (layer > 3.5) { vLampC.a = 0.0; vEmerC.a = 1.25; vAlpha = 0.8; }
    else if (layer > 2.5) vEmerC.a = max(lamp, step(0.0, sin(uTime * 2.3) + sin(uTime * 5.7 + 1.0) * 0.7 + 0.45) * 0.85 + 0.05) * 1.1;
    else if (layer > 1.5) vEmerC.a = 1.1;
    else if (layer > 0.5) vEmerC.a = lamp * 1.1;
  #else
    vec3 n = abs(normal);
    vec2 f = n.y > 0.7 ? w.xz : n.x > n.z ? vec2(w.z, -w.y) : vec2(w.x, -w.y);
    vLayer = vec2(0.0);
    if (layer < 16.0) { vTile = f / SCALE[int(layer)]; vLayer = vec2(layer, 1.0); }
    else {
      vTile = vec2(0.0);
      if (layer > 33.5) { vLampC.a = 0.5; vEmerC.a = uEmergency * (1.0 - lamp) * 2.4 + 0.012; }
      else if (layer > 32.5) { vLampC.a = 0.5; vEmerC.a = lamp * 2.4 + 0.012; }
      else { vLampC.a = 0.0; vEmerC.a = 0.85; }
    }
  #endif
  gl_Position = projectionMatrix * viewMatrix * w;
}`;

const FRAG = /* glsl */ `
precision mediump float;
uniform mediump sampler2DArray uLight;
uniform highp vec4 uLighter;
uniform vec3 uAim;
varying highp vec3 vLm;
varying highp vec3 vWorld;
flat varying mediump vec3 vBase;
flat varying mediump vec3 vN;
flat varying mediump vec4 vLampC;
flat varying mediump vec4 vEmerC;
flat varying mediump vec3 vAmb;
#ifdef DECAL
uniform sampler2D uDecals;
varying highp vec2 vUvD;
flat varying mediump float vAlpha;
#else
uniform mediump sampler2DArray uTiles;
varying highp vec2 vTile;
flat varying mediump vec2 vLayer;
#endif
void main() {
  vec4 lm = texture(uLight, vLm); lm *= lm;
  vec3 light = vec3(0.65, 0.95, 1.8) * lm.g + vLampC.rgb * lm.b + vEmerC.rgb * lm.a + vAmb * lm.r;
  // the flame: distance, facing, and a wide cone
  highp vec3 L = uLighter.xyz - vWorld;
  highp float d2 = dot(L, L);
  if (d2 < 169.0) {
    float i = inversesqrt(d2), d = d2 * i, cone = clamp((-dot(L, uAim) * i - 0.44) * 3.0, 0.0, 1.0), fade = 1.0 - d / 13.0;
    float f = max(dot(L, vN) * i, 0.0) * uLighter.w * cone * fade * 12.0 / (0.4 + d) * (0.3 + 0.7 * lm.r);
    light += vec3(1.0, 0.44, 0.14) * (f / (1.0 + f * 0.22));
  }
  light = light * vLampC.a + vEmerC.a;
  float m = max(light.r, max(light.g, light.b)) + 0.0001;
  // soft steps keep the drawn look
  float s = sqrt(m), x = s * 5.0, q = (floor(x) + smoothstep(0.25, 0.6, fract(x))) * 0.2;
  float z = 0.014 / gl_FragCoord.w;
  vec3 col = vBase * sqrt(light / (1.0 + m * 0.25)) * (mix(s, q, 0.6) / s / (1.0 + z * z));
  #ifdef DECAL
    vec4 t = texture2D(uDecals, vUvD);
    gl_FragColor = vec4(col * t.rgb, t.a * vAlpha);
  #else
    gl_FragColor = vec4(col * mix(vec3(1.0), texture(uTiles, vec3(vTile, vLayer.x)).rgb, vLayer.y), 1.0);
  #endif
}`;

export function makeLowMaterials(shared: Shared) {
  const make = (decal: boolean) => new THREE.ShaderMaterial({
    uniforms: shared as unknown as Record<string, THREE.IUniform>, vertexShader: VERT, fragmentShader: FRAG, defines: decal ? { DECAL: '' } : {},
    ...(decal ? { transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 } : {}),
  });
  const glass = new THREE.ShaderMaterial({
    uniforms: shared as unknown as Record<string, THREE.IUniform>, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    vertexShader: `attribute vec2 aInfo; uniform sampler2D uCells; flat varying mediump float vA;
      void main() { vA = 0.05 + texelFetch(uCells, ivec2(int(aInfo.x), 0), 0).r * 0.05; gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.0); }`,
    fragmentShader: 'precision mediump float; flat varying mediump float vA; void main() { gl_FragColor = vec4(0.62, 0.72, 0.8, vA); }',
  });
  return { map: make(false), decal: make(true), glass };
}
