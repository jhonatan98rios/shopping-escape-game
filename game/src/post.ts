import * as THREE from 'three';
import type { Preset } from './quality';

/** Depth range reserved for the hand, so it always draws in front of the world. */
export const HAND_DEPTH = 0.02;

/** Renders the scene off screen, then draws it with ink lines found in the depth buffer. */
export class Post {
  private rt?: THREE.WebGLRenderTarget;
  private scene = new THREE.Scene();
  private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private mat = new THREE.ShaderMaterial({
    depthTest: false, depthWrite: false,
    uniforms: { tColor: { value: null }, tDepth: { value: null }, uPx: { value: new THREE.Vector2() }, uNear: { value: 0.06 }, uFar: { value: 130 }, uInk: { value: 1 } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec2 vUv; uniform sampler2D tColor; uniform highp sampler2D tDepth; uniform vec2 uPx; uniform float uNear, uFar, uInk;
      // 1/distance changes linearly across any flat surface, so its second difference is zero except at folds and silhouettes
      float inv(float d) { return mix(1.0 / uNear, 1.0 / uFar, d); }
      void main() {
        vec3 c = texture2D(tColor, vUv).rgb;
        if (uInk > 0.0) {
          float d = texture2D(tDepth, vUv).r;
          vec2 x = vec2(uPx.x, 0.0), y = vec2(0.0, uPx.y);
          vec4 n = vec4(texture2D(tDepth, vUv - x).r, texture2D(tDepth, vUv + x).r, texture2D(tDepth, vUv - y).r, texture2D(tDepth, vUv + y).r);
          if (min(d, min(min(n.x, n.y), min(n.z, n.w))) > ${HAND_DEPTH.toFixed(3)}) {
            float w = inv(d), z = 1.0 / w;
            float e = max(abs(inv(n.x) + inv(n.y) - 2.0 * w), abs(inv(n.z) + inv(n.w) - 2.0 * w)) / w;
            float k = smoothstep(0.0009, 0.0022, e) * (1.0 - smoothstep(9.0, 34.0, z));
            c *= 1.0 - k * 0.82 * uInk;
          }
        }
        gl_FragColor = vec4(c, 1.0);
        #include <colorspace_fragment>
        // hides steps between very dark tones
        gl_FragColor.rgb += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
      }`,
  });

  constructor() { const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mat); m.frustumCulled = false; this.scene.add(m); }

  setup(w: number, h: number, q: Preset) {
    this.dispose();
    if (q.lite) return; // low draws straight to the screen
    const depth = new THREE.DepthTexture(w, h, THREE.UnsignedIntType);
    this.rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: q.msaa, depthTexture: depth });
    const px = Math.max(1, Math.round(h / 1000)) ;
    this.mat.uniforms.tColor.value = this.rt.texture; this.mat.uniforms.tDepth.value = depth;
    this.mat.uniforms.uPx.value.set(px / w, px / h); this.mat.uniforms.uInk.value = q.outline ? 1 : 0;
  }

  render(r: THREE.WebGLRenderer, scene: THREE.Scene, camera: THREE.Camera, hand: THREE.Scene, handCam: THREE.Camera) {
    const gl = r.getContext();
    r.setRenderTarget(this.rt ?? null); r.clear(); r.render(scene, camera);
    gl.depthRange(0, HAND_DEPTH * 0.9); r.render(hand, handCam); gl.depthRange(0, 1);
    if (this.rt) { r.setRenderTarget(null); r.render(this.scene, this.cam); }
  }
  dispose() { this.rt?.depthTexture?.dispose(); this.rt?.dispose(); this.rt = undefined; }
}
